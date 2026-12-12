<script lang="ts">
  import { fuelLook, STATIONS } from './look';

  // One power station: its number (also its starting price), what it burns, and
  // how many towns it can light. Fuel held (for your own stations) shows as dots.
  interface Props {
    number: number;
    held?: number; // units of its fuel stored here, when it is yours
    room?: number; // most units it can store
    glow?: boolean; // can be picked now
    star?: boolean; // the helper's best buy
    chosen?: boolean; // up for auction or hinted
    dim?: boolean; // in the market but not for sale yet
    small?: boolean;
    onpick?: () => void;
  }
  let { number, held, room, glow = false, star = false, chosen = false, dim = false, small = false, onpick }: Props =
    $props();

  const [kind, burn, lights] = $derived(STATIONS[number]);
  const look = $derived(fuelLook(kind));
</script>

<button
  class="card"
  class:glow
  class:chosen
  class:dim
  class:small
  disabled={!onpick}
  style="--fuel:{look.color}"
  title="Station {number}: {kind === 4 ? 'no fuel needed' : `burns ${burn} ${look.name}`}, lights {lights} town{lights === 1 ? '' : 's'}"
  onclick={() => onpick?.()}
>
  <span class="number">{number}</span>
  <span class="icon">{look.icon}</span>
  <span class="burn">{kind === 4 ? 'free' : `x${burn}`}</span>
  <span class="lights">💡{lights}</span>
  {#if star}<span class="star">⭐</span>{/if}
  {#if held !== undefined && kind !== 4}
    <span class="held" title="{held} of {room} fuel stored">
      {#each Array(room ?? 0) as _, slot (slot)}<i class:full={slot < held}></i>{/each}
    </span>
  {/if}
</button>

<style>
  .card {
    position: relative;
    display: grid;
    grid-template-columns: auto 1fr;
    gap: 0 6px;
    align-items: center;
    width: 86px;
    padding: 4px 6px 6px;
    border-radius: 10px;
    border: 3px solid var(--fuel);
    background: #fff;
    font-weight: 800;
    cursor: default;
    text-align: left;
  }
  .card.small {
    width: 72px;
    padding: 2px 5px 4px;
  }
  .number {
    grid-row: span 2;
    font-size: 26px;
    color: var(--fuel);
  }
  .small .number {
    font-size: 20px;
  }
  .icon {
    font-size: 16px;
    text-align: right;
  }
  .burn,
  .lights {
    font-size: 13px;
    text-align: right;
  }
  .lights {
    grid-column: 1 / -1;
    text-align: center;
    background: color-mix(in srgb, var(--fuel) 14%, white);
    border-radius: 6px;
  }
  .glow {
    cursor: pointer;
    box-shadow: 0 0 0 4px #ffd54a;
    animation: bob 1.2s ease-in-out infinite;
  }
  .chosen {
    box-shadow: 0 0 0 4px #2f7bff;
    transform: translateY(-3px);
  }
  .dim {
    opacity: 0.55;
  }
  .star {
    position: absolute;
    top: -10px;
    right: -6px;
    font-size: 18px;
  }
  .held {
    grid-column: 1 / -1;
    display: flex;
    gap: 2px;
    margin-top: 3px;
    flex-wrap: wrap;
  }
  .held i {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    border: 2px solid var(--fuel);
    box-sizing: border-box;
  }
  .held i.full {
    background: var(--fuel);
  }
  @keyframes bob {
    50% {
      transform: translateY(-3px);
    }
  }
</style>
