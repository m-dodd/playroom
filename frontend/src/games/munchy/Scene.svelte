<script lang="ts">
  import type { Snippet } from 'svelte';
  import { fade } from 'svelte/transition';
  // The place Munchy is visiting: a kitchen, an orchard, a pond, a fair, a
  // beach, a snowy mountain or outer space. Changing place fades between them.
  let { world = 'kitchen', children }: { world?: string; children: Snippet } = $props();
  const flakes = Array.from({ length: 40 }, (_, i) => [(i * 137) % 1440, (i * 89) % 700, 4 + (i % 4) * 2, (i % 7) * 1.3]);
  const stars = Array.from({ length: 70 }, (_, i) => [(i * 211) % 1440, (i * 97) % 680, 1.5 + (i % 3), (i % 5) * .7]);
</script>

<main class={world}>
  {#key world}
    <div class="scenery" aria-hidden="true" transition:fade={{ duration: 700 }}>
      <svg viewBox="0 0 1440 900" preserveAspectRatio="xMidYMax slice">
        {#if world === 'kitchen'}
          <defs>
            <pattern id="dots" width="90" height="90" patternUnits="userSpaceOnUse">
              <circle cx="22" cy="22" r="9" fill="#ffffff70" /><circle cx="67" cy="67" r="9" fill="#ffffff70" />
            </pattern>
          </defs>
          <rect width="1440" height="900" fill="url(#dots)" />
          <g transform="translate(1130 250) scale(.8)">
            <rect width="230" height="190" rx="18" fill="#9fe3ff" stroke="#fff" stroke-width="14" />
            <circle cx="160" cy="60" r="30" fill="#ffe36b" />
            <path d="M14 150q60 -50 110 -10t100 -20v56h-210z" fill="#8edc8b" />
            <path d="M115 0v190M0 95h230" stroke="#fff" stroke-width="10" />
          </g>
          <path d="M0 708H1440V900H0Z" fill="#f4a261" />
          <path d="M0 708H1440V736H0Z" fill="#e07a3f" />
          {#each Array(9) as _, i}<path d="M{i * 170 + 40} 760h90" stroke="#e8914f" stroke-width="10" stroke-linecap="round" />{/each}
        {:else if world === 'orchard'}
          <circle cx="1270" cy="130" r="70" fill="#ffe36b" />
          <g fill="#fff" opacity=".9"><ellipse cx="260" cy="140" rx="90" ry="34" /><ellipse cx="320" cy="120" rx="60" ry="34" /><ellipse cx="900" cy="90" rx="70" ry="26" /></g>
          <path d="M0 640Q360 540 720 620T1440 600V900H0Z" fill="#9ee37d" />
          {#each [[110, 560, 1], [1330, 560, 1.1], [1180, 600, .7], [260, 610, .7]] as [x, y, s]}
            <g transform="translate({x} {y}) scale({s})">
              <rect x="-18" y="-40" width="36" height="140" rx="10" fill="#9b5f32" />
              <circle cx="0" cy="-110" r="110" fill="#55b94a" /><circle cx="-70" cy="-60" r="70" fill="#4aa83f" /><circle cx="70" cy="-60" r="70" fill="#4aa83f" />
              {#each [[-50, -130], [40, -150], [70, -70], [-80, -50], [0, -60]] as [ax, ay]}<circle cx={ax} cy={ay} r="16" fill="#ff4d4d" />{/each}
            </g>
          {/each}
          <path d="M0 730Q720 690 1440 730V900H0Z" fill="#7ccf5c" />
        {:else if world === 'pond'}
          <circle cx="180" cy="120" r="60" fill="#fff3a0" />
          <path d="M0 520Q720 460 1440 520V900H0Z" fill="#8fdc6e" />
          <ellipse cx="720" cy="760" rx="900" ry="200" fill="#5bc0eb" />
          <ellipse cx="720" cy="770" rx="820" ry="160" fill="#4aa8d8" />
          {#each [[180, 720], [460, 820], [1050, 700], [1290, 810], [820, 860]] as [x, y]}
            <g transform="translate({x} {y})"><ellipse rx="56" ry="22" fill="#4caf50" /><path d="M0 0L56 -6L40 14Z" fill="#4aa8d8" /></g>
          {/each}
          {#each [60, 90, 120, 1340, 1370, 1400] as x, i}
            <path d="M{x} 640q{i % 2 ? 10 : -10} -110 0 -190" stroke="#3f8f3a" stroke-width="10" fill="none" />
            <rect x={x - 9} y="440" width="18" height="60" rx="9" fill="#8a5a2b" />
          {/each}
        {:else if world === 'fair'}
          <path d="M0 40Q360 120 720 40T1440 40" stroke="#fff" stroke-width="4" fill="none" />
          {#each Array(16) as _, i}
            <path d="M{i * 92 + 20} {60 + Math.sin(i / 2.5) * 30}l24 50l24 -50z" fill={['#ff5d8f', '#ffd166', '#06d6a0', '#4cc9f0'][i % 4]} />
          {/each}
          <g transform="translate(1180 420)">
            <circle r="200" fill="none" stroke="#fff" stroke-width="12" />
            {#each Array(8) as _, i}
              <path d="M0 0L{Math.cos(i * Math.PI / 4) * 200} {Math.sin(i * Math.PI / 4) * 200}" stroke="#fff" stroke-width="6" />
              <circle cx={Math.cos(i * Math.PI / 4) * 200} cy={Math.sin(i * Math.PI / 4) * 200} r="28" fill={['#ff5d8f', '#ffd166', '#06d6a0', '#4cc9f0'][i % 4]} />
            {/each}
            <path d="M0 0L-90 300M0 0L90 300" stroke="#fff" stroke-width="14" />
          </g>
          <g transform="translate(220 470)">
            <path d="M-170 230V60L0 -90L170 60V230Z" fill="#fff" />
            {#each Array(5) as _, i}<path d="M{-170 + i * 68} 60L0 -90L{-136 + i * 68} 60Z" fill="#ff5d8f" />{/each}
            <path d="M-40 230V120h80v110z" fill="#7b2cbf" />
          </g>
          <path d="M0 720H1440V900H0Z" fill="#7bd389" />
        {:else if world === 'beach'}
          <circle cx="1240" cy="150" r="80" fill="#ffe066" />
          <path d="M0 470H1440V650H0Z" fill="#3fb6e8" />
          <path d="M0 470Q60 450 120 470T240 470T360 470T480 470T600 470T720 470T840 470T960 470T1080 470T1200 470T1320 470T1440 470" stroke="#fff" stroke-width="8" fill="none" />
          <path d="M0 620Q720 560 1440 620V900H0Z" fill="#ffe0a3" />
          <g transform="translate(150 640)">
            <path d="M0 0Q-20 -160 20 -300" stroke="#9b5f32" stroke-width="26" fill="none" stroke-linecap="round" />
            {#each [-140, -60, 20, 100, 180] as a}<path d="M20 -300q{Math.cos(a * Math.PI / 180) * 90} {Math.sin(a * Math.PI / 180) * 60 - 20} {Math.cos(a * Math.PI / 180) * 170} {Math.sin(a * Math.PI / 180) * 110 + 40}" stroke="#2fa84f" stroke-width="30" fill="none" stroke-linecap="round" />{/each}
          </g>
          <g transform="translate(1290 760)"><path d="M-70 0a70 70 0 0 1 140 0z" fill="#ff6b6b" /><path d="M0 -70V0" stroke="#fff" stroke-width="10" /><path d="M-70 0a70 70 0 0 1 35 -60L0 0z" fill="#fff" /></g>
        {:else if world === 'snow'}
          <path d="M-100 620L260 220L560 620Z" fill="#e3f2fd" /><path d="M260 220L330 300L290 290L250 320L210 290Z" fill="#fff" />
          <path d="M700 640L1080 160L1520 640Z" fill="#d6ebfb" /><path d="M1080 160L1160 260L1110 250L1070 280L1020 250Z" fill="#fff" />
          <path d="M0 620Q720 560 1440 640V900H0Z" fill="#fff" />
          <g transform="translate(1230 700)">
            <circle r="80" fill="#fff" stroke="#cfe3f3" stroke-width="6" /><circle cy="-110" r="54" fill="#fff" stroke="#cfe3f3" stroke-width="6" />
            <circle cx="-18" cy="-120" r="7" fill="#333" /><circle cx="18" cy="-120" r="7" fill="#333" /><path d="M0 -105l40 10l-40 6z" fill="#ff8a3d" />
            <path d="M-60 -60h120" stroke="#e63946" stroke-width="18" stroke-linecap="round" />
          </g>
          {#each flakes as [x, y, r, delay]}<circle class="flake" cx={x} cy={y} r={r} fill="#fff" style="animation-delay: -{delay}s" />{/each}
        {:else if world === 'space'}
          {#each stars as [x, y, r, delay]}<circle class="twinkle" cx={x} cy={y} r={r} fill="#fff" style="animation-delay: -{delay}s" />{/each}
          <g transform="translate(1200 200)">
            <circle r="90" fill="#ff9f68" /><ellipse rx="160" ry="30" fill="none" stroke="#ffd29d" stroke-width="12" transform="rotate(-15)" />
          </g>
          <circle cx="220" cy="160" r="46" fill="#cdb4ff" /><circle cx="206" cy="150" r="10" fill="#b197fc" /><circle cx="236" cy="176" r="7" fill="#b197fc" />
          <path d="M0 740Q720 660 1440 740V900H0Z" fill="#a5a6b8" />
          {#each [[200, 800, 40], [640, 760, 26], [1100, 820, 50], [1340, 770, 22]] as [x, y, r]}<ellipse cx={x} cy={y} rx={r} ry={r / 3} fill="#8c8da3" />{/each}
        {/if}
      </svg>
    </div>
  {/key}
  {@render children()}
</main>

<style>
  main {
    min-height: 100dvh; box-sizing: border-box; position: relative; isolation: isolate;
    display: flex; flex-direction: column; align-items: center; gap: clamp(8px, 2vh, 20px);
    padding: clamp(10px, 2.2vh, 22px) 3vw 20px; color: #3b2257; font-weight: 800; text-align: center;
    transition: background 0.7s;
  }
  .kitchen { background: linear-gradient(#ffd3e4, #ffe7c7); }
  .orchard { background: linear-gradient(#9fdcff, #e6f8ff); }
  .pond { background: linear-gradient(#b8ecff, #eafff0); }
  .fair { background: linear-gradient(#c9b6ff, #ffd6e8); }
  .beach { background: linear-gradient(#7fd4ff, #d9f4ff); }
  .snow { background: linear-gradient(#a9cfee, #eef7ff); }
  .space { background: linear-gradient(#141238, #3a2a6e); }
  .scenery, svg { position: absolute; inset: 0; width: 100%; height: 100%; z-index: -1; pointer-events: none; overflow: hidden; }
  main :global(button) { touch-action: manipulation; }
  @media (prefers-reduced-motion: no-preference) {
    .flake { animation: snow 7s linear infinite; }
    .twinkle { animation: twinkle 2.4s ease-in-out infinite; }
    @keyframes snow { from { transform: translateY(-120px); } to { transform: translate(40px, 260px); opacity: 0; } }
    @keyframes twinkle { 50% { opacity: .2; } }
  }
</style>
