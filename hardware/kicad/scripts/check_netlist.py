#!/usr/bin/env python3
"""Cross-check schematic and board connectivity against netlist.py.

1. exports the schematic netlist with kicad-cli
2. reads the pad nets of air-sensor.kicad_pcb
3. compares both with netlist.NETS

    python3 check_netlist.py
"""
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netlist as N  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, "..", "air-sensor"))


def expected():
    return {net: set(nodes) for net, nodes in N.NETS.items()}


def from_schematic():
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "sch.net")
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format",
                        "kicadsexpr", "-o", out,
                        os.path.join(PROJ, "air-sensor.kicad_sch")],
                       check=True, stdout=subprocess.DEVNULL)
        text = open(out).read()
    nets = {}
    for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)\)\s*(?=\(net |\)\s*\)\s*$)',
                         text, re.S):
        name = m.group(1).lstrip("/")
        nodes = set(re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2)))
        if name.startswith("unconnected-"):
            continue
        nets[name] = nodes
    return nets


def from_pcb():
    nets = {}
    text = open(os.path.join(PROJ, "air-sensor.kicad_pcb")).read()
    for fp in re.finditer(r'\n  \(footprint "[^"]+"(.*?)\n  \)', text, re.S):
        body = fp.group(1)
        ref = re.search(r'\(fp_text reference "([^"]+)"', body).group(1)
        if ref.startswith("H"):
            continue
        for chunk in body.split("\n    (pad ")[1:]:
            num = re.match(r'"([^"]*)"', chunk).group(1)
            net = re.search(r'\(net \d+ "([^"]+)"\)', chunk)
            if net:
                nets.setdefault(net.group(1), set()).add((ref, num))
    return nets


def compare(label, got, want):
    ok = True
    for net in sorted(set(want) | set(got)):
        if got.get(net, set()) != want.get(net, set()):
            ok = False
            print(f"[{label}] {net}: expected {sorted(want.get(net, []))} got {sorted(got.get(net, []))}")
    print(f"[{label}] {'OK' if ok else 'MISMATCH'} ({len(got)} nets)")
    return ok


if __name__ == "__main__":
    want = expected()
    a = compare("schematic", from_schematic(), want)
    b = compare("pcb", from_pcb(), want)
    sys.exit(0 if a and b else 1)
