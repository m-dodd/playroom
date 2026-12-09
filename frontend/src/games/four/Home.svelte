<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
  import Rules from './Rules.svelte';
  import PiecePicker from '../../shared/PiecePicker.svelte';
  import type { HomeProps } from '../../shared/Session.svelte';
  import BoardPicker from './BoardPicker.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import { HELPERS, saveSettings, settings } from './settings.svelte';
  import { boardByKey } from './themes';

  // Four in a Row's menu: the shared menu plus boards and discs.
  let props: HomeProps = $props();
</script>

<Menu
  {...props}
  game="four"
  title="Four in a Row"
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
      <h2>Pick your discs</h2>
      <PiecePicker {settings} save={saveSettings} />
    </section>
  {/snippet}
</Menu>
