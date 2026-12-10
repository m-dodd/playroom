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
      <span class="preview">
        <span class="card" style="background:{theme.back}">{theme.pattern}</span>
        <span class="card face" style="background:{theme.question};color:{theme.ink}">7</span>
      </span>
      {theme.name}
    </button>
  {/each}
</div>

<style>
  .preview {
    display: flex;
    gap: 4px;
    padding: 4px;
  }
  .card {
    width: 26px;
    height: 34px;
    border-radius: 6px;
    display: grid;
    place-items: center;
    font-size: 14px;
    box-shadow: 0 2px 0 rgba(0, 0, 0, 0.2);
  }
  .face {
    font-weight: 900;
    font-size: 17px;
    border: 2px solid rgba(0, 0, 0, 0.12);
  }
</style>
