// Number Pairs' computer opponents and sticker book.

import { beatStickers, ladder } from '../../shared/opponents';
import { createStickerBook } from '../../shared/stickers.svelte';

// Weakest first; the keys match the backend's levels (games/number_pairs/definition.py).
// The animals differ in how many of the last cards they remember.
export const OPPONENTS = ladder([
  ['chick', "Turns over any cards. Can't remember a thing!"],
  ['bunny', 'Remembers the last 2 cards.'],
  ['turtle', 'Remembers the last 3 cards.'],
  ['kitty', 'Remembers the last 4 cards.'],
  ['puppy', 'Remembers the last 5 cards.'],
  ['fox', 'Remembers the last 7 cards.'],
  ['owl', 'Remembers the last 10 cards.'],
  ['lion', 'Remembers the last 15 cards.'],
  ['dragon', 'Remembers every card, ever. Be quick!'],
]);

export const STICKERS = createStickerBook('Number Pairs stickers', 'pairs-stickers', [
  ...beatStickers(OPPONENTS),
  { key: 'first-pair', face: '🃏', name: 'Got One!', how: 'Find a pair' },
  { key: 'memory', face: '🐘', name: 'Elephant Memory', how: 'Find a pair using a card you saw before' },
  { key: 'lucky', face: '🍀', name: 'Lucky Guess', how: 'Find a pair from two brand-new cards' },
  { key: 'streak', face: '🔥', name: 'On a Roll', how: 'Find 3 pairs in one turn' },
  { key: 'times-star', face: '✖️', name: 'Times Tables Star', how: 'Win a game with the times tables' },
  { key: 'two-player', face: '👯', name: 'Best Buddies', how: 'Finish a 2-player game' },
]);
