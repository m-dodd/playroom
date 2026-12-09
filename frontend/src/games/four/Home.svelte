<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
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

  {#snippet rules()}
    <li>🔵 Take turns dropping a disc into a column. It falls to the lowest empty hole.</li>
    <li>⭐ Get four of your discs in a line to win: across ↔️, up and down ↕️, or on a slant ↗️.</li>
    <li>🛡️ Watch the other player! If they have three in a line, drop a disc in the way.</li>
    <li>⚠️ Careful: dropping under the hole they need lets them win on top of your disc.</li>
    <li>🤝 If the board fills up with no four in a line, it's a draw.</li>
    <li>💡 Tip: the middle column is the best place to start. It's part of the most lines.</li>
  {/snippet}
</Menu>
