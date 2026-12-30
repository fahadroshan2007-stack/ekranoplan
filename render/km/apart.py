"""The model for "Now take it apart": writes public/m/km.glb from the approved shape in shape.py.

    uv run --with numpy python render/km/apart.py              write the model
    uv run --with numpy python render/km/apart.py --check      check model against src/parts.json
    uv run --with numpy --with pillow python render/km/apart.py --stills [part ...]   pictures in out/apart/

glTF axes: metres, Y up, +X nose, +Z starboard. Inside layouts are illustrative (content/apart-research.md):
counts of frames, ribs, spars and blades are not facts about the KM.
"""
import json
import struct
import sys
from math import cos, sin, pi, sqrt
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
sys.dont_write_bytecode = True
import shape as S  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
GLB, JSON, OUT = ROOT / 'public/m/km.glb', ROOT / 'src/parts.json', ROOT / 'out/apart'
MATS = ['paint', 'lower', 'red', 'dark', 'glass', 'metal', 'hot', 'frame', 'fuel']
NAMES = {'paint': 'paint', 'fin': 'paint', 'rail': 'paint', 'lip': 'metal', 'frame': 'metal', 'glass': 'glass', 'duct': 'dark',
         'metal': 'metal', 'heat': 'hot', 'hood': 'hot', 'dark': 'dark', 'red': 'red', 'radome': 'paint'}

# ------------------------------------------------------------ pieces are lists of triangles
NODES = {}       # name -> list of (material, 3x3 array)
COPIES = {}      # node -> [(shared mesh, offset)]: the spare engines are stored once
ENVELOPE = {}    # part -> list of closed triangle soups that the inside pieces must stay within


def put(node, tris, mat):
    out = NODES.setdefault(node, [])
    out.extend((mat, np.asarray(t, float)) for t in tris)


def gl(p):
    """shape.py working axes (aft, port, up) to glTF."""
    return (46.0 - p[0], p[2], -p[1])


def star(p):
    return (46.0 - p[0], p[2], p[1])


def volume(tris):
    a = np.asarray(tris)
    a = a - a.reshape(-1, 3).mean(0)
    return np.einsum('ij,ij->', a[:, 0], np.cross(a[:, 1], a[:, 2])) / 6


def solid(tris):
    """Turn a closed soup outward."""
    a = np.asarray(tris, float)
    return a[:, ::-1] if volume(a) < 0 else a


def fan_tris(poly):
    return [(poly[0], poly[i], poly[i + 1]) for i in range(1, len(poly) - 1)]


def loft(rings, closed=True, caps=True):
    """Triangles of a loft through equal rings. Caps are flat fans (use only on convex ends)."""
    n, t = len(rings[0]), []
    for a, b in zip(rings, rings[1:]):
        for j in range(n if closed else n - 1):
            k = (j + 1) % n
            t += [(a[j], a[k], b[k]), (a[j], b[k], b[j])]
    if caps and closed:
        t += fan_tris(list(rings[0])[::-1]) + fan_tris(list(rings[-1]))
    return t


def box(c, size):
    x, y, z = c
    a, b, d = (s / 2 for s in size)
    return solid(loft([[(x + s * a, y - b, z - d), (x + s * a, y + b, z - d), (x + s * a, y + b, z + d), (x + s * a, y - b, z + d)] for s in (-1, 1)]))


def rod(p, q, r, n=12, r2=None):
    p, q = np.array(p, float), np.array(q, float)
    d = (q - p) / np.linalg.norm(q - p)
    u = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    ring = lambda c, rr: [c + rr * (u * cos(2 * pi * k / n) + v * sin(2 * pi * k / n)) for k in range(n)]
    return solid(loft([ring(p, r), ring(q, r if r2 is None else r2)]))


def mesh_tris(m, to=gl, pick=None):
    """A shape.Mesh as (material, triangle) pairs, every closed shell turned outward."""
    pts = [to(p) for p in m.v]
    out = []
    for faces in S.shells(m):
        tr, mats = [], []
        for k in faces:
            f = m.f[k]
            for t in fan_tris([pts[i] for i in f]):
                tr.append(t)
                mats.append(NAMES[m.m[k]])
        a = np.array(tr, float)
        if S.closed(m, faces):
            a = solid(a)
        elif to((0, 1, 0))[2] < 0 and to is gl:
            a = a[:, ::-1]
        out += [(mat, t) for mat, t in zip(mats, a) if pick is None or pick(mat, t)]
    return out


def add(node, pairs, mat=None):
    for m, t in pairs:
        put(node, [t], mat or m)


def weld(tris, eps=1e-4):
    a = np.asarray(tris, float).reshape(-1, 3)
    _, first, inv = np.unique(np.round(a / eps).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    return a[first], inv.reshape(-1, 3)


def thicken(tris, t):
    """Give an open outward-facing skin an inner face and edges. Returns (inner triangles, edge triangles)."""
    v, f = weld(tris)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    vn = np.zeros_like(v)
    for k in range(3):
        np.add.at(vn, f[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
    w = v - vn * t
    edges = {(a, b) for tri in f for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0]))}
    rim = []
    for a, b in edges:
        if (b, a) not in edges:
            rim += [(v[b], v[a], w[a]), (v[b], w[a], w[b])]
    return w[f[:, ::-1]], rim


def shell(node, tris, mat, t=0.05, inner='metal'):
    """A skin with visible thickness."""
    add(node, [(mat, x) for x in tris] if isinstance(mat, str) else list(zip(mat, tris)))
    i, r = thicken(tris, t)
    put(node, i, inner)
    put(node, r, inner)


def thin_loft(m, rings, n, step, across):
    """Rings first..first+rings of n points each in m.v, keeping every step-th ring and across-th point."""
    keep = sorted(set(range(0, rings, step)) | {rings - 1})
    R = [[m.v[i * n + j] for j in range(0, n, across)] for i in keep]
    return S.Mesh().loft(R)


# ------------------------------------------------------------ paint lines
def clip(tri, g):
    """Cut a triangle where g changes sign. Returns (below, above) lists."""
    vals = [g(p) for p in tri]
    if all(v <= 0 for v in vals):
        return [tri], []
    if all(v >= 0 for v in vals):
        return [], [tri]
    lo, hi = [], []
    for i in range(3):
        a, b, va, vb = tri[i], tri[(i + 1) % 3], vals[i], vals[(i + 1) % 3]
        if va <= 0:
            lo.append(a)
        if va >= 0:
            hi.append(a)
        if va * vb < 0:
            c = a + (b - a) * (va / (va - vb))
            lo.append(c)
            hi.append(c)
    return fan_tris(lo) if len(lo) > 2 else [], fan_tris(hi) if len(hi) > 2 else []


def painted(tris, lines):
    """lines: list of (material, centre(aft), half(aft) or None for 'everything below'). -> (materials, triangles)"""
    rest, out = [np.asarray(t, float) for t in tris], []
    for mat, mid, half in lines:
        keep = []
        for t in rest:
            aft = lambda p: 46 - p[0]
            if half is None:
                lo, hi = clip(t, lambda p: p[1] - mid(aft(p)))
                out += [(mat, x) for x in lo]
                keep += hi
            else:
                lo, hi = clip(t, lambda p: p[1] - (mid(aft(p)) - half(aft(p))))
                keep += lo
                for u in hi:
                    a, b = clip(u, lambda p: p[1] - (mid(aft(p)) + half(aft(p))))
                    out += [(mat, x) for x in a]
                    keep += b
        rest = [np.asarray(t) for t in keep]
    out += [('paint', t) for t in rest]
    return [m for m, _ in out], [t for _, t in out]


HULL_LINES = [('dark', S.blue_mid, S.blue_half), ('red', S.red_mid, lambda x: S.RED_HALF), ('lower', S.sea_line, None)]


# ------------------------------------------------------------ hull, and the fin skin that grows out of it
def hull_rings():
    m = S.hull()
    k = 126
    xs = [0, 0.04, 0.1, 0.2, 0.35, 0.5, 0.7, 0.9] + S.spread(1.1, 16, 50) + S.spread(16.5, S.STEP, 50) + S.spread(S.STEP + 0.02, 53.6, 4) + S.spread(54.2, S.HULL_END, 62)
    n = len(xs)
    assert max(max(f) for f, mat in zip(m.f, m.m) if mat == 'fin') < n * k, 'hull() changed its ring layout'
    step = next(i for i, x in enumerate(xs) if x > S.STEP)
    keep, last = [], -9
    for i, x in enumerate(xs):
        gap = 2 if i < 8 else 4 if x < 18 else 9 if x < 49 else 2
        if i - last >= gap or i in (step - 1, step, n - 1):
            keep.append(i)
            last = i
    side = [0, 3, 6, 9, 13, 17, 20, 23, 26, 29, 32, 36, 40, 44, 48, 52, 55, 58, 61, 63]
    js = side + [k - j for j in reversed(side[1:-1])]
    rings = [[m.v[i * k + j] for j in js] for i in keep]
    extra = S.Mesh()                                                   # spray rails and the two domes
    extra.v = m.v
    for f, mat in zip(m.f, m.m):
        if min(f) >= n * k:
            extra.f.append(f)
            extra.m.append(mat)
    return rings, [xs[i] for i in keep], js, extra


def build_hull():
    rings, xs, js, extra = hull_rings()
    K, ns = len(js), (len(js) + 2) // 2                               # ns: points down one side
    bot = js.index(17)
    tris, tags = [], []
    R = [[np.array(gl(p)) for p in r] for r in rings]
    for a, b in zip(R, R[1:]):
        for j in range(K):
            l = (j + 1) % K
            tag = 'bottom' if j < bot or j >= K - bot else 'upper'
            for t in ((a[j], a[l], b[l]), (a[j], b[l], b[j])):
                tris.append(t)
                tags.append(tag)
    for r, flip in ((R[0], True), (R[-1], False)):                    # end faces as port/starboard strips
        for i in range(ns - 1):
            p = [r[i], r[i + 1], r[(K - i - 1) % K], r[(K - i) % K]]
            m0, m1 = (p[0] + p[3]) / 2, (p[1] + p[2]) / 2              # halved on the centre line, so each fin skin gets its own side
            for q in ((p[0], p[1], m1, m0), (m0, m1, p[2], p[3])):
                for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    tris.append(t[::-1] if flip else t)
                    tags.append('bottom' if i < bot else 'upper')
    a = np.array(tris)
    good = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) > 1e-9
    a, tags = a[good], [t for t, g in zip(tags, good) if g]
    if volume(a) < 0:
        a = a[:, ::-1]
    ENVELOPE['hull'] = [a]
    cut, cut_tags = [], []
    for t, tag in zip(a, tags):
        low, high = clip(t, lambda p: p[1] - 7.3) if 46 - t[:, 0].mean() > 58 else ([t], [])
        for x in low + high:
            cut.append(x)
            cut_tags.append(tag)
    a, tags = np.array(cut), cut_tags
    good = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) > 1e-9
    a, tags = a[good], [t for t, g in zip(tags, good) if g]
    cen = a.mean(1)
    fin = (cen[:, 1] > 7.3) & (46 - cen[:, 0] > 58)
    for piece in ('upper', 'bottom'):
        sel = [a[i] for i in range(len(a)) if tags[i] == piece and not fin[i]]
        mats, parts = painted(sel, HULL_LINES)
        add(f'hull__{piece}', zip(mats, parts))
        i, r = thicken(sel, 0.05)
        put(f'hull__{piece}', i, 'metal')
        put(f'hull__{piece}', r, 'metal')
    for piece, sign in (('skin_port', -1), ('skin_starboard', 1)):
        sel = [a[i] for i in range(len(a)) if fin[i] and (1 if cen[i, 2] > 0 else -1) == sign]
        shell(f'fin__{piece}', sel, 'paint', 0.04)
    for mat, t in mesh_tris(extra):
        piece = 'upper' if t[:, 1].mean() > S.level(46 - t[:, 0].mean()) + 0.6 else 'bottom'
        mats, parts = painted([t], HULL_LINES)
        add(f'hull__{piece}', zip(mats, parts))
    return rings, xs


def section(rings, xs, x):
    i = max(k for k in range(len(xs) - 1) if xs[k] <= x)
    t = (x - xs[i]) / (xs[i + 1] - xs[i])
    return [(S.lerp(a[1], b[1], t), S.lerp(a[2], b[2], t)) for a, b in zip(rings[i], rings[i + 1])]   # (port y, z)


def inset(poly, d, n=40):
    """Port-side half of a symmetric section, moved inwards by d, sampled keel to crown."""
    half = [np.array(p) for p in poly[:len(poly) // 2 + 1]]
    L = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(half, half[1:])])])
    s = np.linspace(0, L[-1], n)
    p = np.stack([np.interp(s, L, [q[k] for q in half]) for k in (0, 1)], 1)
    full = np.concatenate([p, p[-2:0:-1] * (-1, 1)])
    t = np.roll(full, -1, 0) - np.roll(full, 1, 0)
    nrm = np.stack([-t[:, 1], t[:, 0]], 1)                            # ring runs keel, port, crown: inward is left
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-9)[:, None]
    out = full + nrm * d
    out = out[:n]
    out[0, 0] = out[-1, 0] = 0
    out[:, 0] = np.maximum(out[:, 0], 0)
    return out


def half_width(sec, z):
    w = [a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(sec, sec[1:]) if (a[1] - z) * (b[1] - z) <= 0 and a[1] != b[1]]
    return max(w) if w else 0.0


def whole(h):
    return [(y, z) for y, z in h] + [(-y, z) for y, z in h[-2:0:-1]]


def plate_ring(x, outer, inner, t):
    """A frame: flat ring between two outlines at station x, t thick."""
    ring = lambda o, dx: [np.array(gl((x + dx, y, z))) for y, z in o]
    return solid(loft([ring(outer, -t / 2), ring(outer, t / 2), ring(inner, t / 2), ring(inner, -t / 2), ring(outer, -t / 2)], caps=False))


def build_hull_inside(rings, xs):
    for x in np.linspace(8, 58.5, 13):
        s = section(rings, xs, x)
        put('hull__frames', plate_ring(x, whole(inset(s, 0.09, 16)), whole(inset(s, 0.36, 16)), 0.14), 'frame')
    st = np.linspace(8, 58.5, 13)
    insets = [inset(section(rings, xs, x), 0.14, 40) for x in st]
    for j in (0, 8, 15, 22, 30, 39):
        for side in (1, -1) if j not in (0, 39) else (1,):
            path = [(x, side * s[j][0], s[j][1]) for x, s in zip(st, insets)]
            for a, b in zip(path, path[1:]):
                put('hull__frames', rod(gl(a), gl(b), 0.05, 4), 'frame')
    for x in (12.6, 19.4, 26.2, 33.0, 39.8, 46.6, 55.0):
        h = inset(section(rings, xs, x), 0.2, 12)
        for dx, flip in ((-0.07, False), (0.07, True)):
            tr = []
            for a, b in zip(h, h[1:]):
                p = [gl((x + dx, a[0], a[1])), gl((x + dx, -a[0], a[1])), gl((x + dx, -b[0], b[1])), gl((x + dx, b[0], b[1]))]
                tr += [(p[0], p[1], p[2]), (p[0], p[2], p[3])]
            put('hull__bulkheads', [t[::-1] for t in tr] if flip else tr, 'metal')
        edge = whole(h)
        for a, b in zip(edge, edge[1:] + edge[:1]):
            q = [gl((x - 0.07, a[0], a[1])), gl((x - 0.07, b[0], b[1])), gl((x + 0.07, b[0], b[1])), gl((x + 0.07, a[0], a[1]))]
            put('hull__bulkheads', [(q[0], q[1], q[2]), (q[0], q[2], q[3])], 'frame')
        for y in (-0.9, 0.9):                                          # doors, so it reads as a wall
            put('hull__bulkheads', box(gl((x, y, 3.75)), (0.18, 1.1, 0.6)), 'dark')
    for z, a, b in ((2.4, 14, 50), (3.6, 10, 54), (4.9, 10, 46)):
        st = np.linspace(a, b, 14)
        ws = [max(0.1, min(half_width(inset(section(rings, xs, x), 0.42, 40), z + d) for d in (-0.05, 0.05))) for x in st]
        put('hull__decks', solid(loft([[gl((x, -w, z - 0.04)), gl((x, w, z - 0.04)), gl((x, w, z + 0.04)), gl((x, -w, z + 0.04))] for x, w in zip(st, ws)])), 'metal')
        for side in (1, -1):
            for p, q, wp, wq in zip(st, st[1:], ws, ws[1:]):
                put('hull__decks', rod(gl((p, side * (wp - 0.08), z + 0.09)), gl((q, side * (wq - 0.08), z + 0.09)), 0.05, 4), 'frame')
    for x in (21.0, 28.0, 41.0, 48.0):                                 # fuel, low down
        for side in (-1, 1):
            ring = lambda dx, k: [gl((x + dx, side * 0.64 + 0.50 * k * np.sign(c) * abs(c) ** 0.5, 1.68 + 0.40 * k * np.sign(s) * abs(s) ** 0.5))
                                  for c, s in ((cos(2 * pi * i / 20), sin(2 * pi * i / 20)) for i in range(12))]
            put('hull__tanks', solid(loft([ring(-2.3, 0.75), ring(-2.1, 1), ring(2.1, 1), ring(2.3, 0.75)])), 'fuel')
            for dx in (-1.1, 1.1):
                put('hull__tanks', solid(loft([ring(dx - 0.04, 1.03), ring(dx + 0.04, 1.03)])), 'metal')
    cab = S.cockpit()
    add('hull__cockpit', mesh_tris(cab))
    put('hull__cockpit', box(gl((8.2, 0, 4.72)), (2.4, 0.1, 2.2)), 'metal')
    for y in (-0.55, 0.55):
        put('hull__cockpit', box(gl((8.45, y, 4.98)), (0.45, 0.4, 0.5)), 'dark')
        put('hull__cockpit', box(gl((8.72, y, 5.30)), (0.12, 0.6, 0.5)), 'dark')
    put('hull__cockpit', box(gl((7.65, 0, 5.05)), (0.35, 0.5, 1.7)), 'dark')


# ------------------------------------------------------------ wings, flaps
WING_YS = S.spread(1.6, 5.2, 7) + S.spread(5.8, 18.4, 5)
NW = 14


def wing_z(y, x, up, d):
    hi, lo = S.wing_point(y, x, True) - d, S.wing_point(y, x, False) + d
    if hi - lo < 0.02:
        mid = (S.wing_point(y, x, True) + S.wing_point(y, x, False)) / 2
        hi, lo = mid + 0.01, mid - 0.01
    return hi if up else lo


def build_wings():
    m = S.wing_panel(WING_YS, None, S.WING_HINGE, NW)
    n = 2 * NW + 1
    cap0 = len(m.f) - 2
    for to in (gl, star):
        allt, tags = [], []
        for k, f in enumerate(m.f):
            tag = 'cap' if k >= cap0 else 'upper_skin' if k % n < NW else 'lower_skin'
            for t in fan_tris([to(m.v[i]) for i in f]):
                allt.append(t)
                tags.append(tag)
        a = np.array(allt)
        if volume(a) < 0:
            a = a[:, ::-1]
        ENVELOPE.setdefault('wings', []).append(a)
        for piece, mat in (('upper_skin', 'paint'), ('lower_skin', 'lower')):
            shell(f'wings__{piece}', [t for t, g in zip(a, tags) if g == piece], mat, 0.04)
        put('wings__lower_skin', [t for t, g in zip(a, tags) if g == 'cap'], 'lower')
    for side in (1, -1):
        P = lambda x, y, z: gl((x, side * y, z))
        for u in (0.1, 0.27, 0.46, 0.66, 0.9):
            rings = []
            for y in S.spread(1.75, 18.0, 9):
                x = S.lerp(S.lead(y), S.WING_HINGE, u)
                lo, hi = wing_z(y, x, False, 0.09), wing_z(y, x, True, 0.09)
                rings.append([P(x - 0.09, y, lo), P(x + 0.09, y, lo), P(x + 0.09, y, hi), P(x - 0.09, y, hi)])
            put('wings__spars', solid(loft(rings)), 'metal')
        for y in np.linspace(2.0, 17.8, 9):
            a, b = S.lead(y) + 0.35, S.WING_HINGE - 0.2
            st = S.spread(a, b, 9)
            out = [(x, wing_z(y, x, False, 0.08)) for x in st] + [(x, wing_z(y, x, True, 0.08)) for x in reversed(st)]
            zc = lambda x: (wing_z(y, x, True, 0) + wing_z(y, x, False, 0)) / 2
            inn = [(x, max(z, min(zc(x), wing_z(y, x, False, 0.30)))) for x, z in out[:9]] + [(x, min(z, max(zc(x), wing_z(y, x, True, 0.30)))) for x, z in out[9:]]
            ring = lambda o, d: [P(x, y + d, z) for x, z in o]
            put('wings__ribs', solid(loft([ring(out, -0.04), ring(out, 0.04), ring(inn, 0.04), ring(inn, -0.04), ring(out, -0.04)], caps=False)), 'frame')
            for x in st[2:-1:2]:
                put('wings__ribs', rod(P(x, y, wing_z(y, x, False, 0.2)), P(x, y, wing_z(y, x, True, 0.2)), 0.05, 4), 'frame')
        for y0, y1 in ((2.6, 5.4), (5.9, 8.9), (9.4, 12.4)):           # fuel between the spars
            for u0, u1 in ((0.30, 0.43), (0.49, 0.63)):
                rings = []
                for y in S.spread(y0, y1, 5):
                    xa, xb = (S.lerp(S.lead(y), S.WING_HINGE, u) for u in (u0, u1))
                    st = S.spread(xa, xb, 5)
                    rings.append([P(x, y, wing_z(y, x, False, 0.16)) for x in st] + [P(x, y, wing_z(y, x, True, 0.22)) for x in reversed(st)])
                put('wings__tanks', solid(loft(rings)), 'fuel')


def build_flaps():
    for piece, y0, y1 in (('inner', 4.0, 10.1), ('outer', 10.2, 17.95)):
        m = S.flap(y0, y1)
        for to in (gl, star):
            tr = mesh_tris(m, to)
            ENVELOPE.setdefault('flaps', []).append(np.array([t for _, t in tr]))
            add(f'flaps__{piece}', tr, 'paint')
        for side in (1, -1):
            for y in np.linspace(y0 + 0.2, y1 - 0.2, 6):
                a, b = S.WING_HINGE + 0.4, S.TRAIL - 0.55
                st = S.spread(a, b, 5)
                out = [(x, wing_z(y, x, False, 0.05)) for x in st] + [(x, wing_z(y, x, True, 0.05)) for x in reversed(st)]
                inn = [(x, wing_z(y, x, False, 0.17)) for x in st] + [(x, wing_z(y, x, True, 0.17)) for x in reversed(st)]
                ring = lambda o, d: [gl((x, side * (y + d), z)) for x, z in o]
                put('flaps__ribs', solid(loft([ring(out, -0.04), ring(out, 0.04), ring(inn, 0.04), ring(inn, -0.04), ring(out, -0.04)], caps=False)), 'frame')
            for y in (S.lerp(y0, y1, 0.3), S.lerp(y0, y1, 0.75)):      # rams ahead of the hinge
                p = lambda x: gl((x, side * y, (wing_z(y, x, True, 0) + wing_z(y, x, False, 0)) / 2))
                put('flaps__actuators', rod(p(39.9), p(41.3), 0.17, 12), 'dark')
                put('flaps__actuators', rod(p(41.3), p(42.3), 0.08, 10), 'metal')
                for x in (39.9, 42.3):
                    c = p(x)
                    put('flaps__actuators', rod((c[0], c[1], c[2] - 0.16), (c[0], c[1], c[2] + 0.16), 0.12, 10), 'metal')
    ENVELOPE['flaps'] += ENVELOPE['wings']
    t = S.Mesh()
    for y in (6.26, 14.3):
        S.track(t, y, 35.3, 44.2, 0)
        S.track(t, y, 39.0, 44.4, 0, -1)
    S.track(t, 10.15, 41.5, 42.7, 0)
    for to in (gl, star):
        for i in range(len(t.v) // (23 * 16)):
            one = S.Mesh()
            one.v = t.v[i * 23 * 16:(i + 1) * 23 * 16]
            add('flaps__tracks', mesh_tris(thin_loft(one, 23, 16, 3, 2), to), 'paint')


# ------------------------------------------------------------ floats
def build_floats():
    m = S.float_plate()
    n = 12
    stations = len(S.spread(26.4, 28, 7) + S.spread(28.6, 48.5, 34))
    rings = [m.v[i * n:(i + 1) * n] for i in range(stations)]
    for name, to in (('body', gl), ('starboard', star)):
        R = [[np.array(to(p)) for p in r] for r in rings]
        tris, tags = [], []
        for a, b in zip(R, R[1:]):
            for j in range(n):
                l = (j + 1) % n
                for t in ((a[j], a[l], b[l]), (a[j], b[l], b[j])):
                    tris.append(t)
                    tags.append('foot' if j in (0, 1, 10, 11) else 'outer_skin' if j < 6 else 'inner_skin')
        for r, flip in ((R[0], True), (R[-1], False)):
            for idx, tag in (([0, 1, 2, 3, 4, 5, 6], 'outer_skin'), ([6, 7, 8, 9, 10, 11, 0], 'inner_skin')):
                for t in fan_tris([r[i] for i in idx]):
                    tris.append(t[::-1] if flip else t)
                    tags.append(tag)
        a = np.array(tris)
        if volume(a) < 0:
            a = a[:, ::-1]
        ENVELOPE.setdefault('floats', []).append(a)
        red = [('red', S.float_red, lambda x: S.RED_HALF), ('lower', lambda x: S.float_red(x) - 0.5, None)]
        if name == 'body':
            mats, parts = painted(a, red)
            add('floats__body', zip(mats, parts))
            continue
        for piece in ('outer_skin', 'inner_skin', 'foot'):
            sel = [t for t, g in zip(a, tags) if g == piece]
            mats, parts = painted(sel, red)
            add(f'floats__{piece}', zip(mats, parts))
            i, r = thicken(sel, 0.035)
            put(f'floats__{piece}', i, 'metal')
            put(f'floats__{piece}', r, 'metal')
    xs = S.spread(26.4, 28, 7) + S.spread(28.6, 48.5, 34)

    def sec(i, d):
        """Section i pulled in by about d metres, as glTF points on the starboard float."""
        r = np.array([star(p) for p in rings[i]])
        c = (r.max(0) + r.min(0)) / 2
        half = (r.max(0) - r.min(0)) / 2
        k = np.maximum(0, 1 - d / np.maximum(half, 1e-6))
        k[0] = 1
        return list(c + (r - c) * k)

    for i in range(9, stations - 1, 4):
        o, inn = sec(i, 0.06), sec(i, 0.2)
        ring = lambda r, d: [p + (d, 0, 0) for p in r]
        put('floats__frames', solid(loft([ring(o, -0.06), ring(o, 0.06), ring(inn, 0.06), ring(inn, -0.06), ring(o, -0.06)], caps=False)), 'frame')
    for j in (2, 3, 4, 8, 9, 10):                                      # stringers
        pts = [sec(i, 0.1)[j] for i in range(9, stations - 1, 4)]
        for a, b in zip(pts, pts[1:]):
            put('floats__frames', rod(a, b, 0.035, 5), 'frame')
    for x in (30.5, 34.5, 38.5, 42.5, 45.5):
        i = min(range(stations), key=lambda k: abs(xs[k] - x))
        r = sec(i, 0.1)
        put('floats__bulkheads', solid(loft([[p + (d, 0, 0) for p in r] for d in (-0.05, 0.05)])), 'metal')


# ------------------------------------------------------------ solids of revolution (engines)
def earclip(p):
    idx = list(range(len(p)))
    area = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
    sg = 1 if area > 0 else -1
    cr = lambda a, b, c: ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) * sg
    out = []
    while len(idx) > 3:
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cr(p[a], p[b], p[c]) <= 1e-12:
                continue
            if any(cr(p[a], p[b], p[q]) >= 0 and cr(p[b], p[c], p[q]) >= 0 and cr(p[c], p[a], p[q]) >= 0 for q in idx if q not in (a, b, c)):
                continue
            out.append((a, b, c))
            idx.pop(k)
            break
        else:
            idx.pop(0)
    out.append(tuple(idx))
    return out


class Axis:
    """An engine axis: s metres aft of the mouth, r out from the axis, th = 0 up, +90 to starboard."""

    def __init__(self, mouth_aft, z, height):
        self.x, self.y, self.z = 46 - mouth_aft, height, z

    def p(self, s, r, th):
        return (self.x - s, self.y + r * cos(th), self.z + r * sin(th))

    def sweep(self, sec, n=32, th0=0.0, th1=2 * pi):
        """Solid from a closed (s, r) outline spun from th0 to th1."""
        full = th1 - th0 > 2 * pi - 1e-6
        ths = [th0 + (th1 - th0) * i / n for i in range(n + 1)]
        t = loft([[self.p(s, r, th) for s, r in sec] for th in ths], caps=False)
        if not full:
            for a, b, c in earclip(sec):
                tri = [self.p(*sec[i], th0) for i in (a, b, c)]
                t.append(tri)
                t.append([self.p(*sec[i], th1) for i in (c, b, a)])
            # the two caps must face away from each other: match them to the side walls
            v, f = weld(t)
            directed = {(a, b) for tri in f[:-2 * (len(sec) - 2)] for a, b in zip(tri, np.roll(tri, -1))}
            caps = f[-2 * (len(sec) - 2):]
            for start in (0, 1):
                group = caps[start::2]
                if any((a, b) in directed for tri in group for a, b in zip(tri, np.roll(tri, -1))):
                    caps[start::2] = group[:, ::-1]
            f[-2 * (len(sec) - 2):] = caps
            t = v[f]
        return solid(t)

    def tube(self, outer, t, n=32, th0=0.0, th1=2 * pi):
        """Shell following an outer (s, r) profile, t thick inwards."""
        return self.sweep(list(outer) + [(s, r - t) for s, r in reversed(outer)], n, th0, th1)

    def blade(self, s, r0, r1, th, chord, stagger, t=0.012, spans=3):
        rings = []
        for i in range(spans):
            k = i / (spans - 1)
            r = S.lerp(r0, r1, k)
            c, b = S.lerp(chord[0], chord[1], k), S.lerp(stagger[0], stagger[1], k)
            ring = []
            for u, w in ((-0.5, 0), (-0.15, 1), (0.5, 0.1), (-0.15, 0.15)):          # cambered section
                u, w = u * c, w * t
                ax, ta = u * cos(b) - w * sin(b), u * sin(b) + w * cos(b)
                ring.append(self.p(s + ax, r, th + ta / r))
            rings.append(ring)
        return solid(loft(rings))

    def disc(self, s, r, bore, w, n=32):
        """Bevelled disc with a heavier rim and hub."""
        return self.sweep([(s - w, bore), (s - w * 0.4, bore + 0.08), (s - w * 0.4, r - 0.07), (s - w * 0.8, r - 0.03), (s - w * 0.6, r),
                           (s + w * 0.6, r), (s + w * 0.8, r - 0.03), (s + w * 0.4, r - 0.07), (s + w * 0.4, bore + 0.08), (s + w, bore)], n)


def rows(ax, node, s, r0, r1, count, chord, stagger, mat, spans=3, th0=0.0, th1=2 * pi):
    for k in range(count):
        th = 2 * pi * (k + 0.5) / count
        if th0 <= th < th1:
            put(node, ax.blade(s, r0, r1, th, chord, stagger, spans=spans), mat)


# ------------------------------------------------------------ front engines and nozzles
def revolve_scale(k):
    """shape.py spins with many segments; spare copies get fewer."""
    old = S.Mesh.revolve

    def low(self, profile, cx, cy, cz, n=48, *a, **kw):
        return old(self, profile, cx, cy, cz, max(16, int(n * k)) if n >= 40 else max(12, int(n * k)), *a, **kw)
    S.Mesh.revolve = low
    return old


def build_front():
    E = S.FRONT
    old = revolve_scale(0.34)
    nac = S.Mesh().revolve([(E['fan'] + 0.12, 0.66), (0.2, 0.67), (0.01, 0.635), *E['body']], E['x'], 0, S.ENGINE_Z, 64)
    add('_engine', mesh_tris(nac, gl), 'paint')
    add('_engine', mesh_tris(S.Mesh().revolve([(E['body'][-1][0] - 0.02, E['body'][-1][1]), (E['body'][-1][0] - 0.02, 0.3)], E['x'], 0, S.ENGINE_Z, 64), gl), 'dark')
    spare = Axis(E['x'], 0, S.ENGINE_Z)
    put('_engine', spare.sweep([(0.13, 0.01), (0.3, 0.15), (0.67, 0.22), (0.67, 0.01)], 10), 'metal')
    rows(spare, '_engine', E['fan'], 0.19, 0.645, 14, (0.14, 0.17), (0.5, 1.05), 'metal', 2)
    add('_nozzle', mesh_tris(S.nozzle(E, 0, S.ENGINE_Z, True), gl))
    for i, y in enumerate(S.ENGINE_Y, 1):
        for side in (-1, 1):
            if not (i == 4 and side == 1):
                COPIES.setdefault('front__body', []).append(('_engine', (0, 0, side * y)))
                COPIES.setdefault('nozzles__body', []).append(('_nozzle', (0, 0, side * y)))
    S.Mesh.revolve = old
    st = S.stub()
    arm = thin_loft(st, 41, 44, 3, 2)
    for to in (gl, star):
        add('front__body', mesh_tris(arm, to), 'paint')

    ax = Axis(E['x'], S.ENGINE_Y[3], S.ENGINE_Z)
    b, r0 = E['body'], E['mouth']
    put('front__lip', ax.sweep([(0.2, r0 + 0.01), (0.06, r0 + 0.012), (0.01, r0 + 0.035), (0.0, 0.665), (0.05, 0.695), (0.25, 0.745), (0.25, 0.70), (0.2, 0.66)], 36), 'metal')
    body = [(0.25, 0.745)] + [p for p in b if p[0] > 0.25]
    r_at = S.line(b)
    for piece, th0 in (('cowl_top', -pi / 2), ('cowl_bottom', pi / 2)):
        put(f'front__{piece}', ax.tube(body, 0.045, 18, th0, th0 + pi), 'paint')
        put(f'front__{piece}', ax.tube([(0.2, 0.685), (0.67, 0.67)], 0.022, 18, th0, th0 + pi), 'dark')
        for a in (0.2, 0.8):
            k = b[-1][0] * a
            put(f'front__{piece}', ax.sweep([(k - 0.05, r_at(k) - 0.012), (k - 0.04, r_at(k) + 0.012), (k + 0.04, r_at(k) + 0.012), (k + 0.05, r_at(k) - 0.012)], 18, th0, th0 + pi), 'paint')
        for th in (th0, th0 + pi):                                     # ribs along the joint
            for s in (0.7, 2.0, 3.8):
                put(f'front__{piece}', rod(ax.p(s, r_at(s) - 0.06, th), ax.p(s + 0.9, r_at(s + 0.9) - 0.06, th), 0.028, 6), 'metal')
    # nose cone, front bearing struts and inlet guide vanes
    put('front__guide_vanes', ax.sweep([(0.16, 0.005), (0.2, 0.07), (0.28, 0.13), (0.40, 0.19), (0.47, 0.20), (0.47, 0.005)], 28), 'metal')
    rows(ax, 'front__guide_vanes', 0.41, 0.18, 0.62, 20, (0.10, 0.11), (0.15, 0.35), 'metal')
    put('front__guide_vanes', ax.sweep([(0.34, 0.615), (0.34, 0.640), (0.48, 0.640), (0.48, 0.615)], 36), 'metal')
    # nine bladed discs, smaller tips and shorter blades to the rear
    for k in range(9):
        s = 0.58 + k * 0.195
        u = k / 8
        tip, hub = S.lerp(0.600, 0.500, u), S.lerp(0.23, 0.385, u ** 0.8)
        put('front__rotor', ax.disc(s, hub, 0.105, 0.05, 20), 'metal')
        rows(ax, 'front__rotor', s, hub - 0.01, tip, 17 + k, (S.lerp(0.115, 0.08, u), S.lerp(0.095, 0.07, u)), (0.45, 0.95), 'metal', 3 if k < 3 else 2)
        if k < 8:
            put('front__rotor', ax.tube([(s + 0.04, hub - 0.03), (s + 0.155, S.lerp(0.23, 0.385, ((k + 1) / 8) ** 0.8) - 0.03)], 0.025, 18), 'metal')
    # casing halves with the fixed vane rows, carried back over the burners and turbine
    case = [(0.50, 0.632), (2.18, 0.535), (2.42, 0.620), (3.25, 0.620), (3.45, 0.605), (3.98, 0.625)]
    for piece, th0 in (('case_top', -pi / 2), ('case_bottom', pi / 2)):
        node = f'front__{piece}'
        put(node, ax.tube(case, 0.022, 16, th0, th0 + pi), 'frame')
        for s, r in ((0.52, 0.630), (1.35, 0.583), (2.18, 0.535), (2.42, 0.620), (3.25, 0.620), (3.96, 0.624)):
            put(node, ax.sweep([(s - 0.025, r - 0.02), (s - 0.025, r + 0.035), (s + 0.025, r + 0.035), (s + 0.025, r - 0.02)], 16, th0, th0 + pi), 'metal')
        for th in (th0, th0 + pi):
            for (s, r), (t, q) in zip(case, case[1:]):
                put(node, rod(ax.p(s, r + 0.008, th), ax.p(t, q + 0.008, th), 0.022, 6), 'metal')
        lo, hi = (th0 % (2 * pi), th0 % (2 * pi) + pi)
        for k in range(8):
            s = 0.6775 + k * 0.195
            u = (k + 0.5) / 8
            tip, hub = S.lerp(0.600, 0.500, u), S.lerp(0.23, 0.385, u ** 0.8)
            count = 18 + k
            for j in range(count):
                th = 2 * pi * (j + 0.5) / count
                if (th - th0) % (2 * pi) < pi:
                    put(node, ax.blade(s, hub + 0.02, tip + 0.015, th, (0.05, 0.065), (-0.6, -0.4), 0.008, 2), 'dark')
            put(node, ax.tube([(s - 0.025, hub + 0.03), (s + 0.025, hub + 0.033)], 0.018, 12, th0, th0 + pi), 'dark')
    # fourteen flame tubes
    for k in range(14):
        th = 2 * pi * k / 14
        c = ax.p(0, 0.455, th)
        can = Axis(0, c[2], c[1])
        can.x = ax.x
        put('front__burners', can.sweep([(2.34, 0.005), (2.36, 0.045), (2.41, 0.075), (2.50, 0.090), (3.02, 0.090), (3.22, 0.072), (3.33, 0.062), (3.33, 0.048), (3.02, 0.075), (2.50, 0.075), (2.42, 0.062), (2.38, 0.005)], 10), 'hot')
        for s in (2.58, 2.86):
            put('front__burners', can.tube([(s - 0.02, 0.099), (s + 0.02, 0.099)], 0.012, 10), 'metal')
        put('front__burners', rod(ax.p(2.24, 0.57, th), ax.p(2.33, 0.455, th), 0.018, 4), 'metal')
        put('front__burners', rod(can.p(2.30, 0, 0), can.p(2.36, 0, 0), 0.026, 6), 'dark')
    for s, r in ((2.46, 0.555), (3.24, 0.535)):
        put('front__burners', ax.tube([(s - 0.02, r), (s + 0.02, r)], 0.02, 28), 'metal')
    put('front__burners', ax.tube([(2.22, 0.585), (2.27, 0.585)], 0.03, 28), 'metal')       # fuel ring
    # two turbine stages with their guide vanes
    for k, s in enumerate((3.55, 3.82)):
        rows(ax, 'front__turbine', s - 0.11, 0.37, 0.545 + 0.02 * k, 26, (0.075, 0.085), (-0.65, -0.55), 'dark', 2)
        put('front__turbine', ax.tube([(s - 0.14, 0.567 + 0.02 * k), (s - 0.08, 0.567 + 0.02 * k)], 0.022, 28), 'dark')
        put('front__turbine', ax.tube([(s - 0.14, 0.372), (s - 0.08, 0.372)], 0.03, 32), 'dark')
        put('front__turbine', ax.disc(s, 0.385, 0.105, 0.055, 24), 'metal')
        rows(ax, 'front__turbine', s, 0.375, 0.545 + 0.02 * k, 32, (0.085, 0.07), (0.55, 0.95), 'hot', 2)
    # one shaft with its bearing collars
    put('front__shaft', ax.sweep([(0.47, 0.005), (0.47, 0.11), (0.53, 0.11), (0.53, 0.085), (2.2, 0.085), (2.25, 0.125), (2.35, 0.125), (2.4, 0.09), (3.4, 0.09), (3.45, 0.13), (3.52, 0.13), (3.52, 0.10), (3.92, 0.10), (3.92, 0.005)], 24), 'metal')
    for s, r in ((0.60, 0.11), (2.08, 0.115), (3.40, 0.13)):
        put('front__shaft', ax.sweep([(s - 0.04, r - 0.04), (s - 0.04, r + 0.015), (s - 0.025, r + 0.03), (s + 0.025, r + 0.03), (s + 0.04, r + 0.015), (s + 0.04, r - 0.04)], 24), 'dark')
    # jet pipe with its tail cone
    put('front__jet_pipe', ax.tube([(3.99, 0.600), (4.3, 0.55), (5.15, 0.49)], 0.025, 36), 'hot')
    put('front__jet_pipe', ax.sweep([(3.95, 0.005), (3.95, 0.35), (4.2, 0.30), (4.55, 0.17), (4.75, 0.005)], 28), 'dark')
    for th in (0.3, 0.3 + 2 * pi / 3, 0.3 + 4 * pi / 3):
        put('front__jet_pipe', rod(ax.p(4.25, 0.27, th), ax.p(4.25, 0.545, th), 0.03, 6), 'metal')
    for s, r in ((4.0, 0.60), (5.12, 0.492)):
        put('front__jet_pipe', ax.tube([(s - 0.02, r + 0.025), (s + 0.02, r + 0.025)], 0.035, 36), 'metal')
    ENVELOPE['front'] = [ax.sweep([(0.0, 0.0), (0.0, 0.665)] + b[1:] + [(b[-1][0], 0.0)], 48)]

    # the nozzle of the same engine
    end = b[-1][0]
    n4 = S.nozzle(E, S.ENGINE_Y[3], S.ENGINE_Z, True)
    for mat, t in mesh_tris(n4, star):
        hood = t[:, 0].mean() < ax.x - end - 0.25 and t[:, 1].mean() >= S.ENGINE_Z - 0.01 and np.hypot(t[:, 1] - S.ENGINE_Z, t[:, 2] - ax.z).min() > 0.60
        put('nozzles__hood' if hood else 'nozzles__nozzle', [t], mat)
    r = b[-1][1]
    for side in (1, -1):                                               # trunnions at the sides of the ball joint
        th = side * pi / 2
        put('nozzles__pivot', rod(ax.p(end - 0.2, r - 0.15, th), ax.p(end - 0.2, r - 0.02, th), 0.08, 16), 'metal')
        put('nozzles__pivot', rod(ax.p(end - 0.2, r - 0.09, th), ax.p(end - 0.2, r - 0.045, th), 0.15, 20), 'dark')
    put('nozzles__pivot', ax.sweep([(end - 0.40, 0.625), (end - 0.37, 0.668), (end - 0.31, 0.668), (end - 0.28, 0.625)], 40), 'dark')   # seal ring
    put('nozzles__pipe', ax.tube([(end - 1.45, 0.50), (end - 0.45, 0.50)], 0.025, 36), 'hot')
    for s in (end - 1.42, end - 0.48):
        put('nozzles__pipe', ax.tube([(s - 0.025, 0.55), (s + 0.025, 0.55)], 0.06, 36), 'metal')
    put('nozzles__actuator', rod(ax.p(end - 1.6, 0.66, pi), ax.p(end - 0.75, 0.66, pi), 0.085, 14), 'dark')
    put('nozzles__actuator', rod(ax.p(end - 0.75, 0.66, pi), ax.p(end - 0.22, 0.60, pi), 0.042, 10), 'metal')
    for s, rr in ((end - 1.6, 0.66), (end - 0.22, 0.60)):
        put('nozzles__actuator', rod(ax.p(s, rr, pi - 0.2), ax.p(s, rr, pi + 0.2), 0.065, 12), 'metal')
    ENVELOPE['nozzles'] = ENVELOPE['front']


# ------------------------------------------------------------ tail cruise engines
def build_cruise():
    y, z = S.CRUISE['tail']
    E = S.CRUISER | {'x': S.CRUISE_X['tail']}
    old = revolve_scale(0.3)
    add('cruise__body', mesh_tris(S.nacelle(E, y, z), gl))
    rows(Axis(E['x'], -y, z), 'cruise__body', E['fan'], 0.19, 0.645, 16, (0.14, 0.17), (0.5, 1.05), 'metal', 2)
    put('cruise__body', Axis(E['x'], -y, z).sweep([(0.6, 0.01), (0.8, 0.16), (1.12, 0.22), (1.12, 0.01)], 10), 'metal')
    add('cruise__body', mesh_tris(S.nozzle(E, y, z), gl))
    add('cruise__body', mesh_tris(S.cover(E, y, z), gl))
    add('cruise__body', mesh_tris(S.saddle(y, z), gl))
    add('cruise__deflector', mesh_tris(S.cover(E, y, z), star))
    S.Mesh.revolve = old
    add('cruise__pipe', mesh_tris(S.nozzle(E, y, z), star))
    add('cruise__mount', mesh_tris(S.saddle(y, z), star))
    ax = Axis(E['x'], y, z)
    b, r0 = E['body'], E['mouth']
    lip = [(0.2, r0 + 0.01), (0.06, r0 + 0.012), (0.01, r0 + 0.035), (0.0, 0.78), (0.05, 0.81), (0.3, 0.86)]
    body = [p for p in b if p[0] >= 0.3]
    r_at = S.line(b)
    for piece, th0 in (('cowl_top', -pi / 2), ('cowl_bottom', pi / 2)):
        node = f'cruise__{piece}'
        put(node, ax.sweep(lip + [(0.3, 0.80), (0.2, 0.76)], 20, th0, th0 + pi), 'metal')
        put(node, ax.tube(body, 0.045, 20, th0, th0 + pi), 'paint')
        put(node, ax.tube([(0.2, 0.775), (1.12, 0.69)], 0.022, 20, th0, th0 + pi), 'dark')
        for a in (0.2, 0.8):
            k = b[-1][0] * a
            put(node, ax.sweep([(k - 0.05, r_at(k) - 0.012), (k - 0.04, r_at(k) + 0.012), (k + 0.04, r_at(k) + 0.012), (k + 0.05, r_at(k) - 0.012)], 20, th0, th0 + pi), 'paint')
        for th in (th0, th0 + pi):
            put(node, rod(ax.p(1.2, 0.85, th), ax.p(6.8, 0.85, th), 0.03, 6), 'metal')
    # a compact VD-7
    node = 'cruise__engine'
    put(node, ax.sweep([(0.62, 0.005), (0.7, 0.10), (0.85, 0.18), (1.0, 0.21), (1.12, 0.22), (1.12, 0.005)], 24), 'metal')
    rows(ax, node, 1.02, 0.19, 0.645, 20, (0.11, 0.14), (0.45, 1.0), 'metal', 2)
    put(node, ax.tube([(0.92, 0.675), (1.3, 0.665)], 0.022, 32), 'metal')
    put(node, ax.sweep([(1.18, 0.005), (1.18, 0.60), (2.85, 0.47), (2.85, 0.005)], 32), 'frame')
    for s in (1.22, 1.55, 1.9, 2.25, 2.6, 2.83):
        r = S.lerp(0.60, 0.47, (s - 1.18) / 1.67)
        put(node, ax.tube([(s - 0.025, r + 0.035), (s + 0.025, r + 0.031)], 0.05, 32), 'metal')
    put(node, ax.sweep([(2.85, 0.005), (2.85, 0.28), (4.0, 0.28), (4.0, 0.005)], 24), 'dark')
    for k in range(14):
        th = 2 * pi * k / 14
        put(node, rod(ax.p(2.86, 0.44, th), ax.p(3.0, 0.46, th), 0.05, 8, 0.095), 'hot')
        put(node, rod(ax.p(3.0, 0.46, th), ax.p(3.75, 0.46, th), 0.095, 8), 'hot')
        put(node, rod(ax.p(3.75, 0.46, th), ax.p(3.98, 0.45, th), 0.095, 8, 0.06), 'hot')
    put(node, ax.sweep([(3.98, 0.005), (3.98, 0.585), (4.45, 0.60), (4.45, 0.005)], 32), 'metal')
    for s in (4.0, 4.43):
        put(node, ax.tube([(s - 0.025, 0.64), (s + 0.025, 0.64)], 0.06, 32), 'dark')
    put(node, ax.sweep([(4.45, 0.005), (4.45, 0.36), (4.75, 0.28), (5.2, 0.005)], 24), 'dark')
    # afterburner: pipe cut open a quarter so the flame holders show
    node = 'cruise__afterburner'
    put(node, ax.tube([(5.35, 0.60), (6.0, 0.70), (8.2, 0.70), (8.72, 0.60)], 0.025, 32, pi * 0.75, pi * 2.25), 'hot')
    for s, r in ((5.9, 0.46), (5.9, 0.24)):
        put(node, ax.sweep([(s, r), (s + 0.16, r + 0.055), (s + 0.14, r), (s + 0.16, r - 0.055)], 36), 'dark')
    for k in range(8):
        th = 2 * pi * k / 8 + 0.2
        put(node, rod(ax.p(5.75, 0.05, th), ax.p(5.75, 0.69, th), 0.022, 6), 'metal')
    put(node, ax.sweep([(5.6, 0.005), (5.65, 0.09), (5.9, 0.10), (6.1, 0.005)], 20), 'metal')
    for s in (6.8, 7.5, 8.2):
        put(node, ax.tube([(s - 0.02, 0.73), (s + 0.02, 0.73)], 0.035, 32, pi * 0.75, pi * 2.25), 'metal')
    ENVELOPE['cruise'] = [ax.sweep([(0.0, 0.005), (0.0, 0.78)] + b[1:] + [(b[-1][0], 0.005)], 48)]

    # heat shield on both faces of the rudder, where the jets strike
    for side in (1, -1):
        rows_ = []
        for zz in np.linspace(10.6, 12.8, 7):
            a, bk = S.hinge(zz) + 0.36, 78.0 + 0.925 * (zz - 3.35)
            w = S.HINGE_HALF - 0.03
            rows_.append([gl((x, side * (S.lerp(w, 0.02, (x - a) / (bk - a)) + 0.03), zz)) for x in np.linspace(a + 0.02, a + min(3.0, (bk - a) * 0.8), 6)])
        tr = loft(rows_, closed=False, caps=False)
        tr = np.array(tr)
        normal_z = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0])[:, 2].sum()
        if normal_z * -side < 0:
            tr = tr[:, ::-1]
        shell('cruise__shield', list(tr), 'hot', 0.02, 'hot')


# ------------------------------------------------------------ fin and rudder
def build_fin():
    for piece, m in (('rudder_lower', S.rudder(2.0, 7.0, 3.35)), ('rudder_upper', S.rudder(7.08, 13.1))):
        add(f'fin__{piece}', mesh_tris(m), 'paint')
    add('fin__cap', mesh_tris(S.rudder(13.16, S.FIN_TOP)), 'paint')
    old = revolve_scale(0.8)
    add('fin__cap', mesh_tris(S.pod()), 'paint')
    S.Mesh.revolve = old

    env = ENVELOPE['hull'][0]                                          # measured on the skin as built, which cuts inside the smooth shape
    a, e1, e2 = env[:, 0], env[:, 1] - env[:, 0], env[:, 2] - env[:, 0]
    h = np.cross((0, 0, 1.0), e2)
    det = (e1 * h).sum(1)
    ok = np.abs(det) > 1e-9
    a, e1, e2, h, det = a[ok], e1[ok], e2[ok], h[ok], det[ok]

    def skin(x, z):
        o = np.array(gl((x, 0, z))) - a
        u = (o * h).sum(1) / det
        q = np.cross(o, e1)
        v = q[:, 2] / det
        t = (e2 * q).sum(1) / det
        hit = t[(u >= 0) & (v >= 0) & (u + v <= 1)]
        return float(hit.max()) if len(hit) else 0.0

    def half(x, z, d=0.07):
        return max(0.015, min(skin(x + dx, z + dz) for dx in (-0.2, 0, 0.2) for dz in (-0.06, 0.06)) - d)

    for u in (0.2, 0.42, 0.62, 0.8):
        rings = []
        for z in S.spread(7.45, 14.4, 16):
            x = S.lerp(S.fin_lead(z), S.hinge(z), u)
            rings.append([gl((x - 0.11, -half(x - 0.11, z), z)), gl((x + 0.11, -half(x + 0.11, z), z)), gl((x + 0.11, half(x + 0.11, z), z)), gl((x - 0.11, half(x - 0.11, z), z))])
        put('fin__spars', solid(loft(rings)), 'metal')
    for z in np.linspace(7.8, 14.2, 9):
        x0, x1 = S.fin_lead(z) + 0.6, S.hinge(z) - 0.35
        st = S.spread(x0, x1, 12)
        out = [(x, -half(x, z)) for x in st] + [(x, half(x, z)) for x in reversed(st)]
        inn = [(x, -max(0.01, half(x, z) - 0.17)) for x in st] + [(x, max(0.01, half(x, z) - 0.17)) for x in reversed(st)]
        ring = lambda o, d: [gl((x, y, z + d)) for x, y in o]
        put('fin__ribs', solid(loft([ring(out, -0.07), ring(out, 0.07), ring(inn, 0.07), ring(inn, -0.07), ring(out, -0.07)], caps=False)), 'frame')
    for z in (3.6, 5.6, 8.2, 10.4, 12.4):
        x = S.hinge(z) + 0.22
        axis = np.array((S.SLOPE, 0, 1.0)) / sqrt(S.SLOPE ** 2 + 1)
        p = lambda k: gl((x + axis[0] * k, 0, z + axis[2] * k))
        put('fin__hinges', rod(p(-0.3), p(0.3), 0.11, 14), 'dark')
        for k in (-0.34, 0.34):
            put('fin__hinges', rod(p(k - 0.05), p(k + 0.05), 0.17, 14), 'metal')
        put('fin__hinges', box(gl((x - 0.25, 0, z)), (0.45, 0.12, 0.16)), 'metal')
    ENVELOPE['fin'] = ENVELOPE['hull'] + [np.array([t for _, t in mesh_tris(S.rudder(a, b, c))]) for a, b, c in ((2.0, 7.0, 3.35), (7.08, 13.1, None))]


# ------------------------------------------------------------ tailplane


def build_stab():
    hinge_x = lambda y: S.elev_hinge(y) if 2.3 < y < 11.1 else 92.0
    main = S.spread(0, 2.3, 3) + S.spread(2.32, 11.08, 8) + [11.1] + S.spread(11.12, 15.0, 4)

    for label, ys in (('main', main), ('tip', S.spread(15.0, 18.5, 5))):
        m = S.tail_panel(ys, S.tail_lead, hinge_x)
        n = len(m.v) // len(ys)
        half = (n - 1) // 2
        cap0 = len(m.f) - 2
        for to in (gl, star):
            allt, tags = [], []
            for k, f in enumerate(m.f):
                tag = 'cap0' if k == cap0 else 'cap1' if k == cap0 + 1 else 'skin_upper' if k % n < half else 'skin_lower'
                for t in fan_tris([to(m.v[i]) for i in f]):
                    allt.append(t)
                    tags.append(tag)
            a = np.array(allt)
            if volume(a) < 0:
                a = a[:, ::-1]
            ENVELOPE.setdefault('stab', []).append(a)
            if label == 'tip':
                put('stab__tips', a, 'paint')
                continue
            for piece in ('skin_upper', 'skin_lower'):
                shell(f'stab__{piece}', [t for t, g in zip(a, tags) if g == piece], 'paint', 0.022)

    def zs(y, x, d):
        le = S.tail_lead(y)
        c = 92.0 - le
        h = max(0.055 * c * S.thick((x - le) / c), 0.012)
        return S.tail_z(y), max(0.012, h - d)

    for side in (1, -1):
        for u in (0.14, 0.33, 0.52, 0.68):
            rings = []
            for y in [1.2, 2.5, 6.0, 11.0, 14.85]:
                le = S.tail_lead(y)
                x = le + u * (92.0 - le)
                zc, h = zs(y, x, 0.05)
                rings.append([gl((x - 0.09, side * y, zc - h)), gl((x + 0.09, side * y, zc - h)), gl((x + 0.09, side * y, zc + h)), gl((x - 0.09, side * y, zc + h))])
            put('stab__spars', solid(loft(rings)), 'metal')
        for y in np.linspace(1.25, 14.6, 9):
            le = S.tail_lead(y)
            a, b = le + 0.3, min(S.elev_hinge(y) - 0.15, 91.0)
            st = S.spread(a, b, 8)
            out = [(x, zs(y, x, 0.04)[0] - zs(y, x, 0.04)[1]) for x in st] + [(x, sum(zs(y, x, 0.04))) for x in reversed(st)]
            inn = [(x, zs(y, x, 0.17)[0] - zs(y, x, 0.17)[1]) for x in st] + [(x, sum(zs(y, x, 0.17))) for x in reversed(st)]
            ring = lambda o, d: [gl((x, side * (y + d), z)) for x, z in o]
            put('stab__ribs', solid(loft([ring(out, -0.035), ring(out, 0.035), ring(inn, 0.035), ring(inn, -0.035), ring(out, -0.035)], caps=False)), 'frame')
    for to in (gl, star):
        add('stab__elevators', mesh_tris(S.elevator(), to), 'paint')


def build():
    NODES.clear()
    COPIES.clear()
    ENVELOPE.clear()
    rings, xs = build_hull()
    build_hull_inside(rings, xs)
    build_wings()
    build_flaps()
    build_floats()
    build_front()
    build_cruise()
    build_fin()
    build_stab()


# ------------------------------------------------------------ glTF
def smooth(tris):
    """Indexed vertices with normals, split where faces meet at more than 35 degrees."""
    a = np.asarray(tris, float)
    fn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    ln = np.linalg.norm(fn, axis=1)
    a, fn, ln = a[ln > 1e-8], fn[ln > 1e-8], ln[ln > 1e-8]
    v, f = weld(a, 5e-4)
    unit = fn / ln[:, None]
    at = [[] for _ in v]
    for i, tri in enumerate(f):
        for c in range(3):
            at[tri[c]].append((i, c))
    limit = cos(35 * pi / 180)
    pos, nrm, idx = [], [], np.zeros_like(f)
    for k, uses in enumerate(at):
        groups = []
        for i, c in sorted(uses, key=lambda u: -ln[u[0]]):
            for g in groups:
                if np.dot(unit[i], g[1]) > limit:
                    g[0].append((i, c))
                    g[2] += fn[i]
                    break
            else:
                groups.append([[(i, c)], unit[i], fn[i].copy()])
        for members, _, total in groups:
            for i, c in members:
                idx[i, c] = len(pos)
            pos.append(v[k])
            nrm.append(total / max(np.linalg.norm(total), 1e-12))
    keep = (idx[:, 0] != idx[:, 1]) & (idx[:, 1] != idx[:, 2]) & (idx[:, 2] != idx[:, 0])
    return np.array(pos), np.array(nrm), idx[keep]


def write():
    blob = bytearray()
    gltf = {'asset': {'version': '2.0', 'generator': 'render/km/apart.py'}, 'extensionsUsed': ['KHR_mesh_quantization'], 'extensionsRequired': ['KHR_mesh_quantization'],
            'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [],
            'materials': [{'name': m, 'pbrMetallicRoughness': {'metallicFactor': 0.1, 'roughnessFactor': 0.8}} for m in MATS]}

    def view(data, target, stride=None):
        while len(blob) % 4:
            blob.append(0)
        bv = {'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data), 'target': target}
        if stride:
            bv['byteStride'] = stride
        blob.extend(data)
        gltf['bufferViews'].append(bv)
        return len(gltf['bufferViews']) - 1

    def acc(bv, ct, count, kind, **extra):
        gltf['accessors'].append({'bufferView': bv, 'componentType': ct, 'count': count, 'type': kind, **extra})
        return len(gltf['accessors']) - 1

    total = 0
    made = {}
    for name in sorted(NODES):
        allp = np.array([t for _, t in NODES[name]])
        mid = (allp.reshape(-1, 3).max(0) + allp.reshape(-1, 3).min(0)) / 2
        scale = float(np.abs(allp.reshape(-1, 3) - mid).max())
        prims = []
        for mat in MATS:
            tr = [t for m, t in NODES[name] if m == mat]
            if not tr:
                continue
            p, n, f = smooth(tr)
            if not len(f):
                continue
            total += len(f)
            q = np.zeros((len(p), 4), np.int16)
            q[:, :3] = np.round((p - mid) / scale * 32767)
            qn = np.zeros((len(p), 4), np.int8)
            qn[:, :3] = np.round(n * 127)
            a_p = acc(view(q.tobytes(), 34962, 8), 5122, len(p), 'VEC3', normalized=True, min=q[:, :3].min(0).tolist(), max=q[:, :3].max(0).tolist())
            a_n = acc(view(qn.tobytes(), 34962, 4), 5120, len(p), 'VEC3', normalized=True)
            wide = len(p) > 65535
            a_i = acc(view(f.astype(np.uint32 if wide else np.uint16).tobytes(), 34963), 5125 if wide else 5123, f.size, 'SCALAR')
            prims.append({'attributes': {'POSITION': a_p, 'NORMAL': a_n}, 'indices': a_i, 'material': MATS.index(mat)})
        gltf['meshes'].append({'name': name.strip('_'), 'primitives': prims})
        node = {'mesh': len(gltf['meshes']) - 1, 'translation': mid.tolist(), 'scale': [scale] * 3}
        made[name] = (node, sum(gltf['accessors'][q['indices']]['count'] // 3 for q in prims))
        if not name.startswith('_') and name not in COPIES:
            gltf['scenes'][0]['nodes'].append(len(gltf['nodes']))
            gltf['nodes'].append({'name': name, **node})
    drawn = total - sum(n for k, (_, n) in made.items() if k.startswith('_'))
    for name, list_ in COPIES.items():                                # a group: its own mesh plus the shared ones
        children = []
        for mesh, off in ([(name, (0, 0, 0))] if name in made else []) + list_:
            node, n = made[mesh]
            drawn += n if mesh != name else 0
            children.append(len(gltf['nodes']))
            gltf['nodes'].append({**node, 'translation': [a + b for a, b in zip(node['translation'], off)]})
        gltf['scenes'][0]['nodes'].append(len(gltf['nodes']))
        gltf['nodes'].append({'name': name, 'children': children})
    while len(blob) % 4:
        blob.append(0)
    gltf['buffers'] = [{'byteLength': len(blob)}]
    js = json.dumps(gltf, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    GLB.parent.mkdir(parents=True, exist_ok=True)
    GLB.write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + blob)
    print(f"{GLB.name}: {drawn} triangles drawn ({total} stored), {GLB.stat().st_size / 1e6:.2f} MB, {len(gltf['scenes'][0]['nodes'])} named nodes")


def read():
    """The written file again: node -> [(material, triangles)]."""
    d = GLB.read_bytes()
    n = struct.unpack_from('<I', d, 12)[0]
    g, blob = json.loads(d[20:20 + n]), d[28 + n:]

    def arr(i):
        a = g['accessors'][i]
        bv = g['bufferViews'][a['bufferView']]
        dt = {5122: np.int16, 5120: np.int8, 5123: np.uint16, 5125: np.uint32}[a['componentType']]
        raw = np.frombuffer(blob, dt, bv['byteLength'] // np.dtype(dt).itemsize, bv['byteOffset'])
        return raw.reshape(a['count'], -1) if a['type'] != 'SCALAR' else raw

    def prims(node):
        return [(g['materials'][p['material']]['name'],
                 (arr(p['attributes']['POSITION'])[:, :3] / 32767 * node['scale'][0] + node['translation'])[arr(p['indices']).reshape(-1, 3)])
                for p in g['meshes'][node['mesh']]['primitives']]

    out = {}
    for i in g['scenes'][0]['nodes']:
        node = g['nodes'][i]
        out[node['name']] = [x for c in node.get('children', [i]) for x in prims(g['nodes'][c])]
    return out


# ------------------------------------------------------------ checks
def inside_mesh(pts, mesh):
    """Parity of a ray from each point, in a slightly tilted direction."""
    d = np.array((0.0123, 0.9999, 0.0071))
    a, e1, e2 = mesh[:, 0], mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]
    h = np.cross(d, e2)
    det = np.einsum('ij,ij->i', e1, h)
    ok = np.abs(det) > 1e-10
    a, e1, e2, h, det = a[ok], e1[ok], e2[ok], h[ok], det[ok]
    out = []
    for p in pts:
        s = p - a
        u = np.einsum('ij,ij->i', s, h) / det
        q = np.cross(s, e1)
        v = q @ d / det
        t = np.einsum('ij,ij->i', e2, q) / det
        out.append(((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)).sum() % 2 == 1)
    return np.array(out)


def check():
    build()
    data = json.loads(JSON.read_text(encoding='utf-8'))
    file = read()
    listed = {f"{p['id']}__{q['id']}": q for p in data['parts'] for q in p['pieces']}
    named = {n for n in file if not n.endswith('__body')}
    print('in model, not in parts.json:', sorted(named - set(listed)) or 'none')
    print('in parts.json, not in model:', sorted(set(listed) - named) or 'none')
    print('triangles', sum(len(t) for n in file.values() for _, t in n), 'bytes', GLB.stat().st_size)
    print('materials outside the list:', sorted({m for n in file.values() for m, _ in n} - set(MATS)) or 'none')
    pts = {n: np.concatenate([t for _, t in v]).reshape(-1, 3) for n, v in file.items()}
    print('inside pieces that stray from the closed skin (share of sampled points outside):')
    bad = 0
    for name, q in listed.items():
        if not q['inside'] or name not in pts:
            continue
        part = name.split('__')[0]
        p = np.unique(np.round(pts[name], 3), axis=0)
        p = p[::max(1, len(p) // 600)]
        ok = np.zeros(len(p), bool)
        for env in ENVELOPE.get(part, []):
            ok |= inside_mesh(p, env)
        lo = np.min([e.reshape(-1, 3).min(0) for e in ENVELOPE[part]], axis=0)
        hi = np.max([e.reshape(-1, 3).max(0) for e in ENVELOPE[part]], axis=0)
        out_box = ((p < lo - 0.02) | (p > hi + 0.02)).any(1).mean()
        if (~ok).mean() > 0.01 or out_box > 0:
            bad += 1
            print(f'   {name}: {(~ok).mean():.0%} outside the skin, {out_box:.0%} outside its box')
    print('   none' if not bad else '')
    for part in data['parts']:
        boxes = {}
        for q in part['pieces']:
            p = pts.get(f"{part['id']}__{q['id']}")
            if p is not None:
                boxes[q['id']] = (p.min(0) + q['move'], p.max(0) + q['move'])
        shut = np.concatenate([pts[f"{part['id']}__{q['id']}"] for q in part['pieces']])
        lo, hi = np.min([b[0] for b in boxes.values()], 0), np.max([b[1] for b in boxes.values()], 0)
        ratio = (hi - lo).max() / (shut.max(0) - shut.min(0)).max()
        over = []
        ids = list(boxes)
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                inter = np.minimum(boxes[a][1], boxes[b][1]) - np.maximum(boxes[a][0], boxes[b][0])
                if (inter > 0).all():
                    share = np.prod(inter) / min(np.prod(np.maximum(boxes[k][1] - boxes[k][0], 0.05)) for k in (a, b))
                    if share > 0.3:
                        over.append(f'{a}+{b} {share:.0%}')
        print(f"{part['id']}: open/closed size {ratio:.2f}; heavy box overlaps: {', '.join(over) or 'none'}")


# ------------------------------------------------------------ pictures
LOOKS = {'paint': (0xc9, 0xce, 0xd0), 'lower': (0x6f, 0x8a, 0x7c), 'red': (0x8f, 0x3f, 0x38), 'dark': (0x2b, 0x34, 0x38), 'glass': (0x1d, 0x3a, 0x47),
         'metal': (0x8f, 0x99, 0x9f), 'hot': (0x7d, 0x5d, 0x44), 'frame': (0xa8, 0xbd, 0xa3), 'fuel': (0xd8, 0x90, 0x1f)}


def picture(path, items, yaw, tilt, size=(1200, 700), fit=None):
    from PIL import Image
    w, h = size[0] * 2, size[1] * 2
    y, t = yaw * pi / 180, tilt * pi / 180
    eye = np.array((cos(t) * cos(y), sin(t), cos(t) * sin(y)))
    right = np.array((sin(y), 0, -cos(y)))
    up = np.cross(eye, right)
    basis = np.stack([right, up, eye])
    allp = np.concatenate([t_.reshape(-1, 3) for _, t_ in items])
    c = (allp.max(0) + allp.min(0)) / 2
    pr = (allp - c) @ basis.T
    dist = 3.5 * np.abs(pr).max()
    proj = pr[:, :2] * (dist / (dist - pr[:, 2]))[:, None]
    lo, hi = proj.min(0), proj.max(0)
    k = 0.94 * min(w / (hi[0] - lo[0]), h / (hi[1] - lo[1]))
    mid = (lo + hi) / 2
    img = np.zeros((h, w, 3), np.uint8)
    img[:] = (10, 38, 46)
    depth = np.full((h, w), -1e18)
    lights = [(np.array((60, 90, 45.0)), 0.55, np.array((1, 0.95, 0.9))), (np.array((-70, 25, -60.0)), 0.3, np.array((0.65, 0.85, 0.9)))]
    for mat, tris in items:
        p = (tris.reshape(-1, 3) - c) @ basis.T
        f = (dist / (dist - p[:, 2]))
        sx = ((p[:, 0] * f - mid[0]) * k + w / 2).reshape(-1, 3)
        sy = (h / 2 - (p[:, 1] * f - mid[1]) * k).reshape(-1, 3)
        sz = p[:, 2].reshape(-1, 3)
        nr = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        nr /= np.maximum(np.linalg.norm(nr, axis=1), 1e-12)[:, None]
        front = nr @ eye > -0.05
        light = 0.42 + 0.12 * nr[:, 1]
        col = np.outer(light, np.ones(3))
        for d, s, tint in lights:
            col += np.outer(np.maximum(0, nr @ (d / np.linalg.norm(d))) * s, tint)
        col = np.clip(col * LOOKS[mat], 0, 255).astype(np.uint8)
        for i in np.nonzero(front)[0]:
            x, yy, z = sx[i], sy[i], sz[i]
            x0, x1 = max(int(x.min()), 0), min(int(x.max()) + 1, w - 1)
            y0, y1 = max(int(yy.min()), 0), min(int(yy.max()) + 1, h - 1)
            den = (yy[1] - yy[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (yy[0] - yy[2])
            if x1 < x0 or y1 < y0 or abs(den) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            a = ((yy[1] - yy[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - yy[2])) / den
            b = ((yy[2] - yy[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - yy[2])) / den
            g = 1 - a - b
            m = (a >= -1e-6) & (b >= -1e-6) & (g >= -1e-6)
            zz = a * z[0] + b * z[1] + g * z[2]
            win = m & (zz > depth[y0:y1 + 1, x0:x1 + 1])
            depth[y0:y1 + 1, x0:x1 + 1][win] = zz[win]
            img[y0:y1 + 1, x0:x1 + 1][win] = col[i]
    Image.fromarray(img).resize(size, Image.LANCZOS).save(path)


def stills(which):
    data = json.loads(JSON.read_text(encoding='utf-8'))
    file = read()
    OUT.mkdir(parents=True, exist_ok=True)
    inside = {f"{p['id']}__{q['id']}" for p in data['parts'] for q in p['pieces'] if q['inside']}
    if not which or 'craft' in which:
        outer = [x for n, v in file.items() if n not in inside for x in v]
        for name, yaw, tilt in (('front', 40, 14), ('side', 90, 4), ('above', 140, 45)):
            picture(OUT / f'craft_{name}.png', outer, yaw, tilt)
    for p in data['parts']:
        if which and p['id'] not in which:
            continue
        for state, k in (('closed', 0), ('open', 1)):
            items = []
            for q in p['pieces']:
                if k or not q['inside']:
                    items += [(m, t + np.array(q['move']) * k) for m, t in file[f"{p['id']}__{q['id']}"]]
            picture(OUT / f"{p['id']}_{state}.png", items, p['look']['yaw'], p['look']['tilt'])


if __name__ == '__main__':
    if '--check' in sys.argv:
        check()
    elif '--stills' in sys.argv:
        stills(sys.argv[sys.argv.index('--stills') + 1:])
    else:
        build()
        write()
