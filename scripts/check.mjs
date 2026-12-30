// Fast static checks on the built site: every picture present, size limits, 3D code only in the part loaded on demand, no dashes in visible text.
import fs from 'node:fs'; import path from 'node:path';
import { SHOTS } from '../src/shots.ts';
const bad = [], dist = process.env.SITE ?? 'build/site', MB = 1048576;
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : path.join(d, e.name)));
const files = walk(dist); let total = 0;
// the page's own scripts (those the HTML names) must hold no 3D code; the rest is fetched only near the model
const entry = [...fs.readFileSync(`${dist}/index.html`, 'utf8').matchAll(/(?:src|href)="[^"]*?(assets\/[^"]+\.js)"/g)].map((m) => path.join(dist, m[1]));
const current = new Set(entry), lazy = new Set();
for (const f of current) for (const [, n] of fs.readFileSync(f, 'utf8').matchAll(/["'`](?:\.\/|assets\/)([\w.-]+\.js)["'`]/g)) { const p = path.join(dist, 'assets', n); if (fs.existsSync(p) && !entry.includes(p)) lazy.add(p); }
for (const f of lazy) for (const [, n] of fs.readFileSync(f, 'utf8').matchAll(/from\s*["']\.\/([\w.-]+\.js)["']|import\(["']\.\/([\w.-]+\.js)["']\)/g)) if (n && !entry.includes(path.join(dist, 'assets', n))) lazy.add(path.join(dist, 'assets', n));
const words = ['webgl', 'webglrenderer', 'webgpu', 'buffergeometry'];
let heavy = 0;
for (const f of lazy) heavy += fs.statSync(f).size;
const glb = path.join(dist, 'm/km.glb');
if (!fs.existsSync(glb)) bad.push('m/km.glb is missing'); else heavy += fs.statSync(glb).size;
if (!lazy.size) bad.push('no part loaded on demand was found');
if (heavy > 3 * MB) bad.push(`the 3D part and model are ${(heavy / MB).toFixed(2)} MB, over 3`);
for (const f of files) {
  const n = fs.statSync(f).size; total += n; if (n > 25 * MB) bad.push(`${f} is over 25 MiB`);
  // old hashed files may be left in assets, so only what this page really loads first is searched
  if (f.endsWith('.html') || entry.includes(f)) { const s = fs.readFileSync(f, 'utf8').toLowerCase(); for (const w of words) if (s.includes(w)) bad.push(`${f} contains ${w}`); }
}
if (files.length > 20000) bad.push(`${files.length} files, the free host allows 20,000`);
const film = ['1.1', '1.2', '1.3', '2.2', '8.1', '8.2'], count = (s) => s.f + 1 + (s.lp ? s.lp + (s.by === 'three' ? 0 : 5) : film.includes(s.id) ? 6 : 0);
for (const w of [1600, 960]) {
  const size = {}, gone = [], add = (ch, id) => { const p = `${dist}/f/${w}/${id}.avif`; if (!fs.existsSync(p)) { gone.push(id); return 0; } const n = fs.statSync(p).size; size[ch] = (size[ch] ?? 0) + n; return n; };
  for (const s of SHOTS) for (let k = 0; k < count(s); k++) add(s.ch, `${s.id}/${k}`);
  for (let k = 0; k < 6; k++) add(1, `open/${k}`); add('inspect', 'spin/0'); for (let h = 0; h < 17; h++) for (let j = 0; j < 30; j++) add('inspect', `wave/${h}-${j}`);
  console.log(w, Object.entries(size).map(([c, n]) => `${c}: ${(n / MB).toFixed(1)}`).join('  '), 'MB'); for (const [c, n] of Object.entries(size)) if (n > 40 * MB) bad.push(`chapter ${c} at ${w} is ${(n / MB).toFixed(1)} MB, over 40`);
  if (gone.length) bad.push(`${gone.length} pictures missing at ${w}: ${[...new Set(gone.map((g) => g.split('/')[0]))].join(' ')}`);
}
for (const f of ['src/shots.ts', 'src/main.ts', 'src/inspect.ts', 'src/overlay.ts', 'src/apart.ts', 'src/apart3d.ts', 'src/apart-math.ts', 'src/apart.css', 'src/parts.json', 'index.html']) if (/[—–]/.test(fs.readFileSync(f, 'utf8'))) bad.push(`dash in ${f}`);
console.log(`${files.length} files, ${(total / MB).toFixed(1)} MB`);
if (bad.length) { console.error('FAIL\n' + bad.join('\n')); process.exit(1); } console.log('OK');
