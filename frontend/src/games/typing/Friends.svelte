<script lang="ts">
  import { untrack } from 'svelte';
  import { GIFT_INTERVAL, friend, movies, type Trail } from './adventure';
  import Pet from './Pet.svelte';
  import Movie from './Movie.svelte';
  import Bee from './Bee.svelte';
  import { settings } from './book.svelte';
  import { setMuted } from '../../shared/sound';

  let { trail, choose }: { trail: Trail; choose: (id: number | null) => void } = $props();
  let movie = $state<number | null>(null);
  let count = $derived(Math.floor(trail.stars.length / GIFT_INTERVAL));
  const size = 6;
  let last = $derived(Math.max(0, Math.ceil(count / size) - 1));
  let page = $state(untrack(() => last));

  function watch(id: number) {
    setMuted(settings.muted);
    movie = id;
  }
</script>

{#if movie !== null}
  <Movie id={movie} onclose={() => movie = null} />
{:else}
  <h2>My friends · {count}</h2>
  <p>Every {GIFT_INTERVAL} stops you meet a friend and get a movie!</p>
  <button class="pill" onclick={() => choose(null)}><span class="bee"><Bee/></span> {trail.buddy === null ? 'Bee is with you ✓' : 'Bring Bee'}</button>
  <div class="cards">
    {#each Array(Math.min(count - page * size, size)) as _, i}
      {@const id = page * size + i}
      {@const pet = friend(id)}
      <article>
        <div class="portrait"><Pet {id} happy={trail.buddy === id}/></div>
        <strong>{pet.title}</strong>
        <button class="pill" onclick={() => choose(id)}>{trail.buddy === id ? 'With you ✓' : 'Bring along'}</button>
        <button class="movie" onclick={() => watch(id)}>▶ {movies[pet.movie]}</button>
      </article>
    {/each}
  </div>
  {#if last}
    <button class="pill" disabled={page===0} onclick={() => page--}>◀</button>
    {page+1} / {last+1}
    <button class="pill" disabled={page===last} onclick={() => page++}>▶</button>
  {/if}
{/if}

<style>
  h2, p { margin: 0 0 12px; }
  .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(190px,100%),1fr)); gap: 12px; margin: 14px 0; }
  article { display: grid; gap: 7px; justify-items: center; align-content: start; padding: 12px 4px; border-radius: 24px; background: #dfedff; }
  .portrait { width: min(94px, 13vh); }
  .bee { display: inline-block; width: 40px; vertical-align: middle; }
  .movie { font: inherit; font-size: 15px; cursor: pointer; color: #67359b; border: none; background: transparent; padding: 6px; }
</style>
