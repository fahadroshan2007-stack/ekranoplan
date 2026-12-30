"""Makes the pictures the site loads: finished frames, idle loops and film grain, as AVIF in two sizes. 2D only.

uv run --with numpy --with pillow render/finish.py <folder of rendered pngs> <site folder> [shot...]
Writes <site folder>/<width>/<shot>/<k>.avif. k counts the shot's frames, then five frames that run on past its end, then the endless loop.
Name shots to make only those.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import compose

SIZES = ((1600, 900, 44), (960, 540, 44))
RAW, GRAIN = 5, 6
# frames of movement in every shot, in the order of the story
STORY = {'1.1': 55, '1.2': 0, '1.3': 30, '2.1': 30, '2.2': 30, 'T2-3': 20, '3.1': 45, '3.2': 55, '3.3': 40, '4.1': 50, '4.2': 80, '4.3': 50, '5.1a': 30, '5.1b': 30, '5.1c': 30, '5.1d': 35, '5.2': 60, '5.3': 70,
         'T5-6': 30, '6.1': 80, '6.2': 65, '6.3': 80, '6.4': 80, '6.5': 90, '6.6': 95, '6.7': 110, '7.1': 70, '7.2': 168, '7.3': 65, '7.4': 130, '7.5': 65, '7.6': 65, 'T7-8': 30, '8.1': 30, '8.2': 0, '8.3': 160, 'T8-9': 20,
         '9.1': 40, '9.2': 50, '9.3': 50, '10.1': 30, '10.2': 55, '10.3': 20, 'T10-11': 20}
SPIN, LOOP, WAVES = 30, 30, 5                                           # Inspect mode: a full turn, and a loop for each wave height
PARTS = ('hull', 'wings', 'flaps', 'floats', 'front', 'nozzles', 'cruise', 'fin', 'rudder', 'stab', 'elevators')      # in the order of PARTS in shots.py
FILM = ('1.1', '1.2', '1.3', '2.2', '8.1', '8.2')                       # still pictures whose film grain keeps running
clean = compose.noise


def grainy(name, f, j):
    """The same picture with the next grain. Only the grain of this frame changes, never the marks baked into a print."""
    compose.noise = lambda seed, size=1.6: clean(seed + 7000 + 31 * j if seed in (100 + f, 300 + f, 7) else seed, size)
    try:
        return compose.shot(name, f)
    finally:
        compose.noise = clean


def save(a, site, name, k, quality=None):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    for w, h, q in SIZES:
        (im if w == im.width else im.resize((w, h), Image.LANCZOS)).save(site / str(w) / name / f'{k}.avif', quality=quality or q, speed=6)


def stills(site, name, n):
    """Small first and last pictures, shown only while the real ones are still on their way."""
    for tag, k in (('a', 0), ('b', n)):
        Image.open(site / '1600' / name / f'{k}.avif').convert('RGB').resize((480, 270), Image.LANCZOS).save(site / 'still' / f'{name}-{tag}.avif', quality=40, speed=4)


def job(j):
    src, site, name, kind, k = j
    compose.src = Path(src)
    site, n = Path(site), STORY.get(name, 0)
    try:
        if kind == 'inspect':
            if name == '11.s':
                save(compose.load(name, k), site, 'spin', k)
            elif name == '11.p':
                save(compose.load(name, k), site, 'part', PARTS[k])
            else:
                h, i = divmod(k, LOOP)
                a, at = compose.load(name, h * 36 + i), h * 36
                if i < 6:
                    q = compose.ease((i + 0.5) / 6)
                    a = compose.load(name, at + LOOP + i) * (1 - q) + a * q
                save(a, site, 'wave', f'{h}-{i}', 90)                      # only a step on the way: render/waves.py makes the site's pictures from these
        elif kind == 'frame':
            save(compose.shot(name, k), site, name, k)
        elif kind == 'open':                                           # the very first picture, resting under the title
            for i in range(GRAIN):
                save(grainy('1.1', 0, i), site, 'open', i)
        elif kind == 'film':
            for i in range(GRAIN):
                save(grainy(name, n, i), site, name, n + 1 + i)
        else:                                                          # see compose.loop: the first few are faded over by the ones that would have come next
            ink = name in compose.DRAWN
            long, fade = (compose.STEPS, 0) if ink else (compose.LONG.get(name, compose.LOOP), compose.FADE)
            a = compose.shot(name, n + k)
            if k < fade:
                q = compose.ease((k + 0.5) / fade)
                a = compose.shot(name, n + long + k) * (1 - q) + a * q
            save(a, site, name, n + 1 + (0 if ink else RAW) + k)
    except FileNotFoundError as e:
        return f'MISSING {name} {kind} {k} {Path(e.filename).name}'


def fresh(src, site, name, kind, k):
    """Already made from the newest render of the same frame."""
    if kind not in ('frame', 'loop'):
        return False
    n, ink = STORY[name], name in compose.DRAWN
    long, fade = (compose.STEPS, 0) if ink else (compose.LONG.get(name, compose.LOOP), compose.FADE)
    out = Path(site) / str(SIZES[-1][0]) / name / f'{k if kind == "frame" else n + 1 + (0 if ink else RAW) + k}.avif'
    need = [k] if kind == 'frame' else [n + k] + ([n + long + k] if k < fade else [])
    files = [Path(src) / f'{"three" if ink else "blender"}-{name}-{f:04d}.png' for f in need]
    return out.exists() and all(f.exists() and f.stat().st_mtime <= out.stat().st_mtime for f in files)


def main(src, site, *want):
    jobs = []
    for name, n in STORY.items():
        if want and name not in want:
            continue
        for w, _, _ in SIZES:
            (Path(site) / str(w) / name).mkdir(parents=True, exist_ok=True)
        loop, ink = name in compose.LENGTH or name in compose.DRAWN, name in compose.DRAWN
        jobs += [(src, site, name, 'frame', k) for k in range(n + 1 + (RAW if loop and not ink else 0))]
        jobs += [(src, site, name, 'loop', k) for k in range(compose.STEPS if ink else compose.LONG.get(name, compose.LOOP))] if loop else [(src, site, name, 'film', 0)] if name in FILM else []
        if name == '1.1':
            for w, _, _ in SIZES:
                (Path(site) / str(w) / 'open').mkdir(parents=True, exist_ok=True)
            jobs.append((src, site, name, 'open', 0))
    jobs = [j for j in jobs if not fresh(*j)]
    for name, folder, n in (('11.s', 'spin', SPIN), ('11.p', 'part', len(PARTS)), ('11.w', 'wave', LOOP * WAVES)):
        if want and name not in want:
            continue
        for w, _, _ in SIZES:
            (Path(site) / str(w) / folder).mkdir(parents=True, exist_ok=True)
        jobs += [(src, site, name, 'inspect', k) for k in range(n)]
    with ProcessPoolExecutor(10) as pool:
        bad = [m for m in pool.map(job, jobs, chunksize=4) if m]
    (Path(site) / 'still').mkdir(exist_ok=True)
    for name, n in STORY.items():
        if (not want or name in want) and all((Path(site) / '1600' / name / f'{k}.avif').exists() for k in (0, n)):
            stills(Path(site), name, n)
    print(len(jobs) - len(bad), 'done', len(bad), 'missing')
    print('\n'.join(bad[:12]))


if __name__ == '__main__':
    main(*sys.argv[1:])
