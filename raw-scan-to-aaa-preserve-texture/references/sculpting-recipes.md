# Preservation-Safe Sculpting and Fairing Recipes

These recipes assume the original scan UV topology must survive. Use them on a duplicated working mesh.

## General Rules

- Work at original topology first.
- Mask boundaries, seams, panel edges, thin trim, and intentional sharp features.
- Prefer several weak passes over one strong pass.
- Compare against the preserved source after every major pass.
- Measure displacement when topology is unchanged.
- Do not use Dyntopo or voxel remesh under the default preservation contract.

## 1. Photogrammetry Ripple Cleanup

Use when broad painted/metal/ceramic surfaces have noisy small waves.

Preferred tools:

- Sculpt Smooth / Surface Smooth;
- Laplacian Smooth on a protected vertex group;
- very light Relax where available.

Method:

1. mask open boundaries and 1–2 edge rings around them;
2. use a large brush radius relative to the ripple size;
3. low strength, one pass;
4. inspect specular highlight flow;
5. compare displacement to source;
6. repeat only where ripple remains.

Avoid chasing tiny bumps until the broad curvature is correct.

## 2. Large Surface Dents or Bulges

Use Grab/Elastic Deform with a large falloff.

- Reference another angle or real-world photo.
- Move broad surface groups together.
- Preserve adjacent panel gaps/openings.
- Re-smooth only the transition zone after form correction.

Do not "correct" asymmetric real features merely because they are asymmetric.

## 3. Planar Hard-Surface Cleanup

For scanned bumpers, plates, doors, appliance panels, signs, etc.:

- Scrape/Flatten lightly across high spots;
- protect intended creases and borders;
- use plane/project alignment only where the real surface should actually be planar;
- finish with weak Surface Smooth.

## 4. Jagged Open Boundary

For wheel arches, circular holes, rims, pipes, or manufactured openings:

1. identify boundary vertices only;
2. fit the intended line/circle/profile from reference or neighboring geometry;
3. project boundary vertices to that profile;
4. fair the next 1–2 interior edge rings into the body;
5. preserve UVs on moved vertices;
6. inspect front/side/3-quarter views.

This is better than covering a jagged edge with thick trim.

## 5. Small Hole Repair

If the hole is clearly missing scan data and the surface is unambiguous:

- create the minimum faces needed;
- interpolate position from surrounding curvature;
- interpolate/project UVs from neighboring faces into the original image;
- smooth only the patch transition;
- verify no texture discontinuity.

Do not fill ambiguous openings such as windows, vents, wheel wells, or cavities merely to achieve manifold topology.

## 6. Boundary-Safe Laplacian Smooth

For dense scan meshes, make a vertex group containing only safe interior vertices.

Start approximately with:

- 1 iteration;
- lambda/strength around 0.01–0.05;
- preserve volume if available/appropriate.

These are starting points, not targets. Scale and mesh density matter. Always measure.

If the 95th percentile or maximum displacement is large relative to the feature scale, revert and reduce strength or scope.

## 7. Surface Fairing With Specular Inspection

For glossy painted objects:

1. use Material Preview/HDRI;
2. move camera/light to sweep a reflection across the surface;
3. identify kinks in highlight flow;
4. correct low-frequency geometry with broad Smooth/Grab;
5. do not increase roughness to hide dents;
6. repeat until the highlight travels continuously.

## 8. Thin/Fragile Features

For antennae, handles, spokes, edges, thin sheet metal, cloth lips:

- exclude from global smooth;
- isolate and correct manually;
- never use large-radius smoothing that can collapse thickness.

## 9. Measurement Guard

When source and cleaned meshes keep the same vertex order, use `scripts/surface_displacement_report.py`.

Interpretation:

- sub-mm to few-mm average movement is typical for surface cleanup on a vehicle-sized object;
- larger movement may be correct for deliberate form correction, but must be reference-backed;
- centimeter-scale unintended boundary displacement is a revert signal;
- any large maximum must be localized and visually justified.

The correct threshold is feature-relative, not a universal number.
