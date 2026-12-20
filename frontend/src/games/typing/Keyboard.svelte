<script lang="ts">
  import { baseKey, fingers, fingersFor, shiftSide } from './lessons';

  let { target, hands }: { target: string; hands: boolean } = $props();
  let lit = $derived(target ? fingersFor(target) : []);
  let key = $derived(target ? baseKey(target) : '');
  let shift = $derived(target ? shiftSide(target) : null);
  const rows = ['qwertyuiop', "asdfghjkl;'", 'zxcvbnm,./'];
</script>

{#snippet hand(side: 'Left' | 'Right')}
  <svg class="hand" class:right={side === 'Right'} viewBox="0 0 144 172" aria-hidden="true">
    <g fill="#fff5e8" stroke="#5e4682" stroke-width="4">
      <rect x="10" y="82" width="90" height="46" stroke="none" />
      {#each [48, 22, 10, 20] as y, i}
        <rect class:lit={lit.includes(side + ' ' + fingers[i])} x={8 + i*24} {y} width="24" height={102-y} rx="12" />
      {/each}
      <rect class:lit={target === ' '} transform="rotate(35 108 106)" x="95" y="67" width="26" height="77" rx="13" />
      <path d="M8 94V108Q8 136 25 144V158H89V144L111 124" stroke-linecap="round" />
      <rect x="20" y="143" width="74" height="22" rx="9" fill="#ae97f9" />
    </g>
  </svg>
{/snippet}

<div class="keyboard">
  {#if hands}{@render hand('Left')}{/if}
  <div class="board" aria-hidden="true">
    {#each rows as row, r}
      <div class="row">
        {#if r === 2}<kbd class="shift" class:lit={shift === 'Left'}>⇧ Shift</kbd>{/if}
        {#each row as letter}
          <kbd class:home={hands && 'asdfjkl;'.includes(letter)} class:bump={letter === 'f' || letter === 'j'} class:lit={key === letter}>
            {letter.toUpperCase()}
          </kbd>
        {/each}
        {#if r === 2}<kbd class="shift" class:lit={shift === 'Right'}>⇧ Shift</kbd>{/if}
      </div>
    {/each}
    <div class="row"><kbd class="space" class:lit={target === ' '}>Space</kbd></div>
  </div>
  {#if hands}{@render hand('Right')}{/if}
</div>

<style>
  .keyboard {
    --unit: min(7vw, 9vh, 78px);
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 1.4vw;
    position: relative;
  }
  .hand { width: min(12vw, 16vh); }
  .right { transform: scaleX(-1); }
  .hand .lit { fill: #ffce28; stroke: #a35600; }
  .board {
    font-size: var(--unit);
    background: #ad9ae2;
    border: .055em solid #574078;
    box-shadow: inset 0 .08em #d9caff, 0 .095em #574078, 0 .2em .25em #44304f30;
    border-radius: .4em;
    padding: .19em .26em .25em .18em;
    display: grid;
    gap: .13em;
  }
  .row { display: flex; gap: .085em; }
  .row:nth-child(2) { margin-left: .24em; }
  .row:nth-child(3) { margin-left: 0; }
  .shift { width: calc(var(--unit) * 1.33); font-size: .3em; }
  .row:last-child { justify-content: center; }
  kbd {
    font: inherit;
    font-size: .45em;
    line-height: 1;
    font-weight: 900;
    box-sizing: border-box;
    width: calc(var(--unit) * .91);
    height: calc(var(--unit) * .79);
    position: relative;
    display: grid;
    place-items: center;
    border: max(1px, .065em) solid #614880;
    border-radius: .38em;
    background: #fffdfa;
    box-shadow: 0 .112em #705797, inset 0 -.095em #e4dff5;
  }
  .space { width: 52%; height: calc(var(--unit) * .63); font-size: .31em; }
  .home { background: #d7f5fc; }
  .bump::after { content: ''; position: absolute; bottom: 9%; background: currentColor; border-radius: 10px; width: 33%; height: 6%; }
  kbd.lit {
    background: #ffdf40;
    border-color: #8b4b19;
    box-shadow: 0 .115em #ad5b00, inset 0 -.105em #ffb637, 0 0 0 .08em white;
    transform: translateY(-6%);
    z-index: 1;
  }
  @media (max-aspect-ratio: 3/2) {
    .keyboard:has(.hand) { --unit: min(6vw, 9vh); }
  }
  @media (max-width: 680px) {
    .keyboard:has(.hand) { --unit: 7vw; padding-top: 84px; }
    .hand { position: absolute; width: 68px; top: 0; right: 51%; }
    .right { left: 51%; }
  }
</style>
