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
      <span class="preview" style="background:{board.board};border-color:{board.rim}">{board.icon}</span>
      {board.name}
    </button>
  {/each}
</div>

<style>
  .preview {
    width: 76px;
    height: 46px;
    border-radius: 24px;
    border: 4px solid;
    display: grid;
    place-items: center;
    font-size: 24px;
  }
</style>
