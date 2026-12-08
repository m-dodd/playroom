// The people who play. Each has a name and an avatar, and their own stickers,
// ladder progress and stats. Kept in this browser, on this computer.
//
// Two seats: seat 0 is the player at the bottom of the board (the one who
// plays the computer), seat 1 the player at the top in a 2-player game.
// A seat with no player is a guest: guests play, but nothing is counted.

import { forgetStats } from './stats.svelte';
import { adoptOldStickers, forgetStickers, GUEST } from './stickers.svelte';

export interface Profile {
  id: string;
  name: string;
  avatar: string;
  levels: Record<string, string>; // the computer opponent last picked, per game
}

export type Seat = 0 | 1;

export const AVATARS = [
  '🦄', '🐯', '🐼', '🐨', '🐸', '🐵', '🐙', '🦋', '🐝', '🐧', '🦕', '🦖',
  '🐬', '🦩', '🐞', '🦔', '🐳', '🦒', '🚀', '⚽', '🌈', '🌟', '🤖', '👸',
  '🤴', '🦸', '🧚', '🧙', '🍕', '🍦', '🎸', '🏎️',
];

/** What a guest looks like, per seat. */
const GUEST_FACES = ['🙂', '😎'];

interface Saved {
  profiles: Profile[];
  seats: [string | null, string | null];
}

const STORAGE_KEY = 'playroom-players';

export const players: Saved = $state(load());

function load(): Saved {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? 'null');
    if (saved?.profiles) return saved;
  } catch {
    // fall through to a fresh start
  }
  return { profiles: [], seats: [null, null] };
}

function save() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(players));
}

// ------------------------------------------------------------------ who

export function profileById(id: string | null): Profile | null {
  return players.profiles.find((profile) => profile.id === id) ?? null;
}

/** The player in a seat, or null for a guest. */
export function seated(seat: Seat): Profile | null {
  return profileById(players.seats[seat]);
}

/** Whose stickers a seat earns: the player's id, or the guests' shared book. */
export function ownerOf(seat: Seat): string {
  return seated(seat)?.id ?? GUEST;
}

/** How a seat shows on screen. */
export function seatLook(seat: Seat, guestName: string): { name: string; face: string } {
  const profile = seated(seat);
  return profile ? { name: profile.name, face: profile.avatar } : { name: guestName, face: GUEST_FACES[seat] };
}

/** Put a player (or a guest, null) in a seat. Picking the other seat's player swaps them. */
export function setSeat(seat: Seat, id: string | null) {
  const other = (1 - seat) as Seat;
  if (id !== null && players.seats[other] === id) players.seats[other] = players.seats[seat];
  players.seats[seat] = id;
  save();
}

// ------------------------------------------------------------------ changes

export function addProfile(name: string, avatar: string): Profile {
  const profile: Profile = { id: newId(), name, avatar, levels: {} };
  if (players.profiles.length === 0) adoptOldStickers(profile.id);
  players.profiles.push(profile);
  if (players.seats[0] === null) players.seats[0] = profile.id;
  save();
  return profile;
}

export function updateProfile(id: string, name: string, avatar: string) {
  const profile = profileById(id);
  if (!profile) return;
  profile.name = name;
  profile.avatar = avatar;
  save();
}

/** Remove a player and everything kept for them. */
export function removeProfile(id: string) {
  players.profiles = players.profiles.filter((profile) => profile.id !== id);
  players.seats = players.seats.map((seat) => (seat === id ? null : seat)) as [string | null, string | null];
  forgetStickers(id);
  forgetStats(id);
  save();
}

/** The computer opponent this player last picked at a game. */
export function levelFor(id: string | null, game: string): string | null {
  return profileById(id)?.levels[game] ?? null;
}

export function rememberLevel(id: string | null, game: string, level: string) {
  const profile = profileById(id);
  if (!profile || profile.levels[game] === level) return;
  profile.levels[game] = level;
  save();
}

function newId(): string {
  return `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`;
}
