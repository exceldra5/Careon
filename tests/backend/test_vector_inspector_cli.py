from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from careon.rag.pipeline import (
    ChunkBuilder,
    EvidenceDocument,
    EvidenceStatus,
    HashingEmbeddingProvider,
    RagIndexMetadata,
    RagPipeline,
    SourceSection,
    SqliteVectorStore,
)
from scripts.inspect_vector_db import main


class VectorInspectorCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        self.database_path = self.root / "fixture.sqlite3"
        embedding = HashingEmbeddingProvider(dimensions=32)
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

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_json_export_is_readable_and_never_contains_raw_vectors(self) -> None:
        output = StringIO()
        with redirect_stdout(output):
            exit_code = main(
                [
                    "--database",
                    str(self.database_path),
                    "--index-id",
                    "FIXTURE_INDEX_ABLATION",
                    "--provider",
                    "hashing",
                    "--dimensions",
                    "32",
                    "--format",
                    "json",
                ]
            )

        payload = json.loads(output.getvalue())
        self.assertEqual(0, exit_code)
        self.assertEqual("FIXTURE_INDEX_ABLATION", payload["summary"]["index_id"])
        self.assertEqual("fixture-section", payload["chunks"][0]["locator"])
        self.assertNotIn("vector", output.getvalue())

    def test_markdown_export_includes_document_and_locator(self) -> None:
        output = StringIO()
        with redirect_stdout(output):
            exit_code = main(
                [
                    "--database",
                    str(self.database_path),
                    "--index-id",
                    "FIXTURE_INDEX_ABLATION",
                    "--provider",
                    "hashing",
                    "--dimensions",
                    "32",
                    "--format",
                    "markdown",
                ]
            )

        self.assertEqual(0, exit_code)
        self.assertIn("FIXTURE_DOC_001", output.getvalue())
        self.assertIn("fixture-section", output.getvalue())


if __name__ == "__main__":
    unittest.main()
