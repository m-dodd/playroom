<script lang="ts" module>
  /** The settings every game's menu needs; each game adds its own fields. */
  export interface MenuSettings {
    players: 1 | 2;
    level: string;
    starter: 'me' | 'them' | 'random';
    speed: Speed;
  }
</script>

<script lang="ts">
  import type { Component, Snippet } from 'svelte';
  import HelperToggles, { type Helper } from './HelperToggles.svelte';
  import OpponentPicker from './OpponentPicker.svelte';
  import type { Opponent } from './opponents';
  import { PLAYER_COLORS } from './players';
  import Popup from './Popup.svelte';
  import { levelFor, ownerOf, players, rememberLevel, seatLook } from './profiles.svelte';
  import RulesPopup from './RulesPopup.svelte';
  import SeatPicker from './SeatPicker.svelte';
  import type { HomeProps } from './Session.svelte';
  import type { Speed } from './settings.svelte';
  import SpeedPicker from './SpeedPicker.svelte';
  import StickerBook from './StickerBook.svelte';
  import type { StickerBook as Book } from './stickers.svelte';

  // A game's menu screen, laid out to fit one screen without scrolling:
  //   top bar     All games, the title, Play (or Back to my game), stickers, how to play
  //   left        who's playing, the opponent, options (who goes first, speed, [the game's options])
  //   right       [the game's look], helpers
  // The sticker book and the rules open in a pop-up. Bracketed parts are
  // snippets the game passes in.
  interface Props extends HomeProps {
    game: string; // the game's key
    title: string;
    background: string;
    settings: MenuSettings;
    save: () => void;
    opponents: Opponent[];
    helpers: Helper[];
    book: Book;
    look?: Snippet; // <section>s: boards, pieces...
    options?: Snippet; // extra <label>s in the options box
    Rules: Component; // the game's Rules.svelte: <li>s for "How to play"
    soloOnly?: boolean; // a game only played against the computer: no 1/2 player choice
  }
  let {
    game, title, background, settings, save, opponents, helpers, book, look, options, Rules,
    soloOnly = false, onplay, pausedGame, onresume, onshelf,
  }: Props = $props();

  let showRules = $state(false);
  let showStickers = $state(false);

  // Seat 0 is the player who plays the computer: their stickers, medals and
  // last opponent show here. A player new to this game starts at the bottom.
  let player = $derived(players.seats[0]);
  let owner = $derived(ownerOf(0));
  let first = $derived(seatLook(0, settings.players === 1 ? 'Me' : 'Player 1'));
  let second = $derived(seatLook(1, 'Player 2'));
  let stickerCount = $derived(book.count(owner));

  /**
   * Svelte action: zoom the menu so it fills the screen without scrolling.
   * Bigger on a big screen (up to MAX_ZOOM), a little smaller on a small one
   * (down to MIN_ZOOM); past that it scrolls. Measured at zoom 1 each time.
   */
  const MIN_ZOOM = 0.8;
  const MAX_ZOOM = 1.35;
  const MAX_WIDTH = 1320;
  function fitToScreen(node: HTMLElement, _watch: unknown) {
    const fit = () => {
      const room = window.innerWidth * 0.98;
      node.style.zoom = '1';
      node.style.width = `${Math.min(room, MAX_WIDTH)}px`;
      const setZoom = (zoom: number) => {
        node.style.zoom = String(zoom);
        node.style.width = `${Math.min(room / zoom, MAX_WIDTH)}px`; // zoom scales the width too
      };
      const overflows = () =>
        node.getBoundingClientRect().height + 24 > window.innerHeight ||
        document.documentElement.scrollHeight > window.innerHeight; // the page round it counts too
      // A first guess from the height, then step down: a bigger zoom leaves less width,
      // so rows can wrap and the menu grows taller than the guess allowed for.
      let zoom = Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, window.innerHeight / (node.scrollHeight + 24)));
      setZoom(zoom);
      while (zoom > MIN_ZOOM && overflows()) {
        zoom = Math.max(MIN_ZOOM, zoom - 0.05);
        setZoom(zoom);
      }
    };
    fit();
    document.fonts?.ready.then(fit);
    window.addEventListener('resize', fit);
    return {
      update: () => requestAnimationFrame(fit), // after the new layout is in
      destroy: () => window.removeEventListener('resize', fit),
    };
  }

  $effect(() => {
    if (player === null) return;
    const remembered = levelFor(player, game);
    const level = remembered && opponents.some((o) => o.level === remembered) ? remembered : opponents[0].level;
    if (settings.level !== level) {
      settings.level = level;
      save();
    }
  });

  function choose<K extends keyof MenuSettings>(key: K, value: MenuSettings[K]) {
    settings[key] = value;
    if (key === 'level') rememberLevel(player, game, value as string);
    save();
  }

  function play() {
    save();
    onplay();
  }
</script>

<main style="background:{background}">
  <div class="fit" use:fitToScreen={[settings.players, players.profiles.length]}>
  <header>
    <button class="pill" onclick={onshelf}>◀ All games</button>
    <h1>
      {#each title.split('') as letter, i (i)}
        <span class="bounce" style="animation-delay:{i * 0.1}s">{letter === ' ' ? ' ' : letter}</span>
      {/each}
    </h1>
    <div class="go">
      {#if pausedGame}
        <button class="big resume-button" onclick={onresume} title={pausedGame}>▶ Back to my game</button>
        <button class="big secondary new-game" onclick={play}>New game</button>
      {:else}
        <button class="big play" onclick={play}>Play! ▶</button>
      {/if}
    </div>
    <div class="extras">
      <button class="pill" onclick={() => (showStickers = true)}>
        ⭐ Stickers <span class="count">{stickerCount}/{book.stickers.length}</span>
      </button>
      <button class="pill" onclick={() => (showRules = true)}>❓ How to play</button>
    </div>
  </header>

  <div class="columns">
    <div class="column">
      <section>
        <div class="heading-row">
          <h2>Who's playing?</h2>
          {#if !soloOnly}
          <span class="segmented">
            <button class:picked={settings.players === 1} onclick={() => choose('players', 1)}>🙂🤖 1 Player</button>
            <button class:picked={settings.players === 2} onclick={() => choose('players', 2)}>🙂😎 2 Players</button>
          </span>
          {/if}
        </div>
        {#if settings.players === 2}<h3 style="--seat:{PLAYER_COLORS[0]}">Player 1</h3>{/if}
        <SeatPicker seat={0} />
        {#if settings.players === 2}
          <h3 style="--seat:{PLAYER_COLORS[1]}">Player 2</h3>
          <SeatPicker seat={1} />
        {/if}
      </section>

      {#if settings.players === 1}
        <section>
          <h2>Pick your opponent</h2>
          <OpponentPicker {opponents} selected={settings.level} hasBeaten={(level) => book.has(`beat-${level}`, owner)}
            onpick={(level) => choose('level', level)} />
        </section>
      {/if}

      <section class="options">
        <label>
          Who goes first
          <span class="segmented">
            <button class:picked={settings.starter === 'me'} onclick={() => choose('starter', 'me')}>
              {first.face} {first.name}
            </button>
            <button class:picked={settings.starter === 'them'} onclick={() => choose('starter', 'them')}>
              {settings.players === 1 ? '🤖 Computer' : `${second.face} ${second.name}`}
            </button>
            <button class:picked={settings.starter === 'random'} onclick={() => choose('starter', 'random')}>🎲</button>
          </span>
        </label>
        <label>Speed <SpeedPicker {settings} {save} /></label>
        {@render options?.()}
      </section>
    </div>

    <div class="column">
      {@render look?.()}
      <section>
        <h2>Helpers</h2>
        <HelperToggles {helpers} {settings} {save} />
      </section>
    </div>
  </div>
  </div>
</main>

{#if showStickers}
  <Popup wide onclose={() => (showStickers = false)}>
    <StickerBook {book} {owner} who={player === null ? 'Guest' : `${first.face} ${first.name}`} />
  </Popup>
{/if}

{#if showRules}
  <RulesPopup {title} {Rules} onclose={() => (showRules = false)} />
{/if}

<style>
  main {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    padding: 10px 14px 16px;
    box-sizing: border-box;
  }

  .fit {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
  }

  /* Top bar: everything you need to start is up here. */
  header {
    width: 100%;
    display: grid;
    grid-template-columns: 1fr auto auto 1fr;
    align-items: center;
    gap: 18px;
  }
  header > .pill {
    justify-self: start;
  }
  h1 {
    font-size: clamp(36px, 5.5vw, 64px);
    margin: 0;
    color: #fff;
    -webkit-text-stroke: 2px #3d2a5c;
    text-shadow: 0 5px 0 #3d2a5c;
    letter-spacing: 3px;
    white-space: nowrap;
  }
  .bounce {
    display: inline-block;
    animation: bounce 2.4s ease-in-out infinite;
  }
  .go {
    display: flex;
    gap: 10px;
    align-items: center;
  }
  .play {
    font-size: 32px;
    padding: 12px 48px;
    animation: glow 1.8s ease-in-out infinite;
  }
  .resume-button {
    font-size: 24px;
    padding: 12px 26px;
    background: linear-gradient(180deg, #5fdc96, #2fbf71);
    box-shadow: 0 6px 0 #1f8a50;
    animation: glow 1.6s ease-in-out infinite;
  }
  .new-game {
    font-size: 20px;
    padding: 10px 20px;
  }
  .extras {
    justify-self: end;
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    justify-content: flex-end;
  }
  .count {
    background: #ffb703;
    color: #fff;
    border-radius: 999px;
    padding: 1px 8px;
    font-size: 14px;
  }

  /* Two columns of settings; one column on a narrow screen. */
  .columns {
    width: 100%;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    align-items: start;
  }
  .column {
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-width: 0;
  }
  @media (max-width: 900px) {
    header {
      grid-template-columns: auto 1fr;
    }
    header h1 {
      justify-self: center;
    }
    .go,
    .extras {
      grid-column: span 2;
      justify-self: center;
    }
    .columns {
      grid-template-columns: 1fr;
    }
  }

  main :global(section) {
    background: rgba(255, 255, 255, 0.55);
    border-radius: 22px;
    padding: 8px 14px 12px;
    box-sizing: border-box;
  }
  main :global(h2) {
    font-size: 20px;
    margin: 2px 0 8px;
    color: #3d2a5c;
    text-align: center;
  }
  .heading-row {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 14px;
    flex-wrap: wrap;
    margin-bottom: 8px;
  }
  .heading-row h2 {
    margin: 0;
  }
  h3 {
    margin: 6px 0 4px;
    text-align: center;
    color: var(--seat);
    font-size: 17px;
  }
  main :global(section.options) {
    display: flex;
    flex-wrap: wrap;
    gap: 10px 26px;
    justify-content: center;
    font-weight: 800;
    color: #3d2a5c;
    font-size: 17px;
    padding-top: 12px;
  }
  main :global(.options label) {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  /* The pickers are smaller here than in the in-game settings sheet. */
  main :global(.swatches) {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(54px, 66px));
    justify-content: center;
    gap: 6px;
  }
  main :global(.swatch) {
    width: auto;
    min-width: 0;
    padding: 4px 2px;
    gap: 2px;
    font-size: 11px;
    line-height: 1.1;
    border-width: 3px;
  }
  main :global(.swatch > span:first-child) {
    zoom: 0.62;
  }
  main :global(.seat .avatar) {
    font-size: 30px;
  }
  main :global(.seat .who) {
    min-width: 80px;
    padding: 3px 8px;
  }
  main :global(.seat .name) {
    font-size: 15px;
  }

  @keyframes glow {
    50% { filter: brightness(1.12); transform: scale(1.05); }
  }
  @keyframes bounce {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-6px); }
  }
</style>
