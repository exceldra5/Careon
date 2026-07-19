from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path
from uuid import UUID

from fastapi.testclient import TestClient

from careon.api.contracts import DecisionStatus
from careon.testing.preclinical import build_preclinical_fixture_stack
from scripts.validate_harness import validate_repository


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


class PreclinicalEndToEndTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.stack = build_preclinical_fixture_stack(Path(self.temporary_directory.name))
        self.client = TestClient(self.stack.app)

    def tearDown(self) -> None:
        self.client.close()
        self.stack.close()
        self.temporary_directory.cleanup()

    def _create_session(self) -> str:
        response = self.client.post(
            "/api/v1/sessions",
            json={"synthetic": True, "profile": {"fixture_id": "E2E_PROFILE"}},
        )
        self.assertEqual(201, response.status_code)
        return response.json()["session_id"]

    def test_urgent_fixture_runs_rule_before_llm_and_rag_and_audits_trace(self) -> None:
        session_id = self._create_session()

        response = self.client.post(
            f"/api/v1/sessions/{session_id}/messages",
            json={
                "synthetic": True,
                "message": "fixture urgent request",
                "pghd": {"signal_a": "fixture-urgent"},
            },
        )

        self.assertEqual(200, response.status_code)
        body = response.json()
        self.assertEqual("urgent_evaluation", body["status"])
        self.assertEqual("FIXTURE_FIXED_MESSAGE_TEXT", body["fixed_message"])
        self.assertEqual(0, self.stack.provider.call_count)
        self.assertEqual(0, self.stack.rag.call_count)
        trace_id = UUID(body["trace_id"])
        self.assertTrue(self.stack.audit_storage.verify_trace(trace_id))

    def test_non_matching_rule_uses_active_rag_and_preserves_citation(self) -> None:
        session_id = self._create_session()

        response = self.client.post(
            f"/api/v1/sessions/{session_id}/messages",
            json={"synthetic": True, "message": "fixture grounded request"},
        )

        self.assertEqual(200, response.status_code)
        body = response.json()
        self.assertEqual("abstain", body["status"])
        self.assertEqual("non_clinical_scaffold", body["abstention_reason"])
        self.assertEqual("FIXTURE_DOC_001", body["citations"][0]["document_id"])
        self.assertEqual("fixture-section", body["citations"][0]["locator"])
        self.assertEqual(1, self.stack.provider.call_count)
        self.assertEqual(1, self.stack.rag.call_count)
        self.assertTrue(self.stack.audit_storage.verify_trace(UUID(body["trace_id"])))

    def test_local_flutter_origin_is_allowed_without_open_cors_wildcard(self) -> None:
        response = self.client.options(
            "/api/v1/sessions",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
            },
        )

        self.assertEqual(200, response.status_code)
        self.assertEqual(
            "http://localhost:3000",
            response.headers["access-control-allow-origin"],
        )
        self.assertNotEqual("*", response.headers["access-control-allow-origin"])

    def test_flutter_wire_statuses_match_backend_enum_exactly(self) -> None:
        dart_source = (
            REPOSITORY_ROOT / "frontend/lib/src/models/message_response.dart"
        ).read_text(encoding="utf-8")
        wire_block = dart_source.split("String get wireValue", maxsplit=1)[1].split(
            "class ActionMessage",
            maxsplit=1,
        )[0]
        flutter_statuses = set(re.findall(r"=> '([a-z_]+)'", wire_block))

        self.assertEqual({status.value for status in DecisionStatus}, flutter_statuses)

    def test_real_repository_remains_structurally_passed_but_phase3_blocked(self) -> None:
        report = validate_repository(REPOSITORY_ROOT)

        self.assertEqual([], report.errors)
        self.assertTrue(report.readiness_blockers)
        self.assertIn("approved evidence manifest", " ".join(report.readiness_blockers))


if __name__ == "__main__":
    unittest.main()
