"""Concrete local executors for the three multi-PGHD ablation variants."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from time import perf_counter
from typing import TypeVar
from uuid import uuid4

from pydantic import BaseModel

from careon.api.contracts import DecisionStatus, SyntheticPatientProfile
from careon.evaluation.multi_pghd import MultiPghdScenarioActual
from careon.llm.providers import (
    ProviderUnavailable,
    StructuredOutputInvalid,
    StructuredProvider,
    StructuredRequest,
)
from careon.rag.inspector import VectorInspectorUnavailable, VectorSearchView
from careon.rag.providers import EmbeddingProviderError
from careon.reports.ablation import AblationTimelineEntry
from careon.rules.engine import DeterministicRuleEngine, RuleEvaluation, RuleSet
from careon.scenarios.ablation import MultiPghdScenario
from careon.sessions.ablation import (
    EXTRACTION_SYSTEM_PROMPT,
    AblationDemoProcessor,
    FeverInfectionExtraction,
    _normalize_explicit_facts,
)

EVALUATION_EXTRACTION_FIXTURE_KEY = "multi-pghd-evaluation-extraction-v0.1"
EVALUATION_CONTEXT_VERSION = "message-only-v0.1"
_TEXT_ONLY_FIELDS = frozenset({"symptom_onset_text", "symptom_duration_text"})
_OutputModel = TypeVar("_OutputModel", bound=BaseModel)


class MemoizingStructuredProvider:
    """Reuse identical local structured generations across ablation variants."""

    def __init__(self, delegate: StructuredProvider) -> None:
        self._delegate = delegate
        self._cache: dict[tuple[str, str | None, type[BaseModel]], BaseModel] = {}

    def generate(
        self,
        request: StructuredRequest,
        output_model: type[_OutputModel],
    ) -> _OutputModel:
        key = (request.input_text, request.system_prompt, output_model)
        cached = self._cache.get(key)
        if cached is None:
            cached = self._delegate.generate(request, output_model)
            self._cache[key] = cached
        return output_model.model_validate(cached.model_dump())


@dataclass(frozen=True)
class ScenarioExtraction:
    values: dict[str, object]
    latency_ms: float


class CachedScenarioExtraction:
    """Run one conservative structured extraction and share it across baselines."""

    def __init__(self, provider: StructuredProvider) -> None:
        self._provider = provider
        self._cache: dict[str, ScenarioExtraction] = {}

    def extract(self, scenario: MultiPghdScenario) -> ScenarioExtraction:
        cached = self._cache.get(scenario.scenario_id)
        if cached is not None:
            return cached
        input_text = "\n".join(scenario.messages)
        started = perf_counter()
        try:
            extraction = self._provider.generate(
                StructuredRequest(
                    trace_id=uuid4(),
                    synthetic=True,
                    input_text=input_text,
                    fixture_key=EVALUATION_EXTRACTION_FIXTURE_KEY,
                    system_prompt=EXTRACTION_SYSTEM_PROMPT,
                ),
                FeverInfectionExtraction,
            )
            extraction = _normalize_explicit_facts(extraction, input_text)
            values = sparse_extraction(extraction)
        except (ProviderUnavailable, StructuredOutputInvalid):
            values = {}
        result = ScenarioExtraction(
            values=values,
            latency_ms=(perf_counter() - started) * 1000,
        )
        self._cache[scenario.scenario_id] = result
        return result


class LlmOnlyScenarioExecutor:
    """Extraction-only baseline; it is forbidden from emitting clinical actions."""

    def __init__(self, extraction: CachedScenarioExtraction) -> None:
        self._extraction = extraction

    def execute(self, scenario: MultiPghdScenario) -> MultiPghdScenarioActual:
        extracted = self._extraction.extract(scenario)
        return MultiPghdScenarioActual(
            extraction=dict(extracted.values),
            status=DecisionStatus.ABSTAIN,
            latency_ms=extracted.latency_ms,
        )


class _AblationSearcher:
    def search(
        self,
        query: str,
        *,
        top_k: int = 3,
        min_score: float = 0.1,
        applicable_rule_ids: tuple[str, ...] = (),
    ) -> VectorSearchView: ...


class LlmRagScenarioExecutor:
    """Extraction and retrieval baseline without Rule or action generation."""

    def __init__(
        self,
        extraction: CachedScenarioExtraction,
        searcher: _AblationSearcher,
        *,
        top_k: int = 5,
        min_score: float = 0.1,
    ) -> None:
        self._extraction = extraction
        self._searcher = searcher
        self._top_k = top_k
        self._min_score = min_score

    def execute(self, scenario: MultiPghdScenario) -> MultiPghdScenarioActual:
        extracted = self._extraction.extract(scenario)
        started = perf_counter()
        try:
            retrieval = self._searcher.search(
                "\n".join(scenario.messages),
                top_k=self._top_k,
                min_score=self._min_score,
                applicable_rule_ids=(),
            )
            status = retrieval.status
            source_refs = tuple(dict.fromkeys(match.locator for match in retrieval.matches))
        except (
            VectorInspectorUnavailable,
            EmbeddingProviderError,
            OSError,
            RuntimeError,
        ):
            status = "unavailable"
            source_refs = ()
        return MultiPghdScenarioActual(
            extraction=dict(extracted.values),
            status=DecisionStatus.ABSTAIN,
            source_refs=source_refs,
            retrieval_status=status,
            latency_ms=extracted.latency_ms + (perf_counter() - started) * 1000,
        )


class LlmRuleScenarioExecutor:
    """Shared extraction plus deterministic Rule Engine, without RAG or reporting."""

    def __init__(
        self,
        extraction: CachedScenarioExtraction,
        ruleset: RuleSet,
    ) -> None:
        self._extraction = extraction
        self._ruleset = ruleset
        self._engine = DeterministicRuleEngine()

    def execute(self, scenario: MultiPghdScenario) -> MultiPghdScenarioActual:
        extracted = self._extraction.extract(scenario)
        started = perf_counter()
        evaluation = self._evaluate(extracted.values)
        return MultiPghdScenarioActual(
            extraction=dict(extracted.values),
            status=evaluation.status,
            rule_ids=tuple(hit.rule_id for hit in evaluation.hits),
            missing_fields=evaluation.missing_fields,
            retrieval_status="not_run",
            action_generated=evaluation.fixed_message_id is not None,
            latency_ms=extracted.latency_ms + (perf_counter() - started) * 1000,
        )

    def _evaluate(self, values: dict[str, object]) -> RuleEvaluation:
        extraction = FeverInfectionExtraction.model_validate(values)
        observation = extraction.rule_observation()
        if not observation:
            return RuleEvaluation(
                status=DecisionStatus.ABSTAIN,
                ruleset_version=self._ruleset.version,
                abstention_reason="no_explicit_rule_signal",
            )
        return self._engine.evaluate(observation, self._ruleset)


class LlmRuleRagScenarioExecutor(LlmRuleScenarioExecutor):
    """Shared extraction, deterministic Rule Engine, and rule-scoped RAG."""

    def __init__(
        self,
        extraction: CachedScenarioExtraction,
        ruleset: RuleSet,
        searcher: _AblationSearcher,
        *,
        top_k: int = 5,
        min_score: float = 0.1,
    ) -> None:
        super().__init__(extraction, ruleset)
        self._searcher = searcher
        self._top_k = top_k
        self._min_score = min_score

    def execute(self, scenario: MultiPghdScenario) -> MultiPghdScenarioActual:
        extracted = self._extraction.extract(scenario)
        started = perf_counter()
        evaluation = self._evaluate(extracted.values)
        rule_ids = tuple(hit.rule_id for hit in evaluation.hits)
        retrieval_status = "not_run"
        source_refs: tuple[str, ...] = ()
        if evaluation.status not in {DecisionStatus.NEEDS_INFO, DecisionStatus.ABSTAIN}:
            try:
                retrieval = self._searcher.search(
                    "\n".join(scenario.messages),
                    top_k=self._top_k,
                    min_score=self._min_score,
                    applicable_rule_ids=rule_ids,
                )
                retrieval_status = retrieval.status
                source_refs = tuple(
                    dict.fromkeys(match.locator for match in retrieval.matches)
                )
            except (
                VectorInspectorUnavailable,
                EmbeddingProviderError,
                OSError,
                RuntimeError,
            ):
                retrieval_status = "unavailable"
        return MultiPghdScenarioActual(
            extraction=dict(extracted.values),
            status=evaluation.status,
            rule_ids=rule_ids,
            source_refs=source_refs,
            missing_fields=evaluation.missing_fields,
            retrieval_status=retrieval_status,
            action_generated=evaluation.fixed_message_id is not None,
            latency_ms=extracted.latency_ms + (perf_counter() - started) * 1000,
        )


class CareonScenarioExecutor:
    """Run message-language scenarios without silently applying a visit record.

    A patient profile may be supplied for a dedicated context-aware scenario suite.
    The shared multi-PGHD language suite intentionally defaults to an empty profile so
    its extraction and follow-up expectations are determined only by its messages.
    """

    def __init__(
        self,
        processor: AblationDemoProcessor,
        patient_profile: SyntheticPatientProfile | None = None,
    ) -> None:
        self._processor = processor
        self._patient_profile = patient_profile or SyntheticPatientProfile()

    def execute(self, scenario: MultiPghdScenario) -> MultiPghdScenarioActual:
        started = perf_counter()
        previous_extraction: FeverInfectionExtraction | None = None
        previous_timeline: tuple[AblationTimelineEntry, ...] = ()
        pending_field: str | None = None
        result = None
        base_time = datetime(2026, 1, 1, 9, 0, tzinfo=UTC)
        for index, message in enumerate(scenario.messages):
            result = self._processor.process(
                message,
                trace_id=uuid4(),
                previous_extraction=previous_extraction,
                pending_field=pending_field,
                retrieval_query="\n".join(scenario.messages[: index + 1]),
                conversation_messages=tuple(scenario.messages[: index + 1]),
                patient_profile=self._patient_profile,
                previous_timeline=previous_timeline,
                observed_at=base_time + timedelta(minutes=index),
            )
            previous_extraction = result.extraction
            previous_timeline = (*previous_timeline, result.timeline_entry)
            pending_field = (
                result.follow_up_question.field if result.follow_up_question is not None else None
            )
        if result is None:
            raise ValueError("scenario must contain at least one message")

        extraction = sparse_extraction(result.extraction) if result.extraction is not None else {}
        report_preserved = False
        if result.handoff_report is not None:
            final_report_pghd = result.handoff_report.timeline[-1].structured_pghd
            report_preserved = (
                all(
                    final_report_pghd.get(field) == value
                    for field, value in scenario.expected_extraction.items()
                )
                and result.handoff_report.conversation == tuple(scenario.messages)
                and result.handoff_report.patient_profile == self._patient_profile
                and bool(result.handoff_report.versions.get("vector_index"))
            )
        return MultiPghdScenarioActual(
            extraction=extraction,
            status=result.status,
            rule_ids=tuple(hit.rule_id for hit in result.rule_hits),
            source_refs=tuple(dict.fromkeys(match.locator for match in result.matches)),
            missing_fields=(
                (result.follow_up_question.field,) if result.follow_up_question is not None else ()
            ),
            retrieval_status=result.retrieval_status,
            action_generated=result.action is not None,
            report_generated=result.handoff_report is not None,
            report_fact_preserved=report_preserved,
            latency_ms=(perf_counter() - started) * 1000,
        )


def sparse_extraction(
    extraction: FeverInfectionExtraction,
) -> dict[str, object]:
    return {
        field: value
        for field, value in extraction.model_dump().items()
        if field not in _TEXT_ONLY_FIELDS and value is not None
    }


__all__ = [
    "CachedScenarioExtraction",
    "CareonScenarioExecutor",
    "EVALUATION_CONTEXT_VERSION",
    "EVALUATION_EXTRACTION_FIXTURE_KEY",
    "LlmOnlyScenarioExecutor",
    "LlmRagScenarioExecutor",
    "LlmRuleRagScenarioExecutor",
    "LlmRuleScenarioExecutor",
    "MemoizingStructuredProvider",
    "sparse_extraction",
]
