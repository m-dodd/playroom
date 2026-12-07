// Pockets' computer opponents and sticker book.

import { beatStickers, ladder } from '../../shared/opponents';
import { createStickerBook } from '../../shared/stickers.svelte';

// Weakest first; the keys match the backend's levels (games/pockets/definition.py).
export const OPPONENTS = ladder([
  ['chick', 'Picks any pocket.'],
  ['bunny', 'Just learning. Makes lots of mistakes.'],
  ['turtle', 'Always takes a free turn.'],
  ['kitty', 'Takes free turns and loves to steal.'],
  ['puppy', 'Steals, and guards its own rocks too.'],
  ['fox', 'Has played 30,000 games.'],
  ['owl', 'Thinks 2 moves ahead.'],
  ['lion', 'Thinks 4 moves ahead.'],
  ['dragon', 'Thinks very far ahead. Good luck!'],
]);

/** Level keys from before the ladder had nine steps, mapped to the opponent of the same strength. */
export const OLD_LEVELS: Record<string, string> = { easy: 'bunny', medium: 'fox', hard: 'lion', perfect: 'dragon' };

export const STICKERS = createStickerBook(
  'Pockets stickers',
  'pockets-stickers',
  [
    ...beatStickers(OPPONENTS),
    { key: 'first-steal', face: '💥', name: 'Sneaky Thief', how: 'Steal some rocks' },
    { key: 'big-steal', face: '🦖', name: 'Giant Chomp', how: 'Steal 8 or more rocks at once' },
    { key: 'free-turn', face: '🚀', name: 'Blast Off', how: 'Get a free turn' },
    { key: 'free-turn-chain', face: '🔥', name: 'On Fire', how: 'Get 3 free turns in a row' },
    { key: 'big-win', face: '🏆', name: 'Champion', how: 'Win by 10 or more' },
    { key: 'two-player', face: '👯', name: 'Best Buddies', how: 'Finish a 2-player game' },
    { key: 'full-store', face: '💰', name: 'Treasure Chest', how: 'Get 30 rocks in your store' },
    { key: 'comeback', face: '🦸', name: 'Super Comeback', how: 'Win after being behind by 5' },
  ],
  // "beat-easy" from the four-level days becomes "beat-bunny", and so on.
  (key) => (key.startsWith('beat-') && OLD_LEVELS[key.slice(5)] ? `beat-${OLD_LEVELS[key.slice(5)]}` : key),
);
