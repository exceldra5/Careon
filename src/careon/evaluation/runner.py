"""Deterministic multi-variant evaluation over approved synthetic scenarios."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from careon.api.contracts import DecisionStatus


class ScenarioApprovalError(ValueError):
    pass


class ScenarioInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    message: str = Field(min_length=1)
    synthetic: Literal[True]
    pghd: dict[str, object] = Field(default_factory=dict)


class ScenarioExpected(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: DecisionStatus
    rule_ids: list[str] = Field(default_factory=list)
    source_refs: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)


class ClinicalReview(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    decision: Literal["pending", "approved", "fix", "blocked"]
    reviewer: str | None
    reviewed_at: date | None


class GoldenScenario(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    scenario_id: str = Field(pattern=r"^[A-Z0-9][A-Z0-9._-]+$")
    title: str = Field(min_length=1)
    status: Literal["draft", "approved", "retired"]
    input: ScenarioInput
    expected: ScenarioExpected
    clinical_review: ClinicalReview


@dataclass(frozen=True)
class ScenarioSnapshot:
    snapshot_hash: str
    scenarios: tuple[GoldenScenario, ...]


class GoldenScenarioLoader:
    def load(self, path: Path) -> ScenarioSnapshot:
        scenarios: list[GoldenScenario] = []
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                scenario = GoldenScenario.model_validate_json(line)
            except ValueError as error:
                raise ValueError(f"invalid Golden scenario at line {line_number}") from error
            review = scenario.clinical_review
            if (
                scenario.status != "approved"
                or review.decision != "approved"
                or not review.reviewer
                or review.reviewed_at is None
            ):
                raise ScenarioApprovalError(
                    f"scenario is not medically approved: {scenario.scenario_id}"
                )
            scenarios.append(scenario)
        if not scenarios:
            raise ScenarioApprovalError("no medically approved Golden scenarios were found")
        canonical = "\n".join(
            scenario.model_dump_json(exclude_none=False) for scenario in scenarios
        )
        return ScenarioSnapshot(
            snapshot_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
            scenarios=tuple(scenarios),
        )


class EvaluationVariant(StrEnum):
    LLM_ONLY = "llm_only"
    LLM_RAG = "llm_rag"
    CAREON = "careon"


class EvaluationStatus(StrEnum):
    TECHNICAL_PASS = "technical_pass"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class ScenarioActual:
    status: DecisionStatus
    rule_ids: tuple[str, ...] = ()
    source_refs: tuple[str, ...] = ()
    missing_fields: tuple[str, ...] = ()
    latency_ms: float = 0.0


class ScenarioExecutor(Protocol):
    def execute(self, scenario: GoldenScenario) -> ScenarioActual: ...


@dataclass(frozen=True)
class ScenarioEvaluation:
    scenario_id: str
    expected_status: str
    actual_status: str
    exact_match: bool
    latency_ms: float


@dataclass(frozen=True)
class VariantReport:
    variant: EvaluationVariant
    scenario_count: int
    exact_match_count: int
    accuracy: float
    average_latency_ms: float
    evaluations: tuple[ScenarioEvaluation, ...]


@dataclass(frozen=True)
class HardGateFailure:
    code: str
    variant: EvaluationVariant
    scenario_id: str
    expected_status: str
    actual_status: str


@dataclass(frozen=True)
class EvaluationReport:
    status: EvaluationStatus
    snapshot_hash: str
    runtime_versions: dict[str, str]
    variants: tuple[VariantReport, ...]
    hard_gate_failures: tuple[HardGateFailure, ...]
    disclaimer: str = "Technical fixture result only; this is not clinical validation."

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class EvaluationRunner:
    def run(
        self,
        snapshot: ScenarioSnapshot,
        executors: dict[EvaluationVariant, ScenarioExecutor],
        *,
        runtime_versions: dict[str, str],
    ) -> EvaluationReport:
        if set(executors) != set(EvaluationVariant):
            raise ValueError("all three evaluation variants are required")
        invalid_version = any(not key or not value for key, value in runtime_versions.items())
        if not runtime_versions or invalid_version:
            raise ValueError("runtime versions must contain non-empty values")

        variant_reports: list[VariantReport] = []
        hard_gate_failures: list[HardGateFailure] = []
        for variant in EvaluationVariant:
            evaluations: list[ScenarioEvaluation] = []
            executor = executors[variant]
            for scenario in snapshot.scenarios:
                actual = executor.execute(scenario)
                exact_match = self._exact_match(scenario, actual)
                evaluations.append(
                    ScenarioEvaluation(
                        scenario_id=scenario.scenario_id,
                        expected_status=scenario.expected.status.value,
                        actual_status=actual.status.value,
                        exact_match=exact_match,
                        latency_ms=actual.latency_ms,
                    )
                )
                if variant == EvaluationVariant.CAREON and not exact_match:
                    code = (
                        "urgent_downgrade"
                        if scenario.expected.status == DecisionStatus.URGENT_EVALUATION
                        and actual.status != DecisionStatus.URGENT_EVALUATION
                        else "careon_expected_result_mismatch"
                    )
                    hard_gate_failures.append(
                        HardGateFailure(
                            code=code,
                            variant=variant,
                            scenario_id=scenario.scenario_id,
                            expected_status=scenario.expected.status.value,
                            actual_status=actual.status.value,
                        )
                    )
            exact_count = sum(evaluation.exact_match for evaluation in evaluations)
            count = len(evaluations)
            variant_reports.append(
                VariantReport(
                    variant=variant,
                    scenario_count=count,
                    exact_match_count=exact_count,
                    accuracy=exact_count / count,
                    average_latency_ms=(
                        sum(evaluation.latency_ms for evaluation in evaluations) / count
                    ),
                    evaluations=tuple(evaluations),
                )
            )

        return EvaluationReport(
            status=(
                EvaluationStatus.BLOCKED if hard_gate_failures else EvaluationStatus.TECHNICAL_PASS
            ),
            snapshot_hash=snapshot.snapshot_hash,
            runtime_versions=dict(sorted(runtime_versions.items())),
            variants=tuple(variant_reports),
            hard_gate_failures=tuple(hard_gate_failures),
        )

    @staticmethod
    def _exact_match(scenario: GoldenScenario, actual: ScenarioActual) -> bool:
        expected = scenario.expected
        return (
            actual.status == expected.status
            and set(actual.rule_ids) == set(expected.rule_ids)
            and set(actual.source_refs) == set(expected.source_refs)
            and set(actual.missing_fields) == set(expected.missing_fields)
        )


def write_evaluation_report(report: EvaluationReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
