# Game Delivery After the Preserved LOD0 Is Visually Locked

Do not run this phase unless the user asks for a game-ready package, LODs, collision, or export preparation.

## LOD0 Is the Source of Truth

LOD0 must retain:

- original scan base-color texture image(s);
- valid original UV mapping;
- final cleaned/sculpted silhouette;
- accepted material assignment.

Do not optimize LOD0 by replacing its texture.

## LOD Strategy

Start from copies of the locked LOD0.

Typical targets, adjusted by asset importance:

- LOD1: 30–60% of LOD0;
- LOD2: 10–30%;
- LOD3: 5–10%.

For scans, first remove detail that does not affect silhouette. Avoid blindly collapsing boundaries that carry texture seams or feature edges.

### Material/UV Rule

Decimation may be used only if it preserves the original UV/image mapping sufficiently. After each LOD:

- verify original image references remain;
- verify UV layers survive;
- verify material indices did not collapse to slot 0;
- screenshot at intended screen distance.

If an LOD cannot preserve the scan texture cleanly, keep a denser LOD rather than rebaking a replacement texture under preservation mode.

## LOD Visual Gate

Each LOD must pass:

- same world-space envelope within tolerance;
- silhouette at intended distance;
- recognizable major features;
- no material-color collapse;
- no new holes or inverted areas;
- original texture/material cues still coherent.

## Collision

Use separate simple collision. Never use the high-poly scan as default physics geometry.

Preferred:

- boxes for broad body volumes;
- capsules/cylinders for wheels/limbs;
- a few convex hulls for irregular major masses;
- engine naming such as `UCX_SM_Asset_01` when appropriate.

Verify collision is contained near the render mesh and has no huge invisible blockers.

## Pivots and Sockets

For moving/interactive assets preserve functional pivots:

- wheels: axle centers;
- doors/hood: hinge lines;
- prop: floor/grip/contact point;
- root: stable asset origin.

After any final geometry move, refresh sockets and collision centers. Measure error numerically where possible.

## Production Hierarchy

Remove temporary construction residue only after visual approval and consolidation verification.

Recommended split for a vehicle-like hero scan:

- Body LOD0
- Glass
- Lights
- Hood/doors if animated
- Wheels individually
- Interior
- Engine (if needed)
- Underbody
- LOD1–3 collections
- Collision collection
- Socket collection/root

## Export Boundary

Do not save/export merely because this phase is complete. Follow the user's explicit delivery request. If an engine is unavailable, report Blender-side validation separately from runtime validation.
