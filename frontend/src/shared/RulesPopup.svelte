<script lang="ts">
  import type { Component } from 'svelte';
  import Popup from './Popup.svelte';

  // "How to play" in a pop-up, from the menu or from the ❓ Rules button in a
  // game. Each game writes its rules once, as a Rules.svelte of <li>s.
  interface Props {
    title: string;
    Rules: Component;
    onclose: () => void;
  }
  let { title, Rules, onclose }: Props = $props();
</script>

<Popup {onclose}>
  <h2 class="title">How to play {title}</h2>
  <ul class="rules"><Rules /></ul>
  <button class="pill got-it" onclick={onclose}>👍 Got it!</button>
</Popup>

<style>
  .title {
    margin: 0 40px 6px;
    text-align: center;
    color: #3d2a5c;
  }
  .rules {
    padding: 4px 12px;
    font-size: 18px;
    line-height: 1.6;
    color: #333;
    list-style: none;
  }
  .rules :global(li) {
    margin-bottom: 6px;
  }
  .rules :global(b) {
    color: #3d2a5c;
  }
  .got-it {
    display: block;
    margin: 8px auto 0;
    font-size: 18px;
  }
</style>
