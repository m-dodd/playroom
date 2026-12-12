// The animal ladder, shared by every game: the same animal is roughly the same
// step up in every game, so a child who beat Turtle at one game knows where to
// start in the next. Each game says how its animals play (the blurb) and which
// of them it uses; the backend's levels have the same keys.

import type { Sticker } from './stickers.svelte';

export interface Animal {
  face: string;
  name: string;
  sticker: string; // name of the sticker for beating them
}

export const ANIMALS: Record<string, Animal> = {
  chick: { face: '🐣', name: 'Chick', sticker: 'Chick Champ' },
  bunny: { face: '🐰', name: 'Bunny', sticker: 'Bunny Beater' },
  turtle: { face: '🐢', name: 'Turtle', sticker: 'Turtle Topper' },
  kitty: { face: '🐱', name: 'Kitty', sticker: 'Cat Catcher' },
  puppy: { face: '🐶', name: 'Puppy', sticker: 'Top Dog' },
  fox: { face: '🦊', name: 'Fox', sticker: 'Fox Outfoxer' },
  owl: { face: '🦉', name: 'Owl', sticker: 'Wise Owl' },
  lion: { face: '🦁', name: 'Lion', sticker: 'Lion Tamer' },
  dragon: { face: '🐉', name: 'Dragon', sticker: 'Dragon Slayer' },
  clippy: { face: '📎', name: 'Clippy', sticker: 'Clipped Clippy' }, // a learned player: only Spark Valley has him so far
};

export interface Opponent extends Animal {
  level: string; // the backend level key
  blurb: string; // how this game's version plays, in a child's words
}

/** A game's opponents, weakest first, from [level key, blurb] pairs. */
export function ladder(levels: [string, string][]): Opponent[] {
  return levels.map(([level, blurb]) => ({ ...ANIMALS[level], level, blurb }));
}

/** One "beat X" sticker per opponent. */
export function beatStickers(opponents: Opponent[]): Sticker[] {
  return opponents.map((o) => ({ key: `beat-${o.level}`, face: o.face, name: o.sticker, how: `Beat ${o.name}` }));
}

export function opponentByLevel(opponents: Opponent[], level: string): Opponent {
  return opponents.find((o) => o.level === level) ?? opponents[0];
}

/** The opponent after this one, or null at the top. */
export function nextOpponent(opponents: Opponent[], level: string): Opponent | null {
  const index = opponents.findIndex((o) => o.level === level);
  return index >= 0 && index < opponents.length - 1 ? opponents[index + 1] : null;
}
