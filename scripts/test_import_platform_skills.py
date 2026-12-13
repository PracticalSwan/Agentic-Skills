#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent


def load_module(module_name: str, filename: str):
    path = SCRIPT_DIR / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


IMPORTER = load_module("import_platform_skills", "import-platform-skills.py")
VALIDATOR = load_module("validate_skills", "validate-skills.py")


class PlatformSkillFrontmatterTests(unittest.TestCase):
    def test_importer_parses_nested_source_metadata(self) -> None:
        source = """---
name: example-skill
description: \"A workflow for a documented task.\"
license: MIT
metadata:
  author: \"Example Team\"
  upstream-version: \"1.2\"
---

# Example
"""

        metadata, body = IMPORTER.parse_frontmatter(source)

        self.assertEqual(metadata["name"], "example-skill")
        self.assertIn('author: "Example Team"', metadata["metadata"])
        self.assertIn("# Example", body)

    def test_rendered_import_uses_standard_keys_and_catalog_metadata(self) -> None:
        source = """---
name: example-skill
description: \"A workflow for a documented task.\"
license: MIT
metadata:
  author: \"Example Team\"
---

# Example
"""
        metadata, _ = IMPORTER.parse_frontmatter(source)
        rendered = IMPORTER.render_frontmatter("example-skill", metadata, "[example, workflow]")

        with tempfile.TemporaryDirectory() as temporary:
            skill_path = Path(temporary) / "SKILL.md"
            skill_path.write_text(rendered, encoding="utf-8")
            parsed = VALIDATOR.parse_frontmatter(skill_path)

        self.assertTrue(set(parsed).issubset(VALIDATOR.ALLOWED_FRONTMATTER_KEYS))
        self.assertEqual(set(parsed), {"name", "description", "license", "metadata"})
        self.assertEqual(parsed["metadata"]["version"], IMPORTER.MODERNIZE.CATALOG_VERSION)
        self.assertEqual(parsed["metadata"]["last_updated"], IMPORTER.IMPORT_DATE)
        self.assertEqual(parsed["metadata"]["tags"], "[example, workflow]")
        self.assertEqual(parsed["metadata"]["author"], "Example Team")
        self.assertEqual(
            VALIDATOR.validate_frontmatter_fields("example-skill", parsed),
            [],
        )

    def test_renderer_rejects_non_folder_safe_names(self) -> None:
        with self.assertRaises(ValueError):
            IMPORTER.render_frontmatter("../outside", {"description": "Example"}, "[example]")


if __name__ == "__main__":
    unittest.main()
