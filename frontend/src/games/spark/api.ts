// Spark Valley's positions and moves as the server sends them
// (backend: playroom/games/spark_valley/definition.py). The human is seat 0.

import { gameApi } from '../../shared/api';

export type Phase = 'auction' | 'fuel' | 'wiring' | 'over';
// ["pick", n] ["pass"] ["bid", n] ["fold"] ["buy", fuel, count] ["city", town] ["done"]
export type Move = (string | number)[];

export interface Valley {
  names: string[];
  xy: [number, number][];
  lines: [number, number, number][]; // town, town, cost
  regions: number[];
}

export interface SeatSummary {
  towns: number;
  capacity: number; // towns the stations could light at most
  can_light: number; // towns they could light now, with the fuel held
  room: number[]; // fuel each could still store
}

export interface GameState {
  players: number;
  owners: number[][]; // per town: the seats wired into it
  money: number[];
  stations: number[][]; // per seat: station numbers
  fuel: number[][]; // per seat: units of coal, oil, junk, atoms
  market: number[]; // lowest first
  deck: number[];
  stock: number[]; // units in the fuel market
  step: 1 | 2;
  round: number;
  order: number[]; // first place first
  phase: Phase;
  to_move: number;
  done: boolean[];
  sold_any: boolean;
  station: number; // up for bidding, or 0
  bid: number;
  bidder: number;
  ring: number[]; // seats still bidding
  turn_index: number;
  lit: number[]; // towns lit at the last pay day
  winner: number | null;
  // worked out by the server
  seats: SeatSummary[];
  prices: (number | null)[]; // cost of the next unit of each fuel
  slots: number[][]; // price of every market slot, dearest first
  buyable: number[];
  buyable_count: number;
  wiring: Record<string, number>; // town -> what you would pay, when it is your wiring turn
  end_towns: number;
  resupply: number[];
  valley: Valley;
  is_over: boolean;
  legal_moves: Move[];
}

export interface PayDay {
  lit: number[];
  income: number[];
  burned: number[][];
  dropped: number[];
  new_step: boolean;
}

/** What a move did. Only the fields that apply are there. */
export interface MoveResult {
  state: GameState;
  mover: number;
  move: Move;
  picked?: number;
  bid?: number;
  folded?: boolean;
  passed?: boolean;
  fuel?: [number, number, number]; // kind, count, price
  built?: number;
  cost?: number;
  done?: boolean;
  pay_day?: PayDay;
  over?: boolean;
}

export interface Helpers {
  station_net: Record<string, number>; // what each station is worth to you, less its price
  best_station: number | null;
  income: number[];
}

export const api = gameApi<GameState, Move, MoveResult, Helpers>('spark');

/** Same move? (moves are small arrays) */
export const sameMove = (a: Move | null, b: Move | null) => !!a && !!b && JSON.stringify(a) === JSON.stringify(b);
