<script lang="ts">
  import type { GameState, Helpers } from './api';
  import { FUELS } from './look';
  import StationCard from './StationCard.svelte';

  // The two markets: stations for sale (the first few can be picked, the rest
  // are a preview), and the fuel markets with the price of the next unit.
  interface Props {
    state: GameState;
    helpers: Helpers | null;
    pickable: number[]; // stations you can pick now
    showWorth: boolean;
    hintedStation: number | null;
    onpick: (number: number) => void;
  }
  let { state, helpers, pickable, showWorth, hintedStation, onpick }: Props = $props();

  const buyable = $derived(new Set(state.buyable));
  const best = $derived(showWorth && helpers && pickable.length ? helpers.best_station : null);
</script>

<section class="market">
  <h3>
    Power stations
    <small>{state.step === 1 ? 'first four can be picked' : 'step 2: all six can be picked'}</small>
  </h3>
  <div class="stations">
    {#each state.market as number (number)}
      <StationCard
        {number}
        small
        dim={!buyable.has(number)}
        glow={pickable.includes(number)}
        chosen={state.station === number || hintedStation === number}
        star={best === number}
        onpick={pickable.includes(number) ? () => onpick(number) : undefined}
      />
    {/each}
  </div>
</section>

<section class="market">
  <h3>Fuel <small>price of the next unit</small></h3>
  <div class="fuels">
    {#each FUELS as fuel, kind (kind)}
      <div class="fuel" style="--fuel:{fuel.color}" title="{fuel.name}: {state.stock[kind]} for sale. Restocks +{state.resupply[kind]} each pay day.">
        <span class="icon">{fuel.icon}</span>
        <span class="price">{state.prices[kind] ?? '-'}</span>
        <span class="stock">{state.stock[kind]} left</span>
        <span class="bar"><i style="width:{(state.stock[kind] / state.slots[kind].length) * 100}%"></i></span>
      </div>
    {/each}
  </div>
</section>

<style>
  .market {
    background: rgba(255, 255, 255, 0.9);
    border-radius: 14px;
    padding: 6px 10px 8px;
  }
  h3 {
    margin: 0 0 4px;
    font-size: 15px;
  }
  h3 small {
    font-weight: 600;
    opacity: 0.65;
    margin-left: 4px;
  }
  .stations {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    padding-top: 6px;
  }
  .fuels {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
  }
  .fuel {
    display: grid;
    grid-template-columns: auto auto 1fr;
    align-items: center;
    gap: 0 6px;
    padding: 3px 8px;
    border-radius: 10px;
    border: 2px solid var(--fuel);
    font-weight: 800;
  }
  .icon {
    font-size: 20px;
  }
  .price {
    font-size: 20px;
    color: var(--fuel);
  }
  .stock {
    font-size: 12px;
    text-align: right;
    opacity: 0.75;
  }
  .bar {
    grid-column: 1 / -1;
    height: 5px;
    border-radius: 3px;
    background: #e5e5e5;
    overflow: hidden;
  }
  .bar i {
    display: block;
    height: 100%;
    background: var(--fuel);
  }
</style>
