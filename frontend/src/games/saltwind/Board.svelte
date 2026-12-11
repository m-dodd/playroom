<script lang="ts">
  import type { GameState } from './api';
  import { LAGOON, PIPS, RESOURCES, SEAT_COLORS } from './look';

  // The island, drawn in tile units (a tile's corner is 1 from its centre) and
  // scaled by the viewBox. Corners, sides and tiles that can be tapped right now
  // pulse; everything else is just drawn.
  interface Props {
    state: GameState;
    vertexTargets?: number[];
    edgeTargets?: number[];
    tileTargets?: number[];
    stars?: number[]; // best village spots (a helper)
    showPips?: boolean;
    showOdds?: boolean;
    rolled?: number | null; // tiles with this number glow (just rolled)
    fresh?: { kind: string; at: number } | null; // the piece just built, to pop in
    hint?: { kind: string; at: number } | null; // the hinted place, marked 💡
    onvertex?: (vertex: number) => void;
    onedge?: (edge: number) => void;
    ontile?: (tile: number) => void;
  }
  let {
    state, vertexTargets = [], edgeTargets = [], tileTargets = [], stars = [], showPips = true, showOdds = false,
    rolled = null, fresh = null, hint = null, onvertex, onedge, ontile,
  }: Props = $props();

  let island = $derived(state.board);

  // Room round the island for the harbors.
  let viewBox = $derived.by(() => {
    const xs = island.vertex_xy.map(([x]) => x);
    const ys = island.vertex_xy.map(([, y]) => y);
    const pad = 1.05;
    const left = Math.min(...xs) - pad;
    const top = Math.min(...ys) - pad;
    return `${left} ${top} ${Math.max(...xs) + pad - left} ${Math.max(...ys) + pad - top}`;
  });

  const corners = (tile: number) => island.hex_vertices[tile].map((v) => island.vertex_xy[v]);
  const points = (list: [number, number][]) => list.map(([x, y]) => `${x},${y}`).join(' ');

  /** A tile's outline pushed out from its centre: the beach under the grass. */
  function beach(tile: number): string {
    const [cx, cy] = island.hex_xy[tile];
    return points(corners(tile).map(([x, y]) => [cx + (x - cx) * 1.16, cy + (y - cy) * 1.16]));
  }

  function tileColor(tile: number): string {
    const terrain = state.hexes[tile][2];
    return terrain === 5 ? LAGOON.tile : RESOURCES[terrain].tile;
  }

  function tileIcon(tile: number): string {
    const terrain = state.hexes[tile][2];
    return terrain === 5 ? LAGOON.icon : RESOURCES[terrain].icon;
  }

  /** Where a harbor sits: just out to sea from the middle of its side. */
  function harborPlace(edge: number) {
    const [first, second] = island.edges[edge];
    const [ax, ay] = island.vertex_xy[first];
    const [bx, by] = island.vertex_xy[second];
    const midX = (ax + bx) / 2;
    const midY = (ay + by) / 2;
    const tile = island.hex_vertices.findIndex((c) => c.includes(first) && c.includes(second));
    const [cx, cy] = island.hex_xy[tile];
    const length = Math.hypot(midX - cx, midY - cy);
    const x = midX + ((midX - cx) / length) * 0.55;
    const y = midY + ((midY - cy) / length) * 0.55;
    return { x, y, ax, ay, bx, by };
  }

  /** A trail drawn a little short of each corner, so buildings sit on top cleanly. */
  function trailLine(edge: number) {
    const [first, second] = island.edges[edge];
    const [ax, ay] = island.vertex_xy[first];
    const [bx, by] = island.vertex_xy[second];
    const trim = 0.16;
    return { x1: ax + (bx - ax) * trim, y1: ay + (by - ay) * trim, x2: bx + (ax - bx) * trim, y2: by + (ay - by) * trim };
  }

  /** Where the 💡 goes: just above a corner, on a side's middle, or on a tile. */
  function hintSpot(place: { kind: string; at: number }) {
    if (place.kind === 'storm') {
      const [x, y] = island.hex_xy[place.at];
      return { x, y: y - 0.55 };
    }
    if (place.kind === 'trail') {
      const [first, second] = island.edges[place.at];
      const [ax, ay] = island.vertex_xy[first];
      const [bx, by] = island.vertex_xy[second];
      return { x: (ax + bx) / 2, y: (ay + by) / 2 - 0.2 };
    }
    const [x, y] = island.vertex_xy[place.at];
    return { x, y: y - 0.32 };
  }

  const VILLAGE = '-0.22,0.17 -0.22,-0.05 0,-0.25 0.22,-0.05 0.22,0.17';
  const TOWN = '-0.34,0.2 -0.34,-0.06 -0.13,-0.06 -0.13,-0.31 0.04,-0.43 0.21,-0.31 0.21,-0.06 0.34,-0.06 0.34,0.2';
</script>

<svg class="island" {viewBox} role="img" aria-label="The island">
  <defs>
    <radialGradient id="sea" cx="50%" cy="50%" r="70%">
      <stop offset="0%" stop-color="#5ec4e6" />
      <stop offset="100%" stop-color="#1f6fa8" />
    </radialGradient>
  </defs>
  <rect x="-50" y="-50" width="100" height="100" fill="url(#sea)" />

  <!-- harbors: a dock to each of the two corners that use it -->
  {#each state.harbors as [edge, kind] (edge)}
    {@const place = harborPlace(edge)}
    <g class="harbor">
      <line x1={place.x} y1={place.y} x2={place.ax} y2={place.ay} />
      <line x1={place.x} y1={place.y} x2={place.bx} y2={place.by} />
      <circle cx={place.x} cy={place.y} r="0.36" />
      {#if kind === 5}
        <text x={place.x} y={place.y + 0.07} class="rate">3:1</text>
      {:else}
        <text x={place.x} y={place.y - 0.02} class="harbor-icon">{RESOURCES[kind].icon}</text>
        <text x={place.x} y={place.y + 0.24} class="rate small">2:1</text>
      {/if}
    </g>
  {/each}

  {#each state.hexes as _, tile (tile)}
    <polygon points={beach(tile)} class="beach" />
  {/each}

  {#each state.hexes as [, , terrain, number], tile (tile)}
    {@const [cx, cy] = island.hex_xy[tile]}
    <g
      class="tile"
      class:target={tileTargets.includes(tile)}
      class:glow={rolled !== null && number === rolled && tile !== state.storm}
      onclick={() => tileTargets.includes(tile) && ontile?.(tile)}
      role="presentation"
    >
      <polygon points={points(corners(tile))} fill={tileColor(tile)} />
      <text x={cx} y={cy - 0.3} class="tile-icon">{tileIcon(tile)}</text>
      {#if terrain !== 5}
        <circle cx={cx} cy={cy + 0.2} r="0.34" class="token" />
        <text x={cx} y={cy + 0.28} class="number" class:hot={number === 6 || number === 8}>{number}</text>
        {#if showPips}
          {#each Array(PIPS[number]) as _, i (i)}
            <circle cx={cx + (i - (PIPS[number] - 1) / 2) * 0.075} cy={cy + 0.42} r="0.025"
                    class="pip" class:hot={number === 6 || number === 8} />
          {/each}
        {/if}
        {#if showOdds}
          <text x={cx} y={cy + 0.78} class="odds">{PIPS[number]}/36</text>
        {/if}
      {/if}
      {#if tile === state.storm}
        <polygon points={points(corners(tile))} class="storm-shade" />
        <text x={cx} y={cy + 0.05} class="storm">⛈️</text>
      {/if}
    </g>
  {/each}

  {#each state.trail as owner, edge (edge)}
    {#if owner !== -1}
      {@const line = trailLine(edge)}
      <g class="trail" class:pop={fresh?.kind === 'trail' && fresh.at === edge}>
        <line {...line} class="trail-edge" />
        <line {...line} stroke={SEAT_COLORS[owner]} class="trail-fill" />
      </g>
    {/if}
  {/each}

  {#each edgeTargets as edge (edge)}
    {@const line = trailLine(edge)}
    <g class="edge-target" onclick={() => onedge?.(edge)} role="presentation">
      <line {...line} class="edge-hit" />
      <line {...line} class="edge-outline" />
      <line {...line} class="edge-glow" />
    </g>
  {/each}

  {#each stars as vertex (vertex)}
    {@const [x, y] = island.vertex_xy[vertex]}
    <text {x} y={y + 0.16} class="star">⭐</text>
  {/each}

  {#each state.owner as owner, vertex (vertex)}
    {#if owner !== -1}
      {@const [x, y] = island.vertex_xy[vertex]}
      <!-- position on the outer group, animation on the inner piece: both use transform -->
      <g transform="translate({x} {y})">
        <polygon
          points={state.town[vertex] ? TOWN : VILLAGE}
          fill={SEAT_COLORS[owner]}
          class="building"
          class:pop={fresh && fresh.kind !== 'trail' && fresh.at === vertex}
        />
      </g>
    {/if}
  {/each}

  {#if hint}
    {@const spot = hintSpot(hint)}
    <text x={spot.x} y={spot.y} class="hint-mark">💡</text>
  {/if}

  {#each vertexTargets as vertex (vertex)}
    {@const [x, y] = island.vertex_xy[vertex]}
    <g class="vertex-target" onclick={() => onvertex?.(vertex)} role="presentation">
      <circle cx={x} cy={y} r="0.28" class="hit" />
      <circle cx={x} cy={y} r="0.16" class="ring" />
    </g>
  {/each}
</svg>

<style>
  .island {
    width: 100%;
    height: 100%;
    display: block;
    border-radius: 22px;
    user-select: none;
  }
  text {
    text-anchor: middle;
    pointer-events: none;
  }
  .beach {
    fill: #f1dca0;
    stroke: #f1dca0;
    stroke-width: 0.08;
    stroke-linejoin: round;
  }
  .tile polygon:first-child {
    stroke: #f6ecca;
    stroke-width: 0.05;
  }
  .tile-icon {
    font-size: 0.62px;
  }
  .token {
    fill: #fff8e6;
    stroke: #8a7a55;
    stroke-width: 0.03;
  }
  .number {
    font-size: 0.3px;
    font-weight: 900;
    fill: #333;
    font-family: system-ui, sans-serif;
  }
  .number.hot {
    fill: #d22;
  }
  .pip {
    fill: #333;
  }
  .pip.hot {
    fill: #d22;
  }
  .odds {
    font-size: 0.17px;
    font-weight: 700;
    fill: #fff;
    paint-order: stroke;
    stroke: rgba(0, 0, 0, 0.5);
    stroke-width: 0.04;
  }
  .storm-shade {
    fill: rgba(30, 30, 60, 0.45);
  }
  .storm {
    font-size: 0.7px;
  }
  .tile.glow polygon:first-child {
    stroke: #fff;
    stroke-width: 0.12;
    filter: drop-shadow(0 0 0.15px #fff);
  }
  .tile.target {
    cursor: pointer;
  }
  .tile.target polygon:first-child {
    stroke: #fff;
    stroke-width: 0.1;
    animation: pulse 1s ease-in-out infinite alternate;
  }
  .harbor line {
    stroke: #8b5a2b;
    stroke-width: 0.07;
    stroke-dasharray: 0.08 0.05;
  }
  .harbor circle {
    fill: #fff8e6;
    stroke: #8b5a2b;
    stroke-width: 0.04;
  }
  .rate {
    font-size: 0.24px;
    font-weight: 900;
    fill: #5a3a1a;
    font-family: system-ui, sans-serif;
  }
  .rate.small {
    font-size: 0.16px;
  }
  .harbor-icon {
    font-size: 0.3px;
  }
  .trail-edge {
    stroke: #222;
    stroke-width: 0.2;
    stroke-linecap: round;
  }
  .trail-fill {
    stroke-width: 0.13;
    stroke-linecap: round;
  }
  .building {
    stroke: #222;
    stroke-width: 0.035;
    stroke-linejoin: round;
  }
  .pop {
    animation: pop 0.35s ease-out;
    transform-box: fill-box;
    transform-origin: center;
  }
  .hint-mark {
    font-size: 0.45px;
    animation: pulse 0.6s ease-in-out infinite alternate;
  }
  .star {
    font-size: 0.5px;
    animation: pulse 1.2s ease-in-out infinite alternate;
  }
  .vertex-target,
  .edge-target {
    cursor: pointer;
  }
  .vertex-target .hit {
    fill: transparent;
  }
  .vertex-target .ring {
    fill: #fff;
    stroke: #2f7bff;
    stroke-width: 0.08;
    animation: pulse 0.8s ease-in-out infinite alternate;
  }
  .vertex-target:hover .ring {
    fill: #2f7bff;
  }
  .edge-hit {
    stroke: transparent;
    stroke-width: 0.35;
  }
  /* A spot you can lay a trail on: a thick white bar with a blue rim, pulsing. */
  .edge-outline {
    stroke: #2f7bff;
    stroke-width: 0.24;
    stroke-linecap: round;
    animation: pulse 0.7s ease-in-out infinite alternate;
  }
  .edge-glow {
    stroke: #fff;
    stroke-width: 0.13;
    stroke-linecap: round;
  }
  .edge-target:hover .edge-glow {
    stroke: #2f7bff;
  }
  @keyframes pulse {
    from { opacity: 0.55; }
    to { opacity: 1; }
  }
  @keyframes pop {
    0% { transform: scale(0.6); }
    70% { transform: scale(1.15); }
    100% { transform: scale(1); }
  }
</style>
