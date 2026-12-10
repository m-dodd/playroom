// What the backs of the cards look like.

export interface PairsTheme {
  key: string;
  name: string;
  page: string; // page background
  back: string; // the back of a card
  pattern: string; // the picture on the back
  face: string; // the front of an answer card
  question: string; // the front of a question card
  ink: string; // the writing on the front
}

export const THEMES: PairsTheme[] = [
  { key: 'stars', name: 'Starry', page: 'linear-gradient(160deg,#efe8ff,#d9ccff)', back: 'linear-gradient(135deg,#7b5cff,#4b2fc9)', pattern: '⭐', face: '#ffffff', question: '#fff4c7', ink: '#3d2a5c' },
  { key: 'ocean', name: 'Ocean', page: 'linear-gradient(160deg,#d4f1ff,#9fd8f5)', back: 'linear-gradient(135deg,#2b9fd8,#155a85)', pattern: '🐠', face: '#ffffff', question: '#e2f7ff', ink: '#0d3b5c' },
  { key: 'candy', name: 'Candy', page: 'linear-gradient(160deg,#ffe3f1,#ffd0e6)', back: 'linear-gradient(135deg,#ff8cc6,#d14d93)', pattern: '🍭', face: '#ffffff', question: '#fff0f8', ink: '#6b1f47' },
  { key: 'forest', name: 'Forest', page: 'linear-gradient(160deg,#e3f7d4,#bfe6a3)', back: 'linear-gradient(135deg,#5aae45,#2f6224)', pattern: '🌲', face: '#ffffff', question: '#f1fbe6', ink: '#24451b' },
  { key: 'space', name: 'Space', page: 'radial-gradient(circle at 30% 20%,#3a2f6e,#120d2a)', back: 'linear-gradient(135deg,#3a2f8e,#1a1450)', pattern: '🚀', face: '#ffffff', question: '#efeaff', ink: '#221a4d' },
];

export const themeByKey = (key: string) => THEMES.find((t) => t.key === key) ?? THEMES[0];
