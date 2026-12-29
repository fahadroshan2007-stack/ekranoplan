"""Works out the spray cloud and gusts behind the craft as a block of densities. Plain numpy, so it runs without Blender.

Shape taken from photographs of the KM at speed: two thick white plumes that start at the back of the wingtip floats
and roll up as they age, a thinner trail behind the hull, and low mist torn off the water by the jets under the wing.
Everything is stuck to the water and the craft leaves it behind, so a frame depends only on its time.
"""
import numpy as np

BOX = 48.0                                             # metres before the raw noise repeats
N = 96


def raw(seed, fall):
    """A periodic block of soft noise with detail at every size, mean 0 and spread 1."""
    r = np.random.default_rng(seed)
    k = np.fft.fftfreq(N) * N
    kz = np.fft.rfftfreq(N) * N
    d = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + kz[None, None, :] ** 2)
    d[0, 0, 0] = 1
    f = np.fft.rfftn(r.standard_normal((N, N, N))) * np.where(d < 1.5, 0, d ** (-fall / 2)) * (d < N / 2.2)
    a = np.fft.irfftn(f, s=(N, N, N), axes=(0, 1, 2))
    return ((a - a.mean()) / a.std()).astype(np.float32)


def look(block, x, y, z, size):
    """Read the noise at grid lines x, y, z (metres), smoothly, with the block repeated every `size` metres."""
    for axis, c in enumerate((x, y, z)):
        p = np.asarray(c, dtype=np.float64) / size * N
        i = np.floor(p).astype(int)
        t = (p - i).astype(np.float32)
        t = t.reshape([-1 if k == axis else 1 for k in range(3)])
        block = np.take(block, i % N, axis) * (1 - t) + np.take(block, (i + 1) % N, axis) * t
    return block


def step(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cloud(slid, tips, tail, length=240.0, voxel=0.45, power=1.0, gust=1.0, half=36.0, high=19.0, tall=1.0):
    """Densities from 0 to 1, plus the place of the first cell. slid: metres of water that have gone past so far.
    tips: (x, y) where each float leaves the water. tail: x where the hull does."""
    front = max([t[0] for t in tips] + [tail]) + 3
    xs = np.arange(front - length, front, voxel, dtype=np.float32)
    ys = np.arange(-half, half, voxel, dtype=np.float32)
    zs = np.arange(-0.6, high, voxel, dtype=np.float32)
    run = xs + slid                                                    # position on the water, not on the craft
    a, b = raw(1, 3.6), raw(2, 3.1)
    big = look(a, run * 0.8, ys, zs, BOX * 1.55)
    small = np.abs(look(b, run + 7.7, ys + 3.1, zs * 1.1 + 5.0, BOX * 0.62))     # creases, which give the cauliflower look
    fine = look(b, run * 0.8 + 1.3, ys + 9.0, zs + 2.0, BOX * 0.22)
    thread = np.abs(look(b, run * 0.30 + 3.0, ys * 1.15, zs * 0.8 + 21.0, BOX * 0.30))    # water leaves in long threads, drawn out along the track
    X, Y, Z = xs[:, None, None], ys[None, :, None], zs[None, None, :]
    up = np.maximum(Z, 0)
    fade = step(X, front - length, front - length * 0.55)              # gone before the end of the block, so no wall shows
    out = np.zeros((len(xs), len(ys), len(zs)), np.float32)

    def trail(x0, y0, wide, tall, grow, thick, spread=0.0, ragged=0.5):
        s = np.maximum(x0 - X, 0)
        old = step(s, 8, 60)                                           # young spray is torn threads, old spray has rolled up into billows
        lumps = 0.62 * big * (0.35 + 0.65 * old) + 0.9 * (small - 0.75) * (0.3 + 0.7 * old) + 0.55 * fine + 1.15 * (thread - 0.75) * (1.15 - 0.75 * old)
        w = 0.6 + wide * (1 - np.exp(-s / (grow * 1.5)))
        h = 0.35 + tall * (1 - np.exp(-(s / grow) ** 1.25))            # stays low at first, then climbs
        sway = 0.10 * w * np.sin(run / 13.0)[:, None, None]
        q = np.sqrt(((Y - y0 - np.sign(y0) * spread * s - sway) / w) ** 2 + (up / h) ** 2)
        body = 1 - q + ragged * lumps * step(s, 0, 9)
        core = step(body, 0.02, 0.17)                                  # a crisp edge
        haze = 0.10 * step(body, -0.35, 0.10)                          # and a little fine mist outside it
        d = np.maximum(core * (0.35 + 0.65 * step(body, 0.05, 0.6)), haze) * (0.35 + 0.65 * np.exp(-up / (0.40 * h)))
        return d * step(s, 0.0, 2.0) * np.exp(-s / 150) * thick
    for x0, y0 in tips:
        out = np.maximum(out, trail(x0, y0, 5.6, 9.5 * tall, 42, power, 0.02, 0.42))
    out = np.maximum(out, trail(tail, 0.0, 3.2, 3.4 * tall, 45, 0.34 * power, ragged=0.5))
    if gust:                                                           # torn sheets of mist under and behind the wing
        s = np.maximum(front + 6 - X, 0)
        h = 0.5 + 3.6 * (1 - np.exp(-s / 45))
        patch = look(a, run * 0.36 + 11, ys * 0.9 + 9, zs * 0.5, BOX * 1.2)
        low = step(patch + 0.35 * small + 0.25 * (thread - 0.7), 0.45, 1.5) * np.exp(-(up / h) ** 1.6) * step(18.5 - np.abs(Y), 0, 5)
        out = np.maximum(out, 0.15 * gust * low * step(s, 4, 22) * np.exp(-s / 110))
    out *= fade * step(Z, -0.6, 0.0)
    out[out < 0.004] = 0
    return out, (float(xs[0]), float(ys[0]), float(zs[0])), voxel


def beads(slid, tips, seed, count=60000, power=1.0):
    """Loose drops around the young part of each plume, as (x, y, z, radius). Each drop belongs to the water, so it slides back with it."""
    r = np.random.default_rng(seed)
    span, out = 75.0, []
    for x0, y0 in tips:
        n = count // len(tips)
        born = r.uniform(0, span, n)
        s = (born + slid) % span                                       # metres behind the float
        s = s * r.power(1.4, n)
        side, lift = r.normal(0, 1, n), np.abs(r.normal(0, 1, n))
        w, h = 0.5 + 4.6 * (1 - np.exp(-s / 40)), 0.3 + 6.2 * (1 - np.exp(-(s / 34) ** 1.2))
        z = lift * h * 0.75 * power
        keep = r.uniform(0, 1, n) < np.exp(-s / 32) * step(s, 0.0, 1.0)
        out.append(np.stack([x0 - s, y0 + side * w * 0.72, z + 0.05, (0.010 + 0.032 * r.random(n) ** 4)], 1)[keep])
    return np.concatenate(out)


def soften(d, times=1):
    for _ in range(times):
        for axis in range(3):
            d = (np.roll(d, 1, axis) + 2 * d + np.roll(d, -1, axis)) / 4
    return d


def along(v, seed, size):
    """Smooth random values from 0 to 1 along a line, one new value every `size` metres."""
    q = np.asarray(v, np.float64) / size
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    r = np.random.default_rng(seed).random(4096)
    return r[i % 4096] * (1 - f) + r[(i + 1) % 4096] * f


def thrown(now, gone, sources, voxel=0.22, life=2.4, foam=0.0, seed=11, jets=8, beads=170, step_t=1 / 240, blur=0.0):
    """Water thrown up wherever the craft hits the sea.

    Every drop leaves the hull at one moment, flies as gravity and air drag say, and stays with the water while the craft runs on.
    now: seconds. gone(times): metres of water that have passed by then. sources: dicts with
      x, y      where the hull meets the water (metres from the craft's origin), run: length of hull that hits at once
      out       side it is thrown to, 1 or -1. speed: metres a second of the fastest water. rise: angle above the water, degrees
      power     function of the times, 0 (clear of the water) to 1 (a full hit)
    blur: seconds the shutter is open, which draws moving water out into streaks.
    Returns the density, the first cell, the cell size and the loose drops as (x, y, z, radius). None if the craft is clear of the water.
    """
    first, last = int(np.ceil((now - life) / step_t)), int(np.floor(now / step_t))
    ks = np.arange(first, last + 1)
    born = ks * step_t
    slid, slid_now = np.asarray(gone(born), np.float64), float(gone(np.array([now]))[0])
    pts, weight, drops = [], [], []
    for index, q in enumerate(sources):
        power = np.clip(np.asarray(q['power'](born), np.float64), 0, 1)
        live = np.flatnonzero(power > 0.03)
        if not len(live):
            continue
        out = []
        for i in live:                                                 # each moment has its own dice, so a drop is the same drop in every frame
            out.append(np.random.default_rng((seed + index, int(ks[i]) + 100000)).random((jets, 6 + 5 * beads)).astype(np.float32))
        r = np.concatenate(out)                                        # one row per jet
        rows = np.repeat(live, jets)
        a = (now - born[rows])[:, None]
        hit = power[rows][:, None]
        reach = 0.55 + 0.75 * along(slid[rows] + 3.1 * r[:, 0], seed + 40 + index, 1.7)[:, None]      # the edge of the sheet breaks into fingers
        reach = reach * (0.55 + 0.6 * r[:, 1:2] ** 1.5)      # a few jets go much further than the rest
        lift = np.radians(q.get('rise', 50) + q.get('spread', 30) * (r[:, 2:3] - 0.5) + 16 * (along(slid[rows], seed + 60 + index, 5.0)[:, None] - 0.5))
        fan = np.radians(60 * (r[:, 3:4] - 0.5))
        u, g1, g2, g3, kind = (r[:, 6 + k * beads:6 + (k + 1) * beads] for k in range(5))
        slow = 0.06 + 0.94 * u ** 0.75                                 # a jet stretches because its water leaves at different speeds
        v = q['speed'] * np.sqrt(hit) * reach * slow
        mist = kind < 0.22
        drag = np.where(mist, 1.5, 0.35)
        go = (1 - np.exp(-drag * a)) / drag
        wide = 0.07 + np.where(mist, 0.95, 0.25) * a * (0.35 + 0.65 * slow)
        bell = lambda g: np.log(np.clip(g, 1e-3, 1 - 1e-3) / (1 - np.clip(g, 1e-3, 1 - 1e-3))) * 0.55
        carried = q.get('carry', 0.12) * q['speed'] * slow
        x = q['x'] - q.get('run', 4) * r[:, 4:5] - (slid_now - slid[rows])[:, None] + (v * np.cos(lift) * np.sin(fan) + carried) * go + bell(g1) * wide
        y = q['y'] + q['out'] * v * np.cos(lift) * np.cos(fan) * go + bell(g2) * wide
        z = (v * np.sin(lift) + 9.8 / drag) * go - 9.8 * a / drag + bell(g3) * wide * 0.8
        if blur:
            left = np.exp(-drag * a)
            speed = ((v * np.cos(lift) * np.sin(fan) + carried) * left, q['out'] * v * np.cos(lift) * np.cos(fan) * left, (v * np.sin(lift) + 9.8 / drag) * left - 9.8 / drag)
            when = (g3 * 4483 % 1 - 0.5) * blur
            x, y, z = x + speed[0] * when, y + speed[1] * when, z + speed[2] * when
        w = hit * np.exp(-0.7 * a) * step(-a, -life, -0.6 * life)      # gone before its birth drops out of the count
        up = z > -0.25
        w = np.broadcast_to(w, z.shape)
        pts.append(np.stack([x[up], y[up], z[up]], 1))
        weight.append(w[up])
        if foam:                                                       # what has fallen back lies on the water as foam
            down = ~up & (a > 0.3)
            pts.append(np.stack([x[down] + 2.2 * bell(g1)[down] * 0.5, y[down] + 2.2 * bell(g2)[down] * 0.5, 0.35 * g3[down]], 1))
            weight.append(foam * w[down])
        pick, big = g1 * 7919 % 1, g2 * 6007 % 1                       # fixed for each drop, so none of them flickers
        loose = up & ~mist & (slow > 0.65) & (z > 0.1) & (pick < 0.40 * np.minimum(1, 1.6 * w))
        size = 0.016 + 0.065 * big[loose] ** 3
        for back in ((-0.375, -0.125, 0.125, 0.375) if blur else (0,)):
            drops.append(np.stack([c[loose] + (speed[i][loose] * back * blur if blur else 0) for i, c in enumerate((x, y, z))] + [size], 1))
    if not pts or sum(len(q) for q in pts) < 50:
        return None
    p, w = np.concatenate(pts), np.concatenate(weight)
    lo = np.floor(p.min(0) / voxel - 3) * voxel
    shape = np.ceil((p.max(0) - lo) / voxel + 4).astype(int)
    i = ((p - lo) / voxel).astype(int)
    d = np.bincount(np.ravel_multi_index(i.T, shape), w, int(np.prod(shape))).reshape(shape).astype(np.float32)
    d *= (0.24 / voxel) ** 3 * 540000 / (jets * beads / step_t)        # the same thickness whatever the cell size or number of drops
    d = 0.85 * soften(d, 1) + 0.15 * soften(d, 4)
    cells = [lo[k] + np.arange(shape[k]) * voxel for k in range(3)]
    torn = look(raw(3, 3.0), cells[0] + slid_now, cells[1], cells[2], 11.0) + 0.6 * look(raw(2, 3.6), cells[0] + slid_now, cells[1], cells[2], 5.0)
    d = d * np.exp(1.1 * torn) * step(cells[2], -0.5, 0.15)
    d = 0.95 * (1 - np.exp(-np.maximum(d - 0.18, 0) * 0.30))           # thin haze is dropped, so the edges stay those of water
    d[d < 0.012] = 0
    return d.astype(np.float32), tuple(float(v) for v in lo), voxel, np.concatenate(drops)


if __name__ == '__main__':
    d, at, v = cloud(60.0, [(4, -18.4), (4, 18.4)], -20)
    d2, *_ = cloud(60.0 + v, [(4, -18.4), (4, 18.4)], -20)
    print('cells', d.shape, 'filled', round(float((d > 0).mean()), 3), 'max', round(float(d.max()), 2))
    print('moves back with the water:', round(float(np.corrcoef(d[41:-60].ravel()[::7], d2[40:-61].ravel()[::7])[0, 1]), 3))
    U = 54.0
    pulse = lambda q: np.exp(-((q - 1.0) / 0.12) ** 2)
    for age in (0.1, 0.4, 0.8, 1.3):
        d, at, v, loose = thrown(1.0 + age, lambda q: U * np.asarray(q), [dict(x=31, y=2.4 * s, out=s, speed=22, run=6, power=pulse) for s in (-1, 1)])
        deep = d.sum(1) * v * 2.2                                      # how many times over the light is stopped, seen from the side
        solid = np.argwhere(deep > 1.5)
        print('age', age, 'cells', d.shape, 'thickest', round(float(deep.max()), 1), 'white from x', round(at[0] + solid[:, 0].min() * v), 'to', round(at[0] + solid[:, 0].max() * v), 'top', round(at[2] + solid[:, 1].max() * v, 1), 'drops', len(loose))
