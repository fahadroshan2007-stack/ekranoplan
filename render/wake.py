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


def cloud(seconds, speed, tips, tail, length=240.0, voxel=0.45, power=1.0, gust=1.0, half=36.0, high=19.0):
    """Densities from 0 to 1, plus the place of the first cell. tips: (x, y) where each float leaves the water. tail: x where the hull does."""
    front = max([t[0] for t in tips] + [tail]) + 3
    xs = np.arange(front - length, front, voxel, dtype=np.float32)
    ys = np.arange(-half, half, voxel, dtype=np.float32)
    zs = np.arange(-0.6, high, voxel, dtype=np.float32)
    run = xs + speed * seconds                                         # position on the water, not on the craft
    a, b = raw(1, 3.6), raw(2, 3.6)
    big = look(a, run * 0.8, ys, zs, BOX * 1.55)
    small = np.abs(look(b, run + 7.7, ys + 3.1, zs * 1.1 + 5.0, BOX * 0.62))     # creases, which give the cauliflower look
    lumps = 0.62 * big + 0.9 * (small - 0.75)
    X, Y, Z = xs[:, None, None], ys[None, :, None], zs[None, None, :]
    up = np.maximum(Z, 0)
    fade = step(X, front - length, front - length * 0.55)              # gone before the end of the block, so no wall shows
    out = np.zeros((len(xs), len(ys), len(zs)), np.float32)

    def trail(x0, y0, wide, tall, grow, thick, spread=0.0, ragged=0.5):
        s = np.maximum(x0 - X, 0)
        w = 0.7 + wide * (1 - np.exp(-s / (grow * 1.5)))
        h = 0.5 + tall * (1 - np.exp(-s / grow))
        sway = 0.10 * w * np.sin(run / 13.0)[:, None, None]
        q = np.sqrt(((Y - y0 - np.sign(y0) * spread * s - sway) / w) ** 2 + (up / h) ** 2)
        body = 1 - q + ragged * lumps * step(s, 0, 14)
        d = step(body, 0.0, 0.42) * (0.30 + 0.70 * np.exp(-up / (0.35 * h)))
        return d * step(s, 0.0, 2.5) * np.exp(-s / 150) * thick
    for x0, y0 in tips:
        out = np.maximum(out, trail(x0, y0, 5.8, 9.5, 42, power, 0.02, 0.38))
    out = np.maximum(out, trail(tail, 0.0, 3.2, 3.4, 45, 0.34 * power, ragged=0.5))
    if gust:                                                           # torn sheets of mist under and behind the wing
        s = np.maximum(front + 6 - X, 0)
        h = 0.5 + 3.6 * (1 - np.exp(-s / 45))
        patch = look(a, run * 0.36 + 11, ys * 0.9 + 9, zs * 0.5, BOX * 1.2)
        low = step(patch + 0.35 * small, 0.35, 1.7) * np.exp(-(up / h) ** 1.6) * step(18.5 - np.abs(Y), 0, 5)
        out = np.maximum(out, 0.17 * gust * low * step(s, 4, 22) * np.exp(-s / 110))
    out *= fade * step(Z, -0.6, 0.0)
    out[out < 0.004] = 0
    return out, (float(xs[0]), float(ys[0]), float(zs[0])), voxel


if __name__ == '__main__':
    import sys
    import time
    t = time.time()
    d, at, v = cloud(1.0, 60, [(4, -18.4), (4, 18.4)], -20)
    print('cells', d.shape, 'filled', round(float((d > 0).mean()), 3), 'max', round(float(d.max()), 2), 'seconds', round(time.time() - t, 1))
    d2, *_ = cloud(1.0 + voxel_t if (voxel_t := v / 60) else 0, 60, [(4, -18.4), (4, 18.4)], -20)
    print('moves back with the water:', round(float(np.corrcoef(d[40:-60].ravel()[::7], d2[39:-61].ravel()[::7])[0, 1]), 3))
    if len(sys.argv) > 1:
        np.save(sys.argv[1], np.stack([d.sum(2).T[:, ::-1]]))
        np.save(sys.argv[1].replace('.npy', '-side.npy'), d[:, d.shape[1] // 2:, :].sum(1).T[::-1, ::-1])
