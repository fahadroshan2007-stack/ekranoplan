"""Renders one check view of the KM, or exports it as GLB.

blender -b --factory-startup -P render/model_check.py -- <view> <out folder>
"""
import json
import sys
import time
from math import radians
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent / 'km'))
import build  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import sea as sea_sky  # noqa: E402

# flat views: which way to look, how many metres across, where the middle is
FLAT = {
    'side': ((0, -1, 0), 98, (0, 0, 11)),
    'front': ((-1, 0, 0), 44, (0, 0, 11)),
    'top': ((0, 0, -1), 98, (0, 0, 0)),
}
# views that copy a reference photograph: camera, target, lens in mm
PHOTO = {
    'harbour-1979': ((150, -56, 44), (6, 0, 8.6), 80),
    'head-on': ((84, 0, 6.4), (0, 0, 8.4), 52),
    'from-behind': ((-95, -58, 52), (2, 0, 5), 50),
    'bow': ((74, 24, 7.5), (30, 0, 6.2), 50),
    'three-quarter': ((92, -74, 20), (-2, 0, 7.5), 46),
}
# cameras worked out from the photographs and from Mustard's film, for side by side checks
MATCH = json.loads((Path(__file__).parent / 'match.json').read_text())
# where the sun stood in each photograph, in degrees from the bow towards port
HEADING = {'front-photo': -55, 'bow-photo': -42, 'flight-02': 62, 'flight-04': -78, 'flight-07': -150, 'mustard-below': -50, 'mustard-quarter': 35}
VIEWS = [*FLAT, *PHOTO, *MATCH, 'glb']


def world(scene, colour, strength):
    w = bpy.data.worlds.new('World')
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    out = w.node_tree.nodes.get('World Output') or w.node_tree.nodes.new('ShaderNodeOutputWorld')
    w.node_tree.links.new(bg.outputs[0], out.inputs['Surface'])
    bg.inputs[0].default_value = colour
    bg.inputs[1].default_value = strength


def sun(scene, direction, strength, size):
    d = bpy.data.lights.new('Sun', 'SUN')
    d.energy, d.angle = strength, radians(size)
    o = bpy.data.objects.new('Sun', d)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector(direction).to_track_quat('-Z', 'Y')
    scene.collection.objects.link(o)


def look(cam, at, toward, up='Y'):
    cam.rotation_mode = 'QUATERNION'
    cam.location = at
    cam.rotation_quaternion = Vector(toward).to_track_quat('-Z', up)


def main(view, out):
    start = time.time()
    scene = build.fresh()
    root, parts = build.km(form='mast' if view == 'harbour-1979' else 'tail', harbour=view in ('front-photo', 'bow-photo'))
    out.mkdir(parents=True, exist_ok=True)
    if view == 'glb':
        bpy.ops.export_scene.gltf(filepath=str(out / 'km.glb'), export_format='GLB', export_yup=True, export_extras=True)
        print('GLB', (out / 'km.glb').stat().st_size)
    else:
        r = scene.render
        r.engine = 'CYCLES'
        c = scene.cycles
        c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'CPU', 96, True, 0.03
        c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
        c.max_bounces, c.volume_bounces = 6, 2
        r.resolution_x, r.resolution_y, r.image_settings.file_format = 1600, 900, 'PNG'
        scene.view_settings.view_transform = 'AgX'
        cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
        scene.collection.objects.link(cam)
        scene.camera = cam
        cam.data.clip_end = 40000
        if view in FLAT:
            to, wide, mid = FLAT[view]
            look(cam, Vector(mid) - Vector(to) * 200, to, 'Y')
            if view == 'top':
                cam.rotation_quaternion = Vector((0, 0, -1)).to_track_quat('-Z', 'Y')
            cam.data.type, cam.data.ortho_scale = 'ORTHO', wide
            if view == 'front':
                r.resolution_x, r.resolution_y = 1400, 900
            world(scene, (0.75, 0.8, 0.82, 1), 0.7)
            sun(scene, (-0.4, 0.6, -1) if view != 'front' else (-1, 0.5, -0.8), 2.6, 5)
        else:
            if view in MATCH:
                k = MATCH[view]
                f, up = Vector(k['look']), Vector(k['up'])
                cam.matrix_world = Matrix((f.cross(up), up, -f)).transposed().to_4x4()
                cam.location, cam.data.lens = k['at'], k['lens']
                cam.data.sensor_fit = 'HORIZONTAL'
                r.resolution_x, r.resolution_y = 1500, round(1500 * k['size'][1] / k['size'][0])
            else:
                at, target, lens = PHOTO[view]
                look(cam, at, Vector(target) - Vector(at))
                cam.data.lens = lens
            flying = view.startswith(('flight', 'mustard-quarter'))
            sea_sky.sky(scene, heading=HEADING.get(view, 48))
            scene.view_settings.look, scene.view_settings.exposure = 'AgX - Medium High Contrast', -0.35
            if flying:                                                  # skimming at speed, trailing spray as in the photographs
                level, tip, tail = 0.15, 5.0, -22.0
                sea_sky.ocean(scene, 0.55, 1.0, wind=6, drift=60, centre=(-40, 0), level=level, tiles=5, wake=sea_sky.painted(tip, tail))
                sea_sky.leave_wake(scene, 1.0, 60, level=level, tip=tip, tail=tail, voxel=0.38)
            else:                                                       # lying in harbour, or hanging in the air for a look from below
                level = 2.2 if view == 'front-photo' else 2.45 if 'photo' in view or view in PHOTO else -30 if view == 'mustard-below' else -2.5
                sea_sky.ocean(scene, 0.3, 1.0, wind=4, centre=(20, 0), level=level, tiles=5)
        r.filepath = str(out / f'{view}.png')
        bpy.ops.render.render(write_still=True)
    took = round(time.time() - start, 1)
    (out / f'{view}.json').write_text(json.dumps({'view': view, 'seconds': took, 'blender': bpy.app.version_string}))
    print(f'DONE {view} {took}s')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] not in VIEWS:
        sys.exit(f'unknown view {a[0]}, pick one of {VIEWS}')
    main(a[0], Path(a[1]))
