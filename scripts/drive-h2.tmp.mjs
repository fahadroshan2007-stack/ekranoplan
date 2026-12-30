// Opens the built site in a hidden browser (3D only with GL=1) and runs a small script against it.
// URL_BASE=https://name.pages.dev tests a live address instead of the SITE folder.
// node scripts/drive.mjs <script.mjs> [width] [height] [query]    the script exports default async ({ js, shot, wait, key, wheel, rest, log }) => {}
import { spawn, spawnSync } from 'node:child_process';
import { createReadStream, existsSync, mkdtempSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { extname, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
const [file, w = 1600, h = 900, query = '?motion=on'] = process.argv.slice(2), root = resolve(process.env.SITE ?? 'build/site'), sent = { n: 0, bytes: 0 };
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.avif': 'image/avif', '.woff2': 'font/woff2', '.jpg': 'image/jpeg' };
const server = createServer((q, s) => {
  let p = join(root, decodeURIComponent(q.url.split('?')[0])); if (existsSync(p) && statSync(p).isDirectory()) p = join(p, 'index.html');
  if (!p.startsWith(root) || !existsSync(p)) { s.writeHead(404); s.end(); return; }
  const n = statSync(p).size; sent.n++; sent.bytes += n; s.writeHead(200, { 'content-type': types[extname(p)] ?? 'application/octet-stream', 'content-length': n, 'cache-control': 'max-age=600' }); createReadStream(p).pipe(s);
}).listen(0, '127.0.0.1'); await new Promise((r) => server.once('listening', r));
const dir = mkdtempSync(join(tmpdir(), 'site-')), win = process.platform === 'win32', edge = process.env.BROWSER ?? (win ? 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' : '/opt/pw-browsers/chromium');
const child = spawn(edge, ['--headless=new', ...(win ? [] : ['--no-sandbox']), ...(process.env.GL ? ['--enable-unsafe-swiftshader'] : ['--disable-gpu', '--disable-3d-apis']), '--disable-quic', '--no-first-run', '--hide-scrollbars', '--disable-features=CalculateNativeWinOcclusion', '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding', `--user-data-dir=${dir}`, `--window-size=${w},${h}`, '--remote-debugging-port=0', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const stop = () => { win ? spawnSync('taskkill', ['/F', '/T', '/PID', String(child.pid)]) : child.kill('SIGKILL'); server.close(); try { rmSync(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch {} };
const limit = setTimeout(() => { console.log('TIMED OUT'); stop(); process.exit(1); }, +(process.env.LIMIT ?? 110000));
try {
  const port = await new Promise((ok) => { let t = ''; child.stderr.on('data', (d) => { t += d; const m = t.match(/127\.0\.0\.1:(\d+)\/devtools/); if (m) ok(m[1]); }); });
  const tab = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page'), ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r, { once: true }));
  let n = 0; const wait4 = new Map(), errors = [];
  ws.addEventListener('message', (e) => { const m = JSON.parse(e.data); if (m.id) { wait4.get(m.id)(m); wait4.delete(m.id); } else if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text); else if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error') errors.push(`${m.params.entry.text} ${m.params.entry.url ?? ''}`); });
  const cdp = (method, params = {}) => new Promise((ok) => { wait4.set(++n, ok); ws.send(JSON.stringify({ id: n, method, params })); }), wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const js = async (code) => { const r = (await cdp('Runtime.evaluate', { expression: code, awaitPromise: true, returnByValue: true })).result; if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text); return r.result.value; };
  await cdp('Runtime.enable'); await cdp('Log.enable'); await cdp('Page.enable'); await cdp('Emulation.setFocusEmulationEnabled', { enabled: true }); await cdp('Emulation.setDeviceMetricsOverride', { width: +w, height: +h, deviceScaleFactor: +w < 800 ? 2 : 1, mobile: +w < 800 });
  await cdp('Page.navigate', { url: `${process.env.URL_BASE ?? `http://127.0.0.1:${server.address().port}`}/${query}` }); for (let i = 0; i < 100 && !(await js('!!window.__site')); i++) await wait(100);
  const shot = async (name) => writeFileSync(name, Buffer.from((await cdp('Page.captureScreenshot', { format: 'png' })).result.data, 'base64'));
  const wheel = (y) => cdp('Input.dispatchMouseEvent', { type: 'mouseWheel', x: w * 0.6, y: h * 0.5, deltaX: 0, deltaY: y });
  const key = async (k, code = k) => { for (const type of ['keyDown', 'keyUp']) await cdp('Input.dispatchKeyEvent', { type, key: k, code, windowsVirtualKeyCode: { ArrowRight: 39, ArrowLeft: 37, ArrowDown: 40, ArrowUp: 38, Tab: 9, Enter: 13, ' ': 32, Escape: 27 }[k] }); };
  const rest = async (ms = 15000) => { const t = Date.now(); while (Date.now() - t < ms) { if (await js('__site.film.stop === __site.film.goal && __site.film.frame !== ""')) return true; await wait(80); } return false; };
  await (await import(pathToFileURL(resolve(file)).href)).default({ js, shot, wait, key, wheel, rest, cdp, sent, log: console.log, w: +w, h: +h });
  const real = [...new Set(errors)]; console.log(real.length ? `PAGE ERRORS ${real.length}\n${real.slice(0, 8).join('\n')}` : 'no page errors');
} catch (e) { console.log('FAILED', e.message); process.exitCode = 1; } finally { clearTimeout(limit); stop(); }
