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
            "directly referenced by application source imports (via ripgrep)."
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
        help="Source root to search for .java imports (default: project root)",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        dest="fmt",
        help="Output format (default: text)",
    )
    return parser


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

    try:
        ensure_rg_available()
        ignore = IgnoreRules.load(project_root, args.config)
    except (FileNotFoundError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    jars = collect_jars(project_root, ignore)
    try:
        import_index = collect_imports(src_root, project_root, ignore)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    result = analyze_jars(jars, import_index)
    result.project_root = project_root
    write_report(result, import_index, fmt=args.fmt, project_root=project_root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
