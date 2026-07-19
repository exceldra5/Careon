#!/usr/bin/env python3
"""Run the deterministic local quality gate used by CI."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def quality_commands(python: str) -> tuple[tuple[str, ...], ...]:
    return (
        (python, "scripts/validate_harness.py"),
        (python, "scripts/check_repository_safety.py"),
        (python, "-m", "ruff", "check", "src", "tests", "scripts"),
        (python, "-m", "ruff", "format", "--check", "src", "tests", "scripts"),
        (
            python,
            "-m",
            "pytest",
            "--cov=careon",
            "--cov-report=term-missing",
            "--cov-fail-under=80",
        ),
        (python, "scripts/run_flutter_gates.py"),
    )


def main() -> int:
    for command in quality_commands(sys.executable):
        print(f"+ {' '.join(command)}", flush=True)
        result = subprocess.run(command, cwd=ROOT, check=False)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
