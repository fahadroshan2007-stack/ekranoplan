import './style.css';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { CHAPTERS, FILM, PARTS, SHOTS, SOURCES, type Shot } from './shots.ts';
import { CLOSE, SCENES, WHOLE, inspect, setPhoto, type InspectState, type View } from './sketch/scenes';
import { initTiles, clamp, seg, labels } from './sketch/kit';
import { live, type Part } from './sketch/km';

gsap.registerPlugin(ScrollTrigger);
const $ = <T extends Element>(s: string, r: ParentNode = document) => r.querySelector(s) as T;
const root = document.documentElement;
const sys = matchMedia('(prefers-reduced-motion: reduce)');
const asked = new URLSearchParams(location.search).get('motion') ?? (window as { MOTION?: string }).MOTION;
/** follows the system setting until the visitor chooses for themselves */
const still = { matches: asked ? asked === 'off' : sys.matches };
const PX = 15;          // scroll pixels per frame of movement
const HOLD = 0.85;      // screens of scroll while the frame stands still
const HOLD_TURN = 0.45; // same, for look changes

// ---- text ------------------------------------------------------------------------
const story = $<HTMLElement>('#story');
const WHO = { blender: 'Blender', three: 'three.js', photo: 'Real photo' };
const first = new Set<number>();
story.innerHTML = SHOTS.map((s) => {
  const opens = !s.kind && !first.has(s.ch) && !SHOTS.some((o) => o.kind && o.ch === s.ch); if (!s.kind) first.add(s.ch);
  const claims = (s.disputes ?? []).map((d) => `<div class="claims"><h3>${d.q}</h3><ul>${d.a.map(([v, w]) => `<li><strong>${v}</strong><span>${w}</span></li>`).join('')}</ul></div>`).join('');
  return `<section class="stop" id="s${s.id.replace('.', '-')}"><div class="say${s.kind ? ' turn' : ''}"><h2>${opens ? `<span class="chap">${CHAPTERS[s.ch]}</span>` : ''}${s.h}</h2>${s.t ? `<div class="body"><p>${s.t}</p>${claims}${s.deep ? `<details><summary>Go deeper</summary><p>${s.deep}</p></details>` : ''}${s.note ? `<p class="small">${s.note}</p>` : ''}${s.exaggerated ? '<p class="small">Picture exaggerated for clarity.</p>' : ''}</div>` : ''}</div></section>`;
}).join('');
const secs = [...story.querySelectorAll<HTMLElement>('.stop')], says = secs.map((s) => $<HTMLElement>('.say', s));

$('#sources').innerHTML = `<div><h2>Sources and arguments</h2><p>Every number on this site has a source. Where sources disagree we show both, name both, and leave the choice to you.</p></div>
<div><h3>Where the sources disagree</h3><ul>${SHOTS.flatMap((s) => s.disputes ?? []).map((d) => `<li><strong>${d.q}</strong><p>${d.a.map(([v, w]) => `${v} (${w})`).join('. ')}.</p></li>`).join('')}</ul>
<h3>Sources</h3><ul>${SOURCES.map(([n, u]) => `<li><a href="${u}">${n}</a></li>`).join('')}</ul>
<h3>Picture and sound credits</h3><p>Satellite photograph of Kaspiysk, 19 March 1968: National Reconnaissance Office, public domain. Rotated and cropped. All other pictures are drawn for this site. Sound credits will be listed here in phase 5.</p></div>
<div class="film"><h3>${FILM.h}</h3><p class="name"><a href="${FILM.url}">${FILM.name}</a></p><p>${FILM.by}. ${FILM.t}</p></div>`;

// ---- chapter rail ------------------------------------------------------------------
const rail = $<HTMLElement>('.rail');
const anchor = (ch: number) => (ch === 11 ? '#inspect' : `#s${SHOTS.find((s) => s.ch === ch)!.id.replace('.', '-')}`);
rail.innerHTML = `<svg viewBox="0 -2 92 25" aria-hidden="true"><g transform="matrix(-1 0 0 -1 92 22)"><path fill="currentColor" d="M0 4.2C1.5 6 4 7 8.5 7.4L10.6 9L13 9.2L15 12L11 13L12.6 14.4H19.4L21.6 13L18.6 12V8.9L67 8.4L79 15.6L85 22H90V15.4L91.6 .8H88.6L87.4 6L58 2V.9C40 0 8 .8 0 4.2Z"/><path fill="var(--air)" d="M37 .4H55V-1.6H37Z"/></g></svg>
<ol>${CHAPTERS.slice(1).map((c, i) => `<li><a href="${anchor(i + 1)}">${c}</a></li>`).join('')}</ol>
<div class="now"><span></span><select aria-label="Go to chapter">${CHAPTERS.slice(1).map((c, i) => `<option value="${i + 1}">${c}</option>`).join('')}</select></div>`;
const glyph = $<SVGElement>('svg', rail), links = [...rail.querySelectorAll('a')], pick = $<HTMLSelectElement>('select', rail), nowText = $<HTMLElement>('.now span', rail);

// ---- layout --------------------------------------------------------------------------
let vh = 1, vw = 1, phone = false, tops: number[] = [], heights: number[] = [], labTop = 0, labH = 0;
const move = (s: Shot) => (still.matches ? 0 : s.f * PX);
const canvas = $<HTMLCanvasElement>('#stage'), ctx = canvas.getContext('2d', { alpha: false })!;
const buf = document.createElement('canvas'), btx = buf.getContext('2d')!;
let fit = { s: 1, x: 0, y: 0 }, dirty = true;
function layout() {
  vh = innerHeight; vw = innerWidth; phone = vw <= 800;
  secs.forEach((e, i) => { const s = SHOTS[i]; heights[i] = Math.round(move(s) + vh * (s.kind ? HOLD_TURN : HOLD)); e.style.height = `${heights[i]}px`; });
  let y = 0; tops = heights.map((h) => { const t = y; y += h; return t; }); labTop = y;
  labH = $<HTMLElement>('#inspect').offsetHeight;
  const w = vw, h = phone ? canvas.clientHeight : vh, d = Math.min(devicePixelRatio, phone ? 1.5 : 1.25);
  for (const c of [canvas, buf]) { c.width = Math.round(w * d); c.height = Math.round(h * d); }
  const k = Math.max(w / 1600, h / 900); const fx = phone ? 1000 : 800;
  fit = { s: k * d, x: Math.min(0, Math.max(w - 1600 * k, w / 2 - fx * k)) * d, y: ((h - 900 * k) / 2) * d }; labels.right = (canvas.width - fit.x) / fit.s - 24; dirty = true;
}

// ---- drawing -------------------------------------------------------------------------
function draw(g: CanvasRenderingContext2D, i: number, p: number, f: number) {
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.clearRect(0, 0, canvas.width, canvas.height);
  g.setTransform(fit.s, 0, 0, fit.s, fit.x, fit.y); labels.scale = !phone || SHOTS[i].id === '8.1' ? 1 : SHOTS[i].id.startsWith('5.1') ? 1.2 : 1.6;
  g.save(); (SCENES[SHOTS[i].id] ?? SCENES[SHOTS[i].id.slice(0, -1)])(g, p, f); g.restore();
}
const themeOf = (s: Shot, p: number) => {
  if (s.look === 'recon' || (s.id === 'T2-3' && p < 0.62)) return 'grey';
  if (s.look === 'sea' || (s.id === '5.3' && p > 0.16) || (s.id === 'T5-6' && (p < 0.12 || p > 0.7)) || (s.id === 'T7-8' && p < 0.36) || (s.id === 'T10-11' && p > 0.58)) return 'dark';
  return 'light';
};
/** how high the little craft rides above the rail line, in pixels */
const altitude = (s: Shot, p: number) => {
  if (s.id === '6.4') return 9 * p; if (s.id === '7.2') return 9 + 34 * Math.sin(p * Math.PI); if (s.id === '8.3') return -9 * p;
  if (['6.7', 'T5-6'].includes(s.id) || s.ch < 6) return 0; if (s.id === 'T10-11') return -9 + 18 * p;
  return s.ch >= 9 ? -9 : 9;
};

let last = '', y = scrollY, active = -1;
const lab: InspectState = { tab: 'look', ...WHOLE, at: [...WHOLE.at], wave: 1, part: null, focus: 0 };
const hits = new Map<string, Path2D[]>();
const notes = $<HTMLElement>('.notes'), open = $<HTMLElement>('.open');

let noteKey = '';
function render() {
  // idle motion: the sea, engines and air keep moving while the visitor reads. Off with the Motion button.
  if (still.matches) live.t = 0; else if (!document.hidden) live.t += Math.min(0.1, gsap.ticker.deltaRatio() / 60);
  const beat = Math.floor(live.t * 30);
  const max = root.scrollHeight - vh, target = clamp(scrollY, 0, max), gap = target - y;
  y = still.matches || Math.abs(gap) > vh * 3 || Math.abs(gap) < 0.4 ? target : y + gap * (1 - Math.exp(-gsap.ticker.deltaRatio() * 0.2));
  const inLab = y >= labTop; let i = tops.findIndex((t, k) => y < t + heights[k]); if (i < 0) i = SHOTS.length - 1;
  const s = SHOTS[i], ly = Math.min(y - tops[i], heights[i]), m = move(s);
  const f = s.f ? Math.round(clamp(m ? ly / m : 1) * s.f) : 0, p = s.f ? f / s.f : 1;
  const cut = still.matches || i === 0 ? 1 : clamp(ly / (vh * 0.14)), mix = Math.round(cut * 20) / 20;
  const ended = y > labTop + labH - vh * 0.4;
  document.body.classList.toggle('ended', ended);
  const key = (inLab ? `lab${ended}${[lab.tab, lab.yaw, lab.tilt, lab.s, lab.focus, lab.wave, lab.part, ...lab.at].join()}` : `${s.id}|${f}|${mix}`) + (ended ? '' : `|${beat}`);
  if (key !== last || dirty) {
    last = key; dirty = false; const theme = ended ? 'light' : inLab ? 'dark' : themeOf(s, p); if (root.dataset.theme !== theme) root.dataset.theme = theme;
    if (inLab) { ctx.setTransform(fit.s, 0, 0, fit.s, fit.x, fit.y); ctx.globalAlpha = 1; ctx.save(); inspect(ctx, lab, hits); ctx.restore(); }
    else if (mix < 1) { draw(btx, i, p, f); draw(ctx, i - 1, 1, SHOTS[i - 1].f); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = mix; ctx.drawImage(buf, 0, 0); ctx.globalAlpha = 1; }
    else draw(ctx, i, p, f);
    const nk = inLab ? lab.tab : `${s.id}|${f}`; if (nk !== noteKey) { noteKey = nk; note(inLab ? null : s, f); }
  }
  // text: heading arrives as the shot starts, body once the picture settles
  says.forEach((el, k) => {
    if (k !== i || inLab) { if (el.style.opacity !== '0') { el.style.opacity = '0'; el.classList.remove('on'); } return; }
    const h = heights[k], leave = 1 - seg(ly, h - vh * 0.13, h - vh * 0.02), lead = k === 0 ? seg(ly, m * 0.62, m * 0.8) : seg(ly, vh * 0.05, vh * 0.16);
    const o = still.matches ? 1 : Math.min(lead, k === 0 && m === 0 ? seg(ly, vh * 0.1, vh * 0.2) : 1, leave); el.style.opacity = String(o || 0.001); el.classList.toggle('on', o > 0.4);
    const b = $<HTMLElement>('.body', el); if (b) b.style.opacity = String(still.matches ? 1 : seg(ly, m * 0.45, m * 0.68 + 1));
  });
  open.style.opacity = String(still.matches ? 1 : 1 - seg(y, vh * 0.12, vh * 0.5)); if (still.matches && i === 0) { open.style.opacity = y < vh * 0.3 ? '1' : '0'; says[0].style.opacity = y < vh * 0.3 ? '0' : '1'; }
  const labO = ended ? 0 : seg(y, labTop, labTop + vh * 0.1); labEl.style.opacity = String(labO); labEl.classList.toggle('on', labO > 0.3 && !ended);
  // rail
  const ch = inLab ? 11 : s.ch, a = SHOTS.findIndex((q) => q.ch === ch), z = SHOTS.findLastIndex((q) => q.ch === ch), end = ch === 11 ? labTop + labH : tops[z] + heights[z], cp = clamp((y - tops[a]) / (end - tops[a]));
  const w = rail.clientWidth - parseFloat(getComputedStyle(rail).paddingLeft) * 2, gw = phone ? 52 : 74;
  glyph.style.transform = `translate(${((ch - 1 + cp) / 11) * (w - gw)}px, ${-(inLab ? 9 : altitude(s, p))}px)`;
  if (ch !== active) { active = ch; links.forEach((l, k) => (k + 1 === ch ? l.setAttribute('aria-current', 'step') : l.removeAttribute('aria-current'))); pick.value = String(ch); nowText.textContent = ch > 11 ? 'After the story' : `Chapter ${ch} of 11`; }
}
function note(s: Shot | null, f: number) {
  if (!s) { notes.innerHTML = `<div class="who"><b>Inspect, ${lab.tab === 'look' ? 'live 3D' : 'Blender'}</b><span>${lab.tab === 'look' ? 'no frames' : '90 frames'}</span></div><dl><dt>Now</dt><dd>${lab.tab === 'look' ? 'Flat sketches at fixed angles stand in for live 3D, the only live 3D on the site.' : '90 frames: five wave heights, each an 18-frame loop.'}</dd></dl>`; return; }
  canvas.setAttribute('aria-label', `Placeholder sketch. ${s.moves}`);
  const n = s.by === 'photo' ? 'no render' : s.lp && f >= s.f ? `idle loop, ${s.lp} frames` : `frame ${f} of ${s.f}`;
  notes.innerHTML = `<div class="who"><b>${s.id} ${WHO[s.by]}${s.fb ? ' + Blender' : ''}</b><span>${n}</span></div><dl><dt>From</dt><dd>${s.from}</dd><dt>To</dt><dd>${s.to}</dd><dt>Moves</dt><dd>${s.moves}</dd></dl>`;
}

// ---- Inspect mode ---------------------------------------------------------------------
const labEl = document.createElement('div'); labEl.className = 'lab grab';
const press = (on: boolean) => `aria-pressed="${on}"`;
labEl.innerHTML = `<div class="grip" tabindex="0" role="group" aria-label="The KM. Drag it, or use the arrow keys, to turn it."></div><div class="panel"><h2>Now take it apart</h2><div class="tabs"><button type="button" data-tab="look" ${press(true)}>Explore the craft</button><button type="button" data-tab="wave" ${press(false)}>Raise the sea</button></div><div class="ctl"></div></div><div class="partlist" role="group" aria-label="Parts">${Object.entries(PARTS).map(([k, v]) => `<button type="button" data-part="${k}" ${press(false)}>${v.name}</button>`).join('')}</div>`;
$('#inspect').append(labEl);
const ctl = $<HTMLElement>('.ctl', labEl), turn = $<HTMLElement>('.grip', labEl);
const WAVES = [[1.2, 'Wikipedia'], [1.5, 'Mustard, “supposedly”'], [3.5, 'Old Machine Press']] as const;
function panel() {
  labEl.classList.toggle('grab', lab.tab === 'look'); labEl.classList.toggle('waves', lab.tab === 'wave');
  if (lab.tab === 'look') ctl.innerHTML = '<div class="info" aria-live="polite"></div>';
  else ctl.innerHTML = `<p class="state" aria-live="polite"></p><label><span id="wh"></span><input type="range" id="wav" min="0" max="4" step="0.05" value="${lab.wave}" aria-label="Wave height in metres"></label><div class="limits">${WAVES.map(([h, w], i) => `<button type="button" data-m="${h}" style="left:${(h / 4) * 100}%" class="l${i}"><b>${h} m</b><span>${w}</span></button>`).join('')}</div><p class="small">Marks show the highest waves each source says the KM could handle. Waves, craft and the person on the hull share one scale. The loss of lift shows the idea and is not a calculation.</p>`;
  info(); sea();
}
const info = () => {
  const e = $<HTMLElement>('.info', ctl);
  if (e) e.innerHTML = lab.part ? `<strong>${PARTS[lab.part].name}</strong><p>${PARTS[lab.part].t}</p><button type="button" class="back" data-back>Whole craft</button>` : `<p>Drag the craft to turn it${phone ? '' : ', up or down to change height'}. Pick a part to fly to it.</p>`;
  labEl.querySelectorAll<HTMLElement>('[data-part]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.part === lab.part)));
};
function sea() {
  const h = lab.wave, e = $<HTMLElement>('.state', ctl); if (!e) return; $('#wh', ctl).textContent = `Waves ${h.toFixed(1)} m high`;
  const over = WAVES.filter(([m]) => h > m).length, t = [h < 0.4 ? 'Nearly flat. The cushion is whole and the craft rides level.' : 'Below every published limit. Air starts to leak out through the troughs.', 'Past the lowest published limit. The cushion comes and goes with each wave.', 'Past two of the three limits. Lift arrives in lurches and spray reaches the engines.', 'Past every published limit. Crests hit the hull and the cushion is mostly gone.'][over];
  if (e.textContent !== t) e.textContent = t; ctl.querySelectorAll<HTMLElement>('[data-m]').forEach((b) => b.classList.toggle('past', h > Number(b.dataset.m)));
}
/** fly the camera: to a part, or back out to the whole craft */
function fly(to: View, focus: number, secs = 1.25) {
  const d = still.matches ? 0 : secs, yaw = lab.yaw + ((((to.yaw - lab.yaw) % 360) + 540) % 360) - 180;
  gsap.to(lab, { yaw, tilt: to.tilt, s: to.s, focus, duration: d, ease: 'power3.inOut', overwrite: true }); gsap.to(lab.at, { 0: to.at[0], 1: to.at[1], 2: to.at[2], duration: d, ease: 'power3.inOut', overwrite: true });
}
const whole = () => { lab.part = null; info(); fly({ ...WHOLE, yaw: lab.yaw, tilt: Math.min(lab.tilt, 1) }, 0, 0.9); };
const choose = (p: Part) => { if (!PARTS[p]) return; if (lab.part === p) return whole(); lab.part = p; info(); fly(CLOSE[p], 1); };
labEl.addEventListener('click', (e) => {
  const b = (e.target as HTMLElement).closest<HTMLElement>('button'); if (!b) return;
  if (b.dataset.tab) { lab.tab = b.dataset.tab as InspectState['tab']; labEl.querySelectorAll('[data-tab]').forEach((t) => t.setAttribute('aria-pressed', String(t === b))); if (lab.part) whole(); panel(); }
  if ('back' in b.dataset) { whole(); turn.focus({ preventScroll: true }); }
  if (b.dataset.part) choose(b.dataset.part as Part);
  if (b.dataset.m) { const o = { h: lab.wave }; gsap.to(o, { h: Number(b.dataset.m), duration: still.matches ? 0 : 0.9, ease: 'power2.inOut', onUpdate: () => { lab.wave = o.h; $<HTMLInputElement>('#wav', ctl).value = String(o.h); sea(); } }); }
});
ctl.addEventListener('input', (e) => { const t = e.target as HTMLInputElement; if (t.id === 'wav') { lab.wave = Number(t.value); sea(); } });
let drag: { x: number; y: number; yaw: number; tilt: number; moved: boolean; v: number; px: number } | null = null;
turn.addEventListener('pointerdown', (e) => { if (lab.tab !== 'look') return; gsap.killTweensOf(lab, 'yaw'); drag = { x: e.clientX, y: e.clientY, yaw: lab.yaw, tilt: lab.tilt, moved: false, v: 0, px: e.clientX }; turn.setPointerCapture(e.pointerId); });
turn.addEventListener('pointermove', (e) => {
  if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (!drag.moved && Math.hypot(dx, dy) < 6) return;
  if (!drag.moved) { drag.moved = true; if (lab.part) { whole(); gsap.killTweensOf(lab); lab.focus = 0; lab.s = WHOLE.s; } }
  drag.v = drag.v * 0.6 + (e.clientX - drag.px) * 0.4; drag.px = e.clientX; lab.yaw = drag.yaw - dx * (phone ? 0.6 : 0.36); if (e.pointerType !== 'touch') lab.tilt = clamp((drag.tilt + dy / 150) / 2) * 2;
});
const release = (e: PointerEvent) => {
  if (drag && drag.moved && !still.matches) gsap.to(lab, { yaw: lab.yaw - drag.v * 5, duration: 1.1, ease: 'power3.out' });
  if (drag && !drag.moved && e.type === 'pointerup') { const d = Math.min(devicePixelRatio, phone ? 1.5 : 1.25), px = e.clientX * d, py = e.clientY * d; ctx.setTransform(1, 0, 0, 1, 0, 0); let hit: Part | null = null; const inv = new DOMMatrix([fit.s, 0, 0, fit.s, fit.x, fit.y]).inverse().transformPoint(new DOMPoint(px, py)); for (const [k, l] of hits) for (const q of l) if (ctx.isPointInPath(q, inv.x, inv.y)) hit = k as Part; if (hit) choose(hit); }
  drag = null;
};
turn.addEventListener('pointerup', release); turn.addEventListener('pointercancel', release);
turn.addEventListener('keydown', (e) => {
  const k = e.key; if (k === 'Escape' && lab.part) whole(); if (lab.tab !== 'look' || !k.startsWith('Arrow')) return; e.preventDefault(); e.stopPropagation();
  if (k === 'ArrowLeft') lab.yaw += 22.5; if (k === 'ArrowRight') lab.yaw -= 22.5; if (k === 'ArrowUp') lab.tilt = Math.min(2, lab.tilt + 1); if (k === 'ArrowDown') lab.tilt = Math.max(0, lab.tilt - 1);
});
panel();

// ---- bars -----------------------------------------------------------------------------
$('#notes').addEventListener('click', (e) => { const off = document.body.classList.toggle('no-notes'), b = e.currentTarget as HTMLElement; b.textContent = off ? 'Show camera notes' : 'Hide camera notes'; b.setAttribute('aria-pressed', String(!off)); });
$('#sound').addEventListener('click', (e) => { const b = e.currentTarget as HTMLElement, on = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', String(on)); b.textContent = on ? 'Sound comes in phase 5' : 'Sound is off'; });
const go = (ch: number) => scrollTo({ top: ch === 11 ? labTop + vh * 0.2 : tops[SHOTS.findIndex((s) => s.ch === ch)] + (ch === 1 ? 0 : vh * 0.18), behavior: 'instant' });
rail.addEventListener('click', (e) => { const k = links.indexOf((e.target as HTMLElement).closest('a')!); if (k >= 0) { e.preventDefault(); go(k + 1); } });
pick.addEventListener('change', () => go(Number(pick.value)));
story.addEventListener('focusin', (e) => { const k = says.findIndex((s) => s.contains(e.target as Node)); if (k >= 0 && !says[k].classList.contains('on')) scrollTo({ top: tops[k] + move(SHOTS[k]) + vh * 0.3, behavior: 'instant' }); });
addEventListener('keydown', (e) => { // arrow keys step from stop to stop
  if ((e.target as HTMLElement).matches('input,select') || !['ArrowRight', 'ArrowLeft'].includes(e.key)) return;
  const rest = SHOTS.map((s, k) => tops[k] + move(s) + vh * 0.3).concat(labTop + vh * 0.2), n = e.key === 'ArrowRight' ? rest.find((r) => r > scrollY + 8) : rest.findLast((r) => r < scrollY - 8);
  if (n !== undefined) scrollTo({ top: n, behavior: still.matches ? 'instant' : 'smooth' });
});

// ---- start ----------------------------------------------------------------------------
initTiles(); layout();
const im = new Image(); im.onload = () => { setPhoto(im); dirty = true; }; im.src = '/ref/kh8-kaspiysk-1968.jpg';
document.fonts.ready.then(() => { dirty = true; });
ScrollTrigger.addEventListener('refreshInit', layout); ScrollTrigger.create({ trigger: story, start: 'top top', end: 'bottom bottom' });
addEventListener('resize', layout);
const motion = $<HTMLButtonElement>('#motion');
const setMotion = (off: boolean) => { const k = Math.max(0, tops.findLastIndex((t) => t <= scrollY + 2)), into = scrollY >= labTop; still.matches = off; motion.textContent = off ? 'Motion is off' : 'Motion is on'; motion.setAttribute('aria-pressed', String(!off)); root.classList.toggle('still', off); layout(); scrollTo({ top: into ? labTop + vh * 0.2 : k ? tops[k] + vh * 0.18 : 0, behavior: 'instant' }); };
motion.addEventListener('click', () => setMotion(!still.matches)); sys.addEventListener('change', () => setMotion(sys.matches)); setMotion(still.matches);
gsap.ticker.lagSmoothing(0); gsap.ticker.add(render);
Object.assign(window, { __mock: { at: (id: string, p = 1) => { const k = SHOTS.findIndex((s) => s.id === id); const s = SHOTS[k]; scrollTo(0, tops[k] + (p < 1 ? Math.max(vh * 0.16, move(s) * p) : move(s) + vh * (s.kind ? 0.16 : 0.4))); y = scrollY; }, ids: SHOTS.map((s) => s.id), draw: (id: string, p: number) => { const k = SHOTS.findIndex((s) => s.id === id); const t = live.t; live.t = 0; draw(ctx, k, p, Math.round(p * SHOTS[k].f)); live.t = t; }, lab, choose, whole, live, render, rest: (id: string, t: number) => { const k = SHOTS.findIndex((s) => s.id === id), o = live.t; live.t = t; draw(ctx, k, 1, SHOTS[k].f); live.t = o; }, look: (o: Partial<InspectState>) => { ctx.setTransform(fit.s, 0, 0, fit.s, fit.x, fit.y); ctx.globalAlpha = 1; ctx.save(); inspect(ctx, { ...lab, ...o }, new Map()); ctx.restore(); }, CLOSE, info: () => ({ total: root.scrollHeight, screens: root.scrollHeight / vh, labTop }) } });
