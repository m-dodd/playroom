<script lang="ts">
  import { onMount } from 'svelte';
  import { fly } from 'svelte/transition';
  import Board from './Board.svelte';
  import Confetti from './Confetti.svelte';
  import Effects, { EFFECT_MS, STEAL_TIMING, type Effect, type Point } from './Effects.svelte';
  import SettingsSheet from './SettingsSheet.svelte';
  import { api, type GameState, type MoveResult, type Preview } from './api';
  import { settings, saveSettings, STEP_DELAY_MS } from './settings.svelte';
  import { award, type Sticker } from './stickers.svelte';
  import {
    boardByKey, rocksByKey, opponentByLevel, nextOpponent, PLAYER_COLORS, REACTIONS, randomLine, randomStealCharacter,
  } from './themes';
  import * as sound from './sound';

  interface Props {
    onmenu: () => void;
    /** True while the menu is showing: the game stays alive behind it but nothing moves. */
    paused?: boolean;
    /** Told who a game in progress is between ("vs 🦉 Owl"), or null once it is over. */
    onstatus?: (inProgress: string | null) => void;
    /** Start a fresh game with the current settings (used to move up to the next opponent). */
    onnewgame?: () => void;
  }
  let { onmenu, paused = false, onstatus, onnewgame }: Props = $props();

  type Player = 0 | 1;
  type ReactionKind = keyof typeof REACTIONS;
  // An effect before showEffect gives it an id.
  type EffectInput =
    | Omit<Extract<Effect, { kind: 'steal' }>, 'id'>
    | Omit<Extract<Effect, { kind: 'freeTurn' }>, 'id'>
    | Omit<Extract<Effect, { kind: 'sticker' }>, 'id'>;

  // Board and rocks can change mid-game from the settings sheet. Opponent and
  // players can't: those start a new game from the menu.
  let theme = $derived(boardByKey(settings.board));
  let rockSet = $derived(rocksByKey(settings.rocks));
  const opponent = opponentByLevel(settings.level);
  const vsComputer = settings.players === 1;
  const names = vsComputer ? [settings.names[0] || 'You', opponent.name] : settings.names.map((n, i) => n || `Player ${i + 1}`);
  const faces = vsComputer ? ['🙂', opponent.face] : ['🙂', '😎'];
  const BIG_STEAL_SHAKE = 6;
  const nextUp = vsComputer ? nextOpponent(settings.level) : null;

  // Game
  let state: GameState | null = $state(null);
  let shown: number[] = $state(Array(14).fill(0));
  let busy = $state(false);
  let thinking = $state(false);
  let history: GameState[] = $state([]);
  let gameId = 0; // bumps on restart/undo so a running animation knows to stop

  // Look and feel
  let lit: number | null = $state(null);
  let hinted: number | null = $state(null);
  let toast: { id: number; text: string } | null = $state(null);
  let banner: { id: number; text: string; color: string } | null = $state(null);
  let reaction: { id: number; text: string } | null = $state(null);
  let effect: Effect | null = $state(null);
  let shaking = $state(false);
  let settingsOpen = $state(false);
  let effectCounter = 0;
  let lastAnnounced = -1;

  // Helpers
  let preview: Preview | null = $state(null);
  let hovered: number | null = $state(null);
  let positionId = 0; // which position a preview belongs to

  // Stickers and the facts they need
  let gameStickers: Sticker[] = $state([]);
  let freeTurnChain = 0;
  let chainPlayer = -1;
  let worstLead = [0, 0]; // how far behind each player has been (negative)

  let humanTurn = $derived(!!state && !state.is_over && !(vsComputer && state.to_move === 1));
  let playable = $derived(humanTurn && !busy && state ? state.legal_moves : []);
  let activePlayer = $derived(state && !state.is_over ? state.to_move : null);

  let markers = $derived.by(() => {
    const result: Record<number, string[]> = {};
    if (!preview || !humanTurn || busy) return result;
    const add = (slot: number, marker: string) => (result[slot] ??= []).push(marker);
    if (settings.showStars) {
      for (const move of preview.moves) {
        if (move.extra_turn) add(move.pocket, '⭐');
        if (move.steal) add(move.pocket, `💥${move.steal}`);
      }
    }
    if (settings.showDanger) for (const spot of preview.danger) add(spot.pocket, '⚠️');
    return result;
  });

  let hoveredMove = $derived(
    settings.showPreview && preview && hovered !== null && humanTurn && !busy
      ? (preview.moves.find((m) => m.pocket === hovered) ?? null)
      : null,
  );

  let hoverText = $derived.by(() => {
    if (!hoveredMove) return null;
    if (hoveredMove.extra_turn) return 'Lands in your store: free turn! ⭐';
    if (hoveredMove.steal) return `Steals ${hoveredMove.steal} rocks! 💥`;
    return `Drops ${hoveredMove.sow_path.length} rocks. Watch where they go!`;
  });

  const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));
  let holding = $derived(paused || settingsOpen);

  // Every pause in the game goes through here. While the menu or the settings
  // sheet is open, the game holds at its next step, so nobody misses a move.
  async function sleep(ms: number) {
    await wait(ms);
    while (holding) await wait(120);
  }
  const isHuman = (player: number) => !vsComputer || player === 0;

  // ---------------------------------------------------------------- game flow

  async function startGame() {
    gameId += 1;
    busy = false;
    thinking = false;
    hinted = null;
    lit = null;
    effect = null;
    history = [];
    gameStickers = [];
    resetChain();
    worstLead = [0, 0];
    lastAnnounced = -1;
    const first: Player =
      settings.starter === 'random' ? (Math.random() < 0.5 ? 0 : 1) : settings.starter === 'me' ? 0 : 1;
    state = await api.newGame(settings.rocksPerPocket, first);
    onstatus?.(vsComputer ? `vs ${opponent.face} ${opponent.name}` : `${names[0]} vs ${names[1]}`);
    shown = [...state.board];
    positionId += 1;
    await afterMove(gameId, `${names[first]} goes first!`);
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
    hovered = null;
    preview = null;
    const mover = state.to_move;
    const result = await api.move(state, pocket);
    if (id !== gameId) return;
    await animate(pocket, result, mover, id);
    if (id !== gameId) return;
    state = result.state;
    shown = [...result.state.board];
    positionId += 1;
    trackLeads();
    lit = null;
    busy = false;
    await afterMove(id);
  }

  async function afterMove(id: number, announcement?: string) {
    if (!state) return;
    if (state.is_over) return finishGame();
    announceTurn(announcement);
    if (vsComputer && state.to_move === 1) await computerTurn(id);
    else refreshPreview();
  }

  async function computerTurn(id: number) {
    if (!state) return;
    busy = true;
    thinking = true;
    const [choice] = await Promise.all([api.computer(state, settings.level), sleep(900)]);
    thinking = false;
    if (id !== gameId) return;
    await playPocket(choice.pocket, id);
  }

  // ---------------------------------------------------------------- animation

  // Replays the server's trace one rock at a time, then celebrates.
  async function animate(pocket: number, result: MoveResult, mover: Player, id: number) {
    const delay = STEP_DELAY_MS[settings.speed];
    await sleep(0); // don't pick up the rocks while the game is paused
    if (id !== gameId) return;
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
    if (result.capture) await celebrateSteal(result, mover, delay);
    if (result.extra_turn) await celebrateFreeTurn(mover);
    else resetChain();
    for (const sweep of result.sweep) {
      shown[sweep.pocket] = 0;
      shown[sweep.store] += sweep.rocks;
      lit = sweep.store;
      sound.plink(3);
      await sleep(delay);
    }
  }

  async function celebrateSteal(result: MoveResult, mover: Player, delay: number) {
    const capture = result.capture!;
    const grabRocks = () => {
      shown[capture.pocket] = 0;
      shown[capture.opposite] = 0;
      lit = capture.opposite;
    };
    const bankRocks = () => {
      shown[capture.store] += capture.rocks;
      lit = capture.store;
    };
    if (settings.funEffects) {
      // The thief goes to the robbed pocket, chomps, and carries the rocks to the store:
      // the rocks leave the pockets at the chomp and arrive when the thief does.
      const character = randomStealCharacter(settings.board);
      const running = showEffect({
        kind: 'steal', face: character.face, word: character.word, entry: character.entry,
        rocks: capture.rocks, color: PLAYER_COLORS[mover],
        target: slotCentre(capture.opposite), store: slotCentre(capture.store),
      });
      await sleep(EFFECT_MS.steal * STEAL_TIMING.grab);
      sound.chomp();
      grabRocks();
      if (capture.rocks >= BIG_STEAL_SHAKE) shake();
      await sleep(EFFECT_MS.steal * (STEAL_TIMING.bank - STEAL_TIMING.grab));
      bankRocks();
      sound.plink(4);
      await running;
    } else {
      sound.capture();
      showToast(`Steal! +${capture.rocks} 💥`);
      await sleep(delay);
      grabRocks();
      bankRocks();
      await sleep(delay * 2);
    }
    react(mover === 0 ? 'youSteal' : 'theySteal');
    if (isHuman(mover)) {
      await earn('first-steal');
      if (capture.rocks >= 8) await earn('big-steal');
    }
  }

  async function celebrateFreeTurn(mover: Player) {
    freeTurnChain = chainPlayer === mover ? freeTurnChain + 1 : 1;
    chainPlayer = mover;
    if (settings.funEffects) {
      sound.whoosh();
      const name = vsComputer ? (mover === 1 ? opponent.name : '') : names[mover];
      await showEffect({ kind: 'freeTurn', chain: freeTurnChain, name, color: PLAYER_COLORS[mover] });
    } else {
      sound.freeTurn();
      showToast('Free turn! 🎉');
    }
    react(mover === 0 ? 'youFreeTurn' : 'theyFreeTurn');
    if (isHuman(mover)) {
      await earn('free-turn');
      if (freeTurnChain >= 3) await earn('free-turn-chain');
    }
  }

  /** Where a pocket or store is on screen, so an effect can land on it. */
  function slotCentre(slot: number): Point {
    const rect = document.querySelector(`.board-wrap [data-slot="${slot}"]`)?.getBoundingClientRect();
    if (!rect) return { x: window.innerWidth / 2, y: window.innerHeight / 2 };
    return { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 };
  }

  function resetChain() {
    freeTurnChain = 0;
    chainPlayer = -1;
  }

  async function showEffect(input: EffectInput) {
    effectCounter += 1;
    const id = effectCounter;
    effect = { ...input, id } as Effect;
    await sleep(EFFECT_MS[input.kind]);
    if (effect?.id === id) effect = null;
  }

  function shake() {
    shaking = true;
    setTimeout(() => (shaking = false), 600);
  }

  function showToast(text: string) {
    toast = { id: Date.now(), text };
    const id = toast.id;
    setTimeout(() => {
      if (toast?.id === id) toast = null;
    }, 2200);
  }

  // Big "whose turn" banner whenever the turn changes hands.
  function announceTurn(text?: string) {
    if (!state || state.to_move === lastAnnounced) return;
    lastAnnounced = state.to_move;
    const player = state.to_move;
    const fallback = vsComputer
      ? player === 0 ? 'Your turn!' : `${opponent.face} ${opponent.name}'s turn`
      : `${names[player]}'s turn!`;
    banner = { id: Date.now(), text: text ?? fallback, color: PLAYER_COLORS[player] };
    const id = banner.id;
    setTimeout(() => {
      if (banner?.id === id) banner = null;
    }, 1900);
  }

  // The computer opponent's speech bubble.
  function react(kind: ReactionKind) {
    if (!vsComputer || !settings.funEffects) return;
    reaction = { id: Date.now(), text: randomLine(REACTIONS[kind]) };
    const id = reaction.id;
    setTimeout(() => {
      if (reaction?.id === id) reaction = null;
    }, 2800);
  }

  // ---------------------------------------------------------------- helpers and stickers

  async function refreshPreview() {
    if (!state || state.is_over) return;
    const forPosition = positionId;
    const result = await api.preview(state);
    if (forPosition === positionId) preview = result;
  }

  /** Award a sticker; celebrate it now (mid-game) or quietly (end of game, shown on the card). */
  async function earn(key: string, celebrate = true) {
    const sticker = award(key);
    if (!sticker) return;
    gameStickers = [...gameStickers, sticker];
    if (celebrate && settings.funEffects) {
      sound.sticker();
      await showEffect({ kind: 'sticker', sticker });
    }
  }

  function trackLeads() {
    if (!state) return;
    const lead0 = state.board[6] - state.board[13];
    worstLead = [Math.min(worstLead[0], lead0), Math.min(worstLead[1], -lead0)];
  }

  async function finishGame() {
    if (!state) return;
    busy = true; // hold the result card until the stickers are counted
    onstatus?.(null);
    const winningPlayer = state.winner;
    const humanWon = winningPlayer !== null && winningPlayer !== -1 && isHuman(winningPlayer);
    if (humanWon) {
      const margin = Math.abs(state.board[6] - state.board[13]);
      if (vsComputer) await earn(`beat-${settings.level}`, false);
      if (margin >= 10) await earn('big-win', false);
      if (worstLead[winningPlayer] <= -5) await earn('comeback', false);
    }
    if (!vsComputer) await earn('two-player', false);
    if ((isHuman(0) && state.board[6] >= 30) || (isHuman(1) && state.board[13] >= 30)) await earn('full-store', false);
    if (humanWon) sound.win();
    else if (winningPlayer !== -1) sound.lose();
    busy = false;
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
    positionId += 1;
    hinted = null;
    lit = null;
    preview = null;
    resetChain();
    lastAnnounced = state.to_move;
    refreshPreview();
  }

  // After a win, one tap moves up the ladder.
  function playNextOpponent() {
    if (!nextUp) return;
    settings.level = nextUp.level;
    saveSettings();
    onnewgame?.();
  }

  function toggleSound() {
    settings.muted = !settings.muted;
    sound.setMuted(settings.muted);
    saveSettings();
  }

  function resultTitle(game: GameState): string {
    if (game.winner === -1) return "It's a tie! 🤝";
    if (vsComputer) return game.winner === 0 ? 'You win!' : `${opponent.face} ${opponent.name} wins this time`;
    return `${names[game.winner!]} wins!`;
  }

  function resultLine(game: GameState): string {
    if (game.winner === -1) return 'Nobody loses. Play again?';
    if (vsComputer && game.winner === 1) return 'Good try! Want a rematch? 💪';
    return 'Amazing playing! 🎉';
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
    <button class="pill" class:open={settingsOpen} onclick={() => (settingsOpen = true)}>⚙️ Settings</button>
    <button class="pill" onclick={toggleSound}>{settings.muted ? '🔇' : '🔊'}</button>
  </header>


  <div
    class="player top" class:active={activePlayer === 1}
    style="--player:{PLAYER_COLORS[1]}"
  >
    <span class="face">{faces[1]}</span>
    <span class="name">{names[1]}</span>
    <span class="score">{shown[13]}</span>
    {#if thinking}<span class="thinking">thinking<span class="dots">...</span></span>{/if}
    {#if reaction}
      {#key reaction.id}
        <span class="bubble" in:fly={{ y: 10, duration: 200 }}>{reaction.text}</span>
      {/key}
    {/if}
  </div>

  <div class="board-wrap" class:shaking>
    <Board
      board={shown} {theme} {rockSet} {playable} {lit} {hinted} {activePlayer} {markers}
      showArrows={settings.showArrows} sparkles={settings.funEffects}
      previewPath={hoveredMove?.sow_path ?? []}
      onpick={pick} onhover={(i) => (hovered = i)}
    />
  </div>

  <div class="player bottom" class:active={activePlayer === 0} style="--player:{PLAYER_COLORS[0]}">
    <span class="face">{faces[0]}</span>
    <span class="name">{names[0]}</span>
    <span class="score">{shown[6]}</span>
  </div>

  <div class="turn" style="--player:{state ? PLAYER_COLORS[state.to_move] : '#999'}">
    {#if state && !state.is_over}
      {#if humanTurn && !busy}
        <span class="turn-text">
          {hoverText ?? (vsComputer ? 'Your turn! Pick a glowing pocket. 👆' : `${names[state.to_move]}, your turn! 👆`)}
        </span>
      {:else if thinking}
        <span class="turn-text">{opponent.face} {opponent.name} is thinking...</span>
      {/if}
    {/if}
  </div>

  {#if banner}
    {#key banner.id}
      <div class="banner" style="--player:{banner.color}" in:fly={{ y: -30, duration: 250 }}>{banner.text}</div>
    {/key}
  {/if}

  {#if toast}
    {#key toast.id}
      <div class="toast" in:fly={{ y: 30, duration: 250 }}>{toast.text}</div>
    {/key}
  {/if}

  <Effects {effect} />

  {#if settingsOpen}
    <SettingsSheet onclose={() => (settingsOpen = false)} />
  {/if}

  {#if state?.is_over && !busy}
    {#if !vsComputer || state.winner === 0}<Confetti />{/if}
    <div class="overlay">
      <div class="card">
        {#if state.winner !== -1 && (!vsComputer || state.winner === 0)}<div class="trophy">🏆</div>{/if}
        <h2 style="color:{state.winner === -1 || state.winner === null ? '#333' : PLAYER_COLORS[state.winner]}">
          {resultTitle(state)}
        </h2>
        <p class="cheer">{resultLine(state)}</p>
        <p class="final">
          <span style="color:{PLAYER_COLORS[0]}">{names[0]} <b>{state.board[6]}</b></span>
          -
          <span style="color:{PLAYER_COLORS[1]}"><b>{state.board[13]}</b> {names[1]}</span>
        </p>
        {#if gameStickers.length}
          <div class="new-stickers">
            <div class="new-title">New stickers!</div>
            <div class="sticker-row">
              {#each gameStickers as sticker (sticker.key)}
                <div class="sticker"><span>{sticker.face}</span>{sticker.name}</div>
              {/each}
            </div>
          </div>
        {/if}
        {#if vsComputer && state.winner === 0 && nextUp && onnewgame}
          <button class="big next" onclick={playNextOpponent}>Try {nextUp.face} {nextUp.name} next! ▶</button>
        {/if}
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
  header {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    justify-content: center;
  }
  header .open {
    background: #fff;
    box-shadow: 0 0 0 3px #2fbf71;
  }
  .player {
    position: relative;
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 6px 18px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.7);
    border: 4px solid color-mix(in srgb, var(--player) 40%, transparent);
    font-size: 22px;
    font-weight: 800;
    color: #888;
    transition: all 0.25s;
  }
  /* Fade the waiting player's face without fading their speech bubble. */
  .player:not(.active) .face {
    opacity: 0.6;
  }
  .player.active {
    opacity: 1;
    transform: scale(1.12);
    background: var(--player);
    border-color: #fff;
    color: #fff;
    box-shadow: 0 0 0 4px var(--player), 0 8px 22px rgba(0, 0, 0, 0.25);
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
  .player.active .score {
    background: #fff;
    color: var(--player);
  }
  .thinking {
    font-size: 16px;
  }
  .dots {
    animation: blink 1s infinite;
  }
  .bubble {
    position: absolute;
    left: calc(100% + 14px);
    top: 50%;
    translate: 0 -50%;
    white-space: nowrap;
    background: #fff;
    color: #333;
    padding: 8px 16px;
    border-radius: 20px;
    font-size: 22px;
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.25);
  }
  .bubble::before {
    content: '';
    position: absolute;
    left: -10px;
    top: 50%;
    translate: 0 -50%;
    border: 8px solid transparent;
    border-right: 12px solid #fff;
    border-left: none;
  }
  .board-wrap.shaking {
    animation: shake 0.6s ease-in-out;
  }
  .turn {
    min-height: 40px;
  }
  .turn-text {
    display: inline-block;
    font-size: 22px;
    font-weight: 800;
    color: #fff;
    background: var(--player);
    padding: 6px 20px;
    border-radius: 999px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  }
  .banner {
    position: fixed;
    top: 42%;
    left: 50%;
    translate: -50% 0;
    background: var(--player);
    color: #fff;
    font-size: 44px;
    font-weight: 900;
    padding: 14px 40px;
    border-radius: 999px;
    border: 5px solid #fff;
    box-shadow: 0 12px 34px rgba(0, 0, 0, 0.35);
    pointer-events: none;
    white-space: nowrap;
    z-index: 6;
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
    padding: 26px 46px;
    text-align: center;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35);
    animation: pop 0.35s ease-out;
    max-width: 90vw;
  }
  .trophy {
    font-size: 90px;
    line-height: 1;
    animation: bounce 1s ease-in-out infinite;
  }
  .card h2 {
    font-size: 44px;
    margin: 6px 0 4px;
  }
  .cheer {
    font-size: 22px;
    margin: 0 0 8px;
    color: #555;
  }
  .final {
    font-size: 24px;
    margin: 0 0 16px;
    font-weight: 700;
  }
  .new-stickers {
    margin-bottom: 18px;
  }
  .new-title {
    font-size: 22px;
    font-weight: 900;
    color: #ff4f9a;
    margin-bottom: 6px;
  }
  .sticker-row {
    display: flex;
    gap: 10px;
    justify-content: center;
    flex-wrap: wrap;
  }
  .sticker {
    display: flex;
    flex-direction: column;
    align-items: center;
    border: 3px solid #ffb703;
    border-radius: 16px;
    padding: 6px 10px;
    font-weight: 800;
    font-size: 14px;
    color: #3d2a5c;
    animation: pop 0.5s ease-out;
  }
  .sticker span {
    font-size: 40px;
  }
  .next {
    display: block;
    margin: 0 auto 16px;
    background: linear-gradient(180deg, #5fdc96, #2fbf71);
    box-shadow: 0 6px 0 #1f8a50;
    animation: bounce 1.6s ease-in-out infinite;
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
  @keyframes bounce {
    50% { transform: translateY(-12px) rotate(-6deg); }
  }
  @keyframes shake {
    0%, 100% { transform: translate(0, 0); }
    15% { transform: translate(-12px, 4px) rotate(-1deg); }
    30% { transform: translate(10px, -4px) rotate(1deg); }
    45% { transform: translate(-8px, 2px); }
    60% { transform: translate(6px, -2px); }
    75% { transform: translate(-3px, 1px); }
  }
</style>
