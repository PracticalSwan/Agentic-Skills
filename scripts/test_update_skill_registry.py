from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "scripts" / "update-skill-registry.py"
SPEC = importlib.util.spec_from_file_location("update_skill_registry", SCRIPT_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load {SCRIPT_PATH}")
updater = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(updater)


def load_registry_sources() -> dict[str, tuple[str, str]]:
    registry = json.loads(
        (ROOT / "scripts" / "skill-registry.json").read_text(encoding="utf-8")
    )
    return {
        name: (source["repo"], source["commit"])
        for name, source in registry["source_commits"].items()
    }


class UpdateSkillRegistryTests(unittest.TestCase):
    def test_tracked_skill_names_excludes_archived_and_root_skill_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            paths = (
                Path("SKILL.md"),
                Path("active-skill") / "SKILL.md",
                Path(".system") / "host-skill" / "SKILL.md",
                Path("archive") / "retired-skills" / "old-skill" / "SKILL.md",
            )
            for relative in paths:
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("---\nname: example\ndescription: Example.\n---\n", encoding="utf-8")

            subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(root), "add", "--all"], check=True, capture_output=True)

            self.assertEqual(updater.tracked_skill_names(root), {"active-skill"})

    def test_generator_source_pins_match_registry(self) -> None:
        self.assertEqual(updater.SOURCE_COMMITS, load_registry_sources())

    def test_reference_index_matches_registry_sources(self) -> None:
        source_text = (ROOT / "REFERENCE_SOURCES.md").read_text(encoding="utf-8")
        source_section = source_text.split("## Tracked Skill Provenance", 1)[0]
        documented = {
            match.group(1): (match.group(2), match.group(3))
            for match in re.finditer(
                r"(?m)^\| `([^`]+)` \| `(https?://[^`]+)` \| `([0-9a-f]+)` \|",
                source_section,
            )
        }
        self.assertEqual(documented, load_registry_sources())

    def test_spreadsheet_skill_uses_canonical_source_url(self) -> None:
        registry = json.loads(
            (ROOT / "scripts" / "skill-registry.json").read_text(encoding="utf-8")
        )
        source = registry["reference_installs"]["spreadsheet-formula-helper"]
        canonical_repo, canonical_commit = updater.SOURCE_COMMITS["awesome_codex_skills"]
        self.assertEqual(source["source_repo"], canonical_repo)
        self.assertEqual(source["source_commit"], canonical_commit)

    def test_frontend_snapshot_documents_deprecated_missing_source(self) -> None:
        registry = json.loads(
            (ROOT / "scripts" / "skill-registry.json").read_text(encoding="utf-8")
        )
        source = registry["reference_installs"]["frontend-design"]
        self.assertEqual(source["status"], "snapshot")
        self.assertIn("deprecated", source["reason"])
        self.assertIn("removed", source["reason"])


if __name__ == "__main__":
    unittest.main()
