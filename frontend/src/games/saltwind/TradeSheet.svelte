<script lang="ts">
  import Popup from '../../shared/Popup.svelte';
  import type { GameState, Move } from './api';
  import Cards from './Cards.svelte';
  import { handText, RESOURCES, total } from './look';

  // Trading on your turn: with the bank (4 for 1, better at a harbor), or an
  // offer to everyone at the table. The offer's answers come back on the board.
  interface Props {
    position: GameState;
    offersLeft: number;
    onmove: (move: Move) => void;
    onclose: () => void;
  }
  let { position, offersLeft, onmove, onclose }: Props = $props();

  let hand = $derived(position.hands[0]);
  let give = $state([0, 0, 0, 0, 0]);
  let get = $state([0, 0, 0, 0, 0]);
  let bankGive: number | null = $state(null);

  // You can't give and ask for the same resource in one offer.
  let canOffer = $derived(
    offersLeft > 0 && total(give) > 0 && total(get) > 0 && give.every((g, r) => !(g && get[r])),
  );

  function bankTrade(getting: number) {
    if (bankGive === null) return;
    onmove(['bank', bankGive, getting]);
    bankGive = null;
  }

  function offer() {
    onmove(['offer', [...give], [...get]]);
    onclose();
  }
</script>

<Popup {onclose} wide>
  <h2>🤝 Trade</h2>

  <section>
    <h3>With the bank</h3>
    <p class="note">Tap what to give (your rate is under it), then what to get.</p>
    <div class="bank-row">
      {#each RESOURCES as resource, r (r)}
        <button
          class="bank-card"
          class:picked={bankGive === r}
          style="--card:{resource.card}"
          disabled={hand[r] < position.rates[r]}
          onclick={() => (bankGive = bankGive === r ? null : r)}
        >
          <span>{resource.icon}</span>
          <small>{position.rates[r]} for 1</small>
        </button>
      {/each}
    </div>
    {#if bankGive !== null}
      <div class="bank-row">
        <span class="arrow">{position.rates[bankGive]}{RESOURCES[bankGive].icon} for 1 ➜</span>
        {#each RESOURCES as resource, r (r)}
          {#if r !== bankGive}
            <button class="bank-card" style="--card:{resource.card}" disabled={position.bank[r] === 0}
                    onclick={() => bankTrade(r)}>
              <span>{resource.icon}</span>
            </button>
          {/if}
        {/each}
      </div>
    {/if}
  </section>

  <section>
    <h3>Offer to the table <small>({offersLeft} offer{offersLeft === 1 ? '' : 's'} left this turn)</small></h3>
    <div class="offer">
      <div>
        <b>You give</b>
        <Cards {hand} picked={give} onchange={(next) => (give = next)} small />
      </div>
      <div class="want">
        <b>You want</b>
        <Cards hand={[19, 19, 19, 19, 19]} picked={get} limit={[9, 9, 9, 9, 9]} onchange={(next) => (get = next)} small />
      </div>
    </div>
    <button class="big" disabled={!canOffer} onclick={offer}>
      {#if total(give) && total(get)}Offer {handText(give)} for {handText(get)}{:else}Pick what you give and want{/if}
    </button>
  </section>
</Popup>

<style>
  h2 {
    margin: 0 0 8px;
  }
  h3 {
    margin: 14px 0 6px;
  }
  .note {
    margin: 0 0 8px;
    color: #555;
  }
  .bank-row {
    display: flex;
    gap: 8px;
    align-items: center;
    flex-wrap: wrap;
    margin-bottom: 8px;
  }
  .bank-card {
    width: 66px;
    border-radius: 10px;
    border: 3px solid transparent;
    background: var(--card);
    color: #fff;
    font-weight: 800;
    padding: 6px 2px;
    cursor: pointer;
  }
  .bank-card span {
    display: block;
    font-size: 26px;
  }
  .bank-card:disabled {
    opacity: 0.3;
    cursor: default;
  }
  .bank-card.picked {
    border-color: #222;
    transform: translateY(-4px);
  }
  .arrow {
    font-weight: 800;
    font-size: 18px;
  }
  .offer {
    display: flex;
    gap: 24px;
    flex-wrap: wrap;
    margin-bottom: 12px;
  }
  .want :global(.count) {
    visibility: hidden; /* how many you want, not how many anyone has */
  }
</style>
