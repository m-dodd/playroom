<script lang="ts" module>
  import type { Sticker } from './stickers.svelte';

  /** One big moment on screen. The game waits EFFECT_MS[kind] before carrying on. */
  export type Effect =
    | { id: number; kind: 'steal'; face: string; word: string; rocks: number; color: string; fromRight: boolean }
    | { id: number; kind: 'freeTurn'; chain: number; name: string; color: string }
    | { id: number; kind: 'sticker'; sticker: Sticker };

  // Slow enough for a 5-year-old to watch the whole thing. Every animation below is
  // timed from these numbers (passed in as --ms), so CSS and the game never drift apart.
  export const EFFECT_MS = { steal: 3200, freeTurn: 2600, sticker: 3000 } as const;
</script>

<script lang="ts">
  interface Props {
    effect: Effect | null;
  }
  let { effect }: Props = $props();
</script>

{#if effect}
  {#key effect.id}
    <div class="stage" aria-live="polite" style="--ms:{EFFECT_MS[effect.kind]}ms">
      {#if effect.kind === 'steal'}
        <!-- A character dashes across the board and grabs the rocks. -->
        <div class="runner" class:from-right={effect.fromRight}>{effect.face}</div>
        <div class="burst" style="--color:{effect.color}">
          <span class="word">{effect.word}</span>
          <span class="amount">+{effect.rocks}</span>
        </div>
      {:else if effect.kind === 'freeTurn'}
        <div class="rocket">🚀</div>
        <div class="trail">✨ ⭐ ✨</div>
        <div class="banner" style="--color:{effect.color}">
          Go again{effect.name ? `, ${effect.name}` : ''}!{effect.chain > 1 ? ` x${effect.chain} 🔥` : ''}
        </div>
      {:else}
        <div class="sticker-card">
          <div class="sticker-title">New sticker!</div>
          <div class="sticker-face">{effect.sticker.face}</div>
          <div class="sticker-name">{effect.sticker.name}</div>
        </div>
      {/if}
    </div>
  {/key}
{/if}

<style>
  .stage {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 8;
    overflow: hidden;
  }

  /* Steal */
  .runner {
    position: absolute;
    top: 30%;
    left: 0;
    font-size: 180px;
    line-height: 1;
    filter: drop-shadow(0 10px 12px rgba(0, 0, 0, 0.35));
    animation: run-right var(--ms) ease-in-out forwards;
  }
  .runner.from-right {
    animation-name: run-left;
  }
  .burst {
    position: absolute;
    left: 50%;
    top: 22%;
    translate: -50% 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 18px 40px;
    background: #fff36b;
    border: 6px solid var(--color);
    border-radius: 40% 60% 45% 55% / 55% 45% 60% 40%;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
    animation: pop-in 0.45s calc(var(--ms) * 0.24) cubic-bezier(0.3, 1.6, 0.6, 1) both,
      fade-out 0.4s calc(var(--ms) - 0.45s) forwards;
  }
  .word {
    font-size: 64px;
    font-weight: 900;
    color: var(--color);
    -webkit-text-stroke: 2px #222;
    letter-spacing: 2px;
    transform: rotate(-6deg);
  }
  .amount {
    font-size: 40px;
    font-weight: 900;
    color: #222;
  }

  /* Free turn */
  .rocket {
    position: absolute;
    left: 50%;
    bottom: -160px;
    font-size: 130px;
    translate: -50% 0;
    animation: launch calc(var(--ms) * 0.9) ease-in forwards;
  }
  .trail {
    position: absolute;
    left: 50%;
    bottom: 0;
    translate: -50% 0;
    font-size: 40px;
    animation: launch calc(var(--ms) * 0.9) 0.15s ease-in forwards;
  }
  .banner {
    position: absolute;
    left: 50%;
    top: 34%;
    translate: -50% 0;
    padding: 14px 34px;
    border-radius: 999px;
    background: var(--color);
    color: #fff;
    font-size: 46px;
    font-weight: 900;
    white-space: nowrap;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
    animation: pop-in 0.45s cubic-bezier(0.3, 1.6, 0.6, 1) both, fade-out 0.4s calc(var(--ms) - 0.45s) forwards;
  }

  /* Sticker */
  .sticker-card {
    position: absolute;
    left: 50%;
    top: 26%;
    translate: -50% 0;
    background: #fff;
    border: 6px dashed #ffb703;
    border-radius: 32px;
    padding: 18px 40px;
    text-align: center;
    box-shadow: 0 14px 40px rgba(0, 0, 0, 0.35);
    animation: pop-in 0.45s cubic-bezier(0.3, 1.6, 0.6, 1) both, fade-out 0.4s calc(var(--ms) - 0.45s) forwards;
  }
  .sticker-title {
    font-size: 28px;
    font-weight: 900;
    color: #ff4f9a;
  }
  .sticker-face {
    font-size: 110px;
    animation: spin-in 1.1s ease-out;
  }
  .sticker-name {
    font-size: 30px;
    font-weight: 900;
    color: #3d2a5c;
  }

  @keyframes run-right {
    0% { transform: translateX(-220px) scaleX(-1) rotate(0deg); }
    20% { transform: translateX(20vw) scaleX(-1) rotate(-8deg) translateY(-20px); }
    40% { transform: translateX(38vw) scaleX(-1) rotate(8deg); }
    55% { transform: translateX(42vw) scaleX(-1.15) scaleY(1.15); }
    100% { transform: translateX(110vw) scaleX(-1) rotate(-8deg); }
  }
  @keyframes run-left {
    0% { transform: translateX(110vw) rotate(0deg); }
    20% { transform: translateX(65vw) rotate(8deg) translateY(-20px); }
    40% { transform: translateX(46vw) rotate(-8deg); }
    55% { transform: translateX(42vw) scale(1.15); }
    100% { transform: translateX(-240px) rotate(8deg); }
  }
  @keyframes launch {
    0% { transform: translateY(0) rotate(-45deg); }
    100% { transform: translateY(-130vh) rotate(-45deg); }
  }
  @keyframes pop-in {
    from { transform: scale(0.2); opacity: 0; }
  }
  @keyframes fade-out {
    to { opacity: 0; transform: scale(1.2); }
  }
  @keyframes spin-in {
    from { transform: rotate(-360deg) scale(0.2); }
  }
</style>
