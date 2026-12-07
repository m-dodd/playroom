<script lang="ts">
  const COLOURS = ['#ff4d6d', '#ffb703', '#3a86ff', '#06d6a0', '#8338ec', '#fb5607', '#ff8fd8'];
  const pieces = Array.from({ length: 120 }, (_, i) => ({
    left: Math.random() * 100,
    delay: Math.random() * 1.5,
    duration: 2.5 + Math.random() * 2,
    colour: COLOURS[i % COLOURS.length],
    size: 8 + Math.random() * 8,
    spin: Math.random() * 720 - 360,
  }));
</script>

<div class="confetti" aria-hidden="true">
  {#each pieces as piece, i (i)}
    <span
      style="left:{piece.left}%;background:{piece.colour};width:{piece.size}px;height:{piece.size * 0.5}px;animation-delay:{piece.delay}s;animation-duration:{piece.duration}s;--spin:{piece.spin}deg"
    ></span>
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
  @keyframes fall {
    to {
      transform: translateY(110vh) rotate(var(--spin));
    }
  }
</style>
