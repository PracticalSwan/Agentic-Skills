from __future__ import annotations

import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SCRIPT_PATH = Path(__file__).with_name("build-skill-catalog.py")
SPEC = importlib.util.spec_from_file_location("build_skill_catalog", SCRIPT_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load {SCRIPT_PATH}")
catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(catalog)


class BuildSkillCatalogTests(unittest.TestCase):
    def test_index_includes_only_staged_top_level_skills(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ("alpha-skill", "parent/nested", "personal-overlay"):
                (root / name).mkdir(parents=True)
            (root / "alpha-skill" / "SKILL.md").write_text(
                '---\nname: alpha-skill\ndescription: "An indexed skill."\n---\n',
                encoding="utf-8",
            )
            (root / "parent" / "nested" / "SKILL.md").write_text(
                '---\nname: nested\ndescription: "Not top-level."\n---\n',
                encoding="utf-8",
            )
            (root / "personal-overlay" / "SKILL.md").write_text(
                '---\nname: personal-overlay\ndescription: "Unstaged local work."\n---\n',
                encoding="utf-8",
            )
            subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
            subprocess.run(
                ["git", "-C", str(root), "add", "alpha-skill/SKILL.md", "parent/nested/SKILL.md"],
                check=True,
                capture_output=True,
            )

            with mock.patch.object(catalog, "ROOT", root):
                paths = catalog.git_visible_skill_paths()
                rendered = catalog.render_catalog()

        self.assertEqual(list(paths), ["alpha-skill"])
        self.assertIn("1 skills", rendered)
        self.assertIn("alpha-skill", rendered)
        self.assertNotIn("personal-overlay", rendered)
        self.assertNotIn("nested", rendered)


if __name__ == "__main__":
    unittest.main()
