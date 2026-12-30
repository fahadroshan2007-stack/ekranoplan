"""Three in-between pictures for every pair of wave heights, so the site never has to lay one picture over another.

uv run --with numpy --with opencv-python-headless --with "pillow>=11.3" render/waves.py <wave folder> <output folder> <width> [--only 0,7,15]
Reads <wave folder>/<height 0..4>-<loop 0..29>.avif and writes <output folder>/<0..16>-<0..29>.avif. Never makes pictures wider than the source.

The craft is rigid: it is cut out with a traced outline, its small movement between heights is measured, and both pictures are moved
to the same in-between position before they are mixed, so no edge can appear twice. Sea and spray follow dense optical flow.
The sky and horizon do not move between heights and are simply mixed.

Last, every picture is levelled: the renders let the craft sink onto the higher waves, and here the sea is raised to the craft instead,
so on screen the craft keeps its height while the water climbs.
"""
import argparse
import os
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HEIGHTS, LOOP, STEPS, QUALITY, SPEED = 5, 30, 4, 44, 6
# outline of the craft in height 0, loop 0, in pixels of a 960 wide picture
OUTLINE = [(219, 175), (242, 172), (340, 209), (375, 186), (395, 184), (372, 217), (387, 220), (389, 226), (380, 227), (401, 237), (424, 238), (437, 242), (435, 247), (426, 249), (429, 253),
           (465, 266), (512, 274), (560, 276), (620, 277), (670, 276), (735, 277), (784, 277), (787, 273), (800, 271), (825, 268), (866, 268), (877, 271), (877, 281), (858, 285), (878, 290),
           (900, 297), (920, 302), (932, 306), (922, 312), (900, 320), (877, 328), (840, 335), (790, 336), (715, 331), (680, 330), (665, 329), (640, 338), (625, 342), (577, 343), (505, 343),
           (495, 325), (492, 317), (470, 314), (412, 309), (375, 297), (364, 281), (334, 242), (324, 226), (297, 220)]
ANTENNAS = [((672.7, 265), (672.7, 278), 3.5), ((744, 266), (746, 278), 2.5)]
PIVOT = (600, 290)
# places on the craft, also in height 0, where what is left of the movement is measured
POINTS = [(905, 303), (862, 286), (825, 277), (866, 272), (790, 327), (740, 310), (745, 272), (672, 272), (640, 326), (515, 330), (375, 254), (415, 242), (385, 195), (340, 212), (250, 183)]
ORDER = (0, 1, 2, 4, 3)                                                # which render is shown at each step. The owner wants the wilder spray of the 3.1 m render at the top
TOP, LOW = 150, 370                                                    # levelling: rows between these move as one, the sky above and the water below give way
HORIZON = 229                                                          # nothing above this line is moved
SS = 4                                                                 # the outline is drawn this much larger, for a smooth edge


@lru_cache(maxsize=16)
def load(src, width, h, i):
    im = Image.open(Path(src) / f'{ORDER[h]}-{i}.avif').convert('RGB')
    if im.width < width:
        raise SystemExit(f'source is only {im.width} wide: not upscaling to {width}')
    if im.width > width:
        im = im.resize((width, width * 9 // 16), Image.LANCZOS)
    return np.asarray(im)


@lru_cache(maxsize=2)
def outline(width):
    k = width / 960
    m = np.zeros((width * 9 // 16 * SS, width * SS), np.uint8)
    cv2.fillPoly(m, [(np.array(OUTLINE) * k * SS).astype(np.int32)], 255, cv2.LINE_8)
    for a, b, w in ANTENNAS:
        cv2.line(m, tuple(int(v * k * SS) for v in a), tuple(int(v * k * SS) for v in b), 255, max(1, int(w * k * SS)))
    return cv2.resize(m, (width, width * 9 // 16), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def matrix(p, width):
    """(dx, dy, angle) at this width -> 3x3 matrix from height 0, loop 0 to that position."""
    dx, dy, a = p
    cx, cy = (v * width / 960 for v in PIVOT)
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, cx - c * cx + s * cy + dx], [s, c, cy - s * cx - c * cy + dy], [0, 0, 1]])


def params(m, width):
    cx, cy = (v * width / 960 for v in PIVOT)
    x, y, _ = m @ (cx, cy, 1)
    return np.array([x - cx, y - cy, np.arctan2(m[1, 0], m[0, 0])])


def warp(a, m, width, border=cv2.BORDER_REPLICATE):
    return cv2.warpAffine(a, m[:2], (width, width * 9 // 16), flags=cv2.INTER_CUBIC, borderMode=border)


def level(a, down, width):
    """The picture with everything around the craft moved up by `down`, stretched smoothly at the top and bottom so no edge is left bare."""
    height = width * 9 // 16
    y, k = np.arange(height, dtype=np.float32), width / 960
    ease = lambda v: (lambda c: c * c * (3 - 2 * c))(np.clip(v, 0, 1))
    y = y + down * ease(y / (TOP * k)) * (1 - ease((y - LOW * k) / (height - 1 - LOW * k)))
    x = np.arange(width, dtype=np.float32)
    return cv2.remap(a, np.broadcast_to(x, (height, width)).copy(), np.broadcast_to(y[:, None], (height, width)).copy().astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def sunk(places, h):
    """How much lower than at height 0 the craft sits at height h, averaged over the loop so that its rocking stays."""
    return float(places[h][:, 1].mean() - places[0][:, 1].mean())


# ---- movement of the craft ------------------------------------------------------------------
def edges(a):
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32)
    return cv2.GaussianBlur(cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)), (0, 0), 0.8)


def movement(a, b, ma, width):
    """The matrix that carries the craft of picture a onto the craft of picture b. ma: where the craft is in a."""
    k = width / 960
    ea, eb = edges(a), edges(b)
    # nose and front engines: spray never reaches them, so they give the first guess
    x0, y0 = ma[:2] @ (782 * k, 262 * k, 1)
    x0, y0, w, h, r = int(x0), int(y0), int(155 * k), int(80 * k), int(45 * k)
    found = cv2.matchTemplate(eb[y0 - r:y0 + h + r, x0 - r:x0 + w + r], ea[y0:y0 + h, x0:x0 + w], cv2.TM_CCOEFF_NORMED)
    _, _, _, (px, py) = cv2.minMaxLoc(found)
    guess = np.array([[1, 0, px - r], [0, 1, py - r]], np.float32)
    # then refine on nose, engines and hull front, with the float added where it matches
    solid = (cv2.dilate(warp(outline(width), ma, width, cv2.BORDER_CONSTANT), np.ones((int(5 * k) | 1,) * 2)) > 0.1).astype(np.uint8)
    front = solid.copy()
    front[:, :int((ma @ (730 * k, 290 * k, 1))[0])] = 0
    try:
        _, fine = cv2.findTransformECC(ea, eb, guess.copy(), cv2.MOTION_EUCLIDEAN, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 100, 1e-6), front, 3)
        if np.abs(fine[:, 2] - guess[:, 2]).max() > 12 * k or abs(fine[1, 0]) > 0.05:
            fine = guess
    except cv2.error:
        fine = guess
    return np.vstack([fine, [0, 0, 1]])


def track_first(src, width):
    """Where the craft is in loop picture 0 of every height, stepping up from height 0."""
    at = [np.eye(3)]
    for h in range(1, HEIGHTS):
        at.append(movement(load(src, width, h - 1, 0), load(src, width, h, 0), at[-1], width) @ at[-1])
    return at


def track_loop(job):
    src, width, h, m0 = job
    cv2.setNumThreads(1)
    base = load(src, width, h, 0)
    raw = np.array([params(movement(base, load(src, width, h, i), m0, width) @ m0, width) for i in range(LOOP)])
    # the craft rocks once per loop: keep only slow movement, so the measurement noise cannot make it tremble
    f = np.fft.rfft(raw, axis=0)
    f[4:] = 0
    return np.fft.irfft(f, LOOP, axis=0)


# The craft also pitches and rolls a little, so one turn and shift cannot fit nose and tail at once. What is left over is measured
# at the places above and spread smoothly between them, which bends one picture of the craft exactly onto the other.
def leftover(job):
    """For each loop picture and place: how far height h+1 still is from height h after the rigid movement, or nan where spray hides it."""
    src, width, h, places = job
    cv2.setNumThreads(1)
    k = width / 960
    w, hh, r = int(22 * k), int(15 * k), int(7 * k)
    out = np.full((LOOP, len(POINTS), 2), np.nan)
    for i in range(LOOP):
        ma, mb = (matrix(places[q][i], width) for q in (h, h + 1))
        ea, eb = edges(load(src, width, h, i)), edges(warp(load(src, width, h + 1, i), ma @ np.linalg.inv(mb), width))
        for n, (px, py) in enumerate(POINTS):
            x, y = (int(v) for v in ma[:2] @ (px * k, py * k, 1))
            got = cv2.matchTemplate(eb[y - hh - r:y + hh + r + 1, x - w - r:x + w + r + 1], ea[y - hh:y + hh + 1, x - w:x + w + 1], cv2.TM_CCOEFF_NORMED)
            _, score, _, (bx, by) = cv2.minMaxLoc(got)
            if score < 0.72 or not (0 < bx < 2 * r and 0 < by < 2 * r):
                continue
            d = []
            for l, c, q in (got[by, bx - 1:bx + 2], got[by - 1:by + 2, bx]):
                d.append(0.5 * (l - q) / (l - 2 * c + q) if l - 2 * c + q else 0)
            v = np.array([bx - r + d[0], by - r + d[1]])
            if np.hypot(*v) < 6 * k:
                out[i, n] = v
    return out


def steady(raw):
    """One slow curve round the loop for every place, fitted to the good measurements. Places seen too rarely are left out."""
    a = 2 * np.pi * np.arange(LOOP) / LOOP
    basis = np.stack([np.ones(LOOP), np.cos(a), np.sin(a), np.cos(2 * a), np.sin(2 * a)], 1)
    out = np.full_like(raw, np.nan)
    for n in range(raw.shape[1]):
        ok = ~np.isnan(raw[:, n, 0])
        if ok.sum() < 22:
            continue
        for c in range(2):
            v, use = raw[ok, n, c], np.ones(ok.sum(), bool)
            for _ in range(2):                                         # a second go without the wild ones
                fit = np.linalg.lstsq(basis[ok][use], v[use], rcond=None)[0]
                use = np.abs(basis[ok] @ fit - v) < 1.5
                if use.sum() < 12:
                    use[:] = True
            out[:, n, c] = np.clip(basis @ fit, v[use].min(), v[use].max())
    return out


def spread(vectors, m, width):
    """A smooth field over the whole picture from the vectors at the places, carried to where the craft is now."""
    k, height = width / 960, width * 9 // 16
    ok = ~np.isnan(vectors[:, 0])
    small = (width // 8, height // 8)
    if not ok.any():
        return np.zeros((height, width, 2), np.float32)
    at = (np.c_[np.array(POINTS)[ok] * k, np.ones(ok.sum())] @ m.T)[:, :2]
    y, x = np.mgrid[0:small[1], 0:small[0]] * 8.0 + 3.5
    d = (x[..., None] - at[:, 0]) ** 2 + (y[..., None] - at[:, 1]) ** 2
    w = np.exp(-(d - d.min(-1, keepdims=True)) / (2 * (45 * k) ** 2))
    return cv2.resize((w @ vectors[ok] / w.sum(-1, keepdims=True)).astype(np.float32), (width, height), interpolation=cv2.INTER_LINEAR)


def bend(a, m, field, width, border=cv2.BORDER_REPLICATE):
    """warp(a, m), then pushed along the field."""
    height = width * 9 // 16
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    x, y = x - field[..., 0], y - field[..., 1]
    n = np.linalg.inv(m).astype(np.float32)
    return cv2.remap(a, n[0, 0] * x + n[0, 1] * y + n[0, 2], n[1, 0] * x + n[1, 1] * y + n[1, 2], cv2.INTER_CUBIC, borderMode=border)


# ---- one in-between picture -----------------------------------------------------------------
def behind(a, mask, width):
    """The picture with the craft taken out, only so that the flow has something smooth to follow there."""
    hole = (cv2.dilate(mask, np.ones((int(9 * width / 960) | 1,) * 2)) > 0.02).astype(np.uint8)
    small = (width // 2, width * 9 // 32)
    fill = cv2.inpaint(cv2.resize(a, small, interpolation=cv2.INTER_AREA), cv2.resize(hole, small, interpolation=cv2.INTER_NEAREST), 4, cv2.INPAINT_TELEA)
    return np.where(hole[..., None] > 0, cv2.resize(fill, (a.shape[1], a.shape[0])), a)


def shape_at(width, places, rest, q, i):
    """The outline of the craft as it sits in height q, loop picture i."""
    m = matrix(places[q][i], width)
    field = sum((spread(rest[p][i], m, width) for p in range(q)), np.zeros((width * 9 // 16, width, 2), np.float32))
    return bend(outline(width), m, field, width, cv2.BORDER_CONSTANT).clip(0, 1), field


def flows(src, width, places, rest, h, i):
    """Flow of sea and spray from height h to h+1 and back, at one loop index."""
    out = []
    a, b = (behind(load(src, width, q, i), shape_at(width, places, rest, q, i)[0], width) for q in (h, h + 1))
    ga, gb = (cv2.cvtColor(q, cv2.COLOR_RGB2GRAY) for q in (a, b))
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    dis.setFinestScale(1)
    for one, two in ((ga, gb), (gb, ga)):
        out.append(cv2.GaussianBlur(dis.calc(one, two, None), (0, 0), 5 * width / 960))
    return out


def pair(job):
    """All in-betweens of heights h and h+1 at loop index i."""
    src, out, width, places, rest, h, i = job
    cv2.setNumThreads(1)
    k, height = width / 960, width * 9 // 16
    # averaged with the neighbouring loop pictures, so that the sea cannot flicker from one to the next
    near = [flows(src, width, places, rest, h, (i + d) % LOOP) for d in (-1, 0, 1)]
    ab, ba = (np.average([n[q] for n in near], axis=0, weights=(1, 2, 1)).astype(np.float32) for q in (0, 1))
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    rise = np.clip((y - (HORIZON + 3) * k) / (55 * k), 0, 1)[..., None]
    ab, ba = ab * rise, ba * rise
    pics, masks, crafts = [], [], []
    for q in (h, h + 1):
        mask, before = shape_at(width, places, rest, q, i)
        pics.append(load(src, width, q, i).astype(np.float32))
        crafts.append(matrix(places[q][i], width))
        masks.append(mask)
        if q == h:
            behind_field = before
    taken = [cv2.GaussianBlur(cv2.dilate(m, np.ones((int(7 * k) | 1,) * 2)), (0, 0), 1.2 * k) for m in masks]
    for n in range(1, STEPS):
        t = n / STEPS
        sea, total, plain, open_ = 0, 0, 0, []
        for pic, mask, flow, part, share in ((pics[0], taken[0], ab, t, 1 - t), (pics[1], taken[1], ba, 1 - t, t)):
            mx, my = x - part * flow[..., 0], y - part * flow[..., 1]
            moved = cv2.remap(pic, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            free = 1 - cv2.remap(mask, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).clip(0, 1)
            weight = (share * free)[..., None]
            sea, total, plain = sea + weight * moved, total + weight, plain + share * moved
            open_.append(free)
        sea = sea / np.maximum(total, 1e-4)
        # where the craft has just left or not yet arrived in both pictures, fill from the surroundings
        none = (np.maximum(*open_) < 0.05).astype(np.uint8)
        sea = np.where(total > 0.02, sea, plain).clip(0, 255)
        now = matrix((1 - t) * places[h][i] + t * places[h + 1][i], width)
        left = spread(rest[h][i], now, width)
        shape = bend(outline(width), now, behind_field + t * left, width, cv2.BORDER_CONSTANT).clip(0, 1)
        hidden = none * (shape < 0.5)
        sea = (sea + 0.5).astype(np.uint8)
        if hidden.any():
            sea = cv2.inpaint(sea, hidden.astype(np.uint8), 3, cv2.INPAINT_TELEA)
        # both pictures of the craft moved to the same place, then mixed
        moved = [bend(p, now @ np.linalg.inv(m), part * left, width) for p, m, part in zip(pics, crafts, (t, t - 1))]
        craft = ((1 - t) * moved[0] + t * moved[1]).clip(0, 255)
        alpha = cv2.GaussianBlur(cv2.dilate(shape, np.ones((int(3 * k) | 1,) * 2)), (0, 0), 0.7 * k)[..., None]
        done = (craft * alpha + sea * (1 - alpha) + 0.5).clip(0, 255).astype(np.uint8)
        done = level(done, (1 - t) * sunk(places, h) + t * sunk(places, h + 1), width)
        Image.fromarray(done).save(Path(out) / f'{h * STEPS + n}-{i}.avif', quality=QUALITY, speed=SPEED)


def plain(job):
    src, out, width, h, i, down = job
    cv2.setNumThreads(1)
    Image.fromarray(level(load(src, width, h, i), down, width)).save(Path(out) / f'{h * STEPS}-{i}.avif', quality=QUALITY, speed=SPEED)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('src')
    a.add_argument('out')
    a.add_argument('width', type=int)
    a.add_argument('--only', help='loop indexes to make, for test runs')
    a = a.parse_args()
    src, out, width = a.src, Path(a.out), a.width
    out.mkdir(parents=True, exist_ok=True)
    only = [int(v) for v in a.only.split(',')] if a.only else list(range(LOOP))
    workers = max(1, (os.cpu_count() or 4) - 2)
    with ProcessPoolExecutor(workers) as pool:
        first = track_first(src, width)
        places = list(pool.map(track_loop, [(src, width, h, first[h]) for h in range(HEIGHTS)]))
        for h, p in enumerate(places):
            print(f'height {h}: craft moved x {p[:, 0].mean():+.1f} y {p[:, 1].mean():+.1f} (loop range {np.ptp(p[:, 1]):.1f}) angle {np.degrees(p[:, 2].mean()):+.2f}', flush=True)
        list(pool.map(plain, [(src, str(out), width, h, i, sunk(places, h)) for h in range(HEIGHTS) for i in only]))      # the rendered pictures themselves are only levelled
        rest = [steady(r) for r in pool.map(leftover, [(src, width, h, places) for h in range(HEIGHTS - 1)])]
        for h, r in enumerate(rest):
            print(f'heights {h}-{h + 1}: {int((~np.isnan(r[0, :, 0])).sum())} places seen, largest bend {np.nanmax(np.hypot(*r.transpose(2, 0, 1))):.1f}', flush=True)
        for h in range(1, HEIGHTS - 1):                                # hidden by spray: it rocks as it did one step lower
            rest[h] = np.where(np.isnan(rest[h]), rest[h - 1], rest[h])
        list(pool.map(pair, [(src, str(out), width, places, rest, h, i) for h in range(HEIGHTS - 1) for i in only]))
    print(len(only) * ((HEIGHTS - 1) * STEPS + 1), 'pictures')


if __name__ == '__main__':
    main()
