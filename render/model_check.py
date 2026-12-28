"""Renders one check view of the KM, or exports it as GLB.

blender -b --factory-startup -P render/model_check.py -- <view> <out folder>
"""
import json
import sys
import time
from math import radians
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent / 'km'))
import build  # noqa: E402

# flat views: which way to look, how many metres across, where the middle is
FLAT = {
    'side': ((0, -1, 0), 98, (0, 0, 11)),
    'front': ((-1, 0, 0), 44, (0, 0, 11)),
    'top': ((0, 0, -1), 98, (0, 0, 0)),
}
# views that copy a reference photograph: camera, target, lens in mm
PHOTO = {
    'harbour-1979': ((150, 62, 46), (1, 1.5, 8.2), 78),
    'head-on': ((118, 0, 5.2), (0, 0, 7.4), 82),
    'from-behind': ((-95, -58, 52), (2, 0, 5), 50),
    'bow': ((74, 24, 7.5), (30, 0, 6.2), 50),
    'three-quarter': ((92, -74, 20), (-2, 0, 7.5), 46),
}
VIEWS = [*FLAT, *PHOTO, 'glb']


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
    root, parts = build.km()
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
        c.max_bounces = 6
        r.resolution_x, r.resolution_y, r.image_settings.file_format = 1600, 900, 'PNG'
        scene.view_settings.view_transform = 'AgX'
        cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
        scene.collection.objects.link(cam)
        scene.camera = cam
        cam.data.clip_end = 3000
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
            at, target, lens = PHOTO[view]
            look(cam, at, Vector(target) - Vector(at))
            cam.data.lens = lens
            world(scene, (0.55, 0.68, 0.78, 1), 0.8)
            sun(scene, (-0.55, 0.5, -0.75), 3.4, 1.5)
            bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 1.3))
            sea = build.Nodes('sea')
            pos = sea.t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
            h = sea.math('ADD', sea.noise(pos, 0.25, 6.0), sea.math('MULTIPLY', sea.noise(pos, 1.6, 4.0), 0.3))
            sea.set(Base_Color=build.rgb('#16333c'), Roughness=0.12, Normal=sea.bump(h, 0.6, 0.5))
            bpy.context.object.data.materials.append(sea.mat)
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
