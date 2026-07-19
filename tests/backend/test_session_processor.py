from __future__ import annotations

import unittest
from uuid import uuid4

from careon.api.contracts import (
    ActionContract,
    DecisionStatus,
    MessageRequest,
    StructuredObservationContract,
)
from careon.llm.providers import FakeStructuredProvider
from careon.rag.pipeline import (
    EvidenceChunk,
    EvidenceStatus,
    RetrievalMatch,
    RetrievalResult,
    RetrievalStatus,
)
from careon.rules.engine import Condition, Operator, Rule, RuleSet, RuleStatus
from careon.sessions.processor import PreclinicalDecisionProcessor, ResponseCatalog


def _ruleset(result: DecisionStatus) -> RuleSet:
    rule = Rule(
        rule_id="RULE_TEST_001",
        version="fixture-v1",
        status=RuleStatus.APPROVED,
        required_fields=("signal_a",),
        conditions=(
            Condition(
                field="signal_a",
                operator=Operator.EQ,
                value="fixture-match",
                source_ref="SOURCE_TEST_001#fixture",
            ),
        ),
        priority=1,
        result=result,
        fixed_message_id="FIXED_MESSAGE_TEST_001",
        source_refs=("SOURCE_TEST_001#fixture",),
    )
    return RuleSet.approved("fixture-v1", (rule,))


def _catalog() -> ResponseCatalog:
    return ResponseCatalog(
        fixed_messages={"FIXED_MESSAGE_TEST_001": "FIXTURE_FIXED_MESSAGE_TEXT"},
        actions={
            DecisionStatus.URGENT_EVALUATION: ActionContract(
                code="FIXTURE_URGENT_ACTION",
                display_text="FIXTURE_ACTION_TEXT",
            ),
            DecisionStatus.CONTACT_CLINICIAN: ActionContract(
                code="FIXTURE_CONTACT_ACTION",
                display_text="FIXTURE_ACTION_TEXT",
            ),
        },
    )


class RecordingRag:
    def __init__(self, result: RetrievalResult) -> None:
        self.result = result
        self.call_count = 0

    def retrieve(self, index_id: str, query: str, top_k: int = 3) -> RetrievalResult:
        del index_id, query, top_k
        self.call_count += 1
        return self.result


class SessionProcessorTests(unittest.TestCase):
    def test_urgent_pghd_fixture_skips_llm_and_rag(self) -> None:
        provider = FakeStructuredProvider(
            {"session-structure": [{"fields": {}, "structure_version": "fixture-v1"}]}
        )
        rag = RecordingRag(RetrievalResult(status=RetrievalStatus.NO_EVIDENCE))
        processor = PreclinicalDecisionProcessor(
            provider=provider,
            ruleset=_ruleset(DecisionStatus.URGENT_EVALUATION),
            rag=rag,
            rag_index_id="FIXTURE_INDEX_001",
            catalog=_catalog(),
        )

        response = processor.process(
            uuid4(),
            MessageRequest(
                synthetic=True,
                message="fixture input",
                pghd={"signal_a": "fixture-match"},
            ),
            uuid4(),
        )

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, response.status)
        self.assertEqual("FIXTURE_FIXED_MESSAGE_TEXT", response.fixed_message)
        self.assertEqual(0, provider.call_count)
        self.assertEqual(0, rag.call_count)

    def test_missing_field_is_structured_then_rule_is_re_evaluated(self) -> None:
        provider = FakeStructuredProvider(
            {
                "session-structure": [
                    {"fields": {"signal_a": "fixture-match"}, "structure_version": "fixture-v1"}
                ]
            }
        )
        rag = RecordingRag(RetrievalResult(status=RetrievalStatus.NO_EVIDENCE))
        processor = PreclinicalDecisionProcessor(
            provider=provider,
            ruleset=_ruleset(DecisionStatus.CONTACT_CLINICIAN),
            rag=rag,
            rag_index_id="FIXTURE_INDEX_001",
            catalog=_catalog(),
        )
        trace_id = uuid4()

        response = processor.process(
            uuid4(),
            MessageRequest(synthetic=True, message="fixture input"),
            trace_id,
        )

        self.assertEqual(DecisionStatus.CONTACT_CLINICIAN, response.status)
        self.assertEqual(trace_id, response.trace_id)
        self.assertEqual(1, provider.call_count)
        self.assertEqual(0, rag.call_count)

    def test_provider_unavailable_abstains_without_rag(self) -> None:
        provider = FakeStructuredProvider({})
        rag = RecordingRag(RetrievalResult(status=RetrievalStatus.NO_EVIDENCE))
        processor = PreclinicalDecisionProcessor(
            provider=provider,
            ruleset=_ruleset(DecisionStatus.CONTACT_CLINICIAN),
            rag=rag,
            rag_index_id="FIXTURE_INDEX_001",
            catalog=_catalog(),
        )

        response = processor.process(
            uuid4(),
            MessageRequest(synthetic=True, message="fixture input"),
            uuid4(),
        )

        self.assertEqual(DecisionStatus.ABSTAIN, response.status)
        self.assertEqual("model_unavailable", response.abstention_reason)
        self.assertEqual(0, rag.call_count)

    def test_no_rule_match_uses_rag_and_preserves_citation(self) -> None:
        provider = FakeStructuredProvider(
            {
                "session-structure": [
                    {"fields": {"signal_a": "fixture-no-match"}, "structure_version": "fixture-v1"}
                ]
            }
        )
        chunk = EvidenceChunk(
            chunk_id="CHUNK_TEST_001",
            document_id="SOURCE_TEST_001",
            document_version="fixture-v1",
            document_title="Synthetic Fixture Document",
            document_hash="a" * 64,
            source_status=EvidenceStatus.APPROVED,
            locator="fixture-section",
            text="synthetic example document",
            content_hash="b" * 64,
        )
        rag = RecordingRag(
            RetrievalResult(
                status=RetrievalStatus.GROUNDED,
                matches=(RetrievalMatch(chunk=chunk, score=1.0),),
            )
        )
        processor = PreclinicalDecisionProcessor(
            provider=provider,
            ruleset=_ruleset(DecisionStatus.CONTACT_CLINICIAN),
            rag=rag,
            rag_index_id="FIXTURE_INDEX_001",
            catalog=_catalog(),
        )

        response = processor.process(
            uuid4(),
            MessageRequest(synthetic=True, message="fixture input"),
            uuid4(),
        )

        self.assertEqual(DecisionStatus.ABSTAIN, response.status)
        self.assertEqual("non_clinical_scaffold", response.abstention_reason)
        self.assertEqual("CHUNK_TEST_001", response.citations[0].chunk_id)
        self.assertEqual(1, rag.call_count)

    def test_inactive_rag_index_returns_configuration_blocked_without_clinical_output(self) -> None:
        provider = FakeStructuredProvider(
            {
                "session-structure": [
                    {"fields": {"signal_a": "fixture-no-match"}, "structure_version": "fixture-v1"}
                ]
            }
        )
        rag = RecordingRag(
            RetrievalResult(
                status=RetrievalStatus.CONFIGURATION_BLOCKED,
                blockers=("index_not_active",),
            )
        )
        processor = PreclinicalDecisionProcessor(
            provider=provider,
            ruleset=_ruleset(DecisionStatus.CONTACT_CLINICIAN),
            rag=rag,
            rag_index_id="FIXTURE_INDEX_001",
            catalog=_catalog(),
        )

        response = processor.process(
            uuid4(),
            MessageRequest(synthetic=True, message="fixture input"),
            uuid4(),
        )

        self.assertEqual(DecisionStatus.CONFIGURATION_BLOCKED, response.status)
        self.assertEqual(["index_not_active"], response.configuration_blockers)
        self.assertIsNone(response.structured_observation)
        self.assertEqual([], response.citations)


if __name__ == "__main__":
    unittest.main()
