<script lang="ts">
  import type { Opponent } from './opponents';

  // The ladder of computer opponents: easiest first, a medal on each one
  // beaten, and "Next!" on the one after the strongest beaten so far. Small
  // tiles in one row; what the picked one is like shows underneath.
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
  let pickedStep = $derived(Math.max(0, opponents.findIndex((o) => o.level === selected)));
  let picked = $derived(opponents[pickedStep]);
</script>

<div class="opponents" style="--count:{opponents.length}">
  {#each opponents as opponent, step (opponent.level)}
    <button class="opponent" class:picked={selected === opponent.level} onclick={() => onpick(opponent.level)}
      title="Level {step + 1}: {opponent.blurb}">
      {#if hasBeaten(opponent.level)}<span class="medal" title="You beat {opponent.name}!">🏅</span>{/if}
      {#if nextUp === opponent.level}<span class="next-up">Next!</span>{/if}
      <span class="face">{opponent.face}</span>
      <span class="name">{opponent.name}</span>
      <small>{step + 1}</small>
    </button>
  {/each}
</div>
{#if picked}
  <p class="about">
    <b>{picked.face} {picked.name}, level {pickedStep + 1}:</b> {picked.blurb}
    {#if !hasBeaten(picked.level)}<span class="note">Beat it to earn its sticker!</span>{/if}
  </p>
{/if}

<style>
  /* Always one row: the tiles shrink rather than wrap. */
  .opponents {
    display: grid;
    grid-template-columns: repeat(var(--count), minmax(0, 66px));
    gap: 5px;
    justify-content: center;
    padding-top: 6px;
  }
  .opponent {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    min-width: 0;
    padding: 4px 1px 3px;
    font: inherit;
    font-weight: 800;
    border-radius: 16px;
    border: 3px solid transparent;
    background: #fff;
    cursor: pointer;
    color: #3d2a5c;
    transition: transform 0.15s;
  }
  .opponent:hover {
    transform: translateY(-2px);
  }
  .opponent.picked {
    border-color: #ff5fa2;
    box-shadow: 0 0 0 3px #ffd1e6, 0 6px 16px rgba(0, 0, 0, 0.15);
    transform: translateY(-2px);
  }
  .face {
    font-size: 30px;
    line-height: 1.1;
  }
  .name {
    font-size: 12px;
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  small {
    font-size: 11px;
    opacity: 0.55;
  }
  .medal {
    position: absolute;
    top: -8px;
    right: -6px;
    font-size: 20px;
    filter: drop-shadow(0 2px 2px rgba(0, 0, 0, 0.3));
  }
  .next-up {
    position: absolute;
    top: -11px;
    left: 50%;
    translate: -50% 0;
    background: #2fbf71;
    color: #fff;
    font-size: 11px;
    font-weight: 900;
    padding: 1px 7px;
    border-radius: 999px;
    white-space: nowrap;
    animation: nudge 1.4s ease-in-out infinite;
  }
  .about {
    margin: 8px 4px 0;
    text-align: center;
    font-size: 15px;
    color: #3d2a5c;
    min-height: 2.6em;
  }
  .note {
    display: block;
    font-size: 13px;
    opacity: 0.7;
  }
  @keyframes nudge {
    50% { transform: translateY(-3px); }
  }
</style>
