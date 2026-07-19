from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from careon.evidence.workbench import (
    EvidenceRegistration,
    EvidenceWorkbench,
    ExtractionStatus,
    StoragePermission,
)


def _registration(permission: StoragePermission) -> EvidenceRegistration:
    return EvidenceRegistration(
        document_id="FIXTURE_DOC_001",
        title="Synthetic Fixture Document",
        publisher="Fixture Publisher",
        version="fixture-v1",
        published_at=date(2000, 1, 1),
        source_url="https://example.invalid/fixture-document",
        storage_permission=permission,
        registered_by="synthetic-registrant",
    )


class EvidenceWorkbenchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.data_root = self.root / "data"
        self.source = self.root / "fixture-source.txt"
        self.source.write_text("fixture alpha\n\nfixture beta\n", encoding="utf-8")
        self.workbench = EvidenceWorkbench(self.data_root)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_metadata_only_registration_does_not_copy_source_or_local_path(self) -> None:
        result = self.workbench.register(
            self.source,
            _registration(StoragePermission.METADATA_ONLY),
        )

        manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
        serialized = result.manifest_path.read_text(encoding="utf-8")
        document = manifest["documents"][0]
        self.assertEqual("draft", manifest["review"]["status"])
        self.assertEqual("draft", document["status"])
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(), document["sha256"])
        self.assertNotIn(str(self.source), serialized)
        self.assertIsNone(result.raw_path)
        self.assertIsNone(result.extracted_path)
        self.assertIsNone(result.chunks_path)
        self.assertEqual(ExtractionStatus.NOT_PERMITTED, result.extraction_status)

    def test_repository_allowed_text_creates_candidate_review_artifacts(self) -> None:
        result = self.workbench.register(
            self.source,
            _registration(StoragePermission.REPOSITORY_ALLOWED),
        )

        self.assertTrue(result.raw_path and result.raw_path.is_file())
        self.assertTrue(result.extracted_path and result.extracted_path.is_file())
        self.assertTrue(result.chunks_path and result.chunks_path.is_file())
        self.assertTrue(result.review_path.is_file())
        self.assertEqual(ExtractionStatus.EXTRACTED, result.extraction_status)
        chunks = [
            json.loads(line)
            for line in result.chunks_path.read_text(encoding="utf-8").splitlines()
        ]
        self.assertEqual(2, len(chunks))
        self.assertTrue(all(chunk["status"] == "candidate" for chunk in chunks))
        self.assertTrue(all(chunk["document_id"] == "FIXTURE_DOC_001" for chunk in chunks))
        review = result.review_path.read_text(encoding="utf-8")
        self.assertIn("Status: `draft`", review)
        self.assertIn("Vector index: `candidate`", review)

    def test_existing_candidate_is_not_silently_overwritten(self) -> None:
        registration = _registration(StoragePermission.METADATA_ONLY)
        self.workbench.register(self.source, registration)

        with self.assertRaisesRegex(FileExistsError, "candidate"):
            self.workbench.register(self.source, registration)

    def test_invalid_document_id_is_rejected(self) -> None:
        registration = _registration(StoragePermission.METADATA_ONLY)
        invalid = EvidenceRegistration(
            document_id="invalid id",
            title=registration.title,
            publisher=registration.publisher,
            version=registration.version,
            published_at=registration.published_at,
            source_url=registration.source_url,
            storage_permission=registration.storage_permission,
            registered_by=registration.registered_by,
        )

        with self.assertRaisesRegex(ValueError, "document_id"):
            self.workbench.register(self.source, invalid)

    def test_unsupported_binary_is_copied_but_extraction_stays_pending(self) -> None:
        binary_source = self.root / "fixture.bin"
        binary_source.write_bytes(b"\x00fixture-binary")

        result = self.workbench.register(
            binary_source,
            _registration(StoragePermission.REPOSITORY_ALLOWED),
        )

        self.assertTrue(result.raw_path and result.raw_path.is_file())
        self.assertEqual(ExtractionStatus.MANUAL_REQUIRED, result.extraction_status)
        self.assertIsNone(result.extracted_path)
        self.assertIsNone(result.chunks_path)


if __name__ == "__main__":
    unittest.main()
