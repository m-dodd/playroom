<script lang="ts">
  import { onMount } from 'svelte';
  import { fly } from 'svelte/transition';
  import Board from './Board.svelte';
  import Confetti from './Confetti.svelte';
  import { api, type GameState, type MoveResult } from './api';
  import { settings, saveSettings, STEP_DELAY_MS } from './settings.svelte';
  import { boardByKey, rocksByKey, opponentByLevel } from './themes';
  import * as sound from './sound';

  interface Props {
    onmenu: () => void;
  }
  let { onmenu }: Props = $props();

  const theme = boardByKey(settings.board);
  const rockSet = rocksByKey(settings.rocks);
  const opponent = opponentByLevel(settings.level);
  const vsComputer = settings.players === 1;

  let state: GameState | null = $state(null);
  let shown: number[] = $state(Array(14).fill(0));
  let busy = $state(false);
  let thinking = $state(false);
  let lit: number | null = $state(null);
  let hinted: number | null = $state(null);
  let toast: { id: number; text: string } | null = $state(null);
  let history: GameState[] = $state([]);
  let gameId = 0; // bumps on restart so a running animation knows to stop

  const names = vsComputer ? [settings.names[0] || 'You', opponent.name] : settings.names;
  const faces = vsComputer ? ['🙂', opponent.face] : ['🙂', '😎'];

  let humanTurn = $derived(!!state && !state.is_over && !(vsComputer && state.to_move === 1));
  let playable = $derived(humanTurn && !busy && state ? state.legal_moves : []);

  const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

  function showToast(text: string) {
    toast = { id: Date.now(), text };
    const id = toast.id;
    setTimeout(() => {
      if (toast?.id === id) toast = null;
    }, 1400);
  }

  async function startGame() {
    gameId += 1;
    busy = false;
    thinking = false;
    hinted = null;
    lit = null;
    history = [];
    const first: 0 | 1 =
      settings.starter === 'random' ? (Math.random() < 0.5 ? 0 : 1) : settings.starter === 'me' ? 0 : 1;
    state = await api.newGame(settings.rocksPerPocket, first);
    shown = [...state.board];
    showToast(`${names[state.to_move]} goes first!`);
    await afterMove(gameId);
  }

  async function pick(pocket: number) {
    if (!state || busy || !humanTurn) return;
    history = [...history, state];
    await playPocket(pocket, gameId);
  }

  async function playPocket(pocket: number, id: number) {
    if (!state) return;
    busy = true;
    hinted = null;
    const result = await api.move(state, pocket);
    if (id !== gameId) return;
    await animate(pocket, result, id);
    if (id !== gameId) return;
    state = result.state;
    shown = [...result.state.board];
    lit = null;
    busy = false;
    await afterMove(id);
  }

  // Replays the server's trace one rock at a time.
  async function animate(pocket: number, result: MoveResult, id: number) {
    const delay = STEP_DELAY_MS[settings.speed];
    lit = pocket;
    shown[pocket] = 0;
    await sleep(delay);
    for (const [step, slot] of result.sow_path.entries()) {
      if (id !== gameId) return;
      shown[slot] += 1;
      lit = slot;
      sound.plink(step);
      await sleep(delay);
    }
    if (result.extra_turn) {
      sound.freeTurn();
      showToast('Free turn! 🎉');
    }
    if (result.capture) await animateCapture(result, delay);
    for (const sweep of result.sweep) {
      shown[sweep.pocket] = 0;
      shown[sweep.store] += sweep.rocks;
      lit = sweep.store;
      sound.plink(3);
      await sleep(delay);
    }
  }

  async function animateCapture(result: MoveResult, delay: number) {
    const capture = result.capture!;
    await sleep(delay);
    sound.capture();
    showToast(`Capture! +${capture.rocks} 💥`);
    shown[capture.pocket] = 0;
    shown[capture.opposite] = 0;
    shown[capture.store] += capture.rocks;
    lit = capture.store;
    await sleep(delay * 2);
  }

  async function afterMove(id: number) {
    if (!state) return;
    if (state.is_over) return finishGame();
    if (vsComputer && state.to_move === 1) await computerTurn(id);
  }

  async function computerTurn(id: number) {
    if (!state) return;
    busy = true;
    thinking = true;
    const [choice] = await Promise.all([api.computer(state, settings.level), sleep(700)]);
    thinking = false;
    if (id !== gameId) return;
    await playPocket(choice.pocket, id);
  }

  function finishGame() {
    if (!state) return;
    const humanWon = vsComputer ? state.winner === 0 : state.winner !== -1;
    if (humanWon) sound.win();
    else if (state.winner !== -1) sound.lose();
  }

  async function askHint() {
    if (!state || !humanTurn || busy) return;
    busy = true;
    const { pocket } = await api.hint(state);
    busy = false;
    hinted = pocket;
  }

  function undo() {
    if (busy || history.length === 0) return;
    gameId += 1;
    state = history[history.length - 1];
    history = history.slice(0, -1);
    shown = [...state.board];
    hinted = null;
    lit = null;
  }

  function toggleArrows() {
    settings.showArrows = !settings.showArrows;
    saveSettings();
  }

  function toggleSound() {
    settings.muted = !settings.muted;
    sound.setMuted(settings.muted);
    saveSettings();
  }

  function resultText(game: GameState): string {
    if (game.winner === -1) return "It's a tie! 🤝";
    if (vsComputer) return game.winner === 0 ? 'You win! 🎉' : `${opponent.name} wins!`;
    return `${names[game.winner!]} wins! 🎉`;
  }

  onMount(() => {
    sound.setMuted(settings.muted);
    startGame();
  });
</script>

<div class="game" style="background:{theme.page}">
  <header>
    <button class="pill" onclick={onmenu}>🏠 Menu</button>
    <button class="pill" onclick={startGame}>🔄 New game</button>
    <button class="pill" onclick={undo} disabled={busy || history.length === 0}>↩️ Undo</button>
    <button class="pill" onclick={askHint} disabled={!humanTurn || busy}>💡 Hint</button>
    <button class="pill" class:dim={!settings.showArrows} onclick={toggleArrows} title="Show which way the rocks go">
      ➰ Arrows {settings.showArrows ? 'on' : 'off'}
    </button>
    <button class="pill" onclick={toggleSound}>{settings.muted ? '🔇' : '🔊'}</button>
  </header>

  <div class="player top" class:active={state?.to_move === 1 && !state?.is_over}>
    <span class="face">{faces[1]}</span>
    <span class="name">{names[1]}</span>
    <span class="score">{shown[13]}</span>
    {#if thinking}<span class="thinking">thinking<span class="dots">...</span></span>{/if}
  </div>

  <Board board={shown} {theme} {rockSet} {playable} {lit} {hinted} showArrows={settings.showArrows} onpick={pick} />

  <div class="player bottom" class:active={state?.to_move === 0 && !state?.is_over}>
    <span class="face">{faces[0]}</span>
    <span class="name">{names[0]}</span>
    <span class="score">{shown[6]}</span>
  </div>

  <div class="turn">
    {#if state && !state.is_over}
      {#if humanTurn && !busy}
        {vsComputer ? 'Your turn! Pick a glowing pocket.' : `${names[state.to_move]}, your turn!`}
      {:else if thinking}
        {opponent.face} {opponent.name} is thinking...
      {/if}
    {/if}
  </div>

  {#if toast}
    {#key toast.id}
      <div class="toast" in:fly={{ y: 30, duration: 250 }}>{toast.text}</div>
    {/key}
  {/if}

  {#if state?.is_over && !busy}
    {#if !vsComputer || state.winner === 0}<Confetti />{/if}
    <div class="overlay">
      <div class="card">
        <h2>{resultText(state)}</h2>
        <p class="final">{names[0]} <b>{state.board[6]}</b> - <b>{state.board[13]}</b> {names[1]}</p>
        <div class="actions">
          <button class="big" onclick={startGame}>Play again</button>
          <button class="big secondary" onclick={onmenu}>Menu</button>
        </div>
      </div>
    </div>
  {/if}
</div>

<style>
  .game {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 14px;
    padding: 14px 8px 30px;
    box-sizing: border-box;
  }
  header .dim {
    opacity: 0.6;
  }
  header {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    justify-content: center;
  }
  .player {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 6px 18px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.7);
    font-size: 22px;
    font-weight: 800;
    color: #333;
    opacity: 0.6;
    transition: all 0.25s;
  }
  .player.active {
    opacity: 1;
    transform: scale(1.08);
    box-shadow: 0 0 0 4px #ffd54a, 0 6px 18px rgba(0, 0, 0, 0.2);
  }
  .face {
    font-size: 30px;
  }
  .score {
    background: #333;
    color: #fff;
    border-radius: 999px;
    padding: 0 12px;
  }
  .thinking {
    font-size: 16px;
    color: #666;
  }
  .dots {
    animation: blink 1s infinite;
  }
  .turn {
    min-height: 30px;
    font-size: 22px;
    font-weight: 800;
    color: #333;
    background: rgba(255, 255, 255, 0.6);
    padding: 4px 18px;
    border-radius: 999px;
  }
  .turn:empty {
    background: none;
  }
  .toast {
    position: fixed;
    top: 40%;
    left: 50%;
    transform: translateX(-50%);
    background: #fff;
    color: #222;
    font-size: 34px;
    font-weight: 900;
    padding: 14px 30px;
    border-radius: 24px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
    pointer-events: none;
    z-index: 5;
  }
  .overlay {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.35);
    display: grid;
    place-items: center;
    z-index: 10;
  }
  .card {
    background: #fff;
    border-radius: 30px;
    padding: 30px 46px;
    text-align: center;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35);
    animation: pop 0.35s ease-out;
  }
  .card h2 {
    font-size: 44px;
    margin: 0 0 6px;
  }
  .final {
    font-size: 22px;
    margin: 0 0 20px;
  }
  .actions {
    display: flex;
    gap: 14px;
    justify-content: center;
  }
  @keyframes blink {
    50% { opacity: 0.2; }
  }
  @keyframes pop {
    from { transform: scale(0.6); opacity: 0; }
  }
</style>
