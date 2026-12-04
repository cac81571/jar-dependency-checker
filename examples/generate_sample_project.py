"""Generate examples/sample-ant-project with stub JARs for manual CLI trials."""

from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "sample-ant-project"


def write_jar(
    path: Path,
    entries: list[str],
    *,
    pom_properties: list[tuple[str, str]] | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\n\n")
        for entry in entries:
            zf.writestr(entry, b"")
        for prop_path, text in pom_properties or []:
            zf.writestr(prop_path, text.encode("utf-8"))


def main() -> None:
    (ROOT / "src/com/example/app").mkdir(parents=True, exist_ok=True)
    (ROOT / "lib/optional").mkdir(parents=True, exist_ok=True)
    (ROOT / "build/lib").mkdir(parents=True, exist_ok=True)

    (ROOT / "src/com/example/app/App.java").write_text(
        "\n".join(
            [
                "package com.example.app;",
                "",
                "import com.acme.Client;",
                "import com.acme.util.Strings;",
                "import org.apache.commons.lang3.StringUtils;",
                "",
                "public class App {",
                "    public static void main(String[] args) {",
                '        Client c = new Client();',
                '        System.out.println(Strings.upper("hi"));',
                '        System.out.println(StringUtils.trim("  x  "));',
                "    }",
                "}",
                "",
            ]
        ),
        encoding="utf-8",
    )

    (ROOT / "src/com/example/app/Helper.java").write_text(
        "\n".join(
            [
                "package com.example.app;",
                "",
                "import com.acme.Client;",
                "",
                "public class Helper {",
                "    public Client create() {",
                "        return new Client();",
                "    }",
                "}",
                "",
            ]
        ),
        encoding="utf-8",
    )

    (ROOT / ".jar-dep-ignore").write_text(
        "# sample excludes\nlib/optional/\n",
        encoding="utf-8",
    )

    (ROOT / "build.xml").write_text(
        "\n".join(
            [
                '<?xml version="1.0" encoding="UTF-8"?>',
                '<project name="sample-ant-app" default="jar">',
                '  <property name="src" location="src"/>',
                '  <property name="lib" location="lib"/>',
                "  <!-- Stub Ant project for jar-dep-check demos. -->",
                "</project>",
                "",
            ]
        ),
        encoding="utf-8",
    )

    (ROOT / "src/WEB-INF").mkdir(parents=True, exist_ok=True)
    (ROOT / "src/WEB-INF/components.xml").write_text(
        "\n".join(
            [
                '<?xml version="1.0" encoding="UTF-8"?>',
                "<components",
                '    xmlns="http://jboss.org/schema/seam/components"',
                '    xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">',
                "  <!-- XML-only reference (no Java import) for demo. -->",
                '  <component class="org.jboss.seam.bpm.Jbpm"/>',
                "</components>",
                "",
            ]
        ),
        encoding="utf-8",
    )

    (ROOT / "README.md").write_text(
        "\n".join(
            [
                "# sample-ant-project",
                "",
                "Manual trial fixture for `jar-dep-check`.",
                "",
                "Expected roughly:",
                "",
                "- **USED**: `lib/acme-client.jar`, `lib/commons-lang3-stub.jar`",
                "  (Java imports), `lib/seam-stub.jar` (XML FQCN in `src/WEB-INF/components.xml`)",
                "- **UNUSED**: `lib/unused-logging.jar`",
                "- **Excluded**: `lib/optional/` (via `.jar-dep-ignore`), `build/` (default)",
                "",
                "```bash",
                "jar-dep-check examples/sample-ant-project",
                "jar-dep-gav examples/sample-ant-project --format tsv",
                "```",
                "",
            ]
        ),
        encoding="utf-8",
    )

    write_jar(
        ROOT / "lib/acme-client.jar",
        ["com/acme/Client.class", "com/acme/util/Strings.class"],
        pom_properties=[
            (
                "META-INF/maven/com.acme/acme-client/pom.properties",
                "groupId=com.acme\nartifactId=acme-client\nversion=1.0.0\n",
            )
        ],
    )
    write_jar(
        ROOT / "lib/commons-lang3-stub.jar",
        [
            "org/apache/commons/lang3/StringUtils.class",
            "org/apache/commons/lang3/ObjectUtils.class",
        ],
        pom_properties=[
            (
                "META-INF/maven/org.apache.commons/commons-lang3/pom.properties",
                "groupId=org.apache.commons\nartifactId=commons-lang3\nversion=3.12.0\n",
            )
        ],
    )
    write_jar(
        ROOT / "lib/unused-logging.jar",
        ["com/example/logging/Logger.class"],
    )
    write_jar(
        ROOT / "lib/seam-stub.jar",
        ["org/jboss/seam/bpm/Jbpm.class"],
    )
    write_jar(
        ROOT / "lib/optional/legacy-ui.jar",
        ["com/legacy/ui/Window.class"],
    )
    write_jar(
        ROOT / "build/lib/app-output.jar",
        ["com/example/app/App.class"],
    )

    print(f"Generated {ROOT}")


if __name__ == "__main__":
    main()
