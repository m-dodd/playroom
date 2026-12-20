// Munchy's voice. Lines recorded ahead of time (tools/munchy_voice.py) play
// as audio; anything not recorded falls back to the browser's own voice.
// Nothing leaves the computer either way.

import recorded from './voice.json';
import extra from './reactions.json';
import { monsterReactions } from './reactions';
import { slug } from './lines';

const performanceFor = monsterReactions(extra);
const clips = new Set<string>(recorded);
const synth = typeof window !== 'undefined' && 'speechSynthesis' in window ? window.speechSynthesis : null;
const options = { voice: '', rate: 0.9, recorded: true, monster: true };
let generation = 0;
let playing: HTMLAudioElement | null = null;

export function voices() {
  return synth?.getVoices() ?? [];
}

export function setVoice(voice: string, rate: number, useRecorded = true, monster = true) {
  Object.assign(options, { voice, rate, recorded: useRecorded, monster });
}

/** The browser voice: the grown-up's pick, else a natural one in the page's language. */
function browserVoice() {
  const all = voices();
  const picked = all.find(v => v.voiceURI === options.voice);
  if (picked) return picked;
  const lang = navigator.language.toLowerCase();
  const local = all.filter(v => v.lang.toLowerCase() === lang);
  const english = all.filter(v => v.lang.toLowerCase().startsWith(lang.split('-')[0]));
  const nice = (list: SpeechSynthesisVoice[]) => list.find(v => /natural|online|google|aria|jenny|ava|samantha/i.test(v.name));
  return nice(local) ?? local[0] ?? nice(english) ?? english[0] ?? null;
}

/** Stop talking at once, and stop any sentence that was still to come. */
export function hush() {
  generation++;
  synth?.cancel();
  if (playing) {
    playing.pause();
    playing = null;
  }
}

// Leaving the page or switching tabs stops Munchy mid-word.
if (typeof document !== 'undefined') {
  document.addEventListener('visibilitychange', () => document.hidden && hush());
  window.addEventListener('pagehide', hush);
}

function finish(resolve: () => void, ms: number) {
  let done = false;
  const timer = setTimeout(() => end(), ms);
  function end() {
    if (done) return;
    done = true;
    clearTimeout(timer);
    resolve();
  }
  return end;
}

function play(name: string, monster: boolean): Promise<boolean> {
  return new Promise(resolve => {
    const folder = monster ? 'monster' : 'voice';
    // Refresh previously cached clips when switching to the new performance.
    const version = monster ? '?v=5' : '';
    const audio = new Audio(`${import.meta.env.BASE_URL}munchy/${folder}/${name}.ogg${version}`);
    audio.preservesPitch = false;
    audio.playbackRate = monster ? 1 : 1.07;
    playing = audio;
    const end = finish(() => resolve(true), 9000);
    audio.onended = end;
    audio.onpause = end;
    audio.onerror = () => resolve(false);
    audio.play().catch(() => resolve(false));
  });
}

function speak(text: string): Promise<void> {
  return new Promise(resolve => {
    const end = finish(resolve, 900 + text.length * 75 / options.rate);
    if (!synth) return;
    const utterance = new SpeechSynthesisUtterance(text);
    const v = browserVoice();
    if (v) {
      utterance.voice = v;
      utterance.lang = v.lang;
    }
    utterance.rate = options.rate;
    utterance.pitch = 1.15;
    utterance.onend = end;
    utterance.onerror = end;
    synth.speak(utterance);
  });
}

/**
 * Say some lines, one after another. Resolves true when all were said, or
 * false as soon as something else hushed Munchy.
 */
export async function say(lines: string | string[]): Promise<boolean> {
  hush();
  const mine = generation;
  for (const line of typeof lines === 'string' ? [lines] : lines) {
    if (mine !== generation) return false;
    const name = slug(line);
    let played = false;
    if (options.recorded && clips.has(name)) {
      if (options.monster) {
        // An occasional upbeat lead-in. Keep hints and corrections direct.
        const lead = name.startsWith('this-is-letter-') ? 'look'
          : name.startsWith('im-hungry-for-') ? 'oh-boy'
          : name.startsWith('you-learned-') ? 'yes' : null;
        if (lead && Math.random() < .33) {
          await play('monster-' + lead, true);
          if (mine !== generation) return false;
        }
        played = await play(performanceFor(name), true);
      }
      if (!played && mine === generation) played = await play(name, false);
    }
    if (mine !== generation) return false;
    if (!played) await speak(line);
  }
  return mine === generation;
}

export const hasRecordings = () => clips.size > 0;

