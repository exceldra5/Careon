"""Strict API contracts for the synthetic-only ablation demo."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field, JsonValue, field_validator, model_validator

from careon.api.contracts import (
    DecisionStatus,
    RuleHitContract,
    StrictContract,
    SyntheticPatientProfile,
)


class AblationMessageRequest(StrictContract):
    synthetic: Literal[True]
    message: str = Field(min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be blank")
        return value


class FeverInfectionExtractionContract(StrictContract):
    symptom_onset_text: str | None = Field(default=None, max_length=200)
    symptom_duration_text: str | None = Field(default=None, max_length=200)
    reported_temperature_celsius: float | None
    fever_at_least_38_c_for_one_hour: bool | None = None
    fever_present: bool | None
    neutropenia_from_cancer_therapy: bool | None
    outpatient_febrile_neutropenia_treatment: bool | None
    no_defervescence_after_2_to_3_days: bool | None
    fever_persistent_or_worsening: bool | None = None
    fever_recurrence_after_defervescence: bool | None
    new_infection_signs_present: bool | None
    induction_therapy_for_acute_leukemia: bool | None
    outpatient_management_planned: bool | None
    dyspnea_present: bool | None
    cough_present: bool | None
    sore_throat_present: bool | None = None
    dysuria_present: bool | None = None
    perianal_pain_present: bool | None = None
    skin_redness_or_lesion_present: bool | None = None
    antipyretic_taken: bool | None = None
    epistaxis_present: bool | None
    gingival_bleeding_present: bool | None
    increased_bruising_present: bool | None
    hematuria_present: bool | None
    hematochezia_present: bool | None
    petechiae_present: bool | None
    diarrhea_present: bool | None
    vomiting_present: bool | None
    nausea_present: bool | None
    palpitations_present: bool | None
    fatigue_score: int | None = Field(default=None, ge=0, le=10)
    stem_cell_transplant_recipient: bool | None
    oral_pain_present: bool | None
    oral_ulcer_present: bool | None
    dry_mouth_present: bool | None
    rash_present: bool | None
    pruritus_present: bool | None


class AblationMatchContract(StrictContract):
    chunk_id: str
    document_id: str
    document_version: str
    document_title: str
    locator: str
    clinical_domain: str
    applicable_rule_ids: list[str]
    review_status: str
    text_preview: str
    score: float = Field(ge=-1.0, le=1.0)


class FollowUpQuestionContract(StrictContract):
    field: str = Field(min_length=1)
    text: str = Field(min_length=1, max_length=500)
    answer_type: Literal["yes_no", "scale_0_10", "temperature_celsius"]


class AblationActionContract(StrictContract):
    message_id: str = Field(min_length=1)
    urgency: Literal["immediate", "prompt", "routine"]
    title: str = Field(min_length=1, max_length=500)
    steps: list[str] = Field(min_length=1)
    source_refs: list[str] = Field(min_length=1)


class AblationPatientInformationContract(StrictContract):
    information_id: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=500)
    body: str = Field(min_length=1, max_length=2000)
    source_ref: str = Field(min_length=1)
    document_title: str = Field(min_length=1)
    locator: str = Field(min_length=1)


class AblationProfileContextContract(StrictContract):
    fixture_id: str | None = Field(default=None, min_length=1, max_length=100)
    referenced_fields: list[str]
    applied_fields: list[str] = Field(default_factory=list)
    notice: str = Field(min_length=1, max_length=500)


class AblationReportEvidenceContract(StrictContract):
    document_title: str = Field(min_length=1)
    locator: str = Field(min_length=1)


class AblationExplicitMeasurementContract(StrictContract):
    name: str = Field(min_length=1)
    value: float
    unit: str = Field(min_length=1)


class AblationTimelineEntryContract(StrictContract):
    observed_at: datetime
    original_text: str = Field(min_length=1, max_length=4000)
    structured_pghd: dict[str, JsonValue]
    symptom_onset_text: str | None = Field(default=None, max_length=200)
    symptom_duration_text: str | None = Field(default=None, max_length=200)
    explicit_measurements: list[AblationExplicitMeasurementContract]
    certainty: Literal["confirmed", "uncertain"]
    rule_hits: list[RuleHitContract]
    status: DecisionStatus
    versions: dict[str, str]


class AblationRiskHistoryEntryContract(StrictContract):
    observed_at: datetime
    status: DecisionStatus
    rule_hits: list[RuleHitContract]


class AblationHandoffReportContract(StrictContract):
    report_id: str = Field(min_length=1)
    status: Literal["urgent_evaluation", "contact_clinician"]
    title: str = Field(min_length=1, max_length=500)
    confirmed_facts: list[str]
    conversation: list[str] = Field(min_length=1)
    patient_profile: SyntheticPatientProfile
    timeline: list[AblationTimelineEntryContract] = Field(min_length=1)
    risk_history: list[AblationRiskHistoryEntryContract] = Field(min_length=1)
    applied_rules: list[RuleHitContract]
    next_steps: list[str] = Field(min_length=1)
    retrieval_status: Literal[
        "grounded", "no_evidence", "configuration_blocked", "unavailable", "not_run"
    ]
    evidence: list[AblationReportEvidenceContract]
    versions: dict[str, str] = Field(min_length=1)
    markdown: str = Field(min_length=1, max_length=20000)
    notice: str = Field(min_length=1)


class AblationMessageResponse(StrictContract):
    execution_mode: Literal["ablation"]
    synthetic: Literal[True]
    trace_id: UUID
    status: DecisionStatus
    extraction: FeverInfectionExtractionContract | None
    missing_fields: list[str]
    candidate_rule_ids: list[str] = Field(default_factory=list)
    excluded_rule_ids: list[str] = Field(default_factory=list)
    rule_hits: list[RuleHitContract]
    timeline_entry: AblationTimelineEntryContract
    action: AblationActionContract | None
    profile_context: AblationProfileContextContract | None = None
    patient_information: list[AblationPatientInformationContract] = Field(default_factory=list)
    handoff_report: AblationHandoffReportContract | None = None
    retrieval_status: Literal[
        "grounded", "no_evidence", "configuration_blocked", "unavailable", "not_run"
    ]
    matches: list[AblationMatchContract]
    abstention_reason: str | None
    versions: dict[str, str]
    assistant_message: str = Field(min_length=1, max_length=1000)
    follow_up_question: FollowUpQuestionContract | None
    notice: str

    @model_validator(mode="after")
    def require_question_only_for_needs_info(self) -> AblationMessageResponse:
        if self.status == DecisionStatus.NEEDS_INFO and self.follow_up_question is None:
            raise ValueError("needs_info requires a follow-up question")
        if self.status != DecisionStatus.NEEDS_INFO and self.follow_up_question is not None:
            raise ValueError("follow-up question requires needs_info")
        action_statuses = {
            DecisionStatus.URGENT_EVALUATION,
            DecisionStatus.CONTACT_CLINICIAN,
            DecisionStatus.SELF_CARE,
        }
        handoff_statuses = {
            DecisionStatus.URGENT_EVALUATION,
            DecisionStatus.CONTACT_CLINICIAN,
        }
        if self.status in action_statuses and self.action is None:
            raise ValueError("rule action status requires a fixed action")
        if self.status not in action_statuses and self.action is not None:
            raise ValueError("fixed action requires a rule action status")
        if self.status in handoff_statuses and self.handoff_report is None:
            raise ValueError("rule action status requires a handoff report")
        if self.status not in handoff_statuses and self.handoff_report is not None:
            raise ValueError("handoff report requires a rule action status")
        if self.patient_information and self.retrieval_status != "grounded":
            raise ValueError("patient information requires grounded retrieval")
        if self.status == DecisionStatus.SELF_CARE and (
            self.retrieval_status != "grounded" or not self.patient_information
        ):
            raise ValueError("self_care requires grounded patient information")
        return self


class AblationStoredTurnContract(StrictContract):
    message_id: UUID
    trace_id: UUID
    request: AblationMessageRequest
    response: AblationMessageResponse
    created_at: datetime


class AblationSessionSnapshotContract(StrictContract):
    session_id: UUID
    synthetic: Literal[True]
    profile: SyntheticPatientProfile
    created_at: datetime
    turns: list[AblationStoredTurnContract]


__all__ = [
    "AblationMatchContract",
    "AblationActionContract",
    "AblationExplicitMeasurementContract",
    "AblationHandoffReportContract",
    "AblationMessageRequest",
    "AblationMessageResponse",
    "AblationPatientInformationContract",
    "AblationProfileContextContract",
    "AblationReportEvidenceContract",
    "AblationRiskHistoryEntryContract",
    "AblationSessionSnapshotContract",
    "AblationStoredTurnContract",
    "AblationTimelineEntryContract",
    "FeverInfectionExtractionContract",
    "FollowUpQuestionContract",
]
