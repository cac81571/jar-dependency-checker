from __future__ import annotations

from pathlib import Path

import pytest

from jar_dep_check.ignore import IgnoreRules
from jar_dep_check.imports import collect_imports, ensure_rg_available


@pytest.fixture(scope="module")
def rg_available() -> None:
    try:
        ensure_rg_available()
    except RuntimeError:
        pytest.skip("ripgrep (rg) not on PATH")


def test_collect_imports_via_rg(tmp_path: Path, rg_available: None) -> None:
    src = tmp_path / "src"
    src.mkdir()
    java = src / "App.java"
    java.write_text(
        "\n".join(
            [
                "package app;",
                "import com.acme.Client;",
                "import static org.junit.Assert.assertEquals;",
                "import com.acme.util.*;",
                "public class App {}",
            ]
        ),
        encoding="utf-8",
    )
    index = collect_imports(tmp_path, tmp_path, IgnoreRules.load(tmp_path))
    packages = index.packages()
    assert "com.acme" in packages
    # static import of a method: one segment stripped -> org.junit.Assert
    assert any(h.package == "org.junit.Assert" for h in index.hits)
    assert any(h.imported == "com.acme.util.*" for h in index.hits)
    assert "com.acme.util" in packages
