// The TV's sound, made with Web Audio. The founder's effects and music play from
// files (src/tv/slots.ts); docs/design/audio/sound-map.md says when and why. An
// effect whose file is missing falls back to a synthesised cue, ported from the
// case 1a prototype (static/sfx.js). A browser plays nothing until someone has
// clicked, so the TV has a "Sound on" button.

import {
  EFFECTS,
  MUSIC_FILES,
  musicFile,
  TUTORIAL_BED,
  type Effect,
  type MusicSlot,
} from "./slots";

type SynthCue = "chime" | "drum" | "stamp" | "sting";
// The two that no file has replaced: a mini-game's title, and an old verdict.
export type Cue = keyof typeof EFFECTS | "sting" | "stamp";
// "tutorial" is a file bed, with the lobby tune standing in.
type SynthTune = "lobby" | "band" | "quiz" | "tension" | "truth";
export type Tune = SynthTune | "tutorial" | MusicSlot;

const VOLUME = 0.45;
// Under the narration.
const BED_VOLUME = 0.22;
// Lower still while a line is being spoken.
const DUCKED_VOLUME = 0.06;
const VOICE_VOLUME = 1.5;
const DUCK_SECONDS = 0.25;
// Effects and synthesised music sit under Vesper while he speaks.
const DUCKED_EFFECTS = 0.3;

// The most effects heard at once; one more fades the oldest.
const MOST_EFFECTS = 4;
// How an effect ends early: replaced by another, or its screen has gone.
const REPLACED_SECONDS = 0.06;
const LEFT_BEHIND_SECONDS = 0.25;
// A sound this new belongs to the screen that has just arrived.
const JUST_NOW_MS = 100;
// A file this late in loading has missed its moment.
const TOO_LATE_MS = 500;
// The next thing to happen ends a build-up.
const ENDS_TENSION: ReadonlySet<Cue> = new Set<Cue>([
  "tick",
  "reveal",
  "winner",
  "wrong",
  "time-up",
]);

let context: AudioContext | null = null;
let output: GainNode | null = null;
// Effects go through this, so one level ducks them all; the voice does not.
let effects: GainNode | null = null;
// Sound files already loaded, so a cue plays with no wait.
const ready = new Map<string, AudioBuffer>();
let on = false;
let tune: Tune | null = null;
let playedOnce = false;
let timer: ReturnType<typeof setInterval> | null = null;
let beat = 0;
let bed: Playing | null = null;
let sounding: Array<Playing & { cue: Cue; at: number }> = [];
// When each effect was last played, in milliseconds.
const lastPlayed = new Map<Cue, number>();
let lastEffectAt = -Infinity;
// Moments already sounded, so a screen drawn again does not repeat them.
const given = new Set<string>();
// The music makes way for a big moment until then.
let dippedUntil = 0;
let voice: { stop: () => void } | null = null;
// Goes up whenever the voice stops, so a line that loads late is not spoken.
let speaking = 0;
// The line on screen and when its recording should have begun, kept so that
// turning sound on part-way speaks the rest of it.
let wanted: { url: string; zeroAt: number; rate: number } | null = null;
// A start this late is a slow load, not a late arrival: speak it whole. It fits
// in the quiet a hold leaves after its line.
const WHOLE_IF_LATE_SECONDS = 0.5;
// Less than this left of a line is not worth joining.
const LEAST_LEFT_SECONDS = 1;
// Goes up whenever the music stops, so a file that loads late is not started.
let playingNow = 0;
const sounds = new Map<string, Promise<AudioBuffer | null>>();

// The file's sound, or null when it is not there. A miss is not remembered, so
// a file added later is picked up.
function loadSound(url: string): Promise<AudioBuffer | null> {
  let found = sounds.get(url);
  if (!found) {
    found = (async () => {
      try {
        const reply = await fetch(url);
        // The dev server answers a missing file with the app's own page.
        const type = reply.headers.get("content-type") ?? "";
        if (!context || !reply.ok || type.includes("text/html")) return null;
        return await context.decodeAudioData(await reply.arrayBuffer());
      } catch {
        return null;
      }
    })().then((buffer) => {
      if (!buffer) sounds.delete(url);
      else ready.set(url, buffer);
      return buffer;
    });
    sounds.set(url, found);
  }
  return found;
}

interface Playing {
  source: AudioBufferSourceNode;
  gain: GainNode;
}

function playBuffer(
  buffer: AudioBuffer,
  volume: number,
  loop: boolean,
  from = 0,
  into: GainNode | null = output,
): Playing | null {
  if (!context || !output || !on) return null;
  const source = context.createBufferSource();
  const gain = context.createGain();
  source.buffer = buffer;
  source.loop = loop;
  gain.gain.value = volume;
  source.connect(gain);
  gain.connect(into ?? output);
  source.start(0, from);
  return { source, gain };
}

function bedLevel(): number {
  return voice || Date.now() < dippedUntil ? DUCKED_VOLUME : BED_VOLUME;
}

// The music's level follows whether a line is being spoken.
function levelBed(): void {
  if (effects) effects.gain.value = voice ? DUCKED_EFFECTS : 1;
  if (!context || !bed) return;
  const now = context.currentTime;
  const gain = bed.gain.gain;
  gain.setValueAtTime(gain.value, now);
  gain.linearRampToValueAtTime(bedLevel(), now + DUCK_SECONDS);
}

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
  gain.connect(effects ?? output);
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
  gain.connect(effects ?? output);
  source.start(start);
}

const CUES: Partial<Record<Cue | SynthCue, () => void>> = {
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
  tick() {
    tone(880, 0, 0.09, "square", 0.08);
  },
  question() {
    tone(330, 0, 0.3, "triangle", 0.09, 990);
    noise(0, 0.12, 0.05, 2500);
  },
  right() {
    [523, 659, 784, 1047].forEach((note, i) =>
      tone(note, i * 0.07, 0.3, "triangle", 0.09),
    );
  },
  wrong() {
    tone(196, 0, 0.35, "sawtooth", 0.08, 130);
    tone(147, 0.3, 0.55, "sawtooth", 0.08, 90);
  },
  urgent() {
    tone(150, 0, 0.12, "sine", 0.18);
    tone(1200, 0, 0.06, "square", 0.05);
  },
  reveal() {
    for (let i = 0; i < 8; i += 1) noise(i * 0.05, 0.05, 0.05 + i * 0.01, 1500);
    tone(220, 0.4, 0.5, "triangle", 0.1);
  },
  // A rising call to start: play is open.
  go() {
    [523, 659, 784].forEach((note, i) =>
      tone(note, i * 0.11, 0.14, "square", 0.05),
    );
    tone(1046, 0.33, 0.6, "triangle", 0.08);
  },
  // A falling whistle: hands off.
  "time-up"() {
    tone(1400, 0, 0.5, "sine", 0.08, 700);
    noise(0, 0.2, 0.04, 2500);
  },
  winner() {
    [523, 523, 523, 698, 880, 1047].forEach((note, i) => {
      const at = [0, 0.14, 0.28, 0.45, 0.75, 0.95][i]!;
      const length = i > 3 ? 0.8 : 0.16;
      tone(note, at, length, "sawtooth", 0.06);
      tone(note / 2, at, length, "triangle", 0.08);
    });
    for (let i = 0; i < 24; i += 1) noise(0.95 + i * 0.04, 0.05, 0.03, 4000);
  },
  tension() {
    // About six seconds: a low swell climbs under ticks that come faster and
    // higher, so the room feels the moment coming round.
    tone(98, 0, 5.8, "sawtooth", 0.035, 196);
    let at = 0;
    for (let i = 0; at < 5.6; i += 1) {
      tone(700 + i * 40, at, 0.05, "square", 0.04);
      at += Math.max(0.12, 0.5 - i * 0.03);
    }
  },
  hit() {
    tone(1047, 0, 0.5, "triangle", 0.1);
    tone(1568, 0.05, 0.6, "sine", 0.07);
    noise(0, 0.05, 0.05, 5000);
  },
};

// What stands in for an effect that has no synthesised cue of its own.
const STAND_IN: Partial<Record<Cue, Cue | SynthCue>> = {
  screen: "chime",
  truth: "chime",
  squirm: "sting",
  sudden: "sting",
  accusation: "drum",
  solved: "stamp",
  unsolved: "stamp",
  claim: "right",
  freeze: "wrong",
  slip: "wrong",
  open: "lock",
  filed: "lock",
  report: "lock",
  fooled: "reveal",
};

const TUNES: Record<SynthTune, { bpm: number; bar: (n: number) => void }> = {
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
  playingNow += 1;
  if (timer !== null) clearInterval(timer);
  timer = null;
  bed?.source.stop();
  bed = null;
}

function startSynth(playing: (typeof TUNES)["lobby"]): void {
  beat = 0;
  playing.bar(beat++);
  timer = setInterval(() => playing.bar(beat++), (4 * 60_000) / playing.bpm);
}

function isMusicSlot(value: Tune): value is MusicSlot {
  return Object.prototype.hasOwnProperty.call(MUSIC_FILES, value);
}

function startTune(): void {
  stopTune();
  if (!context || !on || !tune) return;
  if (isMusicSlot(tune)) {
    const slot = tune;
    const { loop } = MUSIC_FILES[slot];
    if (!loop && playedOnce) return;
    const asked = playingNow;
    void loadSound(musicFile(slot)).then((buffer) => {
      if (asked !== playingNow || !buffer) return;
      const playing = playBuffer(buffer, bedLevel(), loop);
      if (!playing) return;
      bed = playing;
      playedOnce = !loop;
      playing.source.onended = () => {
        if (bed === playing) bed = null;
      };
      levelBed();
    });
    return;
  }
  if (tune !== "tutorial") {
    startSynth(TUNES[tune]);
    return;
  }
  const asked = playingNow;
  void loadSound(TUTORIAL_BED).then((buffer) => {
    if (asked !== playingNow) return;
    if (!buffer) {
      startSynth(TUNES.lobby);
      return;
    }
    bed = playBuffer(buffer, BED_VOLUME, true);
    levelBed();
  });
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
      output.connect(context.destination);
      effects = context.createGain();
      effects.connect(output);
    } catch {
      context = null;
    }
  }
  on = wanted && context !== null;
  // Muted here too, so a file cue already playing stops being heard.
  if (output) output.gain.value = on ? VOLUME : 0;
  if (on) {
    void context?.resume();
    // Fetched ahead, so no effect is late.
    void loadSound(TUTORIAL_BED);
    for (const { file, instead } of Object.values<Effect>(EFFECTS)) {
      void loadSound(file).then((buffer) => {
        if (!buffer && instead) void loadSound(instead);
      });
    }
  } else {
    endEffects(0);
    lastPlayed.clear();
    dippedUntil = 0;
  }
  startTune();
  speak();
  return on;
}

function fade(playing: (typeof sounding)[number], seconds: number): void {
  sounding = sounding.filter((other) => other !== playing);
  if (!context) return;
  const now = context.currentTime;
  const gain = playing.gain.gain;
  gain.setValueAtTime(gain.value, now);
  gain.linearRampToValueAtTime(0, now + seconds);
  playing.source.stop(now + seconds);
}

// Ends what the last screen left sounding. What began within `sparedMs` is the
// new screen's own.
export function endEffects(sparedMs = JUST_NOW_MS): void {
  const now = Date.now();
  for (const playing of sounding) {
    if (now - playing.at >= sparedMs) fade(playing, LEFT_BEHIND_SECONDS);
  }
}

// Whether the screen that has just arrived opened with a sound of its own.
export function playedJustNow(): boolean {
  return Date.now() - lastEffectAt < JUST_NOW_MS;
}

// A different game: nothing has sounded yet.
export function forgetMoments(): void {
  given.clear();
}

function startEffect(cue: Cue, made: Effect, buffer: AudioBuffer): void {
  if (!made.overlap) {
    for (const playing of sounding)
      if (playing.cue === cue) fade(playing, REPLACED_SECONDS);
  }
  while (sounding.length >= MOST_EFFECTS) fade(sounding[0], REPLACED_SECONDS);
  const gain = buffer === ready.get(made.file) ? made.gain : 1;
  const started = playBuffer(buffer, gain, false, 0, effects);
  if (!started) return;
  const playing = { ...started, cue, at: Date.now() };
  sounding.push(playing);
  started.source.onended = () => {
    sounding = sounding.filter((other) => other !== playing);
  };
  if (made.dipMs) {
    dippedUntil = Date.now() + made.dipMs;
    levelBed();
    setTimeout(levelBed, made.dipMs + 10);
  }
}

// Plays an effect. `moment` names something that happens once, so that a screen
// drawn again after a lost connection stays quiet about it. Returns how long
// until the sound's hit, for a picture that lands with it: 0 when nothing plays.
export function playCue(cue: Cue, moment?: string): number {
  if (moment !== undefined) {
    const key = `${cue}:${moment}`;
    if (given.has(key)) return 0;
    given.add(key);
  }
  if (!on) return 0;
  const now = Date.now();
  const made = (EFFECTS as Partial<Record<Cue, Effect>>)[cue];
  if (now - (lastPlayed.get(cue) ?? -Infinity) < (made?.gapMs ?? 0)) return 0;
  lastPlayed.set(cue, now);
  lastEffectAt = now;
  if (ENDS_TENSION.has(cue)) {
    for (const playing of sounding)
      if (playing.cue === "tension") fade(playing, REPLACED_SECONDS);
  }
  if (made) {
    const loaded =
      ready.get(made.file) ?? (made.instead && ready.get(made.instead));
    if (loaded) {
      startEffect(cue, made, loaded);
      return made.hitMs ?? 0;
    }
  }
  const synth = CUES[cue] ?? CUES[STAND_IN[cue] ?? cue];
  if (synth) synth();
  else if (made) {
    void loadSound(made.file)
      .then(
        (buffer) => buffer ?? (made.instead ? loadSound(made.instead) : null),
      )
      .then((buffer) => {
        if (buffer && Date.now() - now < TOO_LATE_MS)
          startEffect(cue, made, buffer);
      });
  }
  return 0;
}

export function playTune(next: Tune | null): void {
  if (next === tune) return;
  tune = next;
  playedOnce = false;
  startTune();
}

function hush(): void {
  speaking += 1;
  const previous = voice;
  voice = null;
  previous?.stop();
  levelBed();
}

export function stopVoice(): void {
  wanted = null;
  hush();
}

// Speaks the wanted line from where the screen already is in it.
function speak(): void {
  hush();
  if (!on || !wanted) return;
  const { url, zeroAt, rate } = wanted;
  const asked = speaking;
  if (rate !== 1 && context && output) {
    const audio = new Audio(url);
    audio.preload = "auto";
    audio.playbackRate = rate;
    audio.preservesPitch = true;
    const source = context.createMediaElementSource(audio);
    const gain = context.createGain();
    gain.gain.value = VOICE_VOLUME;
    source.connect(gain);
    gain.connect(output);
    const active = {
      stop: () => {
        audio.pause();
        audio.removeAttribute("src");
        audio.load();
        source.disconnect();
        gain.disconnect();
      },
    };
    const finish = () => {
      if (voice !== active) return;
      voice = null;
      active.stop();
      levelBed();
    };
    voice = active;
    audio.addEventListener(
      "loadedmetadata",
      () => {
        if (asked !== speaking || voice !== active) return;
        const late = Math.max(0, (Date.now() - zeroAt) / 1000);
        const from = late < WHOLE_IF_LATE_SECONDS ? 0 : late * rate;
        if (
          from >= audio.duration ||
          (from > 0 && (audio.duration - from) / rate < LEAST_LEFT_SECONDS)
        ) {
          finish();
          return;
        }
        audio.currentTime = from;
        void audio.play().catch(finish);
      },
      { once: true },
    );
    audio.addEventListener("ended", finish, { once: true });
    audio.addEventListener("error", finish, { once: true });
    levelBed();
    return;
  }
  void loadSound(url).then((buffer) => {
    if (asked !== speaking || !buffer) return;
    const late = Math.max(0, (Date.now() - zeroAt) / 1000);
    const from = late < WHOLE_IF_LATE_SECONDS ? 0 : late;
    if (from > 0 && buffer.duration - from < LEAST_LEFT_SECONDS) return;
    const line = playBuffer(buffer, VOICE_VOLUME, false, from);
    if (!line) return;
    const active = { stop: () => line.source.stop() };
    voice = active;
    line.source.onended = () => {
      if (voice !== active) return;
      voice = null;
      levelBed();
    };
    levelBed();
  });
}

// Speaks a line's file over lowered music, joining it part-way if it should
// already be under way. A file that is not there is silence.
export function playVoice(
  url: string,
  zeroAt: number = Date.now(),
  rate = 1,
): void {
  wanted = { url, zeroAt, rate };
  speak();
}

// Fetched ahead, so a line starts with its words.
export function loadVoices(urls: string[]): void {
  if (on) for (const url of urls) void loadSound(url);
}
