<script lang="ts">
  import { saveSettings, settings } from './settings.svelte';
  import { THEMES } from './themes';

  function pick(key: string) {
    settings.theme = key;
    saveSettings();
  }
</script>

<div class="swatches">
  {#each THEMES as theme (theme.key)}
    <button class="swatch" class:picked={settings.theme === theme.key} onclick={() => pick(theme.key)}>
      <span class="preview" style="background:{theme.ground}">{theme.hunter}{theme.flock}</span>
      {theme.name}
    </button>
  {/each}
</div>

<style>
  .preview {
    display: block;
    padding: 4px 8px;
    border-radius: 10px;
    font-size: 22px;
    letter-spacing: 2px;
  }
</style>
