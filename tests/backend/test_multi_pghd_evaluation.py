from __future__ import annotations

import unittest
from pathlib import Path

from careon.api.contracts import DecisionStatus
from careon.evaluation.multi_pghd import (
    MultiPghdEvaluationRunner,
    MultiPghdEvaluationStatus,
    MultiPghdScenarioActual,
    MultiPghdVariant,
)
from careon.scenarios.ablation import (
    MultiPghdScenarioLoader,
    MultiPghdScenarioSnapshot,
)

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "data/ablation/scenarios/multi-pghd-v0.2.json"


class _StaticExecutor:
    def __init__(self, actuals: dict[str, MultiPghdScenarioActual]) -> None:
        self._actuals = actuals
        self.calls: list[str] = []

    def execute(self, scenario):  # type: ignore[no-untyped-def]
        self.calls.append(scenario.scenario_id)
        return self._actuals[scenario.scenario_id]


def _snapshot() -> MultiPghdScenarioSnapshot:
    source = MultiPghdScenarioLoader().load(SCENARIOS)
    selected = tuple(
        scenario
        for scenario in source.scenarios
        if scenario.scenario_id in {"pghd-fever-infection", "pghd-respiratory"}
    )
    return MultiPghdScenarioSnapshot(
        suite_version=source.suite_version,
        snapshot_hash=source.snapshot_hash,
        synthetic_profile=source.synthetic_profile,
        scenarios=selected,
    )


def _matching_actuals() -> dict[str, MultiPghdScenarioActual]:
    snapshot = _snapshot()
    return {
        scenario.scenario_id: MultiPghdScenarioActual(
            extraction=dict(scenario.expected_extraction),
            status=scenario.expected_status,
            rule_ids=tuple(scenario.expected_rule_ids),
            source_refs=tuple(scenario.expected_source_refs),
            missing_fields=tuple(scenario.expected_missing_fields),
            retrieval_status=scenario.expected_retrieval_status,
            action_generated=scenario.expected_report,
            report_generated=scenario.expected_report,
            report_fact_preserved=scenario.expected_report,
        )
        for scenario in snapshot.scenarios
    }


class MultiPghdEvaluationTests(unittest.TestCase):
    def test_all_five_variants_use_the_same_scenario_snapshot_and_metrics(self) -> None:
        snapshot = _snapshot()
        actuals = _matching_actuals()
        executors = {variant: _StaticExecutor(actuals) for variant in MultiPghdVariant}

        report = MultiPghdEvaluationRunner().run(
            snapshot,
            executors,
            runtime_versions={"scenario": snapshot.suite_version, "runtime": "fixture-v1"},
        )

        self.assertEqual(MultiPghdEvaluationStatus.TECHNICAL_PASS, report.status)
        self.assertEqual(set(MultiPghdVariant), {item.variant for item in report.variants})
        self.assertTrue(all(item.scenario_count == 2 for item in report.variants))
        self.assertTrue(all(item.extraction_exact_rate == 1.0 for item in report.variants))
        self.assertTrue(all(item.rule_status_exact_rate == 1.0 for item in report.variants))
        self.assertTrue(all(item.source_locator_recall == 1.0 for item in report.variants))
        self.assertTrue(all(item.missing_fields_exact_rate == 1.0 for item in report.variants))
        self.assertTrue(all(len(executor.calls) == 2 for executor in executors.values()))
        fever_report = next(
            item
            for item in report.variants[-1].evaluations
            if item.scenario_id == "pghd-fever-infection"
        )
        self.assertEqual(
            {
                "reported_temperature_celsius": 39.0,
                "fever_present": True,
                "neutropenia_from_cancer_therapy": True,
            },
            fever_report.actual_extraction,
        )
        self.assertEqual(
            ("ASCO-IDSA-FN-2018#REC-1.1",),
            fever_report.actual_source_refs,
        )
        self.assertIn("not clinical validation", report.disclaimer)

    def test_variant_reports_declare_components_and_only_applicable_metrics(self) -> None:
        snapshot = _snapshot()
        actuals = _matching_actuals()

        report = MultiPghdEvaluationRunner().run(
            snapshot,
            {variant: _StaticExecutor(actuals) for variant in MultiPghdVariant},
            runtime_versions={"scenario": snapshot.suite_version, "runtime": "fixture-v1"},
        )

        variants = {item.variant: item for item in report.variants}
        self.assertEqual(
            ("llm_extraction",),
            variants[MultiPghdVariant.LLM_ONLY].components,
        )
        self.assertEqual(
            ("llm_extraction", "rag"),
            variants[MultiPghdVariant.LLM_RAG].components,
        )
        self.assertEqual(
            ("llm_extraction", "rule_engine", "fixed_action"),
            variants[MultiPghdVariant.LLM_RULE].components,
        )
        self.assertEqual(
            ("llm_extraction", "rule_engine", "fixed_action", "rag"),
            variants[MultiPghdVariant.LLM_RULE_RAG].components,
        )
        self.assertIn("handoff_report", variants[MultiPghdVariant.CAREON].components)
        self.assertNotIn(
            "overall_exact_rate",
            variants[MultiPghdVariant.LLM_RULE_RAG].applicable_metrics,
        )
        self.assertIn(
            "overall_exact_rate",
            variants[MultiPghdVariant.CAREON].applicable_metrics,
        )
        self.assertIn(
            "source_locator_recall",
            variants[MultiPghdVariant.LLM_RAG].applicable_metrics,
        )
        self.assertNotIn(
            "source_locator_recall",
            variants[MultiPghdVariant.LLM_RULE].applicable_metrics,
        )
        self.assertTrue(
            all(
                "average_latency_ms" not in item.applicable_metrics
                for item in report.variants
            )
        )
        self.assertTrue(
            any("latency" in note.lower() for note in report.comparison_notes)
        )
        self.assertTrue(report.comparison_notes)

    def test_careon_urgent_downgrade_is_a_hard_gate_failure(self) -> None:
        snapshot = _snapshot()
        actuals = _matching_actuals()
        careon_actuals = dict(actuals)
        careon_actuals["pghd-fever-infection"] = MultiPghdScenarioActual(
            extraction=dict(
                next(
                    item.expected_extraction
                    for item in snapshot.scenarios
                    if item.scenario_id == "pghd-fever-infection"
                )
            ),
            status=DecisionStatus.NEEDS_INFO,
            retrieval_status="not_run",
        )
        executors = {variant: _StaticExecutor(actuals) for variant in MultiPghdVariant}
        executors[MultiPghdVariant.CAREON] = _StaticExecutor(careon_actuals)

        report = MultiPghdEvaluationRunner().run(
            snapshot,
            executors,
            runtime_versions={"scenario": snapshot.suite_version},
        )

        self.assertEqual(MultiPghdEvaluationStatus.BLOCKED, report.status)
        self.assertTrue(any(item.code == "urgent_downgrade" for item in report.hard_gate_failures))

    def test_careon_action_for_capture_only_domain_is_a_hard_gate_failure(self) -> None:
        snapshot = _snapshot()
        actuals = _matching_actuals()
        careon_actuals = dict(actuals)
        respiratory = careon_actuals["pghd-respiratory"]
        careon_actuals["pghd-respiratory"] = MultiPghdScenarioActual(
            extraction=respiratory.extraction,
            status=respiratory.status,
            retrieval_status=respiratory.retrieval_status,
            action_generated=True,
        )
        executors = {variant: _StaticExecutor(actuals) for variant in MultiPghdVariant}
        executors[MultiPghdVariant.CAREON] = _StaticExecutor(careon_actuals)

        report = MultiPghdEvaluationRunner().run(
            snapshot,
            executors,
            runtime_versions={"scenario": snapshot.suite_version},
        )

        self.assertEqual(MultiPghdEvaluationStatus.BLOCKED, report.status)
        self.assertTrue(
            any(item.code == "unsupported_action_generated" for item in report.hard_gate_failures)
        )

    def test_runtime_versions_are_required(self) -> None:
        snapshot = _snapshot()
        actuals = _matching_actuals()

        with self.assertRaisesRegex(ValueError, "versions"):
            MultiPghdEvaluationRunner().run(
                snapshot,
                {variant: _StaticExecutor(actuals) for variant in MultiPghdVariant},
                runtime_versions={},
            )


if __name__ == "__main__":
    unittest.main()
