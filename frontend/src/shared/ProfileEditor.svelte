<script lang="ts">
  import { untrack } from 'svelte';
  import { addProfile, AVATARS, players, type Profile, removeProfile, updateProfile } from './profiles.svelte';

  // Make a new player, or change one: a name and an avatar. Removing a player
  // needs a second tap, because their stickers and stats go with them.
  interface Props {
    profile?: Profile | null; // the player to change; none makes a new one
    onclose: () => void;
    onsaved?: (id: string) => void;
  }
  let { profile = null, onclose, onsaved }: Props = $props();

  // A new player gets the first avatar nobody has yet.
  const unused = AVATARS.find((avatar) => !players.profiles.some((p) => p.avatar === avatar)) ?? AVATARS[0];
  // The form starts from the player as they are now, then edits its own copy.
  let name = $state(untrack(() => profile?.name ?? ''));
  let avatar = $state(untrack(() => profile?.avatar ?? unused));
  let confirmRemove = $state(false);

  let trimmed = $derived(name.trim());

  function saveProfile() {
    if (!trimmed) return;
    let id = profile?.id;
    if (id) updateProfile(id, trimmed, avatar);
    else id = addProfile(trimmed, avatar).id;
    onsaved?.(id);
    onclose();
  }

  function remove() {
    if (!profile) return;
    if (!confirmRemove) {
      confirmRemove = true;
      return;
    }
    removeProfile(profile.id);
    onclose();
  }
</script>

<div class="overlay" role="presentation" onclick={(event) => event.target === event.currentTarget && onclose()}>
  <form class="card" onsubmit={(event) => { event.preventDefault(); saveProfile(); }}>
    <h2>{profile ? 'Change player' : 'New player'}</h2>
    <div class="preview">{avatar}</div>
    <!-- svelte-ignore a11y_autofocus -->
    <input bind:value={name} placeholder="Your name" maxlength="14" autofocus />
    <div class="avatars">
      {#each AVATARS as choice (choice)}
        <button type="button" class:picked={choice === avatar} onclick={() => (avatar = choice)}>{choice}</button>
      {/each}
    </div>
    <div class="actions">
      <button class="big" type="submit" disabled={!trimmed}>{profile ? 'Save' : 'Add me! ✨'}</button>
      <button class="big secondary" type="button" onclick={onclose}>Cancel</button>
    </div>
    {#if profile}
      <button class="remove" type="button" onclick={remove}>
        {confirmRemove ? `Tap again to remove ${profile.name} and all their stickers and stats` : 'Remove this player'}
      </button>
    {/if}
  </form>
</div>

<style>
  .overlay {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.35);
    display: grid;
    place-items: center;
    z-index: 20;
  }
  .card {
    background: #fff;
    border-radius: 30px;
    padding: 20px 26px 24px;
    width: min(92vw, 560px);
    box-sizing: border-box;
    text-align: center;
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.3);
  }
  h2 {
    margin: 0 0 6px;
    font-size: 30px;
    color: #3d2a5c;
  }
  .preview {
    font-size: 80px;
    line-height: 1.1;
  }
  input {
    font: inherit;
    font-size: 26px;
    font-weight: 800;
    padding: 8px 16px;
    border-radius: 16px;
    border: 3px solid #d9c8f0;
    width: 260px;
    text-align: center;
    margin: 6px 0 14px;
  }
  .avatars {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(54px, 1fr));
    gap: 6px;
    margin-bottom: 18px;
  }
  .avatars button {
    font-size: 32px;
    padding: 4px 0;
    border-radius: 14px;
    border: 3px solid transparent;
    background: #f4effa;
    cursor: pointer;
  }
  .avatars button.picked {
    border-color: #ff5fa2;
    background: #ffe3ef;
    transform: scale(1.1);
  }
  .actions {
    display: flex;
    gap: 14px;
    justify-content: center;
  }
  .remove {
    margin-top: 16px;
    background: none;
    border: none;
    font: inherit;
    font-size: 16px;
    color: #c0392b;
    text-decoration: underline;
    cursor: pointer;
  }
</style>
