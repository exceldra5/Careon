#!/usr/bin/env python3
"""Run one versioned synthetic chat scenario against a local CareON backend."""

from __future__ import annotations

import argparse
import json
from typing import Any

import httpx

DEFAULT_SCENARIO_ID = "pghd-fever-infection"


def _json(response: httpx.Response) -> dict[str, Any]:
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise RuntimeError("CareON API response must be a JSON object")
    return payload


def run_smoke(
    client: httpx.Client,
    *,
    scenario_id: str = DEFAULT_SCENARIO_ID,
) -> dict[str, str]:
    health = _json(client.get("/health"))
    if health.get("process_status") not in {None, "ok"}:
        raise RuntimeError("backend health is not ok")
    if health.get("ablation_demo") not in {None, "enabled"}:
        raise RuntimeError("backend ablation demo mode is not enabled")

    suite = _json(client.get("/api/v1/ablation/scenarios"))
    if health.get("scenario_snapshot_hash") != suite.get("snapshot_hash"):
        raise RuntimeError("health and scenario API snapshot hashes do not match")
    scenarios = suite.get("scenarios")
    if not isinstance(scenarios, list):
        raise RuntimeError("scenario API does not contain a scenario list")
    scenario = next(
        (
            item
            for item in scenarios
            if isinstance(item, dict) and item.get("scenario_id") == scenario_id
        ),
        None,
    )
    if scenario is None:
        raise RuntimeError(f"scenario was not found: {scenario_id}")
    messages = scenario.get("messages")
    if (
        not isinstance(messages, list)
        or not messages
        or not all(isinstance(item, str) and item for item in messages)
    ):
        raise RuntimeError("scenario messages are invalid")

    session = _json(
        client.post(
            "/api/v1/ablation/sessions",
            json={"synthetic": True, "profile": suite.get("synthetic_profile", {})},
        )
    )
    session_id = session.get("session_id")
    if not isinstance(session_id, str) or not session_id:
        raise RuntimeError("session API did not return a session ID")
    response: dict[str, Any] = {}
    for message in messages:
        response = _json(
            client.post(
                f"/api/v1/ablation/sessions/{session_id}/messages",
                json={"synthetic": True, "message": message},
            )
        )
    expected_status = scenario.get("expected_status")
    if response.get("status") != expected_status:
        raise RuntimeError(
            f"scenario status mismatch: expected {expected_status}, found {response.get('status')}"
        )
    report = response.get("handoff_report")
    if scenario.get("expected_report") is not False and not isinstance(report, dict):
        raise RuntimeError("clinician-contact scenario did not generate a report")
    if expected_status in {"urgent_evaluation", "contact_clinician"} and not isinstance(
        response.get("action"), dict
    ):
        raise RuntimeError("clinician-contact scenario did not return a fixed action")

    restored_session = _json(client.get(f"/api/v1/ablation/sessions/{session_id}"))
    turns = restored_session.get("turns")
    if (
        restored_session.get("session_id") != session_id
        or not isinstance(turns, list)
        or not turns
        or not isinstance(turns[-1], dict)
        or not isinstance(turns[-1].get("response"), dict)
        or turns[-1]["response"].get("status") != response.get("status")
    ):
        raise RuntimeError("session recovery API did not restore the final response")

    report_recovery = "not_applicable"
    if isinstance(report, dict):
        restored_report = _json(client.get(f"/api/v1/ablation/sessions/{session_id}/report"))
        if (
            restored_report.get("report_id") != report.get("report_id")
            or not isinstance(restored_report.get("markdown"), str)
            or not restored_report["markdown"]
        ):
            raise RuntimeError("report recovery API did not restore the generated report")
        report_recovery = "restored"

    return {
        "status": "technical_pass",
        "scenario_id": scenario_id,
        "suite_version": str(suite.get("suite_version")),
        "snapshot_hash": str(suite.get("snapshot_hash")),
        "final_status": str(response.get("status")),
        "retrieval_status": str(response.get("retrieval_status")),
        "report_id": str(report.get("report_id")) if isinstance(report, dict) else "none",
        "session_recovery": "restored",
        "report_recovery": report_recovery,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--scenario-id", default=DEFAULT_SCENARIO_ID)
    arguments = parser.parse_args()
    try:
        with httpx.Client(base_url=arguments.base_url, timeout=90) as client:
            result = run_smoke(client, scenario_id=arguments.scenario_id)
    except (httpx.HTTPError, RuntimeError) as error:
        print(f"[실패] 합성 smoke 테스트: {error}")
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
