<script lang="ts">
  import Rules from './Rules.svelte';
  import { onMount } from 'svelte';
  import { EFFECT_MS } from '../../shared/Effects.svelte';
  import GameScreen from '../../shared/GameScreen.svelte';
  import { centreOf } from '../../shared/geometry';
  import { Match, type Player } from '../../shared/match.svelte';
  import PiecePicker from '../../shared/PiecePicker.svelte';
  import { piecesByKey } from '../../shared/pieces';
  import { PLAYER_COLORS } from '../../shared/players';
  import type { GameProps } from '../../shared/Session.svelte';
  import { STEP_DELAY_MS } from '../../shared/settings.svelte';
  import * as sound from '../../shared/sound';
  import { api, COLS, type GameState, type Helpers, type Move, type MoveResult } from './api';
  import Board from './Board.svelte';
  import BoardPicker from './BoardPicker.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import { HELPERS, saveSettings, settings } from './settings.svelte';
  import { boardByKey } from './themes';

  // Four in a Row's screen: tap a column, the disc drops and bounces; a block
  // or a line of four gets a cheer. Turns, the computer, undo, stickers and
  // the result card come from Match.
  let { paused, onmenu, onstatus, onnewgame }: GameProps = $props();

  let boardArea: HTMLElement | undefined = $state();
  let shown: number[] = $state(Array(42).fill(-1)); // the board, with the falling disc during an animation
  let falling: { cell: number; rows: number } | null = $state(null);
  let line: number[] = $state([]);
  let lastCell: number | null = $state(null);
  let helpers = $state<Helpers | null>(null);
  let positionId = 0;
  let lastLine: number[] = []; // the winning line, for the end-of-game stickers

  const match = new Match<GameState, Move, MoveResult>({
    game: 'four',
    api,
    settings,
    save: saveSettings,
    opponents: OPPONENTS,
    book: STICKERS,
    newGameOptions: () => ({}),
    animate,
    onStart: () => (lastLine = []),
    onPosition: (state) => {
      shown = [...state.board];
      falling = null;
      helpers = null;
      line = state.is_over ? line : [];
      positionId += 1;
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
  let playable = $derived(canAct && match.state ? match.state.legal_moves : []);
  let showHelp = $derived(canAct && helpers !== null);
  let dropMs = $derived(Math.round(STEP_DELAY_MS[settings.speed] * 1.6));
  let shownLast = $derived(settings.showLastMove && falling === null ? lastCell : null);

  let scores = $derived([discsOf(0, shown), discsOf(1, shown)] as [number, number]);

  let yourTurnText = $derived.by(() => {
    if (settings.showWins && showHelp && helpers!.wins.length) return 'You can make four! ⭐';
    if (settings.showBlocks && showHelp && helpers!.blocks.length) return 'Quick, block them! 🛡️';
    const mover = match.state?.to_move ?? 0;
    return match.vsComputer ? 'Your turn! Pick a column 👇' : `${match.names[mover]}, pick a column 👇`;
  });

  function oncolumn(column: number) {
    if (canAct && playable.includes(column)) match.pick(column);
  }

  // ---------------------------------------------------------------- animation

  /** The disc drops into its column and bounces; then a block or a win is cheered. */
  async function animate(result: MoveResult, column: Move, mover: Player, isCurrent: () => boolean) {
    const cell = result.row * COLS + column;
    falling = { cell, rows: result.row + 1 };
    shown[cell] = mover;
    lastCell = cell;
    sound.whoosh();
    await match.sleep(dropMs * 0.7);
    sound.plink(result.row);
    await match.sleep(dropMs * 0.3 + 120);
    if (!isCurrent()) return;
    falling = null;
    if (result.line.length) await celebrateFour(result, mover);
    else if (result.blocked) await celebrateBlock(cell, mover);
    if (result.state.board.every((disc) => disc !== -1)) {
      // A full board is worth a sticker even as a draw, for both players (the computer never gets one).
      await match.earn('full-board', 0);
      await match.earn('full-board', 1);
    }
  }

  async function celebrateBlock(cell: number, mover: Player) {
    if (settings.funEffects) {
      sound.freeTurn();
      await match.showEffect({
        kind: 'cheer', text: 'Blocked! 🛡️', color: PLAYER_COLORS[mover],
        at: centreOf(boardArea, `[data-slot="${cell}"]`), faces: ['🛡️', '✨', '⭐'],
      });
    } else {
      match.showToast('Blocked! 🛡️');
    }
    match.react(mover === 0 ? 'youBlock' : 'theyBlock');
    await match.earn('first-block', mover);
  }

  async function celebrateFour(result: MoveResult, mover: Player) {
    line = result.line;
    lastLine = result.line;
    if (settings.funEffects) {
      sound.whoosh();
      const middle = result.line[Math.floor(result.line.length / 2)];
      await match.showEffect({
        kind: 'cheer', text: 'Four in a row! 🎉', color: PLAYER_COLORS[mover],
        at: centreOf(boardArea, `[data-slot="${middle}"]`),
      });
    } else {
      await match.sleep(EFFECT_MS.cheer / 2);
    }
  }

  // ---------------------------------------------------------------- counting

  function discsOf(player: Player, board: number[]): number {
    return board.filter((cell) => cell === player).length;
  }

  /** Which way a winning line runs, from its first two cells. */
  function direction(cells: number[]): 'across' | 'tower' | 'slanty' {
    const step = cells[1] - cells[0];
    return step === 1 ? 'across' : step === COLS ? 'tower' : 'slanty';
  }

  /** Four in a Row's own end-of-game stickers. */
  function endStickers(state: GameState, winner: Player): string[] {
    if (!lastLine.length) return [];
    const keys: string[] = [direction(lastLine)];
    if (discsOf(winner, state.board) <= 7) keys.push('quick-win');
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
  title="Four in a Row"
  {Rules}
  {settings}
  save={saveSettings}
  helpers={HELPERS}
  settingsNote="Want a different opponent? Go to 🏠 Menu. Your game will wait for you there."
  {onmenu}
>
  <div bind:this={boardArea}>
    <Board
      board={shown} {theme} {pieces} mover={canAct ? (match.state?.to_move ?? null) : null} {playable} {falling}
      {dropMs} {line} lastCell={shownLast} hinted={match.hinted}
      wins={settings.showWins && showHelp ? helpers!.wins : []}
      blocks={settings.showBlocks && showHelp ? helpers!.blocks : []}
      traps={settings.showTraps && showHelp ? helpers!.traps : []}
      {oncolumn}
    />
  </div>

  {#snippet settingsSections()}
    <section>
      <h3>Board</h3>
      <BoardPicker />
    </section>
    <section>
      <h3>Discs</h3>
      <PiecePicker {settings} save={saveSettings} />
    </section>
  {/snippet}
</GameScreen>
