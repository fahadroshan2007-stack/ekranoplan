"""Brings rendered frames down from the GitHub releases. No sign-in and no API calls.

python cloud/fetch.py                     every frame the site uses (cloud/frames.tsv), linked into out/all
python cloud/fetch.py <release> [--wait]  a whole batch, as listed in cloud/batches/q-<release>.json
                                          --wait first waits (up to 8 h) until the batch for cloud/batches/c-<release>.txt is saved
OUT=<folder> changes where out/ is. Files already there are skipped.
"""
import collections, json, os, shutil, sys, tarfile, tempfile, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get('OUT', ROOT / 'out'))
URL = 'https://github.com/fahadroshan2007-stack/ekranoplan/releases/download'


def get(url, to=None):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'generic-client'}), timeout=180) as r:
                if to is None:
                    return r.read()
                with open(str(to) + '.part', 'wb') as f:
                    shutil.copyfileobj(r, f)
            os.replace(str(to) + '.part', to)
            return True
        except Exception as e:
            if getattr(e, 'code', 0) == 404 or attempt == 3:
                return None
            time.sleep(5 * (attempt + 1))


def release(name, files):
    folder = OUT / 'final' / name
    folder.mkdir(parents=True, exist_ok=True)
    need = {f for f in files if not (folder / f).exists()}
    if not need:
        return []
    bundles = get(f'{URL}/{name}/bundles.txt')
    if bundles:
        for b in bundles.decode().split():
            if not need:
                break
            with tempfile.TemporaryDirectory(dir=folder) as d:
                tar = Path(d) / b
                if not get(f'{URL}/{name}/{b}', tar):
                    continue
                with tarfile.open(tar) as t:
                    for m in t.getmembers():
                        base = os.path.basename(m.name)
                        if m.isfile() and base in need:
                            (folder / base).write_bytes(t.extractfile(m).read())
                            need.discard(base)
    else:
        with ThreadPoolExecutor(8) as p:
            list(p.map(lambda f: get(f'{URL}/{name}/{f}', folder / f), sorted(need)))
    return sorted(f for f in files if not (folder / f).exists())


def listed(name):
    files = []
    for j in json.loads((ROOT / 'cloud/batches' / f'q-{name}.json').read_text())['jobs']:
        for item in j['items'].split():
            shot, span = item.split(':')
            span, _, step = span.partition('/')
            a, _, b = span.partition('-')
            files += [f"{j['by']}-{shot}-{k:04d}.{e}" for k in range(int(a), int(b or a) + 1, int(step or 1)) for e in ('png', 'json')]
    return files


def main(args):
    if args:
        name = args[0]
        if '--wait' in args:
            commit = (ROOT / 'cloud/batches' / f'c-{name}.txt').read_text().strip()
            for i in range(960):
                if (get(f'{URL}/{name}/commit.txt?x={i}') or b'').decode().strip() == commit:
                    break
                time.sleep(30)
            else:
                sys.exit('NOT SAVED after 8 h: check the run on GitHub')
        missing = release(name, listed(name))
    else:
        want = collections.defaultdict(list)
        for line in (ROOT / 'cloud/frames.tsv').read_text().split('\n'):
            if line:
                r, f = line.split('\t')
                want[r].append(f)
        missing = []
        (OUT / 'all').mkdir(parents=True, exist_ok=True)
        for r, files in want.items():
            gone = release(r, files)
            missing += [f'{r}/{f}' for f in gone]
            for f in files:
                source, target = OUT / 'final' / r / f, OUT / 'all' / f
                if source.exists():
                    if target.exists():
                        target.unlink()
                    os.link(source, target)
            print(r, len(files), 'files', len(gone), 'missing', flush=True)
    print('missing', len(missing), missing[:10])
    sys.exit(1 if missing else 0)


if __name__ == '__main__':
    main(sys.argv[1:])
