<script lang="ts">
  import { backOut } from 'svelte/easing';

  /** A piece arriving on a square drops in from above and bounces, like a hop landing. */
  function hop(_node: Element, { duration = 360 }: { duration?: number } = {}) {
    return {
      duration,
      easing: backOut,
      css: (t: number) => `translate: 0 ${(1 - t) * -55}%; scale: ${0.7 + 0.3 * t} ${0.7 + 0.3 * t + (1 - t) * 0.25};`,
    };
  }
  import { PLAYER_COLORS } from '../../shared/players';
  import type { PieceSet } from '../../shared/pieces';
  import type { CheckersBoard } from './themes';

  // Draws the 8x8 board. Knows nothing about the rules: the game screen says
  // which squares to light up, and hears about clicks through `onsquare`.
  interface Props {
    board: number[]; // 64 squares: +1/+2 bottom player's man/king, -1/-2 top player's, 0 empty
    theme: CheckersBoard;
    pieces: PieceSet;
    movable: Set<number>; // pieces the human may pick up
    selected: number | null;
    targets: Set<number>; // squares the selected piece can go to next
    trail: number[]; // squares visited so far in a multi-jump being chosen
    hinted: number[]; // the hint's path
    jumpers: Set<number>; // pieces that can jump (a helper)
    danger: Set<number>; // pieces that could be jumped (a helper)
    fading: Set<number>; // jumped pieces about to be taken
    lit: number | null; // the piece that is moving
    lastMove: number[]; // the last move's path, start first (a helper; empty when off)
    showArrows: boolean;
    onsquare: (square: number) => void;
  }
  let {
    board, theme, pieces, movable, selected, targets, trail, hinted, jumpers, danger, fading, lit, lastMove, showArrows,
    onsquare,
  }: Props = $props();

  const SQUARES = Array.from({ length: 64 }, (_, i) => i);
  const isDark = (square: number) => (Math.floor(square / 8) + (square % 8)) % 2 === 1;
  const owner = (piece: number) => (piece > 0 ? 0 : 1);

  // The last move shows in the colour of the piece that made it.
  let lastLanding = $derived(lastMove.length ? board[lastMove[lastMove.length - 1]] : 0);
  let lastColor = $derived(lastLanding === 0 ? 'transparent' : PLAYER_COLORS[owner(lastLanding)]);
</script>

<div class="wrap" style="--light:{theme.light};--dark:{theme.dark};--rim:{theme.rim};--last:{lastColor}">
  {#if showArrows}
    <div class="rail" aria-hidden="true">
      <span style="color:{PLAYER_COLORS[1]}">⬇</span><span style="color:{PLAYER_COLORS[1]}">⬇</span>
      <span style="color:{PLAYER_COLORS[0]}">⬆</span><span style="color:{PLAYER_COLORS[0]}">⬆</span>
    </div>
  {/if}
  <div class="board">
    {#each SQUARES as square (square)}
      {@const piece = board[square]}
      <button
        class="square"
        class:dark={isDark(square)}
        class:movable={movable.has(square)}
        class:selected={selected === square}
        class:target={targets.has(square)}
        class:trail={trail.includes(square)}
        class:hinted={hinted.includes(square)}
        class:last={lastLanding !== 0 && lastMove.includes(square)}
        class:last-from={lastLanding !== 0 && lastMove[0] === square}
        data-slot={square}
        disabled={!isDark(square)}
        onclick={() => onsquare(square)}
      >
        {#if targets.has(square)}<span class="dot"></span>{/if}
        {#if piece !== 0}
          {#key piece}
            <span
              class="piece"
              class:king={Math.abs(piece) === 2}
              class:lit={lit === square}
              class:fading={fading.has(square)}
              style="--color:{PLAYER_COLORS[owner(piece)]}"
              in:hop
            >
              {#if pieces.faces}<span class="face">{pieces.faces[owner(piece)]}</span>{/if}
              {#if Math.abs(piece) === 2}<span class="crown">👑</span>{/if}
            </span>
          {/key}
          {#if jumpers.has(square)}<span class="marker jump">💥</span>{/if}
          {#if danger.has(square)}<span class="marker danger">⚠️</span>{/if}
        {/if}
      </button>
    {/each}
  </div>
</div>

<style>
  .wrap {
    display: flex;
    gap: 8px;
    align-items: stretch;
  }
  .rail {
    display: grid;
    grid-template-rows: repeat(4, 1fr);
    place-items: center;
    font-size: 30px;
    font-weight: 900;
    opacity: 0.8;
  }
  .board {
    width: min(92vw, 70vh, 600px);
    aspect-ratio: 1;
    display: grid;
    grid-template-columns: repeat(8, 1fr);
    grid-template-rows: repeat(8, 1fr); /* equal rows, even when a row is empty */
    border: 10px solid var(--rim);
    border-radius: 18px;
    overflow: hidden;
    box-shadow: 0 14px 30px rgba(0, 0, 0, 0.3);
  }
  .square {
    position: relative;
    border: none;
    padding: 0;
    background: var(--light);
    display: grid;
    place-items: center;
    cursor: default;
    font: inherit;
  }
  .square.dark {
    background: var(--dark);
  }
  .square.movable {
    cursor: pointer;
    box-shadow: inset 0 0 0 4px #ffe066;
  }
  .square.selected {
    box-shadow: inset 0 0 0 5px #fff, inset 0 0 18px 6px #ffe066;
  }
  .square.target {
    cursor: pointer;
    box-shadow: inset 0 0 0 4px #2fbf71;
  }
  /* The last move: its squares tinted, a dashed ring where it started. */
  .square.last {
    background: color-mix(in srgb, var(--dark) 55%, var(--last));
  }
  .square.last-from {
    outline: 4px dashed var(--last);
    outline-offset: -8px;
  }
  .square.trail {
    box-shadow: inset 0 0 0 4px #2fbf71;
    background: color-mix(in srgb, var(--dark) 70%, #2fbf71);
  }
  .square.hinted {
    box-shadow: inset 0 0 0 5px #ffb703;
    animation: hint 1s ease-in-out infinite;
  }
  .dot {
    width: 32%;
    aspect-ratio: 1;
    border-radius: 50%;
    background: #2fbf71;
    opacity: 0.85;
    box-shadow: 0 0 10px #2fbf71;
    animation: pulse 1s ease-in-out infinite;
  }
  .piece {
    grid-area: 1 / 1;
    width: 78%;
    aspect-ratio: 1;
    border-radius: 50%;
    background: radial-gradient(circle at 35% 30%, color-mix(in srgb, var(--color) 55%, #fff), var(--color) 60%,
      color-mix(in srgb, var(--color) 70%, #000));
    border: 3px solid color-mix(in srgb, var(--color) 60%, #000);
    box-shadow: 0 4px 0 color-mix(in srgb, var(--color) 50%, #000), 0 6px 10px rgba(0, 0, 0, 0.35);
    display: grid;
    place-items: center;
    position: relative;
    transition: transform 0.15s, opacity 0.3s;
  }
  .face {
    font-size: clamp(20px, 5vmin, 40px);
    line-height: 1;
  }
  .crown {
    position: absolute;
    top: -26%;
    font-size: clamp(16px, 4vmin, 30px);
    filter: drop-shadow(0 2px 2px rgba(0, 0, 0, 0.4));
  }
  .piece.lit {
    transform: scale(1.15) translateY(-4px);
    box-shadow: 0 0 0 4px #fff, 0 10px 18px rgba(0, 0, 0, 0.4);
  }
  .piece.lit {
    z-index: 2;
  }
  .piece.fading {
    opacity: 0.45;
    animation: wobble 0.4s ease-in-out infinite;
  }
  .marker {
    position: absolute;
    font-size: clamp(14px, 3vmin, 22px);
    pointer-events: none;
  }
  .marker.jump {
    top: 2px;
    right: 2px;
  }
  .marker.danger {
    bottom: 2px;
    left: 2px;
  }
  @keyframes pulse {
    50% { transform: scale(1.25); }
  }
  @keyframes hint {
    50% { box-shadow: inset 0 0 0 8px #ffb703; }
  }
  @keyframes wobble {
    25% { transform: rotate(-8deg); }
    75% { transform: rotate(8deg); }
  }
</style>
