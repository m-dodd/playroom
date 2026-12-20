// The games on the shelf. Board games also have a backend GameDefinition.
// See docs/ADDING_A_GAME.md.

import type { Component } from 'svelte';
import type { Opponent } from '../shared/opponents';
import type { GameProps, HomeProps } from '../shared/Session.svelte';
import type { StickerBook } from '../shared/stickers.svelte';
import CheckersGame from './checkers/Game.svelte';
import CheckersHome from './checkers/Home.svelte';
import { OPPONENTS as CHECKERS_OPPONENTS, STICKERS as CHECKERS_STICKERS } from './checkers/opponents.svelte';
import DoorsGame from './doors/Game.svelte';
import DoorsHome from './doors/Home.svelte';
import { OPPONENTS as DOORS_OPPONENTS, STICKERS as DOORS_STICKERS } from './doors/opponents.svelte';
import FourGame from './four/Game.svelte';
import FoxGame from './fox/Game.svelte';
import FoxHome from './fox/Home.svelte';
import { OPPONENTS as FOX_OPPONENTS, STICKERS as FOX_STICKERS } from './fox/opponents.svelte';
import PairsGame from './pairs/Game.svelte';
import PairsHome from './pairs/Home.svelte';
import { OPPONENTS as PAIRS_OPPONENTS, STICKERS as PAIRS_STICKERS } from './pairs/opponents.svelte';
import FourHome from './four/Home.svelte';
import { OPPONENTS as FOUR_OPPONENTS, STICKERS as FOUR_STICKERS } from './four/opponents.svelte';
import PocketsGame from './pockets/Game.svelte';
import PocketsHome from './pockets/Home.svelte';
import { OPPONENTS as POCKETS_OPPONENTS, STICKERS as POCKETS_STICKERS } from './pockets/opponents.svelte';
import SparkGame from './spark/Game.svelte';
import SparkHome from './spark/Home.svelte';
import { OPPONENTS as SPARK_OPPONENTS, STICKERS as SPARK_STICKERS } from './spark/opponents.svelte';
import SaltwindGame from './saltwind/Game.svelte';
import SaltwindHome from './saltwind/Home.svelte';
import { OPPONENTS as SALTWIND_OPPONENTS, STICKERS as SALTWIND_STICKERS } from './saltwind/opponents.svelte';
import TypingGame from './typing/Game.svelte';
import TypingHome from './typing/Home.svelte';
import { book as typingBook } from './typing/book.svelte';
import MunchyGame from './munchy/Game.svelte';
import MunchyHome from './munchy/Home.svelte';
import { book as munchyBook } from './munchy/store.svelte';

export type GameBucket = 'strategy' | 'learning' | 'adult';

export const BUCKETS: { key: GameBucket; label: string; icon: string; blurb: string; color: string }[] = [
  {
    key: 'strategy',
    label: 'Strategy',
    icon: '♟️',
    blurb: 'Classic board games against the animal ladder.',
    color: '#ff9b7b',
  },
  {
    key: 'learning',
    label: 'Learning',
    icon: '📚',
    blurb: 'Letters, numbers, memory and typing fun!',
    color: '#9ee09e',
  },
  {
    key: 'adult',
    label: 'Grown-ups',
    icon: '🌟',
    blurb: 'Bigger strategy games for older players.',
    color: '#7cc9f0',
  },
];

export interface ShelfGame {
  key: string; // same as the backend's GameDefinition.key for board games
  title: string;
  icon: string;
  blurb: string;
  color: string; // the card's colour on the shelf
  bucket: GameBucket;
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
    bucket: 'strategy',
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
    bucket: 'strategy',
    Home: CheckersHome,
    Game: CheckersGame,
    opponents: CHECKERS_OPPONENTS,
    stickers: CHECKERS_STICKERS,
  },
  {
    key: 'four',
    title: 'Four in a Row',
    icon: '🔴',
    blurb: 'Drop your discs. Get four in a line, and block theirs!',
    color: '#7bb8ff',
    bucket: 'strategy',
    Home: FourHome,
    Game: FourGame,
    opponents: FOUR_OPPONENTS,
    stickers: FOUR_STICKERS,
  },
  {
    key: 'doors',
    title: 'Number Doors',
    icon: '🚪',
    blurb: 'Roll the dice and open doors that add up. Lowest score wins!',
    color: '#8fd694',
    bucket: 'learning',
    Home: DoorsHome,
    Game: DoorsGame,
    opponents: DOORS_OPPONENTS,
    stickers: DOORS_STICKERS,
  },
  {
    key: 'pairs',
    title: 'Number Pairs',
    icon: '🔢',
    blurb: 'Turn over two cards. Find a sum and its answer!',
    color: '#c9a7ff',
    bucket: 'learning',
    Home: PairsHome,
    Game: PairsGame,
    opponents: PAIRS_OPPONENTS,
    stickers: PAIRS_STICKERS,
  },
  {
    key: 'fox',
    title: 'Fox and Geese',
    icon: '🦊',
    blurb: 'One fox, thirteen geese. Catch them, or trap the fox!',
    color: '#ffa86b',
    bucket: 'strategy',
    Home: FoxHome,
    Game: FoxGame,
    opponents: FOX_OPPONENTS,
    stickers: FOX_STICKERS,
  },
  {
    key: 'munchy',
    title: 'Munchy',
    icon: '🍪',
    blurb: 'Feed Munchy letter and number cookies! Munchy talks, so no reading needed.',
    color: '#c3a6ff',
    bucket: 'learning',
    Home: MunchyHome,
    Game: MunchyGame,
    opponents: [],
    stickers: munchyBook,
  },
  {
    key: 'typing',
    title: 'Typing Garden',
    icon: '🐝',
    blurb: 'Find the keys, grow flowers and earn typing badges!',
    color: '#81dfc3',
    bucket: 'learning',
    Home: TypingHome,
    Game: TypingGame,
    opponents: [],
    stickers: typingBook,
  },
  {
    key: 'saltwind',
    title: 'Saltwind',
    icon: '🏝️',
    blurb: 'Settle an island. Trade, build and race to 10 points!',
    color: '#5ec4e6',
    bucket: 'adult',
    Home: SaltwindHome,
    Game: SaltwindGame,
    opponents: SALTWIND_OPPONENTS,
    stickers: SALTWIND_STICKERS,
  },
  {
    key: 'spark',
    title: 'Spark Valley',
    icon: '💡',
    blurb: 'Run an electric company. Bid for power stations, wire towns, light the valley!',
    color: '#ffd24d',
    bucket: 'adult',
    Home: SparkHome,
    Game: SparkGame,
    opponents: SPARK_OPPONENTS,
    stickers: SPARK_STICKERS,
  },
];
