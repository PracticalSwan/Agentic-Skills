# Contributing

This repository maintains reusable skills for GitHub Copilot, Claude Code, and
Codex. [AGENTS.md](AGENTS.md) owns shared policy; this file gives the catalog
change sequence and verification commands.

## Before editing

- Read [LESSON.md](LESSON.md) and [AGENTS.md](AGENTS.md).
- Confirm the repository root and Git status. Preserve unrelated and untracked
  work; keep private or machine-specific data out of tracked files.
- Check the catalog before adding a skill. `SKILL.md` is the workflow source.

## Add or refresh a skill

1. Prefer the canonical upstream repository or official release. Compare the
   exact mapped skill and support files at a pinned revision; refresh only
   material changes.
2. Inspect child-only skills only in the user's global `.codex/skills` and
   `.claude/skills` roots. `.agents/skills` is downstream, and project-specific
   roots are out of scope.
3. Review provenance, license, security, privacy, overlap, runtime assumptions,
   dependencies, tools, and fallbacks before import. Do not copy credentials,
   host metadata, or whole plugin bundles.
4. Follow the format and promotion rules in [AGENTS.md](AGENTS.md). Keep the
   source copy until the catalog copy passes validation.
5. Update `scripts/skill-registry.json`, [REFERENCE_SOURCES.md](REFERENCE_SOURCES.md),
   the skill `CHANGELOG.md`, relevant companion links, and affected root docs.
   Stage new skill folders before generating the index.

Review plugin skills only when they provide a distinct, portable workflow.
Installation alone is not evidence that a plugin or skill is used.

## Validate and sync

Run the complete focused suite after edits:

```powershell
py -3 scripts/validate-skills.py
py -3 scripts/test_validate_skills.py
py -3 scripts/test-promote-child-skills.py
py -3 scripts/test_modernize_skills.py
py -3 scripts/test_import_platform_skills.py
py -3 scripts/test_import_stitch_skills.py
py -3 scripts/test_build_skill_catalog.py
py -3 scripts/test_update_skill_registry.py
py -3 scripts/test_sync_skills.py
py -3 scripts/build-skill-catalog.py --check
git diff --check
```

The Windows sync tests use a fixture profile. Set `SKILL_SYNC_TEST_SCRATCH`
to an empty, receipt-owned scratch directory when the native safety layer
is installed.

After an approved catalog change, sync only the user-global `.agents/skills`,
configured `.codex/skills`, and `.claude/skills` mirrors:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\sync-skills.ps1
```

Review `-WhatIf` targets first. The sync script reads Git-indexed skills,
overwrites managed files, preserves other downstream extras, and reports
retirement candidates without deleting anything. Verify mirror inventories and
per-file hashes after sync. Each enabled client must use its own global mirror.
Sync refuses to overwrite a hard-linked mirror file. Resolve that file's
ownership and aliases before retrying.

Use the host's approved maintenance workflow for exact retirement candidates.
If authorization reports preview drift, inspect a fresh inventory before
requesting another grant. A missing target needs no retirement. Keep sync and
retirement scoped to the approved global roots.
Run additional importer or affected-skill tests when those paths change.

Keep Blender references and licenses with their skills. Preserve the custom
`raw-scan-to-aaa-preserve-texture` snapshot label and attribution.

## Documentation and publication

Give each document one purpose: [AGENTS.md](AGENTS.md) for policy,
[LESSON.md](LESSON.md) for recurring lessons, [CHANGELOG.md](CHANGELOG.md) for
release history, [REFERENCE_SOURCES.md](REFERENCE_SOURCES.md) for provenance,
and [MIGRATION.md](MIGRATION.md) for compatibility changes. Follow the commit
and push triggers and safety checks in [AGENTS.md](AGENTS.md).
