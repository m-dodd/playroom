// Saltwind's computer players and sticker book.

import { beatStickers, ladder } from '../../shared/opponents';
import { createStickerBook } from '../../shared/stickers.svelte';

// Weakest first; keys match the backend's levels (games/saltwind/definition.py).
// You play the whole table at one level: three of the same animal.
export const OPPONENTS = ladder([
  ['chick', 'Settles anywhere and forgets to build. Never trades.'],
  ['bunny', 'Picks so-so spots and wastes a lot of turns.'],
  ['turtle', 'Trades with the bank, but still wastes turns.'],
  ['kitty', 'Plays its charts: captains, bounties, embargoes.'],
  ['puppy', 'Sends the storm to whoever is winning.'],
  ['fox', 'Trades with the table, and never helps the leader.'],
  ['owl', 'Saves for whatever is nearest. Chases the longest trail.'],
  ['lion', 'Great spots, never wastes a turn.'],
  ['dragon', 'Everything Lion does, and haggles harder.'],
]);

export const STICKERS = createStickerBook('Saltwind stickers', 'saltwind-stickers', [
  ...beatStickers(OPPONENTS),
  { key: 'first-town', face: '🏰', name: 'Town Builder', how: 'Build a town' },
  { key: 'long-trail', face: '🛤️', name: 'Pathfinder', how: 'Win the longest trail award' },
  { key: 'fleet', face: '⚓', name: 'Admiral', how: 'Win the grand fleet award' },
  { key: 'deal', face: '🤝', name: 'Deal Maker', how: 'Trade with a computer player' },
  { key: 'embargo', face: '🚫', name: 'Cornered', how: 'Take 4 or more cards with one embargo' },
  { key: 'ten-towns', face: '👑', name: 'Island Ruler', how: 'Win with all four towns built' },
]);
