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
      <span class="preview" style="background:{theme.frame}">
        <span class="door" style="background:{theme.door}">3</span>
        <span class="door open" style="background:{theme.behind}">{theme.surprises[0]}</span>
      </span>
      {theme.name}
    </button>
  {/each}
</div>

<style>
  .preview {
    display: flex;
    gap: 4px;
    padding: 5px 7px;
    border-radius: 10px;
  }
  .door {
    width: 24px;
    height: 34px;
    border-radius: 8px 8px 3px 3px;
    display: grid;
    place-items: center;
    font-weight: 900;
    color: #fff;
    font-size: 16px;
  }
</style>
