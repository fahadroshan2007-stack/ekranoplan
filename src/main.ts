import './style.css';
import { CHAPTERS, FILM, SHOTS, SOURCES, type Shot } from './shots.ts';
import { END, Film, LEN, PX, RESTS, START, clamp, seg, shotAt } from './player.ts';
import { setTextScale } from './overlay.ts';
import { Lab } from './inspect.ts';
import { Apart } from './apart.ts';
import { hear, toggleSound } from './sound.ts';

const $ = <T extends Element>(s: string, r: ParentNode = document) => r.querySelector(s) as T;
const root = document.documentElement, sys = matchMedia('(prefers-reduced-motion: reduce)'), asked = new URLSearchParams(location.search).get('motion');

// ---- text ------------------------------------------------------------------------
const story = $<HTMLElement>('#story'), first = new Set<number>();
story.innerHTML = SHOTS.map((s) => {
  const opens = !s.kind && !first.has(s.ch) && !SHOTS.some((o) => o.kind && o.h && o.ch === s.ch); if (!s.kind) first.add(s.ch);
  const claims = (s.disputes ?? []).map((d) => `<div class="claims"><h3>${d.q}</h3><ul>${d.a.map(([v, w]) => `<li><strong>${v}</strong><span>${w}</span></li>`).join('')}</ul></div>`).join('');
  return `<section id="s${s.id.replace('.', '-')}" class="say${s.kind ? ' turn' : ''}"><h2>${opens ? `<span class="chap">${CHAPTERS[s.ch]}</span>` : ''}${s.h}</h2>${s.t ? `<div class="body"><p>${s.t}</p>${claims}${s.deep ? `<details><summary>Go deeper</summary><p>${s.deep}</p></details>` : ''}${s.note ? `<p class="small">${s.note}</p>` : ''}${s.exaggerated ? '<p class="small">Picture exaggerated for clarity.</p>' : ''}</div>` : ''}</section>`;
}).join('');
const says = [...story.querySelectorAll<HTMLElement>('.say')], bodies = says.map((s) => s.querySelector<HTMLElement>('.body')), seen = says.map(() => 0);

$('#sources').innerHTML = `<div><h2>Sources and arguments</h2><p>Every number on this site has a source. Where sources disagree we show both, name both, and leave the choice to you.</p></div>
<div><h3>Where the sources disagree</h3><ul>${SHOTS.flatMap((s) => s.disputes ?? []).map((d) => `<li><strong>${d.q}</strong><p>${d.a.map(([v, w]) => `${v} (${w})`).join('. ')}.</p></li>`).join('')}</ul>
<h3>Sources</h3><ul>${SOURCES.map(([n, u]) => `<li><a href="${u}">${n}</a></li>`).join('')}</ul>
<h3>Picture and sound credits</h3><p>Satellite photograph of Kaspiysk, 19 March 1968: National Reconnaissance Office, public domain. Rotated and cropped. All other pictures were drawn or rendered for this site, the 3D skies using the photographs below. The sound is made in your browser from filtered noise. No recordings are used.</p><p>Sky photographs from Poly Haven (CC0): Greg Zaal and Sergej Majboroda, with sky edits by Jarod Guest.</p><p>Boeing 707 model: copyright 2013 M. Kraus, Lake of Constance Hangar. GNU General Public License version 3 or later, with no warranty. We changed it on 29 December 2026, and our pictures of it are shared under the same licence. <a href="${import.meta.env.BASE_URL}licences/gpl-3.0.txt">Licence text</a>. <a href="https://github.com/fahadroshan2007-stack/ekranoplan/tree/main/render/models/b707">Model source and our changes</a>.</p><p>Dimensions checked against a three-view drawing by Kilyann Le Hen, CC BY 4.0. Typeface: Archivo, <a href="${import.meta.env.BASE_URL}licences/archivo.txt">SIL Open Font License</a>.</p></div>
<div class="film"><h3>${FILM.h}</h3><p class="name"><a href="${FILM.url}">${FILM.name}</a></p><p>${FILM.by}. ${FILM.t}</p></div>`;

// ---- chapter rail ------------------------------------------------------------------
const rail = $<HTMLElement>('.rail'), opening = CHAPTERS.map((_, ch) => SHOTS.findIndex((s) => s.ch === ch));
rail.innerHTML = `<svg viewBox="0 -2 92 25" aria-hidden="true"><g transform="matrix(-1 0 0 -1 92 22)"><path fill="currentColor" d="M0 4.2C1.5 6 4 7 8.5 7.4L10.6 9L13 9.2L15 12L11 13L12.6 14.4H19.4L21.6 13L18.6 12V8.9L67 8.4L79 15.6L85 22H90V15.4L91.6 .8H88.6L87.4 6L58 2V.9C40 0 8 .8 0 4.2Z"/><path fill="var(--air)" d="M37 .4H55V-1.6H37Z"/></g></svg>
<ol>${CHAPTERS.slice(1).map((c) => `<li><a href="#top">${c}</a></li>`).join('')}</ol>
<div class="now"><span></span><select aria-label="Go to chapter">${CHAPTERS.slice(1).map((c, i) => `<option value="${i + 1}">${c}</option>`).join('')}</select></div>`;
const glyph = $<SVGElement>('svg', rail), links = [...rail.querySelectorAll('a')], pick = $<HTMLSelectElement>('select', rail), nowText = $<HTMLElement>('.now span', rail);

// ---- picture -------------------------------------------------------------------------
const view = $<HTMLElement>('#view'), stage = $<HTMLElement>('#stage'), open = $<HTMLElement>('.open'), scrim = $<HTMLElement>('.scrim'), paper = $<HTMLElement>('.paper');
const wait = document.createElement('p'); wait.className = 'wait'; wait.textContent = 'Loading the next shot'; rail.append(wait);      // only seen on a slow connection
const film = new Film(stage, $('#pic'), $('#lay'), $('#under'), $('#under canvas'), $('#under div'));
const lab = new Lab($('#labpic'), $('#top')), labRest = RESTS.length - 1;
const apart = new Apart($('#apart'));
const TOTAL = END.at(-1)! * PX;
let vh = 1, phone = false, lastY = 0, set = -1, moved = 0, railW = 1, then = 0;
function layout() {
  vh = innerHeight; phone = innerWidth <= 800; const r = view.getBoundingClientRect(), k = Math.max(r.width / 1600, r.height / 900), w = 1600 * k, h = 900 * k, fx = phone ? 1000 : 800;
  Object.assign(stage.style, { width: `${w}px`, height: `${h}px`, left: `${Math.min(0, Math.max(r.width - w, r.width / 2 - fx * k))}px`, top: `${(r.height - h) / 2}px` });
  story.style.height = `${TOTAL + vh + 60}px`; const wide = phone ? 960 : 1600; film.size(phone ? 960 : +(import.meta.env.VITE_WIDE ?? 960)); lab.size(wide); lab.phone = phone; setTextScale(phone ? 1.7 : 1);
  railW = rail.clientWidth - parseFloat(getComputedStyle(rail).paddingLeft) * 2 - (phone ? 52 : 74); put(RESTS[film.goal].pos * PX);
}
/** move the page without counting it as the visitor's scroll */
function put(y: number) { if (scrollY > TOTAL + 2 && film.goal === labRest) return; set = y; scrollTo({ top: y, behavior: 'instant' }); }
function onScroll() {
  const y = scrollY; if (Math.abs(y - set) < 2) { lastY = y; set = -1; return; } set = -1; const d = y - lastY; lastY = y; if (!d) return; moved = performance.now(); const p = y / PX;
  if (y > TOTAL) { film.to(labRest); return; }
  const g = d > 0 ? RESTS.findIndex((r) => r.pos >= p - 0.01) : RESTS.findLastIndex((r) => r.pos <= p + 0.01);
  film.to(g < 0 ? (d > 0 ? labRest : 0) : g);
}
/** jump to a chapter and play it from its first picture */
function go(ch: number) {
  const i = opening[ch], lone = ch === 11, goal = lone ? labRest : ch === 1 ? 0 : RESTS.findIndex((r) => !r.open && !r.lab && r.i >= i); film.cut(Math.max(0, i), goal);
  set = RESTS[goal].pos * PX; scrollTo({ top: set, behavior: 'instant' }); lastY = set; moved = performance.now();
}
function step(by: number) { const g = clamp(film.goal + by, 0, labRest); if (g === film.goal) return; film.to(g); lastY = set = RESTS[g].pos * PX; scrollTo({ top: set, behavior: 'instant' }); }

const themeOf = (s: Shot, p: number) => {
  if (s.look === 'recon' || (s.id === 'T2-3' && p < 0.62)) return 'grey';
  if (s.look === 'sea' || (s.id === '5.3' && p > 0.16) || (s.id === 'T5-6' && (p < 0.12 || p > 0.7)) || (s.id === 'T7-8' && p < 0.36) || (s.id === 'T10-11' && p > 0.58)) return 'dark';
  return 'light';
};
/** how high the little craft rides above the rail line, in pixels */
const altitude = (s: Shot, p: number) => {
  if (s.id === '6.4') return 9 * p; if (s.id === '7.2') return 9 + 34 * Math.sin(p * Math.PI); if (s.id === '8.3') return -9 * p;
  if (['6.7', 'T5-6'].includes(s.id) || s.ch < 6) return 0; if (s.id === 'T10-11') return -9 + 18 * p; return s.ch >= 9 ? -9 : 9;
};

let active = -1, told = '', labO = 0; const backed = { o: -1, at: '', tall: '' };
function tick(now: number, run = true) {
  const dt = Math.min(100, now - then); then = now; const rest = film.rest, dir = Math.sign(rest.pos - film.head);
  film.tick(dt, Math.max(0, (Math.min(scrollY, TOTAL) / PX - film.head) * dir), now);
  if (film.stop === film.goal && now - moved > 220 && scrollY <= TOTAL + 1 && Math.abs(scrollY - rest.pos * PX) > 2) put(rest.pos * PX);
  const h = film.head, i = shotAt(h), s = SHOTS[i], p = clamp((h - START[i]) / LEN[i]), ended = scrollY > TOTAL + vh * 0.55, inLab = !!rest.lab && h > rest.pos - 6;
  document.body.classList.toggle('ended', ended); const below = ended && apart.el.getBoundingClientRect().bottom > 40, theme = ended ? (below ? 'dark' : 'light') : inLab ? 'dark' : themeOf(s, rest.open ? 0 : p); if (root.dataset.theme !== theme) root.dataset.theme = theme;
  // words: a shot's heading arrives as it starts, the rest once the picture has nearly settled
  says.forEach((el, j) => {
    let o = 0; const q = (h - START[j]) / LEN[j];
    if (SHOTS[j].kind) o = !film.still && dir > 0 && j === i && h < END[j] ? Math.min(seg(q, 0.04, 0.2), 1 - seg(q, 0.86, 1)) : 0;
    else if (j === rest.i && !rest.open && !rest.lab) o = film.still || film.resting ? 1 : dir > 0 ? seg(q, 0.12, 0.3) : 1 - seg(h - rest.pos, 8, 26);
    const v = seen[j], n = film.still ? o : Math.abs(o - v) < 0.004 ? o : v + (o - v) * (1 - Math.exp(-dt / 110)); if (n === v && n === 0) return; seen[j] = n; el.style.opacity = String(n || 0); el.classList.toggle('on', n > 0.4);
    const b = bodies[j]; if (b) b.style.opacity = String(j === rest.i && dir > 0 && !film.still ? seg(q, 0.4, 0.65) : 1);
  });
  // on the light pages the drawing is softened behind the words
  const k = seen.reduce((a, v, j) => (v > seen[a] ? j : a), 0), po = theme === 'light' && !ended ? seen[k] * 0.92 : 0; if (po !== backed.o) paper.style.opacity = String((backed.o = po)); if (po) { const r = says[k], at = `${r.offsetTop - 30}px`, tall = `${r.offsetHeight + 60}px`; if (at !== backed.at || tall !== backed.tall) Object.assign(paper.style, { top: (backed.at = at), height: (backed.tall = tall) }); }
  open.style.opacity = String(film.still ? (rest.open ? 1 : 0) : 1 - seg(h, 1, 12)); scrim.style.opacity = rest.open && h < 1 ? '0' : '';
  // Inspect
  const near = film.goal >= labRest - 2, want = inLab && !ended ? 1 : 0; lab.still = film.still; lab.pics.hush = !film.resting || film.held > 0; lab.tick(dt, near, inLab); labO = film.still ? want : clamp(labO + Math.sign(want - labO) * Math.min(Math.abs(want - labO), dt / 450));
  lab.el.style.opacity = String(labO); lab.el.classList.toggle('on', labO > 0.3); lab.canvas.style.opacity = lab.canvas.dataset.ready ? String(ended ? 1 : labO) : '0';
  wait.classList.toggle('on', film.held > 1200);
  // rail
  const ch = inLab ? 11 : s.ch === 11 ? 10 : s.ch, a = opening[ch], z = SHOTS.findLastIndex((q) => q.ch === ch), cp = inLab ? 0.5 : clamp((h - START[a]) / (END[z] - START[a]));
  glyph.style.transform = `translate(${((ch - 1 + cp) / 11) * railW}px, ${-(inLab ? 9 : altitude(s, p))}px)`;
  if (ch !== active) { active = ch; links.forEach((l, k) => (k + 1 === ch ? l.setAttribute('aria-current', 'step') : l.removeAttribute('aria-current'))); pick.value = String(ch); nowText.textContent = `Chapter ${ch} of 11`; }
  if (s.id !== told) { told = s.id; $('#pic').setAttribute('aria-label', `${s.to}. ${s.moves}`); }
  hear(s, p, inLab, ended); if (run) requestAnimationFrame(tick);
}

// ---- controls ---------------------------------------------------------------------------
const soundB = $<HTMLButtonElement>('#sound'), motion = $<HTMLButtonElement>('#motion');
soundB.addEventListener('click', () => { const on = toggleSound(); soundB.setAttribute('aria-pressed', String(on)); soundB.textContent = on ? 'Sound is on' : 'Sound is off'; });
const setMotion = (off: boolean) => { film.still = apart.still = off; motion.textContent = off ? 'Motion is off' : 'Motion is on'; motion.setAttribute('aria-pressed', String(!off)); root.classList.toggle('still', off); };
motion.addEventListener('click', () => setMotion(!film.still)); sys.addEventListener('change', () => setMotion(sys.matches)); setMotion(asked ? asked === 'off' : sys.matches);
rail.addEventListener('click', (e) => { const k = links.indexOf((e.target as HTMLElement).closest('a')!); if (k >= 0) { e.preventDefault(); go(k + 1); } });
$('.mark').addEventListener('click', (e) => { e.preventDefault(); go(1); }); pick.addEventListener('change', () => go(Number(pick.value)));
story.addEventListener('focusin', (e) => { const k = says.findIndex((s) => s.contains(e.target as Node)), g = RESTS.findIndex((r) => r.i === k && !r.open && !r.lab); if (g >= 0 && g !== film.goal) step(g - film.goal); });
addEventListener('keydown', (e) => {                                   // the keys that would scroll the page step from stop to stop
  const t = e.target as HTMLElement; if (e.ctrlKey || e.metaKey || e.altKey || t.matches('input,select,textarea') || scrollY > TOTAL + 2) return;
  const on = ['ArrowRight', 'ArrowDown', 'PageDown'].includes(e.key) || (e.key === ' ' && !e.shiftKey), back = ['ArrowLeft', 'ArrowUp', 'PageUp'].includes(e.key) || (e.key === ' ' && e.shiftKey);
  if (e.key === ' ' && t.closest('button,summary,a')) return; if (!on && !back) return;
  if (on && film.goal === labRest) { if (scrollY <= TOTAL + 2) { e.preventDefault(); apart.el.scrollIntoView({ behavior: film.still ? 'instant' : 'smooth' }); } return; }      // past the last stop comes the model
  e.preventDefault(); step(on ? 1 : -1);
});
history.scrollRestoration = 'manual'; addEventListener('scroll', onScroll, { passive: true }); addEventListener('resize', layout);
layout(); if (location.hash === '#apart') apart.el.scrollIntoView({ behavior: 'instant' }); requestAnimationFrame((n) => { then = n; tick(n); });
// the small chapter stills are fetched once the page has settled, so a jump has something to show straight away
addEventListener('load', () => setTimeout(() => opening.slice(2, 11).forEach((i) => { new Image().src = `${import.meta.env.BASE_URL}f/still/${SHOTS[i].id}-a.avif`; }), 1500));
Object.assign(window, { __site: { film, lab, apart, RESTS, SHOTS, START, END, TOTAL, PX, go, step, tick } });
