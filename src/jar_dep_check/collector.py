"""Collect JAR files under a project root, honoring ignore rules."""

from __future__ import annotations

from pathlib import Path

from jar_dep_check.ignore import IgnoreRules


def collect_jars(project_root: Path, ignore: IgnoreRules) -> list[Path]:
    root = project_root.resolve()
    jars: list[Path] = []
    for path in sorted(root.rglob("*.jar")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if ignore.is_ignored(rel):
            continue
        # Also skip if any parent directory segment is ignored as a dir pattern
        if _any_parent_ignored(rel, ignore):
            continue
        jars.append(path)
    return jars


def _any_parent_ignored(rel: str, ignore: IgnoreRules) -> bool:
    parts = Path(rel).parts
    for i in range(1, len(parts)):
        parent = "/".join(parts[:i]) + "/"
        if ignore.is_ignored(parent) or ignore.is_ignored("/".join(parts[:i])):
            return True
    return False
