#!/bin/bash
# save.sh <folder> <release> <run number> <commit>: puts rendered frames in a release as a few bundles.
# One upload per frame ran into GitHub's hourly request limit, so frames travel 200 files to a bundle.
set -euo pipefail
try() { for i in 1 2 3 4 5; do "$@" && return 0; echo "retry $i"; sleep $((i * 30)); done; return 1; }
folder=$1 release=$2 run=$3 commit=$4
gh release view "$release" >/dev/null 2>&1 || try gh release create "$release" --prerelease --title "$release" --notes "Rendered frames."
rm -rf bundles && mkdir bundles
(cd "$folder" && find . -type f -printf '%P\n' | sort) > files.txt
split -l 200 -d files.txt bundles/list-
for l in bundles/list-*; do tar -cf "bundles/frames-$run-${l##*-}.tar" -C "$folder" -T "$l"; done
rm bundles/list-*; ls bundles > bundles.txt; ls -la bundles
try gh release upload "$release" bundles/*.tar --clobber
echo "$commit" > commit.txt
try gh release upload "$release" bundles.txt --clobber
try gh release upload "$release" commit.txt --clobber                  # last, so a new commit.txt means everything is there
