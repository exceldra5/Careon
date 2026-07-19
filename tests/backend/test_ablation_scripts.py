from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.build_ablation_rag import build_ablation_index
from scripts.evaluate_ablation_rules import evaluate_synthetic_observation

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data/evidence/manifest/ablation/fever-infection-v0.1.json"
RULES = ROOT / "_workspace/fever-infection-clinical-rules-v0.1-ablation.json"
OBSERVATION = ROOT / "data/ablation/synthetic-observations/fever-neutropenia.json"


class AblationScriptTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
