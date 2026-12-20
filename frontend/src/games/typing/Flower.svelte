<script lang="ts">
  let { bloom = true, color = '#ff729c' }: { bloom?: boolean; color?: string } = $props();
</script>

<svg viewBox="0 0 60 82" aria-hidden="true">
  <path d="M30 79V32" fill="none" stroke="#33855c" stroke-width="5" stroke-linecap="round" />
  <path d="M30 73Q9 75 6 54Q27 53 30 73M30 66Q33 45 55 48Q50 67 30 66" fill="#55bc66" stroke="#33855c" stroke-width="2.5" />
  {#if bloom}
    <g class="petals">
      {#each [0, 60, 120, 180, 240, 300] as angle}
        <ellipse cx="30" cy="15" rx="11" ry="13" fill={color} transform="rotate({angle} 30 29)" />
      {/each}
      <circle cx="30" cy="29" r="13" fill="#ffb639" />
      <circle cx="30" cy="27.5" r="11" fill="#ffe679" />
      <circle cx="26" cy="26" r="1.6" fill="#583351" />
      <circle cx="34" cy="26" r="1.6" fill="#583351" />
      <path d="M27 31q3 4 6 0" fill="none" stroke="#583351" stroke-width="1.8" stroke-linecap="round" />
    </g>
  {:else}
    <path d="M30 47Q11 42 30 21Q49 42 30 47" fill="#b4e78b" stroke="#40945b" stroke-width="3" />
  {/if}
</svg>

<style>
  svg { width: 100%; display: block; overflow: visible; }
  @media (prefers-reduced-motion: no-preference) {
    .petals { transform-origin: 30px 40px; animation: bloom .36s cubic-bezier(.2,1.65,.4,1); }
    @keyframes bloom { from { transform: scale(.1) rotate(-32deg); } }
  }
</style>
