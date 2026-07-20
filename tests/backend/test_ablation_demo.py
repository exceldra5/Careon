from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from careon.api.app import AppServices, create_app
from careon.api.contracts import DecisionStatus
from careon.artifacts.gate import ArtifactGateResult, GateBlocker, GateStatus
from careon.audit.storage import AuditStorage
from careon.llm.providers import FakeStructuredProvider
from careon.rag.inspector import VectorSearchMatchView, VectorSearchView
from careon.rules.ablation import AblationRuleSetLoader
from careon.sessions.ablation import (
    EXTRACTION_SYSTEM_PROMPT,
    AblationDemoProcessor,
    FeverInfectionExtraction,
)
from careon.sessions.storage import SessionStorage

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "_workspace/fever-infection-clinical-rules-v0.1-ablation.json"
MANIFEST = ROOT / "data/evidence/manifest/ablation/fever-infection-v0.1.json"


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
    ) -> VectorSearchView:
        del top_k, min_score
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
                    text_preview="fixture evidence preview",
                    score=0.91,
                ),
            ),
            blockers=(),
        )


def _processor(fields: dict[str, object]) -> tuple[AblationDemoProcessor, _RecordingSearcher]:
    provider = FakeStructuredProvider(
        {
            "fever-infection-ablation-v0.1": [
                {
                    "reported_temperature_celsius": fields.pop(
                        "reported_temperature_celsius", None
                    ),
                    "fever_present": fields.pop("fever_present", None),
                    "neutropenia_from_cancer_therapy": fields.pop(
                        "neutropenia_from_cancer_therapy", None
                    ),
                    "outpatient_febrile_neutropenia_treatment": fields.pop(
                        "outpatient_febrile_neutropenia_treatment", None
                    ),
                    "no_defervescence_after_2_to_3_days": fields.pop(
                        "no_defervescence_after_2_to_3_days", None
                    ),
                    "fever_recurrence_after_defervescence": fields.pop(
                        "fever_recurrence_after_defervescence", None
                    ),
                    "new_infection_signs_present": fields.pop("new_infection_signs_present", None),
                    "induction_therapy_for_acute_leukemia": fields.pop(
                        "induction_therapy_for_acute_leukemia", None
                    ),
                    "outpatient_management_planned": fields.pop(
                        "outpatient_management_planned", None
                    ),
                }
            ]
        }
    )
    if fields:
        raise AssertionError(f"unknown extraction fixture fields: {sorted(fields)}")
    searcher = _RecordingSearcher()
    processor = AblationDemoProcessor(
        provider=provider,
        ruleset=AblationRuleSetLoader().load(RULES, MANIFEST),
        searcher=searcher,
        llm_model="qwen3.5:4b",
        embedding_model="ollama/qwen3-embedding:0.6b:384",
    )
    return processor, searcher


class AblationDemoProcessorTests(unittest.TestCase):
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

    def test_korean_reported_temperature_is_copied_without_threshold_interpretation(
        self,
    ) -> None:
        processor, _ = _processor({"fever_present": True})

        result = processor.process("열이 39도예요", trace_id=uuid4())

        assert result.extraction is not None
        self.assertEqual(39.0, result.extraction.reported_temperature_celsius)

    def test_explicit_fever_without_neutropenia_requests_missing_information(self) -> None:
        processor, searcher = _processor(
            {"reported_temperature_celsius": 39.0, "fever_present": True}
        )

        result = processor.process("열이 39도예요", trace_id=uuid4())

        self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)
        self.assertEqual(39.0, result.extraction.reported_temperature_celsius)
        self.assertIn("neutropenia_from_cancer_therapy", result.missing_fields)
        self.assertEqual("grounded", result.retrieval_status)
        self.assertEqual("ASCO-IDSA-FN-2018#REC-1.1", result.matches[0].locator)
        self.assertEqual(["열이 39도예요"], searcher.queries)
        self.assertNotIn("action", result.__dict__)
        self.assertNotIn("fixed_message", result.__dict__)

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
        self.assertEqual("fever-infection-v0.1-ablation", result.versions["rules"])
        self.assertEqual("qwen3.5:4b", result.versions["llm"])
        self.assertEqual("ollama/qwen3-embedding:0.6b:384", result.versions["embedding"])

    def test_model_unavailable_abstains_without_searching(self) -> None:
        searcher = _RecordingSearcher()
        processor = AblationDemoProcessor(
            provider=FakeStructuredProvider({}),
            ruleset=AblationRuleSetLoader().load(RULES, MANIFEST),
            searcher=searcher,
            llm_model="qwen3.5:4b",
            embedding_model="ollama/qwen3-embedding:0.6b:384",
        )

        result = processor.process("합성 입력", trace_id=uuid4())

        self.assertEqual(DecisionStatus.ABSTAIN, result.status)
        self.assertEqual("model_unavailable", result.abstention_reason)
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
        self.processor, _ = _processor(
            {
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
            json={"synthetic": True, "profile": {}},
        )
        session_id = session.json()["session_id"]

        ablation = self.client.post(
            f"/api/v1/ablation/sessions/{session_id}/messages",
            json={"synthetic": True, "message": "항암치료 중이고 열이 39도예요"},
        )
        product = self.client.post(
            f"/api/v1/sessions/{session_id}/messages",
            json={"synthetic": True, "message": "항암치료 중이고 열이 39도예요"},
        )

        self.assertEqual(201, session.status_code)
        self.assertEqual(200, ablation.status_code)
        self.assertEqual("ablation", ablation.json()["execution_mode"])
        self.assertEqual("urgent_evaluation", ablation.json()["status"])
        self.assertEqual("grounded", ablation.json()["retrieval_status"])
        self.assertEqual("configuration_blocked", product.json()["status"])
        self.assertEqual(["activation_manifest_missing"], product.json()["configuration_blockers"])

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


if __name__ == "__main__":
    unittest.main()
