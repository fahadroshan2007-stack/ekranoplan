// The live model for "Now take it apart". Only ever loaded on demand, so the first page load does not carry it.
// Nothing runs in a loop: a frame is drawn when the camera moves, a tween runs or the pointer changes something.
// Parts that leave the view darken into the background while staying solid, then are switched off, so nothing is ever seen through.
import { Box3, BufferGeometry, Color, DirectionalLight, EdgesGeometry, HemisphereLight, LineBasicMaterial, LineSegments, Mesh, MeshStandardMaterial, Object3D, PerspectiveCamera, Raycaster, Scene, Vector2, Vector3, WebGLRenderer } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { eyeDir, fitDistance, stageEase, type Rect, type V3 } from './apart-math.ts';
import type { Part } from './apart.ts';

export interface Spot { part: string; piece: string | null }
/** where a piece is on the canvas: a point on it, and the box round it */
export interface Mark { id: string; x: number; y: number; box: Rect }
export interface Area { left: number; top: number; right: number; bottom: number }
export interface Hooks {
  pick(s: Spot): void; hover(s: Spot | null): void; apart(v: number): void;
  drawn(marks: Mark[]): void; lost(gone: boolean): void;
}

const SINK = new Color(), GROUND = new Color('#0a262e'), AIR = new Color('#ff5a1f'), FOV = 28;
const LOOKS: Record<string, [string, number, number, number?]> = {        // colour, roughness, metalness, opacity
  paint: ['#c9ced0', 0.85, 0], lower: ['#6f8a7c', 0.85, 0], red: ['#8f3f38', 0.85, 0], dark: ['#4a565c', 0.9, 0], glass: ['#1d3a47', 0.3, 0.1],
  metal: ['#8f999f', 0.5, 0.35], hot: ['#7d5d44', 0.6, 0.3], frame: ['#a8bda3', 0.85, 0], fuel: ['#d8901f', 0.5, 0, 0.5],
};
const HOME = { yaw: 40, tilt: 14 };

interface Bit {
  part: string; piece: string | null; node: Object3D; home: Vector3; move: Vector3; stage: number; inside: boolean;
  box: Box3; spot: Vector3; meshes: Mesh[]; skins: { m: MeshStandardMaterial; base: Color; opacity: number }[]; line: LineBasicMaterial;
  gone: number; want: number; tint: number;
}
interface Tween { t: number; delay: number; ms: number; run: (k: number) => void }
const smooth = (k: number) => k * k * (3 - 2 * k);

export class Model {
  still = false;
  private renderer: WebGLRenderer; private scene = new Scene(); private camera = new PerspectiveCamera(FOV, 1, 1, 4000); private controls: OrbitControls;
  private bits: Bit[] = []; private tweens = new Map<string, Tween>(); private frameId = 0; private then = 0; private visible = true; private lostNow = false;
  private open: Part | null = null; private apart = 0; private width = 1; private height = 1; private free: Area = { left: 0, top: 0, right: 1, bottom: 1 };
  private ray = new Raycaster(); private over: Spot | null = null; private down: { x: number; y: number } | null = null;

  constructor(private canvas: HTMLCanvasElement, private parts: Part[], private hooks: Hooks) {
    this.renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true });                  // throws where 3D is not to be had
    this.controls = new OrbitControls(this.camera, canvas);
    Object.assign(this.controls, { enableZoom: false, enablePan: false, minPolarAngle: 0.25, maxPolarAngle: 1.85, rotateSpeed: 0.8 });
    canvas.style.touchAction = 'pan-y';                                                          // the controls would otherwise stop the page scrolling
    this.controls.addEventListener('change', () => this.ask());
    const key = new DirectionalLight('#fff1e0', 2); key.position.set(60, 90, 45);
    const rim = new DirectionalLight('#9fd4dc', 1.4); rim.position.set(-70, 25, -60);
    this.scene.add(new HemisphereLight('#e3f1f2', '#22383d', 1.5), key, rim);
    canvas.addEventListener('pointerdown', (e) => { this.down = { x: e.clientX, y: e.clientY }; this.stop('camera'); });
    canvas.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse' && !e.buttons) this.setOver(this.at(e)); });
    canvas.addEventListener('pointerleave', () => this.setOver(null));
    canvas.addEventListener('pointerup', (e) => { const d = this.down; this.down = null; if (!d || Math.hypot(e.clientX - d.x, e.clientY - d.y) > 6) return; const s = this.at(e); if (s) this.hooks.pick(s); });
    canvas.addEventListener('pointercancel', () => (this.down = null));
    canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.lostNow = true; this.hooks.lost(true); });
    canvas.addEventListener('webglcontextrestored', () => { this.lostNow = false; this.hooks.lost(false); this.ask(); });
  }

  async load(url: string) {
    const gltf = await new GLTFLoader().loadAsync(url), root = gltf.scene, found: { node: Object3D; part: string; piece: string | null }[] = [];
    this.scene.add(root); root.updateMatrixWorld(true);
    const walk = (o: Object3D) => {
      const m = /^([a-z0-9_]+?)__([a-z0-9_]+)$/.exec(o.name);
      if (!m) return void o.children.forEach(walk);
      const list = this.parts.find((p) => p.id === m[1])?.pieces ?? [];
      const hit = list.find((q) => q.id === m[2]) ?? list.find((q) => q.id === m[2].replace(/_\d+$/, ''));     // the loader numbers repeated names
      found.push({ node: o, part: m[1], piece: hit?.id ?? null });
    };
    walk(root);
    if (!found.length) throw new Error('the model has no named pieces');
    for (const f of found) {
      root.attach(f.node);
      const data = this.parts.find((p) => p.id === f.part)?.pieces.find((q) => q.id === f.piece);
      const line = new LineBasicMaterial({ color: '#06171c', transparent: true, opacity: 0.38, depthWrite: false });
      const bit: Bit = { ...f, home: f.node.position.clone(), move: new Vector3(...(data?.move ?? [0, 0, 0])), stage: data?.stage ?? 0, inside: data?.inside ?? false, box: new Box3().setFromObject(f.node), spot: new Vector3(), meshes: [], skins: [], line, gone: 0, want: 0, tint: 0 };
      f.node.traverse((o) => { if ((o as Mesh).isMesh) bit.meshes.push(o as Mesh); });
      const made = new Map<string, MeshStandardMaterial>(), edges = new Map<BufferGeometry, BufferGeometry>();
      const skin = (name: string) => {
        let m = made.get(name); if (m) return m;
        const [color, roughness, metalness, opacity = 1] = LOOKS[name] ?? LOOKS.paint;
        m = new MeshStandardMaterial({ color, roughness, metalness, opacity, transparent: opacity < 1, depthWrite: opacity >= 1, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
        made.set(name, m); bit.skins.push({ m, base: m.color.clone(), opacity }); return m;
      };
      for (const mesh of bit.meshes) {
        const old = mesh.material;
        mesh.material = Array.isArray(old) ? old.map((o) => skin(o.name)) : skin(old.name);
        let e = edges.get(mesh.geometry); if (!e) edges.set(mesh.geometry, (e = new EdgesGeometry(mesh.geometry, 25)));
        mesh.add(new LineSegments(e, line));
      }
      bit.spot = this.onPiece(bit); this.bits.push(bit);
    }
    for (const b of this.bits) { b.gone = b.want = b.inside ? 1 : 0; this.paint(b); }
    const d = this.goalFor(null, HOME.yaw, HOME.tilt); this.place(d.target, d.dist, HOME.yaw, HOME.tilt);
  }

  /** a point really on the piece, near its middle. A piece in two mirrored halves gives a point on the starboard one */
  private onPiece(b: Bit) {
    const mid = b.box.getCenter(new Vector3()), size = b.box.getSize(new Vector3()), best = new Vector3().copy(mid), v = new Vector3(); let low = Infinity;
    if (Math.abs(mid.z) < 0.5 && size.z > 6) mid.z = size.z / 4;
    for (const m of b.meshes) { const p = m.geometry.getAttribute('position'), n = Math.max(1, Math.floor(p.count / 4000)); for (let i = 0; i < p.count; i += n) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); const d = v.distanceToSquared(mid); if (d < low) { low = d; best.copy(v); } } }
    return best;
  }

  // ---- what is shown ------------------------------------------------------------------
  private paint(b: Bit) {
    b.node.visible = b.gone < 0.995;
    for (const s of b.skins) {
      s.m.color.copy(s.base).lerp(AIR, b.tint * 0.8).multiplyScalar(1 - b.gone);
      s.m.emissive.copy(AIR).multiplyScalar(b.tint * 0.22 * (1 - b.gone)).add(SINK.copy(GROUND).multiplyScalar(b.gone));
      if (s.opacity < 1) s.m.opacity = s.opacity * (1 - b.gone);
    }
    b.line.opacity = 0.38 * (1 - b.gone);
  }
  private shown(b: Bit, part: Part | null) {
    if (!part) return !b.inside;
    return b.part === part.id && (b.piece !== null || !this.bits.some((o) => o.part === part.id && o.piece !== null));
  }
  setApart(v: number, stop = true) {
    if (stop) this.stop('apart');
    this.apart = v;
    const part = this.open;
    if (part) this.move(part.id, v);
    this.hooks.apart(v); this.ask();
  }
  private move(id: string, v: number) {
    const stages = this.parts.find((p) => p.id === id)?.pieces.map((q) => q.stage) ?? [];
    for (const b of this.bits) if (b.part === id && b.piece) b.node.position.copy(b.home).addScaledVector(b.move, stageEase(v, b.stage, stages));
  }

  /** open a part, or go back to the whole craft with null */
  show(part: Part | null) {
    const was = this.open, from = this.apart;
    this.stop('apart'); this.stop('close'); this.setOver(null); this.tint(null);
    for (const b of this.bits) if (b.part !== was?.id) b.node.position.copy(b.home);      // anything left part way by a quick second choice
    this.open = part; this.apart = 0; this.hooks.apart(0);
    for (const b of this.bits) b.want = this.shown(b, part) ? 0 : 1;
    const start = this.bits.map((b) => b.gone);
    // leaving a part: its pieces close up before the rest of the craft comes back
    if (was && from > 0) this.tween('close', 600, 0, (k) => this.move(was.id, from * (1 - k)));
    const wait = was && from > 0 && !part ? 450 : 0;
    this.tween('fade', 260, wait, (k) => this.bits.forEach((b, i) => { b.gone = start[i] + (b.want - start[i]) * k; this.paint(b); }));
    this.fly(part, part ? part.look.yaw : HOME.yaw, part ? part.look.tilt : HOME.tilt, 900, wait);
    if (part) this.tween('apart', 1400, 900, (k) => this.setApart(k, false), true);
  }

  tint(spot: Spot | null) {
    for (const b of this.bits) {
      const on = !!spot && b.part === spot.part && (spot.piece === null || b.piece === spot.piece) ? (spot.piece === null ? 0.35 : 1) : 0;
      if (on !== b.tint) { b.tint = on; this.paint(b); }
    }
    this.ask();
  }

  // ---- camera --------------------------------------------------------------------------
  private angles() {
    const v = this.camera.position.clone().sub(this.controls.target), dist = v.length();
    return { dist, yaw: (Math.atan2(v.z, v.x) * 180) / Math.PI, tilt: (Math.asin(v.y / dist) * 180) / Math.PI };
  }
  private place(target: Vector3, dist: number, yaw: number, tilt: number) {
    this.controls.target.copy(target);
    this.camera.position.set(...eyeDir(yaw, tilt)).multiplyScalar(dist).add(target);
    this.camera.near = dist / 60; this.camera.far = dist * 12; this.camera.updateProjectionMatrix();
    this.controls.update(); this.ask();
  }
  private goalFor(part: Part | null, yaw: number, tilt: number) {
    const box = new Box3();
    for (const b of this.bits) {
      if (part ? b.part !== part.id || !b.piece : b.inside) continue;
      box.union(b.box);
      if (part) box.union(b.box.clone().translate(b.move));
    }
    if (box.isEmpty()) for (const b of this.bits) if (!part || b.part === part.id) box.union(b.box);
    if (box.isEmpty()) box.setFromCenterAndSize(new Vector3(), new Vector3(90, 20, 40));
    const per = Math.tan((FOV * Math.PI) / 360) / this.height, tanW = per * Math.max(60, this.free.right - this.free.left), tanH = per * Math.max(60, this.free.bottom - this.free.top);
    const lo = box.min.toArray() as V3, hi = box.max.toArray() as V3, fit = (y: number) => fitDistance(lo, hi, y, tilt, tanW, tanH);
    return { target: box.getCenter(new Vector3()), dist: (part ? fit(yaw) * 1.12 : Math.max(fit(yaw), fit(90) * 0.9) * 0.86) };
  }
  private fly(part: Part | null, yaw: number, tilt: number, ms: number, delay = 0) {
    const to = this.goalFor(part, yaw, tilt);
    let from: ReturnType<Model['angles']> | null = null, target = new Vector3(), turn = 0;
    this.tween('camera', ms, delay, (k) => {
      if (!from) { from = this.angles(); target = this.controls.target.clone(); turn = ((((yaw - from.yaw) % 360) + 540) % 360) - 180; }
      this.place(target.clone().lerp(to.target, k), from.dist + (to.dist - from.dist) * k, from.yaw + turn * k, from.tilt + (tilt - from.tilt) * k);
    });
  }
  turn(by: number) {
    const a = this.angles(), target = this.controls.target.clone();
    this.tween('camera', 250, 0, (k) => this.place(target, a.dist, a.yaw + by * k, a.tilt));
  }

  /** free is the part of the canvas not covered by words, in CSS pixels */
  size(width: number, height: number, free: Area, ratio: number) {
    if (!width || !height) return;
    this.width = width; this.height = height; this.free = free;
    this.renderer.setPixelRatio(ratio); this.renderer.setSize(width, height, false);
    this.camera.aspect = width / height;
    this.camera.setViewOffset(width, height, width / 2 - (free.left + free.right) / 2, height / 2 - (free.top + free.bottom) / 2, width, height);
    if (this.bits.length && !this.tweens.has('camera')) { const a = this.angles(), to = this.goalFor(this.open, a.yaw, a.tilt); this.place(to.target, to.dist, a.yaw, a.tilt); }
    this.ask();
  }
  onScreen(v: boolean) { this.visible = v; if (v) this.ask(); else { cancelAnimationFrame(this.frameId); this.frameId = 0; } }

  // ---- pointer -------------------------------------------------------------------------
  private at(e: PointerEvent): Spot | null {
    const r = this.canvas.getBoundingClientRect();
    this.ray.setFromCamera(new Vector2(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2), this.camera);
    const owner = new Map<Object3D, Bit>();
    for (const b of this.bits) if (b.node.visible && !b.want) for (const m of b.meshes) owner.set(m, b);
    const hit = this.ray.intersectObjects([...owner.keys()], false)[0], b = hit && owner.get(hit.object);
    if (!b) return null;
    return { part: b.part, piece: this.open ? b.piece : null };
  }
  private setOver(s: Spot | null) {
    if (s?.part === this.over?.part && s?.piece === this.over?.piece) return;
    this.over = s; this.canvas.style.cursor = s ? 'pointer' : ''; this.hooks.hover(s);
  }

  // ---- drawing -------------------------------------------------------------------------
  private stop(name: string) { this.tweens.delete(name); }
  private tween(name: string, ms: number, delay: number, run: (k: number) => void, linear = false) {
    this.tweens.delete(name);
    if (this.still) { run(1); this.ask(); return; }
    this.tweens.set(name, { t: 0, delay, ms, run: linear ? run : (k) => run(smooth(k)) }); this.ask();
  }
  /** jump every running tween to its end, for when motion is switched off */
  finish() { for (const [n, t] of [...this.tweens]) { this.tweens.delete(n); t.run(1); } this.ask(); }
  private ask() { if (!this.frameId && this.visible && !this.lostNow) { this.then = 0; this.frameId = requestAnimationFrame((n) => this.draw(n)); } }
  private draw(now: number) {
    const dt = this.then ? Math.min(64, now - this.then) : 16; this.then = now;
    for (const [name, w] of [...this.tweens]) {
      w.t += dt;
      if (w.t < w.delay) continue;
      const k = Math.min(1, (w.t - w.delay) / w.ms);
      if (k >= 1) this.tweens.delete(name);
      w.run(k);
    }
    this.renderer.render(this.scene, this.camera);
    this.report();
    // calls to ask() made while this frame ran were ignored, so the next one is booked here
    this.frameId = this.tweens.size && this.visible ? requestAnimationFrame((n) => this.draw(n)) : 0;
  }
  /** where the middle of each open piece lands on the canvas, for its name label */
  private report() {
    const marks: Mark[] = [];
    if (this.open) for (const b of this.bits) {
      if (b.part !== this.open.id || !b.piece || !b.node.visible) continue;
      if (marks.some((m) => m.id === b.piece)) continue;
      const off = b.node.position.clone().sub(b.home), on = (v: Vector3) => { v.add(off).project(this.camera); return { x: ((v.x + 1) / 2) * this.width, y: ((1 - v.y) / 2) * this.height, z: v.z }; };
      const p = on(b.spot.clone()), { min, max } = b.box, c = [0, 1, 2, 3, 4, 5, 6, 7].map((n) => on(new Vector3(n & 1 ? max.x : min.x, n & 2 ? max.y : min.y, n & 4 ? max.z : min.z))), xs = c.map((q) => q.x), ys = c.map((q) => q.y);
      if (p.z < 1) marks.push({ id: b.piece, x: p.x, y: p.y, box: { l: Math.min(...xs), t: Math.min(...ys), r: Math.max(...xs), b: Math.max(...ys) } });
    }
    this.hooks.drawn(marks);
  }
}
