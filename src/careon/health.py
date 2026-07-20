"""Process health contract kept separate from clinical readiness."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

CONVERSATION_POLICY_VERSION = "finite-rule-pruning-v0.1"
PROCESS_STARTED_AT = datetime.now(UTC).isoformat()


@dataclass(frozen=True)
class HealthStatus:
    service: str
    version: str
    process_status: str
    clinical_readiness: str
    conversation_policy: str
    process_started_at: str


def build_health_status(version: str) -> HealthStatus:
    return HealthStatus(
        service="careon-backend",
        version=version,
        process_status="ok",
        clinical_readiness="configuration_blocked",
        conversation_policy=CONVERSATION_POLICY_VERSION,
        process_started_at=PROCESS_STARTED_AT,
    )
