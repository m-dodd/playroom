// Sticker book: little rewards for things worth celebrating, kept on this device.

export interface Sticker {
  key: string;
  face: string;
  name: string;
  how: string; // shown under a sticker not earned yet
}

export const STICKERS: Sticker[] = [
  { key: 'beat-easy', face: '🐰', name: 'Bunny Beater', how: 'Beat Bunny' },
  { key: 'beat-medium', face: '🦊', name: 'Fox Outfoxer', how: 'Beat Fox' },
  { key: 'beat-hard', face: '🦉', name: 'Owl Tamer', how: 'Beat Owl' },
  { key: 'beat-perfect', face: '🐉', name: 'Dragon Slayer', how: 'Beat the Dragon' },
  { key: 'first-steal', face: '💥', name: 'Sneaky Thief', how: 'Steal some rocks' },
  { key: 'big-steal', face: '🦖', name: 'Giant Chomp', how: 'Steal 8 or more rocks at once' },
  { key: 'free-turn', face: '🚀', name: 'Blast Off', how: 'Get a free turn' },
  { key: 'free-turn-chain', face: '🔥', name: 'On Fire', how: 'Get 3 free turns in a row' },
  { key: 'big-win', face: '🏆', name: 'Champion', how: 'Win by 10 or more' },
  { key: 'two-player', face: '👯', name: 'Best Buddies', how: 'Finish a 2-player game' },
  { key: 'full-store', face: '💰', name: 'Treasure Chest', how: 'Get 30 rocks in your store' },
  { key: 'comeback', face: '🦸', name: 'Super Comeback', how: 'Win after being behind by 5' },
];

const STORAGE_KEY = 'pockets-stickers';

function load(): string[] {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '[]');
  } catch {
    return [];
  }
}

export const earned: { keys: string[] } = $state({ keys: load() });

/** Give a sticker; returns it if it is new (so the game can celebrate), else null. */
export function award(key: string): Sticker | null {
  if (earned.keys.includes(key)) return null;
  earned.keys = [...earned.keys, key];
  localStorage.setItem(STORAGE_KEY, JSON.stringify(earned.keys));
  return STICKERS.find((s) => s.key === key) ?? null;
}
