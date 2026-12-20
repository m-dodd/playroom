// Run with Node 22.18+ from frontend using node --test tests/munchy.test.mjs
import assert from 'node:assert/strict';
import test from 'node:test';
import {
  choiceCount, freshProgress, grade, isKnown, KNOWN, LETTER_KNOWN, letterOrder, nextItem, ORDER, PICTURES, planRound,
  readyWords, ROUND, summary, wordCase, WORDS, wordsOpen,
} from '../src/games/munchy/learn.ts';
import { COUNTABLES } from '../src/games/munchy/learn.ts';
import { friends, leveledUp, levelOf, STOPS, stopsLeft, WORLDS, worldOf } from '../src/games/munchy/worlds.ts';
import { allLines, lines, YUM } from '../src/games/munchy/lines.ts';

const value = item => item.slice(2);

test('monster jokes rotate without replacing teaching or hint clips', async () => {
  const { readFileSync, existsSync } = await import('node:fs');
  const { slug } = await import('../src/games/munchy/lines.ts');
  const { monsterReactions } = await import('../src/games/munchy/reactions.ts');
  const extra = JSON.parse(readFileSync(new URL('../src/games/munchy/reactions.json', import.meta.url)));
  const pick = monsterReactions(extra);
  for (const name of [...Object.values(extra).flat(), 'monster-look', 'monster-oh-boy', 'monster-yes']) {
    assert.ok(existsSync(new URL(`../public/munchy/monster/${name}.ogg`, import.meta.url)), name);
  }
  for (const line of allLines()) {
    if (![...YUM, ...lines.hello(), ...lines.party()].includes(line)) assert.equal(pick(slug(line)), slug(line));
  }
  for (const [line, options] of [[lines.hello()[0], extra.greetings],
    [lines.party()[0], [...extra.parties, slug(lines.party()[0])]]]) {
    let last;
    for (let round = 0; round < 3; round++) {
      const clips = options.map(() => pick(slug(line)));
      if (!round) assert.equal(clips[0], options[0]);
      assert.notEqual(clips[0], last);
      assert.deepEqual(new Set(clips), new Set(options));
      last = clips.at(-1);
    }
  }
  const turns = Array.from({ length: 96 }, () => pick(slug(YUM[0])));
  for (const [options, every, offset] of [[extra.duets, 4, 0], [extra.snacks, 4, 2], [YUM.map(slug), 2, 1]]) {
    const group = turns.filter((_, i) => i % every === offset);
    for (let i = 0; i < group.length; i += options.length) {
      assert.deepEqual(new Set(group.slice(i, i + options.length)), new Set(options));
      if (i) assert.notEqual(group[i], group[i - 1]);
    }
  }
});

// A pretend child who answers right on the first try with some chance.
function play(track, progress, name, chance, rounds, rand = Math.random) {
  for (let r = 0; r < rounds; r++) {
    const { questions, fresh } = planRound(track, progress, name, rand);
    for (const item of fresh) progress.skills[item] = 0;
    for (const q of questions) if (q.kind !== 'meet') grade(progress, q.item, rand() < chance);
    progress.rounds++;
  }
  return progress;
}

test('letters start with the child\'s name, then the usual order', () => {
  assert.deepEqual(letterOrder('Max').slice(0, 4), ['M', 'A', 'X', 'S']);
  assert.equal(letterOrder('Zoë-Ann').length, 26);
  assert.equal(new Set(ORDER).size, 26);
  assert.equal(Object.keys(PICTURES).length, 26);
  const first = planRound('letters', freshProgress(), 'Max');
  assert.deepEqual(first.fresh, ['U:M', 'U:A', 'U:X']);
  assert.deepEqual(first.questions.slice(0, 3).map(q => q.kind), ['meet', 'meet', 'meet']);
  assert.equal(first.questions.length, ROUND.letters);
});

test('every question has its answer among the cookies, with no repeats', () => {
  const progress = play('letters', freshProgress(), 'Ivy', .85, 40);
  play('numbers', progress, 'Ivy', .85, 20);
  for (const track of ['letters', 'numbers', 'words']) {
    for (let i = 0; i < 50; i++) {
      for (const q of planRound(track, progress, 'Ivy').questions) {
        if (q.kind === 'spell') {
          // Each letter of the word has its own tile, plus two extras.
          const tiles = [...q.choices];
          for (const letter of value(q.item).toUpperCase()) tiles.splice(tiles.indexOf(letter), 1);
          assert.equal(tiles.length, 2, JSON.stringify(q));
          assert.ok(q.choices.length === value(q.item).length + 2);
          continue;
        }
        assert.ok(q.choices.includes(value(q.item)), JSON.stringify(q));
        if (q.kind === 'all') {
          // Find every one: six treats, two or three right, only known items.
          const right = q.choices.filter(c => c === value(q.item)).length;
          assert.ok(q.choices.length === 6 && right >= 2 && right <= 3, JSON.stringify(q));
          assert.equal(new Set(q.choices).size, q.choices.length - right + 1);
          assert.ok(q.choices.every(c => isKnown(progress, q.item.slice(0, 2) + c)), JSON.stringify(q));
          continue;
        }
        assert.equal(new Set(q.choices).size, q.choices.length);
        if (q.kind === 'starts') {
          assert.ok(q.item.startsWith('P:') && q.item !== 'P:X');
          assert.ok(q.choices.every(letter => isKnown(progress, 'U:' + letter)));
        }
        if (q.kind === 'count') assert.ok(Number(value(q.item)) >= 1 && Number(value(q.item)) <= 10);
        if (q.item.startsWith('L:')) assert.ok(q.choices.every(c => c === c.toLowerCase()));
      }
    }
  }
});

test('new things get two cookies, known things four, and look-alikes wait', () => {
  assert.equal(choiceCount(0), 2);
  assert.equal(choiceCount(2), 3);
  assert.equal(choiceCount(KNOWN), 4);
  const progress = freshProgress();
  progress.skills['U:M'] = 0;
  progress.skills['U:W'] = 0;
  for (let i = 0; i < 100; i++) {
    for (const q of planRound('letters', progress, 'Mw').questions) {
      if (q.item === 'U:M' && q.kind !== 'meet') assert.ok(!q.choices.includes('W'));
    }
  }
});

test('first-try answers move an item up, misses move it down', () => {
  const progress = freshProgress();
  let learned = false;
  for (let i = 0; i < LETTER_KNOWN; i++) learned = grade(progress, 'U:S', true);
  assert.ok(learned && isKnown(progress, 'U:S'));
  assert.equal(grade(progress, 'U:S', false), false);
  assert.ok(!isKnown(progress, 'U:S'));
  grade(progress, 'U:A', false);
  assert.equal(progress.skills['U:A'], 0);
});

test('pictures begin with two familiar choices and never cost a letter or word', () => {
  const p = freshProgress();
  for (const letter of 'SATPIN') p.skills['U:' + letter] = LETTER_KNOWN;
  const getPicture = () => {
    const pictures = planRound('letters', p, 'Ethan', () => 0).questions.filter(q => q.kind === 'starts');
    assert.equal(pictures.length, 1);
    return pictures[0];
  };
  const picture = getPicture();
  assert.equal(picture.choices.length, 2);
  assert.ok(picture.choices.every(letter => 'SATPIN'.includes(letter)));
  assert.equal(picture.item, 'P:S');
  assert.deepEqual(lines.startsHint('S'), ['Sun starts with S!', 'Find letter S!']);
  grade(p, picture.item, false);
  assert.equal(p.skills['U:S'], LETTER_KNOWN);
  assert.ok(wordsOpen(p));
  assert.equal(summary(p).picturesLearning, 1);
  grade(p, picture.item, true);
  grade(p, picture.item, true);
  assert.equal(getPicture().choices.length, 3);
  grade(p, picture.item, true);
  assert.equal(summary(p).pictures, 1);
  assert.equal(summary(p).upper, 6);
});

test('even if every picture is hard, a fast learner moves on to new letters', () => {
  const p = freshProgress();
  for (let i = 0; i < 6; i++) {
    const round = planRound('letters', p, 'Ethan', () => .42);
    for (const item of round.fresh) p.skills[item] = 0;
    for (const q of round.questions) if (q.kind !== 'meet') grade(p, q.item, q.kind !== 'starts');
  }
  assert.ok(summary(p).upper >= 8);
  assert.equal(summary(p).pictures, 0);
  assert.ok(summary(p).picturesLearning > 0);
  for (const item of ['N:1', 'W:ant']) {
    for (let i = 0; i < 3; i++) grade(p, item, true);
    assert.equal(isKnown(p, item), false);
    assert.ok(grade(p, item, true));
  }
});

test('a steady learner meets the whole alphabet, little letters and words', () => {
  const progress = play('letters', freshProgress(), 'Ben', .9, 120);
  const count = summary(progress);
  assert.ok(count.upper >= 24, JSON.stringify(count));
  assert.ok(count.lower >= 10, JSON.stringify(count));
  assert.ok(wordsOpen(progress));
  play('words', progress, 'Ben', .9, 60);
  assert.ok(summary(progress).words >= 10, JSON.stringify(summary(progress)));
  assert.equal(wordCase(freshProgress(), 'cat'), 'CAT');
});

test('only a few things are learned at once', () => {
  const progress = freshProgress();
  for (let r = 0; r < 30; r++) {
    const { fresh } = planRound('numbers', progress, '');
    for (const item of fresh) progress.skills[item] = 0;
    const learning = Object.keys(progress.skills).filter(item => !isKnown(progress, item));
    assert.ok(learning.length <= 3, learning.join());
    // Never answers right: nothing new should pile up.
    for (const item of learning) grade(progress, item, false);
  }
  assert.ok(Object.keys(progress.skills).length <= 3);
});

test('words need their letters first and every word has a picture', () => {
  assert.equal(new Set(WORDS.map(([word]) => word)).size, WORDS.length);
  assert.ok(WORDS.every(([word, face]) => /^[a-z]+$/.test(word) && face));
  const progress = freshProgress();
  assert.equal(nextItem('words', progress, ''), null);
  for (const letter of 'SATPIN') progress.skills['U:' + letter] = KNOWN;
  assert.deepEqual(readyWords(progress).map(([word]) => word), ['ant', 'pan', 'pin', 'nap', 'tap']);
  assert.ok(wordsOpen(progress));
});

test('every line Munchy can say has its own recording', async () => {
  const { allLines, lines, slug, useZed } = await import('../src/games/munchy/lines.ts');
  const { COUNTABLES, HATS, NUMBERS, ORDER } = await import('../src/games/munchy/learn.ts');
  const all = new Set(allLines());
  const names = new Map();
  for (const line of all) {
    assert.ok(!names.has(slug(line)) || names.get(slug(line)) === line, `${line} / ${names.get(slug(line))}`);
    names.set(slug(line), line);
  }
  const items = [...[...ORDER].map(l => 'U:' + l), ...[...ORDER].map(l => 'L:' + l.toLowerCase()), ...NUMBERS.map(n => 'N:' + n)];
  const check = list => list.forEach(line => assert.ok(all.has(line), line));
  for (const zed of [false, true]) {
    useZed(zed);
    for (const item of items) {
      check(lines.meet(item));
      for (let v = 0; v < YUM.length; v++) { check(lines.find(item, v)); check(lines.praise(item, v)); }
      for (const other of items.filter(o => o.slice(0, 2) === item.slice(0, 2))) check(lines.miss(other, item, other < item));
      check(lines.learned(item));
    }
    for (const a of ORDER) for (const b of ORDER) { check(lines.spellNext(a, b)); check(lines.spellMiss(a, b)); check(lines.startsHint(a)); }
    for (const [word] of WORDS) for (let v = 0; v < 6; v++) check(lines.spellDone(word, v));
  }
  useZed(false);
  COUNTABLES.forEach((_, t) => { check(lines.count(t)); for (let n = 1; n <= 10; n++) { check(lines.countYes(n, t)); check(lines.countOne(n)); } });
  HATS.forEach((_, h) => { check(lines.newHat(h)); check(lines.wearing(h)); check(lines.hatLocked(h)); });
  assert.ok(all.has('Find letter Zed!') && all.has('Find letter Z!'));
  assert.ok(all.has("I'm hungry for letter A!"));
});

test('lowercase practice leaves room for fresh capitals after the first eight', () => {
  const p = freshProgress();
  for (const letter of letterOrder('Ethan').slice(0, 8)) p.skills['U:' + letter] = LETTER_KNOWN;
  const { fresh } = planRound('letters', p, 'Ethan');
  assert.equal(fresh.filter(item => item.startsWith('L:')).length, 1);
  assert.equal(fresh.filter(item => item.startsWith('U:')).length, 2);
  for (const item of fresh) p.skills[item] = 0;
  assert.deepEqual(planRound('letters', p, 'Ethan').fresh, []);
});

test('a quick learner meets new letters faster than one who is still unsure', () => {
  const learned = chance => {
    // Use the same repeatable sequence for both learners.
    let seed = 123;
    const rand = () => (seed = seed * 16807 % 2147483647) / 2147483647;
    let total = 0;
    for (let i = 0; i < 20; i++) total += summary(play('letters', freshProgress(), 'Ethan', chance, 6, rand)).upper;
    return total / 20;
  };
  const quick = learned(1);
  const unsure = learned(.5);
  assert.ok(quick >= 8, `quick learner knows ${quick} letters after six snack times`);
  assert.ok(quick > unsure + 2, `${quick} vs ${unsure}`);
  // Even a sure learner never has more than five letters on the go.
  const progress = play('letters', freshProgress(), 'Ethan', 1, 3);
  const going = Object.keys(progress.skills).filter(item => /^[UL]:/.test(item) && !isKnown(progress, item)).length;
  assert.ok(going <= 5, String(going));
});

test('find every: only for known letters, at most once a round', () => {
  const progress = play('letters', freshProgress(), 'Ivy', .95, 30);
  let seen = 0;
  for (let i = 0; i < 200; i++) {
    const kinds = planRound('letters', progress, 'Ivy').questions.map(q => q.kind);
    assert.ok(kinds.filter(kind => kind === 'all').length <= 1);
    seen += kinds.includes('all');
  }
  assert.ok(seen > 20, String(seen));
  assert.ok(!planRound('letters', freshProgress(), 'Ivy').questions.some(q => q.kind === 'all'));
});

test('the snack trip: a new place and a new friend every four snack times', () => {
  assert.equal(levelOf(0), 1);
  assert.equal(levelOf(3), 1);
  assert.equal(levelOf(4), 2);
  assert.equal(worldOf(0).id, 'kitchen');
  assert.equal(worldOf(4).id, 'orchard');
  assert.equal(worldOf(STOPS * WORLDS.length).id, 'kitchen'); // loops, level keeps counting
  assert.equal(levelOf(STOPS * WORLDS.length), WORLDS.length + 1);
  assert.ok(leveledUp(3, 4) && !leveledUp(4, 5));
  assert.equal(stopsLeft(5), 3);
  assert.deepEqual(friends(3), []);
  assert.deepEqual(friends(8).map(([, name]) => name), ['mouse', 'bunny']);
  assert.equal(friends(400).length, WORLDS.length);
  assert.equal(new Set(WORLDS.map(world => world.treat)).size, WORLDS.length);
  for (const world of WORLDS) assert.ok(world.count.every(i => i >= 0 && i < COUNTABLES.length));
  // Level up names the friend who joins and the next place.
  assert.deepEqual(lines.levelUp(2), ['Level up!', 'You made it to level two!', 'The mouse wants to come too!', 'Next stop, Apple Orchard!']);
  assert.deepEqual(lines.levelUp(8).slice(-2), ['The robot wants to come too!', 'Next stop, Cookie Kitchen!']);
  assert.equal(lines.levelUp(9).length, 3);
  const all = allLines();
  for (const line of [...lines.levelUp(5), ...lines.step(1), ...lines.all('L:b'), ...lines.allDone(2), ...lines.welcome(6)]) {
    assert.ok(all.includes(line), line);
  }
});
