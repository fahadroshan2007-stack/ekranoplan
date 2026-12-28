// Projects machine-hours and download size for the whole site from measured test frames.
// node tools/project.mjs <seaSeconds> <seaKB> <drawSeconds> <drawKB> [setupSecondsPerJob] [framesPerJob]
import { readFileSync } from 'node:fs';
const [seaS, seaKB, drawS, drawKB, setup = 45, perJob = 20] = process.argv.slice(2).map(Number);
if ([seaS, seaKB, drawS, drawKB].some((v) => !Number.isFinite(v))) throw new Error('Give four measured numbers.');
const rows = readFileSync(new URL('../content/shots.md', import.meta.url), 'utf8').split('\n')
  .map((l) => l.match(/^\| ([^|]+) \| (\d+) \| (\d+) \|\s*$/)).filter(Boolean).map(([, name, b, t]) => ({ name, b: +b, t: +t }));
const sum = (k) => rows.reduce((a, r) => a + r[k], 0), B = sum('b'), T = sum('t');
const hours = (B * seaS + T * drawS + Math.ceil((B + T) / perJob) * setup) / 3600;
for (const r of rows) {
  const mb = (r.b * seaKB + r.t * drawKB) / 1024;
  console.log(r.name.padEnd(20), String(r.b).padStart(5), String(r.t).padStart(5), `${mb.toFixed(1)} MB`.padStart(10), mb > 40 ? 'OVER 40 MB' : '');
}
console.log(`frames ${B} Blender, ${T} three.js; projected ${hours.toFixed(1)} machine-hours (cap 150); whole site ${((B * seaKB + T * drawKB) / 1024).toFixed(0)} MB`);
