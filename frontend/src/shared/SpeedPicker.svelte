<script lang="ts">
  import type { Speed } from './settings.svelte';

  interface Props {
    settings: { speed: Speed };
    save: () => void;
  }
  let { settings, save }: Props = $props();

  const SPEEDS: { key: Speed; icon: string; tip: string }[] = [
    { key: 'slow', icon: '🐢', tip: 'Slow' },
    { key: 'normal', icon: '🚶', tip: 'Normal' },
    { key: 'fast', icon: '🐇', tip: 'Fast' },
  ];

  function pick(key: Speed) {
    settings.speed = key;
    save();
  }
</script>

<span class="segmented">
  {#each SPEEDS as speed (speed.key)}
    <button class:picked={settings.speed === speed.key} title={speed.tip} onclick={() => pick(speed.key)}>{speed.icon}</button>
  {/each}
</span>
