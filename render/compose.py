"""2D finishing: the satellite look, the five prints, the real photograph, and the changes between looks. No 3D, so it can run anywhere.

uv run --with pillow --with numpy render/compose.py <folder of rendered pngs> <out folder>
Reads <renderer>-<shot>-<frame>.png, writes <shot>-<frame>.webp. Every picture depends only on its frame number.
With `loops` as the third word it reads the frames past the end of each shot and writes its seamless idle loop, as frames and as one moving preview.
"""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).parent
W, H = 1600, 900
LOOP, FADE = 30, 6                                                     # frames in an idle loop, and how many extra ones are faded over its start
LONG = {'7.2': 60, '8.3': 60}                                          # a floating craft bobs slowly: 60 frames at 12 a second
LENGTH = {'2.1': 30, '6.1': 80, '6.2': 65, '6.3': 80, '6.4': 80, '6.5': 90, '6.6': 95, '6.7': 110, '7.1': 70, '7.2': 168, '7.5': 65, '7.6': 65, '8.3': 160}      # shots that have one
DRAWN, STEPS = {'3.1': 45, '3.2': 55, '3.3': 40, '4.1': 50, '4.2': 80, '4.3': 50, '5.1a': 30, '5.1b': 30, '5.1c': 30, '5.1d': 35, '5.2': 60, '5.3': 70, '9.1': 40, '9.2': 50, '9.3': 50, '10.1': 30, '10.2': 55, '10.3': 20}, 72      # drawings repeat exactly after 72 frames, played at 24 a second
FRAMES = {'1.1': 55, '1.3': 30, '2.1': 30, '2.2': 30, 'T2-3': 20, 'T5-6': 30, 'T7-8': 30, '8.3': 160, 'T8-9': 20, 'T10-11': 20}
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
    g = np.clip((g - q[0]) / max(q[1] - q[0], 1e-6), 0, 1) ** gamma             # a bare table is one flat grey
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
    base = im.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(24))     # nothing flat where the turned copies stop short
    for z, a in ((7.0, 0.8), (3.29, 1.0)):
        k, t = 1 / z, np.radians(147.6)
        c, s = np.cos(t) * k, np.sin(t) * k                            # from a place in the picture back to a place in the photograph
        cx, cy = 1028, 514
        m = (c, s, -c * cx - s * cy + 362, -s, c, s * cx - c * cy + 279)
        big = im.transform((W, H), Image.AFFINE, m, Image.BICUBIC)
        edge = Image.new('L', im.size)
        edge.paste(round(255 * a), (30, 30, im.width - 30, im.height - 30))              # a wide soft border, so no cut line shows
        mask = edge.filter(ImageFilter.GaussianBlur(14)).transform((W, H), Image.AFFINE, m, Image.BICUBIC)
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


def news(a):
    """The colour of an old film print: most of the colour gone, a little cold."""
    g = grey(a)[..., None]
    c = a * 0.42 + g * np.array([0.965, 1.0, 1.02]) * 0.58
    return np.clip((c - 0.5) * 1.06 + 0.5, 0, 1)


DIGITS = {'0': [[(.5, 0), (.12, .22), (.08, .7), (.42, 1), (.82, .8), (.9, .3), (.5, 0)]], '1': [[(.25, .22), (.58, 0), (.52, 1)]], '2': [[(.1, .22), (.5, 0), (.86, .24), (.5, .62), (.08, 1), (.92, .96)]],
          '4': [[(.62, 0), (.08, .66), (.95, .62)], [(.66, .34), (.62, 1)]], '7': [[(.08, .04), (.92, 0), (.4, 1)]], '8': [[(.55, .46), (.16, .24), (.5, 0), (.84, .22), (.5, .47), (.1, .74), (.48, 1), (.9, .74), (.55, .46)]]}
# where each print lies on the table: middle, width, turn, number. Uneven on purpose
TABLE = [(742, 232, 372, -8.0, '01'), (1156, 170, 318, 5.5, '02'), (1408, 372, 352, -12.5, '04'), (872, 612, 408, 6.5, '07'), (1262, 668, 366, -4.0, '08')]


def number(im, text, at, size, strength):
    """A pass number in white grease pencil."""
    big = Image.new('L', (im.width * 2, im.height * 2))
    d, r = ImageDraw.Draw(big), np.random.default_rng(int(text))
    for i, c in enumerate(text):
        for line in DIGITS[c]:
            pts = [(2 * (at[0] + (i * 0.72 + x * 0.52) * size + r.normal() * size * 0.012), 2 * (at[1] + y * size + r.normal() * size * 0.012)) for x, y in line]
            d.line(pts, fill=round(245 * strength), width=max(2, round(size * 0.30)), joint='curve')
    mark = big.resize(im.size, Image.LANCZOS)
    im.paste((16, 18, 18), (0, 0), mark.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(2)))      # a dark edge, so it reads over bright ground too
    im.paste((244, 243, 236), (0, 0), mark)


def prints(dock, p, frame):
    """Five passes over the same dock, scattered like photographs on a table, that slide together until they are one."""
    e = ease(seg(p, 0.30, 0.95))
    im = Image.fromarray((dock * 255).astype(np.uint8))
    sheet = Image.new('RGB', (W, H), (18, 20, 20))
    for i, (mx, my, wide, turn, text) in enumerate(TABLE):
        a = seg(p, i * 0.05, i * 0.05 + 0.10)
        if a <= 0:
            continue
        r = np.random.default_rng(20 + i)
        w, h = lerp(wide, W, e), lerp(wide * 0.76, H, e)
        cx, cy = lerp(mx, W / 2, e), lerp(my, H / 2, e)
        z = max(w / W, h / H) * lerp(r.uniform(1.12, 1.42), 1.0, e)                         # every pass was flown a little differently
        cw, ch = w / z, h / z
        lx, ly = lerp(985 + r.uniform(-70, 70), W / 2, e), lerp(500 + r.uniform(-45, 45), H / 2, e)
        crop = im.rotate(r.uniform(-9, 9) * (1 - e), Image.BICUBIC, center=(999, 500), fillcolor=(60, 62, 60)).crop((round(lx - cw / 2), round(ly - ch / 2), round(lx + cw / 2), round(ly + ch / 2))).resize((round(w), round(h)), Image.LANCZOS)
        g = np.asarray(crop, np.float32) / 255
        g = np.clip((g - 0.5) * lerp(r.uniform(0.75, 1.25), 1, e) + 0.5 + r.uniform(-0.10, 0.10) * (1 - e), 0, 1)
        rim = round(9 * (1 - e))
        if rim:
            g[:rim], g[-rim:], g[:, :rim], g[:, -rim:] = (0.87,) * 4
        one = Image.fromarray((g * 255).astype(np.uint8))
        if e < 0.6:
            number(one, text, (rim + 12, rim + 12) if text != '07' else (one.width - rim - 12 - 1.24 * 44, rim + 12), 44, 1 - seg(e, 0.2, 0.6))
        solid = Image.new('L', one.size, 255)
        tilt = turn * (1 - e)
        if tilt:
            one, solid = one.rotate(tilt, Image.BICUBIC, expand=True), solid.rotate(tilt, Image.BICUBIC, expand=True)
        a *= lerp(1, 1 / (i + 1), ease(seg(e, 0.15, 0.7)))                 # once they overlap, all five show through each other
        x, y = round(cx - one.width / 2), round(cy - one.height / 2)
        shade = Image.new('L', (W, H))
        shade.paste(solid.point(lambda v: round(v * 0.6 * a * (1 - e))), (x + 5, y + 8))
        sheet.paste((4, 5, 5), (0, 0), shade.filter(ImageFilter.GaussianBlur(9)))
        sheet.paste(one, (x, y), solid.point(lambda v: round(v * a)))
    return np.asarray(sheet, np.float32) / 255


def closer(a, k):
    """The same picture, enlarged k times about the middle of the craft."""
    im = Image.fromarray((a * 255).astype(np.uint8))
    x, y = 999 * (1 - 1 / k), 500 * (1 - 1 / k)
    return np.asarray(im.resize((W, H), Image.BICUBIC, (x, y, x + W / k, y + H / k)), np.float32) / 255


TOWED, TOW_SCALE, TOW_NOSE = 70, 6.8, 1176.0                          # last frame of 5.3, its pixels per metre, and where the bow is in it


def nearer(a, e):
    im, k = Image.fromarray((a * 255).astype(np.uint8)), exp_lerp(1, 10.2 / TOW_SCALE, e)
    x = TOW_NOSE - lerp(TOW_NOSE, 1468.2, e) / k                       # keeps the bow and the waterline in line all the way
    y = 610 - 610 / k
    return np.asarray(im.transform((W, H), Image.AFFINE, (1 / k, 0, x, 0, 1 / k, y), Image.BICUBIC), np.float32) / 255


def exp_lerp(a, b, t):
    return a * (b / a) ** t


def streaked(a, name, f):
    """The pull of acceleration: the edges of the view smear away from the point the craft is heading for."""
    q = src / f'blender-{name}-{f:04d}.json'
    hit = json.loads(q.read_text())['marks'].get('rush') if q.exists() else None
    if not hit:
        return a
    x, y, k = hit[0]
    x, y = min(2400, max(-800, x)), min(900, max(0, y))
    im, total = Image.fromarray((a * 255 + 0.5).astype(np.uint8)), np.zeros_like(a)
    n = 12
    for i in range(n):
        s = 1 + 0.055 * k * i / (n - 1)
        total += np.asarray(im.resize((W, H), Image.BILINEAR, (max(0, x - x / s) if x > 0 else 0, max(0, y - y / s), min(W, x + (W - x) / s) if x < W else W, min(H, y + (H - y) / s))), np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W]
    out = np.hypot((xx - 900) / 900, (yy - 450) / 560)
    m = (np.clip((out - 0.50) / 0.55, 0, 1) ** 1.3)[..., None]
    return a * (1 - m) + total / n * m


def shot(name, f):
    p = min(1.0, f / max(1, FRAMES.get(name, 1)))
    if name == '1.1':
        a = load('1.1', f)
        return recon(coarse(a, lerp(26, 1100, ease(p) ** 2.2)), f, 0.10)
    if name == '1.2':
        return np.clip(photo() + noise(7)[..., None] * 0.02, 0, 1)
    if name == '1.3':
        return recon(closer(load('1.3', 0), lerp(1, 1.04, ease(p))), f)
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
        a, near = load('paper-rest', 0, 'three'), ease(seg(p, 0, 0.30))
        if near < 1:                                                   # move in from the tow on the river until the hull lies in the home position
            a = nearer(load('5.3', TOWED, 'three'), near) * (1 - ease(seg(p, 0.10, 0.30))) + a * ease(seg(p, 0.10, 0.30))
        return rise(ease(seg(p, 0.30, 1)), load('rest', 0), a)
    if name == 'T7-8':
        k = 1 - ease(seg(p, 0, 0.75))
        return old_paper(rise(k, load('fly', 0), load('paper-fly', 0, 'three')), f, seg(p, 0.5, 0.9))
    if name == '8.1' or name == '8.2':
        return old_paper(load(name, f, 'three'), f, 0.8)
    if name == '8.3':
        k = ease(seg(f, 2, 20))                                        # the drawing floods, and the last flight is real
        return news(load('8.3', f)) if k >= 1 else rise(k, news(load('8.3', f)), old_paper(load('8.2', 0, 'three'), f, 0.8))
    if name == 'T8-9':
        k = ease(seg(p, 0.25, 0.9))
        a, w = old_paper(load('paper-fly', 0, 'three'), f, 0.8 * (1 - k)), ease(seg(p, 0, 0.4))
        if w < 1:
            a = rise(w, a, news(load('8.3', FRAMES['8.3'])))               # the sheet comes up over the floating craft
        return a * (1 - k) + load('9.1', 0, 'three') * k
    if name == 'T10-11':
        return rise(ease(p), load('fly', 0), load('paper-fly', 0, 'three'))
    by = 'three' if (src / f'three-{name}-{f:04d}.png').exists() else 'blender'
    return streaked(load(name, f, by), name, f)


def one(job):
    global src, out
    src, out, name, f = job
    try:
        a = shot(name, f)
    except FileNotFoundError as e:
        return print('MISSING', name, f, Path(e.filename).name)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / f'{name}-{f:04d}.webp', quality=76, method=4)


def loop(job):
    """The frames after the last one, made endless: the first few are faded over by the ones that would have come next.
    Craft and camera repeat exactly, so only water and spray are ever mixed."""
    global src, out
    src, out, name = job
    ink = name in DRAWN
    n, long, fade = (DRAWN[name], STEPS, 0) if ink else (LENGTH[name], LONG.get(name, LOOP), FADE)
    try:
        q = [shot(name, n + i) for i in range(long + fade)]
    except FileNotFoundError as e:
        return print('NO LOOP', name, Path(e.filename).name)
    for i in range(fade):
        k = ease((i + 0.5) / fade)
        q[i] = q[long + i] * (1 - k) + q[i] * k
    ims = [Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)) for a in q[:long]]
    for i, im in enumerate(ims):
        im.save(out / f'{name}-loop-{i:02d}.webp', quality=76, method=4)
    small = [im.resize((960, 540), Image.LANCZOS) for im in ims]
    small[0].save(out / f'{name}-loop.webp', save_all=True, append_images=small[1:], duration=83 if name in LONG else 42, loop=0, quality=70, method=3)
    step = [float(np.abs(a - b).mean()) for a, b in zip(q[:long], q[1:long] + q[:1])]
    print(name, 'change per frame', round(sum(step[:-1]) / (long - 1), 4), 'at the join', round(step[-1], 4))


def main(a, b, *want):
    src, out = Path(a), Path(b)
    out.mkdir(parents=True, exist_ok=True)
    if want[:1] == ('loops',):
        with ProcessPoolExecutor(3) as pool:
            return list(pool.map(loop, [(src, out, n) for n in (want[1:] or [*LENGTH, *DRAWN])]))
    plain = [m.groups() for q in sorted(src.glob('*.png')) if (m := re.match(r'(?:blender|three)-(.+)-(\d{4})\.png$', q.name)) and not m[1].startswith(('paper', 'rest', 'fly', 'spray', '8.3'))]
    made = [('1.2', 0), ('1.3', 30), *(('2.2', f) for f in (9, 16, 30)), *((n, f) for n, fs in (('T2-3', (4, 11, 20)), ('T5-6', (0, 5, 20, 30)), ('T7-8', (0, 13, 30)), ('8.3', (8, 40, 56, 72, 96, 160)), ('T8-9', (0, 3, 5, 12, 20)), ('T10-11', (0, 10, 20))) for f in fs)]
    jobs = [(src, out, n, f) for n, f in dict.fromkeys([(n, int(f)) for n, f in plain if n != '2.2' and int(f) <= (LENGTH | DRAWN).get(n, 9999)] + made) if not want or n in want]
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(one, jobs))


if __name__ == '__main__':
    main(*sys.argv[1:])
