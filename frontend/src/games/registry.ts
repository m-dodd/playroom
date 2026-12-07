// The games on the shelf. To add a game, add an entry here (and its backend
// GameDefinition in backend/src/playroom/games/). See docs/ADDING_A_GAME.md.

import type { Component } from 'svelte';
import type { GameProps, HomeProps } from '../shared/Session.svelte';
import CheckersGame from './checkers/Game.svelte';
import CheckersHome from './checkers/Home.svelte';
import PocketsGame from './pockets/Game.svelte';
import PocketsHome from './pockets/Home.svelte';

export interface ShelfGame {
  key: string; // same as the backend's GameDefinition.key
  title: string;
  icon: string;
  blurb: string;
  color: string; // the card's colour on the shelf
  Home: Component<HomeProps>;
  Game: Component<GameProps>;
}

export const GAMES: ShelfGame[] = [
  {
    key: 'pockets',
    title: 'Pockets',
    icon: '🪨',
    blurb: 'Sow your rocks around the board. Free turns, sneaky steals!',
    color: '#f4b860',
    Home: PocketsHome,
    Game: PocketsGame,
  },
  {
    key: 'checkers',
    title: 'Checkers',
    icon: '👑',
    blurb: 'Jump the other pieces and race to get a king!',
    color: '#ff7b7b',
    Home: CheckersHome,
    Game: CheckersGame,
  },
];
