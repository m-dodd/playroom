<script lang="ts">
  import type { HomeProps } from '../../shared/Session.svelte';
  import SeatPicker from '../../shared/SeatPicker.svelte';
  import Popup from '../../shared/Popup.svelte';
  import StickerBook from '../../shared/StickerBook.svelte';
  import { ownerOf, seatLook } from '../../shared/profiles.svelte';
  import { book, nextLesson, selection } from './book.svelte';
  import { lessons } from './lessons';
  import Garden from './Garden.svelte';
  import Bee from './Bee.svelte';
  import AdventureMap from './Map.svelte';
  import Friends from './Friends.svelte';
  import { saveTrail, trailFor } from '../../shared/stats.svelte';

  let { onplay, pausedGame, onresume, onshelf }: HomeProps = $props();
  let owner = $derived(ownerOf(0));
  let player = $derived(seatLook(0, 'Guest'));
  let next = $derived(nextLesson(owner));
  let resume = $derived(pausedGame === owner);
  let popup = $state<'badges' | 'lessons' | 'friends' | 'help' | null>(null);
  let view = $state<'menu' | 'map' | null>(null);
  let trail = $derived(trailFor(owner));
  let ready = $derived(trail.stars.length > 0 || lessons.every(lesson => book.has(lesson.id, owner)));
  let map = $derived(view ? view === 'map' : ready && !pausedGame);

  function play(index: number) {
    selection.index = index;
    selection.stop = null;
    onplay();
  }

  function travel(stop: number) {
    selection.stop = stop;
    onplay();
  }
</script>

<Garden>
  <nav>
    {#if map}
      <button class="pill" onclick={() => view = 'menu'}>◀ Menu · {player.face} {player.name}</button>
      <button class="pill" onclick={() => popup = 'friends'}>🐾 My friends</button>
    {:else}
      <button class="pill" onclick={onshelf}>◀ All games</button>
    {/if}
    <button class="pill" onclick={() => popup = 'badges'}>🏅 Badges · {book.count(owner)}/{book.stickers.length}</button>
    <button class="pill" onclick={() => popup = 'help'} aria-label="How to play">❓</button>
  </nav>
  {#if map}
    <AdventureMap {trail} play={travel} waiting={!!pausedGame} />
  {:else}
  <div class="menu">
    <header>
      <div class="bee"><Bee /></div>
      <h1>Typing Garden</h1>
    </header>
    <div class="panel">
      <h2>Who's typing?</h2>
      <SeatPicker seat={0} />
      <div class="lesson">
        {#if ready && !resume}
          <strong>My endless adventure</strong>
          <p>Follow the map to find friends and movies!</p>
        {:else}
          <span>{resume ? 'Your game is waiting' : `Lesson ${next + 1} of ${lessons.length}`}</span>
          <strong>{resume ? 'Ready to keep growing?' : lessons[next].name}</strong>
          <p>{resume ? 'Your flowers are right where you left them.' : lessons[next].tip}</p>
        {/if}
      </div>
      {#if pausedGame && !resume}
        <p>Play will replace another player's waiting round.</p>
      {/if}
      <div class="buttons">
        {#if resume || !ready}
          <button class="big" onclick={() => resume ? onresume() : play(next)}>{resume ? '▶ Keep going' : '▶ Play'}</button>
        {/if}
        <button class={ready && !resume ? 'big' : 'pill'} onclick={() => view = 'map'}>🗺️ Adventure map</button>
        <button class="pill" onclick={() => popup = 'lessons'}>🌱 Pick a lesson</button>
      </div>
    </div>
  </div>
  {/if}

  {#if popup}
    <Popup onclose={() => popup = null}>
      {#if popup === 'badges'}
        <StickerBook {book} {owner} who="{player.face} {player.name}" />
      {:else if popup === 'friends'}
        <Friends {trail} choose={(buddy) => saveTrail(owner, { ...trail, buddy })} />
      {:else if popup === 'lessons'}
        <h2>Pick a lesson</h2>
        <p>{pausedGame ? 'Starting a lesson replaces the waiting round.' : 'Play any lesson as often as you like!'}</p>
        <div class="lessons">
          {#each lessons as lesson, i (lesson.id)}
            {@const done = book.has(lesson.id, owner)}
            <button class:done class:next={i === next && !done} onclick={() => play(i)}>
              <span>{done ? lesson.badge : i === next ? '🌱' : '·'}</span>
              {i+1}. {lesson.name}
              {#if done}<b>✓</b>{/if}
            </button>
          {/each}
        </div>
      {:else}
        <h2>How to play</h2>
        <div class="help">
          <p>🌱 Press the yellow key on your keyboard. Each key grows a flower! Take your time. A wrong key just gives you another try.</p>
          <p>🐝 Start with one finger. In lesson 4, feel for the bumps on F and J. Rest your pointers there.</p>
          <p>👐 Rest your fingers on <b>A S D F</b> and <b>J K L ;</b> in the home row. Use the finger that lights up. Come back home after each reach.</p>
          <p>🏅 Finish a lesson for a badge. Try the last two lessons for speed. Get 9 out of 10 keys right to set a record.</p>
          <p>🗺️ On the map, finish a stop to move forward. Get a friend and a movie every three stops. Pick a friend to type with you in My friends.</p>
          <p>🚀 The map climbs one level every two islands: home row words, then every letter, sentences, big letters, questions and longer and longer stories. After the home row, each level ends with a 🏰 gate. Hit its target to open the next level.</p>
          <p>⭐ Finish a stop for one star. Get 9 out of 10 keys right for two. For three, get 95% right and beat your usual speed. Your goal grows as you get faster!</p>
          <p>Pick your own player to save your scores. Guests share a badge book and map.</p>
        </div>
      {/if}
    </Popup>
  {/if}
</Garden>

<style>
  .menu { margin: auto 0; width: min(100%, 760px); }
  header { display: flex; align-items: center; justify-content: center; gap: 2%; margin-bottom: 2vh; }
  .bee { width: 21%; }
  h1 {
    color: white;
    font-size: min(9.2vw, 76px);
    letter-spacing: -.04em;
    margin: 0;
    font-weight: 1000;
    line-height: 1;
    paint-order: stroke fill;
    -webkit-text-stroke: min(1.25vw, 10px) #492d65;
    text-shadow: 0 .1em #492d65;
  }
  .panel { max-width: 620px; margin: auto; }
  h2 { margin: 0 0 14px; font-size: clamp(22px, 3.6vh, 32px); }
  .lesson { display: grid; margin: clamp(18px, 3vh, 32px) 0 20px; gap: 3px; }
  .lesson span { color: #705191; font-size: 16px; }
  strong { font-size: clamp(26px, 4.3vh, 38px); line-height: 1.15; }
  p { font-size: clamp(16px, 2.2vh, 20px); margin: 6px 0 10px; font-weight: 700; }
  .buttons { display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 18px; margin-bottom: 8px; }
  .buttons .pill { background: #eee4ff; padding: 14px 20px; }
  .buttons .big { min-width: 176px; }
  .lessons { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(258px,100%),1fr)); gap: 9px; }
  .lessons button {
    font: inherit;
    font-size: 18px;
    text-align: left;
    color: inherit;
    background: #f2edff;
    border: 3px solid transparent;
    display: flex;
    gap: 10px;
    padding: 8px;
    align-items: center;
    border-radius: 15px;
    cursor: pointer;
  }
  .lessons span { font-size: 24px; width: 36px; text-align: center; }
  .lessons b { margin-left: auto; color: #188651; }
  .lessons .done { background: #d5f8e1; }
  .lessons .next { border-color: #ffbc2b; background: #fff1be; }
  .help { text-align: left; line-height: 1.45; }
</style>
