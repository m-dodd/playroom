export type Lesson = {
  id: string;
  name: string;
  badge: string;
  tip: string;
  hunt?: boolean;
  speed?: boolean;
} & ({ keys: string; words?: never } | { words: string[]; keys?: never });

// A short first visit to the keyboard, then a second pass with finger placement.
// Each new reach gets its own practice before it turns up in a word.
export const lessons: Lesson[] = [
  {
    id: 'first', name: 'First flowers', badge: '🌷', hunt: true,
    tip: 'Use any finger. Look for the yellow key!', keys: 'fjffjj',
  },
  {
    id: 'neighbors', name: 'New neighbors', badge: '🐞', hunt: true,
    tip: 'Find D and K near F and J.', keys: 'dkfjdkkd',
  },
  {
    id: 'explorer', name: 'Key explorer', badge: '🔎', hunt: true,
    tip: 'Look along the middle row.', keys: 'alslsadkfj',
  },
  {
    id: 'bumps', name: 'Bumpy keys', badge: '🐝',
    tip: 'Feel the bumps on F and J with your pointer fingers.', keys: 'ffjjfjffjfjf',
  },
  {
    id: 'middle', name: 'Middle fingers', badge: '🌼',
    tip: 'Rest your middle fingers on D and K.', keys: 'ddkkdfjkkdfj',
  },
  {
    id: 'ring', name: 'Ring fingers', badge: '💍',
    tip: 'Rest your ring fingers on S and L.', keys: 'ssllsdfjklskdl',
  },
  {
    id: 'home', name: 'Home row', badge: '🏡',
    tip: 'Put your pinkies on A and the semicolon (;) key.', keys: 'aa;;asdfjkl;af;j',
  },
  {
    id: 'reach', name: 'A little stretch', badge: '🐛',
    tip: 'Reach in for G and H. Come back to F and J.', keys: 'fgfjhjghfjhgjf',
  },
  {
    id: 'words', name: 'First words', badge: '🍎',
    tip: 'Use a thumb for the space between words.', words: ['dad', 'ask', 'salad', 'flag', 'glass', 'half', 'fall', 'dash'],
  },
  {
    id: 'up', name: 'Reach up', badge: '🦋',
    tip: 'Reach up, then come back home.', keys: 'dedfrfjujkikeiru',
  },
  {
    id: 'sky', name: 'Sky high', badge: '🌤️',
    tip: 'Try the rest of the top row. Come back home each time.', keys: 'aqaswsftfjyjlol;p;',
  },
  {
    id: 'treetop', name: 'Treetop words', badge: '🦉',
    tip: 'Let your fingers rest on the home row between words.', words: ['tree', 'leaf', 'kite', 'rose', 'owl', 'star', 'fish', 'play', 'quiet', 'grass'],
  },
  {
    id: 'down', name: 'Dig down', badge: '🐌',
    tip: 'Curl a finger down, then come back home.', keys: 'dcdfvffbfjnjjmj',
  },
  {
    id: 'alphabet', name: 'All the letters', badge: '🌈',
    tip: 'Find Z and X. Now you know all the letters!', keys: 'azasxszxcvbnm',
  },
  {
    id: 'buzz', name: 'Busy bee', badge: '🍯', speed: true,
    tip: 'Try a steady beat. You can take your time.', words: ['buzz', 'box', 'jump', 'bunny', 'blue', 'bee', 'sun', 'plum', 'rain', 'fox', 'frog', 'zebra', 'bird', 'snail', 'bloom'],
  },
  {
    id: 'garden', name: 'Garden party', badge: '👑', speed: true,
    tip: 'Keep a comfy rhythm. How many words can you grow?', words: ['quick', 'bee', 'fox', 'green', 'jolly', 'flower', 'seed', 'water', 'happy', 'hive', 'daisy', 'pink', 'garden', 'apple', 'tree', 'leaf', 'zippy', 'sunny', 'red', 'sky'],
  },
];

export function makeRound(lesson: Lesson): string {
  if (!lesson.words) return lesson.keys;
  const bag = [...lesson.words];
  const words = [];
  const count = lesson.speed ? 6 : 3;
  for (let i = 0; i < count; i++) {
    words.push(...bag.splice(Math.floor(Math.random() * bag.length), 1));
  }
  return words.join(' ');
}

export const rows = ['qwertyuiop', 'asdfghjkl;', 'zxcvbnm'];
export const fingers = ['pinky', 'ring finger', 'middle finger', 'pointer'];

// From the pinky in toward the pointer on each hand.
const hands = {
  Left: ['qaz', 'wsx', 'edc', 'rfvtgb'],
  Right: ["p;/'", 'ol.', 'ik,', 'ujmyhn'],
};

const shifted: Record<string, string> = { '?': '/', ':': ';', '"': "'" };

/** The key to press: A is the a key, ? is the / key. */
export function baseKey(char: string) {
  return shifted[char] ?? char.toLowerCase();
}

function fingerFor(key: string) {
  for (const [hand, groups] of Object.entries(hands)) {
    const index = groups.findIndex((group) => group.includes(key));
    if (index >= 0) return hand + ' ' + fingers[index];
  }
  return '';
}

/** Which Shift to hold: the one on the other hand. */
export function shiftSide(char: string): 'Left' | 'Right' | null {
  if (!(char in shifted) && char === char.toLowerCase()) return null;
  return fingerFor(baseKey(char)).startsWith('Left') ? 'Right' : 'Left';
}

/** Every finger a character needs, the Shift pinky first. */
export function fingersFor(char: string) {
  const finger = fingerFor(baseKey(char));
  const shift = shiftSide(char);
  return shift ? [shift + ' pinky', finger] : finger ? [finger] : [];
}

export function guide(key: string) {
  if (key === ' ') return 'Either thumb';
  if (!key) return '';
  const [first, second] = fingersFor(key);
  return second ? `${first} on Shift + ${second.toLowerCase()}` : first ?? '';
}

/** What to call a key out loud: Shift + A, Space, ?. */
export function keyName(char: string) {
  if (char === ' ') return 'Space';
  return shiftSide(char) ? 'Shift + ' + char.toUpperCase() : char?.toUpperCase();
}

// Time between the first and last correct keys. Pauses are excluded by the caller.
export function wordsPerMinute(length: number, elapsedMs: number) {
  return elapsedMs > 0 ? Math.round(((length - 1) / 5) * 60000 / elapsedMs) : 0;
}
