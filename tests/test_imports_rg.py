from __future__ import annotations

from pathlib import Path

import pytest

from jar_dep_check.ignore import IgnoreRules
from jar_dep_check.imports import (
    collect_imports,
    ensure_rg_available,
    extract_xml_fqcns,
)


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


def test_extract_xml_fqcns_keeps_class_refs() -> None:
    line = '<component class="org.jboss.seam.bpm.Jbpm"/>'
    assert extract_xml_fqcns(line) == ["org.jboss.seam.bpm.Jbpm"]
    batch = (
        '<bean class="org.springframework.batch.item.file.FlatFileItemReader"/>'
    )
    assert extract_xml_fqcns(batch) == [
        "org.springframework.batch.item.file.FlatFileItemReader"
    ]


def test_extract_xml_fqcns_skips_urls() -> None:
    line = (
        'xmlns:batch="http://www.springframework.org/schema/batch" '
        'xsi:schemaLocation="http://www.springframework.org/schema/batch '
        'http://www.springframework.org/schema/batch/spring-batch.xsd"'
    )
    assert extract_xml_fqcns(line) == []


def test_collect_xml_fqcns_via_rg(tmp_path: Path, rg_available: None) -> None:
    src = tmp_path / "src"
    (src / "WEB-INF").mkdir(parents=True)
    (src / "WEB-INF" / "components.xml").write_text(
        "\n".join(
            [
                '<?xml version="1.0"?>',
                "<components",
                '  xmlns="http://jboss.org/schema/seam/components"',
                '  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">',
                '  <component class="org.jboss.seam.bpm.Jbpm"/>',
                "</components>",
                "",
            ]
        ),
        encoding="utf-8",
    )
    (src / "App.java").write_text("public class App {}\n", encoding="utf-8")
    index = collect_imports(tmp_path, tmp_path, IgnoreRules.load(tmp_path))
    assert any(h.imported == "org.jboss.seam.bpm.Jbpm" for h in index.hits)
    assert "org.jboss.seam.bpm" in index.packages()
