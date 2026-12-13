# Defect Classification Before Editing

Classify first; do not choose a tool from appearance alone.

| Symptom | Solid/MatCap | Material Preview | Likely class | First response |
|---|---|---|---|---|
| Dent/spike/wave | visible | visible | geometry | localized sculpt/fair/smooth |
| Smooth geometry, smeared color | clean | defective | UV or source image | inspect UV + source pixels |
| Faceting only under highlights | visible as shading break | visible | normals/shading | normals/smooth shading before sculpt |
| Color jumps on correct geometry | clean | defective | material index/UV/image binding | audit material indices and UV |
| Hole/open border | visible | visible | missing geometry/boundary | verify legitimate opening; local repair only if unambiguous |
| Floating piece | visible | visible | disconnected component | identify feature before deleting |

## Mandatory diagnostic sequence

1. Repeatable long-lens camera on the defect.
2. Material Preview screenshot.
3. Same camera in Solid/MatCap.
4. UV Editor/image inspection when the Solid view is clean.
5. Only then select geometry, shading, UV, or texture-image repair.

A defect in the actual source image is source-data-bound under preservation mode unless the user authorizes pixel replacement.
