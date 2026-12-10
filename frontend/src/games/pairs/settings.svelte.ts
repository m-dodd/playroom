// Number Pairs choices, remembered between visits.

import type { Helper } from '../../shared/HelperToggles.svelte';
import { persistedSettings, type Speed } from '../../shared/settings.svelte';

export type Deck = 'count' | 'add' | 'add20' | 'take' | 'times';
export type PairCount = 6 | 8 | 10;

export const DECKS: { key: Deck; icon: string; name: string; tip: string }[] = [
  { key: 'count', icon: '⚫', name: 'Count', tip: 'Dots and numbers, 1 to 10' },
  { key: 'add', icon: '➕', name: 'Add', tip: 'Adding, up to 12' },
  { key: 'add20', icon: '🔟', name: 'Add to 20', tip: 'Adding, 11 to 20' },
  { key: 'take', icon: '➖', name: 'Take away', tip: 'Taking away, from 12 or less' },
  { key: 'times', icon: '✖️', name: 'Times', tip: 'Times tables, 2 to 10' },
];

export interface PairsSettings {
  players: 1 | 2;
  level: string;
  starter: 'me' | 'them' | 'random';
  speed: Speed;
  muted: boolean;
  theme: string;
  deck: Deck;
  pairs: PairCount;
  // Helpers
  showSeen: boolean; // mark face-down cards that have been turned over before
  showAnswer: boolean; // after turning over a question, say its answer
  turnBanner: boolean; // big "whose turn" sign when the turn changes
  funEffects: boolean; // cheers, reactions
}

export const { settings, save: saveSettings } = persistedSettings<PairsSettings>('pairs-settings', {
  players: 1,
  level: 'chick',
  starter: 'me',
  speed: 'slow',
  muted: false,
  theme: 'stars',
  deck: 'add',
  pairs: 8,
  showSeen: true,
  showAnswer: false,
  turnBanner: true,
  funEffects: true,
});

export const HELPERS: Helper[] = [
  { key: 'showSeen', icon: '👀', label: 'Seen it', tip: 'Mark the cards someone has turned over before' },
  { key: 'showAnswer', icon: '💬', label: 'Say the answer', tip: 'After you turn over a sum, show its answer' },
  { key: 'turnBanner', icon: '📣', label: 'Turn banner', tip: 'A big sign when the turn changes' },
  { key: 'funEffects', icon: '🎉', label: 'Fun effects', tip: 'Cheers, sparkles, reactions' },
];
