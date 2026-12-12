<script lang="ts">
  import type { GameState } from './api';
  import { REGION_COLORS, SEAT_COLORS } from './look';

  // The valley: towns joined by power lines (each labelled with what it costs).
  // A town is filled with the colour of the company wired into it; with two
  // companies (step 2) it is split in half. Glowing towns can be tapped.
  interface Props {
    state: GameState;
    targets: number[]; // towns you can tap now
    costs: Record<string, number>; // what each target costs you
    showCosts: boolean;
    hinted: number | null; // a town the hint suggests
    fresh: number | null; // a town just wired: pops
    ontown: (town: number) => void;
  }
  let { state, targets, costs, showCosts, hinted, fresh, ontown }: Props = $props();

  const valley = $derived(state.valley);
  const WIDTH = 1000;
  const HEIGHT = 720;
  const BAND = WIDTH / 3;

  const isTarget = (town: number) => targets.includes(town);

  function onkey(event: KeyboardEvent, town: number) {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      ontown(town);
    }
  }

  /** The two half-discs of a shared town, as SVG paths around (x, y). */
  function half(x: number, y: number, radius: number, side: 'left' | 'right'): string {
    const sweep = side === 'left' ? 0 : 1;
    return `M ${x} ${y - radius} A ${radius} ${radius} 0 0 ${sweep} ${x} ${y + radius} Z`;
  }
</script>

<svg viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="The valley map">
  {#each REGION_COLORS as color, region (region)}
    <rect x={region * BAND} y="0" width={BAND} height={HEIGHT} fill={color} opacity="0.55" />
  {/each}

  {#each valley.lines as [first, second, cost] (`${first}-${second}`)}
    {@const [x1, y1] = valley.xy[first]}
    {@const [x2, y2] = valley.xy[second]}
    <line {x1} {y1} {x2} {y2} class="line" />
    <g class="cost" transform="translate({(x1 + x2) / 2} {(y1 + y2) / 2})">
      <circle r="11" />
      <text y="4">{cost}</text>
    </g>
  {/each}

  {#each valley.xy as [x, y], town (town)}
    {@const owners = state.owners[town]}
    {@const target = isTarget(town)}
    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <g
      class="town"
      class:target
      class:fresh={fresh === town}
      class:hinted={hinted === town}
      transform="translate({x} {y})"
      role={target ? 'button' : undefined}
      tabindex={target ? 0 : undefined}
      aria-label={valley.names[town]}
      onclick={() => target && ontown(town)}
      onkeydown={(event) => target && onkey(event, town)}
    >
      {#if target}<circle r="30" class="halo" />{/if}
      {#if owners.length === 0}
        <circle r="19" class="empty" />
      {:else if owners.length === 1}
        <circle r="19" fill={SEAT_COLORS[owners[0]]} class="owned" />
      {:else}
        <circle r="19" class="owned" fill="white" />
        <path d={half(0, 0, 19, 'left')} fill={SEAT_COLORS[owners[0]]} />
        <path d={half(0, 0, 19, 'right')} fill={SEAT_COLORS[owners[1]]} />
      {/if}
      <text y="38" class="name">{valley.names[town]}</text>
      {#if target && showCosts}
        <g transform="translate(0 -34)">
          <rect x="-22" y="-13" width="44" height="22" rx="11" class="tag" />
          <text y="3" class="tag-text">{costs[String(town)] ?? ''}</text>
        </g>
      {/if}
      {#if state.step === 2 && owners.length === 1}
        <circle r="5" cx="19" cy="-15" class="slot" />
      {/if}
    </g>
  {/each}
</svg>

<style>
  svg {
    width: 100%;
    height: 100%;
    display: block;
    border-radius: 18px;
    background: #f6f2e4;
  }
  .line {
    stroke: #8b8470;
    stroke-width: 3;
    stroke-linecap: round;
  }
  .cost circle {
    fill: #fffdf4;
    stroke: #8b8470;
    stroke-width: 1.5;
  }
  .cost text {
    font-size: 12px;
    font-weight: 700;
    text-anchor: middle;
    fill: #4d4838;
  }
  .empty {
    fill: #fffdf4;
    stroke: #6b6552;
    stroke-width: 3;
  }
  .owned {
    stroke: #2b2a24;
    stroke-width: 3;
  }
  .name {
    font-size: 15px;
    font-weight: 700;
    text-anchor: middle;
    fill: #2b2a24;
    paint-order: stroke;
    stroke: #fffdf4;
    stroke-width: 4px;
    pointer-events: none;
  }
  .target {
    cursor: pointer;
  }
  .halo {
    fill: #ffd54a;
    opacity: 0.55;
    animation: pulse 1.1s ease-in-out infinite;
  }
  .hinted .empty {
    stroke: #ff8a00;
    stroke-width: 6;
  }
  .tag {
    fill: #2b2a24;
  }
  .tag-text {
    font-size: 14px;
    font-weight: 800;
    fill: #fff;
    text-anchor: middle;
  }
  .slot {
    fill: #fffdf4;
    stroke: #2b2a24;
    stroke-width: 2;
  }
  .fresh .owned,
  .fresh path {
    transform-box: fill-box;
    transform-origin: center;
    animation: pop 0.7s ease-out;
  }
  @keyframes pulse {
    50% {
      opacity: 0.25;
      transform: scale(1.12);
    }
  }
  @keyframes pop {
    0% {
      transform: scale(0.2);
    }
  }
  .halo {
    transform-box: fill-box;
    transform-origin: center;
  }
</style>
