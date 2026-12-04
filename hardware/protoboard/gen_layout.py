#!/usr/bin/env python3
"""Draw the protoboard (universal board) layout + wiring as an SVG.

Target: common double-sided 2.54 mm perfboard, 5 x 7 cm (24 x 18 holes).
Electrically identical to the KiCad carrier board (same GPIOs, same header
pin orders), so the firmware does not change between the two.

    python3 gen_layout.py  ->  ../../docs/images/protoboard.svg
"""
import os

COLS, ROWS = 24, 18
P = 24            # px per 2.54 mm in the drawing
M = 60            # margin px
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "..", "..", "docs", "images", "protoboard.svg"))

NET_COLOR = {
    "+5V": "#d62728", "GND": "#222222", "+3V3": "#ff7f0e",
    "SDA": "#1f77b4", "SCL": "#2ca02c",
    "PMS_RST": "#9467bd", "PMS_RX": "#8c564b", "PMS_TX": "#e377c2", "PMS_SET": "#17becf",
}

# component pins: (col, row, label, net)
PARTS = {
    "J1 SuperMini L (socket)": [(4, r + 1, l, n) for r, (l, n) in enumerate([
        ("5V", "+5V"), ("GND", "GND"), ("3V3", "+3V3"), ("IO4", "SDA"), ("IO3", "SCL"),
        ("IO2", None), ("IO1", None), ("IO0", None)])],
    "J2 SuperMini R (socket)": [(10, r + 1, l, n) for r, (l, n) in enumerate([
        ("IO5", "PMS_RST"), ("IO6", "PMS_RX"), ("IO7", "PMS_TX"), ("IO8", None),
        ("IO9", None), ("IO10", "PMS_SET"), ("IO20", None), ("IO21", None)])],
    "J4 PMS (to PMS7003 via converter)": [(14 + i, 2, l, n) for i, (l, n) in enumerate([
        ("RST", "PMS_RST"), ("RX", "PMS_RX"), ("TX", "PMS_TX"), ("5V", "+5V"),
        ("GND", "GND"), ("SET", "PMS_SET")])],
    "J5 SGP41": [(2 + i, 15, l, n) for i, (l, n) in enumerate([
        ("3V3", "+3V3"), ("GND", "GND"), ("SCL", "SCL"), ("SDA", "SDA")])],
    "J6 SHT40": [(8 + i, 15, l, n) for i, (l, n) in enumerate([
        ("3V3", "+3V3"), ("GND", "GND"), ("SCL", "SCL"), ("SDA", "SDA")])],
    "J7 I2C EXT": [(14 + i, 15, l, n) for i, (l, n) in enumerate([
        ("3V3", "+3V3"), ("GND", "GND"), ("SCL", "SCL"), ("SDA", "SDA")])],
    "C1 100uF": [(20, 6, "+", "+5V"), (21, 6, "-", "GND")],
    "C2 100nF": [(17, 6, "", "+5V"), (18, 6, "", "GND")],
    "C3 10uF": [(1, 11, "+", "+3V3"), (2, 11, "-", "GND")],
    "C4 100nF": [(1, 9, "", "+3V3"), (2, 9, "", "GND")],
}

# wires on the solder side: polylines of (col, row)
WIRES = [
    ("+5V", [(4, 1), (4, 0), (17, 0), (17, 2)]),
    ("+5V", [(17, 2), (17, 4), (20, 4), (20, 6)]),
    ("+5V", [(17, 4), (17, 6)]),
    ("PMS_RST", [(10, 1), (14, 1), (14, 2)]),
    ("PMS_RX", [(10, 2), (12, 2), (12, 3), (15, 3), (15, 2)]),
    ("PMS_TX", [(10, 3), (11, 3), (11, 4), (16, 4), (16, 2)]),
    ("PMS_SET", [(10, 6), (12, 6), (12, 7), (23, 7), (23, 3), (19, 3), (19, 2)]),
    ("+3V3", [(4, 3), (1, 3), (1, 13), (14, 13), (14, 15)]),
    ("+3V3", [(2, 13), (2, 15)]),
    ("+3V3", [(8, 13), (8, 15)]),
    ("SDA", [(4, 4), (6, 4), (6, 12), (17, 12), (17, 15)]),
    ("SDA", [(5, 12), (5, 15)]),
    ("SDA", [(11, 12), (11, 15)]),
    ("SCL", [(4, 5), (7, 5), (7, 14), (16, 14), (16, 15)]),
    ("SCL", [(4, 14), (7, 14)]),
    ("SCL", [(4, 14), (4, 15)]),
    ("SCL", [(10, 14), (10, 15)]),
    ("GND", [(4, 2), (3, 2), (3, 17), (22, 17), (22, 1), (18, 1), (18, 2)]),
    ("GND", [(3, 8), (2, 8), (2, 11)]),
    ("GND", [(9, 17), (9, 15)]),
    ("GND", [(15, 17), (15, 15)]),
    ("GND", [(22, 6), (21, 6)]),
    ("GND", [(22, 5), (18, 5), (18, 6)]),
]


def xy(c, r):
    return M + c * P, M + r * P


def check():
    """Fail if a wire touches a part pin of another net (vertices and holes
    passed over are both treated as solder points)."""
    pins = {(c, r): n for plist in PARTS.values() for c, r, _l, n in plist}
    problems = []
    for net, pts in WIRES:
        for (c0, r0), (c1, r1) in zip(pts, pts[1:]):
            steps = int(max(abs(c1 - c0), abs(r1 - r0)))
            for i in range(steps + 1):
                c = c0 + (c1 - c0) * i / max(steps, 1)
                r = r0 + (r1 - r0) * i / max(steps, 1)
                other = pins.get((c, r), net)
                if other is None or other != net:
                    problems.append((net, (c, r), other))
    if problems:
        raise SystemExit(f"wiring conflicts: {problems}")
    # every netted pin must be reached by a wire of its net
    touched = set()
    for net, pts in WIRES:
        for (c0, r0), (c1, r1) in zip(pts, pts[1:]):
            steps = int(max(abs(c1 - c0), abs(r1 - r0)))
            for i in range(steps + 1):
                touched.add((net, (c0 + (c1 - c0) * i / max(steps, 1),
                                   r0 + (r1 - r0) * i / max(steps, 1))))
    missing = [(n, (c, r)) for plist in PARTS.values() for c, r, _l, n in plist
               if n and (n, (c, r)) not in touched]
    if missing:
        raise SystemExit(f"unwired pins: {missing}")


def main():
    check()
    w, h = M * 2 + (COLS - 1) * P + 260, M * 2 + (ROWS - 1) * P + 40
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
         f'viewBox="0 0 {w} {h}" font-family="sans-serif">',
         f'<rect width="{w}" height="{h}" fill="white"/>',
         f'<rect x="{M - P}" y="{M - P}" width="{COLS * P}" height="{ROWS * P}" '
         f'rx="6" fill="#e8d9a8" stroke="#8a7a50"/>',
         f'<text x="{M - P}" y="{M - P - 10}" font-size="14">'
         f'Protoboard 5x7 cm (24x18, 2.54 mm) - top view, USB-C up</text>']
    for c in range(COLS):
        for r in range(ROWS):
            x, y = xy(c, r)
            s.append(f'<circle cx="{x}" cy="{y}" r="4" fill="#c9a14a" stroke="#7a5f20"/>')
    # wires
    for net, pts in WIRES:
        d = " ".join(f"{xy(c, r)[0]},{xy(c, r)[1]}" for c, r in pts)
        s.append(f'<polyline points="{d}" fill="none" stroke="{NET_COLOR[net]}" '
                 f'stroke-width="4" stroke-linejoin="round" opacity="0.8"/>')
    # parts
    for name, pins in PARTS.items():
        cs = [p[0] for p in pins]
        rs = [p[1] for p in pins]
        x0, y0 = xy(min(cs), min(rs))
        x1, y1 = xy(max(cs), max(rs))
        s.append(f'<rect x="{x0 - 10}" y="{y0 - 10}" width="{x1 - x0 + 20}" height="{y1 - y0 + 20}" '
                 f'fill="none" stroke="#333" stroke-width="1.5" stroke-dasharray="4 2"/>')
        tx, ty = (x0 - 10, y0 - 14) if min(rs) > 0 else (x0 - 10, y1 + 24)
        s.append(f'<text x="{tx}" y="{ty}" font-size="11" fill="#000">{name}</text>')
        for c, r, label, net in pins:
            x, y = xy(c, r)
            col = NET_COLOR.get(net, "#999") if net else "#bbb"
            s.append(f'<rect x="{x - 7}" y="{y - 7}" width="14" height="14" fill="{col}" stroke="#000"/>')
            if label:
                s.append(f'<text x="{x}" y="{y + 3}" font-size="7" text-anchor="middle" '
                         f'fill="white">{label}</text>')
    # SuperMini body outline (sits on J1/J2)
    x0, y0 = xy(4, 1)
    x1, y1 = xy(10, 8)
    s.append(f'<rect x="{x0 - 16}" y="{y0 - 26}" width="{x1 - x0 + 32}" height="{y1 - y0 + 48}" '
             f'fill="#d62728" fill-opacity="0.08" stroke="#d62728"/>')
    s.append(f'<text x="{(x0 + x1) / 2}" y="{y0 - 30}" font-size="11" text-anchor="middle" '
             f'fill="#d62728">ESP32-C3 SuperMini Plus (USB-C)</text>')
    # legend
    lx, ly = M + COLS * P + 10, M
    s.append(f'<text x="{lx}" y="{ly - 20}" font-size="13">Nets (solder side wires)</text>')
    for i, (net, col) in enumerate(NET_COLOR.items()):
        s.append(f'<rect x="{lx}" y="{ly + i * 22}" width="18" height="10" fill="{col}"/>')
        s.append(f'<text x="{lx + 26}" y="{ly + i * 22 + 10}" font-size="12">{net}</text>')
    s.append("</svg>")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write("\n".join(s))
    print("saved", OUT)


if __name__ == "__main__":
    main()
