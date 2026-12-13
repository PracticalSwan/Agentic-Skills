# Visual QA and Defect Screening

Statistics cannot certify a scan. Visual QA is mandatory.

## Camera Matrix

Create/reuse dedicated QA cameras. Use long lenses for shape inspection so wide-angle perspective does not hide alignment errors.

| View | Suggested lens | Purpose |
|---|---:|---|
| Front head-on | 85–120 mm | symmetry, fascia, horizontal alignment |
| Rear head-on | 85–120 mm | silhouette, rear stack, protrusions |
| Side profile | 100–135 mm | wheelbase, roofline, panel flow, ground contact |
| Front 3/4 | 55–85 mm | hero read, component integration |
| Rear 3/4 | 55–85 mm | quarter/roof/rear integration |
| Detail close-up | 85–135 mm | wheel, handle, bumper, surface quality |
| Underside | 70–105 mm | hidden scan junk, slab geometry, containment |
| Free orbit | perspective | defects scripted cameras missed |

For a supplied reference photo, match framing/lens early enough that geometry decisions are judged against the same visual target.

## Diagnostic Shading Modes

Use both:

- **Material Preview/Rendered:** texture, material response, UV distortion.
- **Solid/MatCap:** true geometry, holes, spikes, shading continuity.

If a defect changes/disappears between modes, diagnose before editing.

## Defect Severity

### Critical

- wrong scale/axis for target;
- texture replaced despite preservation requirement;
- original texture/UV lost;
- missing major subject region;
- corrupted source backup;
- geometry catastrophically detached/intersecting.

Never ship.

### Major

- wheel/component visibly out of place;
- large floor/background capture remains;
- bumper/limb/feature floats from body;
- smoothing deforms silhouette;
- large scan spikes/sheets visible;
- broad panel waviness in hero reflections;
- fabricated patch/slab clearly reads as separate geometry.

Must fix before acceptance.

### Minor

- small floating island;
- localized jagged boundary;
- inconsistent normals;
- visible seam in close-up;
- over-dark/over-bright but original-texture-preserving shader response.

Fix unless outside requested scope.

### Cosmetic

- subtle roughness tuning;
- tiny detail below target screen size;
- non-critical naming preference.

Can document if target is met.

## Screenshot Compare Loop

After every major edit:

1. capture the same QA view;
2. list at most the five highest-severity visible gaps;
3. fix the most important one or coherent group;
4. recapture the exact view;
5. inspect adjacent view and free orbit;
6. reject the fix if it creates a new artifact.

Do not declare success because the first corrected view looks good.

## Free-Orbit Gate

Fixed cameras can hide:

- floating window sheets;
- rear-quarter spikes;
- underside pieces outside rocker bounds;
- overlay patches visible edge-on;
- roof/glass gaps;
- duplicated components.

Before final acceptance, inspect above, below, front-left, front-right, rear-left, and rear-right free-orbit angles.

## Surface Fairness Test

On painted/reflective surfaces:

- move the camera/light or use HDRI Material Preview;
- track specular highlight movement across the surface;
- discontinuous/jagged highlight flow usually indicates geometry or normal defects;
- do not hide poor geometry by increasing roughness.

## Consistency Standard

The AI must be willing to say:

- "This pass fails."
- "The patch looks fabricated; I am removing it."
- "The smoothing was too aggressive; I am reverting it."
- "The defect is source texture data and cannot be repaired under the preservation contract without authorization."

This is preferred to rationalizing an obviously poor result as game-ready.
