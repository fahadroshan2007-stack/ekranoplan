// Draws frames by number in headless Chromium with software rendering. Finished frames are skipped.
// node render/three/run.mjs <out folder> <width> <shot:first[-last]> ...
import { createServer } from 'node:http';
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { extname, join, normalize, resolve } from 'node:path';
import { chromium } from 'playwright';

if (!process.env.CI) { console.error('This runs on the render machine only.'); process.exit(1); }
const [out, width, ...items] = process.argv.slice(2);
const root = resolve('.'), here = resolve('render/three');
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary' };
const server = createServer((q, s) => {
  const path = normalize(decodeURIComponent(new URL(q.url, 'http://x').pathname)).replace(/^([/\\]|\.\.)+/, '');
  const file = join(path.startsWith('node_modules') ? here : root, path);
  if (!existsSync(file) || !statSync(file).isFile()) { s.writeHead(404); s.end(); return; }
  s.writeHead(200, { 'content-type': types[extname(file)] ?? 'application/octet-stream' }); s.end(readFileSync(file));
}).listen(0, '127.0.0.1');
await new Promise((r) => server.once('listening', r));
mkdirSync(out, { recursive: true });

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 640, height: 360 } });
page.on('console', (m) => console.log('page:', m.text()));
page.on('pageerror', (e) => { console.error('page error:', e.message); process.exitCode = 1; });
await page.goto(`http://127.0.0.1:${server.address().port}/render/three/page.html`);
await page.waitForFunction(() => window.ready || window.failed, null, { timeout: 120000 });
if (await page.evaluate(() => window.failed)) throw new Error(await page.evaluate(() => window.failed));

for (const item of items) {
  const [shot, span] = item.split(':'), [first, last = first] = span.split('-');
  for (let f = +first; f <= +last; f++) {
    const file = join(out, `${shot}-${String(f).padStart(4, '0')}.png`);
    if (existsSync(file) && statSync(file).size > 1000) { console.log('SKIP', file); continue; }
    const t = performance.now();
    try {                                                              // one broken drawing must not cost the others
      const { url, marks } = await page.evaluate(([s, n, w]) => window.draw(s, n, w), [shot, f, +width]);
      writeFileSync(file, Buffer.from(url.slice(url.indexOf(',') + 1), 'base64'));
      const log = { shot, frame: f, render: +((performance.now() - t) / 1000).toFixed(2), width: +width, marks };
      writeFileSync(file.replace('.png', '.json'), JSON.stringify(log));
      console.log('FRAME', shot, f, log.render);
    } catch (e) { console.log('FAILED', shot, f, e.message); process.exitCode = 1; }
  }
}
await browser.close(); server.close();
