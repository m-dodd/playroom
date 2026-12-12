<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
  import type { HomeProps } from '../../shared/Session.svelte';
  import { OPPONENTS, STICKERS, STYLES, styleByKey } from './opponents.svelte';
  import Rules from './Rules.svelte';
  import { HELPERS, saveSettings, settings, type Shape } from './settings.svelte';

  // Saltwind's menu: the shared menu (you against the computer only), plus the
  // table size and the island's shape.
  let props: HomeProps = $props();

  function setOpponents(count: 2 | 3) {
    settings.opponents = count;
    saveSettings();
  }

  function setStyle(style: string) {
    settings.style = style;
    saveSettings();
  }

  function setMixed(mixed: boolean) {
    settings.mixed = mixed;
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
      <h2>Rival personalities</h2>
      <span class="segmented">
        <button class:picked={!settings.mixed} onclick={() => setMixed(false)}>Same for all</button>
        <button class:picked={settings.mixed} onclick={() => setMixed(true)}>🎭 Mix the table</button>
      </span>
      {#if settings.mixed}
        <p class="hint">Pick every rival yourself. The animal picker on the left is ignored.</p>
        {#each settings.rivals.slice(0, settings.opponents) as rival, i (i)}
          <div class="rival">
            <span class="seat">Rival {i + 1}</span>
            <select bind:value={rival.level} onchange={saveSettings} aria-label="Animal for rival {i + 1}">
              {#each OPPONENTS as animal (animal.level)}
                <option value={animal.level}>{animal.face} {animal.name}</option>
              {/each}
            </select>
            <select bind:value={rival.style} onchange={saveSettings} aria-label="Style for rival {i + 1}">
              {#each STYLES as style (style.key)}
                <option value={style.key}>{style.icon} {style.name}</option>
              {/each}
            </select>
          </div>
        {/each}
      {:else}
        <span class="segmented styles">
          {#each STYLES as style (style.key)}
            <button class:picked={settings.style === style.key} onclick={() => setStyle(style.key)} title={style.blurb}>
              {style.icon} {style.name}
            </button>
          {/each}
        </span>
        <p class="hint">{styleByKey(settings.style).blurb}</p>
      {/if}
    </section>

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

<style>
  .styles {
    flex-wrap: wrap;
  }
  .hint {
    margin: 6px 2px;
    font-size: 14px;
    opacity: 0.8;
  }
  .rival {
    display: flex;
    align-items: center;
    gap: 8px;
    margin: 6px 0;
  }
  .seat {
    width: 64px;
    font-weight: 700;
  }
  select {
    font: inherit;
    padding: 4px 6px;
    border-radius: 8px;
  }
</style>
