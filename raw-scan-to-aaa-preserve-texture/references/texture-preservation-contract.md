# Texture Preservation Contract

This file overrides normal "high-poly → retopo → rebake" instincts for this skill.

## Protected Data

Unless the user explicitly authorizes otherwise, preserve:

1. Original base-color/albedo image files from the scan.
2. Original image datablock linkage and file path.
3. Original UV layer used by the scan material.
4. Original per-face material assignment where it carries scan appearance.
5. Original scan source object as a hidden rollback copy.

The goal is **not** to create a cleaner replacement texture. The goal is to make the original texture look better because the geometry underneath is cleaner and smoother.

## Forbidden by Default

Do not:

- replace the original scan image with generated paint, procedural color, or a new photographic texture;
- bake the original image into a new atlas and call that "preserved";
- overwrite the original image file;
- use a flat body-color material to hide a smeared or damaged scan area;
- voxel-remesh or Dyntopo the shipping mesh if that destroys the original UV topology;
- globally retopologize and reproject the texture unless the user explicitly changes the preservation requirement;
- delete the original source object after cleanup.

## Allowed Without Replacing the Texture

These operations are compatible with preservation when performed carefully:

- remove disconnected junk components that are certainly not part of the subject;
- delete captured floor/background geometry;
- merge true duplicate vertices with a conservative threshold;
- remove loose vertices/edges and degenerate faces;
- recalculate normals;
- smooth shading and correct split/weighted normals;
- Sculpt Mode Smooth / Surface Smooth / Relax on existing topology;
- Laplacian smoothing on masked vertex groups;
- Grab or Elastic Deform for broad form correction when reference supports it;
- Scrape/Flatten for unwanted photogrammetry bumps on planar/hard surfaces;
- Inflate/Deflate for local dents where form is clear;
- local boundary projection/circularization for geometric openings;
- small local hole patches **only when the same original texture can be mapped using neighboring/interpolated UVs**.

## Shader Adjustments

Non-destructive shader interpretation may be tuned while preserving the original image:

- roughness and specular values;
- normal strength;
- glass transmission;
- color-management/exposure for inspection;
- optional non-destructive color correction nodes when the user allows lookdev correction.

The original Base Color image must still be the source. Do not replace it with a new base-color map.

## Texture Defect vs Geometry Defect

Diagnose before editing:

1. Inspect in Material Preview.
2. Switch to Solid/MatCap.
3. If the defect remains in Solid, it is geometry/shading-related. Fix mesh/normals.
4. If the defect disappears in Solid but remains in Material Preview, it is texture/UV-related.
5. Under preservation mode, do not disguise a true texture smear with replacement paint. Report the source limitation unless a UV correction can fix it without replacing the image.

## Local Patch Rule

A local geometry patch is acceptable only when all are true:

- the missing geometry is unambiguous;
- the patch follows surrounding surface curvature;
- the patch does not cover valid scan detail;
- UVs are interpolated/projected from neighboring source UVs into the **same original image**;
- close-up screenshots show no floating slab, seam, or material discontinuity.

If these cannot be satisfied, preserve the damaged scan and document the limitation rather than inventing a textured replacement.
