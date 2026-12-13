# Model upgrade fallback

Use this route only when current official migration guidance cannot be fetched.

1. For an unspecified target, run the platform-specific resolver in [model migration](model-migration.md). Use its returned model and exact guide URLs; do not infer a target from this file.
2. For an explicit target, preserve it and search for that model's current official guide. Do not replace it with the latest model.
3. Inspect the actual model call, prompt, endpoint, tools, cache/state strategy, output contract, and tests before changing anything.
4. Preserve each workload's role and behavior. Make the smallest change supported by the target model's current documentation.
5. Validate representative tasks and all affected contracts. If a safe migration needs out-of-scope changes, report the blocker and smallest follow-up.

Disclose that this fallback was used. Current official docs remain authoritative for model-specific behavior.
