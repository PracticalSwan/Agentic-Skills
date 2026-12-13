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


IMPORTER = load_module("import_stitch_skills", "import-stitch-skills.py")
VALIDATOR = load_module("validate_skills_for_stitch_import", "validate-skills.py")


class StitchImporterTests(unittest.TestCase):
    def parse(self, text: str, name: str) -> dict[str, object]:
        with tempfile.TemporaryDirectory() as temporary:
            skill_dir = Path(temporary) / name
            skill_dir.mkdir()
            skill_path = skill_dir / "SKILL.md"
            skill_path.write_text(text, encoding="utf-8")
            return VALIDATOR.parse_frontmatter(skill_path)

    def test_generated_skill_uses_standard_frontmatter(self) -> None:
        skill = IMPORTER.SKILLS[0]
        parsed = self.parse(IMPORTER.render_skill(skill), skill["dest"])
        self.assertTrue(set(parsed).issubset(VALIDATOR.ALLOWED_FRONTMATTER_KEYS))
        self.assertEqual(set(parsed), {"name", "description", "license", "metadata"})
        self.assertEqual(parsed["metadata"]["version"], "2.1")
        self.assertEqual(parsed["metadata"]["last_updated"], IMPORTER.DATE)
        self.assertEqual(parsed["metadata"]["tags"], "[" + ", ".join(skill["tags"]) + "]")

    def test_router_frontmatter_quotes_description_and_uses_metadata(self) -> None:
        router = IMPORTER.render_router()
        parsed = self.parse(router, "stitch-design")
        self.assertTrue(set(parsed).issubset(VALIDATOR.ALLOWED_FRONTMATTER_KEYS))
        self.assertEqual(parsed["metadata"]["version"], "2.1")
        self.assertEqual(parsed["metadata"]["last_updated"], IMPORTER.DATE)
        self.assertEqual(parsed["metadata"]["tags"], "[stitch, design, frontend, ui, mcp]")
        self.assertIn("## Stitch MCP Tool Availability", router)
        self.assertNotIn("MCP_VERIFIED_DATE", router)


if __name__ == "__main__":
    unittest.main()
