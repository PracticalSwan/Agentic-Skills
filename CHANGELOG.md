# Changelog

## 2026-12-14 Global skill maintenance

### Added

- Promoted six matching global Codex and Claude skills with portable invocation
  guidance, per-skill licenses, changelogs, and provenance records.

### Changed

- Added support for Claude Code's boolean `disable-model-invocation` extension
  while keeping it out of shared permission enforcement; Codex manual invocation
  policy is expressed in optional `agents/openai.yaml` metadata.
- Made child-skill promotion an exact-content no-op when the destination already
  matches, avoiding a destructive `--force` refresh for identical folders.
- Rewrote SQL review guidance to require dialect and plan evidence before making
  correctness or performance claims.

### Fixed

- Kept flattened reference rewrites inside valid catalog skill directories.
  Core refresh, modernization, and mirror sync refuse unsafe linked files
  before writing.

## 2026-12-13 Catalog maintenance

### Added

- Promoted 95 current Blender skills from the reviewed global child source and
  one custom Blender workflow into the catalog. Bundled upstream shared
  references and MIT license copies so the skills work as standalone installs.
- Added safe Stitch live-URL extraction and upload helpers, authenticated fetch
  fallbacks, and focused local regression tests.

### Changed

- Migrated catalog metadata to the Agent Skills standard: required
  `name`/`description` remain top-level; catalog `version`, `last_updated`, and
  `tags` now live as strings under `metadata`. The catalog format is version
  2.1.
- Refreshed mapped upstream workflows against reviewed source commits, updated
  source pins and snapshot labels, and generated the catalog index from Git-
  indexed skill folders only.
- Updated skill-maintenance documentation for current Codex, Copilot, and
  Claude Code locations and the recommended 500-line main-file limit.
- Compacted shared agent documentation, clarified `.codex` and `.claude` as
  child-skill sources, and corrected the documented Codex skill-guide URL.
- Removed a dead Blender-overlay updater reference; protected local overlays
  remain outside catalog promotion and shared sync.
- Documented sync replacement and retirement effects, requiring target review
  and the host's approved recovery and authorization process.
- Refreshed copied official Superpowers against v7.1.0 and retired six
  standalone workflows consolidated or removed upstream.
- Marked `openai/skills` imports as deprecated-source snapshots and refreshed
  Codex/Claude agent discovery guidance against current client formats.

### Fixed

- Removed project-specific and private progress details from `serena-usage`.
- Replaced stale Playwright snapshot paths and the fake password example.
- Made normalization preflight all selected skills before writing, preserve
  string-valued tags, and handle malformed metadata without partial changes.
- Hardened child promotion and downstream sync against overwrite mistakes and
  reparse-point paths; limited downstream sources to Git-indexed catalog
  folders so local and untracked overlays are not copied; added tests for
  staged-only catalog generation.
- Changed downstream sync to merge only indexed source files, verify copied
  hashes, retain extra files, skip Codex-system-managed duplicates in Codex
  roots, and report exact retired-file and stale-folder candidates without
  deleting downstream files or folders.

## 2026-11-16 Catalog maintenance

### Added

- Added a generated skill catalog index from Git-visible skill folders.
- Imported the current Tavily SDK, entity, list, and monitor workflows; refreshed
  search and research; retired six superseded operation-specific entrypoints.

### Changed

- Refreshed 40 existing mapped skill workflows from their audited upstream
  paths, including Anthropic document/MCP skills, Java, Figma, Gemini, Matt
  Pocock, MongoDB, Netlify, Vercel, Xquik, Humanizer, Avoid AI Writing, Tavily,
  and Playwright CLI.
- Updated exact source pins and provenance to the 2026-11-16 source snapshot.
- Refreshed `rag-perf` to upstream v2.6.0 from NVIDIA's RAG Blueprint repository,
  corrected its source record, and linked repository-only code and docs explicitly.
- Reviewed current Codex plugin skills and imported no additional workflow
  because the candidates overlap maintained skills or require host-specific
  tools.
- Reworked the README and maintenance docs for shorter navigation and current sync behavior.
- Generated provenance from Git-visible catalog content and removed personal workspace paths from maintained metadata.
- Preserved existing third-party license and notice files when refreshed upstream skill paths no longer ship those files.
- Added refresh regression coverage for preserving existing third-party license and notice files.
- Replaced catalog-owned copyright notices with neutral contributor attribution
  while preserving third-party license text.
- Repaired skill references to excluded statistical, literature-review, and
  Figma 3D companion skills; kept those workflows explicit about their availability.
- Repaired relative links in curated support docs and the generated React view
  transitions guide; external repository assets now point to their pinned sources.
- Replaced hard-coded personal Windows profile paths in the custom-agent workflow
  with portable user-profile environment variables.
- Refreshed the protected Codex-only Blender overlay through its owner updater;
  kept it outside parent promotion and shared-agent/Claude sync.
- Documented automatic commit-and-push criteria for requested publication,
  recommended delivery, and substantial validated workspace changes.

### Fixed

- Made global sync roots profile-derived while retaining the three-root allowlist.
- Kept local overlays out of tracked provenance and generated catalog documentation.
- Corrected source records for current official PDF, Humanizer v4.0.0,
  Playwright CLI 0.1.24, Playwright 1.65.1, and Tavily paths.
- Curated Avoid AI Writing's default test command to the self-contained suites
  shipped in this cross-client catalog copy.
