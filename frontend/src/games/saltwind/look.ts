// What Saltwind's things are called and how they look.

export interface Resource {
  name: string;
  icon: string;
  card: string; // card colour
  tile: string; // tile colour on the island
  land: string; // the tile's name
}

// Same order as the server: timber, clay, fish, grain, stone.
export const RESOURCES: Resource[] = [
  { name: 'Timber', icon: '🌲', card: '#3f8f4a', tile: '#4f9e55', land: 'Pine woods' },
  { name: 'Clay', icon: '🧱', card: '#c0643a', tile: '#cf7c4e', land: 'Clay banks' },
  { name: 'Fish', icon: '🐟', card: '#2f94c0', tile: '#56b4d3', land: 'Fishing cove' },
  { name: 'Grain', icon: '🌾', card: '#d9a821', tile: '#e8c75a', land: 'Grain terraces' },
  { name: 'Stone', icon: '🪨', card: '#76808d', tile: '#9aa3ad', land: 'Sea cliffs' },
];
export const LAGOON = { icon: '🐚', tile: '#e9dcb4', land: 'Lagoon' };

export const COSTS: Record<string, number[]> = {
  trail: [1, 1, 0, 0, 0],
  village: [1, 1, 1, 1, 0],
  town: [0, 0, 0, 2, 3],
  buy: [0, 0, 1, 1, 1],
};

export const BUILDS = [
  { key: 'trail', icon: '🛤️', name: 'Trail', points: '' },
  { key: 'village', icon: '🛖', name: 'Village', points: '1 point' },
  { key: 'town', icon: '🏰', name: 'Town', points: '2 points' },
  { key: 'buy', icon: '📜', name: 'Chart', points: 'a card' },
] as const;

export interface Chart {
  key: string;
  icon: string;
  name: string;
  does: string;
}

// Same order as the server's chart kinds.
export const CHARTS: Chart[] = [
  { key: 'captain', icon: '⚓', name: 'Captain', does: 'Move the storm and steal a card. 3 played = Grand Fleet.' },
  { key: 'trailblazer', icon: '🥾', name: 'Trailblazer', does: 'Lay two trails for free.' },
  { key: 'bounty', icon: '🎁', name: 'Bounty', does: 'Take any two cards from the bank.' },
  { key: 'embargo', icon: '🚫', name: 'Embargo', does: 'Name a resource: everyone hands you all of theirs.' },
  { key: 'treasure', icon: '💎', name: 'Treasure', does: 'One secret point. Kept hidden until the end.' },
];

/** Seat colours: you (0) blue, then the three computer players. */
export const SEAT_COLORS = ['#2f7bff', '#ff4f9a', '#ff9f1c', '#8e5bd6'];

export const PIPS: Record<number, number> = { 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 8: 5, 9: 4, 10: 3, 11: 2, 12: 1 };

/** "2🌲 1🧱": a hand in a few characters. */
export function handText(hand: number[]): string {
  const parts = hand.flatMap((count, r) => (count ? [`${count}${RESOURCES[r].icon}`] : []));
  return parts.length ? parts.join(' ') : 'nothing';
}

export const total = (hand: number[]) => hand.reduce((sum, n) => sum + n, 0);
