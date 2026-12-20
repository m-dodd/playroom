<script lang="ts">
  let { happy = false }: { happy?: boolean } = $props();
</script>

<svg viewBox="0 0 202 164" aria-hidden="true" stroke="#493055" stroke-linejoin="round" stroke-linecap="round">
  <g stroke-width="5" fill="#fff">
    <g class="wings">
      <path d="M93 80C9 92 3 30 40 36Q65 36 93 80" />
      <path d="M93 78C13 24 85 -23 94 33Q98 50 93 78" />
      <path d="M69 62L49 52M82 50L76 32" fill="none" stroke="#bde9f5" />
    </g>
    <path d="M33 97L8 119L44 121" fill="#493055" />
    <path d="M27 108C18 46 142 29 155 88C166 149 44 178 27 108Z" fill="#ffbd35" />
    <path d="M52 68Q33 104 81 148L99 143Q52 114 78 57Z" fill="#493055" />
    <path d="M116 58Q106 32 119 21M154 56Q158 33 177 30" fill="none" />
    <circle cx="120" cy="19" r="5" fill="#493055" />
    <circle cx="179" cy="30" r="5" fill="#493055" />
    <circle cx="137" cy="95" r="54" fill="#ffd852" />
    <path d="M101 67Q112 52 131 51" fill="none" stroke="#fff3a0" stroke-width="8" />
    <g fill="#ff9384" stroke="none">
      <ellipse cx="112" cy="111" rx="10" ry="6" />
      <ellipse cx="175" cy="106" rx="9" ry="6" />
    </g>
    {#if happy}
      <path d="M111 95q7 -14 14 0M157 92q7 -14 14 0" fill="none" />
    {:else}
      {#each [[120,93],[164,90]] as [x,y]}
        <ellipse cx={x} cy={y} rx="6.5" ry="9" fill="#493055" stroke="none" />
        <circle cx={x+2} cy={y-3} r="2.5" stroke="none" />
      {/each}
    {/if}
    <path d="M134 105q10 5 20 -2Q146 125 134 105" fill="#ff847e" stroke-width="3.5" />
    <path d="M89 129Q89 143 106 142M153 147Q166 155 173 137" fill="none" stroke-width="8" />
  </g>
</svg>

<style>
  svg { width: 100%; display: block; }
  @media (prefers-reduced-motion: no-preference) {
    svg { animation: hover 3.2s ease-in-out infinite alternate; }
    .wings { transform-origin: 93px 78px; animation: flap .22s ease-in-out infinite alternate; }
    @keyframes hover { to { transform: translateY(-6%) rotate(4deg); } }
    @keyframes flap { to { transform: scaleY(.79) rotate(-7deg); } }
  }
</style>
