<script lang="ts">
  import ProfileEditor from './ProfileEditor.svelte';
  import { players, type Seat, setSeat } from './profiles.svelte';

  // Who sits in a seat: one of the players, a guest (nothing is counted), or
  // a brand new player.
  interface Props {
    seat: Seat;
    guestFace?: string;
  }
  let { seat, guestFace = seat === 0 ? '🙂' : '😎' }: Props = $props();

  let adding = $state(false);
  let current = $derived(players.seats[seat]);
</script>

<div class="seat">
  {#each players.profiles as profile (profile.id)}
    <button class="who" class:picked={current === profile.id} onclick={() => setSeat(seat, profile.id)}>
      <span class="avatar">{profile.avatar}</span>
      <span class="name">{profile.name}</span>
    </button>
  {/each}
  <button class="who guest" class:picked={current === null} onclick={() => setSeat(seat, null)}>
    <span class="avatar">{guestFace}</span>
    <span class="name">Guest</span>
  </button>
  <button class="who add" onclick={() => (adding = true)}>
    <span class="avatar">➕</span>
    <span class="name">{players.profiles.length ? 'New player' : 'Add me!'}</span>
  </button>
</div>

{#if adding}
  <ProfileEditor onclose={() => (adding = false)} onsaved={(id) => setSeat(seat, id)} />
{/if}

<style>
  .seat {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    justify-content: center;
  }
  .who {
    display: flex;
    flex-direction: column;
    align-items: center;
    min-width: 96px;
    padding: 6px 10px;
    border-radius: 20px;
    border: 4px solid transparent;
    background: #fff;
    cursor: pointer;
    font: inherit;
    font-weight: 800;
    color: #3d2a5c;
    transition: transform 0.15s;
  }
  .who:hover {
    transform: translateY(-3px);
  }
  .who.picked {
    border-color: #ff5fa2;
    box-shadow: 0 0 0 3px #ffd1e6, 0 6px 16px rgba(0, 0, 0, 0.15);
  }
  .guest:not(.picked),
  .add {
    opacity: 0.75;
  }
  .add {
    border: 3px dashed #c9b6e6;
  }
  .avatar {
    font-size: 40px;
    line-height: 1.15;
  }
  .name {
    font-size: 17px;
    max-width: 120px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
</style>
