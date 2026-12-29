// Packs finished shots into one page that scrolls like the site. node scripts/part.mjs <finished pictures> <rendered frames with marks> <out.html> <shot>...
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { overlay } from '../src/overlay.ts';
import { FILM, SHOTS } from '../src/shots.ts';
const [pics, raw, dest, ...ids] = process.argv.slice(2), four = (n) => String(n).padStart(4, '0');
const marks = (id, f) => { const p = `${raw}/blender-${id}-${four(f)}.json`; return existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')).marks ?? {} : {}; };
const b64 = (f) => readFileSync(f).toString('base64');
const shots = ids.map((id) => SHOTS.find((s) => s.id === id)), pack = [], over = [], loops = [], raws = [], RAW = 5;
for (const s of shots) {
  pack.push(Array.from({ length: s.f + 1 }, (_, f) => b64(`${pics}/${s.id}-${four(f)}.webp`)));
  raws.push(Array.from({ length: RAW }, (_, k) => b64(`${pics}/${s.id}-${four(s.f + 1 + k)}.webp`)));
  loops.push(Array.from({ length: s.lp }, (_, f) => b64(`${pics}/${s.id}-loop-${String(f).padStart(2, '0')}.webp`)));
  over.push([...Array.from({ length: s.f + 1 }, (_, f) => overlay(s.id, f / s.f, marks(s.id, f))), ...Array.from({ length: RAW }, (_, f) => overlay(s.id, 1, marks(s.id, s.f + 1 + f))), ...Array.from({ length: s.lp }, (_, f) => overlay(s.id, 1, marks(s.id, s.f + f)))]);
}
const say = shots.map((s) => `<section><div class="say"><h2>${s.h}</h2><div class="body"><p>${s.t}</p>${(s.disputes ?? []).map((d) => `<div class="claims"><h3>${d.q}</h3>${d.a.map(([v, w]) => `<p><strong>${v}</strong><span>${w}</span></p>`).join('')}</div>`).join('')}${s.deep ? `<details><summary>Go deeper</summary><p>${s.deep}</p></details>` : ''}</div></div></section>`).join('');
const css = `@font-face{font-family:'Archivo Variable';src:url(data:font/woff2;base64,${b64('node_modules/@fontsource-variable/archivo/files/archivo-latin-standard-normal.woff2')}) format('woff2');font-weight:100 900;font-stretch:62% 125%}
:root{--x:clamp(20px,4.4vw,92px)}*{box-sizing:border-box;margin:0}html{background:#0a262e;scrollbar-color:#6d858c #14252d}body{font:400 clamp(16px,.92vw + 1px,20px)/1.5 'Archivo Variable',sans-serif;color:#f1f4f0}
#view{position:fixed;inset:0;overflow:hidden}#stage{position:absolute}#stage canvas,#stage svg{position:absolute;inset:0;width:100%;height:100%}
.scrim{position:fixed;inset:0 auto 0 0;width:54vw;pointer-events:none;background:linear-gradient(90deg,rgba(6,22,27,.9),rgba(6,22,27,.78) 42%,rgba(6,22,27,.32) 72%,transparent)}
main{position:relative}.say{position:fixed;left:var(--x);top:20vh;width:clamp(300px,25vw,470px);max-height:calc(80vh - 40px);overflow-y:auto;scrollbar-width:none;opacity:0;visibility:hidden}.say.on{visibility:visible}
h2{font-stretch:125%;text-wrap:balance;font-weight:700;font-size:clamp(26px,2.05vw,42px);line-height:1.06;letter-spacing:-.022em;margin-bottom:.62em}.body>*+*{margin-top:1em}
.claims{border-top:1px solid rgba(241,244,240,.34);padding-top:.75em}.claims h3{font-size:1em}.claims strong{display:block;font-size:1.24em;font-weight:600}.claims span{color:rgba(241,244,240,.78);font-size:.84em}
summary{cursor:pointer;font-weight:600;display:inline-block;border-bottom:2px solid #ff5a1f;list-style:none}summary::-webkit-details-marker{display:none}details p{margin-top:.7em}
footer{position:relative;z-index:3;background:#c4d1d5;color:#14252d;padding:12vh var(--x)}footer h3{font-size:1.25em}footer .name{font-size:clamp(26px,2.6vw,52px);font-weight:700;letter-spacing:-.022em;line-height:1.08;margin:.5em 0}footer p{max-width:38em}footer .name{max-width:none}footer a{color:inherit;text-underline-offset:3px}
button{position:fixed;right:var(--x);top:22px;font:inherit;font-size:15px;color:inherit;background:none;border:0;border-bottom:1px solid rgba(241,244,240,.34);padding:6px 0;cursor:pointer}:focus-visible{outline:3px solid #ff5a1f;outline-offset:3px}
@media(max-width:800px){#view{bottom:auto;height:37svh}.scrim{display:none}.say{top:calc(37svh + 18px);width:auto;right:20px;max-height:calc(63svh - 30px)}button{top:8px;text-shadow:0 0 8px #000a}}`;
// How it plays: a scroll picks the next resting point, the shot plays there at film speed (faster if the scroll runs ahead), then the sea, engines and air keep moving.
const js = String.raw`const W=1600,H=900,PX=8,RATE=24,RAW=E[0].length,q=(s)=>document.querySelector(s),cv=q('canvas'),g=cv.getContext('2d',{alpha:false}),lay=q('#lay'),st=q('#stage'),says=[...document.querySelectorAll('.say')];
const N=F.map(a=>a.length-1),S=N.map((_,i)=>N.slice(0,i).reduce((a,b)=>a+b,0)),END=S.map((s,i)=>s+N[i]),clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v)),seg=(v,a,b)=>clamp((v-a)/(b-a));
const all=F.map((a,i)=>a.concat(E[i],L[i])),mem=new Map(),busy=new Set(),log=[];
let still=false,head=0,goal=END[0],way=1,lastY=0,moved=0,set=-1,idle=0,fade=0,under=null,then=0,shown='';
const get=(id)=>{if(mem.has(id))return mem.get(id);if(!busy.has(id)&&busy.size<6){busy.add(id);const[i,k]=id.split('/'),s=atob(all[i][k]),b=new Uint8Array(s.length);for(let j=0;j<s.length;j++)b[j]=s.charCodeAt(j);createImageBitmap(new Blob([b],{type:'image/webp'})).then(m=>{mem.set(id,m);busy.delete(id)},()=>busy.delete(id))}};
const at=(h)=>{const i=Math.max(0,END.findIndex(e=>h<=e));return i+'/'+(h-S[i])};
const rest=(i,n)=>i+'/'+(n<=RAW?N[i]+n:N[i]+1+RAW+n%L[i].length);          // the first few pictures carry straight on from the shot, then the endless loop takes over
function layout(){const r=q('#view').getBoundingClientRect(),k=Math.max(r.width/W,r.height/H),w=W*k,h=H*k,fx=innerWidth<=800?1000:800;Object.assign(st.style,{width:w+'px',height:h+'px',left:Math.min(0,Math.max(r.width-w,r.width/2-fx*k))+'px',top:(r.height-h)/2+'px'});q('main').style.height=END.at(-1)*PX+innerHeight+60+'px';shown=''}
function onScroll(){const y=scrollY;if(Math.abs(y-set)<2){lastY=y;set=-1;return}set=-1;const d=y-lastY;lastY=y;if(!d)return;moved=performance.now();way=Math.sign(d);const p=y/PX;
goal=way>0?(END.find(e=>e>=p-.01)??END.at(-1)):(END.findLast(e=>e<=p+.01)??END[0])}
function tick(now,run=true){const dt=clamp(now-then,0,60);then=now;const i=END.indexOf(goal),gap=goal-head;
if(still){head=goal;idle=0;fade=0}
let id;if(head!==goal){
if(idle>0){under={i,n:idle,from:END.indexOf(head)};fade=1;idle=0}
const dir=Math.sign(gap),lag=Math.max(0,(scrollY/PX-head)*dir),rate=RATE*Math.min(4,1+Math.max(0,lag-70)/50);let to=head+dir*Math.min(Math.abs(gap),dt/1000*rate);
if(!mem.has(at(Math.round(to)))&&Math.round(to)!==Math.round(head)){get(at(Math.round(to)));to=head}          // never skip a picture that is still being opened
head=to;id=at(Math.round(head))}else{id=still?i+'/'+N[i]:rest(i,Math.floor(idle));if(!mem.has(id))get(id);else idle+=still?0:dt/1000*RATE;
if(now-moved>220&&Math.abs(scrollY-goal*PX)>2&&!(goal===END.at(-1)&&scrollY>goal*PX)){set=goal*PX;scrollTo(0,set)}}
const near=new Set([id]),dir=Math.sign(goal-head)||1,h=Math.round(head),add=(x)=>{near.add(x);get(x)};get(id);
for(let d=1;d<=22;d++){const x=h+d*(goal===head?1:dir);if(x>=0&&x<=END.at(-1))add(at(x))}
if(Math.abs(goal-head)<34)for(let n=1;n<RAW+1+L[i].length;n++)add(rest(i,n));if(under)for(let n=0;n<14;n++)near.add(rest(under.from,Math.floor(under.n)+n));
for(let d=1;d<=8;d++){const x=h-d*(goal===head?1:dir);if(x>=0&&x<=END.at(-1))add(at(x))}
for(const[a,b]of mem)if(!near.has(a)&&mem.size>76){b.close();mem.delete(a)}
const im=mem.get(id);if(im&&(id!==shown||fade>0)){g.globalAlpha=1;g.drawImage(im,0,0,W,H);
if(fade>0&&under){under.n+=dt/1000*RATE;const o=mem.get(rest(under.from,Math.floor(under.n)));if(o){g.globalAlpha=fade*fade*(3-2*fade);g.drawImage(o,0,0,W,H)}fade=Math.max(0,fade-dt/500);if(!fade)under=null}
if(id!==shown){const[a,k]=id.split('/');lay.innerHTML=O[a][k]||'';shown=id}log.push([now,id])}
says.forEach((e,j)=>{const p=head-S[j],o=j!==i?0:still?1:head>goal?1-seg(head-goal,8,26):seg(p,N[j]*.12,N[j]*.3),v=+(e.dataset.o||0),n=still?o:v+(o-v)*(1-Math.exp(-dt/110));e.dataset.o=n;e.style.opacity=n;e.classList.toggle('on',n>.02);e.querySelector('.body').style.opacity=j===i&&head<goal&&!still?seg(p,N[j]*.4,N[j]*.65):1});
if(run)requestAnimationFrame(tick)}
const b=q('button'),label=()=>{b.textContent=still?'Motion is off':'Motion is on';b.setAttribute('aria-pressed',String(!still))};b.onclick=()=>{still=!still;label()};
history.scrollRestoration='manual';addEventListener('scroll',onScroll,{passive:true});addEventListener('resize',layout);label();layout();requestAnimationFrame((n)=>{then=n;tick(n)});`;
const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>KM, finished shots ${ids[0]} to ${ids.at(-1)}</title><style>${css}</style></head><body><div id="view"><div id="stage"><canvas width="1600" height="900" role="img" aria-label="${shots.map((s) => s.h).join('. ')}"></canvas><div id="lay"></div></div></div><div class="scrim"></div><main>${say}</main><footer><h3>${FILM.h}</h3><p class="name"><a href="${FILM.url}">${FILM.name}</a></p><p>${FILM.by}. ${FILM.t}</p></footer><button type="button"></button>
<script>const F=${JSON.stringify(pack)},E=${JSON.stringify(raws)},L=${JSON.stringify(loops)},O=${JSON.stringify(over).replaceAll('</', '<\\/')};
${js}</script></body></html>`;
writeFileSync(dest, html); console.log(dest, (html.length / 1048576).toFixed(1), 'MB');
