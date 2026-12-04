#!/usr/bin/env python3
"""Generate air-sensor.kicad_sch from netlist.py (KiCad 7 format).

Connectivity is expressed with net labels on every pin (no wires), so the
schematic is a faithful, reviewable rendering of netlist.NETS. Requires
`kiutils` (pip install kiutils) and the stock KiCad symbol libraries.

    python3 gen_schematic.py
"""
import os
import sys
import uuid

from kiutils.items.common import Effects, Font, Justify, PageSettings, Position, Property, TitleBlock
from kiutils.items.schitems import (HierarchicalSheetInstance, LocalLabel,
                                    NoConnect, SchematicSymbol,
                                    SymbolProjectInstance, SymbolProjectPath,
                                    Text)
from kiutils.schematic import Schematic
from kiutils.symbol import SymbolLib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netlist as N  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "air-sensor", "air-sensor.kicad_sch"))
SYMDIR = os.environ.get("KICAD7_SYMBOL_DIR", "/usr/share/kicad/symbols")
PROJECT = "air-sensor"

# Symbol placement on an A4 sheet (all on the 2.54 mm grid)
PLACE = {
    "J1": (50.8, 55.88), "J2": (50.8, 106.68),
    "J3": (129.54, 55.88), "J4": (129.54, 106.68),
    "J5": (214.63, 45.72), "J6": (214.63, 78.74), "J7": (214.63, 111.76),
    "C1": (60.96, 160.02), "C2": (86.36, 160.02),
    "C3": (111.76, 160.02), "C4": (137.16, 160.02),
    "R1": (167.64, 160.02), "R2": (193.04, 160.02),
}


def uid():
    return str(uuid.uuid4())


def eff(size=1.27, justify=None, hide=False):
    e = Effects(font=Font(height=size, width=size), hide=hide)
    if justify:
        e.justify = Justify(horizontally=justify)
    return e


def load_symbols():
    libs = {}
    for nick in ("Connector_Generic", "Device"):
        libs[nick] = SymbolLib.from_file(os.path.join(SYMDIR, nick + ".kicad_sym"))
    return libs


def lib_symbol(libs, lib_id):
    nick, name = lib_id.split(":")
    for s in libs[nick].symbols:
        if s.entryName == name:
            s.libraryNickname = nick
            return s
    raise KeyError(lib_id)


def pins_of(sym):
    out = []
    for unit in sym.units:
        out.extend(unit.pins)
    return out


def main():
    libs = load_symbols()
    sch = Schematic.create_new()
    sch.version = 20230121
    sch.generator = "eeschema"
    sch.uuid = uid()
    sch.paper = PageSettings(paperSize="A4")
    sch.titleBlock = TitleBlock()
    sch.titleBlock.title = "esp32-air-sensor carrier board"
    sch.titleBlock.revision = "0.1"
    sch.titleBlock.company = "github.com/uskanda/esp32-air-sensor"
    sch.titleBlock.comments = {
        1: "Generated from hardware/kicad/scripts/netlist.py - edit that file, not this one",
        2: "ESP32-C3 SuperMini Plus + PMS7003 + SGP41 + SHT40",
    }
    sch.sheetInstances = [HierarchicalSheetInstance(instancePath="/", page="1")]

    padmap = N.pad_net_map()
    used = {}

    for ref, (lib_id, value, fplib, fpname, _) in N.PARTS.items():
        sym = lib_symbol(libs, lib_id)
        used[lib_id] = sym
        x, y = PLACE[ref]
        nick, name = lib_id.split(":")
        inst = SchematicSymbol(
            libraryNickname=nick, entryName=name,
            position=Position(X=x, Y=y, angle=0), unit=1,
            inBom=True, onBoard=True, uuid=uid(),
            dnp=("DNP" in value) or None,
        )
        if ref.startswith("J"):
            ref_pos = Position(X=x, Y=y - 13.97, angle=0)
            val_pos = Position(X=x, Y=y - 11.43, angle=0)
            just = None
        else:  # 2-pin parts: text to the right, labels above/below
            ref_pos = Position(X=x + 2.54, Y=y - 1.27, angle=0)
            val_pos = Position(X=x + 2.54, Y=y + 1.27, angle=0)
            just = "left"
        inst.properties = [
            Property(key="Reference", value=ref, id=0, position=ref_pos,
                     effects=eff(justify=just)),
            Property(key="Value", value=value, id=1, position=val_pos,
                     effects=eff(justify=just)),
            Property(key="Footprint", value=f"{fplib}:{fpname}", id=2,
                     position=Position(X=x, Y=y, angle=0), effects=eff(hide=True)),
            Property(key="Datasheet", value="~", id=3,
                     position=Position(X=x, Y=y, angle=0), effects=eff(hide=True)),
        ]
        inst.pins = {}
        inst.instances = [SymbolProjectInstance(name=PROJECT, paths=[
            SymbolProjectPath(sheetInstancePath="/" + sch.uuid, reference=ref, unit=1)])]

        for pin in pins_of(sym):
            inst.pins[pin.number] = uid()
            # library Y axis points up, schematic Y axis points down
            px, py = x + pin.position.X, y - pin.position.Y
            net = padmap.get((ref, pin.number))
            if net:
                # label text points away from the symbol body
                angle = (pin.position.angle + 180) % 360
                justify = "right" if angle == 180 else ("left" if angle == 0 else None)
                sch.labels.append(LocalLabel(
                    text=net, position=Position(X=px, Y=py, angle=angle),
                    effects=eff(justify=justify), uuid=uid()))
            else:
                sch.noConnects.append(NoConnect(position=Position(X=px, Y=py), uuid=uid()))

            # pin function annotation to the right of connector bodies
            label = N.PIN_LABELS.get(ref, {}).get(pin.number)
            # (skipped for J3: its right-hand pins carry net labels there)
            if label and ref.startswith("J") and ref != "J3":
                sch.texts.append(Text(text=label,
                                      position=Position(X=x + 3.81, Y=py, angle=0),
                                      effects=eff(size=1.0, justify="left"), uuid=uid()))
        sch.schematicSymbols.append(inst)

    sch.libSymbols = list(used.values())

    notes = [
        "GPIO: 3=SCL 4=SDA 5=PMS_RESET 6=UART TX->PMS RX 7=UART RX<-PMS TX 10=PMS_SET",
        "GPIO8 = on-board WS2812 (status), GPIO9 = BOOT. GPIO2/20/21 unused on purpose.",
        "PMS7003: 5 V supply, 3.3 V logic. J3 = native 1.27 mm 2x5 (F-F IDC ribbon).",
        "J4 = PMS_ALT for adapter boards (RESET RX TX 5V GND SET), wired in parallel.",
        "SGP41/SHT40 modules carry their own pull-ups; R1/R2 are DNP by default.",
    ]
    for i, line in enumerate(notes):
        sch.texts.append(Text(text=line, position=Position(X=25.4, Y=180.34 + i * 3.81, angle=0),
                              effects=eff(size=1.5, justify="left"), uuid=uid()))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sch.to_file(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
