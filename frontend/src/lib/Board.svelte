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
    onpick: (index: number) => void;
  }

  let { board, theme, rockSet, playable, lit, hinted, onpick }: Props = $props();

  // Top row runs right-to-left so sowing goes counter-clockwise around the board.
  const TOP_ROW = [12, 11, 10, 9, 8, 7];
  const BOTTOM_ROW = [0, 1, 2, 3, 4, 5];
</script>

<div class="board" style="--board:{theme.board};--rim:{theme.rim}">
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
</div>

<style>
  .board {
    display: grid;
    grid-template-columns: 1.25fr 6fr 1.25fr;
    grid-template-rows: 1fr 1fr;
    gap: 22px 14px;
    padding: 30px 26px;
    width: min(96vw, 1000px);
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
    grid-row: 2;
  }
  .store {
    grid-row: 1 / span 2;
    padding: 6px 0 14px;
  }
  .store.left {
    grid-column: 1;
  }
  .store.right {
    grid-column: 3;
  }
</style>
