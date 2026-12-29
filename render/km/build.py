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
    corner = n.math('ADD', n.math('ABSOLUTE', n.math('ADD', u, 1.10)), n.math('ABSOLUTE', v))
    zero = n.math('MULTIPLY', n.math('SUBTRACT', box(-2.05, -0.15, -0.85, 0.85), box(-1.32, -0.88, -0.50, 0.50)), n.ramp(corner, 1.52, 1.55, 1.0, 0.0))
    slope = n.math('SUBTRACT', v, n.math('MULTIPLY', n.math('SUBTRACT', u, 0.12), 1.05))       # the slanted left side of the 4
    wedge = n.math('MULTIPLY', box(0.12, 1.2, -0.50, 0.85), n.ramp(slope, -0.10, -0.07, 1.0, 0.0))
    hole = n.math('MULTIPLY', box(0.62, 1.02, -0.06, 0.45), n.ramp(slope, -0.58, -0.55, 1.0, 0.0))
    four = n.math('MAXIMUM', n.math('SUBTRACT', wedge, hole), n.math('MAXIMUM', box(1.02, 1.72, -0.85, 0.85), box(0.12, 2.05, -0.50, -0.06)))
    return n.math('MAXIMUM', zero, four)


# small round things on the hull side, measured from the bow photograph and Mustard's film: metres aft, height, radius
PORTS = [(8.2, 3.84, 0.10), (20.35, 5.3, 0.17)]


def sheets(n, u, v, long, tall, seed):
    """Riveted metal sheets in staggered rows. Returns a random number per sheet, the distance to its edge, and its rivets."""
    row = n.math('FLOOR', n.math('DIVIDE', v, tall))
    shift = n.t.nodes.new('ShaderNodeTexWhiteNoise')
    shift.noise_dimensions = '1D'
    n.put(shift.inputs['W'], n.math('ADD', row, seed))
    uu = n.math('ADD', n.math('DIVIDE', u, long), n.math('MULTIPLY', n.math('FLOOR', n.math('MULTIPLY', shift.outputs[0], 2.0)), 0.5))     # joints line up on the frames, or halfway between
    col = n.math('FLOOR', uu)
    pick, at = n.t.nodes.new('ShaderNodeTexWhiteNoise'), n.t.nodes.new('ShaderNodeCombineXYZ')
    n.put(at.inputs[0], row)
    n.put(at.inputs[1], col)
    at.inputs[2].default_value = seed
    n.put(pick.inputs['Vector'], at.outputs[0])
    edge = lambda f, size: n.math('MULTIPLY', n.math('SUBTRACT', 0.5, n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', f), 0.5))), size)
    du, dv = edge(uu, long), edge(n.math('DIVIDE', v, tall), tall)

    def line(d, along):                                                # one row of rivet heads, 5 cm in from the joint
        a = n.math('MULTIPLY', n.math('SUBTRACT', n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('DIVIDE', along, 0.11)), 0.5)), 0.0), 0.11)
        b = n.math('SUBTRACT', d, 0.05)
        far = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', a, a), n.math('MULTIPLY', b, b)))
        return n.ramp(far, 0.008, 0.016, 1.0, 0.0)
    return pick.outputs['Value'], n.math('MINIMUM', du, dv), n.math('MAXIMUM', line(du, v), line(dv, u)), n.math('MULTIPLY', du, dv)


def paint(name='paint'):
    n = Nodes(name)
    rest = n.attr('rest', 'Vector')
    x, y, z = n.split(rest)
    aft = n.math('SUBTRACT', shape.LENGTH / 2, x)                      # metres from the nose
    facing = n.t.nodes.new('ShaderNodeTexCoord').outputs['Normal']
    top = n.ramp(n.math('ABSOLUTE', n.split(facing)[2]), 0.70, 0.72)    # sheets run up the sides and across the top
    v = n.math('ADD', n.math('MULTIPLY', z, n.math('SUBTRACT', 1.0, top)), n.math('MULTIPLY', n.math('ADD', y, 40.0), top))
    blue, red, sea = n.attr('blue'), n.attr('red'), n.attr('sea')
    one, edge, rivets, pillow = sheets(n, x, v, 3.4, 1.25, 11.0)
    two, edge2, _, _ = sheets(n, x, v, 0.95, 0.62, 47.0)               # smaller plates and hatches, only here and there
    small = n.ramp(n.math('MULTIPLY', two, one), 0.60, 0.61)
    joint = n.math('MAXIMUM', n.ramp(edge, 0.003, 0.016, 1.0, 0.0), n.math('MULTIPLY', small, n.ramp(edge2, 0.003, 0.014, 1.0, 0.0)))
    grime = n.math('MULTIPLY', n.ramp(edge, 0.0, 0.22, 1.0, 0.0), n.ramp(n.noise(rest, 2.2, 5.0), 0.40, 0.68))    # dirt gathers along the joints

    streaks = n.noise(rest, 1.0, 8.0, (0.10, 1.6, 1.8))                # grime drawn backwards by the airflow
    fine_streaks = n.noise(rest, 1.0, 6.0, (0.35, 7.0, 7.0))
    runs = n.noise(rest, 1.0, 7.0, (3.4, 3.4, 0.17))                   # rain and rust running down
    patches = n.noise(rest, 0.45, 7.0)
    blots = n.noise(rest, 1.5, 9.0)
    speck = n.noise(rest, 14.0, 6.0)
    m = n.math
    side = m('SUBTRACT', 1.0, top)
    low = n.ramp(z, 1.5, 4.6, 1.0, 0.0)                                # how close to the sea

    c = n.mix(n.ramp(patches, 0.3, 0.7), rgb('#8b8a88'), rgb('#9f9c98'))
    c = n.mix(n.ramp(one, 0.0, 1.0, 0.0, 0.40), c, rgb('#bdbab4'))      # every sheet took the paint and the weather a little differently
    c = n.mix(n.ramp(one, 0.90, 0.905, 0.0, 0.30), c, rgb('#5f6062'))   # a few were replaced
    c = n.mix(m('MULTIPLY', small, n.ramp(two, 0.80, 1.0, 0.0, 0.18)), c, rgb('#66625e'))
    c = n.mix(m('MULTIPLY', n.ramp(blots, 0.49, 0.72), m('SUBTRACT', 0.32, m('MULTIPLY', top, 0.25))), c, rgb('#64605b'))    # round blotches on a flat top read as concrete, so they stay on the sides
    c = n.mix(m('MULTIPLY', n.ramp(streaks, 0.46, 0.74), 0.50), c, rgb('#5c5853'))
    stain = m('MULTIPLY', n.ramp(n.noise(rest, 1.0, 6.0, (0.045, 1.5, 1.5)), 0.50, 0.66), n.ramp(n.noise(rest, 1.0, 6.0, (0.22, 4.5, 4.5)), 0.36, 0.62))
    c = n.mix(m('MULTIPLY', m('MULTIPLY', stain, top), 0.46), c, rgb('#4a4743'))      # long dark stains across the wing, as in the 1970s photographs
    # the tail was painted a darker grey: fin, rudder and the hull below them, but neither the stabiliser nor the engine pods
    pods = m('MULTIPLY', n.ramp(z, 9.6, 9.9), n.ramp(m('ABSOLUTE', y), 0.70, 0.80))
    grey = m('MULTIPLY', n.ramp(m('SUBTRACT', aft, m('MULTIPLY', z, 0.5)), 52.0, 63.0), m('MULTIPLY', n.ramp(z, 14.6, 14.9, 1.0, 0.0), m('SUBTRACT', 1.0, pods)))
    c = n.mix(m('MULTIPLY', grey, 0.80), c, n.mix(n.ramp(streaks, 0.35, 0.7), rgb('#4b4f54'), rgb('#5a5d61')))
    c = n.mix(m('MULTIPLY', n.ramp(fine_streaks, 0.52, 0.72), 0.30), c, rgb('#c6c2bb'))
    teal = n.mix(n.ramp(patches, 0.3, 0.7), rgb('#5a6e70'), rgb('#748889'))
    teal = n.mix(n.ramp(one, 0.0, 1.0, 0.0, 0.30), teal, rgb('#7f908f'))
    teal = n.mix(m('MULTIPLY', n.ramp(blots, 0.50, 0.72), 0.34), teal, rgb('#3c474a'))
    c = n.mix(n.ramp(sea, 0.012, -0.012), c, teal)
    worn = n.ramp(m('ADD', blots, m('MULTIPLY', m('SUBTRACT', speck, 0.5), 0.55)), 0.68, 0.72)       # stripes have flaked in places
    white = n.mix(m('MULTIPLY', n.ramp(streaks, 0.45, 0.75), 0.35), rgb('#e2dfd8'), rgb('#a8a49c'))
    keep = m('SUBTRACT', 1.0, m('MULTIPLY', worn, 0.75))
    for line, lo, ink in ((red, 0.52, '#7a3a32'), (blue, 0.66, '#3b547c')):
        c = n.mix(m('MULTIPLY', n.band(line, -1.0, 1.0, 0.06), keep), c, white)
        c = n.mix(m('MULTIPLY', n.band(line, -lo, lo, 0.06), keep), c, rgb(ink))
    if name == 'fin':
        c = n.mix(m('MULTIPLY', digits(n, x, y, z), keep), c, white)

    # where the engines blow: behind each front row, on the arms and along the hull
    near = m('MULTIPLY', n.ramp(z, 5.2, 6.2), n.ramp(z, 8.4, 9.0, 1.0, 0.0))
    soot = m('MULTIPLY', m('MULTIPLY', n.ramp(aft, 11.6, 14.4), n.ramp(aft, 14.6, 24.0, 1.0, 0.0)), m('MULTIPLY', near, n.ramp(m('ABSOLUTE', y), 2.2, 4.6)))
    if name == 'fin':
        soot = m('MULTIPLY', n.ramp(aft, 72.0, 78.5), m('MULTIPLY', n.ramp(z, 10.4, 11.4), n.ramp(z, 12.2, 13.2, 1.0, 0.0)))
    soot = m('MULTIPLY', soot, n.ramp(fine_streaks, 0.25, 0.62, 0.35, 1.0))
    c = n.mix(m('MULTIPLY', soot, 0.50), c, rgb('#2e2b28'))

    c = n.mix(m('MULTIPLY', m('MULTIPLY', n.ramp(runs, 0.52, 0.78), side), 0.46), c, rgb('#4b4640'))
    rust = m('MULTIPLY', m('MULTIPLY', n.ramp(runs, 0.58, 0.74), n.ramp(blots, 0.52, 0.66)), m('MULTIPLY', side, low))
    c = n.mix(m('MULTIPLY', rust, 0.65), c, rgb('#6b4029'))
    salt = m('MULTIPLY', m('MULTIPLY', n.ramp(n.noise(rest, 1.0, 7.0, (2.1, 2.1, 0.35)), 0.53, 0.70), n.ramp(speck, 0.35, 0.6)), low)
    c = n.mix(m('MULTIPLY', salt, 0.42), c, rgb('#c9cdca'))
    chips = m('MULTIPLY', n.ramp(m('ADD', speck, m('MULTIPLY', n.ramp(edge, 0.0, 0.12, 1.0, 0.0), 0.10)), 0.70, 0.73), n.ramp(blots, 0.50, 0.58))
    c = n.mix(chips, c, rgb('#b9babb'))
    c = n.mix(m('MULTIPLY', grime, 0.36), c, rgb('#45413c'))
    c = n.mix(m('MULTIPLY', joint, 0.52), c, rgb('#33312f'))
    c = n.mix(m('MULTIPLY', rivets, 0.30), c, rgb('#5a5753'))
    port = 0.0
    if name == 'paint':
        inside = m('MULTIPLY', n.ramp(m('ABSOLUTE', y), 2.1, 2.2), n.ramp(m('ABSOLUTE', y), 2.75, 2.8, 1.0, 0.0))
        for px, pz, pr in PORTS:
            a, b = m('SUBTRACT', aft, px), m('SUBTRACT', z, pz)
            port = m('MAXIMUM', port, m('MULTIPLY', inside, n.ramp(m('SQRT', m('ADD', m('MULTIPLY', a, a), m('MULTIPLY', b, b))), pr, pr + 0.015, 1.0, 0.0)))
        c = n.mix(port, c, rgb('#12161a'))

    dull = m('ADD', m('MULTIPLY', n.ramp(streaks, 0.45, 0.75), 0.16), m('ADD', m('MULTIPLY', n.ramp(blots, 0.45, 0.7), m('SUBTRACT', 0.14, m('MULTIPLY', top, 0.10))), m('MULTIPLY', soot, 0.25)))
    rough = m('ADD', m('ADD', n.ramp(one, 0.0, 1.0, 0.30, 0.46), dull), m('MULTIPLY', salt, 0.2))
    metal = m('MAXIMUM', m('MULTIPLY', chips, 0.9), 0.25)
    dents = n.noise(rest, 0.9, 2.0)                                    # thin sheet pulls in between its frames and never lies quite flat
    height = m('ADD', m('MULTIPLY', n.ramp(pillow, 0.0, 0.40), 0.40), m('ADD', m('MULTIPLY', dents, 1.1), m('MULTIPLY', joint, -0.45)))
    height = m('ADD', height, m('ADD', m('MULTIPLY', rivets, 0.22), m('ADD', m('MULTIPLY', speck, 0.05), m('MULTIPLY', port, -1.5))))
    n.set(Base_Color=c, Roughness=rough, Metallic=metal, Normal=n.bump(height, 0.50, 0.015))
    return n.mat


def simple(name, colour, rough, metal=0.0, **kw):
    n = Nodes(name)
    if metal:
        rest = n.attr('rest', 'Vector')
        rough = n.ramp(n.noise(rest, 3.0, 5.0), 0.3, 0.7, rough * 0.75, rough * 1.3)
    n.set(Base_Color=rgb(colour), Roughness=rough, Metallic=metal, **kw)
    return n.mat


def materials():
    return {'paint': paint(), 'rail': paint('rail'), 'fin': paint('fin'), 'glass': simple('glass', '#101d2c', 0.05, Coat_Weight=0.7), 'frame': simple('frame', '#c2c1bc', 0.45),
            'duct': simple('duct', '#3a4043', 0.42, 0.5), 'lip': simple('lip', '#bfc0be', 0.30, 0.9), 'metal': simple('metal', '#b4babd', 0.28, 0.9),
            'heat': simple('heat', '#76706b', 0.42, 0.95), 'hood': simple('hood', '#8b8783', 0.45, 0.6), 'radome': simple('radome', '#e4e5e0', 0.5), 'dark': simple('dark', '#2c3336', 0.5), 'red': simple('red', '#74161b', 0.8)}


# ---------------------------------------------------------------- objects
def marks(name):
    """How far a point is from each painted line: f(x, z, middle of its face). Parts without stripes stay far from all of them."""
    s, far = shape, lambda x, z, c: 9.0
    if name.startswith(('hull', 'rudder')):
        def under(c):                                                  # bottom of the bow, below the spray edge
            return name == 'hull' and c[0] < 17.6 and c[2] < s.chine(c[0]) + 0.01 and abs(c[1]) < s.foot(c[0])
        return {'blue': lambda x, z, c: 9.0 if under(c) else (z - s.blue_mid(x)) / s.blue_half(x),
                'red': lambda x, z, c: 9.0 if under(c) else (z - s.red_mid(x)) / s.RED_HALF,
                'sea': lambda x, z, c: z - 2.5 if under(c) else z - s.sea_line(x)}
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
        a.data.foreach_set('value', [9.0 if k == 'rail' else g(half - m.v[i][0], m.v[i][2], (half - c[0], c[1], c[2])) for f, c, k in zip(m.f, mid, m.m) for i in f])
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
