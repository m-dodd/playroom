// Saltwind's positions and moves as the server sends them
// (backend: playroom/games/saltwind/definition.py). The human is seat 0.

import { gameApi } from '../../shared/api';

export type Hand = number[]; // one count per resource: timber, clay, fish, grain, stone
export type Move = (string | number | Hand)[]; // ["roll"], ["trail", 12], ["offer", give, get]...

export type Phase =
  | 'setup_village' | 'setup_trail' | 'roll' | 'main' | 'discard' | 'storm'
  | 'free_trails' | 'answer' | 'partner' | 'over';

export interface Island {
  hex_xy: [number, number][]; // tile centres (tile radius 1)
  hex_vertices: number[][]; // each tile's six corners, clockwise from the top
  vertex_xy: [number, number][];
  edges: [number, number][]; // each side's two corners
}

export interface GameState {
  hexes: [number, number, number, number][]; // q, r, terrain, number
  harbors: [number, number][]; // edge, kind (a resource, or 5 for any 3:1)
  players: number;
  owner: number[]; // per corner, -1 if empty
  town: boolean[];
  trail: number[]; // per side, -1 if empty
  storm: number;
  hands: Hand[];
  charts: number[][]; // playable charts per player, by kind
  fresh: number[][]; // bought this turn
  captains: number[];
  current: number;
  to_move: number;
  phase: Phase;
  dice: [number, number];
  rolled: boolean;
  played_chart: boolean;
  free_trails: number;
  owed: number[];
  offer: [Hand, Hand] | null; // what the current player gives, gets
  answers: number[];
  offers_made: number;
  trail_holder: number;
  fleet_holder: number;
  turns: number;
  winner: number | null;
  // worked out by the server
  board: Island;
  points: number[];
  public_points: number[];
  trail_lengths: number[];
  rates: number[]; // what the bank wants from you for one card, per resource
  bank: number[];
  deck_left: number;
  is_over: boolean;
  legal_moves: Move[];
}

/** What a move did. Only the fields that apply are there. */
export interface MoveResult {
  state: GameState;
  mover: number;
  dice?: [number, number];
  gains?: Record<string, Hand>; // by seat
  built?: 'trail' | 'village' | 'town';
  at?: number;
  storm?: boolean; // a 7
  owed?: number[];
  discarded?: Record<string, Hand>;
  storm_to?: number;
  victim?: number;
  stolen?: number;
  played?: string;
  taken?: Record<string, number>;
  resource?: number;
  bought?: string;
  bank?: [number, number, number]; // give, how many, get
  offer?: [Hand, Hand];
  answer?: number;
  yes?: boolean;
  traded_with?: number;
  gave?: Hand;
  got?: Hand;
  cancelled?: boolean;
  ended?: number;
}

export interface Helpers {
  best_spots: number[];
  affordable: string[];
}

export const api = gameApi<GameState, Move, MoveResult, Helpers>('saltwind');

/** Same move? (moves are small arrays, sometimes with hands inside) */
export const sameMove = (a: Move | null, b: Move | null) => !!a && !!b && JSON.stringify(a) === JSON.stringify(b);
