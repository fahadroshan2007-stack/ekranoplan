"""Everything that is not the KM: other craft, a ship, people, land. Plain numbers, no Blender calls.

Craft use metres aft of the nose, metres to port and metres up, and are handed out facing +X with the nose at x = 0.
Lengths and spans are published figures. Shapes are traced from drawings and photographs, which are used for measuring only.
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
def airliner():
    """Boeing 707-320, from the FlightGear model in render/models/b707 (see the licence there). 46.6 m long, 43.4 m span, wheels up.
    Returns {part: (vertices, faces, texture place of each face corner)} facing +X with the nose at the origin and the belly at 0."""
    import json
    from pathlib import Path
    d = json.loads((Path(__file__).parent.parent / 'models/b707/b707.json').read_text())
    return {k: (np.array(p['v'], np.float32) / 1000, p['f'], p['uv']) for k, p in d.items()}


def screen(x0, x1, z0, z1, w, slope=0.75):
    """A small sloping windscreen."""
    q = lambda x, z, h: [(x, -h, z), (x, h, z), (x + 0.05, h, z), (x + 0.05, -h, z)]
    return Mesh().loft([q(x0, z0, w), q(x1, z1, w * slope)], 'glass', sharp=(0, 1, 2, 3))


def strut(a, b, r=0.05):
    """A straight round bar between two points."""
    d = [q - p for p, q in zip(a, b)]
    n = sqrt(sum(v * v for v in d))
    d = [v / n for v in d]
    u = (0, 0, 1) if abs(d[2]) < 0.8 else (1, 0, 0)
    e = [d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0]]
    k = sqrt(sum(v * v for v in e))
    e = [v / k for v in e]
    f = [d[1] * e[2] - d[2] * e[1], d[2] * e[0] - d[0] * e[2], d[0] * e[1] - d[1] * e[0]]
    ring = lambda p: [tuple(p[i] + r * (cos(2 * pi * j / 8) * e[i] + sin(2 * pi * j / 8) * f[i]) for i in range(3)) for j in range(8)]
    return Mesh().loft([ring(a), ring(b)], 'dark')


def blade(root, tip, t=0.10, mat='paint'):
    """A flat fin given as (front, back, height) at its foot and at its top."""
    return fin(root[2], tip[2], (root[0], tip[0]), (root[1] - root[0], tip[1] - tip[0]), 0.0, t, mat)


def raketa():
    """Raketa river hydrofoil: 27 m long, 5 m wide. Its foils are the lowest points, at z = 0."""
    lo = [(0, 3.05), (1.2, 2.55), (4, 1.95), (9, 1.62), (15, 1.55), (15.05, 1.72), (22, 1.8), (26.0, 2.1), (27, 2.45)]
    hi = [(0, 3.25), (2, 3.32), (6, 3.35), (22, 3.25), (27, 3.05)]
    wide = [(0, 0.04), (1.0, 0.75), (3, 1.45), (6, 2.0), (10, 2.25), (23, 2.15), (27, 1.55)]
    hull = body(0, 27, lo, hi, wide, 3.4, 0.75, n=80)
    cabin = body(4.6, 25.6, [(4.6, 3.1), (25.6, 3.0)], [(4.6, 3.35), (6.2, 4.2), (8.5, 4.85), (12, 4.95), (22, 4.8), (24.2, 4.4), (25.6, 3.4)], [(4.6, 0.6), (6.5, 1.55), (10, 1.95), (22, 1.85), (25.6, 1.0)], 3.4, n=60)
    house = body(5.9, 11.2, [(5.9, 4.0), (11.2, 4.7)], [(5.9, 4.2), (6.9, 5.35), (8.0, 5.7), (9.6, 5.65), (11.2, 5.0)], [(5.9, 0.7), (7, 1.2), (9.5, 1.2), (11.2, 0.8)], 3.0)
    engine = body(19.4, 24.4, [(19.4, 4.6), (24.4, 4.0)], [(19.4, 4.9), (20.4, 5.25), (23, 5.1), (24.4, 4.4)], [(19.4, 0.7), (21, 1.0), (24.4, 0.7)], 3.0)
    foils = [join(both(wing(0, w, (x, x + 0.35), (1.35, 0.8), (0.0, 0.42), 0.09)), *(fin(0.05, 2.3, (x + 0.30, x + 0.05), (0.75, 1.15), y, 0.10) for y in (-1.6, 0, 1.6))) for x, w in ((5.2, 2.5), (21.4, 2.3))]
    side = lambda x: 1.95 if x < 22 else 1.86
    panes = join(*(both(box(x, x + 0.92, side(x) - 0.10, side(x) + 0.03, 3.72, 4.32, 'glass')) for x in spread(8.6, 21.6, 13)))
    front = join(*(both(box(x, x + 0.62, 1.10, 1.24, 4.95, 5.36, 'glass')) for x in (7.0, 7.8, 8.6)), screen(6.42, 6.86, 4.92, 5.34, 0.9, 0.9))
    rail = join(*(both(strut((x, 1.9, 3.3), (x, 1.9, 3.95), 0.03)) for x in (24.8, 25.6, 26.4)), *both(strut((24.8, 1.9, 3.95), (26.8, 1.6, 3.95), 0.03)), strut((9.6, 0, 5.6), (10.4, 0, 7.4), 0.05), strut((10.2, -0.7, 6.9), (10.2, 0.7, 6.9), 0.04))
    return ready({'hull': hull, 'cabin': cabin, 'house': house, 'motor': engine, 'foil_front': foils[0], 'foil_rear': foils[1], 'panes': panes, 'panes_front': front, 'rail': rail})


def sm1():
    """SM-1, 1961: 20.0 m long, 10.3 m span. Side shape traced from a published drawing and checked against four photographs."""
    b = body(0, 19.9, [(0, 0.55), (1.5, 0.42), (3.5, 0.22), (6, 0.06), (13.8, 0.05), (16, 0.28), (18.5, 0.72), (19.9, 1.12)], [(0, 0.64), (1, 0.76), (3, 0.84), (8.7, 0.98), (19.6, 1.12), (19.9, 1.2)],
             [(0, 0.05), (0.8, 0.22), (3, 0.38), (8, 0.46), (14.5, 0.45), (18, 0.22), (19.9, 0.05)], 2.6, 0.4, n=90)
    deck = body(8.7, 19.4, [(8.7, 0.8), (19.4, 0.95)], [(8.7, 0.98), (9.6, 1.42), (12.8, 1.44), (15, 1.38), (19.4, 1.36)], [(8.7, 0.1), (9.5, 0.40), (13, 0.40), (15.2, 0.28), (19.4, 0.06)], 3.0, n=50)
    main = [q for s in (1,) for q in both(wing(0.4, 5.1, (7.9, 7.9), (3.5, 3.5), (0.62, 0.48), 0.11))] + both(fin(0.03, 0.88, (8.2, 7.4), (3.0, 4.2), 5.13, 0.035))
    rear = both(wing(0.2, 4.1, (16.8, 17.7), (3.1, 2.2), (0.95, 0.72), 0.09)) + both(fin(0.50, 1.12, (17.9, 17.4), (1.9, 2.6), 4.12, 0.035))
    holes = join(*(box(x, x + 0.62, -0.27, 0.27, 1.30, 1.50, 'dark') for x in (9.75, 11.05, 12.15)))
    seats = join(*(box(x + 0.42, x + 0.60, -0.16, 0.16, 1.3, 1.78) for x in (9.75, 11.05, 12.15)))
    jet = join(Mesh().revolve([(0.0, 0.02), (0.0, 0.20), (0.35, 0.25), (0.55, 0.20), (0.75, 0.30), (1.5, 0.33), (2.0, 0.30), (2.25, 0.22), (2.55, 0.17), (2.55, 0.02)], 12.6, 0, 2.2, 28, sharp_rings=(1, 3, 4, 8)))
    ribs = join(*(Mesh().revolve([(0, 0.30), (0, 0.37), (0.06, 0.37), (0.06, 0.30)], x, 0, 2.2, 28, 'dark', sharp_rings=(1, 2)) for x in (13.35, 13.8, 14.3)))
    legs = join(*(both(strut((a, 0.24, 1.35), (c, 0.18, 1.95), 0.035)) for a, c in ((13.3, 13.7), (14.3, 13.8), (13.7, 14.2), (14.5, 14.35))))
    return ready({'body': b, 'deck': deck, 'wing_main': join(*main), 'wing_rear': join(*rear), 'holes': holes, 'seats': seats, 'glass': screen(8.95, 9.6, 1.18, 1.62, 0.32), 'engine': jet, 'ribs': ribs, 'legs': legs,
                  'fin_front': blade((10.4, 12.0, 1.35), (12.35, 12.85, 3.0), 0.09), 'fin': blade((14.9, 18.35, 1.25), (18.0, 18.95, 2.75), 0.06), 'rudder': blade((18.4, 19.35, 1.25), (19.0, 19.75, 2.75), 0.06),
                  'ski': join(box(0.25, 1.15, -0.22, 0.22, 0.22, 0.28), *(strut((x, 0, 0.26), (x + 0.1, 0, 0.62), 0.035) for x in (0.45, 0.95))), 'spray': join(both(box(3.2, 6.0, 0.30, 0.52, 0.12, 0.17)))})


def sm2():
    """SM-2, 1962: 20.0 m long, 11.5 m span. One broad wing, a high tail, and a jet in the nose that blows under the wing."""
    b = body(0, 19.3, [(0, 0.62), (0.8, 0.42), (3, 0.10), (6.5, 0.04), (13.8, 0.04), (13.85, 0.16), (17, 0.34), (18.8, 0.60), (19.3, 0.95)], [(0, 1.0), (0.5, 1.1), (3, 1.16), (8, 1.22), (12, 1.22), (19.3, 1.24)],
             [(0, 0.24), (0.5, 0.38), (2, 0.46), (12, 0.47), (16, 0.42), (19.3, 0.16)], 3.0, 0.35, n=90)
    deck = body(7.4, 13.4, [(7.4, 1.05), (13.4, 1.1)], [(7.4, 1.2), (8.0, 1.5), (11.2, 1.52), (12.6, 1.42), (13.4, 1.3)], [(7.4, 0.15), (8.0, 0.40), (11.4, 0.40), (13.4, 0.25)], 3.2)
    dorsal = body(12.3, 19.0, [(12.3, 1.1), (19.0, 1.1)], [(12.3, 1.86), (13.2, 1.84), (15.0, 1.66), (19.0, 1.5)], [(12.3, 0.34), (14, 0.36), (17, 0.26), (19.0, 0.14)], 2.8)
    w = both(wing(0.42, 5.7, (8.2, 8.2), (3.5, 3.5), (0.72, 0.50), 0.11)) + both(fin(0.04, 1.02, (9.0, 8.1), (3.0, 4.5), 5.73, 0.035))
    flaps = both(wing(0.5, 5.6, (11.74, 11.74), (0.62, 0.62), (0.70, 0.48), 0.10))
    holes = join(*(box(x, x + 0.72, -0.27, 0.27, 1.38, 1.58, 'dark') for x in (8.2, 9.3, 10.45)))
    seats = join(*(box(x + 0.50, x + 0.70, -0.16, 0.16, 1.4, 1.84) for x in (8.2, 9.3, 10.45)))
    mouth = join(Mesh().revolve([(-0.03, 0.01), (-0.03, 0.20)], 0.0, 0, 0.82, 24, 'dark', caps=(True, True)), box(12.22, 12.32, -0.24, 0.24, 1.36, 1.76, 'dark'))
    vents = join(*both(box(3.9, 4.6, 0.40, 0.50, 0.58, 0.84, 'dark')))
    tail = both(wing(0.0, 5.0, (17.4, 18.75), (2.55, 1.2), (3.17, 3.3), 0.07))
    return ready({'body': b, 'deck': deck, 'dorsal': dorsal, 'wings': join(*w), 'flaps': join(*flaps), 'front_wing': join(both(wing(0.4, 1.7, (3.85, 3.95), (0.75, 0.6), (0.95, 0.95), 0.10))), 'holes': holes, 'seats': seats, 'glass': screen(7.5, 8.1, 1.3, 1.72, 0.32),
                  'mouth_dark': mouth, 'vents_dark': vents, 'fin': blade((13.6, 18.7, 1.5), (17.4, 18.75, 3.12), 0.055), 'rudder': blade((18.75, 19.2, 1.0), (18.8, 19.25, 3.12), 0.10), 'tail': join(*tail), 'mast': strut((6.1, 0, 1.2), (6.0, 0, 1.85), 0.04)})


def sm5():
    """SM-5, 1963: 18.0 m long, 9.5 m span, the KM's layout at about a fifth of its length. Traced from the one good photograph."""
    b = body(0, 17.0, [(0, 0.95), (1, 0.62), (3, 0.30), (6, 0.10), (9.5, 0.06), (9.55, 0.20), (14.5, 0.38), (17.0, 0.95)], [(0, 1.05), (1, 1.18), (3, 1.42), (6, 1.52), (12, 1.58), (15, 1.5), (17.0, 1.1)],
             [(0, 0.04), (1, 0.34), (3, 0.62), (6, 0.72), (11, 0.68), (14, 0.48), (17.0, 0.06)], 2.6, 0.45, n=90)
    cab = body(1.5, 3.6, [(1.5, 1.1), (3.6, 1.35)], [(1.5, 1.22), (2.2, 1.68), (2.9, 1.72), (3.6, 1.48)], [(1.5, 0.12), (2.3, 0.36), (3.6, 0.22)], 2.4)
    dorsal = body(7.9, 12.4, [(7.9, 1.4), (12.4, 1.45)], [(7.9, 2.12), (8.6, 2.10), (12.4, 1.6)], [(7.9, 0.42), (10, 0.36), (12.4, 0.12)], 2.8)
    shield = join(box(6.1, 7.75, -0.55, 0.55, 1.45, 2.02))
    w = both(wing(0.6, 4.7, (6.1, 6.1), (3.3, 3.3), (0.95, 0.62), 0.11)) + both(fin(0.18, 1.08, (7.0, 5.7), (2.0, 4.1), 4.73, 0.035))
    pipes = join(*both(pod(11.0, 0.62, 1.12, 0.24, 2.7, nose=0.35, tail=0.7)))
    vents = join(*both(pod(4.1, 0.62, 1.22, 0.20, 1.3, nose=0.4, tail=0.85)))
    return ready({'body': b, 'cab': cab, 'dorsal': dorsal, 'shield': shield, 'wings': join(*w), 'pipes': pipes, 'nozzles': vents, 'glass': screen(1.78, 2.12, 1.38, 1.66, 0.26), 'mouth_dark': box(7.84, 7.92, -0.32, 0.32, 1.56, 2.02, 'dark'),
                  'fin': blade((11.4, 15.0, 1.5), (15.4, 17.0, 3.18), 0.055), 'rudder': blade((15.05, 15.9, 0.55), (17.05, 17.6, 3.18), 0.07), 'tail': join(both(wing(0.0, 2.9, (15.3, 16.5), (2.3, 1.5), (3.22, 3.36), 0.07))),
                  'line_dark': join(*both(box(3.2, 14.6, 0.55, 0.70, 0.80, 0.86, 'dark')))})


OLO = [(0, 3.6), (1.2, 3.45), (2.2, 2.6), (4, 1.6), (6.5, 0.7), (10, 0.12), (30, 0.02), (33, 0.05), (33.1, 0.45), (40, 1.7), (45.5, 3.4), (46.2, 4.0)]
OHI = [(0, 4.1), (0.6, 4.55), (1.6, 4.6), (3, 4.85), (5, 5.25), (7, 5.6), (12, 5.75), (30, 5.75), (45, 5.55), (46.2, 5.3)]
OWD = [(0, 0.08), (0.5, 0.50), (1.5, 0.75), (3, 1.55), (5, 2.15), (8, 2.35), (12, 1.95), (30, 1.88), (40, 1.55), (45, 0.65), (46.2, 0.12)]


def orlyonok():
    """A-90 Orlyonok: 58.1 m long, 31.5 m span. Traced from a published drawing and photographs of the craft kept in Moscow.
    The nose and the tail are separate parts, because both come away in the story. The nose hinges 11.5 m aft."""
    H = 11.5
    part = lambda a, b, n: body(a, b, OLO, OHI, OWD, 2.7, 0.55, n=n, k=48)
    cheeks = [q for q in both(moved(body(2.6, 10.4, [(2.6, 3.9), (5, 2.6), (8, 2.2), (10.4, 2.6)], [(2.6, 4.5), (4.4, 5.2), (8, 5.0), (10.4, 4.0)], [(2.6, 0.15), (4.5, 0.75), (8.5, 0.95), (10.4, 0.62)], 2.2, n=30), 1.75))]     # the two jets sit inside the bow
    pipes = join(*both(Mesh().revolve([(-0.5, 0.60), (0.35, 0.56), (0.40, 0.50), (0.0, 0.46), (0.0, 0.02)], 10.2, 2.35, 3.0, 28, 'dark', sharp_rings=(1, 2))))
    brow = join(*both(moved(body(2.0, 4.3, [(2.0, 4.42), (4.3, 4.95)], [(2.0, 4.55), (3.0, 5.02), (4.3, 5.18)], [(2.0, 0.12), (3.0, 0.62), (4.3, 0.55)], 2.2, n=16, mat='glass'), 0.85)))
    cab = body(5.0, 10.6, [(5.0, 4.9), (10.6, 5.4)], [(5.0, 5.15), (6.4, 6.05), (7.6, 6.35), (9.0, 6.35), (10.6, 5.85)], [(5.0, 0.7), (6.5, 1.35), (8.5, 1.35), (10.6, 0.9)], 2.6)
    panes = join(*(both(box(x, x + 0.52, 1.18, 1.36, 5.72, 6.05, 'glass')) for x in (6.5, 7.15, 7.8)), *(box(5.72, 6.12, y, y + 0.55, 5.62, 5.92, 'glass') for y in (-1.2, -0.6, 0.05, 0.65)))
    turret = join(Mesh().revolve([(5.6, 0.85), (6.65, 0.75), (7.0, 0.45), (7.05, 0.02)], 9.9, 0, 0, 24, axis='z'), *both(strut((9.4, 0.16, 6.75), (7.9, 0.16, 6.8), 0.05)))
    radar = join(Mesh().revolve([(5.6, 0.32), (7.0, 0.28)], 14.0, 0, 0, 16, axis='z'), Mesh().revolve([(6.95, 0.02), (6.98, 0.85), (7.2, 1.05), (7.45, 0.85), (7.5, 0.02)], 14.0, 0, 0, 32, axis='z'))
    root = both(wing(1.5, 3.6, (16.2, 19.6), (14.6, 10.4), (1.75, 1.72), 0.12))
    w = root + both(wing(3.6, 15.2, (19.6, 22.0), (8.5, 6.4), (1.72, 1.35), 0.12))
    flaps = join(*both(wing(3.8, 14.9, (28.15, 28.45), (1.75, 1.45), (1.62, 1.32), 0.10)))
    floats = join(*both(body_at(15.5, 19.0, 30.5, 0.15, 1.75, 0.36)))
    back = join(*(box(x, x + 3.6, -0.55, 0.55, 5.6, 6.0) for x in (20, 24, 28, 32)))
    ports = join(*(both(moved(Mesh().revolve([(-0.05, 0.02), (-0.05, 0.19), (0.05, 0.19), (0.05, 0.02)], 0, 0, 0, 16, 'glass'), 0, spin=True, at=(x, 1.90, 3.75))) for x in (13.5, 17, 21, 25, 29, 33)))
    door = join(*both(box(22.6, 23.7, 1.80, 1.93, 2.5, 4.2)))
    ski = join(*both(box(20.5, 24.5, 0.6, 1.3, -0.35, 0.05)))
    fin_ = join(blade((35.0, 45.0, 5.5), (41.5, 49.6, 10.2), 0.09), blade((41.5, 49.6, 10.2), (45.0, 52.0, 12.0), 0.11))
    rudder = blade((45.1, 46.6, 4.9), (52.05, 53.4, 12.0), 0.10)
    stab = join(*both(wing(0.2, 12.8, (44.4, 55.6), (6.4, 2.3), (12.1, 12.9), 0.08)))
    elev = join(*both(wing(1.2, 12.6, (51.4, 57.7), (1.7, 0.75), (12.14, 12.88), 0.06)))
    engine = body(38.9, 49.5, [(38.9, 12.2), (41, 11.9), (46, 12.0), (49.5, 12.7)], [(38.9, 13.6), (41, 13.9), (45, 13.8), (49.5, 13.1)], [(38.9, 0.62), (41, 0.92), (45, 0.85), (49.5, 0.2)], 2.2)
    spinner = Mesh().revolve([(0, 0.02), (0.25, 0.28), (0.8, 0.48), (2.2, 0.60), (2.2, 0.02)], 36.8, 0, 12.9, 28, 'red')
    props = join(paddle(37.7, 0, 12.9, 3.0, 4, 0.0), paddle(38.5, 0, 12.9, 3.0, 4, pi / 4))
    return ready({'nose': part(0, H, 50), 'nose_cheeks': join(*cheeks), 'nose_pipes_dark': pipes, 'nose_brow_dark': brow, 'nose_cab': cab, 'nose_panes_glass': panes, 'nose_turret': turret,
                  'body': part(H, 34, 40), 'hold_dark': box(H - 0.06, H, -1.35, 1.35, 1.0, 4.5, 'dark'), 'tear_dark': box(34.0, 34.05, -1.6, 1.6, 0.9, 5.2, 'dark'), 'radar': radar, 'wings': join(*w), 'flaps': flaps, 'floats': floats, 'back': back, 'ports_glass': ports, 'door': door, 'ski': ski,
                  'tail': part(34, 46.2, 24), 'tail_fin': fin_, 'tail_rudder': rudder, 'tail_stab': stab, 'tail_elevators': elev, 'engine': engine, 'engine_spinner': spinner, 'props': props})


LLO = [(0, 4.5), (1.5, 3.9), (3, 2.6), (6, 1.2), (10, 0.35), (16, 0.05), (46, 0.0), (46.1, 0.4), (56, 2.4), (62, 4.6), (64.8, 6.2)]
LHI = [(0, 5.2), (0.8, 5.75), (2, 5.8), (4, 6.5), (7, 7.2), (18, 7.35), (52, 7.35), (60, 7.7), (64.8, 7.6)]
LWD = [(0, 0.08), (0.6, 0.6), (2, 0.9), (4, 1.7), (8, 2.35), (20, 2.5), (48, 2.4), (58, 1.5), (64.8, 0.35)]


def lun():
    """Lun: 73.8 m long, 44 m span, 19.2 m high. Traced from a published three-view drawing and photographs taken at Kaspiysk and Derbent."""
    hull = body(0, 64.8, LLO, LHI, LWD, 2.8, 0.55, n=130, k=48)
    cab = body(4.6, 10.0, [(4.6, 5.8), (10, 7.0)], [(4.6, 6.4), (6.0, 7.5), (7.5, 7.75), (10, 7.4)], [(4.6, 0.7), (6, 1.5), (10, 1.3)], 2.6)
    panes = join(*(both(box(x, x + 0.6, 1.36, 1.54, 6.85, 7.25, 'glass')) for x in (6.2, 6.95, 7.7)), *(box(5.35, 5.72, y, y + 0.6, 6.75, 7.1, 'glass') for y in (-1.35, -0.67, 0.07, 0.75)))
    ey = (3.65, 5.55, 7.45, 9.35)
    pylon = join(*both(wing(1.8, 9.6, (10.4, 10.4), (5.4, 5.4), (6.0, 6.0), 0.18)))
    engines = join(*(both(Mesh().revolve([(0.35, 0.60), (0.0, 0.66), (0.05, 0.74), (0.6, 0.90), (3.2, 0.95), (5.4, 0.86), (6.7, 0.66), (6.7, 0.52)], 9.6, y, 6.25, 32, sharp_rings=(6,))) for y in ey))
    mouths = join(*(both(Mesh().revolve([(0.34, 0.01), (0.34, 0.61)], 9.6, y, 6.25, 28, 'dark', caps=(True, True))) for y in ey))
    pipes = join(*(both(Mesh().revolve([(0.0, 0.62), (0.9, 0.52), (0.9, 0.44), (0.2, 0.40), (0.2, 0.02)], 16.3, y, 6.2, 28, 'dark', sharp_rings=(1, 2))) for y in ey))

    def tube(x, y):                                                    # one launch tube: a box with rounded corners that slopes up towards the bow
        rings, long, rise = [], 11.2, 2.75
        for u in spread(0, 1, 8):
            ring = []
            for i in range(24):
                c, s = cos(2 * pi * i / 24), sin(2 * pi * i / 24)
                ring.append((x + long * u, y + 0.78 * abs(c) ** 0.6 * (1 if c >= 0 else -1), 8.1 + rise * (1 - u) + 0.98 * abs(s) ** 0.6 * (1 if s >= 0 else -1)))
            rings.append(ring)
        return Mesh().loft(rings, 'paint', sharp_rings=(0, 7))
    tubes = [join(*both(tube(x, 0.86))) for x in (15.2, 26.8, 38.6)]
    lids = join(*(both(box(x - 0.10, x + 0.02, 0.20, 1.52, 10.0, 11.75, 'dark')) for x in (15.2, 26.8, 38.6)))
    cradles = join(*(body(x + 1.2, x + 10.5, [(x + 1.2, 7.2), (x + 10.5, 7.2)], [(x + 1.2, 9.3), (x + 4, 8.9), (x + 10.5, 7.6)], [(x + 1.2, 0.7), (x + 4, 1.3), (x + 10.5, 1.2)], 2.6, n=16) for x in (15.2, 26.8, 38.6)))
    w = both(wing(2.0, 21.6, (26.6, 26.9), (15.4, 11.6), (3.3, 2.2), 0.12))
    flaps = join(*both(wing(2.4, 21.2, (39.6, 36.3), (2.4, 2.2), (3.15, 2.1), 0.08)))
    floats = join(*both(body_at(21.8, 25.0, 40.2, 0.1, 3.0, 0.42)))
    fin_ = join(blade((51.0, 64.0, 7.2), (59.4, 69.0, 16.4), 0.075), body(52.6, 58, [(52.6, 11.2), (58, 11.0)], [(52.6, 12.3), (54, 13.4), (58, 13.2)], [(52.6, 0.25), (54.2, 0.75), (58, 0.4)], 2.2, n=16),
                body(54.4, 61, [(54.4, 14.0), (61, 14.4)], [(54.4, 15.4), (56, 17.2), (61, 17.2)], [(54.4, 0.35), (56.5, 1.05), (61, 0.5)], 2.2, n=16))
    top = body(58.6, 66, [(58.6, 16.2), (66, 16.4)], [(58.6, 17.6), (60.4, 19.2), (63.5, 19.1), (66, 17.4)], [(58.6, 0.4), (61, 1.15), (66, 0.35)], 2.2, n=20)
    rudder = blade((64.1, 65.6, 7.6), (69.1, 70.9, 16.4), 0.09)
    stab = join(*both(wing(0.2, 17.6, (59.6, 70.4), (7.6, 3.4), (16.5, 18.2), 0.08)))
    elev = join(*both(wing(1.6, 17.4, (67.4, 73.0), (2.0, 0.9), (16.62, 18.15), 0.06)))
    gun = body(57.6, 65.6, [(57.6, 6.8), (65.6, 6.6)], [(57.6, 7.8), (60, 8.6), (64, 8.4), (65.6, 7.6)], [(57.6, 0.4), (60, 1.0), (65.6, 0.6)], 2.4, n=20)
    ports = join(*(both(moved(Mesh().revolve([(-0.05, 0.02), (-0.05, 0.2), (0.05, 0.2), (0.05, 0.02)], 0, 0, 0, 16, 'glass'), 0, spin=True, at=(x, 2.44, 4.75))) for x in (17.5, 19.8, 22.0, 24.5, 30.4, 33, 40.6, 58)))
    return ready({'hull': hull, 'cab': cab, 'panes_glass': panes, 'pylon': pylon, 'engines': engines, 'mouths_dark': mouths, 'pipes_dark': pipes, 'tubes_a': tubes[0], 'tubes_b': tubes[1], 'tubes_c': tubes[2], 'lids': lids, 'cradles': cradles,
                  'wings': join(*w), 'flaps': flaps, 'floats': floats, 'fin': fin_, 'fin_top': top, 'rudder': rudder, 'stab': stab, 'elevators': elev, 'gun': gun, 'ports_glass': ports})


def moved(m, y, spin=False, at=None):
    """Slide a mesh out to one side, or stand a small disc against the hull side at a place."""
    if spin:
        m.v = [(at[0] + b, at[1] + a, at[2] + c) for a, b, c in m.v]
    else:
        m.v = [(a, b + y, c) for a, b, c in m.v]
    return m


def body_at(y, x0, x1, z0, z1, w):
    """A float: a narrow hull at the wingtip."""
    a = min(1.0, (x1 - x0) / 11)
    m = body(x0, x1, [(x0, lerp(z0, z1, 0.7)), (x0 + 3 * a, z0 + 0.1 * a), (x1, z0 + 0.3 * a)], [(x0, lerp(z0, z1, 0.8)), (x0 + 4 * a, z1), (x1, lerp(z0, z1, 0.9))], [(x0, 0.05 * a), (x0 + 3 * a, w), (x1, w * 0.6)], 2.6, 0.4, n=30, k=24)
    return moved(m, y)


def paddle(x, y, z, r, blades, turn):
    """A broad propeller with round tips and a twist, like the ones on Soviet turboprops."""
    m = Mesh()
    for k in range(blades):
        a, rings = turn + 2 * pi * k / blades, []
        for q in spread(0.14, 1.0, 9):
            w = r * 0.085 * min(1, (q / 0.3) ** 0.7) * (1 if q < 0.8 else max(0.12, sqrt(max(0, 1 - ((q - 0.8) / 0.205) ** 2))))
            tw = lerp(1.15, 0.42, q)
            rings.append([(x + d * sin(tw) + e * cos(tw), y + r * q * cos(a) - (d * cos(tw) - e * sin(tw)) * sin(a), z + r * q * sin(a) + (d * cos(tw) - e * sin(tw)) * cos(a)) for d, e in ((-w, 0), (-w * 0.3, 0.04), (w * 0.5, 0.035), (w, 0), (w * 0.4, -0.03), (-w * 0.4, -0.03))])
        m.loft(rings, 'dark', sharp=(0, 3))
    return m


def viceroy():
    """REGENT Viceroy: 17.5 m long, 19.8 m span. High wing with twelve propellers, drooping tips with floats, a boxed tail, and two hydrofoils. Shape read from the maker's flight photographs."""
    b = body(0, 12.6, [(0, 1.75), (0.8, 1.2), (2.5, 0.72), (6, 0.55), (9, 0.75), (12.6, 1.5)], [(0, 1.95), (1.2, 2.35), (2.4, 3.1), (3.8, 3.55), (9.5, 3.6), (12.6, 3.5)], [(0, 0.12), (1, 0.62), (2.6, 1.0), (5, 1.12), (9.5, 0.95), (12.6, 0.22)], 3.0, 0.45, n=70)
    wide = lambda y: (y - 0.0) / 8.6
    inner = both(wing(0.2, 8.6, (4.6, 5.5), (2.0, 1.45), (3.62, 3.72), 0.14))
    droop = both(wing(8.6, 9.7, (5.5, 5.95), (1.45, 1.35), (3.72, 2.9), 0.13)) + both(fin(1.0, 2.95, (6.15, 5.95), (1.15, 1.35), 9.78, 0.12, y1=9.72))
    floats = join(*both(body_at(9.8, 5.2, 8.2, 0.55, 1.05, 0.26)))
    ys = spread(1.7, 8.3, 6)
    eng = join(*(both(pod(lerp(4.0, 4.95, wide(y)), y, lerp(3.55, 3.64, wide(y)), 0.17, 1.5, nose=0.5, tail=0.35)) for y in ys))
    props = join(*(both(prop(lerp(4.08, 5.03, wide(y)), y, lerp(3.55, 3.64, wide(y)), 0.60, 5, y)) for y in ys))
    fin_ = blade((10.2, 12.6, 3.4), (14.0, 15.8, 4.15), 0.12)
    deck = [q for z in (3.75, 4.6) for q in both(wing(0.0, 2.7, (14.2, 14.5), (1.6, 1.4), (z, z + 0.05), 0.11))]
    ends = both(fin(3.75, 4.65, (14.5, 14.5), (1.45, 1.45), 2.72, 0.08))
    foils = join(fin(0.0, 1.0, (4.0, 3.9), (0.5, 0.6), 0, 0.16, 'dark'), *both(wing(0, 1.2, (4.0, 4.25), (0.5, 0.25), (0.0, 0.05), 0.12, mat='dark')), fin(0.1, 2.6, (11.7, 11.6), (0.42, 0.5), 0, 0.18, 'dark'), *both(wing(0, 0.8, (11.7, 11.85), (0.4, 0.2), (0.1, 0.12), 0.12, mat='dark')))
    panes = join(*(both(box(x, x + 0.52, 1.0, 1.17, 2.55, 3.2, 'glass')) for x in (5.4, 6.35, 7.3, 8.25, 9.2)))
    nose = body(1.75, 4.2, [(1.75, 2.45), (4.2, 2.45)], [(1.75, 2.72), (2.7, 3.34), (3.6, 3.6), (4.2, 3.62)], [(1.75, 0.55), (2.7, 1.04), (3.6, 1.13), (4.2, 1.13)], 2.9, n=16, mat='glass')
    strake = join(blade((10.6, 12.6, 2.6), (14.1, 15.4, 3.8), 0.1))
    out = ready({'body': b, 'wings': join(*inner, *droop), 'floats': floats, 'pods': eng, 'props': props, 'fin': fin_, 'boom': strake, 'tail': join(*deck, *ends), 'foils': foils, 'panes_glass': panes, 'nose_glass': nose})
    for m in out.values():                                             # stretched to the published length
        m.v = [(x * 1.1, y, z) for x, y, z in m.v]
    return out


def x112():
    """Collins X-112, 1963: 7.62 m long, 4.27 m span. Outline from a traced side photograph."""
    b = body(0, 7.0, [(0, 0.95), (0.3, 0.62), (1.6, 0.35), (5.6, 0.28), (7.0, 0.98)], [(0, 1.05), (0.4, 1.28), (1.7, 1.28), (5.6, 1.24), (7.0, 1.2)], [(0, 0.10), (0.5, 0.36), (2, 0.40), (5, 0.24), (7.0, 0.05)], 2.5, 0.2)
    w = both(wing(0.3, 2.0, (1.15, 1.35), (4.8, 1.0), (0.78, 0.18), 0.09)) + both(body_at(2.02, 0.9, 3.0, 0.02, 0.36, 0.12))
    return ready({'body': b, 'wings': join(*w), 'fin': blade((5.4, 7.1, 1.2), (6.3, 7.6, 2.4), 0.10), 'tail': join(both(wing(0.0, 1.35, (6.25, 6.7), (1.2, 0.8), (2.42, 2.55), 0.09))), 'hole_dark': box(1.35, 1.95, -0.25, 0.25, 1.2, 1.34, 'dark'), 'glass': screen(1.0, 1.25, 1.22, 1.5, 0.24), 'prop': prop(-0.06, 0, 1.0, 0.62, 2, 1.1)})


def tug():
    """A river pusher tug of the 1950s, 28 m long, drawn as a type and not as one known vessel. Waterline at z = 0."""
    hull = body(0, 28, [(0, 1.4), (1.5, -0.6), (5, -1.5), (24, -1.4), (28, -0.2)], [(0, 3.1), (5, 2.35), (12, 1.75), (24, 1.75), (28, 2.0)], [(0, 0.10), (1.5, 1.5), (5, 2.75), (11, 3.3), (23, 3.2), (28, 2.2)], 4.0, 0.35, n=60)
    low = join(box(7.2, 19.5, -2.2, 2.2, 1.6, 4.0), box(8.4, 13.2, -1.7, 1.7, 4.0, 4.2))
    bridge = join(box(8.0, 12.2, -1.6, 1.6, 4.1, 6.5), box(7.6, 12.6, -1.95, 1.95, 6.5, 6.7))
    stack = Mesh().revolve([(4.0, 0.95), (7.6, 0.85), (7.6, 0.6), (7.4, 0.02)], 15.4, 0, 0, 28, axis='z', sharp_rings=(1, 2))
    band = Mesh().revolve([(6.3, 0.80), (6.3, 0.96), (6.9, 0.94), (6.9, 0.78)], 15.4, 0, 0, 28, 'red', axis='z', sharp_rings=(1, 2))
    panes = join(*(both(box(x, x + 0.8, 1.5, 1.66, 5.2, 6.1, 'glass')) for x in (8.3, 9.5, 10.7)), *(box(7.94, 8.06, y, y + 0.8, 5.2, 6.1, 'glass') for y in (-1.35, -0.4, 0.55)))
    lamps = join(*(both(box(x, x + 0.7, 2.1, 2.26, 2.6, 3.3, 'glass')) for x in (9.0, 11.2, 13.4, 15.6, 17.6)))
    mast = join(strut((12.9, 0, 4.0), (13.3, 0, 11.2), 0.10), strut((13.15, -1.2, 9.2), (13.15, 1.2, 9.2), 0.06), strut((21.5, -0.8, 1.7), (21.5, -0.8, 3.0), 0.16), strut((21.5, 0.8, 1.7), (21.5, 0.8, 3.0), 0.16), strut((21.5, -1.4, 2.7), (21.5, 1.4, 2.7), 0.14))
    tyres = join(*(both(moved(Mesh().revolve([(-0.16, 0.28), (-0.16, 0.55), (0.16, 0.55), (0.16, 0.28)], 0, 0, 0, 18, 'dark'), 0, spin=True, at=(x, 3.34, 1.0))) for x in (9, 12.5, 16, 19.5)))
    boat = body(17.2, 21.0, [(17.2, 4.3), (19, 4.0), (21, 4.3)], [(17.2, 4.7), (21, 4.65)], [(17.2, 0.1), (18.4, 0.7), (21, 0.4)], 3, 0.4, n=16)
    return ready({'hull': hull, 'low': low, 'bridge': bridge, 'stack': stack, 'band_dark': band, 'panes_glass': panes, 'lamps_glass': lamps, 'mast': mast, 'tyres_dark': tyres, 'boat': boat})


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


def lies(px, py):
    """Place in the 1600 x 900 view of the real photograph (shot 1.2) to metres."""
    return (px - 999) / 10.2, -(py - 500) / 10.2


# Floating decks and buildings around the craft, read off the photograph in that view. (corners, height, kind)
DECKS = [([(985, 236), (1298, 236), (1298, 302), (985, 302)], 1.5, 'steel'), ([(975, 302), (1000, 302), (1000, 424), (975, 424)], 1.4, 'steel'),                                      # beyond the port wing
         ([(1214, 324), (1362, 330), (1360, 436), (1214, 436)], 1.4, 'planks'), ([(1362, 366), (1440, 372), (1440, 442), (1362, 440)], 1.3, 'steel'),                                    # between the engines and the shore
         ([(1482, 332), (1640, 332), (1640, 470), (1520, 470), (1482, 440)], 1.7, 'planks'), ([(1486, 470), (1640, 470), (1640, 628), (1560, 628), (1486, 580)], 1.7, 'planks'),        # round the nose
         ([(1200, 538), (1412, 540), (1412, 606), (1560, 612), (1560, 632), (1270, 630), (1200, 624)], 1.4, 'planks'),                                                                  # under the starboard engines
         ([(626, 600), (920, 592), (922, 704), (612, 718)], 1.9, 'planks'), ([(955, 700), (1262, 704), (1262, 764), (955, 768)], 1.5, 'steel'), ([(602, 722), (664, 722), (664, 800), (602, 800)], 1.7, 'pale'),
         ([(742, 40), (764, 40), (764, 330), (742, 330)], 1.6, 'pale'), ([(800, 60), (842, 60), (842, 318), (800, 318)], 1.6, 'planks'), ([(734, 326), (832, 326), (832, 386), (770, 388), (734, 352)], 1.8, 'steel'),
         ([(1452, 300), (1600, 128), (1660, 128), (1660, 200), (1484, 322)], 1.5, 'pale'), ([(1096, 768), (1120, 768), (1124, 900), (1100, 900)], 1.6, 'pale')]
# things standing on the decks: (x, y, length, width, height, turn) in the same view, sizes in metres
ON_DECK = [(1150, 285, 10, 3, 3.2, 0), (1030, 262, 4, 3, 2.6, 0), (1250, 262, 5, 3, 2.2, 0), (1290, 352, 5, 3.4, 2.6, 0), (1240, 410, 3, 2, 1.8, 0), (1404, 404, 4, 3, 2.4, 10), (1560, 360, 7, 3.6, 3.0, 0), (1610, 430, 5, 4, 3.4, 0), (1530, 545, 6, 3, 2.4, 20),
           (1605, 590, 4, 4, 2.8, 0), (1300, 580, 6, 2.2, 1.5, 0), (1370, 566, 3, 2, 2.0, 0), (1240, 570, 2, 2, 1.8, 0), (690, 650, 6, 4, 3.0, 4), (820, 638, 7, 2.6, 2.0, 8), (770, 690, 5, 2, 1.6, -4), (880, 676, 5, 4.4, 3.4, 0), (650, 690, 3, 3, 2.2, 0),
           (1000, 734, 4, 3, 2.6, 0), (1170, 722, 5, 2.4, 2.0, 0), (1235, 738, 3, 4, 3.0, 0), (1080, 730, 3, 2, 1.6, 0), (633, 744, 3.4, 3, 3.2, 0), (820, 90, 3, 3, 3, 0), (752, 110, 2, 1.6, 2, 0), (780, 356, 5, 3, 2.6, 0), (1520, 262, 2.4, 2.4, 2.8, 40), (1575, 180, 2.4, 2.4, 2.8, 40)]
HALLS = [([(414, 2), (690, 2), (690, 104), (414, 104)], 9.0), ([(104, 716), (184, 716), (184, 806), (104, 806)], 5.0), ([(232, 540), (300, 540), (300, 660), (232, 660)], 5.5), ([(420, 158), (545, 172), (540, 212), (416, 198)], 5.0),
         ([(116, 240), (134, 240), (150, 420), (130, 420)], 3.0), ([(122, 500), (140, 500), (146, 660), (128, 660)], 3.0), ([(330, 560), (386, 560), (386, 740), (330, 740)], 4.6), ([(870, 850), (1050, 838), (1056, 900), (876, 912)], 6.5), ([(1180, 836), (1300, 846), (1290, 900), (1176, 890)], 5.0)]
FENCES = [[(330, 6), (92, 70), (92, 706), (190, 706), (190, 818), (96, 830), (90, 1000)], [(700, 0), (730, 90), (700, 130)], [(1500, 790), (1640, 830)]]
ROADS = [([(214, 1100), (212, 480), (236, 250), (330, 150), (412, 126), (700, 122), (735, 60), (742, -400)], 2.6), ([(40, -300), (40, 1200)], 2.4), ([(860, 132), (1080, 100), (1230, 70), (1560, -20), (2300, -260)], 5.0), ([(1110, 900), (1112, 1500)], 2.2), ([(214, 860), (700, 930), (1110, 910), (1700, 960), (2600, 940)], 2.4),
         ([(742, -400), (900, -1200)], 3.0), ([(40, 400), (-700, 380), (-2600, 520)], 3.0), ([(1112, 1500), (600, 2300)], 2.6), ([(-700, 380), (-760, -1500)], 2.4), ([(-700, 380), (-640, 1900)], 2.4)]
BOATS = [(855, 386, 9.0, 0), (888, 426, 4.6, 5), (850, 779, 7.0, 0), (1330, 200, 11, -24), (1390, 178, 8, -24), (560, 740, 6, 80)]


def dock(size=1100.0, step=1.6):
    """Height of the ground around the basin. Returns vertices, faces, and how much each point belongs to a road."""
    xs = np.arange(-size * 0.55, size * 0.55, step)
    ys = np.arange(-size * 0.42, size * 0.42, step)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    n1, n2 = noise(X.shape, 4, 2.6), noise(X.shape, 9, 1.8)
    d = -inside(X, Y, [dock_point(*p) for p in BASIN]) + n1 * 1.2 + n2 * 0.5          # metres from the water's edge
    z = np.clip(d * 0.16, -4, 2.2) + np.clip(d / 60, 0, 1) * (0.5 * n1 + 0.25 * n2 + 0.6)
    road = np.zeros_like(X)
    for pts, half in ROADS:
        q = [lies(*c) for c in pts]
        for a, b in zip(q, q[1:]):
            road = np.maximum(road, np.clip((half - near_line(X, Y, a, b) + n2 * 0.5) / 1.6 + 0.5, 0, 1))
    v, f = grid(xs, ys, z)
    return v, f, road.ravel()


def near_line(x, y, a, b):
    """Distance from points to a straight piece of road."""
    ex, ey = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * ex + (y - a[1]) * ey) / max(ex * ex + ey * ey, 1e-9), 0, 1)
    return np.hypot(x - a[0] - t * ex, y - a[1] - t * ey)


def town(seed=12):
    """Houses and sheds along the roads outside the yard, as (x, y, length, width, height, turn, roof)."""
    r, out = np.random.default_rng(seed), []
    shore = [dock_point(*p) for p in BASIN]
    lines = [[lies(*c) for c in pts] for pts, _ in ROADS]
    legs_ = [(a, b) for q in lines for a, b in zip(q, q[1:])]
    keep = [(sum(lies(*c)[0] for c in q) / len(q), sum(lies(*c)[1] for c in q) / len(q), 16) for q, _ in HALLS]
    for a, b in legs_:
        long, turn = sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2), np.arctan2(b[1] - a[1], b[0] - a[0])
        for s in np.arange(6, long, 13.0):
            for side in (-1, 1):
                for row in (0, 1, 2):
                    if r.random() < (0.42, 0.62, 0.78)[row]:
                        continue
                    big = r.random() < 0.10
                    l, w = (r.uniform(18, 42), r.uniform(10, 16)) if big else (r.uniform(7, 14), r.uniform(5, 8))
                    off = side * (6 + w / 2 + row * 17 + r.uniform(0, 5))
                    x, y = a[0] + s * cos(turn) - off * sin(turn) + r.normal() * 1.5, a[1] + s * sin(turn) + off * cos(turn) + r.normal() * 1.5
                    if abs(x) > 590 or abs(y) > 450 or (-92 < x < 70 and -45 < y < 52):
                        continue
                    if any((x - u) ** 2 + (y - v) ** 2 < (e + max(l, w) * 0.56 + 1) ** 2 for u, v, e in keep):
                        continue
                    here = np.array([[x]]), np.array([[y]])
                    if inside(*here, shore)[0, 0] > -(l * 0.6 + 3) or min(near_line(*here, *q)[0, 0] for q in legs_) < w * 0.5 + 3:
                        continue
                    keep.append((x, y, max(l, w) * 0.56))
                    out.append((x, y, l, w, r.uniform(6, 9) if big else r.uniform(3, 5), turn + (pi / 2 if r.random() < 0.3 else 0) + r.normal() * 0.04, int(r.integers(4))))
    return out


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
    for name, d in {'raketa': raketa(), 'sm1': sm1(), 'sm2': sm2(), 'sm5': sm5(), 'orlyonok': orlyonok(), 'lun': lun(), 'viceroy': viceroy(), 'x112': x112(), 'tug': tug(), 'ship': ship(), 'person': {'p': person()}}.items():
        v = [p for m in d.values() for p in m.v]
        bad = [n for n, m in d.items() for s in shells(m) if closed(m, s) and volume(m, s) < 0]
        print(f'{name:9} ' + ' '.join(f'{max(p[k] for p in v) - min(p[k] for p in v):6.1f}' for k in range(3)), sum(len(m.f) for m in d.values()), 'faces', 'inside out: ' + str(bad) if bad else 'ok')
    c = city(SHORE)
    print('Manhattan', round(max(sqrt((a - e) ** 2 + (b - f) ** 2) for a, b in c for e, f in c)), 'm long. Nose at', dock_point(370, 262), 'tail', dock_point(612, 420), 'barge', [tuple(round(q) for q in dock_point(*p)) for p in BARGE])
    print('dock', [a.shape for a in dock()], len(town()), 'houses', 'island', [a.shape for a in island()], round(float(island()[0][:, 2].max())))
