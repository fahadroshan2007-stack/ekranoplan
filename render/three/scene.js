// The drawing look: ink lines found from the shapes themselves, on linen, with air in the accent colour.
// Every frame is a pure function of its number. Words are not drawn here: each scene leaves named marks, and labels are laid over the picture.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Line2 } from 'three/addons/lines/Line2.js';
import { LineGeometry } from 'three/addons/lines/LineGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';

const INK = '#14252d', LINEN = '#c4d1d5', PALE = '#d6e0e3', AIR = '#ff5a1f', WATER = '#7d98a1', NIGHT = '#14252d', MOON = '#a9bcc3';
const FPS = 24, IDLE = 24, TURN = 3, SS = 2, S = 10.2, REST = -2.45, FLY = 2.2;            // S: pixels per metre in the home position, the same as the realistic shots
const srgb = (h) => new THREE.Color(h).convertLinearToSRGB();          // colours are written straight to the picture
const v3 = (x, y, z) => new THREE.Vector3(x, z, -y);                    // Blender axes to three.js axes
const at = (px, py, y = 0) => v3((px - 999) / S, y, (610 - py) / S);    // a place in the 1600 x 900 home picture
const rnd = (i) => { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
const lerp = (a, b, t) => a + (b - a) * t, clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), seg = (p, a, b) => clamp((p - a) / (b - a));
const ease = (t) => t * t * (3 - 2 * t), out = (t) => 1 - (1 - t) ** 3, rad = (d) => (d * Math.PI) / 180, many = (n, f) => Array.from({ length: n }, (_, i) => f(i));
// Idle loops are drawn 24 times a second and repeat every TURN seconds, so everything that sways or slides does it in whole steps per turn.
const W0 = (2 * Math.PI) / TURN, run = (t, rate, period) => (t * Math.sign(rate) * Math.max(1, Math.round((Math.abs(rate) * TURN) / period)) * period) / TURN;

const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.autoClear = false;
document.body.append(renderer.domElement);

// ---------------------------------------------------------------- the ink look
// pass 1: which way each surface faces, which part it is, how strongly it is filled and inked, and how far away it is
let nextId = 1;
const facts = (id, look) => new THREE.ShaderMaterial({
  uniforms: { id: { value: id }, look: { value: new THREE.Vector2(look.fill ?? 1, look.ink ?? 1) }, wipe: { value: look.wipe ?? 9 }, deep: { value: look.deep ?? 0 }, w: { value: look.w } }, side: THREE.DoubleSide, glslVersion: THREE.GLSL3,
  vertexShader: 'out vec3 n; out float d; void main(){ n = normalMatrix * normal; vec4 p = modelViewMatrix * vec4(position,1.); d = -p.z; gl_Position = projectionMatrix * p; }',
  fragmentShader: `uniform float id, wipe, w, deep; uniform vec2 look; in vec3 n; in float d; layout(location=0) out vec4 a; layout(location=1) out vec4 b;
    void main(){ vec3 m = normalize(n); if(!gl_FrontFacing) m = -m; float k = wipe > 1. ? 1. : smoothstep(1. - wipe * 1.12, 1. - wipe * 1.12 + .1, gl_FragCoord.x / w); a = vec4(m, d); b = vec4(id, 1., (look.x + deep) * smoothstep(.6, 1., k), look.y * k); }`,
});
// pass 2: paper, tone and ink
const paper = new THREE.ShaderMaterial({
  uniforms: { A: { value: null }, B: { value: null }, px: { value: new THREE.Vector2() }, ink: { value: srgb(INK) }, linen: { value: srgb(LINEN) }, body: { value: srgb(PALE) }, wide: { value: 1 } },
  vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }',
  fragmentShader: `
    uniform sampler2D A, B; uniform vec2 px; uniform vec3 ink, linen, body; uniform float wide; varying vec2 u;
    float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    float edge(vec2 r, out float outer){
      vec4 a = texture2D(A, u), b = texture2D(B, u); float e = 0.; outer = 0.;
      for (int i = 0; i < 4; i++) {
        vec2 o = (i == 0 ? vec2(1,0) : i == 1 ? vec2(0,1) : i == 2 ? vec2(.7,.7) : vec2(.7,-.7)) * r;
        vec4 a1 = texture2D(A, u + o), a2 = texture2D(A, u - o); vec4 b1 = texture2D(B, u + o), b2 = texture2D(B, u - o);
        float k = max(b.w, max(b1.w, b2.w));
        if (b1.y != b2.y) outer = max(outer, k);
        if (b1.y + b2.y < .5) continue;
        float bend = abs(a1.w + a2.w - 2. * a.w) / max(a.w, 1.);
        e = max(e, smoothstep(.0022, .006, bend) * b.y * k);
        e = max(e, smoothstep(.35, .75, 1. - dot(a1.xyz, a2.xyz)) * k);
        e = max(e, step(.5, abs(b1.x - b2.x)) * .8 * k);
      }
      return e;
    }
    void main(){
      vec4 a = texture2D(A, u), b = texture2D(B, u); vec2 q = floor(gl_FragCoord.xy / ${SS}.);
      vec3 c = linen;
      if (b.y > .5) {
        float light = clamp(dot(a.xyz, normalize(vec3(-.35, .8, .5))), -1., 1.);
        vec3 f = mix(body, vec3(1.), .10 + .30 * max(light, 0.)); f = mix(f, ink, .22 * (1. - smoothstep(-.45, .5, light)));
        c = mix(c, f, min(b.z, 1.)); c = mix(c, mix(ink, vec3(.45,.55,.60), .16 + .5 * smoothstep(.55, 1., light)), max(b.z - 1., 0.) * .86);
      }
      c += (hash(q) - .5) * .022 + (mod(q.x + q.y, 2.) - .5) * .012;
      float o; float e = edge(px * wide, o); float o2; edge(px * wide * 1.9, o2);
      c = mix(c, ink, max(e * .78, max(o, o2) * .95));
      gl_FragColor = vec4(c, 1.);
    }`,
});
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), paper); quad.frustumCulled = false;
const flat = new THREE.Scene(); flat.add(quad); const flatCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const world = new THREE.Scene(), over = new THREE.Scene();              // solids that get inked, and lines, water and air laid over them
let target, W = 1920, cam, marks = {}, palette, D = 320;
function sized(w, h) {
  if (target?.width === w && target.height === h) return; target?.dispose();
  target = new THREE.WebGLRenderTarget(w, h, { count: 2, type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
}
function empty(scene) {
  scene.traverse((o) => { if (o.userData.own) o.geometry?.dispose(); o.material?.dispose?.(); }); scene.clear();
}

// ---------------------------------------------------------------- camera
/** Same rules as the realistic shots: yaw 0 looks at the starboard side, 90 at the nose, and `spot` is where the target lands in the picture. */
function view({ to = [0, 0, 6], yaw = 0, tilt = 0, dist = 320, lens = 73.44, spot = [999, 548.8] } = {}) {
  D = dist; const a = rad(yaw), b = rad(tilt), f = (1600 * lens) / 36, n = 1;
  cam = new THREE.PerspectiveCamera(); cam.matrixAutoUpdate = true;
  cam.position.copy(v3(to[0] + dist * Math.sin(a) * Math.cos(b), to[1] - dist * Math.cos(a) * Math.cos(b), to[2] + dist * Math.sin(b)));
  if (tilt > 89) cam.up.copy(v3(0, 1, 0)); cam.lookAt(v3(...to)); cam.updateMatrixWorld(true);
  cam.projectionMatrix.makePerspective((-spot[0] * n) / f, ((1600 - spot[0]) * n) / f, (spot[1] * n) / f, (-(900 - spot[1]) * n) / f, n, 6000);
  cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); cam.updateProjectionMatrix = () => {};
}
const mark = (name, ...pts) => { marks[name] = pts.map((q) => { const v = q.clone().project(cam); return [+((v.x + 1) * 800).toFixed(1), +((1 - v.y) * 450).toFixed(1)]; }); };

// ---------------------------------------------------------------- things to draw
const models = {};
/** Put a craft in the scene with its nose at `at`. look: fill and ink strength, wipe (0 to 1, drawn in from the nose). parts: which to keep. */
function put(name, { nose, size = 1, pitch = 0, yaw = 0, roll = 0, look = {}, parts, turn } = {}) {
  const g = new THREE.Group(), m = models[name].clone(true), ids = new Map();
  if (name === 'km') m.position.copy(v3(-46, 0, 0));                    // its own zero point is 46 m behind the nose
  for (const o of [...m.children]) if (parts && !parts(o.name)) m.remove(o);
  m.traverse((o) => {
    if (!o.isMesh) return; let n = o; while (n.parent && n.parent !== m) n = n.parent;
    if (!ids.has(n.name)) ids.set(n.name, nextId++); o.material = facts(ids.get(n.name), { ...look, deep: /glass|dark|holes|panes|ribs|lids/.test(n.name) ? 1 : 0, w: W * SS });
  });
  turn?.(m); g.add(m); g.position.copy(nose); g.rotation.order = 'YZX'; g.rotation.set(rad(roll), rad(yaw), rad(pitch)); g.scale.setScalar(size); world.add(g); return g;
}
/** The KM exactly where it sits in the realistic home picture. */
const home = (keel, o = {}) => { const g = put('km', { nose: v3(46, 0, keel), ...o }); return g; };
function solid(geometry, look = {}, id = nextId++) { const m = new THREE.Mesh(geometry, facts(id, { ...look, w: W * SS })); m.userData.own = true; world.add(m); return m; }
/** A flat outline from a path (M, C, L, Z only), given depth. Path units become metres times `size`. */
function cut(path, depth, size = 1) {
  const s = new THREE.Shape(), n = path.match(/[MCLZ]|-?[\d.]+/g); let c = ''; const num = () => +n.shift() * size;
  while (n.length) { if (/[MCLZ]/.test(n[0])) c = n.shift(); if (c === 'M') s.moveTo(num(), num()); else if (c === 'L') s.lineTo(num(), num()); else if (c === 'C') s.bezierCurveTo(num(), num(), num(), num(), num(), num()); }
  const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: false, curveSegments: 40 }); g.translate(0, 0, -depth / 2); return g;
}
const FOIL = 'M46 0 C44 8 20 12 -4 9 C-24 6 -40 2 -46 0 C-30 -2 10 -4 34 -3.4 C42 -3 46 -2 46 0 Z';      // front edge to the right

// ---------------------------------------------------------------- lines, water, air
const put2 = (o, front, z = 0) => { o.renderOrder = z; o.frustumCulled = false; if (o.material) o.material.depthTest = !front; o.userData.own = true; over.add(o); return o; };
/** An ink line. w is in pixels of a 1600-wide picture; dash is in metres. */
function stroke(pts, { c = palette.ink, w = 1.6, a = 1, dash, gap, slide = 0, front = false, z = 2 } = {}) {
  if (a <= 0 || pts.length < 2) return; const g = new LineGeometry(); g.setPositions(pts.flatMap((q) => [q.x, q.y, q.z]));
  const m = new LineMaterial({ color: srgb(c), linewidth: (w * W * SS) / 1600, transparent: true, opacity: a, depthWrite: false, dashed: !!dash, dashSize: dash ?? 1, gapSize: gap ?? dash ?? 1, dashOffset: slide });
  m.resolution.set(W * SS, (W * SS * 9) / 16); const l = new Line2(g, m); l.computeLineDistances(); return put2(l, front, z);
}
const plain = (c, a) => new THREE.MeshBasicMaterial({ color: srgb(c), transparent: true, opacity: a, depthWrite: false, side: THREE.DoubleSide });
function tube(pts, r, { c = AIR, a = 1, front = false, z = 3 } = {}) {
  if (a > 0) put2(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), pts.length * 5, r, 8), plain(c, a)), front, z);
}
/** A solid arrow in space. */
function arrow(from, to, r, { c = palette.ink, a = 1, front = false } = {}) {
  const d = to.clone().sub(from), l = d.length(); if (a <= 0 || l < r * 3) return; const u = d.clone().normalize(), head = Math.min(l * 0.55, r * 7), q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), u);
  for (const [g, m] of [[new THREE.CylinderGeometry(r, r, l - head, 10), (l - head) / 2], [new THREE.ConeGeometry(r * 2.9, head, 18), l - head / 2]]) { const o = put2(new THREE.Mesh(g, plain(c, a)), front, 4); o.quaternion.copy(q); o.position.copy(from).addScaledVector(u, m); }
}
/** Air packed under a wing: a coloured block, strongest against the metal and fading towards its ends. */
function cushion(x0, x1, y0, y1, z0, z1, a, front = false) {
  if (a <= 0 || z1 <= z0) return; const g = new THREE.BoxGeometry(1, 1, 1);
  const m = new THREE.ShaderMaterial({
    uniforms: { c: { value: srgb(AIR) }, a: { value: a } }, transparent: true, depthWrite: false, side: THREE.FrontSide,
    vertexShader: 'varying vec3 q; void main(){ q = position + .5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: 'uniform vec3 c; uniform float a; varying vec3 q; void main(){ gl_FragColor = vec4(c, a * mix(.30, .88, q.y) * smoothstep(0., .10, q.x) * smoothstep(1., .94, q.x)); }',
  });
  const o = put2(new THREE.Mesh(g, m), front, 1); o.scale.set(x1 - x0, z1 - z0, Math.abs(y1 - y0)); o.position.copy(v3((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2));
}
const wave = (x, t, a) => a * (Math.sin(x * 0.115 + t * W0) * 0.6 + Math.sin(x * 0.29 - t * W0 + 1.7) * 0.28 + Math.sin(x * 0.61 + t * 2 * W0) * 0.12);
/** Side view of the water: the surface as one ink line, short strokes below it, and a thin wash over whatever is under water. z is its height in metres. */
function water(t, { z = 0, amp = 0.12, wash = 0.34, c = WATER, line = 1.8, hatch = 0.34, flow = 0.6 } = {}) {
  const xs = many(401, (i) => -300 + i * 1.35), top = xs.map((x) => z + wave(x, t, amp));
  const pos = [], idx = []; xs.forEach((x, i) => { for (const h of [top[i], -95]) { const q = v3(x, -60, h * ((D - 60) / D) + 6 * (60 / D)); pos.push(q.x, q.y, q.z); } if (i) idx.push(2 * i - 2, 2 * i - 1, 2 * i, 2 * i, 2 * i - 1, 2 * i + 1); });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); put2(new THREE.Mesh(g, plain(c, wash)), true, 5);
  stroke(xs.map((x, i) => v3(x, 0, top[i])), { w: line, front: true, z: 6 });
  for (let i = 0; i < 7; i++) { const d = 1.4 + i * i * 0.36; stroke(xs.map((x) => v3(x, 0, z - d + wave(x * 0.8 + i * 9, t + i, 0.12 + i * 0.04))), { w: 1.1, a: hatch, dash: 3.6 - i * 0.3, gap: 1.6 + i * 0.95, slide: run(t, -flow, 5.2 + i * 0.65) + i * 3, z: 1 }); }
}
/** Water as a plane seen from an angle: broken strokes running across the view. */
function plane(t, { x = [-90, 60], y = [-60, 60], step = 3, a = 0.42, amp = 0.15, z = 0, c } = {}) {
  let k = 0; for (let v = x[0]; v <= x[1]; v += step) { k++; const o = rnd(k) * 9, on = 2 + 4 * rnd(k * 7), off = 2 + 5 * rnd(k * 5); stroke(many(41, (i) => { const w = lerp(y[0], y[1], i / 40); return v3(v + wave(w + o * 5, t, 0.5), w, z + wave(w * 1.3 + o, t, amp)); }), { w: 1.1, a: a * (0.5 + 0.5 * rnd(k * 3.1)), c, dash: on, gap: off, slide: o + run(t, -1, on + off), z: 0 }); }
}
/** Spray in ink: drops and short flicks, thrown up from (x, z) backwards. */
function spray(x, z, long, high, n, seed, a, y = -20) {
  if (a <= 0) return; const dots = [], c = new THREE.CircleGeometry(1, 10);
  for (let i = 0; i < n; i++) {
    const u = rnd(i * 1.7 + seed), h = rnd(i * 3.3 + seed) ** 1.5, r = 0.05 + 0.24 * rnd(i * 5.1 + seed) ** 3, q = v3(x - u * long, y, z + high * h * Math.sin(Math.PI * Math.min(1, u * 1.15 + 0.12)));
    if (i % 4 === 0) stroke([q, q.clone().add(new THREE.Vector3(-0.5 - 1.6 * rnd(i), 0.6 * (0.7 - u), 0))], { w: 1.3, a: 0.8 * a, front: true, z: 7 }); else dots.push([q, r]);
  }
  for (const [rim, col] of [[0.06, palette.ink], [0, '#f3f7f7']]) { const m = new THREE.InstancedMesh(c, plain(col, a), dots.length), o = new THREE.Object3D(); dots.forEach(([q, r], i) => { o.position.copy(q); o.quaternion.copy(cam.quaternion); o.scale.setScalar(r + rim); o.updateMatrix(); m.setMatrixAt(i, o.matrix); }); put2(m, true, rim ? 7 : 8); }
}
const flow = (pts, t, a, w = 4, c = AIR, k = 1) => { const q = new THREE.CatmullRomCurve3(pts).getPoints(60); stroke(q, { c, w, a, dash: 5, gap: 1.7, slide: run(t, -11 * k, 6.7), z: 3 }); };

// ---------------------------------------------------------------- the drawings
const shade = (k) => { const m = (a, b) => '#' + new THREE.Color(a).lerp(new THREE.Color(b), k).getHexString(); palette = { ink: m(INK, MOON), linen: m(LINEN, NIGHT), body: m(PALE, '#1d3038') }; };
const dark = { sea: '#101f26' };
const WINGS = /wing|flap|float|stab|elev|engine|nozzle|fan|cruise|pylon|intake|cover|plug|front|stub|pod/;
const bare = (n) => !WINGS.test(n);

/** The wing from behind and a little to port, high in free air (k = 0) or just above the water (k = 1). */
function tips(k, a, t, close) {
  view({ to: [0, 0, lerp(2, 3.2, k)], yaw: -107, tilt: lerp(12, 15, k), dist: lerp(168, 150, close), lens: 50, spot: [985, lerp(330, 380, k)] });
  const h = lerp(1.5, 2.6, k), sea = lerp(-46, 0, k), half = 18.8;
  plane(t, { x: [-70, 130], y: [-90, 90], step: 3.6, z: sea, a: 0.5 });
  // a short, broad wing with plates at its ends, as one solid
  const w = new THREE.Group(); world.add(w); const g = cut(FOIL, half * 2, 17.6 / 92); const m = solid(g); world.remove(m); w.add(m); w.position.copy(v3(0, 0, h + 0.6));
  if (k > 0) cushion(-8.2, 8.2, -half, half, sea + 0.05, h, k * 0.72);
  for (const s of [-1, 1]) {
    const wide = lerp(5.2, 7.6, k), tall = lerp(5.2, 1.75, k), drift = lerp(1.0, 8, k), long = 64, pts = many(200, (i) => { const u = i / 199, th = u * 26 - t * 2 * W0, r = 0.10 + 0.9 * u ** 0.6; return v3(-6 - u * long, s * (half + 0.4 + drift * u + Math.sin(th) * wide * r * 0.62), Math.max(sea + 0.3, h + 0.5 + lerp(0, -0.6, k) * u + Math.cos(th) * tall * r * 0.62)); });
    tube(pts.slice(0, Math.max(3, Math.round(200 * a))), lerp(0.24, 0.13, k), { a: lerp(1, 0.75, k) });
    if (k < 1) for (const x of [-4, 1.5, 6]) { const q = many(16, (i) => { const th = (i / 15) * 4.4 * a; return v3(x - i * 0.12, s * (half - 3.6 + (i < 5 ? i * 0.85 : 3.6 + 2.4 * Math.sin((i - 4) * 0.42 * a))), h - 1.6 + (i < 5 ? 0 : 2.6 * (1 - Math.cos((i - 4) * 0.36 * a)))); }); tube(q, 0.12, { a: (1 - k) * a }); }
  }
  for (const y of [-12, -4, 4, 12]) arrow(v3(0, y, h + 2.4), v3(0, y, h + 2.4 + lerp(4.2, 10.5, k)), 0.26, { c: AIR });
  mark('lift', v3(0, -12, h + 2.4 + lerp(4.2, 10.5, k))); mark('tip', v3(-18, -half - lerp(5, 12, k), h + lerp(5, 3, k)));
}
/** The Orlyonok from ahead and starboard. Water or beach at zero. */
const orl = (o) => put('orlyonok', { nose: v3(29, 0, 0), ...o });
const ORLVIEW = { to: [0, 0, 6], yaw: 24, tilt: 7, dist: 190, lens: 55, spot: [1000, 520] };
/** Side-on, so it stands where the KM stood, then the camera walks round to the front quarter. */
const orlView = (e) => view({ to: [0, 0, 6], yaw: lerp(0, 38, e), tilt: lerp(0, 9, e), dist: lerp(320, 150, e), lens: lerp(94, 46, e), spot: [lerp(1010, 985, e), lerp(532, 500, e)] });
/** A drawing sheet with a craft from the side and from above, both at `u` pixels per metre. Every squared line is one metre. */
function sheet(name, long, span, u, p, { up = 0, ground = 352, middle = 612, right = 1512, t = 0, side = [], top = [] } = {}) {
  view(); const s = u / S, x1 = right, x0 = right - long * u, grid = seg(p, 0, 0.15);
  for (let m = -1; m <= long + 1.01; m++) stroke([at(x1 - m * u, 96, -30), at(x1 - m * u, 868, -30)], { w: m % 5 ? 0.7 : 1.1, a: (m % 5 ? 0.13 : 0.26) * grid, z: 0 });
  for (let y = 0, k = 0; y < 772; y += u, k++) stroke([at(x0 - u, 96 + y, -30), at(x1 + u, 96 + y, -30)], { w: 0.7, a: 0.13 * grid, z: 0 });
  const a = seg(p, 0.05, 0.55), b = seg(p, 0.40, 0.95);
  if (a > 0) put(name, { nose: at(x1, ground - up * u), size: s, look: { wipe: a < 1 ? a : 9 } });
  if (b > 0) put(name, { nose: at(x1, middle), size: s, roll: 90, look: { wipe: b < 1 ? b : 9 } });
  stroke([at(x0 - u, ground), at(x1 + u, ground)], { w: 1.6, a: grid, z: 1 });
  if (p > 0.5) put('person', { nose: at(x0 - 0.3 * u, ground), size: s, yaw: 90, look: { fill: seg(p, 0.5, 0.7), ink: seg(p, 0.5, 0.7) } });
  // the resting loop: exhaust or slipstream in moving dashes, there only once the drawing is done. Points are [metres aft of the nose, metres up (side) or across (top)]
  const air = seg(p, 0.85, 1), jet = (row, k) => (pts) => stroke(new THREE.CatmullRomCurve3(pts.map(([m, q]) => at(x1 - m * u, row - k * q * u))).getPoints(40), { c: AIR, w: 3, a: air, dash: 1.6, gap: 0.9, slide: run(t, -9, 2.5), front: true, z: 3 });
  side.forEach(jet(ground - up * u, 1)); top.forEach(jet(middle, 1));
  mark('long', at(x0, ground), at(x1, ground)); mark('span', at(x0, middle - (span * u) / 2), at(x0, middle + (span * u) / 2)); mark('person', at(x0 - 0.3 * u, ground - 1.9 * u));
}
/** The three test craft in line on one waterline, all at the same scale. right: where the last bow is. */
const LINE = [['sm1', 46, 20.0, 0.32], ['sm2', 22, 20.0, 0.32], ['sm5', 0, 18.0, 0.36]];
function lineup(u, right, look = {}) {
  for (const [n, m, long, deep] of LINE) { put(n, { nose: at(right - m * u, 610 + deep * u), size: u / S, look }); mark(n, at(right - (m + long) * u, 610), at(right - m * u, 610)); }
}
const lunHull = (o) => put('lun', { nose: v3(36.9, 0, 0), ...o });

const SHOTS = {
  // ---- the maker
  '3.1': [45, (p, t) => {
    view({ to: [0, 0, 1], yaw: lerp(8, 20, ease(p)), tilt: lerp(2.5, 5, ease(p)), dist: 74, lens: 62, spot: [1010, 560] });
    const e = ease(p), lift = lerp(-1.75, 0.15, e);
    put('raketa', { nose: v3(13.5, 0, lift - 0.75), pitch: 1.6 * Math.sin(Math.PI * e) + 0.5 });
    plane(t * 3, { x: [-60, 40], y: [-45, 60], step: 1.5, a: 0.5, amp: 0.07 }); hull(lift, e, t);
    for (const x of [7.6, -8]) arrow(v3(x, -3.4, -0.2), v3(x, -3.4, lerp(0.3, 2.5, e)), 0.085, { c: AIR, a: e, front: true });
    mark('clear', v3(3, -2.6, 0.02), v3(3, -2.6, lift + 1.05)); mark('foil', v3(7.6, -2.6, lift - 0.4));
  }],
  '3.2': [55, (p, t) => {
    const e = ease(seg(p, 0, 0.45)), v = seg(p, 0.35, 1), b = seg(p, 0.55, 1);
    view({ to: [0, 0, 0], yaw: 16, tilt: 12, dist: lerp(60, 13, e), lens: 60, spot: [1000, 500] }); foil(e); plane(t, { x: [-40, 30], y: [-20, 24], step: 0.7, z: lerp(0.5, 3.1, e), a: 0.45, amp: 0.04 });
    for (let i = 0; i < 5; i++) { const y = -1.55 + i * 0.75; flow([v3(4, y, 0.25), v3(1.6, y, 0.33), v3(0.5, y, 0.62), v3(-1, y, 0.44), v3(-4.5, y, 0.1)], t, 0.42 * e, 2.2, INK, 0.2); }
    for (let i = 0; i < 420 * b; i++) {                                 // vapour starts behind the front edge and spreads back as the speed climbs
      const u = ((rnd(i * 1.7) + t / TURN) % 1) ** 0.8 * (0.35 + 0.65 * b), x = 0.62 - u * 3.0, y = -1.5 + 3.0 * rnd(i * 4.3), r = (0.02 + 0.10 * rnd(i * 3.1) ** 2) * (0.5 + u), on = x > -1.25 ? foilTop(x) : foilTop(-1.25) - 0.05;
      const m = new THREE.Mesh(BUBBLE, facts(5000 + i, { w: W * SS })); m.scale.setScalar(r); m.position.copy(v3(x, y, on + r + rnd(i * 5.9) ** 2 * 0.42 * (0.2 + u))); world.add(m);
    }
    mark('boil', v3(-0.9, -1.5, 0.95)); marks.speed = [[Math.round(lerp(20, 66, v)), 0]];
  }],
  '3.3': [40, (p, t) => {
    const e = ease(p); view({ to: [0, 0, 0], yaw: lerp(16, 26, e), tilt: lerp(12, 9, e), dist: 13, lens: 60, spot: [1000, lerp(500, 470, e)] });
    foil(1, lerp(1, 2.6, e)); const z = lerp(3.1, -0.85, e); plane(t, { x: [-14, 9], y: [-9, 16], step: 0.42, z, a: 0.55, amp: 0.035 });
    const a = seg(p, 0.6, 1); if (a > 0) cushion(-1.35, 1.3, -1.5 * 2.6, 1.5 * 2.6, z + 0.02, 0.02, a * 0.75);
    for (let i = 0; i < 5; i++) { const y = -3.4 + i * 1.7; flow([v3(4.6, y, 0.3), v3(1.9, y, 0.42), v3(0.5, y, 0.78), v3(-1.2, y, 0.55), v3(-4.6, y, 0.2)], t, a * 0.9, 3.4, AIR, 0.3); }
    mark('wing', v3(0.2, -3.9, 0.3)); mark('water', v3(2.4, -3.9, z));
  }],
  // ---- the idea
  '4.1': [50, (p, t) => tips(0, 0.12 + 0.88 * ease(p), t, ease(p))],
  '4.2': [80, (p, t) => tips(ease(p), 1, t + 50 / FPS, 1)],
  '4.3': [50, (p, t) => {
    const e = ease(p), c = Math.exp(lerp(0, Math.log(17.6), e)), s = lerp(62, 40, e) / S;     // s: picture metres per real metre
    view({ to: [0, 0, 6], yaw: 12, tilt: 6, dist: 320, lens: 73.44, spot: [999, 548.8] });
    const long = c * s, h = long * 0.30, x1 = 36, m = solid(cut(FOIL, lerp(8, 26, e), long / 92)); m.position.copy(v3(x1 - long / 2, 0, h + long * 0.035));
    plane(t, { x: [-90, 90], y: [-60, 90], step: 2.8, a: 0.5 }); cushion(x1 - long * 0.96, x1 - long * 0.03, -lerp(4, 13, e), lerp(4, 13, e), 0.03, h, 0.8);
    put('person', { nose: v3(-34, -6, 0), size: s, yaw: -70 }); const f = -lerp(4, 13, e);
    mark('chord', v3(x1 - long, f, h + long * 0.17), v3(x1, f, h + long * 0.17)); mark('height', v3(x1 + 1.6, f, 0), v3(x1 + 1.6, f, h)); marks.metres = [[+c.toFixed(1), 0]]; mark('person', v3(-34, -6, 1.9 * s));
  }],
  // ---- the build
  '5.1a': [30, (p, t) => sheet('sm1', 20.0, 10.3, 45, p, { t, side: [[[15.2, 2.2], [19.6, 2.2]]], top: [[[15.2, 0], [19.6, 0]]] })],     // the one jet behind the cockpits
  '5.1b': [30, (p, t) => sheet('sm2', 20.0, 11.5, 45, p, { t, middle: 616, side: [[[4.6, 0.72], [6.6, 0.66], [8.4, 0.3], [13, 0.22]]],     // the nose jet blows under the wing
    top: [-1, 1].map((k) => [[4.6, 0.5 * k], [6.6, 1.3 * k], [9, 2.3 * k], [13, 2.7 * k]]) })],
  '5.1c': [30, (p, t) => sheet('sm5', 18.0, 9.5, 45, p, { t, side: [[[5.4, 1.22], [6.8, 0.75], [8.4, 0.35], [10.6, 0.25]], [[13.7, 1.12], [17.9, 1.12]]],     // front nozzles under the wing, cruise jets aft
    top: [-1, 1].flatMap((k) => [[[5.4, 0.62 * k], [7, 1.5 * k], [10.4, 2.0 * k]], [[13.7, 0.62 * k], [17.9, 0.7 * k]]]) })],
  '5.1d': [35, (p, t) => {                                               // from the last sheet out to all three
    view(); const u = Math.exp(lerp(Math.log(45), Math.log(21.1), ease(seg(p, 0, 0.6)))), x = lerp(1512, 1526, seg(p, 0, 0.6)); lineup(u, x, { fill: 1 }); water(t, { amp: 0.08 }); put('person', { nose: at(x - 69.5 * u, 610 - 0.1 * u), size: u / S, yaw: 90 });
  }],
  '5.2': [60, (p, t) => {                                                // farther out, until the KM fits beside them
    view(); const e = ease(seg(p, 0, 0.6)), u = Math.exp(lerp(Math.log(21.1), Math.log(8.73), e)), x = 60 + 169.5 * u,      // the left end stays put, so the row always fills the picture
      d = seg(p, 0.35, 0.95);
    lineup(u, x - 100 * u); put('person', { nose: at(x - 169.5 * u, 610 - 0.1 * u), size: u / S, yaw: 90 }); if (d > 0) put('km', { nose: at(x, 610 - REST * u), size: u / S, look: { wipe: d < 1 ? d : 9 } }); water(t, { amp: 0.09 });
    mark('km', at(x - 92 * u, 610), at(x, 610)); mark('top', at(x - 80 * u, 610 - 20 * u));
  }],
  '5.3': [70, (p, t) => {
    const n = ease(seg(p, 0, 0.35)), e = ease(seg(p, 0.05, 0.5)); shade(n);
    // starts where 5.2 ended, then the tug comes into the picture ahead of the bow. World units are metres here
    const u = lerp(8.73, 6.8, e), bow = lerp(1540, 1176, e); view({ dist: (320 * S) / u, spot: [bow - 46 * u, 610 - 6 * u] });
    const bare_ = seg(p, 0, 0.16); home(REST, { parts: bare }); if (bare_ < 1) home(REST, { parts: (k) => !bare(k), look: { fill: 1 - bare_, ink: 1 - bare_ } });
    const row = 1 - seg(p, 0, 0.12); if (row > 0) for (const [k, m, , deep] of LINE) put(k, { nose: v3(-54 - m, 0, -deep), look: { fill: row, ink: row } });
    const xs = [42, 38, 31, 20, 2, -20, -30, -38, -44, -46], top = [3.6, 8.8, 10.6, 10.2, 10.4, 10.0, 13, 17.6, 17.6, 4], cov = seg(p, 0.12, 0.42);
    if (cov > 0) { const g = tarp(xs, top, REST); g.translate(0, lerp(9, 0, ease(cov)), 0); solid(g, { fill: cov, ink: cov }); }
    const stern = lerp(140, 70, ease(seg(p, 0.12, 0.62))), bob = 0.10 * Math.sin(t * W0);
    put('tug', { nose: v3(stern + 28, 0, bob), pitch: 0.5 * Math.sin(t * W0 + 1) });
    const hook = v3(stern + 6.5, 0, 2.7 + bob), nose = v3(44.4, 0, 1.6);  // the line sags with its own weight and dips into the river
    stroke(many(40, (i) => { const k = i / 39, q = nose.clone().lerp(hook, k); q.y -= 1.5 * 4 * k * (1 - k); return q; }), { c: n > 0.5 ? MOON : INK, w: 2.4, front: true, z: 9 });
    if (n > 0) { bank(n, t * 14); const lit = (x, z, w, h) => { const l = put2(new THREE.Mesh(new THREE.PlaneGeometry(w, h), plain('#f0dc9a', n)), true, 9); l.position.copy(v3(stern + 28 - x, -4, z + bob)); };
      for (const x of [8.7, 9.9, 11.1]) lit(x, 5.65, 0.7, 0.75); for (const x of [9.35, 11.55, 13.75, 15.95]) lit(x, 2.95, 0.55, 0.55); lit(13.3, 11.2, 0.34, 0.34);
      for (let i = 0; i < 9; i++) { const k = ((i / 9) + t / TURN) % 1, m = put2(new THREE.Mesh(new THREE.CircleGeometry(0.7 + 2.6 * k, 24), plain('#5d717a', n * 0.26 * (1 - k))), false, 1); m.position.copy(v3(stern + 12.6 - 26 * k, 3, 8.2 + 6.5 * k ** 0.7)); } }
    water(t, { amp: 0.07, c: '#' + new THREE.Color(WATER).lerp(new THREE.Color(dark.sea), n).getHexString(), /* darkens with the sky */ wash: lerp(0.34, 0.8, n), flow: 7 });
    for (const [x, l, h] of [[stern + 27, 15, 0.55], [44, 22, 0.35]]) for (let j = 0; j < 3; j++) stroke(many(30, (i) => { const k = i / 29; return v3(x - l * k, -8, 0.15 + h * (1 - k) * Math.abs(Math.sin(k * 9 + j - t * W0 * 2)) - j * 0.28); }), { w: 1.6, a: 0.7 - 0.18 * j, c: palette.ink, front: true, z: 9 });
    mark('cover', v3(0, 0, 11)); mark('tug', v3(stern + 14, 0, 12)); mark('line', v3(stern - 6, 0, 1));
  }],
  // ---- the fall
  '8.1': [30, (p) => { view(); const e = ease(seg(p, 0, 0.45)); home(FLY, { look: { fill: 1 - e * 0.85, ink: 1 - e * 0.72 } }); water(0, { amp: 0, hatch: 0.34 * (1 - e * 0.6) }); marks.box = [[lerp(1240, 600, e), lerp(730, 300, e)], [lerp(0.42, 1.62, e), seg(p, 0.5, 0.95) * 2]]; }],
  '8.2': [1, () => { view(); water(0, { amp: 0 }); }],
  // ---- the successors
  '9.1': [40, (p, t) => {
    const e = ease(seg(p, 0, 0.6)), o = ease(seg(p, 0.5, 0.9)); orlView(e);
    orl({ parts: (n) => !n.startsWith('nose') }).position.copy(v3(29, 0, lerp(-2.0, 1.35, e)));
    const nose = orl({ parts: (n) => n.startsWith('nose') }); nose.children[0].position.set(11.5, 0, -2.0); nose.position.copy(v3(17.5, -2.0, lerp(-2.0, 1.35, e))); nose.rotation.y = rad(-95 * o);     // hinged on the starboard side
    if (e > 0) { for (const [x, y] of [[15, -1.2], [15, 1.2], [-1, -2.2], [-1, 2.2], [-4, -2.2], [-4, 2.2]]) { const w = solid(new THREE.CylinderGeometry(0.85, 0.85, 0.5, 28), { ink: e, fill: e }); w.rotation.x = Math.PI / 2; w.position.copy(v3(x, y, lerp(-1.2, 0.85, e))); } }
    if (o > 0) { const r = solid(new THREE.BoxGeometry(lerp(0.2, 6.2, o), 0.14, 2.6)); r.position.copy(v3(17.5 + 2.9 * o, 0, 1.2)); r.rotation.z = rad(-20); }
    if (e < 1) water(t, { amp: 0.1, wash: 0.34 * (1 - e), hatch: 0.34 * (1 - e), line: 1.8 });
    if (e > 0.3) { const k = seg(e, 0.3, 1); shore(k, t); if (o > 0.9) { put('person', { nose: v3(25.5, -1.4, 0), yaw: 80 }); put('person', { nose: v3(28, 1.0, 0), yaw: 40 }); put('person', { nose: v3(31, -3.4, 0), yaw: 10 }); } }
    mark('long', v3(-29, -16, 0), v3(29, -16, 0)); mark('nose', v3(24, 6, 6));
  }],
  '9.2': [50, (p, t) => {
    const b = seg(p, 0.35, 1), e = ease(b), up = Math.sin(p * 9) * 0.4; view({ ...ORLVIEW, yaw: 14, tilt: 4, dist: 170, lens: 50, spot: [980, 540] });
    const front = orl({ parts: (n) => !/tail|engine|props/.test(n), pitch: 6.5 * e }); front.position.copy(v3(29 + 5 * e, 0, up - 1.2 + 4.2 * e));
    const back = orl({ parts: (n) => /tail|engine|props/.test(n), pitch: 0 }), q = new THREE.Vector3(-46, 4, 0); back.children[0].position.copy(q).negate(); back.position.copy(v3(-17 - 17 * e, 0, up + 2.8 - 4.4 * b ** 1.5)); back.rotation.z = rad(26 * e); back.rotation.x = rad(-24 * e);
    rough(t, 1.15); if (b > 0) for (const y of [-1.7, -1.2, 1.2, 1.7]) flow([v3(27, y, 6.6 + up), v3(20, y * 2.4, 4.6 + up), v3(8, y * 3, 2.4), v3(-8, y * 3.2, 1.2), v3(-20, y * 3.4, 0.9)], t, b, 4.5, AIR, 1.4);
    spray(-8, 0.4, 26, 6.5, 260, 12, b * 0.9, -4); spray(-30, 0, 12, 7, 160, 31, Math.sin(Math.PI * seg(p, 0.3, 0.9)), -3); mark('tail', v3(-34, -8, 16 - 9 * b)); mark('jets', v3(26, -3, 9 + 3 * e));
  }],
  '9.3': [50, (p, t) => {                                                // drawn from the side, then the camera walks round to the front quarter
    const w = seg(p, 0, 0.45), e = ease(seg(p, 0.4, 1)); view({ to: [0, 0, 6], yaw: lerp(0, 40, e), tilt: lerp(0, 10, e), dist: lerp(300, 165, e), lens: lerp(82, 44, e), spot: [lerp(1010, 1000, e), lerp(540, 500, e)] });
    lunHull({ look: { wipe: w < 1 ? w : 9 } }).position.copy(v3(36.9, 0, -1.7 + 0.06 * Math.sin(t * W0)));
    const k = 1 - seg(e, 0, 0.25); if (k > 0) water(t, { amp: 0.09, wash: 0.34 * k, hatch: 0.34 * k, line: 1.8 * k }); if (e > 0) plane(t, { x: [-120, 90], y: [-80, 130], step: 3, a: 0.5 * seg(e, 0, 0.25), amp: 0.12 });
    mark('long', v3(-36.9, -24, 0), v3(36.9, -24, 0));
  }],
  // ---- the legacy
  '10.1': [30, (p, t) => sheet('x112', 7.62, 4.27, 108, p, { ground: 392, middle: 652, right: 1500, t,           // the spinning propeller, edge on, and its slipstream
    side: [[[-0.14, 0.38], [-0.14, 1.62]], [[0.1, 1.58], [2, 1.66], [4.4, 1.62]], [[0.1, 0.42], [2, 0.16], [4.4, 0.14]]],
    top: [[[-0.14, -0.62], [-0.14, 0.62]], ...[-1, 1].map((k) => [[0.1, 0.56 * k], [2, 0.66 * k], [4.4, 0.62 * k]])] })],
  '10.2': [55, (p, t) => {                                               // starts close on the craft and pulls back as it flies, so nothing has to be enlarged
    view(); const e = ease(seg(p, 0.1, 1)), u = Math.exp(lerp(Math.log(34), Math.log(930 / 596), ease(seg(p, 0.05, 0.8)))), gone = 596 * e, x = lerp(1190, 1480, ease(seg(p, 0.2, 1))), x0 = x - gone * u;
    const high = (m) => { const f = m / 596; return 10 * Math.sin((clamp(f * 5) * Math.PI) / 2) * Math.cos((clamp((f - 0.85) / 0.15) * Math.PI) / 2); };
    const track = many(90, (i) => at(x0 + (gone * u * i) / 89, 610 - high((gone * i) / 89) * u - 2)), live = seg(p, 0.8, 1);      // at rest, dashes run along the track and the water swells a little
    stroke(track, { c: AIR, w: 4, front: true, z: 9 }); stroke(track, { c: palette.linen, w: 1.8, a: live, dash: 3, gap: 4, slide: run(t, -9, 7), front: true, z: 10 }); water(t, { amp: lerp(0.03, 0.35, live) });
    put('viceroy', { nose: at(x + 17.5 * u * 0.5, 610 - (high(gone) + 0.2) * u), size: u / S, yaw: -10 * (1 - e) });
    const a = seg(p, 0.7, 0.9); if (a > 0) put('km', { nose: at(x0 + 92 * u, 500), size: u / S, look: { ink: a, fill: a } });
    mark('track', at(x0, 610), at(x, 610)); mark('km', at(x0 + 92 * u, 500)); mark('viceroy', at(x, 610 - high(gone) * u));
  }],
  '10.3': [20, (p, t) => { view(); const e = ease(p); home(FLY, { look: { wipe: e < 1 ? e : 9 } }); water(t * 2, { amp: 0.09 + 2.4 * Math.sin(Math.PI * p) ** 2 }); }],
  // ---- plates for the changes of look: the same craft, on paper
  'paper-rest': [1, () => { view(); home(REST); water(0); }],
  'paper-fly': [1, () => { view(); home(FLY); water(0); }],
  'paper-top': [1, () => { view({ to: [0, 0, 0], yaw: 0, tilt: 90, dist: (1600 * 100) / 36 / S, lens: 100, spot: [999, 500] }); home(REST); mark('nose', v3(46, 0, 2)); mark('tail', v3(-46, 0, 2)); }],
};

// ---------------------------------------------------------------- pieces used by one or two drawings
const BUBBLE = new THREE.SphereGeometry(1, 18, 12), CHORD = 2.8;
function foil(ink = 1, wide = 1) { const m = solid(cut(FOIL, 3 * wide, CHORD / 92), { ink }); m.position.copy(v3(0, 0, 0)); }
/** height of the foil's upper face, close enough to sit bubbles on */
const foilTop = (x) => { const u = (x / CHORD) * 92; return ((u > 0 ? 10.4 * Math.sqrt(Math.max(0, 1 - (u / 46) ** 4)) : 9.6 * (1 + u / 46) ** 0.95) * CHORD) / 92; };
/** white water where a hull or its struts cut the surface */
function hull(lift, e, t) {
  const calm = 1 - 0.75 * e; for (const s of [-1, 1]) for (let j = 0; j < 4; j++) stroke(many(50, (i) => { const u = i / 49; return v3(lerp(11 - 3 * e, -30, u), s * (0.5 + j * 0.5 + u * (5 + j * 2.2) * lerp(1, 0.55, e)), 0.05 + wave(u * 60 + j * 5, t * 6, 0.12 * calm)); }), { w: 1.8, a: 0.75 * calm + 0.15, dash: 1.1 + j * 0.3, gap: 0.5 + j * 0.2, slide: run(t, -12, 1.6 + j * 0.5) + j });
}
/** cloth thrown over a hull: a peaked section at each station, sagging a little between supports */
function tarp(xs, top, base) {
  const pos = [], idx = [], n = 60, m = 15, at1 = (a, u) => { const f = u * (a.length - 1), i = Math.min(a.length - 2, Math.floor(f)); return lerp(a[i], a[i + 1], f - i); };
  for (let i = 0; i <= n; i++) { const u = i / n, x = at1(xs, u), h = base + at1(top, u) - 0.22 * Math.abs(Math.sin(u * Math.PI * 15)), low = 0.55, half = 3.9 * Math.min(1, 6 * u + 0.12, 6 * (1 - u) + 0.12); for (let j = 0; j <= m; j++) { const v = (j / m) * 2 - 1, q = v3(x, v * half * (1 - 0.10 * Math.abs(Math.sin(u * Math.PI * 15))), Math.max(low, lerp(h, low, Math.abs(v) ** 2.6))); pos.push(q.x, q.y, q.z); } }
  for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i * (m + 1) + j; idx.push(a, a + 1, a + m + 1, a + 1, a + m + 2, a + m + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
/** the far bank of the Volga at night, with a few lit windows */
function bank(a, slide) {
  const B = 42, s = new THREE.Shape(), cell = (w) => ((Math.floor(w / 1.2) % 35) + 35) % 35; s.moveTo(-170, 0);      // the skyline repeats every 42 m, which is one turn of the idle loop
  for (let x = -170; x <= 170; x += 1.2) { const w = x + slide; s.lineTo(x, 4 + 4.5 * Math.abs(Math.sin((w * Math.PI) / B)) + 2.6 * Math.abs(Math.sin((w * 3 * Math.PI) / B + 0.6)) + 2.4 * rnd(cell(w + 1e-6))); } s.lineTo(170, 0);
  const m = put2(new THREE.Mesh(new THREE.ShapeGeometry(s), plain('#0c181d', a)), false, 0); m.position.copy(v3(0, 40, 0.8));
  for (let i = 0; i < 16; i++) { const x = i * 21 - (((slide % B) + B) % B) - 150 + 6 * rnd(i % 2), z = 3 + 3 * rnd(i % 2); const l = put2(new THREE.Mesh(new THREE.PlaneGeometry(0.42, 0.42), plain('#e8dfae', a)), false, 1); l.position.copy(v3(x, 39, z)); stroke([v3(x, 39, -0.9), v3(x, 39, -6)], { c: '#e8dfae', w: 3, a: 0.22 * a, dash: 0.8, gap: 0.5, z: 6 }); }
}
/** the beach the Orlyonok has rolled up */
function shore(a, t) {
  plane(t, { x: [-120, -16], y: [-90, 120], step: 3, a: 0.5 * a }); const edge = many(60, (i) => { const y = lerp(-90, 120, i / 59); return v3(-15 + 3 * Math.sin(y * 0.09) + 1.2 * Math.sin(y * 0.31), y, 0); });
  stroke(edge, { w: 2.2, a }); stroke(edge.map((q) => q.clone().add(new THREE.Vector3(2.4, 0, 0))), { w: 1.2, a: a * 0.6, dash: 3, gap: 2 });
  const n = 900, m = new THREE.InstancedMesh(new THREE.CircleGeometry(0.09, 6), plain(palette.ink, 0.5 * a), n), o = new THREE.Object3D(); o.rotation.x = -Math.PI / 2;
  for (let i = 0; i < n; i++) { o.position.copy(v3(-11 + 75 * rnd(i * 1.3), -60 + 150 * rnd(i * 2.9), 0.02)); o.updateMatrix(); m.setMatrixAt(i, o.matrix); } put2(m, false, 1);
}
/** a rough sea that solids can sink into: a real surface, inked like everything else */
function rough(t, amp) {
  const nx = 200, ny = 60, g = new THREE.PlaneGeometry(170, 150, nx, ny); g.rotateX(-Math.PI / 2); const q = g.attributes.position;
  for (let i = 0; i < q.count; i++) { const x = q.getX(i), y = q.getZ(i), c = Math.sin(x * 0.20 + y * 0.05 + t * W0), d = Math.sin(x * 0.33 - y * 0.12 + t * W0 + 1); q.setY(i, amp * (0.9 * (1 - Math.abs(c)) * 1.6 - 1 + 0.35 * d + 0.16 * Math.sin(x * 0.9 + y * 0.6 + t * 2 * W0))); }
  g.computeVertexNormals(); solid(g, { fill: 0.55, ink: 0.7 });
}

window.draw = async (shot, frame, width) => {
  if (!SHOTS[shot]) throw new Error('no such drawing: ' + shot);
  const [n, scene] = SHOTS[shot], h = Math.round((width * 9) / 16) * SS, w = width * SS; W = width; nextId = 1; marks = {};
  empty(world); empty(over); shade(0); view(); scene(clamp(frame / n), Math.min(frame, n) / FPS + Math.max(0, frame - n) / IDLE); world.updateMatrixWorld(true); over.updateMatrixWorld(true);
  sized(w, h); renderer.setSize(w, h, false);
  renderer.setRenderTarget(target); renderer.setClearColor(0x000000, 0); renderer.clear(); renderer.render(world, cam);
  renderer.setRenderTarget(null); renderer.setClearColor(0x000000, 1); renderer.clear();
  const u = paper.uniforms; u.A.value = target.textures[0]; u.B.value = target.textures[1]; u.px.value.set(1 / w, 1 / h); u.wide.value = ((SS * width) / 1920) * 0.62;
  u.ink.value = srgb(palette.ink); u.linen.value = srgb(palette.linen); u.body.value = srgb(palette.body); renderer.render(flat, flatCam);
  // fill depth only, so lines and air are hidden where a solid covers them
  const hide = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide }); world.overrideMaterial = hide; renderer.clearDepth(); renderer.render(world, cam); world.overrideMaterial = null; hide.dispose();
  renderer.render(over, cam);
  const small = document.createElement('canvas'); small.width = width; small.height = h / SS;
  const g = small.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(renderer.domElement, 0, 0, width, h / SS);
  return { url: small.toDataURL('image/png'), marks };
};

try {
  for (const name of ['km', 'raketa', 'sm1', 'sm2', 'sm5', 'tug', 'orlyonok', 'lun', 'viceroy', 'x112', 'person']) {
    const { scene } = await new GLTFLoader().loadAsync(`/build/${name}.glb`); let top = scene; while (top.children.length === 1 && !top.children[0].isMesh) top = top.children[0];
    top.removeFromParent(); models[name] = top; console.log(name, top.children.map((c) => c.name).join(' '));
  }
  window.ready = true;
} catch (e) { window.failed = String(e?.stack ?? e); }
