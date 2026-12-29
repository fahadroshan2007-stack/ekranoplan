"""Renders frames of the realistic shots. Finished frames are skipped, so a stopped job can carry on.

blender -b --factory-startup -P render/frames.py -- <out folder> <samples> <width> <shot:first[-last][/step]> ...
"""
import json
import sys
import time
import traceback
from pathlib import Path

import bpy

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE / 'km')]
import build  # noqa: E402
import shots  # noqa: E402


def settings(scene, samples, width):
    r, c = scene.render, scene.cycles
    r.engine = 'CYCLES'
    c.device, c.samples = 'CPU', samples
    c.use_adaptive_sampling, c.adaptive_threshold, c.adaptive_min_samples = True, 0.04, min(16, samples)
    c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
    c.denoising_input_passes, c.denoising_prefilter = 'RGB_ALBEDO_NORMAL', 'ACCURATE'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces, c.volume_bounces = 5, 1, 3, 4, 96, 2
    c.sample_clamp_indirect, c.blur_glossy = 6.0, 0.6
    c.seed = 7
    r.use_persistent_data = False
    r.resolution_x, r.resolution_y, r.image_settings.file_format = width, round(width * 9 / 16), 'PNG'
    scene.view_settings.view_transform, scene.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.35


def main(out, samples, width, *items):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    failed = 0
    for item in items:
        shot, _, span = item.partition(':')
        span, _, step = span.partition('/')
        first, _, last = span.partition('-')
        for f in range(int(first), int(last or first) + 1, int(step or 1)):
            done = out / f'{shot}-{f:04d}.png'
            if done.exists() and done.stat().st_size > 1000:
                print('SKIP', done.name)
                continue
            try:                                                       # one broken shot must not cost the others in the same job
                t0 = time.time()
                scene = build.fresh()
                settings(scene, int(samples), int(width))
                marks = shots.play(scene, shot, f)
                t1 = time.time()
                part = done.with_suffix('.part.png')
                scene.render.filepath = str(part)
                bpy.ops.render.render(write_still=True)
                part.replace(done)
            except Exception:
                failed += 1
                print('FAILED', shot, f)
                print('Error ' + traceback.format_exc().replace('\n', '\nError '), flush=True)
                continue
            log = {'shot': shot, 'frame': f, 'setup': round(t1 - t0, 1), 'render': round(time.time() - t1, 1), 'samples': int(samples), 'width': int(width), 'marks': marks}
            done.with_suffix('.json').write_text(json.dumps(log))
            print('FRAME', json.dumps({k: v for k, v in log.items() if k != 'marks'}), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main(*sys.argv[sys.argv.index('--') + 1:])
