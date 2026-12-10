// Fox and Geese's computer opponents and sticker book.

import { beatStickers, ladder } from '../../shared/opponents';
import { createStickerBook } from '../../shared/stickers.svelte';

// Weakest first; the keys match the backend's levels (games/fox_and_geese/definition.py).
// Each animal plays whichever side you don't.
export const OPPONENTS = ladder([
  ['chick', 'Moves anything, anywhere.'],
  ['bunny', 'As the fox, jumps whenever it can. As the geese, just walks down.'],
  ['turtle', 'Knows the tricks, but often forgets them.'],
  ['kitty', 'Knows the tricks, and sometimes forgets them.'],
  ['puppy', 'Never leaves a goose to be jumped. Its fox always keeps room to run.'],
  ['fox', 'Thinks 2 moves ahead.'],
  ['owl', 'Thinks 4 moves ahead.'],
  ['lion', 'Thinks 6 moves ahead.'],
  ['dragon', 'Thinks very far ahead. Good luck!'],
]);

export const STICKERS = createStickerBook('Fox and Geese stickers', 'fox-stickers', [
  ...beatStickers(OPPONENTS),
  { key: 'first-catch', face: '🦊', name: 'Gotcha!', how: 'Catch a goose with the fox' },
  { key: 'double-jump', face: '💥', name: 'Double Jump', how: 'Catch two geese in one move' },
  { key: 'trapped', face: '🪤', name: 'Trapped!', how: 'Win with the geese by trapping the fox' },
  { key: 'safe-flock', face: '🛡️', name: 'Safe Flock', how: 'Win with the geese without losing one' },
  { key: 'sunset', face: '🌅', name: 'Sunset Escape', how: 'Win with the fox when the sun goes down' },
  { key: 'feast', face: '🍽️', name: 'Fox Feast', how: 'Win with the fox by catching enough geese' },
  { key: 'two-player', face: '👯', name: 'Best Buddies', how: 'Finish a 2-player game' },
]);
