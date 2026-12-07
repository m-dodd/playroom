<script lang="ts">
  import Pocket from './Pocket.svelte';
  import { settings, saveSettings } from './settings.svelte';
  import { ROCKS, boardByKey } from './themes';

  // Each rock set is shown sitting in a pocket of the board that is picked now.
  let theme = $derived(boardByKey(settings.board));

  function pick(key: string) {
    settings.rocks = key;
    saveSettings();
  }
</script>

<div class="swatches">
  {#each ROCKS as rocks (rocks.key)}
    <button class="swatch" class:picked={settings.rocks === rocks.key} onclick={() => pick(rocks.key)}>
      <span class="rock-preview" style="background:{theme.board};border-color:{theme.rim}">
        <Pocket index={3} count={5} {theme} rockSet={rocks} />
      </span>
      {rocks.name}
    </button>
  {/each}
</div>

<style>
  .rock-preview {
    width: 70px;
    height: 70px;
    border-radius: 20px;
    border: 3px solid;
    padding: 2px;
    box-sizing: border-box;
  }
  .rock-preview :global(.badge) {
    display: none;
  }
</style>
