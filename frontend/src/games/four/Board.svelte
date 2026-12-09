<script lang="ts">
  import type { PieceSet } from '../../shared/pieces';
  import { PLAYER_COLORS } from '../../shared/players';
  import { COLS } from './api';
  import type { FourBoard } from './themes';

  // The upright board: 7 columns of 6 holes. Tap anywhere in a column to drop
  // a disc there. Above each column, a marker for the helpers (a win, a block,
  // a trap) and, under the pointer, the disc that would drop.
  interface Props {
    board: number[]; // 42 cells, -1 empty
    theme: FourBoard;
    pieces: PieceSet;
    mover: number | null; // whose disc a hover shows (null: nobody can drop now)
    playable: number[]; // columns that can be tapped
    falling: { cell: number; rows: number } | null; // the disc dropping now, and how far
    dropMs: number;
    line: number[]; // a winning line, glowing
    lastCell: number | null;
    hinted: number | null; // the hint column
    wins: number[];
    blocks: number[];
    traps: number[];
    oncolumn: (column: number) => void;
  }
  let {
    board, theme, pieces, mover, playable, falling, dropMs, line, lastCell, hinted, wins, blocks, traps, oncolumn,
  }: Props = $props();

  let hovered: number | null = $state(null);

  const columnOf = (cell: number) => cell % COLS;

  function marker(column: number): string {
    if (wins.includes(column)) return '⭐';
    if (blocks.includes(column)) return '🛡️';
    if (traps.includes(column)) return '⚠️';
    return '';
  }
</script>

<div class="wrap" style="--frame:{theme.frame};--rim:{theme.rim};--hole:{theme.hole};--drop-ms:{dropMs}ms">
  <div class="tops">
    {#each Array(COLS) as _, column (column)}
      <div class="top" class:hinted={hinted === column}>
        {#if mover !== null && hovered === column && playable.includes(column)}
          <span class="ghost disc" style="--color:{PLAYER_COLORS[mover]}">
            {#if pieces.faces}<span class="face">{pieces.faces[mover]}</span>{/if}
          </span>
        {:else if marker(column)}
          <span class="marker">{marker(column)}</span>
        {:else if hinted === column}
          <span class="marker">💡</span>
        {/if}
      </div>
    {/each}
  </div>

  <div class="board" role="presentation" onmouseleave={() => (hovered = null)}>
    {#each board as cell, index (index)}
      {@const column = columnOf(index)}
      <button
        class="cell"
        class:playable={playable.includes(column)}
        class:hover={hovered === column && playable.includes(column)}
        class:hinted={hinted === column}
        data-slot={index}
        aria-label="column {column + 1}"
        onclick={() => oncolumn(column)}
        onmouseenter={() => (hovered = column)}
      >
        <span class="hole">
          {#if cell !== -1}
            {#key cell}
              <span
                class="disc"
                class:falling={falling?.cell === index}
                class:win={line.includes(index)}
                class:last={lastCell === index && !line.length}
                style="--color:{PLAYER_COLORS[cell]};--fall:{falling?.cell === index ? falling.rows : 0}"
              >
                {#if pieces.faces}<span class="face">{pieces.faces[cell]}</span>{/if}
              </span>
            {/key}
          {/if}
        </span>
      </button>
    {/each}
  </div>
  <div class="feet"><span></span><span></span></div>
</div>

<style>
  .wrap {
    --size: min(92vw, calc(64vh * 7 / 6), 640px);
    width: var(--size);
    display: flex;
    flex-direction: column;
    align-items: center;
  }
  .tops {
    width: 100%;
    display: grid;
    grid-template-columns: repeat(7, 1fr);
    height: calc(var(--size) / 7 * 0.8);
  }
  .top {
    display: grid;
    place-items: center;
  }
  .marker {
    font-size: calc(var(--size) / 7 * 0.42);
    animation: bob 1s ease-in-out infinite;
  }
  .board {
    container-type: inline-size;
    width: 100%;
    aspect-ratio: 7 / 6;
    display: grid;
    grid-template-columns: repeat(7, 1fr);
    grid-template-rows: repeat(6, 1fr);
    background: var(--frame);
    border: 8px solid var(--rim);
    border-radius: 18px;
    box-shadow: 0 14px 30px rgba(0, 0, 0, 0.3);
    box-sizing: border-box;
  }
  .cell {
    border: none;
    padding: 0;
    background: none;
    display: grid;
    place-items: center;
    font: inherit;
    cursor: default;
  }
  .cell.playable {
    cursor: pointer;
  }
  .cell.hover {
    background: rgba(255, 255, 255, 0.18);
  }
  .cell.hinted {
    background: rgba(255, 183, 3, 0.35);
  }
  .hole {
    width: 82%;
    aspect-ratio: 1;
    border-radius: 50%;
    background: var(--hole);
    box-shadow: inset 0 5px 8px rgba(0, 0, 0, 0.35);
    display: grid;
    place-items: center;
  }
  .disc {
    width: 100%;
    aspect-ratio: 1;
    border-radius: 50%;
    background: radial-gradient(circle at 35% 30%, color-mix(in srgb, var(--color) 55%, #fff), var(--color) 60%,
      color-mix(in srgb, var(--color) 70%, #000));
    box-shadow: inset 0 -5px 0 rgba(0, 0, 0, 0.2), 0 3px 6px rgba(0, 0, 0, 0.3);
    display: grid;
    place-items: center;
    position: relative;
    z-index: 1;
  }
  .face {
    font-size: calc(100cqw / 7 * 0.5);
    filter: drop-shadow(0 2px 2px rgba(0, 0, 0, 0.3));
  }
  .ghost {
    width: 70%;
    opacity: 0.75;
    animation: bob 0.8s ease-in-out infinite;
  }
  .ghost .face {
    font-size: calc(var(--size) / 7 * 0.4);
  }
  /* Falls from above the board, `--fall` cells, and bounces as it lands. */
  .disc.falling {
    animation: fall var(--drop-ms) cubic-bezier(0.5, 0, 1, 1) both;
  }
  @keyframes fall {
    0% { transform: translateY(calc(var(--fall) * -100cqw / 7)); }
    68% { transform: translateY(0); }
    80% { transform: translateY(calc(-100cqw / 7 * 0.22)) scale(1.05, 0.95); }
    90% { transform: translateY(0) scale(1.08, 0.92); }
    100% { transform: translateY(0); }
  }
  .disc.win {
    animation: win-glow 0.7s ease-in-out infinite alternate;
    box-shadow: 0 0 0 4px #fff, 0 0 22px 6px #ffe14d;
  }
  @keyframes win-glow {
    to { transform: scale(1.12); box-shadow: 0 0 0 5px #fff, 0 0 34px 12px #ffe14d; }
  }
  .disc.last {
    outline: 4px dashed #fff;
    outline-offset: 3px;
  }
  .feet {
    width: 104%;
    display: flex;
    justify-content: space-between;
  }
  .feet span {
    width: 14%;
    height: 14px;
    background: var(--rim);
    border-radius: 0 0 10px 10px;
  }
  @keyframes bob {
    0%, 100% { translate: 0 0; }
    50% { translate: 0 -5px; }
  }
</style>
