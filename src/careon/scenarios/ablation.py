"""Load the shared multi-PGHD synthetic chat scenario source."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from careon.api.contracts import DecisionStatus, SyntheticPatientProfile


class MultiPghdScenarioError(ValueError):
    """Raised when the shared scenario artifact violates its strict contract."""


class MultiPghdScenario(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    scenario_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]+$")
    scenario_group: Literal["multi_pghd", "fever_infection_regression"]
    title: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=500)
    pghd_domains: list[str] = Field(min_length=1)
    support_level: Literal["rule_rag", "capture_only", "mixed"]
    synthetic: Literal[True]
    messages: list[str] = Field(min_length=1)
    expected_status: DecisionStatus
    expected_rule_ids: list[str] = Field(default_factory=list)
    expected_source_refs: list[str] = Field(default_factory=list)
    expected_missing_fields: list[str] = Field(default_factory=list)
    expected_retrieval_status: Literal[
        "grounded", "no_evidence", "configuration_blocked", "unavailable", "not_run"
    ]
    expected_report: bool
    expected_flow: str = Field(min_length=1, max_length=500)
    clinical_review_status: Literal["technical_only", "draft", "approved", "blocked"]
    expected_extraction: dict[str, object]

    @model_validator(mode="after")
    def protect_support_boundaries(self) -> MultiPghdScenario:
        if any(not message.strip() for message in self.messages):
            raise ValueError("scenario messages must not be blank")
        if len(set(self.pghd_domains)) != len(self.pghd_domains):
            raise ValueError("scenario PGHD domains must be unique")
        if self.support_level == "capture_only":
            if self.expected_status != DecisionStatus.ABSTAIN:
                raise ValueError("capture-only scenario must abstain")
            if self.expected_rule_ids or self.expected_source_refs:
                raise ValueError("capture-only scenario cannot reference rules or evidence")
            if self.expected_retrieval_status != "not_run":
                raise ValueError("capture-only scenario cannot run retrieval")
        action_statuses = {
            DecisionStatus.URGENT_EVALUATION,
            DecisionStatus.CONTACT_CLINICIAN,
        }
        if self.expected_report != (self.expected_status in action_statuses):
            raise ValueError("report expectation must match clinician-contact status")
        if self.expected_retrieval_status == "grounded" and not self.expected_source_refs:
            raise ValueError("grounded scenario requires expected source references")
        from careon.sessions.ablation import FeverInfectionExtraction

        unknown_fields = set(self.expected_extraction) - set(FeverInfectionExtraction.model_fields)
        if unknown_fields:
            raise ValueError("scenario expected extraction contains unknown fields")
        if any(value is None for value in self.expected_extraction.values()):
            raise ValueError("scenario expected extraction must omit unknown values")
        return self


@dataclass(frozen=True)
class MultiPghdScenarioSnapshot:
    suite_version: str
    snapshot_hash: str
    synthetic_profile: SyntheticPatientProfile
    scenarios: tuple[MultiPghdScenario, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "suite_version": self.suite_version,
            "snapshot_hash": self.snapshot_hash,
            "synthetic_profile": self.synthetic_profile.model_dump(mode="json"),
            "scenarios": [scenario.model_dump(mode="json") for scenario in self.scenarios],
        }


class MultiPghdScenarioSuiteResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    suite_version: str = Field(min_length=1)
    snapshot_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    synthetic_profile: SyntheticPatientProfile
    scenarios: list[MultiPghdScenario] = Field(min_length=1)


class MultiPghdScenarioLoader:
    def load(self, path: Path) -> MultiPghdScenarioSnapshot:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise MultiPghdScenarioError("multi-PGHD scenarios could not be loaded") from error
        if not isinstance(payload, dict):
            raise MultiPghdScenarioError("multi-PGHD scenario root must be an object")
        suite_version = payload.get("suite_version")
        if not isinstance(suite_version, str) or not suite_version.endswith("-ablation"):
            raise MultiPghdScenarioError("scenario suite must be explicitly marked ablation")
        try:
            synthetic_profile = SyntheticPatientProfile.model_validate(
                payload.get("synthetic_profile")
            )
        except ValidationError as error:
            raise MultiPghdScenarioError(
                "scenario suite requires a valid synthetic profile"
            ) from error
        if synthetic_profile.fixture_id is None:
            raise MultiPghdScenarioError("scenario suite profile requires a fixture ID")
        raw_scenarios = payload.get("scenarios")
        if not isinstance(raw_scenarios, list) or not raw_scenarios:
            raise MultiPghdScenarioError("scenario suite requires synthetic scenarios")
        try:
            scenarios = tuple(MultiPghdScenario.model_validate(item) for item in raw_scenarios)
        except ValidationError as error:
            raise MultiPghdScenarioError("scenario suite contains an invalid scenario") from error
        scenario_ids = [scenario.scenario_id for scenario in scenarios]
        if len(set(scenario_ids)) != len(scenario_ids):
            raise MultiPghdScenarioError("scenario IDs must be unique")

        canonical = json.dumps(
            {
                "suite_version": suite_version,
                "synthetic_profile": synthetic_profile.model_dump(mode="json"),
                "scenarios": [scenario.model_dump(mode="json") for scenario in scenarios],
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        return MultiPghdScenarioSnapshot(
            suite_version=suite_version,
            snapshot_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
            synthetic_profile=synthetic_profile,
            scenarios=scenarios,
        )


__all__ = [
    "MultiPghdScenario",
    "MultiPghdScenarioError",
    "MultiPghdScenarioLoader",
    "MultiPghdScenarioSnapshot",
    "MultiPghdScenarioSuiteResponse",
]
