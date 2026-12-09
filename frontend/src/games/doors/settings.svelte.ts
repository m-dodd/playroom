// Number Doors choices, remembered between visits.

import type { Helper } from '../../shared/HelperToggles.svelte';
import { persistedSettings, type Speed } from '../../shared/settings.svelte';

export type Box = 'classic' | 'little';

export interface DoorsSettings {
  players: 1 | 2;
  level: string;
  starter: 'me' | 'them' | 'random';
  speed: Speed;
  muted: boolean;
  theme: string;
  box: Box; // doors 1-9 with two dice, or 1-6 with one die
  // Helpers
  showWays: boolean; // list every way to make the roll
  showChances: boolean; // on each way, the chance the next roll works
  showRolls: boolean; // which totals the doors still closed can make
  turnBanner: boolean; // big "whose turn" sign when the turn changes
  funEffects: boolean; // cheers, reactions
}

export const { settings, save: saveSettings } = persistedSettings<DoorsSettings>('doors-settings', {
  players: 1,
  level: 'chick',
  starter: 'me',
  speed: 'slow',
  muted: false,
  theme: 'farm',
  box: 'classic',
  showWays: true,
  showChances: false,
  showRolls: true,
  turnBanner: true,
  funEffects: true,
});

export const HELPERS: Helper[] = [
  { key: 'showWays', icon: '🔢', label: 'Ways', tip: 'Show every way to make the roll' },
  { key: 'showChances', icon: '📈', label: 'Chances', tip: 'On each way, the chance your next roll works' },
  { key: 'showRolls', icon: '🎲', label: 'Good rolls', tip: 'Which totals your closed doors can still make' },
  { key: 'turnBanner', icon: '📣', label: 'Turn banner', tip: 'A big sign when the turn changes' },
  { key: 'funEffects', icon: '🎉', label: 'Fun effects', tip: 'Cheers, falling stars, reactions' },
];
