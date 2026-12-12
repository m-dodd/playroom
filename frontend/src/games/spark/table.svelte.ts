// One game of Spark Valley: whose move, the computer players, undo, hints, the
// log, and the end of the game.
//
// Like Saltwind it has up to four seats and many small moves a turn, so it has
// its own loop instead of the shared Match: the server keeps no game, the
// browser sends the whole position with every move, and the screen animates
// what each move did. Seat 0 is the human; the rest are the computer.

import { type Opponent, nextOpponent, opponentByLevel } from '../../shared/opponents';
import { pausableSleep } from '../../shared/pacing';
import { players, rememberLevel, seatLook } from '../../shared/profiles.svelte';
import * as sound from '../../shared/sound';
import { recordGame } from '../../shared/stats.svelte';
import type { EarnedSticker } from '../../shared/match.svelte';
import { api, type GameState, type Helpers, type Move, type MoveResult } from './api';
import { fuelLook, fuelText, SEAT_COLORS } from './look';
import { OPPONENTS, STICKERS } from './opponents.svelte';
import { saveSettings, settings } from './settings.svelte';

/** Pause before each computer move, by speed. Quick bids and folds get less. */
const COMPUTER_PAUSE_MS = { slow: 1200, normal: 750, fast: 280 } as const;
const QUICK_MOVES = new Set(['bid', 'fold', 'done']);

// Moves undo can take back: they change nothing but your own money, fuel and towns.
const UNDOABLE = new Set(['buy', 'city']);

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

  readonly opponent: Opponent;
  readonly names: string[];
  readonly faces: string[];
  readonly nextUp: Opponent | null;
  readonly sleep: (ms: number) => Promise<void>;

  private gameId = 0;
  private logId = 0;

  constructor(private readonly config: TableConfig) {
    this.opponent = opponentByLevel(OPPONENTS, settings.level);
    const you = seatLook(0, 'You');
    const animal = this.opponent.name;
    this.names = [you.name, animal, `${animal} II`, `${animal} III`];
    this.faces = [you.face, this.opponent.face, this.opponent.face, this.opponent.face];
    this.nextUp = nextOpponent(OPPONENTS, settings.level);
    this.sleep = pausableSleep(() => config.isPaused() || this.settingsOpen || this.rulesOpen);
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

  /** Is this move in the list the server sent? (bigger bids than listed are fine too) */
  allows(move: Move): boolean {
    if (move[0] === 'bid' && this.state?.station) return (move[1] as number) > this.state.bid && (move[1] as number) <= this.state.money[0];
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
    this.state = await api.newGame({ opponents: settings.opponents, first_player: first });
    this.config.onStatus(`vs ${this.opponent.face} ${this.opponent.name} x${settings.opponents}`);
    this.say(first, `${this.who(first)} ${first === 0 ? 'choose' : 'chooses'} the first station. Light up the valley!`);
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
    const before = this.state;
    this.describe(before, result);
    await this.sleep(0);
    await this.config.animate(result, move);
    if (id !== this.gameId) return;
    this.state = result.state;
    this.earnFor(result);
    this.busy = false;
    if (result.state.to_move === 0 && before.to_move !== 0 && !result.state.is_over) this.announceYourTurn(result.state);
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
    const pause = COMPUTER_PAUSE_MS[settings.speed];
    const [move] = await Promise.all([api.computer(this.state, settings.level), this.sleep(0)]);
    await this.sleep(QUICK_MOVES.has(move[0] as string) ? pause * 0.45 : pause);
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
    rememberLevel(players.seats[0], 'spark', this.nextUp.level);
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

  /** One line (or a few) for the log: what a move did. */
  private describe(before: GameState, result: MoveResult) {
    const seat = result.mover;
    const name = this.who(seat);
    const s = seat === 0 ? '' : 's';
    const after = result.state;
    if (result.picked !== undefined) {
      this.say(seat, `${name} put${seat === 0 ? '' : 's'} station ${result.picked} up for auction (${result.picked} to start)`);
    } else if (result.bid !== undefined) {
      this.say(seat, `${name} bid${seat === 0 ? '' : 's'} ${result.bid}`);
    } else if (result.passed) {
      this.say(seat, `${name} pass${seat === 0 ? '' : 'es'} this round`);
    } else if (result.fuel) {
      const [kind, count, price] = result.fuel;
      this.say(seat, `${name} buy${s} ${count}${fuelLook(kind).icon} for ${price}`);
    } else if (result.built !== undefined) {
      this.say(seat, `${name} wire${s} ${before.valley.names[result.built]} for ${result.cost}`);
    }
    if (before.station && !after.station && before.phase === 'auction') {
      const winner = this.winnerOf(before, after);
      if (winner >= 0) this.say(winner, `${this.who(winner)} win${winner === 0 ? '' : 's'} station ${before.station} for ${before.bid}`);
    }
    if (before.phase === 'auction' && after.phase === 'fuel' && !before.sold_any && !after.sold_any && !before.station) {
      this.say(seat, 'Nobody bought a station: the cheapest is scrapped.');
    }
    if (result.pay_day) this.describePayDay(result);
  }

  /** Who ended up with the station that was up for bidding (the seat whose stations grew). */
  private winnerOf(before: GameState, after: GameState): number {
    for (let seat = 0; seat < before.players; seat++) {
      if (after.stations[seat].includes(before.station) && !before.stations[seat].includes(before.station)) return seat;
    }
    return -1;
  }

  private describePayDay(result: MoveResult) {
    const pay = result.pay_day!;
    const parts = pay.lit.map((lit, seat) => `${this.who(seat)} ${lit} lit (+${pay.income[seat]})`);
    this.say(result.mover, `Pay day! ${parts.join(', ')}`);
    if (pay.new_step) this.say(result.mover, 'Step 2: towns can now hold two companies, and six stations are on sale.');
    if (pay.dropped.length) this.say(result.mover, `Too small to bother with, scrapped: station ${pay.dropped.join(', ')}.`);
    const mine = pay.burned[0];
    if (mine && mine.some(Boolean)) this.say(0, `You burned ${fuelText(mine)}.`);
  }

  // ------------------------------------------------------------------ banners, stickers, the end

  private announceYourTurn(state: GameState) {
    if (!settings.turnBanner) return;
    const what = { auction: 'Pick a station! 🏭', fuel: 'Buy fuel! ⛽', wiring: 'Wire some towns! 🔌', over: '' }[state.phase];
    const banner = { id: Date.now(), text: `Your turn! ${what}`, color: SEAT_COLORS[0] };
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
    if (result.pay_day && result.pay_day.lit[0] >= 5) this.earn('first-light');
    if (state.stations[0].some((n) => n === 13 || n === 18 || n === 22 || n === 27 || n === 33 || n === 44 || n === 50)) this.earn('wind-power');
    if (state.owners.filter((owners) => owners.includes(0)).length >= 10) this.earn('big-grid');
    // Picked and sold at once: nobody could or would bid against the opening price.
    if (result.mover === 0 && result.move[0] === 'pick' && state.station === 0) this.earn('bargain');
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
    recordGame({ game: 'spark', owners: [players.seats[0], null], vsComputer: true, level: settings.level,
      winner: youWon ? 0 : 1 });
    if (youWon) {
      this.earn(`beat-${settings.level}`, true);
      if (state.money[0] >= 200) this.earn('cash-king', true);
      sound.win();
    } else {
      sound.lose();
    }
    const winner = state.winner ?? 0;
    this.say(winner, `${this.who(winner)} ${youWon ? 'win' : 'wins'}, lighting ${state.lit[winner]} towns!`);
  }
}
