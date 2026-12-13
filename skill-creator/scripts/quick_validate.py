#!/usr/bin/env python3
"""Validate the format and basic structure of an Agent Skill."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

MAX_SKILL_NAME_LENGTH = 64
MAX_DESCRIPTION_LENGTH = 1024
MAX_COMPATIBILITY_LENGTH = 500
ALLOWED_PROPERTIES = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}
FRONTMATTER = re.compile(r"^---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", re.DOTALL)
FENCE = re.compile(r"^[ \t]*(?:(?:[-+*]|\d+[.)])[ \t]+)?(`{3,}|~{3,})(.*)$")
TODO_LINE = re.compile(r"[ ]{0,3}\[TODO:[^\r\n]*\][ \t]*")


def _validate_body(body: str) -> str | None:
    fence_marker: str | None = None
    fence_length = 0

    for line in body.splitlines():
        fence = FENCE.match(line)
        if fence:
            marker = fence.group(1)
            if fence_marker is None:
                fence_marker = marker[0]
                fence_length = len(marker)
            elif (
                marker[0] == fence_marker
                and len(marker) >= fence_length
                and not fence.group(2).strip()
            ):
                fence_marker = None
                fence_length = 0
            continue

        if fence_marker is None and TODO_LINE.fullmatch(line):
            return "Skill instructions contain an unfinished TODO placeholder"

    return None


def validate_skill(skill_path: str | Path) -> tuple[bool, str]:
    """Validate a skill's frontmatter and catch unfinished scaffold lines."""
    skill_dir = Path(skill_path)
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return False, "SKILL.md not found"

    try:
        content = skill_md.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        return False, f"Could not read SKILL.md as UTF-8: {exc}"

    match = FRONTMATTER.match(content)
    if not match:
        return False, "Invalid or missing YAML frontmatter"

    try:
        frontmatter = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        return False, f"Invalid YAML in frontmatter: {exc}"
    if not isinstance(frontmatter, dict):
        return False, "Frontmatter must be a YAML mapping"

    unexpected = set(frontmatter) - ALLOWED_PROPERTIES
    if unexpected:
        return False, "Unsupported frontmatter field(s): " + ", ".join(sorted(map(str, unexpected)))

    for field in ("name", "description"):
        if field not in frontmatter:
            return False, f"Missing '{field}' in frontmatter"

    name = frontmatter["name"]
    if not isinstance(name, str) or not name.strip():
        return False, "Name must be a non-empty string"
    if len(name) > MAX_SKILL_NAME_LENGTH:
        return False, f"Name exceeds {MAX_SKILL_NAME_LENGTH} characters"
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        return False, "Name must use lowercase letters, digits, and single hyphens"
    if name != skill_dir.name:
        return False, f"Name '{name}' must match folder '{skill_dir.name}'"

    description = frontmatter["description"]
    if not isinstance(description, str) or not description.strip():
        return False, "Description must be a non-empty string"
    if len(description) > MAX_DESCRIPTION_LENGTH:
        return False, f"Description exceeds {MAX_DESCRIPTION_LENGTH} characters"
    if description.lstrip().startswith("[TODO:"):
        return False, "Description contains an unfinished TODO placeholder"

    for field in ("license", "compatibility", "allowed-tools"):
        value = frontmatter.get(field)
        if value is not None and not isinstance(value, str):
            return False, f"'{field}' must be a string"
    compatibility = frontmatter.get("compatibility")
    if compatibility is not None and not 1 <= len(compatibility) <= MAX_COMPATIBILITY_LENGTH:
        return False, f"Compatibility must be 1-{MAX_COMPATIBILITY_LENGTH} characters"

    metadata = frontmatter.get("metadata")
    if metadata is not None:
        if not isinstance(metadata, dict):
            return False, "Metadata must be a mapping of string keys to string values"
        if any(not isinstance(key, str) or not isinstance(value, str) for key, value in metadata.items()):
            return False, "Metadata must contain only string keys and string values"

    body_error = _validate_body(content[match.end() :])
    if body_error:
        return False, body_error

    return True, "Skill is valid"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python quick_validate.py <skill_directory>")
        sys.exit(1)

    valid, message = validate_skill(sys.argv[1])
    print(message)
    sys.exit(0 if valid else 1)
