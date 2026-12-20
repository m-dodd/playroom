// Run with Node 22.18+ from frontend using node --test tests/typing.test.mjs
import assert from 'node:assert/strict';
import test from 'node:test';
import { baseKey, guide, keyName, lessons, makeRound, rows, shiftSide, wordsPerMinute } from '../src/games/typing/lessons.ts';
import {
  adventureRound, completeStop, freshTrail, friend, GIFT_INTERVAL, ISLANDS_PER_LEVEL,
  gateAt, islandName, islands, levelOf, passesGate, levels, movies, speedGoal, starCount, STOPS, storyLength,
} from '../src/games/typing/adventure.ts';

test('every word uses keys already practised with both hands', () => {
  const taught = new Set();
  for (const lesson of lessons) {
    if (lesson.hunt) continue;
    if (lesson.keys) {
      for (const key of lesson.keys) taught.add(key);
    } else {
      for (const word of lesson.words) {
        for (const key of word) assert.ok(taught.has(key), `${lesson.name} uses ${key} too soon`);
      }
    }
  }
  assert.deepEqual(taught, new Set(rows.join('')));
});

test('lessons have separate badges and playable rounds', () => {
  assert.equal(new Set(lessons.map(lesson => lesson.id)).size, lessons.length);
  for (const lesson of lessons) {
    const round = makeRound(lesson);
    assert.match(round, /^[a-z;]+( [a-z;]+)*$/);
    if (lesson.words) {
      const words = round.split(' ');
      assert.equal(new Set(words).size, lesson.speed ? 6 : 3);
      assert.ok(words.every(word => lesson.words.includes(word)));
    } else {
      assert.equal(round, lesson.keys);
    }
  }
});

test('the keyboard covers both hands, reaches and spaces', () => {
  for (const key of rows.join('')) assert.ok(guide(key), key);
  for (const key of 'fgb') assert.equal(guide(key), 'Left pointer');
  for (const key of 'jhn') assert.equal(guide(key), 'Right pointer');
  assert.equal(guide(';'), 'Right pinky');
  assert.equal(guide(' '), 'Either thumb');
  assert.equal(guide(''), '');
});

test('speed counts five keys per word after the starting key', () => {
  assert.equal(wordsPerMinute(26, 30000), 10);
  assert.equal(wordsPerMinute(21, 0), 0);
});

test('big letters and marks need the other hand on Shift', () => {
  assert.equal(guide('A'), 'Right pinky on Shift + left pinky');
  assert.equal(guide('J'), 'Left pinky on Shift + right pointer');
  assert.equal(guide('?'), 'Left pinky on Shift + right pinky');
  assert.equal(guide('.'), 'Right ring finger');
  assert.equal(guide(','), 'Right middle finger');
  assert.equal(guide("'"), 'Right pinky');
  assert.equal(baseKey('?'), '/');
  assert.equal(shiftSide('a'), null);
  assert.equal(keyName('Q'), 'Shift + Q');
  assert.equal(keyName('q'), 'Q');
});

const islandOf = level => level * ISLANDS_PER_LEVEL;
const allowed = {
  home: /^[asdfghjkl ]+$/,
  top: /^[asdfghjklqwertyuiop ]+$/,
  letters: /^[a-z ]+$/,
  sentences: /^[a-z ]+$/,
  stops: /^[a-z .]+$/,
  capitals: /^[A-Za-z .]+$/,
  marks: /^[A-Za-z .,?']+$/,
  stories: /^[A-Za-z .,?']+$/,
  chapters: /^[A-Za-z .,?']+$/,
};

test('each level only uses keys taught so far', () => {
  for (const [level, { id }] of levels.entries()) {
    for (let stop = islandOf(level) * STOPS; stop < (islandOf(level) + ISLANDS_PER_LEVEL) * STOPS; stop++) {
      for (let again = 0; again < 20; again++) {
        const text = adventureRound(stop, 'qzx').words.join(' ');
        assert.match(text, allowed[id], `${id} stop ${stop}: ${text}`);
        assert.doesNotMatch(text, /  |^ | $/);
      }
    }
  }
  // Sentences end with a stop once it is taught, and start with a capital after that.
  const late = adventureRound(islandOf(5) * STOPS + 1, '').words.join(' ');
  assert.match(late, /^[A-Z].*[.?]$/);
});

test('stories grow to full paragraphs and the map never runs out', () => {
  assert.equal(adventureRound(3, 'a').words.length, 6);
  assert.equal(levelOf(0), 0);
  assert.equal(levelOf(1000), levels.length - 1);
  assert.equal(storyLength(islandOf(7)), 3);
  assert.equal(storyLength(1000), 8);
  const sentences = text => text.split(/[.?] /).length;
  const early = adventureRound(islandOf(7) * STOPS, '').words.join(' ');
  const later = adventureRound(1000 * STOPS, '').words.join(' ');
  assert.ok(sentences(later) > sentences(early), `${early} | ${later}`);
  let trail = freshTrail;
  for (let stop = 0; stop < 1200; stop++) {
    const { words, name } = adventureRound(stop, trail.practice);
    assert.ok(name && words.length >= 4, `${stop}: ${words.join(' ')}`);
    trail = completeStop(trail, stop, 1, words.join(' '), '');
    assert.equal(trail.stars.length, stop + 1);
  }
  assert.notEqual(islandName(0), islandName(islands.length));
  assert.equal(freshTrail.stars, '');
});

test('the third star needs 95% right at a speed goal that grows', () => {
  assert.equal(starCount(97, 3, 12, 10), 3);
  assert.equal(starCount(97, 3, 9, 10), 2);
  assert.equal(starCount(93, 7, 50, 10), 2);
  assert.equal(starCount(89, 11, 50, 10), 1);
  assert.equal(speedGoal(freshTrail), 5);
  assert.equal(speedGoal({ ...freshTrail, speeds: undefined }), 5);
  let trail = freshTrail;
  for (const [stop, wpm] of [8, 10, 12, 30, 9].entries()) trail = completeStop(trail, stop, 2, 'fox', '', wpm);
  assert.deepEqual(trail.speeds, [8, 10, 12, 30, 9]);
  assert.equal(speedGoal(trail), 11);
  for (let stop = 5; stop < 20; stop++) trail = completeStop(trail, stop, 2, 'fox', '', 20);
  assert.equal(trail.speeds.length, 9);
  assert.equal(speedGoal(trail), 21);
  assert.deepEqual(completeStop(trail, 20, 1, 'fox', '', 0).speeds, trail.speeds);
});

test('levels after the home row need a target to move on', () => {
  const lastStop = level => (level + 1) * ISLANDS_PER_LEVEL * STOPS - 1;
  assert.equal(gateAt(lastStop(0)), null, 'home row words has no gate');
  assert.equal(gateAt(lastStop(levels.length - 1)), null, 'the endless level has no gate');
  assert.equal(gateAt(lastStop(1) - 1), null);
  assert.equal(gateAt(lastStop(1) - STOPS), null, 'only the second island has the gate');
  for (let level = 1; level < levels.length - 1; level++) {
    const { accuracy, wpm } = gateAt(lastStop(level));
    assert.ok(passesGate(lastStop(level), accuracy, wpm));
    assert.ok(!passesGate(lastStop(level), accuracy - .01, wpm + 50));
    assert.ok(!passesGate(lastStop(level), 1, wpm - 1));
    assert.equal(adventureRound(lastStop(level), '').name, 'Level gate');
  }
  const stop = lastStop(1);
  const before = { ...freshTrail, stars: '3'.repeat(stop) };
  const failed = completeStop(before, stop, 3, 'apple', 'q', 7, false);
  assert.equal(failed.stars, before.stars);
  assert.equal(failed.practice, 'q');
  assert.deepEqual(failed.speeds, [7]);
  assert.equal(completeStop(before, stop, 2, 'apple', '', 9, true).stars.length, stop + 1);
  // Replaying an opened gate keeps it open.
  const opened = { ...freshTrail, stars: '3'.repeat(stop + 1) };
  assert.equal(completeStop(opened, stop, 1, 'apple', '', 0, false).stars, opened.stars);
});

test('progress is sequential and replays improve stars without unlocking extra friends', () => {
  assert.equal(completeStop(freshTrail, 1, 3, 'fox', ''), freshTrail);
  const first = { stars: '1'.repeat(GIFT_INTERVAL), practice: '', buddy: 0 };
  const replay = completeStop(first, 0, 3, 'fox', '');
  assert.equal(replay.stars, '311');
  assert.equal(completeStop(replay, 0, 1, 'fox', '').stars, replay.stars);
});

test('missed letters appear in Key detective until the player gets them right', () => {
  const detective = level => islandOf(level) * STOPS + 3;
  for (const letter of 'abcdefghijklmnopqrstuvwxyz') {
    const trail = completeStop(freshTrail, 0, 2, 'abc', letter);
    // Word levels can only use letters taught so far; sentence levels use any.
    const level = 'asdfghjkl'.includes(letter) ? 0 : 'qwertyuiop'.includes(letter) ? 1 : 2;
    for (const at of [level, 3, 6, 8]) {
      const text = adventureRound(detective(at), trail.practice).words.join(' ').toLowerCase();
      assert.ok(text.includes(letter), `${letter} at level ${at}: ${text}`);
    }
    const text = adventureRound(detective(level), trail.practice).words.join(' ');
    assert.equal(completeStop(trail, 1, 3, text, '').practice, '');
  }
});

test('friends have distinct names and a movie to replay across trips', () => {
  const friends = Array.from({ length: 150 }, (_, i) => friend(i));
  assert.equal(new Set(friends.map(pet => pet.title)).size, friends.length);
  assert.deepEqual(new Set(friends.map(pet => movies[pet.movie])), new Set(movies));
});
