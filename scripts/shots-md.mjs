// Writes content/shots.md from src/shots.ts and fails if a budget or word limit is broken.
import fs from 'node:fs';
import { SHOTS, CHAPTERS, INSPECT_SETS } from '../src/shots.ts';

const LIMIT = { blender: 1800, three: 1400 };
const words = (s) => (s.trim() ? s.trim().split(/\s+/).length : 0);
const per = {}, tot = { blender: 0, three: 0 }, bad = [];
const add = (k, r, n) => { (per[k] ??= { blender: 0, three: 0 })[r] += n; tot[r] += n; };

const rows = SHOTS.map((s) => {
  const key = s.kind ? 'Look changes' : `${s.ch}. ${CHAPTERS[s.ch]}`;
  if (s.by !== 'photo') add(key, s.by, s.by === 'blender' ? s.rf ?? s.f : s.f);
  if (s.fb) add(key, 'blender', s.fb);
  if (s.lp) { const b = s.by === 'blender' || s.fb; add(key, b ? 'blender' : 'three', s.lp + (b ? 6 : 0)); }   // six more Blender frames are faded over the start of each loop
  const n = words(s.t);
  if (!s.kind && (n < 40 || n > 80)) bad.push(`${s.id}: ${n} words`);
  if (/[—–]/.test(s.h + s.t + (s.deep ?? ''))) bad.push(`${s.id}: dash in text`);
  const frames = s.by === 'photo' ? '0 (real photo)' : `${s.f}${s.rf !== undefined ? ` (${s.rf} rendered)` : ''}${s.fb ? ` + ${s.fb} Blender` : ''}${s.lp ? ` + ${s.lp} loop` : ''}`;
  const who = { blender: 'Blender', three: 'three.js', photo: 'Photo' }[s.by];
  return `| ${s.id} | ${s.look} | ${who} | ${frames} | ${s.from} | ${s.to} | ${s.moves} | ${s.h}${n ? ` (${n} words)` : ''} |`;
});
for (const s of INSPECT_SETS) add('11. Inspect', 'blender', s.f);
for (const r of ['blender', 'three']) if (tot[r] > LIMIT[r]) bad.push(`${r}: ${tot[r]} frames, limit ${LIMIT[r]}`);

const md = `# Shot list

Generated from \`src/shots.ts\` by \`npm run shots\`. Edit the source, not this file.

**Blender ${tot.blender} of ${LIMIT.blender}. three.js ${tot.three} of about ${LIMIT.three}.**

| Chapter | Blender | three.js |
|---|---:|---:|
${Object.entries(per).map(([k, v]) => `| ${k} | ${v.blender} | ${v.three} |`).join('\n')}

Every shot moves for its listed frames, then holds while the text is read. Where a loop is listed, the hold plays that many frames round and round so the sea and engines keep moving. "Home position" is the one place on screen where the KM sits for every look change.

| Shot | Look | Renderer | Frames | Camera start | Camera end | What moves | Text |
|---|---|---|---:|---|---|---|---|
${rows.join('\n')}

## Inspect mode

| Set | What | Frames | How |
|---|---|---:|---|
${INSPECT_SETS.map((s) => `| ${s.id} | ${s.what} | ${s.f} | ${s.how} |`).join('\n')}

Clickable parts use one flat colour-coded mask per spin frame, rendered at low resolution from the same camera. These are cheap but still need machine time, so phase 2 has to measure them too.
`;
fs.writeFileSync(new URL('../content/shots.md', import.meta.url), md);
console.log(per, tot);
if (bad.length) { console.error('FAIL\n' + bad.join('\n')); process.exit(1); }
console.log('OK');
