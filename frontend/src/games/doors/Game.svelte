<script lang="ts">
  import Rules from './Rules.svelte';
  import { onMount } from 'svelte';
  import GameScreen from '../../shared/GameScreen.svelte';
  import { centreOf } from '../../shared/geometry';
  import { Match, type Player } from '../../shared/match.svelte';
  import { PLAYER_COLORS } from '../../shared/players';
  import type { GameProps } from '../../shared/Session.svelte';
  import { STEP_DELAY_MS } from '../../shared/settings.svelte';
  import * as sound from '../../shared/sound';
  import {
    api, GIVE_UP, isGiveUp, isRoll, ROLL, type GameState, type Helpers, type Move, type MoveResult,
  } from './api';
  import Board from './Board.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import { HELPERS, saveSettings, settings } from './settings.svelte';
  import ThemePicker from './ThemePicker.svelte';
  import { themeByKey } from './themes';

  // Number Doors' screen: roll, tap doors that add up to the roll, watch them
  // swing open. Turns, the computer, stickers and the result card come from
  // Match; undo can take back a choice of doors, never a roll.
  let { paused, onmenu, onstatus, onnewgame }: GameProps = $props();

  const LOW_SCORE = 6; // finishing a turn at or under this earns a sticker

  let boardArea: HTMLElement | undefined = $state();
  let shownClosed: [number[], number[]] = $state([[], []]); // doors, opening one by one during an animation
  let diceShown: number[] = $state([3, 4]);
  let rolling = $state(false);
  let selected: number[] = $state([]);
  let tooMuch = $state(false);
  let missed: number[] = $state([]); // a way that was missed, shown after "I'm stuck"
  let helpers = $state<Helpers | null>(null);
  let positionId = 0;

  const match = new Match<GameState, Move, MoveResult>({
    game: 'doors',
    api,
    settings,
    save: saveSettings,
    opponents: OPPONENTS,
    book: STICKERS,
    newGameOptions: () => ({ box: settings.box }),
    animate,
    undoable: (move) => !isRoll(move) && !isGiveUp(move),
    onPosition: (state) => {
      shownClosed = [[...state.closed[0]], [...state.closed[1]]];
      if (state.dice.length) diceShown = [...state.dice];
      else if (diceShown.length !== (state.one_die ? 1 : 2)) diceShown = state.one_die ? [3] : [3, 4];
      selected = [];
      tooMuch = false;
      helpers = null;
      positionId += 1;
    },
    onHumanTurn: refreshHelpers,
    isPaused: () => paused,
    onStatus: (inProgress) => onstatus(inProgress),
    onNewGame: () => onnewgame(),
  });

  let theme = $derived(themeByKey(settings.theme));
  let position = $derived(match.state);
  let canAct = $derived(match.humanTurn && !match.busy);
  let target = $derived(position?.dice.length ? position.dice.reduce((sum, face) => sum + face, 0) : null);
  let doorWays = $derived(position ? position.legal_moves.filter((move) => !isRoll(move) && !isGiveUp(move)) : []);
  let hintedDoors = $derived(match.hinted && !isRoll(match.hinted) && !isGiveUp(match.hinted) ? match.hinted : []);
  let stepMs = $derived(STEP_DELAY_MS[settings.speed]);

  let ways = $derived(
    settings.showWays && canAct && target !== null
      ? doorWays.map((doors, i) => ({
          doors,
          chance: settings.showChances && helpers ? (helpers.keep_going[i] ?? null) : null,
        }))
      : [],
  );
  let rolls = $derived(settings.showRolls && canAct && helpers ? helpers.rolls : null);

  // Doors still closed, added up. Lower is better.
  let scores = $derived([total(shownClosed[0]), total(shownClosed[1])] as [number, number]);

  let yourTurnText = $derived.by(() => {
    const who = match.vsComputer ? '' : `${match.names[position?.to_move ?? 0]}, `;
    const say = (text: string) => (who ? who + text : text[0].toUpperCase() + text.slice(1));
    if (target === null) return say('roll the dice, then open doors that add up to your roll! 🎲');
    if (match.hinted && isGiveUp(match.hinted)) return 'There is no way to make it. Tap I\'m stuck. 😵';
    return say(`tap doors that add up to ${target} 👆`);
  });

  // ---------------------------------------------------------------- taps

  function ondoor(door: number) {
    if (!canAct || target === null || tooMuch) return;
    selected = selected.includes(door) ? selected.filter((d) => d !== door) : [...selected, door].sort((a, b) => a - b);
    sound.plink(selected.length);
    const sum = total(selected);
    if (sum === target) void playSelected();
    else if (sum > target) void tooBig(sum);
  }

  /** The doors add up: a moment to see the ✓, then open them. */
  async function playSelected() {
    const choice = [...selected];
    await match.sleep(450);
    if (doorWays.some((way) => way.join() === choice.join())) match.pick(choice);
  }

  async function tooBig(sum: number) {
    tooMuch = true;
    match.showToast(`Too much! ${sum} is more than ${target}. Try again!`);
    await match.sleep(1100);
    selected = [];
    tooMuch = false;
  }

  function onway(doors: number[]) {
    if (!canAct) return;
    selected = [...doors];
    void playSelected();
  }

  function onroll() {
    if (canAct) match.pick(ROLL);
  }

  function onstuck() {
    if (canAct) match.pick(GIVE_UP);
  }

  // ---------------------------------------------------------------- animation

  /** A roll tumbles the dice; doors swing open one by one; a miss shows the way that worked. */
  async function animate(result: MoveResult, move: Move, mover: Player, isCurrent: () => boolean) {
    if (isRoll(move)) {
      await tumble(result.dice, isCurrent);
      if (result.stuck) await celebrateStuck(result, mover);
    } else if (isGiveUp(move)) {
      await showMissed(result, mover);
    } else {
      await openDoors(move, mover, isCurrent);
      if (result.all_open) await celebrateAllOpen(mover);
    }
    if (result.turn_over && result.state.scores[mover] <= LOW_SCORE) await match.earn('low-score', mover);
  }

  async function tumble(final: number[], isCurrent: () => boolean) {
    rolling = true;
    const ticks = Math.round((stepMs * 2.2) / 90);
    for (let tick = 0; tick < ticks; tick++) {
      if (!isCurrent()) return;
      diceShown = final.map(() => 1 + Math.floor(Math.random() * 6));
      if (tick % 3 === 0) sound.plink(tick);
      await match.sleep(90);
    }
    diceShown = [...final];
    rolling = false;
    sound.capture();
    await match.sleep(400);
  }

  async function openDoors(doors: number[], mover: Player, isCurrent: () => boolean) {
    selected = [];
    for (const [step, door] of doors.entries()) {
      if (!isCurrent()) return;
      shownClosed[mover] = shownClosed[mover].filter((d) => d !== door);
      sound.whoosh();
      sound.plink(step + 2);
      await match.sleep(stepMs * 1.3);
    }
    await match.sleep(300);
    if (doors.length >= 3) await match.earn('three-doors', mover);
    if (doors.includes(9)) await match.earn('big-nine', mover);
  }

  async function celebrateStuck(result: MoveResult, mover: Player) {
    const sum = result.dice.reduce((total, face) => total + face, 0);
    const text = `Can't make ${sum}! 😮`;
    if (settings.funEffects) {
      sound.lose();
      await match.showEffect({
        kind: 'cheer', text, color: PLAYER_COLORS[mover],
        at: centreOf(boardArea, `[data-seat="${mover}"]`), faces: ['💨', '❔', '😮'],
      });
    } else {
      match.showToast(text);
      await match.sleep(1600);
    }
    match.react(mover === 0 ? 'youStuck' : 'theyStuck');
  }

  /** After "I'm stuck": light up a way that would have worked, so the miss teaches something. */
  async function showMissed(result: MoveResult, mover: Player) {
    const way = result.missed[0];
    if (!way) return;
    const sum = result.dice.reduce((total, face) => total + face, 0);
    missed = way;
    const who = match.isHuman(mover) ? '' : `${match.opponent.face} ${match.opponent.name} missed it! `;
    match.showToast(`${who}${way.join(' + ')} = ${sum} would have worked! 💡`);
    await match.sleep(2600);
    missed = [];
  }

  async function celebrateAllOpen(mover: Player) {
    if (settings.funEffects) {
      sound.win();
      await match.showEffect({
        kind: 'cheer', text: 'Every door open! 🏆', color: PLAYER_COLORS[mover],
        at: centreOf(boardArea, `[data-seat="${mover}"]`),
      });
    } else {
      match.showToast('Every door open! 🏆');
    }
    match.react(mover === 0 ? 'youAllOpen' : 'theyAllOpen');
    await match.earn('all-open', mover);
  }

  // ---------------------------------------------------------------- counting

  function total(doors: number[]): number {
    return doors.reduce((sum, door) => sum + door, 0);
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
  title="Number Doors"
  {Rules}
  {settings}
  save={saveSettings}
  helpers={HELPERS}
  settingsNote="Want a different opponent or the little box? Go to 🏠 Menu. Your game will wait for you there."
  {onmenu}
>
  <div bind:this={boardArea}>
    {#if position}
      <Board
        closed={shownClosed} doors={position.doors} {theme} active={match.activePlayer} finished={position.finished}
        selectable={canAct && target !== null} mover={position.to_move} {selected}
        glow={missed.length ? missed : hintedDoors} dice={diceShown} {rolling} diceDim={!position.dice.length && !rolling}
        {target} {tooMuch} canRoll={canAct && target === null} canStuck={canAct && target !== null}
        {ways} {rolls} {onroll} {ondoor} {onstuck} {onway}
      />
    {/if}
  </div>

  {#snippet settingsSections()}
    <section>
      <h3>Doors</h3>
      <ThemePicker />
    </section>
  {/snippet}
</GameScreen>
