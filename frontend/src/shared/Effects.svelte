<script lang="ts" module>
  import type { Sticker } from './stickers.svelte';

  /**
   * How a steal character gets to the piece it grabs:
   *   run    dashes in from the side, hopping
   *   drop   falls from the sky and bounces
   *   pop    bursts up out of the pocket itself
   *   swoop  dives in on a curve from high up
   */
  export type StealEntry = 'run' | 'drop' | 'pop' | 'swoop';

  export interface Point {
    x: number;
    y: number;
  }

  /** One big moment on screen. The game waits EFFECT_MS[kind] before carrying on. */
  export type Effect =
    | {
        id: number; kind: 'steal'; face: string; word: string; entry: StealEntry; rocks: number; color: string;
        target: Point; // centre of what is being grabbed (screen pixels)
        store: Point; // where the thief carries it: a store, a player's tray
      }
    | { id: number; kind: 'crown'; at: Point; color: string }
    | { id: number; kind: 'freeTurn'; chain: number; name: string; color: string }
    | { id: number; kind: 'sticker'; sticker: Sticker }
    // A big moment with its own words: "Four in a row!", "Blocked!", "All open!".
    // Stars burst from `at` (or round the banner), in `faces` if given.
    | { id: number; kind: 'cheer'; text: string; color: string; at?: Point; faces?: string[] };

  // Slow enough for a 5-year-old to watch the whole thing. Every animation below is
  // timed from these numbers (passed in as --ms), so CSS and the game never drift apart.
  export const EFFECT_MS = { steal: 4800, freeTurn: 3800, sticker: 4200, crown: 3400, cheer: 2800 } as const;

  /** One flying bit of a spray: where it ends up, how it spins, when it leaves. */
  interface Particle {
    face: string;
    dx: number;
    dy: number;
    spin: number;
    lag: number;
    size: number;
  }

  /** `count` bits flung out in a ring, `reach` pixels or so, a little ragged so it looks alive. */
  function spray(count: number, reach: number, faces: string[]): Particle[] {
    return Array.from({ length: count }, (_, i) => {
      const angle = (i / count) * Math.PI * 2 + Math.random() * 0.6;
      const distance = reach * (0.6 + Math.random() * 0.6);
      return {
        face: faces[i % faces.length],
        dx: Math.cos(angle) * distance,
        dy: Math.sin(angle) * distance,
        spin: (Math.random() - 0.5) * 720,
        lag: Math.random() * 160,
        size: 24 + Math.random() * 22,
      };
    });
  }

  /**
   * A steal, as fractions of EFFECT_MS.steal. The character arrives at the
   * pocket, chomps (the rocks vanish at `grab`), carries them off, and drops
   * them in the store at `bank`. The game moves the rocks at these moments.
   */
  export const STEAL_TIMING = { arrive: 0.28, grab: 0.4, leave: 0.55, bank: 0.78 } as const;
</script>

<script lang="ts">
  interface Props {
    effect: Effect | null;
  }
  let { effect }: Props = $props();

  type Steal = Extract<Effect, { kind: 'steal' }>;
  type Frame = { at: number; x: number; y: number; scale?: number; turn?: number; flip?: number; fade?: number };

  /** Svelte action: plays the thief's whole trip with the Web Animations API. */
  function stealTrip(node: HTMLElement, steal: Steal) {
    const frames = [...entryFrames(steal), ...chompAndCarryFrames(steal)];
    node.animate(
      frames.map((f) => ({
        offset: f.at,
        opacity: f.fade ?? 1,
        transform:
          `translate(${f.x}px, ${f.y}px) translate(-50%, -62%) ` +
          `rotate(${f.turn ?? 0}deg) scale(${f.scale ?? 1}) scaleX(${f.flip ?? 1})`,
      })),
      { duration: EFFECT_MS.steal, fill: 'forwards' },
    );
  }

  /**
   * Svelte action on the whole effect: every animation in it counts from the moment it
   * appears. Left alone, an animation waits for the browser's next frame to start, and
   * on a busy computer that can be most of a second behind the game's own timers (the
   * rocks would vanish before the thief got there).
   */
  function startTogether(node: HTMLElement) {
    queueMicrotask(() => {
      const now = performance.now(); // the same clock as document.timeline
      for (const animation of node.getAnimations({ subtree: true })) animation.startTime = now;
    });
  }

  // Emoji animals mostly face left, so flip them when they travel right.
  const facing = (fromX: number, toX: number) => (toX > fromX ? -1 : 1);

  /** From off screen to the robbed pocket, in the character's own style. */
  function entryFrames({ entry, target }: Steal): Frame[] {
    const width = window.innerWidth;
    const { x, y } = target;
    const arrive = STEAL_TIMING.arrive;
    const nearEdge = x < width / 2 ? -160 : width + 160;
    const farEdge = x < width / 2 ? width + 160 : -160;
    switch (entry) {
      case 'run': {
        // Three hops in from the nearest side of the screen.
        const flip = facing(nearEdge, x);
        const along = (share: number) => nearEdge + (x - nearEdge) * share;
        return [
          { at: 0, x: nearEdge, y, flip },
          { at: arrive * 0.2, x: along(0.25), y: y - 70, flip, turn: -8 },
          { at: arrive * 0.4, x: along(0.5), y, flip },
          { at: arrive * 0.6, x: along(0.75), y: y - 60, flip, turn: 8 },
          { at: arrive * 0.8, x: along(0.92), y, flip },
          { at: arrive, x, y, flip },
        ];
      }
      case 'drop':
        // Falls from the sky, squashes, bounces once.
        return [
          { at: 0, x, y: -220 },
          { at: arrive * 0.6, x, y, scale: 1.15 },
          { at: arrive * 0.8, x, y: y - 50 },
          { at: arrive, x, y },
        ];
      case 'pop':
        // Bursts up out of the pocket.
        return [
          { at: 0, x, y: y + 30, scale: 0, fade: 0 },
          { at: arrive * 0.3, x, y: y + 30, scale: 0.2 },
          { at: arrive * 0.75, x, y: y - 50, scale: 1.4, turn: -10 },
          { at: arrive, x, y, scale: 1 },
        ];
      case 'swoop': {
        // Dives on a curve from high on the far side.
        const flip = facing(farEdge, x);
        return [
          { at: 0, x: farEdge, y: -180, flip, turn: flip * 20 },
          { at: arrive * 0.55, x: x + (farEdge - x) * 0.3, y: y + 60, flip, turn: flip * 10 },
          { at: arrive, x, y, flip },
        ];
      }
    }
  }

  /** Chomp at the pocket, carry the rocks over to the store, dive in. */
  function chompAndCarryFrames({ target, store }: Steal): Frame[] {
    const { arrive, grab, leave, bank } = STEAL_TIMING;
    const { x, y } = target;
    const flip = facing(x, store.x);
    const chomp = (leave - arrive) / 4;
    return [
      { at: arrive + chomp, x, y, scale: 1.3, turn: -12 },
      { at: grab, x, y, scale: 0.9, turn: 10 },
      { at: arrive + 3 * chomp, x, y, scale: 1.25, turn: -6 },
      { at: leave, x, y, flip },
      { at: (leave + bank) / 2, x: (x + store.x) / 2, y: Math.min(y, store.y) - 130, flip, turn: flip * -10 },
      { at: bank, x: store.x, y: store.y, flip },
      // A little victory dance on the store: hop, wiggle, hop and spin, then dive in.
      { at: bank + 0.04, x: store.x, y: store.y - 50, flip, scale: 1.25, turn: -15 },
      { at: bank + 0.08, x: store.x, y: store.y, flip, scale: 1.05, turn: 12 },
      { at: bank + 0.13, x: store.x, y: store.y - 60, flip, scale: 1.3, turn: 360 },
      { at: bank + 0.17, x: store.x, y: store.y, flip, scale: 1.1, turn: 360 },
      { at: 1, x: store.x, y: store.y + 20, flip, scale: 0, fade: 0, turn: 360 },
    ];
  }
</script>

<!-- A ring of bits flung out from `at`, starting `start` of the way through the effect. -->
{#snippet burst(at: Point, start: number, count: number, reach: number, faces: string[])}
  <div class="spray" style="left:{at.x}px;top:{at.y}px;--start:calc(var(--ms) * {start})">
    {#each spray(count, reach, faces) as bit, i (i)}
      <span style="--dx:{bit.dx}px;--dy:{bit.dy}px;--spin:{bit.spin}deg;--lag:{bit.lag}ms;font-size:{bit.size}px"
        >{bit.face}</span
      >
    {/each}
  </div>
{/snippet}

{#if effect}
  {#key effect.id}
    <div class="stage" aria-live="polite" style="--ms:{EFFECT_MS[effect.kind]}ms" use:startTogether>
      {#if effect.kind === 'steal'}
        <!-- The thief comes to the robbed pocket, chomps, and carries the rocks to its store. -->
        <div class="burst" style="--color:{effect.color};left:{effect.target.x}px;top:{effect.target.y - 46}px">
          <span class="word">{effect.word}</span>
          <span class="amount">+{effect.rocks}</span>
        </div>
        <div class="bank" style="--color:{effect.color};left:{effect.store.x}px;top:{effect.store.y - 60}px">
          +{effect.rocks}
        </div>
        <!-- Dust where the thief lands, a burst of stars at the chomp, another at the store. -->
        {@render burst(effect.target, 0.28, 6, 70, ['💨'])}
        {@render burst(effect.target, 0.4, 12, 150, ['⭐', '✨', '💥', '🌟'])}
        {@render burst(effect.store, 0.8, 10, 120, ['✨', '⭐', '🎉'])}
        <div class="thief" use:stealTrip={effect}>{effect.face}</div>
      {:else if effect.kind === 'freeTurn'}
        <div class="rocket">🚀</div>
        {#each [0, 1, 2, 3, 4] as k (k)}
          <div class="trail" style="--lag:{0.12 + k * 0.1}s">{k % 2 ? '⭐' : '✨'}</div>
        {/each}
        <!-- Fireworks pop as the rocket climbs past. -->
        {@render burst({ x: window.innerWidth * 0.25, y: window.innerHeight * 0.22 }, 0.4, 12, 130, ['💫', '✨', '⭐'])}
        {@render burst({ x: window.innerWidth * 0.75, y: window.innerHeight * 0.18 }, 0.55, 12, 130, ['🌟', '✨', '💖'])}
        {@render burst({ x: window.innerWidth * 0.5, y: window.innerHeight * 0.12 }, 0.7, 14, 160, ['💫', '⭐', '✨', '🎉'])}
        <div class="banner jelly" style="--color:{effect.color}">
          Go again{effect.name ? `, ${effect.name}` : ''}!{effect.chain > 1 ? ` x${effect.chain} 🔥` : ''}
        </div>
      {:else if effect.kind === 'cheer'}
        {@const faces = effect.faces ?? ['⭐', '✨', '🎉', '🌟']}
        {@const centre = effect.at ?? { x: window.innerWidth / 2, y: window.innerHeight * 0.4 }}
        {@render burst(centre, 0.08, 14, 180, faces)}
        {@render burst({ x: window.innerWidth * 0.3, y: window.innerHeight * 0.3 }, 0.3, 10, 120, faces)}
        {@render burst({ x: window.innerWidth * 0.7, y: window.innerHeight * 0.3 }, 0.45, 10, 120, faces)}
        <div class="banner jelly cheer" style="--color:{effect.color}">{effect.text}</div>
      {:else if effect.kind === 'crown'}
        <!-- A crown spins down onto the new king, and sparkles ring out when it lands. -->
        <div class="crown" style="left:{effect.at.x}px;top:{effect.at.y}px">👑</div>
        {@render burst(effect.at, 0.42, 14, 140, ['✨', '⭐', '💛', '🌟'])}
        <div class="banner king jelly" style="--color:{effect.color}">King me! 👑</div>
      {:else}
        <div class="rays" aria-hidden="true"></div>
        {@render burst({ x: window.innerWidth / 2, y: window.innerHeight * 0.38 }, 0.12, 16, 260, ['⭐', '✨', '🎉', '🌟', '💖'])}
        <div class="sticker-card">
          <div class="sticker-title">New sticker!</div>
          <div class="sticker-face">{effect.sticker.face}</div>
          <div class="sticker-name">{effect.sticker.name}</div>
        </div>
      {/if}
    </div>
  {/key}
{/if}

<style>
  .stage {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 8;
    overflow: hidden;
  }

  /* Steal */
  .thief {
    position: absolute;
    left: 0;
    top: 0;
    font-size: 120px;
    line-height: 1;
    filter: drop-shadow(0 10px 10px rgba(0, 0, 0, 0.35));
    transform: translate(-500px, -500px); /* off screen until the animation starts */
  }
  .burst {
    position: absolute;
    translate: -50% -100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 10px 28px;
    background: #fff36b;
    border: 5px solid var(--color);
    border-radius: 40% 60% 45% 55% / 55% 45% 60% 40%;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
    z-index: 1;
    animation:
      pop-in 0.4s calc(var(--ms) * 0.3) cubic-bezier(0.3, 1.6, 0.6, 1) both,
      fade-out 0.4s calc(var(--ms) * 0.6) forwards;
  }
  .word {
    font-size: 46px;
    font-weight: 900;
    color: var(--color);
    -webkit-text-stroke: 2px #222;
    letter-spacing: 2px;
    white-space: nowrap;
    transform: rotate(-6deg);
    animation: wobble-word 0.5s calc(var(--ms) * 0.3 + 0.4s) ease-in-out 3;
  }
  .amount {
    font-size: 30px;
    font-weight: 900;
    color: #222;
  }
  .bank {
    position: absolute;
    translate: -50% -100%;
    font-size: 44px;
    font-weight: 900;
    color: #fff;
    background: var(--color);
    border: 4px solid #fff;
    padding: 2px 16px;
    border-radius: 999px;
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.3);
    animation:
      pop-in 0.4s calc(var(--ms) * 0.78) cubic-bezier(0.3, 1.6, 0.6, 1) both,
      fade-out 0.4s calc(var(--ms) - 0.4s) forwards;
  }

  /* Free turn */
  .rocket {
    position: absolute;
    left: 50%;
    bottom: -160px;
    font-size: 140px;
    translate: -50% 0;
    filter: drop-shadow(0 10px 12px rgba(0, 0, 0, 0.3));
    animation: launch calc(var(--ms) * 0.85) ease-in forwards;
  }
  /* Stars that follow the rocket's zigzag a beat behind it, fading as they go. */
  .trail {
    position: absolute;
    left: 50%;
    bottom: -60px;
    translate: -50% 0;
    font-size: 44px;
    animation:
      launch calc(var(--ms) * 0.85) var(--lag) ease-in forwards,
      twinkle 0.3s var(--lag) ease-in-out infinite alternate;
  }
  .banner {
    position: absolute;
    left: 50%;
    top: 34%;
    translate: -50% 0;
    padding: 14px 34px;
    border-radius: 999px;
    background: var(--color);
    color: #fff;
    font-size: 46px;
    font-weight: 900;
    white-space: nowrap;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
    animation: pop-in 0.45s cubic-bezier(0.3, 1.6, 0.6, 1) both, fade-out 0.4s calc(var(--ms) - 0.45s) forwards;
  }

  /* Crown */
  .crown {
    position: absolute;
    translate: -50% -75%;
    font-size: 90px;
    filter: drop-shadow(0 6px 6px rgba(0, 0, 0, 0.35));
    animation:
      crown-drop calc(var(--ms) * 0.42) cubic-bezier(0.3, 1.4, 0.6, 1) both,
      crown-shine 0.6s calc(var(--ms) * 0.42) ease-in-out 3;
  }
  .banner.king {
    top: 12%;
  }
  .banner.cheer {
    top: 20%;
    font-size: 52px;
  }
  @keyframes crown-drop {
    from { transform: translateY(-60vh) rotate(-720deg) scale(2); }
    70% { transform: translateY(0) rotate(10deg) scale(1.2); }
  }
  @keyframes crown-shine {
    50% { transform: scale(1.25) rotate(-8deg); filter: drop-shadow(0 0 18px #ffe14d); }
  }

  /* Sticker */
  .sticker-card {
    position: absolute;
    left: 50%;
    top: 26%;
    translate: -50% 0;
    background: #fff;
    border: 6px dashed #ffb703;
    border-radius: 32px;
    padding: 18px 40px;
    text-align: center;
    box-shadow: 0 14px 40px rgba(0, 0, 0, 0.35);
    animation: pop-in 0.45s cubic-bezier(0.3, 1.6, 0.6, 1) both, fade-out 0.4s calc(var(--ms) - 0.45s) forwards;
  }
  .sticker-title {
    font-size: 28px;
    font-weight: 900;
    color: #ff4f9a;
  }
  .sticker-face {
    font-size: 120px;
    animation:
      spin-in 1.3s ease-out,
      happy-bounce 0.7s 1.3s ease-in-out infinite;
  }
  /* Sunbeams turning slowly behind the new sticker. */
  .rays {
    position: absolute;
    left: 50%;
    top: 40%;
    width: 150vmax;
    aspect-ratio: 1;
    translate: -50% -50%;
    background: repeating-conic-gradient(rgba(255, 225, 77, 0.35) 0 10deg, transparent 10deg 20deg);
    mask-image: radial-gradient(circle, #000 10%, transparent 55%);
    animation:
      pop-in 0.5s both,
      turn calc(var(--ms) * 1.5) linear forwards,
      fade-out 0.4s calc(var(--ms) - 0.45s) forwards;
  }
  .sticker-name {
    font-size: 30px;
    font-weight: 900;
    color: #3d2a5c;
  }

  /* Up in a zigzag, tipping into each turn. */
  @keyframes launch {
    0% { transform: translate(0, 0) rotate(-45deg); }
    25% { transform: translate(-80px, -32vh) rotate(-70deg); }
    50% { transform: translate(80px, -66vh) rotate(-20deg); }
    75% { transform: translate(-50px, -98vh) rotate(-65deg); }
    100% { transform: translate(0, -135vh) rotate(-45deg); }
  }
  @keyframes twinkle {
    to { opacity: 0.4; scale: 0.7; }
  }
  @keyframes wobble-word {
    0%, 100% { transform: rotate(-6deg) scale(1); }
    50% { transform: rotate(6deg) scale(1.15); }
  }
  /* Banners squish and stretch like jelly after they pop in. */
  .jelly {
    animation:
      pop-in 0.45s cubic-bezier(0.3, 1.6, 0.6, 1) both,
      jelly 0.8s 0.45s ease-in-out 2,
      fade-out 0.4s calc(var(--ms) - 0.45s) forwards;
  }
  @keyframes jelly {
    25% { scale: 1.15 0.88; }
    50% { scale: 0.92 1.1; }
    75% { scale: 1.06 0.96; }
  }
  @keyframes happy-bounce {
    0%, 100% { translate: 0 0; rotate: 0deg; }
    25% { rotate: -8deg; }
    50% { translate: 0 -16px; }
    75% { rotate: 8deg; }
  }
  @keyframes turn {
    to { rotate: 180deg; }
  }

  /* A burst of bits flung out from one point. */
  .spray {
    position: absolute;
    width: 0;
    height: 0;
  }
  .spray span {
    position: absolute;
    left: 0;
    top: 0;
    opacity: 0;
    animation: fling 1.3s calc(var(--start) + var(--lag)) cubic-bezier(0.2, 0.8, 0.4, 1) forwards;
  }
  @keyframes fling {
    0% { transform: translate(-50%, -50%) scale(0.3); opacity: 1; }
    70% { opacity: 1; }
    100% {
      transform: translate(calc(-50% + var(--dx)), calc(-50% + var(--dy) + 30px)) scale(1.1) rotate(var(--spin));
      opacity: 0;
    }
  }
  @keyframes pop-in {
    from { transform: scale(0.2); opacity: 0; }
  }
  @keyframes fade-out {
    to { opacity: 0; transform: scale(1.2); }
  }
  @keyframes spin-in {
    from { transform: rotate(-360deg) scale(0.2); }
  }
</style>
