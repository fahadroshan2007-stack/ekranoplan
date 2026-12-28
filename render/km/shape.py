"""Shape of the KM in its 1979 form, as plain numbers. No Blender calls here.

Measured from the Commons three-view, scaled to 92 m long (content/references.md).
Working axes: x = metres aft of the nose, y = metres to port, z = metres above the keel.
`parts()` returns the craft in Blender axes: +X forward, +Y port, +Z up, origin on the
keel, 46 m behind the nose.
"""
from math import cos, sin, pi, sqrt, hypot

LENGTH = 92.0
ENGINE_Y = (5.55, 7.34, 9.07, 10.8)
ENGINE_Z = 7.1
CRUISE_Z = 10.2
WING_HINGE = 44.1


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
        self.pivot, self.axis = pivot, axis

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
keel_fore = curve([(0, 4.1), (5.4, 1.28), (6.8, 0.75), (9.5, 0.3), (13.4, 0.02), (17, 0), (STEP, 0)])
keel_aft = line([(STEP, 0.0), (53.6, 0.5), (61.3, 0.78), (74.4, 1.55)])
chine = curve([(0, 4.2), (1.3, 3.75), (6, 3.6), (10.2, 3.3), (14, 2.75), (18, 2.35), (30, 2.3), (50, 2.2), (62, 2.0), (74.4, 1.8)])
half = curve([(0, 0.05), (1.5, 0.55), (4, 1.3), (7.7, 2.15), (12, 2.5), (16, 2.5), (40, 2.5), (46, 2.35), (55, 2.0), (63, 1.55), (69.6, 1.15), (74.4, 0.8)])
square = curve([(0, 2.0), (8, 2.3), (14, 3.2), (48, 3.2), (58, 2.5), (66, 2.0), (74.4, 1.9)])   # 2 is round, higher is boxier
SLOPE = 1.057                                      # the rudder hinge leans aft by this much per metre up


def hinge(z):
    return 73.7 + SLOPE * (z - 2.55)


FIN_TOP = 14.75
HINGE_HALF = 0.46
crown = curve([(0, 4.3), (2.5, 4.95), (5.4, 5.55), (7.7, 6.05), (10, 6.55), (13, 6.9), (50, 6.92), (60, 6.95), (68, 7.1), (74.4, 7.4)])
fin_lead = curve([(6.9, 52), (7.0, 56), (7.5, 61.3), (8.5, 65.3), (10.5, 69.6), (11.95, 72.3), (14.17, 76.5), (14.75, 77.6)])


def fin_half(x, z):
    """Half thickness of the fin at a point on its side. Zero ahead of its leading edge."""
    a, b = fin_lead(z), hinge(z)
    if x <= a or z < 6.9:
        return 0.0
    u = min(1.0, (x - a) / (b - a))
    w = 0.92 * thick(u * 0.75)
    return lerp(w, HINGE_HALF, max(0.0, (u - 0.45) / 0.55) ** 1.5)


def hull():
    """Hull and fin as one skin, because the back sweeps up into the fin without a joint."""
    m = Mesh()
    xs = spread(0, 1.2, 5) + spread(1.6, 16, 37) + spread(17, STEP, 48) + spread(STEP + 0.02, 53.6, 4) + spread(54.2, 73.7, 62)
    nb, nt = 7, 46
    rings = []
    for x in xs:
        zk = keel_fore(x) if x <= STEP else keel_aft(x)
        zc, w, n = max(chine(x), zk + 0.03), half(x), square(x)
        lean = max(0.0, min(1.0, (x - 60) / 13.7))
        lean = lean * lean * (3 - 2 * lean) * SLOPE
        zh = crown(x)                                                  # top of the hull itself
        zt = zh
        if x > 52:                                                     # climb until this slanted slice meets the fin's front edge
            zt = 6.9
            while zt < FIN_TOP and x + lean * (zt - zk) >= fin_lead(zt):
                zt += 0.01
            zt = min(max(zt, zh), FIN_TOP)
        hollow = 0.10 * min(1, x / 5) * (1 if x < 18 else 0.4)          # the bow bottom curves in, like a boat's
        soft = max(0.0, min(1.0, (x - 51) / 9))
        soft = soft * soft * (3 - 2 * soft)
        edge = 1.15
        tail = max(0.0, min(1.0, (x - 64) / 9.7))                      # ease the hull into the rudder post
        side = [(w * i / nb, lerp(zk, zc, i / nb) - hollow * sin(pi * i / nb) * (zc - zk)) for i in range(nb)]
        for i in range(nt + 1):                                        # chine to crown
            # the first 30 points always climb the hull's side and the rest round its top or climb the fin,
            # so neighbouring slices line up and the skin stays smooth
            if i <= 30:
                z = zc + (zh - zc) * sin(edge * i / 30) ** (2 / n)
            else:
                t = (i - 30) / (nt - 30)
                a = lerp(edge, pi / 2, t)
                round_top = zc + (zh - zc) * sin(a) ** (2 / n)
                shoulder = zc + (zh - zc) * sin(edge) ** (2 / n)
                z = max(round_top, lerp(shoulder, zt, t ** 1.7)) if zt > zh + 0.02 else round_top
            body = w * max(0.0, 1 - ((z - zc) / (zh - zc)) ** n) ** lerp(1 / n, 1.05, soft) if z < zh else 0.0
            both = (body ** 2 + fin_half(x + lean * (z - zk), z) ** 2) ** 0.5
            side.append((both, z))
        side[-1] = (0.0, zt)
        side = [(lerp(y, min(y, HINGE_HALF), tail * tail * (3 - 2 * tail)), z) for y, z in side]
        full = side + [(-y, z) for y, z in reversed(side[1:-1])]
        rings.append([(x + lean * (z - zk), y, z) for y, z in full])
    k = len(rings[0])
    first_aft = next(i for i, x in enumerate(xs) if x > STEP)

    def pick(i, j):                                                    # the fin keeps its own name so it can be picked
        p = rings[i][j % k]
        return 'fin' if p[2] > 7.3 and p[0] > 60 else 'paint'
    m.loft(rings, sharp=(0, nb, k - nb), sharp_rings=(first_aft - 1, first_aft), pick=pick)
    # spray rails along the chine, and the two low domes on the back
    for s in (1, -1):
        rail = [[(x, s * (half(x) + 0.02), chine(x) + 0.10), (x, s * (half(x) + 0.26 * min(1, (x - 5) / 6)), chine(x) - 0.02),
                 (x, s * (half(x) - 0.05), chine(x) - 0.10)] for x in spread(5.2, 52, 60)]
        m.loft(rail if s > 0 else [list(reversed(r)) for r in rail], sharp=(0, 1, 2))
    for x in (30.3, 36.5):
        dome(m, x, 0, crown(x) - 0.06, 0.7, 0.33, 0.34)
    return m


def dome(m, x, y, z, rx, ry, h, mat='paint', n=24, k=7):
    rings = []
    for i in range(k):
        a = pi / 2 * i / (k - 1)
        c = max(cos(a), 0.02)
        rings.append([(x + rx * c * cos(2 * pi * j / n), y + ry * c * sin(2 * pi * j / n), z + h * sin(a)) for j in range(n)])
    m.loft(rings, mat)


def cockpit():
    """The raised cabin with its wrap-round band of windows."""
    m = Mesh()
    roof = curve([(5.0, 5.35), (5.7, 5.62), (7.5, 6.62), (8.6, 6.95), (11, 7.03), (14.2, 6.86)])
    wide = curve([(5.0, 0.35), (5.7, 0.95), (7.5, 1.62), (9, 1.85), (12, 1.8), (14.2, 1.3)])
    xs = [5.0, 5.35, 5.8, 6.28, 6.85, 7.42, 7.55, 8.1, 8.6, 9.4, 10.5, 12, 13.2, 14.2]
    n = 41
    rings = []
    for x in xs:
        base = min(crown(x) - 0.75, roof(x) - 0.25)
        ring = []
        for j in range(n):
            a = pi * j / (n - 1)
            c, s = cos(a), sin(a)
            ring.append((x, wide(x) * abs(c) ** 0.8 * (1 if c >= 0 else -1), base + (roof(x) - base) * s ** 0.8))
        rings.append(ring)

    def pick(i, j):
        if not 3 <= i <= 4:
            return 'paint'
        return 'glass' if 4 <= j < 36 and (j - 4) % 8 not in (0,) else 'frame'
    m.loft(rings, closed=False, caps=(False, False), pick=pick)
    return m


# ---------------------------------------------------------------- wings
lead = curve([(1.6, 25.2), (2.5, 25.9), (3.2, 27.1), (3.9, 28.3), (4.6, 28.7), (18.4, 28.7)])
crest = curve([(1.6, 6.75), (2.5, 6.6), (3.2, 6.3), (3.9, 5.75), (4.8, 5.2), (6.5, 4.95), (10, 4.6), (18.4, 4.35)])
belly = curve([(1.6, 2.35), (4.5, 2.45), (18.4, 2.45)])
TRAIL = 47.2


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


def track(m, y, x0, x1, x2):
    """Flap track fairing: a long teardrop on top of the wing."""
    rings = []
    for i in range(23):
        t = i / 22
        x = lerp(x0, x1, t)
        r = 0.34 * (sin(pi * min(1, t * 1.6) / 2) ** 0.7) * (1 if t < 0.75 else lerp(1, 0.55, (t - 0.75) / 0.25)) + 0.01
        z = wing_point(y, min(x, 46.8), True) + 0.10
        rings.append([(x, y + r * cos(2 * pi * k / 16), z + r * 1.15 * sin(2 * pi * k / 16)) for k in range(16)])
    m.loft(rings)


def wing():
    m = wing_panel(spread(1.6, 5.2, 13) + spread(5.8, 18.4, 15), None, WING_HINGE, 26)
    for y in (6.26, 14.3):
        track(m, y, 37.3, 46.2, 0)
    track(m, 10.15, 43.5, 44.7, 0)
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
    rings = []
    for x in spread(26.4, 28, 7) + spread(28.6, 48.5, 34):
        zu, zl, w = up(x), dn(x), wd(x)
        shear = 0.476 * max(0, (x - 40) / 8.5)                         # the back edge slants
        prof = [(0, zl), (0.55 * w, lerp(zl, zu, 0.05)), (w, lerp(zl, zu, 0.16)), (w, lerp(zl, zu, 0.5)), (0.92 * w, lerp(zl, zu, 0.84)), (0.55 * w, lerp(zl, zu, 0.97)), (0, zu)]
        full = prof + [(-a, z) for a, z in reversed(prof[1:-1])]
        rings.append([(x - shear * (zu - z), 18.45 + a, z) for a, z in full])
    m.loft(rings, sharp=(0, 2, len(rings[0]) - 2))
    return m


# ---------------------------------------------------------------- engines
def stub():
    """Short beam from the shoulder of the hull out to the four engines."""
    m = Mesh()
    fore = curve([(1.2, 7.4), (2.4, 7.7), (3.4, 8.1), (4.6, 8.4), (11.4, 8.5)])
    aft = curve([(1.2, 15.0), (2.4, 14.4), (3.4, 13.6), (4.6, 13.2), (11.4, 13.1)])
    hi = curve([(1.2, 6.88), (2.6, 6.84), (4, 6.72), (5, 6.68), (11.4, 6.68)])
    lo = curve([(1.2, 3.9), (2.3, 4.45), (2.8, 5.2), (3.4, 5.7), (4.4, 5.92), (11.4, 6.0)])
    rings = []
    for y in spread(1.2, 5, 16) + spread(5.5, 11.3, 9):
        a, b, zu, zl = fore(y), aft(y), hi(y), lo(y)
        mid, n = lerp(zl, zu, 0.55), 18
        up = [(lerp(a, b, u), y, mid + (zu - mid) * min(1, thick(u) * 1.02) ** 0.8) for u in [(1 - cos(pi * i / n)) / 2 for i in range(n + 1)]]
        dn = [(lerp(a, b, u), y, mid - (mid - zl) * min(1, thick(u) * 1.02) ** 0.8) for u in [(1 - cos(pi * i / n)) / 2 for i in range(n + 1)]]
        rings.append(list(reversed(up)) + dn[1:-1])
    m.loft(rings)
    return m


FRONT = dict(x=7.7, body=[(0.0, 0.79), (0.05, 0.825), (0.25, 0.86), (1.1, 0.88), (3.0, 0.89), (5.1, 0.87), (5.75, 0.76)], fan=1.0)
CRUISE = dict(x=7.6, body=[(0.0, 0.80), (0.05, 0.84), (0.3, 0.88), (1.4, 0.92), (4.6, 0.92), (6.6, 0.86), (7.7, 0.74)], fan=1.0)


def nacelle(e, y, z):
    m = Mesh()
    x, b = e['x'], e['body']
    inside = [(e['fan'] + 0.12, 0.70), (0.55, 0.70), (0.2, 0.705), (0.06, 0.735), (0.0, 0.765)]
    prof = inside + b
    cut = len(inside)
    m.revolve(prof, x, y, z, 56, sharp_rings=(len(prof) - 1,), pick=lambda i, j: 'duct' if i < cut - 2 else 'lip' if i < cut + 1 else 'paint')
    # joints between the panels: shallow bands, so light catches them
    for a in (0.27, 0.8):
        k = b[0][0] + (b[-1][0] - b[0][0]) * a
        r = line(b)(k)
        m.revolve([(k - 0.05, r - 0.01), (k - 0.04, r + 0.018), (k + 0.04, r + 0.018), (k + 0.05, r - 0.01)], x, y, z, 56)
    m.revolve([(b[-1][0] - 0.02, b[-1][1]), (b[-1][0] - 0.02, 0.3)], x, y, z, 56, 'duct')
    return m


def fan(e, y, z, blades=26):
    """First row of compressor blades with its hub. Turns about the engine's axis."""
    x = e['x'] + e['fan']
    m = Mesh((x, y, z), (1, 0, 0))
    m.revolve([(-0.34, 0.01), (-0.30, 0.07), (-0.18, 0.14), (0.0, 0.19), (0.12, 0.2)], x, y, z, 32, 'metal', caps=(True, True))
    for k in range(blades):
        a = 2 * pi * k / blades
        rings = []
        for i in range(7):
            t = i / 6
            r = lerp(0.18, 0.69, t)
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


def nozzle(e, y, z):
    """Tail pipe. On the front engines it tilts to push the exhaust under the wing."""
    x0 = e['body'][-1][0]
    x = e['x'] + x0
    m = Mesh((x, y, z), (0, 1, 0))
    r = e['body'][-1][1]
    m.revolve([(0.0, r - 0.05), (0.02, r - 0.015), (0.35, r - 0.03), (0.75, r - 0.11), (0.78, r - 0.13), (0.75, r - 0.15), (0.3, r - 0.09), (0.0, r - 0.09)],
              x, y, z, 56, sharp_rings=(3, 5), pick=lambda i, j: 'heat' if i < 4 else 'duct')
    m.revolve([(-0.1, 0.34), (0.2, 0.30), (0.5, 0.14), (0.62, 0.01)], x, y, z, 32, 'heat', caps=(True, True))
    return m


def cover(e, y, z):
    """Spray deflector: a dome in the intake that leaves a ring of open air round it."""
    m = Mesh()
    m.revolve([(-0.42, 0.01), (-0.40, 0.12), (-0.32, 0.27), (-0.18, 0.40), (0.0, 0.48), (0.25, 0.50), (0.27, 0.46)], e['x'], y, z, 40, caps=(True, True))
    for k in range(4):
        a = pi / 4 + pi / 2 * k
        ring = lambda x: [(e['x'] + x, y + r * cos(a + d / r), z + r * sin(a + d / r)) for r, d in ((0.45, -0.02), (0.73, -0.02), (0.73, 0.02), (0.45, 0.02))]
        m.loft([ring(0.08), ring(0.24)], 'lip')
    return m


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
def rudder(z0, z1):
    zm = (z0 + z1) / 2
    d = hypot(SLOPE, 1)
    m = Mesh((hinge(zm) + 0.15, 0, zm), (SLOPE / d, 0, 1 / d))
    back = line([(1.66, 78.6), (2.1, 78.9), (14.7, 88.2)])
    rings = []
    for z in spread(z0, z1, 11):
        a = hinge(z) + 0.36
        b = back(z)
        w = HINGE_HALF - 0.03
        nose = [(a - 0.31 * cos(t), w * sin(t), z) for t in spread(0, pi / 2, 7)]
        tail = [(lerp(a, b, u), lerp(w, 0.02, u), z) for u in spread(0.15, 1, 7)]
        s = nose + tail
        rings.append(list(reversed([(x, -y, zz) for x, y, zz in s[1:]])) + s)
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
    m.revolve([(0, 0.02), (0.08, 0.25), (0.35, 0.5), (0.9, 0.62), (4.5, 0.64), (8, 0.55), (13, 0.42), (15.6, 0.12)], 76.0, 0, 14.95, 32, caps=(True, True))
    return m


def aerials():
    m = Mesh()
    for x, h in ((20.2, 1.25), (51.2, 1.25)):
        z = crown(x) - 0.05
        m.loft([[(x + a + 0.55 * k, b * (1 - 0.6 * k), z + h * k) for a, b in ((0, 0), (0.2, 0.035), (0.5, 0), (0.2, -0.035))] for k in (0, 1)], 'dark')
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


def orient(m):
    for faces in shells(m):
        if volume(m, faces) < 0:
            for k in faces:
                m.f[k] = tuple(reversed(m.f[k]))


# ---------------------------------------------------------------- the whole craft
def parts():
    """Every separate part by name. Names match the parts list in the Inspect view."""
    p = {'hull': hull(), 'cockpit': cockpit(), 'rudder_lower': rudder(1.75, 7.0), 'rudder_upper': rudder(7.08, 13.1),
         'pylon': pylon(), 'radome': radome(), 'pod': pod(), 'aerials': aerials()}
    both = {'wing': wing(), 'flap_inner': flap(4.0, 10.1), 'flap_outer': flap(10.2, 17.95), 'float': float_plate(),
            'stub': stub(), 'stabiliser': stabiliser(), 'elevator': elevator()}
    for i, y in enumerate(ENGINE_Y, 1):
        both |= {f'engine_{i}': nacelle(FRONT, y, ENGINE_Z), f'fan_{i}': fan(FRONT, y, ENGINE_Z), f'nozzle_{i}': nozzle(FRONT, y, ENGINE_Z), f'cover_{i}': cover(FRONT, y, ENGINE_Z)}
    c = (CRUISE, 1.12, CRUISE_Z)
    both |= {'cruise': nacelle(*c), 'cruise_fan': fan(*c), 'cruise_nozzle': nozzle(*c), 'cruise_cover': cover(*c)}
    for k, m in both.items():
        p[k + '_port'], p[k + '_starboard'] = m, m.mirrored()
    for m in p.values():                                               # to Blender axes: +X forward
        m.v = [(LENGTH / 2 - x, y, z) for x, y, z in m.v]
        orient(m)
        if m.pivot:
            m.pivot = (LENGTH / 2 - m.pivot[0], m.pivot[1], m.pivot[2])
            m.axis = (-m.axis[0], m.axis[1], m.axis[2])
    return p
