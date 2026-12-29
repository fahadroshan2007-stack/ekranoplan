"""Every realistic shot, as a function of how far through the shot we are. Runs inside Blender.

p runs from 0 to 1 while the visitor scrolls. After that the shot holds and `more` counts the seconds of the idle loop.
The camera places its target on a chosen spot of a 1600 x 900 picture, so the left third stays free for the text.
"""
import os
from math import asin, atan2, cos, exp, log, pi, radians, sin, sqrt

import bpy
import numpy as np
from mathutils import Matrix, Vector

import build
import others
import sea
import shape
from build import Nodes, rgb

DRAFT = bool(os.environ.get('DRAFT'))
FPS = 24
REST, FLY = -2.45, 2.2                                                # keel height above the water, lying still and in flight
TIP, TAIL = 5.0, -22.0                                                # where the floats and the hull let go of the water
HOME = dict(to=(0, 0, 6), yaw=0, tilt=0, dist=320, lens=73.44, spot=(999, 548.8), slide=1)      # 10.2 pixels per metre, waterline at 610
marks = {}


# ---------------------------------------------------------------- small helpers
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def seg(p, a, b):
    return clamp((p - a) / (b - a))


def ease(t):
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def track(keys, p):
    """Smooth through every key without overshoot, at rest at both ends. A key is (p, value) or (p, (values))."""
    if isinstance(keys[0][1], tuple):
        return tuple(track([(k, v[i]) for k, v in keys], p) for i in range(len(keys[0][1])))
    n = len(keys) - 1
    if n == 0 or p <= keys[0][0]:
        return keys[0][1]
    if p >= keys[n][0]:
        return keys[n][1]
    d = [(keys[i + 1][1] - keys[i][1]) / (keys[i + 1][0] - keys[i][0]) for i in range(n)]
    m = [0.0] + [0.0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]) for i in range(1, n)] + [0.0]
    i = next(k for k in range(n) if p <= keys[k + 1][0])
    h = keys[i + 1][0] - keys[i][0]
    t = (p - keys[i][0]) / h
    return (2 * t**3 - 3 * t**2 + 1) * keys[i][1] + (t**3 - 2 * t**2 + t) * h * m[i] + (3 * t**2 - 2 * t**3) * keys[i + 1][1] + (t**3 - t**2) * h * m[i + 1]


# ---------------------------------------------------------------- camera
def orbit(to, yaw, tilt, dist):
    """yaw 0 looks at the starboard side, 90 at the nose, -90 at the tail."""
    a, b = radians(yaw), radians(tilt)
    return Vector(to) + dist * Vector((sin(a) * cos(b), -cos(a) * cos(b), sin(b)))


def frame(at, to, lens, spot, slide):
    """Camera turn that puts `to` on `spot` with a level horizon. slide 1 shifts the lens instead of turning, which keeps uprights upright."""
    f = 1600 * lens / 36
    mid = (lerp(800, spot[0], slide), lerp(450, spot[1], slide))
    d = (Vector(to) - Vector(at)).normalized()
    a, b = atan2(d.y, d.x), asin(d.z)
    for _ in range(30):
        fwd = Vector((cos(b) * cos(a), cos(b) * sin(a), sin(b)))
        right = Vector((sin(a), -cos(a), 0))
        up = right.cross(fwd)
        w = d.dot(fwd)
        a += (spot[0] - (mid[0] + f * d.dot(right) / w)) / f / max(cos(b), 0.2)
        b += (spot[1] - (mid[1] - f * d.dot(up) / w)) / f
    fwd = Vector((cos(b) * cos(a), cos(b) * sin(a), sin(b)))
    right = Vector((sin(a), -cos(a), 0))
    return Matrix((right, right.cross(fwd), -fwd)).transposed(), ((800 - mid[0]) / 1600, (mid[1] - 450) / 1600)


def camera(scene, at, to, lens, spot=(1000, 450), slide=0.0, near=0.2):
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    turn, (cam.data.shift_x, cam.data.shift_y) = frame(at, to, lens, spot, slide)
    cam.matrix_world = Matrix.Translation(Vector(at)) @ turn.to_4x4()
    cam.data.sensor_width, cam.data.lens, cam.data.clip_start, cam.data.clip_end = 36, lens, near, 90000
    return cam


def from_above(scene, scale, centre=(0, 0), spot=(999, 500), lens=1200.0):
    """Straight down, nose to the right. scale is pixels per metre at the water."""
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (*centre, 1600 * lens / 36 / scale)
    cam.data.shift_x, cam.data.shift_y = (800 - spot[0]) / 1600, (spot[1] - 450) / 1600
    cam.data.sensor_width, cam.data.lens, cam.data.clip_start, cam.data.clip_end = 36, lens, 1.0, 200000
    return cam


def pose(scene, k, near=0.2):
    at = orbit(k['to'], k['yaw'], k['tilt'], k['dist'])
    return camera(scene, at, k['to'], k['lens'], k['spot'], k['slide'], near)


def mark(name, *at):
    """Remember a place in the scene, so labels can be laid over the finished picture. Saved as pixels of a 1600 x 900 picture."""
    marks[name] = [tuple(p) for p in at] if isinstance(at[0], (tuple, list, Vector)) else [tuple(at)]


def flat_marks(scene):
    from bpy_extras.object_utils import world_to_camera_view as see
    bpy.context.view_layer.update()
    return {k: [[round(q.x * 1600, 1), round((1 - q.y) * 900, 1), round(q.z, 1)] for q in (see(scene, scene.camera, Vector(p)) for p in v)] for k, v in marks.items()}


# ---------------------------------------------------------------- craft
def thing(name, meshes, mats, at=(0, 0, 0), turn=0.0, size=1.0):
    """Put one of the other craft in the scene. `at` is where its nose goes."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for k, m in meshes.items():
        build.add(f'{name} {k}', m, mats, bpy.context.scene.collection).parent = root
    root.location, root.rotation_euler, root.scale = at, (0, 0, turn), (size,) * 3
    return root


def glow_material(name, colour, strength):
    n = Nodes(name)
    n.set(Base_Color=(0, 0, 0, 1), Emission_Color=rgb(colour), Emission_Strength=strength)
    return n.mat


def plume_material(colour, strength, long):
    """Hot exhaust: bright at the pipe, gone at the end, and soft at the edges."""
    n = Nodes('exhaust')
    n.t.nodes.remove(n.bsdf)
    new, link = n.t.nodes.new, n.t.links.new
    face, glow, clear, mix = new('ShaderNodeLayerWeight'), new('ShaderNodeEmission'), new('ShaderNodeBsdfTransparent'), new('ShaderNodeMixShader')
    face.inputs[0].default_value = 0.5
    glow.inputs[0].default_value, glow.inputs[1].default_value = rgb(colour), 2.6
    soft = n.math('POWER', n.math('SUBTRACT', 1.0, face.outputs['Facing']), 1.6)
    along = n.math('POWER', n.ramp(n.attr('along'), 0.0, 1.0, 1.0, 0.0), 1.7)
    link(n.math('MULTIPLY', n.math('MULTIPLY', soft, along), strength), mix.inputs[0])
    link(clear.outputs[0], mix.inputs[1])
    link(glow.outputs[0], mix.inputs[2])
    link(mix.outputs[0], next(x for x in n.t.nodes if x.type == 'OUTPUT_MATERIAL').inputs['Surface'])
    return n.mat


def exhaust(ob, power, long, colour='#ff7a3c'):
    """Glow inside a tail pipe, and a short plume behind it. Rides on the nozzle, so it tilts with it."""
    if power < 0.02:
        return
    r, me = 0.52, bpy.data.meshes.new('Exhaust')
    v, f, along = [], [], []
    for i in range(15):
        u = i / 14
        for k in range(24):
            a = 2 * pi * k / 24
            q = r * (1 + 0.5 * u)
            v.append((-0.5 - long * u, q * cos(a), q * sin(a)))
            along.append(u)
    for i in range(14):
        f += [(i * 24 + k, i * 24 + (k + 1) % 24, i * 24 + 24 + (k + 1) % 24, i * 24 + 24 + k) for k in range(24)]
    me.from_pydata(v, [], f)
    me.attributes.new('along', 'FLOAT', 'POINT').data.foreach_set('value', along)
    me.polygons.foreach_set('use_smooth', [True] * len(f))
    me.materials.append(plume_material(colour, 0.34 * power, long))
    o = bpy.data.objects.new('Exhaust', me)
    o.visible_shadow = False
    disc = bpy.data.meshes.new('Hot')
    ring = [(-0.12, r * cos(2 * pi * k / 24), r * sin(2 * pi * k / 24)) for k in range(24)]
    disc.from_pydata(ring, [], [tuple(range(24))])
    disc.materials.append(glow_material('hot', '#ff6a2a', 7.0 * power))
    d = bpy.data.objects.new('Hot', disc)
    for q in (o, d):
        bpy.context.scene.collection.objects.link(q)
        q.parent = ob


def craft(scene, up=FLY, pitch=0.0, roll=0.0, x=0.0, nozzle=0.0, flaps=0.0, front=0.0, cruise=0.0, spin=0.0, turning=1.0, elevator=0.0):
    """The KM, posed. pitch: nose up. roll: port wing down. nozzle: 0 straight back, 1 blowing under the wing. front, cruise: engine glow."""
    root, parts = build.km()
    root.location = (x, 0, up)
    root.rotation_euler = (radians(-roll), radians(-pitch), 0)
    for side in ('port', 'starboard'):
        for f in ('flap_inner', 'flap_outer'):
            build.turn(parts[f'{f}_{side}'], radians(flaps))
        build.turn(parts[f'elevator_{side}'], radians(elevator))
        for i in range(1, 5):
            build.turn(parts[f'nozzle_{i}_{side}'], radians(-22 * nozzle))
            build.turn(parts[f'fan_{i}_{side}'], spin * 19 * turning + i)
            exhaust(parts[f'nozzle_{i}_{side}'], front, 6.5)
        build.turn(parts[f'cruise_fan_{side}'], spin * 19)
        exhaust(parts[f'cruise_nozzle_{side}'], cruise, 7.5)
    return root, parts


def see_through(ob, amount):
    """Turn a part to glass. amount 0 leaves it alone, 1 leaves only its edges and shine."""
    if amount < 0.02:
        return
    for i, m in enumerate(ob.data.materials):
        m = m.copy()
        ob.data.materials[i] = m
        t = m.node_tree
        out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
        was = out.inputs['Surface'].links[0].from_socket
        clear, mix, face, ramp = (t.nodes.new('ShaderNode' + k) for k in ('BsdfTransparent', 'MixShader', 'LayerWeight', 'MapRange'))
        clear.inputs[0].default_value = (0.90, 0.95, 0.95, 1)
        face.inputs[0].default_value = 0.35
        for s, v in zip(ramp.inputs, (face.outputs['Facing'], 0.0, 1.0, 1 - 0.86 * amount, 1 - 0.25 * amount)):
            t.links.new(v, s) if hasattr(v, 'links') else setattr(s, 'default_value', v)
        t.links.new(ramp.outputs[0], mix.inputs[0])
        t.links.new(clear.outputs[0], mix.inputs[1])
        t.links.new(was, mix.inputs[2])
        t.links.new(mix.outputs[0], out.inputs['Surface'])
    ob.visible_shadow = amount < 0.5


def crew(root, spots, size=1.0):
    mats = {'cloth': build.simple('cloth', '#1d2a36', 0.8), 'skin': build.simple('skin', '#b98d6f', 0.6)}
    for i, (x, y) in enumerate(spots):
        aft = 46 - x
        z = shape.wing_point(abs(y), aft, True) if abs(y) > 2.6 else shape.top_z(aft, y)
        p = others.person()
        shape.orient(p)
        o = build.add('Crew', p, mats, bpy.context.scene.collection)
        o.parent, o.location, o.rotation_euler, o.scale = root, (x, y, z), (0, 0, i * 1.9), (size,) * 3


def light(scene, storm=0.0, heading=-118, dark=0.0):
    sea.sky(scene, heading=heading, storm=storm)
    scene.view_settings.exposure = lerp(-0.35, -1.15, storm) - dark


def thick(v):
    """Size of the spray cells: coarser for quick checks."""
    return v * (1.7 if DRAFT else 1.0)


def painted(k=1.0):
    return sea.painted(TIP, TAIL, k) if k > 0.05 else None


# ---------------------------------------------------------------- chapter 1 and 2: seen from orbit
def grey(name, colour, rough=0.85, spots=0.0, scale=0.2):
    n = Nodes(name)
    c = rgb(colour)
    if spots:
        at = n.t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
        c = n.mix(n.ramp(n.noise(at, scale, 8.0), 0.35, 0.65), tuple(v * (1 - spots) for v in c[:3]) + (1,), tuple(min(1, v * (1 + spots)) for v in c[:3]) + (1,))
    n.set(Base_Color=c, Roughness=rough)
    return n.mat


def heights(name, vf, mat, at=(0, 0, 0), smooth=True):
    v, f = vf
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], f.tolist())
    me.polygons.foreach_set('use_smooth', [smooth] * len(f))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = at
    bpy.context.scene.collection.objects.link(o)
    return o


def slab(name, corners, z0, z1, mat):
    n = len(corners)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(*c, z) for z in (z0, z1) for c in corners], [], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def dock(scene, t, p=1.0):
    """Kaspiysk from straight above, laid out from the 1968 photograph."""
    light(scene, heading=-140)
    n = Nodes('ground')
    at = n.t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    x, y, z = n.split(at)
    c = n.mix(n.ramp(n.noise(at, 0.035, 9.0), 0.36, 0.64), rgb('#4d4b45'), rgb('#8a867b'))
    c = n.mix(n.math('MULTIPLY', n.ramp(n.noise(at, 0.22, 9.0), 0.44, 0.70), 0.45), c, rgb('#34352f'))                   # scrub
    c = n.mix(n.math('MULTIPLY', n.ramp(n.noise(at, 0.05, 6.0, (0.12, 1.0, 1.0)), 0.54, 0.62), 0.55), c, rgb('#b5b0a2'))     # tracks
    c = n.mix(n.ramp(z, 0.05, 1.2, 0.75, 0.0), c, rgb('#4d4b43'))                                                        # wet edge
    n.set(Base_Color=c, Roughness=0.95)
    heights('Ground', others.dock(), n.mat)
    roof, dark, pale, steel = grey('roof', '#55565a', 0.8, 0.25, 0.3), grey('shed', '#2f3134', 0.8, 0.2, 0.4), grey('pale', '#b9b6ac', 0.8, 0.15, 0.5), grey('steel', '#8d9193', 0.6, 0.2, 0.25)
    P = lambda q: [others.dock_point(*c) for c in q]
    for i, s in enumerate(others.SHEDS):
        slab('Shed', P(s), 0, 7 + 2 * (i % 2), dark if i < 2 else roof)
    slab('Pier', P(others.PIER), -2, 2.4, pale)
    slab('Stage', P(others.STAGE), -2, 2.2, steel)
    slab('Barge', P(others.BARGE), -1, 3.0, steel)
    b = P(others.BARGE)
    m = (sum(q[0] for q in b) / 4, sum(q[1] for q in b) / 4)
    slab('Hold', [(m[0] + (q[0] - m[0]) * 0.72, m[1] + (q[1] - m[1]) * 0.84) for q in b], 2.9, 3.1, dark)
    for w in others.WALL:
        w = P(w)
        for (ax, ay), (bx, by) in zip(w, w[1:]):
            q = sqrt((bx - ax) ** 2 + (by - ay) ** 2)
            nx, ny = -(by - ay) / q * 0.6, (bx - ax) / q * 0.6
            slab('Wall', [(ax - nx, ay - ny), (bx - nx, by - ny), (bx + nx, by + ny), (ax + nx, ay + ny)], 0, 3.4, dark)
    shore = P(others.BASIN)
    r = np.random.default_rng(6)
    taken = [(sum(c[0] for c in P(s)) / len(s), sum(c[1] for c in P(s)) / len(s), 14) for s in (*others.SHEDS, others.STAGE, others.PIER)]
    for cx, cy, sx, sy, k in ((590, 170, 70, 40, 26), (660, 115, 50, 30, 18), (630, 215, 40, 25, 18), (180, 375, 30, 15, 6), (600, 330, 50, 20, 16)):      # lorries, crates and huts
        for _ in range(k * 3):
            px, py, a, l, w = cx + r.normal() * sx * 0.9, cy + r.normal() * sy * 0.9, radians(-32) + pi / 2 * r.integers(2) + r.normal() * 0.08, r.uniform(2, 11), r.uniform(1.6, 3.5)
            q = others.dock_point(px, py)
            if min(sqrt((q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2) for c in ((0, 0), (20, 0), (-20, 0), (-38, 0), (36, 0))) < 24:
                continue
            if others.inside(np.array([[q[0]]]), np.array([[q[1]]]), shore)[0, 0] > -4:      # nor in the water
                continue
            if any((q[0] - u) ** 2 + (q[1] - v) ** 2 < (e + l / 2 + 0.8) ** 2 for u, v, e in taken):      # nothing stands on anything else
                continue
            taken.append((*q, l / 2))
            slab('Crate', [(q[0] + u * cos(a) - v * sin(a), q[1] + u * sin(a) + v * cos(a)) for u, v in ((-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2))], 0, 2.6 + r.uniform(0, 1.5), [dark, pale, steel][r.integers(3)])
    sea.ocean(scene, 0.12, t, wind=3, centre=(40, 0), tiles=5, detail=12, haze=0)
    craft(scene, REST)
    mark('nose', 46, 0, 2)
    mark('tail', -46, 0, 2)
    mark('port', 8, 18.8, 2)
    mark('starboard', 8, -18.8, 2)


def s1_1(scene, p, t):
    e = ease(p)
    dock(scene, t, p)
    from_above(scene, 10.2 * exp(lerp(log(0.16), 0, e)))


def s1_3(scene, p, t):
    dock(scene, t)
    from_above(scene, 10.2 * lerp(1, 1.04, ease(p)))


def s2_1(scene, p, t):
    """A dark shape crossing an empty horizon, seen from a boat."""
    light(scene, heading=62)
    x = lerp(-126, 72, p)
    slid = 90 * t
    sea.ocean(scene, 0.7, t, wind=7, centre=(0, -700), tiles=5, size=260)
    root, _ = craft(scene, 1.4, 0.8, x=x, spin=t, cruise=0.4)
    sea.leave_wake(scene, slid, voxel=thick(0.55), tip=x + TIP, tail=x + TAIL, drops=0, length=300)
    camera(scene, (0, -900, 5), (0, 0, 5), 93.2, (999, 560), 1)


def s2_2(scene, p, t):
    """One clean pass. The five prints are cut from this picture afterwards."""
    dock(scene, t)
    from_above(scene, 10.2)


# ---------------------------------------------------------------- chapter 6: one unbroken trip round the craft
FRAMES6 = [80, 65, 80, 80, 90, 95, 110]
START = dict(to=(0.0, 0.0, 6.0 - REST), yaw=0.0, tilt=0.0, dist=320.0, lens=73.44, spot=(999.0, 548.8), slide=1.0, up=REST, speed=0.0, nozzle=0.0, flaps=0.0, front=0.0, cruise=0.0, air=0.0, jet=0.0, glass=0.0, pitch=0.0)
LEGS = [
    # in under the near wing from ahead
    dict(to=[(0.45, (12, -5, 5)), (1, (7, -10.5, 0.7))], yaw=[(0.5, 34), (1, 61)], tilt=[(0.5, 5), (1, 0.7)], dist=[(0.5, 95), (1, 33)], lens=[(0.5, 46), (1, 27)], spot=[(1, (1030, 500))], slide=[(0.4, 0)],
         up=[(0.15, REST), (0.65, FLY)], speed=[(0.1, 20), (0.5, 60)], cruise=[(0.3, 0.6)], front=[(0.3, 0.5)], air=[(0.45, 0), (0.9, 1)], glass=[(0.5, 0), (0.85, 1)], pitch=[(0.6, 0.6)]),
    # forward along the wing to the engines
    dict(to=[(0.5, (24, -12, 5.0)), (1, (30.5, -8.5, 5.6))], yaw=[(1, 27)], tilt=[(0.5, 4), (1, 5)], dist=[(0.5, 30), (1, 25)], lens=[(1, 29)], spot=[(1, (1030, 430))],
         up=[(0.7, 0.9)], speed=[(0.7, 38)], nozzle=[(0.35, 0), (0.75, 1)], flaps=[(0.35, 0), (0.75, 24)], front=[(0.7, 1)], jet=[(0.5, 0), (0.9, 1)], glass=[(0.4, 0)], air=[(0.5, 0.5), (1, 0.9)]),
    # back with the exhaust to the wingtip, turning to look forward
    dict(to=[(0.4, (18, -14, 4)), (0.75, (8, -18, 2.6)), (1, (5, -18, 2.4))], yaw=[(0.3, 14), (1, -47)], tilt=[(0.5, 4), (1, 6)], dist=[(0.5, 24), (1, 23)], lens=[(1, 30)], spot=[(1, (1040, 470))],
         up=[(0.7, 1.6)], speed=[(0.8, 55)], nozzle=[(1, 0.6)], jet=[(0.45, 1), (0.8, 0)], glass=[(0.4, 0), (0.75, 0.55), (1, 0.55)], air=[(1, 0.9)]),
    # inward along the trailing edge to the step
    dict(to=[(0.45, (-3, -8, 2.4)), (1, (-5.5, -1.6, 0.6))], yaw=[(0.5, -38), (1, -42)], tilt=[(0.5, 7), (1, 1.0)], dist=[(0.5, 22), (1, 14.5)], lens=[(1, 24)], spot=[(1, (1010, 440))],
         up=[(0.35, -1.7), (0.5, -1.7), (1, 1.9)], speed=[(0.4, 30), (1, 62)], nozzle=[(0.3, 1), (1, 0.3)], front=[(1, 1)], cruise=[(0.4, 1)], glass=[(0.3, 0)], air=[(0.3, 0), (0.5, 0), (1, 0.7)], pitch=[(0.4, 1.5), (1, 1.2)]),
    # aft along the keel to the rudder, then up the tail
    dict(to=[(0.3, (-22, -1, 2.6)), (0.5, (-31, 0, 4)), (1, (-36, 0, 14.2))], yaw=[(0.3, -36), (0.55, -52), (1, -68)], tilt=[(0.5, 1.8), (1, 9)], dist=[(0.3, 27), (0.5, 28), (1, 60)], lens=[(1, 30)], spot=[(0.5, (1010, 470)), (1, (1050, 420))],
         up=[(0.45, -1.2), (1, -1.2)], speed=[(0.4, 9), (1, 9)], nozzle=[(0.3, 0)], flaps=[(0.3, 0)], front=[(0.3, 0)], cruise=[(0.3, 0.25)], air=[(0.2, 0)], pitch=[(0.4, 0)]),
    # over behind the tail to the far side, and in beside the fin
    dict(to=[(0.5, (-31, 0, 13.0)), (1, (-27.5, 1.6, 11.6))], yaw=[(0.5, -98), (1, -121)], tilt=[(0.45, 19), (0.72, 7), (1, 11)], dist=[(0.45, 42), (0.72, 27), (1, 17.5)], lens=[(1, 25)], spot=[(1, (1130, 470))],
         up=[(0.4, 3.4)], speed=[(0.4, 64)], cruise=[(0.4, 1)], front=[(0.2, 0), (0.4, 1), (0.7, 1), (0.95, 0)], air=[(0.5, 0)], pitch=[(0.4, 0.6)]),
    # forward along the spine, round the nose, and the only pull-back of the chapter
    dict(to=[(0.25, (-4, 2, 9)), (0.42, (26, 0, 7)), (0.62, (34, 0, 6.2)), (1, (4, 14, 4.6))], yaw=[(0.25, -146), (0.45, -205), (0.62, -268), (1, -326)], tilt=[(0.25, 14), (0.62, 3.5), (1, 9)], dist=[(0.25, 34), (0.45, 32), (0.62, 38), (1, 205)],
         lens=[(0.6, 30), (1, 40)], spot=[(0.4, (1010, 460)), (1, (985, 540))], up=[(0.3, 3.4), (0.7, REST)], speed=[(0.3, 64), (0.7, 0)], cruise=[(0.7, 0)], pitch=[(0.5, 0)]),
]


def legs():
    """Each leg starts exactly where the last one ended."""
    end, out = dict(START), []
    for leg in LEGS:
        keys = {}
        for k in START:
            keys[k] = [(0, end[k])] + [(a, tuple(map(float, v)) if isinstance(v, tuple) else float(v)) for a, v in leg.get(k, [])]
            end[k] = keys[k][-1][1]
        out.append(keys)
    return out


ROUTE = legs()


def tour_at(i, p):
    """Everything that moves in chapter 6, at one moment. Distance and lens change by equal factors, which looks like even speed."""
    k = ROUTE[i]
    return {n: (exp(track([(a, log(b)) for a, b in v], p)) if n in ('dist', 'lens') else track(v, p)) for n, v in k.items()}


def slid_at(i, p, more):
    """Metres of water gone past since chapter 6 began."""
    d = 0.0
    for j in range(i + 1):
        n = FRAMES6[j]
        for f in range(n if j < i else round(p * n)):
            d += track(ROUTE[j]['speed'], f / n) / FPS
    return d + track(ROUTE[i]['speed'], p) * more


def tour(i):
    def shot(scene, p, t, more=0.0):
        k = tour_at(i, p)
        t += sum(FRAMES6[:i]) / FPS                                    # one clock for the whole chapter
        up, slid = k['up'], slid_at(i, p, more)
        light(scene, heading=-118)
        fast = seg(k['speed'], 12, 55)
        wake = painted(fast)
        level = track([(0, 0.32), (1, 0.4)], fast)
        sea.ocean(scene, level, t, wind=5, slid=slid, centre=(0, 0), wake=wake, tiles=5 if k['dist'] > 60 else 3)
        root, parts = craft(scene, up, k['pitch'], nozzle=k['nozzle'], flaps=k['flaps'], front=k['front'], cruise=k['cruise'], spin=t)
        eye = orbit((k['to'][0], k['to'][1], k['to'][2] + up), k['yaw'], k['tilt'], k['dist'])
        sea.EYE[:] = [(tuple(eye), min(0.95 * k['dist'], 26))]
        for s in ('starboard', 'port') if i in (2, 3) else ('starboard',):
            see_through(parts[f'float_{s}'], k['glass'])
        if k['air'] > 0.02:
            sea.cushion(root, -1, k['air'], -up)
            other = k['air'] * (seg(p, 0.6, 1) if i == 0 else 1)
            if other > 0.02:
                sea.cushion(root, 1, other, -up)
        if k['jet'] > 0.02:                                            # exhaust driven down and back under the wing
            n = k['nozzle']
            paths = [[(32.0, -y, 6.95), (28.5, -y, 6.6 - 1.4 * n), (24, -y, 5.6 - 2.9 * n), (18, -y * 1.01, 3.1 - 1.2 * n - up * 0.3), (8, -y * 1.03, 1.5 - up * 0.6), (-3, -y * 1.03, 1.2 - up * 0.6)] for e in shape.ENGINE_Y for y in (e - 0.42, e, e + 0.42)]
            sea.streams(root, paths, t, 0.05 * k['jet'], strength=2.6 * k['jet'])
        a = k['air'] * {0: 1.0, 1: 1 - seg(p, 0, 0.3), 2: seg(p, 0.35, 0.65), 3: 1 - seg(p, 0, 0.25)}.get(i, 0.0)
        if a > 0.05:                                                   # each set of streams fades in and out inside its own stretch, so nothing jumps where shots join
            if i < 2:                                                  # air coming in from ahead and packing up under the wing
                paths = [[(30, -y, 2.2 - up * 0.3), (22, -y, 1.9 - up * 0.3), (14, -y, 1.5 - up * 0.45), (6, -y * 1.02, 1.0 - up * 0.5), (1.5, -y * 1.04, 0.7 - up * 0.5)] for y in (4.6, 7.4, 10.2, 13.0, 15.8)]
            else:                                                      # air trying to get out sideways, stopped by the plate and turned back
                paths = [[(14 - 3 * q, -5 - q, 1.9 - 0.25 * q), (11 - 3 * q, -11, 1.8 - 0.25 * q), (8.5 - 3 * q, -15.6, 1.7 - 0.25 * q), (5.5 - 3 * q, -17.35, 1.6 - 0.25 * q), (2 - 3 * q, -17.5, 1.4 - 0.25 * q), (-3 - 3 * q, -17.4, 1.1 - 0.25 * q)] for q in range(4)]
            sea.streams(root, paths, t, 0.055, strength=2.6 * a)
        if fast > 0.05 and up > -2:                                    # spray, less of it the higher the craft rides
            sea.leave_wake(scene, slid, voxel=thick(0.36 if k['dist'] < 60 else 0.45), power=fast * lerp(1, 0.8, seg(up, 0.5, 3.4)), gust=fast, tip=TIP, tail=TAIL, drops=round(60000 * fast))
        if i in (1, 2) and k['jet'] > 0.05:                                 # the jets tear water up under the wing
            sea.leave_wake(scene, slid, voxel=thick(0.3), power=0.8 * k['jet'], gust=0, tips=[(19, -y) for y in (6, 10)] + [(19, y) for y in (6, 10)], tail=-60, tall=0.34, drops=26000, name='blast', length=70, thickness=1.1)
        if i in (3, 4):                                                # water streaming off the step
            off = seg(p, 0.45, 0.62) * (1 - 0.45 * seg(p, 0.85, 1)) if i == 3 else 0.55 * (1 - seg(p, 0, 0.3))
            if off > 0.03:
                sea.leave_wake(scene, slid, voxel=thick(0.22), power=0.55 * off, gust=0, tips=[(-6.9, -1.7), (-6.9, 0.0), (-6.9, 1.7)], tail=-60, tall=0.26, drops=50000, name='step', length=64)
        cam = dict(k, to=(k['to'][0], k['to'][1], k['to'][2] + up))
        pose(scene, cam)
        if i == 0:
            mark('span', (26, 0, 0.1), (26, -18.8, 0.1))
        if i == 3:
            mark('step', -6.7, -1.9, up + 0.1)
        if i == 4:
            mark('ladder', *[(-46.5, 0, h) for h in (0, 5, 10, 15, 20)])
        if i == 6 and p > 0.62:
            crew(root, [(17, -7), (14, -10), (16, -6), (11, -13), (8, -9), (22, 0), (28, 0.5), (-12, 0), (17, 9)], max(0.01, seg(p, 0.62, 0.72)))
            white = {'paint': build.simple('model', '#a9b0b3', 0.5), 'dark': build.simple('modeldark', '#8d9698', 0.6)}
            rise = ease(seg(p, 0.66, 0.9))
            thing('747', others.jumbo(), white, (22, lerp(150, 52, rise), 0.4))
            mark('km', (46, -27, 0), (-46, -27, 0))
            mark('jumbo', (22, 52, 21.5), (22 - 70.66, 52, 21.5))
    return shot


# ---------------------------------------------------------------- chapter 7
def s7_1(scene, p, t, more=0.0):
    """The camera stays put and the sea does the work."""
    e = ease(p)
    height, storm = lerp(0.32, 3.5, e), e
    light(scene, storm, -70)
    slid, end = 52 * t, 70 / FPS
    surface = sea.ocean(scene, height, t, wind=14, chop=lerp(0.9, 1.25, e), slid=slid, foam=0.16 * seg(e, 0.35, 1), centre=(0, 0), tiles=5, wake=painted(lerp(1, 0.6, e)), meet=(30, end, 52 * end))
    crest = float(np.percentile(surface.pts[:, 2], 99.6))            # height of the biggest crests, the same for the whole shot
    up = lerp(FLY, crest - 1.7, seg(e, 0.35, 1)) + 0.35 * e * sin(t * 5)      # low enough that those crests meet the hull
    root, _ = craft(scene, up, 0.6 + 1.6 * e * sin(t * 4.1 + 0.5), 1.8 * e * sin(t * 3.0), cruise=1, spin=t, front=0.25 * e)
    for s in (-1, 1):
        sea.cushion(root, s, lerp(1.0, 0.75, e), -up, torn=e, slid=slid)
    sea.leave_wake(scene, slid, level=0.3 * e, voxel=thick(0.45), power=1, gust=1 + 0.6 * e, tip=TIP, tail=TAIL)
    hit = seg(e, 0.55, 1)
    if hit > 0:
        sea.splash(scene, t, lerp(0.15, 0.62, hit), surface.at(30, 0, 4) - 0.2)
    print('HULL', round(up, 2), 'crest', round(crest, 2), 'at the bow', round(surface.at(30, 0, 3), 2))
    pose(scene, HOME)


def s7_2(scene, p, t, more=0.0):
    """Nose up, out of the cushion, hang, fall."""
    light(scene, 0.0, -100)
    rise, fall = ease(seg(p, 0.08, 0.62)), seg(p, 0.68, 1) ** 1.8
    up = FLY + rise * 24 - fall * 24.5
    pitch, roll = 24 * rise - 33 * fall, 16 * fall
    slid = 85 * t * (1 - 0.1 * rise)
    surface = sea.ocean(scene, 0.6, t, wind=6, slid=slid, centre=(0, 0), tiles=5, wake=painted(1 - seg(rise, 0.05, 0.5)))
    root, _ = craft(scene, up, pitch, roll, cruise=1, front=seg(p, 0.25, 0.4) * (1 - seg(p, 0.7, 0.8)), spin=t, elevator=-14 * (1 - fall) * seg(p, 0, 0.1))
    root.location.x = -4 * fall
    if rise < 0.97:
        flat = bpy.data.objects.new('Flat', None)                      # the cushion stays on the water while the craft leaves it
        scene.collection.objects.link(flat)
        flat.location = (0, 0, min(up, 5.5))
        for s in (-1, 1):
            sea.cushion(flat, s, (1 - rise) ** 1.3, -min(up, 5.5))
    power = 1 - seg(rise, 0.02, 0.45)
    if power > 0.05:
        sea.leave_wake(scene, slid, voxel=thick(0.45), power=power, gust=power, tip=TIP - 90 * seg(rise, 0, 0.45), tail=TAIL - 90 * seg(rise, 0, 0.45))
    if fall > 0.8:                                                     # port float and nose go in first
        sea.splash(scene, t, 0.25 + 0.5 * seg(fall, 0.8, 1), 0.0)
    mark('ceiling', (-60, 0, 13), (62, 0, 13))
    mark('lift', 9, 0, up + 8)
    pose(scene, HOME)


def s7_3(scene, p, t, more=0.0):
    """Straight up until the craft is a dot beside a whole city."""
    z = ease(seg(p, 0.0, 0.66))
    scale = exp(lerp(log(10.2), log(0.034), z))
    q = ease(seg(p, 0.08, 0.66))
    light(scene, 0.0, -120)
    near = scale > 0.25
    slid = 119 * t
    if near:
        if scale > 3:                                              # modelled waves flatten out before they are swapped for a painted sea, so the edge of the model never shows
            sea.ocean(scene, lerp(0.10, 0.5, seg(scale, 3, 8)), t, wind=6, slid=slid, centre=(0, 0), tiles=5, size=260, detail=16, wake=painted(), haze=0)
        else:
            bpy.ops.mesh.primitive_plane_add(size=60000)
            bpy.context.object.data.materials.append(sea.water(scene, slid, painted(), 0.0, False, (0, 0, 0.01), 0))
        craft(scene, FLY, 0.4, cruise=1, spin=t)
        sea.leave_wake(scene, slid, voxel=thick(0.45), tip=TIP, tail=TAIL)
        paint = {'ship': build.simple('shiphull', '#7c3329', 0.7), 'hatch': build.simple('hatch', '#5b7f86', 0.7), 'white': build.simple('shipwhite', '#e6e6e0', 0.5), 'red': build.simple('funnel', '#a8371f', 0.6), 'paint': build.simple('deck', '#8b5a4a', 0.8), 'dark': build.simple('shipdark', '#333333', 0.7)}
        thing('Ship', others.ship(), paint, (330, 0, -0.5), pi)
        mark('ship', 330 + 64, 0, 0)
    else:
        bpy.ops.mesh.primitive_plane_add(size=160000)
        bpy.context.object.data.materials.append(far_water())
        R = 8240.0
        mid = (1.72 * R, R)
        turn = radians(29)                                         # stands the island upright beside the turn
        place = lambda c: (mid[0] + c[0] * cos(turn) - c[1] * sin(turn), mid[1] + c[0] * sin(turn) + c[1] * cos(turn))
        ground = city_material(mid, turn)
        slab('Manhattan', [place(c) for c in others.city(others.SHORE)], 0, 25, ground)
        slab('Park', [place(c) for c in others.city(others.PARK)], 0, 32, grey('park', '#3f4a33', 0.95, 0.35, 0.004))
        mark('city', *[place(c) + (0,) for c in others.city([(40.7005, -74.0150), (40.8782, -73.9262)])])
    mark('craft', 0, 0, 0)
    mark('turn', *[(8240 * sin(a), 8240 - 8240 * cos(a), 0) for a in [pi * i / 24 for i in range(25)]])
    from_above(scene, scale, (0, 0), (lerp(999, 790, q), lerp(500, 735, q)), exp(lerp(log(85), log(19), z)))


def far_water():
    n = Nodes('far')
    at = n.t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    c = n.mix(n.ramp(n.noise(at, 0.00022, 9.0), 0.30, 0.70), rgb('#05181f'), rgb('#0a262f'))
    c = n.mix(n.math('MULTIPLY', n.ramp(n.noise(at, 0.0011, 8.0, (1.0, 0.25, 1.0)), 0.52, 0.72), 0.14), c, rgb('#1d424b'))
    n.set(Base_Color=c, Roughness=0.6, Specular_IOR_Level=0.25, Normal=n.bump(n.noise(at, 0.006, 8.0), 0.5, 60.0))
    return n.mat


def city_material(mid, turn):
    """Streets and blocks, the way they show from very high up."""
    n = Nodes('city')
    m = n.math
    x, y, _ = n.split(n.t.nodes.new('ShaderNodeNewGeometry').outputs['Position'])
    a = turn - radians(29)
    dx, dy = m('SUBTRACT', x, mid[0]), m('SUBTRACT', y, mid[1])
    u = m('SUBTRACT', m('MULTIPLY', dx, cos(a)), m('MULTIPLY', dy, -sin(a)))
    v = m('ADD', m('MULTIPLY', dx, -sin(a)), m('MULTIPLY', dy, cos(a)))
    cell = lambda q, size: m('FLOOR', m('DIVIDE', q, size))
    gap = lambda q, size, w: n.ramp(m('ABSOLUTE', m('SUBTRACT', m('FRACT', m('DIVIDE', q, size)), 0.5)), 0.5 - w, 0.5 - w * 0.6)
    pick, at = n.t.nodes.new('ShaderNodeTexWhiteNoise'), n.t.nodes.new('ShaderNodeCombineXYZ')
    n.put(at.inputs[0], cell(u, 274))
    n.put(at.inputs[1], cell(v, 160))
    n.put(pick.inputs['Vector'], at.outputs[0])
    c = n.mix(pick.outputs['Value'], rgb('#7d7a73'), rgb('#a8a297'))
    c = n.mix(m('MULTIPLY', m('MAXIMUM', gap(u, 274, 0.10), gap(v, 160, 0.09)), 0.6), c, rgb('#585856'))
    c = n.mix(m('MULTIPLY', n.ramp(n.noise(n.t.nodes.new('ShaderNodeNewGeometry').outputs['Position'], 0.0011, 8.0), 0.48, 0.62), 0.55), c, rgb('#5d6150'))
    n.set(Base_Color=c, Roughness=0.9)
    return n.mat


# 7.4: one grain of salt, one take ------------------------------------------------------------
GY, LAND, SIT = -shape.ENGINE_Y[2], 0.62, 0.43                         # the engine it goes into, when it lands, how far out along the blade
FANX = 46 - 7.4 - 0.55
NEAR = [(0, log(232)), (0.26, log(96)), (0.42, log(24)), (0.52, log(6.2)), (LAND, log(1.25)), (0.80, log(0.34)), (1, log(0.30))]


def salt_blades(steel):
    """The first row of blades again, fine enough to look at from a hand's width away."""
    e = shape.FRONT
    m = shape.Mesh((46 - e['x'] - e['fan'], GY, shape.ENGINE_Z), (-1, 0, 0))
    hub = 46 - e['x'] - e['fan']
    prof = [((1 - cos(pi * i / 24)) / 2) for i in range(25)]
    for k in range(26):
        a, rings = 2 * pi * k / 26, []
        for i in range(33):
            q = i / 32
            r, twist, chord = lerp(0.18, 0.645, q), lerp(0.45, 1.05, q), lerp(0.10, 0.135, q)
            ring = []
            for side in (1, -1):
                for u in (prof if side > 0 else prof[-2:0:-1]):
                    h = 0.055 * 4 * u * (1 - u) + side * 0.038 * shape.thick(u) * 0.6 + side * 0.004
                    w = u - 0.5
                    ax, ta = chord * (w * cos(twist) + h * sin(twist)), chord * (w * sin(twist) - h * cos(twist))
                    b = a + ta / r
                    ring.append((hub - ax, GY + r * cos(b), shape.ENGINE_Z + r * sin(b)))
            rings.append(ring)
        m.loft(rings, 'steel', sharp=(0, 24))
    shape.orient(m)
    return build.add('Blades', m, {'steel': steel}, bpy.context.scene.collection)


def blade_spot(k=6, u=0.42):
    """A point on the forward face of blade k, and the direction that face looks, in craft axes."""
    q = (SIT - 0.18) / 0.465
    tw, chord = lerp(0.45, 1.05, q), lerp(0.10, 0.135, q)
    h = 0.055 * 4 * u * (1 - u) - 0.038 * shape.thick(u) * 0.6 - 0.004
    ax, ta = chord * ((u - 0.5) * cos(tw) + h * sin(tw)), chord * ((u - 0.5) * sin(tw) - h * cos(tw))
    b = 2 * pi * k / 26 + ta / SIT
    return Vector((FANX - ax, GY + SIT * cos(b), shape.ENGINE_Z + SIT * sin(b))), Vector((sin(tw), -sin(b) * cos(tw), cos(b) * cos(tw)))


def rusting(age, spot):
    """Bare steel with fine machining lines, and rust that spreads out from one place."""
    n = Nodes('rusting')
    m = n.math
    rest = n.attr('rest', 'Vector')
    gap = n.t.nodes.new('ShaderNodeVectorMath')
    gap.operation = 'DISTANCE'
    n.put(gap.inputs[0], rest)
    gap.inputs[1].default_value = spot
    big, small = n.noise(rest, 60.0, 9.0), n.noise(rest, 420.0, 7.0)
    far = m('ADD', gap.outputs['Value'], m('MULTIPLY', m('SUBTRACT', m('ADD', m('MULTIPLY', big, 0.7), m('MULTIPLY', small, 0.3)), 0.5), 0.085))
    reach = 0.062 * age
    rust = n.ramp(far, reach, reach - 0.012) if age > 0 else 0.0
    halo = n.ramp(far, reach + 0.02 * age + 1e-4, reach) if age > 0 else 0.0
    lines = n.noise(rest, 30.0, 4.0, (1.0, 14.0, 14.0))
    steel = n.mix(lines, rgb('#8f989b'), rgb('#c5cacb'))
    c = n.mix(m('MULTIPLY', halo, 0.55), steel, rgb('#8d5a34'))
    crust = n.mix(n.ramp(small, 0.35, 0.65), rgb('#5a2410'), rgb('#b5602a'))
    crust = n.mix(n.ramp(big, 0.48, 0.66), crust, rgb('#381509'))
    c = n.mix(rust, c, crust)
    n.set(Base_Color=c, Metallic=n.ramp(rust, 0.0, 0.7, 1.0, 0.0), Roughness=n.math('ADD', n.ramp(rust, 0.0, 1.0, 0.24, 0.9), m('MULTIPLY', lines, 0.12)),
          Normal=n.bump(m('ADD', m('MULTIPLY', m('MULTIPLY', small, rust), 2.0), m('ADD', rust, m('MULTIPLY', lines, 0.05))), 0.7, 0.0009))
    return n.mat


def salt_grain(at, size, turn):
    """A cube of salt with worn corners and a stepped face."""
    bpy.ops.mesh.primitive_cube_add(size=size, location=at, rotation=turn)
    o = bpy.context.object
    b = o.modifiers.new('Bevel', 'BEVEL')
    b.width, b.segments = size * 0.07, 3
    n = Nodes('salt')
    v = n.t.nodes.new('ShaderNodeTexCoord').outputs['Object']
    n.set(Base_Color=(0.97, 0.98, 1, 1), Roughness=n.ramp(n.noise(v, 3.5 / size, 5.0), 0.35, 0.7, 0.05, 0.45), IOR=1.54, Transmission_Weight=0.55, Emission_Color=(1, 1, 1, 1), Emission_Strength=0.35, Normal=n.bump(n.noise(v, 2.0 / size, 4.0), 0.5, size * 0.03))
    o.data.materials.append(n.mat)
    return o


def lamp(scene, at, to, size, watts):
    d = bpy.data.lights.new('Lamp', 'AREA')
    d.size, d.energy, d.color = size, watts, (0.93, 0.97, 1.0)
    o = bpy.data.objects.new('Lamp', d)
    scene.collection.objects.link(o)
    o.location, o.rotation_euler = at, (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()


def s7_4(scene, p, t, more=0.0):
    """From the sea, up with the spray, into an engine and onto one blade."""
    ride = ease(seg(p, LAND, 0.80))
    light(scene, 0.12 * (1 - ride), -48)
    gone = 60 * t
    up = 0.9
    spin = -20 * t if p < LAND else -20 * LAND * 130 / FPS             # once it has landed the camera turns with the blade, so the blade stands still
    axis = Vector((FANX, GY, shape.ENGINE_Z + up))
    off = exp(track(NEAR, p))
    rest, face = blade_spot()                                          # where on the blade it sticks, and which way the metal faces there
    blade = rest + Vector((0, 0, up))
    climb = ease(seg(p, 0.22, 0.46))
    macro = p >= 0.80
    level = 0.0
    if not macro:
        surface = sea.ocean(scene, 0.20, t, wind=5, slid=gone, centre=(FANX + off - 80, 0), tiles=3)
        level = surface.at(FANX + off, GY, 0.6)
    at = Vector((FANX + off, GY + lerp(0, 0.10, ride), lerp(level + 0.036, axis.z, climb)))
    if ride > 0:
        at = at.lerp(blade + 0.30 * face + Vector((0.02, 0, 0.05)), ride)
    look = Vector((0, 0, up + 7)).lerp(axis, ease(seg(p, 0.2, 0.45))).lerp(blade, ease(seg(p, 0.48, 0.64)))
    root, parts = craft(scene, up, 0.0, spin=t, front=0.0, cruise=0.0)          # level: the camera aims at one blade by numbers
    for i in (1, 2, 3, 4):
        build.turn(parts[f'fan_{i}_starboard'], spin + i)
    if p > 0.40:                                                       # swap in the fine blades for the engine it enters
        old = parts['fan_3_starboard']
        age = seg(p, 0.78, 1)
        fine = salt_blades(rusting(age, tuple(rest)))
        fine.parent = root
        if p < LAND:
            build.turn(fine, 20 * (LAND * 130 / FPS - t))
        old.data.materials.clear()
        old.hide_render = True
        hub = shape.Mesh().revolve([(-0.42, 0.01), (-0.38, 0.07), (-0.25, 0.15), (0.0, 0.21), (0.12, 0.22)], 7.4 + 0.55, GY, shape.ENGINE_Z, 96, 'metal', caps=(True, True))
        hub.v = [(46 - x, y, z) for x, y, z in hub.v]
        shape.orient(hub)
        build.add('Hub', hub, {'metal': build.simple('hub', '#aab0b2', 0.3, 0.9)}, scene.collection).parent = root
    lens = track([(0, 45.0), (0.42, 34.0), (LAND, 30.0), (0.80, 42.0), (1, 45.0)], p)
    spot = track([(0, (1000.0, 430.0)), (0.42, (960.0, 440.0)), (LAND, (1010.0, 450.0)), (0.8, (1010.0, 440.0))], p)
    cam = camera(scene, at, look, lens, spot, near=0.01)
    # the grain floats in front of the lens, then flies ahead of it and lands on the blade
    size = exp(track([(0, log(0.0125)), (0.42, log(0.020)), (0.54, log(0.030)), (LAND, log(0.012)), (1, log(0.0095))], p))
    ahead = exp(track([(0, log(0.27)), (0.24, log(0.27)), (0.44, log(0.95)), (0.54, log(1.5)), (LAND, log(1.2))], p))
    place = track([(0, (0.018, -0.030)), (0.22, (0.018, -0.030)), (0.36, (-0.10, 0.10)), (0.48, (-0.12, 0.13)), (LAND, (0.0, 0.0))], p)
    fly = at + Vector((-ahead, place[0] * ahead / 0.27, place[1] * ahead / 0.27))
    grain = fly.lerp(blade + face * size * 0.45, ease(seg(p, 0.52, LAND)))
    salt_grain(grain, size, (0.35 + (LAND - min(p, LAND)) * 9, 0.5, 0.35 + (LAND - min(p, LAND)) * 14))
    d = cam.data.dof
    d.use_dof, d.focus_distance = True, max(0.05, (grain - at).length)
    d.aperture_fstop = exp(track([(0, log(13)), (0.3, log(16)), (0.5, log(26)), (LAND, log(20)), (0.8, log(9)), (1, log(9))], p))
    if p > 0.48:                                                       # it is dark in there: a soft light comes in with the camera
        gap = (at - blade).length
        lamp(scene, at + Vector((0.02, 0, 0.30 * gap)), blade, 1.3 * gap + 0.02, lerp(34, 9, ride) * gap * gap * ease(seg(p, 0.48, LAND)))
    if p < 0.5:
        sea.leave_wake(scene, gone, voxel=thick(0.5), tip=TIP, tail=TAIL, drops=0)
    if 0.16 < p < 0.64:                                                # drops thrown up around it, then drawn in with it
        r = np.random.default_rng(8)
        n, pull = 900, seg(p, 0.45, 0.6)
        deep = 0.25 + 6 * r.random(n) ** 1.5
        a = r.uniform(0, 2 * pi, n)
        wide = deep * r.uniform(0.05, 0.75, n) * lerp(1, 0.6, pull)
        pts = [(at.x - q, at.y + w * cos(b), max(at.z + w * sin(b) * 0.8 - 0.1, level), float(0.0012 + 0.006 * v ** 4) * (1 + q * 0.25), 1.0) for q, w, b, v in zip(deep, wide, a, r.random(n))]
        sea.points(scene, 'Thrown', pts, sea.water_drops())
    mark('grain', *grain)


# the rest of chapter 7 -----------------------------------------------------------------------
def s7_5(scene, p, t, more=0.0):
    """Ten jets drag the hull out of a wall of spray, then eight go dark."""
    e, off = ease(seg(p, 0.22, 0.72)), seg(p, 0.78, 0.94)
    light(scene, 0.0, -60)
    speed = lerp(14, 66, seg(p, 0, 0.7))
    slid = 200 + 14 * t + (66 - 14) * (0.5 * min(t, 1.9) ** 2 / 1.9 + max(0.0, t - 1.9))
    up = lerp(REST + 0.3, 3.0, e)
    wet = 1 - e
    sea.ocean(scene, 0.45, t, wind=6, slid=slid, centre=(-20, 0), tiles=5, wake=painted(0.7 + 0.3 * e))
    craft(scene, up, lerp(1.0, 2.4, sin(pi * e)), nozzle=1 - seg(p, 0.6, 0.8), flaps=26 * (1 - seg(p, 0.65, 0.85)), front=1 - off, cruise=1, spin=t, turning=1)
    sea.leave_wake(scene, slid, voxel=thick(0.42), power=0.9, gust=1.2 - 0.4 * e, tip=TIP, tail=TAIL, tall=lerp(0.85, 0.9, e), length=lerp(150, 190, e))
    if wet > 0.04:                                                     # water blown out from under the wing on both sides, and torn off the hull
        sea.leave_wake(scene, slid, voxel=thick(0.42), power=0.95 * wet, gust=0, tips=[(14, -8), (14, 8), (8, -15), (8, 15), (-6, -2.4), (-6, 2.4)], tail=-90, tall=lerp(0.35, 0.62, wet), drops=70000, name='wall', length=120)
    a = seg(p, 0.7, 1)
    pose(scene, dict(to=(lerp(-2, 10, a), 0, lerp(6.5, 8, a)), yaw=-51, tilt=lerp(3.2, 4.4, a), dist=lerp(104, 142, a), lens=36, spot=(1010, 470), slide=0))


def s7_6(scene, p, t, more=0.0):
    """An island and a storm grow ahead."""
    e, storm = ease(p), ease(seg(p, 0.25, 1))
    light(scene, storm, 150)
    slid = 119 * t
    gap = exp(lerp(log(7200), log(1150), e))
    sea.ocean(scene, lerp(0.5, 1.1, storm), t, wind=8, slid=slid, centre=(-20, 0), tiles=5, foam=0.05 * storm, wake=painted(), haze=lerp(11000, 5200, storm))
    craft(scene, FLY, 0.6, cruise=1, spin=t)
    sea.leave_wake(scene, slid, voxel=thick(0.42), tip=TIP, tail=TAIL, power=0.62, gust=0.35, tall=0.72, length=108)
    n = Nodes('rock')
    at = n.t.nodes.new('ShaderNodeNewGeometry')
    flat = n.split(at.outputs['Normal'])[2]
    c = n.mix(n.ramp(n.noise(at.outputs['Position'], 0.012, 10.0), 0.35, 0.65), rgb('#3c3a35'), rgb('#6d675c'))
    c = n.mix(n.math('MULTIPLY', n.ramp(flat, 0.72, 0.92), 0.8), c, rgb('#46503a'))
    c = n.mix(n.ramp(n.split(at.outputs['Position'])[2], 3.0, 12.0, 0.8, 0.0), c, rgb('#1f1f1c'))
    n.set(Base_Color=c, Roughness=0.95, Normal=n.bump(n.noise(at.outputs['Position'], 0.05, 10.0), 0.9, 6.0))
    haze(n, lerp(15000, 5200, storm))
    heights('Island', others.island(), n.mat, (gap, -120, 0))
    mark('ceiling', (0, 40, 14), (0, -40, 14))
    camera(scene, (-128, 15, 13), (0, 0, 9), 44, (1030, 520))


def haze(n, far):
    """Fade a surface into the sky behind it with distance."""
    t = n.t
    geo, path = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeLightPath')
    x, y, _ = n.split(geo.outputs['Incoming'])
    flat, em, mix = t.nodes.new('ShaderNodeCombineXYZ'), t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeMixShader')
    n.put(flat.inputs[0], n.math('MULTIPLY', x, -1.0))
    n.put(flat.inputs[1], n.math('MULTIPLY', y, -1.0))
    flat.inputs[2].default_value = 0.03
    n.put(em.inputs[0], sea.sky_colour(t, flat.outputs[0]))
    n.put(mix.inputs[0], n.math('SUBTRACT', 1.0, n.math('EXPONENT', n.math('DIVIDE', path.outputs['Ray Length'], -far))))
    t.links.new(n.bsdf.outputs[0], mix.inputs[1])
    t.links.new(em.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL').inputs['Surface'])


# ---------------------------------------------------------------- chapter 8, the look changes and Inspect
def s8_3(scene, p, t, more=0.0):
    """Nose too high, a stall to the left, a hard landing, then about a week afloat, a little lower every day."""
    light(scene, 0.75, -60)
    fall, q = seg(p, 0, 0.3), ease(seg(p, 0.4, 1))
    if fall < 1:
        up, pitch, roll = lerp(7.5, -2.0, fall**2), lerp(17, 1, fall**1.6), lerp(1, 13, fall)
    else:
        hit = seg(p, 0.3, 0.4)
        up, pitch, roll = lerp(lerp(-2.0, -3.0, ease(hit)), -15.5, q), lerp(lerp(1, -0.6, hit), -5.5, q), lerp(lerp(13, 8, ease(hit)), 15, q)
    sea.ocean(scene, 0.5, t, wind=6, centre=(0, 0), tiles=5)
    craft(scene, up, pitch, roll, turning=0)
    age = (p - 0.27) * 50 / FPS * 1.8
    if 0 < age < 2.4:
        sea.splash(scene, t, age)
    pose(scene, HOME)


def rest_home(scene, p, t, more=0.0):
    tour(0)(scene, 0.0, t)


def fly_home(scene, p, t, more=0.0):
    s7_1(scene, 0.0, t)


def s11_a(scene, p, t, more=0.0):
    """The picture shown before the drag view loads."""
    light(scene, 0.0, -104)
    slid = 60 * t
    sea.ocean(scene, 0.4, t, wind=5, slid=slid, centre=(0, 0), tiles=5, wake=painted())
    craft(scene, FLY, 0.6, cruise=1, spin=t)
    sea.leave_wake(scene, slid, voxel=thick(0.42), tip=TIP, tail=TAIL)
    pose(scene, dict(to=(0, 0, 8.5), yaw=27, tilt=9, dist=150, lens=43, spot=(960, 470), slide=0))


def s11_c(scene, p, t, more=0.0):
    """One fixed view, five wave heights. p picks the height, from flat to 4 m."""
    height = lerp(0.3, 4.0, p)
    w = p
    light(scene, 0.85 * w, -80)
    slid = 55 * t
    surface = sea.ocean(scene, height, t, wind=14, chop=1.2, slid=slid, foam=0.16 * w, centre=(0, 0), tiles=5, wake=painted(1 - 0.4 * w), meet=(30, 0.5, 27.5))
    crest = float(np.percentile(surface.pts[:, 2], 99.6))
    up = max(FLY, crest - 1.6) if w < 0.4 else crest - 1.6
    root, _ = craft(scene, up, 0.8 + 1.6 * w * sin(t * 4), 1.5 * w * sin(t * 3), cruise=1, spin=t)
    for s in (-1, 1):
        sea.cushion(root, s, lerp(1, 0.75, w), -up, torn=w, slid=slid)
    sea.leave_wake(scene, slid, level=0.3 * w, voxel=thick(0.42), gust=1 + 0.5 * w, tip=TIP, tail=TAIL)
    if w > 0.4:
        sea.splash(scene, t, 0.3 + 0.3 * w, surface.at(30, 0, 4) - 0.2)
    crew(root, [(16, 0)])
    pose(scene, dict(to=(4, 0, 6), yaw=24, tilt=4, dist=124, lens=34, spot=(980, 500), slide=0))


def spray_test(scene, p, t, more=0.0):
    """The spray at speed from the side and above, to judge how it moves."""
    light(scene, 0.0, -60)
    slid = 60 * t
    sea.ocean(scene, 0.45, t, wind=6, slid=slid, centre=(-40, 0), tiles=5, wake=painted())
    craft(scene, 0.4, 0.6, cruise=1, spin=t)
    sea.leave_wake(scene, slid, voxel=thick(0.42), tip=TIP, tail=TAIL)
    pose(scene, dict(to=(-16, -6, 4), yaw=-24, tilt=15, dist=118, lens=38, spot=(860, 450), slide=0))


# shot: (function, frames of movement)
SHOTS = {'1.1': (s1_1, 60), '1.3': (s1_3, 30), '2.1': (s2_1, 30), '2.2': (s2_2, 30), **{f'6.{i + 1}': (tour(i), FRAMES6[i]) for i in range(7)},
         '7.1': (s7_1, 70), '7.2': (s7_2, 75), '7.3': (s7_3, 65), '7.4': (s7_4, 130), '7.5': (s7_5, 65), '7.6': (s7_6, 65), '8.3': (s8_3, 50),
         'rest': (rest_home, 1), 'fly': (fly_home, 1), '11.a': (s11_a, 1), '11.c': (s11_c, 90), 'spray': (spray_test, 24)}


def small_drops(scene):
    """No drop may look bigger than a couple of pixels, however close the camera gets to it."""
    eye = np.array(scene.camera.matrix_world.translation)
    f = 1600 * scene.camera.data.lens / 36
    for ob in scene.objects:
        if ob.type == 'MESH' and 'size' in ob.data.attributes and 'fade' in ob.data.attributes:
            n = len(ob.data.vertices)
            at, size = np.empty(n * 3, np.float32), np.empty(n, np.float32)
            ob.data.vertices.foreach_get('co', at)
            ob.data.attributes['size'].data.foreach_get('value', size)
            far = np.linalg.norm(at.reshape(-1, 3) - eye, axis=1)
            ob.data.attributes['size'].data.foreach_set('value', np.where(far < 1.5, 0, np.minimum(size, 1.1 * far / f)).astype(np.float32))


def play(scene, name, f):
    """Build one frame of one shot. Frames past the end belong to the idle loop."""
    fn, n = SHOTS[name]
    marks.clear()
    sea.EYE.clear()
    p = min(1.0, f / n)
    more = max(0, f - n) / FPS
    t = f / FPS
    if fn.__code__.co_argcount == 4:
        fn(scene, p, t, more)
    else:
        fn(scene, p, t)
    small_drops(scene)
    return flat_marks(scene)
