from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from careon.api.contracts import DecisionStatus, SyntheticPatientProfile
from careon.evaluation.executors import (
    CachedScenarioExtraction,
    CareonScenarioExecutor,
    LlmOnlyScenarioExecutor,
    LlmRagScenarioExecutor,
    LlmRuleRagScenarioExecutor,
    LlmRuleScenarioExecutor,
    MemoizingStructuredProvider,
)
from careon.llm.providers import FakeStructuredProvider, StructuredRequest
from careon.rag.inspector import VectorSearchMatchView, VectorSearchView
from careon.rules.engine import Condition, Operator, Rule, RuleSet, RuleStatus
from careon.scenarios.ablation import MultiPghdScenarioLoader
from careon.sessions.ablation import FeverInfectionExtraction

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "data/ablation/scenarios/multi-pghd-v0.2.json"


def _empty_extraction(**values: object) -> dict[str, object | None]:
    return {field: values.get(field) for field in FeverInfectionExtraction.model_fields}


class _RecordingSearcher:
    def __init__(self) -> None:
        self.queries: list[str] = []
        self.applicable_rule_ids: list[tuple[str, ...]] = []

    def search(
        self,
        query: str,
        *,
        top_k: int,
        min_score: float,
        applicable_rule_ids: tuple[str, ...] = (),
    ) -> VectorSearchView:
        del top_k, min_score
        self.queries.append(query)
        self.applicable_rule_ids.append(applicable_rule_ids)
        return VectorSearchView(
            execution_mode="ablation",
            status="grounded",
            query=query,
            matches=(
                VectorSearchMatchView(
                    chunk_id="CHUNK_FIXTURE_001",
                    document_id="ASCO-IDSA-FN-2018",
                    document_version="fixture-v1",
                    document_title="Synthetic fixture",
                    locator="ASCO-IDSA-FN-2018#REC-1.1",
                    clinical_domain="fever_infection",
                    applicable_rule_ids=("FN_FEVER_NEUTROPENIA_EVALUATION",),
                    review_status="approved",
                    text_preview="fixture",
                    score=0.9,
                ),
            ),
            blockers=(),
        )


class MultiPghdExecutorTests(unittest.TestCase):
    def setUp(self) -> None:
        snapshot = MultiPghdScenarioLoader().load(SCENARIOS)
        self.scenario = next(
            item for item in snapshot.scenarios if item.scenario_id == "pghd-fever-infection"
        )
        self.provider = FakeStructuredProvider(
            {
                "multi-pghd-evaluation-extraction-v0.1": [
                    _empty_extraction(
                        reported_temperature_celsius=39.0,
                        fever_present=True,
                        neutropenia_from_cancer_therapy=True,
                    )
                ]
            }
        )
        self.cache = CachedScenarioExtraction(self.provider)

    @staticmethod
    def _ruleset() -> RuleSet:
        return RuleSet.approved(
            "fixture-rules-v1-ablation",
            (
                Rule(
                    rule_id="FN_FEVER_NEUTROPENIA_EVALUATION",
                    version="fixture-rule-v1-ablation",
                    status=RuleStatus.APPROVED,
                    required_fields=(
                        "fever_present",
                        "neutropenia_from_cancer_therapy",
                    ),
                    conditions=(
                        Condition(
                            field="fever_present",
                            operator=Operator.EQ,
                            value=True,
                            source_ref="ASCO-IDSA-FN-2018#REC-1.1",
                        ),
                        Condition(
                            field="neutropenia_from_cancer_therapy",
                            operator=Operator.EQ,
                            value=True,
                            source_ref="ASCO-IDSA-FN-2018#REC-1.1",
                        ),
                    ),
                    priority=100,
                    result=DecisionStatus.URGENT_EVALUATION,
                    fixed_message_id="ACTION_FEVER_NEUTROPENIA",
                    source_refs=("ASCO-IDSA-FN-2018#REC-1.1",),
                ),
            ),
        )

    def test_llm_only_extracts_once_and_never_generates_clinical_action(self) -> None:
        executor = LlmOnlyScenarioExecutor(self.cache)

        first = executor.execute(self.scenario)
        second = executor.execute(self.scenario)

        self.assertEqual(self.scenario.expected_extraction, first.extraction)
        self.assertEqual(DecisionStatus.ABSTAIN, first.status)
        self.assertFalse(first.action_generated)
        self.assertFalse(first.report_generated)
        self.assertEqual(1, self.provider.call_count)
        self.assertEqual(first.extraction, second.extraction)

    def test_llm_rag_reuses_extraction_and_reports_traceable_search_matches(self) -> None:
        searcher = _RecordingSearcher()
        executor = LlmRagScenarioExecutor(self.cache, searcher)

        actual = executor.execute(self.scenario)

        self.assertEqual(self.scenario.expected_extraction, actual.extraction)
        self.assertEqual(DecisionStatus.ABSTAIN, actual.status)
        self.assertEqual("grounded", actual.retrieval_status)
        self.assertEqual(("ASCO-IDSA-FN-2018#REC-1.1",), actual.source_refs)
        self.assertEqual([self.scenario.messages[0]], searcher.queries)
        self.assertFalse(actual.action_generated)

    def test_llm_rule_adds_deterministic_decision_without_retrieval_or_report(self) -> None:
        executor = LlmRuleScenarioExecutor(self.cache, self._ruleset())

        actual = executor.execute(self.scenario)

        self.assertEqual(self.scenario.expected_extraction, actual.extraction)
        self.assertEqual(DecisionStatus.URGENT_EVALUATION, actual.status)
        self.assertEqual(("FN_FEVER_NEUTROPENIA_EVALUATION",), actual.rule_ids)
        self.assertEqual("not_run", actual.retrieval_status)
        self.assertEqual((), actual.source_refs)
        self.assertTrue(actual.action_generated)
        self.assertFalse(actual.report_generated)

    def test_llm_rule_rag_adds_rule_scoped_retrieval_without_report(self) -> None:
        searcher = _RecordingSearcher()
        executor = LlmRuleRagScenarioExecutor(
            self.cache,
            self._ruleset(),
            searcher,
        )

        actual = executor.execute(self.scenario)

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, actual.status)
        self.assertEqual("grounded", actual.retrieval_status)
        self.assertEqual(("ASCO-IDSA-FN-2018#REC-1.1",), actual.source_refs)
        self.assertEqual(
            [("FN_FEVER_NEUTROPENIA_EVALUATION",)],
            searcher.applicable_rule_ids,
        )
        self.assertTrue(actual.action_generated)
        self.assertFalse(actual.report_generated)

    def test_memoizing_provider_reuses_identical_structured_request(self) -> None:
        raw = FakeStructuredProvider(
            {
                "fixture": [
                    _empty_extraction(fever_present=True),
                ]
            }
        )
        provider = MemoizingStructuredProvider(raw)
        request = StructuredRequest(
            trace_id=uuid4(),
            synthetic=True,
            input_text="열이 있어요",
            fixture_key="fixture",
            system_prompt="copy explicit facts",
        )

        first = provider.generate(request, FeverInfectionExtraction)
        second = provider.generate(request, FeverInfectionExtraction)

        self.assertEqual(first, second)
        self.assertEqual(1, raw.call_count)

    def test_careon_language_scenario_defaults_to_message_only_context(self) -> None:
        scenario = next(
            item
            for item in MultiPghdScenarioLoader().load(SCENARIOS).scenarios
            if item.scenario_id == "pghd-respiratory"
        )

        class _RecordingProcessor:
            def __init__(self) -> None:
                self.patient_profiles: list[SyntheticPatientProfile] = []

            def process(self, message: str, **kwargs: object) -> object:
                del message
                profile = kwargs["patient_profile"]
                assert isinstance(profile, SyntheticPatientProfile)
                self.patient_profiles.append(profile)
                return SimpleNamespace(
                    extraction=FeverInfectionExtraction(
                        dyspnea_present=True,
                        cough_present=True,
                    ),
                    timeline_entry=SimpleNamespace(),
                    follow_up_question=None,
                    handoff_report=None,
                    status=DecisionStatus.ABSTAIN,
                    rule_hits=(),
                    matches=(),
                    retrieval_status="not_run",
                    action=None,
                )

        processor = _RecordingProcessor()
        executor = CareonScenarioExecutor(processor)  # type: ignore[arg-type]

        executor.execute(scenario)

        self.assertEqual([SyntheticPatientProfile()], processor.patient_profiles)


if __name__ == "__main__":
    unittest.main()
