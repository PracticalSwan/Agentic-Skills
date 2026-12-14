#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
from pathlib import Path


FRONTMATTER_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n?", re.DOTALL)
VALID_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CATEGORY = r"(?:architecture|collaboration|debugging|meta|problem-solving|research|testing)"
CATEGORIZED_PATH_RE = re.compile(
    rf"(?:\$\{{SUPERPOWERS_SKILLS_ROOT\}}/)?skills/{CATEGORY}/"
    r"(?P<name>[a-z0-9]+(?:-[a-z0-9]+)*)(?P<suffix>/[A-Za-z0-9_.\-/]+)?"
)
CLAUDE_PATH_RE = re.compile(
    rf"~/\.claude/skills/{CATEGORY}/"
    r"(?P<name>[a-z0-9]+(?:-[a-z0-9]+)*)(?P<suffix>/[A-Za-z0-9_.\-/]+)?"
)
ROOT_SKILL_PATH_RE = re.compile(
    r"(?:\$\{SUPERPOWERS_SKILLS_ROOT\}/)?skills/"
    r"(?P<name>using-skills)(?P<suffix>/[A-Za-z0-9_.\-/]+)?"
)
LEGAL_NOTICE_PREFIXES = ("license", "notice", "copying", "copyright")


def legal_notice_family(filename: str) -> str | None:
    lowered = filename.casefold()
    return next((prefix for prefix in LEGAL_NOTICE_PREFIXES if lowered.startswith(prefix)), None)


def read_name(skill_path: Path) -> str:
    text = skill_path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise ValueError(f"{skill_path} is missing YAML frontmatter.")
    for line in match.group(1).splitlines():
        if line.startswith((" ", "\t")) or ":" not in line:
            continue
        key, value = line.split(":", 1)
        if key.strip() == "name":
            return value.strip().strip("'\"")
    raise ValueError(f"{skill_path} is missing a frontmatter name.")


def _is_reparse_point(path: Path) -> bool:
    if path.is_symlink() or bool(getattr(path, "is_junction", lambda: False)()):
        return True
    try:
        return bool(getattr(path.lstat(), "st_file_attributes", 0) & 0x400)
    except FileNotFoundError:
        return False


def assert_no_reparse_tree(path: Path) -> None:
    stack = [path]
    while stack:
        current = stack.pop()
        if _is_reparse_point(current):
            raise ValueError(f"Refusing to replace content containing a linked path: {current}")
        if current.is_dir():
            stack.extend(current.iterdir())


def assert_no_reparse_ancestors(path: Path) -> None:
    current = Path(os.path.abspath(path))
    while True:
        if _is_reparse_point(current):
            raise ValueError(f"Refusing a path with a linked ancestor: {current}")
        parent = current.parent
        if parent == current:
            return
        current = parent


def paths_overlap(left: Path, right: Path) -> bool:
    return left == right or left in right.parents or right in left.parents


def assert_ordinary_file(path: Path, *, writable: bool = False) -> None:
    assert_no_reparse_ancestors(path)
    if not path.is_file():
        raise ValueError(f"Expected an ordinary file: {path}")
    if writable and path.stat().st_nlink != 1:
        raise ValueError(f"Refusing to modify a file with multiple hard links: {path}")


def trees_identical(left: Path, right: Path) -> bool:
    """Return whether two ordinary-file trees have the same paths and bytes."""
    assert_no_reparse_tree(left)
    assert_no_reparse_tree(right)
    left_files = {
        path.relative_to(left).as_posix(): path
        for path in left.rglob("*")
        if path.is_file()
    }
    right_files = {
        path.relative_to(right).as_posix(): path
        for path in right.rglob("*")
        if path.is_file()
    }
    if left_files.keys() != right_files.keys():
        return False

    for relative, left_path in left_files.items():
        right_path = right_files[relative]
        if left_path.stat().st_size != right_path.stat().st_size:
            return False
        with left_path.open("rb") as left_file, right_path.open("rb") as right_file:
            while True:
                left_chunk = left_file.read(1024 * 1024)
                right_chunk = right_file.read(1024 * 1024)
                if left_chunk != right_chunk:
                    return False
                if not left_chunk:
                    break
    return True


def assert_destination(repo_root: Path, name: str) -> Path:
    if not VALID_NAME_RE.fullmatch(name):
        raise ValueError(f"Invalid destination skill name: {name}")
    assert_no_reparse_ancestors(repo_root)
    root = repo_root.resolve()
    candidate = root / name
    assert_no_reparse_ancestors(candidate)
    destination = candidate.resolve(strict=False)
    destination.relative_to(root)
    return destination


def replace_skill(source: Path, destination: Path, preserve_skill: bool, force: bool = False) -> str:
    assert_no_reparse_ancestors(source)
    assert_no_reparse_ancestors(destination)
    source = source.resolve()
    assert_no_reparse_tree(source)
    if not (source / "SKILL.md").is_file():
        raise ValueError(f"Source skill is missing SKILL.md: {source}")
    destination = destination.resolve(strict=False)
    if paths_overlap(source, destination):
        raise ValueError(f"Source and destination skill trees overlap: {source} and {destination}")

    preserved: dict[str, bytes] = {}
    if destination.exists():
        if not force:
            if destination.is_dir() and trees_identical(source, destination):
                return "unchanged"
            raise ValueError(f"Destination already exists; pass --force to refresh it: {destination}")
        assert_no_reparse_tree(destination)
        for filename in ["CHANGELOG.md", *( ["SKILL.md"] if preserve_skill else [])]:
            candidate = destination / filename
            if candidate.is_file():
                preserved[filename] = candidate.read_bytes()
        source_notice_families = {
            family
            for candidate in source.iterdir()
            if candidate.is_file()
            if (family := legal_notice_family(candidate.name)) is not None
        }
        for candidate in destination.iterdir():
            family = legal_notice_family(candidate.name)
            if candidate.is_file() and family and family not in source_notice_families:
                preserved[candidate.name] = candidate.read_bytes()
        shutil.rmtree(destination)
        action = "refreshed"
    else:
        action = "imported"

    shutil.copytree(
        source,
        destination,
        ignore=shutil.ignore_patterns(
            ".git",
            ".DS_Store",
            "__pycache__",
            "*.pyc",
        ),
    )
    for filename, content in preserved.items():
        (destination / filename).write_bytes(content)
    return action


def replace_support_path(source: Path, destination_skill: Path, relative_path: str, force: bool = False) -> str:
    assert_no_reparse_ancestors(source)
    assert_no_reparse_ancestors(destination_skill)
    source = source.resolve()
    relative = Path(relative_path)
    if (
        not relative.parts
        or relative == Path(".")
        or relative.is_absolute()
        or relative.drive
        or relative.root
        or ".." in relative.parts
    ):
        raise ValueError(f"Support destination must stay inside a skill folder: {relative_path}")
    destination_root = destination_skill.resolve()
    candidate = destination_skill / relative
    assert_no_reparse_ancestors(candidate)
    destination = candidate.resolve(strict=False)
    destination.relative_to(destination_root)
    if destination == destination_root:
        raise ValueError(f"Support destination must name a path inside the skill folder: {relative_path}")
    if not source.exists():
        raise ValueError(f"Support source does not exist: {source}")
    assert_no_reparse_tree(source)
    if paths_overlap(source, destination):
        raise ValueError(f"Support source and destination overlap: {source} and {destination}")

    if destination.exists():
        if not force:
            raise ValueError(f"Support destination already exists; pass --force to refresh it: {destination}")
        assert_no_reparse_tree(destination)
        if destination.is_dir():
            shutil.rmtree(destination)
        else:
            destination.unlink()
        action = "support-refreshed"
    else:
        action = "support-imported"
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(
            source,
            destination,
            ignore=shutil.ignore_patterns(
                ".git",
                ".DS_Store",
                "__pycache__",
                "*.pyc",
            ),
        )
    else:
        shutil.copy2(source, destination)
    return action


def refresh_core(source_skill: Path, destination_skill: Path, tail_heading: str) -> None:
    assert_ordinary_file(source_skill)
    assert_ordinary_file(destination_skill, writable=True)
    source_text = source_skill.read_text(encoding="utf-8")
    destination_text = destination_skill.read_text(encoding="utf-8")
    source_match = FRONTMATTER_RE.match(source_text)
    destination_match = FRONTMATTER_RE.match(destination_text)
    if not source_match or not destination_match:
        raise ValueError("Core refresh requires frontmatter in source and destination skills.")

    destination_body = destination_text[destination_match.end() :]
    tail_index = destination_body.find(tail_heading)
    if tail_index < 0:
        raise ValueError(f"Tail heading {tail_heading!r} was not found in {destination_skill}.")

    source_body = source_text[source_match.end() :].rstrip()
    tail = destination_body[tail_index:].lstrip()
    merged = destination_text[: destination_match.end()] + source_body + "\n\n" + tail
    assert_ordinary_file(destination_skill, writable=True)
    if destination_skill.read_text(encoding="utf-8") != destination_text:
        raise ValueError(f"Destination changed during core refresh: {destination_skill}")
    destination_skill.write_text(merged.rstrip() + "\n", encoding="utf-8")


def discover_skills(root: Path) -> list[tuple[Path, str]]:
    discovered: list[tuple[Path, str]] = []
    seen: dict[str, Path] = {}
    for skill_path in sorted(root.rglob("SKILL.md")):
        relative_parts = skill_path.relative_to(root).parts[:-1]
        if any(part.startswith(".") or part.casefold() in {"vendor", "node_modules"} for part in relative_parts):
            continue
        source = skill_path.parent
        declared_name = read_name(skill_path)
        name = declared_name if VALID_NAME_RE.fullmatch(declared_name) else source.name
        if not VALID_NAME_RE.fullmatch(name):
            raise ValueError(
                f"Discovered skill name and source folder are not folder-safe: "
                f"{declared_name} ({skill_path})"
            )
        if name in seen:
            raise ValueError(f"Duplicate discovered skill name {name}: {seen[name]} and {source}")
        seen[name] = source
        discovered.append((source, name))
    return discovered


def normalize_flattened_references(repo_root: Path, skill_names: set[str]) -> list[str]:
    skill_dirs = [assert_destination(repo_root, name) for name in sorted(skill_names)]
    repo_root = repo_root.resolve()
    updated: list[str] = []
    text_suffixes = {".md", ".txt", ".sh"}

    def rewrite(path: Path, text: str, pattern: re.Pattern[str]) -> str:
        def replacement(match: re.Match[str]) -> str:
            name = match.group("name")
            suffix = match.group("suffix") or ""
            if name not in skill_names:
                return match.group(0)
            if not suffix:
                return name
            target = repo_root / name / suffix.lstrip("/")
            return Path(os.path.relpath(target, path.parent)).as_posix()

        return pattern.sub(replacement, text)

    pending: list[tuple[Path, str, str]] = []
    for skill_dir in skill_dirs:
        if not skill_dir.is_dir():
            continue
        assert_no_reparse_tree(skill_dir)
        for path in sorted(p for p in skill_dir.rglob("*") if p.is_file()):
            if path.suffix.lower() not in text_suffixes:
                continue
            assert_ordinary_file(path)
            try:
                original = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            text = rewrite(path, original, CATEGORIZED_PATH_RE)
            text = rewrite(path, text, CLAUDE_PATH_RE)
            text = rewrite(path, text, ROOT_SKILL_PATH_RE)
            text = text.replace("${SUPERPOWERS_SKILLS_ROOT}", "<catalog-root>")
            if text != original:
                assert_ordinary_file(path, writable=True)
                pending.append((path, original, text))

    for path, original, text in pending:
        assert_ordinary_file(path, writable=True)
        if path.read_text(encoding="utf-8") != original:
            raise ValueError(f"File changed during reference normalization: {path}")
        path.write_text(text, encoding="utf-8")
        updated.append(str(path.relative_to(repo_root)))
    return updated


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Promote child or nested skill folders into the top-level catalog safely."
    )
    parser.add_argument("--repo-root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument(
        "--map",
        nargs=2,
        action="append",
        metavar=("SOURCE", "DESTINATION"),
        default=[],
        help="Import or refresh one skill folder under a top-level destination name.",
    )
    parser.add_argument(
        "--discover",
        action="append",
        default=[],
        metavar="ROOT",
        help="Recursively discover SKILL.md folders and flatten them by frontmatter name.",
    )
    parser.add_argument(
        "--preserve-skill",
        action="append",
        default=[],
        metavar="DESTINATION",
        help="Preserve the destination SKILL.md while replacing its support files.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Allow replacing an existing destination named by --map or --support-map.",
    )
    parser.add_argument(
        "--core-refresh",
        nargs=3,
        action="append",
        default=[],
        metavar=("SOURCE_SKILL", "DESTINATION", "TAIL_HEADING"),
        help="Replace a destination skill's core body while preserving its catalog tail.",
    )
    parser.add_argument(
        "--support-map",
        nargs=3,
        action="append",
        default=[],
        metavar=("SOURCE", "DESTINATION", "RELATIVE_PATH"),
        help="Replace one file or support directory inside an existing destination skill.",
    )
    parser.add_argument(
        "--normalize-flattened",
        nargs="*",
        default=[],
        metavar="SKILL",
        help="Rewrite categorized Superpowers paths for flattened top-level skill folders.",
    )
    args = parser.parse_args()

    repo_root = Path(os.path.abspath(args.repo_root))
    assert_no_reparse_ancestors(repo_root)
    registry = json.loads((repo_root / "scripts" / "skill-registry.json").read_text(encoding="utf-8"))
    system_managed_names = set(registry.get("codex_system_managed_skills", []))
    preserve_skill = set(args.preserve_skill)
    requested: list[tuple[Path, str]] = [
        (Path(os.path.abspath(source)), destination) for source, destination in args.map
    ]
    explicit_destinations = (
        {destination for _, destination in requested}
        | {destination for _, destination, _ in args.core_refresh}
        | {destination for _, destination, _ in args.support_map}
        | set(args.normalize_flattened)
    )
    blocked_explicit = sorted(system_managed_names & explicit_destinations)
    if blocked_explicit:
        raise ValueError("Refusing to replace host-managed skills: " + ", ".join(blocked_explicit))
    for destination in sorted(explicit_destinations):
        assert_destination(repo_root, destination)
    for discover_root in args.discover:
        discovery_path = Path(os.path.abspath(discover_root))
        assert_no_reparse_ancestors(discovery_path)
        requested.extend(
            (source, name)
            for source, name in discover_skills(discovery_path)
            if name not in system_managed_names
        )

    unique: dict[str, Path] = {}
    for source, destination in requested:
        if destination in unique and unique[destination] != source:
            raise ValueError(
                f"Destination {destination} has multiple sources: {unique[destination]} and {source}"
            )
        unique[destination] = source

    summary: list[dict[str, str]] = []
    for destination_name, source in sorted(unique.items()):
        destination = assert_destination(repo_root, destination_name)
        action = replace_skill(source, destination, destination_name in preserve_skill, force=args.force)
        summary.append(
            {
                "name": destination_name,
                "action": action,
                "source": str(source),
            }
        )

    for source_skill, destination_name, tail_heading in args.core_refresh:
        destination = assert_destination(repo_root, destination_name) / "SKILL.md"
        refresh_core(Path(os.path.abspath(source_skill)), destination, tail_heading)
        summary.append(
            {
                "name": destination_name,
                "action": "core-refreshed",
                "source": str(Path(source_skill).resolve()),
            }
        )

    for source_path, destination_name, relative_path in args.support_map:
        destination = assert_destination(repo_root, destination_name)
        if not (destination / "SKILL.md").is_file():
            raise ValueError(f"Support destination is not an existing skill: {destination}")
        action = replace_support_path(Path(source_path), destination, relative_path, force=args.force)
        summary.append(
            {
                "name": destination_name,
                "action": action,
                "source": str(Path(source_path).resolve()),
            }
        )

    normalized_paths = normalize_flattened_references(repo_root, set(args.normalize_flattened))

    print(
        json.dumps(
            {
                "promoted": summary,
                "count": len(summary),
                "normalized_paths": normalized_paths,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
