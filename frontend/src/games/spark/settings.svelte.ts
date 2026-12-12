// Spark Valley choices, remembered between visits.

import type { Helper } from '../../shared/HelperToggles.svelte';
import { persistedSettings, type Speed } from '../../shared/settings.svelte';

export interface SparkSettings {
  players: 1 | 2; // always 1: you against the computer (the menu wants the field)
  level: string;
  starter: 'me' | 'them' | 'random';
  speed: Speed;
  muted: boolean;
  opponents: 2 | 3;
  // Helpers
  showCosts: boolean; // price tags on the towns you could wire into
  showWorth: boolean; // star the station the Dragon would buy
  turnBanner: boolean;
  funEffects: boolean;
}

export const { settings, save: saveSettings } = persistedSettings<SparkSettings>(
  'spark-settings',
  {
    players: 1,
    level: 'chick',
    starter: 'me',
    speed: 'normal',
    muted: false,
    opponents: 3,
    showCosts: true,
    showWorth: true,
    turnBanner: true,
    funEffects: true,
  },
  (_saved, merged) => {
    merged.players = 1;
  },
);

export const HELPERS: Helper[] = [
  { key: 'showCosts', icon: '🏷️', label: 'Prices', tip: 'Price tags on every town you could wire into' },
  { key: 'showWorth', icon: '⭐', label: 'Best station', tip: 'Star the power station the Dragon would buy' },
  { key: 'turnBanner', icon: '📣', label: 'Turn banner', tip: 'A big sign when it is your turn' },
  { key: 'funEffects', icon: '🎉', label: 'Fun effects', tip: 'Cheers and stickers mid-game' },
];
