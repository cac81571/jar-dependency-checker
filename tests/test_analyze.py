from __future__ import annotations

import zipfile
from pathlib import Path

from jar_dep_check.analyze import analyze_jars
from jar_dep_check.imports import ImportHit, ImportIndex, package_matches


def _write_jar(path: Path, class_entries: list[str]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        for name in class_entries:
            zf.writestr(name, b"")


def test_package_matches_segment_boundary() -> None:
    assert package_matches("com.foo.bar", "com.foo")
    assert package_matches("com.foo", "com.foo")
    assert not package_matches("com.foobar", "com.foo")
    assert not package_matches("com.fo", "com.foo")


def test_analyze_used_and_unused(tmp_path: Path) -> None:
    used_jar = tmp_path / "used.jar"
    unused_jar = tmp_path / "unused.jar"
    _write_jar(used_jar, ["com/acme/Client.class"])
    _write_jar(unused_jar, ["org/other/Tool.class"])

    index = ImportIndex(
        hits=[
            ImportHit(
                file=tmp_path / "src" / "App.java",
                imported="com.acme.Client",
                package="com.acme",
            )
        ]
    )
    result = analyze_jars([used_jar, unused_jar], index)
    assert len(result.used) == 1
    assert result.used[0].jar == used_jar
    assert result.used[0].matched_packages == ["com.acme"]
    assert len(result.unused) == 1
    assert result.unused[0].jar == unused_jar
