// The drawing look: ink lines found from the shape itself, on linen, with air in the accent colour.
// Every frame is a pure function of its number.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const INK = '#14252d', LINEN = '#dfe1d6', ORANGE = '#ff5a1f', FPS = 24, SS = 2;
const srgb = (h) => new THREE.Color(h).convertLinearToSRGB();        // colours are written straight to the picture
const v3 = (x, y, z) => new THREE.Vector3(x, z, -y);                  // Blender axes to three.js axes
const rnd = (i) => { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.autoClear = false;
document.body.append(renderer.domElement);

let cameras, craft; const root = new THREE.Group();

// pass 1: which way each surface faces, which part it is, and how far away
const facts = (id) => new THREE.ShaderMaterial({
  uniforms: { id: { value: id } }, side: THREE.DoubleSide, glslVersion: THREE.GLSL3,
  vertexShader: 'out vec3 n; out float d; void main(){ n = normalMatrix * normal; vec4 p = modelViewMatrix * vec4(position,1.); d = -p.z; gl_Position = projectionMatrix * p; }',
  fragmentShader: 'uniform float id; in vec3 n; in float d; layout(location=0) out vec4 a; layout(location=1) out vec4 b; void main(){ vec3 m = normalize(n); if(!gl_FrontFacing) m = -m; a = vec4(m, d); b = vec4(id, 1., 0., 1.); }',
});
// pass 2: paper, tone and ink
const paper = new THREE.ShaderMaterial({
  uniforms: { A: { value: null }, B: { value: null }, px: { value: new THREE.Vector2() }, ink: { value: srgb(INK) }, linen: { value: srgb(LINEN) }, wide: { value: 1 } },
  vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }',
  fragmentShader: `
    uniform sampler2D A, B; uniform vec2 px; uniform vec3 ink, linen; uniform float wide; varying vec2 u;
    float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    float edge(vec2 r, out float outer){
      vec4 a = texture2D(A, u), b = texture2D(B, u); float e = 0.; outer = 0.;
      for (int i = 0; i < 4; i++) {
        vec2 o = (i == 0 ? vec2(1,0) : i == 1 ? vec2(0,1) : i == 2 ? vec2(.7,.7) : vec2(.7,-.7)) * r;
        vec4 a1 = texture2D(A, u + o), a2 = texture2D(A, u - o); vec4 b1 = texture2D(B, u + o), b2 = texture2D(B, u - o);
        if (b1.y != b2.y) outer = 1.;
        if (b1.y + b2.y < .5) continue;
        float bend = abs(a1.w + a2.w - 2. * a.w) / max(a.w, 1.);
        e = max(e, smoothstep(.0022, .006, bend) * b.y);
        e = max(e, smoothstep(.35, .75, 1. - dot(a1.xyz, a2.xyz)));
        e = max(e, step(.5, abs(b1.x - b2.x)) * .8);
      }
      return e;
    }
    void main(){
      vec4 a = texture2D(A, u), b = texture2D(B, u); vec2 q = floor(gl_FragCoord.xy / ${SS}.);
      vec3 c = linen + (hash(q) - .5) * .022 + (mod(q.x + q.y, 2.) - .5) * .012;
      if (b.y > .5) {
        float light = clamp(dot(a.xyz, normalize(vec3(-.35, .8, .5))), -1., 1.);
        c = mix(c, vec3(1.), .30 + .12 * light); c = mix(c, ink, .20 * (1. - smoothstep(-.35, .45, light)));
      }
      float o; float e = edge(px * wide, o); float o2; edge(px * wide * 1.9, o2);
      c = mix(c, ink, max(e * .78, max(o, o2) * .95));
      gl_FragColor = vec4(c, 1.);
    }`,
});
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), paper); quad.frustumCulled = false;
const flat = new THREE.Scene(); flat.add(quad); const flatCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const world = new THREE.Scene(); world.add(root);
const over = new THREE.Scene();

let target;
function sized(w, h) {
  if (target?.width === w && target.height === h) return; target?.dispose();
  target = new THREE.WebGLRenderTarget(w, h, { count: 2, type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
}
const ribbon = (pts, r, colour, a) => {
  const m = new THREE.MeshBasicMaterial({ color: srgb(colour), transparent: true, opacity: a, depthWrite: false });
  return new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), pts.length * 6, r, 6), m);
};
const line = (pts, colour, a) => new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: srgb(colour), transparent: true, opacity: a, depthWrite: false }));
const clear = () => { for (const o of [...over.children]) { o.geometry?.dispose(); o.material?.dispose(); over.remove(o); } };

const SHOTS = {
  // ground effect: the water squashes the two tip vortices flat and traps pressed air under the wing
  'test-drawing'(t, c) {
    const up = c.craft.up;
    for (let x = -160; x <= 60; x += 10) over.add(line([v3(x, -90, 0), v3(x, 90, 0)], INK, x % 50 ? 0.10 : 0.24));
    for (let y = -90; y <= 90; y += 10) over.add(line([v3(-160, y, 0), v3(60, y, 0)], INK, y % 50 ? 0.10 : 0.24));
    for (const s of [-1, 1]) {
      const g = new THREE.BoxGeometry(17, 2.3 + up - 0.2, 14.6), m = new THREE.MeshBasicMaterial({ color: srgb(ORANGE), transparent: true, opacity: 0.34, depthWrite: false });
      const b = new THREE.Mesh(g, m); b.position.copy(v3(8, s * 10.6, (2.3 + up) / 2)); over.add(b);
      for (let k = 0; k < 4; k++) {
        const pts = [], phase = (k / 4) * Math.PI * 2;
        for (let i = 0; i <= 70; i++) {
          const a = i / 70, x = -1 - a * 78, turn = phase + a * 15 - t * 5, r = 0.4 + 3.4 * Math.sqrt(a);
          const y = s * (18.8 + a * 9 + Math.cos(turn) * r * 1.5), z = 0.25 + r * 0.62 + (2.6 * (1 - a)) ** 1 * 0.5 + Math.sin(turn) * r * 0.62;
          pts.push(v3(x, y, z));
        }
        over.add(ribbon(pts, 0.055, ORANGE, 0.9 - k * 0.12));
      }
    }
  },
  'test-lineup'() {},
};

window.draw = async (shot, frame, width) => {
  const height = Math.round((width * 9) / 16), c = cameras[shot], t = frame / FPS; if (!c || !SHOTS[shot]) throw new Error('no such shot: ' + shot);
  const w = width * SS, h = height * SS;
  root.position.copy(v3(0, 0, c.craft.up)); root.rotation.set(0, 0, THREE.MathUtils.degToRad(c.craft.pitch));
  const cam = new THREE.PerspectiveCamera(THREE.MathUtils.radToDeg(2 * Math.atan((18 / c.lens) * (height / width))), width / height, 1, 4000);
  cam.position.copy(v3(...c.at)); cam.lookAt(v3(...c.to)); cam.updateMatrixWorld(true);
  clear(); SHOTS[shot](t, c);
  for (const m of craft) { const k = m.name.match(/^(cruise_)?fan/); if (k) m.rotation.x = -t * 9 - rnd(m.id) * 6; }
  sized(w, h); renderer.setSize(w, h, false);
  renderer.setRenderTarget(target); renderer.setClearColor(0x000000, 0); renderer.clear(); renderer.render(world, cam);
  renderer.setRenderTarget(null); renderer.setClearColor(0x000000, 1); renderer.clear();
  if (shot === 'test-lineup') {
    const mask = new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide }); world.overrideMaterial = mask; renderer.render(world, cam); world.overrideMaterial = null;
  } else {
    paper.uniforms.A.value = target.textures[0]; paper.uniforms.B.value = target.textures[1]; paper.uniforms.px.value.set(1 / w, 1 / h); paper.uniforms.wide.value = (SS * width) / 1920 * 0.62;
    renderer.render(flat, flatCam);
    // fill depth only, so the air is hidden where the craft covers it
    const hide = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide }); world.overrideMaterial = hide; renderer.clearDepth(); renderer.render(world, cam); world.overrideMaterial = null;
    renderer.render(over, cam);
  }
  const small = document.createElement('canvas'); small.width = width; small.height = height;
  const g = small.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(renderer.domElement, 0, 0, width, height);
  return small.toDataURL('image/png');
};

try {
  cameras = await (await fetch('/render/cameras.json')).json();
  const glb = await new GLTFLoader().loadAsync('/build/km.glb'); craft = [];
  glb.scene.updateMatrixWorld(true);
  glb.scene.traverse((o) => { if (o.isMesh) craft.push(o); });
  // one number per part, so joints between parts get a line
  const ids = new Map();
  for (const m of craft) { let n = m; while (n.parent && n.parent.name !== 'KM' && n.parent !== glb.scene) n = n.parent; if (!ids.has(n.name)) ids.set(n.name, ids.size + 1); m.material = facts(ids.get(n.name)); }
  root.add(glb.scene); console.log(`${craft.length} meshes, ${ids.size} parts, ${renderer.getContext().getParameter(renderer.getContext().VERSION)}`);
  window.ready = true;
} catch (e) { window.failed = String(e?.stack ?? e); }
