<script lang="ts">
  import type { Snippet } from 'svelte';
  import Flower from './Flower.svelte';

  let { children }: { children: Snippet } = $props();
</script>

<main>
  <div class="scenery" aria-hidden="true">
    <svg class="sky" viewBox="0 0 1440 800" preserveAspectRatio="xMidYMid slice">
      <g transform="translate(1240 158)">
        <circle r="75" fill="#fff3ae" />
        <circle r="64" fill="#ffdc71" />
        {#each Array(12) as _, i}
          <path d="M0 -91v-14" stroke="#fff6c1" stroke-width="11" stroke-linecap="round" transform="rotate({i*30})" />
        {/each}
      </g>
      {#each [[-48,220,1.3],[287,124,.67],[1120,246,1],[1324,325,.72],[90,398,.6]] as [x,y,s]}
        <path transform="translate({x} {y}) scale({s})" fill="white" opacity=".86" d="M0 0a30 30 0 0 1 30 -43a52 52 0 0 1 101 -7a36 36 0 0 1 48 21a23 23 0 0 1 27 29Q90 10 0 0" />
      {/each}
      <path fill="#a2de9f" d="M0 432Q200 393 479 602Q673 520 850 605Q1250 386 1440 428V800H0Z" />
      <path fill="#76c9a1" d="M0 590Q306 413 762 647Q1200 430 1440 532V800H0Z" />
      <path fill="#bee883" d="M0 534Q757 800 1440 521V800H0Z" />
      <path fill="#91d977" d="M0 645Q252 705 603 719Q1132 722 1440 585V800H0Z" />
      {#each Array(36) as _, i}
        <path transform="translate({(i*173)%1440} {687+(i*31)%111})" d="M-6 -4L0 0L4 -8" stroke="#63bc73" stroke-width="5" stroke-linecap="round" fill="none" />
      {/each}
    </svg>
    {#each [false,true] as right}
      <div class="bed" class:right>
        {#each ['#ff829c','#fff7fb','#bc97ff','#ff91b0'] as color, i}
          <div style="width:{[42,30,27,17][i]}%;transform:rotate({[8,-7,9,-12][i]}deg)"><Flower {color} /></div>
        {/each}
      </div>
    {/each}
  </div>
  {@render children()}
</main>

<style>
  main {
    min-height: 100dvh;
    box-sizing: border-box;
    position: relative;
    isolation: isolate;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: clamp(10px, 2vh, 22px);
    padding: clamp(12px, 2.6vh, 24px) 3vw 32px;
    color: #3d2a5c;
    font-weight: 800;
    text-align: center;
    background: linear-gradient(#8bdcfb, #d7f9fb 49%, #fff9ce 71%);
  }
  .scenery, .sky { position: absolute; inset: 0; width: 100%; height: 100%; overflow: hidden; z-index: -1; pointer-events: none; }
  .bed { display: flex; align-items: flex-end; width: min(26vw, 380px); position: absolute; bottom: -2%; left: -2%; }
  .right { left: auto; right: -2%; transform: scaleX(-1); }
  main :global(nav) { display: flex; width: 100%; align-items: center; gap: 10px; flex-wrap: wrap; }
  main :global(nav button:first-child) { margin-right: auto; }
  main :global(button) { transition: transform .15s; }
  main :global(button:enabled:hover) { transform: translateY(-2px); }
  main :global(.panel) {
    background: #fffaf0;
    border-radius: 34px;
    border: 5px solid white;
    box-shadow: 0 8px 0 #e5d2b5, 0 14px 24px #3d2a5c26;
    padding: clamp(16px, 3vh, 36px) clamp(16px, 3vw, 42px);
    box-sizing: border-box;
  }
  @media (max-width: 540px) {
    main :global(nav .pill) { font-size: 14px; padding: 8px 10px; }
    main :global(nav) { gap: 6px; }
  }
</style>
