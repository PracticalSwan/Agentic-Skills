"""Exercise the Windows sync entry point with an isolated fixture profile."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("sync-skills.ps1").resolve()
POWERSHELL = shutil.which("powershell.exe")


@unittest.skipUnless(os.name == "nt" and POWERSHELL, "Requires Windows PowerShell")
class SyncTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=os.environ.get("SKILL_SYNC_TEST_SCRATCH"))
        self.addCleanup(temporary.cleanup)
        self.case = Path(temporary.name)
        self.source = self.case / "source"
        self.profile = self.case / "fixture-profile"
        self.codex = self.profile / ".codex" / "skills"
        self.claude = self.profile / ".claude" / "skills"
        self.codex.mkdir(parents=True)
        self.claude.mkdir(parents=True)
        self.source_skill = self.source / "example-skill" / "SKILL.md"
        retired_file_owner = self.source / "openai-docs" / "SKILL.md"
        for path in (self.source_skill, retired_file_owner):
            path.parent.mkdir(parents=True)
            path.write_bytes(b"Fixture skill.\n")
        registry = self.source / "scripts" / "skill-registry.json"
        registry.parent.mkdir()
        registry.write_text(
            json.dumps(
                {
                    "copied_official_superpowers": ["unused-fixture"],
                    "codex_system_managed_skills": ["openai-docs"],
                }
            ),
            encoding="utf-8",
        )
        for arguments in (("init", "--quiet"), ("add", "--", "example-skill", "openai-docs")):
            subprocess.run(["git", *arguments], cwd=self.source, check=True, capture_output=True, timeout=30)

    def sync(self, *extra):
        return subprocess.run(
            [
                POWERSHELL, "-NoProfile", "-File", str(SCRIPT), "-SourceRoot", str(self.source),
                "-SkipShared", *extra,
            ],
            env=dict(os.environ, USERPROFILE=str(self.profile)),
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_codex_only_sync_can_run_without_a_shared_mirror(self):
        first = self.sync("-SkipClaude")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(json.loads(first.stdout)["codex"]["synced_file_count"], 1)
        self.assertEqual((self.codex / "example-skill" / "SKILL.md").read_bytes(), self.source_skill.read_bytes())
        second = self.sync("-SkipClaude")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(json.loads(second.stdout)["codex"]["synced_file_count"], 0)

    def test_wrong_role_is_rejected_before_any_copy(self):
        result = self.sync("-ClaudeRoot", str(self.codex))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Claude sync requires its own global mirror", result.stderr)
        self.assertEqual(list(self.codex.iterdir()), [])
        self.assertEqual(list(self.claude.iterdir()), [])

    def test_hard_link_is_rejected_in_preview_and_real_sync(self):
        external = self.case / "user-data.md"
        external.write_bytes(b"Keep fixture user data.\n")
        target = self.codex / "example-skill" / "SKILL.md"
        target.parent.mkdir()
        try:
            os.link(external, target)
        except OSError as error:
            self.skipTest(f"Could not create fixture hard link: {error}")
        try:
            for extra in (("-WhatIf",), ()):
                with self.subTest(extra=extra):
                    result = self.sync("-SkipClaude", *extra)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("hard-linked mirror file", result.stderr)
                    self.assertEqual(external.read_bytes(), b"Keep fixture user data.\n")
        finally:
            target.unlink()


if __name__ == "__main__":
    unittest.main()
