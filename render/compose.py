"""2D finishing: the satellite look, the five prints, the real photograph, and the changes between looks. No 3D, so it can run anywhere.

uv run --with pillow --with numpy render/compose.py <folder of rendered pngs> <out folder>
Reads <renderer>-<shot>-<frame>.png, writes <shot>-<frame>.webp. Every picture depends only on its frame number.
"""
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).parent
W, H = 1600, 900
FRAMES = {'1.1': 60, '1.3': 30, '2.1': 30, '2.2': 30, 'T2-3': 20, 'T5-6': 30, 'T7-8': 30, '8.3': 50, 'T8-9': 20, 'T10-11': 20}
src, out = Path(), Path()


def seg(p, a, b):
    return min(1.0, max(0.0, (p - a) / (b - a)))


def ease(t):
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def load(shot, frame, by='blender'):
    return np.asarray(Image.open(src / f'{by}-{shot}-{frame:04d}.png').convert('RGB').resize((W, H), Image.LANCZOS), np.float32) / 255


def grey(a):
    return a @ np.array([0.30, 0.59, 0.11], np.float32)


def blur(g, r):
    n = int(np.ceil(r * 3))
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / r) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        q = np.pad(g, [(n, n) if i == axis else (0, 0) for i in (0, 1)], 'edge')
        g = sum(w * np.take(q, np.arange(i, i + g.shape[axis]), axis) for i, w in enumerate(k))
    return g.astype(np.float32)


def noise(seed, size=1.6):
    """Film grain: clumps, not single dots."""
    r = np.random.default_rng(seed)
    h, w = int(H / size) + 1, int(W / size) + 1
    return np.asarray(Image.fromarray(r.standard_normal((h, w)).astype(np.float32)).resize((W, H), Image.BICUBIC))


def recon(a, frame, grain=0.085, lo=0.02, hi=0.98, gamma=0.92, soft=1.1, stripes=0.5):
    """What a film camera in orbit sends back: grey, contrasty, a little soft, with grain and faint scan lines."""
    g = grey(a)
    q = np.quantile(g, [lo, hi])
    g = np.clip((g - q[0]) / (q[1] - q[0]), 0, 1) ** gamma
    g = blur(g, soft)
    g = 0.07 + 0.83 * (g * g * (3 - 2 * g) * 0.55 + g * 0.45)
    line = np.random.default_rng(4).standard_normal(H)[:, None] * 0.010 * stripes
    g = g + noise(100 + frame) * grain * (0.35 + 0.65 * np.sqrt(np.clip(g * (1.1 - g), 0, 1)) * 2) * 0.62 + line
    return np.clip(np.stack([g * 0.985, g, g * 0.985], 2), 0, 1)


def coarse(a, cells):
    """Blocks that shrink as the picture resolves. The last step blends into the full picture."""
    if cells >= W * 0.6:
        return a
    im = Image.fromarray((a * 255).astype(np.uint8))
    w = max(8, round(cells))
    return np.asarray(im.resize((w, max(5, round(w * H / W))), Image.BOX).resize((W, H), Image.NEAREST), np.float32) / 255


def photo():
    """The KH-8 photograph, turned and scaled so the craft lies where it lies in the rendered dock."""
    im = Image.open(HERE.parent / 'public/ref/kh8-kaspiysk-1968.jpg').convert('RGB').crop((138, 56, 806, 612))
    base = Image.new('RGB', (W, H), '#2c2f2f')
    for z, a in ((5.0, 0.55), (3.29, 1.0)):
        k, t = 1 / z, np.radians(147.6)
        c, s = np.cos(t) * k, np.sin(t) * k                            # from a place in the picture back to a place in the photograph
        cx, cy = 1028, 514
        m = (c, s, -c * cx - s * cy + 362, -s, c, s * cx - c * cy + 279)
        big = im.transform((W, H), Image.AFFINE, m, Image.BICUBIC)
        mask = Image.new('L', im.size, round(255 * a)).transform((W, H), Image.AFFINE, m, Image.BICUBIC).filter(ImageFilter.GaussianBlur(14 if a == 1 else 1))
        base.paste(big, (0, 0), mask)
    return np.asarray(base, np.float32) / 255


def surface(level, phase, amp):
    """A wavy waterline as a mask: 1 below it. level is a height in the picture."""
    x = np.arange(W)
    y = level + amp * (0.6 * np.sin(x * 0.012 + phase) + 0.3 * np.sin(x * 0.031 - phase * 1.6 + 1) + 0.12 * np.sin(x * 0.07 + phase * 2.3))
    return np.clip(np.arange(H)[:, None] - y[None] + 0.5, 0, 1)[..., None], np.clip(1 - np.abs(np.arange(H)[:, None] - y[None]) / 1.6, 0, 1)[..., None]


def rise(k, below, above, phase=0.0):
    """`below` climbs through the picture from the bottom edge."""
    if k <= 0:
        return above
    if k >= 1:
        return below
    m, edge = surface(lerp(920, -25, k), k * 9 + phase, 9)
    return (above * (1 - m) + below * m) * (1 - 0.7 * edge) + np.array([0.08, 0.145, 0.176]) * 0.7 * edge


INK, LINEN = np.array([20, 37, 45], np.float32) / 255, np.array([196, 209, 213], np.float32) / 255


def old_paper(a, frame, k):
    """A stamped sheet that has been copied too often: grain and a little fading."""
    return np.clip(a + noise(300 + frame)[..., None] * 0.034 * k - 0.03 * k, 0, 1)


def inked(a, frame, k=1.0):
    """Turn a rendered picture into a tinted drawing: tone in two inks, edges drawn over it."""
    g = blur(grey(a), 1.0)
    q = np.quantile(g, [0.01, 0.97])
    g = np.clip((g - q[0]) / (q[1] - q[0]), 0, 1)
    dx, dy = np.abs(np.roll(g, -1, 1) - np.roll(g, 1, 1)), np.abs(np.roll(g, -1, 0) - np.roll(g, 1, 0))
    line = np.clip((np.hypot(dx, dy) - 0.05) / 0.16, 0, 1)
    tone = np.clip(0.18 + 0.95 * g, 0, 1)
    c = INK + (LINEN - INK) * tone[..., None]
    c = c * (1 - 0.75 * line[..., None]) + INK * 0.75 * line[..., None]
    return old_paper(a * (1 - k) + c * k, frame, 0.6)


def prints(dock, p, frame):
    """Five passes over the same dock, side by side, that slide together until they are one."""
    e = ease(seg(p, 0.30, 0.95))
    im = Image.fromarray((dock * 255).astype(np.uint8))
    sheet = Image.new('RGB', (W, H), (18, 20, 20))
    for i in range(5):
        a = seg(p, i * 0.05, i * 0.05 + 0.10)
        if a <= 0:
            continue
        col, row = (i % 3, 0) if i < 3 else (i - 3 + 0.5, 1)
        x, y, w, h = lerp(560 + col * 336, 0, e), lerp(170 + row * 262, 0, e), lerp(316, W, e), lerp(238, H, e)
        z = max(w / W, h / H) * lerp(1.13, 1.0, e)                                         # how large the dock is drawn
        cw, ch = w / z, h / z
        cx, cy = lerp(985, W / 2, e), lerp(500, H / 2, e)
        r = np.random.default_rng(20 + i)
        tilt = r.uniform(-7, 7) * (1 - e)
        crop = im.rotate(tilt, Image.BICUBIC, center=(999, 500), fillcolor=(60, 62, 60)).crop((round(cx - cw / 2), round(cy - ch / 2), round(cx + cw / 2), round(cy + ch / 2))).resize((max(1, round(w)), max(1, round(h))), Image.LANCZOS)
        g = np.asarray(crop, np.float32) / 255
        g = np.clip((g - 0.5) * lerp(r.uniform(0.8, 1.25), 1, e) + 0.5 + r.uniform(-0.09, 0.09) * (1 - e), 0, 1)
        g[:, :max(1, round(3 * (1 - e)))] = g[:max(1, round(3 * (1 - e)))] = 0.9 if e < 1 else g[:1, :1]
        a *= lerp(1, 1 / (i + 1), ease(seg(e, 0.15, 0.7)))                 # once they overlap, all five show through each other
        old = np.asarray(sheet.crop((round(x), round(y), round(x) + crop.width, round(y) + crop.height)), np.float32) / 255
        sheet.paste(Image.fromarray(((old * (1 - a) + g * a) * 255).astype(np.uint8)), (round(x), round(y)))
    return np.asarray(sheet, np.float32) / 255


def shot(name, f):
    p = f / max(1, FRAMES.get(name, 1))
    if name == '1.1':
        a = load('1.1', f)
        return recon(coarse(a, lerp(26, 1100, ease(p) ** 2.2)), f, 0.10)
    if name == '1.2':
        return np.clip(photo() + noise(7)[..., None] * 0.02, 0, 1)
    if name == '1.3':
        return recon(load('1.3', f), f)
    if name == '2.1':
        return recon(coarse(load('2.1', f), 620), f, 0.11, gamma=1.05)
    if name == '2.2':
        return recon(prints(recon(load('1.3', 0), 0, 0.05), p, f), f, 0.07, 0.0, 1.0, 1.0, 0.6)
    if name == 'T2-3':                                                 # the outline is traced over the dock, then the grain clears to linen
        a, b = recon(load('1.3', 0), f), load('paper-top', 0, 'three')
        pen, clear = ease(seg(p, 0.0, 0.62)), ease(seg(p, 0.45, 1))
        ink = np.clip(blur((grey(b) < 0.5).astype(np.float32), 0.9) * 2.6, 0, 1)[..., None]
        x = np.arange(W)[None, :, None]
        drawn = (x > lerp(1500, 500, pen)).astype(np.float32)
        a = a * (1 - ink * drawn) + np.array([1.0, 0.98, 0.92]) * ink * drawn
        return a * (1 - clear) + b * clear
    if name == 'T5-6':
        return rise(ease(seg(p, 0.30, 1)), load('rest', 0), load('paper-rest', 0, 'three'))
    if name == 'T7-8':
        k = 1 - ease(seg(p, 0, 0.75))
        return old_paper(rise(k, load('fly', 0), load('paper-fly', 0, 'three')), f, seg(p, 0.5, 0.9))
    if name == '8.1' or name == '8.2':
        return old_paper(load(name, f, 'three'), f, 0.8)
    if name == '8.3':
        return inked(load('8.3', f), f)
    if name == 'T8-9':
        k = ease(seg(p, 0.25, 0.9))
        a = old_paper(load('paper-fly', 0, 'three'), f, 0.8 * (1 - k))
        return a * (1 - k) + load('9.1', 0, 'three') * k
    if name == 'T10-11':
        return rise(ease(p), load('fly', 0), load('paper-fly', 0, 'three'))
    by = 'three' if (src / f'three-{name}-{f:04d}.png').exists() else 'blender'
    return load(name, f, by)


def one(job):
    global src, out
    src, out, name, f = job
    try:
        a = shot(name, f)
    except FileNotFoundError as e:
        return print('MISSING', name, f, Path(e.filename).name)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / f'{name}-{f:04d}.webp', quality=76, method=4)


def main(a, b, *want):
    src, out = Path(a), Path(b)
    out.mkdir(parents=True, exist_ok=True)
    plain = [m.groups() for q in sorted(src.glob('*.png')) if (m := re.match(r'(?:blender|three)-(.+)-(\d{4})\.png$', q.name)) and not m[1].startswith(('paper', 'rest', 'fly', 'spray', '8.3'))]
    made = [('1.2', 0), *(('2.2', f) for f in (6, 16, 30)), *((n, f) for n, fs in (('T2-3', (4, 11, 20)), ('T5-6', (0, 20, 30)), ('T7-8', (0, 13, 30)), ('8.3', (6, 18, 35, 50)), ('T8-9', (0, 12, 20)), ('T10-11', (0, 10, 20))) for f in fs)]
    jobs = [(src, out, n, f) for n, f in dict.fromkeys([(n, int(f)) for n, f in plain if n != '2.2'] + made) if not want or n in want]
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(one, jobs))


if __name__ == '__main__':
    main(*sys.argv[1:])
