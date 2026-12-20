<script lang="ts">
  import type { GameProps } from '../../shared/Session.svelte';
  import { ownerOf, profileById } from '../../shared/profiles.svelte';
  import { GUEST, type Sticker } from '../../shared/stickers.svelte';
  import Confetti from '../../shared/Confetti.svelte';
  import * as sound from '../../shared/sound';
  import { COUNTABLES, grade, HATS, isKnown, PICTURES, planRound, score, summary, valueOf, wordCase, WORDS, type Question } from './learn';
  import { lines, YUM } from './lines';
  import { applyVoice, book, hatsEarned, progressFor, ROUND_STICKERS, saveProgress, selection, settings } from './store.svelte';
  import { hush, say } from './speech';
  import { leveledUp, levelOf, stopsLeft, WORLDS, worldOf } from './worlds';
  import Treat from './Treat.svelte';
  import Scene from './Scene.svelte';
  import Munchy from './Munchy.svelte';
  import Friends from './Friends.svelte';
  import Trip from './Trip.svelte';

  let { paused, onmenu, onstatus, onnewgame }: GameProps = $props();

  const owner = ownerOf(0);
  const name = profileById(owner)?.name ?? '';
  const track = selection.track;
  // Work on a copy and save after every answer.
  const progress = $state(structuredClone($state.snapshot(progressFor(owner))));
  const hatsBefore = hatsEarned(progress);
  const roundsBefore = progress.rounds;
  const world = worldOf(roundsBefore);
  let scene = $state(world.id);
  const plan = planRound(track, progress, name);
  for (const item of plan.fresh) progress.skills[item] = 0;
  saveProgress(owner, $state.snapshot(progress));
  applyVoice();

  let index = $state(0);
  let q: Question = $derived(plan.questions[index]);
  let mood = $state<'idle' | 'hungry' | 'chomp' | 'happy' | 'no' | 'dance'>('hungry');
  let misses = $state(0);
  let wrong = $state<number | null>(null);
  let eaten = $state<number[]>([]);
  let flights = $state<Record<number, string>>({});
  let jar = $state(0);
  let busy = $state(false);
  let done = $state(false);
  let showPicture = $state(false);
  let learned = $state<string[]>([]);
  let stickers = $state<Sticker[]>([]);
  let newHat = $state<string | null>(null);
  let levelUp = $state(false);
  // Spelling: how many letters are in place and which tiles are used.
  let filled = $state(0);
  let used = $state<number[]>([]);
  // Counting: the order the things were tapped.
  let counted = $state<number[]>([]);
  let munchyBox = $state<HTMLElement>();
  let gone = false;

  const thing = world.count[Math.floor(Math.random() * world.count.length)];
  const variant = () => Math.floor(Math.random() * YUM.length);
  // Cycle request styles across finds. Replay keeps the same wording.
  let request = variant();
  const requests = plan.questions.map(question => question.kind === 'find' ? request++ : 0);
  let word = $derived(q?.kind === 'spell' ? valueOf(q.item) : '');
  let shown = $derived(q?.kind === 'spell' ? wordCase(progress, word) : '');
  let picture = $derived(q?.kind === 'spell' ? WORDS.find(([w]) => w === word)?.[1] ?? '' : '');
  let answer = $derived(q ? (q.kind === 'spell' ? shown[filled] : valueOf(q.item)) : '');

  $effect(() => onstatus(done || (owner !== GUEST && !profileById(owner)) ? null : owner));
  $effect(() => { if (!paused) sound.setMuted(!settings.effects); });
  // Leaving the game, even mid-sentence, stops Munchy talking.
  $effect(() => () => { gone = true; hush(); });

  /** Talk only while the game is on screen. */
  function talk(list: string[]) {
    return paused || gone ? Promise.resolve(false) : say(list);
  }

  function prompt(): string[] {
    if (!q) return [];
    switch (q.kind) {
      case 'meet': return lines.meet(q.item);
      case 'find': return lines.find(q.item, requests[index]);
      case 'starts': return misses ? lines.startsHint(valueOf(q.item)) : lines.starts(valueOf(q.item));
      case 'count': return lines.count(thing);
      case 'all': return lines.all(q.item);
      case 'spell': return filled ? lines.spellMiss(answer.toUpperCase(), answer.toUpperCase()).slice(1) : lines.spellStart(word, answer.toUpperCase());
    }
  }

  let ask = () => { if (!done && q) talk(prompt()); };
  $effect(() => {
    void index;
    if (paused) hush();
    else {
      const timer = setTimeout(ask, track === 'letters' ? 120 : 250);
      return () => clearTimeout(timer);
    }
  });

  function praise(): string[] {
    const value = valueOf(q.item);
    if (q.kind === 'starts') return misses ? ['Yes!'] : lines.startsYes(value);
    if (q.kind === 'count') return lines.countYes(Number(value), thing);
    const praise = lines.praise(q.item, variant());
    if (track !== 'letters') return praise;
    // One quick reaction for familiar letters. Pair new capitals with their picture.
    if (q.kind === 'meet' || isKnown(progress, q.item)) return [praise[0]];
    return [praise.at(-1)!];
  }

  async function pick(choice: number, event: MouseEvent | null) {
    if (busy || done || paused) return;
    const value = q.choices[choice];
    if (q.kind === 'spell') return place(choice, value);
    if (value !== valueOf(q.item)) return miss(choice, value);
    if (q.kind === 'all') return gather(choice, event);
    busy = true;
    fly(choice, event);
    mood = 'hungry';
    hush();
    await wait(620);
    if (!gone && !paused) sound.chomp();
    mood = 'chomp';
    jar++;
    showPicture = true;
    if (q.kind !== 'meet' && grade(progress, q.item, misses === 0)) learned.push(q.item);
    saveProgress(owner, $state.snapshot(progress));
    await talk(praise());
    next();
  }

  /** Send a treat flying into Munchy's mouth. */
  function fly(choice: number, event: MouseEvent | null) {
    const target = (event?.currentTarget as HTMLElement | undefined) ?? document.querySelectorAll<HTMLElement>('.choices .treat')[choice];
    if (target && munchyBox) {
      const from = target.getBoundingClientRect();
      const to = munchyBox.getBoundingClientRect();
      flights[choice] = `${to.left + to.width / 2 - from.left - from.width / 2}px, ${to.top + to.height * .62 - from.top - from.height / 2}px`;
    }
    eaten = [...eaten, choice];
  }

  /** "Find every A": each right one gets eaten; the last one finishes the question. */
  async function gather(choice: number, event: MouseEvent | null) {
    fly(choice, event);
    const found = eaten.length;
    const total = q.choices.filter(value => value === valueOf(q.item)).length;
    showPicture = true;
    hush();
    setTimeout(() => { if (!gone && !paused) sound.chomp(); }, 600);
    if (found < total) {
      mood = 'chomp';
      setTimeout(() => { if (mood === 'chomp' && !busy) mood = 'hungry'; }, 900);
      talk(lines.allOne(found, total - found));
      return;
    }
    busy = true;
    await wait(620);
    mood = 'chomp';
    jar++;
    if (grade(progress, q.item, misses === 0)) learned.push(q.item);
    saveProgress(owner, $state.snapshot(progress));
    await talk(lines.allDone(variant()));
    next();
  }

  async function miss(choice: number, value: string) {
    misses++;
    wrong = choice;
    mood = q.kind === 'starts' ? 'idle' : 'no';
    sound.plink(0);
    setTimeout(() => { if (wrong === choice) wrong = null; }, 520);
    if (q.kind === 'count') {
      if (await talk(lines.countAgain())) await countAloud();
    } else if (q.kind === 'starts') {
      await talk(lines.startsHint(valueOf(q.item)));
    } else if (q.kind === 'all') {
      await talk([lines.miss(q.item.slice(0, 2) + value, q.item, false)[0], ...lines.all(q.item)]);
    } else {
      await talk(lines.miss(q.item.slice(0, 2) + value, q.item, misses >= 2));
    }
    if (!done) mood = 'hungry';
  }

  async function countAloud() {
    counted = [];
    const total = Number(valueOf(q.item));
    for (let i = 0; i < total; i++) {
      counted = [...counted, i];
      if (!(await talk(lines.countOne(i + 1)))) return;
    }
  }

  function tapThing(i: number) {
    if (busy || counted.includes(i)) return;
    counted = [...counted, i];
    sound.plink(counted.length);
    talk(lines.countOne(counted.length));
  }

  async function place(choice: number, value: string) {
    if (value !== answer) {
      misses++;
      wrong = choice;
      mood = 'no';
      setTimeout(() => { if (wrong === choice) wrong = null; }, 520);
      await talk(lines.spellMiss(value.toUpperCase(), answer.toUpperCase()));
      if (!done) mood = 'hungry';
      return;
    }
    used = [...used, choice];
    filled++;
    sound.plink(filled);
    if (filled < shown.length) {
      talk(lines.spellNext(value.toUpperCase(), shown[filled].toUpperCase()));
      return;
    }
    busy = true;
    mood = 'chomp';
    sound.chomp();
    jar++;
    if (grade(progress, q.item, misses === 0)) learned.push(q.item);
    saveProgress(owner, $state.snapshot(progress));
    await talk(lines.spellDone(word, variant()));
    next();
  }

  function next() {
    if (gone) return;
    if (index + 1 < plan.questions.length) {
      index++;
      misses = 0;
      wrong = null;
      eaten = [];
      flights = {};
      filled = 0;
      used = [];
      counted = [];
      showPicture = false;
      mood = 'hungry';
      busy = false;
    } else {
      finish();
    }
  }

  async function finish() {
    done = true;
    mood = 'dance';
    progress.rounds++;
    const count = summary(progress);
    const rewards = [
      progress.rounds <= ROUND_STICKERS ? 'round-' + progress.rounds : '',
      count.upper + count.lower >= 1 ? 'letter-1' : '',
      count.upper >= 5 ? 'letters-5' : '', count.upper >= 13 ? 'letters-13' : '', count.upper >= 26 ? 'letters-26' : '',
      count.lower >= 26 ? 'lower-26' : '',
      ['N:0', ...Array.from({ length: 10 }, (_, i) => 'N:' + (i + 1))].every(item => score(progress, item) >= 4) ? 'numbers-10' : '',
      count.numbers >= 21 ? 'numbers-20' : '',
      count.words >= 1 ? 'word-1' : '', count.words >= 10 ? 'words-10' : '',
    ];
    for (const key of rewards) {
      const sticker = key && book.award(key, owner);
      if (sticker) stickers.push(sticker);
    }
    const hats = hatsEarned(progress);
    if (hats > hatsBefore) {
      newHat = HATS[hats - 1][0];
      progress.hat = hats - 1;
    }
    const up = leveledUp(roundsBefore, progress.rounds);
    if (up) progress.seen = levelOf(progress.rounds);
    saveProgress(owner, $state.snapshot(progress));
    sound.win();
    const cheer = lines.party();
    if (stickers.length) cheer.push(...lines.sticker());
    for (const item of learned) {
      if (!item.startsWith('P:')) cheer.push(...lines.learned(item));
    }
    if (newHat) cheer.push(...lines.newHat(hats - 1));
    await wait(500);
    if (!(await talk(cheer))) return;
    if (!up) {
      talk(lines.step(stopsLeft(progress.rounds)));
      return;
    }
    // A new level: a friend joins and the scene changes to the next place.
    levelUp = true;
    sound.win();
    await wait(900);
    scene = worldOf(progress.rounds).id;
    talk(lines.levelUp(levelOf(progress.rounds)));
  }

  function wait(ms: number) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  function keyboard(event: KeyboardEvent) {
    if (paused || done || busy || event.ctrlKey || event.metaKey || event.altKey || event.key.length !== 1 || !q) return;
    const key = event.key.toLowerCase();
    const choice = q.choices.findIndex((value, i) => value.toLowerCase() === key && !used.includes(i) && !eaten.includes(i));
    if (choice >= 0) pick(choice, null);
  }
  let hat = $derived(progress.hat === null ? null : HATS[progress.hat][0]);
</script>

<svelte:window onkeydown={keyboard} />

<Scene world={scene}>
  <nav>
    <button class="pill round" onclick={() => { hush(); onmenu(); }} aria-label="Home">🏠</button>
    <div class="jar" aria-label="{jar} of {plan.questions.length} snacks">
      {#each plan.questions as _, i}<span class:full={i < jar}>{i < jar ? '⭐' : '·'}</span>{/each}
    </div>
    <button class="pill round" onclick={() => { if (!busy) ask(); }} aria-label="Say it again">🔊</button>
  </nav>

  {#if done}
    {#if !paused}<Confetti />{/if}
    <div class="party">
      {#if levelUp}
        {@const next = worldOf(progress.rounds)}
        {@const friend = levelOf(progress.rounds) - 2 < WORLDS.length ? WORLDS[levelOf(progress.rounds) - 2].friend : null}
        <h2 class="banner">LEVEL UP! ⭐ {levelOf(progress.rounds)}</h2>
        <div class="levelup">
          {#if friend}<span class="joiner">{friend[0]}</span>{/if}
          <div class="munchy giant"><Munchy mood="dance" hat={newHat ?? hat} /></div>
          <span class="joiner place">{next.face}</span>
        </div>
      {:else}
        <div class="with-friends">
          <div class="munchy giant"><Munchy mood="dance" hat={newHat ?? hat} /></div>
          <Friends rounds={progress.rounds} />
        </div>
      {/if}
      <Trip rounds={progress.rounds} from={roundsBefore} hat={newHat ?? hat} />
      <div class="prizes">
        {#each learned as item}
          <div class="prize learned">
            {#if item.startsWith('P:')}{PICTURES[valueOf(item)][1]} {/if}
            {item.startsWith('W:') ? `${WORDS.find(([w]) => w === valueOf(item))?.[1]} ${wordCase(progress, valueOf(item))}` : valueOf(item)}
          </div>
        {/each}
        {#each stickers as sticker (sticker.key)}<div class="prize">{sticker.face}</div>{/each}
        {#if newHat}<div class="prize hat">{newHat}</div>{/if}
      </div>
      <div class="again">
        <button class="go" onclick={onnewgame} aria-label="Play again">▶</button>
        <button class="go home" onclick={() => { hush(); onmenu(); }} aria-label="Home">🏠</button>
      </div>
    </div>
  {:else if q}
    <div class="stage">
      <div class="with-friends">
        <button class="munchy" bind:this={munchyBox} onclick={() => { if (!busy) ask(); }} aria-label="Say it again">
          <Munchy {mood} {hat} />
        </button>
        <Friends rounds={roundsBefore} size="clamp(22px, 4.4vh, 40px)" />
      </div>
      <div class="card" class:wide={q.kind === 'count' || q.kind === 'spell'}>
        {#if q.kind === 'starts'}
          <button class="pair" onclick={() => { if (!busy) ask(); }} aria-label="Say it again">
            <span class="picture">{PICTURES[valueOf(q.item)][1]}</span>
            <span class="glyph" class:reveal={misses > 0 || showPicture}>{misses || showPicture ? valueOf(q.item) : '?'}</span>
          </button>
        {:else if q.kind === 'meet' || (q.kind === 'find' && showPicture && q.item.startsWith('U:'))}
          <div class="glyph">{valueOf(q.item)}</div>
          {#if q.item.startsWith('U:')}<div class="picture">{PICTURES[valueOf(q.item)][1]}</div>{/if}
        {:else if q.kind === 'count'}
          <div class="frame">
            {#each Array(10) as _, i}
              {@const there = i < Number(valueOf(q.item))}
              <button class="cell" disabled={!there} onclick={() => tapThing(i)} aria-label={there ? COUNTABLES[thing][1] : 'empty'}>
                {#if there}<span class:counted={counted.includes(i)}>{COUNTABLES[thing][0]}</span>
                  {#if counted.includes(i)}<b>{counted.indexOf(i) + 1}</b>{/if}{/if}
              </button>
            {/each}
          </div>
        {:else if q.kind === 'spell'}
          <div class="picture">{picture}</div>
          <div class="slots">
            {#each shown as letter, i}
              <span class="slot" class:filled={i < filled} class:guide={i >= filled && (score(progress, q.item) < 2 || (i === filled && misses > 0))}>{letter}</span>
            {/each}
          </div>
        {:else}
          <button class="ear" onclick={() => { if (!busy) ask(); }} aria-label="Say it again">
            {#if showPicture}<span class="glyph">{valueOf(q.item)}</span>
            {:else}👂{/if}
          </button>
        {/if}
      </div>
    </div>

    <div class="choices">
      {#each q.choices as value, i (q.item + i)}
        <Treat {value} skin={world.treat} phase={i} small={q.kind === 'spell' || q.kind === 'all'} flight={flights[i]}
          state={q.kind === 'spell' && used.includes(i) ? 'used' : eaten.includes(i) ? 'eaten' : wrong === i ? 'wrong' : misses >= (q.kind === 'starts' ? 1 : 2) && value === answer ? 'hint' : 'ready'}
          onpick={(event) => pick(i, event)} />
      {/each}
    </div>
  {/if}
</Scene>

<style>
  nav { display: flex; align-items: center; justify-content: space-between; width: 100%; gap: 10px; }
  .round { font-size: 30px; width: 64px; height: 64px; padding: 0; }
  .jar { display: flex; gap: 2px; min-width: 0; background: #ffffffb3; border-radius: 999px; padding: 6px 12px; font-size: clamp(15px, min(4.2vw, 3.4vh), 34px); }
  .jar span { width: 1.15em; color: #b89dd4; }
  .jar .full { animation: pop .4s ease-out; }
  .stage { display: flex; align-items: center; justify-content: center; gap: clamp(12px, 4vw, 60px); flex: 1; width: 100%; }
  .munchy { width: min(36vw, 38vh, 330px); padding: 0; border: none; background: none; cursor: pointer; }
  .munchy.giant { width: min(56vw, 36vh, 380px); }
  .with-friends { display: grid; justify-items: center; gap: 4px; }
  .banner {
    margin: 0; font-size: clamp(36px, 7vh, 72px); color: #fff; letter-spacing: .04em;
    -webkit-text-stroke: 3px #6a3dc9; paint-order: stroke fill; text-shadow: 0 6px 0 #6a3dc9; animation: pop .6s ease-out both;
  }
  .levelup { display: flex; align-items: center; gap: clamp(10px, 3vw, 40px); }
  .joiner { font-size: clamp(70px, 13vh, 130px); line-height: 1; animation: join 1s ease-out .4s both; }
  .joiner.place { animation-delay: 1.2s; }
  @keyframes join { from { transform: scale(0) rotate(-30deg); } 60% { transform: scale(1.25) rotate(8deg); } }
  .card {
    min-width: min(34vw, 36vh, 330px); min-height: min(30vw, 32vh, 300px); display: grid; place-items: center; gap: 8px;
    background: #fffaf1; border: 6px solid white; border-radius: 40px; box-shadow: 0 8px 0 #e8c9a3; padding: 16px;
  }
  .card.wide { min-width: min(46vw, 560px); }
  .glyph { font-family: 'Andika', 'Comic Sans MS', 'Chalkboard SE', 'Century Gothic', sans-serif; font-size: clamp(110px, 22vh, 220px); line-height: 1; color: #6a3dc9; }
  .picture { font-size: clamp(64px, 12vh, 120px); line-height: 1; }
  .pair { display: grid; gap: 10px; justify-items: center; border: none; background: none; cursor: pointer; }
  .pair .picture { font-size: clamp(76px, 16vh, 160px); }
  .pair .glyph { font-size: clamp(58px, 11vh, 110px); color: #957aa8; }
  .pair .reveal { color: #6a3dc9; background: #ffeb80; border-radius: .22em; padding: 0 .24em; animation: pop .25s ease-out; }
  .ear { border: none; background: none; cursor: pointer; font-size: clamp(110px, 20vh, 200px); line-height: 1; }
  .frame { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; background: #ffd9a8; padding: 8px; border-radius: 18px; }
  .cell { position: relative; width: clamp(54px, min(8vw, 10vh), 92px); aspect-ratio: 1; border-radius: 12px; border: 3px solid #e2a35f; background: #fff; font-size: clamp(34px, min(5.4vw, 7vh), 62px); padding: 0; cursor: pointer; }
  .cell:disabled { cursor: default; background: #fff6e8; }
  .cell .counted { opacity: .45; }
  .cell b { position: absolute; inset: 0; display: grid; place-items: center; font-size: .8em; color: #c2185b; }
  .slots { display: flex; gap: 10px; }
  .slot {
    font-family: 'Andika', 'Comic Sans MS', 'Chalkboard SE', 'Century Gothic', sans-serif; font-size: clamp(56px, 10vh, 100px);
    width: 1em; height: 1.2em; display: grid; place-items: center; border-bottom: 8px solid #6a3dc9; color: transparent; line-height: 1;
  }
  .slot.guide { color: #6a3dc933; }
  .slot.filled { color: #2f1b4a; animation: pop .3s ease-out; }
  .choices { display: flex; flex-wrap: wrap; justify-content: center; gap: clamp(10px, 3vw, 40px); padding-bottom: 3vh; }
  .party { display: grid; justify-items: center; gap: 2vh; margin: auto; }
  .prizes { display: flex; gap: 16px; flex-wrap: wrap; justify-content: center; }
  .prize {
    font-size: clamp(54px, 9vh, 90px); line-height: 1; padding: 14px 20px; border-radius: 30px; background: #fff3c4;
    border: 5px solid #ffc93c; box-shadow: 0 6px 0 #e59b18; animation: pop .5s ease-out both;
  }
  .prize.learned { font-family: 'Andika', 'Comic Sans MS', 'Century Gothic', sans-serif; color: #6a3dc9; background: #efe6ff; border-color: #b69aff; box-shadow: 0 6px 0 #8a6ad8; }
  .again { display: flex; gap: 28px; }
  .go {
    width: clamp(90px, 14vh, 130px); aspect-ratio: 1; border-radius: 50%; border: 6px solid white; font-size: clamp(42px, 7vh, 64px);
    color: white; background: linear-gradient(#5ee08f, #23b35f); box-shadow: 0 8px 0 #188043; cursor: pointer;
  }
  .go.home { background: linear-gradient(#ffd36b, #ffb020); box-shadow: 0 8px 0 #c47f00; }
  @keyframes pop { from { transform: scale(.4); } }
  @media (max-width: 700px) {
    .stage { flex-direction: column; }
    .munchy { width: min(46vw, 28vh); }
  }
</style>
