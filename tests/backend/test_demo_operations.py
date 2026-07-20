from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import httpx

from careon.rag.pipeline import HashingEmbeddingProvider
from careon.testing.ablation import build_ablation_index
from scripts.preflight_demo import inspect_vector_readiness
from scripts.smoke_demo import run_smoke

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data/evidence/manifest/ablation/multi-pghd-v0.1.json"
SHAREABLE_SECTIONS = ROOT / "data/evidence/sections/ablation/multi-pghd-shareable-v0.1.json"


class DemoOperationsTests(unittest.TestCase):
    def test_public_vector_preflight_reports_version_and_model_mismatch_in_korean(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "public.sqlite3"
            build_ablation_index(
                MANIFEST,
                SHAREABLE_SECTIONS,
                database,
                index_id="CAREON_PUBLIC_TECHNICAL_DEMO_V01",
                embedding=HashingEmbeddingProvider(dimensions=64),
            )

            ready = inspect_vector_readiness(
                database_path=database,
                index_id="CAREON_PUBLIC_TECHNICAL_DEMO_V01",
                expected_version="multi-pghd-shareable-v0.1-ablation",
                embedding=HashingEmbeddingProvider(dimensions=64),
            )
            mismatch = inspect_vector_readiness(
                database_path=database,
                index_id="CAREON_PUBLIC_TECHNICAL_DEMO_V01",
                expected_version="wrong-v0.1-ablation",
                embedding=HashingEmbeddingProvider(dimensions=64),
            )

        self.assertTrue(ready.ok)
        self.assertIn("3개 청크", ready.detail)
        self.assertFalse(mismatch.ok)
        self.assertIn("버전", mismatch.detail)

    def test_smoke_uses_loaded_scenario_and_checks_report_contract(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/health":
                return httpx.Response(
                    200,
                    json={
                        "execution_mode": "ablation",
                        "ablation_demo": "enabled",
                        "scenario_suite_version": "multi-pghd-v0.2-ablation",
                        "scenario_snapshot_hash": "fixture-hash",
                    },
                )
            if request.url.path == "/api/v1/ablation/scenarios":
                return httpx.Response(
                    200,
                    json={
                        "suite_version": "multi-pghd-v0.2-ablation",
                        "snapshot_hash": "fixture-hash",
                        "synthetic_profile": {"fixture_id": "PROFILE_FIXTURE"},
                        "scenarios": [
                            {
                                "scenario_id": "pghd-fever-infection",
                                "messages": ["열이 39도예요", "네"],
                                "expected_status": "urgent_evaluation",
                            }
                        ],
                    },
                )
            if request.url.path == "/api/v1/ablation/sessions":
                return httpx.Response(201, json={"session_id": "session-fixture"})
            if request.url.path.endswith("/messages"):
                message = json.loads(request.content)["message"]
                if message == "열이 39도예요":
                    return httpx.Response(
                        200,
                        json={"status": "needs_info", "handoff_report": None},
                    )
                return httpx.Response(
                    200,
                    json={
                        "status": "urgent_evaluation",
                        "retrieval_status": "grounded",
                        "action": {"message_id": "FIXED_ACTION"},
                        "handoff_report": {"report_id": "REPORT_FIXTURE"},
                    },
                )
            if request.url.path == "/api/v1/ablation/sessions/session-fixture":
                return httpx.Response(
                    200,
                    json={
                        "session_id": "session-fixture",
                        "turns": [{"response": {"status": "urgent_evaluation"}}],
                    },
                )
            if request.url.path == "/api/v1/ablation/sessions/session-fixture/report":
                return httpx.Response(
                    200,
                    json={"report_id": "REPORT_FIXTURE", "markdown": "# 합성 보고서"},
                )
            raise AssertionError(request.url.path)

        with httpx.Client(
            transport=httpx.MockTransport(handler),
            base_url="http://careon.test",
        ) as client:
            result = run_smoke(client)

        self.assertEqual("technical_pass", result["status"])
        self.assertEqual("fixture-hash", result["snapshot_hash"])
        self.assertEqual("REPORT_FIXTURE", result["report_id"])
        self.assertEqual("restored", result["session_recovery"])
        self.assertEqual("restored", result["report_recovery"])


if __name__ == "__main__":
    unittest.main()
