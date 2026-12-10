// Number Pairs positions, moves and results as the server sends them
// (backend: games/number_pairs/definition.py). Calls go through the shared client.

import { gameApi } from '../../shared/api';

export interface Card {
  answer: number; // a question and its answer share this
  label: string; // what is printed: "3 + 4", "7", or "dots:4" (drawn as dots)
  question: boolean;
}

export interface GameState {
  cards: Card[]; // every card, face down ones too: never draw a face-down card's label
  owner: number[]; // who took each card: -1 = still on the table
  up: number[]; // the card turned over this turn, if any
  to_move: 0 | 1;
  flips: number;
  last_seen: number[]; // the flip when each card was last face up, -1 = never
  scores: [number, number]; // pairs each
  is_over: boolean;
  winner: 0 | 1 | -1 | null;
  legal_moves: Move[];
}

/** The card to turn over (its place on the table). */
export type Move = number;

export interface MoveResult {
  state: GameState;
  card: number;
  first: boolean; // the first card of the turn: it stays up
  matched: boolean; // the turn's two cards are a pair
  pair: number[]; // the turn's two cards (second card only)
  seen_before: boolean; // someone had turned this card over before
}

export interface Helpers {
  seen: number[]; // face-down cards someone has turned over before
}

export const api = gameApi<GameState, Move, MoveResult, Helpers>('pairs');
