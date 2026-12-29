"""Checks the KM's numbers without drawing anything: sizes, holes, bad faces, inside-out parts."""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from shape import closed, parts, shells, volume  # noqa: E402

OPEN = ('cockpit', 'engine', 'cruise', 'nozzle')      # skins with open ends on purpose
WANT = {'length': (92.0, 0.6), 'wingspan': (37.6, 0.6), 'tail span': (37.0, 0.4), 'height': (22.0, 0.6)}


def main():
    form = sys.argv[1] if len(sys.argv) > 1 else 'tail'
    p, bad = parts(form), []
    span = lambda names, k: max(v[k] for n in names for v in p[n].v) - min(v[k] for n in names for v in p[n].v)
    has = lambda s: [n for n in p if s in n]
    got = {'length': span(p, 0), 'wingspan': span(has('wing') + has('float'), 1), 'tail span': span(has('stabiliser'), 1), 'height': max(v[2] for n in has('stabiliser') for v in p[n].v) - min(v[2] for v in p['hull'].v)}
    for k, (w, tol) in WANT.items():
        ok = abs(got[k] - w) <= tol
        print(f'{k:10} {got[k]:6.2f} m   wanted {w}  {"ok" if ok else "OUT"}')
        if not ok:
            bad.append(k)
    for n, m in p.items():
        if any(c != c for v in m.v for c in v):
            bad.append(f'{n}: not a number')
        if len(m.f) != len(m.m):
            bad.append(f'{n}: materials do not match faces')
        open_edges = 0
        for s in shells(m):
            edges = Counter((f[i], f[(i + 1) % len(f)]) for f in (m.f[k] for k in s) for i in range(len(f)))
            open_edges += sum(1 for (a, b) in edges if (b, a) not in edges)
            if max(edges.values()) > 1:
                bad.append(f'{n}: faces disagree on direction')
            if volume(m, s) < -1e-6 and (closed(m, s) or not m.open):
                bad.append(f'{n}: inside out ({volume(m, s):.3f} m3)')
        if open_edges and not n.startswith(OPEN):
            bad.append(f'{n}: {open_edges} open edges')
    print(f'{len(p)} parts, {sum(len(m.f) for m in p.values()):,} faces')
    print('\n'.join(sorted(set(bad))) or 'no problems')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
