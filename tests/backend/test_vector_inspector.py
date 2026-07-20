from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from careon.api.app import AppServices, create_app
from careon.audit.storage import AuditStorage
from careon.rag.inspector import AblationVectorInspector, VectorInspectorUnavailable
from careon.rag.pipeline import (
    ChunkBuilder,
    EvidenceDocument,
    EvidenceStatus,
    FakeEmbeddingProvider,
    RagIndexMetadata,
    RagPipeline,
    SourceSection,
    SqliteVectorStore,
)
from careon.sessions.storage import SessionStorage


class _AlwaysBlockedGate:
    def evaluate(self, activation_manifest_path):  # type: ignore[no-untyped-def]
        from careon.artifacts.gate import ArtifactGateResult, GateBlocker, GateStatus

        del activation_manifest_path
        return ArtifactGateResult(
            status=GateStatus.CONFIGURATION_BLOCKED,
            blockers=(GateBlocker(code="approved_artifacts_missing", detail="fixture"),),
        )


class VectorInspectorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.database_path = self.root / "rag.sqlite3"
        self.embedding = FakeEmbeddingProvider(
            model="fixture-embedding-v1",
            vectors={
                "fixture alpha evidence": (1.0, 0.0),
                "fixture beta evidence": (0.0, 1.0),
                "query alpha": (0.9, 0.1),
                "query beta": (0.1, 0.9),
            },
        )
        store = SqliteVectorStore(self.database_path)
        store.initialize()
        chunks = ChunkBuilder().build(
            EvidenceDocument(
                document_id="FIXTURE_DOC_001",
                version="fixture-v1",
                title="Synthetic Fixture Document",
                sha256="a" * 64,
                status=EvidenceStatus.APPROVED,
            ),
            (
                SourceSection(
                    locator="section-alpha",
                    text="fixture alpha evidence",
                    clinical_domain="fever_infection",
                    applicable_rule_ids=("FIXTURE_RULE_001",),
                    review_status="approved",
                ),
                SourceSection(
                    locator="section-beta",
                    text="fixture beta evidence",
                    clinical_domain="fatigue",
                    applicable_rule_ids=("FIXTURE_RULE_001",),
                    review_status="evidence_only",
                ),
            ),
        )
        RagPipeline(store, self.embedding).build_candidate(
            RagIndexMetadata(
                index_id="FIXTURE_INDEX_ABLATION",
                version="fixture-v1-ablation",
                manifest_version="fixture-manifest-v1-ablation",
                embedding_model=self.embedding.model,
            ),
            chunks,
        )
        store.close()
        self.inspector = AblationVectorInspector(
            database_path=self.database_path,
            index_id="FIXTURE_INDEX_ABLATION",
            embedding=self.embedding,
        )

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_summary_exposes_human_readable_metadata_without_vectors(self) -> None:
        summary = self.inspector.summary()

        self.assertEqual("ablation", summary.execution_mode)
        self.assertEqual("FIXTURE_INDEX_ABLATION", summary.index_id)
        self.assertEqual("candidate", summary.status)
        self.assertEqual("fixture-embedding-v1", summary.embedding_model)
        self.assertEqual(2, summary.chunk_count)
        self.assertEqual(1, summary.document_count)
        self.assertEqual(2, summary.dimensions)
        self.assertFalse(hasattr(summary, "vectors"))

    def test_chunks_are_sorted_for_review_and_only_include_text_preview(self) -> None:
        chunks = self.inspector.list_chunks()

        self.assertEqual(["section-alpha", "section-beta"], [item.locator for item in chunks])
        self.assertEqual("fixture alpha evidence", chunks[0].text_preview)
        self.assertEqual(22, chunks[0].character_count)
        self.assertEqual(2, chunks[0].dimensions)
        self.assertEqual("fever_infection", chunks[0].clinical_domain)
        self.assertEqual(("FIXTURE_RULE_001",), chunks[0].applicable_rule_ids)
        self.assertEqual("approved", chunks[0].review_status)
        self.assertFalse(hasattr(chunks[0], "vector"))

    def test_chunks_can_be_filtered_by_domain_document_locator_and_rule(self) -> None:
        by_domain = self.inspector.list_chunks(clinical_domain="fatigue")
        by_document = self.inspector.list_chunks(document_id="FIXTURE_DOC_001")
        by_locator = self.inspector.list_chunks(locator="section-alpha")
        by_rule = self.inspector.list_chunks(rule_id="FIXTURE_RULE_001")

        self.assertEqual(["section-beta"], [item.locator for item in by_domain])
        self.assertEqual(2, len(by_document))
        self.assertEqual(["section-alpha"], [item.locator for item in by_locator])
        self.assertEqual(["section-alpha", "section-beta"], [item.locator for item in by_rule])

    def test_search_returns_ranked_traceable_matches(self) -> None:
        result = self.inspector.search("query alpha", top_k=2, min_score=0.1)

        self.assertEqual("grounded", result.status)
        self.assertEqual("ablation", result.execution_mode)
        self.assertEqual("section-alpha", result.matches[0].locator)
        self.assertGreater(result.matches[0].score, result.matches[1].score)
        self.assertEqual("FIXTURE_DOC_001", result.matches[0].document_id)

    def test_search_can_require_a_rule_link_before_returning_evidence(self) -> None:
        matching = self.inspector.search(
            "query alpha",
            top_k=1,
            min_score=0.0,
            applicable_rule_ids=("FIXTURE_RULE_001",),
        )
        missing = self.inspector.search(
            "query alpha",
            top_k=1,
            min_score=0.0,
            applicable_rule_ids=("FIXTURE_RULE_MISSING",),
        )
        evidence_only = self.inspector.search(
            "query beta",
            top_k=1,
            min_score=0.8,
            applicable_rule_ids=("FIXTURE_RULE_001",),
        )

        self.assertEqual("grounded", matching.status)
        self.assertEqual("section-alpha", matching.matches[0].locator)
        self.assertEqual("no_evidence", missing.status)
        self.assertEqual((), missing.matches)
        self.assertEqual("no_evidence", evidence_only.status)
        self.assertEqual((), evidence_only.matches)

    def test_missing_database_is_rejected_without_creating_a_file(self) -> None:
        missing_path = self.root / "missing.sqlite3"
        inspector = AblationVectorInspector(
            database_path=missing_path,
            index_id="FIXTURE_INDEX_ABLATION",
            embedding=self.embedding,
        )

        with self.assertRaisesRegex(VectorInspectorUnavailable, "does not exist"):
            inspector.summary()

        self.assertFalse(missing_path.exists())

    def test_invalid_database_is_reported_as_unavailable(self) -> None:
        invalid_path = self.root / "invalid.sqlite3"
        invalid_path.write_text("not a sqlite database", encoding="utf-8")
        inspector = AblationVectorInspector(
            database_path=invalid_path,
            index_id="FIXTURE_INDEX_ABLATION",
            embedding=self.embedding,
        )

        with self.assertRaisesRegex(VectorInspectorUnavailable, "schema is unavailable"):
            inspector.summary()

    def test_non_ablation_index_is_rejected(self) -> None:
        store = SqliteVectorStore(self.root / "product.sqlite3")
        store.initialize()
        chunks = ChunkBuilder().build(
            EvidenceDocument(
                document_id="FIXTURE_DOC_002",
                version="fixture-v1",
                title="Product-like Fixture",
                sha256="b" * 64,
                status=EvidenceStatus.APPROVED,
            ),
            (SourceSection(locator="section", text="fixture alpha evidence"),),
        )
        RagPipeline(store, self.embedding).build_candidate(
            RagIndexMetadata(
                index_id="PRODUCT_LIKE_INDEX",
                version="fixture-v1",
                manifest_version="fixture-manifest-v1",
                embedding_model=self.embedding.model,
            ),
            chunks,
        )
        store.close()
        inspector = AblationVectorInspector(
            database_path=self.root / "product.sqlite3",
            index_id="PRODUCT_LIKE_INDEX",
            embedding=self.embedding,
        )

        with self.assertRaisesRegex(VectorInspectorUnavailable, "ablation"):
            inspector.summary()

    def test_expected_index_version_mismatch_is_rejected(self) -> None:
        inspector = AblationVectorInspector(
            database_path=self.database_path,
            index_id="FIXTURE_INDEX_ABLATION",
            embedding=self.embedding,
            expected_version="different-v2-ablation",
        )

        with self.assertRaisesRegex(VectorInspectorUnavailable, "version mismatch"):
            inspector.summary()


class VectorInspectorApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        database_path = self.root / "rag.sqlite3"
        embedding = FakeEmbeddingProvider(
            model="fixture-embedding-v1",
            vectors={
                "fixture evidence": (1.0, 0.0),
                "fixture query": (0.9, 0.1),
            },
        )
        store = SqliteVectorStore(database_path)
        store.initialize()
        chunks = ChunkBuilder().build(
            EvidenceDocument(
                document_id="FIXTURE_DOC_001",
                version="fixture-v1",
                title="Synthetic Fixture Document",
                sha256="a" * 64,
                status=EvidenceStatus.APPROVED,
            ),
            (SourceSection(locator="fixture-section", text="fixture evidence"),),
        )
        RagPipeline(store, embedding).build_candidate(
            RagIndexMetadata(
                index_id="FIXTURE_INDEX_ABLATION",
                version="fixture-v1-ablation",
                manifest_version="fixture-manifest-v1-ablation",
                embedding_model=embedding.model,
            ),
            chunks,
        )
        store.close()
        self.inspector = AblationVectorInspector(
            database_path=database_path,
            index_id="FIXTURE_INDEX_ABLATION",
            embedding=embedding,
        )
        database_url = f"sqlite:///{self.root / 'careon.db'}"
        self.session_storage = SessionStorage(database_url)
        self.session_storage.initialize()
        self.audit_storage = AuditStorage(database_url)
        self.audit_storage.initialize()

    def tearDown(self) -> None:
        self.session_storage.close()
        self.audit_storage.close()
        self.temporary_directory.cleanup()

    def _client(self, inspector: AblationVectorInspector | None = None) -> TestClient:
        return TestClient(
            create_app(
                AppServices(
                    session_storage=self.session_storage,
                    audit_storage=self.audit_storage,
                    artifact_gate=_AlwaysBlockedGate(),
                    activation_manifest_path=self.root / "missing.json",
                    vector_inspector=inspector,
                )
            )
        )

    def test_summary_and_chunks_endpoints_expose_ablation_metadata(self) -> None:
        with self._client(self.inspector) as client:
            summary = client.get("/api/v1/ablation/vector-db")
            chunks = client.get("/api/v1/ablation/vector-db/chunks")

        self.assertEqual(200, summary.status_code)
        self.assertEqual("ablation", summary.json()["execution_mode"])
        self.assertEqual(1, summary.json()["chunk_count"])
        self.assertEqual(200, chunks.status_code)
        self.assertEqual("fixture-section", chunks.json()["chunks"][0]["locator"])
        self.assertNotIn("vector", chunks.text)

    def test_search_endpoint_requires_synthetic_input_and_returns_scores(self) -> None:
        with self._client(self.inspector) as client:
            rejected = client.post(
                "/api/v1/ablation/vector-db/search",
                json={"synthetic": False, "query": "fixture query"},
            )
            response = client.post(
                "/api/v1/ablation/vector-db/search",
                json={"synthetic": True, "query": "fixture query", "top_k": 3},
            )

        self.assertEqual(422, rejected.status_code)
        self.assertEqual(200, response.status_code)
        self.assertEqual("grounded", response.json()["status"])
        self.assertEqual("fixture-section", response.json()["matches"][0]["locator"])
        self.assertIsInstance(response.json()["matches"][0]["score"], float)

    def test_unconfigured_inspector_is_explicitly_unavailable(self) -> None:
        with self._client() as client:
            response = client.get("/api/v1/ablation/vector-db")

        self.assertEqual(503, response.status_code)
        self.assertEqual("ablation_inspector_unavailable", response.json()["code"])


if __name__ == "__main__":
    unittest.main()
