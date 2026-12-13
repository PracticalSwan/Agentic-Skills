# Model migration and prompting

Use current official guidance for model IDs, availability, parameters, limits, pricing, and feature support. This file routes retrieval; it does not establish those facts.

## Choose the route

- **Unspecified, latest, current, default, or recommended target:** Run `scripts/resolve-latest-model-info` on POSIX, or `node <skill-dir>\scripts\resolve-latest-model-info.cjs` on Windows with Node.js 18 or newer. Require JSON containing non-empty `model`, `migrationGuideUrl`, and `promptingGuideUrl`. Retry once if it fails or omits a field, then use the official documentation fallback and disclose the failure.
- **Deprecation-driven migration:** Check the official API deprecations page for a documented replacement. Preserve that replacement as the target; fetch its current guide before editing. If no replacement is documented, use the latest-model route.
- **Explicit model target:** Preserve it. Fetch that target's current model or migration guide; do not run the latest-model resolver or substitute a newer model.
- **Pure model selection:** Fetch the current latest-model and model-selection pages directly. Do not run the resolver.
- **Prompting guidance:** For an explicit target, fetch its model guidance. For a latest/default target, follow the resolver. Read only the relevant prompting section through the next H2 heading.

Treat returned URLs as opaque. Fetch the exact URLs; do not derive another model slug, append a query, or switch to a sibling model's guide. If the response is empty or only a title, retry that exact URL once before falling back.

## Make scoped changes

Before implementation, inventory the affected model uses and their endpoint, role, effective reasoning, tools, state, cache, multimodal inputs, schemas, and parser contracts. Preserve the user's requested target and current behavior. Change only the model and directly related settings or prompts in scope; change API shapes, routing, or registries only when requested and verified by current official sources.

Use [migration integrity checks](migration-integrity.md) for implementation planning and validation. Read [the bundled upgrade route](upgrade-guide.md) or [prompting fallback](prompting-guide.md) only when current official guidance is unavailable. Label any bundled guidance as a dated fallback.
