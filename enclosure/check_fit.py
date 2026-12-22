#!/usr/bin/env python3
"""Collision check for the enclosure.

Renders part="check" of air-sensor-case.scad (the intersection of base, lid
and the dummy parts: PMS7003 + plug, carrier PCB + solder side, SuperMini,
USB-C plug, Dupont housings, sensor boards, wall-mount screw heads) and fails
unless that intersection has zero volume.

    python3 check_fit.py [-D 'name=value' ...]     # extra args go to openscad
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCAD = os.path.join(HERE, "air-sensor-case.scad")
TOLERANCE = 0.01  # mm^3; touching faces export as zero-volume slivers


def volume(stl_path):
    """Signed-tetrahedron volume of an ASCII STL (what OpenSCAD writes)."""
    text = open(stl_path).read()
    v = [tuple(map(float, m)) for m in
         re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", text)]
    total = 0.0
    for a, b, c in zip(v[0::3], v[1::3], v[2::3]):
        total += (a[0] * (b[1] * c[2] - b[2] * c[1])
                  - a[1] * (b[0] * c[2] - b[2] * c[0])
                  + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
    return abs(total)


def main():
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "check.stl")
        r = subprocess.run(["openscad", "-D", 'part="check"', *sys.argv[1:],
                            "-o", out, SCAD], capture_output=True, text=True)
        for line in r.stderr.splitlines():
            if line.startswith("ECHO") or "ERROR" in line:
                print(line)
        if "ERROR" in r.stderr and "top level object is empty" not in r.stderr:
            return 2
        vol = volume(out) if os.path.exists(out) else 0.0
    ok = vol <= TOLERANCE
    print(f"collision volume: {vol:.3f} mm^3 -> {'OK' if ok else 'COLLISION'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
