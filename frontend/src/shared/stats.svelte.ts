// Each player's results, per game: wins, losses and ties, overall, against
// each computer opponent, and against each other player. Kept on this device.

import type { Player } from './match.svelte';
import { GUEST } from './stickers.svelte';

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
