// Player choices, remembered between visits in localStorage.

export interface Settings {
  players: 1 | 2;
  level: string;
  board: string;
  rocks: string;
  rocksPerPocket: number;
  starter: 'me' | 'them' | 'random';
  names: [string, string];
  speed: 'slow' | 'normal' | 'fast';
  muted: boolean;
  showArrows: boolean; // direction arrows on the board, for players still learning
}

const STORAGE_KEY = 'pockets-settings';

const DEFAULTS: Settings = {
  players: 1,
  level: 'easy',
  board: 'wood',
  rocks: 'marbles',
  rocksPerPocket: 4,
  starter: 'me',
  names: ['Player 1', 'Player 2'],
  speed: 'normal',
  muted: false,
  showArrows: true,
};

function load(): Settings {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}');
    return { ...DEFAULTS, ...saved };
  } catch {
    return { ...DEFAULTS };
  }
}

export const settings: Settings = $state(load());

export function saveSettings() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
}

export const STEP_DELAY_MS = { slow: 380, normal: 230, fast: 110 } as const;
