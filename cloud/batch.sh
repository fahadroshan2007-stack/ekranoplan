#!/bin/bash
# cloud/batch.sh <release> <reserved hours>   then queue lines on stdin: name|blender or three|samples|width|draft(0/1)|split|items
# Writes render/queue.json, commits and pushes it to main, which starts the render. <reserved hours> must cover everything still running or queued.
set -euo pipefail
cd "$(dirname "$0")/.."; r=$1
python3 cloud/mkqueue.py "$r" 1
python3 - "$2" <<'EOF'
import json, sys
p = 'render/queue.json'; q = json.load(open(p)); q['reserved'] = float(sys.argv[1]); json.dump(q, open(p, 'w', newline='\n'), indent=1)
EOF
cp render/queue.json "cloud/batches/q-$r.json"
git add render/queue.json "cloud/batches/q-$r.json"
git commit -q -m "Final render: $r"
git push -q origin HEAD:main
git rev-parse HEAD | tee "cloud/batches/c-$r.txt"
