from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from careon.api.app import AppServices, create_app
from careon.artifacts.gate import ArtifactGateResult, GateBlocker, GateStatus
from careon.audit.storage import AuditStorage
from careon.scenarios.ablation import MultiPghdScenarioError, MultiPghdScenarioLoader
from careon.sessions.storage import SessionStorage

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "data/ablation/scenarios/multi-pghd-v0.2.json"


class _BlockedGate:
    def evaluate(self, activation_manifest_path):  # type: ignore[no-untyped-def]
        del activation_manifest_path
        return ArtifactGateResult(
            status=GateStatus.CONFIGURATION_BLOCKED,
            blockers=(GateBlocker(code="activation_manifest_missing"),),
        )


class MultiPghdScenarioLoaderTests(unittest.TestCase):
    def test_repository_scenario_source_covers_multi_pghd_and_regression_groups(self) -> None:
        snapshot = MultiPghdScenarioLoader().load(SCENARIOS)

        self.assertEqual("multi-pghd-v0.2-ablation", snapshot.suite_version)
        self.assertEqual("PROFILE_MULTI_PGHD_001", snapshot.synthetic_profile.fixture_id)
        self.assertEqual(54, snapshot.synthetic_profile.age_years)
        self.assertEqual("10^9/L", snapshot.synthetic_profile.anc.unit)
        self.assertEqual("10^9/L", snapshot.synthetic_profile.platelet.unit)
        self.assertEqual(34, len(snapshot.scenarios))
        self.assertEqual(
            {"multi_pghd", "fever_infection_regression"},
            {scenario.scenario_group for scenario in snapshot.scenarios},
        )
        self.assertTrue(all(scenario.synthetic for scenario in snapshot.scenarios))
        self.assertTrue(all(scenario.messages for scenario in snapshot.scenarios))
        self.assertTrue(
            all(scenario.expected_extraction is not None for scenario in snapshot.scenarios)
        )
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
        expected_fields = {
            field for scenario in snapshot.scenarios for field in scenario.expected_extraction
        }
        self.assertTrue(
            {
                "hematuria_present",
                "hematochezia_present",
                "vomiting_present",
                "oral_ulcer_present",
            }.issubset(expected_fields)
        )
        negative_neutropenia = next(
            scenario
            for scenario in snapshot.scenarios
            if scenario.scenario_id == "negative-neutropenia"
        )
        self.assertEqual("abstain", negative_neutropenia.expected_status.value)
        self.assertEqual([], negative_neutropenia.expected_missing_fields)
        self.assertEqual(
            "부정 응답으로 관련 규칙 분기 종료",
            negative_neutropenia.expected_flow,
        )
        terminal_scenarios = {
            scenario.scenario_id: scenario
            for scenario in snapshot.scenarios
            if scenario.scenario_id
            in {
                "explicit-fever-absence",
                "unsupported-headache",
                "uncertain-neutropenia",
            }
        }
        self.assertEqual(3, len(terminal_scenarios))
        self.assertTrue(
            all(
                scenario.expected_status.value == "abstain" and not scenario.expected_missing_fields
                for scenario in terminal_scenarios.values()
            )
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


class MultiPghdScenarioApiTests(unittest.TestCase):
    def test_api_serves_the_exact_validated_scenario_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database_url = f"sqlite:///{root / 'careon.db'}"
            session_storage = SessionStorage(database_url)
            audit_storage = AuditStorage(database_url)
            session_storage.initialize()
            audit_storage.initialize()
            snapshot = MultiPghdScenarioLoader().load(SCENARIOS)
            client = TestClient(
                create_app(
                    AppServices(
                        session_storage=session_storage,
                        audit_storage=audit_storage,
                        artifact_gate=_BlockedGate(),
                        activation_manifest_path=root / "missing.json",
                        scenario_snapshot=snapshot,
                    )
                )
            )
            try:
                response = client.get("/api/v1/ablation/scenarios")

                self.assertEqual(200, response.status_code)
                self.assertEqual(snapshot.suite_version, response.json()["suite_version"])
                self.assertEqual(snapshot.snapshot_hash, response.json()["snapshot_hash"])
                self.assertEqual(
                    snapshot.synthetic_profile.model_dump(mode="json"),
                    response.json()["synthetic_profile"],
                )
                self.assertEqual(34, len(response.json()["scenarios"]))
                self.assertEqual(
                    "pghd-fever-infection",
                    response.json()["scenarios"][0]["scenario_id"],
                )
                health = client.get("/health")
                self.assertEqual(200, health.status_code)
                self.assertEqual(
                    snapshot.suite_version,
                    health.json()["scenario_suite_version"],
                )
                self.assertEqual(
                    snapshot.snapshot_hash,
                    health.json()["scenario_snapshot_hash"],
                )
            finally:
                client.close()
                session_storage.close()
                audit_storage.close()


if __name__ == "__main__":
    unittest.main()
