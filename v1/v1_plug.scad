module mushroomPlug(holeDiameter, totalHeight, capHeight, stemInset, numRibs) {
    // Extended height for the stem, with additional 30mm
    extendedHeight = totalHeight + 30;

    // Calculate the correct dimensions for the stem and cap
    stemDiameter = holeDiameter - 2 * stemInset;  // Stem diameter is 150mm
    capDiameter = 190;  // Cap diameter is 190mm for a good taper

    // Cap of the mushroom, wider at the base and tapers upwards
    translate([0, 0, extendedHeight - capHeight])
    linear_extrude(height = capHeight, scale = stemDiameter / capDiameter)
        circle(d = capDiameter);  // Top diameter is wider, tapers to narrower at the top

    // Creating the stem with an explicitly open bottom and reduced material in the top
    difference() {
        // Outer shell of the stem
        cylinder(h = extendedHeight, d = stemDiameter); // Stem diameter set

        // Subtraction cylinder adjusted to avoid affecting rib tops
        translate([0, 0, -1])  // Start subtraction slightly below the base for a clean cut
        cylinder(h = extendedHeight - (capHeight - 5), d = stemDiameter - 10);  // Ends just below the cap to spare rib tops
    }

    // Adding internal ribs for structural support within the open stem
    for (angle = [0 : 360 / numRibs : 360 - 360 / numRibs]) {
        rotate([0, 0, angle])
        translate([0, 0, extendedHeight - capHeight - 5]) // Ribs start just below where the cap height starts
        hull() {
            cylinder(h = 5, d1 = 5, d2 = 5); // Ribs are 5mm high
            translate([(stemDiameter - 10) / 2, 0, 0])
            cylinder(h = 5, d1 = 5, d2 = 5);
        }
    }
}

// Parameters for the mushroom plug
mushroomPlug(170, 25, 15, 10, 6); // Total height of 25mm before addition, cap height of 15mm, stem inset of 10mm, and 6 ribs
