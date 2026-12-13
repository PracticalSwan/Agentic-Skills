#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import subprocess
from datetime import date
from pathlib import Path

FRONTMATTER_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n?", re.DOTALL)
ALLOWED_FRONTMATTER_KEYS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
    "disable-model-invocation",
}
REQUIRED_FRONTMATTER_KEYS = {"name", "description"}
REQUIRED_CATALOG_METADATA = {"version", "last_updated", "tags"}
SKIP_SCAN_DIRS = {".git", ".serena"}
SKIP_BYTECODE_DIRS = {".git", ".serena", ".venv", "venv", "env", "__pycache__"}
BAD_TEXT_MARKERS = {
    "\u00e2\u20ac\u201d": "mojibake em dash",
    "\u00e2\u0153\u201c": "mojibake check mark",
    "\ufffd": "replacement character",
}
STALE_REFERENCES = {"../nestjs/SKILL.md": "removed nestjs skill"}
# Keep retired standalone client integrations out of portable skills while
# allowing the currently documented Antigravity managed agent through Gemini API.
REMOVED_CLIENT_RE = re.compile(
    r"\b(?:Gemini\s+CLI|Antigravity\s+(?:CLI|IDE|host(?:\s+integration)?))\b",
    re.IGNORECASE,
)
VALID_SKILL_NAME_RE = re.compile(r"^(?=.{1,64}$)[a-z0-9]+(?:-[a-z0-9]+)*$")
DOWNSTREAM_ROOT_SUFFIXES = (".agents\\skills", ".codex\\skills", ".claude\\skills")
ACTIVE_ROOT_DOCS = [
    "README.md",
    "AGENTS.md",
    "CLAUDE.md",
    "CONTRIBUTING.md",
    "LESSON.md",
    "SECURITY.md",
    "REFERENCE_SOURCES.md",
]


def has_profile_derived_downstream_roots(sync_script: str) -> bool:
    normalized = sync_script.replace("/", "\\")
    profile_binding = re.search(
        r"GetEnvironmentVariable\(\s*['\"]USERPROFILE['\"]",
        normalized,
        re.IGNORECASE,
    ) or "SpecialFolder]::UserProfile" in normalized
    if not profile_binding or "$profileRoot" not in normalized:
        return False

    for suffix in DOWNSTREAM_ROOT_SUFFIXES:
        escaped_suffix = re.escape(suffix)
        if not re.search(
            rf"Join-Path\s+\$profileRoot\s+['\"]{escaped_suffix}['\"]",
            normalized,
            re.IGNORECASE,
        ):
            return False
    return "alloweddownstreamroots" in normalized.lower()


def has_exact_downstream_root_allowlist(sync_script: str) -> bool:
    normalized = sync_script.replace("/", "\\")
    match = re.search(
        r"function\s+Assert-ApprovedDownstreamRoot\s*\{(.*?)\n\s*\}",
        normalized,
        re.IGNORECASE | re.DOTALL,
    )
    if match is None:
        return False
    body = match.group(1)
    return bool(
        re.search(
            r"\$normalizedAllowedRoots\s+-contains\s+\$normalizedTarget",
            body,
            re.IGNORECASE,
        )
    ) and not re.search(r"\.StartsWith\s*\(", body, re.IGNORECASE)


def strip_yaml_comment(value: str) -> str:
    quote: str | None = None
    escaped = False
    for index, character in enumerate(value):
        if quote == '"' and character == "\\" and not escaped:
            escaped = True
            continue
        if quote and character == quote and not escaped:
            quote = None
        elif not quote and character in {'"', "'"}:
            quote = character
        elif not quote and character == "#" and index > 0 and value[index - 1].isspace():
            return value[:index].rstrip()
        escaped = False
    return value.rstrip()


def parse_scalar(value: str) -> object:
    """Parse the scalar forms emitted by the catalog's YAML frontmatter."""
    value = strip_yaml_comment(value).strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return value[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        return parsed
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    if value.lower() in {"null", "~"}:
        return None
    if value.startswith("["):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            # YAML flow lists also allow unquoted strings; they are invalid for
            # the string-only catalog metadata, so retain a non-string value.
            return [item.strip().strip("'\"") for item in value[1:-1].split(",") if item.strip()]
    if value.startswith("{"):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


def parse_frontmatter(skill_path: Path) -> dict[str, object]:
    text = skill_path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise ValueError(f"{skill_path} is missing YAML frontmatter.")

    metadata: dict[str, object] = {}
    metadata_block: dict[str, object] | None = None
    for line_number, line in enumerate(match.group(1).splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")):
            if metadata_block is None or not line.startswith("  ") or line.startswith("   "):
                raise ValueError(f"{skill_path}: invalid nested YAML at frontmatter line {line_number}.")
            if ":" not in line[2:]:
                raise ValueError(f"{skill_path}: invalid metadata entry at frontmatter line {line_number}.")
            key, value = line[2:].split(":", 1)
            key = key.strip()
            if not key or key in metadata_block:
                raise ValueError(f"{skill_path}: duplicate or empty metadata key at frontmatter line {line_number}.")
            metadata_block[key] = parse_scalar(value)
            continue
        if ":" not in line:
            raise ValueError(f"{skill_path}: invalid YAML at frontmatter line {line_number}.")
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if not key or key in metadata:
            raise ValueError(f"{skill_path}: duplicate or empty frontmatter key at line {line_number}.")
        if key == "metadata" and not value:
            metadata_block = {}
            metadata[key] = metadata_block
        else:
            metadata_block = None
            metadata[key] = parse_scalar(value)

    missing_required = sorted(REQUIRED_FRONTMATTER_KEYS - set(metadata))
    if missing_required:
        raise ValueError(
            f"{skill_path} is missing required frontmatter keys: {', '.join(missing_required)}."
        )
    return metadata


def git_visible_skill_dirs(repo_root: Path) -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "-z"],
        cwd=repo_root,
        check=True,
        capture_output=True,
    )
    paths = result.stdout.decode("utf-8").split("\0")
    return sorted(
        repo_root / relative.parent
        for raw_path in paths
        if raw_path.endswith("/SKILL.md")
        and len((relative := Path(raw_path)).parts) == 2
        and not relative.parts[0].startswith(".")
        and (repo_root / relative).is_file()
    )


def validate_frontmatter_fields(skill_name: str, metadata: dict[str, object]) -> list[str]:
    issues: list[str] = []
    if metadata.get("name") != skill_name:
        issues.append(f"frontmatter name {metadata.get('name')!r} does not match folder name.")
    if not VALID_SKILL_NAME_RE.fullmatch(skill_name):
        issues.append("folder name must use 1-64 lowercase letters, digits, and single hyphens.")
    unknown_keys = sorted(set(metadata) - ALLOWED_FRONTMATTER_KEYS)
    if unknown_keys:
        issues.append(f"unsupported top-level frontmatter keys: {', '.join(unknown_keys)}.")

    description = metadata.get("description")
    if not isinstance(description, str) or not 1 <= len(description) <= 1024:
        issues.append("description must be a string of 1-1024 characters.")
    elif not description.strip():
        issues.append("description must contain non-whitespace text.")
    for key in ("license", "compatibility", "allowed-tools"):
        if key in metadata and not isinstance(metadata[key], str):
            issues.append(f"optional frontmatter field '{key}' must be a string.")
    if "disable-model-invocation" in metadata and not isinstance(metadata["disable-model-invocation"], bool):
        issues.append("Claude Code extension 'disable-model-invocation' must be a boolean.")
    compatibility = metadata.get("compatibility")
    if isinstance(compatibility, str) and len(compatibility) > 500:
        issues.append("compatibility must be at most 500 characters.")

    catalog_metadata = metadata.get("metadata")
    if not isinstance(catalog_metadata, dict):
        issues.append("metadata must be a string-to-string mapping.")
        catalog_metadata = {}
    elif any(not isinstance(key, str) or not isinstance(value, str) for key, value in catalog_metadata.items()):
        issues.append("metadata values must all be strings.")
    missing_catalog_metadata = sorted(REQUIRED_CATALOG_METADATA - set(catalog_metadata))
    if missing_catalog_metadata:
        issues.append(f"metadata is missing catalog fields: {', '.join(missing_catalog_metadata)}.")
    last_updated = catalog_metadata.get("last_updated")
    for key in REQUIRED_CATALOG_METADATA:
        value = catalog_metadata.get(key)
        if isinstance(value, str) and not value.strip():
            issues.append(f"metadata.{key} must not be empty.")
    if isinstance(last_updated, str):
        try:
            if date.fromisoformat(last_updated).isoformat() != last_updated:
                raise ValueError
        except ValueError:
            issues.append("metadata.last_updated must be a valid YYYY-MM-DD date.")
    return issues


def validate_mcp_section(body: str) -> list[str]:
    """Require an explicit preferred-server declaration and usable fallback."""
    match = re.search(
        r"(?ms)^## MCP Availability And Fallback\s*\r?\n(.*?)(?=^## |\Z)",
        body,
    )
    if not match:
        return ["missing MCP Availability And Fallback section"]

    section = match.group(1)
    issues: list[str] = []
    if not re.search(r"(?m)^Preferred MCP Server:[ \t]*\S", section):
        issues.append("MCP section is missing the Preferred MCP Server line")

    fallback_steps = [
        line
        for line in section.splitlines()
        if re.match(r"^\s*-\s+\S", line)
        and not re.search(r"(?i)\bdo not claim\b", line)
        and not re.search(r"(?i)^\s*-\s+use the documented fallback when this server is unavailable\.?\s*$", line)
    ]
    if not fallback_steps:
        issues.append("MCP section must give at least one actionable fallback step")
    return issues


def iter_source_markdown(repo_root: Path) -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "-z"],
        cwd=repo_root,
        check=True,
        capture_output=True,
    )
    paths = [Path(raw_path) for raw_path in result.stdout.decode("utf-8").split("\0") if raw_path]
    return sorted(
        repo_root / relative
        for relative in paths
        if relative.suffix.lower() == ".md"
        and not any(part in SKIP_SCAN_DIRS for part in relative.parts)
        and (repo_root / relative).is_file()
    )


def has_generated_bytecode(repo_root: Path) -> list[Path]:
    return sorted(
        path
        for path in repo_root.rglob("*.pyc")
        if not any(part in SKIP_BYTECODE_DIRS for part in path.parts)
    )


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    registry = json.loads((repo_root / "scripts" / "skill-registry.json").read_text(encoding="utf-8"))
    superpower_skills = set(registry["copied_official_superpowers"])
    codex_system_managed = registry.get("codex_system_managed_skills")
    skill_dirs = git_visible_skill_dirs(repo_root)
    skill_names = {skill_dir.name for skill_dir in skill_dirs}

    issues: list[str] = []

    if not isinstance(codex_system_managed, list) or not codex_system_managed:
        issues.append("scripts/skill-registry.json must define codex_system_managed_skills.")
        codex_system_managed = []
    elif codex_system_managed != sorted(set(codex_system_managed)):
        issues.append("codex_system_managed_skills must be unique and sorted.")

    unknown_system_skills = sorted(set(codex_system_managed) - skill_names)
    if unknown_system_skills:
        issues.append(
            "codex_system_managed_skills names missing from the parent catalog: "
            + ", ".join(unknown_system_skills)
            + "."
        )
    system_superpower_overlap = sorted(set(codex_system_managed) & superpower_skills)
    if system_superpower_overlap:
        issues.append(
            "Codex system-managed skills cannot also be copied official Superpowers: "
            + ", ".join(system_superpower_overlap)
            + "."
        )

    obsolete_blender_policy = {"codex_local_only_skill_names", "codex_local_only_skill_sets"} & set(registry)
    if obsolete_blender_policy:
        issues.append(
            "scripts/skill-registry.json retains obsolete Codex-only policy keys: "
            + ", ".join(sorted(obsolete_blender_policy))
            + "."
        )

    for skill_dir in skill_dirs:
        skill_path = skill_dir / "SKILL.md"
        try:
            metadata = parse_frontmatter(skill_path)
        except ValueError as exc:
            issues.append(str(exc))
            continue

        body = skill_path.read_text(encoding="utf-8")
        if REMOVED_CLIENT_RE.search(body):
            issues.append(
                f"{skill_dir.name}: active SKILL.md still names a retired Gemini CLI or standalone Antigravity client surface."
            )
        if "## Cross-Client Portability" not in body:
            issues.append(f"{skill_dir.name}: missing Cross-Client Portability section.")
        if "## Anti-Patterns" not in body:
            issues.append(f"{skill_dir.name}: missing Anti-Patterns section.")
        if "## Verification Protocol" not in body:
            issues.append(f"{skill_dir.name}: missing Verification Protocol section.")
        if "## Related Skills" not in body:
            issues.append(f"{skill_dir.name}: missing Related Skills section.")
        for mcp_issue in validate_mcp_section(body):
            issues.append(f"{skill_dir.name}: {mcp_issue}.")
        for field_issue in validate_frontmatter_fields(skill_dir.name, metadata):
            issues.append(f"{skill_dir.name}: {field_issue}")

        changelog_path = skill_dir / "CHANGELOG.md"
        if changelog_path.exists():
            changelog = changelog_path.read_text(encoding="utf-8")
            for banned_heading in ("### Tested", "### Verified"):
                if re.search(rf"(?m)^{re.escape(banned_heading)}\s*$", changelog):
                    issues.append(
                        f"{skill_dir.name}: CHANGELOG.md still uses the banned '{banned_heading[4:]}' heading."
                    )
        else:
            issues.append(f"{skill_dir.name}: skill folder is missing CHANGELOG.md.")

        if skill_dir.name in superpower_skills and skill_dir.name in registry["reference_installs"]:
            issues.append(
                f"{skill_dir.name}: copied official superpower should not also be listed under reference_installs."
            )

        headings = re.findall(r"(?m)^## (.+?)\s*$", body)
        if "Anti-Patterns" in headings and "Verification Protocol" in headings:
            anti_index = headings.index("Anti-Patterns")
            verification_index = headings.index("Verification Protocol")
            if verification_index != anti_index + 1:
                issues.append(
                    f"{skill_dir.name}: Verification Protocol must immediately follow Anti-Patterns."
                )
        if headings and headings[-1] != "Related Skills":
            issues.append(f"{skill_dir.name}: Related Skills must be the final level-two section.")

    for markdown_file in iter_source_markdown(repo_root):
        text = markdown_file.read_text(encoding="utf-8")
        is_changelog = markdown_file.name == "CHANGELOG.md"
        if not is_changelog and re.search(r"^## Skill Paths\s*$", text, re.MULTILINE):
            issues.append(f"{markdown_file}: contains obsolete '## Skill Paths' section.")
        for marker, label in BAD_TEXT_MARKERS.items():
            if marker in text:
                issues.append(f"{markdown_file}: contains {label}.")
        for stale_ref, label in STALE_REFERENCES.items():
            if not is_changelog and stale_ref in text:
                issues.append(f"{markdown_file}: contains stale reference to {label}.")

    for pyc_file in has_generated_bytecode(repo_root):
        issues.append(f"{pyc_file}: generated Python bytecode should not be committed or left in the repo.")

    if "gemini_namespace" in registry:
        issues.append("scripts/skill-registry.json still defines removed Gemini command metadata.")

    for doc_name in ACTIVE_ROOT_DOCS:
        doc_path = repo_root / doc_name
        if not doc_path.is_file():
            issues.append(f"{doc_path}: required active root documentation is missing.")
            continue
        if REMOVED_CLIENT_RE.search(doc_path.read_text(encoding="utf-8")):
            issues.append(f"{doc_path}: active root documentation still names a removed client.")

    sync_script = (repo_root / "scripts" / "sync-skills.ps1").read_text(encoding="utf-8")
    if not has_profile_derived_downstream_roots(sync_script):
        issues.append(
            "scripts/sync-skills.ps1 must derive all three approved downstream roots from the user profile."
        )
    if not has_exact_downstream_root_allowlist(sync_script):
        issues.append(
            "scripts/sync-skills.ps1 must restrict destinations to exact approved downstream roots."
        )

    removed_paths = [
        repo_root / ".gemini",
        repo_root / "GEMINI.md",
        repo_root / "scripts" / "export-gemini-skill.py",
        repo_root / "using-superpowers" / "references" / "antigravity-tools.md",
    ]
    for removed_path in removed_paths:
        if removed_path.exists():
            issues.append(f"{removed_path}: removed Gemini or Antigravity support surface still exists.")

    if issues:
        print(json.dumps({"status": "failed", "issues": issues}, indent=2))
        return 1

    print(
        json.dumps(
            {
                "status": "ok",
                "skills": len(skill_dirs),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
