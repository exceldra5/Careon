from __future__ import annotations

import json
import unittest
from pathlib import Path

from careon.artifacts.ablation import load_ablation_evidence_manifest
from careon.rag.ablation import AblationCorpusLoader

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data/evidence/manifest/ablation/multi-pghd-v0.1.json"
SHAREABLE_SECTIONS = (
    ROOT / "data/evidence/sections/ablation/multi-pghd-shareable-v0.1.json"
)


class MultiPghdEvidenceTests(unittest.TestCase):
    def test_manifest_registers_exact_multi_domain_locators_and_permissions(self) -> None:
        manifest = load_ablation_evidence_manifest(MANIFEST)
        payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
        documents = {item["document_id"]: item for item in payload["documents"]}

        self.assertEqual("multi-pghd-v0.1-ablation", manifest.version)
        self.assertEqual("local_only", documents["ELN-AML-2022"]["storage_permission"])
        self.assertEqual(
            "repository_allowed",
            documents["GRANROTH-AML-SURVIVORSHIP-2022"]["storage_permission"],
        )
        self.assertEqual(
            "metadata_only",
            documents["BRYANT-ACUTE-LEUKEMIA-ED-2015"]["storage_permission"],
        )
        location_ids = {
            location["location_id"]
            for document in payload["documents"]
            for location in document["source_locations"]
        }
        self.assertIn("ELN-AML-2022#SUPPORTIVE-CARE-BLEEDING-RISK", location_ids)
        self.assertIn(
            "GRANROTH-AML-SURVIVORSHIP-2022#LATE-EFFECTS-FATIGUE",
            location_ids,
        )
        self.assertIn(
            "BRYANT-ACUTE-LEUKEMIA-ED-2015#ED-RESPIRATORY-DISTRESS",
            location_ids,
        )

    def test_shareable_corpus_preserves_domain_rule_and_review_metadata(self) -> None:
        corpus = AblationCorpusLoader().load(MANIFEST, SHAREABLE_SECTIONS)

        self.assertEqual("multi-pghd-shareable-v0.1-ablation", corpus.corpus_version)
        self.assertTrue(corpus.chunks)
        self.assertEqual({"fatigue"}, {item.clinical_domain for item in corpus.chunks})
        self.assertEqual({"evidence_only"}, {item.review_status for item in corpus.chunks})
        self.assertTrue(all(not item.applicable_rule_ids for item in corpus.chunks))


if __name__ == "__main__":
    unittest.main()
