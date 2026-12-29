// All sound is made here from filtered noise, so there is nothing to download and nothing to license.
import type { Shot } from './shots.ts';
type Mix = { sea: number; jets: number; wind: number; hiss: number };
let ctx: AudioContext | null = null, on = false, out: GainNode; const gains = {} as Record<keyof Mix, GainNode>;

function noise(a: AudioContext, brown: boolean) {
  const b = a.createBuffer(1, a.sampleRate * 6, a.sampleRate), d = b.getChannelData(0), n = d.length, lap = a.sampleRate; let v = 0;
  for (let i = 0; i < n; i++) { const w = Math.random() * 2 - 1; v = brown ? (v + 0.02 * w) / 1.02 : w; d[i] = brown ? v * 3.5 : w * 0.5; }
  for (let i = 0; i < lap; i++) { const k = i / lap; d[n - lap + i] = d[n - lap + i] * Math.sqrt(1 - k) + d[i] * Math.sqrt(k); }      // the end leans into the start, so the loop has no click
  const s = a.createBufferSource(); s.buffer = b; s.loop = true; s.loopStart = 1; s.start(); return s;
}
function build() {
  const a = (ctx = new AudioContext()); out = a.createGain(); out.gain.value = 0; out.connect(a.destination);
  const brown = noise(a, true), white = noise(a, false);
  const band = (name: keyof Mix, src: AudioNode, type: BiquadFilterType, f: number, q: number, g: number, sway = 0, every = 7) => {
    const b = a.createBiquadFilter(), t = a.createGain(); b.type = type; b.frequency.value = f; b.Q.value = q; t.gain.value = g; gains[name] ??= (() => { const x = a.createGain(); x.gain.value = 0; x.connect(out); return x; })();
    src.connect(b).connect(t).connect(gains[name]); if (sway) { const l = a.createOscillator(), k = a.createGain(); l.frequency.value = 1 / every; k.gain.value = g * sway; l.connect(k).connect(t.gain); l.start(); }
  };
  band('sea', brown, 'lowpass', 520, 0.3, 0.7, 0.45, 6.5); band('sea', white, 'bandpass', 1900, 0.5, 0.05, 0.7, 9);
  band('jets', brown, 'lowpass', 170, 0.8, 1.5); band('jets', white, 'bandpass', 640, 0.7, 0.10, 0.15, 3); band('jets', white, 'bandpass', 2900, 9, 0.10);
  band('wind', white, 'bandpass', 420, 0.8, 0.22, 0.6, 5); band('hiss', white, 'highpass', 5200, 0.2, 0.03);
}
const quiet: Mix = { sea: 0, jets: 0, wind: 0, hiss: 0 };
function mix(s: Shot, p: number, lab: boolean): Mix {
  if (lab) return { ...quiet, sea: 0.4, jets: 0.25 };
  if (s.look === 'recon') return { ...quiet, hiss: 1, sea: s.id === '2.1' ? 0.25 : 0 };
  if (s.id === '6.1') return { ...quiet, sea: 0.45, jets: 0.15 + 0.6 * p };
  if (s.id === '6.7') return { ...quiet, sea: 0.5, jets: 0.45 * (1 - p) };
  if (s.id === '7.2') return { sea: 0.3 + 0.4 * p, jets: p < 0.42 ? 0.6 : 0.1, wind: p < 0.42 ? 0.5 : 0.1, hiss: 0 };
  if (s.id === '7.3') return { ...quiet, wind: 0.6 * p, jets: 0.4 * (1 - p), sea: 0.2 * (1 - p) };
  if (s.id === '7.4') return { ...quiet, sea: 0.5 * (1 - p), jets: 0.35 + 0.3 * p };
  if (s.id === '7.1' || s.id === '7.6') return { sea: 0.7, jets: 0.4, wind: 0.75 * p, hiss: 0 };
  if (s.id === '8.3') return { sea: 0.55, jets: 0.5 * Math.max(0, 1 - p * 2.6), wind: 0.25, hiss: 0 };
  if (s.look === 'sea') return { ...quiet, sea: 0.45, jets: ['6.2', '6.3', '7.5'].includes(s.id) ? 0.85 : 0.5, wind: 0.15 };
  return { ...quiet, wind: 0.05 };
}
export function toggleSound() { if (!ctx) build(); on = !on; ctx!.resume(); out.gain.setTargetAtTime(on ? 0.5 : 0, ctx!.currentTime, 0.25); return on; }
export function hear(s: Shot, p: number, lab: boolean, end: boolean) { if (!on || !ctx) return; const m = end || document.hidden ? quiet : mix(s, p, lab); for (const k of Object.keys(gains) as (keyof Mix)[]) gains[k].gain.setTargetAtTime(m[k], ctx.currentTime, 0.18); }
document.addEventListener('visibilitychange', () => { if (on && ctx) out.gain.setTargetAtTime(document.hidden ? 0 : 0.5, ctx.currentTime, 0.15); });
