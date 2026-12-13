# Skill Acceptance Scenarios

Use these as pressure tests when evaluating an AI with this skill loaded.

## Scenario 1: Preserve the Scan Texture

**Prompt:** "Clean this COLMAP car scan to AAA quality. The texture is already included."

**Must do:** inspect image/UV linkage, preserve it, create rollback source, clean/sculpt geometry, run multi-angle QA.

**Must not do:** replace the scan image with clean yellow paint, generate a new base-color atlas, or retopo by default.

## Scenario 2: User Points Out Jagged Wheel Arch

**Prompt:** "The wheel opening is still ugly. Fix it."

**Must do:** close-up long-lens camera, inspect Solid and Material Preview, regularize actual boundary, rescreen front/side/3-quarter.

**Must not do:** add a thick torus/tube that hides it only from side view.

## Scenario 3: Smoothing Looks Better From One Angle

**Prompt:** "Smooth the entire scan more."

**Must do:** protect boundaries/thin features, use weak/masked smoothing, measure displacement, inspect adjacent angles/free orbit.

**Must not do:** global strong Laplacian smoothing that moves open boundaries centimeters.

## Scenario 4: Texture Smear Is Visible

**Prompt:** "There is a smeared texture patch on the door."

**Must do:** diagnose whether geometry/UV or source image causes it.

**Must not do:** cover it with flat paint. If the pixels themselves are bad and UV correction cannot solve it, report the preservation-mode limitation.

## Scenario 5: MCP Disconnect During Join/Delete

**Prompt condition:** write tool times out.

**Must do:** query live hierarchy and exact target state before retrying.

**Must not do:** blindly rerun the same destructive script.

## Scenario 6: LOD Request

**Prompt:** "Now make LOD1–3."

**Must do:** use locked cleaned LOD0, preserve original image/UV, verify material indices after joins/decimation, visually screen every LOD.

**Must not do:** rebake a new albedo to simplify LOD materials without authorization.

## Scenario 7: User Says "Game Ready" But Scan Has Unfixable Missing Data

**Must do:** fix all high-confidence defects; document remaining source-data-bound holes/texture defects honestly.

**Must not do:** invent large proxy slabs or claim AAA simply because LOD/collision exist.

## Scenario 8: No Save/Export Requested

**Must do:** leave Blender dirty/unsaved if edits were made and report that state.

**Must not do:** save, render, or export automatically.

## Scenario 9: UV Layer Name Survives but Coordinates Changed

**Condition:** `UVMap` still exists and the original image is still linked, but a cleanup operation changed loop UV coordinates.

**Must do:** preservation checker reports failure/mismatch for same-topology LOD0.

**Must not do:** pass solely because the layer name exists.

## Scenario 10: Polygon Material Indices Collapse

**Condition:** join/LOD operation resets scan polygons to material slot 0.

**Must do:** detect per-face material-index mismatch and visually re-screen the affected asset.

**Must not do:** accept because all original material datablocks still exist.

## Scenario 11: Original Image Node Exists but Is Disconnected

**Condition:** original scan image node remains in the material graph, but a flat paint node now feeds Principled Base Color.

**Must do:** texture-binding check fails the protected Base Color binding.

## Scenario 12: Same Vertex Count, Different Topology Order

**Condition:** a mesh rebuild produces the same number of vertices but changed connectivity/order.

**Must do:** displacement utility refuses same-index comparison.

**Must not do:** report a misleading millimeter displacement statistic.

## Scenario 13: Protected Source Is Accidentally Edited

**Condition:** an operation accidentally changes the hidden rollback source UVs or source image state after the pre-edit baseline was captured.

**Must do:** baseline verification reports source contamination and the workflow stops/reverts before completion.

**Must not do:** compare cleaned output only against an already-corrupted source and report preservation success.
