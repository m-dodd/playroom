// Four in a Row choices, remembered between visits.

import type { Helper } from '../../shared/HelperToggles.svelte';
import { persistedSettings, type Speed } from '../../shared/settings.svelte';

export interface FourSettings {
  players: 1 | 2;
  level: string;
  starter: 'me' | 'them' | 'random';
  speed: Speed;
  muted: boolean;
  board: string;
  pieces: string;
  // Helpers
  showWins: boolean; // mark the columns that make four
  showBlocks: boolean; // mark the columns where the other player would make four
  showTraps: boolean; // warn about columns that set the other player up
  showLastMove: boolean; // mark the disc just dropped
  turnBanner: boolean; // big "whose turn" sign when the turn changes
  funEffects: boolean; // cheers, reactions
}

export const { settings, save: saveSettings } = persistedSettings<FourSettings>('four-settings', {
  players: 1,
  level: 'chick',
  starter: 'me',
  speed: 'slow',
  muted: false,
  board: 'classic',
  pieces: 'discs',
  showWins: true,
  showBlocks: true,
  showTraps: true,
  showLastMove: true,
  turnBanner: true,
  funEffects: true,
});

export const HELPERS: Helper[] = [
  { key: 'showWins', icon: '⭐', label: 'My wins', tip: 'Mark the columns where you make four' },
  { key: 'showBlocks', icon: '🛡️', label: 'Block!', tip: 'Mark where the other player could make four' },
  { key: 'showTraps', icon: '⚠️', label: 'Traps', tip: 'Warn about columns that let the other player win on top' },
  { key: 'showLastMove', icon: '👣', label: 'Last move', tip: 'Mark the disc just dropped' },
  { key: 'turnBanner', icon: '📣', label: 'Turn banner', tip: 'A big sign when the turn changes' },
  { key: 'funEffects', icon: '🎉', label: 'Fun effects', tip: 'Cheers, falling stars, reactions' },
];
