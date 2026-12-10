<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
  import Rules from './Rules.svelte';
  import type { HomeProps } from '../../shared/Session.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import { DECKS, type Deck, HELPERS, type PairCount, saveSettings, settings } from './settings.svelte';
  import ThemePicker from './ThemePicker.svelte';
  import { themeByKey } from './themes';

  // Number Pairs' menu: the shared menu plus the card backs, the kind of
  // sums on the cards, and how many pairs.
  let props: HomeProps = $props();

  const PAIR_COUNTS: PairCount[] = [6, 8, 10];

  function setDeck(deck: Deck) {
    settings.deck = deck;
    saveSettings();
  }

  function setPairs(pairs: PairCount) {
    settings.pairs = pairs;
    saveSettings();
  }
</script>

<Menu
  {...props}
  game="pairs"
  title="Number Pairs"
  background={themeByKey(settings.theme).page}
  {settings}
  save={saveSettings}
  opponents={OPPONENTS}
  helpers={HELPERS}
  book={STICKERS}
  {Rules}
>
  {#snippet look()}
    <section>
      <h2>Card backs</h2>
      <ThemePicker />
    </section>
  {/snippet}

  {#snippet options()}
    <label>
      Cards
      <span class="segmented">
        {#each DECKS as deck (deck.key)}
          <button class:picked={settings.deck === deck.key} onclick={() => setDeck(deck.key)} title={deck.tip}>
            {deck.icon} {deck.name}
          </button>
        {/each}
      </span>
    </label>
    <label>
      Pairs
      <span class="segmented">
        {#each PAIR_COUNTS as count (count)}
          <button class:picked={settings.pairs === count} onclick={() => setPairs(count)} title="{count * 2} cards">
            {count}
          </button>
        {/each}
      </span>
    </label>
  {/snippet}
</Menu>
