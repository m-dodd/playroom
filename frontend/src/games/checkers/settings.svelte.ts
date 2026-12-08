// Checkers choices, remembered between visits.

import type { Helper } from '../../shared/HelperToggles.svelte';
import { persistedSettings, type Speed } from '../../shared/settings.svelte';

export interface CheckersSettings {
  players: 1 | 2;
  level: string;
  starter: 'me' | 'them' | 'random';
  speed: Speed;
  muted: boolean;
  board: string;
  pieces: string;
  mustJump: boolean; // the official rule; children can switch it off
  // Helpers
  showArrows: boolean; // which way men move
  showJumps: boolean; // mark the jumps you can make
  showDanger: boolean; // warn about pieces that could be jumped
  showLastMove: boolean; // mark the move just played
  turnBanner: boolean; // big "whose turn" sign when the turn changes
  funEffects: boolean; // capture characters, crowns, reactions
}

export const { settings, save: saveSettings } = persistedSettings<CheckersSettings>('checkers-settings', {
  players: 1,
  level: 'chick',
  starter: 'me',
  speed: 'slow',
  muted: false,
  board: 'classic',
  pieces: 'discs',
  mustJump: true,
  showArrows: true,
  showJumps: true,
  showDanger: true,
  showLastMove: true,
  turnBanner: true,
  funEffects: true,
});

export const HELPERS: Helper[] = [
  { key: 'showArrows', icon: '⬆️', label: 'Arrows', tip: 'Show which way your pieces move' },
  { key: 'showJumps', icon: '💥', label: 'My jumps', tip: 'Mark the jumps you can make' },
  { key: 'showDanger', icon: '⚠️', label: 'Danger', tip: 'Warn about pieces that could be jumped' },
  { key: 'showLastMove', icon: '👣', label: 'Last move', tip: 'Mark the move just played' },
  { key: 'turnBanner', icon: '📣', label: 'Turn banner', tip: 'A big sign when the turn changes' },
  { key: 'funEffects', icon: '🦖', label: 'Fun effects', tip: 'Chomping characters, crowns, reactions' },
];
