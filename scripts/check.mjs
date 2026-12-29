// Fast static checks on the built site: every picture present, size limits, no 3D code shipped, no dashes in visible text.
import fs from 'node:fs'; import path from 'node:path';
import { PARTS, SHOTS } from '../src/shots.ts';
const bad = [], dist = process.env.SITE ?? 'build/site', MB = 1048576;
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : path.join(d, e.name)));
const files = walk(dist); let total = 0;
for (const f of files) {
  const n = fs.statSync(f).size; total += n; if (n > 25 * MB) bad.push(`${f} is over 25 MiB`);
  if (/\.(js|html)$/.test(f)) { const s = fs.readFileSync(f, 'utf8').toLowerCase(); for (const w of ['webgl', 'webglrenderer', 'webgpu', 'buffergeometry']) if (s.includes(w)) bad.push(`${f} contains ${w}`); }
}
if (files.length > 20000) bad.push(`${files.length} files, the free host allows 20,000`);
const film = ['1.1', '1.2', '1.3', '2.2', '8.1', '8.2'], count = (s) => s.f + 1 + (s.lp ? s.lp + (s.by === 'three' ? 0 : 5) : film.includes(s.id) ? 6 : 0);
for (const w of [1600, 960]) {
  const size = {}, gone = [], add = (ch, id) => { const p = `${dist}/f/${w}/${id}.avif`; if (!fs.existsSync(p)) { gone.push(id); return 0; } const n = fs.statSync(p).size; size[ch] = (size[ch] ?? 0) + n; return n; };
  for (const s of SHOTS) for (let k = 0; k < count(s); k++) add(s.ch, `${s.id}/${k}`);
  for (let k = 0; k < 6; k++) add(1, `open/${k}`); for (let k = 0; k < 30; k++) add('inspect', `spin/${k}`); for (const p of Object.keys(PARTS)) add('inspect', `part/${p}`); for (let h = 0; h < 5; h++) for (let j = 0; j < 30; j++) add('inspect', `wave/${h}-${j}`);
  console.log(w, Object.entries(size).map(([c, n]) => `${c}: ${(n / MB).toFixed(1)}`).join('  '), 'MB'); for (const [c, n] of Object.entries(size)) if (n > 40 * MB) bad.push(`chapter ${c} at ${w} is ${(n / MB).toFixed(1)} MB, over 40`);
  if (gone.length) bad.push(`${gone.length} pictures missing at ${w}: ${[...new Set(gone.map((g) => g.split('/')[0]))].join(' ')}`);
}
const pkg = JSON.parse(fs.readFileSync('package.json', 'utf8')); if ({ ...pkg.dependencies, ...pkg.devDependencies }.three) bad.push('three is a site dependency');
for (const f of ['src/shots.ts', 'src/main.ts', 'src/inspect.ts', 'src/overlay.ts', 'index.html']) if (/[—–]/.test(fs.readFileSync(f, 'utf8'))) bad.push(`dash in ${f}`);
console.log(`${files.length} files, ${(total / MB).toFixed(1)} MB`);
if (bad.length) { console.error('FAIL\n' + bad.join('\n')); process.exit(1); } console.log('OK');
