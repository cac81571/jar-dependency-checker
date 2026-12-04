"""Build an index of Java imports and XML FQCN-like references via ripgrep."""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from jar_dep_check.ignore import IgnoreRules

_IMPORT_RE = re.compile(
    r"^\s*import\s+(?:static\s+)?(?P<name>[a-zA-Z_][\w.]*(?:\.\*)?)\s*;"
)

# FQCN-like: lowercase first segment, at least 3 dotted segments total.
_FQCN_RE = re.compile(r"\b(?P<name>[a-z][\w]*(?:\.[A-Za-z_][\w]*){2,})\b")

# rg pattern (no \b — ripgrep default regex; word edges checked in Python)
_RG_XML_FQCN = r"[a-z][\w]*(\.[A-Za-z_][\w]*){2,}"


@dataclass
class ImportHit:
    """One package reference in a source or XML file."""

    file: Path
    imported: str  # e.g. com.foo.Bar or com.foo.*
    package: str  # e.g. com.foo


@dataclass
class ImportIndex:
    """All package references discovered under a source root."""

    hits: list[ImportHit] = field(default_factory=list)

    def packages(self) -> set[str]:
        return {h.package for h in self.hits}

    def hits_for_jar_packages(
        self,
        jar_packages: set[str],
        *,
        limit: int | None = None,
    ) -> tuple[list[str], list[str]]:
        """Return (matched package names, matching source file paths) for a JAR.

        If limit is set, only that many unique files are returned.
        """
        matched_packages: set[str] = set()
        example_files: list[str] = []
        seen_files: set[str] = set()

        for hit in self.hits:
            jar_pkg = _matching_jar_package(hit.package, jar_packages)
            if jar_pkg is None:
                continue
            matched_packages.add(jar_pkg)
            key = str(hit.file)
            if key in seen_files:
                continue
            if limit is not None and len(example_files) >= limit:
                continue
            seen_files.add(key)
            example_files.append(key)

        return sorted(matched_packages), example_files


def ensure_rg_available() -> str:
    rg = shutil.which("rg")
    if rg is None:
        raise RuntimeError(
            "ripgrep (rg) was not found on PATH. Install ripgrep and retry."
        )
    return rg


def collect_imports(
    src_root: Path,
    project_root: Path,
    ignore: IgnoreRules,
) -> ImportIndex:
    """Collect .java imports and .xml FQCN-like references under src_root."""
    rg = ensure_rg_available()
    src = src_root.resolve()
    root = project_root.resolve()

    index = ImportIndex()
    _collect_java_imports(index, rg, src, root, ignore)
    _collect_xml_fqcns(index, rg, src, root, ignore)
    return index


def _run_rg(rg: str, args: list[str]) -> str:
    result = subprocess.run(
        [rg, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    # rg exit codes: 0=match, 1=no match, 2=error
    if result.returncode not in (0, 1):
        err = (result.stderr or "").strip() or f"exit code {result.returncode}"
        raise RuntimeError(f"ripgrep failed: {err}")
    return result.stdout


def _rel_path(file_path: Path, root: Path) -> str:
    try:
        return file_path.resolve().relative_to(root).as_posix()
    except ValueError:
        return file_path.as_posix()


def _collect_java_imports(
    index: ImportIndex,
    rg: str,
    src: Path,
    root: Path,
    ignore: IgnoreRules,
) -> None:
    stdout = _run_rg(
        rg,
        [
            "--no-heading",
            "-N",
            "--line-number",
            "-g",
            "*.java",
            "-e",
            r"^\s*import\s+",
            str(src),
        ],
    )
    for line in stdout.splitlines():
        parsed = _parse_rg_line(line, src)
        if parsed is None:
            continue
        file_path, import_stmt = parsed
        if ignore.is_ignored(_rel_path(file_path, root)):
            continue
        match = _IMPORT_RE.match(import_stmt)
        if not match:
            continue
        imported = match.group("name")
        package = _package_of_import(imported)
        if not package:
            continue
        index.hits.append(
            ImportHit(file=file_path, imported=imported, package=package)
        )


def _collect_xml_fqcns(
    index: ImportIndex,
    rg: str,
    src: Path,
    root: Path,
    ignore: IgnoreRules,
) -> None:
    stdout = _run_rg(
        rg,
        [
            "--no-heading",
            "-N",
            "--line-number",
            "-g",
            "*.xml",
            "-e",
            _RG_XML_FQCN,
            str(src),
        ],
    )
    for line in stdout.splitlines():
        parsed = _parse_rg_line(line, src)
        if parsed is None:
            continue
        file_path, content = parsed
        if ignore.is_ignored(_rel_path(file_path, root)):
            continue
        for fqcn in extract_xml_fqcns(content):
            package = _package_of_import(fqcn)
            if not package:
                continue
            index.hits.append(
                ImportHit(file=file_path, imported=fqcn, package=package)
            )


def extract_xml_fqcns(content: str) -> list[str]:
    """Extract FQCN-like names from an XML line, skipping URL/URI noise."""
    found: list[str] = []
    for match in _FQCN_RE.finditer(content):
        name = match.group("name")
        if "/" in name:
            continue
        start = match.start("name")
        before = content[:start]
        # Skip http://host... and path/.../com.foo.Bar
        if before.endswith("://") or before.endswith("/"):
            continue
        if _looks_like_uri_host(name):
            continue
        found.append(name)
    return found


def _looks_like_uri_host(name: str) -> bool:
    """Reject hosts / schema paths that lack a Class-like final segment."""
    parts = name.split(".")
    if not parts:
        return True
    last = parts[-1]
    # Real FQCNs end with a type name (typically UpperCamelCase)
    if last[:1].isupper():
        return False
    # All-lowercase dotted names are often URI hosts / schema paths
    return all(p[:1].islower() for p in parts if p)


def _parse_rg_line(line: str, src_root: Path) -> tuple[Path, str] | None:
    # Format: path:lineno:content  (Windows paths may contain drive letters)
    # Prefer splitting from the right around :digits:
    m = re.match(r"^(.*):(\d+):(.*)$", line)
    if not m:
        return None
    path_str, _lineno, content = m.group(1), m.group(2), m.group(3)
    path = Path(path_str)
    if not path.is_absolute():
        path = src_root / path
    return path, content


def _package_of_import(imported: str) -> str:
    """com.foo.Bar -> com.foo; com.foo.* -> com.foo; static method imports strip one segment."""
    if imported.endswith(".*"):
        # Wildcard import already names the package
        return imported[:-2]
    if "." not in imported:
        return ""
    return imported.rsplit(".", 1)[0]


def _matching_jar_package(import_package: str, jar_packages: set[str]) -> str | None:
    """
    Match import package against JAR packages on segment boundaries.

    An import of package P matches JAR package J if P == J or P starts with J + '.'.
    Prefer the longest matching JAR package.
    """
    best: str | None = None
    for jar_pkg in jar_packages:
        if import_package == jar_pkg or import_package.startswith(jar_pkg + "."):
            if best is None or len(jar_pkg) > len(best):
                best = jar_pkg
    return best


def package_matches(import_package: str, jar_package: str) -> bool:
    """Public helper for tests: segment-boundary package match."""
    return (
        import_package == jar_package
        or import_package.startswith(jar_package + ".")
    )
