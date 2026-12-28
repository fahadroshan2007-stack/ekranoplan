// Fast static checks on the built site: budgets, no 3D code shipped, sizes, dashes in visible text.
import fs from 'node:fs'; import path from 'node:path';
const bad = [], dist = 'dist';
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : path.join(d, e.name)));
const files = walk(dist); let total = 0;
for (const f of files) {
  const n = fs.statSync(f).size; total += n; if (n > 25 * 1024 * 1024) bad.push(`${f} is over 25 MiB`);
  if (/\.(js|html)$/.test(f)) { const s = fs.readFileSync(f, 'utf8'); for (const w of ['getContext("webgl', 'WebGLRenderer', 'webgpu', 'BufferGeometry']) if (s.toLowerCase().includes(w.toLowerCase())) bad.push(`${f} contains ${w}`); }
}
const pkg = JSON.parse(fs.readFileSync('package.json', 'utf8')); if ({ ...pkg.dependencies, ...pkg.devDependencies }.three) bad.push('three is a site dependency');
if (/[—–]/.test(fs.readFileSync('src/shots.ts', 'utf8') + fs.readFileSync('src/main.ts', 'utf8') + fs.readFileSync('index.html', 'utf8'))) bad.push('dash in visible text');
console.log(`${files.length} files, ${(total / 1024 / 1024).toFixed(2)} MB`);
if (bad.length) { console.error('FAIL\n' + bad.join('\n')); process.exit(1); } console.log('OK');
