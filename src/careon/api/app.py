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
from careon.api.ablation_contracts import (
    AblationActionContract,
    AblationExplicitMeasurementContract,
    AblationHandoffReportContract,
    AblationMatchContract,
    AblationMessageRequest,
    AblationMessageResponse,
    AblationPatientInformationContract,
    AblationProfileContextContract,
    AblationReportEvidenceContract,
    AblationRiskHistoryEntryContract,
    AblationSessionSnapshotContract,
    AblationStoredTurnContract,
    AblationTimelineEntryContract,
    FeverInfectionExtractionContract,
    FollowUpQuestionContract,
)
from careon.api.contracts import (
    ApiErrorContract,
    AuditEventContract,
    DecisionStatus,
    MessageRequest,
    MessageResponse,
    SessionCreatedResponse,
    SessionCreateRequest,
    SyntheticPatientProfile,
)
from careon.api.vector_inspector_contracts import (
    VectorChunkContract,
    VectorChunkListContract,
    VectorIndexSummaryContract,
    VectorSearchMatchContract,
    VectorSearchRequest,
    VectorSearchResponseContract,
)
from careon.artifacts.gate import ArtifactGateResult, GateStatus, RuntimeArtifactGate
from careon.audit.storage import AuditStorage
from careon.config import AppSettings
from careon.health import build_health_status
from careon.llm.providers import ProviderFactory, ProviderMode, ProviderSettings
from careon.rag.inspector import (
    AblationVectorInspector,
    VectorInspectorUnavailable,
)
from careon.rag.providers import EmbeddingProviderError, create_embedding_provider
from careon.reports.ablation import (
    AblationExplicitMeasurement,
    AblationTimelineEntry,
)
from careon.rules.ablation import AblationRuleSetLoader
from careon.scenarios.ablation import (
    MultiPghdScenarioLoader,
    MultiPghdScenarioSnapshot,
    MultiPghdScenarioSuiteResponse,
)
from careon.sessions.ablation import AblationDemoProcessor, FeverInfectionExtraction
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
    vector_inspector: AblationVectorInspector | None = None
    ablation_processor: AblationDemoProcessor | None = None
    scenario_snapshot: MultiPghdScenarioSnapshot | None = None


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


def _profile_context(
    profile: SyntheticPatientProfile,
    applied_fields: tuple[str, ...] = (),
) -> AblationProfileContextContract | None:
    values = profile.model_dump(exclude_none=True, mode="json")
    if not values:
        return None
    return AblationProfileContextContract(
        fixture_id=profile.fixture_id,
        referenced_fields=sorted(key for key in values if key != "fixture_id"),
        applied_fields=list(applied_fields),
        notice=(
            (
                "합성 병원 내원 기록의 최근 ANC와 검사일을 검토 기준에 따라 "
                "이번 판정에 적용했습니다."
                if "anc" in applied_fields
                else "합성 병원 내원 기록의 명시적 호중구 감소 상태를 이번 판정에 적용했습니다."
            )
            if applied_fields
            else (
                "합성 병원 내원 기록을 대화 문맥으로 참고했습니다. "
                "오래됐거나 단위가 불명확한 검사값은 현재 상태로 변환하지 않습니다."
            )
        ),
    )


def _contextual_retrieval_query(
    messages: list[str],
    profile: SyntheticPatientProfile,
) -> str:
    values = profile.model_dump(exclude_none=True, mode="json")
    if not values:
        return "\n".join(messages)

    context_lines = ["[synthetic hospital visit context]"]
    for key, value in values.items():
        if isinstance(value, dict) and set(value) == {"value", "unit"}:
            rendered = f"{value['value']} {value['unit']}"
        else:
            rendered = str(value)
        context_lines.append(f"{key}={rendered}")
    return "\n".join([*context_lines, "[current conversation]", *messages])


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
        payload = asdict(build_health_status(__version__))
        if services.scenario_snapshot is not None:
            payload["scenario_suite_version"] = services.scenario_snapshot.suite_version
            payload["scenario_snapshot_hash"] = services.scenario_snapshot.snapshot_hash
        payload["ablation_demo"] = (
            "enabled" if services.ablation_processor is not None else "disabled"
        )
        payload["ablation_inspector"] = (
            "enabled" if services.vector_inspector is not None else "disabled"
        )
        return payload

    @app.get(
        "/api/v1/ablation/scenarios",
        response_model=MultiPghdScenarioSuiteResponse,
        responses={503: {"model": ApiErrorContract}},
    )
    def list_ablation_scenarios() -> MultiPghdScenarioSuiteResponse | JSONResponse:
        if services.scenario_snapshot is None:
            return _error(
                503,
                "ablation_scenarios_unavailable",
                "Synthetic ablation scenarios are unavailable",
            )
        return MultiPghdScenarioSuiteResponse(**services.scenario_snapshot.to_dict())

    @app.post(
        "/api/v1/ablation/sessions",
        response_model=SessionCreatedResponse,
        status_code=201,
    )
    def create_ablation_session(request: SessionCreateRequest) -> SessionCreatedResponse:
        return services.session_storage.create_session(request)

    @app.get(
        "/api/v1/ablation/sessions/{session_id}",
        response_model=AblationSessionSnapshotContract,
        responses={404: {"model": ApiErrorContract}},
    )
    def read_ablation_session(
        session_id: UUID,
    ) -> AblationSessionSnapshotContract | JSONResponse:
        stored_session = services.session_storage.read_session(session_id)
        if stored_session is None:
            return _error(404, "session_not_found", "Session was not found")
        turns = services.session_storage.read_ablation_messages(session_id)
        return AblationSessionSnapshotContract(
            session_id=session_id,
            synthetic=True,
            profile=stored_session.profile,
            created_at=stored_session.created_at,
            turns=[
                AblationStoredTurnContract(
                    message_id=turn.message_id,
                    trace_id=turn.trace_id,
                    request=turn.request,
                    response=turn.response,
                    created_at=turn.created_at,
                )
                for turn in turns
            ],
        )

    @app.get(
        "/api/v1/ablation/sessions/{session_id}/report",
        response_model=AblationHandoffReportContract,
        responses={404: {"model": ApiErrorContract}},
    )
    def read_ablation_report(
        session_id: UUID,
    ) -> AblationHandoffReportContract | JSONResponse:
        if not services.session_storage.session_exists(session_id):
            return _error(404, "session_not_found", "Session was not found")
        for turn in reversed(services.session_storage.read_ablation_messages(session_id)):
            if turn.response.handoff_report is not None:
                return turn.response.handoff_report
        return _error(404, "handoff_report_not_found", "Handoff report was not found")

    @app.post(
        "/api/v1/ablation/sessions/{session_id}/messages",
        response_model=AblationMessageResponse,
        responses={
            404: {"model": ApiErrorContract},
            503: {"model": ApiErrorContract},
        },
    )
    def create_ablation_message(
        session_id: UUID,
        request: AblationMessageRequest,
    ) -> AblationMessageResponse | JSONResponse:
        stored_session = services.session_storage.read_session(session_id)
        if stored_session is None:
            return _error(404, "session_not_found", "Session was not found")
        if services.ablation_processor is None:
            return _error(
                503,
                "ablation_processor_unavailable",
                "Local ablation demo processor is unavailable",
            )

        previous_turns = services.session_storage.read_ablation_messages(session_id)
        previous_timeline = tuple(
            AblationTimelineEntry(
                observed_at=turn.response.timeline_entry.observed_at,
                original_text=turn.response.timeline_entry.original_text,
                structured_pghd=dict(turn.response.timeline_entry.structured_pghd),
                symptom_onset_text=turn.response.timeline_entry.symptom_onset_text,
                symptom_duration_text=turn.response.timeline_entry.symptom_duration_text,
                explicit_measurements=tuple(
                    AblationExplicitMeasurement(
                        name=item.name,
                        value=item.value,
                        unit=item.unit,
                    )
                    for item in turn.response.timeline_entry.explicit_measurements
                ),
                certainty=turn.response.timeline_entry.certainty,
                rule_hits=tuple(turn.response.timeline_entry.rule_hits),
                status=turn.response.timeline_entry.status.value,
                versions=dict(turn.response.timeline_entry.versions),
            )
            for turn in previous_turns
        )
        previous_extraction = None
        pending_field = None
        if previous_turns:
            previous_response = previous_turns[-1].response
            if previous_response.extraction is not None:
                previous_extraction = FeverInfectionExtraction.model_validate(
                    previous_response.extraction.model_dump()
                )
            if previous_response.follow_up_question is not None:
                pending_field = previous_response.follow_up_question.field

        trace_id = uuid4()
        result = services.ablation_processor.process(
            request.message,
            trace_id=trace_id,
            previous_extraction=previous_extraction,
            pending_field=pending_field,
            retrieval_query=_contextual_retrieval_query(
                [turn.request.message for turn in previous_turns] + [request.message],
                stored_session.profile,
            ),
            conversation_messages=tuple(
                [turn.request.message for turn in previous_turns] + [request.message]
            ),
            patient_profile=stored_session.profile,
            previous_timeline=previous_timeline,
            observed_at=datetime.now(UTC),
        )
        response = AblationMessageResponse(
            execution_mode="ablation",
            synthetic=True,
            trace_id=result.trace_id,
            status=result.status,
            extraction=(
                FeverInfectionExtractionContract(**result.extraction.model_dump())
                if result.extraction is not None
                else None
            ),
            missing_fields=list(result.missing_fields),
            candidate_rule_ids=list(result.candidate_rule_ids),
            excluded_rule_ids=list(result.excluded_rule_ids),
            rule_hits=list(result.rule_hits),
            timeline_entry=AblationTimelineEntryContract(
                observed_at=result.timeline_entry.observed_at,
                original_text=result.timeline_entry.original_text,
                structured_pghd=result.timeline_entry.structured_pghd,
                symptom_onset_text=result.timeline_entry.symptom_onset_text,
                symptom_duration_text=result.timeline_entry.symptom_duration_text,
                explicit_measurements=[
                    AblationExplicitMeasurementContract(**asdict(item))
                    for item in result.timeline_entry.explicit_measurements
                ],
                certainty=result.timeline_entry.certainty,
                rule_hits=list(result.timeline_entry.rule_hits),
                status=result.timeline_entry.status,
                versions=result.timeline_entry.versions,
            ),
            action=(
                AblationActionContract(
                    message_id=result.action.message_id,
                    urgency=result.action.urgency,
                    title=result.action.title,
                    steps=list(result.action.steps),
                    source_refs=list(result.action.source_refs),
                )
                if result.action is not None
                else None
            ),
            profile_context=_profile_context(
                stored_session.profile,
                result.profile_applied_fields,
            ),
            patient_information=[
                AblationPatientInformationContract(**asdict(item))
                for item in result.patient_information
            ],
            handoff_report=(
                AblationHandoffReportContract(
                    report_id=result.handoff_report.report_id,
                    status=result.handoff_report.status,
                    title=result.handoff_report.title,
                    confirmed_facts=list(result.handoff_report.confirmed_facts),
                    conversation=list(result.handoff_report.conversation),
                    patient_profile=result.handoff_report.patient_profile,
                    timeline=[
                        AblationTimelineEntryContract(
                            observed_at=entry.observed_at,
                            original_text=entry.original_text,
                            structured_pghd=entry.structured_pghd,
                            symptom_onset_text=entry.symptom_onset_text,
                            symptom_duration_text=entry.symptom_duration_text,
                            explicit_measurements=[
                                AblationExplicitMeasurementContract(**asdict(item))
                                for item in entry.explicit_measurements
                            ],
                            certainty=entry.certainty,
                            rule_hits=list(entry.rule_hits),
                            status=entry.status,
                            versions=entry.versions,
                        )
                        for entry in result.handoff_report.timeline
                    ],
                    risk_history=[
                        AblationRiskHistoryEntryContract(
                            observed_at=entry.observed_at,
                            status=entry.status,
                            rule_hits=list(entry.rule_hits),
                        )
                        for entry in result.handoff_report.risk_history
                    ],
                    applied_rules=list(result.handoff_report.applied_rules),
                    next_steps=list(result.handoff_report.next_steps),
                    retrieval_status=result.handoff_report.retrieval_status,
                    evidence=[
                        AblationReportEvidenceContract(**asdict(item))
                        for item in result.handoff_report.evidence
                    ],
                    versions=result.handoff_report.versions,
                    markdown=result.handoff_report.markdown,
                    notice=result.handoff_report.notice,
                )
                if result.handoff_report is not None
                else None
            ),
            retrieval_status=result.retrieval_status,
            matches=[AblationMatchContract(**asdict(match)) for match in result.matches],
            abstention_reason=result.abstention_reason,
            versions=result.versions,
            assistant_message=result.assistant_message,
            follow_up_question=(
                FollowUpQuestionContract(**asdict(result.follow_up_question))
                if result.follow_up_question is not None
                else None
            ),
            notice=result.notice,
        )
        audit_event = AuditEventContract(
            event_id=uuid4(),
            trace_id=trace_id,
            event_type=f"ablation.message.{result.status.value}",
            occurred_at=datetime.now(UTC),
            payload={
                "execution_mode": "ablation",
                "synthetic": True,
                "status": result.status.value,
                "extraction": (
                    result.extraction.model_dump(mode="json")
                    if result.extraction is not None
                    else None
                ),
                "missing_fields": list(result.missing_fields),
                "candidate_rule_ids": list(result.candidate_rule_ids),
                "excluded_rule_ids": list(result.excluded_rule_ids),
                "rule_hits": [hit.model_dump(mode="json") for hit in result.rule_hits],
                "action": (
                    response.action.model_dump(mode="json") if response.action is not None else None
                ),
                "profile_context": (
                    response.profile_context.model_dump(mode="json")
                    if response.profile_context is not None
                    else None
                ),
                "patient_information": [
                    item.model_dump(mode="json") for item in response.patient_information
                ],
                "handoff_report_id": (
                    response.handoff_report.report_id
                    if response.handoff_report is not None
                    else None
                ),
                "retrieval_status": result.retrieval_status,
                "matches": [match.model_dump(mode="json") for match in response.matches],
                "abstention_reason": result.abstention_reason,
                "follow_up_field": (
                    result.follow_up_question.field
                    if result.follow_up_question is not None
                    else None
                ),
            },
            versions=result.versions,
        )
        services.session_storage.append_ablation_message(session_id, request, response)
        services.audit_storage.append(session_id, audit_event)
        return response

    def inspector_or_error() -> AblationVectorInspector:
        if services.vector_inspector is None:
            raise VectorInspectorUnavailable("ablation inspector is not configured")
        return services.vector_inspector

    @app.get(
        "/api/v1/ablation/vector-db",
        response_model=VectorIndexSummaryContract,
        responses={503: {"model": ApiErrorContract}},
    )
    def inspect_vector_index() -> VectorIndexSummaryContract | JSONResponse:
        try:
            summary = inspector_or_error().summary()
        except VectorInspectorUnavailable:
            return _error(
                503,
                "ablation_inspector_unavailable",
                "Local ablation Vector DB inspector is unavailable",
            )
        return VectorIndexSummaryContract(**asdict(summary))

    @app.get(
        "/api/v1/ablation/vector-db/chunks",
        response_model=VectorChunkListContract,
        responses={503: {"model": ApiErrorContract}},
    )
    def inspect_vector_chunks(
        clinical_domain: str | None = None,
        document_id: str | None = None,
        locator: str | None = None,
        rule_id: str | None = None,
    ) -> VectorChunkListContract | JSONResponse:
        try:
            chunks = inspector_or_error().list_chunks(
                clinical_domain=clinical_domain,
                document_id=document_id,
                locator=locator,
                rule_id=rule_id,
            )
        except VectorInspectorUnavailable:
            return _error(
                503,
                "ablation_inspector_unavailable",
                "Local ablation Vector DB inspector is unavailable",
            )
        return VectorChunkListContract(
            execution_mode="ablation",
            chunks=[VectorChunkContract(**asdict(chunk)) for chunk in chunks],
        )

    @app.post(
        "/api/v1/ablation/vector-db/search",
        response_model=VectorSearchResponseContract,
        responses={503: {"model": ApiErrorContract}},
    )
    def search_vector_index(
        request: VectorSearchRequest,
    ) -> VectorSearchResponseContract | JSONResponse:
        try:
            result = inspector_or_error().search(
                request.query,
                top_k=request.top_k,
                min_score=request.min_score,
            )
        except (VectorInspectorUnavailable, EmbeddingProviderError, OSError):
            return _error(
                503,
                "ablation_inspector_unavailable",
                "Local ablation Vector DB inspector is unavailable",
            )
        return VectorSearchResponseContract(
            execution_mode="ablation",
            status=result.status,
            query=result.query,
            matches=[VectorSearchMatchContract(**asdict(match)) for match in result.matches],
            blockers=list(result.blockers),
        )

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
    vector_inspector = None
    ablation_processor = None
    scenario_snapshot = MultiPghdScenarioLoader().load(
        Path("data/ablation/scenarios/multi-pghd-v0.2.json")
    )
    if settings.ablation_inspector_enabled or settings.ablation_demo_enabled:
        embedding = create_embedding_provider(
            settings.ablation_embedding_provider,
            dimensions=settings.ablation_embedding_dimensions,
            model=settings.ablation_embedding_model,
            base_url=settings.ablation_embedding_base_url,
        )
        vector_inspector = AblationVectorInspector(
            database_path=settings.ablation_vector_database,
            index_id=settings.ablation_vector_index_id,
            embedding=embedding,
            expected_version=settings.ablation_vector_index_version,
        )
        if settings.ablation_demo_enabled:
            from careon.actions.ablation import AblationActionCatalogLoader
            from careon.information.ablation import (
                AblationPatientInformationCatalogLoader,
            )

            ruleset = AblationRuleSetLoader().load(
                Path("_workspace/fever-infection-clinical-rules-v0.1-ablation.json"),
                Path("data/evidence/manifest/ablation/multi-pghd-v0.1.json"),
            )
            action_catalog = AblationActionCatalogLoader().load(
                Path("_workspace/fever-infection-fixed-actions-v0.1-ablation.json"),
                ruleset,
                Path("data/evidence/manifest/ablation/multi-pghd-v0.1.json"),
            )
            patient_information_catalog = AblationPatientInformationCatalogLoader().load(
                Path("_workspace/fever-infection-patient-information-v0.1-ablation.json"),
                ruleset,
                Path("data/evidence/manifest/ablation/multi-pghd-v0.1.json"),
            )
            provider = ProviderFactory.create(
                ProviderSettings(
                    mode=ProviderMode.OLLAMA,
                    model=settings.ablation_llm_model,
                    base_url=settings.ablation_llm_base_url,
                )
            )
            ablation_processor = AblationDemoProcessor(
                provider=provider,
                ruleset=ruleset,
                action_catalog=action_catalog,
                patient_information_catalog=patient_information_catalog,
                searcher=vector_inspector,
                llm_model=settings.ablation_llm_model,
                embedding_model=embedding.model,
                vector_index_version=settings.ablation_vector_index_version,
            )
    services = AppServices(
        session_storage=session_storage,
        audit_storage=audit_storage,
        artifact_gate=RuntimeArtifactGate(artifact_root),
        activation_manifest_path=artifact_root / "activation.json",
        vector_inspector=vector_inspector,
        ablation_processor=ablation_processor,
        scenario_snapshot=scenario_snapshot,
    )
    return create_app(services)
