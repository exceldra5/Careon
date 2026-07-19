"""Build an ephemeral end-to-end stack using only meaningless fixture values."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from fastapi import FastAPI

from careon.api.app import AppServices, create_app
from careon.api.contracts import ActionContract, DecisionStatus
from careon.artifacts.gate import ArtifactKind, RuntimeArtifactGate
from careon.audit.storage import AuditStorage
from careon.llm.providers import FakeStructuredProvider
from careon.rag.pipeline import (
    ChunkBuilder,
    EvidenceDocument,
    EvidenceStatus,
    FakeEmbeddingProvider,
    IndexApproval,
    RagIndexMetadata,
    RagPipeline,
    RetrievalResult,
    SourceSection,
    SqliteVectorStore,
)
from careon.rules.engine import Condition, Operator, Rule, RuleSet, RuleStatus
from careon.sessions.processor import PreclinicalDecisionProcessor, ResponseCatalog
from careon.sessions.storage import SessionStorage


class RecordingRetriever:
    def __init__(self, pipeline: RagPipeline) -> None:
        self._pipeline = pipeline
        self.call_count = 0

    def retrieve(self, index_id: str, query: str, top_k: int = 3) -> RetrievalResult:
        self.call_count += 1
        return self._pipeline.retrieve(index_id, query, top_k)


@dataclass
class PreclinicalFixtureStack:
    app: FastAPI
    provider: FakeStructuredProvider
    rag: RecordingRetriever
    audit_storage: AuditStorage
    session_storage: SessionStorage
    vector_store: SqliteVectorStore

    def close(self) -> None:
        self.vector_store.close()
        self.session_storage.close()
        self.audit_storage.close()


def _write_activation_fixture(artifact_root: Path) -> Path:
    artifact_root.mkdir(parents=True, exist_ok=True)
    artifacts = []
    for kind in ArtifactKind:
        path = artifact_root / f"{kind.value}.json"
        path.write_text(
            json.dumps({"fixture": kind.value}) + "\n",
            encoding="utf-8",
        )
        artifacts.append(
            {
                "kind": kind.value,
                "artifact_id": f"FIXTURE_{kind.value.upper()}",
                "version": "fixture-v1",
                "status": "approved",
                "path": path.name,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "approval": {
                    "reviewer": "synthetic-reviewer",
                    "reviewed_at": "2000-01-01",
                },
            }
        )
    activation_path = artifact_root / "activation.json"
    activation_path.write_text(
        json.dumps({"activation_version": "fixture-v1", "artifacts": artifacts}),
        encoding="utf-8",
    )
    return activation_path


def build_preclinical_fixture_stack(root: Path) -> PreclinicalFixtureStack:
    """Create a disposable technical stack; never use this as clinical approval evidence."""

    root.mkdir(parents=True, exist_ok=True)
    artifact_root = root / "artifacts"
    activation_path = _write_activation_fixture(artifact_root)

    database_url = f"sqlite:///{root / 'careon.db'}"
    session_storage = SessionStorage(database_url)
    session_storage.initialize()
    audit_storage = AuditStorage(database_url)
    audit_storage.initialize()

    vector_store = SqliteVectorStore(root / "rag.db")
    vector_store.initialize()
    embedding = FakeEmbeddingProvider(
        model="fixture-embedding-v1",
        vectors={
            "synthetic example document": (1.0, 0.0),
            "fixture grounded request": (1.0, 0.0),
        },
    )
    rag_pipeline = RagPipeline(vector_store, embedding)
    document = EvidenceDocument(
        document_id="FIXTURE_DOC_001",
        version="fixture-v1",
        title="Synthetic Fixture Document",
        sha256="a" * 64,
        status=EvidenceStatus.APPROVED,
    )
    chunks = ChunkBuilder().build(
        document,
        (
            SourceSection(
                locator="fixture-section",
                text="synthetic example document",
            ),
        ),
    )
    index_id = "FIXTURE_INDEX_001"
    rag_pipeline.build_candidate(
        RagIndexMetadata(
            index_id=index_id,
            version="fixture-v1",
            manifest_version="fixture-v1",
            embedding_model=embedding.model,
        ),
        chunks,
    )
    rag_pipeline.activate(
        index_id,
        IndexApproval(reviewer="synthetic-reviewer", reviewed_at=date(2000, 1, 1)),
    )
    rag = RecordingRetriever(rag_pipeline)

    provider = FakeStructuredProvider(
        {
            "session-structure": [
                {
                    "fields": {"signal_a": "fixture-no-match"},
                    "structure_version": "fixture-v1",
                }
            ]
        }
    )
    urgent_rule = Rule(
        rule_id="RULE_TEST_URGENT",
        version="fixture-v1",
        status=RuleStatus.APPROVED,
        required_fields=("signal_a",),
        conditions=(
            Condition(
                field="signal_a",
                operator=Operator.EQ,
                value="fixture-urgent",
                source_ref="FIXTURE_DOC_001#fixture-section",
            ),
        ),
        priority=1,
        result=DecisionStatus.URGENT_EVALUATION,
        fixed_message_id="FIXTURE_FIXED_MESSAGE",
        source_refs=("FIXTURE_DOC_001#fixture-section",),
    )
    processor = PreclinicalDecisionProcessor(
        provider=provider,
        ruleset=RuleSet.approved("fixture-v1", (urgent_rule,)),
        rag=rag,
        rag_index_id=index_id,
        catalog=ResponseCatalog(
            fixed_messages={"FIXTURE_FIXED_MESSAGE": "FIXTURE_FIXED_MESSAGE_TEXT"},
            actions={
                DecisionStatus.URGENT_EVALUATION: ActionContract(
                    code="FIXTURE_URGENT_ACTION",
                    display_text="FIXTURE_ACTION_TEXT",
                )
            },
        ),
    )
    app = create_app(
        AppServices(
            session_storage=session_storage,
            audit_storage=audit_storage,
            artifact_gate=RuntimeArtifactGate(artifact_root),
            activation_manifest_path=activation_path,
            processor=processor,
        )
    )
    return PreclinicalFixtureStack(
        app=app,
        provider=provider,
        rag=rag,
        audit_storage=audit_storage,
        session_storage=session_storage,
        vector_store=vector_store,
    )
