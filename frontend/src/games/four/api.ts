// Four in a Row positions, moves and results as the server sends them
// (backend: games/four_in_a_row/definition.py). Calls go through the shared client.

import { gameApi } from '../../shared/api';

/** 42 cells, row * 7 + column, row 0 at the top. 0 or 1 is a player's disc, -1 is empty. */
export interface GameState {
  board: number[];
  to_move: 0 | 1;
  is_over: boolean;
  winner: 0 | 1 | -1 | null;
  legal_moves: Move[];
}

/** A column, 0-6. */
export type Move = number;

export interface MoveResult {
  state: GameState;
  column: number;
  row: number; // where the disc landed, 0 at the top
  line: number[]; // the cells of a winning line, if this move made one
  blocked: boolean; // the disc went where the other player would have made four
}

export interface Helpers {
  wins: number[]; // columns that make four now
  blocks: number[]; // columns where the other player would make four
  traps: number[]; // columns that would let the other player make four on top
}

export const ROWS = 6;
export const COLS = 7;

export const api = gameApi<GameState, Move, MoveResult, Helpers>('four');
