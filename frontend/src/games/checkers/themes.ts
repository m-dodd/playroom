// Checkers boards and piece sets the player can choose from.

export interface CheckersBoard {
  key: string;
  name: string;
  icon: string;
  page: string; // page background
  light: string; // unused squares
  dark: string; // the squares pieces stand on
  rim: string;
}

export const BOARDS: CheckersBoard[] = [
  { key: 'classic', name: 'Classic', icon: '🏁', page: 'linear-gradient(160deg,#f5e6c8,#e9d3a6)', light: '#f3dfb8', dark: '#9a6136', rim: '#5c3a1e' },
  { key: 'candy', name: 'Candy', icon: '🍬', page: 'linear-gradient(160deg,#ffe3f1,#ffd0e6)', light: '#fff4fa', dark: '#ff8cc6', rim: '#d94f97' },
  { key: 'ocean', name: 'Ocean', icon: '🌊', page: 'linear-gradient(160deg,#d4f1ff,#9fd8f5)', light: '#e8f8ff', dark: '#2b8cc4', rim: '#155a85' },
  { key: 'jungle', name: 'Jungle', icon: '🌴', page: 'linear-gradient(160deg,#e3f7d4,#bfe6a3)', light: '#eefbe2', dark: '#4f9a3c', rim: '#2f6224' },
  { key: 'space', name: 'Outer Space', icon: '🚀', page: 'radial-gradient(circle at 30% 20%,#3a2f6e,#120d2a)', light: '#3b3470', dark: '#1a1440', rim: '#8f7cff' },
];

export interface PieceSet {
  key: string;
  name: string;
  /** null: plain discs in the players' colours; otherwise one emoji per player. */
  faces: [string, string] | null;
}

export const PIECES: PieceSet[] = [
  { key: 'discs', name: 'Discs', faces: null },
  { key: 'pets', name: 'Pets', faces: ['🐶', '🐱'] },
  { key: 'fruit', name: 'Fruit', faces: ['🫐', '🍓'] },
  { key: 'sky', name: 'Sun & Moon', faces: ['🌞', '🌛'] },
  { key: 'bugs', name: 'Bugs', faces: ['🐞', '🐝'] },
];

// Who grabs the captured pieces, picked to suit each board.
export const CAPTURE_CHARACTERS: Record<string, { face: string; word: string; entry: 'run' | 'drop' | 'pop' | 'swoop' }[]> = {
  classic: [{ face: '🦖', word: 'CHOMP!', entry: 'run' }, { face: '🏴‍☠️', word: 'ARRR!', entry: 'swoop' }],
  candy: [{ face: '🦄', word: 'YOINK!', entry: 'run' }, { face: '🐝', word: 'BUZZ!', entry: 'swoop' }],
  ocean: [{ face: '🦈', word: 'CHOMP!', entry: 'pop' }, { face: '🐙', word: 'GRABBED!', entry: 'pop' }],
  jungle: [{ face: '🐊', word: 'SNAP!', entry: 'pop' }, { face: '🦍', word: 'MINE!', entry: 'drop' }],
  space: [{ face: '👽', word: 'ZAPPED!', entry: 'drop' }, { face: '🛸', word: 'BEAMED UP!', entry: 'drop' }],
};

export function randomCaptureCharacter(boardKey: string) {
  const choices = CAPTURE_CHARACTERS[boardKey] ?? CAPTURE_CHARACTERS.classic;
  return choices[Math.floor(Math.random() * choices.length)];
}

export const boardByKey = (key: string) => BOARDS.find((b) => b.key === key) ?? BOARDS[0];
export const piecesByKey = (key: string) => PIECES.find((p) => p.key === key) ?? PIECES[0];
