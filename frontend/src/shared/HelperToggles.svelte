<script lang="ts" module>
  /** One on/off helper: `key` is a boolean field of the game's settings. */
  export interface Helper {
    key: string;
    icon: string;
    label: string;
    tip: string;
  }
</script>

<script lang="ts">
  // ON/OFF chips for a game's helpers. Each game lists its own helpers.
  interface Props {
    helpers: Helper[];
    settings: object; // the game's settings; each helper names one of its on/off fields
    save: () => void;
  }
  let { helpers, settings, save }: Props = $props();

  // Every game's settings are different, but a helper's key always names an
  // on/off (true/false) field, so this component can read and flip it.
  let flags = $derived(settings as Record<string, boolean>);

  function toggle(key: string) {
    flags[key] = !flags[key];
    save();
  }
</script>

<div class="toggles">
  {#each helpers as helper (helper.key)}
    <button class="toggle" class:on={flags[helper.key]} title={helper.tip} onclick={() => toggle(helper.key)}>
      <span class="icon">{helper.icon}</span>
      {helper.label}
      <span class="state">{flags[helper.key] ? 'ON' : 'OFF'}</span>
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
