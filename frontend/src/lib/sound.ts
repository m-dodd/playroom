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

export function win() {
  [523, 659, 784, 1046, 784, 1046].forEach((f, i) => tone(f, i * 0.13, 0.3, 'triangle', 0.18));
}

export function lose() {
  [392, 349, 311, 262].forEach((f, i) => tone(f, i * 0.18, 0.35, 'sine', 0.15));
}
