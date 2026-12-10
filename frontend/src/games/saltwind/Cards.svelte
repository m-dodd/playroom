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
  }
  let { hand, picked, limit, onchange, small = false }: Props = $props();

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
    width: 62px;
    border-radius: 10px;
    background: var(--card);
    color: #fff;
    text-align: center;
    padding: 6px 2px;
    box-shadow: 0 3px 0 rgba(0, 0, 0, 0.25);
    border: 2px solid rgba(255, 255, 255, 0.6);
  }
  .card.empty {
    opacity: 0.35;
  }
  .small .card {
    width: 50px;
    padding: 3px 2px;
  }
  .icon {
    display: block;
    font-size: 26px;
  }
  .small .icon {
    font-size: 20px;
  }
  .count {
    font-size: 20px;
    font-weight: 900;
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
