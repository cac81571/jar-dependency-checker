"""CLI: report Maven GAV coordinates and SHA-1 for project JARs."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import TextIO

from jar_dep_check.collector import collect_jars
from jar_dep_check.gav import JarGavResult, analyze_jar_gavs
from jar_dep_check.ignore import IgnoreRules
from jar_dep_check.jar_paths import resolve_explicit_jars


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jar-dep-gav",
        description=(
            "Collect JARs under an Ant Java project and print Maven GAV "
            "coordinates from META-INF/maven/**/pom.properties, plus SHA-1 "
            "(for Maven Central checksum search)."
        ),
    )
    parser.add_argument(
        "project_root",
        type=Path,
        help="Root directory of the Ant Java project",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to .jar-dep-ignore (default: <project-root>/.jar-dep-ignore)",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json", "tsv"),
        default="text",
        dest="fmt",
        help="Output format: text, json, tsv (default: text)",
    )
    parser.add_argument(
        "--jar",
        type=Path,
        action="append",
        default=None,
        dest="jars",
        metavar="PATH",
        help=(
            "Analyze only this JAR (repeatable). "
            "A bare filename (e.g. acme.jar) matches all collected JARs with that name. "
            "Paths with a directory component resolve from the current working directory."
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    project_root: Path = args.project_root.resolve()
    if not project_root.is_dir():
        print(f"error: project root is not a directory: {project_root}", file=sys.stderr)
        return 2

    try:
        ignore = IgnoreRules.load(project_root, args.config)
        collected = collect_jars(project_root, ignore)
        if args.jars:
            jars = resolve_explicit_jars(args.jars, collected)
        else:
            jars = collected
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    results = analyze_jar_gavs(jars)
    write_gav_report(results, fmt=args.fmt, project_root=project_root)
    return 0


def write_gav_report(
    results: list[JarGavResult],
    *,
    fmt: str,
    project_root: Path,
    out: TextIO | None = None,
) -> None:
    stream = out or sys.stdout
    if fmt == "json":
        stream.write(json.dumps(_to_dict(results, project_root), indent=2))
        stream.write("\n")
        return
    if fmt == "tsv":
        _write_tsv(results, project_root, stream)
        return
    _write_text(results, project_root, stream)


def _rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _jar_file_and_dir(jar: Path, project_root: Path) -> tuple[str, str]:
    rel = Path(_rel(jar, project_root))
    jar_file = rel.name
    parent = rel.parent.as_posix()
    jar_dir = "" if parent == "." else f"{parent}/"
    return jar_file, jar_dir


def _to_dict(results: list[JarGavResult], project_root: Path) -> dict:
    jars = []
    for r in results:
        obj: dict = {
            "jar": _rel(r.jar, project_root),
            "sha1": r.sha1,
            "gavs": [
                {
                    "groupId": g.group_id,
                    "artifactId": g.artifact_id,
                    "version": g.version,
                }
                for g in r.gavs
            ],
        }
        if r.error:
            obj["error"] = r.error
        jars.append(obj)
    return {
        "summary": {
            "jars_total": len(results),
            "with_gav": sum(1 for r in results if r.gavs and not r.error),
            "without_gav": sum(1 for r in results if not r.gavs and not r.error),
            "errors": sum(1 for r in results if r.error),
        },
        "jars": jars,
    }


def _write_tsv(
    results: list[JarGavResult],
    project_root: Path,
    stream: TextIO,
) -> None:
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(
        ["jar_file", "jar_dir", "sha1", "groupId", "artifactId", "version", "error"]
    )
    for r in results:
        jar_file, jar_dir = _jar_file_and_dir(r.jar, project_root)
        err = r.error or ""
        if r.error:
            writer.writerow([jar_file, jar_dir, r.sha1, "", "", "", err])
            continue
        if not r.gavs:
            writer.writerow([jar_file, jar_dir, r.sha1, "", "", "", ""])
            continue
        for g in r.gavs:
            writer.writerow(
                [
                    jar_file,
                    jar_dir,
                    r.sha1,
                    g.group_id,
                    g.artifact_id,
                    g.version,
                    "",
                ]
            )


def _write_text(
    results: list[JarGavResult],
    project_root: Path,
    stream: TextIO,
) -> None:
    with_gav = sum(1 for r in results if r.gavs and not r.error)
    without = sum(1 for r in results if not r.gavs and not r.error)
    errors = sum(1 for r in results if r.error)
    stream.write("JAR GAV Report\n")
    stream.write(f"  project     : {_rel(project_root, project_root) or '.'}\n")
    stream.write(f"  jars        : {len(results)}\n")
    stream.write(f"  with GAV    : {with_gav}\n")
    stream.write(f"  without GAV : {without}\n")
    stream.write(f"  errors      : {errors}\n")
    stream.write("\n")

    for r in results:
        stream.write(f"  {_rel(r.jar, project_root)}\n")
        if r.sha1:
            stream.write(f"    sha1: {r.sha1}\n")
        if r.error:
            stream.write(f"    error: {r.error}\n")
            continue
        if not r.gavs:
            stream.write("    (no pom.properties GAV)\n")
            continue
        for g in r.gavs:
            stream.write(
                f"    {g.group_id}:{g.artifact_id}:{g.version}\n"
            )


if __name__ == "__main__":
    raise SystemExit(main())
