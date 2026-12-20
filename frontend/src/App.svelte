<script lang="ts">
  import { BUCKETS, GAMES, type GameBucket } from './games/registry';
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
  let activeBucket: GameBucket | null = $state(null);

  let selectedBucket = $derived(BUCKETS.find((b) => b.key === activeBucket) ?? null);
  let bucketGames = $derived(activeBucket ? GAMES.filter((g) => g.bucket === activeBucket) : []);

  function bucketHasWaiting(key: GameBucket) {
    return GAMES.some((g) => g.bucket === key && waiting[g.key]);
  }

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
    <!-- The title and who's playing share the top, so every game fits on one screen below. -->
    <header>
      <h1>Playroom</h1>
      <section class="players">
        <p class="pick">Who's playing?</p>
        <SeatPicker seat={0} />
        <button class="pill stats" onclick={() => (showPlayers = true)}>📊 Players and stats</button>
      </section>
    </header>
    {#if selectedBucket === null}
      <p class="pick">Pick a shelf!</p>
      <div class="bucket-cards">
        {#each BUCKETS as bucket (bucket.key)}
          {@const gamesInBucket = GAMES.filter((g) => g.bucket === bucket.key)}
          <button
            class="game bucket-card"
            style="--color:{bucket.color}"
            onclick={() => (activeBucket = bucket.key)}
          >
            {#if bucketHasWaiting(bucket.key)}<span class="waiting">▶ Game waiting</span>{/if}
            <span class="icon">{bucket.icon}</span>
            <span class="words">
              <span class="title">{bucket.label}</span>
              <span class="blurb">{bucket.blurb}</span>
              <span class="preview-icons" aria-hidden="true">
                {#each gamesInBucket as g (g.key)}
                  <span>{g.icon}</span>
                {/each}
              </span>
            </span>
          </button>
        {/each}
      </div>
    {:else}
      <nav class="buckets" aria-label="Game categories">
        <button class="bucket-tab back" onclick={() => (activeBucket = null)}>
          ◀ Shelves
        </button>
        {#each BUCKETS as bucket (bucket.key)}
          <button
            class="bucket-tab"
            class:active={activeBucket === bucket.key}
            onclick={() => (activeBucket = bucket.key)}
          >
            {bucket.icon} {bucket.label}
          </button>
        {/each}
      </nav>
      <div class="games">
        {#each bucketGames as game (game.key)}
          <button class="game" style="--color:{game.color}" onclick={() => open(game.key)}>
            {#if waiting[game.key]}<span class="waiting">▶ Game waiting</span>{/if}
            <span class="icon">{game.icon}</span>
            <span class="words">
              <span class="title">{game.title}</span>
              <span class="blurb">{game.blurb}</span>
            </span>
          </button>
        {/each}
      </div>
    {/if}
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
    padding: 12px 16px 24px;
    box-sizing: border-box;
    background: linear-gradient(160deg, #ffe9c7, #ffd6e8 55%, #d9e8ff);
  }
  header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: center;
    gap: 8px 32px;
  }
  h1 {
    font-size: clamp(48px, 8vw, 92px);
    margin: 0;
    color: #fff;
    -webkit-text-stroke: 3px #3d2a5c;
    text-shadow: 0 6px 0 #3d2a5c;
    letter-spacing: 4px;
  }
  .pick {
    font-size: 26px;
    font-weight: 900;
    color: #3d2a5c;
    margin: 4px 0 10px;
  }
  .players {
    display: flex;
    flex-direction: column;
    align-items: center;
    background: rgba(255, 255, 255, 0.55);
    border-radius: 26px;
    padding: 2px 18px 12px;
    margin: 4px 0 6px;
    max-width: min(96vw, 960px);
    box-sizing: border-box;
  }
  .players .pick {
    margin: 4px 0 6px;
    font-size: 22px;
  }
  .stats {
    margin-top: 8px;
  }
  .bucket-cards {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 24px 28px;
    width: min(100%, 1140px);
    margin-top: 8px;
  }
  .bucket-card {
    padding: 30px 24px;
  }
  .preview-icons {
    display: flex;
    gap: 8px;
    margin-top: 6px;
    font-size: 28px;
    line-height: 1;
  }
  .buckets {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 10px;
    margin: 8px 0 18px;
  }
  .bucket-tab {
    padding: 8px 18px;
    border-radius: 999px;
    border: 4px solid #fff;
    background: rgba(255, 255, 255, 0.7);
    color: #3d2a5c;
    font: inherit;
    font-size: 18px;
    font-weight: 900;
    cursor: pointer;
    box-shadow: 0 4px 0 rgba(61, 42, 92, 0.25);
    transition: transform 0.12s, background 0.12s;
  }
  .bucket-tab:hover {
    transform: translateY(-2px);
    background: #fff;
  }
  .bucket-tab.active {
    background: #3d2a5c;
    color: #fff;
    box-shadow: 0 4px 0 rgba(61, 42, 92, 0.45);
  }
  .games {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 22px 26px;
    width: min(100%, 1040px);
  }
  .game {
    position: relative;
    padding: 24px 22px;
    border: 6px solid #fff;
    border-radius: 34px;
    background: var(--color);
    box-shadow: 0 10px 0 color-mix(in srgb, var(--color) 60%, #000), 0 16px 30px rgba(0, 0, 0, 0.2);
    display: flex;
    align-items: center;
    gap: 14px;
    text-align: left;
    cursor: pointer;
    font: inherit;
    color: #3d2a5c;
    transition: transform 0.15s;
  }
  .game:hover {
    transform: translateY(-6px) rotate(-1deg);
  }
  .icon {
    font-size: 84px;
    line-height: 1.1;
  }
  .words {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .title {
    font-size: 34px;
    line-height: 1.05;
    font-weight: 900;
    color: #fff;
    -webkit-text-stroke: 2px #3d2a5c;
  }
  .blurb {
    font-size: 16px;
    font-weight: 700;
  }
  .waiting {
    position: absolute;
    top: -14px;
    left: 50%;
    transform: translateX(-50%);
    white-space: nowrap;
    background: #2fbf71;
    color: #fff;
    font-weight: 900;
    padding: 3px 14px;
    border-radius: 999px;
    border: 3px solid #fff;
  }
</style>
