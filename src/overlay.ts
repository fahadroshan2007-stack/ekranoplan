// Words, measuring lines and stamps laid over the finished pictures. Drawn as SVG on a 1600 x 900 sheet, so they stay sharp and can be read aloud.
// Positions come from `marks`, which each renderer saves next to its picture.
export type Marks = Record<string, number[][]>;
type P = number[];
const WHITE = '#f1f4f0', INK = '#14252d', AIR = '#ff5a1f', RUST = '#5c2b22';
const seg = (p: number, a: number, b: number) => Math.min(1, Math.max(0, (p - a) / (b - a)));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const n = (v: number) => +v.toFixed(1);

interface T { c?: string; size?: number; w?: number; at?: 'start' | 'middle' | 'end'; a?: number }
let grow = 1;
/** larger words for a small screen */
export const setTextScale = (k: number) => { grow = k; };
const text = (s: string, x: number, y: number, { c = WHITE, size = 19, w = 600, at = 'start', a = 1 }: T = {}) =>
  a <= 0 ? '' : `<text x="${n(x)}" y="${n(y)}" fill="${c}" font-size="${size < 40 ? n(size * grow) : size}" font-weight="${w}" text-anchor="${at}"${c === WHITE ? ' stroke="#0a1f26" stroke-opacity=".72" stroke-width="5" stroke-linejoin="round" paint-order="stroke"' : ''} opacity="${n(a * 10) / 10}">${s}</text>`;
const line = (pts: P[], c = WHITE, w = 1.6, a = 1, dash = '') =>
  a <= 0 ? '' : `<polyline points="${pts.map((q) => `${n(q[0])},${n(q[1])}`).join(' ')}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linejoin="round" opacity="${a.toFixed(2)}"${dash ? ` stroke-dasharray="${dash}"` : ''}/>`;
/** measuring line with end ticks; off moves the words away from it */
const dim = (a: P, b: P, s: string, c = WHITE, al = 1, off = 26) => {
  if (al <= 0) return ''; const t = Math.atan2(b[1] - a[1], b[0] - a[0]) + Math.PI / 2, d = [Math.cos(t) * 8, Math.sin(t) * 8], up = Math.abs(b[0] - a[0]) < Math.abs(b[1] - a[1]) * 0.6, m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  const words = up ? text(s, m[0] + off * 0.7, m[1] + 6, { c, a: al, at: off < 0 ? 'end' : 'start' }) : text(s, m[0], m[1] + (off > 0 ? off + 4 : off + 8), { c, a: al, at: 'middle' });
  return line([a, b], c, 1.6, al) + [a, b].map((q) => line([[q[0] - d[0], q[1] - d[1]], [q[0] + d[0], q[1] + d[1]]], c, 1.6, al)).join('') + words;
};
const arrow = (x0: number, y0: number, x1: number, y1: number, c = AIR, w = 4, a = 1) => {
  if (a <= 0 || Math.hypot(x1 - x0, y1 - y0) < 8) return ''; const t = Math.atan2(y1 - y0, x1 - x0), h = 10 + w * 1.6, tip = (k: number) => [x1 - Math.cos(t + k) * h, y1 - Math.sin(t + k) * h];
  return line([[x0, y0], [x1 - Math.cos(t) * h * 0.8, y1 - Math.sin(t) * h * 0.8]], c, w, a) + `<polygon points="${[[x1, y1], tip(0.42), tip(-0.42)].map((q) => q.map(n).join(',')).join(' ')}" fill="${c}" opacity="${a.toFixed(2)}"/>`;
};
/** a word with a thin line to the thing it names */
const tag = (s: string, at: P, dx: number, dy: number, c = WHITE, a = 1) => line([at, [at[0] + dx, at[1] + dy]], c, 1.6, a) + text(s, at[0] + dx + (dx < 0 ? -8 : 8), at[1] + dy + 6, { c, a, at: dx < 0 ? 'end' : 'start' });
const stamp = (a: number) => a <= 0 ? '' : `<g transform="translate(1330 170) rotate(-4)" opacity="${a.toFixed(2)}"><rect x="-196" y="-32" width="392" height="64" fill="none" stroke="${RUST}" stroke-width="4"/><text x="0" y="14" fill="${RUST}" font-size="40" font-weight="800" text-anchor="middle">DECLASSIFIED</text></g>`;
const corners = (x0: number, y0: number, x1: number, y1: number, l = 46) => ([[x0, y0, 1, 1], [x1, y0, -1, 1], [x0, y1, 1, -1], [x1, y1, -1, -1]] as const).map(([x, y, i, j]) => line([[x + i * l, y], [x, y], [x, y + j * l]], WHITE, 2.4)).join('');
const block = (x: number, y: number, s: number, strikes: number) => {
  const rows = [['Director', 'R. E. Alexeyev'], ['Chief designer', 'R. E. Alexeyev'], ['Lead engineer', 'V. Efimov'], ['Built at', 'Krasnoye Sormovo']], o = { c: INK };
  let g = `<rect width="560" height="190" fill="#d6e0e3" stroke="${INK}" stroke-width="2"/>` + [48, 96, 144].map((v) => line([[0, v], [360, v]], INK, 1.2)).join('') + [150, 360].map((v) => line([[v, 0], [v, 190]], INK, 1.2)).join('');
  rows.forEach(([a, b], i) => { g += text(a, 12, 31 + i * 48, { ...o, size: 16, w: 500 }) + text(b, 164, 31 + i * 48, { ...o, size: 18 }); });
  g += text('KM', 460, 110, { ...o, size: 84, w: 800, at: 'middle' }) + text('Korabl Maket', 460, 152, { ...o, size: 18, w: 500, at: 'middle' });
  if (strikes > 0) g += line([[160, 27], [lerp(160, 306, seg(strikes, 0, 1)), 23]], RUST, 4); if (strikes > 1) g += line([[160, 75], [lerp(160, 306, seg(strikes, 1, 2)), 71]], RUST, 4);
  if (strikes >= 1) g += text('1968', 318, 30, { c: RUST, size: 14, w: 700 }); if (strikes >= 2) g += text('1975', 318, 78, { c: RUST, size: 14, w: 700 });
  return `<g transform="translate(${n(x)} ${n(y)}) scale(${s.toFixed(3)})">${g}</g>`;
};
const I = { c: INK }, small = { c: INK, size: 17, w: 500 };

const LINE = [['sm1', 'SM-1', '20.0 m'], ['sm2', 'SM-2', '20.0 m'], ['sm5', 'SM-5', '18.0 m']] as const;
/** sizes on a drawing sheet, where one square is a metre */
const sheet = (p: number, m: Marks, long: string, span: string) => { const a = seg(p, 0.75, 0.95); return dim([m.long[0][0], m.long[0][1] + 34], [m.long[1][0], m.long[1][1] + 34], long, INK, a, -18) + dim([m.span[0][0] - 26, m.span[0][1]], [m.span[1][0] - 26, m.span[1][1]], span, INK, a, -22) + text('1.8 m', m.person[0][0], m.person[0][1] - 10, { ...small, at: 'middle', a }) + text('one square is one metre', m.long[1][0], 86, { ...small, at: 'end', a }); };

/** a point some way along a line, k from 0 to 1 */
const along = (pts: P[], k: number) => { const x = k * (pts.length - 1), i = Math.min(pts.length - 2, Math.floor(x)); return [lerp(pts[i][0], pts[i + 1][0], x - i), lerp(pts[i][1], pts[i + 1][1], x - i)]; };

/** t: seconds spent at rest on the last picture */
const DRAW: Record<string, (p: number, m: Marks, t: number) => string> = {
  '1.3': (p, m) => { const e = 1 - (1 - p) ** 3, l = 400 * (1 - e), a = seg(p, 0.7, 1), x0 = m.tail[0][0] - 14, x1 = m.nose[0][0] + 14, y0 = Math.min(m.port[0][1], m.starboard[0][1]) - 14, y1 = Math.max(m.port[0][1], m.starboard[0][1]) + 14; return corners(x0 - l, y0 - l / 2, x1 + l, y1 + l / 2) + dim([m.tail[0][0], y1 + 50], [m.nose[0][0], y1 + 50], 'nose to tail', WHITE, a) + dim([x1 + 42, m.port[0][1]], [x1 + 42, m.starboard[0][1]], '', WHITE, a) + text('37.6 m', x1 + 56, m.port[0][1] < m.starboard[0][1] ? m.port[0][1] - 18 : m.starboard[0][1] - 18, { at: 'end', a }); },
  '3.1': (p, m) => dim(m.clear[0], m.clear[1], 'hull clear', INK, seg(p, 0.75, 0.9), 40),
  '3.2': (p, m) => { const k = m.speed[0][0]; return text(`${k} knots`, 1500, 762, { c: INK, size: 60, w: 700, at: 'end' }) + text(`${Math.round(k * 1.852)} km/h`, 1500, 800, { c: INK, size: 24, w: 500, at: 'end' }); },
  '4.1': (p, m) => text('lift', m.lift[0][0] - 22, m.lift[0][1], { ...I, at: 'end' }) + text('drag starts here', m.tip[0][0], m.tip[0][1], { ...I, at: 'middle', a: seg(p, 0.4, 0.8) }),
  '4.2': (p, m) => text('lift', m.lift[0][0] - 22, m.lift[0][1], { ...I, at: 'end' }) + text(p > 0.5 ? 'less drag at the tips' : 'drag starts here', Math.min(m.tip[0][0], 1470), m.tip[0][1], { ...I, at: 'middle' }),
  '4.3': (p, m) => dim(m.chord[0], m.chord[1], p > 0.95 ? 'chord, about 17.6 m' : p < 0.04 ? '1 m' : 'chord', INK, 1, -18) + dim(m.height[0], m.height[1], 'height', INK, 1, 24),
  '5.1a': (p, m) => sheet(p, m, '20.0 m', '10.3 m'), '5.1b': (p, m) => sheet(p, m, '20.0 m', '11.5 m'),
  '5.1c': (p, m) => sheet(p, m, '18.0 m', '9.5 m') + text('Lost 24 August 1964', 1512, 846, { c: RUST, size: 22, w: 700, at: 'end', a: seg(p, 0.93, 0.98) }),
  '5.1d': (p, m) => LINE.map(([k, a, l], i) => dim([m[k][0][0], 676], [m[k][1][0], 676], l, INK, seg(p, 0.55 + i * 0.08, 0.7 + i * 0.08), 24) + text(a, (m[k][0][0] + m[k][1][0]) / 2, 740, { c: INK, size: 24, w: 700, at: 'middle', a: seg(p, 0.55, 0.7) })).join(''),
  '5.2': (p, m) => LINE.map(([k, a]) => text(a, (m[k][0][0] + m[k][1][0]) / 2, 664, { ...small, at: 'middle', a: seg(p, 0.45, 0.6) })).join('') + dim([m.km[0][0], 700], [m.km[1][0], 700], 'KM, 92 m or 97.4 m', INK, seg(p, 0.85, 0.95), 24),
  '5.3': (p, m) => { const a = seg(p, 0.75, 0.9); return tag('river tug', m.tug[0], 0, -70, WHITE, a) + tag('hull under a cover, wings removed', m.cover[0], -40, -190, WHITE, a); },
  '6.4': (p, m) => tag('the step', m.step[0], -90, 110, WHITE, seg(p, 0.8, 0.95)),
  '6.5': (p, m) => { const a = seg(p, 0.75, 0.95), l = m.ladder; return line(l, WHITE, 2, a) + l.map((q, i) => line([[q[0] - 9, q[1]], [q[0] + 9, q[1]]], WHITE, 2, a) + text(`${i * 5} m`, q[0] - 18, q[1] + 6, { size: 17, at: 'end', a })).join(''); },
  '6.7': (p, m) => m.km ? dim(m.km[0], m.km[1], 'KM, 92 m or 97.4 m', WHITE, seg(p, 0.9, 1), -18) + dim(m.airliner[0], m.airliner[1], 'Boeing 707-320, 46.6 m', WHITE, seg(p, 0.9, 1), -18) : '',
  '7.2': (p, m) => { const a = seg(p, 0.05, 0.11) * (1 - seg(p, 0.21, 0.25)), c = m.lift?.[0]; return (m.ceiling ? line([[620, m.ceiling[0][1]], [1500, m.ceiling[0][1]]], AIR, 2.4, a, '16 11') + text('ground effect ends about here', 1500, m.ceiling[0][1] - 14, { at: 'end', a }) : '') + (c ? arrow(c[0], c[1], c[0], c[1] - lerp(150, 22, seg(p, 0.02, 0.22)), WHITE, 6, 1 - seg(p, 0.2, 0.24)) : ''); },
  '7.3': (p, m, rest) => {
    const lap = (rest + 7) % 8, go = Math.min(1, lap / 7), seen = rest <= 0 ? 1 : lap > 7 ? 8 - lap : Math.min(1, lap * 2);      // at rest the craft keeps flying the same turn
    const r = seg(p, 0.6, 0.97), e = r * r * (3 - 2 * r), t = m.turn, last = Math.max(1, Math.round((t.length - 1) * e)), far = seg(p, 0.55, 0.7), a = seg(p, 0.88, 1); let g = '';
    if (m.ship) { const s = seg(p, 0.12, 0.2) * (1 - seg(p, 0.42, 0.5)); g += line([[m.craft[0][0] + 0.2 * (m.ship[0][0] - m.craft[0][0]), m.craft[0][1]], [m.ship[0][0] - 60, m.ship[0][1]]], WHITE, 2, s, '6 10') + text('ship ahead', m.ship[0][0], m.ship[0][1] + 46, { at: 'middle', a: s }); }
    const dot = seg(p, 0.33, 0.42); if (dot > 0) { const pts = t.slice(0, last + 1), q = rest > 0 ? along(t, go) : r > 0 ? pts[last] : t[0]; g += (r > 0 ? line(pts, AIR, 6) : '') + `<circle opacity="${(dot * seen).toFixed(2)}" cx="${q[0]}" cy="${q[1]}" r="9" fill="${WHITE}"/>` + text('the KM', q[0] + (r > 0 ? 4 : -18), q[1] + (r > 0 ? -20 : 6), { at: r > 0 ? 'middle' : 'end', a: dot * seen }) + dim([t[0][0] - 40, t[0][1]], [t[0][0] - 40, t[t.length - 1][1]], 'about 16.5 km', WHITE, a, -22); }
    if (m.city) { const c = [Math.max(m.city[0][0], m.city[1][0]), Math.max(m.city[0][1], m.city[1][1])]; g += text('Manhattan,', c[0] + 92, c[1] - 250, { a: far }) + text('21.6 km long', c[0] + 92, c[1] - 226, { a: far }); }
    return g;
  },
  '7.4': (p, m) => m.grain ? text('one grain of salt', m.grain[0][0] + 34, m.grain[0][1] - 26, { a: 1 - seg(p, 0.18, 0.26) }) : '',
  '7.5': (p) => { const k = 1 - seg(p, 0.78, 0.94); return Array.from({ length: 10 }, (_, i) => `<rect x="${1196 + i * 29}" y="778" width="18" height="34" fill="${i < 8 && k < 0.5 ? WHITE : AIR}" opacity="${i < 8 ? (0.25 + 0.75 * k).toFixed(2) : 1}"/>`).join('') + text(k > 0.5 ? 'ten engines' : 'two engines', 1478, 844, { at: 'end' }); },
  '7.6': (p, m) => { const a = seg(p, 0.3, 0.5), y = m.ceiling[0][1]; return line([[600, y], [1500, y]], AIR, 3, a, '18 12') + text('as high as it can work', 1500, y - 16, { at: 'end', a }); },
  'T7-8': (p) => stamp(seg(p, 0.7, 0.9) * 0.85),
  '8.1': (p, m) => block(m.box[0][0], m.box[0][1], m.box[1][0], m.box[1][1]) + stamp(0.85 * (1 - seg(p, 0, 0.3))),
  '8.2': () => text('R. E. Alexeyev', 1500, 536, { c: INK, size: 44, w: 700, at: 'end' }) + text('1916 to 1980', 1500, 572, { c: INK, size: 22, w: 500, at: 'end' }),
  '8.3': (p) => { const f = seg(p, 0.76, 0.8), d = Math.floor(seg(p, 0.8, 0.99) * 7); return Array.from({ length: 7 }, (_, i) => `<rect x="${1332 + i * 25}" y="150" width="16" height="34" fill="${WHITE}" opacity="${((i < d ? 1 : 0.22) * f).toFixed(2)}"/>`).join('') + text('about a week afloat', 1500, 216, { c: WHITE, at: 'end', a: f }); },
  '9.1': (p, m) => dim(m.long[0], m.long[1], '58.1 m', INK, seg(p, 0.9, 0.97), 24),
  '9.3': (p, m) => dim(m.long[0], m.long[1], '73.8 m', INK, seg(p, 0.9, 1), 24),
  '10.1': (p, m) => sheet(p, m, '7.6 m', '4.3 m'),
  '10.2': (p, m) => dim([m.track[0][0], 660], [m.track[1][0], 660], '596 m, about 30 seconds', INK, seg(p, 0.85, 1), 24) + text('KM, same scale', m.km[0][0] + 16, m.km[0][1] - 2, { ...small, a: seg(p, 0.85, 1) }) + tag('Viceroy', m.viceroy[0], -10, -60, INK, seg(p, 0.85, 1)),
};
/** Everything that lies over one picture, or an empty string. */
export const overlay = (id: string, p: number, marks: Marks, t = 0) => { const g = DRAW[id]?.(p, marks, t); return g ? `<svg viewBox="0 0 1600 900" font-family="'Archivo Variable',sans-serif" aria-hidden="true">${g}</svg>` : ''; };
/** shots whose labels hang on points saved by the renderer */
export const NEEDS = ['1.3', '3.1', '3.2', '4.1', '4.2', '4.3', '5.1a', '5.1b', '5.1c', '5.1d', '5.2', '5.3', '6.4', '6.5', '6.7', '7.2', '7.3', '7.4', '7.6', '8.1', '9.1', '9.3', '10.1', '10.2'];
