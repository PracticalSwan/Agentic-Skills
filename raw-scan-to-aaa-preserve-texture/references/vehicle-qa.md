# Vehicle Scan QA Appendix

Use only for vehicles. The scan texture remains authoritative.

## Dimensional and stance checks
- establish body centerline;
- wheel centers from actual openings/reference, not guessed world origin;
- wheelbase and front/rear track;
- tire radius and ground contact;
- overall body length/width/height where reliable references exist;
- left/right arch alignment and wheel inset;
- bumper/body integration;
- hood/door/trunk pivots when moving.

## Camera matrix
- 85–135 mm side profile;
- 85–135 mm front/rear head-on;
- 55–105 mm front and rear 3/4;
- wheel/arch close-ups;
- bumper/fascia close-ups;
- roof/glass close-up;
- full underside;
- free orbit from high/low angles.

## Scan-specific defects
Inspect wheel openings, lower bumper zones, rocker boundaries, underbody, glass borders, and thin trim before smoothing. Protect these boundaries from global smoothing.

If a wheel opening is jagged, regularize the actual boundary rather than covering it with a thick torus/trim ring. If underside capture is incomplete, do not invent a giant slab merely to hide holes.

## Game delivery
After LOD0 visual lock, verify wheel pivots/socket centers and collider centers quantitatively. Re-run hero cameras after joins because material-index or transform errors may only appear after consolidation.
