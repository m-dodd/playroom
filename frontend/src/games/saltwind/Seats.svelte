<script lang="ts">
  import type { GameState } from './api';
  import { SEAT_COLORS, total } from './look';

  // The rivals round the table: what anyone could see of them. Cards are face
  // down (a count), charts too; points shown are the ones on the board.
  interface Props {
    state: GameState;
    names: string[];
    faces: string[];
    thinking: boolean;
  }
  let { state, names, faces, thinking }: Props = $props();

  let rivals = $derived(Array.from({ length: state.players - 1 }, (_, i) => i + 1));

  function chartCount(seat: number): number {
    return total(state.charts[seat]) + total(state.fresh[seat]);
  }

  function answer(seat: number): string {
    if (state.phase !== 'answer' && state.phase !== 'partner') return '';
    return state.answers[seat] === 1 ? '👍' : state.answers[seat] === 0 ? '👎' : '';
  }
</script>

<div class="seats">
  {#each rivals as seat (seat)}
    <div class="seat" class:active={state.to_move === seat && !state.is_over} style="--seat:{SEAT_COLORS[seat]}">
      <div class="who">
        <span class="face">{faces[seat]}</span>
        <span class="name">{names[seat]}</span>
        {#if state.to_move === seat && thinking}<span class="dots">...</span>{/if}
        <span class="answer">{answer(seat)}</span>
        <span class="points" title="Points on show (treasure charts are secret)">{state.public_points[seat]} ★</span>
      </div>
      <div class="facts">
        <span title="Cards in hand" class:many={total(state.hands[seat]) > 7}>🂠 {total(state.hands[seat])}</span>
        <span title="Charts in hand">📜 {chartCount(seat)}</span>
        <span title="Captains played">⚓ {state.captains[seat]}</span>
        <span title="Longest unbroken trail">🛤️ {state.trail_lengths[seat]}</span>
        {#if state.trail_holder === seat}<span class="award" title="Longest trail: 2 points">🏅🛤️</span>{/if}
        {#if state.fleet_holder === seat}<span class="award" title="Grand fleet: 2 points">🏅⚓</span>{/if}
      </div>
    </div>
  {/each}
</div>

<style>
  .seats {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .seat {
    background: #fff;
    border-radius: 14px;
    padding: 8px 12px;
    border-left: 8px solid var(--seat);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.12);
    opacity: 0.85;
    transition: transform 0.2s, opacity 0.2s;
  }
  .seat.active {
    opacity: 1;
    transform: scale(1.03);
    box-shadow: 0 0 0 3px var(--seat), 0 4px 14px rgba(0, 0, 0, 0.2);
  }
  .who {
    display: flex;
    align-items: center;
    gap: 6px;
    font-weight: 800;
  }
  .face {
    font-size: 24px;
  }
  .name {
    color: var(--seat);
    filter: brightness(0.8);
  }
  .dots {
    animation: blink 0.8s infinite;
  }
  .answer {
    font-size: 20px;
  }
  .points {
    margin-left: auto;
    font-size: 18px;
  }
  .facts {
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
    font-size: 14px;
    color: #444;
    margin-top: 2px;
  }
  .many {
    color: #d22;
    font-weight: 800;
  }
  .award {
    font-weight: 800;
  }
  @keyframes blink {
    50% { opacity: 0.2; }
  }
</style>
