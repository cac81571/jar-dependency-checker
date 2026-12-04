"""Command-line entry point for jar-dep-check."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from jar_dep_check.analyze import analyze_jars
from jar_dep_check.collector import collect_jars
from jar_dep_check.ignore import IgnoreRules
from jar_dep_check.imports import collect_imports, ensure_rg_available
from jar_dep_check.report import write_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jar-dep-check",
        description=(
            "Collect JARs under an Ant Java project and report which are "
            "directly referenced by .java imports or .xml FQCN-like names "
            "(via ripgrep)."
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
        "--src",
        type=Path,
        default=None,
        help="Source root to search for .java imports and .xml FQCNs (default: project root)",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json", "tsv-file", "tsv-jar"),
        default="text",
        dest="fmt",
        help=(
            "Output format: text, json, tsv-file (one row per hit file), "
            "tsv-jar (one row per JAR) (default: text)"
        ),
    )
    parser.add_argument(
        "--max-files",
        type=int,
        default=0,
        metavar="N",
        help=(
            "Max hit source files per JAR (default: 0 = all). "
            "Use a positive number to sample, e.g. --max-files 5"
        ),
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


def _is_basename_only(path: Path) -> bool:
    """True when the argument is a single path segment (filename only)."""
    return not path.is_absolute() and len(path.parts) == 1


def _resolve_explicit_jars(paths: list[Path], collected: list[Path]) -> list[Path]:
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
        if _is_basename_only(raw):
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


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    project_root: Path = args.project_root.resolve()
    if not project_root.is_dir():
        print(f"error: project root is not a directory: {project_root}", file=sys.stderr)
        return 2

    src_root: Path = (args.src.resolve() if args.src else project_root)
    if not src_root.is_dir():
        print(f"error: source root is not a directory: {src_root}", file=sys.stderr)
        return 2

    if args.max_files < 0:
        print("error: --max-files must be >= 0", file=sys.stderr)
        return 2

    try:
        ensure_rg_available()
        ignore = IgnoreRules.load(project_root, args.config)
    except (FileNotFoundError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        collected = collect_jars(project_root, ignore)
        if args.jars:
            jars = _resolve_explicit_jars(args.jars, collected)
        else:
            jars = collected
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        import_index = collect_imports(src_root, project_root, ignore)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    example_limit = None if args.max_files == 0 else args.max_files
    result = analyze_jars(jars, import_index, example_limit=example_limit)
    result.project_root = project_root
    write_report(
        result,
        import_index,
        fmt=args.fmt,
        project_root=project_root,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
