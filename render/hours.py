"""Adds up machine time. The brief caps rendering at 150 hours and asks for a warning at 100.

python render/hours.py check hours.csv [hours other batches are still using, plus this one]
python render/hours.py add hours.csv <run number> <workflow> <jobs.json>
"""
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

WARN, CAP = 100, 150


def rows(f):
    return list(csv.reader(f.open())) if f.exists() else []


def total(f):
    return sum(float(r[3]) for r in rows(f)) / 3600


def main(mode, name, *rest):
    f = Path(name)
    if mode == 'add':
        run, workflow, jobs = rest
        at = lambda s: datetime.fromisoformat(s.replace('Z', '+00:00'))
        done = [j for j in json.loads(Path(jobs).read_text()) if j.get('completed_at') and j.get('started_at')]
        secs = sum(max(0, (at(j['completed_at']) - at(j['started_at'])).total_seconds()) for j in done)
        with f.open('a', newline='') as h:
            csv.writer(h).writerow([datetime.now().date(), run, workflow, round(secs)])
        print(f'This run used {secs / 3600:.2f} machine-hours over {len(done)} jobs.')
    t = total(f)
    print(f'Total so far: {t:.2f} of {CAP} machine-hours.')
    if mode == 'check' and rest:
        t += float(rest[0])
        print(f'With everything running and queued: about {t:.2f}.')
    if t >= CAP:
        print(f'::error::The {CAP} hour cap is reached. Rendering stops here.')
        sys.exit(1 if mode == 'check' else 0)
    if t >= WARN:
        print(f'::warning::{t:.1f} machine-hours used, past the {WARN} hour warning line.')


main(*sys.argv[1:])
