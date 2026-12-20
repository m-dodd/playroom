<script lang="ts">
  import type { GameProps } from '../../shared/Session.svelte';
  import { ownerOf, profileById, seatLook } from '../../shared/profiles.svelte';
  import { GUEST, type Sticker } from '../../shared/stickers.svelte';
  import { recordTyping, saveTrail, trailFor, typingStats } from '../../shared/stats.svelte';
  import Confetti from '../../shared/Confetti.svelte';
  import * as sound from '../../shared/sound';
  import { adventureBadges, book, selection, settings, save } from './book.svelte';
  import { lessons, makeRound, guide, keyName, wordsPerMinute } from './lessons';
  import Bee from './Bee.svelte';
  import Garden from './Garden.svelte';
  import Flower from './Flower.svelte';
  import Keyboard from './Keyboard.svelte';
  import { adventureRound, completeStop, friend, gateAt, GIFT_INTERVAL, islandName, levelOf, levels, passesGate, speedGoal, STOPS, starCount } from './adventure';
  import Movie from './Movie.svelte';
  import Pet from './Pet.svelte';

  let { paused, onmenu, onstatus, onnewgame }: GameProps = $props();

  // A waiting round belongs to the player who started it, even if seats change.
  const owner = ownerOf(0);
  let player = $derived(seatLook(0, 'Guest'));
  const index = selection.index;
  const stop = selection.stop;
  const trip = stop === null ? null : adventureRound(stop, trailFor(owner).practice);
  const lesson = trip ?? lessons[index];
  const text = trip ? trip.words.join(' ') : makeRound(lessons[index]);
  const goal = speedGoal(trailFor(owner));
  const gate = stop === null ? null : gateAt(stop);
  let passed = $state(true);
  // Long passages read like a page of a book instead of one big word.
  const long = text.length > 70;
  const gift = stop !== null && stop === trailFor(owner).stars.length && (stop+1) % GIFT_INTERVAL === 0
    ? (stop+1) / GIFT_INTERVAL - 1 : null;
  let movie = $state(false);
  let buddy = $derived(trailFor(owner).buddy);
  let missed = '';
  let stars = $state(0);
  const colors = ['#ff7b9f', '#fff', '#ba91ff', '#ff935b'];
  let position = $state(0);
  let misses = $state(0);
  let retry = $state(false);
  let streak = $state(0);
  let best = $state(0);
  let hints = $state(true);
  let badges = $state<Sticker[]>([]);
  let wpm = $state(0);
  let record = $state(false);

  let finished = $derived(position === text.length);
  let target = $derived(text[position]);
  let label = $derived(target ? keyName(target) : '');
  let wordStart = $derived(text.lastIndexOf(' ', position - 1) + 1);
  let word = $derived(text.slice(wordStart).split(' ')[0]);
  let wordIndex = $derived(text.slice(0, position).split(' ').length - 1);
  let showHelp = $derived(hints || retry || !!lesson.hunt);
  let accuracy = $derived(position / Math.max(1, position + misses));

  $effect(() => onstatus(finished || (owner !== GUEST && !profileById(owner)) ? null : owner));
  $effect(() => {
    if (!paused) sound.setMuted(settings.muted);
  });

  // Count only active time in the speed lessons, starting with the first key.
  let started: number | null = null;
  let elapsed = 0;
  let hidden = $state(document.hidden);
  $effect(() => {
    if (!lesson.speed || !position) return;
    if (finished || paused || hidden) {
      if (started !== null) elapsed += performance.now() - started;
      started = null;
    } else {
      started ??= performance.now();
    }
  });

  function type(event: KeyboardEvent) {
    if (paused || finished || hidden || event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return;
    if (event.key === 'Escape') {
      onmenu();
      return;
    }
    if (event.key.length !== 1) return;
    // Space belongs to the word even if a hint or sound button still has focus.
    if (event.key === ' ' && target !== ' ' && event.target instanceof HTMLButtonElement) return;
    event.preventDefault();
    if (event.repeat) return;

    // Lower-case letters forgive Caps Lock. Big letters need Shift.
    const right = /[a-z]/.test(target) ? event.key.toLowerCase() === target : event.key === target;
    if (!right) {
      const letter = target.toLowerCase();
      if (stop !== null && /[a-z]/.test(letter) && !missed.includes(letter)) missed += letter;
      retry = true;
      misses++;
      streak = 0;
      return;
    }

    retry = false;
    position++;
    streak++;
    best = Math.max(best, streak);
    if (finished) finish();
    else if (streak === 5 || streak === 10 || streak === 20) sound.freeTurn();
    else sound.plink(position);
  }

  function finish() {
    if (started !== null) {
      wpm = wordsPerMinute(position, elapsed + performance.now() - started);
      record = owner !== GUEST && accuracy >= .9 && wpm > (typingStats(owner)?.bestWpm ?? 0);
    }
    const qualified = accuracy >= .9 ? wpm : 0;
    recordTyping(owner, position, best, qualified);
    const rewards: string[] = [];
    if (stop === null) {
      const id = lessons[index].id;
      rewards.push(id);
      if (book.has(id, owner)) rewards.push('again');
    } else {
      stars = starCount(position, misses, wpm, goal);
      // A replay of a gate already opened can't close it again.
      passed = stop < trailFor(owner).stars.length || passesGate(stop, accuracy, wpm);
      const updated = completeStop(trailFor(owner), stop, stars, text, missed, qualified, passed);
      saveTrail(owner, updated);
      movie = passed && gift !== null;
      if (passed) rewards.push(...adventureBadges(stop, updated.stars, movie));
    }
    if (best >= 5) rewards.push('five');
    if (best >= 10) rewards.push('ten');
    if (best >= 20) rewards.push('steady');
    if (!misses) rewards.push('perfect');
    if (qualified >= 10) rewards.push('speed');
    for (const step of [5, 15, 20, 25, 30, 40]) if (qualified >= step) rewards.push('wpm-' + step);
    for (const key of rewards) {
      const badge = book.award(key, owner);
      if (badge) badges.push(badge);
    }
    if (passed) sound.win();
    else sound.lose();
  }

  function start(next: number) {
    selection.index = next;
    selection.stop = null;
    onnewgame();
  }
</script>

<svelte:window onkeydown={type} />
<svelte:document onvisibilitychange={() => hidden = document.hidden} />

{#snippet flowers()}
  {@const parts = trip ? trip.words : [...text]}
  <div class="flowers" style="--count:{parts.length}">
    {#each parts as _, i}
      <div><Flower color={colors[i % colors.length]} bloom={trip ? finished || wordIndex > i : position > i} /></div>
    {/each}
  </div>
{/snippet}

<Garden>
  <nav>
    <button class="pill" onclick={onmenu}>{finished && stop !== null ? '◀ Map' : '◀ Menu'}</button>
    {#if !lesson.hunt && !finished}
      <button class="pill" aria-pressed={hints} onclick={() => hints = !hints}>💡 Hints {hints ? 'on' : 'off'}</button>
    {/if}
    <button class="pill" aria-label={settings.muted ? 'Turn sound on' : 'Mute sound'} onclick={() => { settings.muted = !settings.muted; save(); }}>
      {settings.muted ? '🔇' : '🔊'}
    </button>
  </nav>

  {#if movie && gift !== null && !paused}
    <Movie id={gift} onclose={() => movie = false} />
  {:else if finished}
    {#if !paused && passed}<div class="confetti"><Confetti /></div>{/if}
    <div class="panel result">
      {#if stop !== null && !passed && gate}
        <div class="stars">🏰</div>
        <h1>Almost there!</h1>
        <p>The gate opens at {Math.round(gate.accuracy * 100)}% right and {gate.wpm} words a minute.</p>
        <p class="goal">You got {Math.floor(accuracy * 100)}% right {accuracy >= gate.accuracy ? '✓' : ''} and {wpm} words a minute {wpm >= gate.wpm ? '✓' : ''}</p>
        <p>{accuracy < gate.accuracy ? 'Slow down a little and aim for every key.' : 'Keep your fingers on the home row and find a steady beat.'} Practise on this island, then try again!</p>
      {:else if stop !== null}
        <div class="stars">{'⭐'.repeat(stars)}</div>
        <h1>{(stop+1) % STOPS === 0 ? 'Island complete!' : 'Stop ' + (stop+1) + ' complete!'}</h1>
        {#if gift !== null && passed}
          <div class="prize">
            <div class="pet"><Pet id={gift} happy /></div>
            <button class="pill" onclick={() => movie = true}>🎬 Replay</button>
            <button class="pill" onclick={() => saveTrail(owner, { ...trailFor(owner), buddy: gift })}>
              {trailFor(owner).buddy === gift ? 'With you ✓' : 'Bring ' + friend(gift).title}
            </button>
          </div>
        {/if}
      {:else}
        {@render flowers()}
        <h1>{index === lessons.length - 1 ? 'Garden party!' : 'You grew a garden!'}</h1>
      {/if}
      <p>{player.face} {player.name} · {position} flowers · {best} in a row</p>
      {#if lesson.speed && passed}
        <p>{wpm} words a minute · {Math.floor(accuracy * 100)}% right</p>
        {#if stop !== null}
          <p class="goal">{stars === 3 ? `🎯 You beat your goal of ${goal}!`
            : accuracy < .95 ? '🎯 Get 95% right for the third star.'
            : `🎯 Type ${goal} words a minute for the third star.`}</p>
        {/if}
        {#if record}<p>🏆 New personal best!</p>
        {:else if accuracy < .9}<p>Try a little slower for a record.</p>
        {:else if typingStats(owner)?.bestWpm}<p>🏆 Your best is {typingStats(owner)?.bestWpm} words a minute.</p>{/if}
      {/if}
      {#if badges.length}
        <h2>{badges.length === 1 ? 'New badge!' : 'New badges!'}</h2>
        <div class="badges">
          {#each badges as badge (badge.key)}
            <div><span>{badge.face}</span>{badge.name}</div>
          {/each}
        </div>
      {:else if stop === null}
        <p>{lessons[index].badge} {lesson.name} complete!</p>
      {/if}
      <div class="buttons">
        {#if stop !== null}
          <button class="big secondary" onclick={onnewgame}>{passed ? 'Play again' : 'Try the gate again'}</button>
          <button class="big" onclick={onmenu}>🗺️ Back to map</button>
        {:else}
          <button class="big secondary" onclick={() => start(index)}>Play again</button>
          {#if index + 1 < lessons.length}
            <button class="big" onclick={() => start(index + 1)}>Next lesson ▶</button>
          {:else}
            <button class="big" onclick={onmenu}>Back to garden</button>
          {/if}
        {/if}
      </div>
    </div>
  {:else}
    <section class="round">
      <header>
        <h1>{stop === null ? index + 1 : islandName(Math.floor(stop/STOPS)) + ' · ' + (stop+1)}. {lesson.name}</h1>
        <p>{lesson.tip}</p>
        {#if trip}
          {@const level = levels[levelOf(Math.floor(stop! / STOPS))]}
          <p class="chips"><span>{level.face} {level.name}</span><span>{gate ? `🏰 Gate: ${Math.round(gate.accuracy * 100)}% right · ${gate.wpm} words a minute` : `🎯 ⭐⭐⭐ 95% right · ${goal} words a minute`}</span></p>
        {/if}
      </header>
      <div class="prompt" class:long>
        <div class="friend">
          {#if buddy === null}<Bee happy={position > 0 && !retry} />
          {:else}<div class="buddy"><Pet id={buddy} happy={position > 0 && !retry}/></div>{/if}
        </div>
        <div class="bubble" aria-live="polite" aria-atomic="true">
          <div class="instruction">{lesson.hunt ? 'Find the key' : showHelp ? guide(target) : 'Type this'}</div>
          {#key position}
            {#if lesson.words && target !== ' '}
              <div class="word">
                {#each word as letter, i}
                  <span class:typed={wordStart+i < position} class:current={wordStart+i === position}>{letter}</span>
                {/each}
              </div>
            {:else}
              <div class="letter" class:space={target === ' '}>{label}</div>
            {/if}
          {/key}
        </div>
      </div>

      {#if trip}
        <div class="phrase" class:long>
          {#if long}
            <div class="reader">
              {#if buddy === null}<Bee happy={position > 0 && !retry} />
              {:else}<Pet id={buddy} happy={position > 0 && !retry}/>{/if}
            </div>
          {/if}
          <p>
            {#each trip.words as part, i}
              {@const begin = text.split(' ').slice(0, i).join(' ').length + (i ? 1 : 0)}
              <span class:typed={i < wordIndex} class:reading={i === wordIndex}>{#if i === wordIndex}{#each part as letter, j}{#if begin + j === position}<mark class:miss={retry}>{letter}</mark>{:else if begin + j < position}<em>{letter}</em>{:else}{letter}{/if}{/each}{:else}{part}{/if}</span>{' '}
            {/each}
          </p>
        </div>
      {/if}
      <div class="progress">
        {@render flowers()}
        <span>{trip ? `${Math.min(wordIndex + Number(finished), trip.words.length)} / ${trip.words.length} words` : `${position} / ${text.length}`}</span>
      </div>
      <Keyboard target={showHelp ? target : ''} hands={!lesson.hunt} />
      <div class="streak" aria-live="polite">
        {#if retry}You can do it! Look for {label}.
        {:else if streak >= 2}⭐ {streak} in a row!
        {:else if position === 1}🌷 Your first flower!
        {:else}Press {label} on your keyboard{/if}
      </div>
    </section>
  {/if}
</Garden>

<style>
  .stars { font-size: clamp(28px,5vh,60px); }
  .prize { display: flex; gap: 10px; align-items: center; justify-content: center; flex-wrap: wrap; margin: 10px 0; }
  .prize button { background: #e4deff; }
  .pet { width: min(12vh,96px); }
  .buddy { width: 77%; margin: auto; }
  .phrase { display: flex; gap: 16px; align-items: center; justify-content: center; font-size: clamp(17px, 2.7vh, 26px); max-width: min(94vw, 980px); }
  .phrase p { margin: 0; text-align: center; font-size: inherit; line-height: 1.5; }
  .phrase.long { font-size: clamp(19px, 3.1vh, 30px); background: #fffffff0; border-radius: 24px; padding: 12px 24px; box-shadow: 0 6px #c4dae4; }
  .phrase.long p { text-align: left; }
  .reader { flex: none; width: min(12vw, 13vh, 110px); }
  .typed { color: #228354; }
  .reading { text-decoration: underline 3px #b93672; text-underline-offset: 6px; }
  .reading em { font-style: normal; color: #228354; }
  mark { background: #ffdf40; border-radius: .15em; padding: 0 .04em; color: inherit; }
  mark.miss { background: #ffb0c4; }
  .prompt.long { display: none; }
  .chips { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; }
  .chips span { background: #ffffffd9; border-radius: 999px; padding: 2px 12px; font-size: clamp(14px, 2vh, 19px); }
  .goal { font-weight: 800; color: #8a3e74; }
  @media (max-width: 680px) { .reader { display: none; } .phrase.long { padding: 10px 14px; } }
  .round {
    display: flex;
    flex-direction: column;
    gap: clamp(10px, 1.9vh, 22px);
    align-items: center;
    width: 100%;
    margin: auto;
  }
  h1 { margin: 0; font-size: clamp(26px, 4.5vh, 52px); line-height: 1.1; font-weight: 1000; }
  p { margin: 6px 0 0; font-size: clamp(16px, 2.5vh, 24px); }
  .prompt { display: flex; gap: min(5vw, 44px); align-items: center; }
  .friend { width: min(24vw, 21vh, 210px); }
  .bubble {
    position: relative;
    background: white;
    min-width: min(48vw, 28vh, 300px);
    border-radius: 28px;
    box-shadow: 0 6px #c4dae4;
    padding: 10px 20px;
  }
  .bubble::before {
    content: '';
    position: absolute;
    top: 40%;
    right: 99%;
    border: min(3vw, 19px) solid transparent;
    border-right-color: white;
  }
  .instruction { font-size: clamp(17px, 2.6vh, 26px); color: #705191; }
  .letter, .word {
    height: clamp(68px, 11vh, 140px);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: clamp(62px, 11vh, 124px);
    font-weight: 1000;
    line-height: 1;
  }
  .word, .space { font-size: min(9vw, 8vh, 86px); }
  .word span { padding: 0 .05em .1em; }
  .typed { color: #228354; }
  .current { background: #ffdf40; border-radius: .2em; }
  .progress { display: flex; gap: 12px; align-items: center; margin-top: 4px; }
  .progress span, .streak {
    padding: 5px 14px;
    border-radius: 999px;
    background: #ffffffde;
    font-size: clamp(16px, 2.4vh, 23px);
  }
  .flowers { display: flex; align-items: center; justify-content: center; min-height: 7vh; }
  .flowers div { width: min(calc(62vw / var(--count)), 6vh, 58px); }
  .streak { margin-top: 8px; }
  .result { margin: auto; width: min(100%, 720px); }
  .result .flowers { margin-bottom: 12px; }
  .result .flowers div { max-width: calc(100% / var(--count)); }
  h2 { margin: 2.5vh 0 12px; color: #a43b77; }
  .badges, .buttons { display: flex; flex-wrap: wrap; justify-content: center; gap: 16px; }
  .badges > div { display: grid; justify-items: center; gap: 6px; max-width: 130px; }
  .badges span {
    display: grid;
    place-items: center;
    font-size: clamp(32px, 6vh, 64px);
    width: 1.6em;
    aspect-ratio: 1;
    border-radius: 50%;
    background: #ffe898;
    border: 4px solid #ffba37;
    box-shadow: 0 4px #ed8b23;
  }
  .buttons { margin: 4vh auto 10px; }
  @media (prefers-reduced-motion: reduce) { .confetti { display: none; } }
  @media (prefers-reduced-motion: no-preference) {
    .letter, .current, .badges span { animation: pop .23s ease-out; }
    @keyframes pop { from { transform: scale(.78); } }
  }
  @media (max-height: 720px) {
    .round { gap: 8px; }
    .bubble { padding: 6px 14px; }
    .round h1 { font-size: 26px; }
    .round p { margin: 2px 0; }
  }
</style>
