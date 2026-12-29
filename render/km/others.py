"""Everything that is not the KM: other craft, a ship, people, land. Plain numbers, no Blender calls.

Craft use metres aft of the nose, metres to port and metres up, and are handed out facing +X with the nose at x = 0.
Apart from the published lengths and spans these shapes are drawn by eye. They are for size and layout only.
"""
from math import cos, pi, sin, sqrt

import numpy as np

from shape import Mesh, curve, lerp, line, orient, spread, thick


def body(x0, x1, lo, hi, wide, square=2.4, vee=0.0, n=56, k=40, mat='paint'):
    """A hull or fuselage between two stations. lo, hi and wide are lists of (x, value)."""
    lo, hi, wide, rings = curve(lo), curve(hi), curve(wide), []
    for x in spread(x0, x1, n):
        a, b, w = lo(x), hi(x), max(wide(x), 0.01)
        m, h, ring = (a + b) / 2, max((b - a) / 2, 0.01), []
        for i in range(k):
            t = 2 * pi * i / k
            c, s = cos(t), sin(t)
            y = w * abs(c) ** (2 / square) * (1 if c >= 0 else -1)
            up = abs(s) ** (2 / square)
            ring.append((x, y, m + h * up if s >= 0 else m - h * lerp(up, 1 - abs(y) / w, vee)))
        rings.append(ring)
    return Mesh().loft(rings, mat)


def wing(y0, y1, le, chord, z, t=0.12, n=8, mat='paint'):
    """Port half of a wing. le, chord and z are (at the root, at the tip)."""
    rings = []
    for q in spread(0, 1, n):
        y, a, c, h = lerp(y0, y1, q), lerp(*le, q), lerp(*chord, q), lerp(*z, q)
        us = [(1 - cos(pi * i / 14)) / 2 for i in range(15)]
        up = [(a + c * u, y, h + t * c * 0.55 * thick(u)) for u in us]
        dn = [(a + c * u, y, h - t * c * 0.45 * thick(u)) for u in us]
        rings.append(list(reversed(up)) + dn[1:-1])
    return Mesh().loft(rings, mat, sharp=(0,))


def fin(z0, z1, le, chord, y=0.0, t=0.10, mat='paint', y1=None):
    rings = []
    for q in spread(0, 1, 6):
        z, a, c, yy = lerp(z0, z1, q), lerp(*le, q), lerp(*chord, q), lerp(y, y if y1 is None else y1, q)
        us = [(1 - cos(pi * i / 12)) / 2 for i in range(13)]
        rings.append([(a + c * u, yy - t * c * 0.5 * thick(u), z) for u in us] + [(a + c * u, yy + t * c * 0.5 * thick(u), z) for u in reversed(us[1:-1])])
    return Mesh().loft(rings, mat, sharp=(0, 12))


def pod(x, y, z, r, long, mat='paint', nose=0.75, tail=0.6, n=28):
    p = [(0.0, 0.02), (0.0, r * nose)] + [(long * u, r * (1 - (1 - nose) * (1 - u / 0.25) ** 2 if u < 0.25 else 1 - (1 - tail) * ((u - 0.25) / 0.75) ** 2)) for u in spread(0.05, 1, 12)] + [(long, 0.02)]
    return Mesh().revolve(p, x, y, z, n, mat, sharp_rings=(1, len(p) - 2))


def box(x0, x1, y0, y1, z0, z1, mat='paint'):
    return Mesh().loft([[(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)] for x in (x0, x1)], mat, sharp=(0, 1, 2, 3))


def prop(x, y, z, r, blades=4, turn=0.0, wide=0.09, mat='dark'):
    m = Mesh()
    for k in range(blades):
        a = turn + 2 * pi * k / blades
        ring = lambda q, w: [(x + dx, y + q * cos(a) - d * sin(a), z + q * sin(a) + d * cos(a)) for dx, d in ((-0.01, -w), (0.02, -w * 0.2), (0.03, w), (0.0, w * 0.2))]
        m.loft([ring(r * 0.1, r * wide * 0.6), ring(r * 0.5, r * wide), ring(r, r * wide * 0.5)], mat)
    return m


def both(m):
    return [m, m.mirrored()]


def join(*ms):
    out = Mesh()
    for m in ms:
        for q in (m if isinstance(m, list) else [m]):
            b = len(out.v)
            out.v += q.v
            out.f += [tuple(i + b for i in f) for f in q.f]
            out.m += q.m
            out.sharp |= {frozenset(i + b for i in e) for e in q.sharp}
    return out


def ready(d):
    """To Blender axes, facing +X, nose at the origin."""
    for m in d.values():
        m.v = [(-x, y, z) for x, y, z in m.v]
        orient(m)
    return d


# ---------------------------------------------------------------- craft
def jumbo():
    """Boeing 747-100: 70.66 m long, 59.6 m span, 19.3 m high."""
    lo = [(0, 4.7), (1, 3.5), (3, 2.6), (7, 2.1), (45, 2.1), (58, 3.9), (68, 6.5), (70.3, 7.3)]
    hi = [(0, 4.8), (1, 6.1), (3, 7.7), (5.5, 9.3), (8, 10.0), (18, 10.0), (25, 8.9), (31, 8.5), (55, 8.5), (66, 8.3), (70.3, 7.8)]
    wide = [(0, 0.05), (1, 1.4), (3, 2.4), (7, 3.2), (12, 3.25), (46, 3.25), (58, 2.2), (67, 0.9), (70.3, 0.2)]
    main = [wing(2.6, 12.0, (20.0, 28.6), (16.4, 9.2), (3.7, 4.8), 0.12), wing(12.0, 29.8, (28.6, 44.0), (9.2, 3.9), (4.8, 7.0), 0.10)]
    eng = [q for y, x, z in ((11.7, 24.2, 2.5), (21.2, 32.6, 3.7)) for q in (pod(x, y, z, 1.32, 3.4, tail=0.85), pod(x + 2.6, y, z, 0.8, 3.6, tail=0.5), fin(z + 0.7, z + 2.0, (x + 1.6, x + 4.0), (4.5, 4.5), y, 0.05))]
    return ready({'body': body(0, 70.3, lo, hi, wide, 2.05, n=90), 'wings': join(*(both(m) for m in main)), 'engines': join(*(both(m) for m in eng)),
                  'fin': fin(8.0, 19.3, (51.5, 64.2), (13.5, 4.6)), 'tail': join(both(wing(0.6, 11.1, (57.5, 66.3), (9.3, 2.6), (7.6, 8.9), 0.09)))})


def raketa():
    """Raketa river hydrofoil: 27 m long, 5 m wide. Its foils are the lowest points, at z = 0."""
    lo = [(0, 3.0), (2, 2.2), (6, 1.75), (13, 1.6), (13.05, 1.75), (22, 1.8), (26.5, 2.3), (27, 2.5)]
    hi = [(0, 3.15), (2, 3.3), (6, 3.35), (24, 3.25), (27, 3.1)]
    wide = [(0, 0.05), (2, 1.0), (5, 1.75), (10, 2.1), (24, 1.9), (27, 1.4)]
    hull = body(0, 27, lo, hi, wide, 3.2, 0.7, n=70)
    cabin = body(3.6, 25.4, [(3.6, 3.1), (25.4, 3.0)], [(3.6, 3.2), (5.4, 4.0), (8, 4.75), (12, 4.8), (21, 4.65), (25.4, 3.3)], [(3.6, 0.5), (6, 1.55), (10, 1.85), (22, 1.7), (25.4, 0.9)], 2.8)
    house = body(5.6, 10.4, [(5.6, 4.0), (10.4, 4.6)], [(5.6, 4.2), (6.6, 5.3), (7.6, 5.55), (10.4, 4.85)], [(5.6, 0.6), (7, 1.05), (10.4, 0.7)], 2.6)
    foils = [join(both(wing(0, 2.5, (x, x + 0.5), (1.5, 0.9), (0.0, 0.35), 0.09)), *(fin(0.1, 2.2, (x + 0.35, x + 0.1), (0.8, 1.1), y, 0.10) for y in (-1.5, 0, 1.5))) for x in (5.4, 21.0)]
    panes = join(*(both(box(x, x + 1.15, 1.72, 1.86, 3.75, 4.25, 'glass')) for x in spread(9.0, 20.4, 8)))
    return ready({'hull': hull, 'cabin': cabin, 'house': house, 'foil_front': foils[0], 'foil_rear': foils[1], 'panes': panes})


def sm1():
    """SM-1, 1961: 20 m long, two sets of wings in line."""
    b = body(0, 20, [(0, 1.0), (3, 0.45), (8, 0.3), (15, 0.5), (20, 1.25)], [(0, 1.1), (3, 1.7), (8, 1.9), (15, 1.8), (20, 1.5)], [(0, 0.05), (2, 0.55), (7, 0.75), (14, 0.65), (20, 0.12)], 2.3, 0.5)
    w = [q for x, s in ((5.0, 4.6), (13.4, 5.2)) for q in (*both(wing(0.4, s, (x, x), (3.0, 3.0), (0.75, 0.6), 0.10)), *both(fin(0.05, 0.95, (x - 0.2, x), (3.6, 3.0), s, 0.05)))]
    seats = join(*(body(x, x + 1.5, [(x, 1.7), (x + 1.5, 1.7)], [(x, 1.75), (x + 0.5, 2.25), (x + 1.5, 1.85)], [(x, 0.1), (x + 0.5, 0.36), (x + 1.5, 0.2)], 2, n=12, mat='glass') for x in (4.4, 6.4, 8.4)))
    return ready({'body': b, 'wings': join(*w), 'seats': seats, 'engine': pod(10.8, 0, 2.35, 0.52, 4.2), 'fin': fin(1.4, 3.5, (15.8, 17.6), (3.4, 1.9)), 'tail': join(both(wing(0, 2.2, (17.4, 18.1), (1.9, 1.2), (3.5, 3.7), 0.08)))})


def sm2():
    """SM-2, 1962: one broad wing, a high tail, and a jet in the nose that blows under the wing."""
    b = body(0, 19.8, [(0, 1.1), (3, 0.4), (8, 0.15), (10.8, 0.12), (10.9, 0.35), (15, 0.6), (19.8, 1.5)], [(0, 1.25), (2.4, 1.95), (4, 2.15), (10, 2.0), (16, 1.95), (19.8, 1.8)], [(0, 0.08), (2, 0.72), (6, 0.85), (13, 0.7), (19.8, 0.14)], 2.4, 0.5)
    w = [*both(wing(0.5, 5.6, (7.0, 7.4), (5.0, 4.4), (1.05, 0.85), 0.11)), *both(fin(0.0, 1.35, (6.6, 7.2), (5.6, 4.8), 5.75, 0.05))]
    seats = join(*(body(x, x + 1.6, [(x, 1.95), (x + 1.6, 1.9)], [(x, 2.0), (x + 0.5, 2.55), (x + 1.6, 2.05)], [(x, 0.1), (x + 0.5, 0.40), (x + 1.6, 0.2)], 2, n=12, mat='glass') for x in (4.6, 6.6)))
    return ready({'body': b, 'wings': join(*w), 'seats': seats, 'intake': pod(1.7, 0, 1.95, 0.42, 2.4), 'engine': pod(12.6, 0, 2.35, 0.48, 3.6), 'fin': fin(1.7, 5.0, (13.4, 16.6), (5.4, 2.6)), 'tail': join(both(wing(0, 3.3, (16.4, 17.6), (2.7, 1.7), (5.0, 5.5), 0.08)))})


OLO = [(0, 3.0), (2, 1.8), (6, 0.8), (14, 0.15), (29, 0.1), (29.1, 0.55), (40, 1.6), (52, 4.0), (58.1, 5.3)]
OHI = [(0, 3.2), (2, 4.7), (6, 6.1), (12, 6.8), (38, 6.7), (52, 6.3), (58.1, 5.9)]
OWD = [(0, 0.1), (2, 1.45), (6, 2.0), (12, 2.15), (38, 2.05), (52, 1.05), (58.1, 0.25)]


def orlyonok():
    """A-90 Orlyonok: 58.1 m long, 31.5 m span. The nose and the tail are separate parts, because both come away in the story."""
    part = lambda a, b, n: body(a, b, OLO, OHI, OWD, 2.7, 0.45, n=n)
    cab = body(8.2, 13.5, [(8.2, 6.2), (13.5, 6.6)], [(8.2, 6.3), (9.6, 7.5), (11, 7.7), (13.5, 6.85)], [(8.2, 0.6), (10, 1.15), (13.5, 0.6)], 2.4, mat='glass')
    w = [*both(wing(1.8, 15.0, (16.5, 22.0), (17.0, 11.0), (2.7, 2.5), 0.10)), *both(body_at(15.35, 20.0, 35.0, 0.4, 3.0, 0.42))]
    tail = [part(40, 58.1, 30), fin(5.9, 14.6, (41.5, 50.6), (15.0, 7.2), 0, 0.10), *both(wing(0, 13.8, (49.6, 54.6), (8.0, 3.6), (14.7, 16.2), 0.08))]
    return ready({'nose': part(0, 8, 24), 'body': part(8, 40, 50), 'cab': cab, 'wings': join(*w), 'intakes': join(both(pod(5.0, 1.55, 5.0, 0.62, 3.6))),
                  'tail': join(*tail), 'engine': pod(47.6, 0, 15.2, 0.85, 8.4, nose=0.45, tail=0.4), 'props': join(prop(47.5, 0, 15.2, 3.0), prop(47.0, 0, 15.2, 3.0, turn=0.6))})


def body_at(y, x0, x1, z0, z1, w):
    """A float: a narrow hull at the wingtip."""
    m = body(x0, x1, [(x0, lerp(z0, z1, 0.7)), (x0 + 3, z0 + 0.1), (x1, z0 + 0.3)], [(x0, lerp(z0, z1, 0.8)), (x0 + 4, z1), (x1, z1 * 0.9)], [(x0, 0.05), (x0 + 3, w), (x1, w * 0.6)], 2.6, 0.4, n=30, k=24)
    m.v = [(a, b + y, c) for a, b, c in m.v]
    return m


def viceroy():
    """REGENT Viceroy: about 17 m long, 20 m span, twelve propellers."""
    b = body(0, 16.8, [(0, 1.7), (2, 0.8), (6, 0.45), (10, 0.7), (16.8, 2.3)], [(0, 1.9), (2.2, 3.0), (4, 3.35), (9, 3.3), (16.8, 2.7)], [(0, 0.1), (2, 0.95), (6, 1.15), (10, 0.9), (16.8, 0.15)], 2.5, 0.5)
    ys = spread(1.9, 9.0, 6)
    w = both(wing(0.3, 9.9, (5.2, 6.6), (2.7, 1.5), (3.3, 3.8), 0.13))
    eng = join(*(both(pod(lerp(4.6, 6.0, (y - 0.3) / 9.6), y, lerp(3.25, 3.7, y / 10), 0.2, 1.5)) for y in ys))
    props = join(*(both(prop(lerp(4.55, 5.95, (y - 0.3) / 9.6), y, lerp(3.25, 3.7, y / 10), 0.66, 5, y)) for y in ys))
    return ready({'body': b, 'wings': join(*w), 'pods': eng, 'props': props, 'fin': fin(2.5, 5.9, (12.8, 15.0), (3.4, 1.7)), 'tail': join(both(wing(0, 3.0, (14.7, 15.5), (1.7, 1.0), (5.9, 6.1), 0.09)))})


def delta(long, span, back, name):
    """Lippisch's idea: a wing with a straight front edge that tapers backwards and droops to small floats."""
    s = long / 8.0
    b = body(0, long, [(0, 0.9 * s), (1.5 * s, 0.35 * s), (4 * s, 0.3 * s), (long, 1.2 * s)], [(0, 1.0 * s), (1.6 * s, 1.7 * s), (3 * s, 1.75 * s), (long, 1.4 * s)], [(0, 0.05), (1.5 * s, 0.5 * s), (4 * s, 0.45 * s), (long, 0.08)], 2.3, 0.4)
    w = both(wing(0.3 * s, span / 2, (2.2 * s, 2.5 * s), (back * s, 0.9 * s), (1.25 * s, 0.35 * s), 0.10))
    f = both(body_at(span / 2, 1.9 * s, 4.4 * s, 0.05 * s, 0.6 * s, 0.17 * s))
    return ready({'body': b, 'wings': join(*w, *f), 'fin': fin(1.2 * s, 2.7 * s, (6.2 * s, 7.0 * s), (1.6 * s, 0.9 * s)), 'tail': join(both(wing(0, 1.5 * s, (6.9 * s, 7.1 * s), (1.0 * s, 0.7 * s), (2.7 * s, 2.8 * s), 0.08))),
                  'engine': pod(2.9 * s, 0, 2.1 * s, 0.26 * s, 1.5 * s), 'prop': prop(4.5 * s if name == 'airfish' else 2.85 * s, 0, 2.1 * s, 0.75 * s, 3)})


def ship():
    """A small cargo ship, 128 m long, seen from above."""
    lo = [(0, 1.0), (6, -2), (120, -2), (128, 0)]
    hull = body(0, 128, lo, [(0, 9.5), (14, 7.5), (128, 7.0)], [(0, 0.3), (8, 4.6), (22, 8.6), (112, 8.8), (128, 6.6)], 5, 0.1, n=60, mat='ship')
    hatch = join(*(box(x, x + 15, -5.6, 5.6, 7.2, 9.0, 'hatch') for x in (20, 39, 58, 77)))
    cranes = join(*(box(x, x + 1.4, -0.7, 0.7, 7, 19, 'white') for x in (36.4, 55.4, 74.4)), *(box(x - 9, x, -0.35, 0.35, 17, 17.8, 'white') for x in (36.4, 55.4, 74.4)))
    return ready({'hull': hull, 'hatches': hatch, 'cranes': cranes, 'house': join(box(98, 113, -7.6, 7.6, 7, 17, 'white'), box(99, 105, -8.4, 8.4, 17, 20, 'white'), box(108, 112, -1.8, 1.8, 17, 23, 'red'))})


def person(h=1.8):
    """Good enough at 40 pixels tall."""
    k = h / 1.8
    col = lambda y, prof: Mesh().revolve([(z * k, r * k) for z, r in prof], 0, y * k, 0, 12, 'cloth', caps=(True, True), axis='z')
    head = Mesh().revolve([(z * k, r * k) for z, r in [(1.52, 0.03), (1.56, 0.085), (1.66, 0.11), (1.76, 0.08), (1.80, 0.01)]], 0, 0, 0, 12, 'skin', caps=(True, True), axis='z')
    return join(col(0.1, [(0, 0.09), (0.45, 0.07), (0.88, 0.10)]), col(-0.1, [(0, 0.09), (0.45, 0.07), (0.88, 0.10)]), col(0, [(0.84, 0.17), (1.1, 0.16), (1.4, 0.21), (1.5, 0.12), (1.54, 0.05)]),
                col(0.25, [(0.85, 0.045), (1.15, 0.05), (1.42, 0.06)]), col(-0.25, [(0.85, 0.045), (1.15, 0.05), (1.42, 0.06)]), head)


# ---------------------------------------------------------------- land
def noise(shape_, seed, fall=3.0):
    """Soft periodic 2D noise, spread 1."""
    r = np.random.default_rng(seed)
    a, b = np.fft.fftfreq(shape_[0]) * shape_[0], np.fft.rfftfreq(shape_[1]) * shape_[1]
    d = np.sqrt(a[:, None] ** 2 + b[None, :] ** 2)
    d[0, 0] = 1
    z = np.fft.irfftn(np.fft.rfftn(r.standard_normal(shape_)) * np.where(d < 1, 0, d ** (-fall / 2)), s=shape_, axes=(0, 1))
    return (z - z.mean()) / z.std()


def inside(x, y, poly):
    """How far points are inside a polygon, in metres. Negative outside."""
    best, hit = np.full(x.shape, 1e18), np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        ex, ey = bx - ax, by - ay
        t = np.clip(((x - ax) * ex + (y - ay) * ey) / max(ex * ex + ey * ey, 1e-9), 0, 1)
        best = np.minimum(best, (x - ax - t * ex) ** 2 + (y - ay - t * ey) ** 2)
        if ay != by:
            hit ^= ((ay > y) != (by > y)) & (x < ex * (y - ay) / (by - ay) + ax)
    return np.where(hit, 1, -1) * np.sqrt(best)


def grid(xs, ys, z):
    """Vertices and faces of a height map."""
    n, m = len(xs), len(ys)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    v = np.stack([X.ravel(), Y.ravel(), z.ravel()], 1)
    i = np.arange(n * m).reshape(n, m)
    f = np.stack([i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()], 1)
    return v, f


# The dock at Kaspiysk, traced from the public domain photograph of 19 March 1968, in that picture's pixels.
def dock_point(px, py):
    """Photo pixel to metres, with the craft where our own craft lies."""
    a = 147.6 * pi / 180
    u, w = (px - 500) * 3.29, (py - 335) * 3.29
    sx, sy = 1028 + u * cos(a) - w * sin(a), 514 + u * sin(a) + w * cos(a)
    return (sx - 999) / 10.2, -(sy - 500) / 10.2


BASIN = [(-900, 200), (136, 345), (180, 352), (225, 350), (262, 378), (330, 385), (390, 398), (440, 418), (480, 446), (520, 470), (548, 492), (585, 505), (625, 497), (658, 482), (684, 440), (696, 380), (680, 336), (640, 316), (580, 296),
         (530, 270), (478, 234), (446, 204), (425, 172), (398, 130), (372, 80), (320, 62), (262, 40), (230, -20), (260, -300), (400, -900), (-900, -900)]
SHEDS = [[(745, 85), (800, 82), (806, 160), (770, 170), (750, 130)], [(712, 112), (742, 108), (744, 146), (708, 142)], [(476, 556), (572, 604), (540, 640), (440, 602)], [(516, 492), (596, 540), (574, 574), (500, 532)], [(446, 486), (486, 510), (462, 552), (430, 530)]]
PIER = [(520, 402), (540, 414), (492, 500), (470, 488)]
STAGE = [(545, 305), (636, 345), (622, 368), (536, 330)]
BARGE = [(322, 160), (372, 180), (288, 330), (242, 318)]
WALL = [(740, 176), (752, 200), (738, 250), (762, 296), (806, 322)], [(806, 378), (770, 402), (764, 432), (668, 600), (590, 578), (560, 560)]


def dock(size=1100.0, step=1.6):
    """Height of the ground around the basin. Returns vertices and faces."""
    xs = np.arange(-size * 0.55, size * 0.55, step)
    ys = np.arange(-size * 0.42, size * 0.42, step)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    n1, n2 = noise(X.shape, 4, 2.6), noise(X.shape, 9, 1.8)
    d = -inside(X, Y, [dock_point(*p) for p in BASIN]) + n1 * 1.2 + n2 * 0.5          # metres from the water's edge
    z = np.clip(d * 0.16, -4, 2.2) + np.clip(d / 60, 0, 1) * (0.5 * n1 + 0.25 * n2 + 0.6)
    return grid(xs, ys, z)


def island(high=230.0, long=2600.0, deep=1300.0, step=9.0):
    """A bare rocky island. The nearest shore is at x = 0, y runs across the view."""
    xs, ys = np.arange(-60, deep, step), np.arange(-long / 2, long / 2, step)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    a, b = noise(X.shape, 21, 3.4), noise(X.shape, 33, 2.4)
    ridge = 1 - np.abs(noise(X.shape, 5, 3.0)) * 0.55
    q = np.sqrt(((X - deep * 0.45) / (deep * 0.47)) ** 2 + (Y / (long * 0.47)) ** 2) + a * 0.09
    dome = np.clip(1 - q, -0.2, 1)
    z = high * (np.sign(dome) * np.abs(dome) ** 0.62) * (0.62 + 0.42 * ridge) + np.clip(dome * 8, 0, 1) * (b * 7)
    return grid(xs, ys, np.maximum(z, -12))


# Shoreline of Manhattan as latitude and longitude, read by eye from memory of the map, clockwise from the Battery. Good to about 200 m.
SHORE = [(40.7005, -74.0150), (40.7170, -74.0165), (40.7290, -74.0118), (40.7425, -74.0092), (40.7570, -74.0050), (40.7720, -73.9948), (40.7855, -73.9850), (40.7975, -73.9752), (40.8190, -73.9605), (40.8310, -73.9520), (40.8505, -73.9462),
         (40.8690, -73.9330), (40.8782, -73.9262), (40.8740, -73.9108), (40.8630, -73.9145), (40.8480, -73.9285), (40.8350, -73.9345), (40.8200, -73.9335), (40.8075, -73.9315), (40.8010, -73.9287), (40.7920, -73.9365), (40.7830, -73.9435),
         (40.7760, -73.9418), (40.7590, -73.9582), (40.7430, -73.9715), (40.7350, -73.9742), (40.7270, -73.9715), (40.7110, -73.9772), (40.7095, -73.9900), (40.7050, -74.0030), (40.7010, -74.0110)]
PARK = [(40.7681, -73.9819), (40.7647, -73.9730), (40.7969, -73.9493), (40.8003, -73.9582)]


def city(points):
    """Metres east and north of the middle of the island."""
    k = 111320 * cos(40.79 * pi / 180)
    return [((b + 73.9712) * k, (a - 40.7894) * 111130) for a, b in points]


if __name__ == '__main__':
    from shape import closed, shells, volume
    for name, d in {'jumbo': jumbo(), 'raketa': raketa(), 'sm1': sm1(), 'sm2': sm2(), 'orlyonok': orlyonok(), 'viceroy': viceroy(), 'x112': delta(7.7, 5.8, 3.6, 'x112'), 'airfish': delta(17.2, 15.0, 3.6, 'airfish'), 'ship': ship(), 'person': {'p': person()}}.items():
        v = [p for m in d.values() for p in m.v]
        bad = [n for n, m in d.items() for s in shells(m) if closed(m, s) and volume(m, s) < 0]
        print(f'{name:9} ' + ' '.join(f'{max(p[k] for p in v) - min(p[k] for p in v):6.1f}' for k in range(3)), sum(len(m.f) for m in d.values()), 'faces', 'inside out: ' + str(bad) if bad else 'ok')
    c = city(SHORE)
    print('Manhattan', round(max(sqrt((a - e) ** 2 + (b - f) ** 2) for a, b in c for e, f in c)), 'm long. Nose at', dock_point(370, 262), 'tail', dock_point(612, 420), 'barge', [tuple(round(q) for q in dock_point(*p)) for p in BARGE])
    print('dock', [a.shape for a in dock()], 'island', [a.shape for a in island()], round(float(island()[0][:, 2].max())))
