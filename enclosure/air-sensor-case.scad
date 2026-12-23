// esp32-air-sensor enclosure (parametric), v0.3
// ---------------------------------------------------------------------------
// Three bays in a row, separated by internal walls:
//
//   [ PMS7003 bay ][ PCB bay (carrier + SuperMini) ][ sensor chamber ]
//      -X end                                              +X end
//
//  * The +Y side wall is the "port side": it carries the PMS7003 grille and
//    the USB-C opening. Wall-mounted, the case hangs with +Y pointing down.
//  * PMS7003 lies flat with its CONNECTOR FACE UP and its port face (the
//    48 x 12 mm side with the slot and the rectangular opening) against the
//    +Y wall. Its 2x5 connector then sits at the -X end, in line with J3 on
//    the carrier board, so the ribbon runs straight along X without a twist.
//  * The carrier board is placed exactly as KiCad shows it from the top:
//    board left edge (J3) toward the PMS7003, USB-C edge toward +Y.
//  * SGP41 + SHT40 sit in their own vented chamber at the opposite (+X) end,
//    away from the PMS exhaust and the ESP32 self-heating.
//
// Units: mm. Print base and lid separately (PETG or PLA; NOT ABS/ASA - fresh
// ABS/ASA prints off-gas styrene, which is exactly what the SGP41 measures).
//
//   openscad -D 'part="base"' -o base.stl air-sensor-case.scad
//   openscad -D 'part="lid"'  -o lid.stl  air-sensor-case.scad
//   openscad -D 'part="assembly"' ...      (preview with dummy parts)
//   python3 check_fit.py                   (renders part="check", the sum of
//                                           all collisions, and fails unless
//                                           its volume is zero)
// ---------------------------------------------------------------------------

part = "assembly";          // "base" | "lid" | "assembly" | "check"

/* [General] */
wall      = 2.0;
floor_t   = 2.0;
lid_t     = 2.0;
corner_r  = 3.0;
clr       = 0.5;            // fit clearance around parts
$fn       = 40;

/* [PMS7003] - measure your unit! */
// Datasheet view with the connector face toward you: 37 wide, 48 long, the
// connector in the top-right corner, the port face on the right-hand side.
pms_l = 48.0;               // along X (connector end at -X)
pms_w = 37.0;               // along Y (port face at +Y)
pms_h = 12.0;
pms_port_gap = 1.0;         // gap between port face and +Y wall (keep small)
// Boundary between the two openings on the port face, measured from the
// connector (-X) end of the sensor. Slot = 5..15 mm, rectangle = 31..42 mm.
pms_divider_x = 23.0;
// Centre of the 2x5 connector: [from the connector (-X) end, from the port face]
pms_conn = [5.7, 7.1];
pms_hold = true;            // lid posts that keep the sensor down when wall-mounted

/* [Carrier PCB] (hardware/kicad: 56 x 40, M2 holes 3 mm from edges) */
pcb_l = 56.0;               // along X
pcb_w = 40.0;               // along Y
pcb_hole_inset = 3.0;
standoff_h = 7.0;           // keyhole pockets (4.2) + 2.5 for leads + margin
pcb_t = 1.6;
// Free height above the PCB. SuperMini on sockets needs 15.3 mm, a Dupont
// housing on J4..J7 needs 2.5 + 14 mm plus room to bend the wires.
pcb_headroom = 21.0;
// USB-C of the SuperMini: centre offset from the PCB's left (-X) edge, and
// height of its centre above the PCB top: 8.5 socket + 2.5 pin-header
// plastic + 1.0 SuperMini PCB + 1.6 (half the receptacle).
usb_x_on_pcb = 37.38;
usb_z_above_pcb = 13.6;
usb_hole = [13.0, 7.5];     // USB-C overmould is at most 12.35 x 6.5
// J3 centre on the PCB: [from the left (-X) edge, from the USB (+Y) edge]
j3_on_pcb = [9.4, 8.0];

/* [Sensor chamber] */
chamber_l = 24.0;           // along X
// Mounting pads for the two breakout boards (stuck with acrylic foam tape;
// never silicone - siloxanes poison MOX gas sensors).
sgp_pad = [16.0, 13.0];
sht_pad = [14.0, 11.0];
pad_h   = 6.0;

/* [Internal walls] */
iwall = 1.6;
ribbon_slot = [12.0, 10.0]; // PMS 2x5 ribbon passage (top of wall)
cable_slot  = [10.0, 5.0];  // sensor cables passage (top of wall)

/* [Vents] */
slot_w = 1.6;
slot_pitch = 3.6;

/* [Lid] */
screw_d = 2.6;              // M2.5 self-tapping into the corner bosses
boss_d  = 6.0;
lip_h   = 2.0;              // locating lip that drops inside the walls
lip_t   = 1.2;
label_rot = 0;              // 180 = label reads upright when the case hangs on a wall

/* [Wall mount] */
keyhole = true;             // two roofed keyholes in the floor, under the PCB
key_head_d = 8.0;           // entry hole: screw head up to 7.5 mm
key_slot_w = 4.0;           // screw shank up to 3.5 mm
key_travel = 8.0;           // how far the case drops onto the screws
key_head_h = 3.4;           // room for the screw head above the floor
key_roof_t = 0.8;           // roof between the screw head and the PCB

// ---------------------------------------------------------------------------
// Derived dimensions
// ---------------------------------------------------------------------------
boss_reach = boss_d - 1;                            // corner boss reach into the box
inner_h = standoff_h + pcb_t + pcb_headroom;        // floor top -> lid underside
in_w = max(pms_w + pms_port_gap + clr + 2.2, pcb_w + 2 * clr + 2);   // inner Y
pms_end_gap = boss_reach + clr;                     // keeps the PMS clear of the bosses
bay_pms = pms_end_gap + pms_l + clr;                // inner X of PMS bay
bay_pcb = pcb_l + 2 * clr + 2;
in_l = bay_pms + iwall + bay_pcb + iwall + chamber_l;
out_l = in_l + 2 * wall;
out_w = in_w + 2 * wall;
out_h = floor_t + inner_h;

x_pcb_bay = wall + bay_pms + iwall;                 // start of PCB bay (outer coords)
x_chamber = x_pcb_bay + bay_pcb + iwall;
pms_x0 = wall + pms_end_gap;                        // PMS origin (outer coords)
pms_y0 = wall + in_w - pms_port_gap - pms_w;
pcb_x0 = x_pcb_bay + 1 + clr;                       // PCB origin (outer coords)
pcb_y0 = wall + in_w - 1 - clr - pcb_w;             // USB edge 1.5 mm from the +Y wall
pcb_top = floor_t + standoff_h + pcb_t;
usb_x = pcb_x0 + usb_x_on_pcb;
usb_z = pcb_top + usb_z_above_pcb;
// ribbon passage: halfway between the PMS connector and J3
ribbon_y = (pms_y0 + pms_w - pms_conn[1] + pcb_y0 + pcb_w - j3_on_pcb[1]) / 2;
fin_h = floor_t + pms_h + 2;                        // port-gap fins
key_x = [x_pcb_bay + 12, x_pcb_bay + bay_pcb - 12];
key_y = out_w / 2 + key_travel / 2;                 // entry hole; slot runs toward -Y

assert(!keyhole || standoff_h >= key_head_h + key_roof_t + 2.5,
       "standoff_h too low: PCB solder joints would touch the keyhole pockets");
assert(pcb_headroom >= usb_z_above_pcb + 1.6 + 1,
       "pcb_headroom too low for the SuperMini");
assert(usb_z + usb_hole[1] / 2 <= out_h - lip_h,
       "USB opening runs into the lid lip");

echo(str("outer size: ", out_l, " x ", out_w, " x ", out_h + lid_t, " mm"));
echo(str("keyhole spacing: ", key_x[1] - key_x[0], " mm"));

module rbox(l, w, h, r) {
    hull() for (x = [r, l - r], y = [r, w - r]) translate([x, y, 0]) cylinder(r = r, h = h);
}

function boss_positions() = [
    [wall + boss_d / 2 - 1, wall + boss_d / 2 - 1],
    [out_l - wall - boss_d / 2 + 1, wall + boss_d / 2 - 1],
    [wall + boss_d / 2 - 1, out_w - wall - boss_d / 2 + 1],
    [out_l - wall - boss_d / 2 + 1, out_w - wall - boss_d / 2 + 1],
];

function pcb_holes() = [
    [pcb_x0 + pcb_hole_inset, pcb_y0 + pcb_hole_inset],
    [pcb_x0 + pcb_l - pcb_hole_inset, pcb_y0 + pcb_hole_inset],
    [pcb_x0 + pcb_hole_inset, pcb_y0 + pcb_w - pcb_hole_inset],
    [pcb_x0 + pcb_l - pcb_hole_inset, pcb_y0 + pcb_w - pcb_hole_inset],
];

// X positions of the three fins in the gap between the PMS port face and the
// +Y wall: one at each end and the divider between inlet and outlet.
function pms_fins() = [pms_x0 + 0.4, pms_x0 + pms_divider_x - 0.6, pms_x0 + pms_l - 1.6];

// ---------------------------------------------------------------------------
// Wall-mount keyhole: entry hole at the origin, slot toward -Y. The screw head
// stays inside a closed pocket so it can never touch the PCB above it.
// ---------------------------------------------------------------------------
module keyhole_pocket() {
    hull() for (y = [0, -key_travel]) translate([0, y, 0])
        cylinder(d = key_head_d + 1 + 2.4, h = floor_t + key_head_h + key_roof_t);
}

module keyhole_cut() {
    translate([0, 0, -1]) cylinder(d = key_head_d, h = floor_t + 1.01);
    hull() for (y = [0, -key_travel]) translate([0, y, -1])
        cylinder(d = key_slot_w, h = floor_t + 1.01);
    hull() for (y = [0, -key_travel]) translate([0, y, floor_t - 0.01])
        cylinder(d = key_head_d + 1, h = key_head_h + 0.01);
}

// ---------------------------------------------------------------------------
// Base
// ---------------------------------------------------------------------------
module base() {
    // Fins between the PMS port face and the +Y wall. Added after the grille
    // cut so they also blank the grille slot they sit on. The sensor rests
    // against them, which sets pms_port_gap.
    for (x = pms_fins())
        translate([x, wall + in_w - pms_port_gap, 0])
            cube([1.2, pms_port_gap + wall - 0.2, fin_h]);
    difference() {
        union() {
            difference() {
                rbox(out_l, out_w, out_h, corner_r);
                translate([wall, wall, floor_t]) cube([in_l, in_w, inner_h + 1]);
            }
            // internal walls (full height minus cable slots)
            for (x = [wall + bay_pms, x_chamber - iwall])
                translate([x, wall - 0.5, 0]) cube([iwall, in_w + 1, out_h]);
            // corner screw bosses
            for (p = boss_positions()) translate([p[0], p[1], 0])
                cylinder(d = boss_d, h = out_h);
            // PCB standoffs
            for (p = pcb_holes()) translate([p[0], p[1], 0])
                cylinder(d = 5.0, h = floor_t + standoff_h);
            // PMS7003: rail on the -Y side, two stop ribs at the -X end. The
            // +X end stops against the internal wall, the +Y side on the fins.
            translate([pms_x0 + 6, pms_y0 - clr - 1.2, 0])
                cube([pms_l - 12, 1.2, floor_t + 5]);
            for (y = [pms_y0 + 8, pms_y0 + pms_w - 8 - 1.2])
                translate([wall - 0.01, y, 0])
                    cube([pms_end_gap - clr + 0.01, 1.2, floor_t + 5]);
            // sensor pads in the chamber
            translate([x_chamber + 2, wall + 4, 0])
                cube([sgp_pad[0], sgp_pad[1], floor_t + pad_h]);
            translate([x_chamber + 2, wall + in_w - 4 - sht_pad[1], 0])
                cube([sht_pad[0], sht_pad[1], floor_t + pad_h]);
            // closed pockets around the wall-mount screw heads
            if (keyhole) for (x = key_x) translate([x, key_y, 0]) keyhole_pocket();
        }
        // screw holes in the bosses
        for (p = boss_positions()) translate([p[0], p[1], floor_t + 2])
            cylinder(d = screw_d - 0.4, h = out_h);
        // PCB standoff pilot holes (M2 self-tapping)
        for (p = pcb_holes()) translate([p[0], p[1], 1])
            cylinder(d = 1.7, h = floor_t + standoff_h);
        // PMS grille in the +Y wall, over the whole port face
        for (i = [0 : floor((pms_l - 4 - slot_w) / slot_pitch)])
            translate([pms_x0 + 2 + i * slot_pitch, out_w - wall - 1, floor_t + 0.8])
                cube([slot_w, wall + 2, pms_h - 0.8]);
        // cable passages through the internal walls
        translate([wall + bay_pms - 1, ribbon_y - ribbon_slot[0] / 2,
                   out_h - ribbon_slot[1]])
            cube([iwall + 2, ribbon_slot[0], ribbon_slot[1] + 1]);
        translate([x_chamber - iwall - 1, wall + (in_w - cable_slot[0]) / 2,
                   out_h - cable_slot[1]])
            cube([iwall + 2, cable_slot[0], cable_slot[1] + 1]);
        // USB-C opening in the +Y wall
        translate([usb_x - usb_hole[0] / 2, out_w - wall - 1, usb_z - usb_hole[1] / 2])
            cube([usb_hole[0], wall + 2, usb_hole[1]]);
        // sensor chamber vents: +X end wall and both side walls (kept clear
        // of the corner bosses)
        for (i = [0 : floor((in_w - 2 * boss_reach - 2 - slot_w) / slot_pitch)])
            translate([out_l - wall - 1, wall + boss_reach + 1 + i * slot_pitch, floor_t + 3])
                cube([wall + 2, slot_w, inner_h - 6]);
        for (y = [-1, out_w - wall - 1])
            for (i = [0 : floor((chamber_l - boss_reach - 4 - slot_w) / slot_pitch)])
                translate([x_chamber + 3 + i * slot_pitch, y, floor_t + 3])
                    cube([slot_w, wall + 2, inner_h - 6]);
        // wall-mount keyholes
        if (keyhole) for (x = key_x) translate([x, key_y, 0]) keyhole_cut();
    }
}

// ---------------------------------------------------------------------------
// Lid (printed upside down: flat face on the bed). z = 0 is its underside.
// ---------------------------------------------------------------------------
module lid() {
    difference() {
        union() {
            rbox(out_l, out_w, lid_t, corner_r);
            // locating lip, interrupted at the bosses and the internal walls
            difference() {
                translate([wall + clr, wall + clr, -lip_h])
                    cube([in_l - 2 * clr, in_w - 2 * clr, lip_h + 0.01]);
                translate([wall + clr + lip_t, wall + clr + lip_t, -lip_h - 1])
                    cube([in_l - 2 * clr - 2 * lip_t, in_w - 2 * clr - 2 * lip_t, lip_h + 2]);
                for (p = boss_positions()) translate([p[0], p[1], -lip_h - 1])
                    cylinder(d = boss_d + 1, h = lip_h + 2);
                for (x = [wall + bay_pms, x_chamber - iwall])
                    translate([x - clr, 0, -lip_h - 1]) cube([iwall + 2 * clr, out_w, lip_h + 2]);
            }
            // posts that hold the PMS7003 down (clear of connector and ribbon)
            if (pms_hold) for (x = [pms_x0 + 10, pms_x0 + pms_l - 10])
                translate([x, pms_y0 + 10, -(inner_h - pms_h - 0.4)])
                    cylinder(d = 5, h = inner_h - pms_h - 0.4 + 0.01);
        }
        // screw holes + countersink
        for (p = boss_positions()) translate([p[0], p[1], -3]) {
            cylinder(d = screw_d + 0.3, h = 10);
            translate([0, 0, 3 + lid_t - 1.4]) cylinder(d1 = screw_d + 0.3, d2 = 5.2, h = 1.41);
        }
        // vents over the sensor chamber (kept clear of the screw countersinks)
        for (i = [0 : floor((chamber_l - 6 - slot_w) / slot_pitch)])
            translate([x_chamber + 3 + i * slot_pitch, wall + boss_reach + 2, -1])
                cube([slot_w, in_w - 2 * boss_reach - 4, lid_t + 2]);
        // vents over the PCB bay (lets the ESP32's heat escape upward)
        for (i = [0 : floor((bay_pcb - 16) / slot_pitch)])
            translate([x_pcb_bay + 8 + i * slot_pitch, wall + 6, -1])
                cube([slot_w, in_w - 12, lid_t + 2]);
        // label recess
        translate([wall + 15, out_w / 2, lid_t - 0.6]) rotate([0, 0, label_rot])
            linear_extrude(1) text("AIR", size = 6, font = "Liberation Sans:style=Bold",
                                   halign = "center", valign = "center");
    }
}

// ---------------------------------------------------------------------------
// Dummy parts for the assembly preview and the collision check
// ---------------------------------------------------------------------------
module pms_body() {
    translate([pms_x0, pms_y0, floor_t]) cube([pms_l, pms_w, pms_h]);
}

module pms_plug() {         // 2x5 IDC socket on the connector + ribbon start
    translate([pms_x0 + pms_conn[0] - 2.6, pms_y0 + pms_w - pms_conn[1] - 6.5, floor_t + pms_h])
        cube([5.2, 13.0, 7.0]);
}

module pcb_board() {
    translate([pcb_x0, pcb_y0, floor_t + standoff_h]) cube([pcb_l, pcb_w, pcb_t]);
}

module pcb_solder_side() {  // leads under the PCB, up to 2.5 mm long
    translate([pcb_x0 + 6, pcb_y0 + 1, floor_t + standoff_h - 2.5])
        cube([pcb_l - 12, pcb_w - 2, 2.5]);
}

module supermini() {        // sockets + pin-header plastic, module PCB, USB-C
    translate([usb_x - 9, pcb_y0 + pcb_w - 1.6 - 22.5, pcb_top]) {
        translate([0, 0, 0]) cube([18, 22.5, 11.0]);
        translate([0, 0, 11.0]) cube([18, 22.5, 1.0]);
    }
    translate([usb_x - 4.5, pcb_y0 + pcb_w - 7.4, usb_z - 1.6]) cube([9, 7.4, 3.2]);
}

module usb_plug() {         // largest overmould the USB-C spec allows
    translate([usb_x - 12.35 / 2, pcb_y0 + pcb_w + 0.2, usb_z - 6.5 / 2])
        cube([12.35, 30, 6.5]);
}

module dupont_plugs() {     // Dupont housings on J5/J6 with room for the wire bend
    for (x = [39.1, 27.6])
        translate([pcb_x0 + x, pcb_y0 + 3.2, pcb_top]) cube([10.2, 2.6, 2.5 + 14 + 3]);
}

module sensor_boards() {
    translate([x_chamber + 2, wall + 4, floor_t + pad_h]) cube([sgp_pad[0], sgp_pad[1], 1.6]);
    translate([x_chamber + 2, wall + in_w - 4 - sht_pad[1], floor_t + pad_h])
        cube([sht_pad[0], sht_pad[1], 1.6]);
}

module key_screws() {       // screw heads in both end positions
    if (keyhole) for (x = key_x, y = [0, -key_travel])
        translate([x, key_y + y, floor_t]) cylinder(d = 7.5, h = 3.0);
}

module dummies() {
    color("silver") pms_body();
    color("dimgray") pms_plug();
    color("green") pcb_board();
    color("black") supermini();
    color("gray") dupont_plugs();
    color("purple") sensor_boards();
}

// Everything that must NOT overlap: lid vs. base, and both vs. the parts.
// Parts that merely touch leave zero-volume faces; check_fit.py measures the
// volume of this object and expects 0.
module shell() {
    base();
    translate([0, 0, out_h]) lid();
}

module check() {
    intersection() { base(); translate([0, 0, out_h]) lid(); }
    intersection() {
        shell();
        union() {
            pms_body();
            pms_plug();
            pcb_board();
            pcb_solder_side();
            supermini();
            usb_plug();
            dupont_plugs();
            sensor_boards();
            key_screws();
        }
    }
}

if (part == "base") base();
else if (part == "lid") rotate([180, 0, 0]) lid();
else if (part == "check") check();
else {
    color("lightgray", 0.9) base();
    dummies();
    color("white", 0.35) translate([0, 0, out_h + 8]) lid();
}
