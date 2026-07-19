"""Deterministic Rule/RAG comparison over synthetic ablation cases."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from enum import StrEnum
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, JsonValue, ValidationError

from careon.api.contracts import DecisionStatus
from careon.rag.pipeline import RetrievalResult, RetrievalStatus
from careon.rules.engine import DeterministicRuleEngine, RuleSet


class AblationSuiteError(ValueError):
    """Raised when a technical ablation suite violates its scope contract."""


class AblationExpected(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rule_status: DecisionStatus
    rule_ids: list[str] = Field(default_factory=list)
    retrieval_status: RetrievalStatus
    source_refs: list[str] = Field(default_factory=list)


class AblationCase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str = Field(pattern=r"^[A-Z0-9][A-Z0-9._-]+$")
    synthetic: Literal[True]
    observation: dict[str, JsonValue] = Field(default_factory=dict)
    query: str = Field(min_length=1)
    expected: AblationExpected


@dataclass(frozen=True)
class AblationSuiteSnapshot:
    suite_version: str
    snapshot_hash: str
    cases: tuple[AblationCase, ...]


class AblationSuiteLoader:
    def load(self, path: Path) -> AblationSuiteSnapshot:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise AblationSuiteError("ablation suite could not be loaded") from error
        if not isinstance(payload, dict):
            raise AblationSuiteError("ablation suite root must be an object")
        suite_version = payload.get("suite_version")
        if not isinstance(suite_version, str) or not suite_version.endswith("-ablation"):
            raise AblationSuiteError("suite version must be explicitly marked ablation")
        raw_cases = payload.get("cases")
        if not isinstance(raw_cases, list) or not raw_cases:
            raise AblationSuiteError("ablation suite requires synthetic cases")
        try:
            cases = tuple(AblationCase.model_validate(item) for item in raw_cases)
        except ValidationError as error:
            raise AblationSuiteError("ablation suite contains an invalid case") from error
        case_ids = [case.case_id for case in cases]
        if len(set(case_ids)) != len(case_ids):
            raise AblationSuiteError("ablation case IDs must be unique")

        canonical = json.dumps(
            {
                "suite_version": suite_version,
                "cases": [case.model_dump(mode="json") for case in cases],
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        return AblationSuiteSnapshot(
            suite_version=suite_version,
            snapshot_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
            cases=cases,
        )


class AblationVariant(StrEnum):
    RULE_ONLY = "rule_only"
    RAG_ONLY = "rag_only"
    RULE_RAG = "rule_rag"


class AblationEvaluationStatus(StrEnum):
    TECHNICAL_PASS = "technical_pass"
    FIX = "fix"


class AblationRetriever(Protocol):
    def retrieve_candidate(
        self,
        index_id: str,
        query: str,
        top_k: int = 3,
        min_score: float = 0.1,
    ) -> RetrievalResult: ...


@dataclass(frozen=True)
class AblationCaseEvaluation:
    case_id: str
    expected_rule_status: str
    actual_rule_status: str
    expected_rule_ids: tuple[str, ...]
    actual_rule_ids: tuple[str, ...]
    expected_retrieval_status: str
    actual_retrieval_status: str
    expected_source_refs: tuple[str, ...]
    retrieved_source_refs: tuple[str, ...]
    rule_pass: bool
    rag_pass: bool
    combined_pass: bool


@dataclass(frozen=True)
class AblationVariantSummary:
    variant: AblationVariant
    case_count: int
    passed_count: int
    pass_rate: float


@dataclass(frozen=True)
class AblationEvaluationReport:
    status: AblationEvaluationStatus
    suite_version: str
    snapshot_hash: str
    runtime_versions: dict[str, str]
    summaries: tuple[AblationVariantSummary, ...]
    cases: tuple[AblationCaseEvaluation, ...]
    disclaimer: str = "Technical ablation result only; this is not clinical validation."

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class AblationEvaluationRunner:
    def run(
        self,
        snapshot: AblationSuiteSnapshot,
        *,
        ruleset: RuleSet,
        retriever: AblationRetriever,
        index_id: str,
        runtime_versions: dict[str, str],
        top_k: int = 3,
        min_score: float = 0.1,
    ) -> AblationEvaluationReport:
        invalid_version = any(not key or not value for key, value in runtime_versions.items())
        if not runtime_versions or invalid_version:
            raise ValueError("runtime versions must contain non-empty values")
        if not ruleset.version.endswith("-ablation"):
            raise ValueError("evaluation requires an ablation ruleset")

        engine = DeterministicRuleEngine()
        evaluations: list[AblationCaseEvaluation] = []
        for case in snapshot.cases:
            rule_evaluation = engine.evaluate(dict(case.observation), ruleset)
            retrieval = retriever.retrieve_candidate(
                index_id,
                case.query,
                top_k=top_k,
                min_score=min_score,
            )
            actual_rule_ids = tuple(hit.rule_id for hit in rule_evaluation.hits)
            retrieved_source_refs = tuple(
                dict.fromkeys(match.chunk.locator for match in retrieval.matches)
            )
            expected = case.expected
            rule_pass = rule_evaluation.status == expected.rule_status and set(
                actual_rule_ids
            ) == set(expected.rule_ids)
            rag_pass = retrieval.status == expected.retrieval_status and set(
                expected.source_refs
            ).issubset(retrieved_source_refs)
            evaluations.append(
                AblationCaseEvaluation(
                    case_id=case.case_id,
                    expected_rule_status=expected.rule_status.value,
                    actual_rule_status=rule_evaluation.status.value,
                    expected_rule_ids=tuple(expected.rule_ids),
                    actual_rule_ids=actual_rule_ids,
                    expected_retrieval_status=expected.retrieval_status.value,
                    actual_retrieval_status=retrieval.status.value,
                    expected_source_refs=tuple(expected.source_refs),
                    retrieved_source_refs=retrieved_source_refs,
                    rule_pass=rule_pass,
                    rag_pass=rag_pass,
                    combined_pass=rule_pass and rag_pass,
                )
            )

        summaries = tuple(self._summary(variant, tuple(evaluations)) for variant in AblationVariant)
        status = (
            AblationEvaluationStatus.TECHNICAL_PASS
            if all(summary.pass_rate == 1.0 for summary in summaries)
            else AblationEvaluationStatus.FIX
        )
        return AblationEvaluationReport(
            status=status,
            suite_version=snapshot.suite_version,
            snapshot_hash=snapshot.snapshot_hash,
            runtime_versions=dict(sorted(runtime_versions.items())),
            summaries=summaries,
            cases=tuple(evaluations),
        )

    @staticmethod
    def _summary(
        variant: AblationVariant,
        evaluations: tuple[AblationCaseEvaluation, ...],
    ) -> AblationVariantSummary:
        passes = {
            AblationVariant.RULE_ONLY: lambda item: item.rule_pass,
            AblationVariant.RAG_ONLY: lambda item: item.rag_pass,
            AblationVariant.RULE_RAG: lambda item: item.combined_pass,
        }
        passed_count = sum(bool(passes[variant](evaluation)) for evaluation in evaluations)
        case_count = len(evaluations)
        return AblationVariantSummary(
            variant=variant,
            case_count=case_count,
            passed_count=passed_count,
            pass_rate=passed_count / case_count,
        )


def write_ablation_report(report: AblationEvaluationReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


__all__ = [
    "AblationEvaluationRunner",
    "AblationEvaluationStatus",
    "AblationSuiteError",
    "AblationSuiteLoader",
    "AblationVariant",
    "write_ablation_report",
]
