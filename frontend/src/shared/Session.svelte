<script lang="ts" module>
  import type { Component } from 'svelte';

  /** What every game's home screen gets from the session. */
  export interface HomeProps {
    onplay: () => void; // start a new game
    pausedGame: string | null; // set while a game waits behind the menu, e.g. "vs 🦉 Owl"
    onresume: () => void; // go back to it
    onshelf: () => void; // back to the game shelf
  }

  /** What every game screen gets from the session. */
  export interface GameProps {
    paused: boolean; // the menu is showing: hold still
    onmenu: () => void;
    onstatus: (inProgress: string | null) => void; // who the game is between, or null once over
    onnewgame: () => void; // start a fresh game with the current settings
  }
</script>

<script lang="ts">
  // One game's menu and play screen. The game stays mounted (hidden and
  // paused) while the menu shows, so "Back to my game" picks it up again.
  interface Props {
    Home: Component<HomeProps>;
    Game: Component<GameProps>;
    hidden: boolean; // another game is on screen: keep this one paused
    onshelf: () => void;
    onprogress: (inProgress: string | null) => void; // tells the shelf a game is waiting
  }
  let { Home, Game, hidden, onshelf, onprogress }: Props = $props();

  let screen: 'home' | 'game' = $state('home');
  let gameNumber = $state(0); // bumped by "Play" so a brand new Game is made
  let gameInProgress: string | null = $state(null);
  $effect(() => onprogress(gameInProgress));

  function newGame() {
    gameNumber += 1;
    screen = 'game';
  }
</script>

{#if gameNumber > 0}
  <div hidden={hidden || screen !== 'game'}>
    {#key gameNumber}
      <Game
        paused={hidden || screen !== 'game'}
        onmenu={() => (screen = 'home')}
        onstatus={(inProgress) => (gameInProgress = inProgress)}
        onnewgame={newGame}
      />
    {/key}
  </div>
{/if}

{#if !hidden && screen === 'home'}
  <Home onplay={newGame} pausedGame={gameInProgress} onresume={() => (screen = 'game')} {onshelf} />
{/if}
