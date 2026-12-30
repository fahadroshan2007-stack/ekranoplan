// The sums behind "Now take it apart". No DOM and no 3D library here, so scripts/apart-test.mjs can run them.
export type V3 = [number, number, number];
const unit = (v: number) => Math.max(0, Math.min(1, v));

/** how far a piece of the given stage has travelled when the slider is at t. Lower stages leave first and the windows overlap */
export function stageEase(t: number, stage: number, stages: number[]) {
  const order = [...new Set(stages)].sort((a, b) => a - b), n = order.length || 1, k = Math.max(0, order.indexOf(stage));
  const width = 1 / (1 + 0.6 * (n - 1)), e = unit((unit(t) - k * 0.6 * width) / width);
  return e > 0.9999 ? 1 : e * e * (3 - 2 * e);
}

/** unit vector from the thing looked at to the eye. yaw runs from the nose (+X) towards starboard (+Z), tilt is height above level, both in degrees */
export function eyeDir(yaw: number, tilt: number): V3 {
  const y = (yaw * Math.PI) / 180, t = (tilt * Math.PI) / 180;
  return [Math.cos(t) * Math.cos(y), Math.sin(t), Math.cos(t) * Math.sin(y)];
}

/** the nearest the eye can be to the middle of a box and still hold all eight corners. tanW and tanH are the half-angle tangents of the free area */
export function fitDistance(min: V3, max: V3, yaw: number, tilt: number, tanW: number, tanH: number) {
  const [fx, fy, fz] = eyeDir(yaw, tilt), flat = Math.hypot(fx, fz) || 1, right = [fz / flat, 0, -fx / flat];
  const up = [fy * right[2] - fz * right[1], fz * right[0] - fx * right[2], fx * right[1] - fy * right[0]];
  let d = 0;
  for (let c = 0; c < 8; c++) {
    const p = [0, 1, 2].map((i) => (((c >> i) & 1 ? max[i] : min[i]) - (max[i] + min[i]) / 2)), dot = (a: number[]) => p[0] * a[0] + p[1] * a[1] + p[2] * a[2];
    const near = dot([fx, fy, fz]);
    d = Math.max(d, near + Math.abs(dot(right)) / tanW, near + Math.abs(dot(up)) / tanH);
  }
  return d;
}

export interface Rect { l: number; t: number; r: number; b: number }
const cross = (a: Rect, b: Rect) => Math.max(0, Math.min(a.r, b.r) - Math.max(a.l, b.l)) * Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t));

/** a spot beside, under or over each piece for its name, clear of the other pieces and names where there is room. Returned in the order given */
export function placeNames(pieces: Rect[], sizes: [number, number][], area: Rect, gap = 14): { x: number; y: number }[] {
  const taken: Rect[] = [];
  return pieces.map((p, i) => {
    const [w, h] = sizes[i], cx = (p.l + p.r) / 2, cy = (p.t + p.b) / 2;
    const spots = [[p.r + gap, cy - h / 2], [p.l - gap - w, cy - h / 2], [cx - w / 2, p.b + 6], [cx - w / 2, p.t - 6 - h], [p.r + gap, p.t], [p.l - gap - w, p.t], [p.r + gap, p.b - h], [p.l - gap - w, p.b - h], [cx - w / 2, p.b + 10 + h]];
    let best = { x: 0, y: 0 }, low = Infinity;
    spots.forEach(([a, b], n) => {
      const x = Math.max(area.l, Math.min(area.r - w, a)), y = Math.max(area.t, Math.min(area.b - h, b)), me = { l: x - 4, t: y - 2, r: x + w + 4, b: y + h + 2 };
      const cost = n * 3 + (Math.abs(x - a) + Math.abs(y - b)) * 0.5 + pieces.reduce((s, q) => s + cross(me, q), 0) + taken.reduce((s, q) => s + cross(me, q) * 20, 0);
      if (cost < low) { low = cost; best = { x, y }; }
    });
    taken.push({ l: best.x - 4, t: best.y - 2, r: best.x + w + 4, b: best.y + h + 2 }); return best;
  });
}
