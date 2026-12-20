<script lang="ts" module>
  import type { Opponent } from './opponents';
  import type { StickerBook } from './stickers.svelte';

  /** What the page needs to know about each game. */
  export interface GameForStats {
    key: string;
    title: string;
    icon: string;
    opponents: Opponent[];
    stickers: StickerBook;
  }
</script>

<script lang="ts">
  import ProfileEditor from './ProfileEditor.svelte';
  import { players, profileById, type Profile } from './profiles.svelte';
  import { played, statsFor, trailFor, typingStats, type Tally } from './stats.svelte';
  import { progressFor } from '../games/munchy/store.svelte';
  import { summary } from '../games/munchy/learn';
  import { GUEST } from './stickers.svelte';

  // Every player's results: for each game, wins and losses, best streak,
  // stickers, how they do against each computer animal and each other player.
  // Players can be added, renamed, given a new avatar or removed here.
  interface Props {
    games: GameForStats[];
    onclose: () => void;
  }
  let { games, onclose }: Props = $props();

  let shownId: string | null = $state(players.seats[0] ?? players.profiles[0]?.id ?? null);
  let editing: Profile | 'new' | null = $state(null);

  let shown = $derived(profileById(shownId) ?? players.profiles[0] ?? null);

  const record = (tally: Tally) => `${tally.won}-${tally.lost}${tally.tied ? `-${tally.tied}` : ''}`;

  function otherPlayer(id: string): { face: string; name: string } {
    if (id === GUEST) return { face: '🙂', name: 'Guests' };
    const profile = profileById(id);
    return profile ? { face: profile.avatar, name: profile.name } : { face: '👋', name: 'Old player' };
  }
</script>

<div class="page">
  <header>
    <h1>Players</h1>
    <button class="pill close" onclick={onclose}>✖ Close</button>
  </header>

  <div class="tabs">
    {#each players.profiles as profile (profile.id)}
      <button class="tab" class:picked={shown?.id === profile.id} onclick={() => (shownId = profile.id)}>
        <span class="avatar">{profile.avatar}</span>{profile.name}
      </button>
    {/each}
    <button class="tab add" onclick={() => (editing = 'new')}><span class="avatar">➕</span>New player</button>
  </div>

  {#if !shown}
    <p class="empty">No players yet. Add one, and the games will count their wins and stickers!</p>
  {:else}
    <div class="who">
      <span class="big-avatar">{shown.avatar}</span>
      <span class="big-name">{shown.name}</span>
      <button class="pill" onclick={() => (editing = shown)}>✏️ Change</button>
    </div>

    <div class="games">
      {#each games as game (game.key)}
        {@const stats = statsFor(shown.id, game.key)}
        {@const typing = game.key === 'typing' && typingStats(shown.id)}
        <section class="game">
          <h2>{game.icon} {game.title}</h2>
          {#if typing}
            <div class="numbers">
              <div><b>{typing.rounds}</b>rounds</div>
              <div><b>{typing.keys}</b>🌷 keys typed</div>
              <div><b>{typing.bestStreak}</b>⭐ best in a row</div>
              <div><b>{trailFor(shown.id).stars.length}</b>🗺️ map stops</div>
              {#if typing.bestWpm}<div><b>{typing.bestWpm}</b>best words/min</div>{/if}
            </div>
          {:else if game.key === 'munchy'}
            {@const progress = progressFor(shown.id)}
            {@const learned = summary(progress)}
            {#if progress.rounds}
              <div class="numbers">
                <div><b>{progress.rounds}</b>🍪 snack times</div>
                <div><b>{learned.upper}/26</b>big letters</div>
                <div><b>{learned.lower}/26</b>little letters</div>
                <div><b>{learned.numbers}/21</b>numbers</div>
                <div><b>{learned.words}</b>words</div>
              </div>
            {:else}
              <p class="none">Not played yet.</p>
            {/if}
          {:else if !stats}
            <p class="none">Not played yet.</p>
          {:else}
            <div class="numbers">
              <div><b>{played(stats)}</b>games</div>
              <div class="won"><b>{stats.won}</b>🏆 won</div>
              <div><b>{stats.lost}</b>lost</div>
              <div><b>{stats.tied}</b>🤝 tied</div>
              <div><b>{stats.bestStreak}</b>🔥 best streak</div>
            </div>
          {/if}
          <p class="sticker-count">
            ⭐ {game.key === 'typing' ? 'Badges' : 'Stickers'}: <b>{game.stickers.count(shown.id)} / {game.stickers.stickers.length}</b>
          </p>

          {#if stats}
            <h3>Against the computer</h3>
            <div class="ladder">
              {#each game.opponents as opponent (opponent.level)}
                {@const tally = stats.vsComputer[opponent.level]}
                {@const beaten = game.stickers.has(`beat-${opponent.level}`, shown.id)}
                <div class="rung" class:unplayed={!tally} title="{opponent.name}: won-lost{tally?.tied ? '-tied' : ''}">
                  {#if beaten}<span class="medal">🏅</span>{/if}
                  <span class="face">{opponent.face}</span>
                  <span class="score">{tally ? record(tally) : '-'}</span>
                </div>
              {/each}
            </div>

            {#if Object.keys(stats.vsPlayers).length}
              <h3>Against other players</h3>
              <div class="people">
                {#each Object.entries(stats.vsPlayers) as [id, tally] (id)}
                  {@const other = otherPlayer(id)}
                  <div class="person">
                    <span class="face">{other.face}</span>{other.name}
                    <span class="score">won {tally.won}, lost {tally.lost}{tally.tied ? `, tied ${tally.tied}` : ''}</span>
                  </div>
                {/each}
              </div>
            {/if}
          {/if}
        </section>
      {/each}
    </div>
  {/if}
</div>

{#if editing}
  <ProfileEditor
    profile={editing === 'new' ? null : editing}
    onclose={() => (editing = null)}
    onsaved={(id) => (shownId = id)}
  />
{/if}

<style>
  .page {
    position: fixed;
    inset: 0;
    overflow-y: auto;
    z-index: 10;
    background: linear-gradient(160deg, #e3f0ff, #f3e6ff 55%, #ffe9f2);
    padding: 14px 16px 40px;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 14px;
    color: #3d2a5c;
  }
  header {
    width: min(96vw, 960px);
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  h1 {
    margin: 0;
    font-size: 48px;
    color: #fff;
    -webkit-text-stroke: 2px #3d2a5c;
    text-shadow: 0 4px 0 #3d2a5c;
  }
  .tabs {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    justify-content: center;
  }
  .tab {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 6px 16px;
    border-radius: 999px;
    border: 4px solid transparent;
    background: #fff;
    font: inherit;
    font-size: 20px;
    font-weight: 800;
    color: #3d2a5c;
    cursor: pointer;
  }
  .tab.picked {
    border-color: #ff5fa2;
    box-shadow: 0 0 0 3px #ffd1e6;
  }
  .tab.add {
    border: 3px dashed #c9b6e6;
    opacity: 0.8;
  }
  .tab .avatar {
    font-size: 30px;
  }
  .empty {
    font-size: 22px;
    font-weight: 800;
    text-align: center;
  }
  .who {
    display: flex;
    align-items: center;
    gap: 14px;
  }
  .big-avatar {
    font-size: 72px;
  }
  .big-name {
    font-size: 38px;
    font-weight: 900;
  }
  .games {
    display: flex;
    flex-direction: column;
    gap: 16px;
    width: min(96vw, 960px);
  }
  .game {
    background: rgba(255, 255, 255, 0.75);
    border-radius: 26px;
    padding: 12px 20px 18px;
  }
  h2 {
    margin: 0 0 10px;
    font-size: 28px;
  }
  h3 {
    margin: 14px 0 8px;
    font-size: 20px;
  }
  .none {
    margin: 0;
    font-size: 18px;
    opacity: 0.7;
  }
  .numbers {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
  }
  .numbers div {
    display: flex;
    flex-direction: column;
    align-items: center;
    min-width: 96px;
    padding: 8px 10px;
    border-radius: 18px;
    background: #fff;
    font-weight: 700;
    font-size: 15px;
  }
  .numbers b {
    font-size: 34px;
    line-height: 1.1;
  }
  .numbers .won b {
    color: #2fbf71;
  }
  .sticker-count {
    margin: 12px 0 0;
    font-size: 18px;
    font-weight: 700;
  }
  .ladder {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .rung {
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    width: 76px;
    padding: 4px 0 6px;
    border-radius: 16px;
    background: #fff;
    font-weight: 800;
  }
  .rung.unplayed {
    opacity: 0.4;
  }
  .rung .face {
    font-size: 34px;
  }
  .medal {
    position: absolute;
    top: -8px;
    right: -6px;
    font-size: 22px;
  }
  .people {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .person {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 19px;
    font-weight: 800;
  }
  .person .face {
    font-size: 30px;
  }
  .person .score {
    font-weight: 600;
    opacity: 0.8;
  }
</style>
