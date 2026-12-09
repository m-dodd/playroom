<script lang="ts">
  import { PLAYER_COLORS } from '../../shared/players';
  import Die from './Die.svelte';
  import type { DoorsTheme } from './themes';

  // Two rows of doors (player 2 on top, player 1 at the bottom) with the dice
  // tray between them. Doors swing open to show what's behind. In the tray:
  // the dice, Roll, the sum being built ("3 + 4 = 7"), I'm stuck, and the
  // helpers (every way to make the roll; which rolls can still be made).
  interface Way {
    doors: number[];
    chance: number | null; // chance the next roll works after it (the Chances helper)
  }
  interface Props {
    closed: [number[], number[]];
    doors: number;
    theme: DoorsTheme;
    active: number | null; // whose row glows
    finished: [boolean, boolean];
    selectable: boolean; // the player to move can tap their doors
    mover: number;
    selected: number[];
    glow: number[]; // doors to point at: the hint, or a way that was missed
    dice: number[];
    rolling: boolean;
    diceDim: boolean;
    target: number | null; // the roll to make, when there is one
    tooMuch: boolean;
    canRoll: boolean;
    canStuck: boolean;
    ways: Way[];
    rolls: { total: number; chance: number; can: boolean }[] | null;
    onroll: () => void;
    ondoor: (door: number) => void;
    onstuck: () => void;
    onway: (doors: number[]) => void;
  }
  let {
    closed, doors, theme, active, finished, selectable, mover, selected, glow, dice, rolling, diceDim, target,
    tooMuch, canRoll, canStuck, ways, rolls, onroll, ondoor, onstuck, onway,
  }: Props = $props();

  let numbers = $derived(Array.from({ length: doors }, (_, i) => i + 1));
  let selectedSum = $derived(selected.reduce((sum, door) => sum + door, 0));
  let tallest = $derived(rolls ? Math.max(...rolls.map((roll) => roll.chance)) : 1);
</script>

{#snippet row(seat: number)}
  <div
    class="row" class:active={active === seat} class:finished={finished[seat]}
    style="--player:{PLAYER_COLORS[seat]}" data-seat={seat}
  >
    {#each numbers as door (door)}
      {@const isOpen = !closed[seat].includes(door)}
      {@const canTap = selectable && seat === mover && !isOpen}
      <button
        class="slot" data-slot="{seat}-{door}" disabled={!canTap} onclick={() => ondoor(door)}
        class:picked={seat === mover && selected.includes(door)} class:glow={seat === mover && glow.includes(door)}
        aria-label="door {door}{isOpen ? ', open' : ''}"
      >
        <span class="behind">{theme.surprises[door - 1]}</span>
        {#if isOpen}<span class="tag">{door}</span>{/if}
        <span class="panel" class:open={isOpen}>
          <span class="number">{door}</span>
        </span>
      </button>
    {/each}
  </div>
{/snippet}

<div
  class="board" style="--door:{theme.door};--frame:{theme.frame};--behind:{theme.behind};--count:{doors}"
>
  {@render row(1)}

  <div class="tray">
    <div class="dice" style="--die:{doors > 6 ? 58 : 66}px">
      {#each dice as face, i (i)}<Die {face} {rolling} dim={diceDim} />{/each}
    </div>

    <div class="middle">
      {#if canRoll}
        <button class="big roll" onclick={onroll}>🎲 Roll!</button>
      {:else if target !== null && !rolling}
        <div class="make" style="--player:{PLAYER_COLORS[mover]}">
          {#if selected.length}
            <span class="sum" class:too-much={tooMuch} class:right={selectedSum === target}>
              {selected.join(' + ')} = {selectedSum}{selectedSum === target ? ' ✓' : ''}
            </span>
          {:else}
            Make <b>{target}</b>!
          {/if}
        </div>
        {#if ways.length}
          <div class="ways">
            {#each ways as way (way.doors.join())}
              <button class="way" disabled={!selectable} onclick={() => onway(way.doors)}>
                {way.doors.join(' + ')}
                {#if way.chance !== null}<small>{Math.round(way.chance * 100)}%</small>{/if}
              </button>
            {/each}
          </div>
        {/if}
        {#if canStuck}
          <button class="pill stuck" onclick={onstuck}>😵 I'm stuck</button>
        {/if}
      {/if}
    </div>

    {#if rolls}
      <div class="rolls" title="Which totals your closed doors can still make. Taller bars come up more often.">
        {#each rolls as roll (roll.total)}
          <span class="roll-bar" class:can={roll.can}>
            <span class="bar" style="height:{Math.round((roll.chance / tallest) * 46)}px"></span>
            <span class="total">{roll.total}</span>
            <span class="mark">{roll.can ? '✓' : '✗'}</span>
          </span>
        {/each}
      </div>
    {/if}
  </div>

  {@render row(0)}
</div>

<style>
  .board {
    --row-width: min(94vw, 760px);
    --slot: calc(var(--row-width) / var(--count) - 10px);
    width: var(--row-width);
    display: flex;
    flex-direction: column;
    gap: 10px;
    align-items: center;
  }
  .row {
    display: flex;
    gap: 8px;
    justify-content: center;
    padding: 10px 12px;
    background: var(--frame);
    border-radius: 20px;
    box-shadow: 0 8px 18px rgba(0, 0, 0, 0.25), inset 0 0 0 4px rgba(255, 255, 255, 0.15);
    transition: box-shadow 0.3s, opacity 0.3s, transform 0.3s;
  }
  .row.active {
    box-shadow: 0 0 0 5px var(--player), 0 0 24px var(--player), 0 8px 18px rgba(0, 0, 0, 0.25);
    transform: scale(1.02);
  }
  .row.finished:not(.active) {
    opacity: 0.75;
  }
  .slot {
    position: relative;
    width: min(var(--slot), 78px);
    aspect-ratio: 5 / 7;
    padding: 0;
    border: none;
    border-radius: 12px 12px 6px 6px;
    background: var(--behind);
    perspective: 400px;
    font: inherit;
    cursor: default;
  }
  .slot:not(:disabled) {
    cursor: pointer;
  }
  .behind {
    position: absolute;
    inset: 0;
    display: grid;
    place-items: center;
    font-size: calc(min(var(--slot), 78px) * 0.55);
  }
  /* Which door this was, once it is open: a small number in the corner. */
  .tag {
    position: absolute;
    right: 5px;
    bottom: 3px;
    font-size: calc(min(var(--slot), 78px) * 0.24);
    font-weight: 900;
    color: color-mix(in srgb, var(--door) 70%, #000);
    opacity: 0.8;
  }
  /* The door itself swings open on its left hinge. It stops short of 90deg,
     so it stands out towards you inside its own slot instead of folding back
     over the door next to it (and hiding that door's number). */
  .panel {
    position: absolute;
    inset: 0;
    border-radius: 12px 12px 6px 6px;
    background: linear-gradient(180deg, color-mix(in srgb, var(--door) 80%, #fff), var(--door));
    /* An inset frame line makes it read as a door. */
    box-shadow: inset 0 0 0 3px rgba(0, 0, 0, 0.15), inset 0 0 0 7px rgba(255, 255, 255, 0.18),
      0 3px 0 rgba(0, 0, 0, 0.25);
    transform-origin: left center;
    transition: transform 0.7s cubic-bezier(0.3, 1.4, 0.5, 1), filter 0.3s;
    display: grid;
    place-items: center;
  }
  .panel.open {
    transform: rotateY(-80deg);
    filter: brightness(0.75);
  }
  .number {
    font-size: calc(min(var(--slot), 78px) * 0.5);
    font-weight: 900;
    color: #fff;
    text-shadow: 0 3px 0 rgba(0, 0, 0, 0.25);
    transition: opacity 0.25s;
  }
  .panel.open .number {
    opacity: 0; /* edge-on, the number would only be a smear */
  }
  .slot:not(:disabled):hover .panel:not(.open) {
    transform: translateY(-4px);
  }
  .slot.picked .panel {
    transform: translateY(-10px) scale(1.05);
    box-shadow: 0 0 0 4px #fff, 0 0 18px 6px #ffe14d;
  }
  .slot.glow .panel:not(.open) {
    animation: glow 0.9s ease-in-out infinite;
  }
  @keyframes glow {
    50% { box-shadow: 0 0 0 4px #fff, 0 0 24px 8px #ffb703; transform: translateY(-6px); }
  }

  .tray {
    width: 100%;
    display: grid;
    grid-template-columns: auto 1fr auto;
    align-items: center;
    gap: 12px;
    padding: 4px 6px;
    min-height: 112px;
    box-sizing: border-box;
  }
  .dice {
    display: flex;
    gap: 12px;
    min-width: 140px;
    justify-content: center;
  }
  .middle {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
  }
  .roll {
    font-size: 30px;
    padding: 12px 40px;
    animation: pulse 1.2s ease-in-out infinite;
  }
  .make {
    font-size: 26px;
    font-weight: 900;
    color: #3d2a5c;
    background: rgba(255, 255, 255, 0.85);
    border: 4px solid var(--player);
    border-radius: 999px;
    padding: 4px 26px;
  }
  .make b {
    color: var(--player);
    font-size: 32px;
  }
  .sum.right {
    color: #2fbf71;
  }
  .sum.too-much {
    color: #e63946;
    display: inline-block;
    animation: shake 0.4s;
  }
  .ways {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    justify-content: center;
    max-width: 440px;
  }
  .way {
    font: inherit;
    font-weight: 800;
    font-size: 14px;
    padding: 1px 9px;
    border-radius: 999px;
    border: 2px solid #ffd166;
    background: #fff;
    color: #3d2a5c;
    cursor: pointer;
  }
  .way:disabled {
    cursor: default;
    opacity: 0.8;
  }
  .way small {
    font-size: 12px;
    opacity: 0.7;
    margin-left: 4px;
  }
  .stuck {
    font-size: 16px;
  }
  .rolls {
    display: flex;
    gap: 2px;
    height: 84px;
    align-items: flex-end;
    background: rgba(255, 255, 255, 0.6);
    border-radius: 14px;
    padding: 6px 8px;
  }
  .roll-bar {
    width: 17px;
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    align-items: center;
    font-weight: 800;
    color: #e63946;
    font-size: 12px;
  }
  .roll-bar.can {
    color: #2fbf71;
  }
  .bar {
    width: 70%;
    background: currentColor;
    border-radius: 4px 4px 0 0;
    min-height: 3px;
    opacity: 0.7;
  }
  .total {
    color: #3d2a5c;
  }
  @keyframes pulse {
    50% { transform: scale(1.07); }
  }
  @keyframes shake {
    25% { transform: translateX(-6px); }
    75% { transform: translateX(6px); }
  }
</style>
