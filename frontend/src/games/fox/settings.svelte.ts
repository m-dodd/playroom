// Fox and Geese choices, remembered between visits.

import type { Helper } from '../../shared/HelperToggles.svelte';
import { persistedSettings, type Speed } from '../../shared/settings.svelte';

export type Role = 'fox' | 'geese';

export interface FoxSettings {
  players: 1 | 2;
  level: string;
  starter: 'me' | 'them' | 'random';
  speed: Speed;
  muted: boolean;
  theme: string;
  role: Role; // what player 1 plays (in a 2-player game, player 2 plays the other)
  // Helpers
  showJumps: boolean; // the fox's jumps: where to land, or which geese are in danger
  showRoom: boolean; // how many ways the fox can still go
  showLastMove: boolean;
  turnBanner: boolean;
  funEffects: boolean;
}

export const { settings, save: saveSettings } = persistedSettings<FoxSettings>('fox-settings', {
  players: 1,
  level: 'chick',
  starter: 'me',
  speed: 'slow',
  muted: false,
  theme: 'farm',
  role: 'geese',
  showJumps: true,
  showRoom: true,
  showLastMove: true,
  turnBanner: true,
  funEffects: true,
});

export const HELPERS: Helper[] = [
  { key: 'showJumps', icon: '💥', label: 'Jumps', tip: 'Where the fox can jump, and which geese are in danger' },
  { key: 'showRoom', icon: '🚪', label: 'Ways out', tip: 'How many ways the fox can still go' },
  { key: 'showLastMove', icon: '👣', label: 'Last move', tip: 'Mark the move just played' },
  { key: 'turnBanner', icon: '📣', label: 'Turn banner', tip: 'A big sign when the turn changes' },
  { key: 'funEffects', icon: '🎉', label: 'Fun effects', tip: 'Cheers, feathers, reactions' },
];
