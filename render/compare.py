"""Overlays the same view from both renderers and measures how well they line up."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops

d = Path(sys.argv[1])
a, b = (Image.open(d / f'{k}-test-lineup-0000.png').convert('L').point(lambda v: 255 if v > 127 else 0) for k in ('blender', 'three'))
n = lambda im: im.histogram()[255]
both, either = n(ImageChops.multiply(a, b)), n(ImageChops.lighter(a, b))
boxes = [im.getbbox() for im in (a, b)]
r = {'overlap': round(both / either, 5), 'pixels_that_differ': either - both, 'boxes': boxes}
Image.merge('RGB', (a, b, b)).save(d / 'lineup-overlay.png')
(d / 'lineup.json').write_text(json.dumps(r))
print(r)
