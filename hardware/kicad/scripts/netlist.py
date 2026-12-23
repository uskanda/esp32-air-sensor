"""Single source of truth for the esp32-air-sensor carrier board.

gen_schematic.py (KiCad schematic) and gen_pcb.py (KiCad board) both import
this module, so the schematic and the board always share parts and nets.
Track geometry is hand-routed here (ROUTES / VIAS) and checked with KiCad DRC.

Coordinates are millimetres in KiCad board coordinates (Y grows downward).
"""

# ---------------------------------------------------------------------------
# Board geometry
# ---------------------------------------------------------------------------
BOARD_X0, BOARD_Y0 = 100.0, 100.0      # top-left corner
BOARD_W, BOARD_H = 56.0, 40.0          # outline size
CORNER_R = 2.0

# ESP32-C3 SuperMini Plus, component side up, USB-C toward the top edge
# (checked against the real board, 2026-12-10):
#   left row  (J2): GPIO5 GPIO6 GPIO7 GPIO8 GPIO9 GPIO10 GPIO20 GPIO21
#   right row (J1): 5V GND 3V3 GPIO4 GPIO3 GPIO2 GPIO1 GPIO0
# Row spacing 15.24 mm (0.6"), consistent with a photo; confirm with calipers.
SUPERMINI_ROW_SPACING = 15.24
SUPERMINI_X = 129.76                   # left row (J2) column
SUPERMINI_Y = 104.0                    # pin 1 row (GPIO5 / 5V)

FP = "/usr/share/kicad/footprints"

# ref: (symbol lib_id, value, footprint lib, footprint name, (x, y, rot))
PARTS = {
    # SuperMini right row: 5V GND 3V3 IO4 IO3 IO2 IO1 IO0
    "J1": ("Connector_Generic:Conn_01x08", "SuperMini_R",
           "Connector_PinSocket_2.54mm", "PinSocket_1x08_P2.54mm_Vertical",
           (SUPERMINI_X + SUPERMINI_ROW_SPACING, SUPERMINI_Y, 0)),
    # SuperMini left row: IO5 IO6 IO7 IO8 IO9 IO10 IO20 IO21
    "J2": ("Connector_Generic:Conn_01x08", "SuperMini_L",
           "Connector_PinSocket_2.54mm", "PinSocket_1x08_P2.54mm_Vertical",
           (SUPERMINI_X, SUPERMINI_Y, 0)),
    # PMS7003 native connector (1.27 mm 2x5) - use a 2x5 1.27 mm F-F IDC ribbon.
    # Not rotated: pin 1 is top-left, odd pins on the left (toward the board
    # edge). This is the orientation of the PMS7003's own connector when the
    # sensor lies in the case (connector face up, connector end away from the
    # board), so a straight-through ribbon runs flat, without a twist or fold.
    "J3": ("Connector_Generic:Conn_02x05_Odd_Even", "PMS7003",
           "Connector_PinHeader_1.27mm", "PinHeader_2x05_P1.27mm_Vertical",
           (108.73, 105.5, 0)),
    # Alternative PMS connector (adapter boards / Dupont), pass-through of the
    # J2 -> J3 tracks. Order: TX(sensor) RX(sensor) RESET 5V GND SET
    "J4": ("Connector_Generic:Conn_01x06", "PMS_ALT",
           "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical",
           (122.0, 104.0, 0)),
    # Sensor-head cables and spare I2C. Pin 1..4 = 3V3 GND SCL SDA, pin 1 on
    # the right (rotated 270 deg -> pins run toward -X)
    "J5": ("Connector_Generic:Conn_01x04", "SGP41",
           "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical",
           (148.0, 135.5, 270)),
    "J6": ("Connector_Generic:Conn_01x04", "SHT40",
           "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical",
           (136.5, 135.5, 270)),
    "J7": ("Connector_Generic:Conn_01x04", "I2C_EXT",
           "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical",
           (125.0, 135.5, 270)),
    # Decoupling. C1 keeps clear of the IDC socket that plugs onto J3: the
    # socket body is about 5.1 x 12 mm, i.e. 2.3 mm longer than the header at
    # each end (its lower-left corner is near 106.8, 114.0), and the ribbon
    # leaves it toward the left board edge.
    "C1": ("Device:C_Polarized", "100uF/10V",
           "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", (104.5, 117.5, 270)),
    "C2": ("Device:C", "100nF",
           "Capacitor_THT", "C_Disc_D3.0mm_W1.6mm_P2.50mm", (115.5, 113.5, 180)),
    "C3": ("Device:C_Polarized", "10uF/10V",
           "Capacitor_THT", "CP_Radial_D5.0mm_P2.00mm", (151.5, 126.0, 180)),
    "C4": ("Device:C", "100nF",
           "Capacitor_THT", "C_Disc_D3.0mm_W1.6mm_P2.50mm", (151.5, 120.0, 180)),
    # Optional I2C pull-ups (DNP: the breakout modules already carry pull-ups)
    "R1": ("Device:R", "4.7k DNP",
           "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal",
           (114.5, 128.5, 180)),
    "R2": ("Device:R", "4.7k DNP",
           "Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal",
           (114.5, 134.5, 180)),
}

MOUNTING_HOLES = [  # M2 plated (tied to GND), 3 mm from each edge
    (BOARD_X0 + 3.0, BOARD_Y0 + 3.0),
    (BOARD_X0 + BOARD_W - 3.0, BOARD_Y0 + 3.0),
    (BOARD_X0 + 3.0, BOARD_Y0 + BOARD_H - 3.0),
    (BOARD_X0 + BOARD_W - 3.0, BOARD_Y0 + BOARD_H - 3.0),
]

# ---------------------------------------------------------------------------
# GPIO assignment (ESP32-C3)
#   GPIO3  I2C SCL             GPIO4  I2C SDA
#   GPIO5  UART RX <- PMS TX   GPIO6  UART TX -> PMS RX
#   GPIO7  PMS RESET (low)     GPIO10 PMS SET (low = sleep)
#   GPIO8  on-board WS2812 (status LED)   GPIO9  BOOT button
#   GPIO2 (strapping), GPIO20/21 (UART0 boot log) are intentionally unused.
# ---------------------------------------------------------------------------
NETS = {
    "+5V": [("J1", "1"), ("J3", "1"), ("J3", "2"), ("J4", "4"),
            ("C1", "1"), ("C2", "1")],
    "GND": [("J1", "2"), ("J3", "3"), ("J3", "4"), ("J4", "5"),
            ("J5", "2"), ("J6", "2"), ("J7", "2"),
            ("C1", "2"), ("C2", "2"), ("C3", "2"), ("C4", "2")],
    "+3V3": [("J1", "3"), ("J5", "1"), ("J6", "1"), ("J7", "1"),
             ("C3", "1"), ("C4", "1"), ("R1", "1"), ("R2", "1")],
    "I2C_SDA": [("J1", "4"), ("J5", "4"), ("J6", "4"), ("J7", "4"), ("R1", "2")],
    "I2C_SCL": [("J1", "5"), ("J5", "3"), ("J6", "3"), ("J7", "3"), ("R2", "2")],
    # sensor TX -> ESP RX (GPIO5)
    "PMS_TX": [("J2", "1"), ("J4", "1"), ("J3", "9")],
    # ESP TX (GPIO6) -> sensor RX
    "PMS_RX": [("J2", "2"), ("J4", "2"), ("J3", "7")],
    "PMS_RESET": [("J2", "3"), ("J4", "3"), ("J3", "5")],
    "PMS_SET": [("J2", "6"), ("J4", "6"), ("J3", "10")],
}

PIN_LABELS = {
    "J1": {"1": "5V", "2": "GND", "3": "3V3", "4": "GPIO4 SDA", "5": "GPIO3 SCL",
           "6": "GPIO2", "7": "GPIO1", "8": "GPIO0"},
    "J2": {"1": "GPIO5 U_RX", "2": "GPIO6 U_TX", "3": "GPIO7 PMS_RST",
           "4": "GPIO8 WS2812", "5": "GPIO9 BOOT", "6": "GPIO10 PMS_SET",
           "7": "GPIO20", "8": "GPIO21"},
    "J3": {"1": "VCC", "2": "VCC", "3": "GND", "4": "GND", "5": "RESET",
           "6": "NC", "7": "RX", "8": "NC", "9": "TX", "10": "SET"},
    "J4": {"1": "TX(sensor)", "2": "RX(sensor)", "3": "RESET", "4": "5V",
           "5": "GND", "6": "SET"},
    "J5": {"1": "3V3", "2": "GND", "3": "SCL", "4": "SDA"},
    "J6": {"1": "3V3", "2": "GND", "3": "SCL", "4": "SDA"},
    "J7": {"1": "3V3", "2": "GND", "3": "SCL", "4": "SDA"},
}

# ---------------------------------------------------------------------------
# Hand routing: (net, layer, [points]); GND is a pour on both layers.
# ---------------------------------------------------------------------------
W_PWR, W_SIG = 0.6, 0.4
SDA_BUS_Y, SCL_BUS_Y, V33_BUS_Y = 130.5, 132.5, 128.5

ROUTES = [
    # +5V on B.Cu along the top edge: J1.1 -> C1, J3, C2, J4
    ("+5V", "B.Cu", W_PWR, [(145.0, 104.0), (145.0, 101.6), (106.5, 101.6),
                            (106.5, 117.5), (104.5, 117.5)]),
    ("+5V", "B.Cu", W_PWR, [(106.5, 105.5), (110.0, 105.5)]),
    ("+5V", "B.Cu", W_PWR, [(119.0, 101.6), (119.0, 113.5), (115.5, 113.5)]),
    ("+5V", "B.Cu", W_PWR, [(119.0, 111.62), (122.0, 111.62)]),
    # PMS signals on F.Cu: J2 -> J4 (pass-through) -> J3. TX / RX / RESET sit
    # in J3's left column, so they loop over the top of J3 (nested, TX
    # outermost); SET comes up from below into the bottom-right pin.
    ("PMS_TX", "F.Cu", W_SIG, [(129.76, 104.0), (113.6, 104.0),
                               (113.6, 102.6), (105.8, 102.6),
                               (105.8, 110.58), (108.73, 110.58)]),
    ("PMS_RX", "F.Cu", W_SIG, [(129.76, 106.54), (112.8, 106.54),
                               (112.8, 103.4), (106.6, 103.4),
                               (106.6, 109.31), (108.73, 109.31)]),
    ("PMS_RESET", "F.Cu", W_SIG, [(129.76, 109.08), (112.0, 109.08),
                                  (112.0, 104.2), (107.4, 104.2),
                                  (107.4, 108.04), (108.73, 108.04)]),
    ("PMS_SET", "F.Cu", W_SIG, [(129.76, 116.7), (111.3, 116.7),
                                (111.3, 110.58), (110.0, 110.58)]),
    # +3V3 on F.Cu: J1.3 -> C4 -> C3 -> bus -> sensor headers / pull-ups
    ("+3V3", "F.Cu", W_PWR, [(145.0, 109.08), (151.5, 109.08), (151.5, 120.0)]),
    ("+3V3", "F.Cu", W_PWR, [(151.5, 120.0), (151.5, 126.0),
                             (151.5, V33_BUS_Y), (114.5, V33_BUS_Y)]),
    ("+3V3", "F.Cu", W_PWR, [(114.5, V33_BUS_Y), (114.5, 134.5)]),
    ("+3V3", "F.Cu", W_PWR, [(148.0, V33_BUS_Y), (148.0, 135.5)]),
    ("+3V3", "F.Cu", W_PWR, [(136.5, V33_BUS_Y), (136.5, 135.5)]),
    ("+3V3", "F.Cu", W_PWR, [(125.0, V33_BUS_Y), (125.0, 135.5)]),
    # I2C SDA: B.Cu bus, F.Cu stubs to the headers
    ("I2C_SDA", "B.Cu", W_SIG, [(145.0, 111.62), (140.38, 111.62),
                                (140.38, SDA_BUS_Y), (106.88, SDA_BUS_Y),
                                (106.88, 128.5)]),
    ("I2C_SDA", "F.Cu", W_SIG, [(140.38, SDA_BUS_Y), (140.38, 135.5)]),
    ("I2C_SDA", "F.Cu", W_SIG, [(128.88, SDA_BUS_Y), (128.88, 135.5)]),
    ("I2C_SDA", "F.Cu", W_SIG, [(117.38, SDA_BUS_Y), (117.38, 135.5)]),
    # I2C SCL: B.Cu bus and stubs
    ("I2C_SCL", "B.Cu", W_SIG, [(145.0, 114.16), (142.92, 114.16),
                                (142.92, 135.5)]),
    ("I2C_SCL", "B.Cu", W_SIG, [(142.92, SCL_BUS_Y), (106.88, SCL_BUS_Y),
                                (106.88, 134.5)]),
    ("I2C_SCL", "B.Cu", W_SIG, [(131.42, SCL_BUS_Y), (131.42, 135.5)]),
    ("I2C_SCL", "B.Cu", W_SIG, [(119.92, SCL_BUS_Y), (119.92, 135.5)]),
]

VIAS = [  # (net, x, y)
    ("I2C_SDA", 140.38, SDA_BUS_Y),
    ("I2C_SDA", 128.88, SDA_BUS_Y),
    ("I2C_SDA", 117.38, SDA_BUS_Y),
]


def pad_net_map():
    """(ref, pad) -> net name; unlisted pads are unconnected."""
    m = {}
    for net, nodes in NETS.items():
        for node in nodes:
            if node in m:
                raise ValueError(f"{node} assigned to {m[node]} and {net}")
            m[node] = net
    return m


if __name__ == "__main__":
    for k, v in sorted(pad_net_map().items()):
        print(k, v)
