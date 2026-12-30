// Puts every picture of a shot into one file, so the site makes one request a shot instead of one a frame.
// node scripts/pack.mjs     reads public/f/<width>/<shot>/<k>.avif, writes public/p/<width>/<shot>-<hash>.bin and src/packs.json
// A pack is the pictures one after another, in order. Their sizes are in packs.json. The hash changes with the pictures, so browsers may keep a pack for good.
import { createHash } from 'node:crypto'; import fs from 'node:fs';
import { SHOTS } from '../src/shots.ts';
const WIDE = process.env.WIDE ?? '960', FILM = ['1.1', '1.2', '1.3', '2.2', '8.1', '8.2'], out = 'public/p', list = {};
export const count = (s) => s.f + 1 + (s.lp ? s.lp + (s.by === 'three' ? 0 : 5) : FILM.includes(s.id) ? 6 : 0);
const waves = Array.from({ length: 17 }, (_, h) => [`wave-${h}`, 30, (k) => `wave/${h}-${k}`]);
const film = [['open', 6, (k) => `open/${k}`], ...SHOTS.map((s) => [s.id, count(s), (k) => `${s.id}/${k}`])];
fs.rmSync(out, { recursive: true, force: true }); let gone = 0;
for (const [w, sets] of WIDE === '1600' ? [['1600', [...film, ...waves]], ['960', [...film, ...waves]]] : [['960', [...film, ...waves]], ['1600', waves]]) {
  fs.mkdirSync(`${out}/${w}`, { recursive: true }); list[w] = {}; let total = 0, most = 0;
  for (const [name, n, at] of sets) {
    const files = Array.from({ length: n }, (_, k) => `public/f/${w}/${at(k)}.avif`), miss = files.filter((f) => !fs.existsSync(f)); if (miss.length) { gone += miss.length; console.error('missing', miss.slice(0, 3).join(' '), miss.length); continue; }
    const bits = files.map((f) => fs.readFileSync(f)), all = Buffer.concat(bits), hash = createHash('sha256').update(all).digest('hex').slice(0, 10);
    fs.writeFileSync(`${out}/${w}/${name}-${hash}.bin`, all); list[w][name] = [hash, bits.map((b) => b.length)]; total += all.length; most = Math.max(most, all.length);
  }
  console.log(w, Object.keys(list[w]).length, 'packs', (total / 1048576).toFixed(1), 'MB, largest', (most / 1048576).toFixed(1));
}
fs.writeFileSync('src/packs.json', JSON.stringify(list) + '\n'); if (gone) process.exit(1);
