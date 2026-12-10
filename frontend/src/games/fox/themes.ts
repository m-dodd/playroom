// Who hunts whom, and where: the same game with different animals.

export interface FoxTheme {
  key: string;
  name: string;
  hunter: string; // the fox
  flock: string; // a goose
  page: string; // page background
  ground: string; // the board
  line: string; // the lines between points
}

export const THEMES: FoxTheme[] = [
  { key: 'farm', name: 'Fox & Geese', hunter: '🦊', flock: '🪿', page: 'linear-gradient(160deg,#fff3d6,#f3d9a4)', ground: 'radial-gradient(circle at 50% 40%,#b8e08a,#7fb85a)', line: '#4f7a33' },
  { key: 'snow', name: 'Wolf & Sheep', hunter: '🐺', flock: '🐑', page: 'linear-gradient(160deg,#eef6ff,#cfe3f5)', ground: 'radial-gradient(circle at 50% 40%,#ffffff,#d5e6f5)', line: '#7c9bbd' },
  { key: 'kitchen', name: 'Cat & Mice', hunter: '🐱', flock: '🐭', page: 'linear-gradient(160deg,#ffe9e3,#ffd0c4)', ground: 'radial-gradient(circle at 50% 40%,#f7d9b0,#e0b57d)', line: '#9a6a36' },
  { key: 'sea', name: 'Shark & Fish', hunter: '🦈', flock: '🐟', page: 'linear-gradient(160deg,#d4f1ff,#9fd8f5)', ground: 'radial-gradient(circle at 50% 40%,#7fd0f0,#2b8cc4)', line: '#155a85' },
  { key: 'dino', name: 'Dino & Eggs', hunter: '🦖', flock: '🥚', page: 'linear-gradient(160deg,#f1f7d4,#dbe8a3)', ground: 'radial-gradient(circle at 50% 40%,#e8d6a8,#c9a66b)', line: '#7a5a2b' },
];

export const themeByKey = (key: string) => THEMES.find((t) => t.key === key) ?? THEMES[0];
