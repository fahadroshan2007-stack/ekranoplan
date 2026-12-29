// Inspect mode, made only of finished pictures: 30 around the craft, one for each part, and a loop for each of five wave heights.
import { clamp, Pictures } from './player.ts';
import { PARTS } from './shots.ts';
const SPIN = 30, LOOP = 30, HEIGHTS = [0.3, 1.225, 2.15, 3.075, 4], WAVES = [[1.2, 'Wikipedia'], [1.5, 'Mustard, “supposedly”'], [3.5, 'Old Machine Press']] as const;
const $ = <T extends Element>(s: string, r: ParentNode) => r.querySelector(s) as T;
const press = (on: boolean) => `aria-pressed="${on}"`;

export class Lab {
  el = document.createElement('div'); pics = new Pictures(36); still = false; phone = false;
  tab: 'look' | 'wave' = 'look'; turn = 0; part: string | null = null; wave = 1; private speed = 0; private aim: number | null = null; private waveAim: number | null = null; private t = 0; private drawn = ''; private blend = 0; private g: CanvasRenderingContext2D;
  private ctl: HTMLElement; private grip: HTMLElement; private drag: { x: number; turn: number; moved: boolean; last: number } | null = null;
  constructor(public canvas: HTMLCanvasElement, parent: HTMLElement) {
    this.g = canvas.getContext('2d')!; const el = this.el; el.className = 'lab grab';
    el.innerHTML = `<div class="grip" tabindex="0" role="slider" aria-label="Turn the KM. Drag, or use the left and right arrow keys." aria-valuemin="0" aria-valuemax="360" aria-valuenow="0"></div><div class="panel"><h2>Now take it apart</h2><div class="tabs"><button type="button" data-tab="look" ${press(true)}>Explore the craft</button><button type="button" data-tab="wave" ${press(false)}>Raise the sea</button></div><div class="ctl"></div></div><div class="partlist" role="group" aria-label="Parts">${Object.entries(PARTS).map(([k, v]) => `<button type="button" data-part="${k}" ${press(false)}>${v.name}</button>`).join('')}</div>`;
    parent.append(el); this.ctl = $('.ctl', el); this.grip = $('.grip', el); this.panel(); this.listen();
  }
  size(w: number) { if (w === this.pics.size && this.canvas.width === w) return; this.pics.size = w; this.pics.clear(); this.canvas.width = w; this.canvas.height = (w * 9) / 16; this.drawn = ''; }
  private view(turn = this.turn) { return `spin/${((Math.round(turn) % SPIN) + SPIN) % SPIN}`; }

  tick(dt: number, near: boolean, shown: boolean) {
    if (!near) return; const s = dt / 1000;
    if (shown && !this.drag) {
      if (this.aim !== null) { const d = this.aim - this.turn; this.turn += this.still || Math.abs(d) < 0.02 ? d : d * (1 - Math.exp(-s * 7)); if (this.turn === this.aim) this.aim = null; }
      else if (Math.abs(this.speed) > 0.2) { this.turn += this.still ? 0 : this.speed * s; this.speed *= Math.exp(-s * 3.2); }
    }
    if (this.waveAim !== null) { const d = this.waveAim - this.wave; this.wave += this.still || Math.abs(d) < 0.01 ? d : d * (1 - Math.exp(-s * 6)); if (Math.abs(this.waveAim - this.wave) < 0.001) { this.wave = this.waveAim; this.waveAim = null; } $<HTMLInputElement>('#wav', this.ctl).value = String(this.wave); this.sea(); }
    if (!this.still) this.t += s;
    const at = Math.round(this.turn), soon: string[] = [], later: string[] = [];
    if (this.tab === 'wave') {
      const h = clamp((this.wave - HEIGHTS[0]) / (HEIGHTS[4] - HEIGHTS[0])) * 4, a = Math.min(3, Math.floor(h)), k = h - a, n = Math.floor(this.t * 24), id = (q: number, j: number) => `wave/${q}-${j % LOOP}`, e = k * k * (3 - 2 * k);
      for (let j = 0; j < 9; j++) { if (e < 0.99) soon.push(id(a, n + j)); if (e > 0.01) soon.push(id(a + 1, n + j)); }
      for (const q of [a, a + 1, a - 1, a + 2]) if (q >= 0 && q < 5) for (let j = 0; j < LOOP; j++) later.push(id(q, j));
      const x = this.pics.open.get(id(a, n)), y = this.pics.open.get(id(a + 1, n)), key = `${a}|${n}|${e.toFixed(3)}`;
      if (key !== this.drawn && (x || e >= 0.99) && (y || e <= 0.01)) { this.drawn = key; this.g.globalAlpha = 1; if (x) this.put(x); if (y && e > 0.01) { this.g.globalAlpha = e; this.put(y); } this.canvas.dataset.ready = '1'; }
    } else {
      const id = this.part ? `part/${this.part}` : this.view(); soon.push(id); if (!this.part) for (let d = 1; d <= 5; d++) soon.push(this.view(at + d), this.view(at - d));
      for (let d = 0; d <= SPIN / 2; d++) later.push(this.view(at + d), this.view(at - d)); if (shown) for (const p of Object.keys(PARTS)) later.push(`part/${p}`);
      const im = this.pics.open.get(id); if (im) { if (id !== this.drawn) { this.blend = this.drawn && !this.still ? 0 : 1; this.drawn = id; } if (this.blend < 1 || !this.canvas.dataset.ready) { this.blend = Math.min(1, this.blend + dt / (this.part ? 420 : 110)); this.g.globalAlpha = this.blend >= 1 || !this.canvas.dataset.ready ? 1 : Math.min(1, dt / (this.part ? 110 : 40)); this.put(im); this.canvas.dataset.ready = '1'; } }
    }
    this.g.globalAlpha = 1; this.pics.want(soon, later);
  }
  private put(im: ImageBitmap) { this.g.drawImage(im, 0, 0, this.canvas.width, this.canvas.height); }

  private panel() {
    const look = this.tab === 'look'; this.el.classList.toggle('grab', look); this.el.classList.toggle('waves', !look);
    this.ctl.innerHTML = look ? '<div class="info" aria-live="polite"></div>' : `<p class="state" aria-live="polite"></p><label><span id="wh"></span><input type="range" id="wav" min="0" max="4" step="0.05" value="${this.wave}" aria-label="Wave height in metres"></label><div class="limits">${WAVES.map(([h, w], i) => `<button type="button" data-m="${h}" style="left:${(h / 4) * 100}%" class="l${i}"><b>${h} m</b><span>${w}</span></button>`).join('')}</div><p class="small">Marks show the highest waves each source says the KM could handle. Waves, craft and the person on the hull share one scale. The loss of lift shows the idea and is not a calculation.</p>`;
    this.info(); this.sea();
  }
  private info() {
    const e = this.ctl.querySelector('.info'); if (e) e.innerHTML = this.part ? `<strong>${PARTS[this.part].name}</strong><p>${PARTS[this.part].t}</p><button type="button" class="back" data-back>Whole craft</button>` : '<p>Drag the craft to turn it. Pick a part to look at it closely.</p>';
    this.el.querySelectorAll<HTMLElement>('[data-part]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.part === this.part)));
  }
  private sea() {
    const h = this.wave, e = this.ctl.querySelector('.state'); if (!e) return; $('#wh', this.ctl).textContent = `Waves ${h.toFixed(1)} m high`;
    const over = WAVES.filter(([m]) => h > m).length, t = [h < 0.4 ? 'Nearly flat. The cushion is whole and the craft rides level.' : 'Below every published limit. Air starts to leak out through the troughs.', 'Past the lowest published limit. The cushion comes and goes with each wave.', 'Past two of the three limits. Lift arrives in lurches and spray reaches the engines.', 'Past every published limit. Crests hit the hull and the cushion is mostly gone.'][over];
    if (e.textContent !== t) e.textContent = t; this.ctl.querySelectorAll<HTMLElement>('[data-m]').forEach((b) => b.classList.toggle('past', h > Number(b.dataset.m)));
  }
  private say() { this.grip.setAttribute('aria-valuenow', String(((Math.round(this.aim ?? this.turn) * (360 / SPIN)) % 360 + 360) % 360)); }
  whole() { this.part = null; this.info(); }
  choose(p: string) { if (this.part === p) return this.whole(); this.part = p; this.speed = 0; this.info(); }
  private listen() {
    this.el.addEventListener('click', (e) => {
      const b = (e.target as HTMLElement).closest<HTMLElement>('button'); if (!b) return;
      if (b.dataset.tab) { this.tab = b.dataset.tab as 'look' | 'wave'; this.part = null; this.drawn = ''; this.el.querySelectorAll('[data-tab]').forEach((t) => t.setAttribute('aria-pressed', String(t === b))); this.panel(); }
      if ('back' in b.dataset) { this.whole(); this.grip.focus({ preventScroll: true }); }
      if (b.dataset.part) this.choose(b.dataset.part); if (b.dataset.m) this.waveAim = Number(b.dataset.m);
    });
    this.ctl.addEventListener('input', (e) => { const t = e.target as HTMLInputElement; if (t.id === 'wav') { this.waveAim = null; this.wave = Number(t.value); this.sea(); } });
    const g = this.grip, step = () => (this.phone ? 14 : 26);                                // pixels of drag for one picture
    g.addEventListener('pointerdown', (e) => { if (this.tab !== 'look') return; this.aim = null; this.speed = 0; this.drag = { x: e.clientX, turn: this.turn, moved: false, last: performance.now() }; g.setPointerCapture(e.pointerId); });
    g.addEventListener('pointermove', (e) => { const d = this.drag; if (!d) return; const dx = e.clientX - d.x; if (!d.moved && Math.abs(dx) < 6) return; if (!d.moved) { d.moved = true; if (this.part) this.whole(); }
      const now = performance.now(), to = d.turn - dx / step(), dt = Math.max(1, now - d.last); this.speed = this.speed * 0.6 + ((to - this.turn) / dt) * 400; this.turn = to; d.last = now; });
    const up = () => { if (this.drag && performance.now() - this.drag.last > 90) this.speed = 0; this.drag = null; this.say(); }; g.addEventListener('pointerup', up); g.addEventListener('pointercancel', up);
    g.addEventListener('keydown', (e) => { if (e.key === 'Escape' && this.part) this.whole(); if (this.tab !== 'look' || !['ArrowLeft', 'ArrowRight'].includes(e.key)) return; e.preventDefault(); e.stopPropagation(); if (this.part) this.whole(); this.aim = Math.round(this.aim ?? this.turn) + (e.key === 'ArrowLeft' ? 1 : -1); this.say(); });
  }
}
