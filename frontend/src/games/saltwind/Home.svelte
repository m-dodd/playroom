<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
  import type { HomeProps } from '../../shared/Session.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import Rules from './Rules.svelte';
  import { HELPERS, saveSettings, settings, type Shape } from './settings.svelte';

  // Saltwind's menu: the shared menu (you against the computer only), plus the
  // table size and the island's shape.
  let props: HomeProps = $props();

  function setOpponents(count: 2 | 3) {
    settings.opponents = count;
    saveSettings();
  }

  function setShape(shape: Shape) {
    settings.shape = shape;
    saveSettings();
  }
</script>

<Menu
  {...props}
  game="saltwind"
  title="Saltwind"
  background="linear-gradient(180deg, #8fd3f4 0%, #c7ecf7 60%, #f4e3b5 100%)"
  {settings}
  save={saveSettings}
  opponents={OPPONENTS}
  helpers={HELPERS}
  book={STICKERS}
  soloOnly
  {Rules}
>
  {#snippet look()}
    <section>
      <h2>The island</h2>
      <span class="segmented">
        <button class:picked={settings.shape === 'wild'} onclick={() => setShape('wild')} title="A new coastline every game">
          🏝️ Wild coast
        </button>
        <button class:picked={settings.shape === 'round'} onclick={() => setShape('round')} title="A round island">
          ⭕ Round
        </button>
      </span>
    </section>
  {/snippet}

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
