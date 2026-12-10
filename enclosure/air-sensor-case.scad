// esp32-air-sensor enclosure (parametric)
// ---------------------------------------------------------------------------
// Three bays in a row, separated by internal walls:
//
//   [ PMS7003 bay ][ PCB bay (carrier + SuperMini) ][ sensor chamber ]
//      -X end                                              +X end
//
//  * PMS7003 port face points at the -X end wall (grille + divider fin so the
//    exhaust is not sucked back into the inlet).
//  * SGP41 + SHT40 sit in their own vented chamber at the opposite (+X) end,
//    away from the PMS exhaust and the ESP32 self-heating.
//  * USB-C exits through the front (-Y) wall.
//
// Units: mm. Print base and lid separately (PETG or PLA; NOT ABS/ASA - fresh
// ABS/ASA prints off-gas styrene, which is exactly what the SGP41 measures).
//
//   openscad -D 'part="base"' -o base.stl air-sensor-case.scad
//   openscad -D 'part="lid"'  -o lid.stl  air-sensor-case.scad
//   openscad -D 'part="assembly"' ...      (preview with dummy parts)
// ---------------------------------------------------------------------------

part = "assembly";          // "base" | "lid" | "assembly"

/* [General] */
wall      = 2.0;
floor_t   = 2.0;
lid_t     = 2.0;
inner_h   = 24.0;           // floor top -> lid underside
corner_r  = 3.0;
clr       = 0.5;            // fit clearance around parts
$fn       = 40;

/* [PMS7003] - measure your unit! */
pms_l = 48.0;               // along X (port face -> connector end)
pms_w = 37.0;               // along Y
pms_h = 12.0;
pms_gap_front = 1.0;        // gap between port face and -X wall (keep small)
// Divider fin between inlet and outlet, measured from the -Y inner wall.
// Set it to the boundary between the two openings on YOUR sensor.
pms_divider_y = 18.5;

/* [Carrier PCB] (hardware/kicad: 56 x 40, M2 holes 3 mm from edges) */
pcb_l = 56.0;               // along X
pcb_w = 40.0;               // along Y
pcb_hole_inset = 3.0;
standoff_h = 4.0;
pcb_t = 1.6;
// USB-C of the SuperMini: centre offset from the PCB's left (-X) edge, and
// height of its centre above the PCB top (8.5 socket + 1.0 module + 1.6)
usb_x_on_pcb = 37.38;        // PCB left edge -> USB-C centre (SuperMini centre)
usb_z_above_pcb = 11.1;
usb_hole = [12.0, 7.5];      // fits most USB-C plug overmolds

/* [Sensor chamber] */
chamber_l = 24.0;           // along X
// Mounting pads for the two breakout boards (stuck with acrylic foam tape;
// never silicone - siloxanes poison MOX gas sensors).
sgp_pad = [16.0, 13.0];
sht_pad = [14.0, 11.0];
pad_h   = 6.0;

/* [Internal walls] */
iwall = 1.6;
ribbon_slot = [12.0, 4.0];  // PMS 2x5 ribbon passage (top of wall)
cable_slot  = [10.0, 5.0];  // sensor cables passage (top of wall)

/* [Vents] */
slot_w = 1.6;
slot_pitch = 3.6;

/* [Mounting] */
screw_d = 2.6;              // M2.5 self-tapping into the corner bosses
boss_d  = 6.0;
keyhole = true;             // two keyholes in the floor for wall mounting

// ---------------------------------------------------------------------------
// Derived dimensions
// ---------------------------------------------------------------------------
in_w = max(pms_w, pcb_w) + 2 * clr + 2;            // inner Y
bay_pms = pms_gap_front + pms_l + clr + 2;         // inner X of PMS bay
bay_pcb = pcb_l + 2 * clr + 2;
in_l = bay_pms + iwall + bay_pcb + iwall + chamber_l;
out_l = in_l + 2 * wall;
out_w = in_w + 2 * wall;
out_h = floor_t + inner_h;

x_pcb_bay = wall + bay_pms + iwall;                 // start of PCB bay (outer coords)
x_chamber = x_pcb_bay + bay_pcb + iwall;
pcb_x0 = x_pcb_bay + 1 + clr;                       // PCB origin (outer coords)
pcb_y0 = wall + (in_w - pcb_w) / 2;

echo(str("outer size: ", out_l, " x ", out_w, " x ", out_h + lid_t, " mm"));

module rbox(l, w, h, r) {
    hull() for (x = [r, l - r], y = [r, w - r]) translate([x, y, 0]) cylinder(r = r, h = h);
}

module vent_slots(len, n, depth) {
    for (i = [0 : n - 1])
        translate([i * slot_pitch, 0, 0]) cube([slot_w, len, depth]);
}

// ---------------------------------------------------------------------------
// Base
// ---------------------------------------------------------------------------
module base() {
    // divider fin between PMS inlet and outlet (added after the grille cut so
    // it also blanks the grille slot it sits on)
    translate([wall - 0.6, wall + pms_divider_y - 0.6, 0])
        cube([pms_gap_front + 0.8, 1.2, out_h - 0.01]);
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
            // PMS7003: rear stops and side rails
            translate([wall + pms_gap_front + pms_l + clr, wall + 2, 0])
                cube([2.3, in_w - 4, floor_t + 6]);
            for (y = [wall + (in_w - pms_w) / 2 - clr - 1.2,
                      wall + (in_w + pms_w) / 2 + clr])
                translate([wall + pms_gap_front + 6, y, 0])
                    cube([pms_l - 12, 1.2, floor_t + 5]);
            // sensor pads in the chamber
            translate([x_chamber + 2, wall + 4, 0])
                cube([sgp_pad[0], sgp_pad[1], floor_t + pad_h]);
            translate([x_chamber + 2, wall + in_w - 4 - sht_pad[1], 0])
                cube([sht_pad[0], sht_pad[1], floor_t + pad_h]);
        }
        // screw holes in the bosses
        for (p = boss_positions()) translate([p[0], p[1], floor_t + 2])
            cylinder(d = screw_d - 0.4, h = out_h);
        // PCB standoff pilot holes (M2 self-tapping)
        for (p = pcb_holes()) translate([p[0], p[1], 1])
            cylinder(d = 1.7, h = floor_t + standoff_h);
        // PMS grille on the -X end wall
        translate([-1, wall + 3, floor_t + 1.5])
            rotate([0, 0, 0]) for (i = [0 : floor((in_w - 6) / slot_pitch)])
                translate([0, i * slot_pitch, 0]) cube([wall + 2, slot_w, pms_h - 1]);
        // cable passages through the internal walls
        translate([wall + bay_pms - 1, wall + (in_w - ribbon_slot[0]) / 2,
                   out_h - ribbon_slot[1]])
            cube([iwall + 2, ribbon_slot[0], ribbon_slot[1] + 1]);
        translate([x_chamber - iwall - 1, wall + (in_w - cable_slot[0]) / 2,
                   out_h - cable_slot[1]])
            cube([iwall + 2, cable_slot[0], cable_slot[1] + 1]);
        // USB-C opening in the front (-Y) wall
        translate([pcb_x0 + usb_x_on_pcb - usb_hole[0] / 2, -1,
                   floor_t + standoff_h + pcb_t + usb_z_above_pcb - usb_hole[1] / 2])
            cube([usb_hole[0], wall + 2, usb_hole[1]]);
        // sensor chamber vents: +X end wall and both side walls
        translate([out_l - wall - 1, wall + 3, floor_t + 3])
            for (i = [0 : floor((in_w - 6) / slot_pitch)])
                translate([0, i * slot_pitch, 0]) cube([wall + 2, slot_w, inner_h - 6]);
        for (y = [-1, out_w - wall - 1])
            translate([x_chamber + 3, y, floor_t + 3])
                for (i = [0 : floor((chamber_l - 6) / slot_pitch)])
                    translate([i * slot_pitch, 0, 0]) cube([slot_w, wall + 2, inner_h - 6]);
        // wall-mount keyholes
        if (keyhole) for (x = [x_pcb_bay + 10, x_pcb_bay + bay_pcb - 10])
            translate([x, out_w / 2, -1]) {
                cylinder(d = 8, h = floor_t + 2);
                translate([-2, 0, 0]) cube([4, 8, floor_t + 2]);
            }
    }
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

// ---------------------------------------------------------------------------
// Lid (printed upside down: flat face on the bed)
// ---------------------------------------------------------------------------
module lid() {
    difference() {
        union() {
            rbox(out_l, out_w, lid_t, corner_r);
            // locating lip that drops inside the walls
            translate([wall + clr, wall + clr, -2])
                difference() {
                    cube([in_l - 2 * clr, in_w - 2 * clr, 2.01]);
                    translate([1.2, 1.2, -1]) cube([in_l - 2 * clr - 2.4, in_w - 2 * clr - 2.4, 4]);
                    // clear the bosses
                    for (p = boss_positions()) translate([p[0] - wall - clr, p[1] - wall - clr, -1])
                        cylinder(d = boss_d + 1, h = 4);
                }
        }
        // screw holes + countersink
        for (p = boss_positions()) translate([p[0], p[1], -3]) {
            cylinder(d = screw_d + 0.3, h = 10);
            translate([0, 0, 3 + lid_t - 1.4]) cylinder(d1 = screw_d + 0.3, d2 = 5.2, h = 1.41);
        }
        // vents over the sensor chamber
        translate([x_chamber + 3, wall + 4, -3])
            vent_slots(in_w - 8, floor((chamber_l - 6) / slot_pitch) + 1, 10);
        // vents over the PCB bay (lets the ESP32's heat escape upward)
        translate([x_pcb_bay + 8, wall + 6, -3])
            vent_slots(in_w - 12, floor((bay_pcb - 16) / slot_pitch) + 1, 10);
        // label recess
        translate([wall + 6, out_w / 2 - 3, lid_t - 0.6])
            linear_extrude(1) text("AIR", size = 6, font = "Liberation Sans:style=Bold");
    }
}

// ---------------------------------------------------------------------------
// Dummy parts for the assembly preview
// ---------------------------------------------------------------------------
module dummies() {
    // PMS7003
    color("silver") translate([wall + pms_gap_front, wall + (in_w - pms_w) / 2, floor_t])
        cube([pms_l, pms_w, pms_h]);
    // carrier PCB + SuperMini
    translate([pcb_x0, pcb_y0, floor_t + standoff_h]) {
        color("green") cube([pcb_l, pcb_w, pcb_t]);
        color("black") translate([usb_x_on_pcb - 9, 1.5, pcb_t]) cube([18, 22.5, 8.5]);
        color("red") translate([usb_x_on_pcb - 9, 1.5, pcb_t + 8.5]) cube([18, 22.5, 1.0]);
        color("gray") translate([usb_x_on_pcb - 4.5, -0.5, pcb_t + 9.5]) cube([9, 7.5, 3.2]);
    }
    // SGP41 / SHT40 boards
    color("purple") translate([x_chamber + 2, wall + 4, floor_t + pad_h]) cube([sgp_pad[0], sgp_pad[1], 1.6]);
    color("blue") translate([x_chamber + 2, wall + in_w - 4 - sht_pad[1], floor_t + pad_h]) cube([sht_pad[0], sht_pad[1], 1.6]);
}

if (part == "base") base();
else if (part == "lid") rotate([180, 0, 0]) lid();
else {
    color("lightgray", 0.9) base();
    dummies();
    color("white", 0.35) translate([0, 0, out_h + 8]) lid();
}
