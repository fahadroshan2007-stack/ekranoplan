import marksFile from './marks.json';
import packsFile from './packs.json';
import { overlay, type Marks } from './overlay.ts';
import { SHOTS, type Shot } from './shots.ts';

// Plays finished pictures. A scroll picks the next resting point, the shot runs there at film speed,
// and at rest the sea, the engines and the film grain keep moving. Scrolling up runs the same pictures backward.
export const PX = 8;                                                   // scroll pixels per frame
const FPS = 24, SLOW = 14, RAW = 5, GRAIN = 6, SHORT = 14;             // look changes run slower, so their titles can be read
const FILM = ['1.1', '1.2', '1.3', '2.2', '8.1', '8.2'];
export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const seg = (v: number, a: number, b: number) => clamp((v - a) / (b - a));

export const LEN = SHOTS.map((s) => Math.max(s.f, SHORT)), START = LEN.map((_, i) => LEN.slice(0, i).reduce((a, b) => a + b, 0)), END = START.map((s, i) => s + LEN[i]);
export interface Rest { pos: number; i: number; open?: boolean; lab?: boolean }
export const RESTS: Rest[] = [{ pos: 0, i: 0, open: true }, ...SHOTS.flatMap((s, i) => (s.kind ? [] : [{ pos: END[i], i }])), { pos: END.at(-1)!, i: SHOTS.length - 1, lab: true }];
export const shotAt = (h: number) => Math.max(0, END.findIndex((e) => h <= e));

const all = marksFile as unknown as Record<string, (Marks | 0)[]>;
const marksOf = (id: string, f: number): Marks => { const l = all[id]; if (!l) return {}; let k = Math.min(f, l.length - 1); while (k > 0 && l[k] === 0) k--; return (l[k] || {}) as Marks; };

/** which picture a shot shows after resting for t seconds */
function idle(s: Shot, t: number) {
  if (s.lp && s.by === 'three') return s.f + 1 + (Math.floor(t * FPS) % s.lp);
  if (s.lp) { const n = Math.floor(t * (s.lp === 60 ? 12 : FPS)); return n <= RAW ? s.f + n : s.f + 1 + RAW + (n % s.lp); }      // the first few carry straight on from the shot, then the endless loop takes over
  return FILM.includes(s.id) ? s.f + 1 + (Math.floor(t * 10) % GRAIN) : s.f;
}
const source = (s: Shot, k: number) => (k <= s.f ? k : s.by === 'three' ? k - 1 : s.lp ? (k <= s.f + RAW ? k : k - 1 - RAW) : s.f);      // the rendered frame behind a picture, for its labels

// ---- pictures: each shot comes as one file, is read while it downloads, and is let go behind --------------------------
const LIST = packsFile as unknown as Record<string, Record<string, [string, number[]]>>;
/** One file with all pictures of a shot, one after another. Each can be opened as soon as its last byte is here. */
class Pack {
  at: number[] = [0]; buf: Uint8Array<ArrayBuffer>; got = 0; done = false; lost = false; again = 0; tries = 0; run: AbortController | null = null; begun = false;
  constructor(public name: string, public url: string, sizes: number[]) { for (const n of sizes) this.at.push(this.at.at(-1)! + n); this.buf = new Uint8Array(this.at.at(-1)!); }
  has(k: number) { return this.at[k + 1] <= this.got; }
  /** bytes still to come up to and including picture k, or all of them */
  left(k = this.at.length - 2) { return this.lost ? 0 : Math.max(0, this.at[Math.min(k + 1, this.at.length - 1)] - this.got); }
}
const ROOM = 44e6;                                                       // bytes of packs kept, so going back does not download again
export class Pictures {
  size = 960; open = new Map<string, ImageBitmap>(); failed = 0; faults: string[] = []; hush = false; private packs = new Map<string, Pack>(); private wanted: string[] = []; private opening = new Set<string>(); private bad = new Set<string>(); private keep = new Set<string>(); private made = 0;
  // how fast bytes arrive (bytes a millisecond) and how long an answer takes, both measured as the site loads
  speed = 0; reply = 400; private bytes = 0; private spent = 0; private last = 0;
  constructor(private room = 64) { addEventListener('online', () => { for (const p of this.packs.values()) { p.again = p.tries = 0; p.lost = false; } }); }
  pack(name: string) {
    let p = this.packs.get(name); if (p) return p; const e = LIST[this.size]?.[name]; if (!e) return null;
    this.packs.set(name, (p = new Pack(name, `${import.meta.env.BASE_URL}p/${this.size}/${name}-${e[0]}.bin`, e[1]))); return p;
  }
  private find(id: string): [Pack | null, number] { const [a, b] = id.split('/'), [q, j] = b.split('-'); return a === 'wave' ? [this.pack(`wave-${q}`), +j] : [this.pack(a), +b]; }
  private gone(id: string) { if (this.bad.has(id)) return true; const [p, k] = this.find(id); return !p || (p.lost && !p.has(k)); }
  /** there, or never coming: either way nothing should wait for it */
  ready(id: string) { return this.open.has(id) || this.gone(id); }
  lost(id: string) { return !this.open.has(id) && this.gone(id); }
  /** time in ms until these bytes are here, judged with room to spare */
  eta(bytes: number, asks: number) { return !bytes ? 0 : !this.speed ? Infinity : (bytes / (this.speed * 0.7)) * Math.max(1, this.running) + asks * this.reply * 1.5; }
  private get running() { let n = 0; for (const p of this.packs.values()) if (p.run) n++; return n; }
  /** soon: pictures that must be ready to draw, in order. names: packs to download, most needed first. now: how many of those are needed at once. */
  want(soon: string[], names: string[], now = 1) {
    const t = performance.now(); let busy = false; for (const p of this.packs.values()) if (p.run && p.begun) busy = true;
    if (busy) this.spent += Math.min(100, t - this.last); this.last = t;
    if (this.spent > 250) { const v = this.bytes / this.spent; this.speed = this.speed ? this.speed * 0.6 + v * 0.4 : v; this.bytes = this.spent = 0; }
    this.keep = new Set(soon);
    // opened pictures stay until room runs out, so a loop is opened once and not again every time round
    for (const k of soon) { const b = this.open.get(k); if (b) { this.open.delete(k); this.open.set(k, b); } }
    for (const [k, b] of this.open) { if (this.open.size <= this.room) break; if (!this.keep.has(k)) { b.close(); this.open.delete(k); } }
    for (const k of soon) { if (this.opening.size >= 6) break; if (this.open.has(k) || this.opening.has(k) || this.bad.has(k)) continue; const [p, n] = this.find(k); if (p?.has(n)) this.decode(k, p, n); }
    this.wanted = [...new Set(names)]; this.urgent = now; this.more(t);
  }
  private urgent = 1;
  private decode(k: string, p: Pack, n: number) {
    const made = this.made; this.opening.add(k);
    createImageBitmap(new Blob([p.buf.subarray(p.at[n], p.at[n + 1])], { type: 'image/avif' })).then((b) => { if (made !== this.made) return b.close(); this.open.set(k, b); }, () => { this.failed++; this.bad.add(k); }).finally(() => this.opening.delete(k));
  }
  private more(t: number) {
    for (const p of this.packs.values()) if (p.run && !this.wanted.includes(p.name)) { p.run.abort(); p.run = null; }      // after a jump the old place stops downloading
    let size = 0; for (const p of this.packs.values()) size += p.buf.length;
    for (const [k, p] of this.packs) { if (size <= ROOM) break; if (!this.wanted.includes(k)) { size -= p.buf.length; this.packs.delete(k); } }
    let run = this.running, first = false;      // while something needed now is on its way, nothing else may start and slow it down
    this.wanted.forEach((name, i) => {
      const p = this.pack(name); if (!p || p.done) return; const need = i < this.urgent; if (p.run) { first ||= need; return; }
      if (p.lost && t > p.again) { p.lost = false; p.tries = 0; } if (t < p.again || p.lost || this.hush) return;
      if (need ? run < 4 : !first && run < 2) { run++; first ||= need; void this.load(p, need); }
    });
  }
  /** The first visitor in a region can wait many seconds for the host to find a file. So a slow request is asked again, up to twice, and the first answer wins. */
  private ask(url: string, stop: AbortSignal, need: boolean) {
    return new Promise<ReadableStream<Uint8Array>>((ok, no) => {
      const all: AbortController[] = []; let out = 0, over = false, timer = 0; const end = (but?: AbortController) => { over = true; clearInterval(timer); for (const a of all) if (a !== but) a.abort(); };
      const go = () => {
        if (all.length >= 3) return; const a = new AbortController(), n = all.push(a) - 1; out++;
        fetch(n ? `${url}?${n}` : url, { signal: a.signal, priority: need ? 'high' : 'low' }).then((r) => { if (over) return; if (!r.ok || !r.body) throw new Error(String(r.status)); end(a); ok(r.body); })      // another address, or the browser would queue it behind the first
          .catch((e) => { if (!over && !--out) { end(); no(e); } });
      };
      stop.addEventListener('abort', () => { end(); no(stop.reason); }); go(); timer = window.setInterval(go, need ? 800 : 1500);
    });
  }
  private async load(p: Pack, need: boolean) {
    const c = (p.run = new AbortController()), t = performance.now(); p.begun = false; let n = 0, dog = 0, first = 0;
    const watch = () => { clearTimeout(dog); dog = window.setTimeout(() => c.abort('slow'), 5000 + 4000 * p.tries); };      // a connection that has gone quiet is dropped and tried again
    try {
      watch(); const r = await this.ask(p.url, c.signal, need);
      this.reply = this.reply * 0.7 + Math.min(3000, performance.now() - t) * 0.3; const from = r.getReader();
      for (;;) { const { done, value } = await from.read(); if (done) break; watch(); first ||= performance.now(); p.begun = true; if (n + value.length > p.buf.length) throw new Error('size'); p.buf.set(value, n); n += value.length; this.bytes += value.length; p.got = Math.max(p.got, n); }
      if (n !== p.buf.length) throw new Error('size'); p.done = true; if (performance.now() - first < 60) this.bytes = Math.max(0, this.bytes - n);      // from the browser's own store, which says nothing about the connection
    } catch (e) { if (p.run === c) { this.faults.push(`${p.name} ${String(e)} at ${n} of ${p.buf.length} after ${Math.round(performance.now() - t)} ms`); this.failed++; p.tries++; p.lost = p.tries >= 5; p.again = performance.now() + (p.lost ? 15000 : 100 * 3 ** p.tries); } }
    clearTimeout(dog); if (p.run === c) p.run = null;
  }
  clear() { this.made++; for (const p of this.packs.values()) { const c = p.run; p.run = null; c?.abort(); } for (const b of this.open.values()) b.close(); this.open.clear(); this.packs.clear(); this.bad.clear(); }
}

// ---- the film ------------------------------------------------------------------------------
export class Film {
  pics = new Pictures(); head = 0; goal = 0; still = false; idle = 0; shown = ''; frame = ''; log: [number, string][] | null = null;
  /** the stop we are at, or -1 on the way */ stop = 0; /** how long the next shot has kept us waiting here, in ms */ held = 0; waits: number[] = []; private gated = false;
  private ghost: { i: number; t: number; live: boolean } | null = null; private fade = 0; private waiting = 0; private lastShot = 0; private drift = 0; private stills = new Map<string, HTMLImageElement>();
  private g: CanvasRenderingContext2D; private gg: CanvasRenderingContext2D;
  constructor(private stage: HTMLElement, private canvas: HTMLCanvasElement, private lay: HTMLElement, private under: HTMLElement, private uc: HTMLCanvasElement, private ulay: HTMLElement) {
    this.g = canvas.getContext('2d', { alpha: false })!; this.gg = uc.getContext('2d', { alpha: false })!;
  }
  /** the stop we are at, or on the way to */
  get rest() { return RESTS[this.stop >= 0 ? this.stop : this.goal]; }
  get resting() { return this.stop >= 0; }
  private id(i: number, k: number) { return `${SHOTS[i].id}/${k}`; }
  private play(at: number) { const h = Math.round(at), i = shotAt(h); const s = SHOTS[i];
    return this.id(i, !this.still && !s.f && FILM.includes(s.id) ? 1 + (Math.floor(h / 2) % GRAIN) : Math.min(s.f, h - START[i])); }     // a still photograph keeps its grain running while it is passed
  private hold(r: Rest, t: number) { return r.open ? `open/${this.still ? 0 : Math.floor(t * 10) % GRAIN}` : this.still ? this.id(r.i, SHOTS[r.i].f) : this.id(r.i, idle(SHOTS[r.i], t)); }
  size(w: number) { if (w === this.pics.size) return; this.pics.clear(); this.pics.size = w; this.canvas.width = this.uc.width = w; this.canvas.height = this.uc.height = (w * 9) / 16; this.frame = ''; }
  /** keep what is on screen on top and let it fade away while the new pictures run underneath */
  private keep(live: boolean) {
    if (!this.frame || this.still) return; this.gg.drawImage(this.canvas, 0, 0); this.ulay.innerHTML = this.lay.innerHTML;
    this.ghost = { i: this.goalWas, t: this.idle, live }; this.fade = 1;
  }
  private goalWas = 0;
  to(goal: number) {
    if (goal === this.goal) return; const far = Math.abs(goal - this.goal) > 2, down = goal > this.goal; this.goal = goal;
    if (far) this.place(down ? this.first(RESTS[goal].i) : RESTS[goal].pos, down ? -1 : goal);
  }
  /** cut to a shot and play it from its first picture */
  cut(i: number, goal: number) { this.goal = goal; const lone = RESTS[goal].open || RESTS[goal].lab; this.place(lone ? RESTS[goal].pos : this.first(i), lone ? goal : -1); this.frame = ''; this.shown = ''; this.waiting = 250; }
  private first(i: number) { return i ? START[i] + 1 : 0; }
  private place(head: number, stop: number) { this.keep(false); this.head = head; this.stop = stop; this.gated = stop < 0; this.idle = this.held = 0; this.lastShot = shotAt(Math.round(head)); }

  private name(i: number) { return SHOTS[i].id; }
  private nameOf(r: Rest) { return r.open ? 'open' : this.name(r.i); }
  /** shots between two places, in the order they are passed */
  private path(from: number, to: number) { const d = Math.sign(to - from), l: number[] = []; if (!d) return l; const a = shotAt(d > 0 ? from + 1 : from), b = shotAt(to); for (let i = a; d > 0 ? i <= b : i >= b; i += d) l.push(i); return l; }
  private nextStop(dir: number) { return dir > 0 ? RESTS.findIndex((r) => r.pos > this.head) : RESTS.findLastIndex((r) => r.pos < this.head); }
  /** may we leave for this stop? Only when all of the way there will have arrived before it is needed, so a shot never stops halfway. */
  private clear(to: number, whole = false) {
    const r = RESTS[to], dir = Math.sign(r.pos - this.head), l = this.path(this.head, r.pos); let bytes = 0, asks = 0, t = 0;
    const add = (name: string) => { const p = this.pics.pack(name), n = p?.left() ?? 0; bytes += n; if (n && !p!.begun) asks++; };
    for (const i of l) {
      const a = dir > 0 ? Math.max(this.head, START[i]) : Math.min(this.head, END[i]), b = dir > 0 ? Math.min(r.pos, END[i]) : Math.max(r.pos, START[i]), long = (Math.abs(b - a) / (SHOTS[i].kind ? SLOW : FPS)) * 1000;
      add(this.name(i)); if (dir > 0) t += long; if (whole ? bytes : this.pics.eta(bytes, asks) > t) return false; if (dir < 0) t += long;      // backward starts with the end of the file, so all of it must be here
    }
    if (r.open) { add('open'); if (whole ? bytes : this.pics.eta(bytes, asks) > t) return false; }
    for (let d = 1; d <= 4; d++) { const x = this.head + d * dir; if ((r.pos - x) * dir >= 0 && !this.pics.ready(this.play(x))) return false; }
    return true;
  }

  tick(dt: number, lag: number, now: number) {
    const target = RESTS[this.goal].pos; let id: string;
    if (this.still) { this.head = target; this.stop = this.goal; this.gated = false; this.fade = this.idle = this.held = 0; }
    const dir = Math.sign(target - this.head);
    if (!dir) { this.stop = this.goal; this.held = 0; }
    else {
      const next = this.nextStop(dir);
      if (this.stop >= 0 || this.gated) {      // the sea and the engines go on here until the way is clear
        if (this.clear(next)) { if (this.stop >= 0) { this.goalWas = this.stop; this.keep(true); this.stop = -1; } this.waits.push(Math.round(this.held)); this.gated = false; this.idle = this.held = 0; } else this.held += dt;
      }
      if (this.stop < 0 && !this.gated) {
        const s = SHOTS[shotAt(this.head)], end = RESTS[next].pos, fast = lag > 70 && this.clear(next, true) ? Math.min(4, 1 + (lag - 70) / 50) : 1;
        let to = this.head + dir * Math.min(Math.abs(end - this.head), (Math.min(dt, 60) / 1000) * (s.kind ? SLOW : FPS) * fast);
        if (this.play(to) !== this.frame && !this.pics.ready(this.play(to)) && this.waiting < 2500) { to = this.head; this.waiting += dt; } else if (this.pics.open.has(this.play(to))) this.waiting = 0;      // never skip a picture that is still on its way, but never hang on a lost one either
        const n = shotAt(Math.round(to)); if (n !== this.lastShot) { this.keep(false); this.lastShot = n; }
        this.head = to; if (to === end && (next === this.goal || !this.clear(next + dir))) { this.stop = next; this.idle = 0; }
      }
    }
    if (this.stop >= 0) { id = this.hold(this.rest, this.idle); if (this.pics.ready(id) || this.still) { this.idle += dt / 1000; this.waiting = 0; } else this.waiting += dt; }
    else { id = this.play(this.head); if (this.gated) this.waiting = this.pics.ready(id) ? 0 : this.waiting + dt; }
    this.plan();
    const im = this.pics.open.get(id);
    if (im && id !== this.frame) { this.g.drawImage(im, 0, 0, this.canvas.width, this.canvas.height); this.frame = id; this.log?.push([now, id]); this.labels(id); }
    const small = !im && (this.waiting > 250 || this.pics.lost(id)) && (this.shown !== id.split('/')[0] || !this.frame) && this.quick(id);
    if (this.resting && this.frame && SHOTS[this.rest.i].id === '7.3') this.labels(this.frame, this.idle);
    if (this.ghost) {
      if (this.ghost.live) { this.ghost.t += dt / 1000; const o = this.pics.open.get(this.hold(RESTS[this.ghost.i], this.ghost.t)); if (o) this.gg.drawImage(o, 0, 0, this.canvas.width, this.canvas.height); }
      if (im || small || !this.frame) this.fade = Math.max(0, this.fade - dt / (this.ghost.live ? 500 : 300)); if (!this.fade || this.still) this.ghost = null;
    }
    this.under.style.opacity = String(this.ghost ? this.fade * this.fade * (3 - 2 * this.fade) : 0);
    // a still picture without film grain or a loop drifts very slightly, so no stop is ever frozen
    const s = SHOTS[this.rest.i], calm = this.resting && !this.still && !this.rest.open && !this.rest.lab && !s.lp; this.drift = clamp(this.drift + (calm ? dt : -dt * 3) / 2600);
    const d = this.drift * this.drift * (3 - 2 * this.drift), t = this.idle; this.stage.style.transform = d ? `translate3d(${(d * 5 * Math.sin(t * 0.55)).toFixed(2)}px,${(d * 3 * Math.sin(t * 0.8)).toFixed(2)}px,0) scale(${(1 + d * 0.012).toFixed(4)})` : '';
  }
  private labels(id: string, t = 0) {
    const [shot, k] = id.split('/'), s = SHOTS.find((q) => q.id === shot); this.shown = shot; if (!s) { this.lay.innerHTML = ''; return; }
    const f = source(s, +k); const g = overlay(s.id, s.f ? Math.min(1, f / s.f) : 1, marksOf(s.id, f), t); if (g || this.lay.innerHTML) this.lay.innerHTML = g;
  }
  /** a small still while the real picture loads */
  private quick(id: string) {
    const [shot, k] = id.split('/'), s = SHOTS.find((q) => q.id === shot) ?? SHOTS[0], key = `${s.id}-${+k > s.f / 2 ? 'b' : 'a'}`; let im = this.stills.get(key);
    if (!im) { im = new Image(); im.src = `${import.meta.env.BASE_URL}f/still/${key}.avif`; this.stills.set(key, im); }
    if (!im.complete || !im.naturalWidth) return false; this.g.drawImage(im, 0, 0, this.canvas.width, this.canvas.height); this.shown = shot; this.frame = ''; this.lay.innerHTML = ''; return true;
  }
  private plan() {
    const soon = new Set<string>(), r = this.rest, target = RESTS[this.goal].pos, dir = Math.sign(target - this.head), h = Math.round(this.head), last = END.at(-1)!;
    if (this.resting) for (let n = 0; n < 12; n++) soon.add(this.hold(r, this.idle + n / FPS));
    if (dir) for (let d = this.resting ? 1 : 0; d <= 20; d++) { const x = h + d * dir; if ((target - x) * dir >= 0) soon.add(this.play(x)); }
    if (this.ghost?.live) for (let n = 0; n < 8; n++) soon.add(this.hold(RESTS[this.ghost.i], this.ghost.t + n / FPS));
    const end = dir ? RESTS[this.nextStop(dir)] : r; if (!this.still && dir && Math.abs(end.pos - this.head) < 24) for (let n = 0; n < 12; n++) soon.add(this.hold(end, n / FPS));
    if (this.resting && !this.still) { for (let d = 1; d <= 10; d++) if (h + d <= last) soon.add(this.play(h + d)); for (let d = 0; d <= 8; d++) if (h - d >= 0) soon.add(this.play(h - d)); }
    // packs: what is on screen, the way to the goal, then two stops further on and one stop back
    const names: string[] = [], on = (from: number, to: Rest | undefined) => { if (!to) return; for (const i of this.path(from, to.pos)) names.push(this.name(i)); if (to.open) names.push('open'); };
    if (this.resting) names.push(this.nameOf(r)); else if (this.gated || !dir) names.push(this.name(shotAt(this.head)));
    if (this.ghost?.live) names.push(this.nameOf(RESTS[this.ghost.i]));
    let now = new Set(names).size; if (dir) { on(this.head, end); now = new Set(names).size; on(end.pos, RESTS[this.goal]); }
    const g = this.goal, ahead = dir < 0 ? [-1, -2, 1] : [1, 2, -1];
    if (this.still) { for (const q of [g + 1, g - 1]) if (RESTS[q]) names.push(this.nameOf(RESTS[q])); }
    else for (const d of ahead) { const a = RESTS[g + (Math.abs(d) === 2 ? d / 2 : 0)], b = RESTS[g + d]; if (a && b) on(a.pos, b); }
    this.pics.want([...soon], names, now);
  }
}
