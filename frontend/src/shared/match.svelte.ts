// One game being played: whose turn, the computer's turns, undo, hints, the
// turn banner, speech bubbles, effects, stickers, and the end of the game.
//
// This is the "model" half of a game screen, the same for every game. The
// game's own component is the "view": it draws the board, turns clicks into
// moves, and animates what a move did (the `animate` hook below).

import type { Effect } from './Effects.svelte';
import { EFFECT_MS } from './Effects.svelte';
import { type Opponent, nextOpponent, opponentByLevel } from './opponents';
import { pausableSleep } from './pacing';
import { PLAYER_COLORS, REACTIONS, randomLine, type ReactionKind } from './players';
import { ownerOf, players, rememberLevel, seatLook } from './profiles.svelte';
import type { Speed } from './settings.svelte';
import * as sound from './sound';
import { recordGame } from './stats.svelte';
import type { Sticker, StickerBook } from './stickers.svelte';

export type Player = 0 | 1;

/** What every game's position JSON has (each game adds its own fields). */
export interface BaseState {
  to_move: Player;
  is_over: boolean;
  winner: Player | -1 | null;
}

/** The shared API shape (shared/api.ts). */
interface GameApi<State, Move, Moved> {
  newGame: (options: Record<string, unknown>) => Promise<State>;
  move: (state: State, move: Move) => Promise<Moved>;
  computer: (state: State, level: string) => Promise<Move>;
  hint: (state: State) => Promise<Move>;
}

export interface MatchSettings {
  players: 1 | 2;
  level: string;
  starter: 'me' | 'them' | 'random';
  speed: Speed;
  muted: boolean;
  funEffects: boolean;
  turnBanner: boolean; // the big "whose turn" sign when the turn changes hands
}

/** A sticker earned this game, and the face of who earned it. */
export interface EarnedSticker extends Sticker {
  by: string;
}

/** An effect before it gets an id. */
type EffectInput = Effect extends infer E ? (E extends { id: number } ? Omit<E, 'id'> : never) : never;

export interface MatchConfig<State extends BaseState, Move, Moved extends { state: State }> {
  game: string; // the game's key, for stats and each player's last opponent
  api: GameApi<State, Move, Moved>;
  settings: MatchSettings;
  save: () => void;
  opponents: Opponent[];
  book: StickerBook;
  /** The game's options for a new game (first_player is added here). */
  newGameOptions: () => Record<string, unknown>;
  /** Show what a move did, step by step. Return early if `isCurrent()` turns false. */
  animate: (moved: Moved, move: Move, mover: Player, isCurrent: () => boolean) => Promise<void>;
  /** A new game is starting: reset the game's own bookkeeping. */
  onStart?: () => void;
  /** A new position has settled (after a move, an undo, a new game). */
  onPosition?: (state: State) => void;
  /** It is a human's turn: a good moment to fetch helpers. */
  onHumanTurn?: (state: State) => void;
  /**
   * Can a move be taken back? A move that can't (a dice roll: undo would let a
   * child roll again until the dice are kind) clears the undo history, whoever
   * plays it. Every move can be undone if this is left out.
   */
  undoable?: (move: Move) => boolean;
  /** Game-specific stickers for a human winner (the "beat X" sticker is handled here). */
  endStickers?: (state: State, winner: Player) => string[];
  /** The browser's hold signal: menu open (from the session). */
  isPaused: () => boolean;
  onStatus: (inProgress: string | null) => void;
  onNewGame: () => void;
}

export class Match<State extends BaseState, Move, Moved extends { state: State }> {
  // ---- what the screen shows
  state: State | null = $state(null);
  busy = $state(false); // a move is being played or animated: ignore clicks
  thinking = $state(false); // the computer is choosing
  history: State[] = $state([]); // positions before each human move, for undo
  hinted: Move | null = $state(null);
  lastMove: Move | null = $state(null); // the move just played, by either side (cleared by undo)
  banner: { id: number; text: string; color: string } | null = $state(null);
  toast: { id: number; text: string } | null = $state(null);
  reaction: { id: number; text: string } | null = $state(null);
  effect: Effect | null = $state(null);
  shaking = $state(false);
  settingsOpen = $state(false);
  rulesOpen = $state(false);
  gameStickers: EarnedSticker[] = $state([]);

  // ---- fixed for the whole game (changing them starts a new game)
  readonly vsComputer: boolean;
  readonly opponent: Opponent;
  readonly names: [string, string];
  readonly faces: [string, string];
  /** Each seat's player id (null: a guest, or the computer), for stats. */
  readonly owners: [string | null, string | null];
  /** Each seat's sticker book owner. */
  readonly stickerOwners: [string, string];
  readonly nextUp: Opponent | null;

  /** Every pause in an animation goes through this: it holds while the menu or settings are open. */
  readonly sleep: (ms: number) => Promise<void>;

  private gameId = 0; // bumps on restart/undo so a running animation knows to stop
  private lastAnnounced = -1;
  private effectCounter = 0;

  constructor(private readonly config: MatchConfig<State, Move, Moved>) {
    const { settings, opponents } = config;
    this.vsComputer = settings.players === 1;
    this.opponent = opponentByLevel(opponents, settings.level);
    const bottom = seatLook(0, this.vsComputer ? 'You' : 'Player 1');
    const top = this.vsComputer ? { name: this.opponent.name, face: this.opponent.face } : seatLook(1, 'Player 2');
    this.names = [bottom.name, top.name];
    this.faces = [bottom.face, top.face];
    this.owners = [players.seats[0], this.vsComputer ? null : players.seats[1]];
    this.stickerOwners = [ownerOf(0), ownerOf(1)];
    this.nextUp = this.vsComputer ? nextOpponent(opponents, settings.level) : null;
    this.sleep = pausableSleep(() => config.isPaused() || this.settingsOpen || this.rulesOpen);
  }

  // ------------------------------------------------------------------ questions

  get humanTurn(): boolean {
    return !!this.state && !this.state.is_over && this.isHuman(this.state.to_move);
  }

  /** Whose turn it is, or null once the game is over. */
  get activePlayer(): Player | null {
    return this.state && !this.state.is_over ? this.state.to_move : null;
  }

  isHuman(player: number): boolean {
    return !this.vsComputer || player === 0;
  }

  // ------------------------------------------------------------------ game flow

  async start() {
    this.gameId += 1;
    this.busy = this.thinking = false;
    this.hinted = this.effect = this.lastMove = null;
    this.history = [];
    this.gameStickers = [];
    this.lastAnnounced = -1;
    this.config.onStart?.();
    const { settings } = this.config;
    const first: Player =
      settings.starter === 'random' ? (Math.random() < 0.5 ? 0 : 1) : settings.starter === 'me' ? 0 : 1;
    const state = await this.config.api.newGame({ ...this.config.newGameOptions(), first_player: first });
    this.state = state;
    this.config.onStatus(this.vsComputer ? `vs ${this.opponent.face} ${this.opponent.name}` : this.names.join(' vs '));
    this.config.onPosition?.(state);
    await this.afterMove(this.gameId, `${this.names[first]} goes first!`);
  }

  /** A human picked a move. */
  async pick(move: Move) {
    if (!this.state || this.busy || !this.humanTurn) return;
    this.history = [...this.history, this.state];
    await this.play(move, this.gameId);
  }

  private async play(move: Move, id: number) {
    if (!this.state) return;
    this.busy = true;
    this.hinted = null;
    if (this.config.undoable && !this.config.undoable(move)) this.history = [];
    const mover = this.state.to_move;
    const moved = await this.config.api.move(this.state, move);
    const isCurrent = () => id === this.gameId;
    if (!isCurrent()) return;
    await this.sleep(0); // don't start moving pieces while the game is paused
    await this.config.animate(moved, move, mover, isCurrent);
    if (!isCurrent()) return;
    this.state = moved.state;
    this.lastMove = move;
    this.config.onPosition?.(moved.state);
    this.busy = false;
    await this.afterMove(id);
  }

  private async afterMove(id: number, announcement?: string) {
    const state = this.state;
    if (!state) return;
    if (state.is_over) return this.finish(state);
    this.announceTurn(announcement);
    if (!this.isHuman(state.to_move)) await this.computerTurn(id);
    else this.config.onHumanTurn?.(state);
  }

  private async computerTurn(id: number) {
    if (!this.state) return;
    this.busy = this.thinking = true;
    const [move] = await Promise.all([this.config.api.computer(this.state, this.config.settings.level), this.sleep(1100)]);
    this.thinking = false;
    if (id !== this.gameId) return;
    await this.play(move, id);
  }

  async hint() {
    if (!this.state || !this.humanTurn || this.busy) return;
    this.busy = true;
    this.hinted = await this.config.api.hint(this.state);
    this.busy = false;
  }

  undo() {
    if (this.busy || this.history.length === 0) return;
    this.gameId += 1;
    const state = this.history[this.history.length - 1];
    this.history = this.history.slice(0, -1);
    this.state = state;
    this.hinted = this.lastMove = null;
    this.lastAnnounced = state.to_move;
    this.config.onPosition?.(state);
    this.config.onHumanTurn?.(state);
  }

  /** After a win, one tap moves up the ladder. */
  playNextOpponent() {
    if (!this.nextUp) return;
    this.config.settings.level = this.nextUp.level;
    rememberLevel(this.owners[0], this.config.game, this.nextUp.level);
    this.config.save();
    this.config.onNewGame();
  }

  toggleSound() {
    const { settings } = this.config;
    settings.muted = !settings.muted;
    sound.setMuted(settings.muted);
    this.config.save();
  }

  // ------------------------------------------------------------------ the end

  private async finish(state: State) {
    this.busy = true; // hold the result card until the stickers are counted
    this.config.onStatus(null);
    const winner = state.winner ?? -1;
    const humanWon = winner !== -1 && this.isHuman(winner);
    recordGame({
      game: this.config.game,
      owners: this.owners,
      vsComputer: this.vsComputer,
      level: this.config.settings.level,
      winner,
    });
    if (humanWon && this.vsComputer) this.earn(`beat-${this.config.settings.level}`, 0, false);
    if (!this.vsComputer) for (const seat of [0, 1] as const) this.earn('two-player', seat, false);
    if (humanWon) for (const key of this.config.endStickers?.(state, winner) ?? []) this.earn(key, winner, false);
    if (humanWon) sound.win();
    else if (winner !== -1) sound.lose();
    this.busy = false;
  }

  get resultTitle(): string {
    const winner = this.state?.winner;
    if (winner === -1) return "It's a tie! 🤝";
    if (this.vsComputer) return winner === 0 ? 'You win!' : `${this.opponent.face} ${this.opponent.name} wins this time`;
    return `${this.names[winner ?? 0]} wins!`;
  }

  get resultCheer(): string {
    const winner = this.state?.winner;
    if (winner === -1) return 'Nobody loses. Play again?';
    if (this.vsComputer && winner === 1) return 'Good try! Want a rematch? 💪';
    return 'Amazing playing! 🎉';
  }

  /** Confetti and a trophy: any 2-player win, or beating the computer. */
  get celebrate(): boolean {
    const winner = this.state?.winner;
    return winner !== -1 && winner !== null && winner !== undefined && this.isHuman(winner);
  }

  // ------------------------------------------------------------------ fun

  /** Play an effect and wait for it to finish. */
  async showEffect(input: EffectInput) {
    this.effectCounter += 1;
    const id = this.effectCounter;
    this.effect = { ...input, id } as Effect;
    await this.sleep(EFFECT_MS[input.kind]);
    if (this.effect?.id === id) this.effect = null;
  }

  /**
   * Award a sticker to the player in a seat (never the computer); celebrate it
   * now (mid-game) or quietly (end of game, shown on the card).
   */
  async earn(key: string, seat: Player, celebrate = true) {
    if (!this.isHuman(seat)) return;
    const sticker = this.config.book.award(key, this.stickerOwners[seat]);
    if (!sticker) return;
    this.gameStickers = [...this.gameStickers, { ...sticker, by: this.faces[seat] }];
    if (celebrate && this.config.settings.funEffects) {
      sound.sticker();
      await this.showEffect({ kind: 'sticker', sticker });
    }
  }

  /** The computer opponent's speech bubble. */
  react(kind: ReactionKind) {
    if (!this.vsComputer || !this.config.settings.funEffects) return;
    const reaction = { id: Date.now(), text: randomLine(REACTIONS[kind]) };
    this.reaction = reaction;
    setTimeout(() => {
      if (this.reaction?.id === reaction.id) this.reaction = null;
    }, 2800);
  }

  showToast(text: string) {
    const toast = { id: Date.now(), text };
    this.toast = toast;
    setTimeout(() => {
      if (this.toast?.id === toast.id) this.toast = null;
    }, 2200);
  }

  shake() {
    this.shaking = true;
    setTimeout(() => (this.shaking = false), 600);
  }

  /** Big "whose turn" banner whenever the turn changes hands. */
  private announceTurn(text?: string) {
    if (!this.state || this.state.to_move === this.lastAnnounced) return;
    const player = this.state.to_move;
    this.lastAnnounced = player;
    if (!this.config.settings.turnBanner) return;
    const fallback = this.vsComputer
      ? player === 0 ? 'Your turn!' : `${this.opponent.face} ${this.opponent.name}'s turn`
      : `${this.names[player]}'s turn!`;
    const banner = { id: Date.now(), text: text ?? fallback, color: PLAYER_COLORS[player] };
    this.banner = banner;
    setTimeout(() => {
      if (this.banner?.id === banner.id) this.banner = null;
    }, 1900);
  }
}
