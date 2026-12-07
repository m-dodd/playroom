<script lang="ts">
  import Pocket from './Pocket.svelte';
  import type { BoardTheme, RockSet } from './themes';

  interface Props {
    board: number[];
    theme: BoardTheme;
    rockSet: RockSet;
    playable: number[];
    lit: number | null;
    hinted: number | null;
    showArrows: boolean;
    onpick: (index: number) => void;
  }

  let { board, theme, rockSet, playable, lit, hinted, showArrows, onpick }: Props = $props();

  // Top row runs right-to-left so sowing goes counter-clockwise around the board.
  const TOP_ROW = [12, 11, 10, 9, 8, 7];
  const BOTTOM_ROW = [0, 1, 2, 3, 4, 5];
  const ARROW_SLOTS = [0, 1, 2, 3, 4, 5];
  const PULSE_STEP_SECONDS = 0.18;
</script>

<div class="board" style="--board:{theme.board};--rim:{theme.rim};--arrow:{theme.glow}">
  <div class="store left">
    <Pocket index={13} count={board[13]} {theme} {rockSet} isStore lit={lit === 13} />
  </div>
  <div class="row top">
    {#each TOP_ROW as i (i)}
      <Pocket
        index={i} count={board[i]} {theme} {rockSet} badgeBelow={false}
        playable={playable.includes(i)} lit={lit === i} hinted={hinted === i} {onpick}
      />
    {/each}
  </div>

  <!-- Which way the rocks travel: left along the top, right along the bottom.
       Each arrow pulses a little after the one before it, so the row seems to move. -->
  <div class="flow" class:on={showArrows} aria-hidden="true">
    {#if showArrows}
      <div class="arrow-line">
        {#each ARROW_SLOTS as k (k)}
          <span class="arrow left" style="animation-delay:{(5 - k) * PULSE_STEP_SECONDS}s">➜</span>
        {/each}
      </div>
      <div class="arrow-line">
        {#each ARROW_SLOTS as k (k)}
          <span class="arrow" style="animation-delay:{k * PULSE_STEP_SECONDS}s">➜</span>
        {/each}
      </div>
    {/if}
  </div>

  <div class="row bottom">
    {#each BOTTOM_ROW as i (i)}
      <Pocket
        index={i} count={board[i]} {theme} {rockSet}
        playable={playable.includes(i)} lit={lit === i} hinted={hinted === i} {onpick}
      />
    {/each}
  </div>
  <div class="store right">
    <Pocket index={6} count={board[6]} {theme} {rockSet} isStore lit={lit === 6} />
  </div>

  {#if showArrows}
    <!-- The turns at each end: up past the right store, down past the left one. -->
    <svg class="turn right" viewBox="0 0 28 60" aria-hidden="true">
      <path d="M8 54 C 26 46, 26 14, 8 6" />
      <path class="head" d="M8 6 L 17 2 M8 6 L 14 13" />
    </svg>
    <svg class="turn left" viewBox="0 0 28 60" aria-hidden="true">
      <path d="M20 6 C 2 14, 2 46, 20 54" />
      <path class="head" d="M20 54 L 11 58 M20 54 L 14 47" />
    </svg>
  {/if}
</div>

<style>
  .board {
    position: relative;
    display: grid;
    grid-template-columns: 1.25fr 6fr 1.25fr;
    grid-template-rows: 1fr auto 1fr;
    gap: 0 14px;
    padding: 30px 26px;
    width: min(96vw, 1000px);
    box-sizing: border-box;
    background: var(--board);
    border: 6px solid var(--rim);
    border-radius: 120px;
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.3), inset 0 4px 0 rgba(255, 255, 255, 0.25);
  }
  .row {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 12px;
    grid-column: 2;
  }
  .row.top {
    grid-row: 1;
  }
  .row.bottom {
    grid-row: 3;
  }
  .store {
    grid-row: 1 / span 3;
    padding: 6px 0 14px;
  }
  .store.left {
    grid-column: 1;
  }
  .store.right {
    grid-column: 3;
  }

  /* The strip between the two rows: a plain gap when arrows are off. */
  .flow {
    grid-row: 2;
    grid-column: 2;
    height: 22px;
  }
  .flow.on {
    height: auto;
    padding: 16px 0 14px;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .arrow-line {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 12px;
    text-align: center;
  }
  .arrow {
    display: inline-block;
    color: var(--arrow);
    font-size: 32px;
    line-height: 1;
    font-weight: 900;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.45);
    animation: pulse 1.6s ease-in-out infinite;
  }
  .arrow.left {
    transform: scaleX(-1);
  }

  .turn {
    position: absolute;
    top: 50%;
    width: 32px;
    height: 100px;
    transform: translateY(-50%);
    fill: none;
    stroke: var(--arrow);
    stroke-width: 3.5;
    stroke-linecap: round;
    filter: drop-shadow(0 1px 1px rgba(0, 0, 0, 0.45));
    pointer-events: none;
  }
  .turn.right {
    right: 2px;
  }
  .turn.left {
    left: 2px;
  }

  @keyframes pulse {
    0%, 100% { opacity: 0.5; }
    30% { opacity: 1; }
  }
</style>
