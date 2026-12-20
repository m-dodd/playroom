<script lang="ts">
  // The friends who joined Munchy's trip, one from each place finished.
  import { friends } from './worlds';
  let { rounds, size = 'clamp(30px, 6vh, 54px)' }: { rounds: number; size?: string } = $props();
  let list = $derived(friends(rounds));
</script>

{#if list.length}
  <div class="friends" style="font-size: {size}" aria-label="Friends: {list.map(([, name]) => name).join(', ')}">
    {#each list as [face], i}<span style="animation-delay: -{i * 0.4}s">{face}</span>{/each}
  </div>
{/if}

<style>
  .friends { display: flex; flex-wrap: wrap; justify-content: center; gap: .1em; line-height: 1; max-width: 5.5em; }
  @media (prefers-reduced-motion: no-preference) {
    span { display: inline-block; animation: bounce 1.6s ease-in-out infinite; }
    @keyframes bounce { 50% { translate: 0 -18%; } }
  }
</style>
