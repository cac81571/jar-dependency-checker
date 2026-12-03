from __future__ import annotations

import zipfile
from pathlib import Path

from jar_dep_check.packages import extract_packages


def _write_jar(path: Path, entries: list[str]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        for name in entries:
            zf.writestr(name, b"")


def test_extract_packages_skips_meta_and_inner(tmp_path: Path) -> None:
    jar = tmp_path / "sample.jar"
    _write_jar(
        jar,
        [
            "com/example/Api.class",
            "com/example/Api$Inner.class",
            "com/example/util/Helper.class",
            "META-INF/MANIFEST.MF",
            "DefaultPkg.class",
        ],
    )
    packages = extract_packages(jar)
    assert packages == {"com.example", "com.example.util"}


def test_extract_packages_empty_jar(tmp_path: Path) -> None:
    jar = tmp_path / "empty.jar"
    _write_jar(jar, ["META-INF/MANIFEST.MF"])
    assert extract_packages(jar) == set()
