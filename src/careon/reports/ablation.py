"""Build a non-diagnostic clinician handoff from one synthetic chat decision."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from careon.api.contracts import DecisionStatus
from careon.information.ablation import AblationPatientInformationView

REPORT_NOTICE = "합성 ablation 보고서이며 진단·처방 또는 실제 의료기록을 대신하지 않습니다."


@dataclass(frozen=True)
class AblationReportEvidence:
    document_title: str
    locator: str


@dataclass(frozen=True)
class AblationHandoffReport:
    report_id: str
    status: str
    title: str
    confirmed_facts: tuple[str, ...]
    conversation: tuple[str, ...]
    next_steps: tuple[str, ...]
    evidence: tuple[AblationReportEvidence, ...]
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
        next_steps: tuple[str, ...],
        patient_information: tuple[AblationPatientInformationView, ...],
    ) -> AblationHandoffReport:
        if status not in {
            DecisionStatus.URGENT_EVALUATION,
            DecisionStatus.CONTACT_CLINICIAN,
        }:
            raise ValueError("handoff report requires a clinician-contact status")
        if not conversation or not next_steps:
            raise ValueError("handoff report requires conversation and fixed next steps")
        evidence = tuple(
            AblationReportEvidence(
                document_title=item.document_title,
                locator=item.locator,
            )
            for item in patient_information
        )
        title = "의료진 전달용 합성 요약"
        markdown = self._markdown(
            title=title,
            status=status,
            confirmed_facts=confirmed_facts,
            conversation=conversation,
            next_steps=next_steps,
            evidence=evidence,
        )
        return AblationHandoffReport(
            report_id=str(trace_id),
            status=status.value,
            title=title,
            confirmed_facts=confirmed_facts,
            conversation=conversation,
            next_steps=next_steps,
            evidence=evidence,
            markdown=markdown,
        )

    @staticmethod
    def _markdown(
        *,
        title: str,
        status: DecisionStatus,
        confirmed_facts: tuple[str, ...],
        conversation: tuple[str, ...],
        next_steps: tuple[str, ...],
        evidence: tuple[AblationReportEvidence, ...],
    ) -> str:
        lines = [
            f"# {title}",
            "",
            f"- 판정 상태: {status.value}",
            f"- 주의: {REPORT_NOTICE}",
            "",
            "## 확인된 내용",
        ]
        lines.extend(f"- {item}" for item in confirmed_facts)
        lines.extend(["", "## 환자 입력 기록"])
        lines.extend(f"- {item}" for item in conversation)
        lines.extend(["", "## 지금 해야 할 일"])
        lines.extend(f"{index}. {item}" for index, item in enumerate(next_steps, start=1))
        if evidence:
            lines.extend(["", "## 검색된 근거"])
            lines.extend(f"- {item.document_title} ({item.locator})" for item in evidence)
        return "\n".join(lines).rstrip() + "\n"


__all__ = [
    "AblationHandoffReport",
    "AblationHandoffReportBuilder",
    "AblationReportEvidence",
    "REPORT_NOTICE",
]
