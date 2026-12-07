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
    | { id: number; kind: 'sticker'; sticker: Sticker };

  // Slow enough for a 5-year-old to watch the whole thing. Every animation below is
  // timed from these numbers (passed in as --ms), so CSS and the game never drift apart.
  export const EFFECT_MS = { steal: 3600, freeTurn: 2600, sticker: 3000, crown: 2400 } as const;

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
      { at: bank + 0.06, x: store.x, y: store.y - 30, flip, scale: 1.2 },
      { at: 1, x: store.x, y: store.y + 20, flip, scale: 0, fade: 0 },
    ];
  }
</script>

{#if effect}
  {#key effect.id}
    <div class="stage" aria-live="polite" style="--ms:{EFFECT_MS[effect.kind]}ms">
      {#if effect.kind === 'steal'}
        <!-- The thief comes to the robbed pocket, chomps, and carries the rocks to its store. -->
        <div class="burst" style="--color:{effect.color};left:{effect.target.x}px;top:{effect.target.y - 46}px">
          <span class="word">{effect.word}</span>
          <span class="amount">+{effect.rocks}</span>
        </div>
        <div class="bank" style="--color:{effect.color};left:{effect.store.x}px;top:{effect.store.y - 60}px">
          +{effect.rocks}
        </div>
        <div class="thief" use:stealTrip={effect}>{effect.face}</div>
      {:else if effect.kind === 'freeTurn'}
        <div class="rocket">🚀</div>
        <div class="trail">✨ ⭐ ✨</div>
        <div class="banner" style="--color:{effect.color}">
          Go again{effect.name ? `, ${effect.name}` : ''}!{effect.chain > 1 ? ` x${effect.chain} 🔥` : ''}
        </div>
      {:else if effect.kind === 'crown'}
        <!-- A crown drops onto the new king. -->
        <div class="crown" style="left:{effect.at.x}px;top:{effect.at.y}px">👑</div>
        <div class="banner king" style="--color:{effect.color}">King me! 👑</div>
      {:else}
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
    font-size: 130px;
    translate: -50% 0;
    animation: launch calc(var(--ms) * 0.9) ease-in forwards;
  }
  .trail {
    position: absolute;
    left: 50%;
    bottom: 0;
    translate: -50% 0;
    font-size: 40px;
    animation: launch calc(var(--ms) * 0.9) 0.15s ease-in forwards;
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
    font-size: 80px;
    filter: drop-shadow(0 6px 6px rgba(0, 0, 0, 0.35));
    animation: crown-drop calc(var(--ms) * 0.45) cubic-bezier(0.3, 1.4, 0.6, 1) both;
  }
  .banner.king {
    top: 12%;
  }
  @keyframes crown-drop {
    from { transform: translateY(-60vh) rotate(-30deg) scale(1.6); }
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
    font-size: 110px;
    animation: spin-in 1.1s ease-out;
  }
  .sticker-name {
    font-size: 30px;
    font-weight: 900;
    color: #3d2a5c;
  }

  @keyframes launch {
    0% { transform: translateY(0) rotate(-45deg); }
    100% { transform: translateY(-130vh) rotate(-45deg); }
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
