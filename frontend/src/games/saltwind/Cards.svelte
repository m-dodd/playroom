<script lang="ts">
  import { RESOURCES } from './look';

  // A row of resource cards with counts. With `picked` and `onchange` each card
  // gets − / + buttons, for choosing cards (to offer, to ask for, to throw away).
  interface Props {
    hand: number[];
    picked?: number[];
    limit?: number[]; // the most of each that can be picked (default: what's in the hand)
    onchange?: (picked: number[]) => void;
    small?: boolean;
    gained?: number[]; // cards just collected: each gets a "+N" badge
  }
  let { hand, picked, limit, onchange, small = false, gained }: Props = $props();

  function step(resource: number, by: number) {
    if (!picked || !onchange) return;
    const next = [...picked];
    const most = (limit ?? hand)[resource];
    next[resource] = Math.max(0, Math.min(most, next[resource] + by));
    onchange(next);
  }
</script>

<div class="cards" class:small>
  {#each RESOURCES as resource, r (r)}
    <div class="card" style="--card:{resource.card}" class:empty={hand[r] === 0 && !picked} title={resource.name}>
      <span class="icon">{resource.icon}</span>
      <span class="count">{hand[r]}</span>
      <span class="label">{resource.name}</span>
      {#if gained?.[r]}<span class="gain">+{gained[r]}</span>{/if}
      {#if picked && onchange}
        <div class="stepper">
          <button onclick={() => step(r, -1)} disabled={picked[r] === 0}>−</button>
          <b>{picked[r]}</b>
          <button onclick={() => step(r, 1)} disabled={picked[r] >= (limit ?? hand)[r]}>+</button>
        </div>
      {/if}
    </div>
  {/each}
</div>

<style>
  .cards {
    display: flex;
    gap: 8px;
  }
  .card {
    width: 88px;
    border-radius: 10px;
    background: var(--card);
    color: #fff;
    text-align: center;
    padding: 8px 2px;
    box-shadow: 0 3px 0 rgba(0, 0, 0, 0.25);
    border: 2px solid rgba(255, 255, 255, 0.6);
    position: relative;
  }
  .gain {
    position: absolute;
    top: -12px;
    right: -8px;
    background: #2fb34d;
    color: #fff;
    font-weight: 900;
    font-size: 16px;
    border-radius: 999px;
    padding: 2px 7px;
    border: 2px solid #fff;
    animation: pop 0.4s ease-out;
  }
  @keyframes pop {
    0% { transform: scale(0.2); }
    70% { transform: scale(1.3); }
    100% { transform: scale(1); }
  }
  .card.empty {
    opacity: 0.35;
  }
  .small .card {
    width: 68px;
    padding: 4px 2px;
  }
  .icon {
    display: block;
    font-size: 44px;
    line-height: 1.15;
  }
  .small .icon {
    font-size: 32px;
  }
  .count {
    font-size: 28px;
    font-weight: 900;
  }
  .label {
    display: block;
    font-size: 13px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  .small .label {
    font-size: 11px;
  }
  .small .count {
    font-size: 22px;
  }
  .stepper {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 3px;
    margin-top: 4px;
    background: rgba(255, 255, 255, 0.9);
    color: #222;
    border-radius: 8px;
  }
  .stepper button {
    border: none;
    background: none;
    font-size: 18px;
    font-weight: 900;
    cursor: pointer;
    padding: 0 4px;
  }
  .stepper button:disabled {
    opacity: 0.25;
    cursor: default;
  }
</style>
