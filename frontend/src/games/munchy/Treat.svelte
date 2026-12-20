<script lang="ts">
  // A treat with a letter or number on it: a cookie, an apple, a fish, a
  // balloon, a bubble, a snowball or a star, each moving its own way (gently,
  // so it stays easy to tap). Big enough for small fingers.
  import type { Treat } from './worlds';
  interface Props {
    value: string;
    skin?: Treat;
    phase?: number; // which one in the row, so they don't all move together
    state?: 'ready' | 'wrong' | 'hint' | 'eaten' | 'used';
    small?: boolean;
    onpick: (event: MouseEvent) => void;
    flight?: string; // where to fly when eaten: "dx, dy"
  }
  let { value, skin = 'cookie', phase = 0, state = 'ready', small = false, onpick, flight = '0px, -200px' }: Props = $props();
  const chips = [[28, 30], [70, 24], [22, 68], [76, 70], [50, 84], [84, 46], [16, 46]];
  const balloons = ['#ff5d8f', '#4cc9f0', '#ffd166', '#06d6a0', '#b388ff', '#ff9f43'];
  let colour = $derived(balloons[phase % balloons.length]);
</script>

<button class="treat {skin} {state}" class:small style="--flight: {flight}; --delay: -{phase * 0.73}s" onclick={onpick}
  disabled={state === 'eaten' || state === 'used'} aria-label={value}>
  <svg viewBox="0 0 100 100" aria-hidden="true" overflow="visible">
    {#if skin === 'apple'}
      <path d="M50 22Q48 10 56 4" stroke="#6b3b1f" stroke-width="5" fill="none" stroke-linecap="round" />
      <path d="M54 14Q70 2 80 12Q68 22 54 14Z" fill="#4caf50" />
      <path d="M50 24C30 10 4 22 6 52C8 82 30 98 50 92C70 98 92 82 94 52C96 22 70 10 50 24Z" fill="#ff4d4d" stroke="#c62828" stroke-width="3" />
      <ellipse cx="28" cy="40" rx="7" ry="12" fill="#ffffff66" transform="rotate(20 28 40)" />
    {:else if skin === 'fish'}
      <path d="M78 50L102 28V72Z" fill="#ff8a3d" stroke="#d9601a" stroke-width="3" stroke-linejoin="round" />
      <ellipse cx="46" cy="50" rx="44" ry="34" fill="#ffa94d" stroke="#d9601a" stroke-width="3" />
      <path d="M40 18Q56 6 66 22" fill="#ff8a3d" stroke="#d9601a" stroke-width="3" />
      <circle cx="16" cy="42" r="5" fill="#2f1b4a" />
    {:else if skin === 'balloon'}
      <path d="M50 92Q44 104 52 116" stroke="#fff" stroke-width="3" fill="none" />
      <ellipse cx="50" cy="46" rx="42" ry="46" fill={colour} stroke="#0002" stroke-width="3" />
      <path d="M44 92L56 92L50 86Z" fill={colour} stroke="#0002" stroke-width="2" />
      <ellipse cx="32" cy="26" rx="7" ry="13" fill="#ffffff70" transform="rotate(25 32 26)" />
    {:else if skin === 'bubble'}
      <circle cx="50" cy="50" r="46" fill="#bdeaff66" stroke="#ffffffdd" stroke-width="4" />
      <circle cx="50" cy="50" r="40" fill="none" stroke="#ff9ad5" stroke-width="2" opacity=".5" />
      <path d="M24 30Q32 18 46 16" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round" />
    {:else if skin === 'snowball'}
      <circle cx="50" cy="52" r="46" fill="#cfe3f3" />
      <circle cx="50" cy="48" r="46" fill="#fff" stroke="#b9d4ea" stroke-width="3" />
      {#each [[30, 26], [72, 30], [24, 70], [76, 72]] as [x, y]}<circle cx={x} cy={y} r="4" fill="#dcecf8" />{/each}
    {:else if skin === 'star'}
      <path d="M50 2L63 34L98 36L71 58L80 93L50 74L20 93L29 58L2 36L37 34Z" fill="#ffd60a" stroke="#f4a100" stroke-width="4" stroke-linejoin="round" />
    {:else}
      <circle cx="50" cy="52" r="46" fill="#b9733c" />
      <circle cx="50" cy="48" r="46" fill="#f2b66d" stroke="#c8803f" stroke-width="3" />
      {#each chips as [x, y]}<ellipse cx={x} cy={y} rx="5" ry="4" fill="#6b3b1f" />{/each}
    {/if}
  </svg>
  <span>{value}</span>
</button>

<style>
  .treat {
    position: relative; display: grid; place-items: center; padding: 0; border: none; background: none; cursor: pointer;
    width: clamp(104px, min(19vw, 22vh), 190px); aspect-ratio: 1; touch-action: manipulation;
    filter: drop-shadow(0 6px 0 #0000001f);
  }
  .small { width: clamp(76px, min(13vw, 15vh), 130px); }
  svg { position: absolute; inset: 0; width: 100%; height: 100%; }
  span {
    position: relative; font-family: 'Andika', 'Comic Sans MS', 'Chalkboard SE', 'Century Gothic', sans-serif;
    font-weight: 700; font-size: clamp(54px, min(10vw, 12vh), 104px); line-height: 1; color: #2f1b4a;
    background: #fff8eccc; border-radius: 30%; padding: 0 .14em .06em; min-width: .8em;
  }
  .small span { font-size: clamp(40px, min(7vw, 8vh), 72px); }
  .fish span { translate: -6% 0; }
  .apple span { translate: 0 8%; }
  .balloon span { translate: 0 -6%; }
  .star span { translate: 0 6%; font-size: clamp(44px, min(8vw, 10vh), 86px); }
  .small.star span { font-size: clamp(32px, min(5.6vw, 6.4vh), 58px); }
  .treat:hover:enabled { transform: translateY(-4px) scale(1.03); }
  .used { visibility: hidden; }
  @media (prefers-reduced-motion: no-preference) {
    .treat { transition: transform .15s; animation-delay: var(--delay); }
    /* Each place's treats move their own way, slowly enough to tap. */
    .apple.ready, .apple.hint { animation: sway 2.8s ease-in-out var(--delay) infinite; transform-origin: 50% 0; }
    .fish.ready { animation: swim 4.5s ease-in-out var(--delay) infinite; }
    .balloon.ready { animation: float 3.4s ease-in-out var(--delay) infinite; }
    .bubble.ready { animation: wobble-bubble 2.6s ease-in-out var(--delay) infinite; }
    .snowball.ready { animation: hop 1.8s ease-in-out var(--delay) infinite; }
    .star.ready { animation: twinkle 2.2s ease-in-out var(--delay) infinite; }
    .wrong { animation: wobble .5s ease-in-out; }
    .hint { animation: glow 1s ease-in-out infinite; }
    .eaten { animation: eat .65s cubic-bezier(.5, -.3, .7, .4) forwards; }
    @keyframes sway { 50% { rotate: 7deg; } 0%, 100% { rotate: -7deg; } }
    @keyframes swim { 0%, 100% { translate: -9% 0; rotate: -3deg; } 50% { translate: 9% 4%; rotate: 3deg; } }
    @keyframes float { 0%, 100% { translate: 0 -6%; } 50% { translate: 0 6%; } }
    @keyframes wobble-bubble { 0%, 100% { scale: 1 1; translate: 0 0; } 33% { scale: 1.06 .95; translate: 0 -4%; } 66% { scale: .96 1.05; translate: 0 2%; } }
    @keyframes hop { 0%, 60%, 100% { translate: 0 0; } 30% { translate: 0 -10%; } }
    @keyframes twinkle { 50% { scale: 1.08; filter: drop-shadow(0 0 16px #fff6a8); } }
    @keyframes wobble { 20%, 60% { transform: rotate(-14deg); } 40%, 80% { transform: rotate(14deg); } }
    @keyframes glow { 50% { transform: scale(1.12); filter: drop-shadow(0 0 22px #fff35c) drop-shadow(0 0 8px #ffbf00); } }
    @keyframes eat { to { transform: translate(var(--flight)) scale(.25) rotate(200deg); opacity: .2; } }
  }
  @media (prefers-reduced-motion: reduce) {
    .hint { outline: 8px solid #ffd60a; border-radius: 50%; }
    .eaten { opacity: .2; }
  }
</style>
