#!/usr/bin/env python3
"""Edge tests for skill-creator helpers. Pass a new, empty fixture directory."""

from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from generate_openai_yaml import read_frontmatter_name, write_openai_yaml
from init_skill import init_skill
from quick_validate import validate_skill


class SkillToolTests(unittest.TestCase):
    fixture_root: Path

    @classmethod
    def set_fixture_root(cls, root: Path) -> None:
        cls.fixture_root = root

    def make_skill(self, case: str, content: str | None = None) -> Path:
        skill_dir = self.fixture_root / case
        skill_dir.mkdir(parents=True, exist_ok=False)
        if content is not None:
            with (skill_dir / "SKILL.md").open(
                "w", encoding="utf-8", newline=""
            ) as skill_file:
                skill_file.write(content)
        return skill_dir

    @staticmethod
    def valid_content(name: str, body: str = "Useful instructions.\n") -> str:
        return (
            "---\n"
            f"name: {name}\n"
            "description: Use this skill for a relevant task.\n"
            "metadata:\n"
            '  version: "1.0.0"\n'
            '  last_updated: "2026-12-13"\n'
            '  tags: "topic, workflow"\n'
            "---\n"
            + body
        )

    def test_valid_lf_and_crlf_with_bom(self) -> None:
        content = self.valid_content("valid-skill").replace("\n", "\r\n")
        skill_dir = self.make_skill("valid-skill", "\ufeff" + content)
        self.assertEqual((True, "Skill is valid"), validate_skill(skill_dir))
        self.assertEqual("valid-skill", read_frontmatter_name(skill_dir))

    def test_missing_skill_file(self) -> None:
        self.assertEqual((False, "SKILL.md not found"), validate_skill(self.make_skill("missing-file")))

    def test_malformed_yaml_and_non_mapping_frontmatter_fail(self) -> None:
        malformed = self.make_skill("malformed", "---\nname: [\n---\nBody\n")
        scalar = self.make_skill("scalar", "---\njust-a-scalar\n---\nBody\n")
        self.assertFalse(validate_skill(malformed)[0])
        self.assertEqual((False, "Frontmatter must be a YAML mapping"), validate_skill(scalar))

    def test_unknown_top_level_fields_are_rejected(self) -> None:
        content = self.valid_content("unknown-field").replace(
            'metadata:\n', 'version: "1.0.0"\nmetadata:\n'
        )
        self.assertFalse(validate_skill(self.make_skill("unknown-field", content))[0])

    def test_metadata_values_must_be_strings(self) -> None:
        content = self.valid_content("bad-metadata").replace(
            '  version: "1.0.0"', "  version: 1"
        )
        self.assertEqual(
            (False, "Metadata must contain only string keys and string values"),
            validate_skill(self.make_skill("bad-metadata", content)),
        )

    def test_name_rules_and_folder_match(self) -> None:
        bad_name = self.make_skill("bad--name", self.valid_content("bad--name"))
        wrong_folder = self.make_skill("different-folder", self.valid_content("valid-name"))
        self.assertFalse(validate_skill(bad_name)[0])
        self.assertEqual(
            (False, "Name 'valid-name' must match folder 'different-folder'"),
            validate_skill(wrong_folder),
        )

    def test_required_description_and_limits(self) -> None:
        missing = self.valid_content("missing-description").replace(
            "description: Use this skill for a relevant task.\n", ""
        )
        too_long = self.valid_content("long-description").replace(
            "Use this skill for a relevant task.", "x" * 1025
        )
        too_long_compat = self.valid_content("long-compat").replace(
            'metadata:\n', 'compatibility: "' + ("x" * 501) + '"\nmetadata:\n'
        )
        self.assertFalse(validate_skill(self.make_skill("missing-description", missing))[0])
        self.assertEqual(
            (False, "Description exceeds 1024 characters"),
            validate_skill(self.make_skill("long-description", too_long)),
        )
        self.assertEqual(
            (False, "Compatibility must be 1-500 characters"),
            validate_skill(self.make_skill("long-compat", too_long_compat)),
        )

    def test_todo_is_rejected_outside_code_fences_only(self) -> None:
        todo = self.make_skill("todo", self.valid_content("todo", "[TODO: finish this]\n"))
        example = self.make_skill(
            "example",
            self.valid_content("example", "```text\n[TODO: literal example]\n```\n"),
        )
        self.assertEqual(
            (False, "Skill instructions contain an unfinished TODO placeholder"),
            validate_skill(todo),
        )
        self.assertTrue(validate_skill(example)[0])

    def test_generator_reads_bom_crlf_and_writes_valid_yaml(self) -> None:
        content = "\ufeff" + self.valid_content("yaml-skill").replace("\n", "\r\n")
        skill_dir = self.make_skill("yaml-skill", content)
        self.assertEqual("yaml-skill", read_frontmatter_name(skill_dir))
        result = write_openai_yaml(
            skill_dir,
            "yaml-skill",
            ["short_description=Create and validate reusable agent skills"],
        )
        self.assertIsNotNone(result)
        self.assertTrue((skill_dir / "agents" / "openai.yaml").is_file())

    def test_initializer_generates_catalog_metadata_and_utf8_files(self) -> None:
        result = init_skill("scaffold-skill", self.fixture_root, [], False, [])
        self.assertIsNotNone(result)
        skill_dir = self.fixture_root / "scaffold-skill"
        text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn('last_updated: "' + date.today().isoformat() + '"', text)
        self.assertTrue((skill_dir / "agents" / "openai.yaml").is_file())
        self.assertFalse(validate_skill(skill_dir)[0], "unfinished scaffold should remain visibly incomplete")

    def test_initializer_does_not_overwrite_existing_skill(self) -> None:
        skill_dir = self.fixture_root / "existing-skill"
        skill_dir.mkdir()
        sentinel = skill_dir / "user-file.txt"
        sentinel.write_text("preserve", encoding="utf-8")
        self.assertIsNone(init_skill("existing-skill", self.fixture_root, [], False, []))
        self.assertEqual("preserve", sentinel.read_text(encoding="utf-8"))

    def test_initializer_rejects_bad_ui_metadata_before_creating_files(self) -> None:
        result = init_skill(
            "invalid-ui-skill",
            self.fixture_root,
            [],
            False,
            ["short_description=too short"],
        )
        self.assertIsNone(result)
        self.assertFalse((self.fixture_root / "invalid-ui-skill").exists())


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python test_skill_tools.py <new-empty-fixture-directory>")
        return 2

    root = Path(sys.argv[1]).resolve()
    if not root.is_dir() or any(root.iterdir()):
        print("Fixture path must be an existing empty directory")
        return 2

    SkillToolTests.set_fixture_root(root)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SkillToolTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
