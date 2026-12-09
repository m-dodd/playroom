// What the doors look like, and what hides behind them.

export interface DoorsTheme {
  key: string;
  name: string;
  icon: string;
  page: string; // page background
  door: string; // a closed door
  frame: string; // the wall the doors are in
  behind: string; // the space behind an open door
  surprises: string[]; // one per door, 1-9
}

export const THEMES: DoorsTheme[] = [
  { key: 'farm', name: 'Farm', icon: '🐮', page: 'linear-gradient(160deg,#fff3d6,#f3d9a4)', door: '#d9534f', frame: '#8b5a2b', behind: '#fff7e0', surprises: ['🐮', '🐷', '🐔', '🐑', '🐴', '🐰', '🦆', '🐐', '🐶'] },
  { key: 'treats', name: 'Sweet Shop', icon: '🧁', page: 'linear-gradient(160deg,#ffe3f1,#ffd0e6)', door: '#ff7fbf', frame: '#b8467f', behind: '#fff4fa', surprises: ['🍩', '🍪', '🧁', '🍭', '🍫', '🍦', '🍰', '🍬', '🥨'] },
  { key: 'sea', name: 'Under the Sea', icon: '🐠', page: 'linear-gradient(160deg,#d4f1ff,#9fd8f5)', door: '#2b8cc4', frame: '#155a85', behind: '#e8f8ff', surprises: ['🐠', '🐙', '🦀', '🐳', '🐬', '🦑', '🐡', '🐢', '🦭'] },
  { key: 'jungle', name: 'Jungle', icon: '🐒', page: 'linear-gradient(160deg,#e3f7d4,#bfe6a3)', door: '#4f9a3c', frame: '#2f6224', behind: '#eefbe2', surprises: ['🐒', '🦜', '🐯', '🐘', '🦒', '🐍', '🦓', '🐊', '🦋'] },
  { key: 'space', name: 'Outer Space', icon: '🚀', page: 'radial-gradient(circle at 30% 20%,#3a2f6e,#120d2a)', door: '#6a5acd', frame: '#2a2160', behind: '#120d2a', surprises: ['🪐', '⭐', '🌙', '☄️', '👽', '🚀', '🛸', '🌍', '🌟'] },
];

export const themeByKey = (key: string) => THEMES.find((t) => t.key === key) ?? THEMES[0];
