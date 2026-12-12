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

// Personalities. Any animal can wear any of them; keys match the backend's styles.
export interface Style {
  key: string;
  icon: string;
  name: string;
  blurb: string;
}
export const STYLES: Style[] = [
  { key: 'balanced', icon: '⚖️', name: 'Balanced', blurb: 'No favourites: builds whatever is nearest.' },
  { key: 'builder', icon: '🏗️', name: 'Builder', blurb: 'Races for towns. Loves grain and stone.' },
  { key: 'roadhog', icon: '🛤️', name: 'Roadhog', blurb: 'Lays trails everywhere and fights for the longest one.' },
  { key: 'hoarder', icon: '📜', name: 'Hoarder', blurb: 'Buys charts all game, hunting treasure and tricks.' },
  { key: 'pest', icon: '⛈️', name: 'Pest', blurb: 'Buys captains and sends the storm at whoever is ahead.' },
];

export const styleByKey = (key: string): Style => STYLES.find((s) => s.key === key) ?? STYLES[0];

/** The key the backend wants: "lion", or "lion:builder". */
export const levelKey = (level: string, style: string) => (style === 'balanced' ? level : `${level}:${style}`);

export const STICKERS = createStickerBook('Saltwind stickers', 'saltwind-stickers', [
  ...beatStickers(OPPONENTS),
  { key: 'first-town', face: '🏰', name: 'Town Builder', how: 'Build a town' },
  { key: 'long-trail', face: '🛤️', name: 'Pathfinder', how: 'Win the longest trail award' },
  { key: 'fleet', face: '⚓', name: 'Admiral', how: 'Win the grand fleet award' },
  { key: 'deal', face: '🤝', name: 'Deal Maker', how: 'Trade with a computer player' },
  { key: 'embargo', face: '🚫', name: 'Cornered', how: 'Take 4 or more cards with one embargo' },
  { key: 'ten-towns', face: '👑', name: 'Island Ruler', how: 'Win with all four towns built' },
]);
