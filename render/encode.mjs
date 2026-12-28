// Squeezes finished frames and reports sizes. node render/encode.mjs <folder>
import { readdirSync, statSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
const sharp = createRequire(resolve('render/three/package.json'))('sharp');
const dir = process.argv[2], rows = [];
for (const f of readdirSync(dir).filter((f) => /^(blender|three)-(?!test-lineup).*-\d{4}\.png$/.test(f)).sort()) {
  const src = join(dir, f), row = { frame: f, png: statSync(src).size };
  for (const [name, w, fn] of [
    ['webp75', 1920, (s) => s.webp({ quality: 75, effort: 5 })], ['webp60', 1920, (s) => s.webp({ quality: 60, effort: 5 })],
    ['avif50', 1920, (s) => s.avif({ quality: 50, effort: 5 })], ['avif40', 1920, (s) => s.avif({ quality: 40, effort: 5 })], ['webp70-1600', 1600, (s) => s.webp({ quality: 70, effort: 5 })],
  ]) {
    const buf = await fn(sharp(src).resize({ width: w, withoutEnlargement: true })).toBuffer(); row[name] = buf.length;
    if (f.endsWith('0000.png')) writeFileSync(src.replace('.png', `.${name}.${name.slice(0, 4)}`), buf);
  }
  rows.push(row); console.log(f, Object.entries(row).slice(1).map(([k, v]) => `${k} ${(v / 1024).toFixed(0)}KB`).join('  '));
}
writeFileSync(join(dir, 'sizes.json'), JSON.stringify(rows, null, 1));
