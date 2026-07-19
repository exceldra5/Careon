"""FastAPI session surface that checks runtime configuration before processing."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol
from uuid import UUID, uuid4

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from careon import __version__
from careon.api.contracts import (
    ApiErrorContract,
    AuditEventContract,
    DecisionStatus,
    MessageRequest,
    MessageResponse,
    SessionCreatedResponse,
    SessionCreateRequest,
)
from careon.artifacts.gate import ArtifactGateResult, GateStatus, RuntimeArtifactGate
from careon.audit.storage import AuditStorage
from careon.config import AppSettings
from careon.health import build_health_status
from careon.sessions.storage import SessionStorage


class ArtifactGate(Protocol):
    def evaluate(self, activation_manifest_path: Path) -> ArtifactGateResult: ...


class DecisionProcessor(Protocol):
    def process(
        self,
        session_id: UUID,
        request: MessageRequest,
        trace_id: UUID,
    ) -> MessageResponse: ...


@dataclass(frozen=True)
class AppServices:
    session_storage: SessionStorage
    audit_storage: AuditStorage
    artifact_gate: ArtifactGate
    activation_manifest_path: Path
    processor: DecisionProcessor | None = None


def _error(status_code: int, code: str, message: str) -> JSONResponse:
    contract = ApiErrorContract(code=code, message=message)
    return JSONResponse(status_code=status_code, content=contract.model_dump(mode="json"))


def _blocked_response(trace_id: UUID, blockers: list[str]) -> MessageResponse:
    return MessageResponse(
        status=DecisionStatus.CONFIGURATION_BLOCKED,
        trace_id=trace_id,
        configuration_blockers=sorted(set(blockers)),
        abstention_reason="configuration_not_ready",
    )


def create_app(services: AppServices) -> FastAPI:
    app = FastAPI(title="CareON API", version=__version__)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:3000", "http://localhost:3000"],
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request, error):  # type: ignore[no-untyped-def]
        del request, error
        return _error(422, "invalid_request", "Request validation failed")

    @app.get("/health")
    def health() -> dict[str, str]:
        return asdict(build_health_status(__version__))

    @app.post(
        "/api/v1/sessions",
        response_model=SessionCreatedResponse,
        status_code=201,
    )
    def create_session(request: SessionCreateRequest) -> SessionCreatedResponse:
        return services.session_storage.create_session(request)

    @app.post(
        "/api/v1/sessions/{session_id}/messages",
        response_model=MessageResponse,
        responses={404: {"model": ApiErrorContract}},
    )
    def create_message(
        session_id: UUID,
        request: MessageRequest,
    ) -> MessageResponse | JSONResponse:
        if not services.session_storage.session_exists(session_id):
            return _error(404, "session_not_found", "Session was not found")

        trace_id = uuid4()
        gate_result = services.artifact_gate.evaluate(services.activation_manifest_path)
        if gate_result.status != GateStatus.ACTIVE:
            response = _blocked_response(
                trace_id,
                [blocker.code for blocker in gate_result.blockers]
                or ["approved_artifacts_missing"],
            )
        elif services.processor is None:
            response = _blocked_response(trace_id, ["clinical_processor_unconfigured"])
        else:
            response = services.processor.process(session_id, request, trace_id)
            if response.trace_id != trace_id:
                return _error(500, "processor_contract_error", "Processing could not be completed")

        versions = {"runtime": __version__}
        if gate_result.status == GateStatus.ACTIVE:
            versions.update(
                {record.kind.value: record.version for record in gate_result.active_artifacts}
            )
        else:
            versions["artifact_gate"] = "blocked"

        audit_event = AuditEventContract(
            event_id=uuid4(),
            trace_id=trace_id,
            event_type=f"message.{response.status.value}",
            occurred_at=datetime.now(UTC),
            payload={
                "status": response.status.value,
                "configuration_blockers": response.configuration_blockers,
                "missing_fields": response.missing_fields,
                "rule_hits": [hit.model_dump(mode="json") for hit in response.rule_hits],
                "citations": [citation.model_dump(mode="json") for citation in response.citations],
            },
            versions=versions,
        )
        services.audit_storage.append(session_id, audit_event)
        services.session_storage.append_message(session_id, request, response)
        return response

    @app.get(
        "/api/v1/sessions/{session_id}/audit",
        response_model=list[AuditEventContract],
        responses={404: {"model": ApiErrorContract}},
    )
    def read_audit(session_id: UUID) -> list[AuditEventContract] | JSONResponse:
        if not services.session_storage.session_exists(session_id):
            return _error(404, "session_not_found", "Session was not found")
        return [stored.event for stored in services.audit_storage.read_session(session_id)]

    return app


def create_default_app() -> FastAPI:
    settings = AppSettings.from_environment()
    session_storage = SessionStorage(settings.database_url)
    session_storage.initialize()
    audit_storage = AuditStorage(settings.database_url)
    audit_storage.initialize()
    artifact_root = Path("data/runtime")
    services = AppServices(
        session_storage=session_storage,
        audit_storage=audit_storage,
        artifact_gate=RuntimeArtifactGate(artifact_root),
        activation_manifest_path=artifact_root / "activation.json",
    )
    return create_app(services)
