"""Decide which JARs are directly used by application imports."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from jar_dep_check.imports import ImportIndex
from jar_dep_check.packages import extract_packages


@dataclass
class JarUsage:
    jar: Path
    used: bool
    packages: set[str] = field(default_factory=set)
    matched_packages: list[str] = field(default_factory=list)
    example_files: list[str] = field(default_factory=list)
    error: str | None = None


@dataclass
class AnalysisResult:
    project_root: Path
    used: list[JarUsage]
    unused: list[JarUsage]
    errors: list[JarUsage]

    @property
    def summary(self) -> dict[str, int]:
        return {
            "jars_total": len(self.used) + len(self.unused) + len(self.errors),
            "used": len(self.used),
            "unused": len(self.unused),
            "errors": len(self.errors),
            "imports": 0,  # filled by caller if needed
        }


def analyze_jars(
    jars: list[Path],
    import_index: ImportIndex,
    *,
    example_limit: int | None = None,
) -> AnalysisResult:
    used: list[JarUsage] = []
    unused: list[JarUsage] = []
    errors: list[JarUsage] = []

    for jar in jars:
        try:
            packages = extract_packages(jar)
        except ValueError as exc:
            errors.append(
                JarUsage(jar=jar, used=False, error=str(exc))
            )
            continue

        matched, examples = import_index.hits_for_jar_packages(
            packages, limit=example_limit
        )
        entry = JarUsage(
            jar=jar,
            used=bool(matched),
            packages=packages,
            matched_packages=matched,
            example_files=examples,
        )
        if entry.used:
            used.append(entry)
        else:
            unused.append(entry)

    # Placeholder project_root; cli will set relative display via report
    return AnalysisResult(
        project_root=Path("."),
        used=used,
        unused=unused,
        errors=errors,
    )
