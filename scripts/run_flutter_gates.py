#!/usr/bin/env python3
"""Run Flutter static analysis and tests from the repository root."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"


def main() -> int:
    flutter = shutil.which("flutter")
    if flutter is None:
        print("Flutter quality: fail (flutter executable not found)")
        return 1
    for command in ((flutter, "analyze"), (flutter, "test")):
        print(f"+ {' '.join(command)}", flush=True)
        result = subprocess.run(command, cwd=FRONTEND, check=False)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
