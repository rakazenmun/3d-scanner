// 150mm Turntable Platter with NEMA-17 D-Shaft Hub
$fn = 100;

platter_d   = 150.0;
plate_h     = 5.0;
hub_d       = 20.0;
hub_h       = 16.0;
shaft_d     = 5.25;    // 5mm motor shaft + PLA tolerance
d_flat      = 4.65;    // Flat side of D-shaft
m3_hole     = 2.9;     // Self-tapping M3 set screw hole

difference() {
    union() {
        cylinder(d = platter_d, h = plate_h);
        translate([0, 0, plate_h])
            cylinder(d = hub_d, h = hub_h);
    }

    for (r = [25, 50, 70]) {
        translate([0, 0, -0.1])
            difference() {
                cylinder(r = r + 0.6, h = 0.7);
                cylinder(r = r - 0.6, h = 0.8);
            }
    }

    translate([0, 0, plate_h + 2])
        intersection() {
            cylinder(d = shaft_d, h = hub_h + 1);
            translate([-shaft_d/2, -shaft_d/2, 0])
                cube([shaft_d, d_flat, hub_h + 1]);
        }

    translate([0, 0, plate_h + hub_h/2])
        rotate([-90, 0, 0])
        cylinder(d = m3_hole, h = hub_d/2 + 2);
}
