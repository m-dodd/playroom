<script lang="ts">
  import BoardPicker from './BoardPicker.svelte';
  import HelperToggles from './HelperToggles.svelte';
  import RockPicker from './RockPicker.svelte';
  import SpeedPicker from './SpeedPicker.svelte';
  import StickerBook from './StickerBook.svelte';
  import { settings, saveSettings } from './settings.svelte';
  import { hasBeaten } from './stickers.svelte';
  import { OPPONENTS, boardByKey } from './themes';

  interface Props {
    onplay: () => void;
    /** Set while a game is waiting behind the menu: who it is between, e.g. "vs 🦉 Owl". */
    pausedGame?: string | null;
    onresume?: () => void;
  }
  let { onplay, pausedGame = null, onresume }: Props = $props();

  let showRules = $state(false);
  let theme = $derived(boardByKey(settings.board));
  // The next step up the ladder: the one after the strongest opponent beaten so far.
  let nextUp = $derived.by(() => {
    const strongestBeaten = OPPONENTS.findLastIndex((o) => hasBeaten(o.level));
    return OPPONENTS[strongestBeaten + 1]?.level ?? null;
  });

  function choose<K extends keyof typeof settings>(key: K, value: (typeof settings)[K]) {
    settings[key] = value;
    saveSettings();
  }

  function play() {
    saveSettings();
    onplay();
  }
</script>

<main style="background:{theme.page}">
  <h1>
    <span class="bounce" style="animation-delay:0s">P</span><span class="bounce" style="animation-delay:.1s">o</span><span
      class="bounce" style="animation-delay:.2s">c</span><span class="bounce" style="animation-delay:.3s">k</span><span
      class="bounce" style="animation-delay:.4s">e</span><span class="bounce" style="animation-delay:.5s">t</span><span
      class="bounce" style="animation-delay:.6s">s</span>
  </h1>

  {#if pausedGame && onresume}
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
      <input bind:value={settings.names[0]} onchange={saveSettings} placeholder="Your name" maxlength="14" />
      {#if settings.players === 2}
        <input bind:value={settings.names[1]} onchange={saveSettings} placeholder="Player 2" maxlength="14" />
      {/if}
    </div>
  </section>

  {#if settings.players === 1}
    <section>
      <h2>Pick your opponent</h2>
      <p class="ladder-note">Easiest first. Beat one to earn its sticker, then try the next!</p>
      <div class="choices wrap">
        {#each OPPONENTS as opponent, step (opponent.level)}
          <button
            class="choice opponent" class:picked={settings.level === opponent.level}
            class:beaten={hasBeaten(opponent.level)}
            onclick={() => choose('level', opponent.level)}
          >
            {#if hasBeaten(opponent.level)}<span class="medal" title="You beat {opponent.name}!">🏅</span>{/if}
            {#if nextUp === opponent.level}<span class="next-up">Next up!</span>{/if}
            <span class="emoji">{opponent.face}</span>
            {opponent.name}
            <small>Level {step + 1}</small>
            <small class="blurb">{opponent.blurb}</small>
          </button>
        {/each}
      </div>
    </section>
  {/if}

  <section>
    <h2>Pick a board</h2>
    <BoardPicker />
  </section>

  <section>
    <h2>Pick your rocks</h2>
    <RockPicker />
  </section>

  <section class="options">
    <label>
      Rocks per pocket
      <span class="segmented">
        {#each [3, 4, 5, 6] as n (n)}
          <button class:picked={settings.rocksPerPocket === n} onclick={() => choose('rocksPerPocket', n)}>{n}</button>
        {/each}
      </span>
    </label>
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
    <label>
      Speed
      <SpeedPicker />
    </label>
  </section>

  <section>
    <h2>Helpers</h2>
    <HelperToggles />
  </section>

  <button class="big play" onclick={play}>{pausedGame ? 'New game ▶' : 'Play! ▶'}</button>

  <section>
    <StickerBook />
  </section>

  <button class="link" onclick={() => (showRules = !showRules)}>{showRules ? 'Hide' : 'How to play'}</button>
  {#if showRules}
    <ul class="rules">
      <li>👆 Pick a pocket on your side. Its rocks are dropped one by one into the next pockets, going around the board.</li>
      <li>🏠 Your store is the big pocket on your right. Rocks there are your points.</li>
      <li>🎉 If your last rock lands in your store, you get a free turn!</li>
      <li>💥 If your last rock lands in an empty pocket on your side, you steal it plus all the rocks across from it.</li>
      <li>🏁 When one side runs out of rocks, the game ends. Most rocks in their store wins!</li>
    </ul>
  {/if}
</main>

<style>
  main {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    padding: 10px 12px 40px;
    box-sizing: border-box;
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
  h2 {
    font-size: 24px;
    margin: 6px 0 8px;
    color: #3d2a5c;
    text-align: center;
  }
  section {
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
    padding: 12px 16px;
    font-size: 22px;
    font-weight: 800;
    border-radius: 22px;
    border: 4px solid transparent;
    background: #fff;
    cursor: pointer;
    color: #3d2a5c;
    max-width: 210px;
  }
  .choices.wrap {
    flex-wrap: wrap;
  }
  .ladder-note {
    margin: -4px 0 10px;
    text-align: center;
    font-weight: 700;
    color: #3d2a5c;
    opacity: 0.75;
  }
  .opponent {
    position: relative;
    min-width: 0;
    width: 160px;
    font-size: 20px;
    padding: 10px 10px 12px;
  }
  .opponent .emoji {
    font-size: 36px;
  }
  .medal {
    position: absolute;
    top: -8px;
    right: -6px;
    font-size: 30px;
    filter: drop-shadow(0 2px 2px rgba(0, 0, 0, 0.3));
  }
  .next-up {
    position: absolute;
    top: -12px;
    left: 50%;
    translate: -50% 0;
    background: #2fbf71;
    color: #fff;
    font-size: 13px;
    font-weight: 900;
    padding: 2px 10px;
    border-radius: 999px;
    white-space: nowrap;
    animation: nudge 1.4s ease-in-out infinite;
  }
  @keyframes nudge {
    50% { transform: translateY(-3px); }
  }
  .choice small {
    font-size: 13px;
    text-transform: uppercase;
    opacity: 0.6;
  }
  .choice small.blurb {
    text-transform: none;
    opacity: 0.8;
    font-weight: 600;
  }
  .emoji {
    font-size: 40px;
  }
  .choice.picked {
    border-color: #ff5fa2;
    box-shadow: 0 0 0 3px #ffd1e6, 0 6px 16px rgba(0, 0, 0, 0.15);
    transform: translateY(-2px);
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
  .options {
    display: flex;
    flex-wrap: wrap;
    gap: 14px 30px;
    justify-content: center;
    font-weight: 800;
    color: #3d2a5c;
    font-size: 18px;
    padding-top: 16px;
  }
  .options label {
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
  @keyframes glow {
    50% { filter: brightness(1.12); transform: scale(1.04); }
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
  @keyframes bounce {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-12px); }
  }
</style>
