from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from careon.actions.ablation import (
    AblationAction,
    AblationActionCatalog,
    AblationActionCatalogLoader,
)
from careon.api.app import AppServices, create_app
from careon.api.contracts import DecisionStatus, SyntheticPatientProfile
from careon.artifacts.gate import ArtifactGateResult, GateBlocker, GateStatus
from careon.audit.storage import AuditStorage
from careon.information.ablation import (
    AblationPatientInformation,
    AblationPatientInformationCatalog,
    AblationPatientInformationCatalogLoader,
)
from careon.llm.providers import FakeStructuredProvider
from careon.rag.inspector import VectorSearchMatchView, VectorSearchView
from careon.rules.ablation import AblationRuleSetLoader
from careon.rules.engine import Condition, Operator, Rule, RuleSet, RuleStatus
from careon.sessions.ablation import (
    EXTRACTION_SYSTEM_PROMPT,
    AblationDemoProcessor,
    FeverInfectionExtraction,
)
from careon.sessions.storage import SessionStorage

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "_workspace/fever-infection-clinical-rules-v0.1-ablation.json"
MANIFEST = ROOT / "data/evidence/manifest/ablation/fever-infection-v0.1.json"
ACTIONS = ROOT / "_workspace/fever-infection-fixed-actions-v0.1-ablation.json"
PATIENT_INFORMATION = ROOT / "_workspace/fever-infection-patient-information-v0.1-ablation.json"


class _AlwaysBlockedGate:
    def evaluate(self, activation_manifest_path):  # type: ignore[no-untyped-def]
        del activation_manifest_path
        return ArtifactGateResult(
            status=GateStatus.CONFIGURATION_BLOCKED,
            blockers=(GateBlocker(code="activation_manifest_missing"),),
        )


class _RecordingSearcher:
    def __init__(self) -> None:
        self.queries: list[str] = []

    def search(
        self,
        query: str,
        *,
        top_k: int = 3,
        min_score: float = 0.1,
        applicable_rule_ids: tuple[str, ...] = (),
    ) -> VectorSearchView:
        del top_k, min_score, applicable_rule_ids
        self.queries.append(query)
        return VectorSearchView(
            execution_mode="ablation",
            status="grounded",
            query=query,
            matches=(
                VectorSearchMatchView(
                    chunk_id="CHUNK_FIXTURE_001",
                    document_id="ASCO-IDSA-FN-2018",
                    document_version="JOP-14-4-2018",
                    document_title="Synthetic Fixture Evidence",
                    locator="ASCO-IDSA-FN-2018#REC-1.1",
                    clinical_domain="fever_infection",
                    applicable_rule_ids=("FN_FEVER_NEUTROPENIA_EVALUATION",),
                    review_status="approved",
                    text_preview="fixture evidence preview",
                    score=0.91,
                ),
            ),
            blockers=(),
        )


class _UnavailableSearcher:
    def search(
        self,
        query: str,
        *,
        top_k: int = 3,
        min_score: float = 0.1,
        applicable_rule_ids: tuple[str, ...] = (),
    ) -> VectorSearchView:
        del query, top_k, min_score, applicable_rule_ids
        raise OSError("fixture retrieval unavailable")


class _FatigueSelfCareSearcher:
    def search(
        self,
        query: str,
        *,
        top_k: int = 3,
        min_score: float = 0.1,
        applicable_rule_ids: tuple[str, ...] = (),
    ) -> VectorSearchView:
        del top_k, min_score
        return VectorSearchView(
            execution_mode="ablation",
            status="grounded",
            query=query,
            matches=(
                VectorSearchMatchView(
                    chunk_id="CHUNK_FATIGUE_SELF_CARE_FIXTURE",
                    document_id="GRANROTH-AML-SURVIVORSHIP-2022",
                    document_version="fixture-v1",
                    document_title="Synthetic reviewed fatigue evidence",
                    locator=("GRANROTH-AML-SURVIVORSHIP-2022#LATE-EFFECTS-FATIGUE"),
                    clinical_domain="fatigue",
                    applicable_rule_ids=applicable_rule_ids,
                    review_status="approved",
                    text_preview="synthetic reviewed self-care fixture",
                    score=0.91,
                ),
            ),
            blockers=(),
        )


_EXTRACTION_FIELDS = tuple(FeverInfectionExtraction.model_fields)


def _extraction_payload(fields: dict[str, object]) -> dict[str, object | None]:
    unknown = set(fields) - set(_EXTRACTION_FIELDS)
    if unknown:
        raise AssertionError(f"unknown extraction fixture fields: {sorted(unknown)}")
    return {field: fields.get(field) for field in _EXTRACTION_FIELDS}


def _processor_sequence(
    responses: list[dict[str, object]],
) -> tuple[AblationDemoProcessor, _RecordingSearcher]:
    provider = FakeStructuredProvider(
        {"fever-infection-ablation-v0.1": [_extraction_payload(fields) for fields in responses]}
    )
    searcher = _RecordingSearcher()
    ruleset = AblationRuleSetLoader().load(RULES, MANIFEST)
    processor = AblationDemoProcessor(
        provider=provider,
        ruleset=ruleset,
        action_catalog=AblationActionCatalogLoader().load(
            ACTIONS,
            ruleset,
            MANIFEST,
        ),
        patient_information_catalog=_patient_information_catalog(ruleset),
        searcher=searcher,
        llm_model="qwen3.5:4b",
        embedding_model="ollama/qwen3-embedding:0.6b:384",
        vector_index_version="multi-pghd-v0.1-ablation",
    )
    return processor, searcher


def _processor(fields: dict[str, object]) -> tuple[AblationDemoProcessor, _RecordingSearcher]:
    return _processor_sequence([fields])


def _patient_information_catalog(ruleset):  # type: ignore[no-untyped-def]
    return replace(
        AblationPatientInformationCatalogLoader().load(
            PATIENT_INFORMATION,
            ruleset,
            MANIFEST,
        ),
        review_status="approved",
    )


def _self_care_processor(*, searcher=None):  # type: ignore[no-untyped-def]
    source_ref = "GRANROTH-AML-SURVIVORSHIP-2022#LATE-EFFECTS-FATIGUE"
    rule = Rule(
        rule_id="FIXTURE_FATIGUE_SELF_CARE",
        version="fixture-v1-ablation",
        status=RuleStatus.APPROVED,
        required_fields=("fatigue_score",),
        conditions=(
            Condition(
                field="fatigue_score",
                operator=Operator.LTE,
                value=3,
                source_ref=source_ref,
            ),
        ),
        priority=10,
        result=DecisionStatus.SELF_CARE,
        fixed_message_id="FIXTURE_FATIGUE_SELF_CARE_ACTION",
        source_refs=(source_ref,),
    )
    return AblationDemoProcessor(
        provider=FakeStructuredProvider(
            {"fever-infection-ablation-v0.1": [_extraction_payload({"fatigue_score": 3})]}
        ),
        ruleset=RuleSet.approved("fixture-self-care-v1-ablation", (rule,)),
        action_catalog=AblationActionCatalog(
            version="fixture-actions-v1-ablation",
            actions=(
                AblationAction(
                    message_id="FIXTURE_FATIGUE_SELF_CARE_ACTION",
                    status=DecisionStatus.SELF_CARE,
                    urgency="routine",
                    title="근거에 따라 증상을 관찰해 주세요",
                    steps=("증상 변화를 기록해 주세요.",),
                    source_refs=(source_ref,),
                ),
            ),
        ),
        patient_information_catalog=AblationPatientInformationCatalog(
            version="fixture-information-v1-ablation",
            review_status="approved",
            entries=(
                AblationPatientInformation(
                    information_id="FIXTURE_FATIGUE_INFORMATION",
                    source_ref=source_ref,
                    title="피로 변화를 살펴보는 이유",
                    body="검토된 합성 근거에 연결된 환자 안내입니다.",
                ),
            ),
        ),
        searcher=searcher or _FatigueSelfCareSearcher(),
        llm_model="fixture-llm",
        embedding_model="fixture-embedding",
        vector_index_version="fixture-index-v1-ablation",
    )


class AblationDemoProcessorTests(unittest.TestCase):
    def test_reviewed_self_care_rule_returns_grounded_information_without_handoff(self) -> None:
        result = _self_care_processor().process(
            "피로도는 3점이에요",
            trace_id=uuid4(),
        )

        self.assertEqual(DecisionStatus.SELF_CARE, result.status)
        self.assertIsNotNone(result.action)
        assert result.action is not None
        self.assertEqual("routine", result.action.urgency)
        self.assertEqual("grounded", result.retrieval_status)
        self.assertEqual(1, len(result.patient_information))
        self.assertIsNone(result.handoff_report)

    def test_self_care_fails_closed_when_grounding_is_unavailable(self) -> None:
        result = _self_care_processor(searcher=_UnavailableSearcher()).process(
            "피로도는 3점이에요",
            trace_id=uuid4(),
        )

        self.assertEqual(DecisionStatus.ABSTAIN, result.status)
        self.assertEqual("self_care_evidence_unavailable", result.abstention_reason)
        self.assertIsNone(result.action)
        self.assertEqual((), result.patient_information)
        self.assertIsNone(result.handoff_report)

    def test_metalinguistic_fever_nonassertion_does_not_create_negative_pghd(self) -> None:
        processor, searcher = _processor({})

        result = processor.process(
            "숨이 차고 코피가 났지만 열이 있다는 말은 하지 않았어요",
            trace_id=uuid4(),
        )

        self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)
        self.assertIsNone(result.abstention_reason)
        assert result.extraction is not None
        self.assertIsNone(result.extraction.fever_present)
        self.assertTrue(result.extraction.dyspnea_present)
        self.assertTrue(result.extraction.epistaxis_present)
        self.assertTrue(result.extraction.new_infection_signs_present)
        assert result.follow_up_question is not None
        self.assertEqual(
            "outpatient_febrile_neutropenia_treatment",
            result.follow_up_question.field,
        )
        self.assertEqual([], searcher.queries)

    def test_explicit_febrile_neutropenia_phrase_preserves_fever_fact(self) -> None:
        processor, _ = _processor(
            {
                "outpatient_febrile_neutropenia_treatment": True,
                "new_infection_signs_present": True,
            }
        )

        result = processor.process(
            "발열성 호중구감소증으로 외래 치료 중이고 새로운 감염 징후가 생겼어요",
            trace_id=uuid4(),
        )

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)
        assert result.extraction is not None
        self.assertTrue(result.extraction.fever_present)
        self.assertIsNotNone(result.handoff_report)
        assert result.handoff_report is not None
        self.assertIn("발열이 있다고 입력함", result.handoff_report.confirmed_facts)

    def test_non_fever_pghd_is_captured_without_fever_question_or_retrieval(self) -> None:
        processor, searcher = _processor(
            {
                "dyspnea_present": True,
                "cough_present": True,
                # A small model may over-map respiratory symptoms to this fever rule field.
                "new_infection_signs_present": True,
            }
        )

        result = processor.process(
            "숨이 차고 기침이 나요",
            trace_id=uuid4(),
        )

        self.assertEqual(DecisionStatus.ABSTAIN, result.status)
        self.assertEqual("clinical_domain_not_configured", result.abstention_reason)
        self.assertEqual((), result.missing_fields)
        self.assertIsNone(result.follow_up_question)
        self.assertEqual("not_run", result.retrieval_status)
        self.assertEqual([], searcher.queries)
        assert result.extraction is not None
        self.assertTrue(result.extraction.dyspnea_present)
        self.assertTrue(result.extraction.cough_present)
        self.assertIn("기록했지만", result.assistant_message)

    def test_mixed_fever_and_bleeding_report_preserves_both_pghd_domains(self) -> None:
        processor, _ = _processor(
            {
                "reported_temperature_celsius": 39.0,
                "fever_present": True,
                "neutropenia_from_cancer_therapy": True,
                "gingival_bleeding_present": True,
            }
        )

        result = processor.process(
            "열이 39도이고 항암치료 관련 호중구가 감소했으며 잇몸에서 피가 나요",
            trace_id=uuid4(),
        )

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)
        self.assertIsNotNone(result.handoff_report)
        assert result.handoff_report is not None
        self.assertIn("잇몸 출혈이 있다고 입력함", result.handoff_report.confirmed_facts)

    def test_extraction_prompt_names_every_strict_contract_field(self) -> None:
        for field_name in FeverInfectionExtraction.model_fields:
            with self.subTest(field_name=field_name):
                self.assertIn(field_name, EXTRACTION_SYSTEM_PROMPT)
        self.assertIn("Never output false", EXTRACTION_SYSTEM_PROMPT)

    def test_unstated_false_values_are_normalized_to_unknown(self) -> None:
        processor, _ = _processor(
            {
                "fever_present": True,
                "neutropenia_from_cancer_therapy": True,
                "outpatient_febrile_neutropenia_treatment": False,
                "no_defervescence_after_2_to_3_days": False,
                "fever_recurrence_after_defervescence": False,
                "outpatient_management_planned": False,
            }
        )

        result = processor.process(
            "항암치료로 호중구가 감소했고 열이 있어요",
            trace_id=uuid4(),
        )

        assert result.extraction is not None
        self.assertIsNone(result.extraction.outpatient_febrile_neutropenia_treatment)
        self.assertIsNone(result.extraction.no_defervescence_after_2_to_3_days)
        self.assertIsNone(result.extraction.fever_recurrence_after_defervescence)
        self.assertIsNone(result.extraction.outpatient_management_planned)

    def test_non_fever_over_extraction_is_removed_when_phrase_is_absent(self) -> None:
        processor, _ = _processor(
            {
                "nausea_present": True,
                "vomiting_present": True,
            }
        )

        result = processor.process("오늘 아침부터 구역감이 있어요", trace_id=uuid4())

        assert result.extraction is not None
        self.assertTrue(result.extraction.nausea_present)
        self.assertIsNone(result.extraction.vomiting_present)

    def test_korean_reported_temperature_is_copied_without_threshold_interpretation(
        self,
    ) -> None:
        processor, _ = _processor({"fever_present": True})

        result = processor.process("열이 39도예요", trace_id=uuid4())

        assert result.extraction is not None
        self.assertEqual(39.0, result.extraction.reported_temperature_celsius)

    def test_subjective_temperature_elevation_asks_for_a_measured_number(
        self,
    ) -> None:
        messages = (
            "체온이 평소보다 높아요",
            "평소보다 체온이 높아졌어요",
            "체온이 올랐어요",
            "체온 상승이 있어요",
        )

        for message in messages:
            with self.subTest(message=message):
                processor, searcher = _processor({})

                result = processor.process(message, trace_id=uuid4())

                assert result.extraction is not None
                self.assertIsNone(result.extraction.fever_present)
                self.assertIsNone(result.extraction.reported_temperature_celsius)
                self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)
                self.assertEqual(
                    "reported_temperature_celsius",
                    result.follow_up_question.field,
                )
                self.assertEqual([], searcher.queries)

    def test_user_interface_mixed_fever_suggestion_keeps_both_domains(self) -> None:
        processor, searcher = _processor({})

        result = processor.process("열과 함께 기침이 있어요", trace_id=uuid4())

        assert result.extraction is not None
        self.assertTrue(result.extraction.fever_present)
        self.assertTrue(result.extraction.cough_present)
        self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)
        assert result.follow_up_question is not None
        self.assertEqual(
            "neutropenia_from_cancer_therapy",
            result.follow_up_question.field,
        )
        self.assertEqual([], searcher.queries)

    def test_reviewed_infection_sign_is_structured_for_the_outpatient_rule(self) -> None:
        processor, _ = _processor(
            {
                "outpatient_febrile_neutropenia_treatment": True,
                "dysuria_present": True,
            }
        )

        result = processor.process(
            "발열성 호중구감소증으로 외래 치료 중이고 배뇨통이 있어요",
            trace_id=uuid4(),
        )

        assert result.extraction is not None
        self.assertTrue(result.extraction.dysuria_present)
        self.assertTrue(result.extraction.new_infection_signs_present)
        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)
        self.assertEqual("FN_OUTPATIENT_NEW_INFECTION_SIGNS", result.rule_hits[0].rule_id)

    def test_negated_subjective_temperature_elevation_does_not_trigger_fever(
        self,
    ) -> None:
        messages = (
            "체온이 평소보다 높지는 않아요",
            "체온은 오르지 않았어요",
            "체온은 정상이에요",
            "체온 상승은 없어요",
        )

        for message in messages:
            with self.subTest(message=message):
                processor, searcher = _processor({"fever_present": True})

                result = processor.process(message, trace_id=uuid4())

                assert result.extraction is not None
                self.assertFalse(result.extraction.fever_present)
                self.assertEqual(DecisionStatus.ABSTAIN, result.status)
                self.assertIsNone(result.follow_up_question)
                self.assertEqual([], searcher.queries)

    def test_numeric_temperature_applies_reviewed_single_measurement_threshold(self) -> None:
        processor, _ = _processor({"fever_present": True})

        result = processor.process("체온이 38.5도라고 측정됐어요", trace_id=uuid4())

        assert result.extraction is not None
        self.assertEqual(38.5, result.extraction.reported_temperature_celsius)
        self.assertTrue(result.extraction.fever_present)
        self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)
        self.assertEqual(
            "neutropenia_from_cancer_therapy",
            result.follow_up_question.field,
        )

    def test_explicitly_denied_non_fever_symptoms_are_not_reintroduced(self) -> None:
        cases = (
            ("dyspnea_present", "숨이 차지는 않아요"),
            ("cough_present", "기침은 없어요"),
            ("epistaxis_present", "코피는 나지 않아요"),
            ("gingival_bleeding_present", "잇몸 출혈은 없어요"),
            ("increased_bruising_present", "멍이 늘지는 않았어요"),
            ("hematuria_present", "혈뇨는 없어요"),
            ("hematochezia_present", "혈변은 없어요"),
            ("petechiae_present", "점상출혈은 없어요"),
            ("diarrhea_present", "설사는 없어요"),
            ("vomiting_present", "구토는 하지 않아요"),
            ("nausea_present", "메스꺼움은 없어요"),
            ("palpitations_present", "가슴이 두근거리지는 않아요"),
            ("stem_cell_transplant_recipient", "조혈모세포이식을 받지 않았어요"),
            ("oral_pain_present", "입안 통증은 없어요"),
            ("oral_ulcer_present", "구강궤양은 없어요"),
            ("dry_mouth_present", "입마름은 없어요"),
            ("rash_present", "발진은 없어요"),
            ("pruritus_present", "가려움은 없어요"),
        )

        for field_name, message in cases:
            with self.subTest(field_name=field_name, message=message):
                processor, searcher = _processor({field_name: True})

                result = processor.process(message, trace_id=uuid4())

                assert result.extraction is not None
                self.assertIsNone(getattr(result.extraction, field_name))
                self.assertEqual(DecisionStatus.ABSTAIN, result.status)
                self.assertIsNone(result.follow_up_question)
                self.assertEqual([], searcher.queries)

    def test_explicitly_denied_rule_facts_override_model_positive_guesses(self) -> None:
        cases = (
            (
                "outpatient_febrile_neutropenia_treatment",
                "발열성 호중구감소증으로 외래 치료 중은 아니에요",
            ),
            (
                "fever_persistent_or_worsening",
                "초기 치료 후 2일 안에 열이 내렸어요",
            ),
            (
                "fever_recurrence_after_defervescence",
                "열이 내린 뒤 다시 나지는 않았어요",
            ),
            ("new_infection_signs_present", "새로운 감염 징후는 없어요"),
            (
                "induction_therapy_for_acute_leukemia",
                "급성백혈병 관해유도치료 중은 아니에요",
            ),
            ("outpatient_management_planned", "외래 관리가 계획된 것은 아니에요"),
        )

        for field_name, message in cases:
            with self.subTest(field_name=field_name, message=message):
                processor, searcher = _processor({field_name: True})

                result = processor.process(message, trace_id=uuid4())

                assert result.extraction is not None
                self.assertIs(getattr(result.extraction, field_name), False)
                self.assertEqual((), result.rule_hits)
                self.assertEqual([], searcher.queries)

    def test_negation_in_another_clause_does_not_erase_neutropenia(self) -> None:
        processor, searcher = _processor({})

        result = processor.process(
            "항암치료 관련 호중구 감소가 있고 기침은 없어요",
            trace_id=uuid4(),
        )

        assert result.extraction is not None
        self.assertTrue(result.extraction.neutropenia_from_cancer_therapy)
        self.assertIsNone(result.extraction.cough_present)
        self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)
        self.assertEqual("fever_present", result.follow_up_question.field)
        self.assertEqual([], searcher.queries)

    def test_mixed_positive_and_negative_symptom_clauses_keep_their_own_polarity(
        self,
    ) -> None:
        cases = (
            ("기침이 있고 설사는 없어요", "cough_present", "diarrhea_present"),
            ("숨이 차고 코피는 없어요", "dyspnea_present", "epistaxis_present"),
            ("구역감이 있고 발진은 없어요", "nausea_present", "rash_present"),
            ("입안 통증이 있고 가려움은 없어요", "oral_pain_present", "pruritus_present"),
        )

        for message, positive_field, negative_field in cases:
            with self.subTest(message=message):
                processor, searcher = _processor({})

                result = processor.process(message, trace_id=uuid4())

                assert result.extraction is not None
                self.assertTrue(getattr(result.extraction, positive_field))
                self.assertIsNone(getattr(result.extraction, negative_field))
                self.assertEqual(DecisionStatus.ABSTAIN, result.status)
                self.assertEqual("clinical_domain_not_configured", result.abstention_reason)
                self.assertEqual([], searcher.queries)

    def test_explicit_non_fever_phrase_recovers_a_model_miss(self) -> None:
        processor, searcher = _processor({})

        result = processor.process("오늘 아침에 두 번 토했어요", trace_id=uuid4())

        assert result.extraction is not None
        self.assertTrue(result.extraction.vomiting_present)
        self.assertEqual(DecisionStatus.ABSTAIN, result.status)
        self.assertEqual("clinical_domain_not_configured", result.abstention_reason)
        self.assertEqual([], searcher.queries)

    def test_mixed_language_explicit_neutropenia_recovers_a_model_miss(self) -> None:
        processor, _ = _processor(
            {
                "reported_temperature_celsius": 39.0,
                "fever_present": True,
            }
        )

        result = processor.process(
            "항암치료 중 neutropenia가 있다고 들었고 지금 fever 39 C예요",
            trace_id=uuid4(),
        )

        assert result.extraction is not None
        self.assertTrue(result.extraction.neutropenia_from_cancer_therapy)
        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)

    def test_unanchored_outpatient_plan_is_removed_from_persistent_fever(self) -> None:
        processor, _ = _processor(
            {
                "outpatient_febrile_neutropenia_treatment": True,
                "no_defervescence_after_2_to_3_days": True,
                "outpatient_management_planned": True,
            }
        )

        result = processor.process(
            "발열성 호중구감소증으로 외래 치료 중인데 3일이 지나도 열이 내리지 않았어요",
            trace_id=uuid4(),
        )

        assert result.extraction is not None
        self.assertIsNone(result.extraction.outpatient_management_planned)
        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)

    def test_out_of_scope_input_abstains_without_fever_follow_up(self) -> None:
        processor, searcher = _processor({})

        result = processor.process("오늘 저녁 메뉴를 추천해 줘", trace_id=uuid4())

        self.assertEqual(DecisionStatus.ABSTAIN, result.status)
        self.assertEqual("out_of_scope", result.abstention_reason)
        self.assertIsNone(result.follow_up_question)
        self.assertEqual([], searcher.queries)

    def test_headache_only_abstains_even_when_model_guesses_fever(self) -> None:
        processor, searcher = _processor({"fever_present": True})

        result = processor.process("두통이 있어", trace_id=uuid4())

        self.assertEqual(DecisionStatus.ABSTAIN, result.status)
        self.assertEqual("out_of_scope", result.abstention_reason)
        self.assertIsNone(result.follow_up_question)
        self.assertEqual((), result.candidate_rule_ids)
        self.assertEqual((), result.excluded_rule_ids)
        self.assertEqual([], searcher.queries)
        self.assertIn("AML 퇴원 후", result.assistant_message)
        self.assertIn("판단하기 어렵습니다", result.assistant_message)
        self.assertIn("다른 증상이나 변화", result.assistant_message)

    def test_qualitative_fatigue_after_headache_requests_and_records_score(self) -> None:
        processor, searcher = _processor_sequence([{}, {}, {}])

        headache = processor.process("두통이 있어", trace_id=uuid4())
        fatigue = processor.process(
            "심한 피로도 있는 것 같아",
            trace_id=uuid4(),
            previous_extraction=headache.extraction,
        )

        self.assertEqual(DecisionStatus.NEEDS_INFO, fatigue.status)
        self.assertIsNotNone(fatigue.follow_up_question)
        assert fatigue.follow_up_question is not None
        self.assertEqual("fatigue_score", fatigue.follow_up_question.field)
        self.assertEqual("scale_0_10", fatigue.follow_up_question.answer_type)
        self.assertIn("0~10점", fatigue.follow_up_question.text)

        scored = processor.process(
            "8점 정도야",
            trace_id=uuid4(),
            previous_extraction=fatigue.extraction,
            pending_field=fatigue.follow_up_question.field,
        )

        self.assertEqual(DecisionStatus.ABSTAIN, scored.status)
        self.assertEqual("clinical_domain_not_configured", scored.abstention_reason)
        assert scored.extraction is not None
        self.assertEqual(8, scored.extraction.fatigue_score)
        self.assertIn("피로도", scored.assistant_message)
        self.assertIn("기록", scored.assistant_message)
        self.assertEqual([], searcher.queries)

    def test_explicit_fever_absence_closes_the_fever_branch(self) -> None:
        processor, searcher = _processor({})

        result = processor.process("발열은 없어", trace_id=uuid4())

        assert result.extraction is not None
        self.assertFalse(result.extraction.fever_present)
        self.assertEqual(DecisionStatus.ABSTAIN, result.status)
        self.assertEqual("no_rule_match", result.abstention_reason)
        self.assertEqual((), result.missing_fields)
        self.assertIsNone(result.follow_up_question)
        self.assertEqual((), result.candidate_rule_ids)
        self.assertEqual([], searcher.queries)

    def test_explicit_fever_without_neutropenia_requests_missing_information(self) -> None:
        processor, searcher = _processor(
            {"reported_temperature_celsius": 39.0, "fever_present": True}
        )

        result = processor.process("열이 39도예요", trace_id=uuid4())

        self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)
        self.assertEqual(39.0, result.extraction.reported_temperature_celsius)
        self.assertIn("neutropenia_from_cancer_therapy", result.missing_fields)
        self.assertEqual("not_run", result.retrieval_status)
        self.assertEqual((), result.matches)
        self.assertEqual([], searcher.queries)
        self.assertEqual(
            "neutropenia_from_cancer_therapy",
            result.follow_up_question.field,
        )
        self.assertNotIn("neutropenia_from_cancer_therapy", result.follow_up_question.text)
        self.assertIsNone(result.action)
        self.assertNotIn("fixed_message", result.__dict__)

    def test_explicit_visit_neutropenia_context_changes_the_first_turn_result(self) -> None:
        processor, searcher = _processor_sequence(
            [
                {"reported_temperature_celsius": 39.0, "fever_present": True},
                {"reported_temperature_celsius": 39.0, "fever_present": True},
                {"reported_temperature_celsius": 39.0, "fever_present": True},
            ]
        )

        without_visit_context = processor.process("열이 39도예요", trace_id=uuid4())
        with_visit_context = processor.process(
            "열이 39도예요",
            trace_id=uuid4(),
            patient_profile=SyntheticPatientProfile(
                fixture_id="VISIT_NEUTROPENIA_TRUE",
                neutropenia_from_cancer_therapy=True,
            ),
        )
        with_negative_visit_context = processor.process(
            "열이 39도예요",
            trace_id=uuid4(),
            patient_profile=SyntheticPatientProfile(
                fixture_id="VISIT_NEUTROPENIA_FALSE",
                neutropenia_from_cancer_therapy=False,
            ),
        )

        self.assertEqual(DecisionStatus.NEEDS_INFO, without_visit_context.status)
        self.assertEqual(DecisionStatus.URGENT_EVALUATION, with_visit_context.status)
        self.assertEqual(
            "reviewed-neutropenia-context-v0.2",
            with_visit_context.versions["profile_context_policy"],
        )
        self.assertEqual(
            DecisionStatus.ABSTAIN,
            with_negative_visit_context.status,
        )
        self.assertEqual(
            "no_rule_match",
            with_negative_visit_context.abstention_reason,
        )
        self.assertIsNone(with_visit_context.follow_up_question)
        self.assertIsNone(with_negative_visit_context.follow_up_question)
        self.assertEqual(
            ("neutropenia_from_cancer_therapy",),
            with_visit_context.profile_applied_fields,
        )
        self.assertEqual(["열이 39도예요"], searcher.queries)
        assert with_visit_context.handoff_report is not None
        self.assertIn(
            "합성 내원 기록에서 항암치료 관련 호중구 감소 상태가 확인됨",
            with_visit_context.handoff_report.confirmed_facts,
        )

    def test_recent_anc_below_500_applies_reviewed_neutropenia_context(self) -> None:
        processor, _ = _processor({"reported_temperature_celsius": 39.0, "fever_present": True})

        result = processor.process(
            "체온이 39도예요",
            trace_id=uuid4(),
            observed_at=datetime(2026, 7, 21, 9, tzinfo=UTC),
            patient_profile=SyntheticPatientProfile(
                fixture_id="VISIT_RECENT_ANC_LOW",
                latest_blood_test_date=date(2026, 7, 20),
                anc={"value": 0.3, "unit": "10^9/L"},
            ),
        )

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)
        self.assertEqual(
            (
                "neutropenia_from_cancer_therapy",
                "latest_blood_test_date",
                "anc",
            ),
            result.profile_applied_fields,
        )

    def test_stale_anc_is_not_applied_as_current_neutropenia(self) -> None:
        processor, _ = _processor({"reported_temperature_celsius": 39.0, "fever_present": True})

        result = processor.process(
            "체온이 39도예요",
            trace_id=uuid4(),
            observed_at=datetime(2026, 7, 21, 9, tzinfo=UTC),
            patient_profile=SyntheticPatientProfile(
                fixture_id="VISIT_STALE_ANC_LOW",
                latest_blood_test_date=date(2026, 7, 18),
                anc={"value": 0.3, "unit": "10^9/L"},
            ),
        )

        self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)
        self.assertEqual((), result.profile_applied_fields)

    def test_expected_anc_decline_within_48_hours_is_included(self) -> None:
        processor, _ = _processor({"reported_temperature_celsius": 39.0, "fever_present": True})

        result = processor.process(
            "체온이 39도예요",
            trace_id=uuid4(),
            observed_at=datetime(2026, 7, 21, 9, tzinfo=UTC),
            patient_profile=SyntheticPatientProfile(
                fixture_id="VISIT_EXPECTED_ANC_DECLINE",
                latest_blood_test_date=date(2026, 7, 20),
                anc={"value": 0.8, "unit": "10^9/L"},
                anc_expected_below_500_within_48h=True,
            ),
        )

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)

    def test_temperature_38_or_higher_for_one_hour_meets_reviewed_fever_definition(
        self,
    ) -> None:
        processor, _ = _processor({})

        result = processor.process(
            "체온 38.1도가 한 시간 넘게 지속됐어요",
            trace_id=uuid4(),
        )

        assert result.extraction is not None
        self.assertEqual(38.1, result.extraction.reported_temperature_celsius)
        self.assertTrue(result.extraction.fever_at_least_38_c_for_one_hour)
        self.assertTrue(result.extraction.fever_present)
        self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)

    def test_current_neutropenia_denial_overrides_positive_visit_context(self) -> None:
        processor, searcher = _processor(
            {
                "reported_temperature_celsius": 39.0,
                "fever_present": True,
                "neutropenia_from_cancer_therapy": False,
            }
        )

        result = processor.process(
            "열이 39도지만 항암치료 관련 호중구 감소는 없어요",
            trace_id=uuid4(),
            patient_profile=SyntheticPatientProfile(
                fixture_id="VISIT_NEUTROPENIA_TRUE",
                neutropenia_from_cancer_therapy=True,
            ),
        )

        assert result.extraction is not None
        self.assertFalse(result.extraction.neutropenia_from_cancer_therapy)
        self.assertEqual(DecisionStatus.ABSTAIN, result.status)
        self.assertEqual("no_rule_match", result.abstention_reason)
        self.assertEqual((), result.profile_applied_fields)
        self.assertEqual([], searcher.queries)

    def test_affirmative_follow_up_merges_prior_facts_and_reaches_rule(self) -> None:
        processor, searcher = _processor_sequence(
            [
                {"reported_temperature_celsius": 39.0, "fever_present": True},
                {},
            ]
        )
        first = processor.process("열이 39도예요", trace_id=uuid4())

        second = processor.process(
            "네",
            trace_id=uuid4(),
            previous_extraction=first.extraction,
            pending_field=first.follow_up_question.field,
            retrieval_query="열이 39도예요\n네",
        )

        assert second.extraction is not None
        self.assertEqual(39.0, second.extraction.reported_temperature_celsius)
        self.assertTrue(second.extraction.fever_present)
        self.assertTrue(second.extraction.neutropenia_from_cancer_therapy)
        self.assertEqual(DecisionStatus.URGENT_EVALUATION, second.status)
        self.assertIsNone(second.follow_up_question)
        self.assertEqual(["열이 39도예요\n네"], searcher.queries)

    def test_negative_neutropenia_reply_closes_the_selected_fever_branch(self) -> None:
        processor, searcher = _processor_sequence(
            [
                {"reported_temperature_celsius": 39.0, "fever_present": True},
                {},
            ]
        )
        first = processor.process("열이 39도예요", trace_id=uuid4())

        second = processor.process(
            "아니요",
            trace_id=uuid4(),
            previous_extraction=first.extraction,
            pending_field=first.follow_up_question.field,
            retrieval_query="열이 39도예요\n아니요",
        )

        assert second.extraction is not None
        self.assertFalse(second.extraction.neutropenia_from_cancer_therapy)
        self.assertEqual(DecisionStatus.ABSTAIN, second.status)
        self.assertEqual("no_rule_match", second.abstention_reason)
        self.assertEqual((), second.missing_fields)
        self.assertIsNone(second.follow_up_question)
        self.assertEqual((), second.candidate_rule_ids)
        self.assertIn(
            "FN_FEVER_NEUTROPENIA_EVALUATION",
            second.excluded_rule_ids,
        )
        self.assertEqual([], searcher.queries)

    def test_unresolved_follow_up_abstains_instead_of_repeating_the_question(self) -> None:
        processor, searcher = _processor_sequence(
            [
                {"reported_temperature_celsius": 39.0, "fever_present": True},
                {},
            ]
        )
        first = processor.process("열이 39도예요", trace_id=uuid4())

        second = processor.process(
            "모르겠어요",
            trace_id=uuid4(),
            previous_extraction=first.extraction,
            pending_field=first.follow_up_question.field,
        )

        self.assertEqual(DecisionStatus.ABSTAIN, second.status)
        self.assertEqual("follow_up_unresolved", second.abstention_reason)
        self.assertEqual((), second.missing_fields)
        self.assertIsNone(second.follow_up_question)
        self.assertEqual([], searcher.queries)

    def test_outpatient_branch_asks_each_relevant_question_at_most_once(self) -> None:
        processor, searcher = _processor_sequence([{}, {}, {}, {}])
        messages = (
            "발열성 호중구감소증으로 외래 치료 중이에요",
            "아니요",
            "아니요",
            "아니요",
        )
        extraction = None
        pending_field = None
        asked_fields: list[str] = []
        final = None

        for message in messages:
            final = processor.process(
                message,
                trace_id=uuid4(),
                previous_extraction=extraction,
                pending_field=pending_field,
            )
            extraction = final.extraction
            pending_field = (
                final.follow_up_question.field if final.follow_up_question is not None else None
            )
            if pending_field is not None:
                asked_fields.append(pending_field)

        assert final is not None
        self.assertEqual(
            [
                "fever_persistent_or_worsening",
                "fever_recurrence_after_defervescence",
                "new_infection_signs_present",
            ],
            asked_fields,
        )
        self.assertEqual(len(asked_fields), len(set(asked_fields)))
        self.assertEqual(DecisionStatus.ABSTAIN, final.status)
        self.assertEqual("no_rule_match", final.abstention_reason)
        self.assertIsNone(final.follow_up_question)
        self.assertEqual([], searcher.queries)

    def test_natural_language_follow_up_is_interpreted_in_question_context(self) -> None:
        provider = FakeStructuredProvider(
            {
                "fever-infection-ablation-v0.1": [
                    _extraction_payload(
                        {
                            "reported_temperature_celsius": 39.0,
                            "fever_present": True,
                        }
                    ),
                    _extraction_payload({}),
                ],
                "fever-infection-follow-up-v0.1": [{"answer": True}],
            }
        )
        searcher = _RecordingSearcher()
        processor = AblationDemoProcessor(
            provider=provider,
            ruleset=AblationRuleSetLoader().load(RULES, MANIFEST),
            action_catalog=AblationActionCatalogLoader().load(
                ACTIONS,
                AblationRuleSetLoader().load(RULES, MANIFEST),
                MANIFEST,
            ),
            patient_information_catalog=_patient_information_catalog(
                AblationRuleSetLoader().load(RULES, MANIFEST)
            ),
            searcher=searcher,
            llm_model="qwen3.5:4b",
            embedding_model="ollama/qwen3-embedding:0.6b:384",
            vector_index_version="multi-pghd-v0.1-ablation",
        )
        first = processor.process("고열 39도야ㅠ", trace_id=uuid4())

        second = processor.process(
            "호중구 감소가 있었어",
            trace_id=uuid4(),
            previous_extraction=first.extraction,
            pending_field=first.follow_up_question.field,
            retrieval_query="고열 39도야ㅠ\n호중구 감소가 있었어",
        )

        assert second.extraction is not None
        self.assertTrue(second.extraction.neutropenia_from_cancer_therapy)
        self.assertEqual(DecisionStatus.URGENT_EVALUATION, second.status)
        self.assertIsNone(second.follow_up_question)
        self.assertEqual(3, provider.call_count)

    def test_explicit_fever_and_therapy_related_neutropenia_hits_existing_rule(self) -> None:
        processor, _ = _processor(
            {
                "reported_temperature_celsius": 39.0,
                "fever_present": True,
                "neutropenia_from_cancer_therapy": True,
            }
        )

        result = processor.process(
            "항암치료로 호중구가 감소했고 열이 39도예요",
            trace_id=uuid4(),
        )

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)
        self.assertEqual("FN_FEVER_NEUTROPENIA_EVALUATION", result.rule_hits[0].rule_id)
        self.assertIsNotNone(result.action)
        assert result.action is not None
        self.assertEqual("FN_URGENT_EVALUATION_ABLATION", result.action.message_id)
        self.assertEqual("immediate", result.action.urgency)
        self.assertEqual("지금 의료진의 평가를 받으세요", result.action.title)
        self.assertIn("ASCO-IDSA-FN-2018#REC-1.1", result.action.source_refs)
        self.assertGreaterEqual(len(result.patient_information), 1)
        self.assertEqual(
            "왜 빠른 평가가 필요한가요?",
            result.patient_information[0].title,
        )
        self.assertEqual(
            "ASCO-IDSA-FN-2018#REC-1.1",
            result.patient_information[0].source_ref,
        )
        self.assertIsNotNone(result.handoff_report)
        assert result.handoff_report is not None
        self.assertIn("체온 39.0°C", result.handoff_report.confirmed_facts)
        self.assertIn(
            "항암치료 관련 호중구 감소가 있다고 응답함",
            result.handoff_report.confirmed_facts,
        )
        self.assertIn(
            "항암치료로 호중구가 감소했고 열이 39도예요",
            result.handoff_report.conversation,
        )
        self.assertIn("의료진 전달용 합성 요약", result.handoff_report.markdown)
        self.assertIn("지금 해야 할 일", result.handoff_report.markdown)
        self.assertEqual("fever-infection-v0.2-ablation", result.versions["rules"])
        self.assertEqual("qwen3.5:4b", result.versions["llm"])
        self.assertEqual("ollama/qwen3-embedding:0.6b:384", result.versions["embedding"])
        self.assertEqual(
            "multi-pghd-v0.1-ablation",
            result.versions["vector_index"],
        )

    def test_retrieval_failure_never_removes_rule_selected_fixed_action(self) -> None:
        ruleset = AblationRuleSetLoader().load(RULES, MANIFEST)
        processor = AblationDemoProcessor(
            provider=FakeStructuredProvider(
                {
                    "fever-infection-ablation-v0.1": [
                        _extraction_payload(
                            {
                                "fever_present": True,
                                "neutropenia_from_cancer_therapy": True,
                            }
                        )
                    ]
                }
            ),
            ruleset=ruleset,
            action_catalog=AblationActionCatalogLoader().load(
                ACTIONS,
                ruleset,
                MANIFEST,
            ),
            patient_information_catalog=_patient_information_catalog(ruleset),
            searcher=_UnavailableSearcher(),
            llm_model="qwen3.5:4b",
            embedding_model="ollama/qwen3-embedding:0.6b:384",
            vector_index_version="multi-pghd-v0.1-ablation",
        )

        result = processor.process(
            "항암치료 관련 호중구 감소가 있고 열이 있어요",
            trace_id=uuid4(),
        )

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)
        self.assertEqual("unavailable", result.retrieval_status)
        self.assertEqual((), result.matches)
        self.assertIsNotNone(result.action)
        assert result.action is not None
        self.assertEqual("FN_URGENT_EVALUATION_ABLATION", result.action.message_id)
        self.assertEqual((), result.patient_information)
        self.assertIsNotNone(result.handoff_report)
        assert result.handoff_report is not None
        self.assertEqual((), result.handoff_report.evidence)
        self.assertEqual("unavailable", result.handoff_report.retrieval_status)
        self.assertIn("검색 상태: unavailable", result.handoff_report.markdown)

    def test_draft_patient_information_is_hidden_without_removing_urgent_action(self) -> None:
        ruleset = AblationRuleSetLoader().load(RULES, MANIFEST)
        draft_catalog = replace(
            AblationPatientInformationCatalogLoader().load(
                PATIENT_INFORMATION,
                ruleset,
                MANIFEST,
            ),
            review_status="draft",
        )
        processor = AblationDemoProcessor(
            provider=FakeStructuredProvider(
                {
                    "fever-infection-ablation-v0.1": [
                        _extraction_payload(
                            {
                                "fever_present": True,
                                "neutropenia_from_cancer_therapy": True,
                            }
                        )
                    ]
                }
            ),
            ruleset=ruleset,
            action_catalog=AblationActionCatalogLoader().load(ACTIONS, ruleset, MANIFEST),
            patient_information_catalog=draft_catalog,
            searcher=_RecordingSearcher(),
            llm_model="qwen3.5:4b",
            embedding_model="ollama/qwen3-embedding:0.6b:384",
            vector_index_version="multi-pghd-v0.1-ablation",
        )

        result = processor.process(
            "항암치료 관련 호중구 감소가 있고 열이 있어요",
            trace_id=uuid4(),
        )

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)
        self.assertIsNotNone(result.action)
        self.assertEqual("grounded", result.retrieval_status)
        self.assertEqual((), result.patient_information)
        self.assertEqual("draft", result.versions["patient_information_review"])
        self.assertIsNotNone(result.handoff_report)
        assert result.handoff_report is not None
        self.assertEqual("grounded", result.handoff_report.retrieval_status)
        self.assertEqual(
            ("ASCO-IDSA-FN-2018#REC-1.1",),
            tuple(item.locator for item in result.handoff_report.evidence),
        )
        self.assertIn("검색 상태: grounded", result.handoff_report.markdown)

    def test_specific_induction_outpatient_rule_wins_over_general_urgent_rule(self) -> None:
        processor, _ = _processor(
            {
                "fever_present": True,
                "neutropenia_from_cancer_therapy": True,
                "induction_therapy_for_acute_leukemia": True,
                "outpatient_management_planned": True,
            }
        )

        result = processor.process(
            "열과 항암치료 관련 호중구 감소가 있고 관해유도치료 중 외래 계획이 있어요",
            trace_id=uuid4(),
        )

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)
        self.assertEqual(
            "FN_ACUTE_LEUKEMIA_INDUCTION_OUTPATIENT_REVIEW",
            result.rule_hits[0].rule_id,
        )
        self.assertIsNotNone(result.action)
        assert result.action is not None
        self.assertEqual(
            "FN_OUTPATIENT_SUITABILITY_REVIEW_ABLATION",
            result.action.message_id,
        )

    def test_model_unavailable_abstains_without_searching(self) -> None:
        searcher = _RecordingSearcher()
        processor = AblationDemoProcessor(
            provider=FakeStructuredProvider({}),
            ruleset=AblationRuleSetLoader().load(RULES, MANIFEST),
            action_catalog=AblationActionCatalogLoader().load(
                ACTIONS,
                AblationRuleSetLoader().load(RULES, MANIFEST),
                MANIFEST,
            ),
            patient_information_catalog=_patient_information_catalog(
                AblationRuleSetLoader().load(RULES, MANIFEST)
            ),
            searcher=searcher,
            llm_model="qwen3.5:4b",
            embedding_model="ollama/qwen3-embedding:0.6b:384",
            vector_index_version="multi-pghd-v0.1-ablation",
        )

        result = processor.process("합성 입력", trace_id=uuid4())

        self.assertEqual(DecisionStatus.ABSTAIN, result.status)
        self.assertEqual("model_unavailable", result.abstention_reason)
        self.assertIsNone(result.action)
        self.assertEqual((), result.patient_information)
        self.assertIsNone(result.handoff_report)
        self.assertEqual([], searcher.queries)


class AblationDemoApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        root = Path(self.temporary_directory.name)
        database_url = f"sqlite:///{root / 'careon.db'}"
        self.session_storage = SessionStorage(database_url)
        self.session_storage.initialize()
        self.audit_storage = AuditStorage(database_url)
        self.audit_storage.initialize()
        self.processor, self.searcher = _processor(
            {
                "symptom_onset_text": "오늘 아침부터",
                "symptom_duration_text": "약 3시간",
                "reported_temperature_celsius": 39.0,
                "fever_present": True,
                "neutropenia_from_cancer_therapy": True,
            }
        )
        self.client = TestClient(
            create_app(
                AppServices(
                    session_storage=self.session_storage,
                    audit_storage=self.audit_storage,
                    artifact_gate=_AlwaysBlockedGate(),
                    activation_manifest_path=root / "missing.json",
                    ablation_processor=self.processor,
                )
            )
        )

    def tearDown(self) -> None:
        self.client.close()
        self.session_storage.close()
        self.audit_storage.close()
        self.temporary_directory.cleanup()

    def test_ablation_message_runs_while_product_message_stays_blocked(self) -> None:
        session = self.client.post(
            "/api/v1/ablation/sessions",
            json={
                "synthetic": True,
                "profile": {
                    "fixture_id": "PROFILE_HANDOFF_001",
                    "age_years": 54,
                    "eln_risk_group": "adverse",
                    "mrd_status": "positive",
                    "stem_cell_transplant_received": False,
                    "central_venous_catheter_present": True,
                    "latest_blood_test_date": "2026-07-18",
                    "anc": {"value": 0.3, "unit": "10^9/L"},
                    "platelet": {"value": 42, "unit": "10^9/L"},
                    "discharge_date": "2026-07-17",
                    "next_outpatient_date": "2026-07-22",
                },
            },
        )
        session_id = session.json()["session_id"]

        ablation = self.client.post(
            f"/api/v1/ablation/sessions/{session_id}/messages",
            json={
                "synthetic": True,
                "message": "항암치료 관련 호중구 감소가 있고 열이 39도예요",
            },
        )
        product = self.client.post(
            f"/api/v1/sessions/{session_id}/messages",
            json={"synthetic": True, "message": "항암치료 중이고 열이 39도예요"},
        )

        self.assertEqual(201, session.status_code)
        self.assertEqual(200, ablation.status_code)
        self.assertEqual("ablation", ablation.json()["execution_mode"])
        self.assertIn(
            "FN_FEVER_NEUTROPENIA_EVALUATION",
            ablation.json()["candidate_rule_ids"],
        )
        self.assertIn("excluded_rule_ids", ablation.json())
        self.assertEqual("urgent_evaluation", ablation.json()["status"])
        self.assertEqual(
            "FN_URGENT_EVALUATION_ABLATION",
            ablation.json()["action"]["message_id"],
        )
        self.assertEqual("immediate", ablation.json()["action"]["urgency"])
        self.assertEqual("grounded", ablation.json()["retrieval_status"])
        self.assertGreaterEqual(len(ablation.json()["patient_information"]), 1)
        self.assertEqual(
            "왜 빠른 평가가 필요한가요?",
            ablation.json()["patient_information"][0]["title"],
        )
        self.assertEqual(
            "urgent_evaluation",
            ablation.json()["handoff_report"]["status"],
        )
        self.assertEqual(
            54,
            ablation.json()["handoff_report"]["patient_profile"]["age_years"],
        )
        self.assertEqual(
            "오늘 아침부터",
            ablation.json()["timeline_entry"]["symptom_onset_text"],
        )
        self.assertEqual(
            "약 3시간",
            ablation.json()["handoff_report"]["timeline"][0]["symptom_duration_text"],
        )
        self.assertEqual(
            [{"name": "reported_temperature", "value": 39.0, "unit": "°C"}],
            ablation.json()["timeline_entry"]["explicit_measurements"],
        )
        self.assertEqual(
            "urgent_evaluation",
            ablation.json()["handoff_report"]["risk_history"][0]["status"],
        )
        self.assertEqual(
            "FN_FEVER_NEUTROPENIA_EVALUATION",
            ablation.json()["handoff_report"]["applied_rules"][0]["rule_id"],
        )
        self.assertEqual(
            ablation.json()["versions"],
            ablation.json()["handoff_report"]["versions"],
        )
        self.assertIn(
            "항암치료 관련 호중구 감소가 있고 열이 39도예요",
            ablation.json()["handoff_report"]["conversation"],
        )
        self.assertEqual("configuration_blocked", product.json()["status"])
        self.assertEqual(["activation_manifest_missing"], product.json()["configuration_blockers"])

    def test_ablation_message_references_stored_visit_profile_in_response_and_rag(self) -> None:
        session = self.client.post(
            "/api/v1/ablation/sessions",
            json={
                "synthetic": True,
                "profile": {
                    "fixture_id": "VISIT_AML_20260718",
                    "age_years": 54,
                    "latest_blood_test_date": "2026-07-18",
                    "anc": {"value": 0.3, "unit": "10^9/L"},
                    "discharge_date": "2026-07-17",
                    "next_outpatient_date": "2026-07-22",
                },
            },
        )

        response = self.client.post(
            f"/api/v1/ablation/sessions/{session.json()['session_id']}/messages",
            json={
                "synthetic": True,
                "message": "항암치료 관련 호중구 감소가 있고 열이 39도예요",
            },
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual("VISIT_AML_20260718", response.json()["profile_context"]["fixture_id"])
        self.assertIn(
            "latest_blood_test_date",
            response.json()["profile_context"]["referenced_fields"],
        )
        self.assertIn("latest_blood_test_date=2026-07-18", self.searcher.queries[-1])
        self.assertIn("anc=0.3 10^9/L", self.searcher.queries[-1])

        restored = self.client.get(f"/api/v1/ablation/sessions/{session.json()['session_id']}")
        self.assertEqual("VISIT_AML_20260718", restored.json()["profile"]["fixture_id"])

    def test_ablation_api_applies_explicit_visit_neutropenia_to_fever_message(self) -> None:
        processor, _ = _processor({"reported_temperature_celsius": 39.0, "fever_present": True})
        root = Path(self.temporary_directory.name)
        client = TestClient(
            create_app(
                AppServices(
                    session_storage=self.session_storage,
                    audit_storage=self.audit_storage,
                    artifact_gate=_AlwaysBlockedGate(),
                    activation_manifest_path=root / "missing.json",
                    ablation_processor=processor,
                )
            )
        )
        session = client.post(
            "/api/v1/ablation/sessions",
            json={
                "synthetic": True,
                "profile": {
                    "fixture_id": "VISIT_NEUTROPENIA_TRUE",
                    "neutropenia_from_cancer_therapy": True,
                },
            },
        )

        response = client.post(
            f"/api/v1/ablation/sessions/{session.json()['session_id']}/messages",
            json={"synthetic": True, "message": "열이 39도예요"},
        )
        client.close()

        self.assertEqual(200, response.status_code)
        self.assertEqual("urgent_evaluation", response.json()["status"])
        self.assertIsNone(response.json()["follow_up_question"])
        self.assertEqual(
            ["neutropenia_from_cancer_therapy"],
            response.json()["profile_context"]["applied_fields"],
        )
        self.assertIn(
            "합성 내원 기록에서 항암치료 관련 호중구 감소 상태가 확인됨",
            response.json()["handoff_report"]["confirmed_facts"],
        )

    def test_ablation_message_requires_configured_processor(self) -> None:
        root = Path(self.temporary_directory.name)
        unconfigured = TestClient(
            create_app(
                AppServices(
                    session_storage=self.session_storage,
                    audit_storage=self.audit_storage,
                    artifact_gate=_AlwaysBlockedGate(),
                    activation_manifest_path=root / "missing.json",
                )
            )
        )
        session = unconfigured.post(
            "/api/v1/ablation/sessions",
            json={"synthetic": True, "profile": {}},
        )

        response = unconfigured.post(
            f"/api/v1/ablation/sessions/{session.json()['session_id']}/messages",
            json={"synthetic": True, "message": "합성 입력"},
        )

        self.assertEqual(503, response.status_code)
        self.assertEqual("ablation_processor_unavailable", response.json()["code"])
        unconfigured.close()

    def test_ablation_session_persists_and_reuses_multi_turn_context(self) -> None:
        processor, _ = _processor_sequence(
            [
                {"reported_temperature_celsius": 39.0, "fever_present": True},
                {},
            ]
        )
        root = Path(self.temporary_directory.name)
        multi_turn = TestClient(
            create_app(
                AppServices(
                    session_storage=self.session_storage,
                    audit_storage=self.audit_storage,
                    artifact_gate=_AlwaysBlockedGate(),
                    activation_manifest_path=root / "missing.json",
                    ablation_processor=processor,
                )
            )
        )
        session = multi_turn.post(
            "/api/v1/ablation/sessions",
            json={"synthetic": True, "profile": {}},
        )
        session_id = session.json()["session_id"]

        first = multi_turn.post(
            f"/api/v1/ablation/sessions/{session_id}/messages",
            json={"synthetic": True, "message": "열이 39도예요"},
        )
        second = multi_turn.post(
            f"/api/v1/ablation/sessions/{session_id}/messages",
            json={"synthetic": True, "message": "네"},
        )

        self.assertEqual("needs_info", first.json()["status"])
        self.assertEqual("not_run", first.json()["retrieval_status"])
        self.assertEqual(
            "neutropenia_from_cancer_therapy",
            first.json()["follow_up_question"]["field"],
        )
        self.assertEqual("urgent_evaluation", second.json()["status"])
        self.assertEqual(39.0, second.json()["extraction"]["reported_temperature_celsius"])
        turns = self.session_storage.read_ablation_messages(UUID(session_id))
        self.assertEqual(2, len(turns))
        self.assertIsNotNone(turns[-1].response.handoff_report)
        assert turns[-1].response.handoff_report is not None
        self.assertEqual(
            ["열이 39도예요", "네"],
            turns[-1].response.handoff_report.conversation,
        )
        self.assertEqual(
            ["열이 39도예요", "네"],
            [entry["original_text"] for entry in second.json()["handoff_report"]["timeline"]],
        )
        self.assertEqual(2, len(second.json()["handoff_report"]["risk_history"]))

        restored = multi_turn.get(f"/api/v1/ablation/sessions/{session_id}")
        report = multi_turn.get(f"/api/v1/ablation/sessions/{session_id}/report")

        self.assertEqual(200, restored.status_code)
        self.assertEqual(session_id, restored.json()["session_id"])
        self.assertEqual(
            ["열이 39도예요", "네"],
            [turn["request"]["message"] for turn in restored.json()["turns"]],
        )
        self.assertEqual("urgent_evaluation", restored.json()["turns"][-1]["response"]["status"])
        self.assertEqual(200, report.status_code)
        self.assertEqual(
            second.json()["handoff_report"]["report_id"],
            report.json()["report_id"],
        )
        multi_turn.close()

    def test_ablation_report_read_returns_not_found_before_report_generation(self) -> None:
        session = self.client.post(
            "/api/v1/ablation/sessions",
            json={"synthetic": True, "profile": {}},
        )
        session_id = session.json()["session_id"]

        response = self.client.get(f"/api/v1/ablation/sessions/{session_id}/report")

        self.assertEqual(404, response.status_code)
        self.assertEqual("handoff_report_not_found", response.json()["code"])


if __name__ == "__main__":
    unittest.main()
