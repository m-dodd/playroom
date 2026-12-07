// Checkers positions, moves and results as the server sends them
// (backend: games/checkers/definition.py). Calls go through the shared client.

import { gameApi } from '../../shared/api';

/**
 * 64 squares, row * 8 + column, row 0 at the top. A piece is +1/+2 for
 * player 0 (bottom; man/king) and -1/-2 for player 1 (top). 0 is empty.
 */
export interface GameState {
  board: number[];
  to_move: 0 | 1;
  quiet_plies: number;
  must_jump: boolean;
  is_over: boolean;
  winner: 0 | 1 | -1 | null;
  legal_moves: Move[];
}

/** The squares a piece visits: [from, to] or [from, landing, landing, ...] for jumps. */
export type Move = number[];

export interface MoveResult {
  state: GameState;
  path: Move;
  captured: number[];
  crowned: boolean;
}

export interface Helpers {
  jumps: Move[]; // jumps the player to move can make now
  danger: number[]; // their pieces the other side could jump
}

export const api = gameApi<GameState, Move, MoveResult, Helpers>('checkers');
