import marksFile from './marks.json';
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
  if (s.lp && s.by === 'three') return s.f + 1 + (Math.floor(t * 8) % s.lp);
  if (s.lp) { const n = Math.floor(t * (s.lp === 60 ? 12 : FPS)); return n <= RAW ? s.f + n : s.f + 1 + RAW + (n % s.lp); }      // the first few carry straight on from the shot, then the endless loop takes over
  return FILM.includes(s.id) ? s.f + 1 + (Math.floor(t * 10) % GRAIN) : s.f;
}
const source = (s: Shot, k: number) => (k <= s.f ? k : s.by === 'three' ? k - 1 : s.lp ? (k <= s.f + RAW ? k : k - 1 - RAW) : s.f);      // the rendered frame behind a picture, for its labels

// ---- pictures: fetched ahead, opened just in time, let go behind --------------------------
export class Pictures {
  size = 1600; open = new Map<string, ImageBitmap>(); files = new Map<string, Blob>(); private busy = new Set<string>(); private wanted: string[] = [];
  bytes = 0; failed = 0;
  url(id: string) { return `${import.meta.env.BASE_URL}f/${this.size}/${id}.avif`; }
  /** soon: must be ready to draw, in order. later: only needs to be downloaded. */
  want(soon: string[], later: string[]) {
    const keep = new Set(soon), near = new Set([...soon, ...later]);
    for (const [k, b] of this.open) if (!keep.has(k)) { b.close(); this.open.delete(k); }
    for (const k of this.files.keys()) if (!near.has(k) && this.files.size > 360) this.files.delete(k);
    this.wanted = [...near];
    let opening = 0; for (const k of soon) { if (this.open.has(k)) continue; const f = this.files.get(k); if (f && !this.busy.has(`o${k}`)) { if (++opening > 6) break; this.decode(k, f); } }
    this.fetchMore();
  }
  private opening = 0;
  private decode(k: string, f: Blob) {
    if (this.opening >= 12) return; this.opening++; this.busy.add(`o${k}`);      // failed downloads must never hold up pictures that are already here
    createImageBitmap(f).then((b) => { this.open.get(k)?.close(); this.open.set(k, b); }, () => { this.failed++; }).finally(() => { this.opening--; this.busy.delete(`o${k}`); });
  }
  private loading = 0;
  private fetchMore() {
    for (const k of this.wanted) {
      if (this.loading >= 10) return; if (this.files.has(k) || this.busy.has(k)) continue;
      this.busy.add(k); this.loading++;
      fetch(this.url(k)).then((r) => { if (!r.ok || !r.headers.get('content-type')?.startsWith('image')) throw new Error(String(r.status)); return r.blob(); }).then((b) => { this.files.set(k, b); this.bytes += b.size; this.busy.delete(k); }, () => { this.failed++; setTimeout(() => this.busy.delete(k), 2000); }).finally(() => { this.loading--; this.fetchMore(); });
    }
  }
  clear() { for (const b of this.open.values()) b.close(); this.open.clear(); this.files.clear(); }
}

// ---- the film ------------------------------------------------------------------------------
export class Film {
  pics = new Pictures(); head = 0; goal = 0; still = false; idle = 0; shown = ''; frame = ''; log: [number, string][] | null = null;
  private ghost: { i: number; t: number; live: boolean } | null = null; private fade = 0; private waiting = 0; private lastShot = 0; private drift = 0; private stills = new Map<string, HTMLImageElement>();
  private g: CanvasRenderingContext2D; private gg: CanvasRenderingContext2D;
  constructor(private stage: HTMLElement, private canvas: HTMLCanvasElement, private lay: HTMLElement, private under: HTMLElement, private uc: HTMLCanvasElement, private ulay: HTMLElement) {
    this.g = canvas.getContext('2d', { alpha: false })!; this.gg = uc.getContext('2d', { alpha: false })!;
  }
  get rest() { return RESTS[this.goal]; }
  get resting() { return this.head === this.rest.pos; }
  private id(i: number, k: number) { return `${SHOTS[i].id}/${k}`; }
  private play(at: number) { const h = Math.round(at), i = shotAt(h); return this.id(i, Math.min(SHOTS[i].f, h - START[i])); }
  private hold(r: Rest, t: number) { return r.open ? `open/${this.still ? 0 : Math.floor(t * 10) % GRAIN}` : this.still ? this.id(r.i, SHOTS[r.i].f) : this.id(r.i, idle(SHOTS[r.i], t)); }
  size(w: number) { if (w === this.pics.size) return; this.pics.size = w; this.pics.clear(); this.canvas.width = this.uc.width = w; this.canvas.height = this.uc.height = (w * 9) / 16; this.frame = ''; }
  /** keep what is on screen on top and let it fade away while the new pictures run underneath */
  private keep(live: boolean) {
    if (!this.frame || this.still) return; this.gg.drawImage(this.canvas, 0, 0); this.ulay.innerHTML = this.lay.innerHTML;
    this.ghost = { i: this.goalWas, t: this.idle, live }; this.fade = 1;
  }
  private goalWas = 0;
  to(goal: number) {
    if (goal === this.goal) return; if (this.resting) { this.goalWas = this.goal; this.keep(true); }
    const far = Math.abs(goal - this.goal) > 2, down = goal > this.goal; this.goal = goal; this.idle = 0;
    if (far) { this.keep(false); this.head = down ? START[RESTS[goal].i] : RESTS[goal].pos; this.lastShot = shotAt(Math.round(this.head)); }
  }
  /** cut to a shot and play it from its first picture */
  cut(i: number, goal: number) { this.keep(false); this.goal = goal; this.idle = 0; this.head = RESTS[goal].open || RESTS[goal].lab ? RESTS[goal].pos : START[i]; this.lastShot = shotAt(this.head); }

  tick(dt: number, lag: number, now: number) {
    const target = this.rest.pos; let id: string;
    if (this.still) { this.head = target; this.fade = 0; this.idle = 0; }
    if (this.head !== target) {
      const dir = Math.sign(target - this.head), i = shotAt(this.head), rate = (SHOTS[i].kind ? SLOW : FPS) * Math.min(4, 1 + Math.max(0, lag - 70) / 50);
      let to = this.head + dir * Math.min(Math.abs(target - this.head), (Math.min(dt, 60) / 1000) * rate);
      if (this.play(to) !== this.frame && !this.pics.open.has(this.play(to)) && this.waiting < 5000) { to = this.head; this.waiting += dt; } else if (this.pics.open.has(this.play(to))) this.waiting = 0;      // never skip a picture that is still on its way, but never hang on a lost one either
      const s = shotAt(Math.round(to)); if (s !== this.lastShot) { this.keep(false); this.lastShot = s; }
      this.head = to; id = this.play(to);
    } else { id = this.hold(this.rest, this.idle); if (this.pics.open.has(id) || this.still) { this.idle += dt / 1000; this.waiting = 0; } else this.waiting += dt; }
    this.plan();
    const im = this.pics.open.get(id);
    if (im && id !== this.frame) { this.g.drawImage(im, 0, 0, this.canvas.width, this.canvas.height); this.frame = id; this.log?.push([now, id]); this.labels(id); }
    else if (!im && this.waiting > 350 && this.shown !== id.split('/')[0]) this.quick(id);
    if (this.resting && this.frame && SHOTS[this.rest.i].id === '7.3') this.labels(this.frame, this.idle);
    if (this.ghost) {
      if (this.ghost.live) { this.ghost.t += dt / 1000; const o = this.pics.open.get(this.hold(RESTS[this.ghost.i], this.ghost.t)); if (o) this.gg.drawImage(o, 0, 0, this.canvas.width, this.canvas.height); }
      if (im) this.fade = Math.max(0, this.fade - dt / (this.ghost.live ? 500 : 300)); if (!this.fade || this.still) this.ghost = null;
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
    if (im.complete && im.naturalWidth) { this.g.drawImage(im, 0, 0, this.canvas.width, this.canvas.height); this.shown = shot; this.frame = ''; this.lay.innerHTML = ''; }
  }
  private plan() {
    const soon = new Set<string>(), later = new Set<string>(), r = this.rest, dir = Math.sign(r.pos - this.head) || 1, h = Math.round(this.head), last = END.at(-1)!;
    const near = Math.abs(r.pos - this.head) < 24;
    if (this.resting) for (let n = 0; n < 12; n++) soon.add(this.hold(r, this.idle + n / FPS)); else for (let d = 0; d <= 20; d++) { const x = h + d * dir; if ((r.pos - x) * dir >= 0) soon.add(this.play(x)); }
    if (this.ghost?.live) for (let n = 0; n < 8; n++) soon.add(this.hold(RESTS[this.ghost.i], this.ghost.t + n / FPS));
    if (near && !this.still) for (let n = 0; n < 10; n++) soon.add(this.hold(r, (this.resting ? this.idle : 0) + n / FPS));
    if (this.resting && !this.still) { for (let d = 1; d <= 10; d++) if (h + d <= last) soon.add(this.play(h + d)); for (let d = 0; d <= 8; d++) if (h - d >= 0) soon.add(this.play(h - d)); }
    if (this.still) { for (const q of [this.goal + 1, this.goal - 1]) if (RESTS[q]) later.add(this.hold(RESTS[q], 0)); }
    else {
      for (let x = h; (r.pos - x) * dir >= 0 && later.size < 200; x += dir) later.add(this.play(x));
      if (!r.lab) for (let n = 0; n < 70; n++) later.add(this.hold(r, n / FPS * (SHOTS[r.i].by === 'three' ? 3 : SHOTS[r.i].lp === 60 ? 2 : 1)));
      const on = RESTS[this.goal + 1]; if (on && this.files > 20) for (let x = r.pos + 1; x <= on.pos && later.size < 330; x++) later.add(this.play(x));
    }
    this.pics.want([...soon], [...later]);
  }
  private get files() { return this.pics.files.size; }
}
