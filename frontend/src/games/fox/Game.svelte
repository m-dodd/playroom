<script lang="ts">
  import { onMount } from 'svelte';
  import GameScreen from '../../shared/GameScreen.svelte';
  import { centreOf } from '../../shared/geometry';
  import { Match, type Player } from '../../shared/match.svelte';
  import { PLAYER_COLORS } from '../../shared/players';
  import type { GameProps } from '../../shared/Session.svelte';
  import { STEP_DELAY_MS } from '../../shared/settings.svelte';
  import * as sound from '../../shared/sound';
  import { api, type GameState, type Helpers, type Move, type MoveResult } from './api';
  import Board from './Board.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import Rules from './Rules.svelte';
  import { HELPERS, saveSettings, settings } from './settings.svelte';
  import ThemePicker from './ThemePicker.svelte';
  import { themeByKey } from './themes';

  // Fox and Geese's screen: tap a piece, then where it goes (for a double
  // jump, each landing in turn). The sun sinks as the geese move. Turns, the
  // computer, undo, stickers and the result card come from Match.
  let { paused, onmenu, onstatus, onnewgame }: GameProps = $props();

  let boardArea: HTMLElement | undefined = $state();
  let geeseShown: { id: number; point: number }[] = $state([]);
  let foxShown = $state(0);
  let trail: number[] = $state([]);
  let fading: Set<number> = $state(new Set());
  let helpers = $state<Helpers | null>(null);
  let positionId = 0;

  const match = new Match<GameState, Move, MoveResult>({
    game: 'fox',
    api,
    settings,
    save: saveSettings,
    opponents: OPPONENTS,
    book: STICKERS,
    newGameOptions: () => ({ fox_player: settings.role === 'fox' ? 0 : 1 }),
    animate,
    onPosition: (state) => {
      syncPieces(state);
      trail = [];
      fading = new Set();
      helpers = null;
      positionId += 1;
    },
    onHumanTurn: refreshHelpers,
    endStickers,
    isPaused: () => paused,
    onStatus: (inProgress) => onstatus(inProgress),
    onNewGame: () => onnewgame(),
  });

  let theme = $derived(themeByKey(settings.theme));
  let position = $derived(match.state);
  let canAct = $derived(match.humanTurn && !match.busy);
  let hopMs = $derived(STEP_DELAY_MS[settings.speed] * 1.5);
  let legal: Move[] = $derived(canAct && position ? position.legal_moves : []);
  let foxToMove = $derived(!!position && position.to_move === position.fox_player);

  // Choosing a move one point at a time: the legal moves that start with the
  // points tapped so far, and the points that could come next.
  let candidates = $derived(legal.filter((move) => trail.every((point, i) => move[i] === point)));
  let movable = $derived(new Set<number>(trail.length ? [] : legal.map((move) => move[0])));
  let targets = $derived(
    new Set<number>(trail.length ? candidates.filter((m) => m.length > trail.length).map((m) => m[trail.length]) : []),
  );

  let showHelp = $derived(canAct && !!helpers);
  let jumps = $derived(new Set(settings.showJumps && showHelp && foxToMove ? helpers!.jumps : []));
  let danger = $derived(new Set(settings.showJumps && showHelp && !foxToMove ? helpers!.in_danger : []));
  let room = $derived(settings.showRoom && showHelp ? helpers!.fox_room : null);
  let lastMove = $derived(settings.showLastMove && !match.busy ? (match.lastMove ?? []) : []);

  /** Each name tag shows how its side is doing: geese caught, or moves left before sunset. */
  let scores = $derived.by(() => {
    if (!position) return ['', ''] as [string, string];
    const foxScore = `${theme.flock} ${position.caught}/${position.catch_to_win}`;
    const geeseScore = `☀️ ${position.sunset - position.goose_moves}`;
    return (position.fox_player === 0 ? [foxScore, geeseScore] : [geeseScore, foxScore]) as [string, string];
  });

  let yourTurnText = $derived.by(() => {
    if (trail.length > 1) return 'Keep jumping! 💥';
    if (trail.length === 1) return 'Now tap where it goes 👇';
    const mover = position?.to_move ?? 0;
    const who = match.vsComputer ? 'Your turn! ' : `${match.names[mover]}, `;
    return foxToMove ? `${who}Move the ${theme.hunter} 👆` : `${who}Move a ${theme.flock} 👆`;
  });

  /** A tap on the board: pick up a piece, or take the next step of its move. */
  function onpoint(point: number) {
    if (!canAct) return;
    if (targets.has(point)) {
      const path = [...trail, point];
      const complete = candidates.find((m) => m.length === path.length && m.every((p, i) => p === path[i]));
      if (complete) {
        trail = [];
        match.pick(complete);
      } else {
        trail = path; // a double jump: keep going
      }
    } else if (legal.some((move) => move[0] === point)) {
      trail = [point];
    } else {
      trail = [];
    }
  }

  // ---------------------------------------------------------------- pieces

  /** Match the pieces on screen to a position, keeping ids where the geese haven't changed. */
  function syncPieces(state: GameState) {
    foxShown = state.fox;
    const shownPoints = geeseShown.map((goose) => goose.point).sort((a, b) => a - b).join();
    if (shownPoints !== [...state.geese].sort((a, b) => a - b).join()) {
      geeseShown = state.geese.map((point, id) => ({ id, point }));
    }
  }

  // ---------------------------------------------------------------- animation

  async function animate(result: MoveResult, move: Move, mover: Player, isCurrent: () => boolean) {
    if (result.fox) await hopFox(result, isCurrent);
    else await stepGoose(move);
    if (!isCurrent()) return;
    if (result.jumped.length) await celebrateCatch(result, mover);
    if (result.state.is_over) await celebrateEnd(result.state);
  }

  async function hopFox(result: MoveResult, isCurrent: () => boolean) {
    const jumped = [...result.jumped];
    for (let i = 1; i < result.path.length; i++) {
      if (!isCurrent()) return;
      foxShown = result.path[i];
      const isJump = jumped.length > 0 && isJumpStep(result.path[i - 1], result.path[i]);
      if (isJump) {
        const goose = jumped.shift()!;
        fading = new Set([...fading, goose]);
        sound.chomp();
      } else {
        sound.plink(i);
      }
      await match.sleep(hopMs);
    }
    geeseShown = geeseShown.filter((goose) => !result.jumped.includes(goose.point));
    fading = new Set();
  }

  async function stepGoose(move: Move) {
    geeseShown = geeseShown.map((goose) => (goose.point === move[0] ? { ...goose, point: move[1] } : goose));
    sound.plink(2);
    await match.sleep(hopMs);
  }

  /** Two points apart along a line: a jump. */
  function isJumpStep(from: number, to: number): boolean {
    const [fromRow, fromCol] = position!.points[from];
    const [toRow, toCol] = position!.points[to];
    return Math.abs(fromRow - toRow) + Math.abs(fromCol - toCol) === 2;
  }

  async function celebrateCatch(result: MoveResult, mover: Player) {
    const count = result.jumped.length;
    const text = count > 1 ? `Double jump! ${count} caught! 💥` : 'Gotcha! 💥';
    if (settings.funEffects) {
      await match.showEffect({
        kind: 'cheer', text, color: PLAYER_COLORS[mover],
        at: centreOf(boardArea, '.hunter'), faces: ['🪶', '💨', '💥'],
      });
    } else {
      match.showToast(text);
      await match.sleep(1200);
    }
    match.react(mover === 0 ? 'youCapture' : 'theyCapture');
    await match.earn('first-catch', mover);
    if (count >= 2) await match.earn('double-jump', mover);
  }

  async function celebrateEnd(state: GameState) {
    const text = {
      trapped: `The ${theme.hunter} is trapped! 🪤`,
      caught: `${state.caught} caught! The ${theme.hunter} wins! 🍽️`,
      sunset: `The sun has set! The ${theme.hunter} escapes! 🌅`,
      stuck: `The ${theme.flock} can't move! 😮`,
      none: '',
    }[state.how ?? 'none'];
    if (!text) return;
    if (settings.funEffects) {
      await match.showEffect({ kind: 'cheer', text, color: PLAYER_COLORS[state.winner === 1 ? 1 : 0] });
    } else {
      match.showToast(text);
      await match.sleep(1400);
    }
  }

  function endStickers(state: GameState, winner: Player): string[] {
    if (winner === state.fox_player) return state.how === 'sunset' ? ['sunset'] : state.how === 'caught' ? ['feast'] : [];
    const earned = state.how === 'trapped' ? ['trapped'] : [];
    if (state.caught === 0) earned.push('safe-flock');
    return earned;
  }

  async function refreshHelpers(forState: GameState) {
    const forPosition = positionId;
    const result = await api.helpers(forState);
    if (forPosition === positionId) helpers = result;
  }

  onMount(() => {
    sound.setMuted(settings.muted);
    match.start();
  });
</script>

<GameScreen
  {match}
  background={theme.page}
  {scores}
  {yourTurnText}
  title="Fox and Geese"
  {Rules}
  {settings}
  save={saveSettings}
  helpers={HELPERS}
  settingsNote="Want to swap sides or pick another opponent? Go to 🏠 Menu. Your game will wait for you there."
  {onmenu}
>
  <div class="area" bind:this={boardArea}>
    {#if position}
      {@const left = position.sunset - position.goose_moves}
      <div class="sky" title="{left} goose moves until sunset" style="--day:{left / position.sunset}">
        <span class="sun" style="left:{(1 - left / position.sunset) * 92}%">{left > 0 ? '☀️' : '🌙'}</span>
        <span class="left">{left > 0 ? `${left} moves to sunset` : 'Sunset!'}</span>
      </div>
      <Board
        points={position.points} geese={geeseShown} fox={foxShown} {theme} {movable} {targets} {trail} {fading}
        {jumps} {danger} {lastMove} {room} {hopMs} {onpoint}
      />
    {/if}
  </div>

  {#snippet settingsSections()}
    <section>
      <h3>Who's the hunter?</h3>
      <ThemePicker />
    </section>
  {/snippet}
</GameScreen>

<style>
  .area {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
  }
  /* The sky darkens and the sun sinks to the right as the geese use their moves. */
  .sky {
    position: relative;
    width: min(92vw, calc(100vh - 370px), 600px);
    height: 30px;
    border-radius: 999px;
    background: linear-gradient(90deg, #8fd3ff, #ffd27a 60%, #ff8a5c 85%, #3a2f6e);
    box-shadow: inset 0 2px 4px rgba(0, 0, 0, 0.2);
    overflow: hidden;
  }
  .sun {
    position: absolute;
    top: 50%;
    transform: translateY(-50%);
    font-size: 22px;
    transition: left 0.6s ease;
  }
  .left {
    position: absolute;
    inset: 0;
    display: grid;
    place-items: center;
    font-weight: 800;
    font-size: 14px;
    color: #3d2a5c;
    text-shadow: 0 1px 0 rgba(255, 255, 255, 0.7);
  }
</style>
