from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path
from uuid import UUID

from fastapi.testclient import TestClient

from careon.api.app import AppServices, create_app
from careon.api.contracts import DecisionStatus, MessageRequest, MessageResponse
from careon.artifacts.gate import (
    ArtifactGateResult,
    ArtifactKind,
    ArtifactRecord,
    GateStatus,
    RuntimeArtifactGate,
)
from careon.audit.storage import AuditStorage
from careon.sessions.storage import SessionStorage


class RecordingProcessor:
    def __init__(self) -> None:
        self.call_count = 0

    def process(
        self,
        session_id: UUID,
        request: MessageRequest,
        trace_id: UUID,
    ) -> MessageResponse:
        del session_id, request
        self.call_count += 1
        return MessageResponse(
            status=DecisionStatus.NEEDS_INFO,
            trace_id=trace_id,
            missing_fields=["signal_a"],
        )


class StaticActiveGate:
    def __init__(self, root: Path) -> None:
        self._root = root

    def evaluate(self, activation_manifest_path: Path) -> ArtifactGateResult:
        del activation_manifest_path
        records = tuple(
            ArtifactRecord(
                kind=kind,
                artifact_id=f"FIXTURE_{kind.value.upper()}",
                version="fixture-v1",
                path=self._root / f"{kind.value}.json",
                sha256="a" * 64,
                reviewer="synthetic-reviewer",
                reviewed_at=date(2000, 1, 1),
            )
            for kind in ArtifactKind
        )
        return ArtifactGateResult(status=GateStatus.ACTIVE, active_artifacts=records)


class SessionApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)
        database_url = f"sqlite:///{self.root / 'careon.db'}"
        self.session_storage = SessionStorage(database_url)
        self.session_storage.initialize()
        self.audit_storage = AuditStorage(database_url)
        self.audit_storage.initialize()
        self.processor = RecordingProcessor()
        artifact_root = self.root / "artifacts"
        artifact_root.mkdir()
        self.services = AppServices(
            session_storage=self.session_storage,
            audit_storage=self.audit_storage,
            artifact_gate=RuntimeArtifactGate(artifact_root),
            activation_manifest_path=artifact_root / "activation.json",
            processor=self.processor,
        )
        self.client = TestClient(create_app(self.services))

    def tearDown(self) -> None:
        self.client.close()
        self.session_storage.close()
        self.audit_storage.close()
        self.temporary_directory.cleanup()

    def _create_session(self) -> str:
        response = self.client.post(
            "/api/v1/sessions",
            json={"synthetic": True, "profile": {"fixture_id": "PROFILE_TEST_001"}},
        )
        self.assertEqual(201, response.status_code)
        return response.json()["session_id"]

    def test_create_session_accepts_only_synthetic_profile(self) -> None:
        session_id = self._create_session()

        self.assertTrue(UUID(session_id))
        rejected = self.client.post(
            "/api/v1/sessions",
            json={"synthetic": False, "profile": {}},
        )
        self.assertEqual(422, rejected.status_code)

    def test_missing_artifacts_return_configuration_blocked_without_processor_call(self) -> None:
        session_id = self._create_session()

        response = self.client.post(
            f"/api/v1/sessions/{session_id}/messages",
            json={"synthetic": True, "message": "fixture-only input"},
        )

        self.assertEqual(200, response.status_code)
        body = response.json()
        self.assertEqual("configuration_blocked", body["status"])
        self.assertEqual("configuration_not_ready", body["abstention_reason"])
        self.assertEqual(0, self.processor.call_count)
        self.assertIsNone(body["action"])
        self.assertIsNone(body["grounded_explanation"])

    def test_configuration_blocked_response_is_persisted_in_audit_and_session_storage(self) -> None:
        session_id = self._create_session()
        response = self.client.post(
            f"/api/v1/sessions/{session_id}/messages",
            json={"synthetic": True, "message": "fixture-only input"},
        )
        trace_id = response.json()["trace_id"]

        audit_response = self.client.get(f"/api/v1/sessions/{session_id}/audit")
        messages = self.session_storage.read_messages(UUID(session_id))

        self.assertEqual(200, audit_response.status_code)
        audit_events = audit_response.json()
        self.assertEqual("message.configuration_blocked", audit_events[-1]["event_type"])
        self.assertEqual(trace_id, audit_events[-1]["trace_id"])
        self.assertEqual("configuration_blocked", messages[-1].response.status.value)

    def test_unknown_session_returns_safe_error_contract(self) -> None:
        response = self.client.post(
            "/api/v1/sessions/00000000-0000-0000-0000-000000000001/messages",
            json={"synthetic": True, "message": "fixture-only input"},
        )

        self.assertEqual(404, response.status_code)
        body = response.json()
        self.assertEqual("session_not_found", body["code"])
        self.assertNotIn(str(self.root), response.text)
        self.assertNotIn("Traceback", response.text)

    def test_active_gate_calls_injected_processor_and_preserves_trace_id(self) -> None:
        active_processor = RecordingProcessor()
        services = AppServices(
            session_storage=self.session_storage,
            audit_storage=self.audit_storage,
            artifact_gate=StaticActiveGate(self.root),
            activation_manifest_path=self.root / "unused.json",
            processor=active_processor,
        )
        with TestClient(create_app(services)) as client:
            created = client.post(
                "/api/v1/sessions",
                json={"synthetic": True, "profile": {}},
            )
            session_id = created.json()["session_id"]
            response = client.post(
                f"/api/v1/sessions/{session_id}/messages",
                json={"synthetic": True, "message": "fixture-only input"},
            )

        self.assertEqual(200, response.status_code)
        self.assertEqual("needs_info", response.json()["status"])
        self.assertEqual(["signal_a"], response.json()["missing_fields"])
        self.assertEqual(1, active_processor.call_count)

    def test_health_distinguishes_process_health_from_clinical_readiness(self) -> None:
        response = self.client.get("/health")

        self.assertEqual(200, response.status_code)
        self.assertEqual("ok", response.json()["process_status"])
        self.assertEqual("configuration_blocked", response.json()["clinical_readiness"])
        self.assertEqual(
            "finite-rule-pruning-v0.2",
            response.json()["conversation_policy"],
        )
        self.assertIn("process_started_at", response.json())


if __name__ == "__main__":
    unittest.main()
