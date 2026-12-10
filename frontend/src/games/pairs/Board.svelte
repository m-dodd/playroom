<script lang="ts">
  import { PLAYER_COLORS } from '../../shared/players';
  import type { Card } from './api';
  import type { PairsTheme } from './themes';

  // The cards on the table, in a grid. A card turns over in 3D; a taken pair
  // leaves a dashed space in the colour of whoever took it. The face of a card
  // is only drawn while it is face up: the position holds every card, but a
  // child peeking at the page should find nothing.
  interface Props {
    cards: Card[];
    owner: number[]; // who took each card: -1 = still on the table
    faceUp: number[]; // cards to show face up
    playable: number[]; // cards that can be tapped now
    seen: number[]; // face-down cards turned over before (the helper)
    glow: number[]; // the hint
    sparkle: number[]; // a pair just found
    theme: PairsTheme;
    oncard: (card: number) => void;
  }
  let { cards, owner, faceUp, playable, seen, glow, sparkle, theme, oncard }: Props = $props();

  const GAP = 12;
  const AROUND = 290; // the buttons, name tags and turn line above and below the table

  let width = $state(1024);
  let height = $state(768);
  let layout = $derived(bestLayout(cards.length, width, height));

  /**
   * The grid that makes the cards biggest on this screen: a wide screen takes
   * two long rows, a tall one more, shorter rows.
   */
  function bestLayout(count: number, screenWidth: number, screenHeight: number) {
    const room = Math.min(screenWidth * 0.94, 1100);
    let best = { columns: 4, card: 0 };
    for (const columns of [2, 3, 4, 5, 6, 8, 10]) {
      if (count % columns !== 0 || count / columns < 2) continue;
      const rows = count / columns;
      const byWidth = (room - (columns - 1) * GAP) / columns;
      const byHeight = ((screenHeight - AROUND - (rows - 1) * GAP) / rows) * 0.8; // cards are 4 wide by 5 tall
      const card = Math.min(byWidth, byHeight, 150);
      if (card > best.card) best = { columns, card };
    }
    return { columns: best.columns, card: Math.max(48, Math.floor(best.card)) };
  }

  /** Ten-frame spots for a counting card: two rows of five, filled in reading order. */
  function dotCount(label: string): number | null {
    return label.startsWith('dots:') ? Number(label.slice(5)) : null;
  }
</script>

<svelte:window bind:innerWidth={width} bind:innerHeight={height} />

<div
  class="table"
  style="--columns:{layout.columns};--card:{layout.card}px;--back:{theme.back};--face:{theme.face};--question:{theme.question};--ink:{theme.ink}"
>
  {#each cards as card, index (index)}
    {@const isUp = faceUp.includes(index)}
    {@const takenBy = owner[index]}
    {@const canTap = playable.includes(index) && !isUp}
    {#if takenBy !== -1 && !isUp}
      <div class="space" style="--player:{PLAYER_COLORS[takenBy]}" aria-label="taken"></div>
    {:else}
      <button
        class="card" class:up={isUp} class:glow={glow.includes(index)} class:sparkle={sparkle.includes(index)}
        disabled={!canTap} onclick={() => oncard(index)} data-card={index}
        aria-label={isUp ? `card showing ${card.label}` : 'face-down card'}
      >
        <span class="inner">
          <span class="back">
            <span class="pattern">{theme.pattern}</span>
            {#if seen.includes(index) && !isUp}<span class="seen">👀</span>{/if}
          </span>
          <span class="front" class:question={card.question}>
            {#if isUp}
              {@const dots = dotCount(card.label)}
              {#if dots !== null}
                <span class="frame">
                  {#each Array(10) as _, spot (spot)}<span class="spot" class:dot={spot < dots}></span>{/each}
                </span>
              {:else}
                <span class="label" class:long={card.label.length > 2} class:longer={card.label.length > 5}>{card.label}</span>
              {/if}
            {/if}
          </span>
        </span>
      </button>
    {/if}
  {/each}
</div>

<style>
  .table {
    display: grid;
    grid-template-columns: repeat(var(--columns), var(--card));
    gap: 12px;
    justify-content: center;
    padding: 6px;
  }
  .card,
  .space {
    width: var(--card);
    aspect-ratio: 4 / 5;
  }
  .space {
    box-sizing: border-box;
    border: 3px dashed color-mix(in srgb, var(--player) 55%, transparent);
    border-radius: 14px;
    background: color-mix(in srgb, var(--player) 8%, transparent);
    animation: gone 0.6s ease-out;
  }
  @keyframes gone {
    from { transform: scale(1.15); opacity: 0; }
  }
  .card {
    padding: 0;
    border: none;
    background: none;
    perspective: 700px;
    font: inherit;
    cursor: default;
    container-type: inline-size;
  }
  .card:not(:disabled) {
    cursor: pointer;
  }
  .inner {
    position: relative;
    display: block;
    width: 100%;
    height: 100%;
    transform-style: preserve-3d;
    transition: transform 0.55s cubic-bezier(0.3, 1.3, 0.5, 1);
  }
  .card.up .inner {
    transform: rotateY(180deg);
  }
  .card:not(:disabled):hover .inner {
    transform: translateY(-5px) rotate(-1.5deg);
  }
  .back,
  .front {
    position: absolute;
    inset: 0;
    border-radius: 14px;
    backface-visibility: hidden;
    display: grid;
    place-items: center;
    box-shadow: 0 5px 0 rgba(0, 0, 0, 0.22), 0 8px 14px rgba(0, 0, 0, 0.18);
  }
  .back {
    background: var(--back);
    border: 4px solid rgba(255, 255, 255, 0.85);
  }
  .pattern {
    font-size: 34cqi;
    opacity: 0.9;
    filter: drop-shadow(0 2px 0 rgba(0, 0, 0, 0.25));
  }
  .seen {
    position: absolute;
    top: 4px;
    right: 6px;
    font-size: 20cqi;
  }
  .front {
    transform: rotateY(180deg);
    background: var(--face);
    color: var(--ink);
    border: 4px solid color-mix(in srgb, var(--ink) 18%, transparent);
  }
  .front.question {
    background: var(--question);
  }
  .label {
    font-size: 44cqi;
    font-weight: 900;
    white-space: nowrap;
  }
  .label.long {
    font-size: 27cqi;
  }
  .label.longer {
    font-size: 22cqi;
  }
  .frame {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 5cqi;
    width: 82%;
  }
  .spot {
    aspect-ratio: 1;
    border-radius: 50%;
    border: 2px solid color-mix(in srgb, var(--ink) 20%, transparent);
  }
  .spot.dot {
    background: #ff5d73;
    border-color: #c73049;
  }
  .card.glow .inner {
    animation: glow 0.9s ease-in-out infinite;
  }
  @keyframes glow {
    50% { transform: translateY(-6px); filter: drop-shadow(0 0 12px #ffb703); }
  }
  .card.sparkle .front {
    animation: matched 0.9s ease-in-out infinite;
  }
  @keyframes matched {
    50% { box-shadow: 0 0 0 5px #fff, 0 0 26px 8px #ffe14d; transform: rotateY(180deg) scale(1.06); }
  }
</style>
