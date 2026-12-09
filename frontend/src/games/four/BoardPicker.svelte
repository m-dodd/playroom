<script lang="ts">
  import { saveSettings, settings } from './settings.svelte';
  import { BOARDS } from './themes';

  function pick(key: string) {
    settings.board = key;
    saveSettings();
  }
</script>

<div class="swatches">
  {#each BOARDS as board (board.key)}
    <button class="swatch" class:picked={settings.board === board.key} onclick={() => pick(board.key)}>
      <span class="preview" style="background:{board.frame};border-color:{board.rim}">
        {#each [0, 1, 2] as hole (hole)}<span class="hole" style="background:{board.hole}"></span>{/each}
      </span>
      {board.name}
    </button>
  {/each}
</div>

<style>
  .preview {
    display: flex;
    gap: 4px;
    padding: 6px 8px;
    border-radius: 10px;
    border: 3px solid;
  }
  .hole {
    width: 14px;
    height: 14px;
    border-radius: 50%;
  }
</style>
