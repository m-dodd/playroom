<script lang="ts">
  const COLOURS = ['#ff4d6d', '#ffb703', '#3a86ff', '#06d6a0', '#8338ec', '#fb5607', '#ff8fd8'];
  // Every so often a star or a balloon floats down among the paper bits.
  const EXTRAS = ['⭐', '🎈', '🌟', '💖', '🎉'];
  const pieces = Array.from({ length: 120 }, (_, i) => ({
    left: Math.random() * 100,
    delay: Math.random() * 1.5,
    duration: 3.5 + Math.random() * 3,
    sway: 20 + Math.random() * 40,
    extra: i % 8 === 0 ? EXTRAS[(i / 8) % EXTRAS.length] : '',
    colour: COLOURS[i % COLOURS.length],
    size: 8 + Math.random() * 8,
    spin: Math.random() * 720 - 360,
  }));
</script>

<div class="confetti" aria-hidden="true">
  {#each pieces as piece, i (i)}
    <span
      class:extra={!!piece.extra}
      style="left:{piece.left}%;background:{piece.extra ? 'none' : piece.colour};width:{piece.size}px;height:{piece.size * 0.5}px;animation-delay:{piece.delay}s;animation-duration:{piece.duration}s;--spin:{piece.spin}deg;--sway:{piece.sway}px"
    >{piece.extra}</span>
  {/each}
</div>

<style>
  .confetti {
    position: fixed;
    inset: 0;
    pointer-events: none;
    overflow: hidden;
    z-index: 11;
  }
  span {
    position: absolute;
    top: -20px;
    border-radius: 2px;
    animation: fall linear infinite;
  }
  span.extra {
    width: auto !important;
    height: auto !important;
    font-size: 30px;
  }
  /* Down the screen, drifting side to side like real paper. */
  @keyframes fall {
    25% { transform: translate(var(--sway), 27vh) rotate(calc(var(--spin) * 0.25)); }
    50% { transform: translate(calc(var(--sway) * -1), 55vh) rotate(calc(var(--spin) * 0.5)); }
    75% { transform: translate(var(--sway), 82vh) rotate(calc(var(--spin) * 0.75)); }
    100% { transform: translate(0, 110vh) rotate(var(--spin)); }
  }
</style>
