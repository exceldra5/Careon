# CareON Phase 2A Clinical Rules Review

## Review Metadata

- Phase: `2A - rule gate`
- Artifact: `_workspace/fever-infection-clinical-rules-v0.1-ablation.json`
- Artifact version: `fever-infection-v0.2-ablation`
- Status: `blocked`
- Ablation status: `conditional_pass`
- Reviewer metadata: ablation 실험에서는 의도적으로 생략

## Ablation Rule Scope

- ASCO-IDSA 2018, ELN 2022와 `CAREON-MEDICAL-REVIEW-FEVER-INFECTION` locator를
  이용해 다섯 개의 결정론적 규칙을 구성했다.
- 발열+암 치료 관련 호중구감소, 외래 치료 중 지속·악화 발열, 해열 후 발열 재발,
  새 감염 징후, 급성백혈병 관해유도치료 중 외래 관리 계획을 다룬다.
- 평가를 지연시킬 수 있는 `2~3일` 조건은 제거하고 지속 또는 악화 자체를 즉시
  재평가 사유로 사용한다.
- NCCN AML v4.2026은 규칙 source ref에서 제외했다.
- 이 Rule Set은 `-ablation` 전용 loader에서만 reviewer metadata 없이 로드된다.
- 승리 규칙의 `fixed_message_id`는
  `_workspace/fever-infection-fixed-actions-v0.1-ablation.json`의 고정 조치와
  연결되며, 조치의 source ref도 해당 Rule과 manifest locator의 교집합이어야 한다.
- 관해유도치료 중 외래 계획 규칙은 일반 발열·호중구감소 긴급 규칙과 함께 일치하므로,
  같은 긴급 판정을 유지하되 더 구체적인 규칙이 먼저 선택되도록 priority `120`을 쓴다.

## Checks

| Check | Passed | Evidence |
| --- | --- | --- |
| Rule Set이 clinical-rule schema 필드를 충족한다 | `yes` | ablation rules JSON |
| 모든 source ref가 ablation manifest의 local-use locator로 해석된다 | `yes` | ablation loader 테스트 |
| 발열 기준이 검토 내용과 일치한다 | `yes` | 단회 38.3°C 이상 또는 38.0°C 이상 1시간 지속 |
| ANC 기준과 최신성 제한이 검토 내용과 일치한다 | `yes` | 500/µL 미만 또는 감소 예상, 날짜·단위 제한 |
| 지속·악화 발열에서 2~3일 대기를 요구하지 않는다 | `yes` | `CAREON-MEDICAL-REVIEW-FEVER-INFECTION#RULES` |
| 발열·호중구감소 초기 평가 장소가 source에 있다 | `yes` | `ASCO-IDSA-FN-2018#REC-4.1` |
| 고정 조치가 Rule status·source refs와 일치한다 | `yes` | action catalog loader 테스트 |
| product runtime gate를 우회하지 않는다 | `yes` | 기존 activation gate 변경 없음 |
| reviewer metadata 없이 제품 Rule Set으로 활성화할 수 있다 | `no` | ablation 파일·loader로 범위 제한 |

## Input Contract Limitations

- 발열은 자기보고를 선별 신호로 인정하되, 단순한 `평소보다 체온이 높다` 표현은
  숫자 체온을 추가 질문한다.
- ANC는 최근 혈액검사일과 지원 단위가 모두 있을 때만 제한적으로 적용한다. 날짜만
  저장하므로 72시간 경계일은 현재 상태로 자동 적용하지 않는다.
- 500~1000/µL 구간은 `48시간 이내 500/µL 미만 감소 예상`이 명시된 경우만 적용하며,
  모델이 검사 추세를 예측하지 않는다.
- 기침, 호흡곤란, 인후통, 구강 통증·궤양, 배뇨통, 항문 주위 통증과 피부 발적·병변은
  명시된 경우만 `new_infection_signs_present`로 집계한다.
- `urgent_evaluation`과 `contact_clinician`은 ablation 행동 label이다. 현재 사용자
  화면은 이 label을 직접 노출하지 않고, 연결된 고정 조치만 합성 테스트용으로 표시한다.

## Product Blockers

- 현재 기준과 고정 문구는 합성 ablation 범위에서만 조건부 승인되었다.
- 기관별 연락 경로, 평가 장소와 제품용 표현은 실제 배포 전에 별도 승인되어야 한다.
- 실제 서비스 활성화에는 reviewer metadata와 승인된 Golden scenarios가 필요하다.

## Ablation Result

- 영문 synthetic case 5개에서 `Rule only`, `RAG only`, `Rule+RAG`가 모두 기술 계약을
  충족했다.
- 한국어 case 3개에서는 Rule이 `3/3`을 충족했지만 lexical hashing RAG가 `0/3`으로
  실패했다. 이 결과를 다국어 embedding 도입 필요성의 ablation 기준선으로 보존한다.
- 동일 한국어 case에 `qwen3-embedding:0.6b` 384차원 embedding을 적용하면 Rule,
  RAG, 결합 결과가 모두 `3/3`을 충족했다. 이는 현재 synthetic fixture에서의 검색
  계약 개선이며 임상 검증이나 독립적인 일반화 검증은 아니다.
- 이 case는 Golden scenario나 임상 검증 자료가 아니라 Rule/RAG 연결을 확인하는
  technical contract fixture다.
