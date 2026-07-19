from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from careon.evaluation.ablation import AblationEvaluationStatus, AblationVariant
from careon.rag.pipeline import HashingEmbeddingProvider
from careon.rag.providers import OllamaEmbeddingProvider
from scripts.build_ablation_rag import build_ablation_index, create_embedding_provider
from scripts.evaluate_ablation_rules import evaluate_synthetic_observation
from scripts.run_ablation_evaluation import run_ablation_evaluation

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data/evidence/manifest/ablation/fever-infection-v0.1.json"
RULES = ROOT / "_workspace/fever-infection-clinical-rules-v0.1-ablation.json"
OBSERVATION = ROOT / "data/ablation/synthetic-observations/fever-neutropenia.json"


class AblationScriptTests(unittest.TestCase):
    def test_embedding_factory_selects_hashing_or_local_ollama_without_fallback(self) -> None:
        hashing = create_embedding_provider("hashing", dimensions=64)
        ollama = create_embedding_provider(
            "ollama",
            dimensions=64,
            model="qwen3-embedding:0.6b",
            base_url="http://127.0.0.1:11434",
        )

        self.assertIsInstance(hashing, HashingEmbeddingProvider)
        self.assertIsInstance(ollama, OllamaEmbeddingProvider)
        self.assertEqual("careon-hashing-chargram-v1:64", hashing.model)
        self.assertEqual("ollama/qwen3-embedding:0.6b:64", ollama.model)

    def test_rule_script_evaluates_only_explicitly_synthetic_input(self) -> None:
        result = evaluate_synthetic_observation(OBSERVATION, RULES, MANIFEST)

        self.assertEqual("ablation", result["execution_mode"])
        self.assertTrue(result["synthetic"])
        self.assertEqual("urgent_evaluation", result["status"])
        self.assertEqual("FN_FEVER_NEUTROPENIA_EVALUATION", result["hits"][0]["rule_id"])

    def test_rag_script_builds_searchable_candidate_index(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            sections_path = root / "sections.json"
            sections_path.write_text(
                json.dumps(
                    {
                        "corpus_version": "fixture-corpus-v1-ablation",
                        "manifest_version": "fever-infection-v0.1-ablation",
                        "sections": [
                            {
                                "document_id": "ASCO-IDSA-FN-2018",
                                "location_id": "ASCO-IDSA-FN-2018#REC-1.1",
                                "text": "synthetic fever infection fixture",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            database_path = root / "rag.sqlite3"

            result = build_ablation_index(
                MANIFEST,
                sections_path,
                database_path,
                index_id="FIXTURE_ABLATION_INDEX",
                dimensions=64,
                query="fever infection",
            )
            rebuilt = build_ablation_index(
                MANIFEST,
                sections_path,
                database_path,
                index_id="FIXTURE_ABLATION_INDEX",
                dimensions=64,
                query="fever infection",
            )

        self.assertEqual("candidate", result["index_status"])
        self.assertEqual(1, result["chunk_count"])
        self.assertEqual("grounded", result["retrieval"]["status"])
        self.assertEqual(
            "ASCO-IDSA-FN-2018#REC-1.1",
            result["retrieval"]["matches"][0]["location_id"],
        )
        self.assertEqual(result["database_sha256"], rebuilt["database_sha256"])

    def test_comparison_script_runs_rule_rag_variants_on_same_synthetic_case(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            sections_path = root / "sections.json"
            sections_path.write_text(
                json.dumps(
                    {
                        "corpus_version": "fixture-corpus-v1-ablation",
                        "manifest_version": "fever-infection-v0.1-ablation",
                        "sections": [
                            {
                                "document_id": "ASCO-IDSA-FN-2018",
                                "location_id": "ASCO-IDSA-FN-2018#REC-1.1",
                                "text": "fever neutropenia infection",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            suite_path = root / "suite.json"
            suite_path.write_text(
                json.dumps(
                    {
                        "suite_version": "fixture-suite-v1-ablation",
                        "cases": [
                            {
                                "case_id": "ABLATION_FIXTURE_001",
                                "synthetic": True,
                                "observation": {
                                    "fever_present": True,
                                    "neutropenia_from_cancer_therapy": True,
                                },
                                "query": "fever neutropenia infection",
                                "expected": {
                                    "rule_status": "urgent_evaluation",
                                    "rule_ids": ["FN_FEVER_NEUTROPENIA_EVALUATION"],
                                    "retrieval_status": "grounded",
                                    "source_refs": ["ASCO-IDSA-FN-2018#REC-1.1"],
                                },
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            report = run_ablation_evaluation(
                suite_path=suite_path,
                rules_path=RULES,
                manifest_path=MANIFEST,
                sections_path=sections_path,
                database_path=root / "rag.sqlite3",
                embedding=HashingEmbeddingProvider(dimensions=64),
                index_id="FIXTURE_INDEX_ABLATION",
            )

        summaries = {summary.variant: summary for summary in report.summaries}
        self.assertEqual(AblationEvaluationStatus.TECHNICAL_PASS, report.status)
        self.assertEqual(1.0, summaries[AblationVariant.RULE_ONLY].pass_rate)
        self.assertEqual(1.0, summaries[AblationVariant.RAG_ONLY].pass_rate)
        self.assertEqual(1.0, summaries[AblationVariant.RULE_RAG].pass_rate)


if __name__ == "__main__":
    unittest.main()
