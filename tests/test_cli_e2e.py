from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from jar_dep_check.cli import main
from jar_dep_check.imports import ensure_rg_available


@pytest.fixture(scope="module")
def rg_available() -> None:
    try:
        ensure_rg_available()
    except RuntimeError:
        pytest.skip("ripgrep (rg) not on PATH")


def _write_jar(path: Path, classes: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as zf:
        for name in classes:
            zf.writestr(name, b"")


def test_cli_json_output(tmp_path: Path, capsys: pytest.CaptureFixture[str], rg_available: None) -> None:
    project = tmp_path / "app"
    (project / "src").mkdir(parents=True)
    (project / "lib").mkdir()
    (project / "build" / "lib").mkdir(parents=True)

    _write_jar(project / "lib" / "acme.jar", ["com/acme/Client.class"])
    _write_jar(project / "lib" / "unused.jar", ["org/unused/Tool.class"])
    _write_jar(project / "build" / "lib" / "built.jar", ["com/built/X.class"])

    (project / "src" / "App.java").write_text(
        "import com.acme.Client;\npublic class App {}\n",
        encoding="utf-8",
    )

    code = main([str(project), "--format", "json"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["summary"]["used"] == 1
    assert data["summary"]["unused"] == 1
    assert data["summary"]["jars_total"] == 2  # build/ excluded
    assert data["used"][0]["jar"] == "lib/acme.jar"
    assert data["unused"][0]["jar"] == "lib/unused.jar"
