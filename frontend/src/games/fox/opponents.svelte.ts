// Fox and Geese's computer opponents and sticker book.

import { beatStickers, ladder } from '../../shared/opponents';
import { createStickerBook } from '../../shared/stickers.svelte';

// Weakest first; the keys match the backend's levels (games/fox_and_geese/definition.py).
// Each animal plays whichever side you don't. Its geese are a step stronger than its
// fox: the geese are the harder side.
export const OPPONENTS = ladder([
  ['chick', 'Moves anything, anywhere.'],
  ['bunny', 'Its fox wanders about. Its geese look a little ahead, but often forget.'],
  ['turtle', 'Its fox keeps room to run. Its geese look 2 moves ahead.'],
  ['kitty', 'Its fox looks 2 moves ahead, but forgets sometimes. Its geese look 3.'],
  ['puppy', 'Looks 3 moves ahead, with the fox or the geese.'],
  ['fox', 'Its fox looks 3 moves ahead, and its geese 4.'],
  ['owl', 'Its fox looks 4 moves ahead, and its geese 6.'],
  ['lion', 'Thinks as far ahead as it can in one second.'],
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
