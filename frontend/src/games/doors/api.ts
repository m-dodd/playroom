// Number Doors positions, moves and results as the server sends them
// (backend: games/number_doors/definition.py). Calls go through the shared client.

import { gameApi } from '../../shared/api';

export interface GameState {
  closed: [number[], number[]]; // each player's doors still closed
  to_move: 0 | 1;
  dice: number[]; // the roll waiting to be used; [] = roll next
  finished: [boolean, boolean]; // whose turn is over
  doors: number; // 6 or 9 doors each
  scores: [number, number]; // closed doors added up: lower is better
  one_die: boolean; // the player to move rolls one die
  is_over: boolean;
  winner: 0 | 1 | -1 | null;
  legal_moves: Move[];
}

/** [] rolls the dice, [0] gives up ("I can't see a way"); otherwise the doors to open. */
export type Move = number[];
export const ROLL: Move = [];
export const GIVE_UP: Move = [0];

export const isRoll = (move: Move) => move.length === 0;
export const isGiveUp = (move: Move) => move.length === 1 && move[0] === 0;

export interface MoveResult {
  state: GameState;
  dice: number[];
  stuck: boolean; // a roll no doors could make: the turn is over
  opened: number[];
  gave_up: boolean;
  missed: number[][]; // after giving up: the ways that would have worked
  all_open: boolean;
  turn_over: boolean;
}

export interface Helpers {
  rolls: { total: number; chance: number; can: boolean }[]; // every total the dice can show
  keep_going: number[]; // per way to make the roll (legal_moves order): chance the next roll works
  win_chance: number | null;
}

export const api = gameApi<GameState, Move, MoveResult, Helpers>('doors');
