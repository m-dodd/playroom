export const STOPS = 6;
export const GIFT_INTERVAL = 3;
export const ISLANDS_PER_LEVEL = 2;

export interface Trail {
  // One digit per cleared stop. Length is the next playable stop, starting at 0.
  stars: string;
  practice: string;
  buddy: number | null;
  // Recent words-a-minute from rounds with 90% right, newest last. Older saves lack it.
  speeds?: number[];
}

export const freshTrail: Trail = { stars: '', practice: '', buddy: null, speeds: [] };

export const islands = [
  ['Honey Hills', '#bce875', '#54b989', 'honey buzz hive sweet bee clover gold comb tulip pollen sunny leaf garden bloom daisy grass peach seed pear rose'],
  ['Shell Bay', '#ffe797', '#f7a972', 'sand shell wave blue crab fish swim splash beach rock boat whale coral sail reef pearl sea star salt fin'],
  ['Berry Woods', '#9de9af', '#37b199', 'berry wood acorn oak moss leaf bear owl nest fox path shade wolf river trail deer pine bark green log'],
  ['Candy Clouds', '#ffc6db', '#ea88b9', 'pink candy sugar sweet cake jam mint fudge cream bun twist gum icing pie melon jelly pop tart puff roll'],
  ['Moon Lake', '#c7bcff', '#8f84d7', 'moon glow star night shine light pond sky lake boat duck dark bat frog mist dusk wish dream blue cloud'],
  ['Snowdrop Peak', '#d4f9ff', '#83c1ea', 'snow flake ice cool white scarf hill ski sled drift frost seal bear skate boots hat pine chilly windy lift'],
  ['Dragon Dunes', '#ffcf84', '#e69165', 'fire cave ruby gold gem hill heat red warm wing flying tail flame smoke nest egg sand rock scale roar'],
  ['Rainbow Falls', '#a8ecdb', '#5eb4cd', 'rain drop cloud sunny mist falls blue red yellow purple green gold shine rainbow sky light glow pool river rush'],
];

export function islandName(page: number) {
  const name = islands[page % islands.length][0];
  const trip = Math.floor(page / islands.length) + 1;
  return trip === 1 ? name : `${name} · Trip ${trip}`;
}

// The road from home-row words to paragraphs. Each level lasts two islands,
// and the last one keeps going forever with longer stories and faster goals.
export const levels = [
  { id: 'home', name: 'Home row words', face: '🏡' },
  { id: 'top', name: 'Top row words', face: '🦋' },
  { id: 'letters', name: 'Every letter', face: '🌈' },
  { id: 'sentences', name: 'Little sentences', face: '💬' },
  { id: 'stops', name: 'Full stops', face: '🛑' },
  { id: 'capitals', name: 'Big letters', face: '🔠' },
  { id: 'marks', name: 'Commas and questions', face: '❓' },
  { id: 'stories', name: 'Little stories', face: '📖' },
  { id: 'chapters', name: 'Long stories', face: '📚' },
] as const;

export function levelOf(page: number) {
  return Math.min(Math.floor(page / ISLANDS_PER_LEVEL), levels.length - 1);
}

const HOME = 'asdfghjkl';
const TOP = HOME + 'qwertyuiop';
const letterSets = [HOME, TOP, 'abcdefghijklmnopqrstuvwxyz'];
const fits = (letters: string) => (word: string) => [...word].every(key => letters.includes(key));

const homeWords = 'a as ad add ads ah all ash ask asks dad dads fad fall falls flag flags flash flask gal gas glad glass had half hall halls has hash lad lads lag lash lass sad salad salads sash shall slash alas'.split(' ');
const bank = [...new Set([...homeWords, ...`
  an and ant apple arm art at baby back bag ball bat bath bear bed bee bell big bike bird blue boat book box
  boy bug bun bus cake can cap car cat cave clap cloud coat cow crab cub cup dad day den dig dog doll door dot
  down drum duck egg elf end eye fan farm fast fig fin fish five flag fly fog foot fox frog fun game gate gift
  girl glad go goat gold good grass green grin gum hat hen hill hit hop horse hot house hug hut ice ink jam jar
  jet jog joke jump kid king kite kitten lake lamp leaf leg lid lip log look love lunch map mat milk mix mom moon
  mop mud mug nap nest net new nose nut oak owl pan park pen pet pig pie pink pit plum pond pop pot pup queen
  quick quiet quilt rain rat red ride ring road rock roof rope rose rug run sand sea seed sheep ship shoe shop
  sing sit six sky sled snow sock soft song soup star stop sun swim tap tea ten tent tiger top toy tree tub two
  up van vest vet wag water wave web wet whale wig win wind wing wish wolf worm yak yam yarn yell yes yum zap
  zebra zero zip zoo jelly happy puppy sweet treat pretty party dress tooth sleep
`.trim().split(/\s+/)])];

const animals = 'bee crab duck owl fox panda mouse seal frog cat dog bat bunny pig pup bird cub snail fish goat zebra'.split(' ');
const colors = 'pink red green blue gold yellow purple silver'.split(' ');
const traits = 'happy sleepy little silly tiny shy fluffy brave lucky funny fuzzy quiet quick'.split(' ');
const slots: Record<string, string[]> = {
  animal: animals,
  animal2: animals,
  color: colors,
  trait: traits,
  trait2: traits,
  mood: 'happy sleepy silly lucky funny quiet sunny windy'.split(' '),
  does: 'dances hops naps sings plays hides runs jumps spins sits skips rests swims reads'.split(' '),
  do: 'dance hop nap sing play hide run jump spin sit skip rest swim read'.split(' '),
  place: ['in the sun', 'on a cloud', 'by the sea', 'in a tree', 'on the moon', 'in the rain', 'near a lake', 'on the grass', 'in a box', 'under a leaf', 'at the park', 'in the snow', 'at the zoo'],
  thing: 'hat ball kite cake book box cup drum sock bike boat shell rock bell egg map jar bag puzzle van'.split(' '),
  food: 'apples pancakes jam honey soup pizza cookies grapes carrots cheese toast plums berries muffins'.split(' '),
  Name: 'Pip Max Luna Rosie Toby Milo Daisy Finn Ivy Zoe Kit Bo Nell Gus Ruby Sam'.split(' '),
};

// Written with capitals and marks; early levels lower-case them and drop the marks.
const plain = [
  'The {trait} {animal} {does} {place}.', 'A {color} {animal} {does} {place}.', 'My {animal} likes {food}.',
  'We can {do} {place}.', 'The {animal} has a {color} {thing}.', 'Look at the {trait} {animal}.',
  'The {thing} is {color}.', 'A {animal} and a {animal} {do} {place}.', 'The {animal} can {do} so fast.',
  'We like to eat {food}.', 'The {animal} sees a {color} {thing}.', 'My {thing} is {place}.',
  'A {trait} {animal} wants some {food}.', 'The {color} {thing} is for the {animal}.',
];
const named = [
  '{Name} has a {color} {thing}.', '{Name} and {Name} {do} {place}.', 'I like {food}.', 'I see a {trait} {animal}.',
  '{Name} gives the {animal} some {food}.', 'I can {do} with {Name}.',
];
const marked = [
  'Can the {animal} {do}?', 'Where is my {color} {thing}?', 'Do you like {food}?', 'Is the {animal} {trait}?',
  'Who has a {color} {thing}?', "The {animal}'s {thing} is {color}.", "It's a {mood} day.", "Don't wake the {trait} {animal}.",
  "I can't find my {thing}.", "{Name}'s {animal} {does} {place}.", "Let's {do} {place}.", 'Yes, the {animal} can {do}.',
  'Look, a {color} {animal}.', 'First, we {do} {place}.', 'I like {food}, {food} and {food}.',
  '{Name}, come and {do} with me.', 'Oh no, the {thing} is gone.',
];
const openings = [
  '{Name} is a {trait} {animal}.', 'Once there was a {trait} {animal} named {Name}.', '{Name} the {animal} lives {place}.',
];
const beats = [
  'Every morning, {Name} eats {food}.', '{Name} has a {color} {thing}.', 'One day, {Name} finds a {color} {thing} {place}.',
  '{Name} {does} {place}.', 'A {trait2} {animal2} comes to say hello.', 'They {do} together all day.',
  'Can they {do} {place}? Yes, they can.', "{Name} can't stop smiling.", 'The sky is {color} and the sun is warm.',
  'They find some {food} in a big box.', '{Name} likes to {do} with friends.',
  'Then the wind blows the {thing} away. {Name} runs to get it back.', 'Oh no, it starts to rain.',
  "It's a very {mood} day.", 'The {animal2} sings a funny song.', 'They share the {food} and laugh.',
  'The {animal2} waves to the {trait} {animal}.',
];
const endings = [
  'What a fun day for {Name}.', 'Then {Name} goes home for a nap.', '{Name} and the {animal2} are best friends now.',
  'At night, {Name} dreams about {food}.',
];

const pick = <T>(list: T[]) => list[Math.floor(Math.random() * list.length)];

function sample<T>(list: T[], count: number) {
  const bag = [...new Set(list)];
  const result: T[] = [];
  while (result.length < count && bag.length) {
    result.push(...bag.splice(Math.floor(Math.random() * bag.length), 1));
  }
  return result;
}

// Fill each {slot}. Repeats of a slot in one sentence pick different words.
function fill(template: string, fixed: Record<string, string> = {}) {
  const used: Record<string, string[]> = {};
  const text = template.replace(/\{(\w+)\}/g, (_, slot: string) => {
    if (fixed[slot]) return fixed[slot];
    const left = slots[slot].filter(word => !used[slot]?.includes(word));
    const word = pick(left);
    (used[slot] ??= []).push(word);
    return word;
  });
  return text.replace(/\b([Aa]) (?=[aeiou])/g, '$1n ');
}

function sentence(level: number): string {
  if (level === 3) {
    // No full stops yet, so one longer sentence at a time.
    const [text] = Array.from({ length: 3 }, () => fill(pick(plain)).toLowerCase()).sort((a, b) => b.length - a.length);
    return text.replace(/[.,?]/g, '');
  }
  if (level === 4) return fill(pick(plain)).toLowerCase();
  if (level === 5 || Math.random() < .5) return fill(pick([...plain, ...named]));
  return fill(pick(marked));
}

function sentences(level: number, count: number) {
  return Array.from({ length: count }, () => sentence(level)).join(' ');
}

function story(count: number) {
  const hero = pick(animals);
  const fixed: Record<string, string> = {
    Name: pick(slots.Name), animal: hero, animal2: pick(animals.filter(animal => animal !== hero)),
    trait: pick(traits), mood: pick(slots.mood), color: pick(colors), thing: pick(slots.thing), food: pick(slots.food),
  };
  const middle = sample(beats, Math.max(1, count - 2));
  return [pick(openings), ...middle, pick(endings)].map(line => fill(line, fixed)).join(' ');
}

// Stories start at three sentences and add one every two islands, up to eight.
export function storyLength(page: number) {
  const start = (levels.length - 2) * ISLANDS_PER_LEVEL;
  return Math.min(8, 3 + Math.max(0, Math.floor((page - start) / ISLANDS_PER_LEVEL)));
}

const count = (text: string, key: string) => [...text.toLowerCase()].filter(letter => letter === key).length;

const drills: Record<number, { tip: string; make: () => string }> = {
  4: {
    tip: 'The full stop is under L. Tap it with your right ring finger.',
    make: () => sample(bank.filter(word => word.length <= 4), 6).map(word => word + '.').join(' '),
  },
  5: {
    tip: 'For a big letter, hold Shift with the pinky on the other hand.',
    make: () => sample([...bank.filter(word => word.length <= 5), ...slots.Name.map(name => name.toLowerCase())], 6)
      .map(word => word[0].toUpperCase() + word.slice(1)).join(' '),
  },
  6: {
    tip: 'Comma: right middle finger. Question mark: Shift and the / key.',
    make: () => sample(['yes,', 'no,', 'so,', 'hi,', 'who?', 'why?', 'what?', 'how?', "it's", "can't", "don't", "let's", "I'm"], 7).join(' '),
  },
};

const names: Record<string, string[]> = {
  words: ['Island words', 'Word hop', 'New reach', 'Key detective', 'Speed sprint', 'Treasure tale'],
  sentences: ['Sentence time', 'Sentence hop', 'Silly story', 'Key detective', 'Speed sprint', 'Treasure tale'],
  stories: ['Story time', 'Next chapter', 'Silly story', 'Key detective', 'Speed sprint', 'Treasure tale'],
};

function isDrill(stop: number) {
  const page = Math.floor(stop / STOPS);
  return stop % STOPS === 0 && page % ISLANDS_PER_LEVEL === 0 && levelOf(page) in drills;
}

// Leaving a level means passing its gate: the last stop on its second island.
// Home row words has no gate, so she settles into the home row first. The
// last level never ends, so it has none either.
const gates: Record<number, { accuracy: number; wpm: number }> = {
  1: { accuracy: .9, wpm: 8 },
  2: { accuracy: .9, wpm: 10 },
  3: { accuracy: .92, wpm: 10 },
  4: { accuracy: .92, wpm: 12 },
  5: { accuracy: .93, wpm: 12 },
  6: { accuracy: .94, wpm: 13 },
  7: { accuracy: .95, wpm: 15 },
};

export function gateAt(stop: number) {
  const page = Math.floor(stop / STOPS);
  if (stop % STOPS !== STOPS - 1 || page % ISLANDS_PER_LEVEL !== ISLANDS_PER_LEVEL - 1) return null;
  return gates[levelOf(page)] ?? null;
}

export function passesGate(stop: number, accuracy: number, wpm: number) {
  const gate = gateAt(stop);
  return !gate || (accuracy >= gate.accuracy && wpm >= gate.wpm);
}

export function stopName(stop: number) {
  if (isDrill(stop)) return 'New keys';
  if (gateAt(stop)) return 'Level gate';
  const level = levelOf(Math.floor(stop / STOPS));
  return names[level < 3 ? 'words' : level < 7 ? 'sentences' : 'stories'][stop % STOPS];
}

function wordRound(page: number, kind: number, practice: string) {
  const level = levelOf(page);
  const letters = letterSets[level];
  const allowed = bank.filter(fits(letters));
  const size = 6 + page % ISLANDS_PER_LEVEL;
  switch (kind) {
    case 0: {
      const local = islands[page % islands.length][3].split(' ').filter(fits(letters));
      const words = sample(local, size);
      return { tip: 'Collect the island words. Rest your pointers on F and J.', words: [...words, ...sample(allowed.filter(word => !words.includes(word)), size - words.length)] };
    }
    case 1:
      return { tip: 'Keep your fingers on the home row. Try looking up!', words: sample(allowed, size) };
    case 2: {
      const fresh = ['', 'qwertyuiop', 'zxcvbnm'][level];
      const reach = fresh ? allowed.filter(word => [...word].some(key => fresh.includes(key))) : homeWords;
      return { tip: fresh ? 'Reach for the new row, then come back home.' : 'Every word lives on the home row!', words: sample(reach, size) };
    }
    case 3: {
      const known = practice.split('').find(key => letters.includes(key));
      const key = known ?? pick([...(['asdfghjkl', 'qwertyuiop', 'zxcvbnm'][level])]);
      const half = Math.ceil(size / 2);
      const focus = sample(allowed.filter(word => word.includes(key)), half);
      // The home row has almost no words with J, so drill pairs fill in.
      const pairs = [key + 'f', key + key, 'j' + key, key + 'a', 'd' + key].filter(pair => pair[0] !== pair[1] || pair === key + key);
      focus.push(...sample(pairs, half - focus.length));
      // Every home-row word contains A, so fill any gaps from the other words.
      const rest = sample(allowed.filter(word => !word.includes(key)), size - focus.length);
      if (focus.length + rest.length < size) {
        rest.push(...sample(allowed.filter(word => !focus.includes(word) && !rest.includes(word)), size - focus.length - rest.length));
      }
      return { tip: `Look for ${key.toUpperCase()}. Come back home after each reach.`, words: rest.flatMap(word => focus.length ? [focus.pop()!, word] : [word]).concat(focus) };
    }
    case 4: {
      const three = sample(allowed.filter(word => word.length <= 4 && word.length > 1), 3);
      return { tip: 'Three little words, two times. How fast can you go?', words: [...three, ...three] };
    }
    default: {
      if (level === 2) {
        const tale = fill('the {trait} {color} {animal} {does} {place}').split(' ');
        return { tip: 'Finish the tale to open the treasure chest!', words: tale };
      }
      return { tip: 'Finish the tale to open the treasure chest!', words: sample(allowed, size + 2) };
    }
  }
}

// Each new stop on the same island gets fresh words, and so does each replay.
export function adventureRound(stop: number, practice: string) {
  const page = Math.floor(stop / STOPS);
  const kind = stop % STOPS;
  const level = levelOf(page);
  const name = stopName(stop);
  const round = (tip: string, text: string) => ({ name, tip, words: text.split(' '), speed: true, hunt: false });

  const gate = gateAt(stop);
  if (gate) {
    const tip = `Open the gate: ${Math.round(gate.accuracy * 100)}% right and ${gate.wpm} words a minute.`;
    const text = level < 3 ? wordRound(page, 1, practice).words.join(' ') : level < 7 ? sentences(level, 3) : story(storyLength(page));
    return round(tip, text);
  }
  if (isDrill(stop)) return round(drills[level].tip, drills[level].make());
  if (level < 3) {
    const { tip, words } = wordRound(page, kind, practice);
    return round(tip, words.join(' '));
  }

  const stories = level >= 7;
  const length = stories ? storyLength(page) : level === 3 ? 1 : 2;
  const make = (n: number) => stories && n > 2 ? story(n) : sentences(level, n);
  switch (kind) {
    case 0:
      return round(stories ? 'Read a little ahead while you type.' : 'Look at the words, not your fingers.', make(length));
    case 1:
      return round('Keep a steady beat, like a drum.', make(length));
    case 2:
      return round('A silly story for a new friend!', make(stories ? length : level === 3 ? 1 : 3));
    case 3: {
      const key = practice[0] ?? pick([...'jkfvbxzqp']);
      const many = stories ? 3 : length;
      const choices = Array.from({ length: 80 }, () => sentence(Math.min(level, 6)));
      // Rare letters (Q, Z) can miss 80 sentences; keep looking until one has it.
      for (let tries = 0; tries < 400 && !choices.some(text => count(text, key)); tries++) choices.push(sentence(Math.min(level, 6)));
      choices.sort((a, b) => count(b, key) - count(a, key));
      return round(`Look for ${key.toUpperCase()}. Come back home after each reach.`, choices.slice(0, many).join(' '));
    }
    case 4: {
      const short = Array.from({ length: 12 }, () => sentence(Math.min(level, 6))).sort((a, b) => a.length - b.length)[0];
      return round('Type it twice. Can you go faster the second time?', level === 3 ? short : short + ' ' + short);
    }
    default:
      return round('Finish the tale to open the treasure chest!', make(stories ? length + 1 : level === 3 ? 1 : 3));
  }
}

// Recent speeds decide the goal: beat the middle of the last few rounds.
export function speedGoal(trail: Trail) {
  const speeds = [...(trail.speeds ?? [])].sort((a, b) => a - b);
  if (speeds.length < 3) return 5;
  return Math.max(5, speeds[Math.floor(speeds.length / 2)] + 1);
}

// Finish for one star, 90% right for two, 95% right at the goal speed for three.
export function starCount(keys: number, misses: number, wpm = 0, goal = 0) {
  const accuracy = keys / (keys + misses);
  return 1 + Number(accuracy >= .9) + Number(accuracy >= .95 && wpm >= goal);
}

// Keep just a few practice letters, never the user's keystrokes. Correctly
// typing a previously missed letter clears it from the list for the next round.
// A gate not yet passed still counts practice letters and speed, but the
// map stays put until she hits the target.
export function completeStop(trail: Trail, stop: number, stars: number, text: string, missed: string, wpm = 0, passed = true): Trail {
  if (stop > trail.stars.length || stop < 0) return trail;
  const score = Math.max(Number(trail.stars[stop] ?? 0), stars);
  const typed = text.toLowerCase();
  const letters = missed + [...trail.practice].filter(key => !typed.includes(key)).join('');
  const speeds = trail.speeds ?? [];
  const stays = !passed && stop === trail.stars.length;
  return {
    ...trail,
    stars: stays ? trail.stars : trail.stars.slice(0, stop) + score + trail.stars.slice(stop + 1),
    practice: [...new Set(letters)].slice(0, 5).join(''),
    speeds: wpm > 0 ? [...speeds, wpm].slice(-9) : speeds,
  };
}

export const movies = [
  'A little crack', 'A sky full of stars', 'Over the rainbow', 'The lost pearl',
  'Firefly dance', 'Snow day', 'A magic gem', 'The tallest flower',
];
const pets = ['Bunny', 'Kitten', 'Bear', 'Puppy', 'Panda', 'Fox'];
const coats = [
  ['Peach', '#ffb183'], ['Bluebell', '#8bcdff'], ['Plum', '#c3a2ff'], ['Mint', '#8be1c9'],
  ['Strawberry', '#ff95b9'], ['Honey', '#ffdc6b'], ['Cloud', '#faf4ff'], ['Cocoa', '#e5a684'],
];

export function friend(id: number) {
  const kind = id % pets.length;
  const set = Math.floor(id / pets.length);
  const [name, color] = coats[(kind + set) % coats.length];
  const generation = Math.floor(set / coats.length);
  const title = `${name} ${pets[kind]}` + (generation ? ` ${generation + 1}` : '');
  const bow = ['#ff6692', '#64ddff', '#92f799', '#ffbf41', '#b39bff'][generation % 5];
  return { kind: pets[kind], color, bow, title, movie: id % movies.length };
}
