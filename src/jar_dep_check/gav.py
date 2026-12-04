"""Extract Maven GAV coordinates and SHA-1 from JAR files."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile, ZipFile


@dataclass(frozen=True)
class Gav:
    """Maven groupId / artifactId / version."""

    group_id: str
    artifact_id: str
    version: str

    def is_empty(self) -> bool:
        return not self.group_id and not self.artifact_id and not self.version


@dataclass
class JarGavResult:
    """GAV extraction outcome for one JAR."""

    jar: Path
    gavs: list[Gav]
    sha1: str = ""
    error: str | None = None


def sha1_file(path: Path) -> str:
    """Return lowercase hex SHA-1 of the file contents (Maven Central checksum)."""
    digest = hashlib.sha1()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def extract_gavs(jar_path: Path) -> list[Gav]:
    """Read all META-INF/maven/**/pom.properties GAV entries from a JAR.

    Raises ValueError if the file is not a valid ZIP/JAR.
    """
    gavs: list[Gav] = []
    try:
        with ZipFile(jar_path) as zf:
            for name in zf.namelist():
                entry = name.replace("\\", "/")
                if not _is_pom_properties(entry):
                    continue
                with zf.open(name) as raw:
                    text = raw.read().decode("utf-8", errors="replace")
                gav = _parse_pom_properties(text)
                if gav is not None and not gav.is_empty():
                    gavs.append(gav)
    except BadZipFile as exc:
        raise ValueError(f"Not a valid JAR/ZIP: {jar_path}") from exc
    return gavs


def analyze_jar_gavs(jars: list[Path]) -> list[JarGavResult]:
    """Extract SHA-1 and GAVs for each JAR; bad ZIPs become error results."""
    results: list[JarGavResult] = []
    for jar in jars:
        try:
            sha1 = sha1_file(jar)
        except OSError as exc:
            results.append(
                JarGavResult(jar=jar, gavs=[], sha1="", error=f"cannot read JAR: {exc}")
            )
            continue
        try:
            gavs = extract_gavs(jar)
            results.append(JarGavResult(jar=jar, gavs=gavs, sha1=sha1))
        except ValueError as exc:
            results.append(JarGavResult(jar=jar, gavs=[], sha1=sha1, error=str(exc)))
    return results


def _is_pom_properties(entry: str) -> bool:
    if not entry.startswith("META-INF/maven/"):
        return False
    return entry.endswith("/pom.properties") or entry == "META-INF/maven/pom.properties"


def _parse_pom_properties(text: str) -> Gav | None:
    """Parse groupId / artifactId / version from properties text."""
    values: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("!"):
            continue
        if "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        key = key.strip()
        value = value.strip()
        if key in ("groupId", "artifactId", "version"):
            values[key] = value
    if not values:
        return None
    return Gav(
        group_id=values.get("groupId", ""),
        artifact_id=values.get("artifactId", ""),
        version=values.get("version", ""),
    )
