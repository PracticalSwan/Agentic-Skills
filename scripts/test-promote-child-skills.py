#!/usr/bin/env python3
"""Regression tests for preserving licensing notices during skill refreshes."""

from __future__ import annotations

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock


PROMOTER_PATH = Path(__file__).with_name("promote-child-skills.py")
SPEC = importlib.util.spec_from_file_location("promote_child_skills", PROMOTER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load promotion module at {PROMOTER_PATH}")
PROMOTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROMOTER)


class LicensePreservationTests(unittest.TestCase):
    def test_identical_existing_destination_is_a_safe_noop(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            destination = root / "destination"
            (source / "references").mkdir(parents=True)
            (destination / "references").mkdir(parents=True)
            files = {
                Path("SKILL.md"): b"---\nname: example\n---\nSame skill.\n",
                Path("references") / "guide.md": b"Same supporting file.\n",
            }
            for relative, content in files.items():
                (source / relative).write_bytes(content)
                (destination / relative).write_bytes(content)

            self.assertEqual(
                PROMOTER.replace_skill(source, destination, preserve_skill=False),
                "unchanged",
            )
            actual = {
                path.relative_to(destination).as_posix(): path.read_bytes()
                for path in destination.rglob("*")
                if path.is_file()
            }
            expected = {
                relative.as_posix(): content for relative, content in files.items()
            }
            self.assertEqual(actual, expected)

    def test_preserves_existing_license_and_notice_missing_upstream(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            destination = root / "destination"
            source.mkdir()
            destination.mkdir()
            (source / "SKILL.md").write_text("---\nname: example\n---\nCurrent skill.\n", encoding="utf-8")
            (destination / "SKILL.md").write_text("Old skill.\n", encoding="utf-8")
            (destination / "CHANGELOG.md").write_text("## Existing\n", encoding="utf-8")
            (destination / "LICENSE-APACHE-2.0.txt").write_text("Third-party license.\n", encoding="utf-8")
            (destination / "NOTICE.txt").write_text("Third-party notice.\n", encoding="utf-8")

            self.assertEqual(PROMOTER.replace_skill(source, destination, preserve_skill=False, force=True), "refreshed")

            self.assertEqual((destination / "LICENSE-APACHE-2.0.txt").read_text(encoding="utf-8"), "Third-party license.\n")
            self.assertEqual((destination / "NOTICE.txt").read_text(encoding="utf-8"), "Third-party notice.\n")
            self.assertEqual((destination / "CHANGELOG.md").read_text(encoding="utf-8"), "## Existing\n")
            self.assertIn("Current skill.", (destination / "SKILL.md").read_text(encoding="utf-8"))

    def test_prefers_current_upstream_license_when_present(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            destination = root / "destination"
            source.mkdir()
            destination.mkdir()
            (source / "SKILL.md").write_text("---\nname: example\n---\nCurrent skill.\n", encoding="utf-8")
            (source / "LICENSE.txt").write_text("Current upstream license.\n", encoding="utf-8")
            (destination / "SKILL.md").write_text("Old skill.\n", encoding="utf-8")
            (destination / "LICENSE-APACHE-2.0.txt").write_text("Stale license.\n", encoding="utf-8")

            PROMOTER.replace_skill(source, destination, preserve_skill=False, force=True)

            self.assertEqual((destination / "LICENSE.txt").read_text(encoding="utf-8"), "Current upstream license.\n")
            self.assertFalse((destination / "LICENSE-APACHE-2.0.txt").exists())

    def test_existing_destination_is_preserved_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            destination = root / "destination"
            source.mkdir()
            destination.mkdir()
            (source / "SKILL.md").write_text("---\nname: example\n---\nNew skill.\n", encoding="utf-8")
            (destination / "SKILL.md").write_text("User-owned content.\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "pass --force"):
                PROMOTER.replace_skill(source, destination, preserve_skill=False)

            self.assertEqual((destination / "SKILL.md").read_text(encoding="utf-8"), "User-owned content.\n")

    def test_skill_refresh_rejects_source_tree_with_linked_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            destination = root / "destination"
            imported_destination = root / "new-destination"
            source.mkdir()
            destination.mkdir()
            (source / "SKILL.md").write_text("---\nname: example\n---\nCurrent skill.\n", encoding="utf-8")
            external = root / "outside.txt"
            external.write_text("External content.\n", encoding="utf-8")
            try:
                (source / "linked.txt").symlink_to(external)
            except (OSError, NotImplementedError) as error:
                self.skipTest(f"File symlinks are unavailable in this environment: {error}")
            (destination / "SKILL.md").write_text("User content.\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "linked path"):
                PROMOTER.replace_skill(source, destination, preserve_skill=False, force=True)
            with self.assertRaisesRegex(ValueError, "linked path"):
                PROMOTER.replace_skill(source, imported_destination, preserve_skill=False)

            self.assertEqual((destination / "SKILL.md").read_text(encoding="utf-8"), "User content.\n")
            self.assertFalse(imported_destination.exists())
            self.assertEqual(external.read_text(encoding="utf-8"), "External content.\n")

    def test_skill_refresh_rejects_reported_reparse_point_without_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            destination = root / "destination"
            source.mkdir()
            destination.mkdir()
            (source / "SKILL.md").write_text("---\nname: example\n---\nCurrent skill.\n", encoding="utf-8")
            linked_path = source / "linked.txt"
            linked_path.write_text("External target placeholder.\n", encoding="utf-8")
            (destination / "SKILL.md").write_text("User content.\n", encoding="utf-8")
            original_check = PROMOTER._is_reparse_point

            def report_link(path: Path) -> bool:
                return path == linked_path or original_check(path)

            with mock.patch.object(PROMOTER, "_is_reparse_point", report_link):
                with self.assertRaisesRegex(ValueError, "linked path"):
                    PROMOTER.replace_skill(source, destination, preserve_skill=False, force=True)

            self.assertEqual((destination / "SKILL.md").read_text(encoding="utf-8"), "User content.\n")
            self.assertEqual(linked_path.read_text(encoding="utf-8"), "External target placeholder.\n")

    def test_support_map_rejects_empty_and_skill_root_destinations(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.txt"
            destination = root / "skill"
            source.write_text("Support.\n", encoding="utf-8")
            destination.mkdir()
            (destination / "SKILL.md").write_text("---\nname: skill\n---\n", encoding="utf-8")
            marker = destination / "keep.txt"
            marker.write_text("Keep.\n", encoding="utf-8")

            for relative_path in ("", "."):
                with self.subTest(relative_path=relative_path):
                    with self.assertRaisesRegex(ValueError, "inside a skill folder"):
                        PROMOTER.replace_support_path(source, destination, relative_path, force=True)
                    self.assertEqual(marker.read_text(encoding="utf-8"), "Keep.\n")
                    self.assertEqual((destination / "SKILL.md").read_text(encoding="utf-8"), "---\nname: skill\n---\n")

    def test_support_refresh_rejects_source_nested_in_replaced_destination(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            destination = root / "skill"
            source = destination / "support" / "source"
            source.mkdir(parents=True)
            (destination / "SKILL.md").write_text("---\nname: skill\n---\n", encoding="utf-8")
            (source / "guide.md").write_text("Keep source.\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "overlap"):
                PROMOTER.replace_support_path(source, destination, "support", force=True)

            self.assertEqual((source / "guide.md").read_text(encoding="utf-8"), "Keep source.\n")
            self.assertTrue((destination / "SKILL.md").is_file())


class InPlaceRefreshTests(unittest.TestCase):
    def test_normalize_refuses_paths_outside_the_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo = root / "catalog"
            external = root / "outside"
            repo.mkdir()
            external.mkdir()
            skill = external / "SKILL.md"
            original = b"${SUPERPOWERS_SKILLS_ROOT}\n"
            skill.write_bytes(original)
            for name in ("../outside", str(external)):
                with self.subTest(name=name):
                    with self.assertRaisesRegex(ValueError, "Invalid destination skill name"):
                        PROMOTER.normalize_flattened_references(repo, {name})
                    self.assertEqual(skill.read_bytes(), original)

    def test_normalize_rejects_link_before_any_rewrites(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            skill = repo / "example"
            skill.mkdir()
            original = b"${SUPERPOWERS_SKILLS_ROOT}\n"
            core = skill / "SKILL.md"
            link = skill / "support.md"
            core.write_bytes(original)
            link.write_bytes(original)
            check_reparse = PROMOTER._is_reparse_point
            with mock.patch.object(
                PROMOTER, "_is_reparse_point", side_effect=lambda path: path == link or check_reparse(path)
            ):
                with self.assertRaisesRegex(ValueError, "linked path"):
                    PROMOTER.normalize_flattened_references(repo, {"example"})
            self.assertEqual(core.read_bytes(), original)
            self.assertEqual(link.read_bytes(), original)

    def test_in_place_paths_reject_a_hard_link_and_preserve_its_alias(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            skill = root / "example"
            skill.mkdir()
            source = root / "upstream.md"
            external = root / "outside.md"
            destination = skill / "SKILL.md"
            original = b"---\nname: example\n---\n${SUPERPOWERS_SKILLS_ROOT}\n## Keep\nKeep.\n"
            external.write_bytes(original)
            source.write_bytes(b"---\nname: upstream\n---\nNew body.\n")
            try:
                os.link(external, destination)
            except OSError as error:
                self.skipTest(f"Hard links are unavailable: {error}")
            try:
                with self.assertRaisesRegex(ValueError, "multiple hard links"):
                    PROMOTER.refresh_core(source, destination, "## Keep")
                with self.assertRaisesRegex(ValueError, "multiple hard links"):
                    PROMOTER.normalize_flattened_references(root, {"example"})
                self.assertEqual(external.read_bytes(), original)
            finally:
                destination.unlink()


class DiscoveryTests(unittest.TestCase):
    def test_hidden_host_managed_skills_are_not_discovered(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            user_skill = root / "my-skill"
            system_skill = root / ".system" / "skill-creator"
            user_skill.mkdir()
            system_skill.mkdir(parents=True)
            (user_skill / "SKILL.md").write_text("---\nname: my-skill\n---\n", encoding="utf-8")
            (system_skill / "SKILL.md").write_text("---\nname: skill-creator\n---\n", encoding="utf-8")

            found = PROMOTER.discover_skills(root)

        self.assertEqual([(name, path.name) for path, name in found], [("my-skill", "my-skill")])


if __name__ == "__main__":
    unittest.main()
