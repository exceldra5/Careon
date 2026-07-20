from __future__ import annotations

import unittest
from uuid import uuid4

from pydantic import ValidationError

from careon.api.ablation_contracts import FollowUpQuestionContract
from careon.api.contracts import (
    ActionContract,
    DecisionStatus,
    MessageRequest,
    MessageResponse,
    SessionCreateRequest,
)


class ApiContractTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
