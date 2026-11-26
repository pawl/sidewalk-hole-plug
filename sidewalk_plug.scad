// Sidewalk hole plug. Modelled with z = 0 at the cap's underside, bed_t above the sidewalk;
// print_orientation flips it cap-down so the walking surface is the bed face. Notes: README.md.

/* [Fit] */
// Hole diameter. Mine measured just under 6 in, and the 150 stem fit it almost exactly.
hole_d = 152;
// 150 is the stem that fit twice in 2024.
stem_d = 150;
// 190 is the flange that fit twice in 2024. The 220 bed caps it near 208 with a 5 mm brim.
flange_d = 190;
// Width of the hole's opening at the surface, if chipped wider than hole_d; 0 means hole_d.
mouth_d = 0;
// Stem length below the cap's underside; 2024's was 40.
stem_depth = 40;

/* [Cap] */
// Tape under the flange; cap_h and rim_h include it. Gorilla Tough & Clear is listed at 39 mil (1.0 mm).
bed_t = 1.1; // [0:0.1:3]
// Height above the sidewalk. ADA: up to 6.35 may be vertical; 6.35 to 12.7 needs a 1:2 or flatter bevel.
cap_h = 6.3; // [4:0.1:12.5]
// Vertical edge at the flange's outside, tape included.
rim_h = 3; // [1:0.5:6]
// Bevel run per unit rise. 0.6 is a 60 degree chamfer; the 45 degree one (1) sagged cap-down in PCTG.
bevel_slope = 0.6; // [0.3:0.1:12]
// Vertical land at the walking-face edge, so the chamfer starts above the fan-off first layers.
top_land = 0.8; // [0:0.1:2]

/* [Structure] */
// Ribs, ring and stem wall. 4 perimeters a side leave a narrow infill core; 5 fill it.
wall = 3.6;
ribs = 12; // [6:1:16]
// Rib depth below the cap's underside.
deck_depth = 30; // [10:1:40]
// 45 degree gusset leg at the cap joints, which cross layer lines and bond weaker than in-plane.
fillet = 3; // [0:0.5:6]

/* [Output] */
print_orientation = true;
// Print only a wedge of the edge: tests the chamfer, a rib-to-cap joint and the walking surface in about two hours.
test_section = false;
// Print only a 5 mm ring of the stem, to dry-fit in the hole before the full print.
fit_ring = false;
// Wedge angle for test_section.
test_angle = 60; // [20:5:90]

/* [Hidden] */
$fa = 2;
$fs = 0.5;
eps = 0.01;

flange_r = flange_d / 2;
stem_r = stem_d / 2;
bevel_run = bevel_slope * (cap_h - rim_h - top_land);
// The plastic stands on the tape, so it is bed_t thinner than the heights above the sidewalk.
plastic_h = cap_h - bed_t;
plastic_rim_h = rim_h - bed_t;
// With the stem pushed against one side of the hole, the far side's flange
// still has to reach past the hole edge.
worst_bearing = (flange_d - max(hole_d, mouth_d)) / 2 - (hole_d - stem_d) / 2;
// The gusset outside the stem sits in the gap at the hole's lip, so it has to
// leave 1 mm of clearance there.
outer_fillet = max(0, min(fillet, (hole_d - stem_d) / 2 - 1));

assert(stem_d < hole_d, "stem_d must be smaller than hole_d");
assert(plastic_rim_h > 0, "rim_h must exceed bed_t");
assert(rim_h + top_land <= cap_h, "rim_h plus top_land cannot exceed cap_h");
assert(deck_depth <= stem_depth, "deck_depth cannot exceed stem_depth");
echo(bevel_run = bevel_run, worst_bearing = worst_bearing, plastic_h = plastic_h);
// 5 mm of bearing simulated at 46 MPa near the edge, 8 mm at about 10 (README).
if (worst_bearing < 8)
  echo("WARNING: under 8 mm of flange overlaps the hole edge when the stem is pushed to one side");
// ADA 303: a change in level over 1/4 in needs a 1:2 or flatter bevel.
if (cap_h > 6.35 && bevel_slope < 2)
  echo("WARNING: cap_h is over 1/4 in, so the edge needs bevel_slope of 2 or more");

module cap() {
  rotate_extrude()
    polygon([
      [0, 0],
      [flange_r, 0],
      [flange_r, plastic_rim_h],
      [flange_r - bevel_run, plastic_h - top_land],
      [flange_r - bevel_run, plastic_h],
      [0, plastic_h],
    ]);
}

module stem() {
  chamfer = 2;
  rotate_extrude()
    polygon([
      [stem_r - wall, -stem_depth],
      [stem_r - chamfer, -stem_depth],
      [stem_r, -stem_depth + chamfer],
      [stem_r, eps],
      [stem_r - wall, eps],
    ]);
}

module ring_fillet(r, dir, g = fillet) {
  rotate_extrude()
    polygon([[r, eps], [r + dir * g, eps], [r, -g]]);
}

module rib_fillet(len) {
  rotate([90, 0, 90])
    linear_extrude(len)
      polygon([[-wall / 2 - fillet, eps], [wall / 2 + fillet, eps], [wall / 2, -fillet], [-wall / 2, -fillet]]);
}

module fillets() {
  inner_r = stem_r - wall;
  ring_r = inner_r / 2;
  if (outer_fillet > 0) ring_fillet(stem_r, 1, outer_fillet);
  ring_fillet(inner_r, -1);
  ring_fillet(ring_r + wall / 2, 1);
  ring_fillet(ring_r - wall / 2, -1);
  for (i = [0:ribs - 1])
    rotate(i * 360 / ribs) rib_fillet(inner_r + eps);
}

module deck() {
  inner_r = stem_r - wall;
  translate([0, 0, -deck_depth]) {
    for (i = [0:ribs - 1])
      rotate(i * 360 / ribs)
        translate([0, -wall / 2, 0])
          cube([inner_r + eps, wall, deck_depth + eps]);
    // Ring at mid-radius ties the ribs where they are farthest apart.
    difference() {
      cylinder(r = inner_r / 2 + wall / 2, h = deck_depth + eps);
      translate([0, 0, -eps])
        cylinder(r = inner_r / 2 - wall / 2, h = deck_depth + 3 * eps);
    }
    cylinder(r = 2 * wall, h = deck_depth + eps);
  }
}

module plug() {
  cap();
  stem();
  deck();
  if (fillet > 0) fillets();
}

module part() {
  if (test_section)
    intersection() {
      plug();
      // Wedge centred on a rib so the joint is in the sample.
      rotate(-test_angle / 2)
        rotate_extrude(angle = test_angle)
          translate([stem_r / 2, -stem_depth - 1]) square([flange_r, stem_depth + cap_h + 2]);
    }
  else
    plug();
}

if (fit_ring)
  difference() {
    cylinder(r = stem_r, h = 5);
    translate([0, 0, -eps]) cylinder(r = stem_r - wall, h = 5 + 2 * eps);
  }
else if (print_orientation)
  translate([0, 0, plastic_h]) rotate([180, 0, 0]) part();
else
  part();
