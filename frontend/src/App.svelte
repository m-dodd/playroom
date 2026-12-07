<script lang="ts">
  import Home from './lib/Home.svelte';
  import Game from './lib/Game.svelte';

  let screen: 'home' | 'game' = $state('home');
  // Bumped by "Play" so a brand new Game is made; "Back to my game" keeps the old one.
  let gameNumber = $state(0);
  // Who the unfinished game is between, or null when there isn't one to go back to.
  let gameInProgress: string | null = $state(null);

  function newGame() {
    gameNumber += 1;
    screen = 'game';
  }
</script>

<!-- The game stays mounted (hidden and paused) while the menu shows, so it can be resumed. -->
{#if gameNumber > 0}
  <div hidden={screen !== 'game'}>
    {#key gameNumber}
      <Game
        paused={screen !== 'game'}
        onmenu={() => (screen = 'home')}
        onstatus={(inProgress) => (gameInProgress = inProgress)}
        onnewgame={newGame}
      />
    {/key}
  </div>
{/if}

{#if screen === 'home'}
  <Home onplay={newGame} pausedGame={gameInProgress} onresume={() => (screen = 'game')} />
{/if}
