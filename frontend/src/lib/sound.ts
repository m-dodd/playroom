// Tiny synthesized sounds (no audio files needed).

let context: AudioContext | null = null;
let muted = false;

export function setMuted(value: boolean) {
  muted = value;
}

function audio(): AudioContext | null {
  if (muted) return null;
  context ??= new AudioContext();
  return context;
}

function tone(frequency: number, startDelay: number, duration: number, type: OscillatorType, volume: number) {
  const ctx = audio();
  if (!ctx) return;
  const oscillator = ctx.createOscillator();
  const gain = ctx.createGain();
  const start = ctx.currentTime + startDelay;
  oscillator.type = type;
  oscillator.frequency.setValueAtTime(frequency, start);
  gain.gain.setValueAtTime(volume, start);
  gain.gain.exponentialRampToValueAtTime(0.0001, start + duration);
  oscillator.connect(gain).connect(ctx.destination);
  oscillator.start(start);
  oscillator.stop(start + duration);
}

/** A rock dropping into a pocket; higher pitch as the sowing goes on. */
export function plink(stepIndex = 0) {
  tone(520 + 40 * (stepIndex % 8) + Math.random() * 30, 0, 0.12, 'triangle', 0.18);
}

export function freeTurn() {
  [660, 880, 1100].forEach((f, i) => tone(f, i * 0.08, 0.18, 'sine', 0.15));
}

export function capture() {
  [440, 554, 659, 880].forEach((f, i) => tone(f, i * 0.06, 0.2, 'square', 0.07));
}

/** A big munch for a steal: two low bites then a gulp. */
export function chomp() {
  tone(180, 0, 0.12, 'square', 0.12);
  tone(140, 0.16, 0.12, 'square', 0.12);
  tone(330, 0.36, 0.08, 'sine', 0.12);
  tone(220, 0.44, 0.2, 'sine', 0.12);
}

/** Rocket launch for a free turn: a rising whistle. */
export function whoosh() {
  const ctx = audio();
  if (!ctx) return;
  const oscillator = ctx.createOscillator();
  const gain = ctx.createGain();
  const start = ctx.currentTime;
  oscillator.type = 'sawtooth';
  oscillator.frequency.setValueAtTime(220, start);
  oscillator.frequency.exponentialRampToValueAtTime(1400, start + 0.6);
  gain.gain.setValueAtTime(0.05, start);
  gain.gain.exponentialRampToValueAtTime(0.0001, start + 0.65);
  oscillator.connect(gain).connect(ctx.destination);
  oscillator.start(start);
  oscillator.stop(start + 0.7);
}

/** Sticker earned: a bright little jingle. */
export function sticker() {
  [988, 1319, 1568].forEach((f, i) => tone(f, i * 0.09, 0.25, 'sine', 0.13));
}

export function win() {
  [523, 659, 784, 1046, 784, 1046].forEach((f, i) => tone(f, i * 0.13, 0.3, 'triangle', 0.18));
}

export function lose() {
  [392, 349, 311, 262].forEach((f, i) => tone(f, i * 0.18, 0.35, 'sine', 0.15));
}
