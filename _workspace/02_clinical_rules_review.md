# CareON Phase 2A Clinical Rules Review

## Review Metadata

- Phase: `2A - rule gate`
- Artifact: `_workspace/fever-infection-clinical-rules-v0.1-ablation.json`
- Artifact version: `fever-infection-v0.1-ablation`
- Status: `blocked`
- Ablation status: `pass`
- Reviewer metadata: ablation 실험에서는 의도적으로 생략

## Ablation Rule Scope

- ASCO-IDSA 2018 Recommendation 1.1, 2.1, 4.1, 6.1과 ELN 2022 Table 4 locator를
  이용해 다섯 개의 결정론적 규칙을 구성했다.
- 발열+암 치료 관련 호중구감소, 외래 치료 중 2~3일 뒤에도 해열되지 않음, 해열 후
  발열 재발, 새 감염 징후, 급성백혈병 관해유도치료 중 외래 관리 계획을 다룬다.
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
| 근거에 없는 체온·ANC 수치 임계값을 만들지 않았다 | `yes` | 구조화 boolean 상태만 사용 |
| 외래 치료 중 지속 발열의 2~3일 조건이 source에 있다 | `yes` | `ASCO-IDSA-FN-2018#REC-6.1` |
| 발열·호중구감소 초기 평가 장소가 source에 있다 | `yes` | `ASCO-IDSA-FN-2018#REC-4.1` |
| 고정 조치가 Rule status·source refs와 일치한다 | `yes` | action catalog loader 테스트 |
| product runtime gate를 우회하지 않는다 | `yes` | 기존 activation gate 변경 없음 |
| reviewer metadata 없이 제품 Rule Set으로 활성화할 수 있다 | `no` | ablation 파일·loader로 범위 제한 |

## Input Contract Limitations

- `fever_present`와 `neutropenia_from_cancer_therapy`를 실제 체온·ANC 값에서
  계산하는 수치 기준은 이 근거 문서에서 추출하지 않았다.
- 따라서 ablation 입력은 해당 상태가 이미 결정된 구조화 boolean이어야 한다.
- `new_infection_signs_present`의 자연어 증상 추출 성능은 Rule Engine이 아니라 별도
  structured extraction ablation에서 평가해야 한다.
- `urgent_evaluation`과 `contact_clinician`은 ablation 행동 label이다. 현재 사용자
  화면은 이 label을 직접 노출하지 않고, 연결된 고정 조치만 합성 테스트용으로 표시한다.

## Product Blockers

- 실제 체온·ANC를 boolean으로 변환하는 기관 기준과 검사 유효기간이 필요하다.
- 현재 ablation 고정 안전 문구의 적용·제외 범위와 제품용 표현은 별도 승인되어야 한다.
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
