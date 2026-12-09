// Piece sets for games with two kinds of counter (Checkers, Four in a Row):
// plain discs in the players' colours, or a pair of emoji.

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

export const piecesByKey = (key: string) => PIECES.find((p) => p.key === key) ?? PIECES[0];
