// Player choices, remembered between visits in localStorage.

import { OLD_LEVELS } from './themes';

export interface Settings {
  version: number;
  players: 1 | 2;
  level: string;
  board: string;
  rocks: string;
  rocksPerPocket: number;
  starter: 'me' | 'them' | 'random';
  names: [string, string];
  speed: 'slow' | 'normal' | 'fast';
  muted: boolean;
  // Helpers for players still learning
  showArrows: boolean; // which way the rocks travel
  showStars: boolean; // star free-turn moves, mark steals
  showDanger: boolean; // warn about pockets that could be stolen
  showPreview: boolean; // point at a pocket to see where its rocks land
  // Fun
  funEffects: boolean; // steal characters, rockets, sparkles, reactions
}

const STORAGE_KEY = 'pockets-settings';
const SETTINGS_VERSION = 3;

const DEFAULTS: Settings = {
  version: SETTINGS_VERSION,
  players: 1,
  level: 'bunny',
  board: 'wood',
  rocks: 'marbles',
  rocksPerPocket: 4,
  starter: 'me',
  names: ['Player 1', 'Player 2'],
  speed: 'slow',
  muted: false,
  showArrows: true,
  showStars: true,
  showDanger: true,
  showPreview: true,
  funEffects: true,
};

function load(): Settings {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}');
    const merged: Settings = { ...DEFAULTS, ...saved };
    // Version 2 made slow the default; move earlier saves to slow once.
    if ((saved.version ?? 1) < 2) merged.speed = 'slow';
    // Version 3 grew the ladder from four levels to nine, with animal keys.
    merged.level = OLD_LEVELS[merged.level] ?? merged.level;
    merged.version = SETTINGS_VERSION;
    return merged;
  } catch {
    return { ...DEFAULTS };
  }
}

export const settings: Settings = $state(load());

export function saveSettings() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
}

export const STEP_DELAY_MS = { slow: 400, normal: 240, fast: 120 } as const;
