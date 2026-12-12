<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
  import type { HomeProps } from '../../shared/Session.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import Rules from './Rules.svelte';
  import { HELPERS, saveSettings, settings } from './settings.svelte';

  // Spark Valley's menu: the shared menu (you against the computer only), plus
  // the table size.
  let props: HomeProps = $props();

  function setOpponents(count: 2 | 3) {
    settings.opponents = count;
    saveSettings();
  }
</script>

<Menu
  {...props}
  game="spark"
  title="Spark Valley"
  background="linear-gradient(180deg, #ffe9a8 0%, #fff6d6 55%, #d7efc9 100%)"
  {settings}
  save={saveSettings}
  opponents={OPPONENTS}
  helpers={HELPERS}
  book={STICKERS}
  soloOnly
  {Rules}
>
  {#snippet options()}
    <label>
      Rivals
      <span class="segmented">
        <button class:picked={settings.opponents === 2} onclick={() => setOpponents(2)}>2</button>
        <button class:picked={settings.opponents === 3} onclick={() => setOpponents(3)}>3</button>
      </span>
    </label>
  {/snippet}
</Menu>
