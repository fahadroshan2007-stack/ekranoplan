// "Now take it apart": the words, lists and controls. The model itself is fetched only as the visitor gets near,
// and everything here still works as text beside a still picture if it cannot be drawn.
import './apart.css';
import data from './parts.json';
import { placeNames } from './apart-math.ts';
import type { Mark, Model, Spot } from './apart3d.ts';

export type Basis = 'documented' | 'sister' | 'typical' | 'estimate';
export interface Piece { id: string; name: string; t: string; basis: Basis; source: string | null; move: [number, number, number]; inside: boolean; stage: number }
export interface Part { id: string; name: string; t: string; look: { yaw: number; tilt: number }; pieces: Piece[] }
export const PARTS = ((data as unknown as { parts?: Part[] }).parts ?? []);
const BASIS: Record<Basis, string> = { documented: 'Documented', sister: 'Taken from the Lun or Orlyonok', typical: 'Typical for this kind of aircraft', estimate: 'Our estimate' };

const $ = <T extends Element>(s: string, r: ParentNode) => r.querySelector(s) as T;
const phone = () => innerWidth <= 800;

export class Apart {
  part: Part | null = null; piece: Piece | null = null; model: Model | null = null;
  private off = false; private loading = false; private value = 0; private marks: Mark[] = []; private hovered: Spot | null = null;
  private canvas: HTMLCanvasElement; private stage: HTMLElement; private info: HTMLElement; private list: HTMLElement; private range: HTMLInputElement; private whole: HTMLButtonElement; private labels: HTMLElement; private lines: SVGElement; private note: HTMLElement;

  constructor(public el: HTMLElement) {
    el.innerHTML = `<div class="ap-stage"><img alt="The KM seen from outside" loading="lazy" src="${import.meta.env.BASE_URL}f/${phone() ? 960 : 1600}/spin/0.avif"><canvas tabindex="0" role="application" aria-label="Model of the KM. Drag to turn it, or use the left and right arrow keys. Escape shows the whole craft." hidden></canvas><svg aria-hidden="true"></svg><div class="ap-labels" aria-hidden="true"></div></div>
<div class="ap-parts" role="group" aria-label="Parts">${PARTS.map((p) => `<button type="button" data-part="${p.id}" aria-pressed="false">${p.name}</button>`).join('')}</div>
<div class="ap-panel"><h2 id="apart-h">Now take it apart</h2><p class="ap-help">Pick a part to see what was inside it. Drag the craft to turn it.</p><p class="ap-note" role="status"></p>
<div class="ap-info" aria-live="polite"></div>
<div class="ap-ctl" hidden><label class="ap-slide"><input type="range" min="0" max="1" step="0.001" value="0" aria-label="Together or apart"><span aria-hidden="true"><i>Together</i><i>Apart</i></span></label></div>
<button type="button" class="ap-whole" hidden>Whole craft</button>
<ul class="ap-pieces" aria-label="Pieces"></ul></div>`;
    this.stage = $('.ap-stage', el); this.canvas = $('canvas', el); this.info = $('.ap-info', el); this.list = $('.ap-pieces', el); this.range = $('input', el);
    this.whole = $('.ap-whole', el); this.labels = $('.ap-labels', el); this.lines = $('svg', el); this.note = $('.ap-note', el);
    this.listen();
    const near = new IntersectionObserver((e) => { if (e.some((x) => x.isIntersecting)) { near.disconnect(); void this.load(); } }, { rootMargin: '150% 0px' });
    near.observe(el);
    new IntersectionObserver((e) => this.model?.onScreen(e.at(-1)!.isIntersecting)).observe(el);
    new ResizeObserver(() => this.fit()).observe(el);
  }

  get still() { return this.off; }
  set still(v: boolean) { this.off = v; if (this.model) { this.model.still = v; if (v) this.model.finish(); } }

  private async load() {
    if (this.loading) return; this.loading = true;
    this.note.textContent = 'Loading the model.';
    try {
      const { Model } = await import('./apart3d.ts');
      const model = new Model(this.canvas, PARTS, {
        pick: (s) => (this.part ? this.pickPiece(s.piece) : this.choose(s.part)),
        hover: (s) => this.over(s),
        apart: (v) => { this.value = v; this.range.value = String(v); this.range.setAttribute('aria-valuetext', `${Math.round(v * 100)} per cent apart`); },
        drawn: (m) => { this.marks = m; this.label(); },
        lost: (gone) => { this.picture(gone); this.note.textContent = gone ? 'The 3D view stopped. The text and lists still work.' : ''; },
      });
      await model.load(`${import.meta.env.BASE_URL}m/km.glb`);
      model.still = this.off; this.model = model;
      this.picture(false); this.note.textContent = ''; this.fit();
      if (this.part) model.show(this.part);
      this.controls();
    } catch (err) {
      console.warn(err);
      this.picture(true); this.note.textContent = 'The 3D model could not be shown here. The picture, text and lists still work.';
    }
  }
  private picture(on: boolean) { this.canvas.hidden = on; $<HTMLElement>('img', this.stage).hidden = !on; if (on) { this.labels.textContent = ''; this.lines.textContent = ''; } }

  private fit() {
    if (!this.model) return;
    const r = this.stage.getBoundingClientRect(), k = (s: string) => $<HTMLElement>(s, this.el).getBoundingClientRect();
    const free = phone() ? { left: 8, top: 44, right: r.width - 8, bottom: r.height - 4 }
      : { left: k('.ap-panel').right - r.left + 24, top: 76, right: k('.ap-parts').left - r.left - 24, bottom: r.height - (parseFloat(getComputedStyle(this.el).getPropertyValue('--rail')) || 64) - 24 };
    this.model.size(r.width, r.height, free, Math.min(devicePixelRatio || 1, phone() ? 1.5 : 2));
  }

  // ---- choosing ------------------------------------------------------------------------
  choose(id: string | null) {
    const part = PARTS.find((p) => p.id === id) ?? null;
    if (part === this.part) return;
    this.part = part; this.piece = null; this.hovered = null; this.marks = [];
    this.el.querySelectorAll<HTMLElement>('[data-part]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.part === part?.id))); if (part && phone()) { const b = $<HTMLElement>(`[data-part="${part.id}"]`, this.el), box = b.parentElement!; box.scrollTo({ left: b.offsetLeft - 20 }); }
    this.list.innerHTML = part ? part.pieces.map((q) => `<li><button type="button" data-piece="${q.id}" aria-pressed="false">${q.name}</button></li>`).join('') : '';
    this.say(); this.controls(); this.model?.show(part); this.label();
    $<HTMLElement>('.ap-panel', this.el).scrollTop = 0;
  }
  private pickPiece(id: string | null) {
    this.piece = this.part?.pieces.find((q) => q.id === id) ?? null;
    if (!this.piece) return;
    this.list.querySelectorAll<HTMLElement>('[data-piece]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.piece === id))); this.list.querySelector('[aria-pressed=true]')?.scrollIntoView({ block: 'nearest' });
    this.say(); this.tint(); this.label();
  }
  private controls() {
    this.whole.hidden = !this.part;
    $<HTMLElement>('.ap-ctl', this.el).hidden = !this.part || !this.model;
  }
  private say() {
    const p = this.part, q = this.piece;
    const source = q?.source ? (q.source.startsWith('http') ? `<a href="${q.source}">Source</a>` : q.source) : '';
    this.info.innerHTML = p ? `<h3>${p.name}</h3><p>${p.t}</p>${q ? `<h4>${q.name}</h4><p>${q.t}</p><p class="ap-basis">${BASIS[q.basis]}${source ? `. ${source}` : ''}</p>` : ''}` : '';
  }
  private over(s: Spot | null) { this.hovered = s; this.tint(); this.label(); }
  private tint() {
    const s = this.hovered, piece = s?.piece ?? (s ? null : this.piece?.id ?? null);
    this.model?.tint(s ?? (this.part && piece ? { part: this.part.id, piece } : null));
  }

  // ---- names beside the pieces ----------------------------------------------------------
  private label() {
    const part = this.part, w = this.stage.clientWidth;
    let show = part && !phone() && !this.canvas.hidden ? this.marks : [];
    const lit = this.hovered?.piece ?? this.piece?.id;
    if (this.value <= 0.6) show = show.filter((m) => m.id === this.hovered?.piece);
    while (this.labels.children.length > show.length) this.labels.lastElementChild!.remove();
    while (this.labels.children.length < show.length) this.labels.append(document.createElement('span'));
    if (!show.length) { this.lines.textContent = ''; return; }
    const l = $<HTMLElement>('.ap-panel', this.el).getBoundingClientRect().right + 12, r = Math.min(w, $<HTMLElement>('.ap-parts', this.el).getBoundingClientRect().left - 12);
    const els = [...this.labels.children] as HTMLElement[];
    show.forEach((m, i) => { const name = part!.pieces.find((q) => q.id === m.id)?.name ?? ''; if (els[i].textContent !== name) els[i].textContent = name; els[i].classList.toggle('lit', m.id === lit); });
    const sizes = els.map((e): [number, number] => [e.offsetWidth, e.offsetHeight]), at = placeNames(show.map((m) => m.box), sizes, { l, t: 78, r, b: this.stage.clientHeight - 80 });
    let path = '';
    show.forEach((m, i) => {
      const { x, y } = at[i], [a, b] = sizes[i]; els[i].style.transform = `translate(${x}px, ${y}px)`;
      const ex = Math.max(x, Math.min(x + a, m.x)), ey = Math.max(y, Math.min(y + b, m.y)); path += `M${m.x.toFixed(1)} ${m.y.toFixed(1)}L${ex.toFixed(1)} ${(ex === x || ex === x + a ? y + b / 2 : ey).toFixed(1)}`;
    });
    this.lines.innerHTML = `<path d="${path}"/>`;
  }

  private listen() {
    const spot = (t: EventTarget | null): Spot | null => {
      const b = (t as HTMLElement | null)?.closest?.<HTMLElement>('[data-part],[data-piece]');
      if (!b) return null;
      if (b.dataset.part) return this.part ? null : { part: b.dataset.part, piece: null };
      return this.part ? { part: this.part.id, piece: b.dataset.piece! } : null;
    };
    for (const [on, off] of [['pointerover', 'pointerout'], ['focusin', 'focusout']]) {
      this.el.addEventListener(on, (e) => { const s = spot(e.target); if (s) this.over(s); });
      this.el.addEventListener(off, (e) => { if (spot(e.target)) this.over(null); });
    }
    this.el.addEventListener('click', (e) => {
      const b = (e.target as HTMLElement).closest('button'); if (!b) return;
      if (b.dataset.part) this.choose(this.part?.id === b.dataset.part ? null : b.dataset.part);
      else if (b.dataset.piece) this.pickPiece(b.dataset.piece);
      else if (b === this.whole) { const was = this.part?.id; this.choose(null); this.el.querySelector<HTMLElement>(`[data-part="${was}"]`)?.focus({ preventScroll: true }); }
    });
    this.range.addEventListener('input', () => { this.value = Number(this.range.value); this.model?.setApart(this.value); });
    this.el.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && this.part) { const was = this.part.id; this.choose(null); this.el.querySelector<HTMLElement>(`[data-part="${was}"]`)?.focus({ preventScroll: true }); }
      if (e.target === this.canvas && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) { e.preventDefault(); e.stopPropagation(); this.model?.turn(e.key === 'ArrowLeft' ? -15 : 15); }
    });
  }
}
