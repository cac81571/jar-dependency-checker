from __future__ import annotations

import zipfile
from pathlib import Path

from jar_dep_check.analyze import analyze_jars
from jar_dep_check.imports import ImportHit, ImportIndex, matching_jar_class, package_matches


def _write_jar(path: Path, class_entries: list[str]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        for name in class_entries:
            zf.writestr(name, b"")


def test_package_matches_segment_boundary() -> None:
    assert package_matches("com.foo.bar", "com.foo")
    assert package_matches("com.foo", "com.foo")
    assert not package_matches("com.foobar", "com.foo")
    assert not package_matches("com.fo", "com.foo")


def test_matching_jar_class_exact_and_static() -> None:
    classes = {"com.acme.Client", "org.junit.Assert"}
    assert matching_jar_class("com.acme.Client", classes) == "com.acme.Client"
    assert matching_jar_class("org.junit.Assert.assertEquals", classes) == "org.junit.Assert"
    assert matching_jar_class("org.junit.Assert.*", classes) == "org.junit.Assert"
    assert matching_jar_class("com.acme.*", classes) == "com.acme.*"
    assert matching_jar_class("com.other.Missing", classes) is None
    assert matching_jar_class("org.other.*", classes) is None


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
    assert result.used[0].matched_classes == ["com.acme.Client"]
    assert len(result.unused) == 1
    assert result.unused[0].jar == unused_jar


def test_analyze_same_package_different_classes(tmp_path: Path) -> None:
    """Class-level match: same package in two JARs does not mark both USED."""
    client_jar = tmp_path / "client.jar"
    other_jar = tmp_path / "other.jar"
    _write_jar(client_jar, ["com/acme/Client.class"])
    _write_jar(other_jar, ["com/acme/Unused.class"])

    index = ImportIndex(
        hits=[
            ImportHit(
                file=tmp_path / "src" / "App.java",
                imported="com.acme.Client",
                package="com.acme",
            )
        ]
    )
    result = analyze_jars([client_jar, other_jar], index)
    assert [u.jar for u in result.used] == [client_jar]
    assert [u.jar for u in result.unused] == [other_jar]


def test_analyze_package_wildcard(tmp_path: Path) -> None:
    jar = tmp_path / "util.jar"
    _write_jar(jar, ["com/acme/util/Strings.class", "com/acme/util/Nums.class"])
    index = ImportIndex(
        hits=[
            ImportHit(
                file=tmp_path / "src" / "App.java",
                imported="com.acme.util.*",
                package="com.acme.util",
            )
        ]
    )
    result = analyze_jars([jar], index)
    assert result.used[0].matched_classes == ["com.acme.util.*"]
