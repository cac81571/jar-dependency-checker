"""Build a standalone jar-dep-check.exe with PyInstaller."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    spec = ROOT / "jar-dep-check.spec"
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", str(spec)]
    print("Running:", " ".join(cmd))
    subprocess.check_call(cmd, cwd=ROOT)
    out = ROOT / "dist" / ("jar-dep-check.exe" if sys.platform == "win32" else "jar-dep-check")
    print(f"Built: {out}")
    print("Note: ripgrep (rg) must still be available on PATH when running the exe.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
