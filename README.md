# Sidewalk hole plug

![The plug installed in a concrete sidewalk](photos/installed.jpg)

A temporary 3D-printed plug for a round hole about 150 mm (6 in) across in a concrete sidewalk. I
think the hole was left by crews laying fiber-optic cable along the sidewalk. It had probably been
open for at least a year, and I didn't want anyone to trip in it while it waits for a real repair.

The plug is shaped like a flat mushroom. A 190 mm cap rests on the concrete, held down with
double-sided tape, and a hollow 150 mm stem drops about 39 mm into the hole so the plug can't
slide. Radial ribs inside the stem hold up the cap. It stands about 6.2 mm above the sidewalk,
just under the 1/4 in (6.35 mm) that the Americans with Disabilities Act (ADA) allows as a plain
vertical edge. It's printed in white PCTG, a printing plastic related to PETG, the common tough
alternative to PLA.

The first version, a taller cone in white PLA, lasted about a year before someone stepped
through it, and its spare lasted about another year. This one went in in early November 2026 and
is holding up well so far.

The proper fix is new concrete, so report the hole to your city (311 in most US cities) and let
it go through the city's repair process. This plug is a stopgap until then, not an engineered or
permitted repair, so check with the city before putting one in a public sidewalk.

## Files

- `sidewalk_plug.scad` is the OpenSCAD model. Its parameters carry the reasons for each value.
- `sidewalk_plug.stl` is the installed plug, already flipped cap-down for printing.
  `sidewalk_plug_test_section.stl` is a wedge of its edge for a test print.
- `gcode/sidewalk_plug.gcode` is the slice that was printed, for a Creality Ender 3 V3 SE
  (0.4 mm nozzle, 220 mm bed). PrusaSlicer can load its settings with File > Import > Import
  Config, though it records the filament only as PET.
- `sim/` holds the finite element analysis (FEA) of the design.
- `slice/Dockerfile` is the PrusaSlicer container used for slicing.
- `v1/` holds the 2024 PLA plug's model and STL.
- `photos/` holds the installed plug, the failed v1 and a test print.

## Materials

- About 390 g of PCTG (I used 3D-Fuel Pro PCTG in white) and a printer with a bed of at least
  200 mm.
- Glue stick, as a release layer on a textured PEI bed sheet.
- Double-sided mounting tape for under the cap. I used Gorilla Tough & Clear (1 in x 150 in roll,
  part 6036002), listed at 39 mil or 1.0 mm thick
  ([Staples](https://www.staples.com/product_24462055)).

## Fit it to your hole

The fit matters more than any other choice. The flange (the part of the cap outside the stem)
carries your weight on the concrete, so it has to rest on solid concrete all the way round. The
stem keeps it from sliding, so it has to sit closely in the hole.

1. Measure the hole's diameter just below the surface, its depth, and how wide the opening is at
   the surface, since a chipped mouth can be wider than the hole below.
2. Set `hole_d` to the hole, `mouth_d` to the opening if it's wider, and `stem_d` 1-2 mm under
   `hole_d`.
3. Set `flange_d`. 190 mm on a 152 mm hole leaves 18 mm of flange on the concrete with the stem
   pushed to one side. The model warns under 8 mm, because in simulations a step near the edge
   put 46 MPa into the cap with 5 mm of bearing and about 10 MPa with 8 mm. For scale, printed
   PETG tested at about 33 MPa tensile strength. A 220 mm bed with a 5 mm brim (the first-layer
   border that helps adhesion) caps `flange_d` near 208 mm.
4. Check the hole is deeper than `stem_depth` minus `bed_t` (38.9 mm as set), or the stem
   bottoms out and lifts the cap. For a shallow hole, shorten `stem_depth` and `deck_depth` (how
   deep the ribs reach) together. Shallower ribs carry more stress (see [Structure](#structure)).
5. Set `bed_t` to your tape's thickness. The shipped model uses 1.1 mm, which put the cap at
   5.2 mm of plastic, and the real tape is 1.0 mm. `cap_h` is the height including tape, so
   with tape thicker than about 1.1 mm you either accept a thinner cap or go over 1/4 in, which
   then needs a 1:2 bevel (`bevel_slope` 2 and `top_land` 0, and the model warns). If the
   plastic thickness changes, set the bottom solid layers to cover it: `plastic_h`, which the
   model echoes, minus the 0.2 mm first layer, divided by the 0.24 mm layer height, rounded up,
   plus one.
6. Print the fit ring (`fit_ring = true`, a 5 mm slice of the stem) and dry-fit it in the hole.
   Then print the test section (`test_section = true`, about two hours) to check the edge, a
   rib-to-cap joint and the walking surface.

```sh
openscad -o sidewalk_plug.stl sidewalk_plug.scad
openscad -D fit_ring=true -o fit_ring.stl sidewalk_plug.scad
openscad -D test_section=true -o sidewalk_plug_test_section.stl sidewalk_plug.scad
```

## Printing

The plug prints cap-down, so the walking surface comes off the textured PEI sheet. It took
15h 34m by OctoPrint's clock, including heat-up, against PrusaSlicer's 15h 17m estimate, and
387 g of PCTG. The slice started from the "Normal 0.24mm" print preset in an Ender 3 V3 SE config
bundle for PrusaSlicer (PrusaSlicer's own Creality profiles don't include this printer), with
these changes:

| Setting | Value | Why |
|---|---|---|
| Perimeters | 4 | See the note below the table. |
| Bottom solid layers | 22 | The bottom is the cap, so this prints all 5.2 mm of it solid. |
| Infill | 40% gyroid | |
| Brim / skirt | 5 mm outer only / off | The spare v1 plug lost first-layer adhesion without one. |
| Nozzle | 255 C | |
| Bed | 85 C | A smaller part lifted at 80 C. |
| Max volumetric speed (filament setting) | 8 mm3/s | |
| Extrusion multiplier | 1.0 | Not calibrated for this spool. |
| Fan | 10% minimum, 40% maximum, off for the first layer | The minimum and maximum in Prusa's own 3D-Fuel PCTG profile for its MK4S printer ([PrusaSlicer profiles](https://github.com/prusa3d/PrusaSlicer-settings-prusa-fff/blob/main/PrusaResearch/2.5.13.ini)). |
| Dynamic overhang speeds | on, 15 / 15 / 20 / 25 mm/s | Speeds for overhangs overlapping the layer below by 0 / 25 / 50 / 75%. The edge is round, so each lap runs at one speed. |
| Cooling slowdown logic | consistent surface, 10 mm transition | Prusa's fix for glossy bands in PETG-family plastics ([Prusa blog](https://blog.prusa3d.com/new-in-prusaslicer-consistent-surface-finish-and-vfa-reduction-on-core-one-and-other-printers_120400/)). |
| Scarf seam | contours, 20 mm | Ramps the start and end of each loop instead of leaving a blob. |

The ribs, ring and stem wall are 3.6 mm thick, and 4 perimeters a side don't quite fill that, so
the installed plug has a narrow core of the gyroid infill in each. Five perimeters or 100% infill
would make them solid, as the FEA assumes, which is untested.

Dynamic fan speeds were also on, at 70 / 45 / 30 / 0% for the same overlaps, to cool the edge.
They had no effect, because the 60 degree edge overlaps the layer below by about two thirds, so
the edge printed at the 10% minimum.

That bundle's print presets carry `wipe_tower_extruder = 0`, which crashes
the 2.9 command line while the preset loads. Delete that line from a copy of the preset to slice
in `slice/Dockerfile`'s container. That container builds from `debian:sid`, which shipped
PrusaSlicer 2.9.6 when this was sliced.

## Installation

The tape is wider than the 20 mm of flange, so trim it into short strips that fit, and press it
onto the flange's underside. I pressed the plug in on concrete I didn't clean first. The tape
mostly keeps the plug from being kicked out of place. A stronger adhesive would probably hold
better, but tape keeps it removable for whoever fixes the hole properly.

## Design notes

### The v1 failure

![The broken v1 plug wedged in the hole](photos/v1-failure.jpg)

v1 had a 150 mm hollow stem (5 mm wall, 40 mm deep) with six 5 mm ribs, under a solid cone that
rose 15 mm above the sidewalk and tapered from 190 mm at the sidewalk to 150 mm on top. I designed
it with ChatGPT in 2024, which is why `v1/v1_plug.scad` reads the way it does, and its
`holeDiameter = 170` with a 10 mm inset gives the 150 mm stem. Two copies printed in white PLA in
August 2024 and both fit. The first lasted about a year, and the spare, whose walking surface
came out rough, went in after it and lasted about another year. They were sliced at 0.20 mm with 2 perimeters, 20% rectilinear infill
and 6 bottom and 4 top layers.

When someone stepped on it, the cone's thin outer edge gave way first, and then the plug dropped
into the hole. The pieces are wedged below the surface, broken along layer lines. A simulation of the
v1 shape puts its highest stress in that thin edge, which tapered to almost nothing and printed
with 2 perimeters and 20% infill. That run had the plug shifted 5 mm in a looser 170 mm hole, with
a 2000 N step near the edge, and gave 116 MPa. That is more than PLA can take, and each v1 lasted
about a year, so it shows where the cone was weak rather than how weak.

Sunlit Dallas concrete reads about 51 C (124 F, a heat gun reading on a triple-digit day,
[NBCDFW](https://www.nbcdfw.com/news/local/summer-warning-for-parents-and-pet-owners/2003652/)).
White PLA still lasted a year at a time in that, and I suspect the white helped by reflecting
sunlight.

### Height and edge

The edge is a vertical step up to 3 mm above the sidewalk, then a 60 degree chamfer, then a
0.8 mm vertical band (the land) at the walking face. The ADA allows a change in level up to
1/4 in to be vertical, requires a bevel no steeper than 1:2 from 1/4 to 1/2 in, and a ramp above
that ([ADA 303](https://www.access-board.gov/ada/ada-ibc-comparison/chapter-3/)). Staying under
1/4 in lets the edge be any shape. The margin is small, so measure the height after installing.

A long shallow ramp would be kinder to feet than any lip, but printing rules it out. Printed
cap-down, any bevel is an overhang. A 1:2 bevel is 27 degrees from horizontal and 1:5 is 11, and
PCTG prints with little fan, so either needs supports, which would leave a rough walking edge
where they come off (untested). The first test section had a 45 degree chamfer, which came out
rough, glossy and drooping, so this one is 60 degrees. The land lifts the chamfer off the first
layer, which PrusaSlicer prints with every fan off, overhang and bridge fan included
([`CoolingBuffer.cpp`](https://github.com/prusa3d/PrusaSlicer/blob/version_2.9.6/src/libslic3r/GCode/CoolingBuffer.cpp)).
The 60 degree edge went straight to the full plug without its own test print.

![The 45 degree test section](photos/test-section-1.jpg)

That test section's walls and ribs printed straight with no warping. Glossy vertical bands on the
outer wall line up with the ribs behind it, and they are cosmetic. More photos are in
`photos/test-section-*.jpg`.

### Structure

Under the solid cap are twelve 3.6 mm radial ribs, a ring halfway out and a hub, 30 mm deep inside
the stem, with 45 degree gussets (`fillet` in the model) where they meet the cap. Those joints
cross layer lines, and PETG layers bond at 33-75% of in-plane strength depending on nozzle
temperature
([CNC Kitchen](https://www.cnckitchen.com/blog/the-influence-of-extrusion-temperature-on-layer-adhesion)).

The table gives simulated peak stresses under a 2000 N step, with a 152 mm hole, a 3.5 mm mesh
and a solid 6 mm cap unless the row says otherwise. The load cases are a step at the centre, at
45 mm radius, and near the edge at 80 mm and 85 mm radius, the last two with the plug sitting
1 mm off-centre away from the load and the 60 mm load patch clipped where it overhangs the edge.
Every row models a 45 degree edge with no land, not the printed 60 degree edge. Rib stress is read
at the rib bottoms and cap stress at least 3 mm from the stem and rib joints, because peaks at
sharp corners grow without limit as the mesh refines.

| Ribs | Load | Ribs (MPa) | Cap (MPa) | Sag (mm) |
|---|---|---|---|---|
| 3.6 x 30 mm | centre | 5.1 | 0.8 | 0.31 |
| 3.6 x 30 mm | 45 mm | 7.0 | 3.9 | 0.26 |
| 3.6 x 30 mm | edge, 80 mm | 2.1 | 6.4 | 0.11 |
| 3.6 x 30 mm | edge, 85 mm | 1.5 | 6.1 | 0.09 |
| 3.6 x 25 mm | centre | 6.6 | 0.8 | 0.41 |
| 3.6 x 25 mm | 45 mm | 9.0 | 4.2 | 0.32 |
| 3.6 x 25 mm | edge, 80 mm | 3.0 | 6.6 | 0.12 |
| 3.6 x 25 mm | edge, 85 mm | 2.1 | 6.2 | 0.09 |
| 2.6 x 25 mm | centre | 8.3 | 0.8 | 0.51 |
| 2.6 x 25 mm | 45 mm | 11.3 | 4.8 | 0.40 |
| 2.6 x 25 mm | edge, 80 mm | 3.7 | 8.5 | 0.13 |
| 3.6 x 30, 4.9 mm cap | centre | 5.4 | 0.7 | 0.34 |
| 3.6 x 30, 4.9 mm cap | 45 mm | 7.6 | 4.4 | 0.29 |
| 3.6 x 30, 5.2 mm cap | edge, 80 mm | 2.4 | 9.5 | 0.13 |
| 3.6 x 30, 5.2 mm cap | edge, 85 mm | 1.7 | 9.6 | 0.10 |

The last two rows are the printed 5.2 mm cap, which wasn't run for the centre and 45 mm cases.
The 4.9 mm rows are an earlier, thinner version that was, and for those centre and 45 mm cases a
thinner cap should be the worse one, so they bound the printed cap. Under steps near the edge the
cap's highest stress sits on the walking surface near the hole's lip, where the flange leaves the
concrete. The model treats that lip as a sharp rigid edge, which concentrates the stress there,
and the values don't follow cap thickness (6.1 MPa at 6 mm, 8.9 at 4.9, 9.6 at 5.2, though the
thinner two also have a lower vertical edge). A rounded concrete lip and the
tape would spread it.

An earlier sweep (5 mm mesh, 170 mm hole, from a version of `fea.py` that picked the load patch
differently, so a re-run won't match exactly) compared the other choices. 15 mm ribs doubled the
centre stress and 35 mm ribs cut it by about a third. Eight ribs raised stresses about 30%, and
sixteen lowered them 13-21%. A cap with a 40% gyroid core, modelled at an assumed half stiffness, sagged
25-50% more than a solid one (16-45% on the real fit), so the cap prints solid. Gussets lowered the 45 mm cap stress from 14
to 13 MPa and the centre from 6.7 to 5.0.

The 2000 N load is 100 kg with a 2x allowance for a step, so an ordinary step puts roughly half
these stresses into the part. It leaves out small contacts like a cane tip or a wheelchair
caster. Fatigue sets the limit rather than one hard step. Printed PETG at 100% infill, whose
measured tensile strength was 33 MPa, failed after 80k-190k cycles at 30% of that
([Martins et al. 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11243948/)), and printed ASA,
nylon and PC ran out to a million cycles only at 7-25%
([PMC12845617](https://pmc.ncbi.nlm.nih.gov/articles/PMC12845617/)). I found no PCTG fatigue
data. Everyday steps put about 10% of that strength into the rib bottoms, which is why thinner
and shallower ribs were rejected. The highest stress anywhere below the cap is 18-20 MPa under
centre and 45 mm steps (`body_s1` in the CSVs), at a sharp corner where the peak grows with mesh
refinement. If that sits on a layer-line joint, everyday steps put about 30% into it, where the
PETG samples lasted 80k-190k cycles. On a busy sidewalk that could be months, which is another
reason to check the plug and replace it.

### Material

UV is PCTG's open risk outdoors. Printed PETG lost 36% of its tensile strength after 24 h of UV-B
at 50 C in one lab test ([PMC8659210](https://pmc.ncbi.nlm.nih.gov/articles/PMC8659210/)), and UV
was the one stressor that raised its creep ([UTS](https://opus.lib.uts.edu.au/handle/10453/151771)).
I found no outdoor data for PCTG, so plan to replace the plug every year or two.

ASA is the usual pick for loaded parts in direct sun. I didn't use it because a 190 mm ASA part
on an open-frame printer risks warping (untested).

### Simulation

Linear static FEA in CalculiX with gmsh meshing, both from Debian bookworm, in `sim/Dockerfile`'s
container (trixie has no CalculiX for arm64). `fea.py` rebuilds the geometry in gmsh, and its
volume matched the STL within 0.3%. Its heights are the plastic's own, without the tape, and it
has no land, so `bevel_slope = 1` stands in for the printed edge. The material is solid PCTG at
1800 MPa and Poisson's ratio 0.38, isotropic and linear. Stresses in a single-material linear
model don't depend on the modulus, but sag does. The flange rests on concrete outside the hole as
a push-only support, done by releasing nodes that pull and re-solving until the set stops
changing.

Every run's reactions sum to the load within 0.5%, and a run that fails stops. While building
it, a simply supported 8 mm disc matched Timoshenko's plate formula for deflection within 1.3%
and a 16 mm disc within 4.6%, and sag agreed within 1.5% across 5, 3.5 and 2.5 mm meshes. Those
runs weren't archived, and the mesh check covered sag, not stress. The model leaves out anisotropy and layer bonds, infill other
than as a reduced stiffness, heat, creep, fatigue, and the hole wall, so sideways restraint comes
from two pinned nodes.

`fea.py` runs one solve, `sweep.py` runs designs against load cases, and `peaks.py` and
`peaks_far.py` find where the peak stresses sit. `results_*.csv` hold the runs in the table. In
`sweep.py`, `candidate_6p3` is the printed design, `mid` the 45 mm case and `bevel_shifted` the
85 mm edge case. The arguments are the mesh size and the number of parallel solves.

```sh
cd sim
docker build -t plug-fea .
docker run --rm -e DESIGNS=candidate_6p3 -e OUT=results.csv -v "$PWD":/work -w /work plug-fea python3 sweep.py 3.5 2
```

## Open questions

- How PCTG holds up to UV outdoors over several years.
- Wet grip of the textured-PEI walking surface. Printed PETG top surfaces scored 35-39 wet on the
  pendulum slip test, at the edge of the UK Health and Safety Executive's low-slip band
  ([PMC11818307](https://pmc.ncbi.nlm.nih.gov/articles/PMC11818307/)).

## License

By Paul Brown ([pawl](https://github.com/pawl)). The model, STLs, gcode, photos and this README
are [CC BY 4.0](LICENSE). Everything in `sim/` and `slice/` is [MIT](sim/LICENSE).
`v1/v1_plug.scad` is mostly ChatGPT's output.
