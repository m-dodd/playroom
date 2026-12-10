<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
  import Rules from './Rules.svelte';
  import type { HomeProps } from '../../shared/Session.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import { HELPERS, type Role, saveSettings, settings } from './settings.svelte';
  import ThemePicker from './ThemePicker.svelte';
  import { themeByKey } from './themes';

  // Fox and Geese's menu: the shared menu plus the animals and which side you play.
  let props: HomeProps = $props();

  let theme = $derived(themeByKey(settings.theme));

  function setRole(role: Role) {
    settings.role = role;
    saveSettings();
  }
</script>

<Menu
  {...props}
  game="fox"
  title="Fox and Geese"
  background={theme.page}
  {settings}
  save={saveSettings}
  opponents={OPPONENTS}
  helpers={HELPERS}
  book={STICKERS}
  {Rules}
>
  {#snippet look()}
    <section>
      <h2>Who's the hunter?</h2>
      <ThemePicker />
    </section>
  {/snippet}

  {#snippet options()}
    <label>
      {settings.players === 2 ? 'Player 1 plays' : 'You play'}
      <span class="segmented">
        <button class:picked={settings.role === 'fox'} onclick={() => setRole('fox')} title="One hunter: catch the geese!">
          {theme.hunter} The hunter
        </button>
        <button class:picked={settings.role === 'geese'} onclick={() => setRole('geese')} title="13 of you: trap the hunter!">
          {theme.flock} The flock
        </button>
      </span>
    </label>
  {/snippet}
</Menu>
