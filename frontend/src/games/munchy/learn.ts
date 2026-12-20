// What Munchy teaches, and how it decides what comes next. Pure functions, so
// they can be tested without a browser.
//
// Every item has a score from 0 to 5: +1 for a right answer on the first try,
// -1 for a miss. Picture associations have their own scores, so trouble with
// "what starts with" never costs a letter or locks a word again.

export type Track = 'letters' | 'numbers' | 'words';
export const KNOWN = 4;
export const LETTER_KNOWN = 3;
const MAX = 5;
// New items arrive while fewer than SHAKY items are still shaky (score under
// 2), up to BUSY being learned at once, so a quick learner gets new letters
// every snack time and a struggling one gets time to practise.
const SHAKY = 3;
const BUSY = 5;
export const ROUND = { letters: 8, numbers: 8, words: 4 };

export interface Progress {
  // 'U:A' big letter, 'L:a' little letter, 'P:A' apple starts with A,
  // 'N:7' number, 'W:cat' word.
  skills: Record<string, number>;
  rounds: number;
  hat: number | null;
  seen?: number; // the last level Munchy has said welcome to
}

export const freshProgress = (): Progress => ({ skills: {}, rounds: 0, hat: null });

// A picture for each letter: a word that starts with it (X ends box).
export const PICTURES: Record<string, [string, string]> = {
  A: ['apple', '🍎'], B: ['bear', '🐻'], C: ['cat', '🐱'], D: ['dog', '🐶'], E: ['egg', '🥚'],
  F: ['fish', '🐟'], G: ['grapes', '🍇'], H: ['hat', '🎩'], I: ['ice cream', '🍦'], J: ['juice', '🧃'],
  K: ['key', '🔑'], L: ['lion', '🦁'], M: ['moon', '🌙'], N: ['nose', '👃'], O: ['octopus', '🐙'],
  P: ['pig', '🐷'], Q: ['queen', '👸'], R: ['rabbit', '🐰'], S: ['sun', '☀️'], T: ['tiger', '🐯'],
  U: ['umbrella', '☂️'], V: ['volcano', '🌋'], W: ['whale', '🐳'], X: ['box', '📦'], Y: ['yarn', '🧶'],
  Z: ['zebra', '🦓'],
};

// The usual first-letters order (S A T P I N...) teaches early words quickly.
export const ORDER = 'SATPINMDGOCKEURHBFLJVWXYZQ';
export const NUMBERS = [1, 2, 3, 4, 5, 0, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20];

// Short words with a picture, easiest first.
export const WORDS: [string, string][] = [
  ['ant', '🐜'], ['pan', '🍳'], ['pin', '📌'], ['nap', '😴'], ['tap', '🚰'], ['map', '🗺️'], ['pig', '🐷'],
  ['dog', '🐶'], ['cat', '🐱'], ['sun', '☀️'], ['hat', '🎩'], ['bed', '🛏️'], ['bus', '🚌'], ['cup', '🥤'],
  ['fox', '🦊'], ['bat', '🦇'], ['hen', '🐔'], ['box', '📦'], ['van', '🚐'], ['web', '🕸️'], ['bug', '🐛'],
  ['egg', '🥚'], ['net', '🥅'], ['rat', '🐀'], ['jet', '✈️'], ['leg', '🦵'], ['lip', '👄'], ['zip', '🤐'],
  ['hug', '🤗'], ['tub', '🛁'], ['can', '🥫'], ['ram', '🐏'], ['cow', '🐄'], ['owl', '🦉'], ['bee', '🐝'],
  ['car', '🚗'], ['nut', '🥜'], ['kid', '🧒'], ['fish', '🐟'], ['frog', '🐸'], ['duck', '🦆'], ['star', '⭐'],
  ['ship', '🚢'], ['cake', '🎂'], ['milk', '🥛'], ['bell', '🔔'], ['moon', '🌙'], ['tree', '🌳'], ['ball', '⚽'],
  ['book', '📖'], ['sock', '🧦'], ['drum', '🥁'], ['bird', '🐦'], ['crab', '🦀'], ['king', '🤴'], ['ring', '💍'],
];

// Things to count on the ten frame, and what to call them.
export const COUNTABLES: [string, string][] = [
  ['🦆', 'ducks'], ['🍓', 'strawberries'], ['⭐', 'stars'], ['🐞', 'ladybugs'], ['🍪', 'cookies'],
  ['🎈', 'balloons'], ['🐟', 'fish'], ['🌸', 'flowers'], ['🚗', 'cars'], ['🍎', 'apples'],
];

// Look-alikes stay apart until the target is fairly well known.
const LOOKALIKES = ['MW', 'EF', 'OQ', 'PR', 'bd', 'pq', 'bp', 'dq', 'nu', 'mn', 'ij', 'NZ', '69', '17', '25'];

const lookalike = (a: string, b: string) => LOOKALIKES.some(pair => pair.includes(a) && pair.includes(b));
export const valueOf = (item: string) => item.slice(2);
export const score = (p: Progress, item: string) => p.skills[item] ?? -1;
export const isKnown = (p: Progress, item: string) =>
  score(p, item) >= (/^[ULP]:/.test(item) ? LETTER_KNOWN : KNOWN);

/** The child's name first (they love finding their letters), then the usual order. */
export function letterOrder(name: string) {
  return [...new Set([...name.toUpperCase().replace(/[^A-Z]/g, ''), ...ORDER])];
}

export function summary(p: Progress) {
  const count = (prefix: string, known: boolean) => Object.keys(p.skills)
    .filter(item => item.startsWith(prefix) && (!known || isKnown(p, item))).length;
  return {
    upper: count('U:', true), upperLearning: count('U:', false) - count('U:', true),
    lower: count('L:', true), lowerLearning: count('L:', false) - count('L:', true),
    pictures: count('P:', true), picturesLearning: count('P:', false) - count('P:', true),
    numbers: count('N:', true), numbersLearning: count('N:', false) - count('N:', true),
    words: count('W:', true), wordsLearning: count('W:', false) - count('W:', true),
  };
}

/** Words he can build: every letter already known as a big letter. */
export function readyWords(p: Progress) {
  return WORDS.filter(([word]) => [...word].every(letter => isKnown(p, 'U:' + letter.toUpperCase())));
}

export const wordsOpen = (p: Progress) => readyWords(p).length >= 3;

/** The next item to meet on a track, or null when there is nothing new. */
export function nextItem(track: Track, p: Progress, name: string, taken: string[] = []): string | null {
  const fresh = (item: string) => !(item in p.skills) && !taken.includes(item);
  if (track === 'numbers') return NUMBERS.map(n => 'N:' + n).find(fresh) ?? null;
  if (track === 'words') return readyWords(p).map(([word]) => 'W:' + word).find(fresh) ?? null;
  const order = letterOrder(name);
  const upper = order.map(letter => 'U:' + letter).find(fresh) ?? null;
  // Little letters start once eight big ones are known, one known big letter at a time.
  const knownUpper = order.filter(letter => isKnown(p, 'U:' + letter));
  const lower = knownUpper.length >= 8 ? knownUpper.map(letter => 'L:' + letter.toLowerCase()).find(fresh) ?? null : null;
  const lowerStarted = [...Object.keys(p.skills), ...taken].filter(item => item.startsWith('L:')).length;
  // Space out lowercase introductions. The first eight capitals shouldn't
  // trigger a backlog of familiar letters all at once.
  if (lower && (!upper || lowerStarted < Math.floor((knownUpper.length - 5) / 3))) return lower;
  return upper ?? lower;
}

export interface Question {
  kind: 'meet' | 'find' | 'starts' | 'count' | 'spell' | 'all';
  item: string;
  choices: string[]; // values on the treats; for spell, the letter tiles; for all, several right ones
}

function pickWeighted<T>(list: T[], weight: (item: T) => number, rand: () => number) {
  const total = list.reduce((sum, item) => sum + weight(item), 0);
  let roll = rand() * total;
  for (const item of list) {
    roll -= weight(item);
    if (roll < 0) return item;
  }
  return list[list.length - 1];
}

function shuffle<T>(list: T[], rand: () => number) {
  const copy = [...list];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

/** Two treats while new, up to four after repeated successes. */
export function choiceCount(itemScore: number) {
  return itemScore <= 1 ? 2 : itemScore <= 3 ? 3 : 4;
}

function choicesFor(p: Progress, item: string, rand: () => number, kind: Question['kind']) {
  const prefix = item.slice(0, 2);
  const answer = valueOf(item);
  const count = kind === 'meet' ? 1 : choiceCount(score(p, item));
  const everything = prefix === 'N:' ? NUMBERS.map(String)
    : prefix === 'L:' ? [...'abcdefghijklmnopqrstuvwxyz'] : [...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'];
  const allowed = everything.filter(value => value !== answer && (score(p, item) >= 3 || !lookalike(value, answer)));
  // Mix in other things he is learning, so he learns to tell them apart.
  const met = shuffle(allowed.filter(value => (prefix + value) in p.skills), rand);
  const others = shuffle(allowed.filter(value => !((prefix + value) in p.skills)), rand);
  return shuffle([answer, ...[...met, ...others].slice(0, count - 1)], rand);
}

// One short picture turn per snack time. Work on a few associations at a
// time, with extra chances to revisit a miss. X is the end of "box".
function pictureQuestion(p: Progress, letters: string[], rand: () => number): Question | null {
  const known = letters.filter(item => item.startsWith('U:') && isKnown(p, item)).map(valueOf);
  const others = (answer: string) => known.filter(letter => letter !== answer &&
    !lookalike(letter, answer) && !['CK', 'GJ'].some(pair => pair.includes(letter) && pair.includes(answer)));
  const eligible = known.filter(letter => letter !== 'X' && others(letter).length);
  if (!eligible.length) return null;
  const learning = eligible.filter(letter => !isKnown(p, 'P:' + letter)).slice(0, 3);
  const answer = pickWeighted(learning.length ? learning : eligible,
    letter => score(p, 'P:' + letter) === 0 ? 2 : 1, rand);
  const item = 'P:' + answer;
  const distractors = shuffle(others(answer), rand).slice(0, choiceCount(score(p, item)) - 1);
  return { kind: 'starts', item, choices: shuffle([answer, ...distractors], rand) };
}

/** "Find every A!": six treats, two or three of them right, the rest known look-different ones. */
function gatherTiles(p: Progress, item: string, rand: () => number) {
  const prefix = item.slice(0, 2);
  const answer = valueOf(item);
  const known = Object.keys(p.skills).filter(other => other.startsWith(prefix) && other !== item && isKnown(p, other))
    .map(valueOf).filter(value => !lookalike(value, answer));
  const copies = known.length >= 4 && rand() < .5 ? 2 : 3;
  const others = shuffle(known, rand).slice(0, 6 - copies);
  return shuffle([...Array(copies).fill(answer), ...others], rand);
}

/** Can we play "find every"? Needs a known item and three other known ones to mix in. */
function canGather(p: Progress, item: string) {
  const prefix = item.slice(0, 2);
  return isKnown(p, item) && Object.keys(p.skills).filter(other => other.startsWith(prefix) && other !== item && isKnown(p, other)
    && !lookalike(valueOf(other), valueOf(item))).length >= 3;
}

function spellTiles(p: Progress, word: string, rand: () => number) {
  const known = [...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'].filter(letter => isKnown(p, 'U:' + letter) && !word.toUpperCase().includes(letter));
  return shuffle([...word.toUpperCase(), ...shuffle(known, rand).slice(0, 2)], rand);
}

/**
 * Plan one snack time. Returns the questions and the items met for the first
 * time; the game records those as started when the round begins.
 */
export function planRound(track: Track, p: Progress, name: string, rand: () => number = Math.random) {
  const ready = new Set(readyWords(p).map(([word]) => 'W:' + word));
  // A word whose letters slipped back below known waits until they return.
  const mine = Object.keys(p.skills).filter(item => inTrack(track, item) && (track !== 'words' || ready.has(item)));
  const learning = mine.filter(item => !isKnown(p, item));
  const shaky = learning.filter(item => score(p, item) < 2);
  const fresh: string[] = [];
  while (shaky.length + fresh.length < SHAKY && learning.length + fresh.length < BUSY && fresh.length < 3) {
    const next = nextItem(track, p, name, fresh);
    if (!next) break;
    fresh.push(next);
  }
  const pool = [...new Set([...mine, ...fresh])];
  const weight = (item: string) => (fresh.includes(item) || !isKnown(p, item) ? 4 : 1);
  const questions: Question[] = [];
  if (track !== 'words') {
    for (const item of fresh) questions.push({ kind: 'meet', item, choices: choicesFor(p, item, rand, 'meet') });
  }
  const picture = track === 'letters' ? pictureQuestion(p, mine, rand) : null;
  // Use a spare review slot for find-every. Don't let it displace a first
  // independent try and leave that new letter stuck at zero for another round.
  const gatherPool = track === 'letters' && rand() < .6 ? mine.filter(item => canGather(p, item)) : [];
  // Give each letter being learned a turn before filling spare spots with
  // reviews. Otherwise a growing alphabet can crowd out the new letters.
  const practice = track === 'letters'
    ? shuffle([...learning, ...fresh], rand).sort((a, b) => score(p, a) - score(p, b))
    : [];
  let last = questions.at(-1)?.item;
  while (questions.length < ROUND[track] && pool.length) {
    if (picture && questions.length === ROUND.letters - 2) {
      questions.push(picture);
      last = 'U:' + valueOf(picture.item);
      continue;
    }
    const options = pool.length > 1 ? pool.filter(item => item !== last) : pool;
    const pending = practice.findIndex(item => item !== last);
    const spare = ROUND[track] - questions.length - (picture ? 1 : 0) - practice.length;
    const gather = questions.length === 4 && spare > 0
      ? shuffle(gatherPool, rand).find(candidate => candidate !== last) : undefined;
    const item = gather ?? (pending < 0 ? pickWeighted(options, weight, rand) : practice.splice(pending, 1)[0]);
    last = item;
    if (track === 'words') {
      questions.push({ kind: 'spell', item, choices: spellTiles(p, valueOf(item), rand) });
      continue;
    }
    const value = valueOf(item);
    if (gather || (track === 'numbers' && !questions.some(q => q.kind === 'all') && canGather(p, item) && rand() < .3)) {
      questions.push({ kind: 'all', item, choices: gatherTiles(p, item, rand) });
      continue;
    }
    const kind: Question['kind'] = item.startsWith('N:') && Number(value) >= 1 && Number(value) <= 10 && score(p, item) >= 1 && rand() < .4 ? 'count'
      : 'find';
    questions.push({ kind, item, choices: choicesFor(p, item, rand, kind) });
  }
  return { questions, fresh };
}

function inTrack(track: Track, item: string) {
  return track === 'numbers' ? item.startsWith('N:') : track === 'words' ? item.startsWith('W:') : /^[UL]:/.test(item);
}

/** Record an answer. Only a right answer on the first try moves an item up. */
export function grade(p: Progress, item: string, firstTry: boolean) {
  const known = isKnown(p, item);
  const before = Math.max(0, score(p, item));
  p.skills[item] = firstTry ? Math.min(MAX, before + 1) : Math.max(0, before - 1);
  return !known && isKnown(p, item);
}

/** Words show in capitals until he knows all their little letters. */
export function wordCase(p: Progress, word: string) {
  return [...word].every(letter => isKnown(p, 'L:' + letter)) ? word : word.toUpperCase();
}

// Hats for Munchy, earned after this many snack times.
export const HATS: [string, string, number][] = [
  ['🎀', 'bow', 1], ['🧢', 'cap', 3], ['🎩', 'top hat', 6], ['🕶️', 'sunglasses', 10], ['🌸', 'flower', 15],
  ['👑', 'crown', 21], ['🎓', 'graduation hat', 28], ['⛑️', 'helmet', 36], ['🦄', 'unicorn horn', 45],
];
