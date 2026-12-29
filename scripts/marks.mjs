// Gathers the points that labels hang on, frame by frame, into one file. node scripts/marks.mjs <folder of rendered json> [out]
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { SHOTS } from '../src/shots.ts';
import { NEEDS } from '../src/overlay.ts';
const [src, out = 'src/marks.json'] = process.argv.slice(2), all = {}, gone = [];
const near = (m, k) => Object.fromEntries(Object.entries(m).map(([n, q]) => [n, q.map(([x, y]) => [999 + (x - 999) * k, 500 + (y - 500) * k])]));      // 1.3 is one render, enlarged a little in 2D
for (const s of SHOTS.filter((q) => NEEDS.includes(q.id))) {
  const read = (f) => { const p = `${src}/${s.by}-${s.id}-${String(f).padStart(4, '0')}.json`; if (!existsSync(p)) { gone.push(`${s.id}:${f}`); return {}; } return JSON.parse(readFileSync(p, 'utf8')).marks ?? {}; };
  let last = ''; const base = s.id === '1.3' ? read(0) : null;
  all[s.id] = Array.from({ length: s.f + 1 + (s.lp ? s.lp - 1 : 0) }, (_, f) => {
    const p = f / (s.f || 1), m = base ? near(base, 1 + 0.04 * p * p * (3 - 2 * p)) : read(f), t = JSON.stringify(m, (_, v) => (typeof v === 'number' ? +v.toFixed(Math.abs(v) < 10 ? 3 : 1) : v));
    if (t === last) return 0; last = t; return JSON.parse(t);                       // 0 means the same as the frame before
  });
}
writeFileSync(out, JSON.stringify(all)); console.log(out, Math.round(JSON.stringify(all).length / 1024), 'KB', gone.length ? `missing ${gone.length}: ${gone.slice(0, 8).join(' ')}` : 'complete');
