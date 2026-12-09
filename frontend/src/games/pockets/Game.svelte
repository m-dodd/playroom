<script lang="ts">
  import Rules from './Rules.svelte';
  import { onMount } from 'svelte';
  import { EFFECT_MS, STEAL_TIMING } from '../../shared/Effects.svelte';
  import GameScreen from '../../shared/GameScreen.svelte';
  import { Match, type Player } from '../../shared/match.svelte';
  import { PLAYER_COLORS } from '../../shared/players';
  import { centreOf } from '../../shared/geometry';
  import type { GameProps } from '../../shared/Session.svelte';
  import { STEP_DELAY_MS } from '../../shared/settings.svelte';
  import * as sound from '../../shared/sound';
  import { api, type GameState, type MoveResult, type Preview } from './api';
  import Board from './Board.svelte';
  import BoardPicker from './BoardPicker.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import RockPicker from './RockPicker.svelte';
  import { HELPERS, saveSettings, settings } from './settings.svelte';
  import { boardByKey, randomStealCharacter, rocksByKey } from './themes';

  // Pockets' screen: the rocks, the sowing animation, steals and free turns.
  // Turns, the computer, undo, stickers and the result card come from Match.
  let { paused, onmenu, onstatus, onnewgame }: GameProps = $props();

  const BIG_STEAL_SHAKE = 6;

  let boardArea: HTMLElement | undefined = $state();
  // What the board shows: rock counts step by step during an animation.
  let shown: number[] = $state(Array(14).fill(0));
  let lit: number | null = $state(null);
  // Helpers
  let preview = $state<Preview | null>(null);
  let hovered: number | null = $state(null);
  let positionId = 0; // which position a preview belongs to
  // Facts for stickers
  let freeTurnChain = 0;
  let chainPlayer = -1;
  let worstLead = [0, 0]; // how far behind each player has been (negative)

  const match = new Match<GameState, number, MoveResult>({
    game: 'pockets',
    api,
    settings,
    save: saveSettings,
    opponents: OPPONENTS,
    book: STICKERS,
    newGameOptions: () => ({ rocks: settings.rocksPerPocket }),
    animate,
    onStart: () => {
      worstLead = [0, 0];
      resetChain();
    },
    onPosition: (state) => {
      shown = [...state.board];
      lit = null;
      preview = null;
      hovered = null;
      positionId += 1;
      trackLeads(state);
    },
    onHumanTurn: refreshPreview,
    endStickers,
    isPaused: () => paused,
    onStatus: (inProgress) => onstatus(inProgress),
    onNewGame: () => onnewgame(),
  });

  // Board and rocks can change mid-game from the settings sheet.
  let theme = $derived(boardByKey(settings.board));
  let rockSet = $derived(rocksByKey(settings.rocks));
  // The pocket just played; hidden while rocks are moving (`lit`).
  let lastPicked = $derived(settings.showLastMove && lit === null ? match.lastMove : null);
  let playable = $derived(match.humanTurn && !match.busy && match.state ? match.state.legal_moves : []);

  let markers = $derived.by(() => {
    const result: Record<number, string[]> = {};
    if (!preview || !match.humanTurn || match.busy) return result;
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
    settings.showPreview && preview && hovered !== null && match.humanTurn && !match.busy
      ? (preview.moves.find((m) => m.pocket === hovered) ?? null)
      : null,
  );

  let yourTurnText = $derived.by(() => {
    if (hoveredMove?.extra_turn) return 'Lands in your store: free turn! ⭐';
    if (hoveredMove?.steal) return `Steals ${hoveredMove.steal} rocks! 💥`;
    if (hoveredMove) return `Drops ${hoveredMove.sow_path.length} rocks. Watch where they go!`;
    const mover = match.state?.to_move ?? 0;
    return match.vsComputer ? 'Your turn! Pick a glowing pocket. 👆' : `${match.names[mover]}, your turn! 👆`;
  });

  // ---------------------------------------------------------------- animation

  /** Replays the server's trace one rock at a time, then celebrates. */
  async function animate(result: MoveResult, pocket: number, mover: Player, isCurrent: () => boolean) {
    const delay = STEP_DELAY_MS[settings.speed];
    lit = pocket;
    shown[pocket] = 0;
    await match.sleep(delay);
    for (const [step, slot] of result.sow_path.entries()) {
      if (!isCurrent()) return;
      shown[slot] += 1;
      lit = slot;
      sound.plink(step);
      await match.sleep(delay);
    }
    if (result.capture) await celebrateSteal(result, mover, delay);
    if (result.extra_turn) await celebrateFreeTurn(mover);
    else resetChain();
    for (const sweep of result.sweep) {
      shown[sweep.pocket] = 0;
      shown[sweep.store] += sweep.rocks;
      lit = sweep.store;
      sound.plink(3);
      await match.sleep(delay);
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
      const running = match.showEffect({
        kind: 'steal', face: character.face, word: character.word, entry: character.entry,
        rocks: capture.rocks, color: PLAYER_COLORS[mover],
        target: centreOf(boardArea, `[data-slot="${capture.opposite}"]`),
        store: centreOf(boardArea, `[data-slot="${capture.store}"]`),
      });
      await match.sleep(EFFECT_MS.steal * STEAL_TIMING.grab);
      sound.chomp();
      grabRocks();
      if (capture.rocks >= BIG_STEAL_SHAKE) match.shake();
      await match.sleep(EFFECT_MS.steal * (STEAL_TIMING.bank - STEAL_TIMING.grab));
      bankRocks();
      sound.plink(4);
      await running;
    } else {
      sound.capture();
      match.showToast(`Steal! +${capture.rocks} 💥`);
      await match.sleep(delay);
      grabRocks();
      bankRocks();
      await match.sleep(delay * 2);
    }
    match.react(mover === 0 ? 'youSteal' : 'theySteal');
    await match.earn('first-steal', mover);
    if (capture.rocks >= 8) await match.earn('big-steal', mover);
  }

  async function celebrateFreeTurn(mover: Player) {
    freeTurnChain = chainPlayer === mover ? freeTurnChain + 1 : 1;
    chainPlayer = mover;
    if (settings.funEffects) {
      sound.whoosh();
      const name = match.vsComputer ? (mover === 1 ? match.opponent.name : '') : match.names[mover];
      await match.showEffect({ kind: 'freeTurn', chain: freeTurnChain, name, color: PLAYER_COLORS[mover] });
    } else {
      sound.freeTurn();
      match.showToast('Free turn! 🎉');
    }
    match.react(mover === 0 ? 'youFreeTurn' : 'theyFreeTurn');
    await match.earn('free-turn', mover);
    if (freeTurnChain >= 3) await match.earn('free-turn-chain', mover);
  }

  function resetChain() {
    freeTurnChain = 0;
    chainPlayer = -1;
  }

  // ---------------------------------------------------------------- helpers and stickers

  async function refreshPreview(state: GameState) {
    if (state.is_over) return;
    const forPosition = positionId;
    const result = await api.helpers(state);
    if (forPosition === positionId) preview = result;
  }

  function trackLeads(state: GameState) {
    if (state.board.every((n) => n === 0)) return;
    const lead0 = state.board[6] - state.board[13];
    worstLead = [Math.min(worstLead[0], lead0), Math.min(worstLead[1], -lead0)];
  }

  /** Pockets' own stickers for a human winner. */
  function endStickers(state: GameState, winner: Player): string[] {
    const keys: string[] = [];
    if (Math.abs(state.board[6] - state.board[13]) >= 10) keys.push('big-win');
    if (worstLead[winner] <= -5) keys.push('comeback');
    if (state.board[winner === 0 ? 6 : 13] >= 30) keys.push('full-store');
    return keys;
  }

  onMount(() => {
    sound.setMuted(settings.muted);
    match.start();
  });
</script>

<GameScreen
  {match}
  background={theme.page}
  scores={[shown[6], shown[13]]}
  {yourTurnText}
  title="Pockets"
  {Rules}
  {settings}
  save={saveSettings}
  helpers={HELPERS}
  settingsNote="Want a different opponent or more rocks per pocket? Go to 🏠 Menu. Your game will wait for you there."
  {onmenu}
>
  <div bind:this={boardArea}>
  <Board
    board={shown} {theme} {rockSet} {playable} {lit} hinted={match.hinted} activePlayer={match.activePlayer} {markers}
    showArrows={settings.showArrows} sparkles={settings.funEffects} {lastPicked}
    previewPath={hoveredMove?.sow_path ?? []}
    onpick={(pocket) => match.pick(pocket)} onhover={(i) => (hovered = i)}
  />
  </div>

  {#snippet settingsSections()}
    <section>
      <h3>Board</h3>
      <BoardPicker />
    </section>
    <section>
      <h3>Rocks</h3>
      <RockPicker />
    </section>
  {/snippet}
</GameScreen>
