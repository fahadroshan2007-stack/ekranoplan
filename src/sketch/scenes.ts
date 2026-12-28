// One placeholder drawing per shot. Each is a pure function of progress p (0..1), never of time,
// so scrolling back redraws exactly the same picture. In phase 5 these are replaced by finished frames.
import { C, DATUM, ENG, NOSE, S, SKIN, WING, aim, bob, front, live, oblique, proj, record, shadow, side, stopRecord, sp, top, wrap, type Deg, type G, type Height, type OblOpts, type Part, type Proj, type V2, type V3 } from './km';
import { arrow, clamp, cushion, datum, dim, ease, flow, grain, lerp, line, linen, near, out, person, rnd, sea, seg, sky, spray, stamp, text, wave } from './kit';

import { HZ, foam, glide, open } from './pieces';
import { salt, tour } from './tour';

export type Scene = (g: G, p: number, f: number) => void;
const INK = C.ink, WHITE = '#f1f4f0', CX = NOSE - 46 * S;
const FLOAT = -2.4; // keel depth at rest, metres
const FLY = 2.6;

let photo: HTMLImageElement | null = null;
export const setPhoto = (i: HTMLImageElement) => { photo = i; };

// ---- declassified ---------------------------------------------------------------
const low = document.createElement('canvas');
/** draw through a low-resolution buffer: the grain "resolves" as cells rises */
function pixel(g: G, cells: number, draw: (g: G) => void) {
  const w = Math.max(16, Math.round(cells)), h = Math.round(w * 9 / 16);
  low.width = w; low.height = h;
  const x = low.getContext('2d')!; x.setTransform(w / 1600, 0, 0, h / 900, 0, 0); draw(x);
  g.save(); g.imageSmoothingEnabled = cells > 500; g.drawImage(low, 0, 0, w, h, 0, 0, 1600, 900); g.restore();
}
function dock(g: G, zoom: number, number?: string) {
  g.fillStyle = '#2c2f2f'; g.fillRect(0, 0, 1600, 900);
  g.save(); g.translate(CX, 500); g.scale(zoom, zoom); g.translate(-CX, -500);
  g.fillStyle = '#a7a8a2';
  g.beginPath(); g.moveTo(-6000, -6000); g.lineTo(9000, -6000); g.lineTo(9000, -400);
  for (let i = 0; i <= 60; i++) g.lineTo(9000 - i * 250, 190 - 120 * rnd(i * 2.3) - (i < 30 ? 0 : 200 * rnd(i)));
  g.fill();
  g.fillStyle = '#8f908b'; g.beginPath(); g.moveTo(-6000, 6000); for (let i = 0; i <= 60; i++) g.lineTo(-6000 + i * 250, 850 + 160 * rnd(i * 4.1)); g.lineTo(9000, 6000); g.fill();
  for (let i = 0; i < 46; i++) { const v = rnd(i * 9.1) * 90 + 90; g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(420 + rnd(i) * 1300, 40 + rnd(i * 3) * 90 - (i % 2 ? 0 : 240), 14 + 60 * rnd(i * 5), 10 + 34 * rnd(i * 7)); }
  g.fillStyle = '#7b7c78'; g.fillRect(560, 190, 34, 210); g.fillRect(1130, 170, 26, 170);
  g.fillStyle = 'rgba(0,0,0,.4)'; g.beginPath(); g.ellipse(CX - 8, 522, 480, 60, 0, 0, 7); g.fill();
  top(g, { mode: 'recon' });
  if (number) text(g, number, 1210, 500, { c: '#1b1d1d', size: 44, w: 800, align: 'center' });
  g.restore();
}
/** the real KH-8 photograph, turned so the craft sits in the home position */
const photoCache = document.createElement('canvas');
function realPhoto(g: G, a = 1, scale = 1) {
  if (photo?.complete && photo.naturalWidth && !photoCache.dataset.ok) { photoCache.width = 1600; photoCache.height = 900; photoCache.dataset.ok = '1'; paintPhoto(photoCache.getContext('2d')!, 1, 1); }
  if (!photoCache.dataset.ok) { dock(g, 1); return; }
  g.save(); g.globalAlpha *= a; g.translate(CX, 500); g.scale(scale, scale); g.drawImage(photoCache, -CX, -500, 1600, 900); g.restore();
}
function paintPhoto(g: G, a = 1, scale = 1) {
  if (!photo?.complete || !photo.naturalWidth) { dock(g, 1); return; }
  g.save(); g.globalAlpha *= a; g.fillStyle = '#2c2f2f'; g.fillRect(0, 0, 1600, 900);
  g.translate(CX, 500); g.scale(scale, scale); g.translate(1028 - CX, 14); g.rotate((147.6 * Math.PI) / 180);
  g.imageSmoothingEnabled = true;
  const x0 = 138, y0 = 56, w = 668, h = 556, z = 3.29; // scale set from the wing and tail spans in the photo
  g.save(); g.globalAlpha *= 0.55; g.scale(5, 5); g.drawImage(photo, x0, y0, w, h, x0 - 500, y0 - 335, w, h); g.restore();
  g.scale(z, z); g.drawImage(photo, x0, y0, w, h, x0 - 500, y0 - 335, w, h); g.restore();
}
function reconSea(g: G, p: number) {
  const s = g.createLinearGradient(0, 0, 0, 900); s.addColorStop(0, '#b0b1ac'); s.addColorStop(0.66, '#d6d6d0'); s.addColorStop(0.67, '#5d605e'); s.addColorStop(1, '#262929');
  g.fillStyle = s; g.fillRect(0, 0, 1600, 900);
  g.strokeStyle = 'rgba(230,230,224,.2)';
  for (let i = 0; i < 22; i++) { g.beginPath(); const y = 608 + i * i * 0.62; for (let x = 0; x <= 1600; x += 30) g.lineTo(x, y + wave(x + i * 90, p * 5 + live.t * 0.7 + i, 2 + i * 0.2)); g.stroke(); }
}
const marks = (g: G, x0: number, y0: number, x1: number, y1: number, l: number, c = WHITE) => {
  for (const [x, y, dx, dy] of [[x0, y0, 1, 1], [x1, y0, -1, 1], [x0, y1, 1, -1], [x1, y1, -1, -1]]) line(g, [[x + dx * l, y], [x, y], [x, y + dy * l]], c, 2.4);
};

// ---- drawings of other craft (metres, nose right) ---------------------------------
type Craft = (g: G, x: number, y: number, s: number, c?: { fill?: string; line?: string }) => void;
const shape = (parts: string[]): Craft => {
  const ps = parts.map((d) => new Path2D(d));
  return (g, x, y, s, c = {}) => { g.save(); g.translate(x, y); g.scale(-s, -s); g.lineWidth = 1.5 / s; g.lineJoin = 'round'; g.strokeStyle = c.line ?? INK; g.fillStyle = c.fill ?? SKIN.linen.hull; for (const q of ps) { if (c.fill !== 'none') g.fill(q); g.stroke(q); } g.restore(); };
};
const raketa = shape(['M0 2.4 C2 3 5 3.3 7 3.4 L8 4.6 L22 4.6 L23 3.4 L27 3.2 L27 1.4 L24 .9 L6 .9 Z', 'M9 4.4 L21 4.4 L21 3.7 L9 3.7 Z']);
const sm1 = shape(['M0 1 C4 2.2 14 2 20 1.4 L20 .7 L4 .3 Z', 'M7 1.2 L10 1.2 L10 .3 L7 .3 Z', 'M16 1.2 L19 1.2 L19 .3 L16 .3 Z', 'M15 1.6 L17 3 L18 3 L18 1.5 Z']);
const sm2 = shape(['M0 1 C4 2.2 14 2 19.5 1.5 L19.5 .8 L11 .2 L4 .3 Z', 'M7.5 1.5 L12 1.3 L12 .2 L7.5 .3 Z', 'M14.5 1.7 L17 4.4 L19 4.4 L19.4 1.6 Z', 'M16.6 4.4 L18.2 5.2 L19.4 5.2 L19.4 4.4 Z']);
const jumbo = shape(['M0 5.2 C1 8 4 10.6 9 11 L22 9 L60 8.8 L70.6 8 L70 7 L56 3.6 L8 3 C3 3.2 .4 4 0 5.2 Z', 'M56 8.8 L66 19.3 L70 19.3 L67 8.6 Z', 'M22 5 L46 6.4 L49 6.2 L34 4.4 Z', 'M23 3.4 L29 3.4 L29 1.4 L23 1.4 Z', 'M32 3.6 L38 3.6 L38 1.6 L32 1.6 Z']);
const lun = shape(['M0 4 C2 6.2 6 7 10 7.8 L13 8 L58 8 L73 7.4 L73 6.2 L46 1.6 L46 .7 L24 0 L8 .6 Z', 'M55 8 L64 14 L70.5 14 L72 7.4 Z', 'M62.5 13.8 L68 19.2 L72.4 19.2 L71.6 13.8 Z', 'M28 6 C30 7.2 38 7.2 46 5.8 L46 4.9 L28 5 Z', 'M28.6 6 L46 5.6 L47 3 L44 1 L33 .6 L28.4 3.6 Z', 'M12 8 L19 8 L20 6.8 L19 5.6 L12 5.6 L10.4 6.8 Z']);
const viceroy = shape(['M0 1.6 C2 2.8 5 3.2 8 3.1 L16 2.4 L16.8 1.9 L10 .6 L4 .4 Z', 'M13.6 2.6 L15.4 5.6 L17 5.6 L16.6 2.1 Z', 'M5 3.4 L8.4 3.2 L8.4 2.8 L5 2.9 Z']);
const x112 = shape(['M0 1 C2 1.8 5 1.8 8 1.2 L8 .7 L3 .3 Z', 'M6.6 1.3 L7.6 2.8 L8.6 2.8 L8.4 1 Z', 'M3 1.6 L6.6 1.3 L6.6 1 L3 1.2 Z']);
const airfish = shape(['M0 1.4 C2 2.8 6 3.2 9 2.8 L17 1.8 L17 1.1 L6 .4 Z', 'M13.6 2.2 L15.4 4.2 L17.2 4.2 L16.8 1.7 Z', 'M5 1.7 L12.6 1.7 L12.6 1.3 L5 1.3 Z']);
const ORL_BODY = 'M6 6.4 L40 6.2 L40 1.6 L30 .3 L14 0 L6 .7 Z', ORL_NOSE = 'M6 6.4 C4 6.8 2 5 .4 3.6 C0 3 .4 2.2 2 1.6 L6 .7 Z';
const ORL_TAIL = ['M40 6.2 L57 6.2 L58 5.2 L40 1.6 Z', 'M43 6.2 L51 14.4 L55.4 14.4 L57 6.1 Z', 'M46.5 14.9 L56.5 14.9 L57.6 14 L47 13.6 Z', 'M54 15.4 L58 15.9 L58 15.4 Z', 'M46.4 11 L46.9 11 L46.9 17.4 L46.4 17.4 Z'];
const ORL_WING = ['M19 3.4 L35 3 L35 2.3 L19 2.4 Z', 'M20 3.4 L35.4 3 L35 .9 L26 .4 L20 1.4 Z'];
const orlyonok = shape([ORL_NOSE, ORL_BODY, ...ORL_TAIL, ...ORL_WING]);
const orlFront = shape([ORL_NOSE, ORL_BODY, ...ORL_WING]), orlTail = shape(ORL_TAIL), orlBody = shape([ORL_BODY, ...ORL_TAIL, ...ORL_WING]), orlNose = shape([ORL_NOSE]);

// ---- shared scene pieces ------------------------------------------------------------
const depth = (g: G, y = DATUM, a = 1, t = 0) => { // hatch below the waterline on drawings
  g.save(); g.globalAlpha *= a;
  for (let i = 0; i < 7; i++) line(g, Array.from({ length: 41 }, (_, k) => [k * 40, y + 14 + i * i * 3.4 + wave(k * 40, t + live.t * 0.8 + i, 1.5 + i * 0.5)] as [number, number]), 'rgba(20,37,45,.28)', 1.1, [34 - i * 3, 14 + i * 9]);
  g.restore();
};
const paper = (g: G, t = 0) => { linen(g); depth(g, DATUM, 1, t); datum(g); };
const world = (g: G, t = 0, amp = 3, storm = 0) => { sky(g, storm); sea(g, DATUM, t, amp, storm); };
/** accent pressure under the wing in side view */
const under = (g: G, alt: number, a: number, s = S, nx = NOSE) => { const [x1, y0] = sp(37 + WING, 5.2, alt, s, nx), [x0] = sp(56 + WING, 0, 0, s, nx); cushion(g, x0, x1, y0, DATUM, a); };
const home = (g: G, mode: 'linen' | 'sea', alt = FLY) => side(g, { mode, alt });
/** reveal b over a, rising from the bottom of the frame */
function fill(g: G, k: number, a: () => void, b: () => void) {
  a(); if (k <= 0) return; const y = lerp(920, -20, k);
  g.save(); g.beginPath(); g.moveTo(-10, 910);
  for (let x = -10; x <= 1620; x += 20) g.lineTo(x, y + (k < 1 ? wave(x, k * 9, 9) : 0));
  g.lineTo(1620, 910); g.clip(); b(); g.restore();
}
const stamped = (g: G, a: number) => { stamp(g, 'DECLASSIFIED', 1180, 150, 40, -0.07, a * 0.8); grain(g, a * 0.9); };
const titleBlock = (g: G, x: number, y: number, s: number, strikes: number) => {
  g.save(); g.translate(x, y); g.scale(s, s); g.fillStyle = C.linenLight; g.fillRect(0, 0, 560, 190); g.strokeStyle = INK; g.lineWidth = 2; g.strokeRect(0, 0, 560, 190);
  for (const v of [48, 96, 144]) line(g, [[0, v], [360, v]], INK, 1.2);
  line(g, [[150, 0], [150, 190]], INK, 1.2); line(g, [[360, 0], [360, 190]], INK, 1.2);
  const rows: [string, string][] = [['Director', 'R. E. Alexeyev'], ['Chief designer', 'R. E. Alexeyev'], ['Lead engineer', 'V. Efimov'], ['Built at', 'Krasnoye Sormovo']];
  rows.forEach(([a, b], i) => { text(g, a, 12, 25 + i * 48, { size: 16 }); text(g, b, 164, 25 + i * 48, { size: 18, w: 600 }); });
  text(g, 'KM', 460, 82, { size: 84, w: 800, align: 'center' }); text(g, 'Korabl Maket', 460, 146, { size: 18, align: 'center' });
  if (strikes > 0) line(g, [[160, 26], [lerp(160, 312, seg(strikes, 0, 1)), 22]], '#5c2b22', 5);
  if (strikes > 1) line(g, [[160, 74], [lerp(160, 312, seg(strikes, 1, 2)), 70]], '#5c2b22', 5);
  if (strikes >= 1) text(g, '1968', 322, 24, { size: 14, w: 700, c: '#5c2b22' });
  if (strikes >= 2) text(g, '1975', 322, 72, { size: 14, w: 700, c: '#5c2b22' });
  g.restore();
};

/** sea and sky for a view from an angle: the horizon sits where that camera height puts it */
export const SCENES: Record<string, Scene> = {
  '1.1': (g, p, f) => { const e = ease(p); pixel(g, lerp(26, 900, e ** 2.2), (x) => dock(x, lerp(0.16, 1, e))); grain(g, 1.5, f); },
  '1.2': (g) => { realPhoto(g); grain(g, 0.5); },
  '1.3': (g, p, f) => {
    realPhoto(g, 1, lerp(1, 1.04, ease(p))); grain(g, 0.6, f);
    const e = out(p), l = lerp(400, 0, e);
    marks(g, 520 - l, 270 - l / 2, 1480 + l, 730 + l / 2, 46); dim(g, 520, 780, lerp(520, 1480, e), 780, p > 0.7 ? 'nose to tail' : '', WHITE, 1, 24);
    dim(g, 1096, 306, 1096, lerp(306, 690, e), p > 0.8 ? '37.6 m' : '', WHITE, 1);
  },
  '2.1': (g, p, f) => {
    pixel(g, 420, (x) => {
      reconSea(x, p); const nx = lerp(420, 1330, ease(p)), s = 4.6;
      side(x, { mode: 'recon', nx, s, alt: 1.6, y: 606, color: { hull: '#2b2e2e', top: '#333636', low: '#1d1f1f', line: '#1d1f1f' } });
      spray(x, nx - 40 * s, 606, 420, 26, 60, 4, 0.6, '#e6e6e0');
    });
    grain(g, 1.6, f);
  },
  '2.2': (g, p, f) => {
    const e = ease(seg(p, 0.35, 1)), ids = ['01', '02', '04', '07', '08'];
    g.fillStyle = '#161818'; g.fillRect(0, 0, 1600, 900);
    ids.forEach((id, i) => {
      const a = seg(p, i * 0.05, i * 0.05 + 0.1), last = i === 4, w = lerp(300, 1600, e), h = lerp(420, 900, e);
      const x = lerp(560 + (i % 3) * 330, 0, e), y = lerp(30 + ((i / 3) | 0) * 440, 0, e);
      if (e >= 1 && !last) return;
      g.save(); g.globalAlpha = a; g.beginPath(); g.rect(x, y, w, h); g.clip();
      const z = lerp(0.29, 1, e); g.translate(lerp(x + w / 2, 0, e), lerp(y + h / 2, 0, e)); g.scale(z, z); if (e < 1) g.translate(-CX * (1 - e), -500 * (1 - e));
      dock(g, 1, id); g.restore();
    });
    grain(g, 1.2, f);
  },
  'T2-3': (g, p, f) => {
    realPhoto(g); grain(g, 0.8, f);
    const e = ease(seg(p, 0.35, 0.95));
    if (e > 0) { g.save(); g.globalAlpha = e; linen(g); top(g, { mode: 'linen', alpha: seg(p, 0.6, 1) }); g.restore(); }
    top(g, { mode: 'ghost', draw: clamp(p * 1.7), alpha: 1 - seg(p, 0.85, 1) * 0 });
    grain(g, 0.8 * (1 - e), f);
  },

  // ---- design bureau
  '3.1': (g, p) => {
    paper(g, p * 6); const e = ease(p), lift = lerp(-1.1, 1.5, e), s = 27, nx = lerp(1290, 1360, e), y = DATUM - lift * s;
    for (const fx of [5, 22]) { const x = nx - fx * s; line(g, [[x, y - 0.9 * s], [x - 14, y + 1.5 * s]], INK, 5); line(g, [[x + 20, y + 1.5 * s], [x - 50, y + 1.55 * s]], INK, 9); arrow(g, x - 16, y + 1.4 * s, x - 16, y + 1.4 * s - 60 * e, INK, 3, e); }
    raketa(g, nx, y, s); near(g, DATUM, p * 6, 3, 0.26, '#7d98a1'); spray(g, nx - 120, DATUM, 620, 40, 70, 2, 0.5 * (1 - e * 0.7), INK);
    dim(g, nx + 30, DATUM, nx + 30, y - 0.9 * s, 'hull clear', INK, seg(p, 0.75, 1));
  },
  '3.2': (g, p) => {
    linen(g, '#b4c5ca'); const e = out(seg(p, 0, 0.3)), y0 = lerp(DATUM, 70, e); depth(g, y0, 1, p * 5); datum(g, y0);
    const s = lerp(1.2, 9.4, e), x = 1000, y = lerp(DATUM + 60, 520, e);
    g.save(); g.translate(x, y); g.scale(-s, -s); g.rotate(-0.07); const foil = new Path2D('M-46 0 C-44 8 -20 12 4 9 C24 6 40 2 46 0 C30 -2 -10 -4 -34 -3.4 C-42 -3 -46 -2 -46 0 Z');
    g.fillStyle = SKIN.linen.top; g.fill(foil); g.strokeStyle = INK; g.lineWidth = 2 / s; g.stroke(foil); g.restore();
    const v = seg(p, 0.35, 1), kn = Math.round(lerp(20, 66, v)), b = seg(p, 0.62, 1);
    for (let i = 0; i < 6; i++) flow(g, [[1560, 300 + i * 80], [1240, (i < 3 ? 280 : 340) + i * 74], [900, (i < 3 ? 270 : 360) + i * 74], [560, 320 + i * 80]], v * 2, 0.4, 2, INK);
    g.strokeStyle = INK; for (let i = 0; i < 170 * b; i++) { const u = rnd(i * 1.7), r = (4 + 17 * rnd(i * 3.1)) * (0.4 + u); g.globalAlpha = 0.75; g.lineWidth = 1.5; g.fillStyle = 'rgba(225,235,237,.8)'; g.beginPath(); g.arc(1330 - u * 780 * (0.5 + b / 2), 425 + u * 62 - rnd(i * 5.9) * 92 * (0.3 + u), r, 0, 7); g.fill(); g.stroke(); }
    g.globalAlpha = 1; text(g, `${kn} knots`, 1470, 790, { size: 64, w: 700, align: 'right' }); text(g, `${Math.round(kn * 1.852)} km/h`, 1470, 842, { size: 24, align: 'right' });
  },
  '3.3': (g, p) => {
    const e = ease(p), y0 = lerp(70, DATUM, e); linen(g); g.save(); g.globalAlpha = 0.5; g.fillStyle = '#9fb4bb'; g.fillRect(0, y0, 1600, 900); g.restore(); depth(g, y0, 1, p * 5); datum(g, y0);
    const s = lerp(4, 10.4, e), y = lerp(520, 470, e); g.save(); g.translate(1010, y); g.scale(-s, -s); g.rotate(-0.06);
    const foil = new Path2D('M-46 0 C-44 8 -20 12 4 9 C24 6 40 2 46 0 C30 -2 -10 -4 -34 -3.4 C-42 -3 -46 -2 -46 0 Z'); g.fillStyle = SKIN.linen.top; g.fill(foil); g.strokeStyle = INK; g.lineWidth = 2 / s; g.stroke(foil); g.restore();
    const a = seg(p, 0.6, 1); cushion(g, 560, 1450, 505, DATUM, a * 0.55); for (let i = 0; i < 4; i++) flow(g, [[1570, 250 + i * 50], [1280, 225 + i * 48], [900, 240 + i * 50], [540, 300 + i * 50]], p * 1.5, a * 0.9);
  },
  '4.1': (g, p) => vortexScene(g, 0, p),
  '4.2': (g, p) => vortexScene(g, ease(p), 1 + p),
  '4.3': (g, p) => {
    paper(g, p * 3); const e = ease(p), chord = lerp(62, 700, e), h = chord * 0.36, x = 1370, y = DATUM - h;
    cushion(g, x - chord, x, y, DATUM, 0.8);
    g.save(); g.translate(x - chord / 2, y - chord * 0.03); g.scale(-chord / 92, -chord / 92); const w = new Path2D('M-46 0 C-44 8 -20 12 4 9 C24 6 40 2 46 0 C30 -2 -10 -4 -34 -3.4 C-42 -3 -46 -2 -46 0 Z'); g.fillStyle = SKIN.linen.top; g.fill(w); g.strokeStyle = INK; g.lineWidth = 1.8 * 92 / chord; g.stroke(w); g.restore();
    dim(g, x - chord, y - chord * 0.17 - 26, x, y - chord * 0.17 - 26, e > 0.96 ? 'chord, about 17.6 m' : e < 0.04 ? '1 m' : 'chord'); dim(g, x + 34, DATUM, x + 34, y, 'height'); person(g, 660, DATUM, lerp(110, 72, e), INK);
  },
  '5.1': (g, p) => {
    paper(g, p * 2); const s = 13.4, row: [string, string, () => void][] = [
      ['SM-1', '1961', () => sm1(g, 960, 300, s)], ['SM-2', '1962', () => sm2(g, 1360, 300, s)],
      ['SM-5', '1963, quarter scale', () => side(g, { mode: 'linen', nx: 1420, s: 6, y: DATUM, alt: 0.5 })]];
    line(g, [[600, 304], [1440, 304]], INK, 1.2);
    row.forEach(([n, d, fn], i) => { const a = seg(p, i * 0.3, i * 0.3 + 0.28); if (a <= 0) return; g.save(); g.globalAlpha = a; g.translate((1 - out(a)) * -90, 0); fn(); const [x, y] = [[690, 340], [1095, 340], [870, 650]][i]; text(g, n, x, y, { size: 26, w: 700 }); text(g, d, x + 74, y + 2, { size: 17 }); g.restore(); });
    const c = seg(p, 0.93, 1); text(g, 'Lost 24 August 1964', 1420, 650, { size: 22, w: 700, align: 'right', a: c, c: '#5c2b22' });
  },
  '5.2': (g, p) => {
    paper(g, p * 3); const e = ease(seg(p, 0, 0.55)), s5 = lerp(6, 2.45, e), nx = lerp(1420, 760, e);
    const d = seg(p, 0.3, 0.95); if (d > 0) side(g, { mode: d >= 1 ? 'linen' : 'ghost', draw: d, alt: FLOAT });
    side(g, { mode: 'linen', nx, s: s5, alt: lerp(0.5, FLOAT, e), y: lerp(DATUM, 806, e) }); if (e > 0.9) text(g, 'SM-5, same scale', 776, 798, { size: 17 });
    near(g, DATUM, p * 3, 2, 0.3, '#7d98a1'); dim(g, 530, 334, 1468, 334, '92 m or 97.4 m', INK, seg(p, 0.85, 1));
  },
  '5.3': (g, p) => {
    const n = ease(seg(p, 0, 0.35)); paper(g, p * 4); g.save(); g.globalAlpha = n; linen(g, '#14252d'); g.restore();
    const c = '#a9bcc3', X = lerp(900, -900, p); g.save(); g.globalAlpha = n; g.fillStyle = '#0c181d'; g.beginPath(); g.moveTo(-20, DATUM);
    for (let x = -20; x <= 1640; x += 20) g.lineTo(x, DATUM - 40 - 70 * Math.abs(Math.sin((x + X) * 0.004)) - 26 * rnd(Math.floor((x + X) / 20))); g.lineTo(1640, DATUM); g.fill();
    for (let i = 0; i < 9; i++) { const lx = ((i * 260 + X * 1.0) % 2000 + 2000) % 2000 - 100; g.fillStyle = '#d9d5b4'; g.fillRect(lx, DATUM - 36 - 30 * rnd(i), 4, 4); line(g, [[lx + 2, DATUM + 8], [lx + 2, DATUM + 60]], 'rgba(217,213,180,.25)', 3); } g.restore();
    side(g, { mode: 'linen', alt: FLOAT, only: ['hull', 'fin', 'rudder'], alpha: 1 - n }); side(g, { mode: 'night', alt: FLOAT, only: ['hull', 'fin', 'rudder'], alpha: n });
    g.save(); g.globalAlpha = seg(p, 0.1, 0.45); g.beginPath(); const T: [number, number][] = [[4, 3], [9, 8.4], [15, 10.4], [26, 9.6], [44, 10], [66, 9.6], [78, 17], [90.6, 17], [92, 3.4]];
    T.forEach(([x, y], i) => { const v = sp(x, y, FLOAT); i ? g.lineTo(...v) : g.moveTo(...v); }); g.closePath(); g.fillStyle = '#1d3038'; g.fill(); g.strokeStyle = c; g.lineWidth = 1.5; g.stroke();
    for (let i = 0; i < 13; i++) { const x = 10 + i * 6.3; line(g, [sp(x, x > 74 ? 13 : 9, FLOAT), sp(x + 2, 3.4, FLOAT)], 'rgba(169,188,195,.35)', 1.2); } g.restore();
    datum(g, DATUM, n > 0.5 ? c : INK); g.save(); g.globalAlpha = n; near(g, DATUM, p * 8, 2, 0.75, '#101f26'); g.restore();
  },
  'T5-6': (g, p) => fill(g, ease(seg(p, 0.35, 1)), () => { const n = 1 - seg(p, 0, 0.3); paper(g); if (n > 0) { g.save(); g.globalAlpha = n; linen(g, '#14252d'); g.restore(); datum(g, DATUM, INK); } side(g, { mode: 'linen', alt: FLOAT, only: ['hull', 'fin', 'rudder'] }); side(g, { mode: 'linen', alt: FLOAT, alpha: seg(p, 0.05, 0.3) }); }, () => { world(g); home(g, 'sea', FLOAT); near(g); }),

  // ---- documentary
  // one lap of the craft: see tour.ts
  ...Object.fromEntries(['6.1', '6.2', '6.3', '6.4', '6.5', '6.6', '6.7'].map((id, i) => [id, (g: G, p: number) => tour(g, i, p)])),
  '7.1': (g, p) => {
    const e = ease(p), amp = lerp(2, 58, e), t = p * 16; sky(g, e * 0.8); sea(g, DATUM, t, 3 + e * 12, e); const jolt = Math.sin(t * 1.3) * e, alt = FLY + jolt * 1.2;
    const n = 12, x0 = sp(56 + WING, 0)[0], w = (sp(37 + WING, 0)[0] - x0) / n; for (let i = 0; i < n; i++) { const a = 1 - e * (0.25 + 0.75 * rnd(i + Math.floor(t * 1.5))); cushion(g, x0 + i * w, x0 + (i + 1) * w, sp(0, 5.2, alt)[1], DATUM + 60, a * 0.9); }
    side(g, { mode: 'sea', alt, rot: jolt * 0.035 }); near(g, DATUM + 4, t, amp, 0.95); const hit = clamp(e * 1.3 - 0.3); spray(g, 1330, DATUM - 14, 520, 190 * hit, 220, 3 + Math.floor(t), 0.95 * hit);
  },
  '7.2': (g, p) => {
    world(g, p * 9, 4); const up = ease(seg(p, 0.1, 0.62)), fall = seg(p, 0.7, 1) ** 1.8, alt = FLY + up * 20 - fall * 19, rot = up * 0.42 - fall * 0.66;
    const [x0] = sp(64, 0), [x1] = sp(20, 0); cushion(g, x0, x1, DATUM - 13 * S, DATUM, 0.5 * (1 - 0.55 * up)); text(g, 'ground effect ends about here', x1 + 14, DATUM - 13 * S, { c: WHITE, size: 17, a: seg(p, 0.15, 0.3) });
    side(g, { mode: 'sea', alt, rot, pivot: 40 }); const [ax, ay] = sp(37, 8, alt); arrow(g, ax, ay, ax, ay - lerp(170, 14, clamp(up * 1.05)), WHITE, 6, 1 - fall); arrow(g, ax + 40, ay + 60, ax + 40, ay + 60 + 150, '#12262c', 6, up);
    near(g, DATUM + 4, p * 9, 5); spray(g, 1180, DATUM, 620, 240 * seg(fall, 0.8, 1), 200, 6, seg(fall, 0.8, 1));
  },
  '7.3': (g, p) => {
    // three heights in one pull: the craft fills the frame, then a ship ahead, then a whole city beside the turn
    const z = Math.exp(lerp(Math.log(S), Math.log(0.034), ease(seg(p, 0, 0.62)))), km = z * 1000, X = lerp(CX, 660, ease(seg(p, 0.1, 0.62))), Y = lerp(500, 700, ease(seg(p, 0.1, 0.62)));
    const w = g.createLinearGradient(0, 0, 1600, 900); w.addColorStop(0, '#2c6068'); w.addColorStop(1, '#0c2c35'); g.fillStyle = w; g.fillRect(0, 0, 1600, 900);
    for (let i = 0; i < 90; i++) { const x = (rnd(i) * 1600 - live.t * 14 + 16000) % 1600, y = rnd(i * 2.9) * 900; line(g, [[x, y], [x + 40 * rnd(i * 7), y + 3]], 'rgba(230,240,236,.16)', 1.4); }
    const far = seg(p, 0.5, 0.68), R = 8.24 * km, r = ease(seg(p, 0.6, 0.97)), arc = (t: number): V2 => [X + R * Math.sin(t), Y - R + R * Math.cos(t)];
    if (far > 0) { // Manhattan, 21.6 km long and 3.7 km wide, at the scale of the turn
      g.save(); g.globalAlpha = far; g.translate(X + 1.74 * R, Y - R); g.rotate(-1.05); g.scale(km, km); g.fillStyle = 'rgba(221,226,222,.9)'; g.beginPath(); ([[-10.8, 0.1], [-10.2, 0.75], [-8.6, 1.35], [-6.9, 2.05], [-5.6, 1.5], [-3, 1.35], [0, 1.3], [2.6, 1.55], [4.6, 1.2], [6.2, 0.2], [8.4, 0.1], [10.2, 0.35], [10.8, -0.3], [9.6, -0.95], [6, -1.15], [2, -1.45], [-3, -1.55], [-7, -1.65], [-9.4, -1.0]] as V2[]).forEach((c, i) => (i ? g.lineTo(...c) : g.moveTo(...c))); g.fill();
      g.fillStyle = 'rgba(38,92,84,.85)'; g.fillRect(0.2, -0.35, 4, 0.8); g.restore();
      text(g, 'Manhattan, 21.6 km long', X + 1.74 * R - 110, Y - R + 356, { c: WHITE, size: 20, w: 600, a: far });
    }
    if (r > 0) { line(g, Array.from({ length: 70 }, (_, i) => arc((Math.PI * r * i) / 69)), C.air, 7); const a = seg(p, 0.86, 1); dim(g, X - 44, Y, X - 44, Y - 2 * R, 'about 16.5 km', WHITE, a, -16); }
    const near1 = seg(p, 0.12, 0.24) * (1 - seg(p, 0.42, 0.55)); if (near1 > 0) { const sx = X + 420 * z; g.save(); g.globalAlpha = near1; line(g, [[X + 50 * z, Y], [sx - 110 * z, Y]], WHITE, 2, [6, 10]); g.fillStyle = '#e6ebe6'; g.translate(sx, Y); g.scale(z, z); g.beginPath(); g.moveTo(-90, -16); g.lineTo(60, -16); g.lineTo(96, 0); g.lineTo(60, 16); g.lineTo(-90, 16); g.fill(); g.restore(); text(g, 'ship ahead', sx, Y + 16 * z + 30, { c: WHITE, size: 20, w: 600, a: near1, align: 'center' }); }
    const t = Math.PI * r, [cx, cy] = arc(t); if (z > 0.35) top(g, { mode: 'sea', cx: X, cy: Y, s: z });
    if (far > 0) { g.save(); g.globalAlpha = far; g.strokeStyle = WHITE; g.lineWidth = 2; g.beginPath(); g.arc(cx, cy, 22 + 3 * Math.sin(live.t * 3), 0, 7); g.stroke(); g.restore(); top(g, { mode: 'sea', cx, cy, s: 0.42, rot: -t, alpha: far }); text(g, 'the KM, enlarged', cx + 8, cy + 58, { c: WHITE, size: 17, a: far }); }
  },
  '7.4': salt,
  '7.5': (g, p) => {
    const e = ease(seg(p, 0.25, 0.75)), k = 1 - seg(p, 0.78, 0.92); sky(g, 0.1, 500); sea(g, 560, p * 14, 6, 0.1, 500);
    const o: OblOpts = { mode: 'sea', view: 'rear', height: 'level', cx: lerp(1000, 1060, e), cy: 640, s: lerp(9.6, 8.6, e), alt: lerp(-2.4, 4.4, e), nozzle: 1 - e, glow: [k, 1], cut: true }; shadow(g, o, 0.4 * e); foam(g, proj(o), o.alt!, 1 - e); oblique(g, o);
    const w = 1 - e; spray(g, 1260, 670, 760, 230 * w, 300, 31 + Math.floor(p * 40), 0.95 * w);
    for (let i = 0; i < 10; i++) { g.save(); g.globalAlpha = i < 8 ? 0.2 + 0.8 * k : 1; g.fillStyle = i < 8 && k < 0.5 ? WHITE : C.air; g.fillRect(1196 + i * 29, 812 - 34, 18, 34); g.restore(); } text(g, k > 0.5 ? 'ten engines' : 'two engines', 1478, 842, { c: WHITE, size: 20, w: 600, align: 'right' });
  },
  '7.6': (g, p) => {
    const e = ease(p), st = seg(p, 0.35, 1); sky(g, st, 560); const z = lerp(0.18, 1.35, e); g.fillStyle = `rgba(20,30,35,${0.85 * st})`; for (let i = 0; i < 16; i++) { g.beginPath(); g.ellipse(460 + i * 90, 60 + 60 * rnd(i), 190, 90 + 60 * rnd(i * 3), 0, 0, 7); g.fill(); }
    g.fillStyle = '#1d3a3d'; g.beginPath(); g.moveTo(1080 - 560 * z, 566); for (let i = 0; i <= 30; i++) { const u = i / 30; g.lineTo(1080 + (u - 0.5) * 1120 * z, 566 - Math.sin(u * Math.PI) * (250 + 34 * rnd(i * 2.2)) * z); } g.fill();
    sea(g, DATUM, p * 9, 5, st, 560); for (let i = 0; i < 90 * st; i++) { const x = 560 + rnd(i) * 1040, y = rnd(i * 3) * 540; line(g, [[x, y], [x - 10, y + 34]], 'rgba(220,232,230,.28)', 1.3); }
    const y = DATUM - 14 * 10; front(g, { mode: 'sea', cx: 1050, s: 10, alt: 2, rear: true, y: DATUM + 40 }); near(g, DATUM + 56, p * 9, 6); g.save(); g.globalAlpha = seg(p, 0.3, 0.5); line(g, [[560, y], [1480, y]], C.air, 3, [18, 12]); text(g, 'as high as it can work', 1480, y - 20, { c: WHITE, size: 20, w: 600, align: 'right' }); g.restore();
  },
  'T7-8': (g, p) => { fill(g, 1 - ease(seg(p, 0, 0.75)), () => { paper(g); side(g, { mode: 'linen', alt: FLY }); }, () => { world(g); home(g, 'sea'); near(g, DATUM + 4); }); stamped(g, seg(p, 0.7, 0.9)); },

  // ---- the fall, and after
  '8.1': (g, p) => { const e = ease(seg(p, 0, 0.45)); paper(g); side(g, { mode: 'linen', alt: FLY, alpha: 1 - e * 0.75 }); titleBlock(g, lerp(1240, 600, e), lerp(760, 330, e), lerp(0.42, 1.62, e), seg(p, 0.5, 0.95) * 2); stamped(g, 1 - e * 0.7); },
  '8.2': (g) => { paper(g); g.save(); g.globalAlpha = 0.3; side(g, { mode: 'ghost', alt: FLY, only: [] }); g.restore(); text(g, 'R. E. Alexeyev', 1468, 540, { size: 44, w: 700, align: 'right' }); text(g, '1916 to 1980', 1468, 582, { size: 22, align: 'right' }); grain(g, 0.9); },
  '8.3': (g, p) => {
    const fall = seg(p, 0, 0.3), day = Math.floor(seg(p, 0.4, 0.98) * 7), sink = seg(p, 0.4, 1); paper(g, p * 4); const alt = fall < 1 ? lerp(5, -2.6, fall ** 2) : lerp(-2.6, -25, sink ** 1.5), rot = fall < 1 ? 0.3 * (1 - fall ** 2) : -0.05 - sink * 0.12;
    side(g, { mode: 'linen', alt, rot }); g.save(); g.globalAlpha = 0.5; g.fillStyle = '#8fa6ae'; g.beginPath(); g.moveTo(0, 900); for (let x = 0; x <= 1600; x += 20) g.lineTo(x, DATUM + wave(x, p * 4, 3)); g.lineTo(1600, 900); g.fill(); g.restore(); depth(g, DATUM, 1, p * 4); datum(g);
    spray(g, 1300, DATUM, 520, 140 * Math.sin(seg(p, 0.24, 0.42) * Math.PI), 120, 8, Math.sin(seg(p, 0.24, 0.42) * Math.PI), INK);
    if (fall >= 1) for (let i = 0; i < 7; i++) { g.fillStyle = INK; g.globalAlpha = i < day ? 1 : 0.2; g.fillRect(1300 + i * 25, 180, 16, 34); } g.globalAlpha = 1; if (fall >= 1) text(g, 'about a week afloat', 1470, 240, { size: 18, align: 'right' }); stamped(g, 0.35); grain(g, 0.5);
  },
  'T8-9': (g, p) => { paper(g); stamped(g, 0.4 * (1 - seg(p, 0, 0.5))); const a = seg(p, 0.4, 1); g.save(); g.globalAlpha = a; orlyonok(g, 1390, DATUM + 24, 13); g.restore(); near(g, DATUM, 0, 2, 0.25, '#7d98a1'); },
  '9.1': (g, p) => {
    paper(g); const e = ease(seg(p, 0, 0.5)), o = ease(seg(p, 0.45, 0.85)), s = 13, nx = lerp(1390, 1330, e), y = lerp(DATUM + 24, DATUM - 34, e); g.save(); g.globalAlpha = e; g.fillStyle = '#aebfc4'; g.beginPath(); g.moveTo(-10, DATUM + 100); g.lineTo(1000, DATUM - 8); g.lineTo(1700, DATUM - 8); g.lineTo(1700, 920); g.lineTo(-10, 920); g.fill(); g.restore();
    line(g, [[-10, DATUM + 100], [1000, DATUM - 8], [1600, DATUM - 8]], INK, 1.5 * e + 0.01); orlBody(g, nx, y, s);
    g.save(); g.translate(nx - 6 * s, 0); g.scale(lerp(1, -0.55, o), 1); g.translate(-(nx - 6 * s), 0); orlNose(g, nx, y, s); g.restore();
    for (const x of [12, 27, 30]) { g.beginPath(); g.arc(nx - x * s, y + 0.8 * s * e, 0.85 * s * e, 0, 7); g.fillStyle = INK; g.fill(); } line(g, [[nx - 6 * s, y - 1.2 * s], [nx - 6 * s + 90 * o, DATUM - 8]], INK, 5 * o + 0.01);
    dim(g, nx - 58.1 * s, 350, nx, 350, '58.1 m', INK, seg(p, 0.85, 1)); if (o > 0.9) person(g, nx + 60, DATUM - 8, 1.8 * s, INK);
  },
  '9.2': (g, p) => {
    const b = seg(p, 0.35, 1), t = p * 14; linen(g); const s = 13, nx = lerp(1240, 1440, ease(p)), y = DATUM + 22 - Math.sin(p * 9) * 5; g.save(); g.translate(nx - 40 * s, y); g.rotate(-0.12 * ease(b)); g.translate(-(nx - 40 * s), -y);
    if (b > 0) for (let i = 0; i < 4; i++) flow(g, [[nx - 9 * s, y - 2.4 * s], [nx - 16 * s, y - 1.2 * s + i * 5], [nx - 28 * s, y + i * 8], [nx - 40 * s, y + 8 + i * 8]], t / 5, b, 5); orlFront(g, nx, y, s); g.restore();
    g.save(); const dx = -260 * ease(b), dy = 120 * b ** 1.6; g.translate(nx - 48 * s + dx, y + dy); g.rotate(-0.5 * b); g.translate(-(nx - 48 * s), -y); orlTail(g, nx, y, s); g.restore();
    near(g, DATUM + 6, t, 20, 0.6, '#8fa6ae'); depth(g, DATUM + 20, 1, t); spray(g, nx - 38 * s, DATUM, 300, 90 * b, 70, 12, b * 0.8, INK);
  },
  '9.3': (g, p) => { paper(g); const s = 12.2; g.save(); g.beginPath(); g.rect(0, 0, 1600, 900); g.clip(); g.beginPath(); g.rect(1440 - 75 * s * ease(p), 0, 1600, 900); g.clip(); lun(g, 1440, DATUM + 26, s, { fill: C.linenLight }); g.restore(); near(g, DATUM, 0, 2, 0.25, '#7d98a1'); dim(g, 1440 - 73.8 * s, 330, 1440, 330, '73.8 m', INK, seg(p, 0.85, 1)); },
  '10.1': (g, p) => {
    linen(g); const e = ease(p), rows: [number, string, [number, string, Craft, number][]][] = [
      [330, 'Alexeyev', [[840, 'KM, 1966', (x, a, b, s) => side(x, { mode: 'linen', nx: a, y: b, s }), 3.1], [1160, 'Orlyonok, 1972', orlyonok, 3.1], [1470, 'Lun, 1987', lun, 3.1]]],
      [610, 'Lippisch', [[840, 'X-112, 1963', x112, 11], [1160, 'AirFish 8', airfish, 11]]]];
    for (const [y, n, items] of rows) { const end = items[items.length - 1][0], x1 = lerp(580, end, e); line(g, [[580, y], [x1, y]], INK, 3); text(g, n, 580, y + 30, { size: 22, w: 700 }); for (const [x, l, c, s] of items) if (x1 >= x - 4) { c(g, x, y, s); text(g, l, x, y + 30, { size: 17, align: 'right' }); } }
    g.save(); g.globalAlpha = seg(p, 0.7, 1); text(g, 'No documented link', 1300, 508, { size: 17, align: 'center', w: 600 }); g.lineDashOffset = -live.t * 14; line(g, [[1190, 610], [1330, 610]], INK, 2, [4, 12]); g.lineDashOffset = 0; viceroy(g, 1470, 610, 11); line(g, [[1340, 610], [1476, 610]], INK, 3); text(g, 'Viceroy, 2026', 1470, 640, { size: 17, align: 'right' }); g.restore();
  },
  '10.2': (g, p) => {
    paper(g, p * 2); const e = ease(p), k = 930 / 596, x0 = 550, x = x0 + 930 * e, h = 10 * k, y = (u: number) => DATUM - h * Math.sin(clamp(u * 5) * Math.PI / 2) * Math.cos(clamp((u - 0.85) / 0.15) * Math.PI / 2);
    line(g, Array.from({ length: 80 }, (_, i) => [x0 + (930 * e * i) / 79, y((e * i) / 79) - 3] as [number, number]), C.air, 4); viceroy(g, x + 12, y(e), k); dim(g, x0, DATUM + 46, x0 + 930, DATUM + 46, '596 m, about 30 seconds', INK, 1, 24);
    side(g, { mode: 'linen', nx: x0 + 92 * k, y: 500, s: k }); text(g, 'KM, same scale', x0 + 92 * k + 18, 490, { size: 17 }); viceroy(g, 1330, 360, 20); text(g, 'Viceroy, enlarged', 1330, 390, { size: 17, align: 'right' });
  },
  '10.3': (g, p) => { const e = ease(p); linen(g); depth(g, DATUM, 1, p * 4); side(g, { mode: 'ghost', draw: clamp(e * 1.1), alt: FLY }); if (e > 0.9) side(g, { mode: 'linen', alt: FLY, alpha: seg(e, 0.9, 1) }); const w = Math.sin(p * Math.PI) * 26; line(g, Array.from({ length: 81 }, (_, i) => [i * 20, DATUM + wave(i * 20, p * 5, w)] as [number, number]), INK, 1.8); },
  'T10-11': (g, p) => fill(g, ease(p), () => { paper(g); side(g, { mode: 'linen', alt: FLY }); }, () => { world(g); under(g, FLY, 0.5); home(g, 'sea'); near(g, DATUM + 4); }),
};

/** wing seen from behind; k = 0 high in free air, 1 = close to the water */
function vortexScene(g: G, k: number, phase: number) {
  linen(g); const yw = lerp(330, 548, k), ys = lerp(880, DATUM, k), cx = 1010, half = 330; depth(g, ys, 1, phase * 3); datum(g, ys);
  const spread = lerp(0, 90, k), rx = lerp(105, 150, k), ry = lerp(105, 30, k), a = seg(phase, 0, 0.5);
  if (k > 0) cushion(g, cx - half, cx + half, yw + 10, ys, k * 0.95);
  for (const d of [-1, 1]) {
    const vx = cx + d * (half + 14 + spread), pts: [number, number][] = []; const turns = 3.1;
    for (let i = 0; i <= 90; i++) { const u = i / 90, th = Math.PI * 2 * turns * u + Math.PI / 2 - live.t * 1.6; pts.push([vx + d * Math.sin(th) * rx * u * lerp(1, 0.9, k), yw + Math.cos(th) * ry * u]); }
    g.save(); g.globalAlpha = a * lerp(1, 0.55, k); line(g, pts, C.air, lerp(5, 2.4, k)); g.restore();
    arrow(g, cx + d * 190, yw + 44, cx + d * (half - 10), yw + 34, INK, 2.5, (1 - k) * a);
  }
  for (const x of [-220, -75, 75, 220]) arrow(g, cx + x, yw - 14, cx + x, yw - lerp(70, 190, k), C.air, 6);
  g.fillStyle = SKIN.linen.top; g.strokeStyle = INK; g.lineWidth = 1.8; g.beginPath(); g.moveTo(cx - half, yw + 5); g.quadraticCurveTo(cx, yw - 22, cx + half, yw + 5); g.quadraticCurveTo(cx, yw + 16, cx - half, yw + 5); g.fill(); g.stroke();
  text(g, 'lift', cx + 96, yw - lerp(52, 172, k), { size: 19, w: 600 }); text(g, k > 0.5 ? 'less drag at the tips' : 'drag starts here', cx + half + spread + 20, yw - ry - 28, { size: 19, w: 600, align: 'center', a });
}

// ---- Inspect mode ------------------------------------------------------------------------
export interface View { yaw: number; tilt: number; s: number; at: V3 }
export interface InspectState extends View { tab: 'look' | 'wave'; wave: number; part: Part | null; focus: number }
export const WHOLE: View = { yaw: 22.5, tilt: 1, s: 8.7, at: [46, 6, 0] };
/** where the camera goes for each part. Phase 3 renders one sharp close-up from the same place. */
export const CLOSE: Record<Part, View> = {
  hull: { yaw: 337.5, tilt: 1, s: 13, at: [44, 4, 3] }, wings: { yaw: 45, tilt: 2, s: 21, at: [34, 6, 9] }, flaps: { yaw: 315, tilt: 2, s: 30, at: [43, 6, 10] }, floats: { yaw: 22.5, tilt: 1, s: 31, at: [37, 3.4, 18.8] },
  front: { yaw: 45, tilt: 1, s: 38, at: [14, 7, 8.7] }, nozzles: { yaw: 315, tilt: 1, s: 46, at: [20, 7, 8.7] }, pylon: { yaw: 22.5, tilt: 1, s: 46, at: [12, 10.8, 0] }, cruise: { yaw: 45, tilt: 1, s: 46, at: [12, 13.1, 0] },
  fin: { yaw: 337.5, tilt: 1, s: 27, at: [79, 11.5, 0] }, rudder: { yaw: 337.5, tilt: 1, s: 30, at: [89, 8, 0] }, stab: { yaw: 315, tilt: 2, s: 19, at: [84, 18.5, 0] }, elevators: { yaw: 315, tilt: 2, s: 22, at: [88.5, 18.5, 0] },
};
const LEVELS: Height[] = ['low', 'level', 'high'];
/** Mockup only: 16 fixed sketches around the craft at 3 heights stand in for the rendered frames. */
export const pose = (v: { yaw: number; tilt: number }) => { const a = (((Math.round(v.yaw / 22.5) % 16) + 16) % 16) * 22.5; return { ...(a <= 90 ? { view: 'front', deg: a } : a <= 180 ? { view: 'front', mirror: true, deg: 180 - a } : a <= 270 ? { view: 'rear', mirror: true, deg: a - 180 } : { view: 'rear', deg: 360 - a }) as { view: 'front' | 'rear'; mirror?: boolean; deg: Deg }, height: LEVELS[Math.round(clamp(v.tilt / 2) * 2)] }; };
export function inspect(g: G, s: InspectState, hits: Map<string, Path2D[]>) {
  record(g, hits);
  if (s.tab === 'look') {
    const v = pose(s), z = seg(s.focus, 0, 1); open(g, v.height, 2, 3, 0, lerp(HZ[v.height], HZ[v.height] - 40, z)); if (z > 0) { g.save(); g.globalAlpha = 0.55 * z; g.fillStyle = '#0a262e'; g.fillRect(0, 0, 1600, 900); g.restore(); }
    const o = aim({ mode: 'sea', ...v, s: s.s, alt: 2, hi: z > 0.5 ? s.part : null }, s.at, [960, 470]); shadow(g, o, 0.45); oblique(g, o); stopRecord(); return;
  }
  stopRecord(); // ---- raise the sea: waves, craft and people all share one scale
  const H = s.wave, w = clamp(H / 4), t = live.t * lerp(0.9, 1.5, w), Z = 12.2, Y = 610, amp = (H * Z) / 2, hz = 470; sky(g, w * 0.8, hz); sea(g, hz + 26, 2 + live.t * 0.4, 3 + w * 9, w, hz);
  const lift = 2.7 + 0.8 * w * Math.sin(live.t * 2.3), kick = w * w * 0.035 * Math.sin(live.t * 1.9 + 1), o = aim({ mode: 'sea', view: 'front', deg: 22.5, height: 'low', s: Z, alt: lift, pitch: kick }, [40, -lift, 0], [980, Y]), q = proj(o), y = (x: number) => Y + wave(x, t + live.t * 1.1 * 0 , amp);
  oblique(g, o); const [xa] = q(27.5, 5, 18.4), [xb] = q(45.5, 5, 18.4), n = 20, [, top0] = q(36, 5.1, 18.4); let hit = 0;
  for (let i = 0; i < n; i++) { const x0 = lerp(xb, xa, i / n), x1 = lerp(xb, xa, (i + 1) / n), yy = y((x0 + x1) / 2), gap = (yy - top0) / Z, calm = (Y - top0) / Z, leak = clamp((gap - calm) / 1.3 + w * w * 0.45 + 0.35 * w * Math.sin(i * 1.7 + live.t * 5)); const a = clamp(0.95 - leak * 0.95); cushion(g, x0, x1 + 0.6, top0, yy + 8, a); if (leak > 0.35) arrow(g, x0, yy - 10, x0 + 34 * leak, yy - 44 * leak, 'rgba(255,190,165,.9)', 3, leak * 0.8); if (gap < 2.4) hit++; }
  near(g, Y, t - live.t * 1.1, amp, 0.96); const [kx] = q(12, 0, 2), slam = clamp((y(kx) * -1 + Y) / Z - lift + 1.9); if (slam > 0 || hit > 2) spray(g, kx + 60, y(kx), 420, 60 + 120 * w, 130, 4, clamp(slam + hit * 0.06) * 0.9);
  // height staff with the three published limits
  const sx = 1462, m = (v: number) => Y + amp - v * Z; line(g, [[sx, Y + 90], [sx, m(4) - 8]], WHITE, 3); for (let i = 0; i <= 4; i++) { line(g, [[sx - 9, m(i)], [sx + 9, m(i)]], WHITE, 2); } line(g, [[sx + 14, m(0)], [sx + 14, m(H)]], C.air, 7); text(g, `${H.toFixed(1)} m`, sx, Y + 122, { c: WHITE, size: 20, w: 700, align: 'center' });
  const [px] = q(30, 9, 0); person(g, px, q(30, 8.6, 0)[1], 1.8 * Z, '#12262c');
}
