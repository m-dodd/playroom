<script lang="ts" generics="State extends BaseState, Move, Moved extends { state: State }">
  import type { Component, Snippet } from 'svelte';
  import { fly } from 'svelte/transition';
  import Effects from './Effects.svelte';
  import type { Helper } from './HelperToggles.svelte';
  import type { BaseState, Match, MatchSettings } from './match.svelte';
  import PlayerChip from './PlayerChip.svelte';
  import { PLAYER_COLORS } from './players';
  import ResultCard from './ResultCard.svelte';
  import RulesPopup from './RulesPopup.svelte';
  import SettingsSheet from './SettingsSheet.svelte';

  // Everything around a game's board, the same for every game: the buttons,
  // both players' name tags, the turn line, banners, effects, the settings
  // sheet and the result card. The game passes its board as `children`.
  interface Props {
    match: Match<State, Move, Moved>;
    background: string;
    scores: [number | string, number | string];
    /** What to tell a human whose turn it is (e.g. what a hovered move would do). */
    yourTurnText: string;
    settings: MatchSettings;
    save: () => void;
    helpers: Helper[];
    settingsNote: string;
    onmenu: () => void;
    children: Snippet; // the board
    settingsSections?: Snippet; // the game's own parts of the settings sheet
    title: string;
    Rules: Component; // the game's Rules.svelte, for the ❓ Rules button
  }
  let {
    match, background, scores, yourTurnText, settings, save, helpers, settingsNote, onmenu, children,
    settingsSections, title, Rules,
  }: Props = $props();

  let state = $derived(match.state);
</script>

<div class="game" style="background:{background}">
  <header>
    <button class="pill" onclick={onmenu}>🏠 Menu</button>
    <button class="pill" onclick={() => match.start()}>🔄 New game</button>
    <button class="pill" onclick={() => match.undo()} disabled={match.busy || match.history.length === 0}>↩️ Undo</button>
    <button class="pill" onclick={() => match.hint()} disabled={!match.humanTurn || match.busy}>💡 Hint</button>
    <button class="pill" class:open={match.settingsOpen} onclick={() => (match.settingsOpen = true)}>⚙️ Settings</button>
    <button class="pill" class:open={match.rulesOpen} onclick={() => (match.rulesOpen = true)}>❓ Rules</button>
    <button class="pill" onclick={() => match.toggleSound()}>{settings.muted ? '🔇' : '🔊'}</button>
  </header>

  <PlayerChip
    seat={1} face={match.faces[1]} name={match.names[1]} score={scores[1]} color={PLAYER_COLORS[1]}
    active={match.activePlayer === 1} thinking={match.thinking} reaction={match.reaction}
  />

  <!-- The board glows in the colour of whoever's turn it is. -->
  <div
    class="board-wrap" class:shaking={match.shaking}
    style="--turn:{match.activePlayer === null ? 'transparent' : PLAYER_COLORS[match.activePlayer]}"
  >
    {@render children()}
  </div>

  <PlayerChip
    seat={0} face={match.faces[0]} name={match.names[0]} score={scores[0]} color={PLAYER_COLORS[0]}
    active={match.activePlayer === 0}
  />

  <div class="turn" style="--player:{state ? PLAYER_COLORS[state.to_move] : '#999'}">
    {#if state && !state.is_over}
      {#if match.humanTurn && !match.busy}
        <span class="turn-text">{yourTurnText}</span>
      {:else if match.thinking}
        <span class="turn-text">{match.opponent.face} {match.opponent.name} is thinking...</span>
      {/if}
    {/if}
  </div>

  {#if match.banner}
    {#key match.banner.id}
      <div class="banner" style="--player:{match.banner.color}" in:fly={{ y: -30, duration: 250 }}>{match.banner.text}</div>
    {/key}
  {/if}

  {#if match.toast}
    {#key match.toast.id}
      <div class="toast" in:fly={{ y: 30, duration: 250 }}>{match.toast.text}</div>
    {/key}
  {/if}

  <Effects effect={match.effect} />

  {#if match.settingsOpen}
    <SettingsSheet {settings} {save} {helpers} note={settingsNote} onclose={() => (match.settingsOpen = false)}>
      {@render settingsSections?.()}
    </SettingsSheet>
  {/if}

  {#if match.rulesOpen}
    <RulesPopup {title} {Rules} onclose={() => (match.rulesOpen = false)} />
  {/if}

  {#if state?.is_over && !match.busy}
    <ResultCard
      celebrate={match.celebrate}
      title={match.resultTitle}
      titleColor={state.winner === -1 || state.winner === null ? '#333' : PLAYER_COLORS[state.winner]}
      cheer={match.resultCheer}
      scores={[
        { name: match.names[0], score: scores[0], color: PLAYER_COLORS[0] },
        { name: match.names[1], score: scores[1], color: PLAYER_COLORS[1] },
      ]}
      stickers={match.gameStickers}
      showWho={!match.vsComputer}
      nextUp={match.vsComputer && state.winner === 0 ? match.nextUp : null}
      onnext={() => match.playNextOpponent()}
      onagain={() => match.start()}
      {onmenu}
    />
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
  .board-wrap {
    filter: drop-shadow(0 0 14px var(--turn)) drop-shadow(0 0 4px var(--turn));
    transition: filter 0.4s;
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
  @keyframes shake {
    0%, 100% { transform: translate(0, 0); }
    15% { transform: translate(-12px, 4px) rotate(-1deg); }
    30% { transform: translate(10px, -4px) rotate(1deg); }
    45% { transform: translate(-8px, 2px); }
    60% { transform: translate(6px, -2px); }
    75% { transform: translate(-3px, 1px); }
  }
</style>
