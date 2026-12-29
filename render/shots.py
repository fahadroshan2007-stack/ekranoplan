"""Every realistic shot, as a function of how far through the shot we are. Runs inside Blender.

p runs from 0 to 1 while the visitor scrolls. After that the shot holds and `more` counts the seconds of the idle loop.
The camera places its target on a chosen spot of a 1600 x 900 picture, so the left third stays free for the text.
"""
import os
from math import asin, atan2, cos, degrees, exp, log, pi, radians, sin, sqrt
from pathlib import Path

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
LOOP = 30                                                             # frames before an idle loop repeats. A few more are rendered and faded over its start
W0 = 2 * pi * FPS / LOOP                                              # everything that sways does so in whole turns per loop, so craft and camera meet themselves again
HAND = {}                                                             # how hard the camera is shaken right now, set for each frame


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
def shaken(spot):
    """A camera held by someone on a chase boat: a slow sway, and a finer rattle from the engines. In pixels of a 1600-wide picture, plus a little roll."""
    t, k, r = HAND.get('t', 0.0), HAND.get('sway', 0.0), HAND.get('rattle', 0.0)
    wave = lambda *q: sum(a * sin(n * W0 * t + b) for a, n, b in q)
    x = 6.0 * k * wave((0.62, 1, 0.4), (0.34, 2, 2.1), (0.20, 3, 5.0)) + r * wave((0.7, 5, 1.0), (0.5, 7, 2.6))
    y = 5.0 * k * wave((0.58, 1, 2.2), (0.36, 2, 0.3), (0.22, 3, 3.7)) + r * wave((0.8, 6, 0.2), (0.5, 7, 4.4))
    return (spot[0] + x, spot[1] + y), radians(0.13 * k * wave((0.7, 1, 1.3), (0.3, 2, 4.0)) + 0.03 * r * wave((1, 5, 0.6)))


def hold(sway=1.0, rattle=0.0):
    HAND['sway'], HAND['rattle'] = HAND.get('sway', 0.0) * sway, HAND.get('on', 0.0) * rattle


def rush(scene, k):
    """Picks out the point the craft is heading for (or coming from) and how strong the pull of speed is. The streaks are added in 2D."""
    if k < 0.02:
        return
    eye, look = scene.camera.matrix_world.translation, scene.camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    mark('rush', *[eye + Vector((1e4 if look.x > 0 else -1e4, 0, 0))])
    HAND['rush'] = k


def heave(k=1.0):
    """The craft is never quite still: metres up, degrees of pitch, degrees of roll."""
    t = HAND.get('t', 0.0)
    return 0.07 * k * sin(W0 * t + 1.0), 0.16 * k * sin(W0 * t + 2.4), 0.30 * k * (sin(W0 * t) + 0.4 * sin(2 * W0 * t + 1))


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
    spot, roll = shaken(spot)
    turn, (cam.data.shift_x, cam.data.shift_y) = frame(at, to, lens, spot, slide)
    cam.matrix_world = Matrix.Translation(Vector(at)) @ turn.to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    cam.data.sensor_width, cam.data.lens, cam.data.clip_start, cam.data.clip_end = 36, lens, near, 90000
    return cam


def from_above(scene, scale, centre=(0, 0), spot=(999, 500), lens=1200.0):
    """Straight down, nose to the right. scale is pixels per metre at the water."""
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    spot, roll = shaken(spot)
    cam.location, cam.rotation_euler = (*centre, 1600 * lens / 36 / scale), (0, 0, roll)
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
    out = {k: [[round(q.x * 1600, 1), round((1 - q.y) * 900, 1), round(q.z, 1)] for q in (see(scene, scene.camera, Vector(p)) for p in v)] for k, v in marks.items()}
    if 'rush' in out:
        out['rush'][0][2] = round(HAND['rush'], 3)
    return out


# ---------------------------------------------------------------- craft
def thing(name, meshes, mats, at=(0, 0, 0), turn=0.0, size=1.0):
    """Put one of the other craft in the scene. `at` is where its nose goes."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for k, m in meshes.items():
        build.add(f'{name} {k}', m, mats, bpy.context.scene.collection).parent = root
    root.location, root.rotation_euler, root.scale = at, (0, 0, turn), (size,) * 3
    return root


def airliner(at):
    """The Boeing 707-320 with its painted texture. `at` is where its nose goes, with the belly at that height."""
    n = Nodes('707')
    img = n.t.nodes.new('ShaderNodeTexImage')
    img.image = bpy.data.images.load(str(Path(__file__).parent / 'models/b707/b707.png'), check_existing=True)
    rest = n.t.nodes.new('ShaderNodeTexCoord').outputs['Object']
    streaks, blots = n.noise(rest, 1.0, 7.0, (0.12, 2.0, 2.0)), n.noise(rest, 1.3, 7.0)
    c = n.mix(n.math('MULTIPLY', n.ramp(streaks, 0.45, 0.75), 0.30), img.outputs[0], rgb('#6d6a66'))
    c = n.mix(n.math('MULTIPLY', n.ramp(blots, 0.5, 0.75), 0.16), c, rgb('#5a5753'))
    x, _, z = n.split(rest)
    lines = n.math('MAXIMUM', *(n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('DIVIDE', v, size)), 0.5)), 0.5 - 0.012 / size, 0.5 - 0.003 / size) for v, size in ((x, 2.4), (z, 1.1))))      # sheet joints
    c = n.mix(n.math('MULTIPLY', lines, 0.30), c, rgb('#3d3f41'))
    n.set(Base_Color=c, Roughness=n.ramp(blots, 0.3, 0.7, 0.24, 0.44), Metallic=0.25, Normal=n.bump(n.math('SUBTRACT', n.math('MULTIPLY', n.noise(rest, 0.9, 2.0), 1.0), n.math('MULTIPLY', lines, 0.4)), 0.4, 0.012))
    root = bpy.data.objects.new('707', None)
    bpy.context.scene.collection.objects.link(root)
    root.location = at
    for name, (v, f, uv) in others.airliner().items():
        me = bpy.data.meshes.new('707 ' + name)
        me.from_pydata(v.tolist(), [], f)
        me.uv_layers.new(name='place').data.foreach_set('uv', [q for p in uv for q in p])
        me.materials.append(n.mat)
        me.polygons.foreach_set('use_smooth', [True] * len(f))
        me.set_sharp_from_angle(angle=0.6)
        o = bpy.data.objects.new('707 ' + name, me)
        bpy.context.scene.collection.objects.link(o)
        o.parent = root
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
    v, f, *road = vf
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], f.tolist())
    me.polygons.foreach_set('use_smooth', [smooth] * len(f))
    if road:
        me.attributes.new('road', 'FLOAT', 'POINT').data.foreach_set('value', road[0].astype(np.float32))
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


def strip(a, b, half):
    """The four corners of a straight band from a to b."""
    q = sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)
    nx, ny = -(b[1] - a[1]) / q * half, (b[0] - a[0]) / q * half
    return [(a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny), (b[0] + nx, b[1] + ny), (a[0] + nx, a[1] + ny)]


def block(at, l, w, a, z0, z1, mat):
    c, s = cos(a), sin(a)
    return slab('Block', [(at[0] + u * c - v * s, at[1] + u * s + v * c) for u, v in ((-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2))], z0, z1, mat)


def hall(corners, z0, high, ridge, mat, trim):
    """A building with a pitched roof along its longer side."""
    c = [Vector((*q, 0)) for q in corners]
    if (c[1] - c[0]).length < (c[2] - c[1]).length:
        c = c[1:] + c[:1]
    top, a, b = z0 + high, (c[0] + c[3]) / 2, (c[1] + c[2]) / 2
    v = [(q.x, q.y, z) for z in (z0 - 1, top) for q in c] + [(q.x, q.y, top + ridge) for q in (a, b)]
    me = bpy.data.meshes.new('Hall')
    me.from_pydata(v, [], [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 9, 5), (3, 0, 4, 8, 7), (4, 5, 9, 8), (6, 7, 8, 9)])
    me.materials.append(trim)
    me.materials.append(mat)
    me.polygons.foreach_set('material_index', [0, 0, 0, 0, 1, 1])
    o = bpy.data.objects.new('Hall', me)
    bpy.context.scene.collection.objects.link(o)
    if high > 5.4:                                                     # a row of vents along the roof
        n = int((b - a).length / 6)
        for i in range(n):
            q = a.lerp(b, (i + 0.5) / max(n, 1))
            d = (b - a).normalized()
            block((q.x, q.y), 1.7, 1.1, atan2(d.y, d.x), top + ridge - 0.4, top + ridge + 0.7, trim)
    return o


def edge(corners, h, mat):
    """A raised rim with posts, so a deck reads as something built."""
    for a, b in zip(corners, corners[1:] + corners[:1]):
        slab('Rim', strip(a, b, 0.16), h - 0.3, h + 0.35, mat)
        q = sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)
        for i in range(int(q / 5)):
            f = (i + 0.5) / int(q / 5)
            block((lerp(a[0], b[0], f), lerp(a[1], b[1], f)), 0.5, 0.5, 0, h, h + 0.9, mat)


def crane(at, a, reach, high, mat):
    """A harbour crane: four legs, a cabin and a lattice arm."""
    c, s = cos(a), sin(a)
    P = lambda u, v: (at[0] + u * c - v * s, at[1] + u * s + v * c)
    for u, v in ((-2.4, -2.4), (2.4, -2.4), (2.4, 2.4), (-2.4, 2.4)):
        block(P(u, v), 0.6, 0.6, a, 0, high - 3, mat)
    block(at, 6.0, 3.6, a, high - 3, high, mat)
    for v in (-0.7, 0.7):
        slab('Arm', strip(P(0, v), P(reach, v * 0.35), 0.16), high, high + 0.4, mat)
    n = int(reach / 2)
    for i in range(n):
        f, g = i / n, (i + 1) / n
        w, k = lerp(0.7, 0.25, f), 1 if i % 2 else -1
        slab('Brace', strip(P(reach * f, -k * w), P(reach * g, k * w), 0.09), high + 0.1, high + 0.3, mat)


def planks():
    """Weathered timber decking, laid across."""
    n = Nodes('planks')
    at = n.t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    x, y, z = n.split(at)
    row = n.math('FLOOR', n.math('DIVIDE', x, 0.6))
    pick = n.t.nodes.new('ShaderNodeTexWhiteNoise')
    pick.noise_dimensions = '1D'
    n.put(pick.inputs['W'], row)
    c = n.mix(pick.outputs[0], rgb('#6d675c'), rgb('#96907f'))
    c = n.mix(n.math('MULTIPLY', n.ramp(n.noise(at, 0.35, 8.0), 0.45, 0.7), 0.6), c, rgb('#45423b'))
    c = n.mix(n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('DIVIDE', x, 0.6)), 0.5)), 0.44, 0.49), c, rgb('#2c2a26'))
    n.set(Base_Color=c, Roughness=0.9)
    return n.mat


def dock(scene, t, p=1.0):
    """Kaspiysk from straight above, laid out from the 1968 photograph."""
    light(scene, heading=-140)
    n = Nodes('ground')
    at = n.t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    x, y, z = n.split(at)
    c = n.mix(n.ramp(n.noise(at, 0.035, 9.0), 0.36, 0.64), rgb('#4d4b45'), rgb('#8a867b'))
    c = n.mix(n.math('MULTIPLY', n.ramp(n.noise(at, 0.22, 9.0), 0.44, 0.70), 0.45), c, rgb('#34352f'))                   # scrub
    c = n.mix(n.math('MULTIPLY', n.ramp(n.noise(at, 0.05, 6.0, (0.12, 1.0, 1.0)), 0.54, 0.62), 0.55), c, rgb('#b5b0a2'))     # tracks
    c = n.mix(n.math('MULTIPLY', n.attr('road'), 0.8), c, n.mix(n.ramp(n.noise(at, 0.5, 6.0), 0.35, 0.65), rgb('#c3beb0'), rgb('#a39d8f')))
    c = n.mix(n.ramp(z, 0.05, 1.2, 0.75, 0.0), c, rgb('#4d4b43'))                                                        # wet edge
    n.set(Base_Color=c, Roughness=0.95)
    heights('Ground', others.dock(), n.mat)
    roof, dark, pale, steel = grey('roof', '#55565a', 0.8, 0.25, 0.3), grey('shed', '#2f3134', 0.8, 0.2, 0.4), grey('pale', '#b9b6ac', 0.8, 0.15, 0.5), grey('steel', '#8d9193', 0.6, 0.2, 0.25)
    kinds = {'steel': steel, 'pale': pale, 'planks': planks()}
    P = lambda q: [others.dock_point(*c) for c in q]
    L = lambda q: [others.lies(*c) for c in q]
    for i, q in enumerate(others.SHEDS):
        hall(P(q), 1.0, 6 + 2 * (i % 2), 1.8, dark if i < 2 else roof, pale)
    for i, (q, h) in enumerate(others.HALLS):
        hall(L(q), 0.8, h, 0.22 * h, (roof, dark, pale)[(0, 1, 0, 1, 2, 2, 0, 1, 0)[i]], pale)
    for q, h, kind in others.DECKS:
        slab('Deck', L(q), -1, h, kinds[kind])
        edge(L(q), h, steel if kind == 'planks' else dark)
    for x, y, l, w, h, a in others.ON_DECK:
        x, y = others.lies(x, y)
        block((x, y), l, w, radians(-a), 1.2, 1.4 + h, (pale, dark, steel, roof)[round(l * 10 + w * 10) % 4])
    slab('Barge', P(others.BARGE), -1, 3.0, steel)
    b = P(others.BARGE)
    m = (sum(q[0] for q in b) / 4, sum(q[1] for q in b) / 4)
    slab('Hold', [(m[0] + (q[0] - m[0]) * 0.72, m[1] + (q[1] - m[1]) * 0.84) for q in b], 2.9, 3.1, dark)
    for w in [P(w) for w in others.WALL] + [L(w) for w in others.FENCES]:
        for a, b in zip(w, w[1:]):
            slab('Wall', strip(a, b, 0.6), 0, 3.4, dark)
    for x, y, l, a in others.BOATS:
        x, y = others.lies(x, y)
        w, c, q = l * 0.15, cos(radians(-a)), sin(radians(-a))
        turned = lambda pts: [(x + u * c - v * q, y + u * q + v * c) for u, v in pts]
        slab('Boat', turned([(-l / 2, -w), (l * 0.2, -w), (l / 2, 0), (l * 0.2, w), (-l / 2, w)]), -0.4, 0.9, pale)
        slab('Cabin', turned([(-l * 0.25, -w * 0.6), (l * 0.05, -w * 0.6), (l * 0.05, w * 0.6), (-l * 0.25, w * 0.6)]), 0.8, 2.1, dark)
    crane(others.lies(880, 226), radians(200), 24, 17, dark)
    crane(others.lies(1640, 560), radians(160), 30, 21, dark)
    crane(others.lies(560, 250), radians(-70), 20, 15, dark)
    for x, y, l, w, h, a, k in others.town():
        c, q = cos(a), sin(a)
        hall([(x + u * c - v * q, y + u * q + v * c) for u, v in ((-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2))], 0.5, h, w * 0.24, (roof, dark, pale, roof)[k], pale)
    shore = P(others.BASIN)
    r = np.random.default_rng(6)
    taken = [(sum(c[0] for c in P(s)) / len(s), sum(c[1] for c in P(s)) / len(s), 14) for s in others.SHEDS]
    taken += [(sum(others.lies(*c)[0] for c in q) / len(q), sum(others.lies(*c)[1] for c in q) / len(q), 13) for q, _ in others.HALLS]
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
    from_above(scene, 10.2 * exp(lerp(log(0.164), 0, e)))


def s1_3(scene, p, t):
    dock(scene, t)
    from_above(scene, 10.2 * lerp(1, 1.04, ease(p)))


def s2_1(scene, p, t, more=0.0):
    """A dark shape crossing an empty horizon, seen from a boat."""
    light(scene, heading=62)
    x = lerp(-126, 72, p)
    slid = 90 * t
    sea.ocean(scene, 0.7, t, wind=7, slid=90 * more, centre=(0, -700), tiles=5, size=260)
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
         up=[(0.32, -1.1), (0.48, -1.1), (1, 0.9)], speed=[(0.32, 18), (0.46, 18), (1, 82)], nozzle=[(0.2, 0), (0.5, 1)], flaps=[(0.2, 0), (0.5, 24)], front=[(0.32, 0.15), (0.52, 1)], jet=[(0.42, 0), (0.66, 1)], glass=[(0.4, 0)], air=[(0.5, 0.5), (1, 0.9)]),
    # back with the exhaust to the wingtip, turning to look forward
    dict(to=[(0.4, (18, -14, 4)), (0.75, (8, -18, 2.6)), (1, (5, -18, 2.4))], yaw=[(0.3, 14), (1, -47)], tilt=[(0.5, 4), (1, 6)], dist=[(0.5, 24), (1, 23)], lens=[(1, 30)], spot=[(1, (1040, 470))],
         up=[(0.7, 1.6)], speed=[(0.8, 62)], nozzle=[(1, 0.6)], jet=[(0.45, 1), (0.8, 0)], glass=[(0.4, 0), (0.75, 0.55), (1, 0.55)], air=[(1, 0.9)]),
    # inward along the trailing edge to the step
    dict(to=[(0.45, (-3, -8, 2.4)), (1, (-5.5, -1.6, 0.6))], yaw=[(0.5, -38), (1, -42)], tilt=[(0.5, 7), (1, 1.0)], dist=[(0.5, 22), (1, 14.5)], lens=[(1, 24)], spot=[(1, (1010, 440))],
         up=[(0.35, -1.7), (0.5, -1.7), (1, 1.9)], speed=[(0.4, 30), (1, 62)], nozzle=[(0.3, 1), (1, 0.3)], front=[(1, 1)], cruise=[(0.4, 1)], glass=[(0.3, 0)], air=[(0.3, 0), (0.5, 0), (1, 0.7)], pitch=[(0.4, 1.5), (1, 1.2)]),
    # aft along the keel to the rudder, then up the tail
    dict(to=[(0.3, (-22, -1, 2.6)), (0.5, (-31, 0, 4)), (1, (-36, 0, 14.2))], yaw=[(0.3, -36), (0.55, -52), (1, -68)], tilt=[(0.5, 1.8), (1, 9)], dist=[(0.3, 27), (0.5, 28), (1, 60)], lens=[(1, 30)], spot=[(0.5, (1010, 470)), (1, (1050, 420))],
         up=[(0.45, -1.2), (1, -1.2)], speed=[(0.4, 9), (1, 9)], nozzle=[(0.3, 0)], flaps=[(0.3, 0)], front=[(0.3, 0)], cruise=[(0.3, 0.25)], air=[(0.2, 0)], pitch=[(0.4, 0)]),
    # over behind the tail to the far side, and in beside the fin
    dict(to=[(0.5, (-31, 0, 13.0)), (1, (-27.5, 1.6, 11.6))], yaw=[(0.5, -98), (1, -121)], tilt=[(0.45, 19), (0.72, 7), (1, 11)], dist=[(0.45, 42), (0.72, 27), (1, 17.5)], lens=[(1, 25)], spot=[(1, (1130, 470))],
         up=[(0.4, 3.4)], speed=[(0.5, 112)], cruise=[(0.4, 1)], front=[(0.2, 0), (0.4, 1), (0.7, 1), (0.95, 0)], air=[(0.5, 0)], pitch=[(0.4, 0.6)]),
    # forward along the spine, round the nose, and the only pull-back of the chapter
    dict(to=[(0.25, (-4, 2, 9)), (0.42, (26, 0, 7)), (0.62, (34, 0, 6.2)), (1, (4, 14, 4.6))], yaw=[(0.25, -146), (0.45, -205), (0.62, -268), (1, -326)], tilt=[(0.25, 14), (0.62, 3.5), (1, 9)], dist=[(0.25, 34), (0.45, 32), (0.62, 38), (1, 160)],
         lens=[(0.6, 30), (1, 40)], spot=[(0.4, (1010, 460)), (1, (1055, 540))], up=[(0.3, 3.4), (0.7, REST)], speed=[(0.15, 108), (0.7, 0)], cruise=[(0.7, 0)], pitch=[(0.5, 0)]),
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


def surge(i, p):
    """How hard the craft is speeding up, 0 to 1. Strongest when the front eight are lit."""
    keys, h = ROUTE[i]['speed'], 0.01
    gain = (track(keys, min(1, p + h)) - track(keys, max(0, p - h))) / (min(1, p + h) - max(0, p - h)) * FPS / FRAMES6[i]      # metres per second, every second
    return ease(clamp(gain / 50)) * lerp(0.35, 1, clamp(track(ROUTE[i]['front'], p)))


def slid_at(i, p, more):
    """Metres of water gone past since chapter 6 began."""
    d = 0.0
    for j in range(i + 1):
        n = FRAMES6[j]
        for f in range(n if j < i else round(p * n)):
            d += track(ROUTE[j]['speed'], f / n) / FPS
    return d + track(ROUTE[i]['speed'], p) * more


def churn(i, p):
    """How stirred up the water is, 0 to 1. It follows the speed of the last 20 frames, so the wake builds and dies away instead of switching."""
    now, had = sum(FRAMES6[:i]) + p * FRAMES6[i], []
    for back in range(21):
        g, j = max(0.0, now - back), 0
        while j < i and g >= FRAMES6[j]:
            g, j = g - FRAMES6[j], j + 1
        had.append(seg(track(ROUTE[j]['speed'], min(1.0, g / FRAMES6[j])), 12, 55))
    return sum(had) / len(had)


def tour(i):
    def shot(scene, p, t, more=0.0):
        k = tour_at(i, p)
        t += sum(FRAMES6[:i]) / FPS                                    # one clock for the whole chapter
        fast, stirred, pull = seg(k['speed'], 12, 55), churn(i, p), surge(i, p)
        hold((seg(p, 0, 0.15) if i == 0 else 1) * lerp(0.55, 1.0, fast) * (1 + 0.9 * pull), 0.7 * fast + 0.5 * k['front'] + 3.2 * pull)
        k['lens'] *= 1 - 0.17 * pull                                   # the view widens and the camera drops back, as if it cannot quite keep up
        k['dist'] *= 1 + 0.12 * pull
        bob, nod, lean = heave(fast)
        k['up'] += bob
        up, slid = k['up'], slid_at(i, p, more)
        light(scene, heading=-118)
        wake = dict(sea.painted(TIP, TAIL, stirred), blend=seg(stirred, 0, 0.45)) if stirred > 0.002 else None      # foam grows with the wake instead of switching on
        level = track([(0, 0.32), (1, 0.4)], fast)
        sea.ocean(scene, level, t, wind=5, slid=slid, centre=(0, 0), wake=wake, tiles=5 if k['dist'] > 60 else 3)
        root, parts = craft(scene, up, k['pitch'] + nod, lean, nozzle=k['nozzle'], flaps=k['flaps'], front=k['front'], cruise=k['cruise'], spin=t)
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
        if stirred > (0.005 if i in (0, 5, 6) else 0.02):                                                # spray, less of it the higher the craft rides
            tall = lerp(0.04, 1, ease(seg(stirred, 0, 0.7))) if i in (0, 5, 6) else 1.0   # it climbs out of the water at the start of the run and sinks back at the end
            sea.leave_wake(scene, slid, voxel=thick(0.36 if k['dist'] < 60 else 0.45), power=stirred * lerp(1, 0.8, seg(up, 0.5, 3.4)), gust=stirred, tip=TIP, tail=TAIL, tall=tall, drops=round(60000 * stirred))
        if i in (1, 2) and k['jet'] > 0.05:                                 # the jets tear water up under the wing
            sea.leave_wake(scene, slid, voxel=thick(0.3), power=0.8 * k['jet'], gust=0, tips=[(19, -y) for y in (6, 10)] + [(19, y) for y in (6, 10)], tail=-60, tall=0.34, drops=26000, name='blast', length=70, thickness=1.1)
        if i in (3, 4):                                                # water streaming off the step
            off = seg(p, 0.45, 0.62) * (1 - 0.45 * seg(p, 0.85, 1)) if i == 3 else 0.55 * (1 - seg(p, 0, 0.3))
            if off > 0.03:
                sea.leave_wake(scene, slid, voxel=thick(0.22), power=0.55 * off, gust=0, tips=[(-6.9, -1.7), (-6.9, 0.0), (-6.9, 1.7)], tail=-60, tall=0.26, drops=50000, name='step', length=64)
        cam = dict(k, to=(k['to'][0], k['to'][1], k['to'][2] + up))
        pose(scene, cam)
        rush(scene, pull)
        if i == 0:
            mark('span', (26, 0, 0.1), (26, -18.8, 0.1))
        if i == 3:
            mark('step', -6.7, -1.9, up + 0.1)
        if i == 4:
            mark('ladder', *[(-46.5, 0, h) for h in (0, 5, 10, 15, 20)])
        if i == 6 and p > 0.62:
            crew(root, [(17, -7), (14, -10), (16, -6), (11, -13), (8, -9), (22, 0), (28, 0.5), (-12, 0), (17, 9)], max(0.01, seg(p, 0.62, 0.72)))
            airliner((26, lerp(150, 50, ease(seg(p, 0.66, 0.9))), 6.0))      # a 707 flies in alongside
            mark('km', (46, 0, 27), (-46, 0, 27))
            mark('airliner', (26, 50, 19), (26 - 46.6, 50, 19))
    return shot


# ---------------------------------------------------------------- chapter 7
BACK = np.arange(0, 32) / 12                                          # how far back the sea's height is remembered, in seconds


def slams(scene, t, gone, surface, times, bottom, ramp=lambda q: 1.0, speed=33.0):
    """Every wave that reaches the hull or a float is thrown up where it hits, and then left behind."""
    def power(row, low):
        pen = np.clip((surface.past[row] - bottom - low + 0.55) / 1.1, 0, 1)
        return lambda q: np.interp(q, times, pen) * ramp(q)
    hits = [dict(x=31, y=2.2 * s, out=s, speed=speed, rise=56, run=8, carry=0.25, power=power(0, 0.0)) for s in (-1, 1)]
    hits += [dict(x=14, y=2.6 * s, out=s, speed=0.62 * speed, rise=44, run=12, power=power(1, 0.2)) for s in (-1, 1)]
    hits += [dict(x=10, y=18.9 * s, out=s, speed=0.8 * speed, rise=54, run=5, power=power(2 + (s > 0), 0.1)) for s in (-1, 1)]
    print('SLAM bow', np.round(hits[0]['power'](times), 2).tolist())
    sea.splash(scene, t, gone, hits, surface.at(20, 0, 6) * 0.5, voxel=thick(0.22))


PLACES = [(29, 0), (10, 0), (8, -18.9), (8, 18.9)]                    # bow, belly, starboard float, port float


def s7_1(scene, p, t, more=0.0):
    """The camera stays put and the sea does the work."""
    e = ease(p)
    height, storm = lerp(0.32, 3.5, e), e
    light(scene, storm, -70)
    end = 70 / FPS
    going = lambda q: 88 * q - 34 * min(q, end) ** 2 / (2 * end) - 34 * max(0.0, q - end)      # it loses speed as the waves build, and the sea passes just that much slower
    slid = going(t)
    hold(lerp(0.7, 1.5, e), 0.8 + 1.2 * e)
    times = np.sort(t - BACK)
    surface = sea.ocean(scene, height, t, wind=14, chop=lerp(0.9, 1.25, e), slid=slid, foam=0.16 * seg(e, 0.35, 1), centre=(0, 0), tiles=5, wake=painted(lerp(1, 0.6, e)), meet=(12, end, going(end)), past=(times, [going(q) for q in times], PLACES))
    crest = float(np.percentile(surface.pts[:, 2], 99.6))            # height of the biggest crests, the same for the whole shot
    up = lerp(FLY, crest - 2.3, seg(e, 0.35, 1)) + 0.35 * e * sin(t * W0) + heave(1 - e)[0]      # low enough that those crests meet the hull
    root, _ = craft(scene, up, 0.6 + 1.6 * e * sin(t * W0 + 0.5) + heave(1 - e)[1], 1.8 * e * sin(t * W0 - 0.8) + heave(1 - e)[2], cruise=1, spin=t, front=0.25 * e)
    for s in (-1, 1):
        sea.cushion(root, s, lerp(1.0, 0.75, e), -up, torn=e, slid=slid)
    sea.leave_wake(scene, slid, level=0.3 * e, voxel=thick(0.45), power=1, gust=1 + 0.6 * e, tip=TIP, tail=TAIL)
    hit = seg(p, 0.55, 1)
    if hit > 0:
        slams(scene, t, lambda q: np.array([going(v) for v in np.atleast_1d(q)]), surface, times, up, lambda q: np.clip((np.asarray(q) / end - 0.55) / 0.2, 0, 1))
    print('HULL', round(up, 2), 'crest', round(crest, 2), 'at the bow', round(surface.at(30, 0, 3), 2))
    pose(scene, HOME)


SLOW = 12                                                              # frames a second in the idle loop of a floating craft: it bobs slowly, so fewer frames cover a whole swell
BOB = 2 * pi / 5                                                       # one swell every five seconds, which is one loop of 60 frames


def crash(scene, f, n, hit, stop, speed, path, swing, eye, lens, spot, sway, sea_height, seed, cruise=0.0, front=0.0, ease_in=None):
    """The craft dives in ahead of a camera that waits on the water beside its path, ploughs up to it, stops, and floats like a buoy.

    f: frame, n: last frame before the idle loop. hit: seconds until the nose touches. stop: seconds it takes to stop. speed: list of (seconds, metres a second) up to the hit.
    path: (up, pitch, roll) keys, in seconds after the hit. swing: seconds between which the camera leaves the side view for its place on the water.
    eye: metres ahead of the nose where it stops, metres to starboard, height above the water.
    """
    s = min(f, n) / FPS + max(0, f - n) / SLOW
    grid = np.arange(-3, n / FPS + 8, 1 / 96)
    pace = np.interp(grid, [k for k, _ in speed], [v for _, v in speed])
    after = np.clip((grid - hit) / stop, 0, 1)
    pace = np.where(grid > hit, speed[-1][1] * (1 - after) ** 1.5, pace)
    ran = np.concatenate([[0], np.cumsum((pace[1:] + pace[:-1]) / 2 / 96)])
    ran = ran - ran[-1]                                                # 0 where it comes to rest
    gone = lambda q: np.interp(q, grid, ran)
    going = lambda q: np.interp(q, grid, pace)
    past, at = s - hit, float(gone(s))
    up, pitch, roll = (track(k, past) for k in path)
    calm = ease(seg(past, 0.72 * stop, stop + 0.6))                    # from here the swell carries it
    up += sway * calm * (0.50 * sin(BOB * s) + 0.16 * sin(2 * BOB * s + 1.0))
    pitch += sway * calm * (1.1 * sin(BOB * s + 1.2) + 0.3 * sin(2 * BOB * s))
    roll += sway * calm * (2.2 * sin(BOB * s + 2.3) + 0.6 * sin(2 * BOB * s + 0.4))
    root, _ = craft(scene, up, pitch, roll, cruise=cruise * (1 - seg(past, 0.0, 0.5)), front=front, spin=s, turning=1 if cruise else 0)
    foam = seg(past, 0.0, 0.25) * (1 - 0.55 * seg(past, stop, stop + 2.5))
    froth = {'trails': [(47, 0.0, 9.0, 0.05, foam), (24, 0.0, 19.0, 0.05, 0.75 * foam),
                        (68, 0.0, 15.0, 0.02, 0.5 * foam * ease(seg(past, 0.75 * stop, 1.15 * stop)))], 'blast': (-9000.0, 1.0)}
    sea.ocean(scene, sea_height, s, wind=8, chop=1.0, slid=at, seed=seed, centre=(0, 0), tiles=5, wake=froth if foam > 0.02 else None)

    k = ease(seg(s, *swing))
    look = Vector((lerp(0.0, 20.0, k), 0, lerp(6.0, 5.0, k)))
    place = Vector((46 + eye[0] - at, -eye[1], eye[2] + 0.30 * sin(BOB * s + 0.6) + 0.10 * sin(2 * BOB * s)))
    lens = lerp(1.5 * lens, lens, ease(seg(past, 0.2 * stop, 0.85 * stop)))      # the operator pulls wider as it comes closer
    d = place - look
    far, yaw, tilt = d.length, degrees(atan2(d.x, -d.y)), degrees(asin(d.z / d.length))
    size = lerp(HOME['lens'] / HOME['dist'], lens / far, k)            # how big the craft looks, eased, so the move never lurches
    dist = exp(lerp(log(HOME['dist']), log(far), k))
    jolt = seg(past, -0.03, 0.05) * (1 - ease(seg(past, 0.1, 1.3)))
    wash = ease(seg(past, 0.55 * stop, 0.8 * stop)) * (1 - ease(seg(past, 0.9 * stop, stop + 1.2)))      # the wave reaching the camera
    hold(1 + 1.5 * jolt + 1.6 * wash, 5 * jolt + 3 * wash)
    cam = pose(scene, dict(to=tuple(look), yaw=lerp(0, yaw, k), tilt=lerp(0, tilt, k), dist=dist, lens=size * dist, spot=(lerp(HOME['spot'][0], spot[0], k), lerp(HOME['spot'][1], spot[1], k)), slide=1 - k))

    if past > 0:
        sea.EYE[:] = [(tuple(cam.matrix_world.translation), 13)]
        share = lambda q: np.clip(going(q) / speed[-1][1], 0, 1)       # the faster it ploughs, the more water it throws
        burst = lambda when, lasts: lambda q: np.where(q > hit + when, np.exp(-np.maximum(q - hit - when, 0) / lasts), 0)
        bow = lambda q: np.where(q > hit, np.maximum(np.exp(-np.maximum(q - hit, 0) / 0.18), 0.75 * share(q) ** 1.35), 0) * (share(q) > 0.03)
        flat = 0.26 * stop                                             # the belly comes down after the nose
        hits = [dict(x=44, y=1.4 * w, out=w, speed=36, rise=50, spread=62, run=9, carry=0.45, power=bow) for w in (-1, 1)]
        hits += [dict(x=45, y=0.5 * w, out=w, speed=27, rise=80, spread=34, run=6, carry=0.5, power=lambda q: 0.8 * bow(q)) for w in (-1, 1)]      # straight up off the stem, so the two sides join
        hits += [dict(x=30, y=2.6 * w, out=w, speed=34, rise=50, run=34, carry=0.35, power=burst(flat, 0.16)) for w in (-1, 1)]
        hits += [dict(x=11, y=18.9 * w, out=w, speed=30, rise=56, run=13, carry=0.35, power=burst(flat + (0.0 if w * roll >= 0 else 0.12), 0.24)) for w in (-1, 1)]
        hits += [dict(x=-20, y=1.0 * w, out=w, speed=24, rise=66, run=24, carry=0.3, power=burst(flat + 0.25, 0.16)) for w in (-1, 1)]
        sea.splash(scene, s, gone, hits, 0.0, voxel=thick(0.16), thickness=3.4, life=2.6, jets=12, beads=170, step_t=1 / 200, blur=1 / 48)
    return s, past, up


def s7_2(scene, p, t, more=0.0):
    """Nose up, out of the cushion, hang. Then the camera swings round to the water ahead, and the craft dives in and stops in front of it."""
    f, n = round(t * FPS), SHOTS['7.2'][1]
    light(scene, 0.0, -100)
    s = min(f, n) / FPS + max(0, f - n) / SLOW
    rise = ease(seg(s, 0.1, 1.55))
    hit = 3.4
    path = ([(-3.4, FLY), (-3.3, FLY), (-1.75, FLY + 24), (-1.45, FLY + 24.5), (-0.7, 17.5), (0, 7.0), (0.3, 3.8), (0.75, -0.4), (1.2, -3.4), (1.9, -1.7), (2.6, -2.8), (3.3, REST)],
            [(-3.4, 0), (-3.3, 0), (-1.85, 24), (-1.5, 21), (-0.7, -2), (0, -13), (0.3, -15), (0.75, -9), (1.2, -2.0), (1.9, 2.2), (2.6, -0.8), (3.3, 0)],
            [(-3.4, 0), (-1.8, 0), (-0.8, 8), (0, 15), (0.6, 11), (1.3, -5), (2.1, 3), (2.9, -1), (3.4, 0)])
    slow = [(-3, 112), (0.1, 112), (1.5, 70), (hit, 56)]
    s, past, up = crash(scene, f, n, hit, 2.5, slow, path, (1.45, 3.2), (21, 9.5, 3.0), 27, (1060, 455), 1.0, 0.8, 3, cruise=1.0, front=seg(s, 0.9, 1.4) * (1 - seg(s, 2.6, 3.1)))
    if rise < 0.97:
        flat = bpy.data.objects.new('Flat', None)                      # the cushion stays on the water while the craft leaves it
        scene.collection.objects.link(flat)
        flat.location = (0, 0, min(up, 5.5))
        for w in (-1, 1):
            sea.cushion(flat, w, (1 - rise) ** 1.3, -min(up, 5.5))
    power = 1 - seg(rise, 0.02, 0.45)
    if power > 0.05:
        sea.leave_wake(scene, 112 * s, voxel=thick(0.45), power=power, gust=power, tip=TIP - 90 * seg(rise, 0, 0.45), tail=TAIL - 90 * seg(rise, 0, 0.45))
    mark('ceiling', (-60, 0, 13), (62, 0, 13))
    mark('lift', 9, 0, up + 8)


def s7_3(scene, p, t, more=0.0):
    """Straight up until the craft is a dot beside a whole city."""
    z = ease(seg(p, 0.0, 0.66))
    scale = exp(lerp(log(10.2), log(0.034), z))
    q = ease(seg(p, 0.08, 0.66))
    light(scene, 0.0, -120)
    near, far = scale > 0.05, scale < 0.25                         # the two seas overlap here, and the far one fades in over the near one
    hold(lerp(1, 0.25, z), 0.8 * (1 - z))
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
    if far:
        bpy.ops.mesh.primitive_plane_add(size=160000, location=(0, 0, 1.5 if near else 0))
        bpy.context.object.data.materials.append(far_water(ease(seg(-log(scale), -log(0.25), -log(0.055)))))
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


def far_water(seen=1.0):
    n = Nodes('far')
    at = n.t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    c = n.mix(n.ramp(n.noise(at, 0.00022, 9.0), 0.30, 0.70), rgb('#05181f'), rgb('#0a262f'))
    c = n.mix(n.math('MULTIPLY', n.ramp(n.noise(at, 0.0011, 8.0, (1.0, 0.25, 1.0)), 0.52, 0.72), 0.14), c, rgb('#1d424b'))
    n.set(Base_Color=c, Roughness=0.6, Specular_IOR_Level=0.25, Normal=n.bump(n.noise(at, 0.006, 8.0), 0.5, 60.0), Alpha=seen)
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


def blade_spot(k=6, u=0.42, SIT=SIT):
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
    big, small = n.noise(rest, 60.0, 9.0), n.noise(rest, 420.0, 7.0)
    rough_edge = m('MULTIPLY', m('SUBTRACT', m('ADD', m('MULTIPLY', big, 0.7), m('MULTIPLY', small, 0.3)), 0.5), 0.085)
    r, rust, halo = np.random.default_rng(3), 0.0, 0.0
    # the grain's own blade goes first. Salt has settled on the blades around it too, and they follow
    places = [(spot, 0.0, 0.070)] + [(tuple(blade_spot(k, r.uniform(0.2, 0.8), r.uniform(0.27, 0.60))[0]), 0.30 + 0.045 * abs(k - 6) + r.uniform(0, 0.08), r.uniform(0.050, 0.085)) for k in (5, 7, 4, 8, 5, 7, 3, 9, 6, 4, 8, 2, 10, 5, 7)]
    for at, late, wide in places:
        grown = seg(age, late, 1.0) ** 0.8
        if grown <= 0:
            continue
        gap = n.t.nodes.new('ShaderNodeVectorMath')
        gap.operation = 'DISTANCE'
        n.put(gap.inputs[0], rest)
        gap.inputs[1].default_value = at
        far, reach = m('ADD', gap.outputs['Value'], rough_edge), wide * grown
        rust = m('MAXIMUM', rust, n.ramp(far, reach, reach - 0.012))
        halo = m('MAXIMUM', halo, n.ramp(far, reach + 0.02 * grown + 1e-4, reach))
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
    hold(lerp(1.0, 0.35, ease(seg(p, 0.4, LAND))), lerp(0.4, 1.6, seg(p, 0.2, 0.5)) * (1 - ride) + 0.25 * ride)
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
        pts = surface.pts
        by = pts[(np.abs(pts[:, 1] - GY) < 0.5) & (pts[:, 0] < FANX + off + 0.3) & (pts[:, 0] > FANX + off - 1.0), 2]
        level = float(by.max()) if by.size else surface.at(FANX + off, GY, 0.6)       # above the highest water between the lens and the grain, so no crest covers it for one frame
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
    pull = sin(pi * seg(p, 0.02, 0.74)) ** 1.5                         # all ten engines: the camera is left behind for a moment
    hold(1 + 0.8 * pull, 1.0 + 3.0 * pull + 0.6 * (1 - off))
    light(scene, 0.0, -60)
    speed = lerp(14, 66, seg(p, 0, 0.7))
    slid = 200 + 14 * t + (66 - 14) * (0.5 * min(t, 1.9) ** 2 / 1.9 + max(0.0, t - 1.9))
    bob, nod, lean = heave(e)
    up = lerp(REST + 0.3, 3.0, e) + bob
    wet = 1 - e
    sea.ocean(scene, 0.45, t, wind=6, slid=slid, centre=(-20, 0), tiles=5, wake=painted(0.7 + 0.3 * e))
    craft(scene, up, lerp(1.0, 2.4, sin(pi * e)) + nod, lean, nozzle=1 - seg(p, 0.6, 0.8), flaps=26 * (1 - seg(p, 0.65, 0.85)), front=1 - off, cruise=1, spin=t, turning=1)
    sea.leave_wake(scene, slid, voxel=thick(0.42), power=0.9, gust=1.2 - 0.4 * e, tip=TIP, tail=TAIL, tall=lerp(0.85, 0.9, e), length=lerp(150, 190, e))
    if wet > 0.04:                                                     # water blown out from under the wing on both sides, and torn off the hull
        sea.leave_wake(scene, slid, voxel=thick(0.42), power=0.95 * wet, gust=0, tips=[(14, -8), (14, 8), (8, -15), (8, 15), (-6, -2.4), (-6, 2.4)], tail=-90, tall=lerp(0.35, 0.62, wet), drops=round(70000 * seg(wet, 0.04, 0.25)), name='wall', length=120)
    a = seg(p, 0.7, 1)
    pose(scene, dict(to=(lerp(-2, 10, a), 0, lerp(6.5, 8, a)), yaw=-51, tilt=lerp(3.2, 4.4, a), dist=lerp(104, 142, a) * (1 + 0.12 * pull), lens=36 * (1 - 0.17 * pull), spot=(1010, 470), slide=0))
    rush(scene, pull)


def s7_6(scene, p, t, more=0.0):
    """An island and a storm grow ahead."""
    e, storm = ease(p), ease(seg(p, 0.25, 1))
    hold(lerp(0.9, 1.3, storm), 0.9)
    bob, nod, lean = heave(1.3)
    light(scene, storm, 150)
    slid = 119 * t
    gap = exp(lerp(log(7200), log(1150), e))
    sea.ocean(scene, lerp(0.5, 1.1, storm), t, wind=8, slid=slid, centre=(-20, 0), tiles=5, foam=0.05 * storm, wake=painted(), haze=lerp(11000, 5200, storm))
    craft(scene, FLY + bob, 0.6 + nod, lean, cruise=1, spin=t)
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
    """Nose too high, a stall to the left, a dive into the sea ahead of the camera. It stops right in front of the lens and floats there."""
    f, n = round(t * FPS), SHOTS['8.3'][1]
    light(scene, 0.75, -60)
    hit = 2.2
    path = ([(-2.2, 13), (-1.35, 19), (-0.6, 13.0), (0, 6.2), (0.3, 3.0), (0.75, -0.8), (1.25, -3.8), (2.0, -1.5), (2.8, -2.9), (3.6, REST - 0.2), (4.6, REST - 0.5)],
            [(-2.2, 14), (-1.5, 16), (-0.6, -1), (0, -12), (0.3, -14.5), (0.75, -8.5), (1.25, -1.5), (2.0, 2.6), (2.8, -1.0), (3.6, 0.2), (4.6, -0.6)],
            [(-2.2, 1), (-1.2, 6), (0, 17), (0.6, 13), (1.35, -6), (2.2, 4), (3.0, 0), (3.8, 1.8)])
    crash(scene, f, n, hit, 2.7, [(-3, 68), (hit, 60)], path, (0.35, 2.0), (18, 8.5, 2.5), 27, (1060, 455), 1.25, 1.1, 5)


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
    at_sea(scene, p, t, t * 4)


def at_sea(scene, p, t, turn):
    """One fixed view. p picks the wave height, from flat to 4 m. turn: where the craft is in its rocking, one round per loop."""
    height = lerp(0.3, 4.0, p)
    w = p
    light(scene, 0.85 * w, -80)
    slid = 55 * t
    surface = sea.ocean(scene, height, t, wind=14, chop=1.2, slid=slid, foam=0.16 * w, centre=(0, 0), tiles=5, wake=painted(1 - 0.4 * w), meet=(12, 0.5, 27.5), past=(np.sort(t - BACK), np.sort(t - BACK) * 55, PLACES))
    crest = float(np.percentile(surface.pts[:, 2], 99.6))
    up = lerp(FLY, crest - 2.2, seg(w, 0.2, 0.6))
    root, _ = craft(scene, up, 0.8 + 1.1 * w * sin(turn), 0.9 * w * cos(turn), cruise=1, spin=t)
    for s in (-1, 1):
        sea.cushion(root, s, lerp(1, 0.75, w), -up, torn=w, slid=slid)
    sea.leave_wake(scene, slid, level=0.3 * w, voxel=thick(0.42), gust=1 + 0.5 * w, tip=TIP, tail=TAIL)
    if w > 0.4:
        slams(scene, t, lambda q: 55 * np.asarray(q), surface, np.sort(t - BACK), up, lambda q: seg(w, 0.4, 0.7))
    crew(root, [(16, 0)])
    pose(scene, dict(to=(4, 0, 6), yaw=24, tilt=4, dist=124, lens=34, spot=(980, 500), slide=0))


SPIN = 30                                                              # pictures in one full turn


def cruising(scene, t=2.0):
    """The craft in level flight over a light sea, always at the same moment, so only the camera changes."""
    light(scene, 0.0, -104)
    slid = 60 * t
    sea.ocean(scene, 0.4, t, wind=5, slid=slid, centre=(0, 0), tiles=5, wake=painted())
    craft(scene, FLY, 0.6, cruise=1, spin=t)
    sea.leave_wake(scene, slid, voxel=thick(0.42), tip=TIP, tail=TAIL, power=0.62, gust=0.35, tall=0.72, length=108)


def s11_s(scene, p, t, more=0.0):
    """Drag to turn: one full turn around the craft."""
    cruising(scene)
    pose(scene, dict(to=(0, 0, 8.5), yaw=27 + 360 / SPIN * round(t * FPS), tilt=9, dist=190, lens=43, spot=(1000, 470), slide=0))


# in the order of the list on the page: what to look at, from where, and how close
PARTS = [('hull', (2, 0, 6), 18, 4, 185, 43), ('wings', (8, 0, 5), 40, 36, 108, 43), ('flaps', (0, -9, 5), -46, 26, 58, 43), ('floats', (6, -18.4, 3.4), 24, 7, 46, 43),
         ('front', (32, -7.6, 9.5), 50, 9, 38, 43), ('nozzles', (32, -7.6, 9.5), -40, 9, 38, 43), ('cruise', (-31, 0, 14.6), 34, 6, 38, 43), ('fin', (-36, 0, 13), 10, 3, 68, 43),
         ('rudder', (-39, 0, 9.5), -32, 5, 50, 43), ('stab', (-40, 0, 21), -48, 24, 80, 43), ('elevators', (-43, -6, 21.5), -62, 18, 48, 43)]


def s11_p(scene, p, t, more=0.0):
    """One close-up for each part."""
    cruising(scene)
    _, to, yaw, tilt, dist, lens = PARTS[round(t * FPS)]
    pose(scene, dict(to=to, yaw=yaw, tilt=tilt, dist=dist, lens=lens, spot=(1000, 470), slide=0))


WAVE, HEIGHTS = 36, 5                                                  # 30 frames of loop and 6 to fade over its start, for each wave height


def s11_w(scene, p, t, more=0.0):
    """Raise the sea: the view of 11.c at five wave heights, each with its own idle loop."""
    f = round(t * FPS)
    at_sea(scene, min(HEIGHTS - 1, f // WAVE) / (HEIGHTS - 1), 2.0 + (f % WAVE) / FPS, 2 * pi * (f % WAVE) / 30)


def spray_test(scene, p, t, more=0.0):
    """The spray at speed from the side and above, to judge how it moves."""
    light(scene, 0.0, -60)
    slid = 60 * t
    sea.ocean(scene, 0.45, t, wind=6, slid=slid, centre=(-40, 0), tiles=5, wake=painted())
    craft(scene, 0.4, 0.6, cruise=1, spin=t)
    sea.leave_wake(scene, slid, voxel=thick(0.42), tip=TIP, tail=TAIL)
    pose(scene, dict(to=(-16, -6, 4), yaw=-24, tilt=15, dist=118, lens=38, spot=(860, 450), slide=0))


# shot: (function, frames of movement)
SHOTS = {'1.1': (s1_1, 55), '1.3': (s1_3, 30), '2.1': (s2_1, 30), '2.2': (s2_2, 30), **{f'6.{i + 1}': (tour(i), FRAMES6[i]) for i in range(7)},
         '7.1': (s7_1, 70), '7.2': (s7_2, 168), '7.3': (s7_3, 65), '7.4': (s7_4, 130), '7.5': (s7_5, 65), '7.6': (s7_6, 65), '8.3': (s8_3, 160),
         'rest': (rest_home, 1), 'fly': (fly_home, 1), '11.a': (s11_a, 1), '11.c': (s11_c, 90), '11.s': (s11_s, SPIN), '11.p': (s11_p, len(PARTS)), '11.w': (s11_w, WAVE * HEIGHTS), 'spray': (spray_test, 24)}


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
    sea.LAST.clear()
    p = min(1.0, f / n)
    more = max(0, f - n) / FPS
    t = f / FPS
    HAND.clear()
    on = 0.0 if name in ('1.1', '1.3', '2.2', 'rest', 'fly', '11.a', '11.c', '11.s', '11.p', '11.w', 'spray') else {'2.1': 0.8}.get(name, 1.0)
    HAND.update(t=t + (sum(FRAMES6[:int(name[2]) - 1]) / FPS if name.startswith('6.') else 0), sway=on, on=on)
    if fn.__code__.co_argcount == 4:
        fn(scene, p, t, more)
    else:
        fn(scene, p, t)
    sea.settle(scene)
    small_drops(scene)
    return flat_marks(scene)
