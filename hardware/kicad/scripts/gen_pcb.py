#!/usr/bin/python3
"""Generate the carrier board (air-sensor.kicad_pcb) from netlist.py.

Run with the system Python that ships KiCad's pcbnew module (KiCad 7.x):

    /usr/bin/python3 gen_pcb.py [--no-route]

Tracks and vias come from netlist.ROUTES / netlist.VIAS (hand routed). With
--no-route the board is saved with placement and ratsnest only.
"""
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netlist as N  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.normpath(os.path.join(HERE, "..", "air-sensor"))
PCB_PATH = os.path.join(OUT_DIR, "air-sensor.kicad_pcb")
MM = pcbnew.FromMM


def P(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


def add_line(board, a, b, layer, width=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a))
    s.SetEnd(P(*b))
    s.SetLayer(layer)
    s.SetWidth(MM(width))
    board.Add(s)


def add_arc(board, center, start, angle_deg, layer, width=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(P(*center))
    s.SetStart(P(*start))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle_deg, pcbnew.DEGREES_T))
    s.SetLayer(layer)
    s.SetWidth(MM(width))
    board.Add(s)


def add_outline(board):
    x0, y0, w, h, r = N.BOARD_X0, N.BOARD_Y0, N.BOARD_W, N.BOARD_H, N.CORNER_R
    x1, y1 = x0 + w, y0 + h
    L = pcbnew.Edge_Cuts
    add_line(board, (x0 + r, y0), (x1 - r, y0), L)
    add_line(board, (x1, y0 + r), (x1, y1 - r), L)
    add_line(board, (x1 - r, y1), (x0 + r, y1), L)
    add_line(board, (x0, y1 - r), (x0, y0 + r), L)
    add_arc(board, (x1 - r, y0 + r), (x1 - r, y0), 90, L)
    add_arc(board, (x1 - r, y1 - r), (x1, y1 - r), 90, L)
    add_arc(board, (x0 + r, y1 - r), (x0 + r, y1), 90, L)
    add_arc(board, (x0 + r, y0 + r), (x0, y0 + r), 90, L)


def add_text(board, text, x, y, size=1.0, layer=pcbnew.F_SilkS, angle=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(P(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(size * 0.15))
    t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


def add_gnd_zone(board, net, layer):
    x0, y0, w, h = N.BOARD_X0, N.BOARD_Y0, N.BOARD_W, N.BOARD_H
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetLocalClearance(MM(0.3))
    z.SetMinThickness(MM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(0.3))
    z.SetThermalReliefSpokeWidth(MM(0.35))
    poly = z.Outline()
    poly.NewOutline()
    for (x, y) in [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]:
        poly.Append(MM(x), MM(y))
    board.Add(z)


def build_board():
    board = pcbnew.NewBoard(PCB_PATH)

    ds = board.GetDesignSettings()
    nc = ds.m_NetSettings.m_DefaultNetClass
    nc.SetTrackWidth(MM(0.4))
    nc.SetClearance(MM(0.25))
    nc.SetViaDiameter(MM(0.8))
    nc.SetViaDrill(MM(0.4))
    ds.m_MinClearance = MM(0.2)
    ds.m_TrackMinWidth = MM(0.2)

    nets = {}
    for name in N.NETS:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    padmap = N.pad_net_map()
    for ref, (_sym, value, lib, fpname, (x, y, rot)) in N.PARTS.items():
        fp = pcbnew.FootprintLoad(os.path.join(N.FP, lib + ".pretty"), fpname)
        if fp is None:
            raise RuntimeError(f"footprint not found: {lib}:{fpname}")
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetFPIDAsString(f"{lib}:{fpname}")
        board.Add(fp)
        fp.SetPosition(P(x, y))
        fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            net = padmap.get((ref, pad.GetNumber()))
            if net:
                pad.SetNet(nets[net])
        # keep fab values off the silkscreen clutter
        fp.Value().SetVisible(False)

    for i, (x, y) in enumerate(N.MOUNTING_HOLES, start=1):
        fp = pcbnew.FootprintLoad(os.path.join(N.FP, "MountingHole.pretty"),
                                  "MountingHole_2.2mm_M2_Pad")
        fp.SetReference(f"H{i}")
        fp.SetFPIDAsString("MountingHole:MountingHole_2.2mm_M2_Pad")
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        board.Add(fp)
        fp.SetPosition(P(x, y))
        for pad in fp.Pads():
            pad.SetNet(nets["GND"])

    # references that would collide with the edge / custom labels
    for fp in board.GetFootprints():
        if fp.GetReference() in ("J3", "C1", "J5", "J6", "J7"):
            fp.Reference().SetVisible(False)
        # GND pins that tracks and neighbouring pads box in, so the pour can
        # reach them from one side only: connect them solidly instead of
        # through thermal spokes
        solid = {"J4": ("5",), "J3": ("3", "4")}.get(fp.GetReference(), ())
        for pad in fp.Pads():
            if pad.GetNumber() in solid:
                pad.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

    add_outline(board)
    return board, nets


def silkscreen(board):
    x0, y0 = N.BOARD_X0, N.BOARD_Y0
    sx = N.SUPERMINI_X + N.SUPERMINI_ROW_SPACING / 2
    add_text(board, "USB-C ^", sx, y0 + 1.2, 0.9)
    add_text(board, "ESP32-C3 SuperMini Plus", sx, 126.3, 0.8)
    add_text(board, "J3 PMS7003", 111.8, 102.4, 0.8)
    add_text(board, "1", 106.9, 104.0, 0.8)
    add_text(board, "C1", 102.2, 123.0, 0.8)
    add_text(board, "PMS ALT", 122.0, 119.2, 0.8)
    add_text(board, "TX RX RST 5V G SET", 124.6, 110.35, 0.8, angle=270)
    add_text(board, "J5 SGP41", 144.2, 133.6, 0.8)
    add_text(board, "J6 SHT40", 132.7, 133.6, 0.8)
    add_text(board, "J7 I2C", 121.2, 133.6, 0.8)
    add_text(board, "SDA SCL G 3V3", 132.7, 138.3, 0.8)
    add_text(board, "esp32-air-sensor carrier v0.3", 128.0, 124.4, 0.8,
             layer=pcbnew.B_SilkS)
    add_text(board, "github.com/uskanda/esp32-air-sensor", 128.0, 126.2,
             0.8, layer=pcbnew.B_SilkS)


# --------------------------------------------------------------------------
# Tracks and vias from netlist.ROUTES / netlist.VIAS (hand routed)
# --------------------------------------------------------------------------
def route(board, nets):
    layers = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}
    n = 0
    for net, layer, width, pts in N.ROUTES:
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(P(*a))
            t.SetEnd(P(*b))
            t.SetWidth(MM(width))
            t.SetLayer(layers[layer])
            t.SetNet(nets[net])
            board.Add(t)
            n += 1
    for net, x, y in N.VIAS:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(P(x, y))
        v.SetWidth(MM(0.8))
        v.SetDrill(MM(0.4))
        v.SetNet(nets[net])
        board.Add(v)
    print(f"tracks: {n} segments, {len(N.VIAS)} vias")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    board, nets = build_board()
    silkscreen(board)
    if "--no-route" not in sys.argv:
        route(board, nets)
    add_gnd_zone(board, nets["GND"], pcbnew.F_Cu)
    add_gnd_zone(board, nets["GND"], pcbnew.B_Cu)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(PCB_PATH)
    print("saved", PCB_PATH)


if __name__ == "__main__":
    main()
