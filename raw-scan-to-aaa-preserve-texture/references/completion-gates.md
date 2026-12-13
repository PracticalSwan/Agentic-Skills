# Completion Gates

## Preservation gate
- source rollback exists;
- original base-color image datablock/path still feeds Base Color;
- source UV layer exists;
- for topology-preserving LOD0 cleanup, UV coordinates match source within tolerance;
- per-face material indices are preserved unless a reviewed local repair required a documented change.

## Geometry gate
- no unintended loose/degenerate residue;
- no unreviewed floating components;
- boundary/non-manifold state is appropriate to the scan, not forced to zero;
- smoothing displacement is reviewed, especially on boundary vertices;
- silhouette and known dimensions remain within the intended tolerance.

## Visual gate
- front/rear/left/right/3-quarter/detail views;
- Material Preview and Solid/MatCap where relevant;
- free orbit;
- re-run critical views after joins/consolidation.

## Delivery gate
If LOD/collision requested: LOD0 approved first, every LOD visually screened, material indices checked, collisions closed/contained, pivots/sockets aligned.

## Verdict
- PASS: requested quality met and no blocking defect remains.
- PASS WITH NOTES: usable but documented source-bound limitations remain.
- NO-SHIP: close-up or multi-angle defects still violate the requested bar.

Technical cleanliness never overrides a visual NO-SHIP.
