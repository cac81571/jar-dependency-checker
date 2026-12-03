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


def _sample_project(tmp_path: Path) -> Path:
    project = tmp_path / "app"
    (project / "src").mkdir(parents=True)
    (project / "lib").mkdir()
    _write_jar(project / "lib" / "acme.jar", ["com/acme/Client.class"])
    _write_jar(project / "lib" / "unused.jar", ["org/unused/Tool.class"])
    (project / "src" / "App.java").write_text(
        "import com.acme.Client;\npublic class App {}\n",
        encoding="utf-8",
    )
    (project / "src" / "Other.java").write_text(
        "import com.acme.Client;\npublic class Other {}\n",
        encoding="utf-8",
    )
    return project


def test_cli_tsv_file(tmp_path: Path, capsys: pytest.CaptureFixture[str], rg_available: None) -> None:
    project = _sample_project(tmp_path)
    code = main([str(project), "--format", "tsv-file"])
    assert code == 0
    lines = [ln for ln in capsys.readouterr().out.splitlines() if ln != ""]
    assert lines[0] == "jar_file\tjar_dir\tstatus\tmatched_packages\tfiles\terror"
    used_rows = [ln for ln in lines[1:] if ln.startswith("acme.jar\tlib/\tused\t")]
    assert len(used_rows) == 2
    assert any("src/App.java" in ln for ln in used_rows)
    assert any("src/Other.java" in ln for ln in used_rows)
    assert any(ln.startswith("unused.jar\tlib/\tunused\t") for ln in lines[1:])


def test_cli_tsv_jar(tmp_path: Path, capsys: pytest.CaptureFixture[str], rg_available: None) -> None:
    project = _sample_project(tmp_path)
    code = main([str(project), "--format", "tsv-jar"])
    assert code == 0
    lines = [ln for ln in capsys.readouterr().out.splitlines() if ln != ""]
    used_rows = [ln for ln in lines[1:] if ln.startswith("acme.jar\tlib/\tused\t")]
    assert len(used_rows) == 1
    assert "src/App.java" in used_rows[0] and "src/Other.java" in used_rows[0]


def test_cli_max_files(tmp_path: Path, capsys: pytest.CaptureFixture[str], rg_available: None) -> None:
    project = _sample_project(tmp_path)
    code = main([str(project), "--format", "tsv-file", "--max-files", "1"])
    assert code == 0
    lines = [ln for ln in capsys.readouterr().out.splitlines() if ln != ""]
    used_rows = [ln for ln in lines[1:] if ln.startswith("acme.jar\tlib/\tused\t")]
    assert len(used_rows) == 1


def test_cli_jar_option_filters_to_specified(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], rg_available: None
) -> None:
    project = _sample_project(tmp_path)
    only = project / "lib" / "acme.jar"
    code = main([str(project), "--format", "json", "--jar", str(only)])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["summary"]["jars_total"] == 1
    assert data["summary"]["used"] == 1
    assert data["summary"]["unused"] == 0
    assert data["used"][0]["jar"] == "lib/acme.jar"


def test_cli_jar_option_missing_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], rg_available: None
) -> None:
    project = _sample_project(tmp_path)
    code = main([str(project), "--jar", str(project / "lib" / "missing.jar")])
    assert code == 2
    assert "JAR file not found" in capsys.readouterr().err


def test_cli_jar_option_basename_matches_all(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], rg_available: None
) -> None:
    project = _sample_project(tmp_path)
    (project / "vendor").mkdir()
    _write_jar(project / "vendor" / "acme.jar", ["com/other/X.class"])

    code = main([str(project), "--format", "json", "--jar", "acme.jar"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["summary"]["jars_total"] == 2
    jars = sorted(u["jar"] for u in data["used"] + data["unused"])
    assert jars == ["lib/acme.jar", "vendor/acme.jar"]


def test_cli_jar_option_basename_missing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], rg_available: None
) -> None:
    project = _sample_project(tmp_path)
    code = main([str(project), "--jar", "missing.jar"])
    assert code == 2
    assert "no JAR named 'missing.jar'" in capsys.readouterr().err
