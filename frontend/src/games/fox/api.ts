// Fox and Geese positions, moves and results as the server sends them
// (backend: games/fox_and_geese/definition.py). Calls go through the shared client.

import { gameApi } from '../../shared/api';

export interface GameState {
  points: [number, number][]; // [row, col] of each of the 33 points, 0-6 each way
  geese: number[]; // points with a goose
  fox: number;
  to_move: 0 | 1;
  fox_player: 0 | 1; // who plays the fox
  goose_moves: number; // the sun sets after `sunset` of these
  sunset: number;
  caught: number;
  catch_to_win: number;
  is_over: boolean;
  winner: 0 | 1 | -1 | null;
  how: 'trapped' | 'caught' | 'sunset' | 'stuck' | null;
  legal_moves: Move[];
}

/** The points a piece moves through: [from, to], or the fox's [from, landing, landing...]. */
export type Move = number[];

export interface MoveResult {
  state: GameState;
  path: number[];
  fox: boolean; // the fox moved (else a goose)
  jumped: number[]; // geese caught on the way, in order
}

export interface Helpers {
  jumps: number[]; // where the fox could land by jumping now
  in_danger: number[]; // geese the fox could jump now
  fox_room: number; // points the fox can reach in one move
}

export const api = gameApi<GameState, Move, MoveResult, Helpers>('fox');
