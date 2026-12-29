"""Sky, sea, spray and visible air for the realistic shots. Runs inside Blender.

Everything is worked out from the frame's time, never from the frame before it, so any
frame can be rendered alone and comes out the same every time.
"""
import random
from math import cos, exp, pi, radians, sin, sqrt

import bpy

import build
from build import Nodes, rgb

ORANGE = '#ff5a1f'


def sky(scene, elevation=16, heading=-60, cloud=0.45, strength=0.32, haze=1.4):
    """Daylight with thin cloud. `heading` turns the sun round the horizon, in degrees."""
    w = bpy.data.worlds.new('Sky')
    scene.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    new, link = t.nodes.new, t.links.new
    tex = new('ShaderNodeTexSky')
    tex.sky_type = 'MULTIPLE_SCATTERING'
    tex.sun_elevation, tex.sun_rotation = radians(elevation), radians(heading)
    tex.sun_size, tex.sun_intensity = radians(1.1), 0.35
    tex.aerosol_density = haze
    co = new('ShaderNodeTexCoord').outputs['Generated']
    sep = new('ShaderNodeSeparateXYZ')
    link(co, sep.inputs[0])

    def math(op, a, b=0.0):
        n = new('ShaderNodeMath')
        n.operation = op
        for s, v in zip(n.inputs, (a, b)):
            link(v, s) if hasattr(v, 'links') else setattr(s, 'default_value', v)
        return n.outputs[0]
    up = math('MAXIMUM', sep.outputs[2], 0.0)
    flat = new('ShaderNodeCombineXYZ')                               # project cloud onto a flat ceiling
    far = math('ADD', up, 0.10)
    link(math('DIVIDE', sep.outputs[0], far), flat.inputs[0])
    link(math('DIVIDE', sep.outputs[1], far), flat.inputs[1])
    n1 = new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value, n1.inputs['Detail'].default_value, n1.inputs['Roughness'].default_value = 0.8, 5, 0.6
    link(flat.outputs[0], n1.inputs['Vector'])
    r = new('ShaderNodeMapRange')
    r.interpolation_type = 'SMOOTHSTEP'
    link(n1.outputs[0], r.inputs[0])
    r.inputs[1].default_value, r.inputs[2].default_value = 0.68 - 0.3 * cloud, 0.86 - 0.22 * cloud
    r.inputs[4].default_value = min(1.0, 0.55 + cloud * 0.5)
    cover = math('MULTIPLY', r.outputs[0], math('MINIMUM', math('MULTIPLY', up, 14.0), 1.0))
    bw = new('ShaderNodeRGBToBW')
    link(tex.outputs[0], bw.inputs[0])
    lit = new('ShaderNodeCombineColor')
    for i, k in enumerate((1.18, 1.2, 1.24)):
        link(math('MULTIPLY', bw.outputs[0], k), lit.inputs[i])
    mix = new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    link(cover, mix.inputs[0])
    link(tex.outputs[0], mix.inputs[6])
    link(lit.outputs[0], mix.inputs[7])
    bg, out = new('ShaderNodeBackground'), new('ShaderNodeOutputWorld')
    link(mix.outputs[2], bg.inputs[0])
    bg.inputs[1].default_value = strength
    link(bg.outputs[0], out.inputs['Surface'])
    d = bpy.data.lights.new('Sun', 'SUN')                            # a lamp for clean highlights, matched to the sky's sun
    d.energy, d.angle, d.color = 2.1, radians(1.2), (1.0, 0.93, 0.83)
    o = bpy.data.objects.new('Sun', d)
    o.rotation_euler = (radians(90 - elevation), 0, radians(180 - heading))
    scene.collection.objects.link(o)


def water():
    n = Nodes('water')
    pos = n.t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    x, y, z = n.split(pos)
    foam = n.attr('foam')
    lace = n.math('MULTIPLY', n.ramp(n.noise(pos, 0.9, 5.0), 0.42, 0.62), n.ramp(n.noise(pos, 5.0, 3.0), 0.3, 0.6))
    white = n.math('MINIMUM', n.math('MULTIPLY', n.ramp(foam, 0.02, 0.5), n.math('ADD', lace, n.ramp(foam, 0.35, 0.9))), 1.0)
    deep = n.mix(n.ramp(z, -0.6, 2.6), rgb('#0b2c35'), rgb('#2c6a6c'))
    ripple = n.math('ADD', n.noise(pos, 1.1, 5.0), n.math('MULTIPLY', n.noise(pos, 6.0, 2.0, (1, 0.6, 1)), 0.22))
    n.set(Base_Color=n.mix(white, deep, rgb('#e6ecea')), Roughness=n.ramp(white, 0.0, 1.0, 0.07, 0.75), IOR=1.333,
          Normal=n.bump(ripple, 0.55, 0.16))
    return n.mat


def ocean(scene, height, seconds, wind=9.0, chop=1.0, seed=3, drift=0.0, centre=(20, 0), size=200, detail=18, foam=0.0):
    """Sea surface around the craft. `height` is the significant wave height in metres, measured, then set exactly."""
    ob = bpy.data.objects.new('Sea', bpy.data.meshes.new('Sea'))
    scene.collection.objects.link(ob)
    m = ob.modifiers.new('Ocean', 'OCEAN')
    m.geometry_mode = 'GENERATE'
    m.repeat_x = m.repeat_y = 1
    m.spatial_size, m.resolution, m.viewport_resolution = size, 10, 10
    m.wind_velocity, m.choppiness, m.random_seed, m.wave_scale = wind, 0.0, seed, 1.0
    m.wave_alignment, m.wave_direction = 0.35, radians(20)
    m.time = seconds
    ob.data.materials.append(water())

    def heights():
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = e.to_mesh()
        z = [v.co.z for v in me.vertices]
        box = [(min(c), max(c)) for c in (list(v.co.x for v in me.vertices), list(v.co.y for v in me.vertices))]
        e.to_mesh_clear()
        a = sum(z) / len(z)
        return 4 * sqrt(sum((q - a) ** 2 for q in z) / len(z)), box
    was, _ = heights()
    m.wave_scale = height / was
    m.choppiness, m.repeat_x, m.repeat_y = chop, 3, 3
    m.resolution = m.viewport_resolution = detail
    m.use_foam, m.foam_layer_name, m.foam_coverage = True, 'foam', foam
    now, box = heights()
    slide = (drift * seconds) % size                                 # the sea streams past the craft and repeats exactly
    ob.location = (centre[0] - sum(box[0]) / 2 - slide + size / 2, centre[1] - sum(box[1]) / 2, 0)
    print(f'SEA asked {height} m, got {now:.2f} m')
    bpy.ops.mesh.primitive_plane_add(size=30000, location=(0, 0, -0.35 * height - 0.05))
    bpy.context.object.data.materials.append(ob.data.materials[0])
    return ob


# ---------------------------------------------------------------- spray
def points(scene, name, pts, mat):
    """A cloud of round points. pts holds (x, y, z, radius, fade)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([p[:3] for p in pts], [], [])
    for key, k in (('size', 3), ('fade', 4)):
        a = me.attributes.new(key, 'FLOAT', 'POINT')
        a.data.foreach_set('value', [p[k] for p in pts])
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    a, b = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
    to, size, paint = g.nodes.new('GeometryNodeMeshToPoints'), g.nodes.new('GeometryNodeInputNamedAttribute'), g.nodes.new('GeometryNodeSetMaterial')
    size.data_type = 'FLOAT'
    size.inputs[0].default_value = 'size'
    paint.inputs['Material'].default_value = mat
    g.links.new(a.outputs[0], to.inputs['Mesh'])
    g.links.new(next(o for o in size.outputs if o.enabled and o.name == 'Attribute'), to.inputs['Radius'])
    g.links.new(to.outputs[0], paint.inputs['Geometry'])
    g.links.new(paint.outputs[0], b.inputs[0])
    ob.modifiers.new('Points', 'NODES').node_group = g
    return ob


def mist_material():
    m = bpy.data.materials.new('mist')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    new, link = t.nodes.new, t.links.new
    fade, face, geo, noise = new('ShaderNodeAttribute'), new('ShaderNodeLayerWeight'), new('ShaderNodeNewGeometry'), new('ShaderNodeTexNoise')
    fade.attribute_name = 'fade'
    noise.inputs['Scale'].default_value, noise.inputs['Detail'].default_value = 0.7, 4
    link(geo.outputs['Position'], noise.inputs['Vector'])

    def math(op, a, b):
        n = new('ShaderNodeMath')
        n.operation = op
        for s, v in zip(n.inputs, (a, b)):
            link(v, s) if hasattr(v, 'links') else setattr(s, 'default_value', v)
        return n.outputs[0]
    soft = math('POWER', math('SUBTRACT', 1.0, face.outputs['Facing']), 2.2)
    rag = math('MAXIMUM', math('SUBTRACT', math('MULTIPLY', noise.outputs[0], 2.6), 0.75), 0.0)
    alpha = math('MINIMUM', math('MULTIPLY', math('MULTIPLY', soft, rag), fade.outputs['Fac']), 1.0)
    d, tr, add, clear, mix, out = (new('ShaderNode' + n) for n in ('BsdfDiffuse', 'BsdfTranslucent', 'MixShader', 'BsdfTransparent', 'MixShader', 'OutputMaterial'))
    d.inputs[0].default_value = tr.inputs[0].default_value = (0.92, 0.95, 0.96, 1)
    link(d.outputs[0], add.inputs[1])
    link(tr.outputs[0], add.inputs[2])
    link(alpha, mix.inputs[0])
    link(clear.outputs[0], mix.inputs[1])
    link(add.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs['Surface'])
    return m


def plume(at, seconds, seed, speed=90.0, count=240, life=1.5, rise=5.0, width=1.0, power=1.0, drops=14000):
    """Spray thrown off a point that skims the water and trails behind the craft."""
    r = random.Random(seed)
    puffs, beads = [], []
    for i in range(count + drops):
        bead = i >= count
        age = ((r.random() + seconds / life) % 1.0)
        a = age * life * (0.45 if bead else 1.0)
        side, lift, spin = r.gauss(0, 1), abs(r.gauss(0, 1)), r.random()
        x = at[0] - speed * a * (0.55 + 0.45 * spin) + r.gauss(0, 0.4)
        y = at[1] + side * width * (0.25 + 2.3 * sqrt(a))
        z = at[2] + power * (lift * rise * (1 - exp(-3.2 * a)) - (4.9 * a * a if bead else 1.1 * a * a)) + 0.15
        if z < 0.02:
            continue
        if bead:
            beads.append((x, y, z, 0.006 + 0.026 * r.random() ** 3, 1.0))
        else:
            size = (0.5 + 3.1 * sqrt(a)) * (0.5 + 0.9 * r.random())
            fade = power * 0.55 * min(1, age * 10) * (1 - age) ** 1.3
            if fade > 0.03:                                            # too faint to see, but light would still have to pass through it
                puffs.append((x, y, max(z, size * 0.3), size, fade))
    return puffs, beads


def burst(at, age, seed, count=170, drops=40000, speed=13.0, forward=-12.0, spread=1.0):
    """Water thrown up when the hull strikes a crest. `age` is seconds since it struck."""
    r = random.Random(seed)
    puffs, beads = [], []
    if age <= 0:
        return puffs, beads
    for i in range(count + drops):
        bead = i >= count
        turn, up = r.uniform(-1, 1) * 1.25, 0.35 + 0.65 * r.random()
        v = speed * (0.35 + 0.65 * r.random()) * (1.0 if bead else 0.8)
        drag = (1 - exp(-1.1 * age)) / 1.1
        x = at[0] + (v * cos(turn) * 0.45 + forward) * drag + r.gauss(0, 0.6)
        y = at[1] + v * sin(turn) * spread * drag + r.gauss(0, 0.5)
        z = at[2] + v * up * drag - 4.9 * age * age * (1 if bead else 0.55)
        if z < 0.05:
            continue
        if bead:
            beads.append((x, y, z, 0.008 + 0.045 * r.random() ** 4, 1.0))
        else:
            size = (0.5 + 2.6 * sqrt(age)) * (0.4 + 1.1 * r.random())
            puffs.append((x, y, z, size, 0.62 * exp(-1.1 * age)))
    return puffs, beads


def spray(scene, sources):
    puffs, beads = [], []
    for p, b in sources:
        puffs += p
        beads += b
    if puffs:
        points(scene, 'Mist', puffs, mist_material()).visible_shadow = False      # shadows through mist cost most of the frame
    if beads:
        points(scene, 'Drops', beads, Nodes('drops').set(Base_Color=(0.9, 0.95, 0.96, 1), Roughness=0.15).mat)


# ---------------------------------------------------------------- visible air
def cushion(parent, side, strength=1.0, sea=0.0):
    """Pressed air between wing and water, drawn in the accent colour. `sea` is the water level in craft axes."""
    import shape
    n = Nodes('air')
    n.t.nodes.remove(n.bsdf)
    new, link = n.t.nodes.new, n.t.links.new
    face = new('ShaderNodeLayerWeight')
    face.inputs[0].default_value = 0.35
    glow, clear, mix = new('ShaderNodeEmission'), new('ShaderNodeBsdfTransparent'), new('ShaderNodeMixShader')
    glow.inputs[0].default_value = rgb(ORANGE)
    glow.inputs[1].default_value = 1.6
    along = n.split(new('ShaderNodeNewGeometry').outputs['Position'])[0]
    front, back = shape.LENGTH / 2 - 29.4 - shape.WING_BACK, shape.LENGTH / 2 - 46.4 - shape.WING_BACK     # fades out towards both ends, so it is not a box
    strength = n.math('MULTIPLY', strength, n.math('MULTIPLY', n.ramp(along, back, back + 4), n.ramp(along, front, front - 6)))
    link(n.math('MULTIPLY', n.math('ADD', n.math('MULTIPLY', face.outputs['Facing'], 0.10), n.ramp(n.split(new('ShaderNodeNewGeometry').outputs['Position'])[2], 0.0, 5.5, 0.24, 0.02)), strength), mix.inputs[0])
    link(clear.outputs[0], mix.inputs[1])
    link(glow.outputs[0], mix.inputs[2])
    link(mix.outputs[0], next(x for x in n.t.nodes if x.type == 'OUTPUT_MATERIAL').inputs['Surface'])
    rings = []
    for x in shape.spread(29.4 + shape.WING_BACK, 46.4 + shape.WING_BACK, 14):
        ring = []
        for y in shape.spread(3.0, 17.9, 10):
            ring.append((shape.LENGTH / 2 - x, side * y, shape.wing_point(y, x, False) - 0.06))
        ring += [(shape.LENGTH / 2 - x, side * y, sea + 0.12) for y in reversed(shape.spread(3.0, 17.9, 10))]
        rings.append(ring)
    m = shape.Mesh()
    m.loft(rings, 'air')
    ob = build.add('Cushion', m, {'air': n.mat}, scene_group())
    ob.parent = parent
    ob.visible_shadow = False
    return ob


def scene_group():
    return bpy.context.scene.collection


def smooth(p, steps=10):
    """A rounded path through the given points (Catmull-Rom)."""
    q = [p[0], *p, p[-1]]
    out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * f + (g - e) * t + (2 * e - 5 * f + 4 * g - h) * t * t + (3 * f - e - 3 * g + h) * t ** 3) for e, f, g, h in zip(a, b, c, d)))
    return out + [p[-1]]


def streams(parent, paths, seconds, radius=0.05, dash=2.4, speed=20.0, strength=2.2):
    """Bright dashes sliding along given paths to show which way the air goes."""
    n = Nodes('flow')
    n.set(Base_Color=(0, 0, 0, 1), Emission_Color=rgb('#ffd9c4'), Emission_Strength=strength)
    for k, path in enumerate(paths):
        path = smooth(path)
        far = [0.0]
        for a, b in zip(path, path[1:]):
            far.append(far[-1] + sqrt(sum((q - p) ** 2 for p, q in zip(a, b))))

        def at(d):
            d = max(0.0, min(far[-1], d))
            i = next(i for i in range(len(far) - 1) if d <= far[i + 1] + 1e-9)
            t = (d - far[i]) / max(1e-9, far[i + 1] - far[i])
            return [p + (q - p) * t for p, q in zip(path[i], path[i + 1])]
        off = (seconds * speed + k * 1.37) % (2 * dash)
        cu = bpy.data.curves.new('Flow', 'CURVE')
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution = '3D', radius, 2
        d = off - 2 * dash
        while d < far[-1]:
            a, b = max(d, 0), min(d + dash, far[-1])
            if b - a > 0.1:
                s = cu.splines.new('POLY')
                s.points.add(7)
                for i, p in enumerate(s.points):
                    p.co = (*at(a + (b - a) * i / 7), 1)
                    p.radius = sin(pi * (i + 0.6) / 8.2)
            d += 2 * dash
        cu.materials.append(n.mat)
        ob = bpy.data.objects.new('Flow', cu)
        ob.parent = parent
        ob.visible_shadow = False
        bpy.context.scene.collection.objects.link(ob)
