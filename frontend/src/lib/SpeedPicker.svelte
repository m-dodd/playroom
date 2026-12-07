<script lang="ts">
  import { settings, saveSettings, type Settings } from './settings.svelte';

  const SPEEDS: { key: Settings['speed']; icon: string; tip: string }[] = [
    { key: 'slow', icon: '🐢', tip: 'Slow' },
    { key: 'normal', icon: '🚶', tip: 'Normal' },
    { key: 'fast', icon: '🐇', tip: 'Fast' },
  ];

  function pick(key: Settings['speed']) {
    settings.speed = key;
    saveSettings();
  }
</script>

<span class="segmented">
  {#each SPEEDS as speed (speed.key)}
    <button class:picked={settings.speed === speed.key} title={speed.tip} onclick={() => pick(speed.key)}>{speed.icon}</button>
  {/each}
</span>
