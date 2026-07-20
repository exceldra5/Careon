"""Strict API contracts for the synthetic-only ablation demo."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator

from careon.api.contracts import DecisionStatus, RuleHitContract, StrictContract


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
    reported_temperature_celsius: float | None
    fever_present: bool | None
    neutropenia_from_cancer_therapy: bool | None
    outpatient_febrile_neutropenia_treatment: bool | None
    no_defervescence_after_2_to_3_days: bool | None
    fever_recurrence_after_defervescence: bool | None
    new_infection_signs_present: bool | None
    induction_therapy_for_acute_leukemia: bool | None
    outpatient_management_planned: bool | None


class AblationMatchContract(StrictContract):
    chunk_id: str
    document_id: str
    document_version: str
    document_title: str
    locator: str
    text_preview: str
    score: float = Field(ge=-1.0, le=1.0)


class AblationMessageResponse(StrictContract):
    execution_mode: Literal["ablation"]
    synthetic: Literal[True]
    trace_id: UUID
    status: DecisionStatus
    extraction: FeverInfectionExtractionContract | None
    missing_fields: list[str]
    rule_hits: list[RuleHitContract]
    retrieval_status: Literal[
        "grounded", "no_evidence", "configuration_blocked", "unavailable", "not_run"
    ]
    matches: list[AblationMatchContract]
    abstention_reason: str | None
    versions: dict[str, str]
    notice: str


__all__ = [
    "AblationMatchContract",
    "AblationMessageRequest",
    "AblationMessageResponse",
    "FeverInfectionExtractionContract",
]
