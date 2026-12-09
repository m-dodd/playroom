// Four in a Row frames the player can choose from.

export interface FourBoard {
  key: string;
  name: string;
  icon: string;
  page: string; // page background
  frame: string; // the upright board
  rim: string;
  hole: string; // an empty cell
}

export const BOARDS: FourBoard[] = [
  { key: 'classic', name: 'Classic', icon: '🔵', page: 'linear-gradient(160deg,#e3f0ff,#bcd8f7)', frame: '#2f6fd6', rim: '#1d4a99', hole: '#eaf3ff' },
  { key: 'candy', name: 'Candy', icon: '🍭', page: 'linear-gradient(160deg,#ffe3f1,#ffd0e6)', frame: '#ff7fbf', rim: '#d94f97', hole: '#fff4fa' },
  { key: 'jungle', name: 'Jungle', icon: '🌴', page: 'linear-gradient(160deg,#e3f7d4,#bfe6a3)', frame: '#4f9a3c', rim: '#2f6224', hole: '#eefbe2' },
  { key: 'sunset', name: 'Sunset', icon: '🌅', page: 'linear-gradient(160deg,#ffe7c4,#ffc59a)', frame: '#f08a3c', rim: '#b85a1c', hole: '#fff3e4' },
  { key: 'space', name: 'Outer Space', icon: '🚀', page: 'radial-gradient(circle at 30% 20%,#3a2f6e,#120d2a)', frame: '#3b3470', rim: '#8f7cff', hole: '#1a1440' },
];

export const boardByKey = (key: string) => BOARDS.find((b) => b.key === key) ?? BOARDS[0];
