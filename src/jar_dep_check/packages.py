"""Extract Java package names from JAR files."""

from __future__ import annotations

from pathlib import Path
from zipfile import BadZipFile, ZipFile


def extract_packages(jar_path: Path) -> set[str]:
    """Return unique package names found via .class entries in the JAR."""
    packages: set[str] = set()
    try:
        with ZipFile(jar_path) as zf:
            for name in zf.namelist():
                pkg = _package_from_entry(name)
                if pkg is not None:
                    packages.add(pkg)
    except BadZipFile as exc:
        raise ValueError(f"Not a valid JAR/ZIP: {jar_path}") from exc
    return packages


def _package_from_entry(entry: str) -> str | None:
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
    # module-info / package-info still yield a package path when nested
    path_no_ext = name[: -len(".class")]
    if "/" not in path_no_ext:
        # Default package — ignore for import matching
        return None
    package_path = path_no_ext.rsplit("/", 1)[0]
    return package_path.replace("/", ".")
