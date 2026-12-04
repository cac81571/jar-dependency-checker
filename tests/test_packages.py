from __future__ import annotations

import zipfile
from pathlib import Path

from jar_dep_check.packages import extract_classes, extract_packages


def _write_jar(path: Path, entries: list[str]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        for name in entries:
            zf.writestr(name, b"")


def test_extract_classes_skips_meta_and_inner(tmp_path: Path) -> None:
    jar = tmp_path / "sample.jar"
    _write_jar(
        jar,
        [
            "com/example/Api.class",
            "com/example/Api$Inner.class",
            "com/example/util/Helper.class",
            "com/example/package-info.class",
            "META-INF/MANIFEST.MF",
            "DefaultPkg.class",
        ],
    )
    classes = extract_classes(jar)
    assert classes == {"com.example.Api", "com.example.util.Helper"}
    assert extract_packages(jar) == {"com.example", "com.example.util"}


def test_extract_classes_empty_jar(tmp_path: Path) -> None:
    jar = tmp_path / "empty.jar"
    _write_jar(jar, ["META-INF/MANIFEST.MF"])
    assert extract_classes(jar) == set()
    assert extract_packages(jar) == set()
