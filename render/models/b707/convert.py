"""Turns the FlightGear 707 into the plain numbers the renderer reads. See README.md for where it comes from and its licence."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).parent
LEAVE = ('gear', 'nosewheel', 'nonones', 'inner', 'ngdoor', 'mgdoor', 'lhdoor', 'rhdoor', 'probe', 'antenaasa', 'exhaustheat', 'enginediskfast')
POD = 1.9                                                              # their engine reaches this far ahead of its own zero point


def read(path):
    """All solid faces of an AC3D file as (name, points, faces). A face is (point numbers, texture places)."""
    lines, out, i = path.read_text(errors='replace').splitlines(), [], 0

    def node(off):
        nonlocal i
        name, loc, pts, faces, kind = '', (0, 0, 0), [], [], 0
        while i < len(lines):
            key, _, rest = lines[i].partition(' ')
            i += 1
            if key == 'name':
                name = rest.strip('"')
            elif key == 'loc':
                loc = tuple(map(float, rest.split()))
            elif key == 'data':
                i += 1
            elif key == 'numvert':
                pts = [tuple(map(float, q.split()[:3])) for q in lines[i:i + int(rest)]]
                i += int(rest)
            elif key == 'SURF':
                kind = int(rest, 16)
            elif key == 'refs':
                refs = [q.split() for q in lines[i:i + int(rest)]]
                i += int(rest)
                if kind & 15 == 0 and len(refs) > 2:
                    faces.append(([int(q[0]) for q in refs], [(float(q[1]), float(q[2])) for q in refs]))
            elif key == 'kids':
                at = tuple(a + b for a, b in zip(off, loc))
                if faces:
                    out.append((name, [tuple(a + b for a, b in zip(p, at)) for p in pts], faces))
                for _ in range(int(rest)):
                    i += 1
                    node(at)
                return
    while not lines[i].startswith('OBJECT'):
        i += 1
    i += 1
    node((0, 0, 0))
    return out


def main():
    parts = {n: (v, f) for n, v, f in read(HERE / 'source/707-707.ac') if not any(w in n.lower() for w in LEAVE) or n == 'fuselage'}
    x = [p[0] for n in ('nose', 'fuselage', 'elevwing', 'vertstab') for p in parts[n][0]]
    front, size = min(x), 46.6 / (max(x) - min(x))
    low = min(p[1] for p in parts['fuselage'][0])
    tip = max(abs(p[2]) for p in parts['wing'][0]) * size
    out = {}
    for n, (v, f) in parts.items():
        q = []
        for a, up, side in v:                                          # theirs: x aft, y up, z to port. Ours: x forward, y to port, z up
            s = side * size
            if abs(s) > 3 and n not in ('elevwing', 'lhelevator', 'rhelevator'):
                s = (3 + (abs(s) - 3) * (43.4 / 2 - 3) / (tip - 3)) * (1 if s > 0 else -1)
            q.append((round(-(a - front) * size * 1000), round(s * 1000), round((up - low) * size * 1000)))
        out[n] = {'v': q, 'f': [r for r, _ in f], 'uv': [[round(c, 4) for c in p] for _, u in f for p in u]}
    struts, k = out['engineSupport']['v'], 0
    for lo, hi in ((6000, 12000), (12000, 18000)):                     # hang an engine under each strut, its lip just ahead of the strut
        for side in (1, -1):
            mine = [p for p in struts if lo < side * p[1] < hi]
            nose, y, z, k = max(p[0] for p in mine) / 1000 + 0.75, sum(p[1] for p in mine) / len(mine) / 1000, min(p[2] for p in mine) / 1000 - 0.42, k + 1
            for n, v, f in read(HERE / 'source/707-PWJT4.ac'):
                if not any(w in n.lower() for w in ('heat', 'fast')):
                    out[f'pod{k}_{n}'] = {'v': [(round((nose - (a + POD) * size) * 1000), round((y + s * size) * 1000), round((z + up * size) * 1000)) for a, up, s in v], 'f': [r for r, _ in f], 'uv': [[round(c, 4) for c in p] for _, u in f for p in u]}
    (HERE / 'b707.json').write_text(json.dumps(out, separators=(',', ':')))
    im = Image.open(HERE / 'source/707-707.png').convert('RGB')
    d = ImageDraw.Draw(im)
    for box in ((168, 9, 334, 25), (686, 119, 850, 134), (900, 68, 1018, 94), (428, 220, 544, 240), (518, 264, 634, 285), (36, 502, 172, 562), (396, 502, 530, 562)):
        d.rectangle(box, fill=im.getpixel((box[0] - 4, (box[1] + box[3]) // 2)))
    im.save(HERE / 'b707.png')
    for k in range(3):
        a = [p[k] / 1000 for q in out.values() for p in q['v']]
        print('xyz'[k], round(min(a), 2), round(max(a), 2))
    print(len(out), 'parts', sum(len(q['f']) for q in out.values()), 'faces')

if __name__ == '__main__':
    main()
