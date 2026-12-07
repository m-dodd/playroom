<script lang="ts">
  import { PLAYER_COLORS } from '../../shared/players';
  import { settings, saveSettings } from './settings.svelte';
  import { PIECES } from './themes';

  function pick(key: string) {
    settings.pieces = key;
    saveSettings();
  }
</script>

<div class="swatches">
  {#each PIECES as set (set.key)}
    <button class="swatch" class:picked={settings.pieces === set.key} onclick={() => pick(set.key)}>
      <span class="pair">
        {#each [0, 1] as player (player)}
          {#if set.faces}
            <span class="face">{set.faces[player]}</span>
          {:else}
            <span class="disc" style="background:{PLAYER_COLORS[player]}"></span>
          {/if}
        {/each}
      </span>
      {set.name}
    </button>
  {/each}
</div>

<style>
  .pair {
    display: flex;
    gap: 4px;
    height: 46px;
    align-items: center;
  }
  .face {
    font-size: 28px;
  }
  .disc {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    box-shadow: inset 0 -4px 0 rgba(0, 0, 0, 0.25);
  }
</style>
