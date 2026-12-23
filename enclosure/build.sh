#!/usr/bin/env bash
# Check the enclosure for collisions, then export the STLs and the
# documentation images.
#
# Requirements: OpenSCAD 2021.01 or later. The images need a display; on a
# headless machine run this script under xvfb-run.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SCAD="$HERE/air-sensor-case.scad"
DOCS="$HERE/../docs/images"

python3 "$HERE/check_fit.py"

mkdir -p "$HERE/stl" "$DOCS"
openscad -D 'part="base"' -o "$HERE/stl/base.stl" "$SCAD" 2>/dev/null
openscad -D 'part="lid"'  -o "$HERE/stl/lid.stl"  "$SCAD" 2>/dev/null

img() {  # name part camera size
  openscad -D "part=\"$2\"" --camera="$3" --imgsize="$4" --projection=p \
    -o "$DOCS/$1.png" "$SCAD" 2>/dev/null
}
img case-assembly assembly 72,23,12,55,0,25,340  1200,800
img case-ports    assembly 72,23,12,55,0,205,340 1200,800
img case-base     base     72,23,10,45,0,25,330  1200,800
openscad -D 'part="base"' --camera=72,23,10,0,0,0,330 --imgsize=1200,700 \
  --projection=o -o "$DOCS/case-top.png" "$SCAD" 2>/dev/null
echo "done: $HERE/stl, $DOCS"
