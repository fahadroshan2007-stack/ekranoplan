import fs from 'node:fs'; import path from 'node:path';
// Old hashed files are left in place, so a page that is open while the site is rebuilt never asks for a file that is gone.
// Tests build into build/site instead: npx vite build --outDir build/site --emptyOutDir
// public/ is copied without the single pictures: the site loads them in packs (scripts/pack.mjs).
let out;
const copy = { name: 'copy-public', apply: 'build', configResolved(c) { out = path.resolve(c.root, c.build.outDir); }, closeBundle() { fs.cpSync('public', out, { recursive: true, filter: (f) => !/^public[\\/]f[\\/]\d+[\\/](?!spin([\\/]0\.avif)?$)/.test(f) }); } };
export default { plugins: [copy], build: { emptyOutDir: false, copyPublicDir: false } };
