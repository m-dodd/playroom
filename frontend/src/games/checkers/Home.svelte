<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
  import Rules from './Rules.svelte';
  import PiecePicker from '../../shared/PiecePicker.svelte';
  import type { HomeProps } from '../../shared/Session.svelte';
  import BoardPicker from './BoardPicker.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import { HELPERS, saveSettings, settings } from './settings.svelte';
  import { boardByKey } from './themes';

  // Checkers' menu: the shared menu plus boards, pieces and the must-jump rule.
  let props: HomeProps = $props();

  function setMustJump(on: boolean) {
    settings.mustJump = on;
    saveSettings();
  }
</script>

<Menu
  {...props}
  game="checkers"
  title="Checkers"
  background={boardByKey(settings.board).page}
  {settings}
  save={saveSettings}
  opponents={OPPONENTS}
  helpers={HELPERS}
  book={STICKERS}
  {Rules}
>
  {#snippet look()}
    <section>
      <h2>Pick a board</h2>
      <BoardPicker />
    </section>
    <section>
      <h2>Pick your pieces</h2>
      <PiecePicker {settings} save={saveSettings} />
    </section>
  {/snippet}

  {#snippet options()}
    <label>
      Must jump
      <span class="segmented">
        <button class:picked={settings.mustJump} onclick={() => setMustJump(true)} title="The real rule: if you can jump, you have to">
          ✅ On
        </button>
        <button class:picked={!settings.mustJump} onclick={() => setMustJump(false)} title="Easier: jumping is up to you">
          🙂 Off
        </button>
      </span>
    </label>
  {/snippet}
</Menu>
