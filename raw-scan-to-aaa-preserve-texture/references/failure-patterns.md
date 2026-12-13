# Failure Patterns to Reject

These are common ways scan cleanup becomes visually worse even when the scene gets "cleaner" numerically.

## 1. Replacing the Original Texture to Hide Scan Problems

**Failure:** swap the scan material for clean flat paint or a newly generated texture.

**Why it fails:** it violates source fidelity and hides rather than repairs geometry/UV defects.

**Required response:** restore original image/UV; repair geometry or report a true texture limitation.

## 2. Primitive Patch Stacking

**Failure:** add cubes, slabs, rings, or generic panels over every damaged area.

**Symptoms:** floating bumpers, rectangular closures, thick wheel arches, boxy underbody, edge-on strips.

**Fix:** repair the actual boundary/surface. Use local patches only when they follow existing curvature and survive multi-angle QA.

## 3. Blindly Keeping Only the Largest Component

**Failure:** delete every disconnected island except the largest.

**Why it fails:** legitimate wheels, handles, interior, trim, or detached scan surfaces may be separate.

**Fix:** classify by size, position, feature identity, and visual confirmation.

## 4. Aggressive Global Smoothing

**Failure:** large Laplacian/Smooth pass over open scan boundaries.

**Symptoms:** openings collapse, edges move centimeters, silhouette shrinks.

**Fix:** protect boundaries and sharp features; smooth masked interior vertices; measure displacement; revert if excessive.

## 5. Covering Jagged Wheel/Open Boundaries with Thick Trim

**Failure:** tubes or arch bands mask a jagged opening from one camera.

**Why it fails:** the trim reads as a rod or flare from front/rear views.

**Fix:** regularize/project the actual mesh boundary, then use only a thin finishing edge if the real subject has one.

## 6. One-Camera Approval

**Failure:** call the asset complete after a hero 3/4 view.

**Misses:** floating glass, rear spikes, underside slabs, asymmetric components, edge-on patch geometry.

**Fix:** use the full QA camera matrix plus free orbit.

## 7. Wide-Angle Distortion During Shape QA

**Failure:** judge component placement using a wide hero lens.

**Fix:** use 85–135 mm inspection cameras for alignment/proportions, then a separate hero camera for presentation.

## 8. Manifoldness as the Quality Target

**Failure:** fill every hole or remesh until manifold, destroying real openings/UVs.

**Fix:** preserve intentional/incomplete scan openings when repair would invent geometry. Visual fidelity and texture preservation outrank arbitrary manifoldness.

## 9. Decimation Before Visual Lock

**Failure:** reduce polycount while the source still contains spikes, junk, or surface defects.

**Fix:** clean/sculpt LOD0 first. Optimization comes later.

## 10. Material-Index Loss in LOD Joins

**Failure:** join multiple material systems, then remove slots without remapping polygon material indices. Entire LOD becomes slot 0/body color.

**Fix:** preserve material slots/indices during join; verify polygon counts by material index; visually screen each LOD.

## 11. Retrying Writes Blindly After MCP Timeout

**Failure:** connection drops during a destructive operation; same code is rerun assuming nothing happened.

**Risk:** duplicate/delete twice, ambiguous state.

**Fix:** inspect hierarchy/object summaries first, determine exact live state, then continue from verified state.

## 12. False "AAA" Completion

**Failure:** label a scan AAA because it has LODs, collision, or a lower polycount.

**AAA-quality acceptance requires:** consistent close-up surface quality, reference-driven proportions, clean component integration, protected source textures, strong multi-angle QA, and honest remaining-limit reporting.
