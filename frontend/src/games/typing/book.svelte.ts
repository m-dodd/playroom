import { createStickerBook } from '../../shared/stickers.svelte';
import { persistedSettings } from '../../shared/settings.svelte';
import { lessons } from './lessons';
import { islands, levelOf, levels, STOPS } from './adventure';

const voyages = [10, 25, 50, 100];
const speeds = [
  [5, '🐢', 'Steady turtle'], [15, '🐇', 'Quick bunny'], [20, '🐎', 'Galloping pony'],
  [25, '🐆', 'Speedy cheetah'], [30, '✈️', 'Jet fingers'], [40, '⚡', 'Lightning keys'],
] as const;

export const book = createStickerBook('Typing badges', 'typing-stickers', [
  ...lessons.map(({ id, name, badge }, i) => ({
    key: id, name, face: badge, how: `Finish ${i + 1}. ${name}`,
  })),
  { key: 'five', face: '⭐', name: 'High five', how: '5 keys in a row' },
  { key: 'ten', face: '✨', name: 'Sparkle fingers', how: '10 keys in a row' },
  { key: 'perfect', face: '🎯', name: 'Right on target', how: 'A round with no misses' },
  { key: 'again', face: '🌱', name: 'Keep growing', how: 'Play a lesson again' },
  { key: 'steady', face: '💎', name: 'Diamond fingers', how: '20 keys in a row' },
  { key: 'speed', face: '🚀', name: 'Lift off', how: '10 words a minute with 90% accuracy' },
  { key: 'explore', face: '🧭', name: 'Wayfinder', how: 'Finish your first map stop' },
  { key: 'pet', face: '🐾', name: 'Best friends', how: 'Meet your first friend' },
  { key: 'gold', face: '🌟', name: 'Golden island', how: 'Get all 18 stars on one island' },
  ...islands.map(([name], i) => ({
    key: 'island-' + i, name, face: ['🍯', '🐚', '🍓', '🍭', '🌙', '❄️', '🐉', '🌈'][i],
    how: `Clear island ${i + 1} (${(i + 1) * STOPS} stops)`,
  })),
  ...levels.map(({ id, name, face }, i) => ({
    key: 'level-' + id, name, face, how: `Reach level ${i + 1} on the map`,
  })),
  ...speeds.map(([wpm, face, name]) => ({
    key: 'wpm-' + wpm, name, face, how: `${wpm} words a minute with 90% right`,
  })),
  ...voyages.map((count, i) => ({
    key: 'voyage-' + count, name: `${count} islands!`, face: ['⛵', '🐬', '🏆', '🏰'][i],
    how: `Clear ${count} islands`,
  })),
]);

export function adventureBadges(stop: number, stars: string, metFriend: boolean) {
  const page = Math.floor(stop / STOPS);
  const rewards = ['explore', 'level-' + levels[levelOf(page)].id];
  if (metFriend) rewards.push('pet');
  if (stars.slice(page * STOPS, (page + 1) * STOPS) === '3'.repeat(STOPS)) rewards.push('gold');
  if ((stop + 1) % STOPS === 0) {
    if (page < islands.length) rewards.push('island-' + page);
    if (voyages.includes(page + 1)) rewards.push('voyage-' + (page + 1));
  }
  return rewards;
}

export function nextLesson(owner: string) {
  const next = lessons.findIndex((lesson) => !book.has(lesson.id, owner));
  return next < 0 ? lessons.length - 1 : next;
}

// Read once when Session mounts a fresh game, including on a replay.
export const selection: { index: number; stop: number | null } = { index: 0, stop: null };
export const { settings, save } = persistedSettings('typing-settings', { muted: false });
