<script lang="ts">
  import Pocket from './Pocket.svelte';
  import { settings, saveSettings } from './settings.svelte';
  import { BOARDS, ROCKS, OPPONENTS, boardByKey, rocksByKey } from './themes';

  interface Props {
    onplay: () => void;
  }
  let { onplay }: Props = $props();

  let showRules = $state(false);
  let theme = $derived(boardByKey(settings.board));
  let rockSet = $derived(rocksByKey(settings.rocks));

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
      <div class="choices">
        {#each OPPONENTS as opponent (opponent.level)}
          <button class="choice" class:picked={settings.level === opponent.level} onclick={() => choose('level', opponent.level)}>
            <span class="emoji">{opponent.face}</span>
            {opponent.name}
            <small>{opponent.level}</small>
            <small class="blurb">{opponent.blurb}</small>
          </button>
        {/each}
      </div>
    </section>
  {/if}

  <section>
    <h2>Pick a board</h2>
    <div class="choices wrap">
      {#each BOARDS as board (board.key)}
        <button class="swatch" class:picked={settings.board === board.key} onclick={() => choose('board', board.key)}>
          <span class="preview" style="background:{board.board};border-color:{board.rim}">{board.icon}</span>
          {board.name}
        </button>
      {/each}
    </div>
  </section>

  <section>
    <h2>Pick your rocks</h2>
    <div class="choices wrap">
      {#each ROCKS as rocks (rocks.key)}
        <button class="swatch" class:picked={settings.rocks === rocks.key} onclick={() => choose('rocks', rocks.key)}>
          <span class="rock-preview" style="background:{theme.board};border-color:{theme.rim}">
            <Pocket index={3} count={5} {theme} rockSet={rocks} />
          </span>
          {rocks.name}
        </button>
      {/each}
    </div>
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
      Arrows
      <span class="segmented">
        <button class:picked={settings.showArrows} onclick={() => choose('showArrows', true)}>On</button>
        <button class:picked={!settings.showArrows} onclick={() => choose('showArrows', false)}>Off</button>
      </span>
    </label>
    <label>
      Speed
      <span class="segmented">
        <button class:picked={settings.speed === 'slow'} onclick={() => choose('speed', 'slow')}>🐢</button>
        <button class:picked={settings.speed === 'normal'} onclick={() => choose('speed', 'normal')}>🚶</button>
        <button class:picked={settings.speed === 'fast'} onclick={() => choose('speed', 'fast')}>🐇</button>
      </span>
    </label>
  </section>

  <button class="big play" onclick={play}>Play! ▶</button>

  <button class="link" onclick={() => (showRules = !showRules)}>{showRules ? 'Hide' : 'How to play'}</button>
  {#if showRules}
    <ul class="rules">
      <li>👆 Pick a pocket on your side. Its rocks are dropped one by one into the next pockets, going around the board.</li>
      <li>🏠 Your store is the big pocket on your right. Rocks there are your points.</li>
      <li>🎉 If your last rock lands in your store, you get a free turn!</li>
      <li>💥 If your last rock lands in an empty pocket on your side, you capture it plus all the rocks across from it.</li>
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
  .choices.wrap {
    flex-wrap: wrap;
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
  .picked {
    border-color: #ff5fa2 !important;
    box-shadow: 0 0 0 3px #ffd1e6, 0 6px 16px rgba(0, 0, 0, 0.15);
    transform: translateY(-2px);
  }
  .swatch {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    width: 104px;
    padding: 8px;
    border-radius: 18px;
    border: 4px solid transparent;
    background: #fff;
    font-weight: 700;
    font-size: 14px;
    color: #3d2a5c;
    cursor: pointer;
  }
  .preview {
    width: 76px;
    height: 46px;
    border-radius: 24px;
    border: 4px solid;
    display: grid;
    place-items: center;
    font-size: 24px;
  }
  .rock-preview {
    width: 70px;
    height: 70px;
    border-radius: 20px;
    border: 3px solid;
    padding: 2px;
    box-sizing: border-box;
  }
  .rock-preview :global(.badge) {
    display: none;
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
  .segmented {
    display: inline-flex;
    background: #fff;
    border-radius: 14px;
    padding: 3px;
    gap: 3px;
  }
  .segmented button {
    font: inherit;
    font-size: 18px;
    padding: 4px 14px;
    border: 3px solid transparent;
    border-radius: 11px;
    background: none;
    cursor: pointer;
    color: #3d2a5c;
  }
  .segmented button.picked {
    background: #ffe0ef;
    transform: none;
    box-shadow: none;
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
