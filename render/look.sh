#!/bin/bash
# Prints one hash for everything that decides how a frame looks.
cd "$(dirname "$0")" && cat frames.py shots.py sea.py wake.py cameras.json km/shape.py km/build.py km/others.py models/b707/b707.json models/b707/b707.png three/scene.js three/run.mjs | sha256sum | cut -c1-16
