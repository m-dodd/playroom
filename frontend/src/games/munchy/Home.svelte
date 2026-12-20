<script lang="ts">
  import type { HomeProps } from '../../shared/Session.svelte';
  import SeatPicker from '../../shared/SeatPicker.svelte';
  import Popup from '../../shared/Popup.svelte';
  import StickerBook from '../../shared/StickerBook.svelte';
  import { ownerOf, profileById, seatLook } from '../../shared/profiles.svelte';
  import { freshProgress, HATS, wordsOpen, type Track } from './learn';
  import { applyVoice, book, hatsEarned, progressFor, saveProgress, selection } from './store.svelte';
  import { hush, say } from './speech';
  import { lines } from './lines';
  import { levelOf, WORLDS, worldOf } from './worlds';
  import Scene from './Scene.svelte';
  import Munchy from './Munchy.svelte';
  import Friends from './Friends.svelte';
  import Trip from './Trip.svelte';
  import Grownups from './Grownups.svelte';

  let { onplay, pausedGame, onresume, onshelf }: HomeProps = $props();
  let owner = $derived(ownerOf(0));
  let player = $derived(seatLook(0, 'Guest'));
  let name = $derived(profileById(owner)?.name ?? '');
  let progress = $derived(progressFor(owner));
  let resume = $derived(pausedGame === owner);
  let open = $derived(wordsOpen(progress));
  let hats = $derived(hatsEarned(progress));
  let hat = $derived(progress.hat === null ? null : HATS[progress.hat][0]);
  let world = $derived(worldOf(progress.rounds));
  let popup = $state<'stickers' | 'hats' | 'grown' | null>(null);
  let mood = $state<'idle' | 'happy' | 'no'>('idle');
  let shake = $state('');

  function talk(list: string[]) {
    applyVoice();
    return say(list);
  }
  // Going into a game or back to the shelf stops Munchy talking.
  $effect(() => hush);

  // Reached a new place since Munchy last said hello there (or played before
  // places existed): welcome him with the level-up news.
  let welcome = $state(false);
  $effect(() => {
    const level = levelOf(progress.rounds);
    if ((progress.seen ?? 1) >= level) return;
    saveProgress(owner, { ...progress, seen: level });
    welcome = true;
    mood = 'happy';
    setTimeout(async () => {
      await talk(lines.levelUp(level));
      mood = 'idle';
    }, 400);
  });

  async function play(track: Track) {
    if (track === 'words' && !open) {
      shake = 'words';
      mood = 'no';
      await talk(lines.lockedLong());
      shake = '';
      mood = 'idle';
      return;
    }
    hush();
    selection.track = track;
    onplay();
  }

  function wear(i: number) {
    if (i >= hats) {
      talk(lines.hatLocked(i));
      return;
    }
    saveProgress(owner, { ...progress, hat: progress.hat === i ? null : i });
    talk(progress.hat === i ? lines.wearing(i) : lines.noHat());
  }
</script>

<Scene world={world.id}>
  <nav>
    <button class="pill" onclick={() => { hush(); onshelf(); }}>◀ All games</button>
    <button class="pill icon" onclick={() => { popup = 'stickers'; talk(lines.stickers()); }} aria-label="Stickers">📒 {book.count(owner)}</button>
    <button class="pill icon" onclick={() => { popup = 'hats'; talk(lines.dressUp()); }} aria-label="Dress up">👒</button>
    <button class="pill" onclick={() => (popup = 'grown')}>⚙️ Grown-ups</button>
  </nav>

  <div class="hello">
    <div class="with-friends">
      {#if welcome}<div class="banner">LEVEL UP! ⭐ {levelOf(progress.rounds)}</div>{/if}
      <button class="munchy" onclick={async () => { mood = 'happy'; await talk([...lines.hello(), ...lines.welcome(WORLDS.indexOf(world))]); mood = 'idle'; }} aria-label="Munchy says hi">
        <Munchy {mood} {hat} />
      </button>
      <Friends rounds={progress.rounds} />
    </div>
    <div class="who">
      <SeatPicker seat={0} />
    </div>
  </div>

  {#key `${owner}:${progress.rounds}`}<Trip rounds={progress.rounds} {hat} />{/key}

  {#if resume}
    <button class="snack resume" onclick={() => { hush(); onresume(); }} aria-label="Keep going">▶</button>
  {/if}
  <div class="snacks">
    <button class="snack letters" onclick={() => play('letters')} onmouseenter={() => talk(lines.track('letters'))} aria-label="Letters">
      <span class="label">A b C</span>
    </button>
    <button class="snack numbers" onclick={() => play('numbers')} onmouseenter={() => talk(lines.track('numbers'))} aria-label="Numbers">
      <span class="label">1 2 3</span>
    </button>
    <button class="snack words" class:locked={!open} class:shake={shake === 'words'} onclick={() => play('words')}
      onmouseenter={() => talk(open ? lines.track('words') : lines.locked())} aria-label="Words">
      <span class="label small">🐱 cat</span>
      {#if !open}<span class="lock">🔒</span>{/if}
    </button>
  </div>
  {#if pausedGame && !resume}<p class="note">Playing will replace {pausedGame === 'guest' ? "a guest's" : "another player's"} waiting game.</p>{/if}

  {#if popup}
    <Popup wide={popup === 'grown'} onclose={() => { hush(); popup = null; }}>
      {#if popup === 'stickers'}
        <StickerBook {book} {owner} who="{player.face} {player.name}" />
      {:else if popup === 'hats'}
        <h2>Dress up Munchy</h2>
        <div class="wardrobe">
          <div class="model"><Munchy mood="happy" {hat} /></div>
          <div class="hats">
            {#each HATS as [face, label], i}
              <button class:on={progress.hat === i} disabled={false} class:locked={i >= hats} onclick={() => wear(i)} aria-label={label}>
                {i < hats ? face : '🔒'}
              </button>
            {/each}
          </div>
        </div>
      {:else}
        <Grownups {progress} {name} reset={() => saveProgress(owner, freshProgress())} />
      {/if}
    </Popup>
  {/if}
</Scene>

<style>
  nav { display: flex; width: 100%; gap: 10px; align-items: center; flex-wrap: wrap; }
  nav button:first-child { margin-right: auto; }
  .icon { font-size: 22px; }
  .hello { display: flex; align-items: center; justify-content: center; gap: 3vw; flex-wrap: wrap; }
  .with-friends { display: grid; justify-items: center; gap: 4px; }
  .banner {
    font-size: clamp(28px, 5vh, 50px); color: #fff; -webkit-text-stroke: 3px #6a3dc9; paint-order: stroke fill;
    text-shadow: 0 5px 0 #6a3dc9; animation: pop .6s ease-out both;
  }
  @keyframes pop { from { transform: scale(.3); } }
  .munchy { width: min(30vw, 30vh, 280px); border: none; background: none; padding: 0; cursor: pointer; }
  .who { background: #fffaf1; border: 5px solid white; border-radius: 30px; padding: 12px; box-shadow: 0 6px 0 #e8c9a3; max-width: 420px; }
  .snacks { display: flex; gap: clamp(14px, 4vw, 50px); flex-wrap: wrap; justify-content: center; margin-top: 1vh; }
  .snack {
    position: relative; width: clamp(130px, min(24vw, 26vh), 230px); aspect-ratio: 1; border-radius: 50%; cursor: pointer;
    border: 8px solid white; box-shadow: 0 10px 0 #0000002a; display: grid; place-items: center; padding: 0;
    background: radial-gradient(circle at 30% 30%, #ffd9a0 0 8%, transparent 9%), radial-gradient(circle at 70% 64%, #7a4421 0 5%, transparent 6%),
      radial-gradient(circle at 28% 70%, #7a4421 0 5%, transparent 6%), radial-gradient(circle at 74% 28%, #7a4421 0 5%, transparent 6%), #f2b66d;
  }
  .snack:hover { transform: translateY(-6px) rotate(-4deg); }
  .label {
    font-family: 'Andika', 'Comic Sans MS', 'Chalkboard SE', 'Century Gothic', sans-serif; font-weight: 700;
    font-size: clamp(34px, min(6vw, 7vh), 60px); color: #3b2257; background: #fff8ecdd; border-radius: 20px; padding: 0 12px;
  }
  .label.small { font-size: clamp(28px, min(5vw, 6vh), 50px); }
  .letters { border-color: #ff8fb8; }
  .numbers { border-color: #7fd3ff; }
  .words { border-color: #8ee08d; }
  .locked { filter: grayscale(.8) opacity(.75); }
  .lock { position: absolute; right: 2%; bottom: 2%; font-size: clamp(34px, 6vh, 56px); }
  .resume { width: clamp(100px, 16vh, 150px); font-size: clamp(44px, 8vh, 70px); color: white; background: linear-gradient(#5ee08f, #23b35f); border-color: white; }
  .note { background: #fffd; border-radius: 20px; padding: 6px 14px; }
  .wardrobe { display: flex; gap: 20px; align-items: center; justify-content: center; flex-wrap: wrap; }
  .model { width: 220px; }
  .hats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
  .hats button { font-size: 46px; width: 84px; height: 84px; border-radius: 22px; border: 4px solid #eadcff; background: #fff; cursor: pointer; }
  .hats .on { border-color: #7c5cff; background: #efe6ff; }
  .hats .locked { filter: grayscale(1); opacity: .6; }
  @media (prefers-reduced-motion: no-preference) {
    .snack { transition: transform .2s; }
    .shake { animation: shake .5s ease-in-out 2; }
    @keyframes shake { 25% { transform: rotate(-10deg); } 75% { transform: rotate(10deg); } }
  }
</style>
