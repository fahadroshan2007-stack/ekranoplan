"""Exports every craft as GLB for the drawing renderer. blender -b --factory-startup -P render/export.py -- <out folder>"""
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE / 'km')]
import build  # noqa: E402
import others  # noqa: E402

out = Path(sys.argv[sys.argv.index('--') + 1])
out.mkdir(parents=True, exist_ok=True)
CRAFT = {'raketa': others.raketa, 'sm1': others.sm1, 'sm2': others.sm2, 'orlyonok': others.orlyonok, 'viceroy': others.viceroy,
         'x112': lambda: others.delta(7.7, 5.8, 3.6, 'x112'), 'airfish': lambda: others.delta(17.2, 15.0, 3.6, 'airfish'),
         'person': lambda: {'person': others.person()}}
for name in ['km', *CRAFT]:
    scene = build.fresh()
    if name == 'km':
        build.km()
    else:
        root = bpy.data.objects.new(name, None)
        scene.collection.objects.link(root)
        mats = {k: bpy.data.materials.new(k) for k in ('paint', 'glass', 'dark', 'cloth', 'skin')}
        for k, m in CRAFT[name]().items():
            build.add(k, m, mats, scene.collection).parent = root
    bpy.ops.export_scene.gltf(filepath=str(out / f'{name}.glb'), export_format='GLB', export_yup=True, export_extras=True)
    print('GLB', name, (out / f'{name}.glb').stat().st_size)
