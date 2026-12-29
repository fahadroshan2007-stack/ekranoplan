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
CRAFT = {n: getattr(others, n) for n in ('raketa', 'sm1', 'sm2', 'sm5', 'tug', 'orlyonok', 'lun', 'viceroy', 'x112')} | {'person': lambda: {'person': others.person()}}
for name in ['km', *CRAFT]:
    scene = build.fresh()
    if name == 'km':
        build.km()
    else:
        root = bpy.data.objects.new(name, None)
        scene.collection.objects.link(root)
        mats = {k: bpy.data.materials.new(k) for k in ('paint', 'glass', 'dark', 'red', 'cloth', 'skin')}
        for k, m in CRAFT[name]().items():
            build.add(k, m, mats, scene.collection).parent = root
    bpy.ops.export_scene.gltf(filepath=str(out / f'{name}.glb'), export_format='GLB', export_yup=True, export_extras=True)
    print('GLB', name, (out / f'{name}.glb').stat().st_size)
