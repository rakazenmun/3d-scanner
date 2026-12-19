// Parametric Dual Optical Rail (Two-Piece Joinable for 220x220mm Bed)
$fn = 60;

// --- TWEAK THESE AFTER MEASURING WITH CALIPERS ---
proj_base_d   = 96.0;   // HY300 Pro circular base diameter (mm)
cam_angle_deg = 15.0;   // Inward triangulation angle toward object
// -------------------------------------------------

rail_w       = 46.0;
rail_h       = 10.0;
half_len     = 165.0;
lap_len      = 30.0;    // Overlap joint length in the center
m3_hole      = 3.4;     // Clearance for M3 bolts
m3_nut_d     = 6.4;     // Hex nut pocket width across flats

module rail_left() {
    difference() {
        union() {
            cube([half_len, rail_w, rail_h]);
            translate([55, rail_w/2, 0])
                cylinder(d = proj_base_d + 10, h = rail_h);
            translate([55, rail_w/2, rail_h])
                difference() {
                    cylinder(d = proj_base_d + 6, h = 3.5);
                    cylinder(d = proj_base_d + 0.6, h = 4.0);
                }
        }
        translate([half_len - lap_len, -1, rail_h/2])
            cube([lap_len + 2, rail_w + 2, rail_h/2 + 1]);

        for (dx = [8, 22], dy = [11, rail_w - 11]) {
            translate([half_len - lap_len + dx, dy, -1])
                cylinder(d = m3_hole, h = rail_h + 2);
            translate([half_len - lap_len + dx, dy, -0.1])
                cylinder(d = m3_nut_d, h = 2.6, $fn = 6);
        }

        translate([55, rail_w/2, -1])
            cylinder(d = 22, h = rail_h + 2);
    }
}

module rail_right() {
    difference() {
        union() {
            cube([half_len, rail_w, rail_h]);
            translate([half_len - 32, rail_w/2, rail_h])
                rotate([0, 0, cam_angle_deg])
                translate([-20, -18, 0])
                cube([40, 36, 4]);
        }
        translate([-1, -1, -0.5])
            cube([lap_len + 1, rail_w + 2, rail_h/2 + 0.5]);

        for (dx = [8, 22], dy = [11, rail_w - 11]) {
            translate([dx, dy, -1])
                cylinder(d = m3_hole, h = rail_h + 2);
        }

        translate([half_len - 32, rail_w/2, -1])
            rotate([0, 0, cam_angle_deg]) {
                for (sy = [-10, 10]) {
                    hull() {
                        translate([-8, sy, 0]) cylinder(d = m3_hole, h = rail_h + 6);
                        translate([ 8, sy, 0]) cylinder(d = m3_hole, h = rail_h + 6);
                    }
                }
            }
    }
}

translate([0, 15, 0])  rail_left();
translate([0, 105, 0]) rail_right();
