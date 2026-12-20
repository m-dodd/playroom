// Munchy's snack trip: every snack time moves him one stop along a path, and
// every few stops he reaches a new place with a new scene, new treats that
// move differently, and a new friend who joins the trip. Pure, so tests can
// use it.

export const STOPS = 4; // snack times per place

export type Treat = 'cookie' | 'apple' | 'fish' | 'balloon' | 'bubble' | 'snowball' | 'star';

export interface World {
  id: string;
  title: string; // what Munchy calls it
  face: string;
  treat: Treat;
  friend: [string, string]; // who joins when you finish this place
  count: number[]; // COUNTABLES that fit the scene
}

export const WORLDS: World[] = [
  { id: 'kitchen', title: 'Cookie Kitchen', face: '🍪', treat: 'cookie', friend: ['🐭', 'mouse'], count: [4, 1] },
  { id: 'orchard', title: 'Apple Orchard', face: '🍎', treat: 'apple', friend: ['🐰', 'bunny'], count: [9, 1, 7, 3] },
  { id: 'pond', title: 'Froggy Pond', face: '🦆', treat: 'fish', friend: ['🐸', 'frog'], count: [0, 6] },
  { id: 'fair', title: 'Balloon Fair', face: '🎡', treat: 'balloon', friend: ['🐵', 'monkey'], count: [5, 8] },
  { id: 'beach', title: 'Bubble Beach', face: '🏖️', treat: 'bubble', friend: ['🦀', 'crab'], count: [6, 2] },
  { id: 'snow', title: 'Snowy Mountain', face: '⛄', treat: 'snowball', friend: ['🐧', 'penguin'], count: [2, 4] },
  { id: 'space', title: 'Star Space', face: '🚀', treat: 'star', friend: ['🤖', 'robot'], count: [2] },
];

/** Level 1, 2, 3... one per place visited; after the last place the trip loops. */
export const levelOf = (rounds: number) => Math.floor(rounds / STOPS) + 1;
export const worldOf = (rounds: number) => WORLDS[Math.floor(rounds / STOPS) % WORLDS.length];
export const stopOf = (rounds: number) => rounds % STOPS;
/** Snack times left before the next place. */
export const stopsLeft = (rounds: number) => STOPS - stopOf(rounds);
export const leveledUp = (before: number, after: number) => levelOf(after) > levelOf(before);

/** Friends met so far, one per place finished, in order. */
export function friends(rounds: number) {
  return WORLDS.slice(0, Math.min(WORLDS.length, Math.floor(rounds / STOPS))).map(world => world.friend);
}
