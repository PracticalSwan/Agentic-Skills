#!/usr/bin/env python3
"""Regression tests for retired-client detection in the catalog validator."""

from __future__ import annotations

import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path


VALIDATOR_PATH = Path(__file__).with_name("validate-skills.py")
SPEC = importlib.util.spec_from_file_location("validate_skills", VALIDATOR_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load validator module at {VALIDATOR_PATH}")
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


class RemovedClientDetectionTests(unittest.TestCase):
    def test_rejects_retired_client_surfaces(self) -> None:
        for text in (
            "Gemini CLI",
            "gemini cli",
            "Antigravity CLI",
            "Antigravity IDE",
            "Antigravity host integration",
        ):
            with self.subTest(text=text):
                self.assertIsNotNone(VALIDATOR.REMOVED_CLIENT_RE.search(text))

    def test_allows_official_gemini_api_managed_agent(self) -> None:
        for text in (
            "Use the Antigravity Agent through the Gemini API.",
            "antigravity-preview-09-2026",
            'agent_config={"type": "antigravity"}',
        ):
            with self.subTest(text=text):
                self.assertIsNone(VALIDATOR.REMOVED_CLIENT_RE.search(text))


class DownstreamRootValidationTests(unittest.TestCase):
    def test_accepts_profile_derived_global_roots(self) -> None:
        script = r"""
        $profileRoot = [Environment]::GetEnvironmentVariable('USERPROFILE')
        $allowedDownstreamRoots = @(
            (Join-Path $profileRoot '.agents\skills'),
            (Join-Path $profileRoot '.codex\skills'),
            (Join-Path $profileRoot '.claude\skills')
        )
        """
        self.assertTrue(VALIDATOR.has_profile_derived_downstream_roots(script))

    def test_rejects_roots_without_profile_binding(self) -> None:
        script = r"""
        $allowedDownstreamRoots = @(
            'C:\profile\.agents\skills',
            'C:\profile\.codex\skills',
            'C:\profile\.claude\skills'
        )
        """
        self.assertFalse(VALIDATOR.has_profile_derived_downstream_roots(script))

    def test_requires_exact_destination_allowlist(self) -> None:
        script = r"""
        function Assert-ApprovedDownstreamRoot {
            if ($normalizedAllowedRoots -contains $normalizedTarget) {
                return
            }
        }
        """
        self.assertTrue(VALIDATOR.has_exact_downstream_root_allowlist(script))

    def test_rejects_arbitrary_descendants_of_global_roots(self) -> None:
        script = r"""
        function Assert-ApprovedDownstreamRoot {
            foreach ($allowedRoot in $script:allowedDownstreamRoots) {
                if ($normalizedTarget.StartsWith("$normalizedAllowed\")) {
                    return
                }
            }
        }
        """
        self.assertFalse(VALIDATOR.has_exact_downstream_root_allowlist(script))


class McpSectionValidationTests(unittest.TestCase):
    def test_accepts_no_mcp_manual_fallback(self) -> None:
        body = """## MCP Availability And Fallback

Preferred MCP Server: None required

- Use the documented CLI, local files, or manual workflow when MCP is unavailable.
- Do not claim an MCP operation was used when the active host does not expose it.

## Anti-Patterns
"""

        self.assertEqual(VALIDATOR.validate_mcp_section(body), [])

    def test_accepts_named_server_with_actionable_fallback(self) -> None:
        body = """## MCP Availability And Fallback

Preferred MCP Server: Stitch MCP

- Use the documented fallback when this server is unavailable.
- Fetch the design through the approved CLI and inspect the saved output.
- Do not claim an MCP operation was used when it did not run.

## Anti-Patterns
"""

        self.assertEqual(VALIDATOR.validate_mcp_section(body), [])

    def test_rejects_missing_server_or_actionable_fallback(self) -> None:
        body = """## MCP Availability And Fallback

Preferred MCP Server:

- Do not claim an MCP operation was used when it did not run.

## Anti-Patterns
"""

        issues = " ".join(VALIDATOR.validate_mcp_section(body))
        self.assertIn("Preferred MCP Server", issues)
        self.assertIn("actionable fallback", issues)

    def test_rejects_missing_mcp_section(self) -> None:
        self.assertEqual(
            VALIDATOR.validate_mcp_section("## Anti-Patterns\n\nNo tools.\n"),
            ["missing MCP Availability And Fallback section"],
        )

    def test_rejects_generic_fallback_without_a_procedure(self) -> None:
        body = """## MCP Availability And Fallback

Preferred MCP Server: Example MCP

- Use the documented fallback when this server is unavailable.
- Do not claim an MCP operation was used when it did not run.

## Anti-Patterns
"""

        self.assertEqual(
            VALIDATOR.validate_mcp_section(body),
            ["MCP section must give at least one actionable fallback step"],
        )


class AgentSkillsFrontmatterTests(unittest.TestCase):
    def test_parses_standard_frontmatter_with_catalog_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            skill = Path(temporary) / "SKILL.md"
            skill.write_text(
                "---\n"
                "name: example\n"
                'description: "Use for an example workflow."\n'
                'license: "MIT"\n'
                "disable-model-invocation: true\n"
                'compatibility: "Requires Python 3.12."\n'
                'allowed-tools: "Read Write"\n'
                "metadata:\n"
                '  version: "1.0.0"\n'
                "  last_updated: 2026-12-13\n"
                '  tags: "docs, testing"\n'
                "---\n"
                "# Example\n",
                encoding="utf-8",
            )

            metadata = VALIDATOR.parse_frontmatter(skill)

        self.assertEqual(metadata["name"], "example")
        self.assertIs(metadata["disable-model-invocation"], True)
        self.assertEqual(metadata["metadata"], {
            "version": "1.0.0",
            "last_updated": "2026-12-13",
            "tags": "docs, testing",
        })
        self.assertEqual(VALIDATOR.validate_frontmatter_fields("example", metadata), [])

    def test_accepts_name_description_and_compatibility_at_spec_limits(self) -> None:
        name = "a" * 64
        metadata = {
            "name": name,
            "description": "d" * 1024,
            "compatibility": "c" * 500,
            "metadata": {"version": "1", "last_updated": "2026-12-13", "tags": "one"},
        }

        self.assertEqual(VALIDATOR.validate_frontmatter_fields(name, metadata), [])

    def test_rejects_spec_overflows_and_non_string_metadata(self) -> None:
        name = "a" * 65
        metadata = {
            "name": name,
            "description": "d" * 1025,
            "compatibility": "c" * 501,
            "version": "1.0.0",
            "last_updated": "2026-12-13",
            "tags": ["one"],
            "metadata": {"version": "1", "last_updated": "not-a-date", "tags": ["one"]},
        }

        issues = " ".join(VALIDATOR.validate_frontmatter_fields(name, metadata))

        self.assertIn("1-64", issues)
        self.assertIn("1-1024", issues)
        self.assertIn("500 characters", issues)
        self.assertIn("unsupported top-level frontmatter keys", issues)
        self.assertIn("metadata values must all be strings", issues)
        self.assertIn("YYYY-MM-DD", issues)

    def test_rejects_old_top_level_catalog_fields(self) -> None:
        metadata = {
            "name": "example",
            "description": "Use for an example.",
            "version": "1.0.0",
            "last_updated": "2026-12-13",
            "tags": "docs",
            "metadata": {"version": "1.0.0", "last_updated": "2026-12-13", "tags": "docs"},
        }

        issues = VALIDATOR.validate_frontmatter_fields("example", metadata)

        self.assertTrue(any("unsupported top-level" in issue for issue in issues))

    def test_rejects_non_boolean_claude_invocation_extension(self) -> None:
        metadata = {
            "name": "example",
            "description": "Use for an example.",
            "disable-model-invocation": "true",
            "metadata": {"version": "1.0.0", "last_updated": "2026-12-13", "tags": "docs"},
        }

        issues = VALIDATOR.validate_frontmatter_fields("example", metadata)

        self.assertTrue(any("must be a boolean" in issue for issue in issues))


class GitVisibleCatalogScopeTests(unittest.TestCase):
    def test_only_indexed_top_level_skills_are_selected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subprocess.run(["git", "init", "--quiet", str(root)], check=True)
            (root / ".gitignore").write_text("ignored/\n", encoding="utf-8")
            for name in ("tracked", "staged", "untracked", "ignored"):
                skill = root / name / "SKILL.md"
                skill.parent.mkdir()
                skill.write_text("---\nname: x\n---\n", encoding="utf-8")
            subprocess.run(
                ["git", "-C", str(root), "add", ".gitignore", "tracked/SKILL.md", "staged/SKILL.md"],
                check=True,
            )

            selected = VALIDATOR.git_visible_skill_dirs(root)

        self.assertEqual([path.name for path in selected], ["staged", "tracked"])

    def test_source_markdown_scan_ignores_untracked_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subprocess.run(["git", "init", "--quiet", str(root)], check=True)
            (root / "tracked.md").write_text("tracked", encoding="utf-8")
            (root / "untracked.md").write_text("untracked", encoding="utf-8")
            subprocess.run(["git", "-C", str(root), "add", "tracked.md"], check=True)

            selected = VALIDATOR.iter_source_markdown(root)

        self.assertEqual([path.name for path in selected], ["tracked.md"])


if __name__ == "__main__":
    unittest.main()
