"""Turns shape.py into Blender objects with materials. Runs inside Blender on the render machine."""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
import shape  # noqa: E402


# ---------------------------------------------------------------- materials
class Nodes:
    """Small helper so a shader reads like arithmetic."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.t = self.mat.node_tree
        self.t.nodes.clear()
        out = self.t.nodes.new('ShaderNodeOutputMaterial')
        self.bsdf = self.t.nodes.new('ShaderNodeBsdfPrincipled')
        self.t.links.new(self.bsdf.outputs[0], out.inputs['Surface'])

    def put(self, socket, v):
        if hasattr(v, 'links'):
            self.t.links.new(v, socket)
        else:
            socket.default_value = v

    def set(self, **kw):
        for k, v in kw.items():
            self.put(self.bsdf.inputs[k.replace('_', ' ')], v)
        return self

    def math(self, op, a, b=0.0, c=None):
        n = self.t.nodes.new('ShaderNodeMath')
        n.operation = op
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        if c is not None:
            self.put(n.inputs[2], c)
        return n.outputs[0]

    def attr(self, name, out='Fac'):
        n = self.t.nodes.new('ShaderNodeAttribute')
        n.attribute_name = name
        return n.outputs[out]

    def split(self, vec):
        n = self.t.nodes.new('ShaderNodeSeparateXYZ')
        self.put(n.inputs[0], vec)
        return n.outputs

    def noise(self, vec, scale, detail=4.0, stretch=(1, 1, 1)):
        m = self.t.nodes.new('ShaderNodeMapping')
        m.inputs['Scale'].default_value = stretch
        self.put(m.inputs['Vector'], vec)
        n = self.t.nodes.new('ShaderNodeTexNoise')
        self.put(n.inputs['Vector'], m.outputs[0])
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        return n.outputs[0]

    def ramp(self, v, a, b, x=0.0, y=1.0):
        n = self.t.nodes.new('ShaderNodeMapRange')
        for s, w in zip(n.inputs, (v, a, b, x, y)):
            self.put(s, w)
        return n.outputs[0]

    def mix(self, f, a, b):
        n = self.t.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        self.put(n.inputs[0], f)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def band(self, v, lo, hi, soft=0.012):
        return self.math('MULTIPLY', self.ramp(v, lo - soft, lo + soft), self.ramp(v, hi - soft, hi + soft, 1.0, 0.0))

    def bump(self, h, strength, distance):
        n = self.t.nodes.new('ShaderNodeBump')
        n.inputs['Strength'].default_value = strength
        n.inputs['Distance'].default_value = distance
        self.put(n.inputs['Height'], h)
        return n.outputs[0]


def rgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def digits(n, x, y, z):
    """The number 04 on both sides of the fin, built from plain boxes. Reads the right way round on each side."""
    u = n.math('MULTIPLY', n.math('SUBTRACT', x, shape.LENGTH / 2 - 74.0), n.math('SUBTRACT', 0.0, n.math('SIGN', y)))
    v = n.math('SUBTRACT', z, 8.25)
    box = lambda a, b, c, d: n.math('MULTIPLY', n.band(u, a, b, 0.02), n.band(v, c, d, 0.02))
    zero = n.math('SUBTRACT', box(-2.05, -0.15, -0.85, 0.85), box(-1.42, -0.78, -0.36, 0.36))
    four = n.math('MAXIMUM', box(1.14, 1.78, -0.85, 0.85), n.math('MAXIMUM', box(0.15, 2.05, -0.48, -0.02), box(0.15, 0.74, -0.2, 0.85)))
    return n.math('MAXIMUM', zero, four)


def paint(name='paint'):
    n = Nodes(name)
    rest = n.attr('rest', 'Vector')
    x, y, z = n.split(rest)
    blue, red, sea = n.attr('blue'), n.attr('red'), n.attr('sea')
    seams = 0.0
    for v, step in ((x, 2.3), (z, 1.7)):                                # panel joints
        d = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('ADD', n.math('DIVIDE', v, step), 200.37)), 0.5))
        seams = n.math('MAXIMUM', seams, n.ramp(d, 0.0, 0.02 / step, 1.0, 0.0))
    streaks = n.noise(rest, 1.0, 7.0, (0.10, 1.3, 1.6))                # grime drawn backwards by the airflow
    runs = n.noise(rest, 1.0, 6.0, (2.6, 2.6, 0.16))                   # rain and rust running down
    patches = n.noise(rest, 0.45, 6.0)
    fine = n.noise(rest, 6.0, 5.0)
    c = n.mix(n.ramp(patches, 0.3, 0.7), rgb('#a09f9e'), rgb('#b0aeac'))
    c = n.mix(n.math('MULTIPLY', n.ramp(streaks, 0.45, 0.75), 0.38), c, rgb('#8a8783'))
    c = n.mix(n.math('MULTIPLY', n.ramp(fine, 0.5, 0.8), 0.18), c, rgb('#cbc8c2'))
    teal = n.mix(n.ramp(patches, 0.3, 0.7), rgb('#526f71'), rgb('#668383'))
    c = n.mix(n.ramp(sea, 0.012, -0.012), c, teal)
    white = rgb('#e6e4de')
    c = n.mix(n.band(red, -1.0, 1.0, 0.06), c, white)
    c = n.mix(n.band(red, -0.52, 0.52, 0.06), c, rgb('#8c463c'))
    c = n.mix(n.band(blue, -1.0, 1.0, 0.05), c, white)
    c = n.mix(n.band(blue, -0.66, 0.66, 0.05), c, rgb('#3d5b8c'))
    if name == 'fin':
        c = n.mix(digits(n, x, y, z), c, white)
    c = n.mix(n.math('MULTIPLY', n.ramp(runs, 0.55, 0.82), 0.26), c, rgb('#655f58'))
    c = n.mix(n.math('MULTIPLY', seams, 0.24), c, rgb('#4a4a48'))
    dirt = n.math('MULTIPLY', n.ramp(streaks, 0.45, 0.75), n.ramp(patches, 0.35, 0.7))
    rough = n.math('ADD', 0.30, n.math('MULTIPLY', n.math('ADD', dirt, runs), 0.18))
    ripple = n.math('ADD', n.math('MULTIPLY', seams, -1.0), n.math('MULTIPLY', n.noise(rest, 1.3, 2.0), 0.4))
    n.set(Base_Color=c, Roughness=rough, Metallic=0.35, Normal=n.bump(ripple, 0.4, 0.014))
    return n.mat


def simple(name, colour, rough, metal=0.0, **kw):
    n = Nodes(name)
    if metal:
        rest = n.attr('rest', 'Vector')
        rough = n.ramp(n.noise(rest, 3.0, 5.0), 0.3, 0.7, rough * 0.75, rough * 1.3)
    n.set(Base_Color=rgb(colour), Roughness=rough, Metallic=metal, **kw)
    return n.mat


def materials():
    return {'paint': paint(), 'fin': paint('fin'), 'glass': simple('glass', '#101d2c', 0.05, Coat_Weight=0.7), 'frame': simple('frame', '#c2c1bc', 0.45),
            'duct': simple('duct', '#4c5356', 0.42, 0.5), 'lip': simple('lip', '#bfc0be', 0.30, 0.9), 'metal': simple('metal', '#b4babd', 0.28, 0.9),
            'heat': simple('heat', '#76706b', 0.42, 0.95), 'hood': simple('hood', '#8b8783', 0.45, 0.6), 'radome': simple('radome', '#e4e5e0', 0.5), 'dark': simple('dark', '#2c3336', 0.5), 'red': simple('red', '#a3222b', 0.7)}


# ---------------------------------------------------------------- objects
def marks(name):
    """How far a point is from each painted line: f(x, z, middle of its face). Parts without stripes stay far from all of them."""
    s, far = shape, lambda x, z, c: 9.0
    if name.startswith(('hull', 'rudder')):
        def under(c):                                                  # bottom of the bow, below the spray edge
            return name == 'hull' and c[0] < 17.6 and c[2] < s.chine(c[0]) + 0.01 and abs(c[1]) < s.foot(c[0])

        def ledge(c):                                                  # spray rails and fairings stand proud of the side
            return name == 'hull' and c[0] < 53 and abs(c[1]) > s.foot(c[0]) + 0.05 and abs(c[1]) > s.half(c[0]) - 0.02 or (name == 'hull' and c[0] < 5 and abs(c[2] - s.chine(c[0])) < 0.09)
        plain = lambda c: under(c) or ledge(c)
        return {'blue': lambda x, z, c: 9.0 if plain(c) else (z - s.blue_mid(x)) / s.blue_half(x),
                'red': lambda x, z, c: 9.0 if plain(c) else (z - s.red_mid(x)) / s.RED_HALF,
                'sea': lambda x, z, c: z - 2.5 if under(c) else (9.0 if c[0] < 15 else z - 3.0) if ledge(c) else z - s.sea_line(x)}
    if name.startswith('float'):
        return {'blue': far, 'red': lambda x, z, c: (z - s.float_red(x)) / 0.13, 'sea': lambda x, z, c: z - s.float_red(x) + 0.13}
    return {'blue': far, 'red': far, 'sea': far}


def add(name, m, mats, group):
    o = Vector(m.pivot or (0, 0, 0))
    me = bpy.data.meshes.new(name)
    me.from_pydata([Vector(v) - o for v in m.v], [], m.f)
    used = list(dict.fromkeys(m.m))
    for u in used:
        me.materials.append(mats[u])
    me.polygons.foreach_set('material_index', [used.index(u) for u in m.m])
    me.polygons.foreach_set('use_smooth', [True] * len(m.f))
    me.set_sharp_from_angle(angle=0.7)
    for e in me.edges:
        if frozenset(e.vertices) in m.sharp:
            e.use_edge_sharp = True
    rest = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')          # paint sticks to parts when they move
    rest.data.foreach_set('vector', [c for v in m.v for c in v])
    if me.validate():
        print('REPAIRED', name)
    half = shape.LENGTH / 2
    mid = [[sum(m.v[i][k] for i in f) / len(f) for k in range(3)] for f in m.f]
    for key, g in marks(name).items():                                 # stripes: distance from each line, in half widths, per face corner so they can stop at an edge
        a = me.attributes.new(key, 'FLOAT', 'CORNER')
        a.data.foreach_set('value', [g(half - m.v[i][0], m.v[i][2], (half - c[0], c[1], c[2])) for f, c in zip(m.f, mid) for i in f])
    ob = bpy.data.objects.new(name, me)
    ob.location = o
    if m.axis:
        ob['axis'] = m.axis
    group.objects.link(ob)
    return ob


def km(covers=True, form='tail', harbour=False):
    """Build the craft. Returns its parts by name, all under one empty called KM.
    covers: spray deflectors. form: cruise engines on the 'tail' or on the 'mast'. harbour: red covers in the front intakes."""
    group = bpy.data.collections.new('KM')
    bpy.context.scene.collection.children.link(group)
    mats = materials()
    root = bpy.data.objects.new('KM', None)
    group.objects.link(root)
    obs = {}
    for name, m in shape.parts(form).items():
        if ('cover' in name and not covers) or ('plug' in name and not harbour):
            continue
        obs[name] = add(name, m, mats, group)
        obs[name].parent = root
    return root, obs


def turn(ob, radians):
    """Swing a moving part (flap, rudder, elevator, nozzle, fan) about its own hinge."""
    ob.rotation_mode = 'AXIS_ANGLE'
    ob.rotation_axis_angle = (radians, *ob['axis'])


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene
