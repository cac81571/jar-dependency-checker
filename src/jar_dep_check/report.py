"""Render analysis results as text, JSON, or TSV."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import TextIO

from jar_dep_check.analyze import AnalysisResult, JarUsage
from jar_dep_check.imports import ImportIndex


def write_report(
    result: AnalysisResult,
    import_index: ImportIndex,
    *,
    fmt: str = "text",
    project_root: Path,
    out: TextIO | None = None,
) -> None:
    stream = out or sys.stdout
    if fmt == "json":
        stream.write(json.dumps(_to_dict(result, import_index, project_root), indent=2))
        stream.write("\n")
        return
    if fmt == "tsv-file":
        _write_tsv(result, project_root, stream, rows="file")
        return
    if fmt == "tsv-jar":
        _write_tsv(result, project_root, stream, rows="jar")
        return
    _write_text(result, import_index, project_root, stream)


def _rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _to_dict(
    result: AnalysisResult,
    import_index: ImportIndex,
    project_root: Path,
) -> dict:
    def jar_obj(u: JarUsage) -> dict:
        obj: dict = {
            "jar": _rel(u.jar, project_root),
            "used": u.used,
            "package_count": len(u.packages),
            "matched_packages": u.matched_packages,
            "example_files": [
                _rel(Path(f), project_root) if not _is_rel(f) else f
                for f in u.example_files
            ],
        }
        if u.error:
            obj["error"] = u.error
        return obj

    return {
        "summary": {
            "jars_total": len(result.used) + len(result.unused) + len(result.errors),
            "used": len(result.used),
            "unused": len(result.unused),
            "errors": len(result.errors),
            "imports": len(import_index.hits),
        },
        "used": [jar_obj(u) for u in result.used],
        "unused": [jar_obj(u) for u in result.unused],
        "errors": [jar_obj(u) for u in result.errors],
    }


def _is_rel(path_str: str) -> bool:
    p = Path(path_str)
    return not p.is_absolute()


def _jar_file_and_dir(jar: Path, project_root: Path) -> tuple[str, str]:
    """Split relative JAR path into basename and directory (trailing slash)."""
    rel = Path(_rel(jar, project_root))
    jar_file = rel.name
    parent = rel.parent.as_posix()
    jar_dir = "" if parent == "." else f"{parent}/"
    return jar_file, jar_dir


def _file_rel(path_str: str, project_root: Path) -> str:
    if _is_rel(path_str):
        return Path(path_str).as_posix()
    return _rel(Path(path_str), project_root)


def _write_tsv(
    result: AnalysisResult,
    project_root: Path,
    stream: TextIO,
    *,
    rows: str = "file",
) -> None:
    """TSV output.

    rows=file: one row per JAR×hit file (empty files cell if none).
    rows=jar:  one row per JAR; files comma-joined.
    """
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(
        ["jar_file", "jar_dir", "status", "matched_packages", "files", "error"]
    )
    for status, entries in (
        ("used", result.used),
        ("unused", result.unused),
        ("error", result.errors),
    ):
        for u in entries:
            jar_file, jar_dir = _jar_file_and_dir(u.jar, project_root)
            packages = ",".join(u.matched_packages)
            err = u.error or ""
            files = [_file_rel(f, project_root) for f in u.example_files]
            if rows == "jar":
                writer.writerow(
                    [jar_file, jar_dir, status, packages, ",".join(files), err]
                )
                continue
            if not files:
                writer.writerow([jar_file, jar_dir, status, packages, "", err])
                continue
            for file_path in files:
                writer.writerow(
                    [jar_file, jar_dir, status, packages, file_path, err]
                )


def _write_text(
    result: AnalysisResult,
    import_index: ImportIndex,
    project_root: Path,
    stream: TextIO,
) -> None:
    total = len(result.used) + len(result.unused) + len(result.errors)
    stream.write("JAR Dependency Check\n")
    stream.write(f"  project : {_rel(project_root, project_root) or '.'}\n")
    stream.write(f"  jars    : {total}\n")
    stream.write(f"  used    : {len(result.used)}\n")
    stream.write(f"  unused  : {len(result.unused)}\n")
    stream.write(f"  errors  : {len(result.errors)}\n")
    stream.write(f"  imports : {len(import_index.hits)}\n")
    stream.write("\n")

    if result.used:
        stream.write("=== USED ===\n")
        for u in result.used:
            stream.write(f"  {_rel(u.jar, project_root)}\n")
            if u.matched_packages:
                pkgs = ", ".join(u.matched_packages[:8])
                more = "" if len(u.matched_packages) <= 8 else ", ..."
                stream.write(f"    packages: {pkgs}{more}\n")
            if u.example_files:
                for f in u.example_files:
                    display = _file_rel(f, project_root)
                    stream.write(f"    import in: {display}\n")
        stream.write("\n")

    if result.unused:
        stream.write("=== UNUSED ===\n")
        for u in result.unused:
            stream.write(f"  {_rel(u.jar, project_root)}\n")
        stream.write("\n")

    if result.errors:
        stream.write("=== ERRORS ===\n")
        for u in result.errors:
            stream.write(f"  {_rel(u.jar, project_root)}: {u.error}\n")
        stream.write("\n")
