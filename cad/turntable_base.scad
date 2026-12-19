// NEMA-17 Motorized Turntable Base
$fn = 80;

base_od      = 156.0;
wall         = 3.2;
top_thick    = 4.0;
nema_h       = 48.0;   // Fits 40mm or 48mm NEMA-17 bodies
total_h      = nema_h + 10.0;
pilot_d      = 22.6;   // NEMA-17 center boss clearance
bolt_spacing = 31.0;   // Standard NEMA-17 M3 spacing
m3_hole      = 3.4;

difference() {
    union() {
        cylinder(d = base_od, h = total_h);
        for (a = [0, 120, 240]) {
            rotate([0, 0, a])
                translate([base_od/2 - 2, -10, 0])
                cube([14, 20, 5]);
        }
    }

    translate([0, 0, -1])
        cylinder(d = base_od - wall*2, h = total_h - top_thick + 1);

    translate([0, 0, total_h - top_thick - 1])
        cylinder(d = pilot_d, h = top_thick + 2);

    for (x = [-bolt_spacing/2, bolt_spacing/2], y = [-bolt_spacing/2, bolt_spacing/2]) {
        translate([x, y, total_h - top_thick - 1])
            cylinder(d = m3_hole, h = top_thick + 2);
        translate([x, y, total_h - 2.2])
            cylinder(d = 6.2, h = 2.5);
    }

    translate([base_od/2 - 12, -8, -1])
        cube([16, 16, 13]);

    for (a = [0, 120, 240]) {
        rotate([0, 0, a])
            translate([base_od/2 + 6, 0, -1])
            cylinder(d = 4.2, h = 7);
    }
}
