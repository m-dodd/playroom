<script lang="ts">
  import type { GameState } from './api';
  import { SEAT_COLORS, totalUnits } from './look';
  import StationCard from './StationCard.svelte';

  // The rivals round the table: what anyone could see of them. Everything about
  // a company is in the open in this game, so there is nothing hidden to hide.
  interface Props {
    state: GameState;
    names: string[];
    faces: string[];
    thinking: boolean;
  }
  let { state, names, faces, thinking }: Props = $props();

  let rivals = $derived(Array.from({ length: state.players - 1 }, (_, i) => i + 1));
  const place = (seat: number) => state.order.indexOf(seat) + 1;
</script>

<div class="seats">
  {#each rivals as seat (seat)}
    {@const summary = state.seats[seat]}
    <div class="seat" class:active={state.to_move === seat && !state.is_over} style="--seat:{SEAT_COLORS[seat]}">
      <div class="who">
        <span class="face">{faces[seat]}</span>
        <span class="name">{names[seat]}</span>
        {#if state.to_move === seat && thinking}<span class="dots">...</span>{/if}
        {#if state.phase === 'auction' && state.done[seat]}<span title="Done with the auction this round">✅</span>{/if}
        <span class="place" title="Place in this round's order">#{place(seat)}</span>
      </div>
      <div class="facts">
        <span title="Money">💰 {state.money[seat]}</span>
        <span title="Towns wired">🏘️ {summary.towns}</span>
        <span title="Towns its stations could light, at most">💡 {summary.capacity}</span>
        <span title="Fuel in storage">⛽ {totalUnits(state.fuel[seat])}</span>
      </div>
      <div class="stations">
        {#each state.stations[seat] as number (number)}
          <StationCard {number} small />
        {/each}
      </div>
    </div>
  {/each}
</div>

<style>
  .seats {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .seat {
    background: #fff;
    border-radius: 14px;
    padding: 6px 10px;
    border-left: 8px solid var(--seat);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.12);
    transition: box-shadow 0.3s;
  }
  .seat.active {
    box-shadow: 0 0 0 3px var(--seat), 0 4px 14px rgba(0, 0, 0, 0.2);
  }
  .who {
    display: flex;
    gap: 6px;
    align-items: center;
    font-weight: 800;
  }
  .face {
    font-size: 24px;
  }
  .place {
    margin-left: auto;
    font-size: 13px;
    opacity: 0.7;
  }
  .facts {
    display: flex;
    gap: 10px;
    font-weight: 700;
    font-size: 14px;
    padding: 2px 0 4px;
  }
  .stations {
    display: flex;
    gap: 4px;
    flex-wrap: wrap;
    min-height: 8px;
  }
  .dots {
    animation: blink 1s infinite;
  }
  @keyframes blink {
    50% {
      opacity: 0.2;
    }
  }
</style>
