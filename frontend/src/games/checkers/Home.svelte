<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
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

  {#snippet rules()}
    <li>⬛ Pieces only stand on the dark squares. Each player has 12. The first player starts.</li>
    <li>↗️ Move one square diagonally forward, onto an empty square.</li>
    <li>💥 Jump over an enemy piece next to you, onto the empty square behind it, to capture it.</li>
    <li>🔁 After a jump, if the same piece can jump again, it keeps going!</li>
    <li>✅ If you can jump, you must. (You can switch this rule off in the menu.)</li>
    <li>👑 Reach the far side and your piece becomes a king. Kings move and jump backwards too. Being crowned ends your turn.</li>
    <li>🏁 You win when the other player has no pieces left, or can't move. 40 moves each with no capture and no man moving is a draw.</li>
  {/snippet}
</Menu>
