"""Renders frames of one realistic shot. Finished frames are skipped, so a stopped job can carry on.

blender -b --factory-startup -P render/frames.py -- <shot> <first> <last> <out folder> [samples] [width]
"""
import json
import sys
import time
from math import radians
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE / 'km')]
import build  # noqa: E402
import sea  # noqa: E402
import shape  # noqa: E402

CAMERAS = json.loads((HERE / 'cameras.json').read_text())
FPS = 24


def camera(scene, name):
    c = CAMERAS[name]
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = c['at']
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (Vector(c['to']) - Vector(c['at'])).to_track_quat('-Z', 'Y')
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = c['lens'], 0.2, 40000
    return c


def place(root, craft):
    root.location = (0, 0, craft['up'])
    root.rotation_euler = (0, -radians(craft['pitch']), 0)


def wing(scene, s):
    """Under the wing in calm water: pressure, air streams and spray off the float."""
    c = camera(scene, 'test-wing')
    root, parts = build.km(covers=False)
    place(root, c['craft'])
    up = c['craft']['up']
    sea.sky(scene, heading=-118)
    tip, tail = shape.LENGTH / 2 - 44 - shape.WING_BACK, shape.LENGTH / 2 - 70
    sea.ocean(scene, 0.35, s, wind=5, drift=60, centre=(0, 0), wake=sea.painted(tip, tail))
    for side in ('port', 'starboard'):
        for f in ('flap_inner', 'flap_outer'):
            build.turn(parts[f'{f}_{side}'], radians(18))
        for i in range(1, 5):
            build.turn(parts[f'nozzle_{i}_{side}'], radians(20))
            build.turn(parts[f'fan_{i}_{side}'], s * 19)
    sea.cushion(root, -1, 1.0, -up)
    paths = [[(31.4, -y, 6.6), (27, -y, 5.0), (20, -y, 2.6 - up * 0.4), (10, -y * 1.02, 1.5 - up * 0.6), (0, -y * 1.03, 1.2 - up * 0.6), (-4, -y * 1.03, 1.0 - up * 0.6)]
             for e in shape.ENGINE_Y for y in (e - 0.45, e + 0.45)]
    sea.streams(root, paths, s, 0.045)
    sea.leave_wake(scene, s, 60, voxel=0.34, tip=tip, tail=tail)
    sea.spray(scene, [([], sea.plume((tip, k * 18.5, 0), s, 5 + k, speed=60, power=0.8, count=0, drops=24000)[1]) for k in (-1, 1)])


def rough(scene, s):
    """The bow strikes a crest in a heavy sea."""
    c = camera(scene, 'test-rough')
    root, parts = build.km()
    place(root, c['craft'])
    sea.sky(scene, 'overcast_soil_puresky', 150, sun=0.45)
    sea.ocean(scene, 3.4, s, wind=15, chop=1.25, drift=45, foam=0.14, wake=sea.painted(0, -24, 0.7))
    sea.leave_wake(scene, s, 45, level=0.4, power=1.0, gust=1.6, tip=0, tail=-24)
    for side in ('port', 'starboard'):
        for i in range(1, 5):
            build.turn(parts[f'nozzle_{i}_{side}'], radians(14))
    hit = s + 0.55
    sea.spray(scene, [sea.burst((26, k * 3.2, 0.8), hit, 11 + k, forward=-16, spread=k * 1.25) for k in (-1, 1)]
              + [sea.burst((8, k * 18.4, 0.6), hit - 0.2, 21 + k, 90, 16000, 10, -16) for k in (-1, 1)])


def lineup(scene, s):
    """White craft on black, to compare with the same view from three.js."""
    c = camera(scene, 'test-lineup')
    root, parts = build.km()
    place(root, c['craft'])
    n = build.Nodes('flat')
    n.set(Base_Color=(0, 0, 0, 1), Emission_Color=(1, 1, 1, 1), Emission_Strength=1.0, Roughness=1.0)
    for ob in parts.values():
        for i in range(len(ob.data.materials)):
            ob.data.materials[i] = n.mat
    scene.world = bpy.data.worlds.new('Black')
    scene.world.color = (0, 0, 0)
    scene.view_settings.view_transform = 'Raw'


SHOTS = {'test-wing': wing, 'test-rough': rough, 'test-lineup': lineup}


def settings(scene, shot, samples, width):
    r, c = scene.render, scene.cycles
    r.engine = 'CYCLES'
    c.device, c.samples = 'CPU', samples
    c.use_adaptive_sampling, c.adaptive_threshold, c.adaptive_min_samples = True, 0.04, 16
    c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
    c.denoising_input_passes, c.denoising_prefilter = 'RGB_ALBEDO_NORMAL', 'ACCURATE'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.volume_bounces = 5, 1, 3, 96, 2
    c.sample_clamp_indirect, c.blur_glossy = 6.0, 0.6
    c.seed = 7
    r.use_persistent_data = False
    r.resolution_x, r.resolution_y, r.image_settings.file_format = width, round(width * 9 / 16), 'PNG'
    if shot != 'test-lineup':
        scene.view_settings.view_transform, scene.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
        scene.view_settings.exposure = -0.35


def main(shot, first, last, out, samples=24, width=1920):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    log = []
    for f in range(int(first), int(last) + 1):
        done = out / f'{shot}-{f:04d}.png'
        if done.exists() and done.stat().st_size > 1000:
            print('SKIP', done.name)
            continue
        t0 = time.time()
        scene = build.fresh()
        settings(scene, shot, int(samples), int(width))
        SHOTS[shot](scene, f / FPS)
        t1 = time.time()
        part = done.with_suffix('.part.png')
        scene.render.filepath = str(part)
        bpy.ops.render.render(write_still=True)
        part.replace(done)
        log.append({'shot': shot, 'frame': f, 'setup': round(t1 - t0, 1), 'render': round(time.time() - t1, 1), 'samples': int(samples), 'width': int(width)})
        print('FRAME', json.dumps(log[-1]), flush=True)
    (out / f'{shot}-{first}.json').write_text(json.dumps(log))


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
