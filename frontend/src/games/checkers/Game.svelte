<script lang="ts">
  import Rules from './Rules.svelte';
  import { onMount } from 'svelte';
  import { EFFECT_MS, STEAL_TIMING } from '../../shared/Effects.svelte';
  import GameScreen from '../../shared/GameScreen.svelte';
  import { centreOf } from '../../shared/geometry';
  import { Match, type Player } from '../../shared/match.svelte';
  import PiecePicker from '../../shared/PiecePicker.svelte';
  import { piecesByKey } from '../../shared/pieces';
  import { PLAYER_COLORS } from '../../shared/players';
  import type { GameProps } from '../../shared/Session.svelte';
  import { STEP_DELAY_MS } from '../../shared/settings.svelte';
  import * as sound from '../../shared/sound';
  import { api, type GameState, type Helpers, type Move, type MoveResult } from './api';
  import Board from './Board.svelte';
  import BoardPicker from './BoardPicker.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import { HELPERS, saveSettings, settings } from './settings.svelte';
  import { boardByKey, randomCaptureCharacter } from './themes';

  // Checkers' screen: picking a piece and its path, hopping, captures, crowns.
  // Turns, the computer, undo, stickers and the result card come from Match.
  let { paused, onmenu, onstatus, onnewgame }: GameProps = $props();

  const PIECES_EACH = 12;

  let boardArea: HTMLElement | undefined = $state();
  let shown: number[] = $state(Array(64).fill(0)); // the board, hop by hop during an animation
  let lit: number | null = $state(null);
  let fading: Set<number> = $state(new Set());
  let trail: number[] = $state([]); // the move being chosen: [piece, landing, landing...]
  let helpers = $state<Helpers | null>(null);
  let positionId = 0;
  let worstLead = [0, 0]; // how far behind in pieces each player has been (negative)

  const match = new Match<GameState, Move, MoveResult>({
    game: 'checkers',
    api,
    settings,
    save: saveSettings,
    opponents: OPPONENTS,
    book: STICKERS,
    newGameOptions: () => ({ must_jump: settings.mustJump }),
    animate,
    onStart: () => (worstLead = [0, 0]),
    onPosition: (state) => {
      shown = [...state.board];
      lit = null;
      fading = new Set();
      trail = [];
      helpers = null;
      positionId += 1;
      trackLeads(state.board);
    },
    onHumanTurn: refreshHelpers,
    endStickers,
    isPaused: () => paused,
    onStatus: (inProgress) => onstatus(inProgress),
    onNewGame: () => onnewgame(),
  });

  let theme = $derived(boardByKey(settings.board));
  let pieces = $derived(piecesByKey(settings.pieces));
  let canAct = $derived(match.humanTurn && !match.busy);
  let legal: Move[] = $derived(canAct && match.state ? match.state.legal_moves : []);

  // Choosing a move one square at a time: the legal moves that start with the
  // squares tapped so far, and the squares that could come next.
  let candidates = $derived(legal.filter((move) => trail.every((square, i) => move[i] === square)));
  let movable = $derived(new Set<number>(trail.length ? [] : legal.map((move) => move[0])));
  let targets = $derived(
    new Set<number>(trail.length ? candidates.filter((m) => m.length > trail.length).map((m) => m[trail.length]) : []),
  );
  let jumpers = $derived(new Set(settings.showJumps && canAct && helpers ? helpers.jumps.map((m) => m[0]) : []));
  let danger = $derived(new Set(settings.showDanger && canAct && helpers ? helpers.danger : []));
  // Hidden while a piece is hopping (`lit`), so it never marks a half-finished move.
  let lastMove = $derived(settings.showLastMove && lit === null ? (match.lastMove ?? []) : []);

  let scores = $derived([capturedBy(0, shown), capturedBy(1, shown)] as [number, number]);

  let yourTurnText = $derived.by(() => {
    if (trail.length > 1) return 'Keep jumping! 💥';
    if (trail.length === 1) return 'Now tap where it goes 👇';
    const mustJump = match.state?.must_jump && legal.some((m) => isJump(m));
    if (mustJump) return 'You have to jump! 💥';
    const mover = match.state?.to_move ?? 0;
    return match.vsComputer ? 'Your turn! Tap a glowing piece 👆' : `${match.names[mover]}, your turn! 👆`;
  });

  /** A tap on the board: pick up a piece, or take the next step of its move. */
  function onsquare(square: number) {
    if (!canAct) return;
    if (targets.has(square)) {
      const path = [...trail, square];
      const complete = candidates.find((m) => m.length === path.length && m.every((s, i) => s === path[i]));
      if (complete) {
        trail = [];
        match.pick(complete);
      } else {
        trail = path; // a multi-jump: keep going
      }
    } else if (legal.some((move) => move[0] === square)) {
      trail = [square];
    } else {
      trail = [];
    }
  }

  // ---------------------------------------------------------------- animation

  /** The piece hops along its path; then captures and a crown are celebrated. */
  async function animate(result: MoveResult, move: Move, mover: Player, isCurrent: () => boolean) {
    const delay = STEP_DELAY_MS[settings.speed] * 1.5;
    const piece = shown[move[0]];
    lit = move[0];
    await match.sleep(delay);
    for (let i = 1; i < move.length; i++) {
      if (!isCurrent()) return;
      const [from, to] = [move[i - 1], move[i]];
      shown[from] = 0;
      shown[to] = piece;
      lit = to;
      if (isJump([from, to])) jumpOver((from + to) / 2);
      else sound.plink(i);
      await match.sleep(delay);
    }
    if (result.captured.length) await celebrateCapture(result, mover);
    if (result.crowned) await celebrateCrown(move[move.length - 1], piece, mover);
    if (kingCount(result.state.board, mover) >= 3) await match.earn('three-kings', mover);
  }

  /** A hop over a piece: it waits, wobbling, for the thief (or just vanishes). */
  function jumpOver(square: number) {
    if (settings.funEffects) {
      fading = new Set([...fading, square]);
      sound.plink(5);
    } else {
      shown[square] = 0;
      sound.capture();
    }
  }

  async function celebrateCapture(result: MoveResult, mover: Player) {
    const count = result.captured.length;
    if (settings.funEffects) {
      // The thief lands on the last jumped piece, chomps every jumped piece, and
      // carries them to the capturing player's name tag.
      const character = randomCaptureCharacter(settings.board);
      const running = match.showEffect({
        kind: 'steal', face: character.face, word: character.word, entry: character.entry,
        rocks: count, color: PLAYER_COLORS[mover],
        target: centreOf(boardArea, `[data-slot="${result.captured[count - 1]}"]`),
        store: centreOf(boardArea, `[data-seat="${mover}"]`),
      });
      await match.sleep(EFFECT_MS.steal * STEAL_TIMING.grab);
      sound.chomp();
      for (const square of result.captured) shown[square] = 0;
      fading = new Set();
      if (count >= 2) match.shake();
      await running;
    } else {
      match.showToast(count > 1 ? `${count} pieces! 💥` : 'Gotcha! 💥');
    }
    match.react(mover === 0 ? 'youCapture' : 'theyCapture');
    await match.earn('first-capture', mover);
    if (count >= 2) await match.earn('double-jump', mover);
    if (count >= 3) await match.earn('triple-jump', mover);
  }

  async function celebrateCrown(square: number, piece: number, mover: Player) {
    shown[square] = piece * 2; // man -> king
    if (settings.funEffects) {
      sound.whoosh();
      await match.showEffect({ kind: 'crown', at: centreOf(boardArea, `[data-slot="${square}"]`), color: PLAYER_COLORS[mover] });
    } else {
      sound.freeTurn();
      match.showToast('King me! 👑');
    }
    match.react(mover === 0 ? 'youCrown' : 'theyCrown');
    await match.earn('first-king', mover);
  }

  // ---------------------------------------------------------------- counting

  const isJump = (move: Move) => Math.abs(Math.floor(move[1] / 8) - Math.floor(move[0] / 8)) === 2;
  const piecesOf = (player: Player, board: number[]) => board.filter((p) => (player === 0 ? p > 0 : p < 0)).length;
  const kingCount = (board: number[], player: Player) => board.filter((p) => p === (player === 0 ? 2 : -2)).length;

  /** Pieces a player has taken: the other side's missing pieces. */
  function capturedBy(player: Player, board: number[]): number {
    if (board.every((p) => p === 0)) return 0;
    return PIECES_EACH - piecesOf(player === 0 ? 1 : 0, board);
  }

  function trackLeads(board: number[]) {
    const lead0 = piecesOf(0, board) - piecesOf(1, board);
    worstLead = [Math.min(worstLead[0], lead0), Math.min(worstLead[1], -lead0)];
  }

  /** Checkers' own end-of-game stickers. */
  function endStickers(state: GameState, winner: Player): string[] {
    const keys: string[] = [];
    if (piecesOf(winner, state.board) === PIECES_EACH) keys.push('flawless');
    if (worstLead[winner] <= -3) keys.push('comeback');
    return keys;
  }

  async function refreshHelpers(state: GameState) {
    const forPosition = positionId;
    const result = await api.helpers(state);
    if (forPosition === positionId) helpers = result;
  }

  onMount(() => {
    sound.setMuted(settings.muted);
    match.start();
  });
</script>

<GameScreen
  {match}
  background={theme.page}
  {scores}
  {yourTurnText}
  title="Checkers"
  {Rules}
  {settings}
  save={saveSettings}
  helpers={HELPERS}
  settingsNote="Want a different opponent, or must-jump on or off? Go to 🏠 Menu. Your game will wait for you there."
  {onmenu}
>
  <div bind:this={boardArea}>
    <Board
      board={shown} {theme} {pieces} {movable} selected={trail[0] ?? null} {targets} {trail}
      hinted={match.hinted ?? []} {jumpers} {danger} {fading} {lit} {lastMove} showArrows={settings.showArrows}
      {onsquare}
    />
  </div>

  {#snippet settingsSections()}
    <section>
      <h3>Board</h3>
      <BoardPicker />
    </section>
    <section>
      <h3>Pieces</h3>
      <PiecePicker {settings} save={saveSettings} />
    </section>
  {/snippet}
</GameScreen>
