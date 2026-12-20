<script lang="ts">
  // The path to the next place: one stop per snack time. Give `from` (snack
  // times before this one) and Munchy hops from there to `rounds`.
  import { onMount, untrack } from 'svelte';
  import { levelOf, STOPS, worldOf } from './worlds';
  import Munchy from './Munchy.svelte';

  let { rounds, from = rounds, hat = null, onarrive }: { rounds: number; from?: number; hat?: string | null; onarrive?: () => void } = $props();
  // The stretch of path shown is the one Munchy starts on. Read once: a new
  // trip is a new component.
  const { base, end } = untrack(() => {
    const base = Math.floor(from / STOPS) * STOPS;
    return { base, end: Math.min(rounds - base, STOPS) };
  });
  const world = worldOf(base);
  const next = worldOf(base + STOPS);
  const level = levelOf(base);
  let pos = $state(untrack(() => from) - base);
  let hopping = $state(false);

  onMount(() => {
    if (pos === end) return;
    const timer = setTimeout(() => {
      hopping = true;
      pos = end;
      setTimeout(() => { hopping = false; onarrive?.(); }, 1100);
    }, 700);
    return () => clearTimeout(timer);
  });
</script>

<div class="trip" aria-label="Level {level}: {world.title}, stop {Math.min(pos, STOPS)} of {STOPS}">
  <span class="level">⭐ {level}</span>
  <div class="path">
    <span class="place here">{world.face}</span>
    <div class="track">
      {#each Array(STOPS - 1) as _, i}
        <span class="stop" class:done={i + 1 <= pos} style="left: {((i + 1) / STOPS) * 100}%">{i + 1 <= pos ? '⭐' : ''}</span>
      {/each}
      <span class="walker" class:hopping style="left: {(pos / STOPS) * 100}%"><Munchy mood={hopping ? 'dance' : 'happy'} {hat} /></span>
    </div>
    <span class="place next" class:reached={pos >= STOPS}>{next.face}</span>
  </div>
</div>

<style>
  .trip { display: flex; align-items: center; gap: 10px; width: min(92vw, 620px); background: #ffffffc4; border-radius: 999px; padding: 6px 14px; }
  .level { font-size: clamp(18px, 3vh, 26px); white-space: nowrap; color: #6a3dc9; }
  .path { flex: 1; display: flex; align-items: center; gap: 4px; }
  .place { font-size: clamp(30px, 5.4vh, 48px); line-height: 1; }
  .next { filter: grayscale(.6) opacity(.7); }
  .next.reached { filter: none; animation: arrive .8s ease-out; }
  .track { position: relative; flex: 1; height: clamp(46px, 7vh, 64px); margin: 0 clamp(18px, 3vh, 30px); }
  .track::before { content: ''; position: absolute; left: 0; right: 0; top: 50%; border-top: 6px dotted #b69aff; translate: 0 -50%; }
  .stop {
    position: absolute; top: 50%; translate: -50% -50%; width: clamp(24px, 4vh, 34px); aspect-ratio: 1; border-radius: 50%;
    background: #fff; border: 4px solid #b69aff; display: grid; place-items: center; font-size: clamp(14px, 2.4vh, 20px);
  }
  .stop.done { border-color: #ffc93c; background: #fff3c4; }
  .walker { position: absolute; bottom: 0; width: clamp(46px, 7vh, 64px); translate: -50% 0; z-index: 1; }
  @media (prefers-reduced-motion: no-preference) {
    .walker { transition: left 1s cubic-bezier(.4, 0, .4, 1); }
    .hopping { animation: hop .33s ease-in-out 3; }
    @keyframes hop { 50% { bottom: 40%; } }
    @keyframes arrive { 40% { transform: scale(1.6) rotate(10deg); } }
  }
</style>
