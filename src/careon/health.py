"""Process health contract kept separate from clinical readiness."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HealthStatus:
    service: str
    version: str
    process_status: str
    clinical_readiness: str


def build_health_status(version: str) -> HealthStatus:
    return HealthStatus(
        service="careon-backend",
        version=version,
        process_status="ok",
        clinical_readiness="configuration_blocked",
    )
