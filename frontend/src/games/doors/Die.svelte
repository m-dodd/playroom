<script lang="ts">
  // One die with pips, tumbling while it rolls.
  interface Props {
    face: number; // 1-6
    rolling?: boolean;
    dim?: boolean; // last turn's roll, waiting for the next
  }
  let { face, rolling = false, dim = false }: Props = $props();

  // Which of the 3 x 3 spots have a pip, for each face.
  const PIPS: Record<number, number[]> = {
    1: [4],
    2: [0, 8],
    3: [0, 4, 8],
    4: [0, 2, 6, 8],
    5: [0, 2, 4, 6, 8],
    6: [0, 2, 3, 5, 6, 8],
  };
</script>

<div class="die" class:rolling class:dim aria-label="die showing {face}">
  {#each Array(9) as _, spot (spot)}
    <span class="spot">{#if PIPS[face]?.includes(spot)}<span class="pip"></span>{/if}</span>
  {/each}
</div>

<style>
  .die {
    width: var(--die, 64px);
    aspect-ratio: 1;
    background: linear-gradient(145deg, #fff, #ece6f5);
    border-radius: 22%;
    box-shadow: 0 6px 0 #c9bfdc, 0 10px 18px rgba(0, 0, 0, 0.25);
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    grid-template-rows: repeat(3, 1fr);
    padding: 10%;
    box-sizing: border-box;
    transition: opacity 0.3s;
  }
  .die.dim {
    opacity: 0.35;
  }
  .spot {
    display: grid;
    place-items: center;
  }
  .pip {
    width: 70%;
    aspect-ratio: 1;
    border-radius: 50%;
    background: #3d2a5c;
  }
  .rolling {
    animation: tumble 0.35s linear infinite;
  }
  @keyframes tumble {
    0% { transform: rotate(0) translateY(0); }
    25% { transform: rotate(90deg) translateY(-14px); }
    50% { transform: rotate(180deg) translateY(0); }
    75% { transform: rotate(270deg) translateY(-10px); }
    100% { transform: rotate(360deg) translateY(0); }
  }
</style>
