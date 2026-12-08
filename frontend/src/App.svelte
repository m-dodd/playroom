<script lang="ts">
  import { GAMES } from './games/registry';
  import PlayersPage from './shared/PlayersPage.svelte';
  import SeatPicker from './shared/SeatPicker.svelte';
  import Session from './shared/Session.svelte';

  // The one entry point: who is playing, and the shelf of games. Each game you
  // open keeps its own menu and game alive (paused) when you switch, so
  // nothing is lost.
  let current: string | null = $state(null);
  let opened: string[] = $state([]); // games opened so far: their sessions stay mounted
  let waiting: Record<string, string | null> = $state({}); // a game in progress, per game
  let showPlayers = $state(false);

  function open(key: string) {
    if (!opened.includes(key)) opened = [...opened, key];
    current = key;
  }
</script>

{#each GAMES.filter((game) => opened.includes(game.key)) as game (game.key)}
  <Session
    Home={game.Home}
    Game={game.Game}
    hidden={current !== game.key}
    onshelf={() => (current = null)}
    onprogress={(inProgress) => (waiting[game.key] = inProgress)}
  />
{/each}

{#if current === null}
  <main class="shelf">
    <h1>Playroom</h1>
    <section class="players">
      <p class="pick">Who's playing?</p>
      <SeatPicker seat={0} />
      <button class="pill stats" onclick={() => (showPlayers = true)}>📊 Players and stats</button>
    </section>
    <p class="pick">Pick a game!</p>
    <div class="games">
      {#each GAMES as game (game.key)}
        <button class="game" style="--color:{game.color}" onclick={() => open(game.key)}>
          {#if waiting[game.key]}<span class="waiting">▶ Game waiting</span>{/if}
          <span class="icon">{game.icon}</span>
          <span class="title">{game.title}</span>
          <span class="blurb">{game.blurb}</span>
        </button>
      {/each}
    </div>
  </main>
{/if}

{#if showPlayers}
  <PlayersPage games={GAMES} onclose={() => (showPlayers = false)} />
{/if}

<style>
  .shelf {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 20px 16px 40px;
    box-sizing: border-box;
    background: linear-gradient(160deg, #ffe9c7, #ffd6e8 55%, #d9e8ff);
  }
  h1 {
    font-size: clamp(56px, 11vw, 110px);
    margin: 10px 0 0;
    color: #fff;
    -webkit-text-stroke: 3px #3d2a5c;
    text-shadow: 0 6px 0 #3d2a5c;
    letter-spacing: 4px;
  }
  .pick {
    font-size: 26px;
    font-weight: 900;
    color: #3d2a5c;
    margin: 6px 0 14px;
  }
  .players {
    display: flex;
    flex-direction: column;
    align-items: center;
    background: rgba(255, 255, 255, 0.55);
    border-radius: 26px;
    padding: 4px 18px 16px;
    margin: 8px 0 14px;
    max-width: min(96vw, 960px);
    box-sizing: border-box;
  }
  .players .pick {
    margin: 6px 0 10px;
  }
  .stats {
    margin-top: 12px;
  }
  .games {
    display: flex;
    flex-wrap: wrap;
    gap: 26px;
    justify-content: center;
  }
  .game {
    position: relative;
    width: 280px;
    padding: 26px 20px 24px;
    border: 6px solid #fff;
    border-radius: 34px;
    background: var(--color);
    box-shadow: 0 10px 0 color-mix(in srgb, var(--color) 60%, #000), 0 16px 30px rgba(0, 0, 0, 0.2);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    cursor: pointer;
    font: inherit;
    color: #3d2a5c;
    transition: transform 0.15s;
  }
  .game:hover {
    transform: translateY(-6px) rotate(-1deg);
  }
  .icon {
    font-size: 90px;
    line-height: 1.1;
  }
  .title {
    font-size: 38px;
    font-weight: 900;
    color: #fff;
    -webkit-text-stroke: 2px #3d2a5c;
  }
  .blurb {
    font-size: 17px;
    font-weight: 700;
  }
  .waiting {
    position: absolute;
    top: -14px;
    background: #2fbf71;
    color: #fff;
    font-weight: 900;
    padding: 3px 14px;
    border-radius: 999px;
    border: 3px solid #fff;
  }
</style>
