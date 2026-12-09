// Number Doors' computer opponents and sticker book.

import { beatStickers, ladder } from '../../shared/opponents';
import { createStickerBook } from '../../shared/stickers.svelte';

// Weakest first; the keys match the backend's levels (games/number_doors/definition.py).
// Dice make every game close: the animals differ mostly in how often they
// miss a way to make the roll, which is the adding this game is about.
export const OPPONENTS = ladder([
  ['chick', 'Still learning to add. Misses lots of sums.'],
  ['bunny', 'Opens big doors. Often misses a sum.'],
  ['turtle', 'Opens big doors. Sometimes misses a sum.'],
  ['kitty', 'Opens as few doors as it can.'],
  ['puppy', 'Thinks about the next roll.'],
  ['fox', 'Good at sums, and plans its doors.'],
  ['owl', 'Hardly ever misses a sum.'],
  ['lion', 'Knows all the chances.'],
  ['dragon', 'Never misses, never wrong. The dice can still beat it!'],
]);

export const STICKERS = createStickerBook('Number Doors stickers', 'doors-stickers', [
  ...beatStickers(OPPONENTS),
  { key: 'all-open', face: '🏆', name: 'Every Door!', how: 'Open every door' },
  { key: 'three-doors', face: '🧮', name: 'Adding Ace', how: 'Open 3 doors at once' },
  { key: 'big-nine', face: '9️⃣', name: 'Number Nine', how: 'Open the 9' },
  { key: 'low-score', face: '🌟', name: 'Nearly There', how: 'Finish your turn with 6 or less' },
  { key: 'two-player', face: '👯', name: 'Best Buddies', how: 'Finish a 2-player game' },
]);
