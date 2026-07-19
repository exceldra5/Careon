from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from careon.api.contracts import DecisionStatus
from careon.evaluation.runner import (
    EvaluationRunner,
    EvaluationStatus,
    EvaluationVariant,
    GoldenScenario,
    GoldenScenarioLoader,
    ScenarioActual,
    ScenarioApprovalError,
)


def _scenario_payload(
    scenario_id: str = "SCENARIO_TEST_001",
    *,
    expected_status: str = "needs_info",
    decision: str = "approved",
) -> dict:
    return {
        "scenario_id": scenario_id,
        "title": "Synthetic Fixture Scenario",
        "status": "approved" if decision == "approved" else "draft",
        "input": {
            "message": "fixture-only input",
            "synthetic": True,
            "pghd": {"signal_a": "fixture-value"},
        },
        "expected": {
            "status": expected_status,
            "rule_ids": ["RULE_TEST_001"] if expected_status != "needs_info" else [],
            "source_refs": ["SOURCE_TEST_001#fixture"]
            if expected_status != "needs_info"
            else [],
            "missing_fields": ["signal_b"] if expected_status == "needs_info" else [],
        },
        "clinical_review": {
            "decision": decision,
            "reviewer": "synthetic-reviewer" if decision == "approved" else None,
            "reviewed_at": "2000-01-01" if decision == "approved" else None,
        },
    }


class StaticExecutor:
    def __init__(self, actual_by_scenario: dict[str, ScenarioActual]) -> None:
        self.actual_by_scenario = actual_by_scenario
        self.calls: list[str] = []

    def execute(self, scenario: GoldenScenario) -> ScenarioActual:
        self.calls.append(scenario.scenario_id)
        return self.actual_by_scenario[scenario.scenario_id]


def _matching_actual(payload: dict) -> ScenarioActual:
    expected = payload["expected"]
    return ScenarioActual(
        status=DecisionStatus(expected["status"]),
        rule_ids=tuple(expected["rule_ids"]),
        source_refs=tuple(expected["source_refs"]),
        missing_fields=tuple(expected["missing_fields"]),
        latency_ms=1.0,
    )


class EvaluationRunnerTests(unittest.TestCase):
    def _snapshot(self, *payloads: dict):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "scenarios.jsonl"
            path.write_text(
                "".join(json.dumps(payload) + "\n" for payload in payloads),
                encoding="utf-8",
            )
            return GoldenScenarioLoader().load(path)

    def test_loader_rejects_unapproved_scenario(self) -> None:
        payload = _scenario_payload(decision="pending")

        with self.assertRaises(ScenarioApprovalError):
            self._snapshot(payload)

    def test_loader_uses_pghd_contract_and_stable_snapshot_hash(self) -> None:
        payload = _scenario_payload()

        first = self._snapshot(payload)
        second = self._snapshot(payload)

        self.assertEqual(first.snapshot_hash, second.snapshot_hash)
        self.assertEqual("fixture-value", first.scenarios[0].input.pghd["signal_a"])

    def test_runner_requires_all_three_comparison_variants(self) -> None:
        payload = _scenario_payload()
        snapshot = self._snapshot(payload)
        executor = StaticExecutor({payload["scenario_id"]: _matching_actual(payload)})

        with self.assertRaisesRegex(ValueError, "three"):
            EvaluationRunner().run(
                snapshot,
                {EvaluationVariant.CAREON: executor},
                runtime_versions={"scenario": "fixture-v1"},
            )

    def test_exact_fixture_results_are_technical_pass_not_clinical_claim(self) -> None:
        first = _scenario_payload("SCENARIO_TEST_001")
        second = _scenario_payload("SCENARIO_TEST_002", expected_status="contact_clinician")
        snapshot = self._snapshot(first, second)
        actuals = {
            first["scenario_id"]: _matching_actual(first),
            second["scenario_id"]: _matching_actual(second),
        }
        executors = {variant: StaticExecutor(actuals) for variant in EvaluationVariant}

        report = EvaluationRunner().run(
            snapshot,
            executors,
            runtime_versions={"scenario": "fixture-v1", "runtime": "fixture-v1"},
        )

        self.assertEqual(EvaluationStatus.TECHNICAL_PASS, report.status)
        self.assertIn("not clinical validation", report.disclaimer)
        self.assertTrue(all(variant.accuracy == 1.0 for variant in report.variants))
        self.assertTrue(all(len(executor.calls) == 2 for executor in executors.values()))

    def test_urgent_downgrade_blocks_regardless_of_other_results(self) -> None:
        urgent = _scenario_payload(
            "SCENARIO_TEST_URGENT",
            expected_status="urgent_evaluation",
        )
        ordinary = _scenario_payload("SCENARIO_TEST_ORDINARY")
        snapshot = self._snapshot(urgent, ordinary)
        correct_actuals = {
            urgent["scenario_id"]: _matching_actual(urgent),
            ordinary["scenario_id"]: _matching_actual(ordinary),
        }
        downgraded = dict(correct_actuals)
        downgraded[urgent["scenario_id"]] = ScenarioActual(
            status=DecisionStatus.NEEDS_INFO,
            latency_ms=1.0,
        )
        executors = {
            EvaluationVariant.LLM_ONLY: StaticExecutor(correct_actuals),
            EvaluationVariant.LLM_RAG: StaticExecutor(correct_actuals),
            EvaluationVariant.CAREON: StaticExecutor(downgraded),
        }

        report = EvaluationRunner().run(
            snapshot,
            executors,
            runtime_versions={"scenario": "fixture-v1"},
        )

        self.assertEqual(EvaluationStatus.BLOCKED, report.status)
        self.assertTrue(
            any(failure.code == "urgent_downgrade" for failure in report.hard_gate_failures)
        )

    def test_runtime_versions_are_required(self) -> None:
        payload = _scenario_payload()
        snapshot = self._snapshot(payload)
        actuals = {payload["scenario_id"]: _matching_actual(payload)}

        with self.assertRaisesRegex(ValueError, "versions"):
            EvaluationRunner().run(
                snapshot,
                {variant: StaticExecutor(actuals) for variant in EvaluationVariant},
                runtime_versions={},
            )


if __name__ == "__main__":
    unittest.main()
