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


def paint(name='paint'):
    n = Nodes(name)
    rest = n.attr('rest', 'Vector')
    x, y, z = n.split(rest)
    belt = n.attr('belt')
    seams = 0.0
    for v, step in ((x, 2.3), (n.math('ADD', y, n.math('MULTIPLY', z, 0.0)), 1.85)):      # panel joints
        d = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('ADD', n.math('DIVIDE', v, step), 200.5)), 0.5))
        seams = n.math('MAXIMUM', seams, n.ramp(d, 0.0, 0.03 / step, 1.0, 0.0))
    streaks = n.noise(rest, 1.0, 6.0, (0.12, 1.4, 1.1))
    patches = n.noise(rest, 0.55, 5.0)
    dirt = n.math('MULTIPLY', n.ramp(streaks, 0.45, 0.75), n.ramp(patches, 0.35, 0.7))
    c = n.mix(patches, rgb('#c9ced0'), rgb('#dfe3e3'))
    stripe = n.math('MAXIMUM', n.band(belt, 1.15, 1.95), n.band(belt, 0.72, 0.86))
    c = n.mix(stripe, c, rgb('#4f7f9d'))
    c = n.mix(n.ramp(belt, 0.02, -0.02), c, rgb('#33424a'))
    c = n.mix(n.math('MULTIPLY', dirt, 0.42), c, rgb('#7d7d74'))
    c = n.mix(n.math('MULTIPLY', seams, 0.45), c, rgb('#4a5356'))
    rough = n.math('ADD', 0.34, n.math('MULTIPLY', n.math('ADD', dirt, streaks), 0.16))
    ripple = n.math('ADD', n.math('MULTIPLY', seams, -1.0), n.math('MULTIPLY', n.noise(rest, 1.3, 2.0), 0.35))
    n.set(Base_Color=c, Roughness=rough, Coat_Weight=0.18, Coat_Roughness=0.22, Normal=n.bump(ripple, 0.35, 0.012))
    return n.mat


def simple(name, colour, rough, metal=0.0, **kw):
    n = Nodes(name)
    if metal:
        rest = n.attr('rest', 'Vector')
        rough = n.ramp(n.noise(rest, 3.0, 5.0), 0.3, 0.7, rough * 0.75, rough * 1.3)
    n.set(Base_Color=rgb(colour), Roughness=rough, Metallic=metal, **kw)
    return n.mat


def materials():
    return {'paint': paint(), 'fin': paint('fin'), 'glass': simple('glass', '#0b1418', 0.06, Coat_Weight=0.6), 'frame': simple('frame', '#aeb6b8', 0.45),
            'duct': simple('duct', '#252b2e', 0.55), 'lip': simple('lip', '#b9bfc1', 0.28, 0.9), 'metal': simple('metal', '#8f979b', 0.26, 1.0),
            'heat': simple('heat', '#6e625a', 0.42, 0.95), 'radome': simple('radome', '#e4e5e0', 0.5), 'dark': simple('dark', '#2c3336', 0.5)}


# ---------------------------------------------------------------- objects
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
    belt = me.attributes.new('belt', 'FLOAT', 'POINT')                 # metres above the chine, hull only
    belt.data.foreach_set('value', [v[2] - shape.chine(shape.LENGTH / 2 - v[0]) if name == 'hull' else 9.0 for v in m.v])
    me.validate()
    ob = bpy.data.objects.new(name, me)
    ob.location = o
    if m.axis:
        ob['axis'] = m.axis
    group.objects.link(ob)
    return ob


def km(covers=True):
    """Build the craft. Returns its parts by name, all under one empty called KM."""
    group = bpy.data.collections.new('KM')
    bpy.context.scene.collection.children.link(group)
    mats = materials()
    root = bpy.data.objects.new('KM', None)
    group.objects.link(root)
    obs = {}
    for name, m in shape.parts().items():
        if 'cover' in name and not covers:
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
