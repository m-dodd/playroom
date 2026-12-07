<script lang="ts">
  import { settings, saveSettings, type Settings } from './settings.svelte';

  type HelperKey = 'showArrows' | 'showStars' | 'showDanger' | 'showPreview' | 'funEffects';

  const HELPERS: { key: HelperKey; icon: string; label: string; tip: string }[] = [
    { key: 'showArrows', icon: '➰', label: 'Arrows', tip: 'Show which way the rocks travel' },
    { key: 'showStars', icon: '⭐', label: 'Good moves', tip: 'Star free turns, show steals' },
    { key: 'showDanger', icon: '⚠️', label: 'Danger', tip: 'Warn about rocks that could be stolen' },
    { key: 'showPreview', icon: '👆', label: 'Where it lands', tip: 'Point at a pocket to see where its rocks go' },
    { key: 'funEffects', icon: '🦖', label: 'Fun effects', tip: 'Chomping characters, rockets, sparkles' },
  ];

  function toggle(key: HelperKey) {
    (settings as Settings)[key] = !settings[key];
    saveSettings();
  }
</script>

<div class="toggles">
  {#each HELPERS as helper (helper.key)}
    <button class="toggle" class:on={settings[helper.key]} title={helper.tip} onclick={() => toggle(helper.key)}>
      <span class="icon">{helper.icon}</span>
      {helper.label}
      <span class="state">{settings[helper.key] ? 'ON' : 'OFF'}</span>
    </button>
  {/each}
</div>

<style>
  .toggles {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    justify-content: center;
  }
  .toggle {
    display: flex;
    align-items: center;
    gap: 6px;
    font: inherit;
    font-size: 17px;
    font-weight: 800;
    padding: 8px 14px;
    border-radius: 999px;
    border: 3px solid #d9c8f0;
    background: #fff;
    color: #8a7a9e;
    cursor: pointer;
  }
  .toggle.on {
    border-color: #2fbf71;
    color: #3d2a5c;
    background: #eafff2;
  }
  .icon {
    font-size: 20px;
  }
  .state {
    font-size: 12px;
    padding: 1px 6px;
    border-radius: 999px;
    background: #ddd;
    color: #555;
  }
  .on .state {
    background: #2fbf71;
    color: #fff;
  }
</style>
