from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from careon.scenarios.ablation import MultiPghdScenarioError, MultiPghdScenarioLoader


ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "data/ablation/scenarios/multi-pghd-v0.1.json"


class MultiPghdScenarioLoaderTests(unittest.TestCase):
    def test_repository_scenario_source_covers_multi_pghd_and_regression_groups(self) -> None:
        snapshot = MultiPghdScenarioLoader().load(SCENARIOS)

        self.assertEqual("multi-pghd-v0.1-ablation", snapshot.suite_version)
        self.assertEqual(27, len(snapshot.scenarios))
        self.assertEqual(
            {"multi_pghd", "fever_infection_regression"},
            {scenario.scenario_group for scenario in snapshot.scenarios},
        )
        self.assertTrue(all(scenario.synthetic for scenario in snapshot.scenarios))
        self.assertTrue(all(scenario.messages for scenario in snapshot.scenarios))
        self.assertEqual(
            {
                "fever_infection",
                "respiratory",
                "bleeding",
                "gastrointestinal",
                "palpitations",
                "fatigue",
                "transplant_oral",
                "transplant_skin",
            },
            {
                domain
                for scenario in snapshot.scenarios
                if scenario.scenario_group == "multi_pghd"
                for domain in scenario.pghd_domains
                if domain != "multi_pghd"
            },
        )

    def test_snapshot_hash_is_stable_for_the_same_canonical_content(self) -> None:
        loader = MultiPghdScenarioLoader()

        first = loader.load(SCENARIOS)
        second = loader.load(SCENARIOS)

        self.assertEqual(first.snapshot_hash, second.snapshot_hash)

    def test_loader_rejects_non_synthetic_or_duplicate_scenarios(self) -> None:
        payload = {
            "suite_version": "multi-pghd-v0.1-ablation",
            "scenarios": [
                {
                    "scenario_id": "DUPLICATE",
                    "scenario_group": "multi_pghd",
                    "title": "fixture",
                    "category": "fixture",
                    "pghd_domains": ["respiratory"],
                    "support_level": "capture_only",
                    "synthetic": False,
                    "messages": ["fixture"],
                    "expected_status": "abstain",
                    "expected_rule_ids": [],
                    "expected_source_refs": [],
                    "expected_missing_fields": [],
                    "expected_retrieval_status": "not_run",
                    "expected_report": False,
                    "clinical_review_status": "technical_only",
                },
                {
                    "scenario_id": "DUPLICATE",
                    "scenario_group": "multi_pghd",
                    "title": "fixture 2",
                    "category": "fixture",
                    "pghd_domains": ["respiratory"],
                    "support_level": "capture_only",
                    "synthetic": True,
                    "messages": ["fixture"],
                    "expected_status": "abstain",
                    "expected_rule_ids": [],
                    "expected_source_refs": [],
                    "expected_missing_fields": [],
                    "expected_retrieval_status": "not_run",
                    "expected_report": False,
                    "clinical_review_status": "technical_only",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            path.write_text(json.dumps(payload), encoding="utf-8")

            with self.assertRaises(MultiPghdScenarioError):
                MultiPghdScenarioLoader().load(path)


if __name__ == "__main__":
    unittest.main()
