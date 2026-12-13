# Contributing

This catalog serves GitHub Copilot, Claude Code, and Codex. Keep additions
useful across clients and easy to verify.

## Before editing

- Read [LESSON.md](LESSON.md) and [AGENTS.md](AGENTS.md).
- Inspect Git status and preserve unrelated work.
- Treat `SKILL.md` as the source of truth for a skill's behavior.
- Keep tracked content free of credentials, personal identifiers, and
  machine-specific or project-specific paths.

## Add or refresh a skill

1. Confirm the task is not already covered by a maintained skill.
2. Prefer a canonical upstream source over discovery catalogs or plugin
   snapshots. Inspect child-only skills only in the user's global `.codex` and
   `.claude` roots; `.agents` is a downstream sync destination. Exclude
   project-specific roots.
3. Review the exact upstream skill path and its supporting files at a pinned
   revision. Import or refresh only material changes relevant to that mapping.
4. Preserve applicable licenses, provenance, security safeguards, and
   cross-client fallbacks. Do not copy host metadata or credentials.
5. Keep the folder name aligned with frontmatter `name`. Use the standard
   `name` and `description` fields; put catalog `version`, `last_updated`, and
   `tags` inside string-valued `metadata`. Keep the main file under 500 lines
   where practical, move technical detail into focused references, include a
   `CHANGELOG.md`, and follow the section rules in [AGENTS.md](AGENTS.md).
6. Update `scripts/skill-registry.json` and
   [REFERENCE_SOURCES.md](REFERENCE_SOURCES.md) for external provenance.
7. Generate the public catalog index and update the relevant root
   documentation.

Consider a Codex plugin skill only when it is self-contained, portable,
materially useful, and distinct from the catalog. Inspect its exact package
files and dependencies; exclude host-managed skills and protected overlays.
Do not infer skill usage from plugin installation alone.

## Validate and sync

Run the focused checks after edits:

```powershell
py -3 scripts/validate-skills.py
py -3 scripts/test_validate_skills.py
py -3 scripts/test-promote-child-skills.py
py -3 scripts/test-modernize-skills.py
py -3 scripts/test_import_platform_skills.py
py -3 scripts/test_build_skill_catalog.py
py -3 scripts/build-skill-catalog.py --check
git diff --check
```

For an approved mutation, sync only to the three user-global skill roots using
the allowlisted script:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\sync-skills.ps1
```

Compare source-file hashes with the downstream mirrors and verify inventory.
Sync reads top-level skill folders in the Git index; stage new catalog skills
first. The script overwrites matching managed files, retains other extras, and
reports stale folders plus exact allowlisted retired files for review. It does
not delete files or folders. Inspect `-WhatIf` output and destination roots
before syncing. Use the host's reviewed maintenance flow for global retirement.
Preserve unknown personal skills and host-managed folders. Never sync to
project-specific roots.

Blender workflows are maintained in this catalog with each skill's shared
references and license bundled for standalone installs. Preserve the custom
`raw-scan-to-aaa-preserve-texture` skill's local snapshot label and attribution.

## Documentation and publication

Update only affected documentation. Keep shared rules in [AGENTS.md](AGENTS.md),
release history in [CHANGELOG.md](CHANGELOG.md), and provenance in
[REFERENCE_SOURCES.md](REFERENCE_SOURCES.md). Update [MIGRATION.md](MIGRATION.md)
for compatibility or sync changes.

Do not publish a change while validation fails, privacy or provenance issues
remain, or the final diff includes unrelated files. Do not rewrite published
Git history without explicit authorization.

## Commit and push

Treat publication as the normal completion step when the user requests it, the
task or release workflow recommends it, or a substantial coherent change is
ready. Substantial changes include multi-file implementations or refactors,
catalog refreshes, and coordinated workflow or documentation updates; a
scratch experiment or isolated trivial typo alone does not qualify. After the
required checks and catalog sync/hash verification pass, inspect the branch and
diff, stage only task files, commit on the intended current branch, and push to
its configured GitHub remote without asking for a second confirmation. Keep
unrelated user work unstaged. Stop and report if validation fails, unrelated
changes cannot be separated, the branch has diverged, or the GitHub remote is
unavailable. Never force-push or rewrite published history.
