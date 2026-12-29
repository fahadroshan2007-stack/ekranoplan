"""Sky, sea, spray and visible air for the realistic shots. Runs inside Blender.

Everything is worked out from the frame's time, never from the frame before it, so any
frame can be rendered alone and comes out the same every time.
"""
import os
import random
import tempfile
from math import cos, exp, pi, radians, sin, sqrt
from pathlib import Path

import bpy
import numpy as np

import build
import wake as trails
from build import Nodes, rgb

ORANGE = '#ff5a1f'


SKIES = Path(os.environ.get('SKIES', Path(__file__).parent.parent / 'build' / 'skies'))
WHITE = 2.0                                                         # how bright a white sheet lying flat comes out, before exposure
_sun = {}


def measure(img):
    """Find the sun in a photographed sky, and how much light it and the rest of the sky give."""
    if img.name in _sun:
        return _sun[img.name]
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[h // 2:, :, :3]                          # upper half only, the bottom row comes first
    lum = a.mean(2)
    row, col = np.unravel_index(int(lum.argmax()), lum.shape)
    up, turn = (row + 0.5) / h * pi, (0.5 - (col + 0.5) / w) * 2 * pi     # Blender reads the picture right to left
    cap = float(np.percentile(lum[::8, ::8], 99.0)) * 1.6           # anything brighter than the brightest cloud is sun
    cell = (pi / h) * (2 * pi / w) * np.cos((np.arange(h // 2) + 0.5) / h * pi)
    over = np.maximum(a - cap, 0)
    lamp = np.array([(over[:, :, c].sum(1) * cell).sum() for c in range(3)])
    rise = np.sin((np.arange(h // 2) + 0.5) / h * pi)
    soft = float(((np.minimum(a, cap).mean(2)).sum(1) * cell * rise).sum())
    out = {'up': up, 'turn': turn, 'cap': cap, 'lamp': [float(v) for v in lamp], 'soft': soft}
    print('SKY', img.name, {k: v if isinstance(v, list) else round(v, 3) for k, v in out.items()})
    _sun[img.name] = out
    return out


def look_up(t, img, turn, cap, gain, vector):
    """Nodes that read the sky photograph in a direction, without the sun disc."""
    new, link = t.nodes.new, t.links.new
    m, env, low, up = new('ShaderNodeMapping'), new('ShaderNodeTexEnvironment'), new('ShaderNodeVectorMath'), new('ShaderNodeVectorMath')
    m.inputs['Rotation'].default_value = (0, 0, turn)
    env.image, env.interpolation = img, 'Cubic'
    low.operation, up.operation = 'MINIMUM', 'SCALE'
    low.inputs[1].default_value = (cap, cap, cap)
    up.inputs['Scale'].default_value = gain
    link(vector, m.inputs['Vector'])
    link(m.outputs[0], env.inputs['Vector'])
    link(env.outputs[0], low.inputs[0])
    link(low.outputs[0], up.inputs[0])
    return up.outputs[0]


CLEAR, STORM = 'kloofendal_48d_partly_cloudy_puresky', 'overcast_soil_puresky'
_layers = []


def sky(scene, name=CLEAR, heading=-60, sun=None, storm=0.0):
    """A photographed sky. `heading` is where the sun stands, in degrees from the bow towards port. `sun` overrides its share of the light.
    `storm` from 0 to 1 blends the overcast sky over it."""
    _layers.clear()
    parts = [(name, 1 - storm, sun)] + ([(STORM, storm, 0.8)] if storm else [])
    for pic, share, extra in parts:
        if share <= 0:
            continue
        img = bpy.data.images.load(str(SKIES / f'{pic}.hdr'), check_existing=True)
        k = measure(img)
        lamp = np.array(k['lamp'])
        power = float(lamp.mean())
        if extra is not None:                                        # an overcast sky still needs a little direction
            power, lamp = extra * k['soft'], np.array([1.0, 0.95, 0.88])
        gain = share * WHITE * pi / (k['soft'] + power * sin(k['up']))
        _layers.append((img.name, k['turn'] - radians(heading), k['cap'], gain))
        d = bpy.data.lights.new('Sun', 'SUN')                        # a lamp in the exact place of the photographed sun, for clean shadows
        d.energy, d.angle, d.color = power * gain, radians(0.6 if extra is None else 12), tuple(float(v) for v in lamp / lamp.max())
        o = bpy.data.objects.new('Sun', d)
        o.rotation_euler = (pi / 2 - k['up'], 0, radians(heading) + pi / 2)
        scene.collection.objects.link(o)
    w = bpy.data.worlds.new('Sky')
    scene.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    bg, out = t.nodes.new('ShaderNodeBackground'), t.nodes.new('ShaderNodeOutputWorld')
    t.links.new(sky_colour(t, t.nodes.new('ShaderNodeTexCoord').outputs['Generated']), bg.inputs[0])
    t.links.new(bg.outputs[0], out.inputs['Surface'])


def sky_colour(t, vector):
    """The colour of the sky, all its layers together, in a direction."""
    total = None
    for pic, turn, cap, gain in _layers:
        c = look_up(t, bpy.data.images[pic], turn, cap, gain, vector)
        if total is not None:
            add = t.nodes.new('ShaderNodeVectorMath')
            t.links.new(total, add.inputs[0])
            t.links.new(c, add.inputs[1])
            c = add.outputs[0]
        total = c
    return total


def facets(n, own, near, waves):
    """Far away, waves are smaller than a pixel. Tilting the surface at random there keeps the sea dark and textured up to the horizon."""
    t = n.t
    tex, less, tilt, sum_, unit, mix = (t.nodes.new('ShaderNode' + k) for k in ('TexNoise', 'VectorMath', 'VectorMath', 'VectorMath', 'VectorMath', 'Mix'))
    tex.inputs['Scale'].default_value, tex.inputs['Detail'].default_value = 0.9, 6
    size = t.nodes.new('ShaderNodeMapping')                           # crests are longer than they are wide
    size.inputs['Scale'].default_value = (1.0, 0.45, 1.0)
    n.put(size.inputs['Vector'], own)
    n.put(tex.inputs['Vector'], size.outputs[0])
    less.operation, tilt.operation, sum_.operation, unit.operation = 'SUBTRACT', 'MULTIPLY', 'ADD', 'NORMALIZE'
    n.put(less.inputs[0], tex.outputs['Color'])
    less.inputs[1].default_value = (0.5, 0.5, 0.5)
    wide, both, half = t.nodes.new('ShaderNodeTexNoise'), t.nodes.new('ShaderNodeVectorMath'), t.nodes.new('ShaderNodeVectorMath')
    wide.inputs['Scale'].default_value, wide.inputs['Detail'].default_value, wide.inputs['Roughness'].default_value = 0.055, 5, 0.7      # and wide swells that are still bigger than a pixel out there
    n.put(wide.inputs['Vector'], size.outputs[0])
    half.operation, half.inputs[1].default_value = 'SUBTRACT', (0.5, 0.5, 0.5)
    n.put(half.inputs[0], wide.outputs['Color'])
    n.put(both.inputs[0], less.outputs[0])
    n.put(both.inputs[1], half.outputs[0])
    n.put(tilt.inputs[0], both.outputs[0])
    tilt.inputs[1].default_value = (1.3, 0.8, 0.0)
    n.put(sum_.inputs[0], tilt.outputs[0])
    sum_.inputs[1].default_value = (0, 0, 1)
    n.put(unit.inputs[0], sum_.outputs[0])
    mix.data_type = 'VECTOR'
    x, y, _ = n.split(t.nodes.new('ShaderNodeNewGeometry').outputs['Position'])     # fully in place before the modelled waves end, so no line shows
    dx, dy = n.math('SUBTRACT', x, waves[0]), n.math('SUBTRACT', y, waves[1])
    away = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', dx, dx), n.math('MULTIPLY', dy, dy)))
    n.put(mix.inputs[0], n.math('MAXIMUM', n.ramp(away, waves[2] * 0.15, waves[2] * 0.95), n.ramp(t.nodes.new('ShaderNodeLightPath').outputs['Ray Length'], 450.0, 1500.0)))
    n.put(mix.inputs[4], near)
    n.put(mix.inputs[5], unit.outputs[0])
    return mix.outputs[1]


def water(scene, flow=0.0, wake=None, level=0.0, crests=False, waves=(0, 0, 300), haze=11000.0):
    """`flow` is how far the water has slid back. `wake` lists painted trails: (x, y, width, growth per metre, strength)."""
    n = Nodes('water')
    geo = n.t.nodes.new('ShaderNodeNewGeometry')
    pos = geo.outputs['Position']
    x, y, z = n.split(pos)
    join = n.t.nodes.new('ShaderNodeCombineXYZ')
    n.put(join.inputs[0], n.math('ADD', x, flow))                    # ripples and foam travel with the water
    n.put(join.inputs[1], y)
    own = join.outputs[0]
    foam = n.attr('foam')
    lace = n.math('MULTIPLY', n.ramp(n.noise(own, 0.9, 5.0), 0.42, 0.62), n.ramp(n.noise(own, 5.0, 3.0), 0.3, 0.6))
    white = 0.0                                                      # calm water has no whitecaps
    if crests:                                                       # crests break in ragged patches with streaks trailing off them
        ragged = n.math('ADD', n.math('SUBTRACT', n.noise(own, 0.30, 7.0), 0.5), n.math('MULTIPLY', n.math('SUBTRACT', n.noise(own, 2.2, 5.0), 0.5), 0.9))
        edge = n.math('ADD', foam, n.math('MULTIPLY', ragged, 1.7))
        white = n.math('MULTIPLY', n.math('MULTIPLY', n.ramp(edge, 0.30, 0.95), n.ramp(foam, 0.02, 0.25)), n.math('ADD', n.math('MULTIPLY', lace, 0.8), n.ramp(edge, 0.75, 1.25)))
    rough = 0.0
    if wake:
        streak = n.noise(own, 0.55, 6.0, (0.16, 1.0, 1.0))
        froth = n.noise(own, 1.7, 5.0, (0.6, 1.0, 1.0))
        for x0, y0, wide, grow, strength in wake['trails']:
            s = n.math('SUBTRACT', x0, x)
            off = n.math('ABSOLUTE', n.math('SUBTRACT', y, y0))
            w = n.math('ADD', wide, n.math('MULTIPLY', n.math('MAXIMUM', s, 0.0), grow))
            core = n.math('SUBTRACT', 1.0, n.math('DIVIDE', off, w))
            live = n.math('MULTIPLY', n.ramp(s, 0.0, 4.0), n.ramp(s, 60.0, 420.0, 1.0, 0.0))
            edge = n.math('ADD', core, n.math('MULTIPLY', n.math('SUBTRACT', n.math('MULTIPLY', n.math('ADD', streak, froth), 0.5), 0.52), 3.4))
            white = n.math('MAXIMUM', white, n.math('MULTIPLY', n.math('MULTIPLY', n.math('MULTIPLY', n.ramp(edge, 0.05, 0.75), n.ramp(core, -0.35, 0.25)), live), strength))
        x0, half = wake['blast']                                     # where the jets have combed the water
        s = n.math('SUBTRACT', x0, x)
        rough = n.math('MULTIPLY', n.math('MULTIPLY', n.ramp(s, 0.0, 14.0), n.ramp(s, 40.0, 260.0, 1.0, 0.0)), n.ramp(n.math('ABSOLUTE', y), half - 4, half + 5, 1.0, 0.0))
        if wake.get('blend', 1.0) < 1.0:                                 # fades the combed water in and out with the wake
            rough = n.math('MULTIPLY', rough, wake['blend'])
        white = n.math('MAXIMUM', white, n.math('MULTIPLY', n.math('MULTIPLY', n.ramp(streak, 0.56, 0.70), n.ramp(froth, 0.45, 0.7)), n.math('MULTIPLY', rough, 0.55)))
    white = n.math('MINIMUM', white, 1.0)
    deep = n.mix(n.ramp(n.math('SUBTRACT', z, level), -0.6, 2.8), rgb('#0b222b'), rgb('#1f4a50'))
    calm = n.math('ADD', n.noise(own, 1.1, 5.0), n.math('MULTIPLY', n.noise(own, 6.0, 2.0, (1, 0.6, 1)), 0.22))
    far = n.math('ADD', calm, n.math('MULTIPLY', n.noise(own, 0.16, 6.0, (1.0, 0.55, 1.0)), 2.2))    # swell for the flat water beyond the modelled waves
    if wake:
        far = n.math('ADD', far, n.math('MULTIPLY', n.math('MULTIPLY', n.noise(own, 1.5, 6.0, (0.45, 1.3, 1.0)), rough), 1.5))
    n.set(Base_Color=n.mix(white, deep, rgb('#e9eeed')), Roughness=n.ramp(white, 0.0, 1.0, 0.09, 0.8), IOR=1.333, Normal=facets(n, own, n.bump(far, 0.6, 0.16), waves))
    if _layers and haze:                                                            # haze: far water fades into the sky right above it, so there is no hard line
        t = n.t
        sep, flat, em, mix = t.nodes.new('ShaderNodeSeparateXYZ'), t.nodes.new('ShaderNodeCombineXYZ'), t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeMixShader')
        n.put(sep.inputs[0], geo.outputs['Incoming'])
        n.put(flat.inputs[0], n.math('MULTIPLY', sep.outputs[0], -1.0))
        n.put(flat.inputs[1], n.math('MULTIPLY', sep.outputs[1], -1.0))
        flat.inputs[2].default_value = 0.018
        n.put(em.inputs[0], sky_colour(t, flat.outputs[0]))
        path = t.nodes.new('ShaderNodeLightPath')
        thick = n.math('SUBTRACT', 1.0, n.math('EXPONENT', n.math('MULTIPLY', n.math('POWER', n.math('DIVIDE', path.outputs['Ray Length'], haze), 1.3), -1.0)))
        n.put(mix.inputs[0], n.math('MULTIPLY', thick, path.outputs['Is Camera Ray']))
        t.links.new(n.bsdf.outputs[0], mix.inputs[1])
        t.links.new(em.outputs[0], mix.inputs[2])
        t.links.new(mix.outputs[0], next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL').inputs['Surface'])
    return n.mat


class Sea:
    """The finished surface, with a way to ask how high the water stands at a place."""

    def __init__(self, ob, pts):
        self.ob, self.pts = ob, pts

    def at(self, x, y, r=1.2):
        p = self.pts
        near = (np.abs(p[:, 0] - x) < r) & (np.abs(p[:, 1] - y) < r)
        return float(p[near, 2].mean()) if near.any() else 0.0

    def under(self, x0, x1, half=2.0, step=1.0):
        """Water height along a strip under the hull, from x0 to x1."""
        p = self.pts[np.abs(self.pts[:, 1]) < half]
        out = []
        for x in np.arange(x0, x1, step):
            k = np.abs(p[:, 0] - x) < step
            out.append((float(x), float(p[k, 2].max()) if k.any() else 0.0))
        return out


def ocean(scene, height, seconds, wind=9.0, chop=1.0, seed=3, slid=0.0, centre=(20, 0), size=200, detail=18, foam=0.0, level=0.0, tiles=3, wake=None, meet=None, haze=11000.0, past=None):
    """Sea surface around the craft. `height` is the significant wave height in metres, measured, then set exactly.
    `slid` is how far the water has gone past. `meet` = (x, seconds, slid then): shifts the whole sea so its biggest crest is at x at that moment.
    `past` = (times, metres gone by then, places): also notes how high the water stood at each place at each of those times."""
    ob = bpy.data.objects.new('Sea', bpy.data.meshes.new('Sea'))
    scene.collection.objects.link(ob)
    m = ob.modifiers.new('Ocean', 'OCEAN')
    m.geometry_mode = 'GENERATE'
    m.repeat_x = m.repeat_y = 1
    m.spatial_size, m.resolution, m.viewport_resolution = size, detail, detail
    m.wind_velocity, m.choppiness, m.random_seed, m.wave_scale = wind, 0.0, seed, 1.0
    m.wave_alignment, m.wave_direction = 0.35, radians(20)

    def points_now():
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = e.to_mesh()
        p = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', p)
        e.to_mesh_clear()
        return p.reshape(-1, 3)
    m.time = 0.0                                                     # measured once at a fixed moment, so the scale does not breathe from frame to frame
    m.wave_scale = height / (4 * float(points_now()[:, 2].std()))
    m.choppiness = chop
    shift = 0.0
    if meet:
        x, then, gone = meet
        m.time = then
        p = points_now()
        p = p - np.array([(p[:, 0].min() + p[:, 0].max()) / 2, (p[:, 1].min() + p[:, 1].max()) / 2, 0])
        strip = p[np.abs(p[:, 1]) < 4]
        bins = ((strip[:, 0] + size / 2) / 4).astype(int).clip(0, int(size / 4) - 1)
        high = np.bincount(bins, strip[:, 2], int(size / 4)) / np.maximum(np.bincount(bins, minlength=int(size / 4)), 1)
        top = (int(high.argmax()) + 0.5) * 4 - size / 2
        shift = (centre[0] + top + size / 2 - x) - gone
        slid = slid + shift            # see ob.location below: at `then` the crest lies at x
        print(f'CREST {high.max():.2f} m, brought to x = {x}')
    history = None
    if past:
        times, passed, places = past
        history = np.zeros((len(places), len(times)))
        for j, (q, s) in enumerate(zip(times, passed)):
            m.time = float(q)
            pts = points_now()
            mid = (pts.max(0) + pts.min(0)) / 2
            for i, (x, y) in enumerate(places):
                dx = (pts[:, 0] - mid[0] - (x - centre[0] + s + shift - size / 2) + size / 2) % size - size / 2
                dy = (pts[:, 1] - mid[1] - (y - centre[1]) + size / 2) % size - size / 2
                history[i, j] = pts[(np.abs(dx) < 2.5) & (np.abs(dy) < 2.5), 2].mean()
    m.time, m.repeat_x, m.repeat_y = seconds, tiles, tiles
    m.use_foam, m.foam_layer_name, m.foam_coverage = True, 'foam', foam
    p = points_now()
    box = [(float(p[:, k].min()), float(p[:, k].max())) for k in (0, 1)]
    ob.data.materials.append(water(scene, slid, wake, level, foam > 0, (*centre, size * tiles / 2), haze))
    ob.location = (centre[0] - sum(box[0]) / 2 - slid % size + size / 2, centre[1] - sum(box[1]) / 2, level)      # the sea streams past the craft and repeats exactly
    p = p + np.array(ob.location, np.float32)
    print(f'SEA asked {height:.2f} m, got {4 * float(p[:, 2].std()):.2f} m')
    bpy.ops.mesh.primitive_plane_add(size=60000, location=(0, 0, level - 0.35 * height - 0.05))
    bpy.context.object.data.materials.append(ob.data.materials[0])
    out = Sea(ob, p)
    LAST[:] = [p]
    out.past = history
    if past:
        print('CHECK past', round(float(history[0, -1]), 2), 'now', round(out.at(*places[0], 2.5) - level, 2))
    return out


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


def spray(scene, sources):
    puffs, beads = [], []
    for p, b in sources:
        puffs += p
        beads += b
    if puffs:
        points(scene, 'Mist', puffs, mist_material()).visible_shadow = False      # shadows through mist cost most of the frame
    if beads:
        points(scene, 'Drops', beads, water_drops())


def leave_wake(scene, slid, level=0.0, voxel=0.45, power=1.0, gust=1.0, tip=4.0, tail=-22.0, tips=None, tall=1.0, drops=60000, name='wake', length=240.0, thickness=1.6):
    """The spray cloud behind the craft, with loose drops around its young end."""
    tips = tips or [(tip, -18.4), (tip, 18.4)]
    fog(scene, name, slid, *trails.cloud(slid, tips, tail, voxel=voxel, power=power, gust=gust, tall=tall, length=length), level, thickness)
    if drops:
        b = trails.beads(slid, tips, 5, drops, power * tall)
        points(scene, name + ' drops', [(float(x), float(y), float(z) + level, float(q), 1.0) for x, y, z, q in b], water_drops())


def water_drops():
    m = bpy.data.materials.get('drops')
    return m or Nodes('drops').set(Base_Color=(0.9, 0.95, 0.96, 1), Roughness=0.15).mat


def splash(scene, now, gone, sources, level=0.0, voxel=0.22, thickness=3.4, **more):
    """Water thrown up by the hull and floats: see wake.thrown."""
    got = trails.thrown(now, gone, sources, voxel=voxel, **more)
    if not got:
        return
    d, at, v, loose = got
    if EYE:                                                            # single drops right in front of the lens would show as dots
        loose = loose[np.linalg.norm(loose[:, :3] + np.array([0, 0, level]) - np.array(EYE[0][0]), axis=1) > 1.3 * EYE[0][1]]
    fog(scene, 'splash', now, d, at, v, level, thickness)
    print('DROPS', len(loose))
    points(scene, 'splash drops', [(float(x), float(y), float(z) + level, float(q), 1.0) for x, y, z, q in loose], water_drops())


EYE = []                                                              # (place, radius): spray is thinned out around the camera, so flying through it never blanks the picture


def fog(scene, name, seconds, d, at, v, level=0.0, thickness=1.3):
    """A block of densities as a real volume that light passes through."""
    if EYE:
        (ex, ey, ez), r = EYE[0]
        x, y, z = (((np.arange(n, dtype=np.float32) * v + a - e) ** 2) for n, a, e in zip(d.shape, (at[0], at[1], at[2] + level), (ex, ey, ez)))
        far = np.sqrt(x[:, None, None] + y[None, :, None] + z[None, None, :])
        t = np.clip((far - 0.55 * r) / (0.45 * r), 0, 1)
        d = d * (t * t * (3 - 2 * t)).astype(d.dtype)
    try:
        import openvdb as vdb
    except ImportError:
        import pyopenvdb as vdb
    grid = vdb.FloatGrid()
    grid.copyFromArray(d, tolerance=0.002)
    grid.name, grid.gridClass = 'density', vdb.GridClass.FOG_VOLUME
    grid.transform = vdb.createLinearTransform([[v, 0, 0, 0], [0, v, 0, 0], [0, 0, v, 0], [at[0], at[1], at[2] + level, 1]])
    path = Path(tempfile.gettempdir()) / f'{name}-{os.getpid()}-{round(seconds * 1000)}.vdb'
    vdb.write(str(path), grids=[grid])
    data = bpy.data.volumes.new(name)
    data.filepath = str(path)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    new, link = t.nodes.new, t.links.new
    den, thick, scatter, glow, dim, add, out = (new('ShaderNode' + k) for k in ('Attribute', 'Math', 'VolumeScatter', 'Emission', 'Math', 'AddShader', 'OutputMaterial'))
    den.attribute_name = 'density'
    thick.operation = dim.operation = 'MULTIPLY'
    thick.inputs[1].default_value, dim.inputs[1].default_value = thickness, 0.24 * WHITE / 2
    scatter.inputs['Color'].default_value, scatter.inputs['Anisotropy'].default_value = (0.985, 0.988, 0.99, 1), 0.25
    glow.inputs[0].default_value = (0.88, 0.95, 1.0, 1)              # stands in for the light that bounces many times inside thick spray
    link(den.outputs['Fac'], thick.inputs[0])
    link(thick.outputs[0], scatter.inputs['Density'])
    link(thick.outputs[0], dim.inputs[0])
    link(dim.outputs[0], glow.inputs['Strength'])
    link(scatter.outputs[0], add.inputs[0])
    link(glow.outputs[0], add.inputs[1])
    link(add.outputs[0], out.inputs['Volume'])
    data.materials.append(m)
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    print('WAKE', name, d.shape, round(float((d > 0).mean()), 3))
    return ob


def painted(tip=4.0, tail=-22.0, strength=1.0):
    """The matching foam on the water itself, for ocean(wake=...)."""
    return {'trails': [(tip + 3, -18.45, 1.3, 0.045, 0.95 * strength), (tip + 3, 18.45, 1.3, 0.045, 0.95 * strength), (tail, 0.0, 0.9, 0.05, 0.6 * strength)], 'blast': (18.0, 19.0)}


# ---------------------------------------------------------------- visible air
UNDER = 50                                                             # points across the cushion's underside


def settle(scene):
    """The underside of each cushion rides over the wave crests. Left flat, it would sink into any crest higher than itself and leave a hole in the colour."""
    pads = [o for o in scene.objects if o.name.startswith('Cushion') and o.get('ride', 0) > 0.01]
    if not pads or not LAST:
        return
    step, half = 0.6, 60.0
    p, n = LAST[0], int(2 * half / step)
    p = p[(np.abs(p[:, 0]) < half) & (np.abs(p[:, 1]) < half)]
    top = np.full((n, n), -99.0, np.float32)
    np.maximum.at(top, (((p[:, 0] + half) / step).astype(int).clip(0, n - 1), ((p[:, 1] + half) / step).astype(int).clip(0, n - 1)), p[:, 2])
    around = lambda a: np.stack([np.roll(a, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    top = around(around(top).max(0)).mean(0)                           # the highest water nearby, smoothed
    bpy.context.view_layer.update()
    for ob in pads:
        k = len(ob.data.vertices)
        v = np.empty(k * 3, np.float32)
        ob.data.vertices.foreach_get('co', v)
        v = v.reshape(-1, 3)
        m = np.array(ob.matrix_world, np.float32)
        w = v @ m[:3, :3].T + m[:3, 3]
        u = (w[:, :2] + half) / step - 0.5
        i = np.floor(u).astype(int).clip(0, n - 2)
        a, b = (u - i).clip(0, 1).T
        i, j = i.T
        water = top[i, j] * (1 - a) * (1 - b) + top[i + 1, j] * a * (1 - b) + top[i, j + 1] * (1 - a) * b + top[i + 1, j + 1] * a * b
        ring = np.arange(k) % (2 * UNDER)
        above = np.arange(k) - ring + 2 * UNDER - 1 - ring              # the point of the wing right over each point of the underside
        under = (ring >= UNDER) & (np.arange(k) < k // (2 * UNDER) * 2 * UNDER)
        rise = np.zeros(k, np.float32)
        rise[under] = np.minimum(np.maximum(water[under] + 0.06 - w[under, 2], 0), np.maximum(w[above[under], 2] - 0.05 - w[under, 2], 0)) * ob['ride']
        v += rise[:, None] * np.linalg.inv(m[:3, :3])[:, 2]
        ob.data.vertices.foreach_set('co', v.reshape(-1))
        ob.data.update()
        print('CUSHION lifted', round(float(rise.max()), 2), 'm at most')


LAST = []                                                              # the sea surface of this frame, as points


def cushion(parent, side, strength=1.0, sea=0.0, torn=0.0, slid=0.0):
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
    if torn:                                                         # waves let the air spill out in patches
        at = new('ShaderNodeVectorMath')
        at.inputs[1].default_value = (slid * 0.6, 0, 0)
        link(new('ShaderNodeNewGeometry').outputs['Position'], at.inputs[0])
        strength = n.math('MULTIPLY', strength, n.ramp(n.noise(at.outputs[0], 0.16, 4.0), 0.30 + 0.22 * torn, 0.42 + 0.22 * torn))
    strength = n.math('MULTIPLY', strength, n.math('MULTIPLY', n.ramp(along, back, back + 4), n.ramp(along, front, front - 6)))
    link(n.math('MULTIPLY', n.math('ADD', n.math('MULTIPLY', face.outputs['Facing'], 0.10), n.ramp(n.split(new('ShaderNodeNewGeometry').outputs['Position'])[2], 0.0, 5.5, 0.24, 0.02)), strength), mix.inputs[0])
    link(clear.outputs[0], mix.inputs[1])
    link(glow.outputs[0], mix.inputs[2])
    link(mix.outputs[0], next(x for x in n.t.nodes if x.type == 'OUTPUT_MATERIAL').inputs['Surface'])
    rings = []
    across = shape.spread(3.0, 17.9, UNDER)
    for x in shape.spread(29.4 + shape.WING_BACK, 46.4 + shape.WING_BACK, 58):
        ring = []
        for y in across:
            ring.append((shape.LENGTH / 2 - x, side * y, shape.wing_point(y, x, False) - 0.06))
        ring += [(shape.LENGTH / 2 - x, side * y, sea + 0.12) for y in reversed(across)]
        rings.append(ring)
    m = shape.Mesh()
    m.loft(rings, 'air')
    ob = build.add('Cushion', m, {'air': n.mat}, scene_group())
    ob.parent = parent
    ob.visible_shadow = False
    ob['ride'] = max(0.0, 1.0 - torn)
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


def streams(parent, paths, seconds, radius=0.05, dash=2.4, speed=19.2, strength=2.2):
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
