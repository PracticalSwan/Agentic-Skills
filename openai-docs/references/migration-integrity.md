# Model migration integrity

Use this checklist only when a requested implementation migration is within scope. Current official target-model documentation controls model-specific behavior.

## Inventory

For every affected usage, record the current model, role, endpoint, effective reasoning settings, tool contract, state strategy, cache behavior, multimodal inputs, structured outputs, parser expectations, and representative tests. Separate active paths from historical examples, pinned fallbacks, and unrelated model entries.

## Apply the migration

- Preserve the explicit target and workload role. Do not map every usage to one flagship model or infer support from a sibling model.
- Preserve routes, tools, schemas, error handling, output formats, latency/cost needs, and user-visible behavior unless the user requested a change.
- Change only directly affected model settings and prompts. Keep optional features, request-shape changes, and broader cleanup separate unless they are necessary and in scope.
- If current docs do not establish compatibility or access, stop that site and report the exact unresolved requirement instead of guessing.

## Verify and report

Run representative inputs through the changed path when the environment permits. Check response validity, tool flow, parser compatibility, state/cache behavior, and the output contract. Compare like-for-like settings and tasks where practical.

Report each usage as changed, unchanged, blocked, or not verified. Include the target, source evidence, checks run, and any behavior or compatibility gap. Do not call a migration complete just because model strings changed.
