"""gitignore-style exclude rules for JAR / source path filtering."""

from __future__ import annotations

from pathlib import Path

import pathspec

DEFAULT_IGNORE_PATTERNS = [
    ".git/",
    "build/",
    "dist/",
    "out/",
    "bin/",
    "target/",
]


class IgnoreRules:
    """Match paths relative to a project root using gitignore patterns."""

    def __init__(self, patterns: list[str]) -> None:
        self._patterns = list(patterns)
        self._spec = pathspec.GitIgnoreSpec.from_lines(self._patterns)

    @classmethod
    def load(
        cls,
        project_root: Path,
        config_path: Path | None = None,
    ) -> IgnoreRules:
        patterns = list(DEFAULT_IGNORE_PATTERNS)
        path = config_path
        if path is None:
            candidate = project_root / ".jar-dep-ignore"
            if candidate.is_file():
                path = candidate
        if path is not None:
            if not path.is_file():
                raise FileNotFoundError(f"Ignore config not found: {path}")
            patterns.extend(_read_patterns(path))
        return cls(patterns)

    @property
    def patterns(self) -> list[str]:
        return list(self._patterns)

    def is_ignored(self, relative_path: str | Path) -> bool:
        text = Path(relative_path).as_posix()
        return self._spec.match_file(text)


def _read_patterns(path: Path) -> list[str]:
    lines: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        lines.append(line)
    return lines
