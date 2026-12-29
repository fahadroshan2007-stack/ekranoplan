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


def strike(age, hits, seed=11, voxel=0.24, lasts=0.8, drift=17.0):
    """Water thrown up where the craft hits a crest, as jets that arc, tear apart and fall back.

    hits: (x, y, length of hull that hits, outward sign, speed, share). Returns the density, the first cell, the cell size,
    and the fastest drops at the ends of the jets as (x, y, z).
    """
    r = np.random.default_rng(seed)
    pts, weight, tips = [], [], []
    for x0, y0, run, out, speed, share in hits:
        jets = int(260 * share)
        n = 1300
        turn = r.normal(0.15, 0.42, jets)[:, None]                     # mostly straight out from the side, some forwards
        rise = r.uniform(0.35, 1.25, jets)[:, None]
        push = speed * r.power(1.6, jets).clip(0.25)[:, None]
        born = r.uniform(0, lasts, jets)[:, None]
        along = born / lasts * run + r.normal(0, 0.8, jets)[:, None]     # the crest runs back along the hull
        a = age - born - r.uniform(0, 0.16, (jets, n))
        slow = r.uniform(0.12, 1.0, (jets, n)) ** 0.7                    # a jet stretches because its water leaves at different speeds
        thin = 0.07 + 0.42 * np.maximum(a, 0) * (1.2 - slow)
        travel = (1 - np.exp(-0.9 * np.maximum(a, 0))) / 0.9
        v = push * slow
        x = x0 - along - (drift - v * np.sin(turn) * 0.8) * travel + r.normal(0, 1, (jets, n)) * thin
        y = y0 + out * v * np.cos(turn) * np.cos(rise) * travel + r.normal(0, 1, (jets, n)) * thin
        z = v * np.sin(rise) * travel - 4.4 * np.maximum(a, 0) ** 2 + r.normal(0, 1, (jets, n)) * thin
        ok = (a > 0) & (z > -0.4)
        pts.append(np.stack([x[ok], y[ok], z[ok]], 1))
        weight.append(np.exp(-0.75 * a[ok]))
        far = ok & (slow > 0.9)
        tips.append(np.stack([x[far], y[far], z[far]], 1))
    p, w = np.concatenate(pts), np.concatenate(weight)
    if len(p) < 10:
        return None
    lo = np.floor(p.min(0) / voxel - 3) * voxel
    shape = np.ceil((p.max(0) - lo) / voxel + 3).astype(int)
    i = ((p - lo) / voxel).astype(int)
    d = np.bincount(np.ravel_multi_index(i.T, shape), w, int(np.prod(shape))).reshape(shape).astype(np.float32)
    d = 0.6 * soften(d, 1) + 0.4 * soften(d, 5)                        # dense cores with thinner mist around them
    cells = [lo[k] + np.arange(shape[k]) * voxel for k in range(3)]
    torn = look(raw(3, 3.0), cells[0] + drift * age, cells[1], cells[2], 14.0) + 0.6 * look(raw(2, 3.6), cells[0] + drift * age, cells[1], cells[2], 6.0)
    d = d * np.exp(0.9 * torn) * step(cells[2], -0.4, 0.2)
    d = 0.9 * (1 - np.exp(-d * 0.055))
    d[d < 0.012] = 0
    return d.astype(np.float32), tuple(float(v) for v in lo), voxel, np.concatenate(tips)


BOW = [(31, 2.4, 15, 1, 25.0, 1.0), (31, -2.4, 15, -1, 25.0, 1.0), (9, 18.9, 6, 1, 15.0, 0.3), (9, -18.9, 6, -1, 15.0, 0.3)]


if __name__ == '__main__':
    d, at, v = cloud(60.0, [(4, -18.4), (4, 18.4)], -20)
    d2, *_ = cloud(60.0 + v, [(4, -18.4), (4, 18.4)], -20)
    print('cells', d.shape, 'filled', round(float((d > 0).mean()), 3), 'max', round(float(d.max()), 2))
    print('moves back with the water:', round(float(np.corrcoef(d[41:-60].ravel()[::7], d2[40:-61].ravel()[::7])[0, 1]), 3))
