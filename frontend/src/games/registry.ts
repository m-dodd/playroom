// The games on the shelf. To add a game, add an entry here (and its backend
// GameDefinition in backend/src/playroom/games/). See docs/ADDING_A_GAME.md.

import type { Component } from 'svelte';
import type { Opponent } from '../shared/opponents';
import type { GameProps, HomeProps } from '../shared/Session.svelte';
import type { StickerBook } from '../shared/stickers.svelte';
import CheckersGame from './checkers/Game.svelte';
import CheckersHome from './checkers/Home.svelte';
import { OPPONENTS as CHECKERS_OPPONENTS, STICKERS as CHECKERS_STICKERS } from './checkers/opponents.svelte';
import PocketsGame from './pockets/Game.svelte';
import PocketsHome from './pockets/Home.svelte';
import { OPPONENTS as POCKETS_OPPONENTS, STICKERS as POCKETS_STICKERS } from './pockets/opponents.svelte';

export interface ShelfGame {
  key: string; // same as the backend's GameDefinition.key
  title: string;
  icon: string;
  blurb: string;
  color: string; // the card's colour on the shelf
  Home: Component<HomeProps>;
  Game: Component<GameProps>;
  opponents: Opponent[]; // for the players page
  stickers: StickerBook;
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
    opponents: POCKETS_OPPONENTS,
    stickers: POCKETS_STICKERS,
  },
  {
    key: 'checkers',
    title: 'Checkers',
    icon: '👑',
    blurb: 'Jump the other pieces and race to get a king!',
    color: '#ff7b7b',
    Home: CheckersHome,
    Game: CheckersGame,
    opponents: CHECKERS_OPPONENTS,
    stickers: CHECKERS_STICKERS,
  },
];
