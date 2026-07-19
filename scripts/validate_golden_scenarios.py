#!/usr/bin/env python3
"""Validate that a JSONL snapshot contains only medically approved synthetic scenarios."""

from __future__ import annotations

import argparse
from pathlib import Path

from careon.evaluation.runner import GoldenScenarioLoader, ScenarioApprovalError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario_file", type=Path)
    arguments = parser.parse_args()
    try:
        snapshot = GoldenScenarioLoader().load(arguments.scenario_file)
    except (OSError, ValueError, ScenarioApprovalError) as error:
        print(f"Golden scenario readiness: blocked ({error})")
        return 1
    print(f"Golden scenario structure: pass ({len(snapshot.scenarios)} scenarios)")
    print(f"Snapshot SHA-256: {snapshot.snapshot_hash}")
    print("Result scope: technical structure only; not clinical validation")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
