from __future__ import annotations

import unittest
from uuid import uuid4

from pydantic import ValidationError

from careon.api.ablation_contracts import (
    AblationActionContract,
    AblationMessageResponse,
    AblationPatientInformationContract,
    AblationTimelineEntryContract,
    FollowUpQuestionContract,
)
from careon.api.contracts import (
    ActionContract,
    DecisionStatus,
    MessageRequest,
    MessageResponse,
    SessionCreateRequest,
)


class ApiContractTests(unittest.TestCase):
    def _self_care_response(self, **updates: object) -> dict[str, object]:
        payload: dict[str, object] = {
            "execution_mode": "ablation",
            "synthetic": True,
            "trace_id": uuid4(),
            "status": DecisionStatus.SELF_CARE,
            "extraction": None,
            "missing_fields": [],
            "candidate_rule_ids": ["FIXTURE_SELF_CARE"],
            "excluded_rule_ids": [],
            "rule_hits": [],
            "timeline_entry": AblationTimelineEntryContract(
                observed_at="2026-07-21T00:00:00Z",
                original_text="합성 경증 증상",
                structured_pghd={"fixture_signal": True},
                explicit_measurements=[],
                certainty="confirmed",
                rule_hits=[],
                status=DecisionStatus.SELF_CARE,
                versions={"rules": "fixture-v1-ablation"},
            ),
            "action": AblationActionContract(
                message_id="FIXTURE_SELF_CARE",
                urgency="routine",
                title="근거에 따라 증상을 관찰해 주세요",
                steps=["변화를 기록해 주세요."],
                source_refs=["FIXTURE_DOC#section-a"],
            ),
            "patient_information": [
                AblationPatientInformationContract(
                    information_id="FIXTURE_INFO",
                    title="증상 관찰 방법",
                    body="검토된 합성 근거 안내입니다.",
                    source_ref="FIXTURE_DOC#section-a",
                    document_title="Fixture evidence",
                    locator="FIXTURE_DOC#section-a",
                )
            ],
            "handoff_report": None,
            "retrieval_status": "grounded",
            "matches": [],
            "abstention_reason": None,
            "versions": {"rules": "fixture-v1-ablation"},
            "assistant_message": "근거에 따라 증상을 관찰해 주세요",
            "follow_up_question": None,
            "notice": "Synthetic fixture only",
        }
        payload.update(updates)
        return payload

    def test_follow_up_contract_accepts_zero_to_ten_scale(self) -> None:
        question = FollowUpQuestionContract(
            field="fatigue_score",
            text="현재 피로 정도를 0~10점으로 알려 주세요.",
            answer_type="scale_0_10",
        )

        self.assertEqual("scale_0_10", question.answer_type)

    def test_session_contract_accepts_only_synthetic_profiles(self) -> None:
        request = SessionCreateRequest(
            synthetic=True,
            profile={"fixture_id": "PROFILE_TEST_001"},
        )

        self.assertTrue(request.synthetic)
        with self.assertRaises(ValidationError):
            SessionCreateRequest(synthetic=False, profile={})

    def test_message_contract_rejects_blank_and_oversized_text(self) -> None:
        with self.assertRaises(ValidationError):
            MessageRequest(synthetic=True, message="   ")
        with self.assertRaises(ValidationError):
            MessageRequest(synthetic=True, message="x" * 4001)

    def test_message_contract_forbids_unknown_fields(self) -> None:
        with self.assertRaises(ValidationError):
            MessageRequest(
                synthetic=True,
                message="fixture-only input",
                unreviewed_field="not-allowed",
            )

    def test_configuration_blocked_response_has_no_clinical_output(self) -> None:
        response = MessageResponse(
            status=DecisionStatus.CONFIGURATION_BLOCKED,
            trace_id=uuid4(),
            configuration_blockers=["approved_artifacts_missing"],
            abstention_reason="configuration_not_ready",
        )

        self.assertIsNone(response.action)
        self.assertIsNone(response.fixed_message)
        self.assertIsNone(response.grounded_explanation)
        self.assertEqual([], response.rule_hits)
        self.assertEqual([], response.citations)

    def test_configuration_blocked_response_rejects_action_or_explanation(self) -> None:
        with self.assertRaisesRegex(ValidationError, "configuration_blocked"):
            MessageResponse(
                status=DecisionStatus.CONFIGURATION_BLOCKED,
                trace_id=uuid4(),
                configuration_blockers=["approved_artifacts_missing"],
                abstention_reason="configuration_not_ready",
                action=ActionContract(
                    code="FIXTURE_ACTION",
                    display_text="fixture-only action",
                ),
            )

    def test_non_blocked_status_rejects_configuration_blockers(self) -> None:
        with self.assertRaises(ValidationError):
            MessageResponse(
                status=DecisionStatus.NEEDS_INFO,
                trace_id=uuid4(),
                configuration_blockers=["unexpected_blocker"],
            )

    def test_decision_status_schema_contains_configuration_blocked(self) -> None:
        schema = MessageResponse.model_json_schema()
        status_schema = schema["$defs"]["DecisionStatus"]

        self.assertIn("configuration_blocked", status_schema["enum"])

    def test_self_care_requires_fixed_action_and_grounded_patient_information(self) -> None:
        response = AblationMessageResponse.model_validate(self._self_care_response())

        self.assertEqual(DecisionStatus.SELF_CARE, response.status)
        self.assertEqual("routine", response.action.urgency)  # type: ignore[union-attr]
        self.assertEqual(1, len(response.patient_information))
        self.assertIsNone(response.handoff_report)

        with self.assertRaisesRegex(ValidationError, "self_care"):
            AblationMessageResponse.model_validate(self._self_care_response(patient_information=[]))


if __name__ == "__main__":
    unittest.main()
