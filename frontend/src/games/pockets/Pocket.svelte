<script lang="ts">
  import { scale } from 'svelte/transition';
  import { backOut } from 'svelte/easing';
  import type { BoardTheme, RockSet } from './themes';

  interface Props {
    index: number;
    count: number;
    theme: BoardTheme;
    rockSet: RockSet;
    isStore?: boolean;
    playable?: boolean;
    lit?: boolean;
    hinted?: boolean;
    badgeBelow?: boolean;
    glow?: string; // ring colour for a playable pocket: the mover's colour
    ownerColor?: string; // stores: ring in the owner's colour
    markers?: string[]; // helper badges: ⭐ free turn, 💥5 steal, ⚠️ danger
    dropNumber?: number | null; // landing preview: which rock lands here (1, 2, 3...)
    dropLast?: boolean; // landing preview: the last rock lands here
    sparkles?: boolean; // stores: sparkle when rocks arrive
    lastColor?: string | null; // the pocket just played: a dashed ring in the mover's colour
    onpick?: (index: number) => void;
    onhover?: (index: number | null) => void;
  }

  let {
    index, count, theme, rockSet, isStore = false, playable = false,
    lit = false, hinted = false, badgeBelow = true, glow, ownerColor,
    markers = [], dropNumber = null, dropLast = false, sparkles = false, lastColor = null, onpick, onhover,
  }: Props = $props();

  const GOLDEN_ANGLE = 2.39996;

  // Small deterministic hash so each rock keeps its look and spot between renders.
  function hash(value: number): number {
    let h = (value * 2654435761) >>> 0;
    h ^= h >>> 15;
    return h >>> 0;
  }

  // Rocks spiral out from the centre (sunflower layout) so any count fits.
  function rockPosition(k: number, total: number) {
    const spread = Math.sqrt((k + 0.5) / Math.max(total, 7)) * 0.8;
    const angle = k * GOLDEN_ANGLE + index;
    const x = 50 + 45 * spread * Math.cos(angle);
    const y = 50 + 45 * spread * Math.sin(angle);
    return { x, y };
  }

  function rockStyle(k: number): string {
    const colour = rockSet.colors[hash(index * 97 + k * 13) % rockSet.colors.length];
    const turn = hash(index * 31 + k * 7) % 360;
    const size = rockSize;
    const { x, y } = rockPosition(k, count);
    const place = `left:${x}%;top:${y}%;width:${size}px;height:${size}px;`;
    if (rockSet.style === 'emoji') {
      return `${place}font-size:${size * 0.95}px;line-height:${size}px;transform:translate(-50%,-50%) rotate(${(turn % 60) - 30}deg);`;
    }
    const light = `color-mix(in srgb, ${colour} 55%, white)`;
    const dark = `color-mix(in srgb, ${colour} 60%, black)`;
    if (rockSet.style === 'marble') {
      return `${place}background:radial-gradient(circle at 32% 28%, #fff 0 9%, ${light} 18%, ${colour} 45%, ${dark} 100%);`;
    }
    if (rockSet.style === 'gem') {
      return `${place}background:linear-gradient(${turn}deg, ${light}, ${colour} 45%, ${dark});transform:translate(-50%,-50%) rotate(${turn}deg);`;
    }
    return `${place}background:radial-gradient(circle at 35% 30%, ${light}, ${colour} 55%, ${dark});transform:translate(-50%,-50%) rotate(${turn}deg);`;
  }

  let rockSize = $derived(isStore ? (count > 30 ? 17 : 21) : count > 14 ? 15 : count > 8 ? 18 : 22);
  let rocks = $derived(Array.from({ length: count }, (_, k) => k));

  // Stores sparkle whenever their count goes up.
  let sparkleBurst = $state(0);
  let previousCount = count;
  $effect(() => {
    if (isStore && sparkles && count > previousCount) sparkleBurst += 1;
    previousCount = count;
  });
</script>

<button
  class="pocket"
  data-slot={index}
  class:store={isStore}
  class:playable
  class:lit
  class:hinted
  class:previewed={dropNumber !== null}
  class:last={!!lastColor}
  style="--pocket:{theme.pocket};--store:{theme.store};--glow:{glow ?? theme.glow};--ink:{theme.ink};--owner:{ownerColor ?? 'transparent'};--last:{lastColor ?? 'transparent'}"
  disabled={!playable}
  onclick={() => onpick?.(index)}
  onmouseenter={() => playable && onhover?.(index)}
  onmouseleave={() => onhover?.(null)}
  aria-label={`${isStore ? 'store' : 'pocket'} with ${count} rocks`}
>
  <div class="hole" class:owned={!!ownerColor}>
    {#each rocks as k (k)}
      <span class="rock {rockSet.style}" style={rockStyle(k)} in:scale={{ duration: 340, start: 2, easing: backOut }}>
        {#if rockSet.style === 'emoji'}{rockSet.colors[hash(index * 97 + k * 13) % rockSet.colors.length]}{/if}
      </span>
    {/each}
  </div>

  {#if dropNumber !== null}
    <span class="drop" class:last={dropLast}>{dropNumber}</span>
  {/if}

  {#if markers.length}
    <span class="markers">
      {#each markers as marker (marker)}<span class="marker">{marker}</span>{/each}
    </span>
  {/if}

  {#if sparkleBurst > 0}
    {#key sparkleBurst}
      <span class="sparkles" aria-hidden="true">
        <span style="--dx:-34px;--dy:-40px">✨</span>
        <span style="--dx:30px;--dy:-46px">⭐</span>
        <span style="--dx:-26px;--dy:36px">✨</span>
        <span style="--dx:34px;--dy:30px">🌟</span>
      </span>
    {/key}
  {/if}

  <span class="badge" class:below={badgeBelow} class:store-badge={isStore}>{count}</span>
</button>

<style>
  .pocket {
    position: relative;
    border: none;
    padding: 0;
    background: none;
    cursor: default;
    width: 100%;
    aspect-ratio: 1;
    font: inherit;
    color: inherit;
  }
  /* Browsers fade text in disabled buttons, emoji rocks included; pockets stay bright. */
  .pocket:disabled {
    color: inherit;
    opacity: 1;
  }
  .rock.emoji {
    color: #000;
  }
  .pocket.store {
    aspect-ratio: auto;
    height: 100%;
  }
  .hole {
    position: absolute;
    inset: 6%;
    border-radius: 50%;
    background: var(--pocket);
    box-shadow: inset 0 6px 14px rgba(0, 0, 0, 0.45), 0 2px 0 rgba(255, 255, 255, 0.25);
    transition: box-shadow 0.2s, transform 0.2s;
  }
  .store .hole {
    border-radius: 999px;
    background: var(--store);
  }
  .store .hole.owned {
    box-shadow: inset 0 6px 14px rgba(0, 0, 0, 0.45), 0 0 0 4px var(--owner);
  }
  .playable {
    cursor: pointer;
  }
  .playable .hole {
    box-shadow: inset 0 6px 14px rgba(0, 0, 0, 0.45), 0 0 0 4px var(--glow), 0 0 14px var(--glow);
  }
  .playable:hover .hole {
    transform: scale(1.08);
    box-shadow: inset 0 6px 14px rgba(0, 0, 0, 0.45), 0 0 0 5px var(--glow), 0 0 26px var(--glow);
  }
  .lit .hole,
  .store .lit .hole {
    box-shadow: inset 0 6px 14px rgba(0, 0, 0, 0.45), 0 0 0 4px #fff, 0 0 26px #fff;
    animation: plop 0.4s ease-out;
  }
  .last .hole::after {
    content: '';
    position: absolute;
    inset: -9px;
    border-radius: 50%;
    border: 4px dashed var(--last);
    pointer-events: none;
  }
  .hinted .hole {
    animation: wiggle 0.6s ease-in-out infinite;
    box-shadow: inset 0 6px 14px rgba(0, 0, 0, 0.45), 0 0 0 5px #ffe14d, 0 0 30px #ffe14d;
  }
  .rock {
    position: absolute;
    transform: translate(-50%, -50%);
    border-radius: 50%;
    box-shadow: 0 2px 3px rgba(0, 0, 0, 0.45);
    text-align: center;
    pointer-events: none;
  }
  .rock.emoji {
    box-shadow: none;
    border-radius: 0;
    filter: drop-shadow(0 2px 2px rgba(0, 0, 0, 0.4));
  }
  .rock.pebble {
    border-radius: 46% 54% 42% 58% / 55% 44% 56% 45%;
  }
  .rock.gem {
    border-radius: 3px;
    clip-path: polygon(50% 0, 100% 30%, 100% 70%, 50% 100%, 0 70%, 0 30%);
    box-shadow: none;
  }

  /* Landing preview: numbered drops, the last one ringed. */
  .drop {
    position: absolute;
    left: 50%;
    top: 50%;
    transform: translate(-50%, -50%);
    min-width: 30px;
    height: 30px;
    line-height: 30px;
    border-radius: 999px;
    background: var(--glow);
    color: #fff;
    font-weight: 900;
    font-size: 18px;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.4);
    pointer-events: none;
    z-index: 2;
  }
  .drop.last {
    min-width: 40px;
    height: 40px;
    line-height: 40px;
    font-size: 22px;
    box-shadow: 0 0 0 4px #fff, 0 0 18px #fff;
    animation: bob 0.7s ease-in-out infinite;
  }

  /* Helper badges in the corner. */
  .markers {
    position: absolute;
    right: -8px;
    top: -6px;
    display: flex;
    flex-direction: column;
    gap: 2px;
    z-index: 3;
    pointer-events: none;
  }
  .marker {
    background: #fff;
    border-radius: 999px;
    padding: 1px 6px;
    font-size: 15px;
    font-weight: 900;
    color: #333;
    box-shadow: 0 2px 5px rgba(0, 0, 0, 0.35);
    animation: bob 1.2s ease-in-out infinite;
    white-space: nowrap;
  }

  .sparkles span {
    position: absolute;
    left: 50%;
    top: 50%;
    font-size: 22px;
    pointer-events: none;
    animation: burst 1.1s ease-out forwards;
    z-index: 3;
  }

  .badge {
    position: absolute;
    left: 50%;
    top: -14px;
    transform: translateX(-50%);
    min-width: 26px;
    padding: 1px 7px;
    border-radius: 999px;
    background: rgba(0, 0, 0, 0.35);
    color: var(--ink);
    font-weight: 800;
    font-size: 15px;
    pointer-events: none;
  }
  .badge.below {
    top: auto;
    bottom: -14px;
  }
  .badge.store-badge {
    font-size: 22px;
    padding: 1px 12px;
    background: var(--owner);
    color: #fff;
  }
  @keyframes wiggle {
    0%, 100% { transform: rotate(-4deg) scale(1.05); }
    50% { transform: rotate(4deg) scale(1.08); }
  }
  /* A pocket gives a little squish as a rock lands in it. */
  @keyframes plop {
    30% { transform: scale(1.14, 0.9); }
    60% { transform: scale(0.95, 1.06); }
  }
  @keyframes bob {
    0%, 100% { translate: 0 0; }
    50% { translate: 0 -4px; }
  }
  @keyframes burst {
    from { transform: translate(-50%, -50%) scale(0.4); opacity: 1; }
    to { transform: translate(calc(-50% + var(--dx)), calc(-50% + var(--dy))) scale(1.3); opacity: 0; }
  }
</style>
