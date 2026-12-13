# Detailed Raw-Scan Cleanup and Sculpt Workflow

## 0. Define the Acceptance Target

Clarify the requested target before editing:

- cleaned scan for presentation;
- game-ready static prop;
- hero vehicle/prop with close-up inspection;
- engine-ready asset with LOD/collision.

The default for this skill is **preservation-first LOD0**. Optimization comes after visual lock.

## 1. Scene and Source Audit

Inspect the current scene. Never assume the imported object name or that the scene is empty.

Record for each candidate scan mesh:

- object/data-block name;
- dimensions and transforms;
- vertex/edge/face/triangle counts;
- number of disconnected components;
- non-manifold and boundary edges;
- loose vertices/edges;
- material slots;
- UV layer names and active/render UV;
- image texture datablocks, dimensions, file paths, and missing-file state;
- modifier stack;
- visible captured floor/background extent.

Before editing, run `capture_preservation_baseline(source_name)` from `scripts/texture_binding_check.py` and retain the returned baseline for final verification. This fingerprints topology, UV mapping, material assignments, protected Base Color bindings, and source image state.

Create a hidden source backup, for example:

```
COL_Scan_Source
  SM_Subject_Scan_Source
COL_Scan_Work
  SM_Subject_Cleaned
```

Never destructively overwrite the only source copy.

## 2. Establish Scale and Orientation

Use a known physical dimension whenever possible. Do not infer real-world scale confidently from arbitrary photogrammetry coordinates.

- correct up axis;
- establish front/forward direction;
- place logical ground contact at Z=0;
- set a meaningful origin/pivot;
- apply rotation/scale only on the working copy after verifying no mapping dependency is broken.

If no known physical measurement exists, keep scale uncertainty explicit.

## 3. Connected-Component Classification

Raw scans often contain floor slabs, floating islands, repeated reconstruction fragments, and tiny noise.

Do **not** delete all disconnected islands automatically. Wheels, handles, interior pieces, thin trim, and separate scanned surfaces can legitimately be disconnected.

Classify components using:

- vertex/face count;
- bounding-box size/volume;
- distance from subject center;
- height relative to ground;
- spatial relationship to known subject features;
- visual confirmation in isolated/solid view.

Delete only components with high confidence. When uncertain, keep and inspect.

## 4. Remove Captured Environment and Certain Junk

Common high-confidence removals:

- broad flat floor/background slab;
- far-away tiny islands;
- isolated specks under/around the subject;
- camera/scan platform remnants;
- duplicated loose fragments clearly outside the silhouette.

Use spatial cuts conservatively. After each region cut, inspect the corresponding body/feature close-up to confirm legitimate geometry was not removed.

## 5. Topology Sanitation Without UV Destruction

Safe cleanup sequence:

1. remove loose geometry;
2. remove degenerate/zero-area faces;
3. merge genuine duplicate vertices with a very small threshold;
4. recalculate normals outside;
5. fix obvious inverted islands;
6. smooth shading;
7. use Auto Smooth / sharp edges / weighted normals where appropriate.

Do not chase "fully manifold" topology if the source scan has intentional openings or incomplete capture. Manifoldness is not a substitute for visual fidelity.

## 6. Protect Sensitive Regions Before Smoothing

Create masks/vertex groups for regions that must not move freely:

- boundary/open-hole vertices;
- panel/shut lines;
- wheel/fender opening edges;
- glass/frame edges;
- thin trim;
- sharp manufacturing edges;
- small detached but legitimate components.

A useful smoothing group is the **interior of the largest main shell**, excluding boundary vertices and their 1–2 edge-ring neighborhood.

## 7. Geometry Smoothing and Sculpting

### Broad Form Pass

Use distortion-controlled cameras and reference views before moving geometry.

Use:

- Sculpt Grab / Elastic Deform for broad proportional correction;
- Surface Smooth or Smooth for photogrammetry ripples;
- Scrape/Flatten on planar metal/plastic areas;
- Inflate/Deflate for unambiguous dents/bulges;
- Laplacian Smooth with low strength for noisy high-density scan surfaces.

Work largest to smallest. Do not use micro-detail brushes before broad surface flow is correct.

### Smoothing Strength

Start weak. A safe first pass is often much smaller than visually tempting.

After each smoothing operation, measure displacement from the pre-pass mesh:

- mean displacement;
- 95th percentile;
- 99th percentile;
- maximum;
- bounding-box change;
- known feature dimensions.

If open boundaries move dramatically or maximum displacement is large relative to the object, revert and reduce scope/strength.

Example failure signal from a vehicle-sized object: >100 mm local boundary movement from a "smoothing" pass is unacceptable. A controlled pass should typically be in the sub-mm to few-mm range for surface cleanup, unless a deliberate form correction is being made.

### Iterative Sculpt Loop

For each defect:

1. identify defect in a zoomed camera;
2. diagnose in Solid vs Material Preview;
3. mask protected edges;
4. correct only the affected surface;
5. rescreenshot the same camera;
6. inspect neighboring angles and free orbit;
7. keep only if the fix improves all relevant views.

Repeat. Do not cap the loop at three iterations.

For specific brush/fairing recipes and conservative starting strengths, read `sculpting-recipes.md`.

## 8. Boundary and Opening Repair

If a wheel opening, hole, rim, or circular feature is jagged:

- regularize the **actual boundary**, not just cover it with a trim tube;
- fit/project boundary vertices to the intended curve/profile;
- preserve surrounding surface depth and body curvature;
- keep the original texture/UV mapping on the adjusted vertices.

Avoid thick overlay arches, proxy slabs, or trim geometry that only hides the problem from one view.

## 9. Holes and Missing Surfaces

Order of preference:

1. preserve if the hole is legitimate/open;
2. fill a small unambiguous boundary with local geometry;
3. sculpt/fair the local patch into neighbors;
4. map UVs from neighboring faces into the same original scan image;
5. verify in Material Preview from multiple angles.

Do not globally remesh merely to close holes.

## 10. Texture and UV QA

After every topology-affecting operation:

- compare against the pre-edit preservation baseline;
- confirm the original Base Color image datablock remains linked and still feeds Base Color;
- for external scan images, verify the file SHA-256 did not change;
- check that the protected source image is not unexpectedly dirty/modified in memory;
- confirm active UV layer exists;
- inspect for UV tearing/stretching;
- compare textured and solid views;
- verify no faces silently switched to a replacement material.

Do not "fix" a bad UV result by painting over it with a flat material.

## 11. Shading and Surface Fairness

A clean mesh can still look bad because of normals/shading.

Check:

- smooth vs flat polygons;
- split normals;
- weighted normals where appropriate;
- stale tangent-space normal maps after geometry edits;
- faceted roof/hood/quarter reflections;
- specular highlight continuity along broad surfaces.

If a tangent normal map was baked before major geometry edits, it may become invalid. Under this skill's preservation rule, do not replace the scan Base Color. You may disable/rebuild non-color shading data only if the user authorizes that map change, or rely on clean geometry and normals.

## 12. Visual Lock Before Optimization

Do not generate LODs or collision while LOD0 still has visible defects.

A visual lock requires:

- silhouette passes front/side/rear/3-quarter;
- critical features pass close-up;
- free-orbit inspection finds no protrusions/floating sheets;
- original texture still reads correctly;
- source-data limitations are explicitly documented.

Then proceed to `game-delivery.md` if the user needs game integration.
