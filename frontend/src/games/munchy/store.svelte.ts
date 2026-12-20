import { persistedSettings } from '../../shared/settings.svelte';
import { createStickerBook } from '../../shared/stickers.svelte';
import { freshProgress, HATS, type Progress, type Track } from './learn';
import { useZed } from './lines';
import { setVoice } from './speech';

const saved = persistedSettings<Record<string, Progress>>('munchy-progress', {});

export function progressFor(owner: string): Progress {
  return saved.settings[owner] ?? freshProgress();
}

export function saveProgress(owner: string, progress: Progress) {
  saved.settings[owner] = progress;
  saved.save();
}

export function forgetProgress(owner: string) {
  delete saved.settings[owner];
  saved.save();
}

// One sticker per snack time, then sticker milestones for learning.
const prizes = [...'🍓🦋🐢🌈🚀🍩🐙🦖🌻🐳🍉🦁🎈🐸🍦🦉🌟🐞🍭🦜🐬🍕🦔🌙🐝🥕🐧🎂🦒🐠🍪🦩🐿️🌵🐨🍒🦈🛸🐌🎁'.match(/\p{Extended_Pictographic}\uFE0F?/gu)!];
export const ROUND_STICKERS = prizes.length;

export const book = createStickerBook("Munchy's stickers", 'munchy-stickers', [
  ...prizes.map((face, i) => ({ key: 'round-' + (i + 1), face, name: `Snack time ${i + 1}`, how: `Finish ${i + 1} snack time${i ? 's' : ''}` })),
  { key: 'letter-1', face: '🔤', name: 'First letter', how: 'Learn a letter' },
  { key: 'letters-5', face: '✋', name: 'Five letters', how: 'Learn 5 big letters' },
  { key: 'letters-13', face: '🌗', name: 'Half the alphabet', how: 'Learn 13 big letters' },
  { key: 'letters-26', face: '🏆', name: 'All the big letters', how: 'Learn all 26 big letters' },
  { key: 'lower-26', face: '🎖️', name: 'All the little letters', how: 'Learn all 26 little letters' },
  { key: 'numbers-10', face: '🔟', name: 'Up to ten', how: 'Learn 0 to 10' },
  { key: 'numbers-20', face: '💯', name: 'Up to twenty', how: 'Learn 0 to 20' },
  { key: 'word-1', face: '📗', name: 'First word', how: 'Learn to build a word' },
  { key: 'words-10', face: '📚', name: 'Ten words', how: 'Learn to build 10 words' },
]);

export function hatsEarned(progress: Progress) {
  return HATS.filter(([, , rounds]) => progress.rounds >= rounds).length;
}

// Grown-up settings, shared by everyone on this computer. Z is "zed" in
// Canada, the UK and Australia, "zee" in the US; null follows the browser.
export const { settings, save } = persistedSettings('munchy-settings', {
  voice: '', rate: 0.9, effects: true, recorded: true, monster: true, zed: null as boolean | null,
});

export const zedByDefault = () => /^en-(ca|gb|au|nz|ie|za|in)/i.test(navigator.language);

/** Use the grown-up's voice choices for everything Munchy says next. */
export function applyVoice() {
  setVoice(settings.voice, settings.rate, settings.recorded, settings.monster);
  useZed(settings.zed ?? zedByDefault());
}

// Read once when Session mounts a fresh game.
export const selection: { track: Track } = { track: 'letters' };
