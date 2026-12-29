// Packs finished shots into one page that scrolls like the site. node scripts/part.mjs <finished pictures> <rendered frames with marks> <out.html> <shot>...
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { overlay } from '../src/overlay.ts';
import { SHOTS } from '../src/shots.ts';
const [pics, raw, dest, ...ids] = process.argv.slice(2), four = (n) => String(n).padStart(4, '0');
const marks = (id, f) => { const p = `${raw}/blender-${id}-${four(f)}.json`; return existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')).marks ?? {} : {}; };
const b64 = (f) => readFileSync(f).toString('base64');
const shots = ids.map((id) => SHOTS.find((s) => s.id === id)), pack = [], over = [], loops = [];
for (const s of shots) {
  pack.push(Array.from({ length: s.f + 1 }, (_, f) => b64(`${pics}/${s.id}-${four(f)}.webp`)));
  loops.push(Array.from({ length: s.lp }, (_, f) => b64(`${pics}/${s.id}-loop-${String(f).padStart(2, '0')}.webp`)));
  over.push([...Array.from({ length: s.f + 1 }, (_, f) => overlay(s.id, f / s.f, marks(s.id, f))), ...Array.from({ length: s.lp }, (_, f) => overlay(s.id, 1, marks(s.id, s.f + f)))]);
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
button{position:fixed;right:var(--x);top:22px;font:inherit;font-size:15px;color:inherit;background:none;border:0;border-bottom:1px solid rgba(241,244,240,.34);padding:6px 0;cursor:pointer}:focus-visible{outline:3px solid #ff5a1f;outline-offset:3px}
@media(max-width:800px){#view{bottom:auto;height:37svh}.scrim{display:none}.say{top:calc(37svh + 18px);width:auto;right:20px;max-height:calc(63svh - 30px)}button{top:8px;text-shadow:0 0 8px #000a}}`;
const js = `const W=1600,H=900,PX=15,HOLD=.85,q=(s)=>document.querySelector(s),cv=q('canvas'),g=cv.getContext('2d',{alpha:false}),lay=q('#lay'),st=q('#stage'),secs=[...document.querySelectorAll('section')],says=[...document.querySelectorAll('.say')];
const N=F.map(a=>a.length-1),clamp=(v,a=0,b=1)=>Math.min(b,Math.max(a,v)),seg=(v,a,b)=>clamp((v-a)/(b-a));let still=false,tops=[],hs=[],vh=1,y=scrollY,shown='',mode='',old=null,oldA=0,t=0,then=performance.now(),want=new Set();
const all=F.map((a,i)=>a.concat(L[i])),mem=new Map(),busy=new Set();
const get=(i,k)=>{const id=i+'/'+k;if(mem.has(id))return mem.get(id);if(!busy.has(id)&&busy.size<8){busy.add(id);const s=atob(all[i][k]),b=new Uint8Array(s.length);for(let j=0;j<s.length;j++)b[j]=s.charCodeAt(j);createImageBitmap(new Blob([b],{type:'image/webp'})).then(m=>{mem.set(id,m);busy.delete(id)},()=>busy.delete(id))}};
function layout(){vh=innerHeight;let at=0;secs.forEach((e,i)=>{hs[i]=(still?0:N[i]*PX)+vh*HOLD;tops[i]=at;at+=hs[i];e.style.height=hs[i]+'px'});q('main').style.paddingBottom=vh+'px';const r=q('#view').getBoundingClientRect(),k=Math.max(r.width/W,r.height/H),w=W*k,h=H*k,fx=innerWidth<=800?1000:800;Object.assign(st.style,{width:w+'px',height:h+'px',left:Math.min(0,Math.max(r.width-w,r.width/2-fx*k))+'px',top:(r.height-h)/2+'px'});shown=''}
function tick(now){const dt=Math.min(100,now-then);then=now;const to=clamp(scrollY,0,document.documentElement.scrollHeight-vh);y=still||Math.abs(to-y)>vh*3||Math.abs(to-y)<.4?to:y+(to-y)*(1-Math.exp(-dt/83));
let i=tops.findIndex((a,k)=>y<a+hs[k]);if(i<0)i=N.length-1;const m=still?0:N[i]*PX,ly=Math.min(y-tops[i],hs[i]),f=Math.round(clamp(m?ly/m:1)*N[i]),idle=!still&&f===N[i]&&Math.abs(to-y)<1;if(idle)t+=dt;else t=0;
const k=idle?N[i]+1+Math.floor(t/1000*24)%L[i].length:f,md=idle?'idle'+i:'run';
if(md!==mode){if(mode&&!still){old=old||document.createElement('canvas');old.width=W;old.height=H;old.getContext('2d').drawImage(cv,0,0);oldA=1}mode=md}
const near=new Set([i+'/'+k]);const im=get(i,k);for(let d=1;d<14;d++)for(const s of[1,-1]){let a=i,b=f+d*s;if(b>N[a]){if(a===N.length-1)continue;b-=N[a]+1;a++}if(b<0){if(!a)continue;a--;b+=N[a]+1}near.add(a+'/'+b);if(b>=0&&b<=N[a])get(a,b)}
if(f>N[i]-16)for(let d=1;d<=L[i].length;d++){near.add(i+'/'+(N[i]+d));get(i,N[i]+d)}
for(const[id,b]of mem)if(!near.has(id)&&mem.size>70){b.close();mem.delete(id)}
if(im&&(shown!==i+'/'+k||oldA>0)){g.globalAlpha=1;g.drawImage(im,0,0,W,H);if(oldA>0){g.globalAlpha=oldA;g.drawImage(old,0,0);oldA=Math.max(0,oldA-dt/260)}if(shown!==i+'/'+k){lay.innerHTML=O[i][k];shown=i+'/'+k}}
says.forEach((e,j)=>{const o=j!==i?0:still?1:Math.min(j?seg(ly,vh*.05,vh*.16):1,j===N.length-1?1:1-seg(ly,hs[j]-vh*.13,hs[j]-vh*.02));e.style.opacity=o;e.classList.toggle('on',o>.02);if(j===i)e.querySelector('.body').style.opacity=still?1:seg(ly,m*.3,m*.5+1)});requestAnimationFrame(tick)}
const b=q('button');const label=()=>{b.textContent=still?'Motion is off':'Motion is on';b.setAttribute('aria-pressed',String(!still))};b.onclick=()=>{still=!still;label();layout()};addEventListener('resize',layout);label();layout();requestAnimationFrame(tick);`;
const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>KM, finished shots ${ids[0]} to ${ids.at(-1)}</title><style>${css}</style></head><body><div id="view"><div id="stage"><canvas width="1600" height="900" role="img" aria-label="${shots.map((s) => s.h).join('. ')}"></canvas><div id="lay"></div></div></div><div class="scrim"></div><main>${say}</main><button type="button"></button>
<script>const F=${JSON.stringify(pack)},L=${JSON.stringify(loops)},O=${JSON.stringify(over).replaceAll('</', '<\\/')};
${js}</script></body></html>`;
writeFileSync(dest, html); console.log(dest, (html.length / 1048576).toFixed(1), 'MB');
