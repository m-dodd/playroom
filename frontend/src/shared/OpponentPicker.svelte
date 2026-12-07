<script lang="ts">
  import type { Opponent } from './opponents';

  // The ladder of computer opponents: easiest first, a medal on each one
  // beaten, and "Next up!" on the one after the strongest beaten so far.
  interface Props {
    opponents: Opponent[];
    selected: string;
    hasBeaten: (level: string) => boolean;
    onpick: (level: string) => void;
  }
  let { opponents, selected, hasBeaten, onpick }: Props = $props();

  let nextUp = $derived.by(() => {
    const strongestBeaten = opponents.findLastIndex((o) => hasBeaten(o.level));
    return opponents[strongestBeaten + 1]?.level ?? null;
  });
</script>

<p class="ladder-note">Easiest first. Beat one to earn its sticker, then try the next!</p>
<div class="opponents">
  {#each opponents as opponent, step (opponent.level)}
    <button class="opponent" class:picked={selected === opponent.level} onclick={() => onpick(opponent.level)}>
      {#if hasBeaten(opponent.level)}<span class="medal" title="You beat {opponent.name}!">🏅</span>{/if}
      {#if nextUp === opponent.level}<span class="next-up">Next up!</span>{/if}
      <span class="face">{opponent.face}</span>
      {opponent.name}
      <small>Level {step + 1}</small>
      <small class="blurb">{opponent.blurb}</small>
    </button>
  {/each}
</div>

<style>
  .ladder-note {
    margin: -4px 0 10px;
    text-align: center;
    font-weight: 700;
    color: #3d2a5c;
    opacity: 0.75;
  }
  .opponents {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    justify-content: center;
  }
  .opponent {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 2px;
    width: 160px;
    padding: 10px 10px 12px;
    font-size: 20px;
    font-weight: 800;
    border-radius: 22px;
    border: 4px solid transparent;
    background: #fff;
    cursor: pointer;
    color: #3d2a5c;
  }
  .opponent.picked {
    border-color: #ff5fa2;
    box-shadow: 0 0 0 3px #ffd1e6, 0 6px 16px rgba(0, 0, 0, 0.15);
    transform: translateY(-2px);
  }
  .face {
    font-size: 36px;
  }
  small {
    font-size: 13px;
    text-transform: uppercase;
    opacity: 0.6;
  }
  small.blurb {
    text-transform: none;
    opacity: 0.8;
    font-weight: 600;
  }
  .medal {
    position: absolute;
    top: -8px;
    right: -6px;
    font-size: 30px;
    filter: drop-shadow(0 2px 2px rgba(0, 0, 0, 0.3));
  }
  .next-up {
    position: absolute;
    top: -12px;
    left: 50%;
    translate: -50% 0;
    background: #2fbf71;
    color: #fff;
    font-size: 13px;
    font-weight: 900;
    padding: 2px 10px;
    border-radius: 999px;
    white-space: nowrap;
    animation: nudge 1.4s ease-in-out infinite;
  }
  @keyframes nudge {
    50% { transform: translateY(-3px); }
  }
</style>
