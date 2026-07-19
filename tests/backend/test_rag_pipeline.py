from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from careon.rag.pipeline import (
    ChunkBuilder,
    EvidenceDocument,
    EvidenceStatus,
    FakeEmbeddingProvider,
    IndexApproval,
    RagIndexMetadata,
    RagPipeline,
    RetrievalStatus,
    SourceSection,
    SqliteVectorStore,
)


def _document(status: EvidenceStatus = EvidenceStatus.APPROVED) -> EvidenceDocument:
    return EvidenceDocument(
        document_id="FIXTURE_DOC_001",
        version="fixture-v1",
        title="Synthetic Fixture Document",
        sha256="a" * 64,
        status=status,
    )


class RagPipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temporary_directory.name) / "rag.db"
        self.store = SqliteVectorStore(database_path)
        self.store.initialize()
        self.embedding = FakeEmbeddingProvider(
            model="fixture-embedding-v1",
            vectors={
                "fixture alpha": (1.0, 0.0),
                "fixture beta": (0.0, 1.0),
                "query alpha": (0.9, 0.1),
                "query zero": (0.0, 0.0),
            },
        )
        self.pipeline = RagPipeline(self.store, self.embedding)

    def tearDown(self) -> None:
        self.store.close()
        self.temporary_directory.cleanup()

    def _chunks(self, status: EvidenceStatus = EvidenceStatus.APPROVED):
        return ChunkBuilder().build(
            _document(status),
            (
                SourceSection(locator="section-alpha", text="fixture alpha"),
                SourceSection(locator="section-beta", text="fixture beta"),
            ),
        )

    def _metadata(self, embedding_model: str = "fixture-embedding-v1") -> RagIndexMetadata:
        return RagIndexMetadata(
            index_id="FIXTURE_INDEX_001",
            version="fixture-v1",
            manifest_version="fixture-manifest-v1",
            embedding_model=embedding_model,
        )

    def _approval(self) -> IndexApproval:
        return IndexApproval(
            reviewer="synthetic-reviewer",
            reviewed_at=date(2000, 1, 1),
        )

    def test_chunk_ids_are_stable_and_preserve_provenance(self) -> None:
        section = SourceSection(locator="section-alpha", text="fixture alpha")
        builder = ChunkBuilder()

        first = builder.build(_document(), (section,))[0]
        second = builder.build(_document(), (section,))[0]

        self.assertEqual(first.chunk_id, second.chunk_id)
        self.assertEqual("FIXTURE_DOC_001", first.document_id)
        self.assertEqual("fixture-v1", first.document_version)
        self.assertEqual("section-alpha", first.locator)
        self.assertEqual(64, len(first.content_hash))

    def test_candidate_index_cannot_be_searched(self) -> None:
        self.pipeline.build_candidate(self._metadata(), self._chunks())

        result = self.pipeline.retrieve("FIXTURE_INDEX_001", "query alpha")

        self.assertEqual(RetrievalStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("index_not_active", result.blocker_codes)
        self.assertEqual((), result.matches)

    def test_index_with_unapproved_source_cannot_activate(self) -> None:
        self.pipeline.build_candidate(self._metadata(), self._chunks(EvidenceStatus.DRAFT))

        with self.assertRaisesRegex(ValueError, "approved"):
            self.pipeline.activate("FIXTURE_INDEX_001", self._approval())

    def test_active_index_returns_ranked_traceable_chunks(self) -> None:
        self.pipeline.build_candidate(self._metadata(), self._chunks())
        self.pipeline.activate("FIXTURE_INDEX_001", self._approval())

        result = self.pipeline.retrieve("FIXTURE_INDEX_001", "query alpha", top_k=2)

        self.assertEqual(RetrievalStatus.GROUNDED, result.status)
        self.assertEqual("section-alpha", result.matches[0].chunk.locator)
        self.assertGreater(result.matches[0].score, result.matches[1].score)
        self.assertEqual("FIXTURE_DOC_001", result.matches[0].chunk.document_id)
        self.assertEqual("fixture-v1", result.matches[0].chunk.document_version)

    def test_embedding_model_mismatch_is_configuration_blocked(self) -> None:
        self.pipeline.build_candidate(self._metadata("fixture-embedding-v0"), self._chunks())
        self.pipeline.activate("FIXTURE_INDEX_001", self._approval())

        result = self.pipeline.retrieve("FIXTURE_INDEX_001", "query alpha")

        self.assertEqual(RetrievalStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("embedding_model_mismatch", result.blocker_codes)

    def test_zero_query_vector_returns_no_evidence(self) -> None:
        self.pipeline.build_candidate(self._metadata(), self._chunks())
        self.pipeline.activate("FIXTURE_INDEX_001", self._approval())

        result = self.pipeline.retrieve("FIXTURE_INDEX_001", "query zero")

        self.assertEqual(RetrievalStatus.NO_EVIDENCE, result.status)
        self.assertEqual((), result.matches)


if __name__ == "__main__":
    unittest.main()
