"""Shape of the KM as plain numbers. No Blender calls here.

Measured from six photographs solved together with the Commons three-view (content/references.md).
Where the photographs and the drawing disagree, the photographs win.
Working axes: x = metres aft of the nose, y = metres to port, z = metres above the keel.
`parts()` returns the craft in Blender axes: +X forward, +Y port, +Z up, origin on the
keel, 46 m behind the nose.
"""
from math import cos, sin, pi, sqrt, hypot

LENGTH = 92.0
ENGINE_Y = (5.33, 7.10, 8.87, 10.64)
ENGINE_Z = 7.0
CRUISE = {'tail': (1.62, 11.7), 'mast': (1.12, 10.2)}      # where the two cruise engines sit: metres out, metres up
CRUISE_Z = CRUISE['mast'][1]
WING_BACK = -2.0                                   # the photographs put the wing 2 m ahead of the drawing
WING_HINGE = 44.1 + WING_BACK


# ---------------------------------------------------------------- small helpers
def lerp(a, b, t):
    return a + (b - a) * t


def curve(pts):
    """Smooth curve through points that never overshoots them (monotone cubic)."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]) for i in range(1, n - 1)] + [d[-1]]

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = next(k for k in range(n - 1) if x <= xs[k + 1])
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        return ((2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * h * m[i]
                + (-2 * t**3 + 3 * t**2) * ys[i + 1] + (t**3 - t**2) * h * m[i + 1])
    return f


def line(pts):
    """Straight segments through points."""
    def f(x):
        if x <= pts[0][0]:
            return pts[0][1]
        for (a, p), (b, q) in zip(pts, pts[1:]):
            if x <= b:
                return lerp(p, q, (x - a) / (b - a))
        return pts[-1][1]
    return f


def spread(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def thick(u):
    """Thickness along the chord, 0 to 1 and back, blunt at the front (NACA four-digit)."""
    return max(0.0, 0.2969 * sqrt(max(u, 0)) - 0.1260 * u - 0.3516 * u**2 + 0.2843 * u**3 - 0.1036 * u**4) * 10


class Mesh:
    """Vertices, faces, a material name per face, and the edges that stay sharp."""

    def __init__(self, pivot=None, axis=None):
        self.v, self.f, self.m, self.sharp = [], [], [], set()
        self.pivot, self.axis, self.open = pivot, axis, False

    def loft(self, rings, mat='paint', closed=True, caps=(True, True), sharp=(), sharp_rings=(), pick=None):
        """Skin a list of equal-length rings of points."""
        base, n = len(self.v), len(rings[0])
        for r in rings:
            assert len(r) == n, 'rings differ in length'
            self.v += r
        at = lambda i, j: base + i * n + j % n
        for i in range(len(rings) - 1):
            for j in range(n if closed else n - 1):
                self.f.append((at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)))
                self.m.append(pick(i, j) if pick else mat)
            for j in sharp:
                self.sharp.add(frozenset((at(i, j), at(i + 1, j))))
        for i in list(sharp_rings) + ([0] if caps[0] else []) + ([len(rings) - 1] if caps[1] else []):
            for j in range(n if closed else n - 1):
                self.sharp.add(frozenset((at(i, j), at(i, j + 1))))
        if closed and caps[0]:
            self.f.append(tuple(at(0, j) for j in reversed(range(n))))
            self.m.append(mat)
        if closed and caps[1]:
            self.f.append(tuple(at(len(rings) - 1, j) for j in range(n)))
            self.m.append(mat)
        return self

    def revolve(self, profile, cx, cy, cz, n=48, mat='paint', caps=(False, False), sharp_rings=(), pick=None, axis='x'):
        """Spin (position, radius) pairs around a line along x, or up z."""
        rings = []
        for a, r in profile:
            ring = []
            for k in range(n):
                t = 2 * pi * k / n
                ring.append((cx + a, cy + r * cos(t), cz + r * sin(t)) if axis == 'x' else (cx + r * cos(t), cy + r * sin(t), cz + a))
            rings.append(ring)
        return self.loft(rings, mat, True, caps, (), sharp_rings, pick)

    def mirrored(self):
        o = Mesh(self.pivot and (self.pivot[0], -self.pivot[1], self.pivot[2]), self.axis and (-self.axis[0], self.axis[1], -self.axis[2]))
        o.v = [(x, -y, z) for x, y, z in self.v]
        o.f = [tuple(reversed(f)) for f in self.f]
        o.m, o.sharp = list(self.m), set(self.sharp)
        return o


# ---------------------------------------------------------------- hull
STEP = 52.7
keel_fore = curve([(0, 4.12), (1.0, 3.62), (1.9, 3.08), (3.06, 2.52), (5.35, 1.3), (6.8, 0.75), (9.5, 0.3), (13.4, 0.02), (17, 0), (STEP, 0)])
keel_aft = line([(STEP, 0.0), (53.6, 0.5), (61.3, 0.85), (74.4, 1.9)])
chine = curve([(0, 4.15), (1.0, 3.66), (2.5, 3.52), (4, 3.36), (6, 3.22), (8, 3.08), (10, 2.93), (12.5, 2.78), (15, 2.6), (18, 2.42), (30, 2.3), (50, 2.2), (62, 2.2), (74.4, 2.35)])
foot = curve([(0, 0.03), (1.0, 0.13), (2.5, 0.60), (4, 1.10), (6, 1.52), (8, 1.90), (10, 2.18), (12.6, 2.38), (16, 2.5), (40, 2.5), (46, 2.35), (55, 2.0), (63, 1.55), (69.6, 1.15), (74.4, 0.8)])   # half width where the side meets the bottom
half = curve([(0, 0.04), (0.5, 0.22), (1.55, 0.52), (3, 0.93), (5, 1.44), (7.5, 1.95), (10, 2.32), (12.6, 2.5), (16, 2.53), (40, 2.5), (46, 2.35), (55, 2.0), (63, 1.55), (69.6, 1.15), (74.4, 0.8)])   # half width at the widest
level = curve([(0, 4.17), (3, 4.2), (7.5, 4.2), (10, 4.0), (14, 3.3), (18, 2.42), (74.4, 2.35)])     # height of the widest line
square = curve([(0, 2.0), (8, 2.1), (12, 2.4), (18, 3.2), (48, 3.2), (58, 2.5), (66, 2.0), (74.4, 1.9)])   # 2 is round, higher is boxier
rail_out = curve([(0.72, 0.01), (0.80, 0.09), (0.95, 0.17), (1.4, 0.34), (2.5, 0.78), (4, 1.41), (6, 1.80), (8, 2.13), (10, 2.40), (12.5, 2.58), (15, 2.68), (17.6, 2.70)])   # the two sides meet ahead of the stem
SLOPE = 1.057                                      # the rudder hinge leans aft by this much per metre up


def hinge(z):
    return 73.2 + SLOPE * (z - 2.55)


FIN_TOP = 14.85
HINGE_HALF = 0.46
HULL_END = hinge(1.9)
crown = curve([(0, 4.22), (0.46, 4.42), (1.16, 4.62), (1.91, 4.80), (2.74, 4.93), (3.65, 5.09), (5.03, 5.33), (6.21, 5.57), (7.0, 5.78), (7.7, 6.06), (8.6, 6.42), (10.4, 6.78), (12, 6.91), (50, 6.92), (60, 6.95), (68, 7.1), (74.4, 7.4)])
fin_lead = curve([(6.95, 50.6), (7.1, 52.4), (7.35, 54.4), (7.9, 57.6), (8.3, 60.4), (8.95, 63.1), (9.8, 65.9), (10.6, 67.8), (11.95, 70.8), (13.1, 73.1), (14.6, 76.2), (14.95, 76.9)])


def fin_half(x, z):
    """Half thickness of the fin at a point on its side. Zero ahead of its leading edge."""
    a, b = fin_lead(z), hinge(z)
    if x <= a or z < 5:
        return 0.0
    rise = min(1.0, (z - 5) / 6)                                       # fades in with height, so there is no ledge at its foot
    rise = rise * rise * (3 - 2 * rise)
    u = min(1.0, (x - a) / (b - a))
    w = 0.92 * thick(u * 0.75)
    return rise * lerp(w, HINGE_HALF, max(0.0, (u - 0.45) / 0.55) ** 1.5)


def side_y(x, z):
    """Half width of the plain hull at a height, above its widest line."""
    zm, zt, n = level(x), crown(x), square(x)
    return half(x) * max(0.0, 1 - max(0.0, min(1.0, (z - zm) / (zt - zm))) ** n) ** (1 / n)


def top_z(x, y):
    """Height of the hull's skin at a point seen from above."""
    zm, zt, n = level(x), crown(x), square(x)
    return zm + (zt - zm) * max(0.0, 1 - min(1.0, abs(y) / half(x)) ** n) ** (1 / n)


def hull():
    """Hull and fin as one skin, because the back sweeps up into the fin without a joint."""
    m = Mesh()
    xs = [0, 0.04, 0.1, 0.2, 0.35, 0.5, 0.7, 0.9] + spread(1.1, 16, 50) + spread(16.5, STEP, 50) + spread(STEP + 0.02, 53.6, 4) + spread(54.2, HULL_END, 62)
    nb, nl, nt = 9, 8, 46
    rings = []
    for x in xs:
        zk = keel_fore(x) if x <= STEP else keel_aft(x)
        zc, w, n = max(chine(x), zk + 0.03), half(x), square(x)
        zm = max(level(x), zc)
        lean = max(0.0, min(1.0, (x - 60) / (HULL_END - 60)))
        lean = lean * lean * (3 - 2 * lean) * SLOPE
        zh = crown(x)                                                  # top of the hull itself
        zt = zh
        if x > 50.7:                                                   # climb until this slanted slice meets the fin's front edge
            zt = 6.92
            while zt < FIN_TOP and x + lean * (zt - zk) >= fin_lead(zt):
                zt += 0.01
            zt = min(max(zt, zh), FIN_TOP)
        hollow = 0.13 * min(1, x / 5) * (1 if x < 16 else max(0.3, 1 - (x - 16) / 8))   # the bow bottom curves in, like a boat's
        soft = max(0.0, min(1.0, (zt - zh) / 5.5))                     # 0 is a plain hull slice, 1 is a full-height fin slice
        soft = soft * soft * (3 - 2 * soft)
        bend, pull = lerp(n, 1.8, soft), lerp(1 / n, 2.2, soft)
        tail = max(0.0, min(1.0, (x - 64) / (HULL_END - 64)))          # ease the hull into the rudder post
        yf = foot(x)
        side = [(yf * i / nb, lerp(zk, zc, i / nb) - hollow * sin(pi * i / nb) * (zc - zk)) for i in range(nb)]
        for i in range(nl):                                            # the tuck under the bow: spray edge out to the widest line
            t = i / nl
            side.append((yf + (w - yf) * sin(pi / 2 * t), lerp(zc, zm, t)))
        for i in range(nt + 1):                                        # widest line to crown
            q = lerp(sin(pi / 2 * i / nt) ** (2 / n), i / nt, soft)
            z = zm + (zt - zm) * q
            body = w * max(0.0, 1 - q ** bend) ** pull                 # one curve to the top, so hull and fin have no joint
            side.append(((body ** 2 + fin_half(x + lean * (z - zk), z) ** 2) ** 0.5, z))
        side[-1] = (0.0, zt)
        side = [(lerp(y, min(y, HINGE_HALF), tail * tail * (3 - 2 * tail)), z) for y, z in side]
        full = side + [(-y, z) for y, z in reversed(side[1:-1])]
        rings.append([(x + lean * (z - zk), y, z) for y, z in full])
    k = len(rings[0])
    first_aft = next(i for i, x in enumerate(xs) if x > STEP)

    def pick(i, j):                                                    # the fin keeps its own name so it can be picked
        p = rings[i][j % k]
        return 'fin' if p[2] > 7.3 and p[0] > 58 else 'paint'
    m.loft(rings, sharp=(0, nb, k - nb), sharp_rings=(first_aft - 1, first_aft), pick=pick)
    for s in (1, -1):
        plate(m, s, [(x, max(0, min(foot(x) - 0.12, rail_out(x) - 0.01)), rail_out(x), chine(x) + 0.13 * min(1, x / 2), chine(x) + 0.03, 0.045) for x in [0.72, 0.76, 0.80, 0.86, 0.95, 1.1, 1.3, 1.6, 2] + spread(2.5, 17.6, 50)])
        plate(m, s, [(x, foot(x) - 0.1, foot(x) + 0.30 * min(1, (x - 15.4) * 1.5 + 0.05, (23.2 - x) * 1.5 + 0.05), chine(x) + 0.42, chine(x) + 0.38, 0.05) for x in spread(15.4, 23.2, 24)])
        plate(m, s, [(x, foot(x) - 0.2, foot(x) + 0.75 * min(1, (x - 40.3) / 1.2 + 0.05, (52 - x) / 1.2 + 0.05), 4.25, 4.2, 0.5) for x in spread(40.3, 52, 24)])
    for x in (30.3, 36.5):
        dome(m, x, 0, crown(x) - 0.06, 0.7, 0.33, 0.34)
    return m


def plate(m, s, rows):
    """A thin ledge along the hull: (x, inner y, outer y, inner z, outer z, thickness) per slice."""
    rings = []
    for x, a, b, za, zb, t in rows:
        r = [(x, s * a, za), (x, s * b, zb), (x, s * b, zb - t), (x, s * a, za - t - 0.05)]
        rings.append(r if s > 0 else r[::-1])
    m.loft(rings, 'rail', sharp=(0, 1, 2, 3))


def dome(m, x, y, z, rx, ry, h, mat='paint', n=24, k=7):
    rings = []
    for i in range(k):
        a = pi / 2 * i / (k - 1)
        c = max(cos(a), 0.02)
        rings.append([(x + rx * c * cos(2 * pi * j / n), y + ry * c * sin(2 * pi * j / n), z + h * sin(a)) for j in range(n)])
    m.loft(rings, mat)


def shrink(p, d):
    """Move the corners of a flat outline inwards by d metres."""
    out = []
    for i, b in enumerate(p):
        a, c = p[i - 1], p[(i + 1) % len(p)]
        u, v = [[q - r for q, r in zip(e, b)] for e in (a, c)]
        lu, lv = sqrt(sum(k * k for k in u)), sqrt(sum(k * k for k in v))
        u, v = [k / lu for k in u], [k / lv for k in v]
        s = sqrt(max(1e-6, 1 - sum(f * g for f, g in zip(u, v)) ** 2))
        out.append(tuple(b[k] + (u[k] + v[k]) * d / s for k in range(3)))
    return out


def pane(m, p, d=0.03, deep=0.03):
    """Window: painted border, a small step in, then flat glass. Corners run anticlockwise seen from outside."""
    e, f = [p[1][k] - p[0][k] for k in range(3)], [p[-1][k] - p[0][k] for k in range(3)]
    n = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]]
    size = sqrt(sum(k * k for k in n)) or 1
    q = shrink(p, d)
    sunk = [tuple(c[k] + n[k] / size * deep for k in range(3)) for c in q]
    base, c = len(m.v), len(p)
    m.v += list(p) + q + sunk
    for i in range(c):
        j = (i + 1) % c
        m.f += [(base + i, base + j, base + c + j, base + c + i), (base + c + i, base + c + j, base + 2 * c + j, base + 2 * c + i)]
        m.m += ['paint', 'frame']
        for r in (c, 2 * c):
            m.sharp.add(frozenset((base + r + i, base + r + j)))
    m.f.append(tuple(base + 2 * c + i for i in range(c)))
    m.m.append('glass')


def cockpit():
    """The cabin: four flat panes in front, a triangle each side and two small ones in the roof.
    Every corner below was worked out from two photographs taken from different places."""
    m = Mesh()
    m.open = True
    sill = [(6.11, 0, 5.55), (6.43, 0.46, 5.58), (6.76, 0.93, 5.58), (7.64, 1.29, 5.52)]
    head = [(6.70, 0, 6.01), (7.04, 0.46, 6.03), (7.38, 0.93, 6.03), (7.48, 1.06, 6.05)]
    brow = [(7.30, 0, 6.29), (7.35, 0.50, 6.26), (7.64, 1.02, 6.10), (8.15, 1.40, 0)]
    back = [(9.3, 0, 0), (9.3, 0.6, 0), (9.3, 1.2, 0), (9.3, 1.65, 0)]
    sit = lambda r, up: [(x, y, max(z, top_z(x, y) + up)) for x, y, z in r]
    sill, head, brow, back = sit(sill, 0.015), sit(head, 0.03), sit(brow, 0.015), sit(back, -0.03)
    skirt = [(x + 0.25, y * 0.93, z - 0.45) for x, y, z in sill]
    for s in (1, -1):
        def quad(a, b, k, w=None, **kw):
            p = [a[k], a[k + 1], b[k + 1], b[k]]                       # seen from ahead on the port side
            p = [(x, s * y, z) for x, y, z in p]
            if s < 0:
                p = p[::-1]
            if w:
                return pane(m, p, **kw)
            base = len(m.v)
            m.v += p
            m.f.append(tuple(range(base, base + 4)))
            m.m.append('paint')
        for k in range(3):
            quad(skirt, sill, k)
            quad(sill, head, k, True, d=0.022)
            if k != 1:
                quad(head, brow, k)
            quad(brow, back, k)
        # roof slice with the small window in it
        a, b, c, d = head[1], head[2], brow[2], brow[1]
        mid = lambda p, q, t: tuple(lerp(u, v, t) for u, v in zip(p, q))
        tri = [mid(a, d, 0.07), mid(b, c, 0.05), d]
        for p, glass in ((tri, True), ([a, b, mid(b, c, 0.05), mid(a, d, 0.07)], False), ([d, mid(b, c, 0.05), c], False), ([sill[3], brow[3], head[3]], False)):
            p = [(x, s * y, z) for x, y, z in p]
            if s < 0:
                p = p[::-1]
            if glass:
                pane(m, p, d=0.022)
            else:
                base = len(m.v)
                m.v += p
                m.f.append(tuple(range(base, base + len(p))))
                m.m.append('paint')
        dome(m, 7.6, s * 1.34, 5.47, 0.2, 0.08, 0.1, 'lip', 12, 5)     # lamp under the side window
    return m
# ---------------------------------------------------------------- wings
lead_ = curve([(1.6, 25.2), (2.5, 25.9), (3.2, 27.1), (3.9, 28.3), (4.6, 28.7), (18.4, 28.7)])
lead = lambda y: lead_(y) + WING_BACK
crest = curve([(1.6, 6.35), (2.5, 5.95), (3.2, 5.6), (3.9, 5.33), (4.8, 5.14), (6.5, 4.95), (10, 4.6), (18.4, 4.35)])
belly = curve([(1.6, 2.35), (4.5, 2.45), (18.4, 2.45)])
TRAIL = 47.2 + WING_BACK


def wing_point(y, x, upper):
    le = lead(y)
    u = (x - le) / (TRAIL - le)
    mid = lerp(3.45, 2.75, u)
    at_max = lerp(3.45, 2.75, 0.3)
    return mid + ((crest(y) - at_max) if upper else -(at_max - belly(y))) * thick(u) * (0.985 if upper else 1)


def wing_panel(ys, u0, u1, n, pivot=None, round_front=False):
    m = Mesh(pivot, (0, 1, 0) if pivot else None)
    rings = []
    for y in ys:
        le = lead(y)
        a = le if u0 is None else u0
        b = u1
        xs = [a + (b - a) * (1 - cos(pi / 2 * i / n)) for i in range(n + 1)] if u0 is None else spread(a, b, n + 1)
        up = [(x, y, wing_point(y, x, True)) for x in xs]
        lo = [(x, y, wing_point(y, x, False)) for x in xs]
        if round_front:                                                # nose of a flap: a half round
            zu, zl = up[0][2], lo[0][2]
            r, c = (zu - zl) / 2, (zu + zl) / 2
            nose = [(a - r * sin(pi * i / 8) * 0.8, y, c + r * cos(pi * i / 8)) for i in range(1, 8)]
            rings.append(list(reversed(up)) + nose + lo)
        else:
            rings.append(list(reversed(up)) + (lo[1:] if u0 is None else lo))
    m.loft(rings, sharp=(0, len(rings[0]) - 1) + (() if round_front or u0 is None else (n, n + 1)))
    return m


def track(m, y, x0, x1, x2, side=1):
    """Flap track fairing: a long teardrop on top of the wing, or the bracket under it."""
    rings = []
    for i in range(23):
        t = i / 22
        x = lerp(x0, x1, t)
        r = 0.34 * (sin(pi * min(1, t * 1.6) / 2) ** 0.7) * (1 if t < 0.75 else lerp(1, 0.55, (t - 0.75) / 0.25)) + 0.01
        z = wing_point(y, min(x, 44.8), side > 0) + 0.10 * side
        rings.append([(x, y + r * cos(2 * pi * k / 16), z + r * 1.15 * sin(2 * pi * k / 16)) for k in range(16)])
    m.loft(rings)


def wing():
    m = wing_panel(spread(1.6, 5.2, 13) + spread(5.8, 18.4, 15), None, WING_HINGE, 26)
    for y in (6.26, 14.3):
        track(m, y, 35.3, 44.2, 0)
        track(m, y, 39.0, 44.4, 0, -1)
    track(m, 10.15, 41.5, 42.7, 0)
    return m


def flap(y0, y1):
    y, x = (y0 + y1) / 2, WING_HINGE + 0.35
    return wing_panel(spread(y0, y1, 9), x, TRAIL, 8, (x, y, (wing_point(y, x, True) + wing_point(y, x, False)) / 2), True)


def float_plate():
    """End plate at the wingtip. Its foot is a narrow boat hull."""
    m = Mesh()
    up = curve([(26.4, 2.9), (27.4, 3.35), (30, 3.75), (36, 4.25), (42, 4.42), (48.5, 4.2)])
    dn = curve([(26.4, 2.6), (27.6, 1.75), (29.5, 0.95), (32.2, 0.35), (36, 0.12), (42, 0.04), (48.5, 0.0)])
    wd = curve([(26.4, 0.05), (27.2, 0.2), (29, 0.36), (33, 0.42), (46, 0.40), (48.5, 0.30)])
    mid = curve([(26.4, 17.65), (28, 18.0), (30.6, 18.42), (33, 18.45), (48.5, 18.45)])   # the nose curves in towards the wing
    rings = []
    for x in spread(26.4, 28, 7) + spread(28.6, 48.5, 34):
        zu, zl, w = up(x), dn(x), wd(x)
        shear = 0.476 * max(0, (x - 40) / 8.5)                         # the back edge slants
        prof = [(0, zl), (0.55 * w, lerp(zl, zu, 0.05)), (w, lerp(zl, zu, 0.16)), (w, lerp(zl, zu, 0.5)), (0.92 * w, lerp(zl, zu, 0.84)), (0.55 * w, lerp(zl, zu, 0.97)), (0, zu)]
        full = prof + [(-a, z) for a, z in reversed(prof[1:-1])]
        rings.append([(x + WING_BACK - shear * (zu - z), mid(x) + a, z) for a, z in full])
    m.loft(rings, sharp=(0, 2, len(rings[0]) - 2))
    return m


# ---------------------------------------------------------------- engines
def stub():
    """Short beam from the shoulder of the hull out to the four engines."""
    m = Mesh()
    fore = curve([(0, 10.3), (1.2, 9.85), (2.0, 9.4), (2.7, 9.05), (3.6, 8.75), (11.0, 8.7)])
    aft = curve([(0, 15.2), (1.2, 15.0), (2.4, 14.4), (3.4, 13.6), (4.6, 13.2), (11.0, 13.1)])
    hi = curve([(0, 6.95), (1.6, 6.90), (2.6, 6.84), (4, 6.76), (5, 6.72), (11.0, 6.72)])
    lo = curve([(0, 4.2), (1.2, 4.2), (2.2, 4.75), (2.35, 5.2), (2.65, 5.6), (3.0, 5.80), (3.7, 5.92), (11.0, 5.95)])
    rings = []
    for y in spread(0, 1, 4) + spread(1.2, 5, 28) + spread(5.5, 10.6, 9):
        a, b, zu, zl = fore(y), aft(y), hi(y), lo(y)
        flat = min(5.92 + 0.003 * y, zu - 0.7)                         # underside of the plain arm; the root swells down behind its front edge
        mid, n = lerp(flat, zu, 0.55), 22
        us = [(1 - cos(pi * i / n)) / 2 for i in range(n + 1)]
        up = [(lerp(a, b, u), y, mid + (zu - mid) * min(1, thick(u) * 1.02) ** 0.8) for u in us]
        dn = [(lerp(a, b, u), y, mid - (mid - flat) * min(1, thick(u) * 1.02) ** 0.8 - max(0, flat - zl) * sin(pi * u) ** 1.6) for u in us]
        rings.append(list(reversed(up)) + dn[1:-1])
    m.loft(rings)
    for x, y, long in ((12.6, 1.95, 1.7), (11.6, 4.0, 2.4)):          # two long fairings on top
        rings = []
        for i in range(13):
            t = i / 12
            r = 0.13 * max(0.05, sin(pi * t)) ** 0.4
            rings.append([(x - long / 2 + long * t, y + r * 1.3 * cos(2 * pi * k / 12), hi(y) - 0.02 + r * sin(2 * pi * k / 12)) for k in range(12)])
        m.loft(rings)
    return m


# the mouth is narrow and the body bulges behind it, so neighbours run into each other
FRONT = dict(x=7.4, mouth=0.60, body=[(0.0, 0.665), (0.05, 0.695), (0.25, 0.745), (0.7, 0.82), (1.3, 0.885), (2.0, 0.925), (3.8, 0.93), (4.6, 0.90), (5.2, 0.82), (5.6, 0.70)], fan=0.55)
CRUISER = dict(x=0.0, mouth=0.72, body=[(0.0, 0.78), (0.05, 0.81), (0.3, 0.86), (1.0, 0.91), (2.0, 0.93), (6.8, 0.93), (7.8, 0.86), (8.4, 0.76), (8.8, 0.68)], fan=1.0)
CRUISE_X = {'tail': 69.6, 'mast': 7.6}


def nacelle(e, y, z):
    m = Mesh()
    x, b, r0 = e['x'], e['body'], e['mouth']
    inside = [(e['fan'] + 0.12, 0.66), (0.4, 0.645), (0.2, r0 + 0.01), (0.06, r0 + 0.012), (0.01, r0 + 0.035)]
    prof = inside + b
    cut = len(inside)
    m.revolve(prof, x, y, z, 64, sharp_rings=(len(prof) - 1,), pick=lambda i, j: 'duct' if i < cut - 3 else 'lip' if i < cut + 1 else 'paint')
    for a in (0.2, 0.8):                                              # joints between the panels: shallow bands, so light catches them
        k = b[-1][0] * a
        r = line(b)(k)
        m.revolve([(k - 0.05, line(b)(k - 0.05) - 0.01), (k - 0.04, r + 0.012), (k + 0.04, r + 0.012), (k + 0.05, line(b)(k + 0.05) - 0.01)], x, y, z, 64)
    m.revolve([(b[-1][0] - 0.02, b[-1][1]), (b[-1][0] - 0.02, 0.3)], x, y, z, 64, 'duct')
    return m


def fan(e, y, z, blades=26):
    """First row of compressor blades with its hub. Turns about the engine's axis."""
    x = e['x'] + e['fan']
    m = Mesh((x, y, z), (1, 0, 0))
    m.revolve([(-0.42, 0.01), (-0.38, 0.07), (-0.25, 0.15), (0.0, 0.21), (0.12, 0.22)], x, y, z, 32, 'metal', caps=(True, True))
    for k in range(blades):
        a = 2 * pi * k / blades
        rings = []
        for i in range(7):
            t = i / 6
            r = lerp(0.18, 0.645, t)
            twist, chord = lerp(0.45, 1.05, t), lerp(0.10, 0.135, t)
            ring = []
            for c, h in ((-1, 0), (-0.4, 0.09), (0.3, 0.07), (1, 0), (0.3, -0.03), (-0.4, -0.02)):
                ax = chord / 2 * c * cos(twist) + chord * h * sin(twist)
                ta = chord / 2 * c * sin(twist) - chord * h * cos(twist)
                b = a + ta / r
                ring.append((x + ax, y + r * cos(b), z + r * sin(b)))
            rings.append(ring)
        m.loft(rings, 'metal', sharp=(0, 3))
    return m


def nozzle(e, y, z, hood=False):
    """Tail pipe. On the front engines it tilts to push the exhaust under the wing, and carries a hood over the jet."""
    x = e['x'] + e['body'][-1][0]
    m = Mesh((x, y, z), (0, 1, 0))
    r = e['body'][-1][1]
    m.revolve([(0.0, r - 0.05), (0.02, r - 0.015), (0.30, r - 0.03), (0.55, r - 0.08), (0.58, r - 0.10), (0.55, r - 0.12), (0.3, r - 0.09), (0.0, r - 0.09)],
              x, y, z, 56, sharp_rings=(3, 5), pick=lambda i, j: 'heat' if i < 4 else 'duct')
    m.revolve([(-0.1, 0.34), (0.2, 0.30), (0.5, 0.14), (0.62, 0.01)], x, y, z, 32, 'heat', caps=(True, True))
    if hood:                                                           # a round joint like the ball in a socket: it fills the gap that would open when the pipe tilts
        ball = r - 0.012
        m.revolve([(-0.44, sqrt(ball ** 2 - 0.44 ** 2) - 0.05), *((k, sqrt(ball ** 2 - k ** 2)) for k in (-0.44, -0.34, -0.24, -0.14, -0.05, 0.05, 0.14, 0.24, 0.32))], x, y, z, 64, 'heat')
        rings = []
        for k in (0.30, 0.8, 1.3):
            arc = [pi * (0.10 + 0.80 * i / 16) for i in range(17)]
            o, i_ = r - 0.01 - 0.03 * k, r - 0.05 - 0.03 * k
            rings.append([(x + k, y + o * cos(a), z + o * sin(a)) for a in arc] + [(x + k, y + i_ * cos(a), z + i_ * sin(a)) for a in reversed(arc)])
        m.loft(rings, 'hood', sharp=(0, 16, 17, 33))
    return m


def cover(e, y, z):
    """Spray deflector: a bullet held ahead of the intake by four arms, leaving a ring of open air round it."""
    m = Mesh()
    m.revolve([(-2.0, 0.01), (-1.96, 0.10), (-1.75, 0.28), (-1.35, 0.46), (-0.85, 0.57), (-0.3, 0.60), (0.3, 0.52), (0.9, 0.34)], e['x'], y, z, 40, caps=(True, True))
    r1 = e['mouth'] + 0.10
    for k in range(4):
        a = pi / 4 + pi / 2 * k
        ring = lambda x, lo, hi: [(e['x'] + x, y + r * cos(a + d / r), z + r * sin(a + d / r)) for r, d in ((lo, -0.035), (hi, -0.035), (hi, 0.035), (lo, 0.035))]
        m.loft([ring(-0.75, 0.52, 0.62), ring(-0.35, 0.54, r1 + 0.02), ring(0.12, 0.54, r1 + 0.04), ring(0.30, r1 - 0.12, r1 + 0.03)], 'lip')
    return m


def plug(e, y, z):
    """Red canvas cover used in harbour."""
    return Mesh().revolve([(0.10, 0.02), (0.10, 0.50), (0.13, 0.53), (0.16, 0.53), (0.18, 0.02)], e['x'], y, z, 48, 'red', caps=(True, True))


def saddle(y, z):
    """Joins a cruise engine to the fin."""
    m, rings = Mesh(), []
    for i in range(5):
        t = [(71.0, 0.0), (71.6, 0.2), (73.5, 0.26), (76, 0.2), (77, 0.0), (76, -0.2), (73.5, -0.26), (71.6, -0.2)]
        rings.append([(x, lerp(0.1, y, i / 4), z + h) for x, h in t])
    return m.loft(rings)


def pylon():
    """1979 addition: the mast over the cockpit that carries the two cruise engines."""
    m = Mesh()
    fore = curve([(6.6, 8.6), (7.6, 9.0), (9.6, 9.5), (10.5, 9.7)])
    aft = curve([(6.6, 14.4), (7.6, 13.6), (9.6, 13.4), (10.5, 13.3)])
    wide = curve([(6.6, 0.85), (7.3, 0.5), (8.2, 0.42), (10.5, 0.42)])
    rings = []
    for z in spread(6.6, 10.4, 15):
        a, b, w, n = fore(z), aft(z), wide(z), 16
        s = [(lerp(a, b, u), w * min(1, thick(u)), z) for u in [(1 - cos(pi * i / n)) / 2 for i in range(n + 1)]]
        rings.append(s + [(x, -y, zz) for x, y, zz in reversed(s[1:-1])])
    m.loft([list(reversed(r)) for r in rings])
    for s in (1, -1):                                                  # saddle that joins each engine to the mast
        rings = []
        for i in range(6):
            y = lerp(0.0, 0.75, i / 5)
            t = [(9.9, -0.05), (10.6, 0.22), (12, 0.28), (13, 0.18), (13.4, -0.05), (13, -0.28), (12, -0.35), (10.6, -0.25)]
            rings.append([(x, s * y, CRUISE_Z + z) for x, z in (t if s > 0 else reversed(t))])
        m.loft(rings)
    return m


def radome():
    """Disc-shaped cover on a post above the cruise engines, as in the 1979 photograph."""
    m = Mesh()
    m.revolve([(0, 0.26), (0.5, 0.2), (2.1, 0.17)], 11.4, 0, CRUISE_Z + 0.1, 24, axis='z', caps=(True, True))
    m.revolve([(-0.26, 0.15), (-0.24, 0.6), (-0.15, 0.88), (0.0, 0.97), (0.13, 0.9), (0.22, 0.6), (0.26, 0.1)], 11.4, 0, CRUISE_Z + 2.35, 48, 'radome', axis='z', caps=(True, True))
    return m


# ---------------------------------------------------------------- tail
def rudder(z0, z1, z0_back=None):
    """z0_back: height of the lower back corner, where the bottom edge slopes up."""
    zm, zb0 = (z0 + z1) / 2, z0 if z0_back is None else z0_back
    d = hypot(SLOPE, 1)
    m = Mesh((hinge(zm) + 0.15, 0, zm), (SLOPE / d, 0, 1 / d))
    back = lambda z: 78.0 + 0.925 * (z - 3.35)
    w = HINGE_HALF - 0.03
    rings = []
    for z in spread(z0, z1, 11):
        zz = lerp(zb0, z1, (z - z0) / (z1 - z0))
        a, b = hinge(z) + 0.36, back(zz)
        s = [(a - 0.31 * cos(t), w * sin(t), z) for t in spread(0, pi / 2, 7)] + [(lerp(a, b, u), lerp(w, 0.02, u), lerp(z, zz, u)) for u in spread(0.15, 1, 7)]
        rings.append(list(reversed([(x, -y, k) for x, y, k in s[1:]])) + s)
    m.loft(rings, sharp=(0, len(rings[0]) - 1))
    return m
tail_lead = line([(0, 80.4), (0.9, 80.4), (18.5, 87.2)])
elev_hinge = line([(0, 89.4), (2.3, 89.6), (11.1, 90.5), (18.5, 90.5)])


def tail_z(y):
    return 14.95 + max(0, y - 0.3) * (22.05 - 14.95) / 18.2


def tail_panel(ys, x0, x1, pivot=None, nose=False):
    m = Mesh(pivot, None)
    if pivot:
        dy = ys[-1] - ys[0]
        dx, dz = x0(ys[-1]) - x0(ys[0]), tail_z(ys[-1]) - tail_z(ys[0])
        L = sqrt(dx * dx + dy * dy + dz * dz)
        m.axis = (dx / L, dy / L, dz / L)
    rings, n = [], 16
    for y in ys:
        le, a, b = tail_lead(y), x0(y), x1(y)
        c, z = 92.0 - le, tail_z(y)
        t = 0.055 * c
        us = [(1 - cos(pi / 2 * i / n)) if not nose else i / n for i in range(n + 1)]
        xs = [lerp(a, b, u) for u in us]
        h = lambda x: max(t * thick((x - le) / c), 0.012)
        up = [(x, y, z + h(x)) for x in xs]
        lo = [(x, y, z - h(x)) for x in xs]
        if nose:
            r = h(a)
            rings.append(list(reversed(up)) + [(a - r * sin(pi * i / 6), y, z + r * cos(pi * i / 6)) for i in range(1, 6)] + lo)
        else:
            rings.append(list(reversed(up)) + lo[1:])
    m.loft(rings, sharp=(0, len(rings[0]) - 1))
    return m


def stabiliser():
    main = tail_panel(spread(0, 2.3, 4) + spread(2.32, 11.08, 12) + [11.1] + spread(11.12, 18.5, 12), tail_lead,
                      lambda y: elev_hinge(y) if 2.3 < y < 11.1 else 92.0)
    return main


def elevator():
    x = lambda y: elev_hinge(y) + 0.22
    return tail_panel(spread(2.36, 11.04, 12), x, lambda y: 92.0, (x(6.7), 6.7, tail_z(6.7)), True)


def pod():
    """Rounded housing where the fin meets the stabiliser."""
    m = Mesh()
    m.revolve([(0, 0.02), (0.08, 0.25), (0.35, 0.5), (0.9, 0.62), (4.5, 0.64), (8, 0.55), (13, 0.42), (15.6, 0.12)], 75.3, 0, 14.95, 32, caps=(True, True))
    return m


def aerials():
    m = Mesh()
    m.revolve([(-0.55, 0.01), (-0.53, 0.018), (0.2, 0.03)], 0, 0, 4.17, 12, 'dark', caps=(True, True))   # probe on the nose
    for x, h in ((11.2, 1.7), (20.5, 1.6), (51.3, 1.5)):
        z = crown(x) - 0.05
        m.loft([[(x + a * (1 - 0.5 * k) + 0.45 * k, b * (1 - 0.6 * k), z + h * k) for a, b in ((0, 0), (0.05, 0.03), (0.13, 0), (0.05, -0.03))] for k in (0, 1)], 'dark')
    return m


def shells(m):
    """Split a part into its connected pieces, each a list of face numbers."""
    up = list(range(len(m.v)))

    def root(a):
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a
    for f in m.f:
        for i in f[1:]:
            up[root(i)] = root(f[0])
    out = {}
    for k, f in enumerate(m.f):
        out.setdefault(root(f[0]), []).append(k)
    return list(out.values())


def volume(m, faces):
    """Signed volume of a piece, measured from its middle. Negative means inside out."""
    ids = {i for k in faces for i in m.f[k]}
    o = [sum(m.v[i][n] for i in ids) / len(ids) for n in range(3)]
    s = 0
    for k in faces:
        p = [[m.v[i][n] - o[n] for n in range(3)] for i in m.f[k]]
        a = p[0]
        for b, c in zip(p[1:], p[2:]):
            s += a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])
    return s / 6


def closed(m, faces):
    e = {(m.f[k][i - 1], m.f[k][i]) for k in faces for i in range(len(m.f[k]))}
    return all((b, a) in e for a, b in e)


def orient(m):
    for faces in shells(m):
        if m.open and not closed(m, faces):
            continue                                                   # an open skin that is already wound the right way
        if volume(m, faces) < 0:
            for k in faces:
                m.f[k] = tuple(reversed(m.f[k]))


# ---------------------------------------------------------------- where the paint goes, measured from the photographs of number 04
blue_mid = curve([(0, 4.20), (2, 4.32), (5, 4.50), (8, 4.65), (14, 4.72), (24, 4.82), (42, 4.97), (50, 5.17), (60, 5.38), (72, 5.55), (80, 5.66)])
blue_half = curve([(0, 0.10), (3, 0.15), (8, 0.21), (80, 0.23)])
red_mid = curve([(0, 3.32), (8, 3.24), (14, 3.18), (25, 3.24), (42, 3.52), (60, 3.80), (72, 3.92), (80, 3.95)])
RED_HALF = 0.15
sea_line = curve([(0, 3.0), (13, 3.03), (25, 3.09), (42, 3.37), (60, 3.65), (72, 3.77), (80, 3.80)])      # sea green below this
float_red = curve([(24, 3.05), (28, 3.05), (47, 3.35)])


# ---------------------------------------------------------------- the whole craft
def parts(form='tail'):
    """Every separate part by name. Names match the parts list in the Inspect view.
    form 'tail' has the two cruise engines on the fin, as in nearly every photograph.
    form 'mast' has them on the pylon above the cabin, as photographed in 1979."""
    p = {'hull': hull(), 'cockpit': cockpit(), 'rudder_lower': rudder(2.0, 7.0, 3.35), 'rudder_upper': rudder(7.08, 13.1),
         'fin_cap': rudder(13.16, FIN_TOP), 'pod': pod(), 'aerials': aerials()}
    if form == 'mast':
        p |= {'pylon': pylon(), 'radome': radome()}
    both = {'wing': wing(), 'flap_inner': flap(4.0, 10.1), 'flap_outer': flap(10.2, 17.95), 'float': float_plate(),
            'stub': stub(), 'stabiliser': stabiliser(), 'elevator': elevator()}
    for i, y in enumerate(ENGINE_Y, 1):
        both |= {f'engine_{i}': nacelle(FRONT, y, ENGINE_Z), f'fan_{i}': fan(FRONT, y, ENGINE_Z), f'nozzle_{i}': nozzle(FRONT, y, ENGINE_Z, True), f'plug_{i}': plug(FRONT, y, ENGINE_Z)}
        if form == 'mast':
            both[f'cover_{i}'] = cover(FRONT, y, ENGINE_Z)
    c = (CRUISER | {'x': CRUISE_X[form]}, *CRUISE[form])
    both |= {'cruise': nacelle(*c), 'cruise_fan': fan(*c), 'cruise_nozzle': nozzle(*c), 'cruise_cover': cover(*c)}
    if form == 'tail':
        both['cruise_mount'] = saddle(*CRUISE[form])
    for k, m in both.items():
        p[k + '_port'], p[k + '_starboard'] = m, m.mirrored()
    for m in p.values():                                               # to Blender axes: +X forward
        m.v = [(LENGTH / 2 - x, y, z) for x, y, z in m.v]
        orient(m)
        if m.pivot:
            m.pivot = (LENGTH / 2 - m.pivot[0], m.pivot[1], m.pivot[2])
            m.axis = (-m.axis[0], m.axis[1], m.axis[2])
    return p
