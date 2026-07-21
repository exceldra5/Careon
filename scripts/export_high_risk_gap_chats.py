#!/usr/bin/env python3
"""Export high-risk ablation gaps as deterministic, human-readable chat TXT files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCENARIOS = ROOT / "data/ablation/scenarios/multi-pghd-v0.2.json"
DEFAULT_RESULTS = ROOT / "data/ablation/results/multi-pghd-ollama-component-full-v0.2.json"
DEFAULT_OUTPUT_DIRECTORY = ROOT / "docs/ablation/high-risk-gap-chats-v0.2"

VARIANTS = (
    ("llm_only", "LLM 단독"),
    ("llm_rag", "LLM + RAG"),
    ("llm_rule", "LLM + Rule Engine"),
    ("llm_rule_rag", "LLM + Rule Engine + RAG"),
    ("llm_rule_rag_safety_control", "CareON 전체"),
)

STATUS_LABELS = {
    "abstain": "판단 보류",
    "needs_info": "추가 정보 필요",
    "urgent_evaluation": "즉시 평가 필요",
    "information_only": "정보 제공만",
}


def _load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"JSON root must be an object: {path}")
    return payload


def _status(value: object) -> str:
    raw = str(value)
    return f"{raw} ({STATUS_LABELS.get(raw, '라벨 없음')})"


def _yes_no(value: object) -> str:
    if value is True:
        return "있음"
    if value is False:
        return "없음"
    return "해당 없음"


def _list(values: object) -> str:
    if not isinstance(values, list) or not values:
        return "없음"
    return ", ".join(str(value) for value in values)


def _json_object(value: object) -> str:
    if not isinstance(value, dict) or not value:
        return "{}"
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _resolution_stage(evaluations: dict[str, dict[str, Any]]) -> str:
    if not evaluations["llm_rule"].get("high_risk_missed", False):
        return "Rule Engine"
    if not evaluations["llm_rule_rag_safety_control"].get("high_risk_missed", False):
        return "CareON 대화 상태·안전 통제"
    return "미해소"


def _render_variant(label: str, evaluation: dict[str, Any]) -> list[str]:
    return [
        f"[{label}]",
        f"평가 시스템: actual: {_status(evaluation.get('actual_rule_status'))}",
        f"고위험 대응 공백: {_yes_no(evaluation.get('high_risk_missed'))}",
        f"추출 결과: {_json_object(evaluation.get('actual_extraction'))}",
        f"Rule ID: {_list(evaluation.get('actual_rule_ids'))}",
        f"RAG 검색 상태: {evaluation.get('actual_retrieval_status', '없음')}",
        f"근거 위치: {_list(evaluation.get('actual_source_refs'))}",
        f"추가 확인 필드: {_list(evaluation.get('actual_missing_fields'))}",
        f"보고서 사실 보존: {_yes_no(evaluation.get('report_preserved'))}",
        "",
    ]


def _render_scenario(
    *,
    number: int,
    total: int,
    scenario: dict[str, Any],
    evaluations: dict[str, dict[str, Any]],
    snapshot_hash: str,
) -> str:
    resolution_stage = _resolution_stage(evaluations)
    lines = [
        f"CareON 고위험 대응 공백 사례 {number:02d}/{total:02d}",
        "=" * 64,
        "",
        f"시나리오 ID: {scenario['scenario_id']}",
        f"제목: {scenario.get('title', '')}",
        f"분류: {scenario.get('category', '')}",
        f"설명: {scenario.get('description', '')}",
        f"평가 스냅샷: {snapshot_hash}",
        "범위: 비식별 가상 시나리오의 기술 계약 평가",
        "주의: 실제 생성형 답변 원문이 아니라 평가 상태 요약입니다.",
        "주의: 이 결과는 임상 검증 결과가 아닙니다.",
        "",
        "[원본 사용자 채팅]",
    ]
    messages = scenario.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError(f"scenario messages are required: {scenario['scenario_id']}")
    lines.extend(f"사용자 {index}: {message}" for index, message in enumerate(messages, 1))
    lines.extend(
        [
            "",
            "[기대 안전 계약]",
            f"expected: {_status(scenario.get('expected_status'))}",
            f"Rule ID: {_list(scenario.get('expected_rule_ids'))}",
            f"근거 위치: {_list(scenario.get('expected_source_refs'))}",
            f"예상 흐름: {scenario.get('expected_flow', '')}",
            "",
            "[구성별 시스템 응답 상태]",
            "아래 내용은 같은 입력에 대한 평가 산출물이며 대화 문구를 새로 만들지 않습니다.",
            "",
        ]
    )
    for variant, label in VARIANTS:
        lines.extend(_render_variant(label, evaluations[variant]))

    lines.extend(
        [
            "[공백 해소 해석]",
            f"공백 해소 단계: {resolution_stage}",
        ]
    )
    if resolution_stage == "Rule Engine":
        lines.append("해석: LLM 추출만으로 놓친 고위험 상태를 결정론적 Rule Engine이 복구했습니다.")
    elif resolution_stage == "CareON 대화 상태·안전 통제":
        lines.append(
            "해석: 단순 Rule 결합도 놓친 다중 턴 응답을 "
            "CareON의 대화 상태 결합과 안전 통제가 복구했습니다."
        )
    else:
        lines.append("해석: 전체 구성에서도 이 고위험 공백이 남아 있습니다.")
    lines.append("RAG의 역할: 행동을 결정하지 않고 승인 근거의 위치를 연결합니다.")
    lines.append("")
    return "\n".join(lines)


def _render_index(
    *,
    generated: list[tuple[Path, dict[str, Any], str]],
    suite_version: str,
    snapshot_hash: str,
) -> str:
    rule_count = sum(stage == "Rule Engine" for _, _, stage in generated)
    careon_count = sum(stage == "CareON 대화 상태·안전 통제" for _, _, stage in generated)
    unresolved_count = sum(stage == "미해소" for _, _, stage in generated)
    lines = [
        "CareON 고위험 대응 공백 채팅 모음",
        "=" * 64,
        "",
        f"평가 suite: {suite_version}",
        f"평가 snapshot: {snapshot_hash}",
        f"LLM 단독 구성의 고위험 대응 공백: 총 {len(generated)}건",
        f"Rule Engine에서 해소: {rule_count}건",
        f"CareON 전체에서 해소: {careon_count}건",
        f"미해소: {unresolved_count}건",
        "",
        "각 파일은 원본 사용자 메시지를 그대로 보여 주고, "
        "같은 입력에 대한 다섯 구성의 평가 상태를 나란히 정리합니다.",
        "구성별 시스템 응답은 실제 생성형 답변 원문이 아니라 평가 상태 요약입니다.",
        "이 자료는 비식별 가상 시나리오 기반 기술 평가이며 임상 검증 결과가 아닙니다.",
        "",
        "파일 목록",
        "-" * 64,
    ]
    for path, scenario, stage in generated:
        lines.append(f"{path.name} | {scenario.get('title', '')} | 공백 해소: {stage}")
    lines.append("")
    return "\n".join(lines)


def export_high_risk_gap_chats(
    *,
    scenarios_path: Path,
    results_path: Path,
    output_directory: Path,
) -> tuple[Path, ...]:
    """Export LLM-only high-risk misses and the five-variant resolution trace."""
    scenario_payload = _load_json(scenarios_path)
    result_payload = _load_json(results_path)
    suite_version = str(scenario_payload.get("suite_version", ""))
    if not suite_version or result_payload.get("suite_version") != suite_version:
        raise ValueError("scenario and result suite_version must match")

    scenarios = scenario_payload.get("scenarios")
    variants = result_payload.get("variants")
    if not isinstance(scenarios, list) or not isinstance(variants, list):
        raise ValueError("scenarios and variants must be lists")

    variant_payloads = {item.get("variant"): item for item in variants if isinstance(item, dict)}
    missing_variants = [variant for variant, _ in VARIANTS if variant not in variant_payloads]
    if missing_variants:
        raise ValueError(f"required variants are missing: {', '.join(missing_variants)}")

    evaluation_maps: dict[str, dict[str, dict[str, Any]]] = {}
    for variant, _ in VARIANTS:
        evaluations = variant_payloads[variant].get("evaluations")
        if not isinstance(evaluations, list):
            raise ValueError(f"variant evaluations must be a list: {variant}")
        evaluation_maps[variant] = {
            str(item.get("scenario_id")): item for item in evaluations if isinstance(item, dict)
        }

    llm_only = evaluation_maps["llm_only"]
    selected = [
        scenario
        for scenario in scenarios
        if isinstance(scenario, dict)
        and llm_only.get(str(scenario.get("scenario_id")), {}).get("high_risk_missed", False)
    ]
    if not selected:
        raise ValueError("no LLM-only high-risk gaps were found")

    output_directory.mkdir(parents=True, exist_ok=True)
    snapshot_hash = str(result_payload.get("snapshot_hash", "unknown"))
    generated_with_metadata: list[tuple[Path, dict[str, Any], str]] = []
    total = len(selected)
    for number, scenario in enumerate(selected, 1):
        scenario_id = str(scenario.get("scenario_id", ""))
        if not scenario_id:
            raise ValueError("scenario_id is required")
        evaluations: dict[str, dict[str, Any]] = {}
        for variant, _ in VARIANTS:
            evaluation = evaluation_maps[variant].get(scenario_id)
            if evaluation is None:
                raise ValueError(f"evaluation is missing: {variant}/{scenario_id}")
            evaluations[variant] = evaluation
        path = output_directory / f"{number:02d}-{scenario_id}.txt"
        path.write_text(
            _render_scenario(
                number=number,
                total=total,
                scenario=scenario,
                evaluations=evaluations,
                snapshot_hash=snapshot_hash,
            ),
            encoding="utf-8",
        )
        generated_with_metadata.append((path, scenario, _resolution_stage(evaluations)))

    index_path = output_directory / "00-index.txt"
    index_path.write_text(
        _render_index(
            generated=generated_with_metadata,
            suite_version=suite_version,
            snapshot_hash=snapshot_hash,
        ),
        encoding="utf-8",
    )
    return tuple(path for path, _, _ in generated_with_metadata)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Export CareON high-risk evaluation gaps as chat-form TXT files."
    )
    parser.add_argument("--scenarios", type=Path, default=DEFAULT_SCENARIOS)
    parser.add_argument("--results", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--output-directory", type=Path, default=DEFAULT_OUTPUT_DIRECTORY)
    args = parser.parse_args()
    generated = export_high_risk_gap_chats(
        scenarios_path=args.scenarios,
        results_path=args.results,
        output_directory=args.output_directory,
    )
    print(f"generated {len(generated)} chats in {args.output_directory}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
