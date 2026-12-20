// Everything Munchy says, in one place. Each line is recorded ahead of time
// (see tools/munchy_voice.py), so the text here must match the recordings.
// Capital letters keep letter names clear: "letter A" says "ay", not "uh".

import { COUNTABLES, HATS, NUMBERS, ORDER, PICTURES, valueOf, WORDS } from './learn.ts';
import { STOPS, WORLDS } from './worlds.ts';

const NUMBER_WORDS = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(' ');
export const YUM = [
  'Yum!', 'Delicious!', 'Crunchy!', 'Munch munch!', 'So tasty!', 'Mmm!',
  'Om nom nom!', 'Ha ha! A crunchy one!', 'Yummy in my tummy!', 'Mmm, more please!',
  'Wow! My favorite!', 'Chomp, chomp, chomp!',
];
const HUNGRY = ['I want', "I'm hungry for", 'Can I have'];

let zed = false;
/** Say "zed" (Canada, UK, Australia) or "zee" (US). */
export function useZed(value: boolean) {
  zed = value;
}

const name = (letter: string) => (letter === 'Z' && zed ? 'Zed' : letter);
const cap = (text: string) => text[0].toUpperCase() + text.slice(1);
export const numberWord = (n: number) => NUMBER_WORDS[n];

export function describe(item: string) {
  const value = valueOf(item);
  if (item.startsWith('U:')) return 'letter ' + name(value);
  if (item.startsWith('L:')) return 'little letter ' + name(value.toUpperCase());
  return 'number ' + numberWord(Number(value));
}

function pictureLine(letter: string) {
  const [thing] = PICTURES[letter];
  return letter === 'X' ? `Box ends with ${name(letter)}!` : `${cap(thing)} starts with ${name(letter)}!`;
}

export const lines = {
  meet(item: string) {
    const value = valueOf(item);
    if (item.startsWith('U:')) return [`This is letter ${name(value)}!`, pictureLine(value), `Give Munchy the ${name(value)}!`];
    if (item.startsWith('L:')) return [`This is ${describe(item)}!`, `Give Munchy the little ${name(value.toUpperCase())}!`];
    return [`This is ${describe(item)}!`, `Give Munchy the ${numberWord(Number(value))}!`];
  },
  find: (item: string, variant: number) => {
    const ask = HUNGRY[variant % HUNGRY.length];
    return [`${ask} ${describe(item)}${ask === 'Can I have' ? '?' : '!'}`];
  },
  praise(item: string, variant: number) {
    const yum = YUM[variant % YUM.length];
    if (item.startsWith('U:')) return [yum, `${cap(describe(item))}.`, pictureLine(valueOf(item))];
    return [yum, `${cap(describe(item))}!`];
  },
  miss: (tapped: string, target: string, again: boolean) =>
    [`That's ${describe(tapped)}.`, again ? `Here is ${describe(target)}!` : `Find ${describe(target)}!`],
  starts(letter: string) {
    const [thing] = PICTURES[letter];
    return [`${cap(thing)}! What letter does ${thing} start with?`];
  },
  startsYes: (letter: string) => ['Yes!', pictureLine(letter)],
  startsHint: (letter: string) => [pictureLine(letter), `Find letter ${name(letter)}!`],
  count: (thing: number) => [`How many ${COUNTABLES[thing][1]}? Tap them to count!`],
  countOne: (n: number) => [`${cap(numberWord(n))}!`],
  countYes: (n: number, thing: number) => ['Yes!', `${cap(numberWord(n))} ${COUNTABLES[thing][1]}!`],
  countAgain: () => ["Let's count them together!"],
  spellStart: (word: string, letter: string) => [`Let's make ${word}!`, `Find letter ${name(letter)}!`],
  spellNext: (letter: string, next: string) => [`${name(letter)}!`, `Now find letter ${name(next)}.`],
  spellMiss: (tapped: string, want: string) => [`That's letter ${name(tapped)}.`, `Find letter ${name(want)}!`],
  spellDone: (word: string, variant: number) =>
    [`${[...word.toUpperCase()].map(name).join('. ')}. ${cap(word)}!`, YUM[variant % YUM.length]],
  all: (item: string) => [`Find every ${describe(item)}!`],
  allOne: (n: number, left: number) => [left ? `${cap(numberWord(n))}! Find more!` : `${cap(numberWord(n))}!`],
  allDone: (variant: number) => ['You found them all!', YUM[variant % YUM.length]],
  party: () => ['Woohoo! You did it! My tummy is doing a happy dance!'],
  step: (left: number) => [left === 1 ? 'One more snack time, then a new place!' : `${cap(numberWord(left))} more snack times, then a new place!`],
  /** Reaching a new level: a friend from the last place joins (one per place), then on to the next place. */
  levelUp: (level: number) => [
    'Level up!',
    ...(level <= 20 ? [`You made it to level ${numberWord(level)}!`] : []),
    ...(level - 2 < WORLDS.length ? [`The ${WORLDS[level - 2].friend[1]} wants to come too!`] : []),
    `Next stop, ${WORLDS[(level - 1) % WORLDS.length].title}!`,
  ],
  welcome: (world: number) => [`Welcome to ${WORLDS[world].title}!`],
  sticker: () => ['You got a new sticker!'],
  learned: (item: string) => [item.startsWith('W:') ? `You learned to make ${valueOf(item)}!` : `You learned ${describe(item)}!`],
  newHat: (hat: number) => [`Munchy got a new ${HATS[hat][1]}!`],
  hello: () => ["Oh, hi! I'm Munchy! Hear that rumble? My tummy wants a snack!"],
  track: (track: 'letters' | 'numbers' | 'words') => [`${cap(track)}!`],
  locked: () => ['Words are locked.'],
  lockedLong: () => ['Words are still locked. Learn more letters to open them!'],
  stickers: () => ['Your stickers!'],
  dressUp: () => ['Dress up Munchy!'],
  hatLocked: (hat: number) => [`Keep playing to get the ${HATS[hat][1]}!`],
  wearing: (hat: number) => [`Munchy is wearing the ${HATS[hat][1]}!`],
  noHat: () => ['No hat!'],
};

/** Every line Munchy can say, with zee and with zed, for recording. */
export function allLines() {
  const all = new Set<string>();
  const add = (list: string[]) => list.forEach(line => all.add(line));
  const upper = [...ORDER].map(letter => 'U:' + letter);
  const lower = [...ORDER].map(letter => 'L:' + letter.toLowerCase());
  const numbers = NUMBERS.map(n => 'N:' + n);
  for (const z of [false, true]) {
    useZed(z);
    for (const item of [...upper, ...lower, ...numbers]) {
      add(lines.meet(item));
      HUNGRY.forEach((_, v) => add(lines.find(item, v)));
      YUM.forEach((_, v) => add(lines.praise(item, v)));
      add(lines.miss(item, item, false));
      add(lines.miss(item, item, true));
      add(lines.learned(item));
      add(lines.all(item));
    }
    for (const letter of ORDER) {
      add(lines.starts(letter));
      add(lines.startsYes(letter));
      add(lines.startsHint(letter));
      add(lines.spellNext(letter, letter));
      add(lines.spellMiss(letter, letter));
    }
    for (const [word] of WORDS) {
      add(lines.spellStart(word, word[0].toUpperCase()));
      add(lines.spellDone(word, 0));
      add(lines.learned('W:' + word));
    }
  }
  useZed(false);
  COUNTABLES.forEach((_, thing) => {
    add(lines.count(thing));
    for (let n = 1; n <= 10; n++) add(lines.countYes(n, thing));
  });
  for (let n = 1; n <= 10; n++) add(lines.countOne(n));
  for (let n = 1; n <= 3; n++) [0, 1].forEach(left => add(lines.allOne(n, left)));
  YUM.forEach((_, v) => add(lines.allDone(v)));
  for (let left = 1; left <= STOPS; left++) add(lines.step(left));
  for (let level = 2; level <= 21; level++) add(lines.levelUp(level));
  WORLDS.forEach((_, world) => add(lines.welcome(world)));
  HATS.forEach((_, hat) => [lines.newHat(hat), lines.hatLocked(hat), lines.wearing(hat)].forEach(add));
  for (const list of [lines.countAgain(), lines.party(), lines.sticker(), lines.hello(), lines.locked(), lines.lockedLong(),
    lines.stickers(), lines.dressUp(), lines.noHat(), lines.track('letters'), lines.track('numbers'), lines.track('words')]) add(list);
  return [...all];
}

/** The file name a line is recorded under. */
export function slug(line: string) {
  return line.toLowerCase().replace(/'/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
}
