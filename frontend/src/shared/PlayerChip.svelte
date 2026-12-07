<script lang="ts">
  import { fly } from 'svelte/transition';

  // A player's name tag: face, name, score, their colour. The player whose
  // turn it is glows; the computer can say things in a speech bubble.
  interface Props {
    seat: number; // 0 bottom, 1 top (effects use data-seat to find the chip)
    face: string;
    name: string;
    score: number | string;
    color: string;
    active: boolean;
    thinking?: boolean;
    reaction?: { id: number; text: string } | null;
  }
  let { seat, face, name, score, color, active, thinking = false, reaction = null }: Props = $props();
</script>

<div class="player" class:active data-seat={seat} style="--player:{color}">
  <span class="face">{face}</span>
  <span class="name">{name}</span>
  <span class="score">{score}</span>
  {#if thinking}<span class="thinking">thinking<span class="dots">...</span></span>{/if}
  {#if reaction}
    {#key reaction.id}
      <span class="bubble" in:fly={{ y: 10, duration: 200 }}>{reaction.text}</span>
    {/key}
  {/if}
</div>

<style>
  .player {
    position: relative;
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 6px 18px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.7);
    border: 4px solid color-mix(in srgb, var(--player) 40%, transparent);
    font-size: 22px;
    font-weight: 800;
    color: #888;
    transition: all 0.25s;
  }
  /* Fade the waiting player's face without fading their speech bubble. */
  .player:not(.active) .face {
    opacity: 0.6;
  }
  .player.active {
    transform: scale(1.12);
    background: var(--player);
    border-color: #fff;
    color: #fff;
    box-shadow: 0 0 0 4px var(--player), 0 8px 22px rgba(0, 0, 0, 0.25);
  }
  .face {
    font-size: 30px;
  }
  .score {
    background: #333;
    color: #fff;
    border-radius: 999px;
    padding: 0 12px;
  }
  .player.active .score {
    background: #fff;
    color: var(--player);
  }
  .thinking {
    font-size: 16px;
  }
  .dots {
    animation: blink 1s infinite;
  }
  .bubble {
    position: absolute;
    left: calc(100% + 14px);
    top: 50%;
    translate: 0 -50%;
    white-space: nowrap;
    background: #fff;
    color: #333;
    padding: 8px 16px;
    border-radius: 20px;
    font-size: 22px;
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.25);
    z-index: 4;
  }
  .bubble::before {
    content: '';
    position: absolute;
    left: -10px;
    top: 50%;
    translate: 0 -50%;
    border: 8px solid transparent;
    border-right: 12px solid #fff;
    border-left: none;
  }
  @keyframes blink {
    50% { opacity: 0.2; }
  }
</style>
