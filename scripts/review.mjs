// Builds the Gate 3 page: every still beside its text, in one file. node scripts/review.mjs <finished pictures> <rendered frames with marks> <out.html> [extra html file]
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { overlay } from '../src/overlay.ts';
import { CHAPTERS, INSPECT_SETS, SHOTS } from '../src/shots.ts';

const [pics, raw, dest, extra] = process.argv.slice(2);
const files = readdirSync(pics).filter((f) => /-\d{4}\.webp$/.test(f)).sort();
const marks = (id, f) => { for (const by of ['blender', 'three']) { const p = join(raw, `${by}-${id}-${String(f).padStart(4, '0')}.json`); if (existsSync(p)) return JSON.parse(readFileSync(p, 'utf8')).marks ?? {}; } return {}; };
const near = (m, k) => Object.fromEntries(Object.entries(m).map(([n, q]) => [n, q.map(([x, y]) => [999 + (x - 999) * k, 500 + (y - 500) * k])]));      // 1.3 is one render, enlarged a little in 2D
const total = { '11.a': 1, '11.c': 90 };
const font = readFileSync('node_modules/@fontsource-variable/archivo/files/archivo-latin-standard-normal.woff2').toString('base64');
const light = new Set(['linen']), lookOf = (s, p) => (s.look === 'linen' && (s.id !== '5.3' || p < 0.15)) || s.id === '8.1' || s.id === '8.2' || (s.id === '8.3' && p < 0.08) || (s.id === 'T2-3' && p > 0.7) || (s.id === 'T5-6' && p > 0.35 && p < 0.6) || (s.id === 'T7-8' && p > 0.4) || (s.id === 'T8-9' && p > 0.2) || (s.id === 'T10-11' && p < 0.5);
let count = 0;
async function picture(s, name) {
  const f = +name.match(/-(\d{4})\.webp$/)[1], n = s.f || total[s.id] || 1, p = Math.min(1, f / n), img = readFileSync(join(pics, name)); count++;
  const where = n < 2 ? '' : p < 0.3 ? 'Start' : p > 0.9 ? 'End' : 'Middle';
  let over = ''; try { over = overlay(s.id, p, s.id === '1.3' ? near(marks('1.3', 0), 1 + 0.04 * p * p * (3 - 2 * p)) : marks(s.id, f)); } catch (e) { console.log('NO LABELS', s.id, f, e.message); }
  return `<figure class="${lookOf(s, p) ? 'light' : 'dark'}${s.id === '5.1d' || s.id === '5.2' || (s.id === '5.3' && p < 0.15) ? ' bare' : ''}"><div class="pic"><img alt="${s.h}${where ? `, ${where.toLowerCase()}` : ''}" loading="lazy" src="data:image/webp;base64,${img.toString('base64')}">${over}<div class="on"><h4>${s.h}</h4><p>${s.t || ''}</p></div></div>${where ? `<figcaption>${where}</figcaption>` : ''}</figure>`;
}
const all = [...SHOTS, ...INSPECT_SETS.filter((s) => s.id !== '11.b').map((s) => ({ ...s, ch: 11, h: s.what, t: '', from: '', to: '', moves: s.how, look: 'sea' }))];
let body = '', chapter = 0;
for (const s of all) {
  const mine = files.filter((f) => f.startsWith(`${s.id}-`) && /^-\d{4}\.webp$/.test(f.slice(s.id.length))); if (!mine.length) console.log('NO PICTURE', s.id);
  if (s.ch !== chapter) { chapter = s.ch; body += `<h2>${chapter}. ${CHAPTERS[chapter]}</h2>`; }
  const figs = await Promise.all(mine.map((f) => picture(s, f))), idle = join(pics, `${s.id}-loop.webp`), n = figs.length;
  if (existsSync(idle)) figs.push(`<figure class="dark idle"><div class="pic"><img alt="${s.h}, moving while the page is held still" loading="lazy" src="data:image/webp;base64,${readFileSync(idle).toString('base64')}"></div><figcaption>Moving, as it looks when the visitor stops scrolling</figcaption></figure>`);
  body += `<article id="s${s.id}"><div class="figs n${n}">${figs.join('')}</div><div class="words"><h3><span>${s.id}</span> ${s.h}</h3>${s.t ? `<p>${s.t}</p>` : ''}<p class="cam">${s.from ? `<b>From</b> ${s.from}<br><b>To</b> ${s.to}<br>` : ''}<b>${s.from ? 'Moves' : 'How'}</b> ${s.moves}</p>${s.note ? `<p class="cam">${s.note}</p>` : ''}
<div class="vote" data-id="${s.id}"><button data-v="ok">Approve</button><button data-v="fix">Needs a fix</button><textarea rows="2" aria-label="What to fix in ${s.id}" placeholder="What should change?"></textarea></div></div></article>`;
}
writeFileSync(dest, `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>KM stills, Gate 3</title><style>
@font-face{font-family:'Archivo Variable';src:url(data:font/woff2;base64,${font}) format('woff2');font-weight:100 900;font-stretch:62% 125%}
*{box-sizing:border-box;margin:0}body{font:400 16px/1.5 'Archivo Variable',sans-serif;background:#c4d1d5;color:#14252d;padding:28px clamp(16px,3vw,56px) 120px}
h1,h2,h3,h4{font-stretch:125%;line-height:1.08;letter-spacing:-.02em;text-wrap:balance}h1{font-size:clamp(30px,4vw,60px);font-weight:800}.lead{max-width:64ch;margin:14px 0 6px}
h2{font-size:clamp(24px,2.6vw,40px);font-weight:800;margin:72px 0 18px;border-top:2px solid #14252d;padding-top:14px}
article{display:grid;grid-template-columns:minmax(0,1fr) minmax(260px,340px);gap:28px;margin-bottom:46px;align-items:start}
.figs{display:grid;gap:12px}.n3{grid-template-columns:1fr 1fr}.n3 figure:nth-child(3),.idle{grid-column:1/-1}.n4{grid-template-columns:1fr 1fr}.pic{position:relative;aspect-ratio:16/9;background:#0a262e;overflow:hidden;container-type:inline-size}.pic img,.pic svg{position:absolute;inset:0;width:100%;height:100%;display:block}
figcaption{font-size:14px;color:#2c424c;padding-top:4px}.words h3{font-size:22px;font-weight:700;margin-bottom:10px}.words h3 span{font-weight:300}.cam{font-size:14px;color:#2c424c;margin-top:12px;line-height:1.42}
.on{display:none;position:absolute;inset:0 auto 0 0;width:54%;padding:9.5% 0 0 4.4%}.on h4{font-size:2.05cqw;margin-bottom:.6em;max-width:12.2em}.on p{font-size:1.02cqw;line-height:1.5;max-width:24.5em}.dark .on{color:#f1f4f0;background:linear-gradient(90deg,rgba(6,22,27,.9),rgba(6,22,27,.78) 42%,rgba(6,22,27,.32) 72%,transparent)}.light .on{background:linear-gradient(90deg,#c5d1d6 40%,rgba(197,209,214,.8) 52%,rgba(197,209,214,0) 68%)}.text .on{display:block}
button{font:inherit;color:inherit;background:none;border:1px solid #14252d;padding:7px 14px;cursor:pointer}button[aria-pressed=true]{background:#14252d;color:#f1f4f0}button:focus-visible,textarea:focus-visible{outline:3px solid #ff5a1f;outline-offset:2px}
.bare .on{background:none!important}.vote{margin-top:16px;display:flex;flex-wrap:wrap;gap:8px}textarea{display:none;width:100%;font:inherit;padding:8px;background:#d6e0e3;border:1px solid #14252d;color:inherit}.vote.fix textarea{display:block}
.bar{position:fixed;inset:auto 0 0 0;background:#14252d;color:#f1f4f0;padding:12px clamp(16px,3vw,56px);display:flex;gap:14px;align-items:center;flex-wrap:wrap;z-index:5}.bar button{border-color:#f1f4f0}.bar button[aria-pressed=true]{background:#f1f4f0;color:#14252d}.bar span{margin-left:auto;font-variant-numeric:tabular-nums}
@media(max-width:860px){article{grid-template-columns:1fr;gap:14px}.n3,.n4{grid-template-columns:1fr}}</style></head><body>
<h1>KM stills, Gate 3</h1>${extra ? readFileSync(extra, 'utf8') : ''}${body}
<div class="bar"><button id="t" aria-pressed="false">Show text on the pictures</button><button id="c">Copy my notes</button><span id="n"></span></div>
<script>const $=(q)=>document.querySelectorAll(q),K='km-gate3-round4',S=(()=>{try{return JSON.parse(localStorage.getItem(K))||{}}catch{return{}}})();
const show=()=>{let a=0;$('.vote').forEach(v=>{const s=S[v.dataset.id]||{};v.classList.toggle('fix',s.v==='fix');v.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===s.v));if(s.v==='ok')a++});document.getElementById('n').textContent=a+' of '+$('.vote').length+' approved';try{localStorage.setItem(K,JSON.stringify(S))}catch{}};
$('.vote').forEach(v=>{const id=v.dataset.id,t=v.querySelector('textarea');t.value=(S[id]||{}).t||'';v.addEventListener('click',e=>{const k=e.target.dataset.v;if(!k)return;S[id]={...S[id],v:(S[id]||{}).v===k?'':k};show()});t.addEventListener('input',()=>{S[id]={...S[id],t:t.value};show()})});show();
document.getElementById('t').onclick=e=>{const on=document.body.classList.toggle('text');e.target.setAttribute('aria-pressed',on)};
document.getElementById('c').onclick=async e=>{const l=[...$('.vote')].map(v=>v.dataset.id),ok=l.filter(i=>(S[i]||{}).v==='ok'),fx=l.filter(i=>(S[i]||{}).v==='fix');const s='Approved: '+(ok.length===l.length?'all':ok.join(', ')||'none')+'\\n'+fx.map(i=>i+': '+(S[i].t||'needs a fix')).join('\\n');try{await navigator.clipboard.writeText(s)}catch{const t=document.createElement('textarea');t.value=s;t.style.display='block';document.body.append(t);t.select();document.execCommand('copy');t.remove()}e.target.textContent='Copied';setTimeout(()=>e.target.textContent='Copy my notes',1500)};</script></body></html>`);
console.log(count, 'pictures,', (readFileSync(dest).length / 1e6).toFixed(1), 'MB');
