// Runs tools/playback.html in a hidden Edge window and prints the frame rate. 2D canvas only: WebGL is switched off.
// node tools/playback.mjs "name=sea-avif-&n=24&ext=avif" ["run(6)" or "stream(8, 40)"]   (needs `npm run dev`)
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const [query, call_ = "run(6)", base = 'http://localhost:5199'] = process.argv.slice(2), port = 9300 + Math.floor(Math.random() * 600);
const edge = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync);
const home = mkdtempSync(join(tmpdir(), 'playback-'));
const app = spawn(edge, ['--headless=new', '--disable-webgl', '--disable-3d-apis', '--no-first-run', `--remote-debugging-port=${port}`, `--user-data-dir=${home}`, '--window-size=1920,1200', `${base}/tools/playback.html?${query}`], { stdio: 'ignore' });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
try {
  let page; for (let i = 0; i < 40 && !page; i++) { await wait(250); page = await fetch(`http://127.0.0.1:${port}/json`).then((r) => r.json()).then((l) => l.find((t) => t.type === 'page')).catch(() => null); }
  const ws = new WebSocket(page.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
  let id = 0; const call = (method, params = {}) => new Promise((r) => { const me = ++id; const on = (e) => { const m = JSON.parse(e.data); if (m.id === me) { ws.removeEventListener('message', on); r(m.result); } }; ws.addEventListener('message', on); ws.send(JSON.stringify({ id: me, method, params })); });
  for (let i = 0; i < 40; i++) { const r = await call("Runtime.evaluate", { expression: "window.ready === true", returnByValue: true }); if (r.result?.value) break; await wait(200); }
  const r = await call('Runtime.evaluate', { expression: `${call_}.then(JSON.stringify)`, awaitPromise: true, returnByValue: true });
  console.log(r.result?.value ?? JSON.stringify(r)); call('Browser.close'); await wait(800);
} finally { app.kill(); await wait(300); rmSync(home, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); }
