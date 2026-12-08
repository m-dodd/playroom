<script lang="ts">
  import type { StickerBook } from './stickers.svelte';

  interface Props {
    book: StickerBook;
    owner: string; // whose copy of the book
    who?: string; // their avatar and name, for the title
  }
  let { book, owner, who }: Props = $props();

  let count = $derived(book.count(owner));
</script>

<div class="book">
  <h2>{#if who}{who}: {/if}{book.title} <span class="count">{count} / {book.stickers.length}</span></h2>
  <div class="grid">
    {#each book.stickers as sticker (sticker.key)}
      {@const has = book.has(sticker.key, owner)}
      <div class="sticker" class:has title={sticker.how}>
        <span class="face">{has ? sticker.face : '❔'}</span>
        <span class="name">{has ? sticker.name : sticker.how}</span>
      </div>
    {/each}
  </div>
</div>

<style>
  h2 {
    font-size: 24px;
    margin: 6px 0 8px;
    color: #3d2a5c;
    text-align: center;
  }
  .count {
    font-size: 16px;
    background: #ffb703;
    color: #fff;
    border-radius: 999px;
    padding: 2px 10px;
    vertical-align: middle;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
    gap: 10px;
  }
  .sticker {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
    padding: 10px 6px;
    border-radius: 18px;
    border: 3px dashed #d9c8f0;
    background: rgba(255, 255, 255, 0.5);
    text-align: center;
    color: #8a7a9e;
    font-size: 13px;
    font-weight: 700;
  }
  .sticker.has {
    border: 3px solid #ffb703;
    background: #fff;
    color: #3d2a5c;
    font-size: 15px;
    font-weight: 900;
    transform: rotate(-2deg);
    box-shadow: 0 4px 10px rgba(0, 0, 0, 0.12);
  }
  .sticker.has:nth-child(even) {
    transform: rotate(2deg);
  }
  .face {
    font-size: 42px;
  }
  .sticker:not(.has) .face {
    opacity: 0.5;
  }
</style>
