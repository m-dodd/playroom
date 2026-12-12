<script lang="ts">
  import { onMount } from 'svelte';
  import { fly } from 'svelte/transition';
  import ResultCard from '../../shared/ResultCard.svelte';
  import RulesPopup from '../../shared/RulesPopup.svelte';
  import type { GameProps } from '../../shared/Session.svelte';
  import SettingsSheet from '../../shared/SettingsSheet.svelte';
  import * as sound from '../../shared/sound';
  import type { Move, MoveResult } from './api';
  import Board from './Board.svelte';
  import { fuelLook, FUELS, SEAT_COLORS, stationKind } from './look';
  import Market from './Market.svelte';
  import Rules from './Rules.svelte';
  import Seats from './Seats.svelte';
  import { HELPERS, saveSettings, settings } from './settings.svelte';
  import StationCard from './StationCard.svelte';
  import { Table } from './table.svelte';

  // Spark Valley's screen: the valley in the middle, the rivals, the two markets
  // and the log on the right, your company and buttons along the bottom.
  // What you may do depends on the part of the round: the prompt says which.
  let { paused, onmenu, onstatus, onnewgame }: GameProps = $props();

  const table = new Table({
    isPaused: () => paused,
    onStatus: (inProgress) => onstatus(inProgress),
    onNewGame: () => onnewgame(),
    animate,
  });

  let freshTown: number | null = $state(null);
  let payDay: { id: number; rows: { seat: number; lit: number; income: number }[] } | null = $state(null);
  const PAY_POPUP_MS = 4500;

  onMount(() => {
    sound.setMuted(settings.muted);
    void table.start();
  });

  let position = $derived(table.state);
  let canAct = $derived(table.canAct);
  let phase = $derived(position?.phase);
  let rivalTurn = $derived(position && !position.is_over && position.to_move !== 0 ? position.to_move : null);

  const movesNamed = (name: string) => (position?.legal_moves ?? []).filter((m) => m[0] === name);

  // ---------------------------------------------------------------- what can be tapped

  let pickable = $derived(canAct && phase === 'auction' && !position?.station ? movesNamed('pick').map((m) => m[1] as number) : []);
  let wiringTargets = $derived(canAct && phase === 'wiring' ? movesNamed('city').map((m) => m[1] as number) : []);
  let hintedTown = $derived(table.hinted?.[0] === 'city' ? (table.hinted[1] as number) : null);
  let hintedStation = $derived(table.hinted?.[0] === 'pick' ? (table.hinted[1] as number) : null);
  let towns = $derived(hintedTown !== null && !wiringTargets.includes(hintedTown) ? [...wiringTargets, hintedTown] : wiringTargets);

  function onstation(number: number) {
    table.pick(['pick', number]);
  }

  function ontown(town: number) {
    table.pick(['city', town]);
  }

  // ---------------------------------------------------------------- fuel and bids

  /** What `count` units of a fuel cost from the market now. */
  function fuelCost(kind: number, count: number): number {
    if (!position) return 0;
    const slots = position.slots[kind];
    const stock = position.stock[kind];
    let cost = 0;
    for (let unit = 0; unit < count; unit++) cost += slots[stock - 1 - unit];
    return cost;
  }

  /** The counts of a fuel you may buy now: 1, 2, 3 and the most you can. */
  function buyCounts(kind: number): number[] {
    const counts = movesNamed('buy').filter((m) => m[1] === kind).map((m) => m[2] as number);
    if (!counts.length) return [];
    const most = Math.max(...counts);
    return [...new Set([...counts.filter((c) => c <= 3), most])];
  }

  let raises = $derived(position ? [1, 2, 5, 10].filter((r) => position.bid + r <= position.money[0]) : []);

  // ---------------------------------------------------------------- animation

  async function animate(result: MoveResult, _move: Move) {
    if (result.picked !== undefined) sound.plink(5);
    if (result.built !== undefined) {
      freshTown = result.built;
      sound.plink(3);
      setTimeout(() => freshTown === result.built && (freshTown = null), 1500);
    }
    if (result.fuel) sound.plink(2);
    if (result.pay_day) {
      const id = (payDay?.id ?? 0) + 1;
      payDay = {
        id,
        rows: result.pay_day.lit.map((lit, seat) => ({ seat, lit, income: result.pay_day!.income[seat] })),
      };
      sound.freeTurn();
      setTimeout(() => payDay?.id === id && (payDay = null), PAY_POPUP_MS);
      await table.sleep(900);
    }
  }

  // ---------------------------------------------------------------- words

  let prompt = $derived.by(() => {
    if (!position || position.is_over) return '';
    if (rivalTurn !== null) return `${table.who(rivalTurn)} ${table.thinking ? 'is thinking' : 'is playing'}...`;
    if (table.busy) return '';
    if (table.hinted) return `💡 Hint: ${hintWords(table.hinted)}`;
    if (phase === 'auction' && position.station) return `Bidding for station ${position.station}. Raise, or fold.`;
    return {
      auction: movesNamed('pass').length
        ? 'Pick a glowing station to bid on, or pass.'
        : 'Pick a glowing station to bid on 👇',
      fuel: 'Buy fuel for the stations you will run. Then press Done.',
      wiring: wiringTargets.length ? 'Tap a glowing town to wire it. Then press Done.' : 'Nothing you can afford to wire. Press Done.',
      over: '',
    }[position.phase];
  });

  function hintWords(move: Move): string {
    const name = move[0] as string;
    if (name === 'pick') return `put station ${move[1]} up for auction.`;
    if (name === 'pass') return 'pass: nothing here is worth it.';
    if (name === 'bid') return `bid ${move[1]}.`;
    if (name === 'fold') return 'fold: it is not worth more.';
    if (name === 'buy') return `buy ${move[2]} ${fuelLook(move[1] as number).name.toLowerCase()} ${fuelLook(move[1] as number).icon}.`;
    if (name === 'city') return `wire ${position?.valley.names[move[1] as number]}.`;
    return phase === 'wiring' ? 'you have wired enough: press Done.' : 'you have enough fuel: press Done.';
  }

  let infoLine = $derived(
    position ? `Round ${position.round} · Step ${position.step} · the game ends when someone wires ${position.end_towns} towns` : '',
  );
  let biddingWords = $derived.by(() => {
    if (!position?.station) return '';
    const inNow = position.ring.filter((s) => s !== position.bidder).map((s) => table.who(s));
    return `${table.who(position.bidder)} lead${position.bidder === 0 ? '' : 's'} at ${position.bid}${inNow.length ? `. Still in: ${inNow.join(', ')}` : ''}`;
  });
  let me = $derived(position?.seats[0]);
</script>

<div class="game">
  <header>
    <button class="pill" onclick={onmenu}>🏠 Menu</button>
    <button class="pill" onclick={() => table.start()}>🔄 New game</button>
    <button class="pill" onclick={() => table.undo()} disabled={table.busy || table.history.length === 0}>↩️ Undo</button>
    <button class="pill" onclick={() => table.hint()} disabled={!canAct}>💡 Hint</button>
    <button class="pill" onclick={() => (table.settingsOpen = true)}>⚙️ Settings</button>
    <button class="pill" onclick={() => (table.rulesOpen = true)}>❓ Rules</button>
    <button class="pill" onclick={() => table.toggleSound()}>{settings.muted ? '🔇' : '🔊'}</button>
  </header>

  {#if position}
    <div class="table">
      <div class="board-wrap">
        <div class="board" style="--turn:{position.is_over ? 'transparent' : SEAT_COLORS[position.to_move]}">
          <Board state={position} targets={towns} costs={position.wiring} showCosts={settings.showCosts}
                 hinted={hintedTown} fresh={freshTown} {ontown} />
        </div>
        {#if payDay}
          {#key payDay.id}
            <div class="pay-pop" in:fly={{ y: -20, duration: 250 }}>
              <b>💡 Pay day!</b>
              {#each payDay.rows as row (row.seat)}
                <span style="--seat:{SEAT_COLORS[row.seat]}">{table.who(row.seat)}: {row.lit} lit, +{row.income} 💰</span>
              {/each}
            </div>
          {/key}
        {/if}
        <div class="prompt">
          {#if prompt}<span class="say" style="--seat:{SEAT_COLORS[rivalTurn ?? 0]}">{prompt}</span>{/if}
          {#if table.hinted && canAct}
            <button class="big" onclick={() => table.hinted && table.pick(table.hinted)}>Do it 👍</button>
            <button class="pill" onclick={() => (table.hinted = null)} title="Hide the hint">✖</button>
          {/if}
        </div>
      </div>

      <aside>
        <div class="info">
          {infoLine}
          <div class="order" title="This round's order. First place picks stations first; last place buys fuel and wires first.">
            {#each position.order as seat (seat)}
              <span class:turn={position.to_move === seat && !position.is_over} style="--seat:{SEAT_COLORS[seat]}">{table.faces[seat]}</span>
            {/each}
          </div>
        </div>
        <Seats state={position} names={table.names} faces={table.faces} thinking={table.thinking} />
        <Market state={position} helpers={table.helpers} {pickable} showWorth={settings.showWorth}
                {hintedStation} onpick={onstation} />
        <ol class="log">
          {#each table.log as line (line.id)}
            <li style="--seat:{SEAT_COLORS[line.seat]}">{line.text}</li>
          {/each}
        </ol>
      </aside>
    </div>

    <div class="deck" style="--seat:{SEAT_COLORS[0]}">
      <div class="me">
        <span class="face">{table.faces[0]}</span>
        <div>
          <b>{table.names[0]}</b>
          <div class="money">💰 {position.money[0]}</div>
          <div class="facts" title="Towns you have wired, and how many your stations and fuel can light">
            🏘️ {me?.towns} · 💡 {me?.can_light} of {me?.capacity}
          </div>
        </div>
      </div>

      <div class="mine">
        {#each position.stations[0] as number (number)}
          <StationCard {number} held={position.fuel[0][stationKind(number)]} room={position.fuel[0][stationKind(number)] + (me?.room[stationKind(number)] ?? 0)} />
        {:else}
          <span class="none">No stations yet</span>
        {/each}
      </div>

      <div class="actions">
        {#if canAct && phase === 'auction' && position.station}
          <div class="auction">
            <StationCard number={position.station} small chosen />
            <span>{biddingWords}</span>
          </div>
          {#each raises as raise (raise)}
            <button class="big" onclick={() => table.pick(['bid', position.bid + raise])}>
              Bid {position.bid + raise}
            </button>
          {/each}
          <button class="big secondary" onclick={() => table.pick(['fold'])}>Fold</button>
        {:else if canAct && phase === 'auction'}
          {#if movesNamed('pass').length}
            <button class="big secondary" onclick={() => table.pick(['pass'])}>Pass</button>
          {/if}
        {:else if canAct && phase === 'fuel'}
          {#each FUELS as fuel, kind (kind)}
            {#each buyCounts(kind) as count (count)}
              <button class="buy" style="--fuel:{fuel.color}" onclick={() => table.pick(['buy', kind, count])}>
                {fuel.icon} +{count} <small>{fuelCost(kind, count)} 💰</small>
              </button>
            {/each}
          {/each}
          <button class="big" onclick={() => table.pick(['done'])}>Done ✅</button>
        {:else if canAct && phase === 'wiring'}
          <button class="big" onclick={() => table.pick(['done'])}>Done ✅</button>
        {:else if !canAct && position.station}
          <div class="auction">
            <StationCard number={position.station} small chosen />
            <span>{biddingWords}</span>
          </div>
        {/if}
      </div>
    </div>
  {/if}

  {#if table.banner}
    {#key table.banner.id}
      <div class="banner" style="--player:{table.banner.color}" in:fly={{ y: -30, duration: 250 }}>{table.banner.text}</div>
    {/key}
  {/if}

  {#if table.toast}
    {#key table.toast.id}
      <div class="toast" in:fly={{ y: 30, duration: 250 }}>{table.toast.text}</div>
    {/key}
  {/if}

  {#if table.settingsOpen}
    <SettingsSheet {settings} save={saveSettings} helpers={HELPERS}
                   note="Rivals and their level are set from the menu." onclose={() => (table.settingsOpen = false)} />
  {/if}

  {#if table.rulesOpen}
    <RulesPopup title="Spark Valley" {Rules} onclose={() => (table.rulesOpen = false)} />
  {/if}

  {#if position?.is_over && !table.busy}
    <ResultCard
      celebrate={position.winner === 0}
      title={position.winner === 0 ? 'You lit up the valley! 💡' : `${table.who(position.winner ?? 1)} wins this time`}
      titleColor={SEAT_COLORS[position.winner ?? 0]}
      cheer={position.winner === 0 ? 'Brilliant wiring and bidding! 🎉' : 'Good game! Want a rematch? 💪'}
      scores={Array.from({ length: position.players }, (_, seat) => ({
        name: table.who(seat), score: position.lit[seat], color: SEAT_COLORS[seat],
      }))}
      stickers={table.gameStickers}
      showWho={false}
      nextUp={position.winner === 0 ? table.nextUp : null}
      onnext={() => table.playNextOpponent()}
      onagain={() => table.start()}
      {onmenu}
    />
  {/if}
</div>

<style>
  .game {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 10px 12px 16px;
    box-sizing: border-box;
    background: linear-gradient(180deg, #ffe9a8 0%, #fff6d6 55%, #d7efc9 100%);
  }
  header {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    justify-content: center;
  }
  .table {
    display: flex;
    gap: 12px;
    align-items: stretch;
  }
  .board-wrap {
    flex: 1;
    min-width: 0;
    position: relative;
  }
  .board {
    height: calc(100vh - 210px);
    min-height: 420px;
    filter: drop-shadow(0 0 10px var(--turn));
    transition: filter 0.4s;
  }
  aside {
    width: 340px;
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;
    max-height: calc(100vh - 210px);
    min-height: 420px;
    overflow-y: auto;
  }
  .info {
    background: #fff;
    border-radius: 12px;
    padding: 4px 10px;
    font-size: 13px;
    font-weight: 700;
  }
  .order {
    display: flex;
    gap: 6px;
    font-size: 22px;
  }
  .order span {
    padding: 0 4px;
    border-radius: 8px;
    border-bottom: 4px solid var(--seat);
  }
  .order .turn {
    background: color-mix(in srgb, var(--seat) 30%, white);
  }
  .log {
    flex: 1;
    min-height: 90px;
    overflow-y: auto;
    margin: 0;
    padding: 8px 10px;
    list-style: none;
    background: rgba(255, 255, 255, 0.85);
    border-radius: 14px;
    font-size: 14px;
  }
  .log li {
    padding: 3px 0 3px 8px;
    border-left: 4px solid var(--seat);
    margin-bottom: 3px;
  }
  .log li:first-child {
    font-weight: 800;
  }
  .pay-pop {
    position: absolute;
    top: 10px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 5;
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: 10px 20px;
    border-radius: 18px;
    background: #fff9d6;
    border: 3px solid #f2b705;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
    font-size: 18px;
    font-weight: 800;
    pointer-events: none;
  }
  .pay-pop span {
    border-left: 6px solid var(--seat);
    padding-left: 8px;
  }
  .prompt {
    position: absolute;
    left: 10px;
    right: 10px;
    bottom: 12px;
    display: flex;
    gap: 10px;
    align-items: center;
    justify-content: center;
    flex-wrap: wrap;
  }
  .say {
    display: inline-block;
    font-size: 20px;
    font-weight: 800;
    color: #fff;
    background: var(--seat, #2f7bff);
    padding: 6px 18px;
    border-radius: 999px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  }
  .deck {
    display: flex;
    gap: 16px;
    align-items: center;
    flex-wrap: wrap;
    background: #fff;
    border-radius: 18px;
    padding: 10px 14px;
    border-top: 6px solid var(--seat);
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.15);
  }
  .me {
    display: flex;
    gap: 8px;
    align-items: center;
  }
  .face {
    font-size: 40px;
  }
  .money {
    font-size: 24px;
    font-weight: 900;
    color: var(--seat);
  }
  .facts {
    font-size: 14px;
    font-weight: 700;
  }
  .mine {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }
  .none {
    opacity: 0.6;
    font-weight: 700;
  }
  .actions {
    display: flex;
    gap: 8px;
    margin-left: auto;
    flex-wrap: wrap;
    align-items: center;
  }
  .auction {
    display: flex;
    gap: 8px;
    align-items: center;
    font-weight: 800;
    max-width: 280px;
    font-size: 14px;
  }
  .buy {
    border-radius: 12px;
    border: 3px solid var(--fuel);
    background: #fff;
    padding: 4px 10px;
    cursor: pointer;
    font-weight: 800;
    font-size: 16px;
  }
  .buy small {
    display: block;
    font-weight: 700;
    opacity: 0.75;
  }
  .banner {
    position: fixed;
    top: 40%;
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
    z-index: 6;
  }
  .toast {
    position: fixed;
    top: 30%;
    left: 50%;
    transform: translateX(-50%);
    background: #fff;
    color: #222;
    font-size: 28px;
    font-weight: 900;
    padding: 14px 30px;
    border-radius: 24px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
    pointer-events: none;
    z-index: 25;
  }
  @media (max-width: 900px) {
    .table {
      flex-direction: column;
    }
    aside {
      width: auto;
      max-height: none;
      min-height: 0;
    }
  }
</style>
