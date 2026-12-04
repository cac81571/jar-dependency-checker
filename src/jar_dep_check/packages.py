"""Extract Java class (FQCN) and package names from JAR files."""

from __future__ import annotations

from pathlib import Path
from zipfile import BadZipFile, ZipFile


def extract_classes(jar_path: Path) -> set[str]:
    """Return unique top-level class FQCNs found via .class entries in the JAR."""
    classes: set[str] = set()
    try:
        with ZipFile(jar_path) as zf:
            for name in zf.namelist():
                fqcn = _class_from_entry(name)
                if fqcn is not None:
                    classes.add(fqcn)
    except BadZipFile as exc:
        raise ValueError(f"Not a valid JAR/ZIP: {jar_path}") from exc
    return classes


def extract_packages(jar_path: Path) -> set[str]:
    """Return unique package names derived from top-level classes in the JAR."""
    return {fqcn.rsplit(".", 1)[0] for fqcn in extract_classes(jar_path)}


def _class_from_entry(entry: str) -> str | None:
    # Normalize separators
    name = entry.replace("\\", "/")
    if not name.endswith(".class"):
        return None
    if name.startswith("META-INF/"):
        return None
    # Skip nested / inner classes
    simple = name.rsplit("/", 1)[-1]
    if "$" in simple:
        return None
    path_no_ext = name[: -len(".class")]
    if "/" not in path_no_ext:
        # Default package — ignore for import matching
        return None
    simple_name = path_no_ext.rsplit("/", 1)[-1]
    if simple_name in ("package-info", "module-info"):
        return None
    return path_no_ext.replace("/", ".")
