"""Strict API models shared by backend behavior and generated clients."""

from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator, model_validator


class StrictContract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class DecisionStatus(StrEnum):
    CONFIGURATION_BLOCKED = "configuration_blocked"
    URGENT_EVALUATION = "urgent_evaluation"
    CONTACT_CLINICIAN = "contact_clinician"
    NEEDS_INFO = "needs_info"
    ABSTAIN = "abstain"
    SELF_CARE = "self_care"


class QuantifiedLabValue(StrictContract):
    value: float
    unit: str = Field(min_length=1, max_length=40)


class SyntheticPatientProfile(StrictContract):
    fixture_id: str | None = Field(default=None, min_length=1, max_length=100)
    age_years: int | None = Field(default=None, ge=0)
    eln_risk_group: Literal["favorable", "intermediate", "adverse"] | None = None
    mrd_status: Literal["positive", "negative"] | None = None
    stem_cell_transplant_received: bool | None = None
    central_venous_catheter_present: bool | None = None
    neutropenia_from_cancer_therapy: bool | None = None
    latest_blood_test_date: date | None = None
    anc: QuantifiedLabValue | None = None
    anc_expected_below_500_within_48h: bool | None = None
    platelet: QuantifiedLabValue | None = None
    latest_chemotherapy_date: date | None = None
    discharge_date: date | None = None
    next_outpatient_date: date | None = None


class SessionCreateRequest(StrictContract):
    synthetic: Literal[True]
    profile: SyntheticPatientProfile = Field(default_factory=SyntheticPatientProfile)


class SessionCreatedResponse(StrictContract):
    session_id: UUID
    synthetic: Literal[True]
    created_at: datetime


class MessageRequest(StrictContract):
    synthetic: Literal[True]
    message: str = Field(min_length=1, max_length=4000)
    pghd: dict[str, JsonValue] = Field(default_factory=dict)

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be blank")
        return value


class StructuredObservationContract(StrictContract):
    fields: dict[str, JsonValue] = Field(default_factory=dict)
    structure_version: str = Field(min_length=1)


class ActionContract(StrictContract):
    code: str = Field(pattern=r"^[A-Z][A-Z0-9_]*$")
    display_text: str = Field(min_length=1, max_length=1000)


class RuleHitContract(StrictContract):
    rule_id: str = Field(min_length=1)
    rule_version: str = Field(min_length=1)


class CitationContract(StrictContract):
    document_id: str = Field(min_length=1)
    document_version: str = Field(min_length=1)
    locator: str = Field(min_length=1)
    chunk_id: str = Field(min_length=1)


class MessageResponse(StrictContract):
    status: DecisionStatus
    trace_id: UUID
    structured_observation: StructuredObservationContract | None = None
    missing_fields: list[str] = Field(default_factory=list)
    action: ActionContract | None = None
    fixed_message: str | None = Field(default=None, min_length=1, max_length=2000)
    grounded_explanation: str | None = Field(default=None, min_length=1, max_length=4000)
    rule_hits: list[RuleHitContract] = Field(default_factory=list)
    citations: list[CitationContract] = Field(default_factory=list)
    abstention_reason: str | None = Field(default=None, min_length=1, max_length=100)
    configuration_blockers: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def protect_configuration_blocked_boundary(self) -> MessageResponse:
        if self.status == DecisionStatus.CONFIGURATION_BLOCKED:
            clinical_output_present = any(
                (
                    self.structured_observation is not None,
                    bool(self.missing_fields),
                    self.action is not None,
                    self.fixed_message is not None,
                    self.grounded_explanation is not None,
                    bool(self.rule_hits),
                    bool(self.citations),
                )
            )
            if clinical_output_present:
                raise ValueError("configuration_blocked cannot contain clinical output")
            if not self.configuration_blockers:
                raise ValueError("configuration_blocked requires configuration blockers")
            if self.abstention_reason != "configuration_not_ready":
                raise ValueError("configuration_blocked requires configuration_not_ready reason")
        elif self.configuration_blockers:
            raise ValueError("configuration blockers require configuration_blocked status")
        return self


class AuditEventContract(StrictContract):
    event_id: UUID
    trace_id: UUID
    event_type: str = Field(pattern=r"^[a-z][a-z0-9_.-]*$")
    occurred_at: datetime
    payload: dict[str, JsonValue] = Field(default_factory=dict)
    versions: dict[str, str] = Field(default_factory=dict)


class ApiErrorContract(StrictContract):
    code: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    message: str = Field(min_length=1, max_length=500)
    trace_id: UUID | None = None
