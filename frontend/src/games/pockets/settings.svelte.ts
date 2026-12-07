// Pockets choices, remembered between visits.

import type { Helper } from '../../shared/HelperToggles.svelte';
import { persistedSettings, type Speed } from '../../shared/settings.svelte';
import { OLD_LEVELS } from './opponents.svelte';

export interface PocketsSettings {
  version: number;
  players: 1 | 2;
  level: string;
  board: string;
  rocks: string;
  rocksPerPocket: number;
  starter: 'me' | 'them' | 'random';
  names: [string, string];
  speed: Speed;
  muted: boolean;
  // Helpers for players still learning
  showArrows: boolean; // which way the rocks travel
  showStars: boolean; // star free-turn moves, mark steals
  showDanger: boolean; // warn about pockets that could be stolen
  showPreview: boolean; // point at a pocket to see where its rocks land
  // Fun
  funEffects: boolean; // steal characters, rockets, sparkles, reactions
}

const SETTINGS_VERSION = 3;

export const { settings, save: saveSettings } = persistedSettings<PocketsSettings>(
  'pockets-settings',
  {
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
  },
  (saved, merged) => {
    // Version 2 made slow the default; version 3 grew the ladder to nine animals.
    if (((saved.version as number) ?? 1) < 2) merged.speed = 'slow';
    merged.level = OLD_LEVELS[merged.level] ?? merged.level;
    merged.version = SETTINGS_VERSION;
  },
);

export const HELPERS: Helper[] = [
  { key: 'showArrows', icon: '➰', label: 'Arrows', tip: 'Show which way the rocks travel' },
  { key: 'showStars', icon: '⭐', label: 'Good moves', tip: 'Star free turns, show steals' },
  { key: 'showDanger', icon: '⚠️', label: 'Danger', tip: 'Warn about rocks that could be stolen' },
  { key: 'showPreview', icon: '👆', label: 'Where it lands', tip: 'Point at a pocket to see where its rocks go' },
  { key: 'funEffects', icon: '🦖', label: 'Fun effects', tip: 'Chomping characters, rockets, sparkles' },
];
