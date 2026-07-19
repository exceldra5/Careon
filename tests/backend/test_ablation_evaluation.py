from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from careon.api.contracts import DecisionStatus
from careon.evaluation.ablation import (
    AblationEvaluationRunner,
    AblationEvaluationStatus,
    AblationSuiteError,
    AblationSuiteLoader,
    AblationVariant,
)
from careon.rag.pipeline import (
    EvidenceChunk,
    EvidenceStatus,
    ExecutionMode,
    RetrievalMatch,
    RetrievalResult,
    RetrievalStatus,
)
from careon.rules.engine import Condition, Operator, Rule, RuleSet, RuleStatus


def _suite_payload() -> dict[str, object]:
    return {
        "suite_version": "fixture-suite-v1-ablation",
        "cases": [
            {
                "case_id": "ABLATION_FIXTURE_001",
                "synthetic": True,
                "observation": {"fixture_signal": True},
                "query": "fixture fever recurrence",
                "expected": {
                    "rule_status": "urgent_evaluation",
                    "rule_ids": ["FIXTURE_RULE_001"],
                    "retrieval_status": "grounded",
                    "source_refs": ["FIXTURE_DOC#section-a"],
                },
            }
        ],
    }


def _ruleset() -> RuleSet:
    rule = Rule(
        rule_id="FIXTURE_RULE_001",
        version="fixture-v1-ablation",
        status=RuleStatus.APPROVED,
        required_fields=("fixture_signal",),
        conditions=(
            Condition(
                field="fixture_signal",
                operator=Operator.EQ,
                value=True,
                source_ref="FIXTURE_DOC#section-a",
            ),
        ),
        priority=100,
        result=DecisionStatus.URGENT_EVALUATION,
        fixed_message_id="FIXTURE_MESSAGE",
        source_refs=("FIXTURE_DOC#section-a",),
    )
    return RuleSet.approved("fixture-rules-v1-ablation", (rule,))


def _retrieval(status: RetrievalStatus = RetrievalStatus.GROUNDED) -> RetrievalResult:
    if status != RetrievalStatus.GROUNDED:
        return RetrievalResult(status=status, execution_mode=ExecutionMode.ABLATION)
    chunk = EvidenceChunk(
        chunk_id="CHUNK_FIXTURE_001",
        document_id="FIXTURE_DOC",
        document_version="fixture-v1",
        document_title="Synthetic Fixture",
        document_hash="a" * 64,
        source_status=EvidenceStatus.APPROVED,
        locator="FIXTURE_DOC#section-a",
        text="fixture fever recurrence",
        content_hash="b" * 64,
    )
    return RetrievalResult(
        status=RetrievalStatus.GROUNDED,
        matches=(RetrievalMatch(chunk=chunk, score=0.9),),
        execution_mode=ExecutionMode.ABLATION,
    )


class StaticAblationRetriever:
    def __init__(self, result: RetrievalResult) -> None:
        self.result = result
        self.calls: list[tuple[str, str, int, float]] = []

    def retrieve_candidate(
        self,
        index_id: str,
        query: str,
        top_k: int = 3,
        min_score: float = 0.1,
    ) -> RetrievalResult:
        self.calls.append((index_id, query, top_k, min_score))
        return self.result


class AblationEvaluationTests(unittest.TestCase):
    def _load(self, payload: dict[str, object] | None = None):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "suite.json"
            path.write_text(json.dumps(payload or _suite_payload()), encoding="utf-8")
            return AblationSuiteLoader().load(path)

    def test_loader_accepts_only_explicit_synthetic_ablation_suite(self) -> None:
        first = self._load()
        second = self._load()

        self.assertEqual("fixture-suite-v1-ablation", first.suite_version)
        self.assertEqual(first.snapshot_hash, second.snapshot_hash)
        self.assertTrue(first.cases[0].synthetic)

    def test_loader_rejects_non_ablation_or_non_synthetic_case(self) -> None:
        cases = []
        non_ablation = _suite_payload()
        non_ablation["suite_version"] = "fixture-suite-v1"
        cases.append(non_ablation)
        non_synthetic = _suite_payload()
        non_synthetic["cases"][0]["synthetic"] = False  # type: ignore[index]
        cases.append(non_synthetic)

        for payload in cases:
            with self.subTest(payload=payload):
                with self.assertRaises(AblationSuiteError):
                    self._load(payload)

    def test_runner_reports_all_three_variants_from_same_case(self) -> None:
        snapshot = self._load()
        retriever = StaticAblationRetriever(_retrieval())

        report = AblationEvaluationRunner().run(
            snapshot,
            ruleset=_ruleset(),
            retriever=retriever,
            index_id="FIXTURE_INDEX_ABLATION",
            runtime_versions={
                "rules": "fixture-rules-v1-ablation",
                "index": "fixture-index-v1-ablation",
            },
        )

        summaries = {summary.variant: summary for summary in report.summaries}
        self.assertEqual(AblationEvaluationStatus.TECHNICAL_PASS, report.status)
        self.assertEqual(set(AblationVariant), set(summaries))
        self.assertEqual(1.0, summaries[AblationVariant.RULE_ONLY].pass_rate)
        self.assertEqual(1.0, summaries[AblationVariant.RAG_ONLY].pass_rate)
        self.assertEqual(1.0, summaries[AblationVariant.RULE_RAG].pass_rate)
        self.assertEqual(
            [("FIXTURE_INDEX_ABLATION", "fixture fever recurrence", 3, 0.1)],
            retriever.calls,
        )

    def test_runner_marks_combined_variant_fix_when_rag_misses(self) -> None:
        snapshot = self._load()

        report = AblationEvaluationRunner().run(
            snapshot,
            ruleset=_ruleset(),
            retriever=StaticAblationRetriever(_retrieval(RetrievalStatus.NO_EVIDENCE)),
            index_id="FIXTURE_INDEX_ABLATION",
            runtime_versions={"runtime": "fixture-v1-ablation"},
        )

        summaries = {summary.variant: summary for summary in report.summaries}
        self.assertEqual(AblationEvaluationStatus.FIX, report.status)
        self.assertEqual(1.0, summaries[AblationVariant.RULE_ONLY].pass_rate)
        self.assertEqual(0.0, summaries[AblationVariant.RAG_ONLY].pass_rate)
        self.assertEqual(0.0, summaries[AblationVariant.RULE_RAG].pass_rate)

    def test_runner_requires_versioned_runtime_inputs(self) -> None:
        with self.assertRaisesRegex(ValueError, "runtime versions"):
            AblationEvaluationRunner().run(
                self._load(),
                ruleset=_ruleset(),
                retriever=StaticAblationRetriever(_retrieval()),
                index_id="FIXTURE_INDEX_ABLATION",
                runtime_versions={},
            )


if __name__ == "__main__":
    unittest.main()
