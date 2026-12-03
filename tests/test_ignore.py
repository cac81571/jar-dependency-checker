from __future__ import annotations

from pathlib import Path

from jar_dep_check.ignore import IgnoreRules


def test_default_ignores_build(tmp_path: Path) -> None:
    rules = IgnoreRules.load(tmp_path)
    assert rules.is_ignored("build/lib/foo.jar")
    assert rules.is_ignored("target/foo.jar")
    assert not rules.is_ignored("lib/foo.jar")


def test_custom_ignore_file(tmp_path: Path) -> None:
    config = tmp_path / ".jar-dep-ignore"
    config.write_text("# comment\nlib/vendor/\n*.bak\n", encoding="utf-8")
    rules = IgnoreRules.load(tmp_path)
    assert rules.is_ignored("lib/vendor/a.jar")
    assert rules.is_ignored("old.bak")
    assert not rules.is_ignored("lib/other/a.jar")
