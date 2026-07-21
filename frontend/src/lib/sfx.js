// Synthesized chiptune SFX via the Web Audio API — no asset files, no licensing.
// Gated by a user setting (see SettingsContext). AudioContext is unlocked on the
// first user gesture to satisfy browser autoplay policies.

let ctx = null;
let enabled = true;

export function setSfxEnabled(v) {
  enabled = !!v;
}

export function isSfxEnabled() {
  return enabled;
}

function getCtx() {
  if (typeof window === "undefined") return null;
  if (!ctx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    ctx = new AC();
  }
  if (ctx.state === "suspended") ctx.resume().catch(() => {});
  return ctx;
}

// Attach one-time listeners so the audio context resumes after a user gesture.
export function initSfxUnlock() {
  if (typeof window === "undefined") return;
  const unlock = () => {
    getCtx();
    window.removeEventListener("pointerdown", unlock);
    window.removeEventListener("keydown", unlock);
  };
  window.addEventListener("pointerdown", unlock);
  window.addEventListener("keydown", unlock);
}

function blip(freq, start, dur, type = "square", vol = 0.1, slideTo = null) {
  const c = getCtx();
  if (!c) return;
  const t0 = c.currentTime + start;
  const osc = c.createOscillator();
  const gain = c.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, t0);
  if (slideTo) osc.frequency.exponentialRampToValueAtTime(slideTo, t0 + dur);
  gain.gain.setValueAtTime(0.0001, t0);
  gain.gain.exponentialRampToValueAtTime(vol, t0 + 0.012);
  gain.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
  osc.connect(gain);
  gain.connect(c.destination);
  osc.start(t0);
  osc.stop(t0 + dur + 0.03);
}

const N = {
  C5: 523.25, D5: 587.33, E5: 659.25, G5: 783.99,
  A5: 880, B5: 987.77, C6: 1046.5, D6: 1174.66, E6: 1318.51,
};

const SFX = {
  click: () => blip(620, 0, 0.045, "square", 0.04),
  toggle: () => blip(520, 0, 0.06, "square", 0.05),
  scan: () => blip(280, 0, 0.14, "sawtooth", 0.07, 920),
  collect: () => {
    blip(N.C5, 0, 0.08);
    blip(N.E5, 0.08, 0.08);
    blip(N.G5, 0.16, 0.14);
  },
  xp: () => {
    blip(N.B5, 0, 0.05, "square", 0.08);
    blip(N.D6, 0.05, 0.09, "square", 0.08);
  },
  quest: () => {
    blip(N.G5, 0, 0.08);
    blip(N.C6, 0.09, 0.15);
  },
  badge: () => {
    blip(N.C5, 0, 0.09);
    blip(N.E5, 0.09, 0.09);
    blip(N.G5, 0.18, 0.09);
    blip(N.C6, 0.27, 0.2);
  },
  levelup: () => {
    [N.C5, N.E5, N.G5, N.C6].forEach((f, i) => blip(f, i * 0.09, 0.1, "square", 0.1));
    blip(N.E6, 0.36, 0.34, "triangle", 0.11);
  },
  react: () => blip(880, 0, 0.06, "triangle", 0.08, 1250),
  error: () => blip(200, 0, 0.16, "sawtooth", 0.07, 110),
  rev: () => blip(90, 0, 0.14, "sawtooth", 0.09, 190),
};

export function playSfx(name) {
  if (!enabled) return;
  const fn = SFX[name];
  if (!fn) return;
  try {
    fn();
  } catch {
    /* ignore */
  }
}
