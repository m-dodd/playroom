<script lang="ts">
  import { settings, saveSettings } from './settings.svelte';
  import { BOARDS } from './themes';

  function pick(key: string) {
    settings.board = key;
    saveSettings();
  }
</script>

<div class="swatches">
  {#each BOARDS as board (board.key)}
    <button class="swatch" class:picked={settings.board === board.key} onclick={() => pick(board.key)}>
      <span
        class="preview"
        style="border-color:{board.rim};background:repeating-conic-gradient({board.dark} 0 25%, {board.light} 0 50%) 0 0 / 24px 24px"
      >
        <span class="icon">{board.icon}</span>
      </span>
      {board.name}
    </button>
  {/each}
</div>

<style>
  .preview {
    width: 52px;
    height: 52px;
    border-radius: 8px;
    border: 4px solid;
    display: grid;
    place-items: center;
  }
  .icon {
    font-size: 22px;
    filter: drop-shadow(0 1px 2px rgba(0, 0, 0, 0.4));
  }
</style>
