# Migration Guide

This guide covers current catalog compatibility and the supported folder
layout. Detailed release history belongs in [CHANGELOG.md](CHANGELOG.md).

## Catalog version 2.1

Version 2.1 aligns frontmatter with the Agent Skills specification. `name` and
`description` are required; optional standard fields include `license`,
`compatibility`, `metadata`, and experimental `allowed-tools`. Catalog-only
`version`, `last_updated`, and `tags` are string values inside `metadata`, not
top-level frontmatter fields. For each maintained skill:

1. Keep the folder name equal to the lowercase, hyphenated `name` (maximum 64
   characters) and the activation-focused `description` within 1024 characters.
2. Keep `compatibility` within 500 characters when present; all `metadata`
   keys and values must be strings.
3. Provide cross-client guidance and an MCP or no-MCP fallback.
4. Put `## Verification Protocol` immediately after `## Anti-Patterns` and
   keep `## Related Skills` last.
5. Keep `SKILL.md` under 500 lines where practical; move technical reference
   detail into focused files linked one level below the skill root.
6. Maintain a `CHANGELOG.md` in the skill folder.

Run `py -3 scripts/validate-skills.py` after migrating a skill. Preserve
source licenses and attribution when content is moved.

## Catalog name changes

- Use `frontend-design` for general interface creation and art direction.
  Framework, Figma, and Stitch workflows remain separate when they have a
  narrower tool contract. Use `web-design-reviewer` for post-implementation
  visual review.
- Browser CLI workflows use `playwright-cli`. Component testing and trace
  inspection use `playwright-component-testing` and `playwright-trace`.
- Use the current Gemini API skill family for supported Google API workflows.
  Retired standalone client integrations are not part of this catalog.
- Tavily's current set is `tavily-search`, `tavily-sdk`, `tavily-entity`,
  `tavily-list`, `tavily-monitor`, and `tavily-research`. The former
  `tavily-best-practices`, `tavily-cli`, `tavily-crawl`,
  `tavily-dynamic-search`, `tavily-extract`, and `tavily-map` entrypoints were
  retired and consolidated into the current six workflows. Read their local
  cross-links instead of reinstalling individual upstream skills.
- `doc` was retired because it duplicated the maintained DOCX workflow and
  contained outdated project paths. Use `docx`; the original snapshot and
  Apache-2.0 license are preserved under `archive/retired-skills/doc/`.
- Similar research and writing skills remain separate when they have distinct
  activation boundaries or evidence requirements. Check the catalog index
  before merging or renaming them.

When retiring a catalog name, migrate useful content and licensing first,
update cross-references and source records, and add only the exact retired
folder or file to the sync reporting list.

## Sync compatibility

The parent catalog is authoritative. Use `scripts/sync-skills.ps1` for the
three approved user-global destinations; project-specific folders are excluded.
The script copies Git-indexed files, overwrites matching managed files, retains
other extras, and reports stale folders and exact allowlisted retired files
inside active skills. It deletes neither files nor folders. It omits
Codex-system-managed names from the `.agents` and configured `.codex` mirrors,
while retaining their catalog copies in `.claude/skills`. Review `-WhatIf`
output and target roots before syncing. Global retirement uses the host's
reviewed maintenance flow. Stage new skills first; untracked and ignored
overlays stay outside the source set.

Codex system-managed skills and protected Codex-only overlays stay outside the
shared catalog and shared mirrors. The Blender workflow suite is maintained in
the parent catalog with its shared references and license bundled for each
standalone skill. Copied official Superpowers are routed separately according
to the registry and must not be treated as maintained imports. The custom
`raw-scan-to-aaa-preserve-texture` skill remains a catalog-local snapshot with
its own license and attribution.

The [current Codex guide](https://developers.openai.com/codex/skills) documents
`.agents/skills`; this catalog also maintains `.codex/skills` as a configured
local legacy mirror. Treat `.agents/skills` as the documented Codex location.
Codex detects changes automatically; restart only if an update does not appear.
For Copilot, use the skill root supported by the active surface.

## Rollback

Review the exact diff and restore only the affected files from the last known
good repository revision. Prefer a normal revert commit for published changes.
Do not rewrite published history without explicit authorization. After a
rollback, rerun catalog validation and verify the approved mirrors before
claiming the rollback is complete.
