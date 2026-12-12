// One game of Saltwind: whose move, the computer players, undo, hints, the
// log, and the end of the game.
//
// The shared Match runs two-seat games where every move is one turn. Saltwind
// has up to four seats and many small moves a turn (roll, build, trade, end),
// so it has its own loop, built the same way: the server keeps no game, the
// browser sends the whole position with every move, and the screen animates
// what each move did. Seat 0 is the human; the rest are the computer.

import { type Opponent, nextOpponent, opponentByLevel } from '../../shared/opponents';
import { pausableSleep } from '../../shared/pacing';
import { players, rememberLevel, seatLook } from '../../shared/profiles.svelte';
import * as sound from '../../shared/sound';
import { recordGame } from '../../shared/stats.svelte';
import type { EarnedSticker } from '../../shared/match.svelte';
import { api, type GameState, type Helpers, type Move, type MoveResult } from './api';
import { CHARTS, handText, RESOURCES, SEAT_COLORS, total } from './look';
import { levelKey, OPPONENTS, STICKERS, styleByKey } from './opponents.svelte';
import { type Rival, saveSettings, settings } from './settings.svelte';

/** Pause before each computer move, by speed. Setup and rolls get a little longer. */
const COMPUTER_PAUSE_MS = { slow: 1100, normal: 650, fast: 250 } as const;

// Moves undo can take back: they change nothing but your own pieces and cards.
// Anything with dice, hidden cards or other players can't be undone.
const UNDOABLE = new Set(['trail', 'village', 'town', 'bank', 'skip']);

export interface LogLine {
  id: number;
  seat: number;
  text: string;
}

export interface TableConfig {
  isPaused: () => boolean;
  onStatus: (inProgress: string | null) => void;
  onNewGame: () => void;
  /** Show what a move did before the position settles. */
  animate: (result: MoveResult, move: Move) => Promise<void>;
}

export class Table {
  state: GameState | null = $state(null);
  busy = $state(false);
  thinking = $state(false);
  history: GameState[] = $state([]);
  hinted: Move | null = $state(null);
  helpers: Helpers | null = $state(null);
  log: LogLine[] = $state([]);
  banner: { id: number; text: string; color: string } | null = $state(null);
  toast: { id: number; text: string } | null = $state(null);
  settingsOpen = $state(false);
  rulesOpen = $state(false);
  gameStickers: EarnedSticker[] = $state([]);

  /** The strongest rival: what the status line, the stats and the stickers go by. */
  readonly opponent: Opponent;
  /** The computer seats (seat 1 first), each an animal level wearing a style. */
  readonly rivals: Rival[];
  readonly names: string[];
  readonly faces: string[];
  readonly nextUp: Opponent | null;
  readonly sleep: (ms: number) => Promise<void>;

  private gameId = 0;
  private logId = 0;

  constructor(private readonly config: TableConfig) {
    const count = settings.opponents;
    this.rivals = settings.mixed
      ? settings.rivals.slice(0, count)
      : Array.from({ length: count }, () => ({ level: settings.level, style: settings.style }));
    const looks = this.rivals.map((rival) => opponentByLevel(OPPONENTS, rival.level));
    const ladderIndex = (o: Opponent) => OPPONENTS.findIndex((x) => x.level === o.level);
    this.opponent = looks.reduce((top, o) => (ladderIndex(o) > ladderIndex(top) ? o : top));
    const you = seatLook(0, 'You');
    this.names = [you.name, ...this.rivalNames(looks)];
    this.faces = [you.face, ...looks.map((o) => o.face)];
    // "Next opponent" only makes sense when the whole table is one animal.
    this.nextUp = settings.mixed ? null : nextOpponent(OPPONENTS, settings.level);
    this.sleep = pausableSleep(() => config.isPaused() || this.settingsOpen || this.rulesOpen);
  }

  /** "Lion", "Lion 🏗️" for a styled one, and II / III for a repeat of the same. */
  private rivalNames(looks: Opponent[]): string[] {
    const seen = new Map<string, number>();
    return this.rivals.map((rival, i) => {
      const style = styleByKey(rival.style);
      const base = rival.style === 'balanced' ? looks[i].name : `${looks[i].name} ${style.icon}`;
      const times = (seen.get(base) ?? 0) + 1;
      seen.set(base, times);
      return times === 1 ? base : `${base} ${'I'.repeat(times)}`;
    });
  }

  /** The level key the server wants for a computer seat. */
  private levelOf(seat: number): string {
    const rival = this.rivals[seat - 1] ?? this.rivals[0];
    return levelKey(rival.level, rival.style);
  }

  get seats(): number {
    return this.state?.players ?? settings.opponents + 1;
  }

  get humanTurn(): boolean {
    return !!this.state && !this.state.is_over && this.state.to_move === 0;
  }

  /** Can the human tap things right now? */
  get canAct(): boolean {
    return this.humanTurn && !this.busy;
  }

  who(seat: number): string {
    return seat === 0 ? 'You' : `${this.faces[seat]} ${this.names[seat]}`;
  }

  /** Is this move in the list the server sent? (offers and discards aren't listed) */
  allows(move: Move): boolean {
    return !!this.state?.legal_moves.some((m) => JSON.stringify(m) === JSON.stringify(move));
  }

  // ------------------------------------------------------------------ flow

  async start() {
    this.gameId += 1;
    this.busy = this.thinking = false;
    this.hinted = this.helpers = null;
    this.history = [];
    this.log = [];
    this.gameStickers = [];
    const seats = settings.opponents + 1;
    const first =
      settings.starter === 'me' ? 0 : settings.starter === 'them' ? 1 : Math.floor(Math.random() * seats);
    this.state = await api.newGame({ opponents: settings.opponents, shape: settings.shape, first_player: first });
    this.config.onStatus(
      settings.mixed ? 'vs a mixed table' : `vs ${this.opponent.face} ${this.names[1]} x${settings.opponents}`,
    );
    this.say(first, `${this.who(first)} ${first === 0 ? 'place' : 'places'} first. Settle the island!`);
    await this.next(this.gameId);
  }

  /** The human chose a move. */
  async pick(move: Move) {
    if (!this.state || !this.canAct) return;
    if (UNDOABLE.has(move[0] as string)) this.history = [...this.history, this.state];
    else this.history = [];
    await this.play(move, this.gameId);
  }

  private async play(move: Move, id: number) {
    if (!this.state) return;
    this.busy = true;
    this.hinted = null;
    let result: MoveResult;
    try {
      result = await api.move(this.state, move);
    } catch {
      this.busy = false;
      this.showToast("That move isn't allowed right now.");
      return;
    }
    if (id !== this.gameId) return;
    this.describe(result);
    await this.sleep(0);
    await this.config.animate(result, move);
    if (id !== this.gameId) return;
    const turnPassed = result.state.current !== this.state.current && result.state.current === 0;
    this.state = result.state;
    this.earnFor(result);
    this.busy = false;
    if (turnPassed) this.announceYourTurn();
    await this.next(id);
  }

  /** After a move: the end, the computer's move, or wait for the human. */
  private async next(id: number) {
    const state = this.state;
    if (!state || id !== this.gameId) return;
    if (state.is_over) return this.finish(state);
    if (state.to_move !== 0) {
      this.history = [];
      return this.computerMove(id);
    }
    this.helpers = await api.helpers(state).catch(() => null);
  }

  private async computerMove(id: number) {
    if (!this.state) return;
    this.busy = this.thinking = true;
    // Answers to an offer come quickly, one after another; setup moves a little slower.
    const phase = this.state.phase;
    const pace = phase === 'answer' ? 0.4 : phase.startsWith('setup') ? 1.4 : 1;
    const pause = COMPUTER_PAUSE_MS[settings.speed] * pace;
    const [move] = await Promise.all([api.computer(this.state, this.levelOf(this.state.to_move)), this.sleep(pause)]);
    this.thinking = false;
    if (id !== this.gameId) return;
    await this.play(move, id);
  }

  async hint() {
    if (!this.state || !this.canAct) return;
    this.busy = true;
    try {
      this.hinted = await api.hint(this.state);
    } catch {
      this.showToast("Couldn't get a hint just now.");
    } finally {
      this.busy = false; // never leave the screen locked
    }
  }

  undo() {
    if (this.busy || this.history.length === 0) return;
    this.state = this.history[this.history.length - 1];
    this.history = this.history.slice(0, -1);
    this.hinted = null;
    this.say(0, 'You took that back.');
  }

  playNextOpponent() {
    if (!this.nextUp) return;
    settings.level = this.nextUp.level;
    rememberLevel(players.seats[0], 'saltwind', this.nextUp.level);
    saveSettings();
    this.config.onNewGame();
  }

  toggleSound() {
    settings.muted = !settings.muted;
    sound.setMuted(settings.muted);
    saveSettings();
  }

  // ------------------------------------------------------------------ the log

  private say(seat: number, text: string) {
    this.logId += 1;
    this.log = [{ id: this.logId, seat, text }, ...this.log].slice(0, 60);
  }

  /** One line (or a few) for the log: what a move did, as the human may know it. */
  private describe(result: MoveResult) {
    const seat = result.mover;
    const name = this.who(seat);
    const s = seat === 0 ? '' : 's';
    if (result.dice) {
      const roll = result.dice[0] + result.dice[1];
      const gains = Object.entries(result.gains ?? {})
        .map(([p, hand]) => `${this.who(Number(p))} +${handText(hand)}`)
        .join(', ');
      this.say(seat, `${name} roll${s} ${roll}${result.storm ? ': the storm! ⛈️' : gains ? `: ${gains}` : ': nothing pays'}`);
      const owing = (result.owed ?? []).flatMap((n, p) => (n ? [`${this.who(p)} ${n}`] : []));
      if (owing.length) this.say(seat, `Too many cards: ${owing.join(', ')} to throw away.`);
    } else if (result.built) {
      const gains = result.gains?.[String(seat)];
      const what = { trail: 'a trail 🛤️', village: 'a village 🛖', town: 'a town 🏰' }[result.built];
      this.say(seat, `${name} build${s} ${what}${gains ? `, collecting ${handText(gains)}` : ''}`);
    } else if (result.bought) {
      this.say(seat, seat === 0 ? `You buy a chart: ${this.chartLabel(result.bought)}` : `${name} buys a chart 📜`);
    } else if (result.storm_to !== undefined) {
      this.describeStorm(result, name);
    } else if (result.played) {
      this.describePlay(result, name, s);
    } else if (result.bank) {
      const [give, count, get] = result.bank;
      this.say(seat, `${name} trade${s} ${count}${RESOURCES[give].icon} with the bank for 1${RESOURCES[get].icon}`);
    } else if (result.offer) {
      this.say(seat, `${name} offer${s} ${handText(result.offer[0])} for ${handText(result.offer[1])}`);
    } else if (result.answer !== undefined && result.answer !== 0 && result.yes) {
      // Only the yeses: the seats show every answer while the offer is open.
      this.say(result.answer, `${this.who(result.answer)}: yes 👍`);
    } else if (result.traded_with !== undefined) {
      const partner = this.who(result.traded_with);
      this.say(seat, `${name} trade${s} ${handText(result.gave ?? [])} with ${partner} for ${handText(result.got ?? [])} 🤝`);
    } else if (result.cancelled) {
      this.say(seat, `${name} call${s} off the trade`);
    } else if (result.discarded) {
      const [p, hand] = Object.entries(result.discarded)[0];
      const thrown = Number(p) === 0 ? handText(hand) : `${total(hand)} cards`;
      this.say(Number(p), `${this.who(Number(p))} throw${Number(p) === 0 ? '' : 's'} away ${thrown}`);
    }
  }

  private describeStorm(result: MoveResult, name: string) {
    const terrain = this.state?.hexes[result.storm_to ?? 0]?.[2] ?? 5;
    const where = terrain === 5 ? 'the lagoon' : RESOURCES[terrain].land.toLowerCase();
    let text = `${name} sends the storm to the ${where}`;
    if (result.victim !== undefined && result.victim !== -1) {
      const seesCard = result.mover === 0 || result.victim === 0;
      const card = seesCard && result.stolen !== undefined ? ` ${RESOURCES[result.stolen].icon}` : ' a card';
      text += ` and steals${card} from ${this.who(result.victim)}`;
    }
    this.say(result.mover, text);
  }

  private describePlay(result: MoveResult, name: string, s: string) {
    const chart = CHARTS.find((c) => c.key === result.played);
    let text = `${name} play${s} ${chart?.icon} ${chart?.name}`;
    if (result.gains) text += `: ${handText(Object.values(result.gains)[0])}`;
    if (result.taken && result.resource !== undefined) {
      const count = Object.values(result.taken).reduce((a, b) => a + b, 0);
      text += `: ${count} ${RESOURCES[result.resource].icon} from the table`;
    }
    this.say(result.mover, text);
  }

  private chartLabel(key: string): string {
    const chart = CHARTS.find((c) => c.key === key);
    return chart ? `${chart.icon} ${chart.name}` : key;
  }

  // ------------------------------------------------------------------ banners, stickers, the end

  private announceYourTurn() {
    if (!settings.turnBanner) return;
    const banner = { id: Date.now(), text: 'Your turn! 🎲', color: SEAT_COLORS[0] };
    this.banner = banner;
    setTimeout(() => {
      if (this.banner?.id === banner.id) this.banner = null;
    }, 1500);
  }

  showToast(text: string) {
    const toast = { id: Date.now(), text };
    this.toast = toast;
    setTimeout(() => {
      if (this.toast?.id === toast.id) this.toast = null;
    }, 2200);
  }

  private earnFor(result: MoveResult) {
    const state = result.state;
    if (result.mover !== 0) return;
    if (result.built === 'town') this.earn('first-town');
    if (result.traded_with !== undefined) this.earn('deal');
    if (result.taken && Object.values(result.taken).reduce((a, b) => a + b, 0) >= 4) this.earn('embargo');
    if (state.trail_holder === 0) this.earn('long-trail');
    if (state.fleet_holder === 0) this.earn('fleet');
  }

  private earn(key: string, quietly = false) {
    const owner = players.seats[0] ?? 'guest';
    const sticker = STICKERS.award(key, owner);
    if (!sticker) return;
    this.gameStickers = [...this.gameStickers, { ...sticker, by: this.faces[0] }];
    if (!quietly && settings.funEffects) {
      sound.sticker();
      this.showToast(`${sticker.face} New sticker: ${sticker.name}!`);
    }
  }

  private finish(state: GameState) {
    this.config.onStatus(null);
    const youWon = state.winner === 0;
    // Stats count two seats: you, and "the computer" at this level (any rival's win is its win).
    recordGame({ game: 'saltwind', owners: [players.seats[0], null], vsComputer: true, level: this.opponent.level,
      winner: youWon ? 0 : 1 });
    if (youWon) {
      if (!settings.mixed) this.earn(`beat-${settings.level}`, true);
      const towns = state.owner.filter((owner, v) => owner === 0 && state.town[v]).length;
      if (towns === 4) this.earn('ten-towns', true);
      sound.win();
    } else {
      sound.lose();
    }
    this.say(state.winner ?? 0, `${this.who(state.winner ?? 0)} ${youWon ? 'win' : 'wins'} with ${state.points[state.winner ?? 0]} points!`);
  }
}
