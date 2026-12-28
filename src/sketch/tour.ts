// Two unbroken camera moves for the mockup.
// tour(): chapter 6 as one lap of the craft. Every shot starts exactly where the last one ended.
// salt(): 7.4 as a single take, from the sea to a rusting compressor blade.
// The angles are still the fixed flat drafting views. Between two neighbouring views the drawings are
// stretched in 2D to meet halfway and dissolved, so the finished frames will turn more smoothly than this.
import { C, DATUM, ENG, NOSE, S, aim, live, oblique, proj, shadow, type Deg, type G, type Height, type OblOpts, type Proj, type V2, type V3 } from './km';
import { arrow, clamp, dim, ease, flow, lerp, line, near, person, rnd, seg, spray, text, wave } from './kit';
import { air, foam, jumbo3, open } from './pieces';

const WHITE = '#f1f4f0', FLOAT = -2.4;

// ---- tracks: smooth through every key, no overshoot, at rest at both ends -------------------
type Key = [number, ...number[]];
function track(keys: Key[], p: number, n = 1): number {
  const N = keys.length - 1; if (p <= keys[0][0]) return keys[0][n]; if (p >= keys[N][0]) return keys[N][n];
  const d = (i: number) => (keys[i + 1][n] - keys[i][n]) / (keys[i + 1][0] - keys[i][0]);
  const m = (i: number) => { if (i === 0 || i === N) return 0; const a = d(i - 1), b = d(i); return a * b <= 0 ? 0 : (2 * a * b) / (a + b); };
  let i = 0; while (p > keys[i + 1][0]) i++;
  const h = keys[i + 1][0] - keys[i][0], t = (p - keys[i][0]) / h, t2 = t * t, t3 = t2 * t;
  return (2 * t3 - 3 * t2 + 1) * keys[i][n] + (t3 - 2 * t2 + t) * h * m(i) + (3 * t2 - 2 * t3) * keys[i + 1][n] + (t3 - t2) * h * m(i + 1);
}

// ---- the route ------------------------------------------------------------------------------
type Turn = [t: number, yaw: number, h: Height];
/** t runs 0..1 inside each shot. The key at 0 is always the end of the shot before, so it is never written here. */
interface Leg { turn: Turn[]; at: Key[]; to: Key[]; s: Key[]; alt: Key[]; hz: Key[]; nozzle?: Key[]; glow8?: Key[]; glow2?: Key[]; air?: Key[]; jet?: Key[]; glass?: Key[] }
const START = { turn: [0, 0, 'low'] as Turn, at: [46, 4, 0], to: [NOSE - 46 * S, DATUM - (4 + FLOAT) * S], s: [S], alt: [FLOAT], hz: [DATUM - 26], nozzle: [0], glow8: [0], glow2: [0], air: [0], jet: [0], glass: [0] };
const LEGS: Leg[] = [
  { turn: [[0.62, 45, 'low']], at: [[0.45, 38, 4, 5], [1, 30, 3.5, 10]], to: [[1, 1040, 560]], s: [[0.45, 14], [1, 27]], alt: [[0.6, 1.4], [1, 1.4]], hz: [[1, 478]], air: [[0.35, 0], [0.9, 0.95]], glass: [[0.45, 0], [0.75, 1]] }, // in under the wing
  { turn: [[0.1, 45, 'low'], [0.6, 22.5, 'level']], at: [[0.5, 24, 4.6, 11], [1, 24, 4.5, 9]], to: [[1, 1010, 500]], s: [[0.5, 29], [1, 31]], alt: [[0.8, -0.6]], hz: [[0.6, 268]], nozzle: [[0.45, 0], [0.75, 1]], air: [[0.4, 0.3], [0.9, 0.8]], jet: [[0.6, 0], [0.9, 1]] }, // forward along the wing root to the engines
  { turn: [[0.12, 22.5, 'level'], [0.8, -45, 'level']], at: [[0.35, 30, 4, 11], [0.7, 42, 3.4, 13], [1, 39, 3.2, 17]], to: [[1, 1010, 500]], s: [[0.45, 25], [1, 33]], alt: [[0.6, 0.2]], hz: [[1, 268]], nozzle: [[0.9, 0.6]], air: [[1, 0.8]], jet: [[0.45, 1], [0.75, 0]], glass: [[0.35, 1], [0.7, 0]] }, // back under the wing with the exhaust, out to the float
  { turn: [[0.08, -45, 'level'], [0.4, -22.5, 'level']], at: [[0.4, 46, 2.6, 7], [1, 47, 2, 3]], to: [[1, 1010, 500]], s: [[0.4, 21], [1, 22]], alt: [[0.35, FLOAT], [0.45, FLOAT], [0.95, 2.6]], hz: [[1, 268]], nozzle: [[0.4, 1], [0.95, 0]], glow8: [[0.35, 1]], glow2: [[0.35, 1]], air: [[0.35, 0], [0.5, 0], [0.95, 0.8]] }, // inward along the trailing edge to the step
  { turn: [[0.05, -22.5, 'level'], [0.5, -67.5, 'level']], at: [[0.25, 68, 3.4, 2], [0.5, 87, 3, 0], [1, 80, 13, 0]], to: [[0.5, 1000, 560], [1, 1010, 450]], s: [[0.25, 19], [0.5, 28], [1, 21]], alt: [[0.45, -1.5]], hz: [[0.5, 170], [1, 330]], glow8: [[0.3, 0]], glow2: [[0.3, 0]], air: [[0.25, 0]] }, // aft along the keel to the rudder, then up the tail
  { turn: [[0.06, -67.5, 'level'], [0.68, -157.5, 'low']], at: [[0.3, 74, 13.5, 0], [0.65, 44, 10.5, 0], [1, 22, 8.5, 0]], to: [[1, 1010, 430]], s: [[0.35, 15], [1, 17.5]], alt: [[0.6, 4.6]], hz: [[0.3, 250], [0.7, 440]], glow8: [[0.1, 0], [0.3, 1], [0.7, 1], [0.92, 0]], glow2: [[0.1, 0], [0.3, 1]], air: [[0.6, 0.4]] }, // over the tail to the far side, forward along the spine
  { turn: [[0.05, -157.5, 'low'], [0.8, -337.5, 'level']], at: [[0.35, 12, 8.4, 0], [0.62, 14, 7.6, 0], [1, 44, 5, 0]], to: [[0.4, 1010, 470], [1, 1010, 520]], s: [[0.35, 21], [0.6, 19], [1, 8.9]], alt: [[0.7, FLOAT]], hz: [[0.5, 250], [1, 268]], glow2: [[0.4, 0]], air: [[0.3, 0]] }, // round the nose, then the only pull-back of the chapter
];
type Name = 'at' | 'to' | 's' | 'alt' | 'hz' | 'nozzle' | 'glow8' | 'glow2' | 'air' | 'jet' | 'glass';
const NAMES: Name[] = ['at', 'to', 's', 'alt', 'hz', 'nozzle', 'glow8', 'glow2', 'air', 'jet', 'glass'];
const TRIP = (() => {
  const end: Record<Name, number[]> = { ...START }; let last: Turn = START.turn; const H: Height[] = ['low', 'level', 'high'];
  return LEGS.map((leg) => {
    const keys = {} as Record<Name, Key[]>;
    for (const n of NAMES) { keys[n] = [[0, ...end[n]] as Key, ...(leg[n] ?? [])]; end[n] = keys[n][keys[n].length - 1].slice(1); }
    const turns: Turn[] = [[0, last[1], last[2]]];
    for (const [t1, y1, h1] of leg.turn) { // every step is one 22.5 degree neighbour
      const [t0, y0, h0] = turns[turns.length - 1], n = Math.max(1, Math.round(Math.abs(y1 - y0) / 22.5));
      for (let k = 1; k <= n; k++) turns.push([lerp(t0, t1, Math.acos(1 - (2 * k) / n) / Math.PI), lerp(y0, y1, k / n), k === n ? h1 : H[Math.round(lerp(H.indexOf(h0), H.indexOf(h1), k / n))]]);
    }
    last = turns[turns.length - 1]; return { keys, turns };
  });
})();

type Pose = Pick<OblOpts, 'view' | 'deg' | 'mirror' | 'height'>;
const poseOf = (yaw: number, height: Height): Pose => { const a = ((yaw % 360) + 360) % 360; return a <= 90 ? { view: 'front', deg: a as Deg, height } : a <= 180 ? { view: 'front', mirror: true, deg: (180 - a) as Deg, height } : a <= 270 ? { view: 'rear', mirror: true, deg: (a - 180) as Deg, height } : { view: 'rear', deg: (360 - a) as Deg, height }; };
/** how one metre aft, across and up look on screen in a fixed view */
const axes = (v: Pose): [V2, V2, V2] => { const q = proj({ mode: 'sea', ...v, cx: 0, cy: 0, s: 1 }), o = q(46, 0, 0), d = (p: V2, k = 1): V2 => [(p[0] - o[0]) * k, (p[1] - o[1]) * k]; return [d(q(47, 0, 0)), d(q(46, 0, 1), v.mirror ? -1 : 1), d(q(46, 1, 0))]; };
const det = (a: V2, b: V2) => a[0] * b[1] - a[1] * b[0], mid = (a: V2, b: V2, t: number): V2 => [lerp(a[0], b[0], t), lerp(a[1], b[1], t)];

const spare = document.createElement('canvas');
/** draw into a second, slightly smaller canvas, then lay it over the first */
function over(g: G, k: number, draw: (g: G) => void) {
  const c = g.canvas, z = 0.7, w = Math.round(c.width * z), h = Math.round(c.height * z); if (spare.width !== w || spare.height !== h) { spare.width = w; spare.height = h; }
  const x = spare.getContext('2d')!; x.setTransform(new DOMMatrix([z, 0, 0, z, 0, 0]).multiply(g.getTransform())); x.globalAlpha = 1; draw(x);
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = k; g.drawImage(spare, 0, 0, c.width, c.height); g.restore();
}

export function tour(g: G, i: number, p: number) {
  const { keys, turns } = TRIP[i], v = (n: Name, k = 1) => track(keys[n], p, k);
  const at: V3 = [v('at'), v('at', 2), v('at', 3)], to: V2 = [v('to'), v('to', 2)], s = v('s'), alt = v('alt'), hz = v('hz'), glass = v('glass'), jet = v('jet'), n = v('nozzle'), press = v('air');
  let j = turns.length - 1; while (j > 0 && turns[j][0] > p) j--;
  const A = poseOf(turns[j][1], turns[j][2]), B = j < turns.length - 1 ? poseOf(turns[j + 1][1], turns[j + 1][2]) : A, t = j < turns.length - 1 ? clamp((p - turns[j][0]) / (turns[j + 1][0] - turns[j][0])) : 0;
  const xa = axes(A), xb = axes(B), use = Math.min(Math.abs(det(xa[0], xa[2])), Math.abs(det(xb[0], xb[2]))) > Math.min(Math.abs(det(xa[1], xa[2])), Math.abs(det(xb[1], xb[2]))) ? 0 : 1;
  const e1 = mid(xa[use], xb[use], t), e2 = mid(xa[2], xb[2], t);
  const view = (P: Pose): OblOpts => aim({ mode: 'sea', ...P, s, alt, cut: true, nozzle: n, glow: [v('glow8'), v('glow2')], clear: glass > 0.01 ? ['floats'] : [], clearA: lerp(1, 0.28, glass) }, at, to);
  const paint = (h: G, P: Pose, x: [V2, V2, V2]) => {
    open(h, 'level', (i + p) * 7, 4, 0, hz); const o = view(P), q = proj(o), [a, c] = [x[use], x[2]], D = det(a, c);
    h.save(); h.translate(...to); h.transform((e1[0] * c[1] - e2[0] * a[1]) / D, (e1[1] * c[1] - e2[1] * a[1]) / D, (e2[0] * a[0] - e1[0] * c[0]) / D, (e2[1] * a[0] - e1[1] * c[0]) / D, 0, 0); h.translate(-to[0], -to[1]);
    shadow(h, o, 0.5 * seg(alt, -0.5, 4)); if (alt > 3) for (let k = 0; k < 16; k++) { const X = ((rnd(k) * 150 + (p * 60 + live.t * 26) * (0.7 + 0.5 * rnd(k * 3))) % 150) - 20, Z = -14 + 46 * rnd(k * 5); line(h, [q(X, -alt, Z), q(X + 7, -alt, Z)], `rgba(236,243,239,${0.4 * seg(alt, 3, 4.4)})`, 2); }
    foam(h, q, alt, 1 - seg(alt, 0.9, 2.4));
    oblique(h, { ...o, between: (r) => { air(h, r, press, alt, P.view === 'front'); if (jet > 0) for (const z of [5, 7.5, 10, 12.5]) for (const d of [-0.35, 0.35]) flow(h, [r(22, 7 - n * 0.8, z + d), r(25, 5.6 - n * 1.4, z + d), r(28, 4.4 - n * 0.9, z + d), r(36, 3, z + d), r(47, 2.6, z + d)], (i + p) * 2, jet * 0.95, 5, d > 0 ? WHITE : C.air); } });
    if (jet > 0) spray(h, ...q(30, 0.6, 14), 13 * s, 2.6 * s * jet, 90, 9, jet * 0.7);
    if (i === 2) spray(h, ...q(46, 0.4, 18.6), 260, 70 * p, 70, 5, 0.85 * seg(p, 0.5, 0.8));
    if (i === 3) { const k = Math.sin(seg(p, 0.35, 1) * Math.PI); spray(h, ...q(49, -alt, 3.4), 620, 40 + 130 * k, 220, 11, (0.35 + 0.55 * k) * seg(p, 0.3, 0.5)); }
    if (i === 6) { const a = seg(p, 0.6, 0.72); if (a > 0) { h.save(); h.globalAlpha *= a; for (const [x1, y1, z1] of [[29.5, 6.6, 7], [31.5, 6.6, 10], [33, 6.6, 6], [35, 6.6, 13], [38, 6.6, 9], [24, 8.8, 0], [18, 9, 0.5], [58, 8.6, 0]] as V3[]) person(h, ...q(x1, y1, z1), 1.8 * s, '#12262c'); h.restore(); } }
    h.restore();
  };
  const k = ease(seg(t, 0.2, 0.8));
  paint(g, k < 1 ? A : B, k < 1 ? xa : xb); if (k > 0 && k < 1) over(g, k, (h) => paint(h, B, xb));
  // labels only once the camera has stopped turning
  const q = proj(view(B)), a = seg(p, 0.86, 1);
  if (i === 0) {
    for (let m = 0; m < 5; m++) { const z = 4.6 + m * 3, [x, y] = q(27, -alt + 0.3, z), [, y1] = q(27, 4.7, z), b = seg(p, 0.66, 0.9); arrow(g, x, y, x, lerp(y, y1, b * (0.86 + 0.08 * Math.sin(live.t * 3 + m))), WHITE, 5, b); }
    const [x0, y0] = q(23, -alt, 0.2), [x1, y1] = q(23, -alt, 18.8); dim(g, x0, y0 + 46, x1, y1 + 46, 'half span, 18.8 m', WHITE, a, 26);
  }
  if (i === 2) for (let m = 0; m < 4; m++) flow(g, [q(45.8, 4.6 - m * 0.9, 4 + m), q(45.9, 4.4 - m * 0.9, 12), q(46, 4.2 - m * 0.9, 16.6), q(48, 3.8 - m * 0.9, 17.6), q(54, 3.2 - m * 0.7, 17.6)], p * 2, seg(p, 0.8, 0.95), 5, WHITE);
  if (i === 3) { const [x, y] = q(49, 0.9, 3.3); arrow(g, x - 70, y + 120, x - 6, y + 12, WHITE, 3, a); text(g, 'the step', x - 80, y + 138, { c: WHITE, size: 20, a, w: 600, align: 'center' }); }
  if (i === 4) { // height ladder, climbing with the camera
    g.save(); g.globalAlpha = seg(p, 0.52, 0.62); const L = (m: number, d = 0): V2 => { const [x, y] = q(94, m - alt, 0); return [x - 40 - d, y]; }; line(g, [L(0), L(20)], WHITE, 1.4); for (let m = 0; m <= 20; m += 5) { line(g, [L(m), L(m, 12)], WHITE, 1.4); text(g, `${m} m`, L(m, 20)[0], L(m)[1], { c: WHITE, size: 16, align: 'right' }); }
    const [ax, ay] = L(lerp(0.5, 20, ease(seg(p, 0.55, 1)))); arrow(g, ax + 40, ay, ax + 8, ay, C.air, 5); g.restore();
  }
  if (i === 6) {
    const b = seg(p, 0.82, 0.96) * 0.9; if (b > 0) { g.save(); jumbo3(g, (x, y, z) => q(x + 14, y - alt + 1, z - 46), b); g.restore(); }
    dim(g, ...q(92, -alt, 27), ...q(0, -alt, 27), 'KM, 92 m or 97.4 m', WHITE, a, 26); dim(g, ...q(70.7, -alt, 46), ...q(0, -alt, 46), '747-100, 70.7 m', WHITE, a, 26);
  }
}

// ---- 7.4: one grain of salt, one take ---------------------------------------------------------
const tiny = document.createElement('canvas'), soft = document.createElement('canvas');
/** out of focus: b = 1 is very soft, 0 is sharp */
function blurred(g: G, b: number, draw: (g: G) => void) {
  if (b < 0.02) { draw(g); return; }
  const w = Math.round(lerp(1600, 420, Math.min(1, b * 1.6))), h = Math.round((w * 9) / 16); for (const c of [tiny, soft]) { c.width = w; c.height = h; }
  const x = tiny.getContext('2d')!; x.setTransform(w / 1600, 0, 0, w / 1600, 0, 0); draw(x);
  const y = soft.getContext('2d')!; y.filter = `blur(${(b * 0.0058 * w).toFixed(2)}px)`; y.drawImage(tiny, 0, 0); g.save(); g.imageSmoothingQuality = 'high'; g.drawImage(soft, -14, -8, 1628, 916); g.restore();
}
const LAND = 0.62, UP = -Math.PI / 2 - 0.1, PITCH = 6.28318 / 26, RUST = ['#8a4520', '#a65a28', '#6b3218', '#b87333'];
const ZOOM: Key[] = [[0, Math.log(1.7)], [0.26, Math.log(4.6)], [0.42, Math.log(18)], [0.52, Math.log(74)], [LAND, Math.log(420)], [0.78, Math.log(3600)]];
/** angle of the blade the grain lands on: spinning until it lands, then the camera rides with it */
const bladeAt = (p: number) => (p < LAND ? UP - 1.9 - (LAND - p) * 24 + ((live.t * 2.6) % PITCH) : UP - 1.9 * (1 - seg(p, LAND, 0.77)) ** 2);

function fan(g: G, hx: number, hy: number, R: number, ang: number, p: number) {
  const ride = seg(p, LAND, 0.77), rg = g.createRadialGradient(hx, hy, 0, hx, hy, R); rg.addColorStop(0, '#0a1418'); rg.addColorStop(0.8, '#1c2d33'); rg.addColorStop(1, '#42545a');
  g.fillStyle = '#b9c2c0'; g.beginPath(); g.arc(hx, hy, R * 1.12, 0, 7); g.fill(); g.fillStyle = rg; g.beginPath(); g.arc(hx, hy, R * 0.93, 0, 7); g.fill();
  if (ride > 0) { g.save(); g.globalAlpha *= ride; for (let i = 0; i < 34; i++) { const x = ((rnd(i) * 2000 - (live.t + p * 3) * (900 + 500 * rnd(i * 3))) % 2000 + 2000) % 2000 - 200; g.fillStyle = `rgba(141,155,157,${0.05 + 0.1 * rnd(i * 5)})`; g.fillRect(x, -20, 30 + 90 * rnd(i * 7), 940); } g.restore(); }
  const span = R > 1500 ? 3 : 13, bend = (r: number) => r * R * 0.28 * (r - 0.62), hw = (r: number) => r * R * 0.082;
  for (let k = span; k >= (span === 13 ? -12 : -span); k--) { // blade 0 is the one that matters, so its neighbours go down first
    g.save(); g.translate(hx, hy); g.rotate(ang + k * PITCH); const w = hw(0.62), gr = g.createLinearGradient(0, -w, 0, w); gr.addColorStop(0, '#eef2ef'); gr.addColorStop(0.2, '#b3bebf'); gr.addColorStop(0.7, '#8b999b'); gr.addColorStop(1, '#5b6b6f'); g.fillStyle = gr;
    const blade = new Path2D(), rs = [0.22, 0.35, 0.5, 0.62, 0.75, 0.9]; rs.forEach((r, i) => (i ? blade.lineTo(r * R, bend(r) - hw(r)) : blade.moveTo(r * R, bend(r) - hw(r)))); [...rs].reverse().forEach((r) => blade.lineTo(r * R, bend(r) + hw(r))); blade.closePath(); g.fill(blade);
    const age = seg(p, 0.76, 1); if (age > 0 && Math.abs(k) < 2) { // rust creeps out from the grain, and starts late on the neighbours
      g.clip(blade); const u = R / 3600, grow = k ? seg(age, 0.6, 1) * 0.5 : age; for (let i = 0; i < 170; i++) { const seed = i + k * 500, d = rnd(seed * 3) ** 0.75, on = seg(grow, d * 0.75, d * 0.75 + 0.25); if (!on) continue; const h = rnd(seed) * 6.283, x = 0.62 * R + d * 420 * u * Math.cos(h), y = d * 300 * u * Math.sin(h) + (k ? (rnd(seed * 7) - 0.5) * 200 * u : 0), rr = (9 + 36 * rnd(seed * 5)) * (1.25 - d * 0.75) * on * u; g.globalAlpha = on * (0.35 + 0.5 * rnd(seed * 9)); g.fillStyle = RUST[i % 4]; g.beginPath(); for (let m = 0; m < 9; m++) { const t = m * 0.698, q = rr * (0.65 + 0.6 * rnd(seed * 11 + m)); m ? g.lineTo(x + q * Math.cos(t), y + q * Math.sin(t)) : g.moveTo(x + q * Math.cos(t), y + q * Math.sin(t)); } g.fill(); } }
    g.restore();
  }
  g.fillStyle = '#c6cecb'; g.beginPath(); g.arc(hx, hy, R * 0.23, 0, 7); g.fill();
}

export function salt(g: G, p: number) {
  const s = Math.exp(track(ZOOM, p)), alt = 0.8, ride = ease(seg(p, LAND, 0.77)), ang = bladeAt(p);
  const eye: V2 = [track([[0, 992], [0.26, 965], [0.42, 940], [0.52, 1000], [LAND, 1010]], p), track([[0, 474], [0.26, 486], [0.42, 470], [0.52, 455], [LAND, 450]], p)];
  // the grain: afloat, thrown up, drawn in, stuck
  const land: V2 = [1010 + 0.62 * 420 * Math.cos(UP - 1.9), 450 + 0.62 * 420 * Math.sin(UP - 1.9)], afloat = 1 - seg(p, 0.2, 0.3), swell = wave(1000, live.t * 1.1 + p * 12, 9);
  const grain: V2 = p < LAND ? [track([[0, 1010], [0.22, 1006], [0.34, 890], [0.45, 905], [0.55, 935], [LAND, land[0]]], p), track([[0, 640], [0.22, 632], [0.34, 360], [0.45, 300], [0.55, 420], [LAND, land[1]]], p) + swell * afloat] : [lerp(land[0], 1000, ride), lerp(land[1], 440, ride)];
  const r = track([[0, 30], [0.24, 30], [0.42, 17], [0.53, 9], [LAND, 10], [0.78, 40]], p);
  const hub: V2 = p < LAND ? eye : [grain[0] - 0.62 * s * Math.cos(ang), grain[1] - 0.62 * s * Math.sin(ang)];
  if (s >= 2600) { g.fillStyle = '#7f8e8f'; g.fillRect(0, 0, 1600, 900); } else blurred(g, ease(1 - seg(p, 0.03, 0.38)), (h) => { // the craft, coming straight at the lens
    open(h, 'low', p * 9, 4, 0.12, eye[1] + 2); const o = aim({ mode: 'sea', view: 'front', deg: 90, height: 'low', s, alt, cut: true, glow: [0, 0] }, [16.6 + ENG, 7.2, 7.5], hub), q = proj(o);
    shadow(h, o, 0.35); oblique(h, o); const [cx, cy] = q(6, -alt, 0); for (const d of [-1, 1]) spray(h, cx + d * 9 * s, cy, 30 * s, 6.5 * s, 130, 21 + d, 0.8 * (1 - seg(s, 60, 200)), '#eef4f0', 0.7);
  });
  const detail = seg(s, 45, 95), fans = (h: G, hub: V2) => { if (p < LAND + 0.08) for (const z of [5, 10, 12.5]) { const x = hub[0] - (z - 7.5) * s; if (x > -1.2 * s && x < 1600 + 1.2 * s) fan(h, x, hub[1], s, ang + z, Math.min(p, LAND)); } fan(h, ...hub, s, ang, p); };
  if (detail > 0) { if (detail < 1) over(g, detail, (h) => { h.save(); h.setTransform(1, 0, 0, 1, 0, 0); h.drawImage(g.canvas, 0, 0, h.canvas.width, h.canvas.height); h.restore(); fans(h, hub); }); else fans(g, hub); }
  // sea right in front of the lens, falling away as we rise with the spray
  const fy = track([[0, 662], [0.24, 655], [0.42, 800], [0.5, 1010]], p); if (fy < 960) {
    near(g, fy, p * 12, 10, 0.9); near(g, fy + 70, p * 15 + 2, 16, 0.75, '#123c46');
    if (afloat > 0) { g.save(); g.globalAlpha = afloat * 0.7; g.strokeStyle = 'rgba(240,247,244,.9)'; for (let i = 0; i < 3; i++) { g.lineWidth = 2.6 - i * 0.7; g.beginPath(); g.ellipse(grain[0], grain[1] + r * 0.55, r * (1.5 + i * 1.1 + 0.12 * Math.sin(live.t * 2 + i)), r * (0.32 + i * 0.22), 0, 0, 7); g.stroke(); } g.restore(); }
  }
  for (let i = 0; i < 46; i++) { // droplets thrown up around it
    const go = 0.15 + 0.16 * rnd(i * 3), u = seg(p, go, go + 0.24); if (u <= 0 || u >= 1) continue; const x = 1000 + (rnd(i) - 0.5) * 1300 * (0.5 + u * 0.8), y = 680 - (rnd(i * 5) * 420 + 260) * 4 * u * (1 - u) + u * 60, q = 3 + 15 * rnd(i * 7) ** 2;
    const h = g.createRadialGradient(x - q * 0.3, y - q * 0.3, 0, x, y, q); h.addColorStop(0, 'rgba(255,255,255,.95)'); h.addColorStop(0.5, 'rgba(206,226,226,.55)'); h.addColorStop(1, 'rgba(160,196,200,.25)'); g.fillStyle = h; g.beginPath(); g.arc(x, y, q, 0, 7); g.fill();
  }
  const pull = seg(p, 0.47, 0.54) * (1 - seg(p, 0.6, 0.66)); if (pull > 0) for (let i = 0; i < 40; i++) { const h = rnd(i) * 6.283, v = (rnd(i * 3) + live.t * 0.9 + p * 6) % 1, d = s * (1.7 - v * 1.2), l = 0.2 * s * (1 - v); line(g, [[eye[0] + d * Math.cos(h), eye[1] + d * Math.sin(h)], [eye[0] + (d + l) * Math.cos(h), eye[1] + (d + l) * Math.sin(h)]], `rgba(240,246,242,${0.5 * (1 - v) * pull})`, 2.4); }
  g.save(); const k = 1 - 0.75 * ride, hl = g.createRadialGradient(...grain, 0, ...grain, r * 3.4); hl.addColorStop(0, `rgba(255,255,255,${0.8 * k})`); hl.addColorStop(0.3, `rgba(255,255,255,${0.32 * k})`); hl.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = hl; g.fillRect(grain[0] - r * 4, grain[1] - r * 4, r * 8, r * 8);
  g.translate(...grain); g.rotate(p < LAND ? (p - LAND) * 16 + 0.35 + Math.sin(live.t) * 0.06 * afloat : 0.35); g.fillStyle = '#fff'; g.fillRect(-r * 0.62, -r * 0.62, r * 1.24, r * 1.24); g.fillStyle = 'rgba(150,180,186,.55)'; g.beginPath(); g.moveTo(r * 0.62, -r * 0.62); g.lineTo(r * 0.62, r * 0.62); g.lineTo(-r * 0.62, r * 0.62); g.lineTo(-r * 0.3, r * 0.3); g.lineTo(r * 0.3, r * 0.3); g.lineTo(r * 0.3, -r * 0.3); g.fill(); g.strokeStyle = 'rgba(30,60,68,.5)'; g.lineWidth = Math.max(1, r * 0.06); g.strokeRect(-r * 0.62, -r * 0.62, r * 1.24, r * 1.24); g.restore();
  text(g, 'one grain of salt', grain[0] + r + 22, grain[1] - r - 16, { c: WHITE, size: 20, w: 600, a: 1 - seg(p, 0.18, 0.26) });
}
