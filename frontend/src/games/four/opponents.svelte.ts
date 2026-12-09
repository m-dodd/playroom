// Four in a Row's computer opponents and sticker book.

import { beatStickers, ladder } from '../../shared/opponents';
import { createStickerBook } from '../../shared/stickers.svelte';

// Weakest first; the keys match the backend's levels (games/four_in_a_row/definition.py).
export const OPPONENTS = ladder([
  ['chick', 'Drops its discs anywhere.'],
  ['bunny', 'Makes four if it can, but never blocks yours.'],
  ['turtle', 'Makes four, and sometimes blocks yours.'],
  ['kitty', 'Makes four, and always blocks yours.'],
  ['puppy', 'Blocks, avoids traps, and loves the middle. A little wobbly.'],
  ['fox', 'Thinks 2 moves ahead, most of the time.'],
  ['owl', 'Thinks 4 moves ahead, almost always.'],
  ['lion', 'Thinks 6 moves ahead.'],
  ['dragon', 'Thinks very far ahead. Good luck!'],
]);

export const STICKERS = createStickerBook('Four in a Row stickers', 'four-stickers', [
  ...beatStickers(OPPONENTS),
  { key: 'first-block', face: '🛡️', name: 'Blocked!', how: 'Block a four' },
  { key: 'across', face: '↔️', name: 'Side by Side', how: 'Win with four across' },
  { key: 'tower', face: '🗼', name: 'Tall Tower', how: 'Win with four going up' },
  { key: 'slanty', face: '↗️', name: 'Slanty', how: 'Win with four on a slant' },
  { key: 'quick-win', face: '⚡', name: 'Lightning', how: 'Win with 7 discs or fewer' },
  { key: 'full-board', face: '🧱', name: 'Packed!', how: 'Finish a game with the board full' },
  { key: 'two-player', face: '👯', name: 'Best Buddies', how: 'Finish a 2-player game' },
]);
