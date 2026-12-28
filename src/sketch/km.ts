// Flat 2D drawings of the KM for the mockup. Hand-drawn profiles in metres, nose at x = 0,
// keel at y = 0, y up. Proportions are eyeballed; phase 2 measures photographs.
// No 3D: the angled views are drafting-style obliques with fixed axes, painted as flat shapes.

export type G = CanvasRenderingContext2D;
export type Mode = 'linen' | 'sea' | 'recon' | 'ghost' | 'night' | 'dim';

/** seconds of idle motion. Stays 0 when motion is off, so every sketch is then a pure function of its frame. */
export const live = { t: 0 };
/** gentle rise and fall on the water, in metres */
export const bob = () => 0.16 * Math.sin(live.t * 1.25) + 0.07 * Math.sin(live.t * 2.1);

export const C = {
  air: '#ff5a1f',
  linen: '#c4d1d5', linenLight: '#d6e0e3', ink: '#14252d',
  recon: '#8b8d89', reconDark: '#1b1d1d',
};
export const DATUM = 610;
export const S = 10.2;
export const NOSE = 1468;

interface Skin { hull: string; top: string; low: string; dark: string; line: string; lw: number }
export const SKIN: Record<Mode, Skin> = {
  linen: { hull: '#d3dee1', top: '#dfe8ea', low: '#b9c8cd', dark: '#93a6ad', line: '#14252d', lw: 1.5 },
  sea: { hull: '#b9c2c0', top: '#dde2de', low: '#7f8e8f', dark: '#3a4b4f', line: '#2b3c40', lw: 0.8 },
  recon: { hull: '#c9cac6', top: '#e9e9e4', low: '#6d6f6c', dark: '#2a2c2c', line: '#2a2c2c', lw: 0.6 },
  ghost: { hull: 'transparent', top: 'transparent', low: 'transparent', dark: 'transparent', line: '#14252d', lw: 1.5 },
  dim: { hull: '#55696d', top: '#61767a', low: '#435559', dark: '#2c3b3f', line: '#33464b', lw: 0.8 },
  night: { hull: '#22353d', top: '#2b4049', low: '#1a2a31', dark: '#101c21', line: '#a9bcc3', lw: 1.3 },
};

// Offsets in metres from the first eyeballed sketch, corrected against the 1968 satellite photo.
export const WING = -9.5, ENG = -5, TOPENG = -4;
const p = (d: string, dx = 0) => { const a = new Path2D(); a.addPath(new Path2D(d), new DOMMatrix([1, 0, 0, 1, dx, 0])); return a; };

const SIDE = {
  fin: p('M67 8 L79 15.6 L89 15.6 L89.5 7.6 Z'),
  rudder: p('M86.4 15.3 L89 15.3 L91.3 7.8 L91.7 .7 L88.6 .7 L87.4 6 Z'),
  stab: p('M77.5 15.3 L85 22 L90 22 L90 15.3 Z'),
  elevators: p('M87.2 15.3 L88 22 L90 22 L90 15.3 Z'),
  hull: p('M0 4.2 C1 5.6 2.4 6.5 3.8 6.9 L4.8 7.2 L6.8 9 L9.8 9.2 C14 9 18 8.6 26 8.6 L70 8.4 C80 8.3 88 8.4 91 7.8 L91.4 6.9 C84 5.8 68 4.2 49 2.1 L48.8 .9 C42 .1 34 0 24 0 C14 0 7 .8 3.4 2.2 C1.8 2.9 .6 3.5 0 4.2 Z'),
  belly: p('M1.4 3.3 C10 2.4 28 2.4 48.9 2.5 L48.8 .9 C42 .1 34 0 24 0 C14 0 7 .8 3.4 2.2 Z'),
  glass: p('M9.2 7.7 L10.8 8.8 L12.8 8.95 L12.8 7.8 Z', TOPENG),
  wings: p('M36.5 6.2 C38 7.5 44 7.6 50 6.8 L54.5 6 L54.5 5.3 L37 5.2 Z', WING),
  floats: p('M37.5 6.4 L55 5.9 L56 3.4 L53 1.1 L42 .6 C39 .8 37.4 2 36.8 4 Z', WING),
  flaps: p('M0 .1 L6.4 -.25 L6.4 -.55 L0 -.6 Z'),
  front: p('M16.6 8.35 L23 8.35 L24.2 7.9 L24.2 6.5 L23 6.05 L16.6 6.05 L14.7 7.1 Z', ENG),
  intake: p('M16.6 8.35 L16.6 6.05 L14.7 7.1 Z', ENG),
  nozzles: p('M0 .72 L3.1 .5 L3.1 -.5 L0 -.72 Z'),
  pylon: p('M13.2 9.1 L15 12.2 L18.6 12.2 L18.6 8.9 Z', TOPENG),
  cruise: p('M12.6 14.3 L19.4 14.3 L21.6 13.7 L21.6 12.5 L19.4 11.95 L12.6 11.95 L10.9 13 Z', TOPENG),
  radome: p('M13.9 14.3 C13.9 16 17.6 16 17.6 14.3 Z', TOPENG),
};
export type Part = 'hull' | 'wings' | 'flaps' | 'floats' | 'front' | 'nozzles' | 'pylon' | 'cruise' | 'fin' | 'rudder' | 'stab' | 'elevators';

const both = (d: string, dx: number) => { const a = p(d, dx); a.addPath(new Path2D(d), new DOMMatrix([1, 0, 0, -1, dx, 0])); return a; };
const EZ = [5, 7.5, 10, 12.5];
export const TOP = {
  wings: both('M36.5 3 L36.5 18 L55 18 L55 3 Z', WING),
  floats: both('M36 17.7 L56 17.7 L56 18.8 L36.6 18.8 Z', WING),
  flaps: both('M50.6 3.6 L55 3.6 L55 10.4 L50.6 10.4 Z M50.6 10.8 L55 10.8 L55 17.5 L50.6 17.5 Z', WING),
  front: both('M19 3 L19 13.6 L23 13.6 L23 3 Z ' + EZ.map((z) => `M16.4 ${z - 1.05} L24.2 ${z - 1.05} L24.2 ${z + 1.05} L16.4 ${z + 1.05} L15 ${z} Z`).join(' '), ENG),
  nozzles: both(EZ.map((z) => `M24.2 ${z - 0.75} L27.2 ${z - 0.55} L27.2 ${z + 0.55} L24.2 ${z + 0.75} Z`).join(' '), ENG),
  hull: p('M0 0 C2 -1.9 6 -3 12 -3.3 L58 -3.4 C74 -3 86 -1.4 91.6 -.3 L91.6 .3 C86 1.4 74 3 58 3.4 L12 3.3 C6 3 2 1.9 0 0 Z'),
  stabA: p('M77.5 0 L85 18.5 L90 18.5 L90 0 Z'),
  stabB: p('M77.5 0 L85 -18.5 L90 -18.5 L90 0 Z'),
  elevators: both('M87.4 .4 L87.9 18.5 L90 18.5 L90 .4 Z', 0),
  fin: p('M67 -.35 L91.6 -.35 L91.6 .35 L67 .35 Z'),
  cruise: both('M12.4 .6 L21.4 .7 L21.4 2.7 L12.4 2.9 L11 1.7 Z', TOPENG),
};

export interface SideOpts {
  mode: Mode; nx?: number; y?: number; s?: number; alt?: number; rot?: number; pivot?: number;
  nozzle?: number; flap?: number; hi?: Part | null; skip?: string[]; only?: string[]; alpha?: number;
  /** 0..1 outline drawing progress */
  draw?: number; color?: Partial<Skin>;
}

/** while set, every named part drawn is also stored as a clickable outline */
let rec: { inv: DOMMatrix; map: Map<string, Path2D[]> } | null = null;
export const record = (g: G, map: Map<string, Path2D[]>) => { map.clear(); rec = { inv: g.getTransform().inverse(), map }; };
export const stopRecord = () => { rec = null; };

function paint(g: G, path: Path2D, fill: string, k: Skin, s: number, draw = 1, stroke = true, n?: string | null) {
  if (rec && n) { const q = new Path2D(); q.addPath(path, rec.inv.multiply(g.getTransform())); const l = rec.map.get(n) ?? []; l.push(q); rec.map.set(n, l); }
  if (fill !== 'transparent' && draw >= 1) { g.fillStyle = fill; g.fill(path); }
  if (stroke) {
    g.strokeStyle = k.line; g.lineWidth = k.lw / s; g.lineJoin = 'round';
    if (draw < 1) g.setLineDash([210 * draw, 400]);
    g.stroke(path); g.setLineDash([]);
  }
}

/** Side elevation. nx,y = screen position of the nose at keel level; alt = keel height above the datum. */
export function side(g: G, o: SideOpts) {
  const { nx = NOSE, y = DATUM, s = S, alt = 0, rot = 0, pivot = 42, nozzle = 0, flap = 0, draw = 1 } = o;
  const k = { ...SKIN[o.mode], ...o.color };
  const show = (n: string) => (!o.only || o.only.includes(n)) && !o.skip?.includes(n);
  const col = (n: Part, c: string) => (o.hi === n ? C.air : c);
  g.save();
  if (o.alpha !== undefined) g.globalAlpha *= o.alpha;
  g.translate(nx, y - (alt + (o.mode === 'sea' ? bob() : 0)) * s); g.scale(-s, -s);
  g.translate(pivot, 3); g.rotate(-rot); g.translate(-pivot, -3);
  const P = (n: Part, path: Path2D, c: string, st = true) => show(n) && paint(g, path, col(n, c), k, s, draw, st, n);
  P('fin', SIDE.fin, k.hull); P('rudder', SIDE.rudder, k.low);
  P('stab', SIDE.stab, k.top); P('elevators', SIDE.elevators, k.hull);
  P('pylon', SIDE.pylon, k.low);
  if (show('hull')) {
    paint(g, SIDE.hull, col('hull', k.hull), k, s, draw, true, 'hull');
    if (draw >= 1) paint(g, SIDE.belly, o.hi === 'hull' ? C.air : k.low, k, s, 1, o.mode !== 'recon');
    if (draw >= 1) paint(g, SIDE.glass, k.dark, k, s);
  }
  if (show('cruise')) { paint(g, SIDE.radome, k.top, k, s, draw); }
  P('cruise', SIDE.cruise, k.hull);
  if (show('flaps')) {
    g.save(); g.translate(54.5 + WING, 5.9); g.rotate(-flap * 0.6);
    paint(g, SIDE.flaps, col('flaps', k.low), k, s, draw, true, 'flaps'); g.restore();
  }
  P('wings', SIDE.wings, k.top); P('floats', SIDE.floats, k.hull);
  P('front', SIDE.front, k.hull);
  if (show('front') && draw >= 1) paint(g, SIDE.intake, k.low, k, s);
  if (show('nozzles')) {
    g.save(); g.translate(24.2 + ENG, 7.2); g.rotate(-nozzle * 0.52);
    paint(g, SIDE.nozzles, col('nozzles', k.dark), k, s, draw, true, 'nozzles'); g.restore();
  }
  g.restore();
}

/** Screen point for a side-view point in metres. */
export const sp = (x: number, y: number, alt = 0, s = S, nx = NOSE, base = DATUM): [number, number] => [nx - x * s, base - (y + alt) * s];

export interface TopOpts { mode: Mode; cx?: number; cy?: number; s?: number; rot?: number; draw?: number; alpha?: number; hi?: Part | null; skip?: string[] }
/** Plan view. cx,cy = screen position of the craft's middle (x = 46 m). */
export function top(g: G, o: TopOpts) {
  const { cx = NOSE - 46 * S, cy = 500, s = S, rot = 0, draw = 1 } = o;
  const k = SKIN[o.mode];
  g.save(); if (o.alpha !== undefined) g.globalAlpha *= o.alpha;
  g.translate(cx, cy); g.rotate(rot); g.scale(-s, s); g.translate(-46, 0);
  const f = (n: Part, path: Path2D, c: string) => !o.skip?.includes(n) && paint(g, path, o.hi === n ? C.air : c, k, s, draw, true, n);
  f('wings', TOP.wings, k.top); f('flaps', TOP.flaps, k.hull); f('floats', TOP.floats, k.hull);
  f('front', TOP.front, k.hull); f('nozzles', TOP.nozzles, k.dark);
  f('hull', TOP.hull, k.hull);
  f('stab', TOP.stabA, k.top); f('stab', TOP.stabB, k.low); f('elevators', TOP.elevators, k.hull);
  f('fin', TOP.fin, k.dark); f('cruise', TOP.cruise, k.top);
  g.restore();
}

const Fr = {
  stab: p('M0 15.5 L18.5 22.1 L18.5 21.6 L0 14.6 L-18.5 21.6 L-18.5 22.1 Z'),
  fin: p('M-.5 8.4 L-.35 15.6 L.35 15.6 L.5 8.4 Z'),
  wings: both2('M3.2 6.7 L18.4 6 L18.4 5.3 L3.2 5.5 Z'),
  floats: both2('M17.9 6.4 L18.9 6.4 L18.9 1.7 L18.4 .6 L17.9 1.7 Z'),
  stub: both2('M3.2 7.3 L13 7.4 L13 6.9 L3.2 6.7 Z'),
  hull: p('M-3.4 7.6 C-3.3 8.8 -1.6 9.2 0 9.2 C1.6 9.2 3.3 8.8 3.4 7.6 L3.4 3 L0 0 L-3.4 3 Z'),
  glass: p('M-1.9 8.1 L-1.5 8.9 L1.5 8.9 L1.9 8.1 Z'),
  pylon: p('M-1.1 9 L-1.4 12.4 L1.4 12.4 L1.1 9 Z'),
  radome: p('M-1.3 14.2 C-1.3 16 1.3 16 1.3 14.2 Z'),
  rudder: p('M-.4 .7 L.4 .7 L.4 15 L-.4 15 Z'),
};
function both2(d: string) { const a = new Path2D(d); a.addPath(new Path2D(d), new DOMMatrix([-1, 0, 0, 1, 0, 0])); return a; }

export interface FrontOpts { mode: Mode; cx?: number; y?: number; s?: number; alt?: number; rear?: boolean; roll?: number; lit?: number[]; hi?: Part | null; only?: string[] }
/** Head-on (or tail-on) view. lit = brightness per engine, 8 front then 2 cruise. */
export function front(g: G, o: FrontOpts) {
  const { cx = 1000, y = DATUM, s = 17, alt = 0, rear = false, roll = 0, lit } = o;
  const k = SKIN[o.mode];
  const show = (n: string) => !o.only || o.only.includes(n);
  g.save(); g.translate(cx, y - (alt + (o.mode === 'sea' ? bob() : 0)) * s); g.scale(s, -s); g.rotate(roll);
  const f = (n: Part, path: Path2D, c: string) => show(n) && paint(g, path, o.hi === n ? C.air : c, k, s, 1, true, n);
  const eng = (z: number, ey: number, i: number, n: Part) => {
    if (!show(n)) return;
    const e = new Path2D(); e.arc(z, ey, 1.18, 0, 7);
    paint(g, e, o.hi === n ? C.air : k.hull, k, s, 1, true, n);
    const h = new Path2D(); h.arc(z, ey, 0.82, 0, 7); paint(g, h, k.dark, k, s);
    if (!rear && o.mode === 'sea') { g.save(); g.strokeStyle = k.hull; g.globalAlpha *= 0.5; g.lineWidth = 0.07; g.beginPath(); for (let j = 0; j < 9; j++) { const u = live.t * 9 + j * 0.698; g.moveTo(z + 0.2 * Math.cos(u), ey + 0.2 * Math.sin(u)); g.lineTo(z + 0.76 * Math.cos(u + 0.3), ey + 0.76 * Math.sin(u + 0.3)); } g.stroke(); g.restore(); }
    const v = lit?.[i] ?? 0;
    if (v > 0.01) { g.save(); g.globalAlpha *= v; g.fillStyle = C.air; g.beginPath(); g.arc(z, ey, 0.7, 0, 7); g.fill(); g.restore(); }
  };
  const engines = () => {
    f('front', Fr.stub, k.low);
    EZ.forEach((z, i) => { eng(-z, 7.2, 3 - i, 'front'); eng(z, 7.2, 4 + i, 'front'); });
  };
  const tail = () => { f('fin', Fr.fin, k.low); if (rear) f('rudder', Fr.rudder, k.low); f('stab', Fr.stab, k.top); };
  const wing = () => { f('wings', Fr.wings, k.hull); f('floats', Fr.floats, k.top); };
  const cruise = () => { f('pylon', Fr.pylon, k.low); if (show('cruise')) paint(g, Fr.radome, k.top, k, s); eng(-1.7, 13.1, 8, 'cruise'); eng(1.7, 13.1, 9, 'cruise'); };
  if (rear) { cruise(); engines(); f('hull', Fr.hull, k.hull); wing(); tail(); }
  else { tail(); wing(); f('hull', Fr.hull, k.hull); if (show('hull')) paint(g, Fr.glass, k.dark, k, s); engines(); cruise(); }
  g.restore();
}

// ---- fixed drafting views -------------------------------------------------
// A small fixed set of drafting angles (every 22.5 degrees, three camera heights), painted as flat
// shapes on the 2D canvas. The finished site shows rendered frames instead.
export type V2 = [number, number];
export type V3 = [number, number, number];
export type Height = 'low' | 'level' | 'high';
export type Deg = 0 | 22.5 | 45 | 67.5 | 90;
const TILT: Record<Height, number> = { low: 0.07, level: 0.24, high: 0.56 };
export interface OblOpts {
  mode: Mode; view: 'front' | 'rear'; deg?: Deg; height?: Height; cx?: number; cy?: number; s?: number; alt?: number; mirror?: boolean;
  hi?: Part | null; nozzle?: number; glow?: [number, number];
  /** hide what is under the water surface (0 = mean sea level) */
  cut?: boolean; clear?: Part[]; clearA?: number; pitch?: number;
  /** drawn after the far side and hull, before the near wing */
  between?: (q: Proj) => void;
}
export type Proj = (x: number, y: number, z: number) => V2;
/** Screen position for a point: x metres aft of the nose, y metres above the keel, z metres toward the viewer. cy is sea level amidships. */
export function proj(o: OblOpts): Proj {
  const { view, deg = 45, height = 'level', cx = 1000, cy = 560, s = 10, alt = 0, mirror = false, cut = false, pitch = 0 } = o;
  const h = (deg * Math.PI) / 180, e = TILT[height], f = view === 'front' ? 1 : -1, m = mirror ? -1 : 1;
  const a: V2 = [-Math.cos(h), -f * Math.sin(h) * Math.sin(e)], b: V2 = [-f * Math.sin(h), Math.cos(h) * Math.sin(e)], c = -Math.cos(e);
  return (x, y, z) => { let up = y + alt + (42 - x) * pitch; if (cut && up < 0) up = 0; return [cx + m * s * ((x - 46) * a[0] + z * b[0]), cy + s * ((x - 46) * a[1] + z * b[1] + up * c)]; };
}
/** move the view so that craft point at lands on screen point to */
export function aim(o: OblOpts, at: V3, to: V2): OblOpts { const [x, y] = proj({ ...o, cx: 0, cy: 0, cut: false })(...at); return { ...o, cx: to[0] - x, cy: to[1] - y }; }

export const wrap = (pts: V2[]): V2[] => { // outline around a cloud of points
  const v = [...pts].sort((a, b) => a[0] - b[0] || a[1] - b[1]), half = (l: V2[]) => { const r: V2[] = []; for (const p of l) { while (r.length > 1 && (r[r.length - 1][0] - r[r.length - 2][0]) * (p[1] - r[r.length - 2][1]) - (r[r.length - 1][1] - r[r.length - 2][1]) * (p[0] - r[r.length - 2][0]) <= 0) r.pop(); r.push(p); } r.pop(); return r; };
  return [...half(v), ...half(v.reverse())];
};

export function oblique(g: G, o0: OblOpts) {
  const o = { deg: 45 as Deg, s: 10, ...o0, alt: (o0.alt ?? 0) + (o0.mode === 'sea' && !o0.hi ? bob() : 0) }, { view, s } = o, fr = view === 'front';
  const q = proj(o);
  const skin = (n: Part | null) => (o.hi && n !== o.hi ? SKIN.dim : SKIN[o.mode]);
  const poly = (n: Part | null, key: 'hull' | 'top' | 'low' | 'dark', pts: V2[], st = true, own: Part | null = n) => {
    if (n && o.clear?.includes(n)) g.save(), (g.globalAlpha *= o.clearA ?? 0.28);
    const path = new Path2D(); pts.forEach((v, i) => (i ? path.lineTo(...v) : path.moveTo(...v))); path.closePath();
    const k = skin(own); paint(g, path, k[key], o.hi && own === o.hi ? { ...k, line: '#ffffff', lw: 2 } : k, 1, 1, st, n);
    if (n && o.clear?.includes(n)) g.restore();
  };
  const ring = (x: number, y: number, z: number, r: number, n = 14): V2[] => Array.from({ length: n }, (_, i) => q(x, y + r * Math.cos((i / n) * 6.2832), z + r * Math.sin((i / n) * 6.2832)));
  const w = (x: number) => (x < 12 ? 3.3 * Math.sqrt(x / 12) : x < 58 ? 3.3 : 3.3 - 3 * ((x - 58) / 34));
  const T: V2[] = [[0, 4.2], [2, 6.1], [4.8, 7.2], [6.8, 9], [9.8, 9.2], [16, 8.8], [26, 8.6], [70, 8.4], [91, 7.8]];
  const B: V2[] = [[91.4, 6.9], [72, 4.2], [49, 2.1], [48.8, 0.9], [34, 0.1], [24, 0], [14, 0.3], [4, 2.2], [1, 3.4]];
  const sideFace = (z: 1 | -1) => [...T, ...B].map(([x, y]) => q(x, y, z * w(x)));
  const section = (x: number, y1: number, y0: number, r: number): V2[] => [q(x, y1, -r), q(x, y1, r), q(x, (y1 + y0) / 2 - 1.2, r), q(x, y0, 0), q(x, (y1 + y0) / 2 - 1.2, -r)];
  const hull = () => {
    poly('hull', 'low', sideFace(-1));
    if (fr && o.deg === 90) poly('hull', 'low', [q(24, 0, -3.3), q(24, 0, 3.3), q(24, 5, 3.3), q(24, 5, -3.3)], false);
    if (fr) { poly('hull', 'low', wrap([...section(24, 8.6, 0, 3.3), ...section(8, 9, 1.2, 2.7), q(0, 4.2, 0)])); }
    else poly('hull', 'low', wrap([...section(58, 8.5, 2.6, 3.3), ...section(90, 7.8, 6.6, 0.4)]));
    poly('hull', 'top', [...T.map(([x, y]) => q(x, y, w(x))), ...[...T].reverse().map(([x, y]) => q(x, y, -w(x)))], false);
    poly('hull', 'hull', sideFace(1));
    poly('hull', 'low', [q(1, 3.4, w(1)), q(14, 2.4, w(14)), q(48.9, 2.5, 3.3), q(48.8, 0.9, 3.3), q(34, 0.1, 3.3), q(24, 0, 3.3), q(14, 0.3, 3.3), q(4, 2.2, w(4))], false);
    poly(null, 'dark', [q(5.1, 7.4, w(5)), q(6.8, 8.7, w(6.8)), q(9.2, 9, w(9)), q(9.2, 7.9, w(9))], true, 'hull');
    if (fr) poly(null, 'dark', [q(5, 7.4, -1.7), q(6.7, 8.8, -1.6), q(6.7, 8.8, 1.6), q(5, 7.4, 1.7)], true, 'hull');
  };
  const wing = (z: 1 | -1) => {
    const X = WING, W = (x: number, y: number, zz: number) => q(x + X, y, z * zz);
    if (fr) poly('wings', 'low', [W(36.5, 6.6, 3.2), W(36.5, 6, 18), W(36.7, 5.2, 18), W(36.7, 5.4, 3.2)]);
    poly('wings', 'top', [W(36.5, 6.6, 3.2), W(36.5, 6, 18), W(50.6, 6, 18), W(50.6, 6.6, 3.2)]);
    const d = 1.6 * (o.nozzle ?? 0);
    poly('flaps', 'hull', [W(50.6, 6.5, 3.4), W(50.6, 6.3, 10.4), W(55, 5.7 - d, 10.4), W(55, 5.9 - d, 3.4)]);
    poly('flaps', 'hull', [W(50.6, 6.3, 10.8), W(50.6, 6, 17.8), W(55, 5.5 - d, 17.8), W(55, 5.7 - d, 10.8)]);
    const F: V2[] = [[36.8, 6.4], [55, 5.9], [56, 3.4], [53, 1.1], [42, 0.6], [38, 2]];
    poly('floats', 'low', wrap(F.flatMap(([x, y]) => [W(x, y, 18), W(x, y, 18.8)]))); poly('floats', z > 0 ? 'hull' : 'low', F.map(([x, y]) => W(x, y, z > 0 ? 18.8 : 18)));
  };
  const spin = live.t * 9;
  const pod = (x: number, y: number, z: number, n: Part, nose: Part, tilt: number, heat: number) => {
    const L = 7.4, ex = x + L + 3 * Math.cos(tilt), ey = y - 3 * Math.sin(tilt);
    const body = () => { poly(n, 'hull', wrap([...ring(x, y, z, 1.12), ...ring(x + L, y, z, 0.9)])); if (o.deg !== 90) { const [x0, y0] = q(x + 0.6, y + 0.55, z), [x1, y1] = q(x + L - 0.5, y + 0.45, z); g.save(); g.strokeStyle = skin(n).top; g.globalAlpha *= 0.8; g.lineWidth = s * 0.34; g.lineCap = 'round'; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); g.restore(); } };
    const jet = () => poly(nose, 'dark', wrap([...ring(x + L, y, z, 0.8), ...ring(ex, ey, z, 0.58)]));
    if (fr) {
      jet(); body(); poly(n, 'low', ring(x, y, z, 1.12)); poly(null, 'dark', ring(x, y, z, 0.86), false, n);
      if (s > 13) { g.save(); g.strokeStyle = skin(n).hull; g.globalAlpha *= 0.55; g.lineWidth = Math.max(1, s * 0.05); g.beginPath(); for (let i = 0; i < 9; i++) { const u = spin + (i / 9) * 6.2832; g.moveTo(...q(x, y + 0.2 * Math.cos(u), z + 0.2 * Math.sin(u))); g.lineTo(...q(x, y + 0.8 * Math.cos(u + 0.3), z + 0.8 * Math.sin(u + 0.3))); } g.stroke(); g.restore(); }
    } else { body(); jet(); if (heat > 0.01) { const path = new Path2D(); ring(ex, ey, z, 0.46).forEach((v, i) => (i ? path.lineTo(...v) : path.moveTo(...v))); g.save(); g.globalAlpha *= heat; g.fillStyle = C.air; g.fill(path); g.restore(); } }
    if (heat > 0.01) {
      const fl = 1 + 0.1 * Math.sin(live.t * 31 + z * 3) + 0.07 * Math.sin(live.t * 47 + z);
      g.save(); g.globalAlpha *= Math.min(1, heat * 0.85 * fl); const e = q(ex, ey, z), t = q(ex + 15 * fl * Math.cos(tilt), ey - 15 * Math.sin(tilt), z);
      const gr = g.createLinearGradient(...e, ...t); gr.addColorStop(0, C.air); gr.addColorStop(1, 'rgba(255,90,31,0)');
      g.strokeStyle = gr; g.lineWidth = s * 0.9; g.lineCap = 'round'; g.beginPath(); g.moveTo(...e); g.lineTo(...t); g.stroke(); g.restore();
    }
  };
  const glow = o.glow ?? [0, 0], nz = (o.nozzle ?? 0) * 0.52;
  const engines = (z: 1 | -1) => {
    poly('front', 'low', [q(19 + ENG, 7.4, z * 3.2), q(19 + ENG, 7.4, z * 13.4), q(23 + ENG, 7.2, z * 13.4), q(23 + ENG, 7.2, z * 3.2)]);
    (z > 0 ? EZ : [...EZ].reverse()).forEach((e) => pod(16.6 + ENG, 7.2, z * e, 'front', 'nozzles', nz, glow[0]));
  };
  const cruise = () => {
    const X = TOPENG;
    poly('pylon', 'low', wrap([-1.1, 1.1].flatMap((z) => [q(13.2 + X, 9.1, z), q(15 + X, 12.4, z), q(18.6 + X, 12.4, z), q(18.6 + X, 8.9, z)])));
    pod(12.6 + X, 13.1, -1.7, 'cruise', 'cruise', 0, glow[1]);
    poly(null, 'top', wrap([...ring(15.7 + X, 14.3, 0, 1.2)]), true, 'cruise');
    pod(12.6 + X, 13.1, 1.7, 'cruise', 'cruise', 0, glow[1]);
  };
  const tail = () => {
    const stab = (z: 1 | -1) => {
      poly('stab', z > 0 === fr ? 'hull' : 'top', [q(77.5, 15.3, 0), q(85, 22, z * 18.5), q(88, 22, z * 18.5), q(87.2, 15.3, 0)]);
      poly('elevators', 'low', [q(87.2, 15.3, 0), q(88, 22, z * 18.5), q(90, 22, z * 18.5), q(90, 15.3, 0)]);
    };
    stab(-1);
    poly('rudder', 'low', wrap([-0.3, 0.3].flatMap((z) => [q(86.4, 15.3, z), q(89, 15.3, z), q(91.3, 7.8, z), q(91.7, 0.7, z), q(88.6, 0.7, z)])));
    poly('fin', 'hull', wrap([-0.35, 0.35].flatMap((z) => [q(67, 8, z), q(79, 15.6, z), q(87, 15.6, z), q(87.4, 7.6, z)])));
    stab(1);
  };
  g.save();
  if (fr) { tail(); wing(-1); engines(-1); hull(); o.between?.(q); cruise(); wing(1); engines(1); }
  else { engines(-1); wing(-1); hull(); cruise(); engines(1); o.between?.(q); wing(1); tail(); }
  g.restore();
}

/** shadow of the craft on the water */
export function shadow(g: G, o: OblOpts, a = 0.35) {
  const q = proj({ ...o, alt: 0, cut: false, pitch: 0 }); g.save(); g.globalAlpha *= a; g.fillStyle = '#04161c'; g.beginPath();
  const p = (pts: V2[]) => { pts.forEach(([x, z], i) => (i ? g.lineTo(...q(x, 0, z)) : g.moveTo(...q(x, 0, z)))); g.closePath(); };
  p([[0, 0], [12, 3.3], [58, 3.3], [91, 0.4], [91, -0.4], [58, -3.3], [12, -3.3]]); p([[27, -18.8], [27, 18.8], [46, 18.8], [46, -18.8]]); p([[77, 0], [85, 18.5], [90, 18.5], [90, -18.5], [85, -18.5]]);
  g.fill('nonzero'); g.restore();
}
