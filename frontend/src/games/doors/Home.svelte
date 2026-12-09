<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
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

  {#snippet rules()}
    <li>🚪 Each player has a row of doors, numbered 1 to 9. Everyone's doors start closed.</li>
    <li>🎲 On your turn, roll the dice. Then open doors that add up to the roll: a 7 could be the 7, or 3 + 4, or 1 + 2 + 4.</li>
    <li>🔁 Keep rolling and opening doors, until you roll a number you can't make. Then your turn is over.</li>
    <li>➕ Your score is the doors still closed, added up. The lower score wins!</li>
    <li>☝️ Once the 7, 8 and 9 are all open, you roll just one die.</li>
    <li>🏆 Open every door and you score 0, the best there is.</li>
    <li>😵 Can't see a way? Tap I'm stuck, and you'll see if there was one. That ends your turn.</li>
    <li>🐣 The little box has doors 1 to 6 and always uses one die: a good place to start.</li>
  {/snippet}
</Menu>
