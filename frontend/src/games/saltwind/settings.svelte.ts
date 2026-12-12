// Saltwind choices, remembered between visits.

import type { Helper } from '../../shared/HelperToggles.svelte';
import { persistedSettings, type Speed } from '../../shared/settings.svelte';

export type Shape = 'wild' | 'round';

/** One computer seat when the table is mixed: an animal level and a style. */
export interface Rival {
  level: string;
  style: string;
}

export interface SaltwindSettings {
  players: 1 | 2; // always 1: you against the computer (the menu wants the field)
  level: string;
  starter: 'me' | 'them' | 'random';
  speed: Speed;
  muted: boolean;
  opponents: 2 | 3;
  shape: Shape;
  style: string; // every rival's personality, unless the table is mixed
  mixed: boolean; // pick each rival yourself
  rivals: Rival[]; // used when mixed: one per possible rival seat
  // Helpers
  showSpots: boolean; // star the best open village spots
  showPips: boolean; // dots under each number: how often it rolls
  showOdds: boolean; // on each tile, how many rolls in 36 pay it
  turnBanner: boolean;
  funEffects: boolean;
}

export const { settings, save: saveSettings } = persistedSettings<SaltwindSettings>(
  'saltwind-settings',
  {
    players: 1,
    level: 'chick',
    starter: 'me',
    speed: 'normal',
    muted: false,
    opponents: 3,
    shape: 'wild',
    style: 'balanced',
    mixed: false,
    rivals: [
      { level: 'fox', style: 'builder' },
      { level: 'owl', style: 'roadhog' },
      { level: 'lion', style: 'pest' },
    ],
    showSpots: true,
    showPips: true,
    showOdds: false,
    turnBanner: true,
    funEffects: true,
  },
  (_saved, merged) => {
    merged.players = 1;
  },
);

export const HELPERS: Helper[] = [
  { key: 'showSpots', icon: '⭐', label: 'Best spots', tip: 'Star the three best places for a new village' },
  { key: 'showPips', icon: '⚫', label: 'Dots', tip: 'Dots under each number: more dots, rolled more often' },
  { key: 'showOdds', icon: '🎲', label: 'Odds', tip: 'How many rolls out of 36 pay each tile' },
  { key: 'turnBanner', icon: '📣', label: 'Turn banner', tip: 'A big sign when it is your turn' },
  { key: 'funEffects', icon: '🎉', label: 'Fun effects', tip: 'Cheers and stickers mid-game' },
];
