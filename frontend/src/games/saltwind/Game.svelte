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
  import Cards from './Cards.svelte';
  import { BUILDS, CHARTS, COSTS, handText, RESOURCES, SEAT_COLORS, total } from './look';
  import Rules from './Rules.svelte';
  import Seats from './Seats.svelte';
  import { HELPERS, saveSettings, settings } from './settings.svelte';
  import { Table } from './table.svelte';
  import TradeSheet from './TradeSheet.svelte';

  // Saltwind's screen: the island in the middle, the rivals and the log on the
  // right, your cards and buttons along the bottom. Questions the game asks you
  // (throw cards away, answer an offer, pick who to rob) appear in the bottom bar.
  let { paused, onmenu, onstatus, onnewgame }: GameProps = $props();

  const table = new Table({
    isPaused: () => paused,
    onStatus: (inProgress) => onstatus(inProgress),
    onNewGame: () => onnewgame(),
    animate,
  });

  type BuildMode = 'trail' | 'village' | 'town' | null;
  let mode: BuildMode = $state(null);
  let stormTile: number | null = $state(null); // chosen tile, waiting for "who to rob"
  let choosing: 'bounty' | 'embargo' | null = $state(null);
  let bountyPicks: number[] = $state([]);
  let discardPicks = $state([0, 0, 0, 0, 0]);
  let tradeOpen = $state(false);
  let diceShown: [number, number] = $state([3, 4]);
  let rolling = $state(false);
  let rolledNumber: number | null = $state(null);
  let freshPiece: { kind: string; at: number } | null = $state(null);
  // The last roll and what it brought you: a pop-up over the island for a few
  // seconds, then a note by the dice until the next roll.
  let lastRoll: { id: number; seat: number; total: number; storm: boolean; mine: number[] | null } | null =
    $state(null);
  let rollPopup = $state(false);
  const ROLL_POPUP_MS = 3000;

  onMount(() => {
    sound.setMuted(settings.muted);
    void table.start();
  });

  let position = $derived(table.state);
  let canAct = $derived(table.canAct);
  let phase = $derived(position?.phase);
  let me = $derived(position ? position.hands[0] : [0, 0, 0, 0, 0]);

  // A new position: forget half-made choices.
  $effect(() => {
    void position;
    mode = null;
    stormTile = null;
    choosing = null;
    bountyPicks = [];
    discardPicks = [0, 0, 0, 0, 0];
  });

  const movesNamed = (name: string) => (position?.legal_moves ?? []).filter((m) => m[0] === name);
  const placesOf = (name: string) => movesNamed(name).map((m) => m[1] as number);

  // What can be tapped on the island right now. A hint never takes choices away:
  // it adds its own spot (marked 💡) to whatever you could tap anyway.
  let hintPlace = $derived(table.hinted && ['trail', 'village', 'town', 'storm'].includes(table.hinted[0] as string)
    ? { kind: table.hinted[0] as string, at: table.hinted[1] as number } : null);
  const withHint = (targets: number[], kinds: string[]) =>
    hintPlace && kinds.includes(hintPlace.kind) && !targets.includes(hintPlace.at) ? [...targets, hintPlace.at] : targets;
  let vertexTargets = $derived.by(() => {
    if (!canAct) return [];
    let targets: number[] = [];
    if (phase === 'setup_village' || mode === 'village') targets = placesOf('village');
    else if (mode === 'town') targets = placesOf('town');
    return withHint(targets, ['village', 'town']);
  });
  let edgeTargets = $derived.by(() => {
    if (!canAct) return [];
    const placing = phase === 'setup_trail' || phase === 'free_trails' || mode === 'trail';
    return withHint(placing ? placesOf('trail') : [], ['trail']);
  });
  let tileTargets = $derived.by(() => {
    if (!canAct || phase !== 'storm' || stormTile !== null) return [];
    return [...new Set(placesOf('storm'))];
  });
  let stars = $derived(
    settings.showSpots && canAct && (phase === 'setup_village' || phase === 'main') && table.helpers
      ? table.helpers.best_spots : [],
  );

  // ---------------------------------------------------------------- taps

  function onvertex(vertex: number) {
    // A hinted spot builds what the hint said; otherwise the chosen build button decides.
    if (hintPlace && hintPlace.at === vertex) return table.pick([hintPlace.kind, vertex]);
    const kind = phase === 'setup_village' ? 'village' : (mode ?? 'village');
    table.pick([kind, vertex]);
  }

  function onedge(edge: number) {
    table.pick(['trail', edge]);
  }

  function ontile(tile: number) {
    const victims = movesNamed('storm').filter((m) => m[1] === tile).map((m) => m[2] as number);
    if (victims.length === 1) table.pick(['storm', tile, victims[0]]);
    else stormTile = tile;
  }

  function onbuild(key: string) {
    table.hinted = null; // your own choice replaces the hint
    if (key === 'buy') return table.pick(['buy']);
    mode = mode === key ? null : (key as BuildMode);
  }

  function onchart(key: string) {
    if (key === 'bounty' || key === 'embargo') {
      choosing = choosing === key ? null : key;
      bountyPicks = [];
      return;
    }
    table.pick(['play', key]);
  }

  function pickBounty(resource: number) {
    bountyPicks = [...bountyPicks, resource];
    if (bountyPicks.length === 2) {
      const [a, b] = [...bountyPicks].sort();
      if (table.allows(['play', 'bounty', a, b])) table.pick(['play', 'bounty', a, b]);
      else {
        table.showToast('The bank has run short of that.');
        bountyPicks = [];
      }
    }
  }

  const canBuild = (key: string) => movesNamed(key).length > 0;

  /** Under each build button: what you're still missing, or why you can't build it now. */
  function buildNote(key: string): string {
    if (canBuild(key)) return '✅ ready';
    const missing = COSTS[key].map((cost, r) => Math.max(0, cost - me[r]));
    if (total(missing)) return `need ${handText(missing)}`;
    if (key === 'village') return 'no spot: lay trails';
    if (key === 'town') return 'needs a village';
    return 'none left';
  }

  /** "🛖2 🏰1 🛤️+2": your points, piece by piece. */
  let pointsText = $derived.by(() => {
    if (!position) return '';
    const mine = position.owner.map((owner, v) => (owner === 0 ? (position!.town[v] ? 'town' : 'village') : ''));
    const parts = [`🛖${mine.filter((m) => m === 'village').length}`, `🏰${mine.filter((m) => m === 'town').length}`];
    if (position.trail_holder === 0) parts.push('🛤️+2');
    if (position.fleet_holder === 0) parts.push('⚓+2');
    const treasure = position.charts[0][4] + position.fresh[0][4];
    if (treasure) parts.push(`💎+${treasure}`);
    return parts.join('  ');
  });
  const canPlay = (key: string) => movesNamed('play').some((m) => m[1] === key);

  // ---------------------------------------------------------------- animation

  async function animate(result: MoveResult, _move: Move) {
    if (result.dice) {
      rolling = true;
      sound.whoosh();
      await table.sleep(550);
      diceShown = result.dice;
      rolling = false;
      const rolled = result.dice[0] + result.dice[1];
      rolledNumber = rolled;
      setTimeout(() => rolledNumber === rolled && (rolledNumber = null), 1800);
      const mine = result.gains?.['0'] ?? null;
      const id = (lastRoll?.id ?? 0) + 1;
      lastRoll = { id, seat: result.mover, total: rolled, storm: !!result.storm, mine };
      rollPopup = true;
      setTimeout(() => lastRoll?.id === id && (rollPopup = false), ROLL_POPUP_MS);
      if (result.storm) sound.capture();
      else if (mine) sound.freeTurn();
      else sound.plink(rolled);
    }
    if (result.built) {
      freshPiece = { kind: result.built, at: result.at ?? -1 };
      sound.plink(3);
    }
    if (result.stolen !== undefined) sound.chomp();
    if (result.traded_with !== undefined) sound.freeTurn();
  }

  // ---------------------------------------------------------------- words

  /** What the last roll did for you, in one line. */
  let rollWords = $derived.by(() => {
    if (!lastRoll) return '';
    if (lastRoll.storm) return 'The storm! No tile pays on a 7.';
    if (lastRoll.mine) return `You get ${handText(lastRoll.mine)}`;
    return `Nothing for you: no village of yours touches a ${lastRoll.total} that pays.`;
  });

  let rivalTurn = $derived(position && !position.is_over && position.to_move !== 0 ? position.to_move : null);

  let prompt = $derived.by(() => {
    if (!position || position.is_over) return '';
    if (rivalTurn !== null) {
      const what = position.phase === 'answer' ? 'is thinking about the offer' : table.thinking ? 'is thinking' : '';
      return `${table.who(rivalTurn)} ${what || 'is playing'}...`;
    }
    if (table.busy) return '';
    if (table.hinted && !hintPlace) return `💡 Hint: ${hintWords(table.hinted)}`;
    if (hintPlace) {
      const what = { trail: 'lay a trail on the 💡 side', village: 'build a village on the 💡 corner',
        town: 'turn the 💡 village into a town', storm: 'send the storm to the 💡 tile' }[hintPlace.kind];
      return `💡 Hint: ${what}`;
    }
    return {
      setup_village: 'Place a starting village on a glowing corner 👆',
      setup_trail: 'Now lay a trail from it 👆',
      roll: 'Roll the dice! (You may play a chart first.)',
      main: mode ? `Tap a glowing ${mode === 'trail' ? 'side' : 'corner'} to build a ${mode}` : 'Build, trade or play a chart. Then end your turn.',
      discard: `The storm! Throw away ${position.owed[0]} cards.`,
      storm: stormTile === null ? 'Move the storm ⛈️: tap a tile' : 'Who do you rob?',
      free_trails: `Lay a free trail (${position.free_trails} left) 👆`,
      answer: '',
      partner: '',
      over: '',
    }[position.phase];
  });

  function hintWords(move: Move): string {
    const name = move[0] as string;
    if (name === 'roll') return 'roll the dice.';
    if (name === 'end') return 'end your turn.';
    if (name === 'buy') return 'buy a chart.';
    if (name === 'bank') return `trade ${RESOURCES[move[1] as number].icon} with the bank for ${RESOURCES[move[2] as number].icon}.`;
    if (name === 'offer') return `offer ${handText(move[1] as number[])} for ${handText(move[2] as number[])}.`;
    if (name === 'play') return `play your ${CHARTS.find((c) => c.key === move[1])?.name}.`;
    if (name === 'discard') return `throw away ${handText(move[1] as number[])}.`;
    if (name === 'yes' || name === 'no') return `say ${name}.`;
    if (name === 'partner') return `trade with ${table.who(move[1] as number)}.`;
    if (name === 'cancel') return 'call off the trade.';
    if (name === 'skip') return 'stop laying free trails.';
    return name;
  }

  let offerWords = $derived.by(() => {
    if (!position?.offer) return '';
    const [gives, gets] = position.offer;
    return `${table.who(position.current)} offers ${handText(gives)} for your ${handText(gets)}`;
  });

  const DICE = ['⚀', '⚁', '⚂', '⚃', '⚄', '⚅'];
  let myCharts = $derived(
    position ? CHARTS.map((chart, kind) => ({ ...chart, ready: position.charts[0][kind], waiting: position.fresh[0][kind] }))
      .filter((c) => c.ready + c.waiting > 0) : [],
  );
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
        <Board state={position} {vertexTargets} {edgeTargets} {tileTargets} {stars} showPips={settings.showPips}
               showOdds={settings.showOdds} rolled={rolledNumber} fresh={freshPiece} {onvertex} {onedge} {ontile} hint={hintPlace} />
      </div>
      {#if rollPopup && lastRoll}
        {#key lastRoll.id}
          <div class="roll-pop" class:good={lastRoll.mine} class:storm={lastRoll.storm}
               in:fly={{ y: -20, duration: 250 }}>
            🎲 {table.who(lastRoll.seat)} rolled <b>{lastRoll.total}</b>. {rollWords}
          </div>
        {/key}
      {/if}
      {@render asking()}
      </div>

      <aside>
        <Seats state={position} names={table.names} faces={table.faces} thinking={table.thinking} />
        <div class="dice-row">
          <span class="dice" class:rolling>{DICE[diceShown[0] - 1]}{DICE[diceShown[1] - 1]}</span>
          <span class="dice-note">
            {#if lastRoll}{table.who(lastRoll.seat)} rolled {lastRoll.total}<br />
              <small class="roll-words" class:good={lastRoll.mine}>{rollWords}</small><br />
            {/if}
            <small>📜 {position.deck_left} charts left</small>
          </span>
        </div>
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
          <div class="my-points">{position.points[0]} ★ <small>of 10</small></div>
          <div class="awards" title="Where your points come from">{pointsText}</div>
        </div>
      </div>

      <Cards hand={me} gained={rollPopup && lastRoll?.mine ? lastRoll.mine : undefined} />

      <div class="charts">
        {#each myCharts as chart (chart.key)}
          <button class="chart" class:picked={choosing === chart.key} title={chart.does}
                  disabled={!canAct || !canPlay(chart.key)} onclick={() => onchart(chart.key)}>
            {chart.icon} {chart.name}{chart.ready + chart.waiting > 1 ? ` x${chart.ready + chart.waiting}` : ''}
            {#if chart.waiting && !chart.ready}<small>next turn</small>{/if}
          </button>
        {/each}
      </div>

      <div class="actions">
        {#if canAct && phase === 'roll'}
          <button class="big" onclick={() => table.pick(['roll'])}>🎲 Roll</button>
        {:else if canAct && phase === 'main'}
          {#each BUILDS as build (build.key)}
            <button class="build" class:picked={mode === build.key} disabled={!canBuild(build.key)}
                    onclick={() => onbuild(build.key)} title={build.points}>
              <span>{build.icon} {build.name}</span>
              <small>{handText(COSTS[build.key])}</small>
              <small class="why">{buildNote(build.key)}</small>
            </button>
          {/each}
          <button class="build" onclick={() => (tradeOpen = true)}><span>🤝 Trade</span><small>bank or table</small></button>
          <button class="big end" onclick={() => table.pick(['end'])}>End turn ✅</button>
        {:else if canAct && phase === 'free_trails'}
          <button class="big secondary" onclick={() => table.pick(['skip'])}>Done</button>
        {/if}
      </div>
    </div>

  {/if}

  <!-- What the game is asking you, or who it's waiting for: floats at the foot of the island. -->
  {#snippet asking()}
    {#if position}
    <div class="prompt">
      {#if prompt}<span class="say" style="--seat:{SEAT_COLORS[rivalTurn ?? 0]}">{prompt}</span>{/if}
      {#if table.hinted && canAct}
        <button class="big" onclick={() => table.hinted && table.pick(table.hinted)}>Do it 👍</button>
        <button class="pill" onclick={() => (table.hinted = null)} title="Hide the hint">✖</button>
      {/if}

      {#if canAct && phase === 'discard'}
        <Cards hand={me} picked={discardPicks} onchange={(next) => (discardPicks = next)} small />
        <button class="big" disabled={total(discardPicks) !== position.owed[0]}
                onclick={() => table.pick(['discard', [...discardPicks]])}>
          Throw away {total(discardPicks)}/{position.owed[0]}
        </button>
      {/if}

      {#if canAct && phase === 'storm' && stormTile !== null}
        {#each movesNamed('storm').filter((m) => m[1] === stormTile) as move (move[2])}
          <button class="big" onclick={() => table.pick(move)}>Rob {table.who(move[2] as number)}</button>
        {/each}
        <button class="pill" onclick={() => (stormTile = null)}>Another tile</button>
      {/if}

      {#if canAct && phase === 'answer'}
        <span class="say">{offerWords}</span>
        <button class="big" disabled={!table.allows(['yes'])} onclick={() => table.pick(['yes'])}>Yes 👍</button>
        <button class="big secondary" onclick={() => table.pick(['no'])}>No 👎</button>
      {/if}

      {#if canAct && phase === 'partner'}
        <span class="say">Who do you trade with?</span>
        {#each movesNamed('partner') as move (move[1])}
          <button class="big" onclick={() => table.pick(move)}>{table.who(move[1] as number)}</button>
        {/each}
        <button class="big secondary" onclick={() => table.pick(['cancel'])}>Nobody</button>
      {/if}

      {#if canAct && choosing === 'bounty'}
        <span class="say">Take two cards ({2 - bountyPicks.length} to go):</span>
        {#each RESOURCES as resource, r (r)}
          <button class="pill" onclick={() => pickBounty(r)}>{resource.icon} {resource.name}</button>
        {/each}
      {/if}

      {#if canAct && choosing === 'embargo'}
        <span class="say">Take every card of:</span>
        {#each RESOURCES as resource, r (r)}
          <button class="pill" onclick={() => table.pick(['play', 'embargo', r])}>{resource.icon} {resource.name}</button>
        {/each}
      {/if}
    </div>
    {/if}
  {/snippet}

  {#if tradeOpen && position && canAct && phase === 'main'}
    <TradeSheet {position} offersLeft={3 - position.offers_made} onmove={(move) => table.pick(move)}
                onclose={() => (tradeOpen = false)} />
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
                   note="Rivals, their level and the island are set from the menu." onclose={() => (table.settingsOpen = false)} />
  {/if}

  {#if table.rulesOpen}
    <RulesPopup title="Saltwind" {Rules} onclose={() => (table.rulesOpen = false)} />
  {/if}

  {#if position?.is_over && !table.busy}
    <ResultCard
      celebrate={position.winner === 0}
      title={position.winner === 0 ? 'You rule the island! 🏝️' : `${table.who(position.winner ?? 1)} wins this time`}
      titleColor={SEAT_COLORS[position.winner ?? 0]}
      cheer={position.winner === 0 ? 'Brilliant trading and building! 🎉' : 'Good game! Want a rematch? 💪'}
      scores={Array.from({ length: position.players }, (_, seat) => ({
        name: table.who(seat), score: position.points[seat], color: SEAT_COLORS[seat],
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
    min-height: 100vh;
    max-width: 100vw;
    overflow-x: hidden;
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 10px 12px 16px;
    box-sizing: border-box;
    background: linear-gradient(180deg, #a9dcf0 0%, #d8f0f7 55%, #f4e3b5 100%);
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
    min-width: 0; /* let the island shrink, so the side panel and buttons always fit */
    position: relative;
  }
  .board {
    height: calc(100vh - 210px);
    min-height: 420px;
    filter: drop-shadow(0 0 10px var(--turn));
    transition: filter 0.4s;
  }
  aside {
    width: 320px;
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    gap: 10px;
    max-height: calc(100vh - 210px);
    min-height: 420px;
  }
  .dice-row {
    display: flex;
    align-items: center;
    gap: 12px;
    background: #fff;
    border-radius: 14px;
    padding: 4px 12px;
  }
  .dice {
    font-size: 52px;
    line-height: 1;
  }
  .dice.rolling {
    animation: shake 0.15s infinite;
  }
  .dice-note {
    font-weight: 800;
    font-size: 18px;
  }
  .roll-words {
    font-weight: 600;
    opacity: 0.8;
  }
  .roll-words.good {
    color: #1f8a3b;
    opacity: 1;
  }
  .roll-pop {
    position: absolute;
    top: 10px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 5;
    max-width: 90%;
    padding: 10px 18px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.95);
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
    font-size: 18px;
    font-weight: 700;
    text-align: center;
    pointer-events: none;
  }
  .roll-pop.good {
    background: #e3f9e5;
    border: 3px solid #2fb34d;
    font-size: 22px;
  }
  .roll-pop.storm {
    background: #e6e9f2;
    border: 3px solid #6b7593;
  }
  .log {
    flex: 1;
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
  .my-points {
    font-size: 24px;
    font-weight: 900;
    color: var(--seat);
  }
  .awards {
    font-size: 14px;
  }
  .charts {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
    max-width: 260px;
  }
  .chart {
    border-radius: 10px;
    border: 2px solid #8b5a2b;
    background: #fff4dc;
    font-weight: 800;
    padding: 6px 8px;
    cursor: pointer;
  }
  .chart small {
    display: block;
    font-weight: 600;
    color: #8b5a2b;
  }
  .chart:disabled {
    opacity: 0.55;
    cursor: default;
  }
  .chart.picked,
  .build.picked {
    background: #2f7bff;
    color: #fff;
  }
  .actions {
    display: flex;
    gap: 8px;
    margin-left: auto;
    flex-wrap: wrap;
    align-items: center;
  }
  .build {
    border-radius: 12px;
    border: 2px solid #2f7bff;
    background: #eef4ff;
    padding: 6px 10px;
    cursor: pointer;
    font-weight: 800;
    font-size: 16px;
  }
  .build span,
  .build small {
    display: block;
  }
  .build .why {
    font-weight: 600;
    color: #555;
  }
  .build:disabled {
    opacity: 0.6;
    cursor: default;
  }
  .end {
    font-size: 20px;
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
  @keyframes shake {
    0%, 100% { transform: rotate(0); }
    50% { transform: rotate(12deg); }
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
    .log {
      max-height: 180px;
    }
  }
</style>
