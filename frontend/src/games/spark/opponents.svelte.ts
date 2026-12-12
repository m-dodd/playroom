// Spark Valley's computer players and sticker book.

import { beatStickers, ladder } from '../../shared/opponents';
import { createStickerBook } from '../../shared/stickers.svelte';

// Weakest first; keys match the backend's levels (games/spark_valley/definition.py).
// You play the whole table at one level: three of the same animal.
export const OPPONENTS = ladder([
  ['chick', 'Bids wildly, forgets to buy fuel, wires towns anywhere.'],
  ['bunny', 'Often forgets things, and pays too much for stations.'],
  ['turtle', 'Slow and sloppy, but knows a good station sometimes.'],
  ['kitty', 'Mostly sensible. Still forgets fuel now and then.'],
  ['puppy', 'Buys what it needs. A little careless.'],
  ['fox', 'Knows what a station is worth. Wires the cheapest towns.'],
  ['owl', 'Plans its wires so the next towns are cheap too.'],
  ['lion', 'Knows what a lit town is worth. Outbids the leader.'],
  ['dragon', 'Lion, trained by playing itself. Counts every fuel bill.'],
  ['clippy', 'A robot brain that taught itself by playing thousands of games. It has no rules, only practice.'],
]);

export const STICKERS = createStickerBook('Spark Valley stickers', 'spark-stickers', [
  ...beatStickers(OPPONENTS),
  { key: 'first-light', face: '💡', name: 'Lights On', how: 'Light 5 towns in one pay day' },
  { key: 'wind-power', face: '🌬️', name: 'Wind Rider', how: 'Own a wind power station' },
  { key: 'bargain', face: '🏷️', name: 'Bargain Hunter', how: 'Win a station without anyone bidding against you' },
  { key: 'big-grid', face: '🔌', name: 'Grid Master', how: 'Wire 10 towns' },
  { key: 'cash-king', face: '💰', name: 'Cash King', how: 'Win with 200 or more in the bank' },
]);
