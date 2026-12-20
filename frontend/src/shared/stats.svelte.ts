// Each player's results, per game: wins, losses and ties, overall, against
// each computer opponent, and against each other player. Kept on this device.

import type { Player } from './match.svelte';
import { GUEST } from './stickers.svelte';
import { persistedSettings } from './settings.svelte';
import { freshTrail, type Trail } from '../games/typing/adventure';
import { forgetProgress } from '../games/munchy/store.svelte';

export interface Tally {
  won: number;
  lost: number;
  tied: number;
}

export interface GameStats extends Tally {
  streak: number; // wins in a row, right now
  bestStreak: number;
  lastPlayed: number; // ms since 1970
  vsComputer: Record<string, Tally>; // by opponent level
  vsPlayers: Record<string, Tally>; // by the other player's id (or "guest")
}

export interface FinishedGame {
  game: string;
  owners: [string | null, string | null]; // each seat's player id; null is a guest or the computer
  vsComputer: boolean;
  level: string; // the computer opponent, if any
  winner: Player | -1;
}

const STORAGE_KEY = 'playroom-stats';

/** stats[player id][game key] */
const stats: Record<string, Record<string, GameStats>> = $state(load());

function load(): Record<string, Record<string, GameStats>> {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}');
  } catch {
    return {};
  }
}

function save() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(stats));
}

export const emptyTally = (): Tally => ({ won: 0, lost: 0, tied: 0 });

export const played = (tally: Tally) => tally.won + tally.lost + tally.tied;

/** A player's results at one game, or null if they have not played it. */
export function statsFor(owner: string, game: string): GameStats | null {
  return stats[owner]?.[game] ?? null;
}

// Solo practice has no opponent or win/loss record.
interface TypingStats {
  rounds: number;
  keys: number;
  bestStreak: number;
  bestWpm: number;
}

const typing = persistedSettings<Record<string, TypingStats>>('playroom-typing', {});
const trails = persistedSettings<Record<string, Trail>>('typing-trails', {});

export function trailFor(owner: string): Trail {
  return trails.settings[owner] ?? freshTrail;
}

export function saveTrail(owner: string, trail: Trail) {
  trails.settings[owner] = trail;
  trails.save();
}

export function typingStats(owner: string): TypingStats | undefined {
  return typing.settings[owner];
}

export function recordTyping(owner: string, keys: number, streak: number, wpm: number) {
  if (owner === GUEST) return;
  const entry = (typing.settings[owner] ??= { rounds: 0, keys: 0, bestStreak: 0, bestWpm: 0 });
  entry.rounds++;
  entry.keys += keys;
  entry.bestStreak = Math.max(entry.bestStreak, streak);
  entry.bestWpm = Math.max(entry.bestWpm, wpm);
  typing.save();
}

/** Count a finished game for each player in it who has a profile. */
export function recordGame(result: FinishedGame) {
  for (const seat of [0, 1] as const) {
    const owner = result.owners[seat];
    if (owner === null) continue;
    const outcome = result.winner === -1 ? 'tied' : result.winner === seat ? 'won' : 'lost';
    const entry = ensure(owner, result.game);
    entry[outcome] += 1;
    entry.lastPlayed = Date.now();
    countStreak(entry, outcome);
    const against = result.vsComputer
      ? (entry.vsComputer[result.level] ??= emptyTally())
      : (entry.vsPlayers[result.owners[1 - seat] ?? GUEST] ??= emptyTally());
    against[outcome] += 1;
  }
  save();
}

/** A player was removed: clear their results. */
export function forgetStats(owner: string) {
  delete stats[owner];
  delete typing.settings[owner];
  typing.save();
  delete trails.settings[owner];
  trails.save();
  forgetProgress(owner);
  save();
}

function ensure(owner: string, game: string): GameStats {
  const games = (stats[owner] ??= {});
  return (games[game] ??= { ...emptyTally(), streak: 0, bestStreak: 0, lastPlayed: 0, vsComputer: {}, vsPlayers: {} });
}

/** A win adds to the streak and a loss ends it; a tie leaves it alone. */
function countStreak(entry: GameStats, outcome: keyof Tally) {
  if (outcome === 'won') {
    entry.streak += 1;
    entry.bestStreak = Math.max(entry.bestStreak, entry.streak);
  } else if (outcome === 'lost') {
    entry.streak = 0;
  }
}
