// Pockets' positions, moves and results as the server sends them
// (backend: games/pockets/definition.py). Calls go through the shared client.

import { gameApi } from '../../shared/api';

export interface GameState {
  board: number[];
  to_move: 0 | 1;
  is_over: boolean;
  winner: 0 | 1 | -1 | null;
  legal_moves: number[];
}

export interface Capture {
  pocket: number;
  opposite: number;
  rocks: number;
  store: number;
}

export interface SweepStep {
  pocket: number;
  rocks: number;
  store: number;
}

export interface MoveResult {
  state: GameState;
  sow_path: number[];
  capture: Capture | null;
  extra_turn: boolean;
  sweep: SweepStep[];
}

export interface MovePreview {
  pocket: number;
  sow_path: number[];
  extra_turn: boolean;
  steal: number;
}

export interface Preview {
  moves: MovePreview[];
  danger: { pocket: number; rocks: number }[];
}

/** A move is the index of the pocket to sow. */
export const api = gameApi<GameState, number, MoveResult, Preview>('pockets');
