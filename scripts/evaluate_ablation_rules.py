#!/usr/bin/env python3
"""Evaluate a synthetic observation with the reviewerless ablation Rule Set."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from careon.rules.ablation import AblationArtifactError, AblationRuleSetLoader
from careon.rules.engine import DeterministicRuleEngine

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data/evidence/manifest/ablation/fever-infection-v0.1.json"
DEFAULT_RULES = ROOT / "_workspace/fever-infection-clinical-rules-v0.1-ablation.json"


def evaluate_synthetic_observation(
    observation_path: Path,
    rules_path: Path,
    manifest_path: Path,
) -> dict[str, Any]:
    try:
        payload = json.loads(observation_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise AblationArtifactError("synthetic observation could not be loaded") from error
    if not isinstance(payload, dict) or payload.get("synthetic") is not True:
        raise AblationArtifactError("ablation input must explicitly declare synthetic: true")
    observation = payload.get("observation")
    if not isinstance(observation, dict):
        raise AblationArtifactError("ablation input requires an observation object")

    ruleset = AblationRuleSetLoader().load(rules_path, manifest_path)
    evaluation = DeterministicRuleEngine().evaluate(observation, ruleset)
    return {
        "execution_mode": "ablation",
        "synthetic": True,
        "ruleset_version": evaluation.ruleset_version,
        "status": evaluation.status.value,
        "fixed_message_id": evaluation.fixed_message_id,
        "missing_fields": list(evaluation.missing_fields),
        "abstention_reason": evaluation.abstention_reason,
        "blockers": list(evaluation.blocker_codes),
        "hits": [
            {
                "rule_id": hit.rule_id,
                "rule_version": hit.rule_version,
                "result": hit.result.value,
                "priority": hit.priority,
                "fixed_message_id": hit.fixed_message_id,
                "source_refs": list(hit.source_refs),
            }
            for hit in evaluation.hits
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observation", type=Path)
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    arguments = parser.parse_args()

    result = evaluate_synthetic_observation(
        arguments.observation,
        arguments.rules,
        arguments.manifest,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
