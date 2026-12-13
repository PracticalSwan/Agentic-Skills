# Agent Skills

A cross-client catalog of reusable agent workflows for GitHub Copilot, Claude
Code, and Codex. Each skill is a focused `SKILL.md` with supporting references,
examples, or scripts where they improve the workflow.

## Browse the catalog

- [Skill catalog](docs/SKILL_CATALOG.md): searchable, alphabetized index with
  short descriptions.
- [Source and revision index](REFERENCE_SOURCES.md): upstream repositories,
  revisions, and mapped skill paths.
- [Security policy](SECURITY.md): reporting and safe handling expectations.

The generated catalog index is the current inventory. It excludes machine-local
overlays and other folders outside the Git-indexed source set.

Some imports are pinned historical snapshots. `openai/skills` is deprecated;
see [source status and revisions](REFERENCE_SOURCES.md) before relying on a
snapshot as a current upstream workflow.

## Use a skill

1. Find the closest match in the [catalog](docs/SKILL_CATALOG.md).
2. Read the complete `SKILL.md` and any references it points to.
3. Confirm required tools, credentials, and client capabilities are available.
4. Follow the stated fallback and verification steps when a preferred tool is
   unavailable.

Skills are guidance for agent workflows. They do not install their own tools,
grant permissions, or prove that a connected service call succeeded.

## Contribute

To contribute, refresh or add a maintained skill in this repository, verify its
source and license, and follow the [contributor workflow](CONTRIBUTING.md).
Shared safety, catalog, sync, and publication rules are in [AGENTS.md](AGENTS.md).

## Documentation

- [Contributor workflow](CONTRIBUTING.md)
- [Agent instructions](AGENTS.md)
- [Claude Code notes](CLAUDE.md)
- [Migration notes](MIGRATION.md)
- [Maintenance lessons](LESSON.md)
- [Change history](CHANGELOG.md)
- [Source provenance](REFERENCE_SOURCES.md)
