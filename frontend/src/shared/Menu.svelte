<script lang="ts" module>
  /** The settings every game's menu needs; each game adds its own fields. */
  export interface MenuSettings {
    players: 1 | 2;
    names: [string, string];
    level: string;
    starter: 'me' | 'them' | 'random';
    speed: Speed;
  }
</script>

<script lang="ts">
  import type { Snippet } from 'svelte';
  import HelperToggles, { type Helper } from './HelperToggles.svelte';
  import OpponentPicker from './OpponentPicker.svelte';
  import type { Opponent } from './opponents';
  import type { HomeProps } from './Session.svelte';
  import type { Speed } from './settings.svelte';
  import SpeedPicker from './SpeedPicker.svelte';
  import StickerBook from './StickerBook.svelte';
  import type { StickerBook as Book } from './stickers.svelte';

  // A game's menu screen. The parts every game has are here, in order:
  //   title, "Back to my game", who's playing, opponent, [the game's look],
  //   options (who goes first, speed, [the game's options]), helpers, Play,
  //   sticker book, [how to play].
  // The bracketed parts are snippets the game passes in.
  interface Props extends HomeProps {
    title: string;
    background: string;
    settings: MenuSettings;
    save: () => void;
    opponents: Opponent[];
    helpers: Helper[];
    book: Book;
    look?: Snippet; // boards, pieces...
    options?: Snippet; // extra <label>s in the options row
    rules: Snippet; // <li>s for "How to play"
  }
  let {
    title, background, settings, save, opponents, helpers, book, look, options, rules,
    onplay, pausedGame, onresume, onshelf,
  }: Props = $props();

  let showRules = $state(false);

  function choose<K extends keyof MenuSettings>(key: K, value: MenuSettings[K]) {
    settings[key] = value;
    save();
  }

  function play() {
    save();
    onplay();
  }
</script>

<main style="background:{background}">
  <button class="pill shelf" onclick={onshelf}>◀ All games</button>

  <h1>
    {#each title.split('') as letter, i (i)}
      <span class="bounce" style="animation-delay:{i * 0.1}s">{letter}</span>
    {/each}
  </h1>

  {#if pausedGame}
    <div class="resume">
      <button class="big resume-button" onclick={onresume}>▶ Back to my game</button>
      <span class="resume-note">{pausedGame}</span>
    </div>
  {/if}

  <section>
    <h2>Who's playing?</h2>
    <div class="choices">
      <button class="choice" class:picked={settings.players === 1} onclick={() => choose('players', 1)}>
        <span class="emoji">🙂🤖</span>1 Player
      </button>
      <button class="choice" class:picked={settings.players === 2} onclick={() => choose('players', 2)}>
        <span class="emoji">🙂😎</span>2 Players
      </button>
    </div>
    <div class="names">
      <input bind:value={settings.names[0]} onchange={save} placeholder="Your name" maxlength="14" />
      {#if settings.players === 2}
        <input bind:value={settings.names[1]} onchange={save} placeholder="Player 2" maxlength="14" />
      {/if}
    </div>
  </section>

  {#if settings.players === 1}
    <section>
      <h2>Pick your opponent</h2>
      <OpponentPicker {opponents} selected={settings.level} hasBeaten={(level) => book.has(`beat-${level}`)}
        onpick={(level) => choose('level', level)} />
    </section>
  {/if}

  {@render look?.()}

  <section class="options">
    <label>
      Who goes first
      <span class="segmented">
        <button class:picked={settings.starter === 'me'} onclick={() => choose('starter', 'me')}>
          {settings.players === 1 ? 'Me' : settings.names[0] || 'Player 1'}
        </button>
        <button class:picked={settings.starter === 'them'} onclick={() => choose('starter', 'them')}>
          {settings.players === 1 ? 'Computer' : settings.names[1] || 'Player 2'}
        </button>
        <button class:picked={settings.starter === 'random'} onclick={() => choose('starter', 'random')}>🎲</button>
      </span>
    </label>
    <label>Speed <SpeedPicker {settings} {save} /></label>
    {@render options?.()}
  </section>

  <section>
    <h2>Helpers</h2>
    <HelperToggles {helpers} {settings} {save} />
  </section>

  <button class="big play" onclick={play}>{pausedGame ? 'New game ▶' : 'Play! ▶'}</button>

  <section>
    <StickerBook {book} />
  </section>

  <button class="link" onclick={() => (showRules = !showRules)}>{showRules ? 'Hide' : 'How to play'}</button>
  {#if showRules}
    <ul class="rules">{@render rules()}</ul>
  {/if}
</main>

<style>
  main {
    position: relative;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    padding: 10px 12px 40px;
    box-sizing: border-box;
  }
  .shelf {
    position: absolute;
    top: 14px;
    left: 14px;
  }
  h1 {
    font-size: clamp(56px, 11vw, 110px);
    margin: 10px 0 0;
    color: #fff;
    -webkit-text-stroke: 3px #3d2a5c;
    text-shadow: 0 6px 0 #3d2a5c;
    letter-spacing: 4px;
  }
  .bounce {
    display: inline-block;
    animation: bounce 2.4s ease-in-out infinite;
  }
  main :global(h2) {
    font-size: 24px;
    margin: 6px 0 8px;
    color: #3d2a5c;
    text-align: center;
  }
  main :global(section) {
    background: rgba(255, 255, 255, 0.55);
    border-radius: 26px;
    padding: 10px 18px 16px;
    width: min(96vw, 960px);
    box-sizing: border-box;
  }
  .choices {
    display: flex;
    gap: 12px;
    justify-content: center;
  }
  .choice {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 2px;
    min-width: 150px;
    max-width: 210px;
    padding: 12px 16px;
    font-size: 22px;
    font-weight: 800;
    border-radius: 22px;
    border: 4px solid transparent;
    background: #fff;
    cursor: pointer;
    color: #3d2a5c;
  }
  .choice.picked {
    border-color: #ff5fa2;
    box-shadow: 0 0 0 3px #ffd1e6, 0 6px 16px rgba(0, 0, 0, 0.15);
    transform: translateY(-2px);
  }
  .emoji {
    font-size: 40px;
  }
  .names {
    display: flex;
    gap: 10px;
    justify-content: center;
    margin-top: 10px;
  }
  input {
    font: inherit;
    font-size: 20px;
    padding: 6px 14px;
    border-radius: 14px;
    border: 3px solid #d9c8f0;
    width: 180px;
    text-align: center;
  }
  main :global(section.options) {
    display: flex;
    flex-wrap: wrap;
    gap: 14px 30px;
    justify-content: center;
    font-weight: 800;
    color: #3d2a5c;
    font-size: 18px;
    padding-top: 16px;
  }
  main :global(.options label) {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .resume {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
  }
  .resume-button {
    font-size: 30px;
    padding: 14px 44px;
    background: linear-gradient(180deg, #5fdc96, #2fbf71);
    box-shadow: 0 6px 0 #1f8a50;
    animation: glow 1.6s ease-in-out infinite;
  }
  .resume-note {
    font-size: 18px;
    font-weight: 800;
    color: #3d2a5c;
  }
  .play {
    font-size: 34px;
    padding: 14px 60px;
    margin-top: 8px;
  }
  .link {
    background: none;
    border: none;
    font: inherit;
    font-size: 18px;
    text-decoration: underline;
    color: #3d2a5c;
    cursor: pointer;
  }
  .rules {
    background: rgba(255, 255, 255, 0.8);
    border-radius: 20px;
    padding: 14px 24px 14px 40px;
    max-width: 700px;
    font-size: 18px;
    line-height: 1.6;
    color: #333;
  }
  @keyframes glow {
    50% { filter: brightness(1.12); transform: scale(1.04); }
  }
  @keyframes bounce {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-12px); }
  }
</style>
