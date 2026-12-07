<script lang="ts">
  import type { Snippet } from 'svelte';
  import { fly, fade } from 'svelte/transition';
  import HelperToggles, { type Helper } from './HelperToggles.svelte';
  import type { Speed } from './settings.svelte';
  import SpeedPicker from './SpeedPicker.svelte';
  import * as sound from './sound';

  // The in-game settings. Everything here changes the game you are playing right
  // away; the game waits (nothing moves) while this sheet is open. Helpers,
  // speed and sound are the same for every game; `children` adds the game's
  // own sections (Pockets: board and rocks).
  interface Props {
    settings: { speed: Speed; muted: boolean };
    save: () => void;
    helpers: Helper[];
    note: string; // what can only be changed from the menu
    onclose: () => void;
    children?: Snippet;
  }
  let { settings, save, helpers, note, onclose, children }: Props = $props();

  function setMuted(muted: boolean) {
    settings.muted = muted;
    sound.setMuted(muted);
    save();
  }

  function closeOnEscape(event: KeyboardEvent) {
    if (event.key === 'Escape') onclose();
  }
</script>

<svelte:window onkeydown={closeOnEscape} />

<div class="backdrop" transition:fade={{ duration: 150 }} onclick={onclose} role="presentation"></div>
<div class="sheet" transition:fly={{ y: 40, duration: 200 }} role="dialog" aria-label="Settings">
  <div class="top">
    <h2>⚙️ Settings</h2>
    <span class="paused">⏸ Game is waiting</span>
  </div>

  <section>
    <h3>Helpers</h3>
    <HelperToggles {helpers} {settings} {save} />
  </section>

  <section class="row">
    <label>Speed <SpeedPicker {settings} {save} /></label>
    <label>
      Sound
      <span class="segmented">
        <button class:picked={!settings.muted} onclick={() => setMuted(false)}>🔊 On</button>
        <button class:picked={settings.muted} onclick={() => setMuted(true)}>🔇 Off</button>
      </span>
    </label>
  </section>

  {@render children?.()}

  <p class="note">{note}</p>

  <button class="big done" onclick={onclose}>Done ✓</button>
</div>

<style>
  .backdrop {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.35);
    z-index: 20;
  }
  .sheet {
    position: fixed;
    left: 50%;
    top: 3vh;
    translate: -50% 0;
    width: min(94vw, 900px);
    max-height: 94vh;
    overflow-y: auto;
    box-sizing: border-box;
    background: #f7f1ff;
    border-radius: 30px;
    padding: 14px 20px 22px;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35);
    z-index: 21;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 12px;
    color: #3d2a5c;
  }
  .top {
    display: flex;
    align-items: center;
    gap: 16px;
  }
  h2 {
    margin: 0;
    font-size: 30px;
  }
  .paused {
    font-weight: 800;
    font-size: 15px;
    background: #fff3c4;
    padding: 4px 12px;
    border-radius: 999px;
  }
  .sheet :global(h3) {
    margin: 0 0 8px;
    font-size: 20px;
    text-align: center;
  }
  .sheet :global(section) {
    width: 100%;
    background: rgba(255, 255, 255, 0.7);
    border-radius: 22px;
    padding: 10px 14px 14px;
    box-sizing: border-box;
  }
  .row {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 14px 36px;
    font-weight: 800;
    font-size: 18px;
    padding-top: 14px;
  }
  .row label {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .note {
    margin: 0;
    font-size: 15px;
    text-align: center;
    opacity: 0.8;
  }
  .done {
    font-size: 26px;
    padding: 12px 50px;
  }
</style>
