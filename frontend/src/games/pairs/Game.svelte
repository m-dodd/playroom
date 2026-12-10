<script lang="ts">
  import { onMount } from 'svelte';
  import GameScreen from '../../shared/GameScreen.svelte';
  import { centreOf } from '../../shared/geometry';
  import { Match, type Player } from '../../shared/match.svelte';
  import { PLAYER_COLORS } from '../../shared/players';
  import type { GameProps } from '../../shared/Session.svelte';
  import { STEP_DELAY_MS } from '../../shared/settings.svelte';
  import * as sound from '../../shared/sound';
  import { api, type Card, type GameState, type Helpers, type Move, type MoveResult } from './api';
  import Board from './Board.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import Rules from './Rules.svelte';
  import { HELPERS, saveSettings, settings, type Deck } from './settings.svelte';
  import ThemePicker from './ThemePicker.svelte';
  import { themeByKey } from './themes';

  // Number Pairs' screen: tap two cards; a sum and its answer are a pair.
  // Turns, the computer, stickers and the result card come from Match. There
  // is no undo: taking back a card you have already seen would be cheating.
  let { paused, onmenu, onstatus, onnewgame }: GameProps = $props();

  const STREAK = 3; // pairs in one turn for the "On a Roll" sticker

  let boardArea: HTMLElement | undefined = $state();
  let faceUp: number[] = $state([]);
  let shownOwner: number[] = $state([]);
  let sparkle: number[] = $state([]);
  let helpers = $state<Helpers | null>(null);
  let firstWasSeen = false; // the turn's first card had been turned over before
  let pairsThisTurn = 0;
  let deckThisGame: Deck = 'add';
  let positionId = 0;

  const match = new Match<GameState, Move, MoveResult>({
    game: 'pairs',
    api,
    settings,
    save: saveSettings,
    opponents: OPPONENTS,
    book: STICKERS,
    newGameOptions: () => ({ deck: settings.deck, pairs: settings.pairs }),
    animate,
    undoable: () => false,
    onStart: () => {
      deckThisGame = settings.deck;
      pairsThisTurn = 0;
    },
    onPosition: (state) => {
      faceUp = [...state.up];
      shownOwner = [...state.owner];
      sparkle = [];
      helpers = null;
      positionId += 1;
    },
    onHumanTurn: refreshHelpers,
    endStickers: () => (deckThisGame === 'times' ? ['times-star'] : []),
    isPaused: () => paused,
    onStatus: (inProgress) => onstatus(inProgress),
    onNewGame: () => onnewgame(),
  });

  let theme = $derived(themeByKey(settings.theme));
  let position = $derived(match.state);
  let canAct = $derived(match.humanTurn && !match.busy);
  let stepMs = $derived(STEP_DELAY_MS[settings.speed]);
  let scores = $derived((position?.scores ?? [0, 0]) as [number, number]);
  let seen = $derived(settings.showSeen && helpers ? helpers.seen : []);
  let glow = $derived(match.hinted !== null ? [match.hinted] : []);

  let yourTurnText = $derived.by(() => {
    const who = match.vsComputer ? '' : `${match.names[position?.to_move ?? 0]}, `;
    const say = (text: string) => (who ? who + text : text[0].toUpperCase() + text.slice(1));
    const up = position?.up[0];
    if (position === null || up === undefined) return say('turn over a card! 👆');
    return say(lookFor(position.cards[up]));
  });

  /** What to look for after the first card: the answer is only given away with the helper on. */
  function lookFor(card: Card): string {
    const dots = card.label.startsWith('dots:');
    if (!card.question) return `now find a card that makes ${card.answer}! 🔍`;
    if (settings.showAnswer) return `${dots ? `${card.answer} dots` : `${card.label} = ${card.answer}`}. Find the ${card.answer}! 🔍`;
    return dots ? 'count the dots, then find that number! 🔍' : `what is ${card.label}? Find the answer! 🔍`;
  }

  function oncard(card: number) {
    if (canAct) match.pick(card);
  }

  // ---------------------------------------------------------------- animation

  /** Turn the card over; on the second card, keep the pair or turn both back. */
  async function animate(result: MoveResult, card: Move, mover: Player, isCurrent: () => boolean) {
    faceUp = [...faceUp, card];
    sound.whoosh();
    await match.sleep(stepMs * 1.6);
    if (!isCurrent()) return;
    if (result.first) {
      firstWasSeen = result.seen_before;
      return;
    }
    if (result.matched) await keepPair(result, mover);
    else await turnBack(result, mover, isCurrent);
  }

  async function keepPair(result: MoveResult, mover: Player) {
    const [question, answer] = orderPair(result.pair);
    sparkle = result.pair;
    const text = `${spoken(question)} = ${answer.answer}! 🎉`;
    if (settings.funEffects) {
      sound.capture();
      await match.showEffect({
        kind: 'cheer', text, color: PLAYER_COLORS[mover],
        at: centreOf(boardArea, `[data-card="${result.card}"]`), faces: ['⭐', '🃏', '✨'],
      });
    } else {
      sound.capture();
      match.showToast(text);
      await match.sleep(1400);
    }
    sparkle = [];
    shownOwner = [...result.state.owner];
    faceUp = [];
    match.react(mover === 0 ? 'youPair' : 'theyPair');
    await pairStickers(result, mover);
  }

  async function pairStickers(result: MoveResult, mover: Player) {
    pairsThisTurn += 1;
    await match.earn('first-pair', mover);
    if (result.seen_before) await match.earn('memory', mover);
    else if (!firstWasSeen) await match.earn('lucky', mover);
    if (pairsThisTurn >= STREAK) await match.earn('streak', mover);
  }

  /** Not a pair: leave both up long enough to remember, say why, then turn them back. */
  async function turnBack(result: MoveResult, mover: Player, isCurrent: () => boolean) {
    pairsThisTurn = 0;
    if (match.isHuman(mover)) match.showToast(whyNot(result.pair));
    await match.sleep(stepMs * 3.5 + 700);
    if (!isCurrent()) return;
    faceUp = [];
    sound.whoosh();
    await match.sleep(stepMs);
  }

  /** A short lesson on a miss: "3 + 4 = 7, not 9". */
  function whyNot(pair: number[]): string {
    const [first, second] = pair.map((index) => position!.cards[index]);
    if (first.question === second.question) {
      return first.question ? 'Two sums! A pair is a sum and its answer.' : 'Two answers! A pair is a sum and its answer.';
    }
    const [question, answer] = first.question ? [first, second] : [second, first];
    return `${spoken(question)} = ${question.answer}, not ${answer.answer}.`;
  }

  /** The question first, then the answer. */
  function orderPair(pair: number[]): [Card, Card] {
    const [first, second] = pair.map((index) => position!.cards[index]);
    return first.question ? [first, second] : [second, first];
  }

  /** A question as words: "3 + 4", or "4 dots". */
  function spoken(question: Card): string {
    return question.label.startsWith('dots:') ? `${question.answer} dots` : question.label;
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
  title="Number Pairs"
  {Rules}
  {settings}
  save={saveSettings}
  helpers={HELPERS}
  settingsNote="Want different cards, more pairs or another opponent? Go to 🏠 Menu. Your game will wait for you there."
  {onmenu}
>
  <div bind:this={boardArea}>
    {#if position}
      <Board
        cards={position.cards} owner={shownOwner} {faceUp} playable={canAct ? position.legal_moves : []}
        {seen} {glow} {sparkle} {theme} {oncard}
      />
    {/if}
  </div>

  {#snippet settingsSections()}
    <section>
      <h3>Card backs</h3>
      <ThemePicker />
    </section>
  {/snippet}
</GameScreen>
