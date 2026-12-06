/* global window, setInterval, clearInterval */
/* Sound cues from the storyboard, made with Web Audio. Needs one tap or click to start. */
window.Sfx = (function () {
  "use strict";
  /* ---------- sound (Web Audio, starts on first tap) ---------- */
  let AC = null,
    OUT = null,
    muted = false,
    musicName = null,
    musicTimer = 0,
    beat = 0;
  function initAudio() {
    if (AC) return;
    try {
      const C = window.AudioContext || window.webkitAudioContext;
      AC = new C();
      OUT = AC.createGain();
      OUT.gain.value = 0.45;
      OUT.connect(AC.destination);
    } catch {
      AC = null;
    }
    if (AC && AC.state === "suspended") AC.resume();
  }
  function tone(f, at, dur, type, vol, f2) {
    if (!AC || muted) return;
    const t = AC.currentTime + (at || 0),
      o = AC.createOscillator(),
      g = AC.createGain();
    o.type = type || "sine";
    o.frequency.setValueAtTime(f, t);
    if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + dur);
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(vol || 0.15, t + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
    o.connect(g);
    g.connect(OUT);
    o.start(t);
    o.stop(t + dur + 0.05);
  }
  function noise(at, dur, vol, hp) {
    if (!AC || muted) return;
    const t = AC.currentTime + (at || 0),
      n = Math.floor(AC.sampleRate * dur),
      b = AC.createBuffer(1, n, AC.sampleRate),
      d = b.getChannelData(0);
    for (let k = 0; k < n; k++) d[k] = Math.random() * 2 - 1;
    const s = AC.createBufferSource(),
      g = AC.createGain(),
      fl = AC.createBiquadFilter();
    fl.type = "highpass";
    fl.frequency.value = hp || 1000;
    s.buffer = b;
    g.gain.setValueAtTime(vol || 0.1, t);
    g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
    s.connect(fl);
    fl.connect(g);
    g.connect(OUT);
    s.start(t);
  }
  const SFX = {
    tap() {
      tone(700, 0, 0.06, "square", 0.05);
    },
    lock() {
      tone(520, 0, 0.08, "square", 0.07);
      tone(780, 0.07, 0.1, "square", 0.06);
    },
    right() {
      [523, 659, 784].forEach((f, i) =>
        tone(f, i * 0.07, 0.18, "triangle", 0.12),
      );
    },
    wrong() {
      tone(220, 0, 0.3, "sawtooth", 0.07, 140);
    },
    drum() {
      for (let k = 0; k < 10; k++) noise(k * 0.045, 0.05, 0.07, 1800);
    },
    reveal() {
      for (let k = 0; k < 14; k++) noise(k * 0.04, 0.05, 0.06, 1800);
      noise(0.6, 0.9, 0.14, 3000);
      [392, 494, 587, 784].forEach((f) => tone(f, 0.6, 1.1, "triangle", 0.07));
    },
    ring() {
      for (let k = 0; k < 8; k++) {
        tone(880, k * 0.1, 0.06, "square", 0.05);
        tone(1175, k * 0.1 + 0.05, 0.05, "square", 0.04);
      }
    },
    clunk() {
      tone(90, 0, 0.25, "square", 0.14, 50);
      noise(0, 0.08, 0.1, 400);
    },
    sting() {
      [110, 131, 156].forEach((f) => tone(f, 0, 2.2, "sawtooth", 0.05));
      tone(55, 0, 2.4, "sine", 0.15);
    },
    type() {
      for (let k = 0; k < 7; k++)
        noise(k * 0.09 + Math.random() * 0.03, 0.03, 0.1, 2500);
      tone(1600, 0.7, 0.2, "sine", 0.05);
    },
    stamp() {
      tone(120, 0, 0.15, "square", 0.12, 60);
      noise(0, 0.1, 0.12, 300);
    },
    whoosh() {
      noise(0, 0.5, 0.08, 600);
    },
    chime() {
      tone(1046, 0, 0.5, "sine", 0.07);
      tone(1318, 0.12, 0.6, "sine", 0.06);
    },
    broom() {
      for (let k = 0; k < 4; k++) noise(k * 0.25, 0.22, 0.07, 900);
    },
    siren() {
      for (let k = 0; k < 4; k++) {
        tone(740, k * 0.5, 0.25, "triangle", 0.07);
        tone(587, k * 0.5 + 0.25, 0.25, "triangle", 0.07);
      }
    },
    pin() {
      tone(1400, 0, 0.04, "square", 0.06);
      noise(0, 0.03, 0.05, 3000);
    },
    unlock() {
      tone(300, 0, 0.08, "square", 0.1);
      tone(600, 0.08, 0.3, "triangle", 0.1);
    },
  };
  const sfx = (n) => {
    if (n && SFX[n]) SFX[n]();
  };
  const MUS = {
    lobby: {
      bpm: 96,
      bar(b) {
        const ch = [
            [349, 440, 523, 659],
            [294, 349, 440, 523],
            [392, 466, 587, 698],
            [262, 330, 392, 466],
          ][b % 4],
          sp = 60 / this.bpm;
        tone(ch[0] / 2, 0, sp * 1.8, "sine", 0.09);
        tone(ch[0] / 2, sp * 2.5, sp * 1.2, "sine", 0.07);
        ch.slice(1).forEach((f, i) => {
          tone(f, sp * (0.5 + i * 0.02), sp * 0.9, "triangle", 0.025);
          tone(f, sp * (2.5 + i * 0.02), sp * 0.9, "triangle", 0.02);
        });
        [0, 1, 2, 3].forEach((k) => noise(k * sp + sp / 2, 0.03, 0.02, 6000));
        tone([659, 587, 698, 523][b % 4] * 2, sp * 3, sp * 0.8, "sine", 0.02);
      },
    },
    band: {
      bpm: 120,
      bar(b) {
        const r = [262, 220, 294, 196][b % 4],
          sp = 60 / this.bpm;
        [0, 1, 2, 3].forEach((k) =>
          tone(
            k % 2 ? r * 1.5 : r / 2,
            k * sp,
            sp * 0.7,
            k % 2 ? "triangle" : "sine",
            k % 2 ? 0.04 : 0.09,
          ),
        );
        [0, 1, 2, 3].forEach((k) => {
          if (k % 2) noise(k * sp, 0.06, 0.04, 3000);
        });
        [r * 2, r * 2.5, r * 3, r * 2.5].forEach((f, k) =>
          tone(f, k * sp + sp / 2, sp * 0.4, "square", 0.015),
        );
      },
    },
    quiz: {
      bpm: 132,
      bar(b) {
        const sp = 60 / this.bpm;
        [0, 1, 2, 3].forEach((k) => {
          tone(k % 2 ? 196 : 98, k * sp, sp * 0.5, "sine", 0.07);
          noise(k * sp + sp / 2, 0.03, 0.02, 7000);
        });
        if (b % 2) tone(392, sp * 3, sp * 0.5, "triangle", 0.03);
      },
    },
    chase: {
      bpm: 152,
      bar() {
        const sp = 60 / this.bpm;
        [0, 1, 2, 3].forEach((k) => {
          tone([147, 175, 196, 175][k], k * sp, sp * 0.45, "square", 0.03);
          noise(k * sp, 0.025, 0.03, 5000);
        });
      },
    },
    bluff: {
      bpm: 100,
      bar(b) {
        const sp = 60 / this.bpm;
        tone(b % 2 ? 233 : 220, 0, sp * 3.5, "triangle", 0.04);
        [0, 1, 2, 3].forEach((k) => tone(110, k * sp, 0.12, "sine", 0.06));
      },
    },
    tension: {
      bpm: 70,
      bar() {
        const sp = 60 / this.bpm;
        [0, 1, 2, 3].forEach((k) => {
          tone(60, k * sp, 0.14, "sine", 0.16);
          tone(55, k * sp + 0.18, 0.12, "sine", 0.1);
        });
      },
    },
    truth: {
      bpm: 60,
      bar(b) {
        const sp = 60 / this.bpm;
        tone([220, 196, 175, 165][b % 4], 0, sp * 3.8, "sine", 0.06);
        tone([330, 294, 262, 247][b % 4], 0, sp * 3.8, "triangle", 0.025);
      },
    },
  };
  function startMusic(n) {
    if (n === musicName && musicTimer) return;
    clearInterval(musicTimer);
    musicTimer = 0;
    musicName = n;
    beat = 0;
    if (!AC || muted || !n || !MUS[n]) return;
    const m = MUS[n],
      barMs = (4 * 60000) / m.bpm;
    m.bar(beat++);
    musicTimer = setInterval(() => {
      if (!muted) m.bar(beat++);
    }, barMs);
  }

  return {
    init: initAudio,
    play: sfx,
    music: startMusic,
    ready: () => !!AC,
    mute: (m) => {
      muted = m;
      if (m) {
        clearInterval(musicTimer);
        musicTimer = 0;
        musicName = null;
      }
    },
  };
})();
