"""Resolve user-specified JAR paths against a collected set."""

from __future__ import annotations

from pathlib import Path


def is_basename_only(path: Path) -> bool:
    """True when the argument is a single path segment (filename only)."""
    return not path.is_absolute() and len(path.parts) == 1


def resolve_explicit_jars(paths: list[Path], collected: list[Path]) -> list[Path]:
    """Resolve user-specified JAR paths/names (preserve order, dedupe).

    Bare filenames match by basename among *collected* (all hits included).
    Paths with a directory component must exist as files.
    """
    jars: list[Path] = []
    seen: set[Path] = set()

    def _add(path: Path) -> None:
        if path not in seen:
            seen.add(path)
            jars.append(path)

    for raw in paths:
        if is_basename_only(raw):
            name = raw.name
            if not name.lower().endswith(".jar"):
                raise ValueError(f"not a .jar file: {raw}")
            matches = [j for j in collected if j.name.lower() == name.lower()]
            if not matches:
                raise FileNotFoundError(
                    f"no JAR named '{name}' under the project "
                    f"(after ignore rules)"
                )
            for match in matches:
                _add(match)
            continue

        path = raw.resolve()
        if not path.is_file():
            raise FileNotFoundError(f"JAR file not found: {raw}")
        if path.suffix.lower() != ".jar":
            raise ValueError(f"not a .jar file: {raw}")
        _add(path)
    return jars
