from __future__ import annotations

from pathlib import Path

from jar_dep_check.collector import collect_jars
from jar_dep_check.ignore import IgnoreRules


def test_collect_skips_ignored_dirs(tmp_path: Path) -> None:
    (tmp_path / "lib").mkdir()
    (tmp_path / "build" / "lib").mkdir(parents=True)
    keep = tmp_path / "lib" / "keep.jar"
    skip = tmp_path / "build" / "lib" / "skip.jar"
    keep.write_bytes(b"PK")
    skip.write_bytes(b"PK")

    jars = collect_jars(tmp_path, IgnoreRules.load(tmp_path))
    assert jars == [keep]
