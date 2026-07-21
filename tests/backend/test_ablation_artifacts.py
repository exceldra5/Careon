from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from careon.actions.ablation import AblationActionCatalogLoader
from careon.api.contracts import DecisionStatus
from careon.information.ablation import AblationPatientInformationCatalogLoader
from careon.rag.ablation import AblationArtifactError, AblationCorpusLoader
from careon.rag.inspector import VectorSearchMatchView
from careon.rules.ablation import AblationRuleSetLoader
from careon.rules.engine import DeterministicRuleEngine


def _manifest(*, storage_permission: str = "local_only") -> dict[str, object]:
    return {
        "manifest_version": "fixture-manifest-v1-ablation",
        "review": {"status": "approved", "reviewer": None, "reviewed_at": None},
        "documents": [
            {
                "document_id": "FIXTURE_DOC_001",
                "title": "Synthetic Fixture Document",
                "publisher": "Fixture Publisher",
                "version": "fixture-v1",
                "published_at": "2000-01-01",
                "source_url": "https://example.com/fixture",
                "original_filename": "fixture.pdf",
                "sha256": "a" * 64,
                "status": "approved",
                "storage_permission": storage_permission,
                "registered_by": "fixture",
                "registered_at": "2000-01-01",
                "source_locations": [
                    {
                        "location_id": "FIXTURE_DOC_001#section-a",
                        "locator": "PDF page 1",
                        "clinical_scope": "Synthetic test scope",
                    }
                ],
            }
        ],
    }


def _rules() -> dict[str, object]:
    return {
        "ruleset_version": "fixture-rules-v1-ablation",
        "review": {"status": "approved", "reviewer": None, "reviewed_at": None},
        "rules": [
            {
                "id": "FIXTURE_RULE_001",
                "version": "fixture-v1-ablation",
                "status": "approved",
                "required_fields": ["fixture_signal"],
                "conditions": [
                    {
                        "field": "fixture_signal",
                        "operator": "eq",
                        "value": True,
                        "unit": None,
                        "source_ref": "FIXTURE_DOC_001#section-a",
                    }
                ],
                "priority": 100,
                "result": "urgent_evaluation",
                "fixed_message_id": "FIXTURE_URGENT_MESSAGE",
                "source_refs": ["FIXTURE_DOC_001#section-a"],
            }
        ],
    }


def _actions() -> dict[str, object]:
    return {
        "action_catalog_version": "fixture-actions-v1-ablation",
        "review": {"status": "approved", "reviewer": None, "reviewed_at": None},
        "actions": [
            {
                "message_id": "FIXTURE_URGENT_MESSAGE",
                "status": "urgent_evaluation",
                "urgency": "immediate",
                "title": "지금 의료진의 평가를 받으세요",
                "steps": ["담당 의료진에게 지금 연락하세요."],
                "source_refs": ["FIXTURE_DOC_001#section-a"],
            }
        ],
    }


def _patient_information() -> dict[str, object]:
    return {
        "patient_information_catalog_version": "fixture-information-v1-ablation",
        "review": {"status": "approved", "reviewer": None, "reviewed_at": None},
        "entries": [
            {
                "information_id": "FIXTURE_INFORMATION_001",
                "source_ref": "FIXTURE_DOC_001#section-a",
                "title": "왜 빠른 평가가 필요한가요?",
                "body": "합성 근거와 연결된 환자용 설명입니다.",
            }
        ],
    }


class AblationArtifactLoaderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.manifest_path = self.root / "manifest.json"
        self.rules_path = self.root / "rules.json"
        self.actions_path = self.root / "actions.json"
        self.patient_information_path = self.root / "patient-information.json"
        self.sections_path = self.root / "sections.json"
        self._write(self.manifest_path, _manifest())
        self._write(self.rules_path, _rules())
        self._write(self.actions_path, _actions())
        self._write(self.patient_information_path, _patient_information())
        self._write(
            self.sections_path,
            {
                "corpus_version": "fixture-corpus-v1-ablation",
                "manifest_version": "fixture-manifest-v1-ablation",
                "sections": [
                    {
                        "document_id": "FIXTURE_DOC_001",
                        "location_id": "FIXTURE_DOC_001#section-a",
                        "clinical_domain": "fever_infection",
                        "applicable_rule_ids": ["FIXTURE_RULE_001"],
                        "review_status": "approved",
                        "text": "synthetic fever infection fixture",
                    }
                ],
            },
        )

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    @staticmethod
    def _write(path: Path, payload: dict[str, object]) -> None:
        path.write_text(json.dumps(payload), encoding="utf-8")

    def test_reviewerless_ablation_rules_load_and_run(self) -> None:
        ruleset = AblationRuleSetLoader().load(self.rules_path, self.manifest_path)

        result = DeterministicRuleEngine().evaluate({"fixture_signal": True}, ruleset)

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)
        self.assertEqual(("FIXTURE_RULE_001",), tuple(hit.rule_id for hit in result.hits))

    def test_reviewerless_fixed_actions_are_traceable_to_rules_and_manifest(self) -> None:
        ruleset = AblationRuleSetLoader().load(self.rules_path, self.manifest_path)

        catalog = AblationActionCatalogLoader().load(
            self.actions_path,
            ruleset,
            self.manifest_path,
        )

        action = catalog.require("FIXTURE_URGENT_MESSAGE")
        self.assertEqual(DecisionStatus.URGENT_EVALUATION, action.status)
        self.assertEqual("immediate", action.urgency)
        self.assertEqual(("FIXTURE_DOC_001#section-a",), action.source_refs)

    def test_reviewed_self_care_action_can_use_routine_urgency(self) -> None:
        rules = _rules()
        rules["rules"][0]["result"] = "self_care"  # type: ignore[index]
        rules["rules"][0]["fixed_message_id"] = "FIXTURE_SELF_CARE"  # type: ignore[index]
        actions = _actions()
        actions["actions"][0].update(  # type: ignore[index]
            {
                "message_id": "FIXTURE_SELF_CARE",
                "status": "self_care",
                "urgency": "routine",
                "title": "근거에 따라 증상을 관찰해 주세요",
            }
        )
        self._write(self.rules_path, rules)
        self._write(self.actions_path, actions)
        ruleset = AblationRuleSetLoader().load(self.rules_path, self.manifest_path)

        action = (
            AblationActionCatalogLoader()
            .load(
                self.actions_path,
                ruleset,
                self.manifest_path,
            )
            .require("FIXTURE_SELF_CARE")
        )

        self.assertEqual(DecisionStatus.SELF_CARE, action.status)
        self.assertEqual("routine", action.urgency)

    def test_action_loader_rejects_source_not_declared_by_linked_rule(self) -> None:
        actions = _actions()
        actions["actions"][0]["source_refs"] = ["FIXTURE_DOC_001#unknown"]  # type: ignore[index]
        self._write(self.actions_path, actions)
        ruleset = AblationRuleSetLoader().load(self.rules_path, self.manifest_path)

        with self.assertRaisesRegex(AblationArtifactError, "source reference"):
            AblationActionCatalogLoader().load(
                self.actions_path,
                ruleset,
                self.manifest_path,
            )

    def test_patient_information_is_traceable_to_rule_and_manifest(self) -> None:
        ruleset = AblationRuleSetLoader().load(self.rules_path, self.manifest_path)

        catalog = AblationPatientInformationCatalogLoader().load(
            self.patient_information_path,
            ruleset,
            self.manifest_path,
        )

        entry = catalog.require("FIXTURE_DOC_001#section-a")
        self.assertEqual("FIXTURE_INFORMATION_001", entry.information_id)
        self.assertEqual("왜 빠른 평가가 필요한가요?", entry.title)
        self.assertEqual("approved", catalog.review_status)

    def test_draft_patient_information_is_loaded_for_review_but_never_selected(self) -> None:
        payload = _patient_information()
        payload["review"]["status"] = "draft"  # type: ignore[index]
        self._write(self.patient_information_path, payload)
        ruleset = AblationRuleSetLoader().load(self.rules_path, self.manifest_path)

        catalog = AblationPatientInformationCatalogLoader().load(
            self.patient_information_path,
            ruleset,
            self.manifest_path,
        )
        matches = (
            VectorSearchMatchView(
                chunk_id="CHUNK_FIXTURE_001",
                document_id="FIXTURE_DOC_001",
                document_version="fixture-v1",
                document_title="Synthetic Fixture Document",
                locator="FIXTURE_DOC_001#section-a",
                clinical_domain="fever_infection",
                applicable_rule_ids=("FIXTURE_RULE_001",),
                review_status="approved",
                text_preview="synthetic fixture evidence",
                score=0.9,
            ),
        )

        self.assertEqual("draft", catalog.review_status)
        self.assertEqual(
            (),
            catalog.select(
                matches,
                allowed_source_refs=("FIXTURE_DOC_001#section-a",),
            ),
        )

    def test_approved_patient_information_rejects_nonapproved_retrieval_match(self) -> None:
        ruleset = AblationRuleSetLoader().load(self.rules_path, self.manifest_path)
        catalog = AblationPatientInformationCatalogLoader().load(
            self.patient_information_path,
            ruleset,
            self.manifest_path,
        )
        match = VectorSearchMatchView(
            chunk_id="CHUNK_FIXTURE_001",
            document_id="FIXTURE_DOC_001",
            document_version="fixture-v1",
            document_title="Synthetic Fixture Document",
            locator="FIXTURE_DOC_001#section-a",
            clinical_domain="fever_infection",
            applicable_rule_ids=("FIXTURE_RULE_001",),
            review_status="evidence_only",
            text_preview="synthetic fixture evidence",
            score=0.9,
        )

        selected = catalog.select(
            (match,),
            allowed_source_refs=("FIXTURE_DOC_001#section-a",),
        )

        self.assertEqual((), selected)

    def test_patient_information_rejects_unlinked_source(self) -> None:
        payload = _patient_information()
        payload["entries"][0]["source_ref"] = "FIXTURE_DOC_001#unknown"  # type: ignore[index]
        self._write(self.patient_information_path, payload)
        ruleset = AblationRuleSetLoader().load(self.rules_path, self.manifest_path)

        with self.assertRaisesRegex(AblationArtifactError, "source reference"):
            AblationPatientInformationCatalogLoader().load(
                self.patient_information_path,
                ruleset,
                self.manifest_path,
            )

    def test_rule_loader_rejects_unknown_source_reference(self) -> None:
        payload = _rules()
        payload["rules"][0]["source_refs"] = ["FIXTURE_DOC_001#unknown"]  # type: ignore[index]
        self._write(self.rules_path, payload)

        with self.assertRaisesRegex(AblationArtifactError, "source reference"):
            AblationRuleSetLoader().load(self.rules_path, self.manifest_path)

    def test_rule_loader_rejects_non_ablation_version(self) -> None:
        payload = _rules()
        payload["ruleset_version"] = "fixture-rules-v1"
        self._write(self.rules_path, payload)

        with self.assertRaisesRegex(AblationArtifactError, "ablation"):
            AblationRuleSetLoader().load(self.rules_path, self.manifest_path)

    def test_corpus_loader_builds_traceable_chunks(self) -> None:
        corpus = AblationCorpusLoader().load(self.manifest_path, self.sections_path)

        self.assertEqual("fixture-manifest-v1-ablation", corpus.manifest_version)
        self.assertEqual("fixture-corpus-v1-ablation", corpus.corpus_version)
        self.assertEqual(1, len(corpus.chunks))
        self.assertEqual("FIXTURE_DOC_001", corpus.chunks[0].document_id)
        self.assertEqual("FIXTURE_DOC_001#section-a", corpus.chunks[0].locator)
        self.assertEqual("fever_infection", corpus.chunks[0].clinical_domain)
        self.assertEqual(("FIXTURE_RULE_001",), corpus.chunks[0].applicable_rule_ids)

    def test_corpus_loader_rejects_metadata_only_document_text(self) -> None:
        self._write(self.manifest_path, _manifest(storage_permission="metadata_only"))

        with self.assertRaisesRegex(AblationArtifactError, "local text use"):
            AblationCorpusLoader().load(self.manifest_path, self.sections_path)

    def test_corpus_loader_rejects_manifest_version_mismatch(self) -> None:
        sections = json.loads(self.sections_path.read_text(encoding="utf-8"))
        sections["manifest_version"] = "different-v1-ablation"
        self._write(self.sections_path, sections)

        with self.assertRaisesRegex(AblationArtifactError, "manifest version"):
            AblationCorpusLoader().load(self.manifest_path, self.sections_path)


if __name__ == "__main__":
    unittest.main()
