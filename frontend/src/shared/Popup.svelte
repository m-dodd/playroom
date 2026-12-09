<script lang="ts">
  import type { Snippet } from 'svelte';

  // A card over a dimmed screen, for things that don't need to sit on the menu
  // all the time (the sticker book, how to play). Tap outside or ✖ to close.
  interface Props {
    onclose: () => void;
    wide?: boolean;
    children: Snippet;
  }
  let { onclose, wide = false, children }: Props = $props();
</script>

<svelte:window onkeydown={(event) => event.key === 'Escape' && onclose()} />

<div class="overlay" role="presentation" onclick={(event) => event.target === event.currentTarget && onclose()}>
  <div class="card" class:wide role="dialog">
    <button class="close" onclick={onclose} aria-label="Close">✖</button>
    {@render children()}
  </div>
</div>

<style>
  .overlay {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.35);
    display: grid;
    place-items: center;
    z-index: 20;
    padding: 16px;
  }
  .card {
    position: relative;
    background: #fff8ef;
    border-radius: 28px;
    padding: 18px 26px 22px;
    width: min(94vw, 760px);
    max-height: 90vh;
    overflow: auto;
    box-sizing: border-box;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35);
    animation: pop 0.3s cubic-bezier(0.3, 1.5, 0.6, 1);
  }
  .card.wide {
    width: min(96vw, 1100px);
  }
  .close {
    position: absolute;
    top: 10px;
    right: 12px;
    border: none;
    background: #fff;
    border-radius: 999px;
    width: 40px;
    height: 40px;
    font-size: 18px;
    cursor: pointer;
    box-shadow: 0 3px 0 rgba(0, 0, 0, 0.15);
  }
  @keyframes pop {
    from { transform: scale(0.7); opacity: 0; }
  }
</style>
