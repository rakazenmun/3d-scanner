// 608-2RS Thrust Bearing Ring (6 Bearings)
$fn = 80;

ring_od     = 146.0;
ring_id     = 92.0;
ring_h      = 16.0;
num_b       = 6;
b_od        = 22.0;
b_w         = 7.0;
b_radius    = 60.0;    // Distance from center to bearing center
m3_hole     = 3.2;     // Slight thread bite for M3x20 axle bolt

difference() {
    cylinder(d = ring_od, h = ring_h);

    translate([0, 0, -1])
        cylinder(d = ring_id, h = ring_h + 2);

    for (i = [0 : num_b - 1]) {
        rotate([0, 0, i * (360 / num_b)]) {
            translate([b_radius - (b_od + 2)/2, -(b_w + 1.6)/2, ring_h - b_od/2 + 3.5])
                cube([b_od + 2, b_w + 1.6, b_od]);

            translate([b_radius, -16, ring_h + 3.5 - b_od/2])
                rotate([-90, 0, 0])
                cylinder(d = m3_hole, h = 32);
        }
    }
}
