<script lang="ts">
  import type { FoxTheme } from './themes';

  // The cross-shaped board: 33 points joined by lines, the geese and the fox.
  // Every tap lands on a point (the pieces let taps through), so choosing a
  // piece and choosing where it goes work the same way. Pieces have ids so a
  // moving piece slides instead of popping from one point to the next.
  interface Props {
    points: [number, number][];
    geese: { id: number; point: number }[];
    fox: number;
    theme: FoxTheme;
    movable: Set<number>; // pieces that can move now
    targets: Set<number>; // where the picked piece can go next
    trail: number[]; // the move being chosen: [piece, landing...]
    fading: Set<number>; // geese being caught
    jumps: Set<number>; // helper: where the fox could land by jumping
    danger: Set<number>; // helper: geese the fox could jump
    lastMove: number[];
    room: number | null; // helper: ways the fox can still go
    hopMs: number;
    onpoint: (point: number) => void;
  }
  let {
    points, geese, fox, theme, movable, targets, trail, fading, jumps, danger, lastMove, room, hopMs, onpoint,
  }: Props = $props();

  const SIZE = 7;
  let index = $derived(new Map(points.map(([row, col], i) => [`${row},${col}`, i])));

  /** Lines to the right and down from each point, so each is drawn once. */
  let lines = $derived(
    points.flatMap(([row, col]) =>
      [
        [row, col + 1],
        [row + 1, col],
      ]
        .filter(([r, c]) => index.has(`${r},${c}`))
        .map(([r, c]) => ({ x1: col + 0.5, y1: row + 0.5, x2: c + 0.5, y2: r + 0.5 })),
    ),
  );

  const place = (point: number) => {
    const [row, col] = points[point];
    return `left:${((col + 0.5) / SIZE) * 100}%;top:${((row + 0.5) / SIZE) * 100}%`;
  };
</script>

<div class="board" style="--ground:{theme.ground};--line:{theme.line};--hop:{hopMs}ms">
  <svg viewBox="0 0 {SIZE} {SIZE}" class="lines" aria-hidden="true">
    {#each lines as line, i (i)}
      <line {...line} />
    {/each}
    {#each points as [row, col], point (point)}
      <circle cx={col + 0.5} cy={row + 0.5} r="0.12" class:last={lastMove.includes(point)} />
    {/each}
  </svg>

  {#each points as _, point (point)}
    <button
      class="point" style={place(point)} aria-label="point {point}"
      class:target={targets.has(point)} class:jump={jumps.has(point) && !targets.has(point)}
      class:movable={movable.has(point)} class:picked={trail[0] === point}
      onclick={() => onpoint(point)}
    >
      {#if targets.has(point)}<span class="dot"></span>{/if}
      {#if jumps.has(point)}<span class="mark">💥</span>{/if}
    </button>
  {/each}

  {#each geese as goose (goose.id)}
    <span
      class="piece goose" style={place(goose.point)} class:fading={fading.has(goose.point)}
      class:danger={danger.has(goose.point)} class:movable={movable.has(goose.point)} class:picked={trail[0] === goose.point}
    >
      {theme.flock}
      {#if danger.has(goose.point)}<span class="warn">⚠️</span>{/if}
    </span>
  {/each}
  <span class="piece hunter" style={place(fox)} class:movable={movable.has(fox)} class:picked={trail[0] === fox}>
    {theme.hunter}
    {#if room !== null}<span class="room" class:low={room <= 1}>{room}</span>{/if}
  </span>
</div>

<style>
  .board {
    --size: min(92vw, calc(100vh - 370px), 600px);
    position: relative;
    width: var(--size);
    height: var(--size);
    border-radius: 28px;
    background: var(--ground);
    box-shadow: 0 10px 24px rgba(0, 0, 0, 0.25), inset 0 0 0 6px rgba(255, 255, 255, 0.35);
  }
  .lines {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
  }
  .lines line {
    stroke: var(--line);
    stroke-width: 0.07;
    stroke-linecap: round;
  }
  .lines circle {
    fill: var(--line);
  }
  .lines circle.last {
    fill: #fff;
    stroke: var(--line);
    stroke-width: 0.05;
    r: 0.2;
  }
  .point,
  .piece {
    position: absolute;
    width: calc(var(--size) / 7 * 0.86);
    height: calc(var(--size) / 7 * 0.86);
    transform: translate(-50%, -50%);
    border-radius: 50%;
  }
  .point {
    border: none;
    background: transparent;
    padding: 0;
    cursor: pointer;
    display: grid;
    place-items: center;
  }
  .point.target {
    background: rgba(255, 255, 255, 0.45);
    box-shadow: 0 0 0 3px #fff;
    animation: pulse 1s ease-in-out infinite;
  }
  .dot {
    width: 26%;
    height: 26%;
    border-radius: 50%;
    background: #ff5d73;
  }
  .mark {
    font-size: calc(var(--size) / 7 * 0.35);
    opacity: 0.85;
  }
  @keyframes pulse {
    50% { box-shadow: 0 0 0 6px #fff; }
  }
  .piece {
    pointer-events: none; /* taps land on the point underneath */
    display: grid;
    place-items: center;
    font-size: calc(var(--size) / 7 * 0.62);
    line-height: 1;
    transition: left var(--hop) cubic-bezier(0.3, 1.4, 0.5, 1), top var(--hop) cubic-bezier(0.3, 1.4, 0.5, 1),
      opacity 0.5s, transform 0.5s;
    filter: drop-shadow(0 4px 2px rgba(0, 0, 0, 0.3));
  }
  .piece.movable {
    animation: ready 1.4s ease-in-out infinite;
  }
  .piece.picked {
    transform: translate(-50%, -50%) scale(1.25);
    filter: drop-shadow(0 0 8px #fff) drop-shadow(0 0 14px #ffe14d);
    animation: none;
  }
  @keyframes ready {
    50% { transform: translate(-50%, -58%); }
  }
  .piece.fading {
    opacity: 0;
    transform: translate(-50%, -50%) scale(0.2) rotate(200deg);
  }
  .hunter {
    font-size: calc(var(--size) / 7 * 0.72);
    z-index: 2;
  }
  .warn,
  .room {
    position: absolute;
    right: -6%;
    top: -8%;
    font-size: calc(var(--size) / 7 * 0.28);
  }
  .room {
    min-width: 1.4em;
    padding: 0 0.3em;
    border-radius: 999px;
    background: #fff;
    color: #2f6224;
    font-weight: 900;
    font-size: calc(var(--size) / 7 * 0.24);
    line-height: 1.4;
    box-shadow: 0 2px 0 rgba(0, 0, 0, 0.2);
  }
  .room.low {
    background: #ff5d73;
    color: #fff;
  }
</style>
