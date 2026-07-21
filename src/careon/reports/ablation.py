"""Build a non-diagnostic clinician handoff from one synthetic chat session."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from careon.api.contracts import (
    DecisionStatus,
    RuleHitContract,
    SyntheticPatientProfile,
)
from careon.rag.inspector import VectorSearchMatchView

REPORT_NOTICE = "합성 ablation 보고서이며 진단·처방 또는 실제 의료기록을 대신하지 않습니다."


@dataclass(frozen=True)
class AblationReportEvidence:
    document_title: str
    locator: str


@dataclass(frozen=True)
class AblationExplicitMeasurement:
    name: str
    value: float
    unit: str


@dataclass(frozen=True)
class AblationTimelineEntry:
    observed_at: datetime
    original_text: str
    structured_pghd: dict[str, Any]
    symptom_onset_text: str | None
    symptom_duration_text: str | None
    explicit_measurements: tuple[AblationExplicitMeasurement, ...]
    certainty: str
    rule_hits: tuple[RuleHitContract, ...]
    status: str
    versions: dict[str, str]


@dataclass(frozen=True)
class AblationRiskHistoryEntry:
    observed_at: datetime
    status: str
    rule_hits: tuple[RuleHitContract, ...]


@dataclass(frozen=True)
class AblationHandoffReport:
    report_id: str
    status: str
    title: str
    confirmed_facts: tuple[str, ...]
    conversation: tuple[str, ...]
    patient_profile: SyntheticPatientProfile
    timeline: tuple[AblationTimelineEntry, ...]
    risk_history: tuple[AblationRiskHistoryEntry, ...]
    applied_rules: tuple[RuleHitContract, ...]
    next_steps: tuple[str, ...]
    retrieval_status: str
    evidence: tuple[AblationReportEvidence, ...]
    versions: dict[str, str]
    markdown: str
    notice: str = REPORT_NOTICE


class AblationHandoffReportBuilder:
    """Assemble only observed facts, fixed actions, and retrieved evidence."""

    def build(
        self,
        *,
        trace_id: UUID,
        status: DecisionStatus,
        confirmed_facts: tuple[str, ...],
        conversation: tuple[str, ...],
        patient_profile: SyntheticPatientProfile,
        timeline: tuple[AblationTimelineEntry, ...],
        next_steps: tuple[str, ...],
        retrieval_status: str,
        retrieved_matches: tuple[VectorSearchMatchView, ...],
        versions: dict[str, str],
    ) -> AblationHandoffReport:
        if status not in {
            DecisionStatus.URGENT_EVALUATION,
            DecisionStatus.CONTACT_CLINICIAN,
        }:
            raise ValueError("handoff report requires a clinician-contact status")
        if not conversation or not timeline or not next_steps or not versions:
            raise ValueError("handoff report requires timeline, fixed next steps, and versions")
        evidence = _unique_evidence(retrieved_matches)
        risk_history = tuple(
            AblationRiskHistoryEntry(
                observed_at=entry.observed_at,
                status=entry.status,
                rule_hits=entry.rule_hits,
            )
            for entry in timeline
        )
        applied_rules = _unique_rule_hits(timeline)
        title = "의료진 전달용 합성 요약"
        markdown = self._markdown(
            title=title,
            status=status,
            patient_profile=patient_profile,
            timeline=timeline,
            risk_history=risk_history,
            applied_rules=applied_rules,
            confirmed_facts=confirmed_facts,
            conversation=conversation,
            next_steps=next_steps,
            retrieval_status=retrieval_status,
            evidence=evidence,
            versions=versions,
        )
        return AblationHandoffReport(
            report_id=str(trace_id),
            status=status.value,
            title=title,
            confirmed_facts=confirmed_facts,
            conversation=conversation,
            patient_profile=patient_profile,
            timeline=timeline,
            risk_history=risk_history,
            applied_rules=applied_rules,
            next_steps=next_steps,
            retrieval_status=retrieval_status,
            evidence=evidence,
            versions=dict(versions),
            markdown=markdown,
        )

    @staticmethod
    def _markdown(
        *,
        title: str,
        status: DecisionStatus,
        patient_profile: SyntheticPatientProfile,
        timeline: tuple[AblationTimelineEntry, ...],
        risk_history: tuple[AblationRiskHistoryEntry, ...],
        applied_rules: tuple[RuleHitContract, ...],
        confirmed_facts: tuple[str, ...],
        conversation: tuple[str, ...],
        next_steps: tuple[str, ...],
        retrieval_status: str,
        evidence: tuple[AblationReportEvidence, ...],
        versions: dict[str, str],
    ) -> str:
        lines = [
            f"# {title}",
            "",
            f"- 판정 상태: {status.value}",
            f"- 주의: {REPORT_NOTICE}",
            "",
            "## 합성 환자 프로파일",
        ]
        lines.extend(_profile_markdown(patient_profile))
        lines.extend(["", "## PGHD 시간축"])
        for entry in timeline:
            lines.append(
                f"- {entry.observed_at.isoformat()} · {entry.status} · {entry.original_text}"
            )
            if entry.symptom_onset_text is not None:
                lines.append(f"  - 발생 표현: {entry.symptom_onset_text}")
            if entry.symptom_duration_text is not None:
                lines.append(f"  - 지속 표현: {entry.symptom_duration_text}")
            for measurement in entry.explicit_measurements:
                lines.append(f"  - {measurement.name}: {measurement.value:g} {measurement.unit}")
        lines.extend(["", "## 위험 판정 이력"])
        for item in risk_history:
            rule_ids = ", ".join(hit.rule_id for hit in item.rule_hits) or "적용 규칙 없음"
            lines.append(f"- {item.observed_at.isoformat()} · {item.status} · {rule_ids}")
        lines.extend(["", "## 적용된 Rule"])
        lines.extend(f"- {hit.rule_id} ({hit.rule_version})" for hit in applied_rules)
        if not applied_rules:
            lines.append("- 적용 규칙 없음")
        lines.extend(["", "## 확인된 내용"])
        lines.extend(f"- {item}" for item in confirmed_facts)
        lines.extend(["", "## 환자 입력 기록"])
        lines.extend(f"- {item}" for item in conversation)
        lines.extend(["", "## 지금 해야 할 일"])
        lines.extend(f"{index}. {item}" for index, item in enumerate(next_steps, start=1))
        lines.extend(["", "## RAG 근거 상태", f"- 검색 상태: {retrieval_status}"])
        if evidence:
            lines.extend(["", "## 실제 검색된 근거"])
            lines.extend(f"- {item.document_title} ({item.locator})" for item in evidence)
        else:
            lines.append("- 보고서에 포함할 검색 근거 없음")
        lines.extend(["", "## 실행 버전"])
        lines.extend(f"- {key}: {value}" for key, value in sorted(versions.items()))
        return "\n".join(lines).rstrip() + "\n"


def _unique_evidence(
    matches: tuple[VectorSearchMatchView, ...],
) -> tuple[AblationReportEvidence, ...]:
    seen: set[tuple[str, str]] = set()
    evidence: list[AblationReportEvidence] = []
    for match in matches:
        key = (match.document_title, match.locator)
        if key in seen:
            continue
        seen.add(key)
        evidence.append(
            AblationReportEvidence(
                document_title=match.document_title,
                locator=match.locator,
            )
        )
    return tuple(evidence)


def _unique_rule_hits(
    timeline: tuple[AblationTimelineEntry, ...],
) -> tuple[RuleHitContract, ...]:
    seen: set[tuple[str, str]] = set()
    result: list[RuleHitContract] = []
    for entry in timeline:
        for hit in entry.rule_hits:
            key = (hit.rule_id, hit.rule_version)
            if key not in seen:
                seen.add(key)
                result.append(hit)
    return tuple(result)


def _profile_markdown(profile: SyntheticPatientProfile) -> tuple[str, ...]:
    values = profile.model_dump(exclude_none=True, mode="json")
    if not values:
        return ("- 명시된 프로파일 없음",)
    labels = {
        "fixture_id": "합성 프로파일 ID",
        "age_years": "나이",
        "eln_risk_group": "ELN 위험군",
        "mrd_status": "MRD 상태",
        "stem_cell_transplant_received": "조혈모세포이식 여부",
        "central_venous_catheter_present": "중심정맥관 유무",
        "neutropenia_from_cancer_therapy": "항암치료 관련 호중구 감소 상태",
        "latest_blood_test_date": "최근 혈액검사일",
        "anc": "절대호중구수(ANC)",
        "anc_expected_below_500_within_48h": "48시간 이내 ANC 500/µL 미만 감소 예상",
        "platelet": "Platelet",
        "latest_chemotherapy_date": "최근 항암치료일",
        "discharge_date": "퇴원일",
        "next_outpatient_date": "다음 외래일",
    }
    lines: list[str] = []
    for key, value in values.items():
        if isinstance(value, dict) and set(value) == {"value", "unit"}:
            rendered = f"{value['value']} {value['unit']}"
        else:
            rendered = str(value)
        lines.append(f"- {labels[key]}: {rendered}")
    return tuple(lines)


__all__ = [
    "AblationExplicitMeasurement",
    "AblationHandoffReport",
    "AblationHandoffReportBuilder",
    "AblationReportEvidence",
    "AblationRiskHistoryEntry",
    "AblationTimelineEntry",
    "REPORT_NOTICE",
]
