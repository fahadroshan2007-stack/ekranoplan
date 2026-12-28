// Shared drawing helpers for the placeholder frames. Virtual frame: 1600 x 900.
import { C, DATUM, live, type G } from './km';

/** phones show the picture small, so words inside it are drawn larger there */
export const labels = { scale: 1, right: 1600 };
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
/** progress of p inside the window a..b */
export const seg = (p: number, a: number, b: number) => clamp((p - a) / (b - a));
export const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
export const out = (t: number) => 1 - (1 - t) ** 3;
/** repeatable noise: same input, same output, so every frame is reproducible */
export const rnd = (i: number) => { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

const tile = (size: number, fn: (i: number) => [number, number, number, number]) => {
  const c = document.createElement('canvas'); c.width = c.height = size;
  const x = c.getContext('2d')!, d = x.createImageData(size, size);
  for (let i = 0; i < size * size; i++) d.data.set(fn(i), i * 4);
  x.putImageData(d, 0, 0); return c;
};
let grainTile: HTMLCanvasElement, weaveTile: HTMLCanvasElement;
const sheets = new Map<string, HTMLCanvasElement>();
/** full-frame textures are painted once and reused, which keeps scrolling smooth */
function sheet(key: string, w: number, h: number, fn: (g: G) => void) {
  let c = sheets.get(key); if (!c) { c = document.createElement('canvas'); c.width = w; c.height = h; fn(c.getContext('2d')!); sheets.set(key, c); } return c;
}
export function initTiles() {
  grainTile = tile(256, () => { const v = Math.random() * 255; return [v, v, v, 60]; });
  weaveTile = tile(128, (i) => { const x = i % 128, y = (i / 128) | 0; const v = ((x % 2) ^ (y % 2)) * 10 + Math.random() * 10; return [20, 37, 45, v]; });
}
export function grain(g: G, a = 1, frame = 0) {
  frame += Math.floor(live.t * 10);
  const c = sheet('grain', 1200, 760, (x) => { x.fillStyle = x.createPattern(grainTile, 'repeat')!; x.fillRect(0, 0, 1200, 760); });
  g.save(); g.globalAlpha *= Math.min(1, a); g.imageSmoothingEnabled = false; g.drawImage(c, (frame * 61) % 190, (frame * 97) % 190, 1000, 562, 0, 0, 1600, 900); g.restore();
}

export function linen(g: G, c = C.linen) {
  g.drawImage(sheet(c, 1600, 900, (x) => { x.fillStyle = c; x.fillRect(0, 0, 1600, 900); x.globalAlpha = 0.5; x.fillStyle = x.createPattern(weaveTile, 'repeat')!; x.fillRect(0, 0, 1600, 900); }), 0, 0, 1600, 900);
}
export function datum(g: G, y = DATUM, c = C.ink, w = 1.5, x0 = 0, x1 = 1600) { line(g, [[x0, y], [x1, y]], c, w); }

export function line(g: G, pts: [number, number][], c = C.ink, w = 1.5, dash: number[] = []) {
  g.save(); g.strokeStyle = c; g.lineWidth = w; g.lineJoin = 'round'; g.setLineDash(dash);
  g.beginPath(); pts.forEach((v, i) => (i ? g.lineTo(...v) : g.moveTo(...v))); g.stroke(); g.restore();
}
export function text(g: G, s: string, x: number, y: number, o: { c?: string; size?: number; w?: number; align?: CanvasTextAlign; a?: number } = {}) {
  g.save(); g.globalAlpha *= o.a ?? 1; g.fillStyle = o.c ?? C.ink; g.textAlign = o.align ?? 'left'; g.textBaseline = 'middle';
  const size = o.size ?? 17; g.font = `${o.w ?? 500} ${size <= 22 ? size * labels.scale : size}px "Archivo Variable", sans-serif`;
  if (labels.scale > 1) { const w = g.measureText(s).width; x = Math.min(x, labels.right - (g.textAlign === 'left' ? w : g.textAlign === 'center' ? w / 2 : 0)); }
  g.fillText(s, x, y); g.restore();
}
/** dimension line with end ticks */
export function dim(g: G, x0: number, y0: number, x1: number, y1: number, label: string, c = C.ink, a = 1, side = -18) {
  if (a <= 0) return;
  g.save(); g.globalAlpha *= a; line(g, [[x0, y0], [x1, y1]], c, 1.3);
  const n = Math.atan2(y1 - y0, x1 - x0) + Math.PI / 2, dx = Math.cos(n) * 8, dy = Math.sin(n) * 8;
  for (const [x, y] of [[x0, y0], [x1, y1]]) line(g, [[x - dx, y - dy], [x + dx, y + dy]], c, 1.3);
  const vert = Math.abs(x1 - x0) < 4;
  text(g, label, (x0 + x1) / 2 + (vert ? -side : 0), (y0 + y1) / 2 + (vert ? 0 : side), { c, align: vert ? 'left' : 'center', w: 600 });
  g.restore();
}

// ---- sea ---------------------------------------------------------------------
export const wave = (x: number, t: number, amp: number) =>
  amp * (0.6 * Math.sin(x * 0.0092 + t) + 0.28 * Math.sin(x * 0.021 - t * 1.4 + 1.3) + 0.14 * Math.sin(x * 0.051 + t * 2.1));

export function sky(g: G, storm = 0, horizon = DATUM - 26) {
  const mix = (a: number[], b: number[]) => `rgb(${a.map((v, i) => Math.round(lerp(v, b[i], storm))).join(',')})`;
  const s = g.createLinearGradient(0, 0, 0, horizon);
  s.addColorStop(0, mix([44, 78, 90], [22, 34, 40])); s.addColorStop(0.62, mix([122, 157, 162], [52, 68, 74])); s.addColorStop(1, mix([214, 222, 212], [96, 112, 114]));
  g.fillStyle = s; g.fillRect(-400, -400, 2400, horizon + 402);
}
export function sea(g: G, y = DATUM, t = 0, amp = 3, storm = 0, horizon = y - 26) {
  t += live.t * 1.1;
  const s = g.createLinearGradient(0, horizon, 0, Math.max(horizon + 60, 900));
  s.addColorStop(0, storm > 0.5 ? '#4b6468' : '#6f979a'); s.addColorStop(0.18, '#2a5b64'); s.addColorStop(1, '#0a262e');
  g.fillStyle = s; g.fillRect(-400, horizon, 2400, 1700);
  g.save(); g.lineWidth = 1.2;
  for (let i = 0; i < 26; i++) {
    const k = (i / 26) ** 1.7, yy = horizon + 4 + k * (900 - horizon);
    g.strokeStyle = `rgba(226,236,230,${0.09 + 0.1 * (1 - k)})`; g.beginPath();
    for (let x = -20; x <= 1620; x += 24) { const v = yy + wave(x * (1.7 - k) + i * 170, t + i, amp * (0.25 + k * 1.3)); x < 0 ? g.moveTo(x, v) : g.lineTo(x, v); }
    g.stroke();
  }
  g.restore();
}
/** water in front of the craft: hides whatever is below the surface */
export function near(g: G, y = DATUM, t = 0, amp = 3, a = 0.93, c = '#174650') {
  t += live.t * 1.1;
  g.save(); g.globalAlpha *= a;
  const s = g.createLinearGradient(0, y - amp, 0, 900); s.addColorStop(0, c); s.addColorStop(1, '#0a262e'); g.fillStyle = s;
  g.beginPath(); g.moveTo(-20, 1300);
  for (let x = -20; x <= 1640; x += 12) g.lineTo(x, y + wave(x, t, amp));
  g.lineTo(1640, 1300); g.fill();
  g.strokeStyle = 'rgba(232,240,234,.55)'; g.lineWidth = 1.6; g.beginPath();
  for (let x = -20; x <= 1640; x += 12) { const v = y + wave(x, t, amp); x < 0 ? g.moveTo(x, v) : g.lineTo(x, v); }
  g.stroke(); g.restore();
}
export function spray(g: G, x: number, y: number, w: number, h: number, n: number, seed: number, a = 0.8, c = '#eef4f0', back = 1) {
  g.save(); g.fillStyle = c;
  for (let i = 0; i < n; i++) {
    const u = (rnd(i + seed) + live.t * (0.35 + 0.4 * rnd(i * 2.3))) % 1, v = rnd(i * 3.7 + seed * 1.9), r = 1 + 4.5 * rnd(i * 7.1);
    g.globalAlpha = a * (1 - u * 0.8) * (live.t ? Math.min(1, (1 - u) * 6) : 1) * (0.3 + 0.7 * rnd(i * 5.3));
    g.beginPath(); g.arc(x - back * u * w, y - Math.sin(Math.min(1, u * 1.5) * Math.PI) * h * v, r * (0.6 + u), 0, 7); g.fill();
  }
  g.restore();
}

// ---- air is always the accent colour ------------------------------------------
export function cushion(g: G, x0: number, x1: number, y0: number, y1: number, a: number) {
  if (a <= 0 || y1 <= y0) return;
  const s = g.createLinearGradient(0, y0, 0, y1); s.addColorStop(0, `rgba(255,90,31,${0.95 * a})`); s.addColorStop(1, `rgba(255,90,31,${0.35 * a})`);
  g.fillStyle = s; g.fillRect(x0, y0, x1 - x0, y1 - y0);
}
export function flow(g: G, pts: [number, number][], phase: number, a = 1, w = 2.4, c = C.air) {
  g.save(); g.globalAlpha *= a; g.strokeStyle = c; g.lineWidth = w; g.lineCap = 'round'; g.setLineDash([26, 16]); g.lineDashOffset = -phase * 420 - live.t * 120;
  g.beginPath(); g.moveTo(...pts[0]);
  for (let i = 1; i < pts.length - 1; i++) g.quadraticCurveTo(...pts[i], (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2);
  g.lineTo(...pts[pts.length - 1]); g.stroke(); g.restore();
}
export function arrow(g: G, x0: number, y0: number, x1: number, y1: number, c = C.air, w = 4, a = 1) {
  if (a <= 0 || Math.hypot(x1 - x0, y1 - y0) < 6) return;
  const t = Math.atan2(y1 - y0, x1 - x0), h = 9 + w;
  g.save(); g.globalAlpha *= a; line(g, [[x0, y0], [x1 - Math.cos(t) * h * 0.8, y1 - Math.sin(t) * h * 0.8]], c, w);
  g.fillStyle = c; g.beginPath(); g.moveTo(x1, y1);
  g.lineTo(x1 - Math.cos(t - 0.45) * h, y1 - Math.sin(t - 0.45) * h); g.lineTo(x1 - Math.cos(t + 0.45) * h, y1 - Math.sin(t + 0.45) * h); g.fill(); g.restore();
}
export function person(g: G, x: number, y: number, h: number, c: string) {
  g.save(); g.fillStyle = c; g.beginPath(); g.arc(x, y - h * 0.88, h * 0.12, 0, 7); g.fill(); g.fillRect(x - h * 0.12, y - h * 0.74, h * 0.24, h * 0.74); g.restore();
}
export function stamp(g: G, s: string, x: number, y: number, size: number, rot: number, a: number, c = '#5c2b22') {
  if (a <= 0) return;
  g.save(); g.globalAlpha *= a; g.translate(x, y); g.rotate(rot); g.font = `800 ${size}px "Archivo Variable", sans-serif`;
  const w = g.measureText(s).width; g.strokeStyle = g.fillStyle = c; g.lineWidth = size * 0.09; g.strokeRect(-w / 2 - size * 0.4, -size * 0.75, w + size * 0.8, size * 1.5);
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(s, 0, size * 0.04); g.restore();
}
