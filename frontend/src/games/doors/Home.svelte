<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
  import Rules from './Rules.svelte';
  import type { HomeProps } from '../../shared/Session.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import { type Box, HELPERS, saveSettings, settings } from './settings.svelte';
  import ThemePicker from './ThemePicker.svelte';
  import { themeByKey } from './themes';

  // Number Doors' menu: the shared menu plus the doors' look and the box size.
  let props: HomeProps = $props();

  function setBox(box: Box) {
    settings.box = box;
    saveSettings();
  }
</script>

<Menu
  {...props}
  game="doors"
  title="Number Doors"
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
      <h2>What's behind the doors?</h2>
      <ThemePicker />
    </section>
  {/snippet}

  {#snippet options()}
    <label>
      Doors
      <span class="segmented">
        <button class:picked={settings.box === 'little'} onclick={() => setBox('little')} title="Doors 1 to 6, one die">
          🐣 1 to 6
        </button>
        <button class:picked={settings.box === 'classic'} onclick={() => setBox('classic')} title="Doors 1 to 9, two dice">
          🎲 1 to 9
        </button>
      </span>
    </label>
  {/snippet}
</Menu>
