#!/usr/bin/python3
"""Run KiCad DRC on air-sensor.kicad_pcb and print a summary.

KiCad 7's kicad-cli has no DRC command, so this uses the pcbnew API.
'lib_footprint_issues' only means the generator's machine has no project
footprint library table; it is ignored here.
Exit code is non-zero when errors (not warnings) remain.
"""
import collections
import os
import re
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.normpath(os.path.join(HERE, "..", "air-sensor", "air-sensor.kicad_pcb"))
REPORT = os.path.join(HERE, "..", "air-sensor", "drc-report.txt")
IGNORE = {"lib_footprint_issues"}

board = pcbnew.LoadBoard(PCB)
pcbnew.WriteDRCReport(board, REPORT, pcbnew.EDA_UNITS_MILLIMETRES, True)
text = open(REPORT).read()

counts = collections.Counter()
errors = 0
for m in re.finditer(r"^\[(\w+)\]: ([^\n]*)\n.*?Severity: (\w+)", text, re.M | re.S):
    kind, sev = m.group(1), m.group(3)
    if kind in IGNORE:
        continue
    counts[(kind, sev)] += 1
    if sev == "error":
        errors += 1

unconnected = re.search(r"Found (\d+) unconnected pads", text).group(1)
for (kind, sev), n in sorted(counts.items()):
    print(f"{sev:8s} {kind:28s} {n}")
print(f"unconnected pads: {unconnected}")
print(f"errors: {errors}")
sys.exit(1 if errors or unconnected != "0" else 0)
