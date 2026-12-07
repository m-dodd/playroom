// Boards, rocks and computer opponents the player can choose from.

export interface BoardTheme {
  key: string;
  name: string;
  icon: string;
  page: string; // page background
  board: string; // board background
  rim: string; // board edge colour
  pocket: string; // pocket background
  store: string; // store background
  ink: string; // text on the board
  glow: string; // highlight for playable pockets
}

export const BOARDS: BoardTheme[] = [
  {
    key: 'wood', name: 'Classic Wood', icon: '🪵',
    page: 'linear-gradient(160deg,#f6e7cf,#e9cfa6)',
    board: 'linear-gradient(180deg,#b5763d,#8a5427)', rim: '#5e3714',
    pocket: 'radial-gradient(circle at 50% 40%,#5f3815,#7c4b22 70%)', store: 'radial-gradient(ellipse at 50% 40%,#5f3815,#7c4b22 80%)',
    ink: '#fff5e6', glow: '#ffd36b',
  },
  {
    key: 'ocean', name: 'Ocean', icon: '🌊',
    page: 'linear-gradient(160deg,#c9f1ff,#7fd3f5)',
    board: 'linear-gradient(180deg,#1b8fd1,#0b5c99)', rim: '#073e6b',
    pocket: 'radial-gradient(circle at 50% 35%,#05345c,#0d6aa8 75%)', store: 'radial-gradient(ellipse at 50% 35%,#05345c,#0d6aa8 80%)',
    ink: '#e8fbff', glow: '#7ff7ff',
  },
  {
    key: 'candy', name: 'Candy Shop', icon: '🍭',
    page: 'linear-gradient(160deg,#ffe3f1,#ffd0e6)',
    board: 'linear-gradient(180deg,#ff8cc6,#f45fa6)', rim: '#c23c80',
    pocket: 'radial-gradient(circle at 50% 35%,#fff0f7,#ffd1e8 75%)', store: 'radial-gradient(ellipse at 50% 35%,#fff0f7,#ffd1e8 80%)',
    ink: '#7a1446', glow: '#9cffde',
  },
  {
    key: 'space', name: 'Outer Space', icon: '🚀',
    page: 'radial-gradient(circle at 20% 20%,#3b2c74,#0d0b23 70%)',
    board: 'linear-gradient(180deg,#2a2360,#151238)', rim: '#6c5ce7',
    pocket: 'radial-gradient(circle at 50% 35%,#05041a,#1f1a4d 80%)', store: 'radial-gradient(ellipse at 50% 35%,#05041a,#1f1a4d 85%)',
    ink: '#e9e4ff', glow: '#b9a8ff',
  },
  {
    key: 'jungle', name: 'Jungle', icon: '🌴',
    page: 'linear-gradient(160deg,#d8f5c4,#a7dd84)',
    board: 'linear-gradient(180deg,#3e9b45,#22702b)', rim: '#164d1c',
    pocket: 'radial-gradient(circle at 50% 35%,#103d14,#2a7a31 80%)', store: 'radial-gradient(ellipse at 50% 35%,#103d14,#2a7a31 85%)',
    ink: '#f1ffe8', glow: '#ffe66b',
  },
  {
    key: 'snow', name: 'Snow Day', icon: '⛄',
    page: 'linear-gradient(160deg,#f4fbff,#d6ecfa)',
    board: 'linear-gradient(180deg,#e9f6ff,#bfe0f5)', rim: '#8bbbd9',
    pocket: 'radial-gradient(circle at 50% 35%,#a9cfe8,#e2f2fc 80%)', store: 'radial-gradient(ellipse at 50% 35%,#a9cfe8,#e2f2fc 85%)',
    ink: '#24577a', glow: '#55b6ff',
  },
  {
    key: 'sunset', name: 'Sunset', icon: '🌅',
    page: 'linear-gradient(160deg,#ffe0b8,#ffb199)',
    board: 'linear-gradient(180deg,#ff9a56,#e05a6c)', rim: '#9c3355',
    pocket: 'radial-gradient(circle at 50% 35%,#7a2546,#c94a5c 80%)', store: 'radial-gradient(ellipse at 50% 35%,#7a2546,#c94a5c 85%)',
    ink: '#fff3e3', glow: '#fff07a',
  },
  {
    key: 'rainbow', name: 'Rainbow', icon: '🌈',
    page: 'linear-gradient(160deg,#fff7d6,#e6f0ff)',
    board: 'linear-gradient(90deg,#ff8a8a,#ffc86b,#fff27a,#8ef0a0,#7cc8ff,#c39bff)', rim: '#9a6bd8',
    pocket: 'radial-gradient(circle at 50% 35%,#ffffff,#f1eaff 80%)', store: 'radial-gradient(ellipse at 50% 35%,#ffffff,#f1eaff 85%)',
    ink: '#5b2f91', glow: '#ff5fb7',
  },
];

export type RockStyle = 'marble' | 'pebble' | 'gem' | 'emoji';

export interface RockSet {
  key: string;
  name: string;
  style: RockStyle;
  colors: string[]; // fill colours, or emoji when style is 'emoji'
}

export const ROCKS: RockSet[] = [
  { key: 'marbles', name: 'Marbles', style: 'marble', colors: ['#ff4d6d', '#ffb703', '#3a86ff', '#06d6a0', '#8338ec', '#fb5607'] },
  { key: 'pebbles', name: 'Pebbles', style: 'pebble', colors: ['#9a8c7e', '#cfc3b5', '#6f6458', '#b3a493', '#e3d9cc', '#857565'] },
  { key: 'gems', name: 'Gems', style: 'gem', colors: ['#e0115f', '#0f52ba', '#50c878', '#9966cc', '#ffc000', '#40e0d0'] },
  { key: 'shells', name: 'Shells', style: 'emoji', colors: ['🐚', '🐚', '🦪', '🐚'] },
  { key: 'candy', name: 'Candy', style: 'emoji', colors: ['🍬', '🍭', '🍬', '🍫', '🍩'] },
  { key: 'stars', name: 'Stars', style: 'emoji', colors: ['⭐', '🌟', '⭐', '✨'] },
  { key: 'fruit', name: 'Fruit', style: 'emoji', colors: ['🍓', '🍊', '🍇', '🍋', '🍒', '🫐'] },
  { key: 'hearts', name: 'Hearts', style: 'emoji', colors: ['💖', '💜', '💙', '💚', '💛', '🧡'] },
  { key: 'bugs', name: 'Bugs', style: 'emoji', colors: ['🐞', '🐝', '🦋', '🐛'] },
  { key: 'flowers', name: 'Flowers', style: 'emoji', colors: ['🌸', '🌼', '🌺', '🌷', '🌻'] },
];

export interface Opponent {
  level: string; // the backend's level key (agents.LEVELS)
  name: string;
  face: string;
  blurb: string;
  sticker: string; // name of the sticker for beating them
}

// Weakest first. Each one wins about 60-80% against the one before it, so a
// child can climb one small step at a time (backend: pockets-ladder).
export const OPPONENTS: Opponent[] = [
  { level: 'chick', name: 'Chick', face: '🐣', blurb: 'Picks any pocket.', sticker: 'Chick Champ' },
  { level: 'bunny', name: 'Bunny', face: '🐰', blurb: 'Just learning. Makes lots of mistakes.', sticker: 'Bunny Beater' },
  { level: 'turtle', name: 'Turtle', face: '🐢', blurb: 'Always takes a free turn.', sticker: 'Turtle Topper' },
  { level: 'kitty', name: 'Kitty', face: '🐱', blurb: 'Takes free turns and loves to steal.', sticker: 'Cat Catcher' },
  { level: 'puppy', name: 'Puppy', face: '🐶', blurb: 'Steals, and guards its own rocks too.', sticker: 'Top Dog' },
  { level: 'fox', name: 'Fox', face: '🦊', blurb: 'Has played 30,000 games.', sticker: 'Fox Outfoxer' },
  { level: 'owl', name: 'Owl', face: '🦉', blurb: 'Thinks 2 moves ahead.', sticker: 'Wise Owl' },
  { level: 'lion', name: 'Lion', face: '🦁', blurb: 'Thinks 4 moves ahead.', sticker: 'Lion Tamer' },
  { level: 'dragon', name: 'Dragon', face: '🐉', blurb: 'Thinks very far ahead. Good luck!', sticker: 'Dragon Slayer' },
];

/** Level keys from before the ladder had nine steps, mapped to the opponent of the same strength. */
export const OLD_LEVELS: Record<string, string> = { easy: 'bunny', medium: 'fox', hard: 'lion', perfect: 'dragon' };

/** The opponent after this one, or null after the Dragon. */
export function nextOpponent(level: string): Opponent | null {
  const index = OPPONENTS.findIndex((o) => o.level === level);
  return index >= 0 && index < OPPONENTS.length - 1 ? OPPONENTS[index + 1] : null;
}

/** Each player's colour: bottom row (player 0) blue, top row (player 1) pink. */
export const PLAYER_COLORS = ['#2f7bff', '#ff4f9a'] as const;

/**
 * How a steal character gets to the pocket it robs:
 *   run    dashes in from the side, hopping
 *   drop   falls from the sky and bounces
 *   pop    bursts up out of the pocket itself
 *   swoop  dives in on a curve from high up
 */
export type StealEntry = 'run' | 'drop' | 'pop' | 'swoop';

export interface StealCharacter {
  face: string;
  word: string;
  entry: StealEntry;
}

// Who comes to grab the rocks on a steal, picked to suit each board.
const STEAL_CHARACTERS: Record<string, StealCharacter[]> = {
  wood: [
    { face: '🦖', word: 'CHOMP!', entry: 'run' },
    { face: '🏴‍☠️', word: 'ARRR!', entry: 'swoop' },
    { face: '🦝', word: 'SWIPED!', entry: 'run' },
    { face: '🐿️', word: 'NUTS!', entry: 'drop' },
    { face: '🐻', word: 'NOM NOM!', entry: 'run' },
  ],
  ocean: [
    { face: '🦈', word: 'CHOMP!', entry: 'pop' },
    { face: '🏴‍☠️', word: 'ARRR!', entry: 'swoop' },
    { face: '🐙', word: 'GRABBED!', entry: 'pop' },
    { face: '🐳', word: 'SPLOOSH!', entry: 'pop' },
    { face: '🦀', word: 'PINCH!', entry: 'run' },
  ],
  candy: [
    { face: '🦄', word: 'YOINK!', entry: 'run' },
    { face: '🐻', word: 'NOM NOM!', entry: 'run' },
    { face: '🦖', word: 'CHOMP!', entry: 'run' },
    { face: '🐝', word: 'BUZZ!', entry: 'swoop' },
    { face: '🐭', word: 'SQUEAK!', entry: 'pop' },
  ],
  space: [
    { face: '👽', word: 'ZAPPED!', entry: 'drop' },
    { face: '🛸', word: 'BEAMED UP!', entry: 'drop' },
    { face: '🤖', word: "GOT 'EM!", entry: 'run' },
    { face: '☄️', word: 'KABOOM!', entry: 'swoop' },
    { face: '🐙', word: 'BLORP!', entry: 'pop' },
  ],
  jungle: [
    { face: '🦖', word: 'CHOMP!', entry: 'run' },
    { face: '🐊', word: 'SNAP!', entry: 'pop' },
    { face: '🦍', word: 'MINE!', entry: 'drop' },
    { face: '🐍', word: 'HISSS!', entry: 'pop' },
    { face: '🐒', word: 'OOH OOH!', entry: 'swoop' },
  ],
  snow: [
    { face: '🐻‍❄️', word: 'GOBBLE!', entry: 'run' },
    { face: '🐧', word: 'SLIDE-SNATCH!', entry: 'run' },
    { face: '🦭', word: 'SPLASH!', entry: 'pop' },
    { face: '⛄', word: 'BRRR!', entry: 'drop' },
    { face: '🦉', word: 'HOOT!', entry: 'swoop' },
  ],
  sunset: [
    { face: '🐉', word: 'WHOOSH!', entry: 'swoop' },
    { face: '🦅', word: 'SWOOP!', entry: 'swoop' },
    { face: '🏴‍☠️', word: 'ARRR!', entry: 'swoop' },
    { face: '🦂', word: 'PINCH!', entry: 'run' },
    { face: '🐫', word: 'HUMPH!', entry: 'run' },
  ],
  rainbow: [
    { face: '🦄', word: 'YOINK!', entry: 'run' },
    { face: '🐉', word: 'ROAR!', entry: 'swoop' },
    { face: '🧚', word: 'POOF!', entry: 'drop' },
    { face: '🦋', word: 'FLUTTER!', entry: 'swoop' },
    { face: '🐸', word: 'RIBBIT!', entry: 'pop' },
  ],
};

export function randomStealCharacter(boardKey: string): StealCharacter {
  const choices = STEAL_CHARACTERS[boardKey] ?? STEAL_CHARACTERS.wood;
  return choices[Math.floor(Math.random() * choices.length)];
}

// What the computer opponent says when things happen.
export const REACTIONS = {
  theySteal: ['Yum! 😋', 'Mine now! 😜', 'Hee hee! 🤭'],
  youSteal: ['Hey!! 😱', 'Oh no! 😵', 'My rocks! 😭'],
  youFreeTurn: ['Ooh, nice! 😮', 'Sneaky! 🤨', 'Wow! 😲'],
  theyFreeTurn: ['Again! 😎', 'One more go! 🤩'],
};

export function randomLine(lines: string[]): string {
  return lines[Math.floor(Math.random() * lines.length)];
}

export const boardByKey =(key: string) => BOARDS.find((b) => b.key === key) ?? BOARDS[0];
export const rocksByKey = (key: string) => ROCKS.find((r) => r.key === key) ?? ROCKS[0];
export const opponentByLevel = (level: string) => OPPONENTS.find((o) => o.level === level) ?? OPPONENTS[0];
