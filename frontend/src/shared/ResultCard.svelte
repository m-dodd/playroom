<script lang="ts">
  import Confetti from './Confetti.svelte';
  import type { Opponent } from './opponents';
  import type { EarnedSticker } from './match.svelte';

  // The end-of-game card: who won, the final score, stickers earned this game,
  // and (after beating a computer opponent) a button to try the next one.
  interface Props {
    celebrate: boolean; // confetti and a trophy
    title: string;
    titleColor: string;
    cheer: string;
    scores: { name: string; score: number | string; color: string }[];
    stickers: EarnedSticker[];
    showWho: boolean; // 2 players: mark whose each new sticker is
    nextUp: Opponent | null;
    onnext: () => void;
    onagain: () => void;
    onmenu: () => void;
  }
  let { celebrate, title, titleColor, cheer, scores, stickers, showWho, nextUp, onnext, onagain, onmenu }: Props = $props();
</script>

{#if celebrate}<Confetti />{/if}
<div class="overlay">
  <div class="card">
    {#if celebrate}<div class="trophy">🏆</div>{/if}
    <h2 style="color:{titleColor}">{title}</h2>
    <p class="cheer">{cheer}</p>
    <p class="final">
      <span style="color:{scores[0].color}">{scores[0].name} <b>{scores[0].score}</b></span>
      -
      <span style="color:{scores[1].color}"><b>{scores[1].score}</b> {scores[1].name}</span>
    </p>
    {#if stickers.length}
      <div class="new-stickers">
        <div class="new-title">New stickers!</div>
        <div class="sticker-row">
          {#each stickers as sticker, i (i)}
            <div class="sticker">
              {#if showWho}<span class="who">{sticker.by}</span>{/if}
              <span>{sticker.face}</span>{sticker.name}
            </div>
          {/each}
        </div>
      </div>
    {/if}
    {#if nextUp}
      <button class="big next" onclick={onnext}>Try {nextUp.face} {nextUp.name} next! ▶</button>
    {/if}
    <div class="actions">
      <button class="big" onclick={onagain}>Play again</button>
      <button class="big secondary" onclick={onmenu}>Menu</button>
    </div>
  </div>
</div>

<style>
  .overlay {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.35);
    display: grid;
    place-items: center;
    z-index: 10;
  }
  .card {
    background: #fff;
    border-radius: 30px;
    padding: 26px 46px;
    text-align: center;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35);
    animation: pop 0.35s ease-out;
    max-width: 90vw;
  }
  .trophy {
    font-size: 90px;
    line-height: 1;
    animation: bounce 1s ease-in-out infinite;
  }
  h2 {
    font-size: 44px;
    margin: 6px 0 4px;
  }
  .cheer {
    font-size: 22px;
    margin: 0 0 8px;
    color: #555;
  }
  .final {
    font-size: 24px;
    margin: 0 0 16px;
    font-weight: 700;
  }
  .new-stickers {
    margin-bottom: 18px;
  }
  .new-title {
    font-size: 22px;
    font-weight: 900;
    color: #ff4f9a;
    margin-bottom: 6px;
  }
  .sticker-row {
    display: flex;
    gap: 10px;
    justify-content: center;
    flex-wrap: wrap;
  }
  .sticker {
    display: flex;
    flex-direction: column;
    align-items: center;
    border: 3px solid #ffb703;
    border-radius: 16px;
    padding: 6px 10px;
    font-weight: 800;
    font-size: 14px;
    color: #3d2a5c;
    animation: pop 0.5s ease-out;
  }
  .sticker {
    position: relative;
  }
  .sticker span {
    font-size: 40px;
  }
  .sticker .who {
    position: absolute;
    top: -12px;
    left: -10px;
    font-size: 26px;
  }
  .next {
    display: block;
    margin: 0 auto 16px;
    background: linear-gradient(180deg, #5fdc96, #2fbf71);
    box-shadow: 0 6px 0 #1f8a50;
    animation: bounce 1.6s ease-in-out infinite;
  }
  .actions {
    display: flex;
    gap: 14px;
    justify-content: center;
  }
  @keyframes pop {
    from { transform: scale(0.6); opacity: 0; }
  }
  @keyframes bounce {
    50% { transform: translateY(-12px) rotate(-6deg); }
  }
</style>
