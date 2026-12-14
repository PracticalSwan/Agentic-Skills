from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock


SCRIPT_PATH = Path(__file__).with_name("modernize-skills.py")
SPEC = importlib.util.spec_from_file_location("modernize_skills", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
modernize = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(modernize)


class ModernizeSkillsTests(unittest.TestCase):
    def test_optional_frontmatter_fields_keep_yaml_structure(self) -> None:
        source = '''---
name: example-skill
version: "1.4"
last_updated: 2026-01-02
tags: [example]
description: "Work with examples."
license: MIT
compatibility: Claude Code, Codex
allowed-tools: Read, Grep, Bash
argument-hint: <query>
disable-model-invocation: true
user-invocable: false
metadata:
  author: Example Author
  source: upstream
hooks:
  PreToolUse:
    - matcher: Bash
      command: check-command
future-extension: beta
---
'''
        metadata, body = modernize.parse_frontmatter(source + "\n# Example\n")
        rendered = modernize.render_frontmatter("example-skill", metadata, "2026-12-13")
        reparsed, _ = modernize.parse_frontmatter(rendered + body)

        for field in (
            "license",
            "compatibility",
            "allowed-tools",
            "argument-hint",
            "disable-model-invocation",
            "user-invocable",
            "hooks",
        ):
            self.assertEqual(reparsed[field], metadata[field], field)
        nested_metadata = modernize._parse_string_metadata(reparsed["metadata"])
        self.assertEqual(nested_metadata["author"], "Example Author")
        self.assertEqual(nested_metadata["source"], "upstream")
        self.assertEqual(nested_metadata["future-extension"], "beta")
        self.assertEqual(nested_metadata["version"], modernize.CATALOG_VERSION)
        self.assertEqual(nested_metadata["last_updated"], "2026-12-13")
        self.assertEqual(nested_metadata["tags"], "[example]")
        self.assertNotRegex(rendered, r"(?m)^(?:version|last_updated|tags):")
        self.assertIn("description: \"Work with examples.\"", rendered)

    def test_invalid_inline_metadata_fails_closed(self) -> None:
        with self.assertRaisesRegex(ValueError, "YAML block map or JSON string map"):
            modernize._parse_string_metadata("{author: Example}")

    def test_folded_description_is_decoded_before_serializing(self) -> None:
        source = """---
name: example-skill
description: >-
  Read a long description
  without losing its words.
tags: [example]
---
"""
        metadata, _ = modernize.parse_frontmatter(source)
        rendered = modernize.render_frontmatter("example-skill", metadata, "2026-12-13")
        self.assertIn(
            'description: "Read a long description without losing its words."',
            rendered,
        )

    def test_default_discovery_uses_only_top_level_tracked_skills(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tracked = root / "tracked-skill"
            untracked = root / "local-overlay"
            tracked.mkdir()
            untracked.mkdir()
            (tracked / "SKILL.md").write_text("tracked", encoding="utf-8")
            (untracked / "SKILL.md").write_text("preserve me", encoding="utf-8")
            subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
            subprocess.run(
                ["git", "-C", str(root), "add", "tracked-skill/SKILL.md"],
                check=True,
                capture_output=True,
            )

            self.assertEqual(
                modernize.discover_tracked_skill_dirs(root),
                [tracked],
            )
            self.assertEqual((untracked / "SKILL.md").read_text(encoding="utf-8"), "preserve me")

    def test_discovery_fails_closed_when_git_cannot_list(self) -> None:
        failed = subprocess.CompletedProcess(
            args=["git"], returncode=128, stdout=b"", stderr=b"not a repository"
        )
        with mock.patch.object(modernize.subprocess, "run", return_value=failed):
            with self.assertRaisesRegex(RuntimeError, "not a repository"):
                modernize.discover_tracked_skill_dirs(Path("unavailable"))

    def test_changelog_is_not_created_for_metadata_date_only_run(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            skill_dir = Path(temporary) / "sample"
            skill_dir.mkdir()
            modernize.normalize_changelog(skill_dir, set(), "2026-12-13", changed=False)
            self.assertFalse((skill_dir / "CHANGELOG.md").exists())

    def test_changelog_describes_only_normalization(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            skill_dir = Path(temporary) / "sample"
            skill_dir.mkdir()
            (skill_dir / "SKILL.md").write_text("---\nname: sample\ndescription: Example.\n---\n", encoding="utf-8")
            modernize.normalize_changelog(skill_dir, set(), "2026-12-13", changed=True)
            changelog = (skill_dir / "CHANGELOG.md").read_text(encoding="utf-8")
            self.assertIn("Catalog Normalization", changelog)
            self.assertIn("Normalized catalog metadata", changelog)
            self.assertNotIn("Source Sync", changelog)
            self.assertNotIn("### Fixed", changelog)

    def test_main_uses_current_default_date_and_tracked_scope(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "scripts").mkdir()
            (root / "scripts" / "skill-registry.json").write_text("{}", encoding="utf-8")
            for name in ("tracked-skill", "local-overlay"):
                skill_dir = root / name
                skill_dir.mkdir()
                (skill_dir / "SKILL.md").write_text(
                    f'''---\nname: {name}\ndescription: "A useful workflow."\ntags: [{name}]\n---\n\n# {name}\n\n## Task\n\nDo the task.\n''',
                    encoding="utf-8",
                )
            subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
            subprocess.run(
                ["git", "-C", str(root), "add", "tracked-skill/SKILL.md", "scripts/skill-registry.json"],
                check=True,
                capture_output=True,
            )

            prior_argv = sys.argv
            output = io.StringIO()
            try:
                sys.argv = [str(SCRIPT_PATH), "--repo-root", str(root)]
                with contextlib.redirect_stdout(output):
                    self.assertEqual(modernize.main(), 0)
            finally:
                sys.argv = prior_argv

            result = json.loads(output.getvalue())
            self.assertEqual(result["updated_skills"], ["tracked-skill"])
            tracked_text = (root / "tracked-skill" / "SKILL.md").read_text(encoding="utf-8")
            overlay_text = (root / "local-overlay" / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(f'last_updated: "{date.today().isoformat()}"', tracked_text)
            self.assertIn("description: \"A useful workflow.\"", overlay_text)
            self.assertNotIn("Cross-Client Portability", overlay_text)

    def test_main_accepts_explicit_date_and_skill_list_outside_git(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "scripts").mkdir()
            (root / "scripts" / "skill-registry.json").write_text("{}", encoding="utf-8")
            skill_dir = root / "explicit-skill"
            skill_dir.mkdir()
            (skill_dir / "SKILL.md").write_text(
                '---\nname: explicit-skill\ndescription: "A useful workflow."\ntags: [explicit]\n---\n\n# Explicit\n\n## Task\n\nDo it.\n',
                encoding="utf-8",
            )

            prior_argv = sys.argv
            try:
                sys.argv = [
                    str(SCRIPT_PATH),
                    "--repo-root",
                    str(root),
                    "--skills",
                    "explicit-skill",
                    "--date",
                    "2027-01-02",
                ]
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(modernize.main(), 0)
            finally:
                sys.argv = prior_argv

            text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn('last_updated: "2027-01-02"', text)

    def test_catalog_layout_migration_ignores_date_only_change(self) -> None:
        previous = {
            "name": "example-skill",
            "version": json.dumps(modernize.CATALOG_VERSION),
            "last_updated": "2026-12-12",
            "tags": "[example]",
            "description": '"A useful workflow."',
        }
        updated = modernize.render_frontmatter("example-skill", previous, "2026-12-13")
        current, _ = modernize.parse_frontmatter(updated)
        self.assertEqual(
            modernize.comparable_frontmatter(previous),
            modernize.comparable_frontmatter(current),
        )

    def test_preserves_string_tags_in_standard_metadata(self) -> None:
        metadata = {
            "name": "example-skill",
            "description": '"A useful workflow."',
            "metadata": "  tags: " + json.dumps("planning, review") + "\n  author: \"Example\"",
        }
        rendered = modernize.render_frontmatter("example-skill", metadata, "2026-12-13")
        parsed, _ = modernize.parse_frontmatter(rendered)
        normalized = modernize._parse_string_metadata(parsed["metadata"])
        self.assertEqual(normalized["tags"], "planning, review")

    def test_related_section_does_not_depend_on_catalog_relative_path(self) -> None:
        section = modernize.render_related("example-skill")
        self.assertIn("active client's installed skill list", section)
        self.assertNotIn("../docs/SKILL_CATALOG.md", section)

    def test_main_rejects_invalid_date_before_mutating_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "scripts").mkdir()
            (root / "scripts" / "skill-registry.json").write_text("{}", encoding="utf-8")
            original = "---\nname: explicit-skill\ndescription: \"A useful workflow.\"\n---\n"
            skill_dir = root / "explicit-skill"
            skill_dir.mkdir()
            (skill_dir / "SKILL.md").write_text(original, encoding="utf-8")

            prior_argv = sys.argv
            try:
                sys.argv = [
                    str(SCRIPT_PATH),
                    "--repo-root",
                    str(root),
                    "--skills",
                    "explicit-skill",
                    "--date",
                    "2026-02-30",
                ]
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as raised:
                        modernize.main()
            finally:
                sys.argv = prior_argv

            self.assertEqual(raised.exception.code, 2)
            self.assertEqual((skill_dir / "SKILL.md").read_text(encoding="utf-8"), original)

    def test_preflight_failure_leaves_every_skill_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "scripts").mkdir()
            (root / "scripts" / "skill-registry.json").write_text("{}", encoding="utf-8")
            valid = root / "a-valid"
            invalid = root / "z-invalid"
            valid.mkdir()
            invalid.mkdir()
            valid_text = (
                '---\nname: a-valid\ndescription: "A useful workflow."\n---\n'
                "\n# A valid\n\n## Task\n\nDo it.\n"
            )
            invalid_text = (
                '---\nname: z-invalid\ndescription: "A useful workflow."\n'
                "unsupported-field:\n  nested: value\n---\n"
            )
            (valid / "SKILL.md").write_text(valid_text, encoding="utf-8")
            (invalid / "SKILL.md").write_text(invalid_text, encoding="utf-8")

            prior_argv = sys.argv
            try:
                sys.argv = [
                    str(SCRIPT_PATH),
                    "--repo-root",
                    str(root),
                    "--skills",
                    "a-valid",
                    "z-invalid",
                    "--date",
                    "2026-12-13",
                ]
                with contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaisesRegex(ValueError, "Unsupported nested top-level field"):
                        modernize.main()
            finally:
                sys.argv = prior_argv

            self.assertEqual((valid / "SKILL.md").read_text(encoding="utf-8"), valid_text)
            self.assertFalse((valid / "CHANGELOG.md").exists())

    def test_check_mode_reports_needed_changes_without_writing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "scripts").mkdir()
            (root / "scripts" / "skill-registry.json").write_text("{}", encoding="utf-8")
            skill_dir = root / "example-skill"
            skill_dir.mkdir()
            original = (
                '---\nname: example-skill\ndescription: "A useful workflow."\n---\n'
                "\n# Example\n\n## Task\n\nDo it.\n"
            )
            (skill_dir / "SKILL.md").write_text(original, encoding="utf-8")

            prior_argv = sys.argv
            output = io.StringIO()
            try:
                sys.argv = [
                    str(SCRIPT_PATH),
                    "--repo-root",
                    str(root),
                    "--skills",
                    "example-skill",
                    "--date",
                    "2026-12-13",
                    "--check",
                ]
                with contextlib.redirect_stdout(output):
                    self.assertEqual(modernize.main(), 1)
            finally:
                sys.argv = prior_argv

            result = json.loads(output.getvalue())
            self.assertEqual(result["status"], "needs-normalization")
            self.assertEqual(result["skills"], ["example-skill"])
            self.assertEqual((skill_dir / "SKILL.md").read_text(encoding="utf-8"), original)
            self.assertFalse((skill_dir / "CHANGELOG.md").exists())

    def test_writable_skill_files_reject_hard_links(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repository = Path(temporary)
            skill = repository / "example"
            skill.mkdir()
            (skill / "SKILL.md").write_bytes(b"Skill content.\n")
            for filename in ("SKILL.md", "CHANGELOG.md"):
                with self.subTest(filename=filename):
                    alias = repository / "keep.md"
                    alias.write_bytes(b"User data.\n")
                    path = skill / filename
                    if path.exists():
                        path.unlink()
                    try:
                        os.link(alias, path)
                    except OSError as error:
                        self.skipTest(f"Hard links are unavailable: {error}")
                    try:
                        with self.assertRaisesRegex(RuntimeError, "multiple hard links"):
                            modernize._assert_safe_skill_path(repository, skill)
                        self.assertEqual(alias.read_bytes(), b"User data.\n")
                    finally:
                        path.unlink()
                    path.write_bytes(b"Skill content.\n")

    def test_main_rejects_existing_and_dangling_changelog_symlinks(self) -> None:
        for existing_target in (False, True):
            with self.subTest(existing_target=existing_target), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                repo = root / "repo"
                skill_dir = repo / "example-skill"
                (repo / "scripts").mkdir(parents=True)
                skill_dir.mkdir()
                (repo / "scripts" / "skill-registry.json").write_text("{}", encoding="utf-8")
                (skill_dir / "SKILL.md").write_text(
                    '---\nname: example-skill\ndescription: "A useful workflow."\n---\n\n# Example\n\n## Task\n\nDo it.\n',
                    encoding="utf-8",
                )
                external = root / "outside-changelog.md"
                if existing_target:
                    external.write_text("Keep these bytes unchanged.\n", encoding="utf-8")
                changelog = skill_dir / "CHANGELOG.md"
                try:
                    changelog.symlink_to(external)
                except (OSError, NotImplementedError) as error:
                    self.skipTest(f"File symlinks are unavailable in this environment: {error}")

                prior_argv = sys.argv
                try:
                    sys.argv = [
                        str(SCRIPT_PATH),
                        "--repo-root",
                        str(repo),
                        "--skills",
                        "example-skill",
                        "--date",
                        "2026-12-13",
                    ]
                    with contextlib.redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit) as raised:
                            modernize.main()
                finally:
                    sys.argv = prior_argv

                self.assertEqual(raised.exception.code, 2)
                if existing_target:
                    self.assertEqual(external.read_text(encoding="utf-8"), "Keep these bytes unchanged.\n")
                else:
                    self.assertFalse(external.exists(), "A dangling link target must not be created")

    def test_main_rejects_changelog_reported_as_reparse_point(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo = root / "repo"
            skill_dir = repo / "example-skill"
            (repo / "scripts").mkdir(parents=True)
            skill_dir.mkdir()
            (repo / "scripts" / "skill-registry.json").write_text("{}", encoding="utf-8")
            (skill_dir / "SKILL.md").write_text(
                '---\nname: example-skill\ndescription: "A useful workflow."\n---\n\n# Example\n\n## Task\n\nDo it.\n',
                encoding="utf-8",
            )
            external = root / "outside-changelog.md"
            external.write_text("Keep these bytes unchanged.\n", encoding="utf-8")
            changelog = skill_dir / "CHANGELOG.md"
            original_is_symlink = modernize.Path.is_symlink

            def report_changelog_link(path: Path) -> bool:
                return path == changelog or original_is_symlink(path)

            prior_argv = sys.argv
            try:
                sys.argv = [
                    str(SCRIPT_PATH),
                    "--repo-root",
                    str(repo),
                    "--skills",
                    "example-skill",
                    "--date",
                    "2026-12-13",
                ]
                with mock.patch.object(modernize.Path, "is_symlink", report_changelog_link):
                    with contextlib.redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit) as raised:
                            modernize.main()
            finally:
                sys.argv = prior_argv

            self.assertEqual(raised.exception.code, 2)
            self.assertFalse(changelog.exists())
            self.assertEqual(external.read_text(encoding="utf-8"), "Keep these bytes unchanged.\n")


if __name__ == "__main__":
    unittest.main()
