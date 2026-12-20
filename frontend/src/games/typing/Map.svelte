<script lang="ts">
  import { untrack } from 'svelte';
  import { GIFT_INTERVAL, STOPS, gateAt, islandName, islands, levelOf, levels, speedGoal, stopName, type Trail } from './adventure';
  import Bee from './Bee.svelte';
  import Pet from './Pet.svelte';

  let { trail, play, waiting }: { trail: Trail; play: (stop: number) => void; waiting: boolean } = $props();
  const points = [[124,267],[273,156],[430,266],[563,145],[703,237],[834,126]];
  const route = 'M124 267C200 259 169 151 273 156S346 278 430 266S485 140 563 145S637 256 703 237S747 132 834 126';
  const coast = 'M38 214Q40 139 132 131Q188 122 201 86Q239 24 360 77Q409 97 479 60Q580 14 653 67Q692 93 758 46Q882 -5 921 110Q951 184 866 217Q817 236 838 280Q858 362 739 354Q646 340 582 315Q516 302 465 352Q397 400 294 342Q232 312 176 349Q23 384 38 214Z';
  let current = $derived(trail.stars.length);
  let lastPage = $derived(Math.floor(current / STOPS));
  let page = $state(untrack(() => lastPage));
  let start = $derived(page * STOPS);
  let local = $derived(trail.stars.slice(start, start + STOPS));
  let region = $derived(page % islands.length);
  let theme = $derived(islands[region]);
  let remaining = $derived(GIFT_INTERVAL - current % GIFT_INTERVAL);
  let level = $derived(levelOf(page));
  let goal = $derived(speedGoal(trail));
</script>

<section>
  <header>
    <button class="pill" disabled={!page} onclick={() => page--} aria-label="Previous island">◀</button>
    <div>
      <small>Island {page + 1} · ⭐ {[...local].reduce((sum, n) => sum + Number(n), 0)} / {STOPS*3}</small>
      <h1>{islandName(page)}</h1>
      <small class="level">{levels[level].face} Level {level + 1}: {levels[level].name}</small>
    </div>
    <button class="pill" disabled={page >= lastPage} onclick={() => page++} aria-label="Next island">▶</button>
  </header>

  <div class="sea">
    <svg viewBox="0 0 960 400" aria-hidden="true">
      {#each Array(45) as _, i}
        <path transform="translate({i*178%960} {i*97%400})" d="M0 0q10 8 20 0t20 0" fill="none" stroke="#b3f5ff" stroke-linecap="round" stroke-width="4"/>
      {/each}
      <path d={coast} stroke="#8cf2e8" stroke-width="42" fill="#8cf2e8" transform="translate(0 4)"/>
      <path d={coast} stroke="#fff3b7" stroke-width="23" fill="#ffe1a0" transform="translate(0 8)"/>
      <path d={coast} fill={theme[2]} transform="translate(0 9)"/>
      <path d={coast} fill={theme[1]}/>
      {#each [[93,177,.88],[148,166,1.25],[370,131,.85],[407,151,.65],[278,305,.9],[300,313,.63],[618,295,.72],[657,129,.86],[702,124,.68],[798,311,1.12]] as [x,y,s]}
        <g transform="translate({x} {y}) scale({s})">
          <ellipse rx="29" ry="9" fill="#34715338"/>
          {#if region === 1}
            <path d="M0 0Q-14 -22 0 -55" stroke="#9b5936" stroke-width="11" stroke-linecap="round" fill="none"/>
            {#each [-66,-18,33,84,129] as angle}
              <path d="M0 0Q4 -35 42 -16Q20 -16 0 0" transform="translate(0 -48) rotate({angle})" fill="#4fc484" stroke="#328269" stroke-width="3"/>
            {/each}
            <circle cy="-45" r="7" fill="#a05935"/>
          {:else if region === 3}
            <path d="M0 0V-52" stroke="#c67497" stroke-width="10" stroke-linecap="round"/>
            <circle cy="-52" r="28" fill="#fff5ed" stroke="#cf4380" stroke-width="4"/>
            <path d="M0 -52q-7 -4 -7 3q0 10 12 6q15 -5 5 -20q-12 -15 -25 -1q-15 17 6 34" fill="none" stroke="#ff5a88" stroke-width="6" stroke-linecap="round"/>
          {:else if region === 6}
            <path d="M0 0V-65M0 -20Q-23 -18 -20 -40M0 -34Q20 -28 19 -55" stroke="#498868" stroke-width="16" fill="none" stroke-linecap="round"/>
            <circle cy="-71" r="8" fill="#ec596d"/>
          {:else}
            <path d="M0 0V-37" stroke="#94533a" stroke-width="10" stroke-linecap="round"/>
            {#if region === 5}
              <path d="M0 -90L-24 -46H-14L-34 -16H34L14 -46H24Z" fill="#649eaa" stroke="#45597a" stroke-width="3"/>
              <path d="M0 -88L-18 -56L-5 -60L4 -52L8 -60L18 -56Z" fill="white"/>
            {:else}
              <path d="M0 -84Q-58 -12 0 -14Q58 -12 0 -84" fill={region === 7 ? (x%2 ? '#ff91ac' : '#ad92ff') : theme[2]} stroke="#386661" stroke-width="3"/>
              <path d="M-11 -45L-4 -61" stroke="#ffffff85" stroke-width="8" stroke-linecap="round"/>
              {#if region === 2}
                <g stroke="#942f60" stroke-width="2" fill="#ff6586">
                  <circle cx="7" cy="-54" r="7"/><circle cx="-9" cy="-33" r="7"/><circle cx="12" cy="-29" r="6"/>
                </g>
              {:else if region === 4}
                <path d="M0 -88L5 -77L17 -75L8 -65L10 -53L0 -59L-11 -53L-8 -65L-17 -75L-5 -77Z" fill="#fff58f"/>
              {/if}
            {/if}
          {/if}
        </g>
      {/each}
      <g transform="translate(454 178)" stroke="#774565" stroke-width="3">
        <rect x="-22" y="-41" width="44" height="41" rx="9" fill="#fff4cb"/>
        <path d="M-32 -37Q0 -100 32 -37Q0 -26 -32 -37Z" fill="#fa6984"/>
        <circle cy="-51" r="6" fill="white" stroke="none"/>
        <path d="M-9 0v-17a9 9 0 0 1 18 0V0Z" fill="#a2644a"/>
      </g>
      <g transform="translate(65 76)" stroke="#52638e" stroke-width="3" class="boat">
        <path d="M-32 0H32L22 16H-22Z" fill="#ffae46"/>
        <path d="M1 -50L-25 -7H1Z" fill="#fff"/><path d="M8 -35L25 -7H8Z" fill="#ff718a"/>
      </g>
      <path d={route} fill="none" stroke="#ba793c66" stroke-width="32" stroke-linecap="round"/>
      <path d={route} fill="none" stroke="#fff1bf" stroke-width="27" stroke-linecap="round"/>
      <path d={route} fill="none" stroke="#cd954d" stroke-width="5" stroke-dasharray="3 14" stroke-linecap="round"/>
      {#each [[196,296],[523,239],[622,100],[325,98],[779,255],[365,317],[562,279],[76,222]] as [x,y]}
        <g transform="translate({x} {y})">
          {#each [0,72,144,216,288] as a}
            <circle cy="-7" r="5" fill="white" transform="rotate({a})"/>
          {/each}
          <circle r="5" fill="#fda42c"/>
        </g>
      {/each}
    </svg>
    {#each points as [x,y], i}
      {@const stop = start + i}
      {@const gift = (stop+1) % GIFT_INTERVAL === 0}
      {@const here = current === stop}
      <div class="spot" style="left:{x/9.6}%;top:{y/4}%">
        {#if here}
          <div class="you">
            {#if trail.buddy === null}<Bee />{:else}<Pet id={trail.buddy}/>{/if}
          </div>
        {/if}
        <button class:here class:cleared={stop < current} class:large={stop >= 99} disabled={stop > current} onclick={() => play(stop)}
          aria-label="Stop {stop+1}, {stopName(stop)}{gift ? ', movie' : ''}{stop < current ? ', ' + local[i] + ' stars' : ''}"
          title={stopName(stop)}>
          {#if gateAt(stop) && stop >= current}🏰
          {:else if gift && stop < current}
            <div class="mini"><Pet id={(stop+1)/GIFT_INTERVAL - 1}/></div>
          {:else if gift}🎁
          {:else}{stop+1}{/if}
        </button>
        {#if stop < current}
          <span>{'★'.repeat(Number(local[i]))}{'☆'.repeat(3-Number(local[i]))}</span>
        {:else if here}
          <span class="now">Play!</span>
        {/if}
      </div>
    {/each}
  </div>

  <div class="controls">
    {#if page === lastPage}
      <button class="big" onclick={() => play(current)}>▶ {stopName(current)}</button>
      {@const gate = gateAt(current)}
      {#if gate}
        <div>🏰 To open the gate: {Math.round(gate.accuracy * 100)}% right and {gate.wpm} words a minute</div>
      {:else}
        <div>🎁 {remaining === 1 ? 'Movie and friend next!' : `New friend in ${remaining} stops`}</div>
      {/if}
    {:else}
      <button class="big secondary" onclick={() => page = lastPage}>Back to my island ▶</button>
      <div>Play again to earn more stars!</div>
    {/if}
  </div>
  <p>{waiting ? 'Starting a stop replaces the waiting round.' : `Finish for ★ · 90% right for ★★ · 95% right and ${goal} words a minute for ★★★`}</p>
</section>

<style>
  section { width: min(94vw, 132vh, 1130px); margin: auto; }
  header { display: flex; align-items: center; justify-content: center; gap: 3vw; }
  small { display: block; font-size: clamp(15px, 2.5vh, 24px); }
  .level { display: inline-block; margin-top: 4px; background: #fffd; border-radius: 999px; padding: 1px 12px; font-size: clamp(14px, 2.2vh, 20px); }
  h1 { margin: 0; font-size: clamp(24px, 5vh, 52px); line-height: 1.15; }
  .sea { position: relative; margin: 2vh 0 3vh; border-radius: 40px; background: linear-gradient(#58d2ee,#3fb8ea); box-shadow: 0 7px #418cb7, 0 14px 20px #34455833; border: 5px solid white; }
  svg { display: block; width: 100%; border-radius: inherit; }
  .spot { position: absolute; translate: -50% -50%; width: 7.5%; }
  .spot button {
    display: grid; place-items: center; padding: 0; width: 100%; aspect-ratio: 1; border-radius: 50%;
    font: inherit; font-size: clamp(14px, min(3vw, 4.5vh), 34px); font-weight: 900; color: #52365a;
    cursor: pointer; border: clamp(2px, .4vw, 5px) solid white; background: #b4bfce; box-shadow: 0 .16em #6f7397;
  }
  .spot button:disabled { cursor: default; color: #535576; }
  .spot .large { font-size: clamp(10px, min(2vw, 3vh), 23px); }
  @media (prefers-reduced-motion: no-preference) {
    .boat { animation: drift 3s ease-in-out infinite alternate; }
    @keyframes drift { to { transform: translate(84px,70px) rotate(7deg); } }
  }
  .spot .here { background: #ffde49; box-shadow: 0 .16em #c76916, 0 0 0 .2em #ff9d25; }
  .spot .cleared { background: #7ce8bc; box-shadow: 0 .16em #338970; }
  .mini { width: 90%; }
  .you { width: 125%; position: absolute; bottom: 107%; left: -12%; pointer-events: none; filter: drop-shadow(0 4px 0 #37204622); }
  .spot span { position: absolute; top: 105%; left: 50%; translate: -50%; color: #ffe560; font-size: clamp(10px, min(2vw,3vh), 23px); line-height: 1.25; background: #54306a; padding: 0 .4em; border-radius: 100px; }
  .spot .now { color: white; background: #ba356c; }
  .controls { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 16px; }
  .controls div, p { background: #fffd; padding: 7px 15px; border-radius: 22px; font-size: clamp(16px, 2.7vh, 24px); }
  p { display: inline-block; font-size: 15px; margin: 16px 0 0; }
  @media (max-width: 650px) {
    .sea { border-radius: 20px; }
    .spot { width: 10%; }
    .you { width: 92%; left: 4%; }
    .spot span { padding: 1px 3px; }
  }
</style>
