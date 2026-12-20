<script lang="ts">
  // Munchy: a round, fuzzy, always-hungry friend. The mood sets the face.
  type Mood = 'idle' | 'hungry' | 'chomp' | 'happy' | 'no' | 'dance';
  let { mood = 'idle', hat = null }: { mood?: Mood; hat?: string | null } = $props();
  const ink = '#3b2257';
  let open = $derived(mood === 'hungry');
  let smile = $derived(mood === 'happy' || mood === 'dance');
</script>

<div class="munchy {mood}">
  {#if hat}<span class="hat" class:shades={hat === '🕶️'}>{hat}</span>{/if}
  <svg viewBox="0 0 220 220" role="img" aria-label="Munchy" stroke={ink} stroke-width="5" stroke-linejoin="round" stroke-linecap="round">
    <!-- feet and horns behind the body -->
    <ellipse cx="72" cy="200" rx="26" ry="13" fill="#7a55d8" />
    <ellipse cx="148" cy="200" rx="26" ry="13" fill="#7a55d8" />
    <path d="M58 52Q40 14 66 22Q72 36 80 46Z" fill="#ffd166" />
    <path d="M162 52Q180 14 154 22Q148 36 140 46Z" fill="#ffd166" />
    <!-- fuzzy body -->
    <path fill="#9b7bff" d="M110 30C40 30 18 82 20 122C22 172 58 198 110 198C162 198 198 172 200 122C202 82 180 30 110 30Z" />
    {#each Array(14) as _, i}
      <path d="M0 0l5 -9l5 9" fill="#9b7bff" stroke-width="4" transform="rotate({-70 + i * 10.5} 110 118) translate(105 22)" />
    {/each}
    <ellipse cx="110" cy="150" rx="52" ry="40" fill="#c9b6ff" stroke="none" />
    <!-- arms -->
    <g class="arm left"><path d="M28 120Q2 104 8 84Q20 80 34 100" fill="#9b7bff" /></g>
    <g class="arm right"><path d="M192 120Q218 104 212 84Q200 80 186 100" fill="#9b7bff" /></g>
    <!-- eyes -->
    {#each [78, 142] as x}
      {#if smile}
        <path d="M{x - 17} 86q17 -22 34 0" fill="none" stroke-width="7" />
      {:else}
        <ellipse cx={x} cy="82" rx="22" ry="25" fill="white" />
        <circle cx={x + (mood === 'no' ? -6 : 2)} cy={open ? 76 : 86} r="11" fill={ink} stroke="none" />
        <circle cx={x + (mood === 'no' ? -2 : 6)} cy={open ? 71 : 81} r="4" fill="white" stroke="none" />
      {/if}
    {/each}
    <ellipse cx="54" cy="116" rx="11" ry="7" fill="#ff8fb8" stroke="none" />
    <ellipse cx="166" cy="116" rx="11" ry="7" fill="#ff8fb8" stroke="none" />
    <!-- mouth -->
    {#if open}
      <path d="M62 112Q110 104 158 112Q154 172 110 174Q66 172 62 112Z" fill="#6b1d3f" />
      <path d="M78 156Q110 136 142 156Q130 172 110 172Q90 172 78 156Z" fill="#ff6f91" stroke="none" />
      <path d="M78 112l8 14l8 -14M126 112l8 14l8 -14" fill="white" stroke-width="3" />
    {:else if mood === 'chomp'}
      <ellipse cx="60" cy="126" rx="16" ry="14" fill="#b39aff" stroke-width="4" />
      <ellipse cx="160" cy="126" rx="16" ry="14" fill="#b39aff" stroke-width="4" />
      <path d="M86 126q8 -8 16 0t16 0t16 0" fill="none" stroke-width="6" />
    {:else if mood === 'no'}
      <path d="M90 134q20 -10 40 0" fill="none" stroke-width="6" />
    {:else}
      <path d="M74 120Q110 158 146 120Q110 132 74 120Z" fill="#6b1d3f" />
      <path d="M92 130q18 10 36 0" fill="#ff6f91" stroke="none" />
    {/if}
  </svg>
</div>

<style>
  .munchy { position: relative; width: 100%; container-type: inline-size; }
  svg { display: block; width: 100%; overflow: visible; }
  .hat {
    position: absolute; left: 50%; top: -15%; translate: -50%; font-size: 30cqw;
    line-height: 1; pointer-events: none; z-index: 1; filter: drop-shadow(0 3px 0 #0002);
  }
  .hat.shades { top: 20%; font-size: 36cqw; }
  @media (prefers-reduced-motion: no-preference) {
    .idle svg, .hungry svg { animation: bob 2.2s ease-in-out infinite; }
    .chomp svg { animation: chomp .25s ease-in-out 3; }
    .no svg { animation: shake .45s ease-in-out; }
    .dance svg, .dance .hat { animation: dance .5s ease-in-out infinite alternate; }
    .happy .arm, .dance .arm { animation: wave .35s ease-in-out infinite alternate; transform-origin: 110px 110px; }
    @keyframes bob { 50% { transform: translateY(-4%); } }
    @keyframes chomp { 50% { transform: scale(1.08, .92); } }
    @keyframes shake { 20%, 60% { transform: translateX(-5%) rotate(-4deg); } 40%, 80% { transform: translateX(5%) rotate(4deg); } }
    @keyframes dance { from { transform: rotate(-8deg) translateY(0); } to { transform: rotate(8deg) translateY(-6%); } }
    @keyframes wave { to { transform: rotate(-10deg); } }
  }
</style>
