// Checkers' computer opponents and sticker book.

import { beatStickers, ladder } from '../../shared/opponents';
import { createStickerBook } from '../../shared/stickers.svelte';

// Weakest first; the keys match the backend's levels (games/checkers/definition.py).
export const OPPONENTS = ladder([
  ['chick', 'Picks any move.'],
  ['bunny', 'Just learning. Makes lots of mistakes.'],
  ['turtle', 'Getting the hang of it. Still a bit wobbly.'],
  ['kitty', 'Keeps its pieces safe, most of the time.'],
  ['puppy', 'Always keeps its pieces safe, and loves a king.'],
  ['fox', 'Thinks 2 moves ahead.'],
  ['owl', 'Thinks 4 moves ahead.'],
  ['lion', 'Thinks 6 moves ahead.'],
  ['dragon', 'Thinks very far ahead. Good luck!'],
]);

export const STICKERS = createStickerBook('Checkers stickers', 'checkers-stickers', [
  ...beatStickers(OPPONENTS),
  { key: 'first-capture', face: '💥', name: 'Gotcha!', how: 'Jump a piece' },
  { key: 'double-jump', face: '✌️', name: 'Double Jump', how: 'Jump 2 pieces in one move' },
  { key: 'triple-jump', face: '🎩', name: 'Hat Trick', how: 'Jump 3 pieces in one move' },
  { key: 'first-king', face: '👑', name: 'King Me!', how: 'Get a king' },
  { key: 'three-kings', face: '🏰', name: 'Royal Family', how: 'Have 3 kings at once' },
  { key: 'flawless', face: '🛡️', name: 'Untouchable', how: 'Win without losing a piece' },
  { key: 'comeback', face: '🦸', name: 'Super Comeback', how: 'Win after being 3 pieces behind' },
  { key: 'two-player', face: '👯', name: 'Best Buddies', how: 'Finish a 2-player game' },
]);
