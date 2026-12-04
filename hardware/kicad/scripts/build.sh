#!/usr/bin/env bash
# Regenerate the KiCad schematic + board from netlist.py, verify them and
# export fabrication outputs and documentation images.
#
# Requirements (tested on Ubuntu 24.04):
#   KiCad 7.0.x  (kicad-cli + the pcbnew Python module for /usr/bin/python3)
#   kiutils      (pip install kiutils)  -> set PY to a Python that has it
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
PROJ="$HERE/../air-sensor"
DOCS="$HERE/../../../docs/images"
PY="${PY:-python3}"            # needs kiutils
KPY="${KPY:-/usr/bin/python3}" # needs pcbnew

cd "$HERE"
"$PY" gen_schematic.py
"$KPY" gen_pcb.py
"$KPY" check_pcb.py
"$PY" check_netlist.py

cd "$PROJ"
rm -rf fab && mkdir -p fab/gerbers "$DOCS"
kicad-cli pcb export gerbers -o fab/gerbers/ \
  -l F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
  --subtract-soldermask air-sensor.kicad_pcb >/dev/null
kicad-cli pcb export drill -o fab/gerbers/ --format excellon \
  --excellon-separate-th air-sensor.kicad_pcb >/dev/null
(cd fab && zip -qr air-sensor-gerbers.zip gerbers)

kicad-cli sch export pdf -o fab/air-sensor-schematic.pdf air-sensor.kicad_sch >/dev/null
kicad-cli sch export svg -o "$DOCS" air-sensor.kicad_sch >/dev/null
mv -f "$DOCS/air-sensor.svg" "$DOCS/schematic.svg"
kicad-cli pcb export svg -o "$DOCS/pcb-front.svg" --page-size-mode 2 --exclude-drawing-sheet \
  -l F.Cu,F.SilkS,F.Mask,Edge.Cuts air-sensor.kicad_pcb >/dev/null
kicad-cli pcb export svg -o "$DOCS/pcb-back.svg" --page-size-mode 2 --exclude-drawing-sheet \
  --mirror -l B.Cu,B.SilkS,B.Mask,Edge.Cuts air-sensor.kicad_pcb >/dev/null
echo "done: $PROJ/fab, $DOCS"
