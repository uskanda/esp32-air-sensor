#!/usr/bin/env python3
"""Draw the protoboard (universal board) layout + wiring as SVGs.

Target: common double-sided 2.54 mm perfboard, 5 x 7 cm (24 x 18 holes).

The nets are not written down here a second time: every pin gets its net
from ../kicad/scripts/netlist.py, the same table the KiCad schematic and
board are generated from. The protoboard is therefore electrically identical
to the carrier board (same GPIOs, same header pin orders) and the firmware
does not change between the two. Only J3 (1.27 mm, does not fit a 2.54 mm
grid) and the optional pull-ups R1 / R2 are left out.

All wires are bare tinned wire on the solder side. No two nets share a hole
and no wire crosses another one, so no insulated jumper is needed; check()
enforces this and fails the build otherwise.

    python3 gen_layout.py            # writes the two SVGs
    python3 gen_layout.py --table    # also prints the wiring table (Markdown)

Outputs (docs/images/):
    protoboard.svg              seen from the component side (wires seen
                                through the board)
    protoboard-solder-side.svg  the same board flipped left-right, i.e. what
                                you see while soldering
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "kicad", "scripts")))
import netlist as N  # noqa: E402

COLS, ROWS = 24, 18
P = 24            # px per 2.54 mm in the drawing
M = 60            # margin px
IMG = os.path.normpath(os.path.join(HERE, "..", "..", "docs", "images"))

NET_COLOR = {
    "+5V": "#d62728", "GND": "#222222", "+3V3": "#ff7f0e",
    "I2C_SDA": "#1f77b4", "I2C_SCL": "#2ca02c",
    "PMS_RESET": "#9467bd", "PMS_RX": "#8c564b", "PMS_TX": "#e377c2",
    "PMS_SET": "#17becf",
}

# Parts of the carrier board that are not on the protoboard.
NOT_ON_PROTOBOARD = {"J3", "R1", "R2"}

# ref: (title, [(pin number, col, row, label)]); (0, 0) is the top-left hole
# seen from the component side.
PARTS = {
    # SuperMini, component side up, USB-C toward row 0 (checked on the real
    # board). Columns 13 and 19 are 6 holes = 15.24 mm apart.
    "J2": ("J2 SuperMini L (socket)", [
        (str(i + 1), 13, i + 1, label) for i, label in enumerate(
            ["IO5", "IO6", "IO7", "IO8", "IO9", "IO10", "IO20", "IO21"])]),
    "J1": ("J1 SuperMini R (socket)", [
        (str(i + 1), 19, i + 1, label) for i, label in enumerate(
            ["5V", "GND", "3V3", "IO4", "IO3", "IO2", "IO1", "IO0"])]),
    # PMS7003 through the 1.27 -> 2.54 mm adapter. Vertical, pin 1 at the top,
    # same order as J4 on the carrier board.
    "J4": ("J4 PMS", [
        (str(i + 1), 9, i + 1, label) for i, label in enumerate(
            ["TX", "RX", "RST", "5V", "GND", "SET"])]),
    # Sensor headers: pin 1 (3V3) is the rightmost pin, same as the PCB.
    "J5": ("J5 SGP41", [
        (str(i + 1), 20 - i, 12, label) for i, label in enumerate(
            ["3V3", "GND", "SCL", "SDA"])]),
    "J6": ("J6 SHT40", [
        (str(i + 1), 20 - i, 14, label) for i, label in enumerate(
            ["3V3", "GND", "SCL", "SDA"])]),
    "J7": ("J7 I2C EXT", [
        (str(i + 1), 20 - i, 16, label) for i, label in enumerate(
            ["3V3", "GND", "SCL", "SDA"])]),
    # Pin 1 of a polarised capacitor is its + lead.
    "C1": ("C1 100uF", [("1", 7, 1, "+"), ("2", 6, 1, "-")]),
    "C2": ("C2 100nF", [("1", 7, 3, ""), ("2", 6, 3, "")]),
    "C3": ("C3 10uF", [("1", 21, 10, "+"), ("2", 22, 10, "-")]),
    "C4": ("C4 100nF", [("1", 21, 6, ""), ("2", 22, 6, "")]),
}

# Bare wires on the solder side: (net, polyline of (col, row)). Segments are
# axis-aligned; every hole a wire passes over is a solder point of that net.
WIRES = [
    ("+5V", [(19, 1), (19, 0), (7, 0), (7, 4), (9, 4)]),
    ("GND", [(19, 2), (22, 2), (22, 17), (6, 17), (6, 1)]),
    ("GND", [(19, 17), (19, 12)]),
    ("GND", [(6, 5), (9, 5)]),
    ("+3V3", [(19, 3), (21, 3), (21, 12), (20, 12), (20, 16)]),
    ("I2C_SDA", [(19, 4), (17, 4), (17, 16)]),
    ("I2C_SCL", [(19, 5), (18, 5), (18, 16)]),
    ("PMS_TX", [(13, 1), (9, 1)]),
    ("PMS_RX", [(13, 2), (9, 2)]),
    ("PMS_RESET", [(13, 3), (9, 3)]),
    ("PMS_SET", [(13, 6), (9, 6)]),
]

PAD_NET = N.pad_net_map()


def pin_net(ref, pin):
    """Net of a pin according to netlist.py (None = not connected)."""
    return PAD_NET.get((ref, pin))


def all_pins():
    """[(ref, pin, col, row, label, net)] for every placed pin."""
    return [(ref, pin, c, r, label, pin_net(ref, pin))
            for ref, (_title, pins) in PARTS.items()
            for pin, c, r, label in pins]


def wire_holes(pts):
    """Every hole on a polyline, in order, without repeats at the corners."""
    holes = [pts[0]]
    for (c0, r0), (c1, r1) in zip(pts, pts[1:]):
        if (c0 != c1) == (r0 != r1):
            raise SystemExit(f"wire segment {(c0, r0)}-{(c1, r1)} must be "
                             f"horizontal or vertical and not empty")
        n = abs(c1 - c0) + abs(r1 - r0)
        dc, dr = (c1 - c0) // n, (r1 - r0) // n
        holes += [(c0 + dc * i, r0 + dr * i) for i in range(1, n + 1)]
    return holes


def check():
    """Verify the layout; raise SystemExit with every problem found.

    1. The parts and pins match netlist.py (nothing missing, nothing extra).
    2. Every pin and wire is on the board and no two pins share a hole.
    3. Every hole belongs to at most one net (this also rules out crossings,
       because all wires run along the grid) and a wire never touches a pin
       of another net or an unconnected pin.
    4. Each net is one connected piece of wire that reaches all of its pins.
    """
    problems = []

    # 1. same parts and nets as the carrier board
    want = {node for nodes in N.NETS.values() for node in nodes
            if node[0] not in NOT_ON_PROTOBOARD}
    have = {(ref, pin) for ref, pin, *_ in all_pins()}
    for node in sorted(want - have):
        problems.append(f"{node} is in netlist.py but not placed")
    for ref in sorted({ref for ref, _ in have} - set(N.PARTS)):
        problems.append(f"{ref} is not a part of netlist.py")
    for net in {n for n, _ in WIRES} - set(N.NETS):
        problems.append(f"wire net {net} is not in netlist.py")

    # 2. bounds and one pin per hole
    def on_board(c, r):
        return 0 <= c < COLS and 0 <= r < ROWS

    pin_at = {}
    for ref, pin, c, r, _label, net in all_pins():
        if not on_board(c, r):
            problems.append(f"{ref}-{pin} at {(c, r)} is off the board")
        if (c, r) in pin_at:
            problems.append(f"{ref}-{pin} shares hole {(c, r)} with "
                            f"{pin_at[(c, r)][0]}")
        pin_at[(c, r)] = (f"{ref}-{pin}", net)

    # 3. exclusive hole ownership
    owner = {}                       # hole -> net
    for net, pts in WIRES:
        for hole in wire_holes(pts):
            if not on_board(*hole):
                problems.append(f"{net} wire leaves the board at {hole}")
            if owner.setdefault(hole, net) != net:
                problems.append(f"{net} and {owner[hole]} meet at {hole}")
            if hole in pin_at and pin_at[hole][1] != net:
                name, other = pin_at[hole]
                problems.append(f"{net} wire touches {name} ({other or 'NC'}) "
                                f"at {hole}")

    # 4. each net is connected and reaches all of its pins
    for net in N.NETS:
        edges = {}
        for wnet, pts in WIRES:
            if wnet != net:
                continue
            holes = wire_holes(pts)
            for a, b in zip(holes, holes[1:]):
                edges.setdefault(a, set()).add(b)
                edges.setdefault(b, set()).add(a)
        pins = [(name, hole) for hole, (name, pnet) in pin_at.items()
                if pnet == net]
        if not edges:
            if pins:
                problems.append(f"{net} has no wire")
            continue
        start = next(iter(edges))
        seen, todo = {start}, [start]
        while todo:
            for nxt in edges[todo.pop()] - seen:
                seen.add(nxt)
                todo.append(nxt)
        if seen != set(edges):
            problems.append(f"{net} wiring is in separate pieces: "
                            f"{sorted(set(edges) - seen)} not joined to {start}")
        for name, hole in pins:
            if hole not in seen:
                problems.append(f"{name} ({net}) at {hole} is not wired")

    if problems:
        raise SystemExit("protoboard layout check failed:\n  " +
                         "\n  ".join(problems))


def table():
    """Wiring table in Markdown, generated from WIRES and PARTS."""
    pin_at = {(c, r): f"{ref}-{pin} {label}".strip()
              for ref, pin, c, r, label, _net in all_pins()}
    lines = ["| ネット | 経路（列, 行）。[ ] はその穴にあるピン |", "|---|---|"]
    for net in NET_COLOR:
        runs = []
        for wnet, pts in WIRES:
            if wnet != net:
                continue
            corners = set(pts)
            parts = []
            for hole in wire_holes(pts):
                if hole in corners or hole in pin_at:
                    s = f"({hole[0]},{hole[1]})"
                    if hole in pin_at:
                        s += f" [{pin_at[hole]}]"
                    parts.append(s)
            runs.append(" → ".join(parts))
        lines.append(f"| {net} | " + "<br>分岐：".join(runs) + " |")
    return "\n".join(lines)


def draw(mirror):
    """SVG text. mirror=True flips the board left-right (solder side view)."""
    def xy(c, r):
        return M + ((COLS - 1 - c) if mirror else c) * P, M + r * P

    w, h = M * 2 + (COLS - 1) * P + 260, M * 2 + (ROWS - 1) * P + 40
    title = ("solder side (flipped left-right): this is what you see while "
             "soldering" if mirror else
             "component side, USB-C up. Wires are on the solder side")
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
         f'viewBox="0 0 {w} {h}" font-family="sans-serif">',
         f'<rect width="{w}" height="{h}" fill="white"/>',
         f'<rect x="{M - P}" y="{M - P}" width="{COLS * P}" height="{ROWS * P}" '
         f'rx="6" fill="{"#d9e2c0" if mirror else "#e8d9a8"}" stroke="#8a7a50"/>',
         f'<text x="{M - P}" y="{M - P - 10}" font-size="14">'
         f'Protoboard 5x7 cm (24x18, 2.54 mm) - {title}</text>']
    for c in range(COLS):
        for r in range(ROWS):
            x, y = xy(c, r)
            s.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#c9a14a" stroke="#7a5f20"/>')
    # column / row numbers along the edges
    for c in range(COLS):
        x, y = xy(c, ROWS - 1)
        s.append(f'<text x="{x}" y="{y + P + 14}" font-size="9" '
                 f'text-anchor="middle" fill="#555">{c}</text>')
    for r in range(ROWS):
        x, y = xy(COLS - 1 if mirror else 0, r)
        s.append(f'<text x="{x - P - 6}" y="{y + 3}" font-size="9" '
                 f'text-anchor="end" fill="#555">{r}</text>')
    # wires
    for net, pts in WIRES:
        d = " ".join(f"{xy(c, r)[0]},{xy(c, r)[1]}" for c, r in pts)
        s.append(f'<polyline points="{d}" fill="none" stroke="{NET_COLOR[net]}" '
                 f'stroke-width="4" stroke-linejoin="round" opacity="0.8"/>')
    # parts
    for ref, (name, pins) in PARTS.items():
        pts = [xy(c, r) for _pin, c, r, _label in pins]
        x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
        x1, y1 = max(p[0] for p in pts), max(p[1] for p in pts)
        s.append(f'<rect x="{x0 - 10}" y="{y0 - 10}" width="{x1 - x0 + 20}" height="{y1 - y0 + 20}" '
                 f'fill="none" stroke="#333" stroke-width="1.5" stroke-dasharray="4 2"/>')
        if x1 - x0 < y1 - y0 and ref == "J4":       # vertical header: label beside it
            tx, ty, anchor = (x1 + 14, y1 + 22, "start") if mirror else (x0 - 14, y1 + 22, "end")
        else:
            tx, ty, anchor = x0 - 10, y0 - 14, "start"
        s.append(f'<text x="{tx}" y="{ty}" font-size="11" fill="#000" '
                 f'text-anchor="{anchor}">{name}</text>')
        for pin, c, r, label in pins:
            x, y = xy(c, r)
            net = pin_net(ref, pin)
            col = NET_COLOR[net] if net else "#bbb"
            s.append(f'<rect x="{x - 7}" y="{y - 7}" width="14" height="14" fill="{col}" stroke="#000"/>')
            if label:
                s.append(f'<text x="{x}" y="{y + 3}" font-size="7" text-anchor="middle" '
                         f'fill="white">{label}</text>')
    # SuperMini body outline (sits on J1/J2)
    xa, y0 = xy(13, 1)
    xb, y1 = xy(19, 8)
    x0, x1 = min(xa, xb), max(xa, xb)
    s.append(f'<rect x="{x0 - 16}" y="{y0 - 26}" width="{x1 - x0 + 32}" height="{y1 - y0 + 48}" '
             f'fill="#d62728" fill-opacity="0.08" stroke="#d62728"/>')
    s.append(f'<text x="{(x0 + x1) / 2}" y="{y0 - 30}" font-size="11" text-anchor="middle" '
             f'fill="#d62728">ESP32-C3 SuperMini Plus (USB-C)</text>')
    # legend
    lx, ly = M + COLS * P + 10, M
    s.append(f'<text x="{lx}" y="{ly - 20}" font-size="13">Nets (bare wire, solder side)</text>')
    for i, (net, col) in enumerate(NET_COLOR.items()):
        s.append(f'<rect x="{lx}" y="{ly + i * 22}" width="18" height="10" fill="{col}"/>')
        s.append(f'<text x="{lx + 26}" y="{ly + i * 22 + 10}" font-size="12">{net}</text>')
    s.append("</svg>")
    return "\n".join(s) + "\n"


def main():
    check()
    os.makedirs(IMG, exist_ok=True)
    for name, mirror in (("protoboard.svg", False),
                         ("protoboard-solder-side.svg", True)):
        out = os.path.join(IMG, name)
        with open(out, "w") as f:
            f.write(draw(mirror))
        print("saved", out)
    print(f"check OK: {len(all_pins())} pins, {len(N.NETS)} nets, "
          f"no shared holes")
    if "--table" in sys.argv[1:]:
        print(table())


if __name__ == "__main__":
    main()
