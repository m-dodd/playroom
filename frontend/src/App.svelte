<script lang="ts">
  import Home from './lib/Home.svelte';
  import Game from './lib/Game.svelte';

  let screen: 'home' | 'game' = $state('home');
</script>

{#if screen === 'home'}
  <Home onplay={() => (screen = 'game')} />
{:else}
  <Game onmenu={() => (screen = 'home')} />
{/if}
