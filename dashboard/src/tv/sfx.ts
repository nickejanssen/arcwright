// The TV's sound cues, made with Web Audio: no files and nothing fetched.
// Ported from the case 1a prototype (static/sfx.js). A browser plays nothing
// until someone has clicked, so the TV has a "Sound on" button.

export type Cue = "chime" | "lock" | "drum" | "stamp" | "sting";
export type Tune = "lobby" | "band" | "quiz" | "tension" | "truth";

let context: AudioContext | null = null;
let output: GainNode | null = null;
let on = false;
let tune: Tune | null = null;
let timer: ReturnType<typeof setInterval> | null = null;
let beat = 0;

function tone(
  frequency: number,
  at: number,
  length: number,
  type: OscillatorType,
  volume: number,
  slideTo?: number,
): void {
  if (!context || !output || !on) return;
  const start = context.currentTime + at;
  const source = context.createOscillator();
  const gain = context.createGain();
  source.type = type;
  source.frequency.setValueAtTime(frequency, start);
  if (slideTo) {
    source.frequency.exponentialRampToValueAtTime(slideTo, start + length);
  }
  gain.gain.setValueAtTime(0, start);
  gain.gain.linearRampToValueAtTime(volume, start + 0.01);
  gain.gain.exponentialRampToValueAtTime(0.0008, start + length);
  source.connect(gain);
  gain.connect(output);
  source.start(start);
  source.stop(start + length + 0.05);
}

function noise(
  at: number,
  length: number,
  volume: number,
  above: number,
): void {
  if (!context || !output || !on) return;
  const start = context.currentTime + at;
  const count = Math.floor(context.sampleRate * length);
  const buffer = context.createBuffer(1, count, context.sampleRate);
  const data = buffer.getChannelData(0);
  for (let i = 0; i < count; i += 1) data[i] = Math.random() * 2 - 1;
  const source = context.createBufferSource();
  const gain = context.createGain();
  const filter = context.createBiquadFilter();
  filter.type = "highpass";
  filter.frequency.value = above;
  source.buffer = buffer;
  gain.gain.setValueAtTime(volume, start);
  gain.gain.exponentialRampToValueAtTime(0.0008, start + length);
  source.connect(filter);
  filter.connect(gain);
  gain.connect(output);
  source.start(start);
}

const CUES: Record<Cue, () => void> = {
  chime() {
    tone(1046, 0, 0.5, "sine", 0.07);
    tone(1318, 0.12, 0.6, "sine", 0.06);
  },
  lock() {
    tone(520, 0, 0.08, "square", 0.07);
    tone(780, 0.07, 0.1, "square", 0.06);
  },
  drum() {
    for (let i = 0; i < 10; i += 1) noise(i * 0.045, 0.05, 0.07, 1800);
  },
  stamp() {
    tone(120, 0, 0.15, "square", 0.12, 60);
    noise(0, 0.1, 0.12, 300);
  },
  sting() {
    for (const note of [110, 131, 156]) tone(note, 0, 2.2, "sawtooth", 0.05);
    tone(55, 0, 2.4, "sine", 0.15);
  },
};

const TUNES: Record<Tune, { bpm: number; bar: (n: number) => void }> = {
  lobby: {
    bpm: 96,
    bar(n) {
      const chord = [
        [349, 440, 523, 659],
        [294, 349, 440, 523],
        [392, 466, 587, 698],
        [262, 330, 392, 466],
      ][n % 4];
      const step = 60 / 96;
      tone(chord[0] / 2, 0, step * 1.8, "sine", 0.09);
      tone(chord[0] / 2, step * 2.5, step * 1.2, "sine", 0.07);
      chord.slice(1).forEach((note, i) => {
        tone(note, step * (0.5 + i * 0.02), step * 0.9, "triangle", 0.025);
        tone(note, step * (2.5 + i * 0.02), step * 0.9, "triangle", 0.02);
      });
      for (let i = 0; i < 4; i += 1)
        noise(i * step + step / 2, 0.03, 0.02, 6000);
    },
  },
  band: {
    bpm: 120,
    bar(n) {
      const root = [262, 220, 294, 196][n % 4];
      const step = 60 / 120;
      for (let i = 0; i < 4; i += 1) {
        const off = i % 2 === 1;
        tone(
          off ? root * 1.5 : root / 2,
          i * step,
          step * 0.7,
          off ? "triangle" : "sine",
          off ? 0.04 : 0.09,
        );
        if (off) noise(i * step, 0.06, 0.04, 3000);
      }
    },
  },
  quiz: {
    bpm: 132,
    bar(n) {
      const step = 60 / 132;
      for (let i = 0; i < 4; i += 1) {
        tone(i % 2 ? 196 : 98, i * step, step * 0.5, "sine", 0.07);
        noise(i * step + step / 2, 0.03, 0.02, 7000);
      }
      if (n % 2) tone(392, step * 3, step * 0.5, "triangle", 0.03);
    },
  },
  tension: {
    bpm: 70,
    bar() {
      const step = 60 / 70;
      for (let i = 0; i < 4; i += 1) {
        tone(60, i * step, 0.14, "sine", 0.16);
        tone(55, i * step + 0.18, 0.12, "sine", 0.1);
      }
    },
  },
  truth: {
    bpm: 60,
    bar(n) {
      const step = 1;
      tone([220, 196, 175, 165][n % 4], 0, step * 3.8, "sine", 0.06);
      tone([330, 294, 262, 247][n % 4], 0, step * 3.8, "triangle", 0.025);
    },
  },
};

function stopTune(): void {
  if (timer !== null) clearInterval(timer);
  timer = null;
}

function startTune(): void {
  stopTune();
  if (!context || !on || !tune) return;
  const playing = TUNES[tune];
  beat = 0;
  playing.bar(beat++);
  timer = setInterval(() => playing.bar(beat++), (4 * 60_000) / playing.bpm);
}

export function soundIsOn(): boolean {
  return on;
}

// Must be called from a click.
export function setSound(wanted: boolean): boolean {
  if (wanted && !context) {
    try {
      context = new window.AudioContext();
      output = context.createGain();
      output.gain.value = 0.45;
      output.connect(context.destination);
    } catch {
      context = null;
    }
  }
  on = wanted && context !== null;
  if (on) void context?.resume();
  startTune();
  return on;
}

export function playCue(cue: Cue): void {
  if (on) CUES[cue]();
}

export function playTune(next: Tune | null): void {
  if (next === tune) return;
  tune = next;
  startTune();
}
