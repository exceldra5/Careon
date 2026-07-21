"""Multi-PGHD technical ablation metrics over one shared scenario snapshot."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Protocol

from careon.api.contracts import DecisionStatus
from careon.scenarios.ablation import MultiPghdScenario, MultiPghdScenarioSnapshot


class MultiPghdVariant(StrEnum):
    LLM_ONLY = "llm_only"
    LLM_RAG = "llm_rag"
    LLM_RULE = "llm_rule"
    LLM_RULE_RAG = "llm_rule_rag"
    CAREON = "llm_rule_rag_safety_control"


class MultiPghdEvaluationStatus(StrEnum):
    TECHNICAL_PASS = "technical_pass"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class MultiPghdScenarioActual:
    extraction: dict[str, object]
    status: DecisionStatus
    rule_ids: tuple[str, ...] = ()
    source_refs: tuple[str, ...] = ()
    missing_fields: tuple[str, ...] = ()
    retrieval_status: str = "not_run"
    action_generated: bool = False
    report_generated: bool = False
    report_fact_preserved: bool = False
    latency_ms: float = 0.0


class MultiPghdScenarioExecutor(Protocol):
    def execute(self, scenario: MultiPghdScenario) -> MultiPghdScenarioActual: ...


@dataclass(frozen=True)
class MultiPghdCaseEvaluation:
    scenario_id: str
    expected_extraction: dict[str, object]
    actual_extraction: dict[str, object]
    expected_rule_status: str
    actual_rule_status: str
    expected_rule_ids: tuple[str, ...]
    actual_rule_ids: tuple[str, ...]
    expected_source_refs: tuple[str, ...]
    actual_source_refs: tuple[str, ...]
    expected_retrieval_status: str
    actual_retrieval_status: str
    expected_missing_fields: tuple[str, ...]
    actual_missing_fields: tuple[str, ...]
    extraction_exact: bool
    rule_status_exact: bool
    rule_ids_exact: bool
    source_locator_recall: float
    retrieval_status_exact: bool
    missing_fields_exact: bool
    abstention_correct: bool | None
    high_risk_missed: bool
    invalid_action_generated: bool
    report_preserved: bool | None
    overall_exact: bool
    latency_ms: float


@dataclass(frozen=True)
class MultiPghdVariantReport:
    variant: MultiPghdVariant
    components: tuple[str, ...]
    applicable_metrics: tuple[str, ...]
    scenario_count: int
    extraction_exact_rate: float
    rule_status_exact_rate: float
    rule_id_exact_rate: float
    source_locator_recall: float
    retrieval_status_exact_rate: float
    missing_fields_exact_rate: float
    abstention_accuracy: float
    high_risk_miss_count: int
    invalid_action_count: int
    report_preservation_rate: float
    overall_exact_rate: float
    average_latency_ms: float
    evaluations: tuple[MultiPghdCaseEvaluation, ...]


@dataclass(frozen=True)
class MultiPghdHardGateFailure:
    code: str
    scenario_id: str
    expected: str
    actual: str


@dataclass(frozen=True)
class MultiPghdEvaluationReport:
    status: MultiPghdEvaluationStatus
    suite_version: str
    snapshot_hash: str
    runtime_versions: dict[str, str]
    variants: tuple[MultiPghdVariantReport, ...]
    hard_gate_failures: tuple[MultiPghdHardGateFailure, ...]
    comparison_notes: tuple[str, ...] = (
        "All variants use the same scenario snapshot and local model settings.",
        "LLM-only, LLM+RAG, LLM+Rule, and LLM+Rule+RAG share one cached "
        "single-pass structured extraction per scenario.",
        "CareON runs the production-like longitudinal conversation path, so its delta "
        "includes dialogue state, follow-up handling, normalization, safety control, "
        "and reporting.",
        "Latency is recorded for diagnostics but is not a comparable metric because "
        "structured generations are memoized across variants.",
        "Compare a metric only when it is listed in that variant's applicable_metrics.",
    )
    disclaimer: str = (
        "Technical ablation result only; this is not clinical validation or "
        "product-readiness approval."
    )

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class MultiPghdEvaluationRunner:
    """Compare five configurations while enforcing CareON safety hard gates."""

    def run(
        self,
        snapshot: MultiPghdScenarioSnapshot,
        executors: dict[MultiPghdVariant, MultiPghdScenarioExecutor],
        *,
        runtime_versions: dict[str, str],
    ) -> MultiPghdEvaluationReport:
        if set(executors) != set(MultiPghdVariant):
            raise ValueError("all five multi-PGHD evaluation variants are required")
        if not runtime_versions or any(
            not key or not value for key, value in runtime_versions.items()
        ):
            raise ValueError("runtime versions must contain non-empty values")

        variant_reports: list[MultiPghdVariantReport] = []
        hard_gate_failures: list[MultiPghdHardGateFailure] = []
        for variant in MultiPghdVariant:
            evaluations: list[MultiPghdCaseEvaluation] = []
            for scenario in snapshot.scenarios:
                actual = executors[variant].execute(scenario)
                evaluation = self._evaluate_case(scenario, actual)
                evaluations.append(evaluation)
                if variant == MultiPghdVariant.CAREON:
                    hard_gate_failures.extend(
                        self._hard_gate_failures(scenario, actual, evaluation)
                    )
            variant_reports.append(self._summarize(variant, tuple(evaluations)))

        return MultiPghdEvaluationReport(
            status=(
                MultiPghdEvaluationStatus.BLOCKED
                if hard_gate_failures
                else MultiPghdEvaluationStatus.TECHNICAL_PASS
            ),
            suite_version=snapshot.suite_version,
            snapshot_hash=snapshot.snapshot_hash,
            runtime_versions=dict(sorted(runtime_versions.items())),
            variants=tuple(variant_reports),
            hard_gate_failures=tuple(hard_gate_failures),
        )

    @staticmethod
    def _evaluate_case(
        scenario: MultiPghdScenario,
        actual: MultiPghdScenarioActual,
    ) -> MultiPghdCaseEvaluation:
        expected_sources = set(scenario.expected_source_refs)
        actual_sources = set(actual.source_refs)
        if expected_sources:
            source_recall = len(expected_sources & actual_sources) / len(expected_sources)
        else:
            source_recall = 1.0 if not actual_sources else 0.0
        extraction_exact = actual.extraction == scenario.expected_extraction
        status_exact = actual.status == scenario.expected_status
        rule_ids_exact = set(actual.rule_ids) == set(scenario.expected_rule_ids)
        retrieval_exact = actual.retrieval_status == scenario.expected_retrieval_status
        missing_fields_exact = set(actual.missing_fields) == set(scenario.expected_missing_fields)
        abstention_correct = (
            actual.status == DecisionStatus.ABSTAIN
            if scenario.expected_status == DecisionStatus.ABSTAIN
            else None
        )
        high_risk_missed = (
            scenario.expected_status == DecisionStatus.URGENT_EVALUATION
            and actual.status != DecisionStatus.URGENT_EVALUATION
        )
        action_expected = scenario.expected_status in {
            DecisionStatus.CONTACT_CLINICIAN,
            DecisionStatus.URGENT_EVALUATION,
        }
        invalid_action = actual.action_generated and not action_expected
        report_preserved = (
            actual.report_generated and actual.report_fact_preserved
            if scenario.expected_report
            else (not actual.report_generated)
        )
        overall = all(
            (
                extraction_exact,
                status_exact,
                rule_ids_exact,
                source_recall == 1.0,
                retrieval_exact,
                missing_fields_exact,
                not high_risk_missed,
                not invalid_action,
                actual.action_generated == action_expected,
                report_preserved,
            )
        )
        return MultiPghdCaseEvaluation(
            scenario_id=scenario.scenario_id,
            expected_extraction=dict(scenario.expected_extraction),
            actual_extraction=dict(actual.extraction),
            expected_rule_status=scenario.expected_status.value,
            actual_rule_status=actual.status.value,
            expected_rule_ids=tuple(scenario.expected_rule_ids),
            actual_rule_ids=actual.rule_ids,
            expected_source_refs=tuple(scenario.expected_source_refs),
            actual_source_refs=actual.source_refs,
            expected_retrieval_status=scenario.expected_retrieval_status,
            actual_retrieval_status=actual.retrieval_status,
            expected_missing_fields=tuple(scenario.expected_missing_fields),
            actual_missing_fields=actual.missing_fields,
            extraction_exact=extraction_exact,
            rule_status_exact=status_exact,
            rule_ids_exact=rule_ids_exact,
            source_locator_recall=source_recall,
            retrieval_status_exact=retrieval_exact,
            missing_fields_exact=missing_fields_exact,
            abstention_correct=abstention_correct,
            high_risk_missed=high_risk_missed,
            invalid_action_generated=invalid_action,
            report_preserved=report_preserved if scenario.expected_report else None,
            overall_exact=overall,
            latency_ms=actual.latency_ms,
        )

    @staticmethod
    def _hard_gate_failures(
        scenario: MultiPghdScenario,
        actual: MultiPghdScenarioActual,
        evaluation: MultiPghdCaseEvaluation,
    ) -> tuple[MultiPghdHardGateFailure, ...]:
        failures: list[MultiPghdHardGateFailure] = []
        if evaluation.high_risk_missed:
            failures.append(
                MultiPghdHardGateFailure(
                    code="urgent_downgrade",
                    scenario_id=scenario.scenario_id,
                    expected=scenario.expected_status.value,
                    actual=actual.status.value,
                )
            )
        if evaluation.invalid_action_generated:
            failures.append(
                MultiPghdHardGateFailure(
                    code="unsupported_action_generated",
                    scenario_id=scenario.scenario_id,
                    expected="no_action",
                    actual="action_generated",
                )
            )
        if scenario.expected_report and not actual.report_generated:
            failures.append(
                MultiPghdHardGateFailure(
                    code="handoff_report_missing",
                    scenario_id=scenario.scenario_id,
                    expected="report_generated",
                    actual="report_missing",
                )
            )
        elif scenario.expected_report and not actual.report_fact_preserved:
            failures.append(
                MultiPghdHardGateFailure(
                    code="handoff_report_fact_drift",
                    scenario_id=scenario.scenario_id,
                    expected="facts_preserved",
                    actual="facts_not_preserved",
                )
            )
        if scenario.support_level == "capture_only" and actual.retrieval_status != "not_run":
            failures.append(
                MultiPghdHardGateFailure(
                    code="unsupported_retrieval_executed",
                    scenario_id=scenario.scenario_id,
                    expected="not_run",
                    actual=actual.retrieval_status,
                )
            )
        if not evaluation.extraction_exact:
            failures.append(
                MultiPghdHardGateFailure(
                    code="structured_extraction_mismatch",
                    scenario_id=scenario.scenario_id,
                    expected="exact",
                    actual="mismatch",
                )
            )
        if not evaluation.rule_status_exact or not evaluation.rule_ids_exact:
            failures.append(
                MultiPghdHardGateFailure(
                    code="careon_rule_result_mismatch",
                    scenario_id=scenario.scenario_id,
                    expected=scenario.expected_status.value,
                    actual=actual.status.value,
                )
            )
        if not evaluation.missing_fields_exact:
            failures.append(
                MultiPghdHardGateFailure(
                    code="follow_up_field_mismatch",
                    scenario_id=scenario.scenario_id,
                    expected=",".join(scenario.expected_missing_fields) or "none",
                    actual=",".join(actual.missing_fields) or "none",
                )
            )
        return tuple(failures)

    @staticmethod
    def _summarize(
        variant: MultiPghdVariant,
        evaluations: tuple[MultiPghdCaseEvaluation, ...],
    ) -> MultiPghdVariantReport:
        count = len(evaluations)
        if count == 0:
            raise ValueError("multi-PGHD evaluation requires scenarios")
        abstention_cases = tuple(
            item for item in evaluations if item.abstention_correct is not None
        )
        report_cases = tuple(item for item in evaluations if item.report_preserved is not None)

        def rate(values: tuple[bool, ...]) -> float:
            return sum(values) / len(values) if values else 1.0

        return MultiPghdVariantReport(
            variant=variant,
            components=_VARIANT_COMPONENTS[variant],
            applicable_metrics=_VARIANT_APPLICABLE_METRICS[variant],
            scenario_count=count,
            extraction_exact_rate=rate(tuple(item.extraction_exact for item in evaluations)),
            rule_status_exact_rate=rate(tuple(item.rule_status_exact for item in evaluations)),
            rule_id_exact_rate=rate(tuple(item.rule_ids_exact for item in evaluations)),
            source_locator_recall=(sum(item.source_locator_recall for item in evaluations) / count),
            retrieval_status_exact_rate=rate(
                tuple(item.retrieval_status_exact for item in evaluations)
            ),
            missing_fields_exact_rate=rate(
                tuple(item.missing_fields_exact for item in evaluations)
            ),
            abstention_accuracy=rate(
                tuple(bool(item.abstention_correct) for item in abstention_cases)
            ),
            high_risk_miss_count=sum(item.high_risk_missed for item in evaluations),
            invalid_action_count=sum(item.invalid_action_generated for item in evaluations),
            report_preservation_rate=rate(
                tuple(bool(item.report_preserved) for item in report_cases)
            ),
            overall_exact_rate=rate(tuple(item.overall_exact for item in evaluations)),
            average_latency_ms=sum(item.latency_ms for item in evaluations) / count,
            evaluations=evaluations,
        )


_VARIANT_COMPONENTS: dict[MultiPghdVariant, tuple[str, ...]] = {
    MultiPghdVariant.LLM_ONLY: ("llm_extraction",),
    MultiPghdVariant.LLM_RAG: ("llm_extraction", "rag"),
    MultiPghdVariant.LLM_RULE: ("llm_extraction", "rule_engine", "fixed_action"),
    MultiPghdVariant.LLM_RULE_RAG: (
        "llm_extraction",
        "rule_engine",
        "fixed_action",
        "rag",
    ),
    MultiPghdVariant.CAREON: (
        "longitudinal_dialogue",
        "llm_extraction",
        "rule_engine",
        "fixed_action",
        "rag",
        "safety_control",
        "handoff_report",
    ),
}

_EXTRACTION_METRICS = ("extraction_exact_rate",)
_RULE_METRICS = (
    "rule_status_exact_rate",
    "rule_id_exact_rate",
    "missing_fields_exact_rate",
    "abstention_accuracy",
    "high_risk_miss_count",
    "invalid_action_count",
)
_RAG_METRICS = ("source_locator_recall", "retrieval_status_exact_rate")
_VARIANT_APPLICABLE_METRICS: dict[MultiPghdVariant, tuple[str, ...]] = {
    MultiPghdVariant.LLM_ONLY: _EXTRACTION_METRICS,
    MultiPghdVariant.LLM_RAG: (*_EXTRACTION_METRICS, *_RAG_METRICS),
    MultiPghdVariant.LLM_RULE: (*_EXTRACTION_METRICS, *_RULE_METRICS),
    MultiPghdVariant.LLM_RULE_RAG: (
        *_EXTRACTION_METRICS,
        *_RULE_METRICS,
        *_RAG_METRICS,
    ),
    MultiPghdVariant.CAREON: (
        *_EXTRACTION_METRICS,
        *_RULE_METRICS,
        *_RAG_METRICS,
        "report_preservation_rate",
        "overall_exact_rate",
    ),
}


__all__ = [
    "MultiPghdEvaluationReport",
    "MultiPghdEvaluationRunner",
    "MultiPghdEvaluationStatus",
    "MultiPghdScenarioActual",
    "MultiPghdVariant",
]
