// Raise the sea, made only of finished pictures: a loop for each of five wave heights, where the slider stops. The twelve heights between are computed and only pass by as the sea rises or falls. One picture is on screen at a time, never two laid over each other.
import { Pictures } from './player.ts';
const LOOP = 30, TOP = 16, BETWEEN = 4, LOW = 0.3, HIGH = 4, STEP = (HIGH - LOW) / 4, WAVES = [[1.2, 'Wikipedia'], [1.5, 'Mustard, “supposedly”'], [3.5, 'Old Machine Press']] as const;
const $ = <T extends Element>(s: string, r: ParentNode) => r.querySelector(s) as T;
const id = (q: number, j: number) => `wave/${q}-${j % LOOP}`;

export class Lab {
  el = document.createElement('div'); pics = new Pictures(36); still = false; phone = false;
  private wave = LOW; private t = 0; private at = -1; private level = -1; private drawn = ''; private g: CanvasRenderingContext2D;
  constructor(public canvas: HTMLCanvasElement, parent: HTMLElement) {
    this.g = canvas.getContext('2d')!; const el = this.el; el.className = 'lab waves';
    el.innerHTML = `<div class="panel"><h2>Raise the sea</h2><p class="state" aria-live="polite"></p><label><span id="wh"></span><input type="range" id="wav" min="${LOW}" max="${HIGH}" step="${STEP}" value="${this.wave}" aria-label="Wave height in metres"></label><div class="limits">${WAVES.map(([h, w], i) => `<button type="button" data-m="${h}" style="left:${((h - LOW) / (HIGH - LOW)) * 100}%" class="l${i}"><b>${h} m</b><span>${w}</span></button>`).join('')}</div><p class="small">Marks show the highest waves each source says the KM could handle. Up to 2.1 m the waves, the craft and the person on the hull share one scale. Above that the pictures are chosen to show the spray building. The loss of lift shows the idea and is not a calculation.</p><a class="next" href="#apart">Now take it apart</a></div>`;
    parent.append(el); this.sea(); this.listen();
  }
  size(w: number) { if (w === this.pics.size && this.canvas.width === w) return; this.pics.clear(); this.pics.size = w; this.canvas.width = w; this.canvas.height = (w * 9) / 16; this.drawn = ''; this.level = -1; }

  tick(dt: number, near: boolean, shown: boolean) {
    if (!near) return; const s = dt / 1000;
    if (!this.still) this.t += s;
    const to = Math.round((this.wave - LOW) / STEP) * BETWEEN, n = this.still ? 0 : Math.floor(this.t * 24);
    if (this.level < 0) this.level = to;      // nothing on screen yet, so there is nothing to step from
    // one height at a time, and only once its picture is open; the loop index runs on, so the movement carries across
    const dir = Math.sign(to - this.level), next = this.still ? to : this.level + dir;
    if (dir && n !== this.at && this.pics.ready(id(next, n))) { this.level = next; this.at = n; } else if (dir && this.still && this.pics.ready(id(next, 0))) this.level = next;
    const a = this.level, ahead = Math.sign(to - a), soon: string[] = [], names: string[] = [], frames = this.still ? 1 : 9;
    if (ahead) {
      const q = this.still ? to : a + ahead;
      for (let j = 0; j < (this.still ? 1 : 4); j++) soon.push(id(q, n + j));
      if (!this.still && q !== to) soon.push(id(q + ahead, n));
    }
    for (let j = 0; j < frames; j++) soon.push(id(a, n + j));
    // download this height's loop first, then the way to the height asked for, then the ones around it
    names.push(`wave-${a}`); if (ahead) for (let q = a + ahead; q !== to + ahead; q += ahead) names.push(`wave-${q}`);
    for (let d = 1; d <= (shown ? TOP : 1); d++) for (const q of [a + d, a - d]) if (q >= 0 && q <= TOP) names.push(`wave-${q}`);
    const k = id(a, n), im = this.pics.open.get(k);
    if (im && k !== this.drawn) { this.drawn = k; this.g.drawImage(im, 0, 0, this.canvas.width, this.canvas.height); this.canvas.dataset.ready = '1'; }
    this.pics.want(soon, names, ahead ? 3 : 1);
  }

  private sea() {
    const h = this.wave, e = $('.state', this.el); $('#wh', this.el).textContent = `Waves ${h.toFixed(1)} m high`;
    const over = WAVES.filter(([m]) => h > m).length, t = [h < 0.4 ? 'Nearly flat. The cushion is whole and the craft rides level.' : 'Below every published limit. Air starts to leak out through the troughs.', 'Past the lowest published limit. The cushion comes and goes with each wave.', 'Past two of the three limits. Lift arrives in lurches and spray reaches the engines.', 'Past every published limit. Crests hit the hull and the cushion is mostly gone.'][over];
    if (e.textContent !== t) e.textContent = t; this.el.querySelectorAll<HTMLElement>('[data-m]').forEach((b) => b.classList.toggle('past', h > Number(b.dataset.m)));
  }
  private listen() {
    const set = (h: number) => { this.wave = LOW + Math.round((h - LOW) / STEP) * STEP; this.sea(); };
    // a mark takes the sea to the first height past it
    this.el.addEventListener('click', (e) => { const b = (e.target as HTMLElement).closest<HTMLElement>('[data-m]'); if (!b) return; set(LOW + Math.ceil((Number(b.dataset.m) - LOW) / STEP) * STEP); $<HTMLInputElement>('#wav', this.el).value = String(this.wave); });
    this.el.addEventListener('input', (e) => { const t = e.target as HTMLInputElement; if (t.id === 'wav') set(Number(t.value)); });
  }
}
