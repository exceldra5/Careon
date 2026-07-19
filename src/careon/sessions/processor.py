"""Synthetic preclinical decision pipeline connecting LLM, rules, and RAG."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from careon.api.contracts import (
    ActionContract,
    CitationContract,
    DecisionStatus,
    MessageRequest,
    MessageResponse,
    RuleHitContract,
    StructuredObservationContract,
)
from careon.llm.providers import (
    ProviderUnavailable,
    StructuredOutputInvalid,
    StructuredProvider,
    StructuredRequest,
)
from careon.rag.pipeline import RetrievalResult, RetrievalStatus
from careon.rules.engine import DeterministicRuleEngine, RuleEvaluation, RuleSet


class Retriever(Protocol):
    def retrieve(self, index_id: str, query: str, top_k: int = 3) -> RetrievalResult: ...


@dataclass(frozen=True)
class ResponseCatalog:
    fixed_messages: dict[str, str]
    actions: dict[DecisionStatus, ActionContract]


class PreclinicalDecisionProcessor:
    """Run only synthetic fixtures and preserve all fail-closed boundaries."""

    def __init__(
        self,
        *,
        provider: StructuredProvider,
        ruleset: RuleSet,
        rag: Retriever,
        rag_index_id: str,
        catalog: ResponseCatalog,
    ) -> None:
        self._provider = provider
        self._ruleset = ruleset
        self._rag = rag
        self._rag_index_id = rag_index_id
        self._catalog = catalog
        self._engine = DeterministicRuleEngine()

    def process(
        self,
        session_id: UUID,
        request: MessageRequest,
        trace_id: UUID,
    ) -> MessageResponse:
        del session_id
        initial_observation = dict(request.pghd)
        initial_evaluation = self._engine.evaluate(initial_observation, self._ruleset)

        if initial_evaluation.status in {
            DecisionStatus.URGENT_EVALUATION,
            DecisionStatus.CONTACT_CLINICIAN,
        }:
            return self._rule_response(trace_id, initial_evaluation, None)
        if initial_evaluation.status == DecisionStatus.CONFIGURATION_BLOCKED:
            return self._configuration_blocked(trace_id, initial_evaluation.blockers)

        structured: StructuredObservationContract | None = None
        evaluation = initial_evaluation
        if initial_evaluation.status == DecisionStatus.NEEDS_INFO:
            try:
                structured = self._provider.generate(
                    StructuredRequest(
                        trace_id=trace_id,
                        synthetic=request.synthetic,
                        input_text=request.message,
                        fixture_key="session-structure",
                    ),
                    StructuredObservationContract,
                )
            except ProviderUnavailable:
                return MessageResponse(
                    status=DecisionStatus.ABSTAIN,
                    trace_id=trace_id,
                    abstention_reason="model_unavailable",
                )
            except StructuredOutputInvalid:
                return MessageResponse(
                    status=DecisionStatus.ABSTAIN,
                    trace_id=trace_id,
                    abstention_reason="structured_output_invalid",
                )
            merged_observation = {**structured.fields, **request.pghd}
            evaluation = self._engine.evaluate(merged_observation, self._ruleset)

        if evaluation.status in {
            DecisionStatus.URGENT_EVALUATION,
            DecisionStatus.CONTACT_CLINICIAN,
        }:
            return self._rule_response(trace_id, evaluation, structured)
        if evaluation.status == DecisionStatus.NEEDS_INFO:
            return MessageResponse(
                status=DecisionStatus.NEEDS_INFO,
                trace_id=trace_id,
                structured_observation=structured,
                missing_fields=list(evaluation.missing_fields),
            )
        if evaluation.status == DecisionStatus.CONFIGURATION_BLOCKED:
            return self._configuration_blocked(trace_id, evaluation.blockers)
        if evaluation.abstention_reason != "no_rule_match":
            return MessageResponse(
                status=DecisionStatus.ABSTAIN,
                trace_id=trace_id,
                structured_observation=structured,
                abstention_reason=evaluation.abstention_reason or "rule_evaluation_failed",
            )

        retrieval = self._rag.retrieve(self._rag_index_id, request.message)
        if retrieval.status == RetrievalStatus.CONFIGURATION_BLOCKED:
            return self._configuration_blocked(trace_id, retrieval.blockers)
        if retrieval.status == RetrievalStatus.NO_EVIDENCE:
            return MessageResponse(
                status=DecisionStatus.ABSTAIN,
                trace_id=trace_id,
                structured_observation=structured,
                abstention_reason="insufficient_evidence",
            )

        citations = [
            CitationContract(
                document_id=match.chunk.document_id,
                document_version=match.chunk.document_version,
                locator=match.chunk.locator,
                chunk_id=match.chunk.chunk_id,
            )
            for match in retrieval.matches
        ]
        return MessageResponse(
            status=DecisionStatus.ABSTAIN,
            trace_id=trace_id,
            structured_observation=structured,
            citations=citations,
            abstention_reason="non_clinical_scaffold",
        )

    def _rule_response(
        self,
        trace_id: UUID,
        evaluation: RuleEvaluation,
        structured: StructuredObservationContract | None,
    ) -> MessageResponse:
        fixed_message_id = evaluation.fixed_message_id
        action = self._catalog.actions.get(evaluation.status)
        fixed_message = (
            self._catalog.fixed_messages.get(fixed_message_id) if fixed_message_id else None
        )
        if action is None or fixed_message is None:
            return self._configuration_blocked(trace_id, ("response_catalog_incomplete",))
        return MessageResponse(
            status=evaluation.status,
            trace_id=trace_id,
            structured_observation=structured,
            action=action,
            fixed_message=fixed_message,
            rule_hits=[
                RuleHitContract(rule_id=hit.rule_id, rule_version=hit.rule_version)
                for hit in evaluation.hits
            ],
        )

    @staticmethod
    def _configuration_blocked(
        trace_id: UUID,
        blockers: tuple[str, ...],
    ) -> MessageResponse:
        return MessageResponse(
            status=DecisionStatus.CONFIGURATION_BLOCKED,
            trace_id=trace_id,
            configuration_blockers=list(blockers) or ["configuration_incomplete"],
            abstention_reason="configuration_not_ready",
        )
