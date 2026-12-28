// Shared pieces for the angled shots: sea and sky by camera height, trapped air, foam, a 747 outline.
import { aim, live, wrap, type G, type Height, type OblOpts, type Proj, type V2, type V3 } from './km';
import { lerp, sea, sky } from './kit';

const WHITE = '#f1f4f0';
export const HZ: Record<Height, number> = { low: 478, level: 268, high: 96 };
export const open = (g: G, h: Height, t: number, amp = 4, storm = 0, hz = HZ[h]) => { sky(g, storm, hz); sea(g, hz + 26, t, amp, storm, hz); };
/** trapped air under the near wing, drawn as a coloured block between metal and water */
export function air(g: G, q: Proj, a: number, alt: number, fr: boolean, z0 = 3.3, z1 = 17.8) {
  if (a <= 0) return; const x0 = 27.2, x1 = 45.4, y1 = 5.4, y0 = -alt, X = fr ? x0 : x1;
  const face = (pts: V2[], k: number) => { const ys = pts.map((v) => v[1]), gr = g.createLinearGradient(0, Math.min(...ys), 0, Math.max(...ys)); gr.addColorStop(0, `rgba(255,90,31,${0.95 * k})`); gr.addColorStop(1, `rgba(255,90,31,${0.42 * k})`); g.fillStyle = gr; g.beginPath(); pts.forEach((v, i) => (i ? g.lineTo(...v) : g.moveTo(...v))); g.fill(); };
  face([q(x0, y0, z0), q(x1, y0, z0), q(x1, y0, z1), q(x0, y0, z1)], a * 0.4);
  face([q(X, y1, z0), q(X, y1, z1), q(X, y0, z1), q(X, y0, z0)], a * 0.85); face([q(x0, y1, z1), q(x1, y1, z1), q(x1, y0, z1), q(x0, y0, z1)], a);
}
/** white water where the hull and floats meet the surface */
export function foam(g: G, q: Proj, alt: number, a = 1) {
  if (a <= 0) return; g.save(); g.globalAlpha *= a; g.lineJoin = 'round';
  const run = (pts: V3[], w: number, seed: number) => { g.strokeStyle = 'rgba(240,246,242,.75)'; g.lineWidth = w; g.lineCap = 'round'; g.setLineDash([26, 12, 9, 15, 40, 18]); g.lineDashOffset = live.t * 46 + seed * 9; g.beginPath(); pts.forEach((v, i) => { const [x, y] = q(...v), n = 2.4 * Math.sin(live.t * 3 + i * 1.7 + seed); i ? g.lineTo(x, y + n) : g.moveTo(x, y + n); }); g.stroke(); };
  const y = -alt; run([[4, y, 1.6], [12, y, 3.2], [24, y, 3.5], [36, y, 3.6], [49, y, 3.8], [60, y, 4.4], [70, y, 5.4]], 5, 0); run([[4, y, -1.6], [12, y, -3.2], [49, y, -3.8], [66, y, -5]], 3, 2); run([[29, y, 19], [38, y, 19.3], [47, y, 19.4], [53, y, 20]], 4, 4);
  g.restore();
}
export const jumbo3 = (g: G, q: Proj, a: number) => { // outline of a 747-100 in the same view, nose at x = 0
  if (a <= 0) return; g.save(); g.globalAlpha *= a; g.fillStyle = 'rgba(241,244,240,.17)'; g.strokeStyle = WHITE; g.lineWidth = 1.4; g.lineJoin = 'round';
  const ring = (x: number, y: number, r: number): V2[] => Array.from({ length: 12 }, (_, i) => q(x, y + r * Math.cos(i * 0.5236), r * Math.sin(i * 0.5236)));
  const d = (pts: V2[]) => { g.beginPath(); pts.forEach((v, i) => (i ? g.lineTo(...v) : g.moveTo(...v))); g.closePath(); g.fill(); g.stroke(); };
  d([q(21, 4, -3), q(46, 6.5, -29.8), q(50, 6.5, -29.8), q(36, 4, -3)]); d(wrap([q(0, 4.8, 0), ...ring(5, 5.8, 3), ...ring(48, 5.8, 3.2), q(70, 7.4, 0)])); d(wrap([...ring(6, 8.4, 1.9), ...ring(20, 7.6, 1.9)]));
  d([q(56, 8.6, 0), q(66, 19.3, 0), q(70, 19.3, 0), q(67, 8.4, 0)]); d([q(60, 7, 1), q(68, 8, 11), q(71, 8, 11), q(68, 7, 1)]); d([q(21, 4, 3), q(46, 6.5, 29.8), q(50, 6.5, 29.8), q(36, 4, 3)]); g.restore();
};
/** glide between two framings of the same fixed view */
export const glide = (o: OblOpts, e: number, a: [V3, V2, number], b: [V3, V2, number]): OblOpts => { const m = (i: 0 | 1, j: number) => lerp((a[i] as number[])[j], (b[i] as number[])[j], e); return aim({ ...o, s: a[2] * (b[2] / a[2]) ** e }, [m(0, 0), m(0, 1), m(0, 2)], [m(1, 0), m(1, 1)]); };
