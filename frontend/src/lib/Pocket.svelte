<script lang="ts">
  import { scale } from 'svelte/transition';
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
    onpick?: (index: number) => void;
  }

  let {
    index, count, theme, rockSet, isStore = false, playable = false,
    lit = false, hinted = false, badgeBelow = true, onpick,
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
</script>

<button
  class="pocket"
  class:store={isStore}
  class:playable
  class:lit
  class:hinted
  style="--pocket:{theme.pocket};--store:{theme.store};--glow:{theme.glow};--ink:{theme.ink}"
  disabled={!playable}
  onclick={() => onpick?.(index)}
  aria-label={`${isStore ? 'store' : 'pocket'} with ${count} rocks`}
>
  <div class="hole">
    {#each rocks as k (k)}
      <span class="rock {rockSet.style}" style={rockStyle(k)} in:scale={{ duration: 220, start: 1.8 }}>
        {#if rockSet.style === 'emoji'}{rockSet.colors[hash(index * 97 + k * 13) % rockSet.colors.length]}{/if}
      </span>
    {/each}
  </div>
  <span class="badge" class:below={badgeBelow} class:big={isStore}>{count}</span>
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
  .playable {
    cursor: pointer;
  }
  .playable .hole {
    box-shadow: inset 0 6px 14px rgba(0, 0, 0, 0.45), 0 0 0 3px var(--glow);
  }
  .playable:hover .hole {
    transform: scale(1.06);
    box-shadow: inset 0 6px 14px rgba(0, 0, 0, 0.45), 0 0 0 4px var(--glow), 0 0 22px var(--glow);
  }
  .lit .hole {
    box-shadow: inset 0 6px 14px rgba(0, 0, 0, 0.45), 0 0 0 4px #fff, 0 0 26px #fff;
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
  .badge.big {
    font-size: 22px;
    padding: 1px 12px;
  }
  @keyframes wiggle {
    0%, 100% { transform: rotate(-4deg) scale(1.05); }
    50% { transform: rotate(4deg) scale(1.08); }
  }
</style>
