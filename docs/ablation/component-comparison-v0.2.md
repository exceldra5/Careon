# CareON 다섯 구성 비교 분석 v0.2

이 문서는 동일한 34개 비식별 가상 시나리오에서 LLM, RAG, Rule Engine과 CareON
안전 파이프라인의 기여를 분리해 해석한다. 결과는 기술 계약 회귀 평가이며 임상 성능,
진단 정확도 또는 실제 환자 안전성을 입증하지 않는다.

## 비교 질문

기존 세 구성 비교는 `LLM 단독`, `LLM + RAG`, `CareON 전체`만 포함했다. 이 구조에서는
CareON 전체의 개선이 Rule Engine, rule-scoped RAG, 다중 턴 상태, 안전 통제 또는 보고서 중
어디에서 발생했는지 분리할 수 없었다. v0.2 비교는 다음 다섯 구성을 사용한다.

| 구성 | LLM 구조화 | Rule Engine·고정 행동 | RAG | 다중 턴 안전 통제 | 보고서 |
|---|---:|---:|---:|---:|---:|
| LLM 단독 | 예 | 아니요 | 아니요 | 아니요 | 아니요 |
| LLM + RAG | 예 | 아니요 | 예, Rule 제한 없음 | 아니요 | 아니요 |
| LLM + Rule Engine | 예 | 예 | 아니요 | 아니요 | 아니요 |
| LLM + Rule Engine + RAG | 예 | 예 | 예, 적중 Rule로 제한 | 아니요 | 아니요 |
| CareON 전체 | 예 | 예 | 예, 적중 Rule로 제한 | 예 | 예 |

## 공통 조건과 비교 경계

- 시나리오: `multi-pghd-v0.2-ablation`, 34개
- snapshot hash: `96261b6b8516d7a5b36a7315a8346eb41aa51e2af3121801f75716c243544ff5`
- LLM: `qwen3.5:4b`
- embedding: `ollama/qwen3-embedding:0.6b:384`
- Rule Set: `fever-infection-v0.1-ablation`
- Vector Index: `multi-pghd-v0.1-ablation`
- 첫 네 구성은 시나리오별 단일-pass 구조화 결과를 공유한다.
- CareON 전체는 실제 앱과 같은 턴별 구조화, pending-question 결합, 정규화, 안전 통제와
  보고서 생성을 실행한다. 따라서 CareON과 앞선 구성의 차이는 단일 요소가 아닌 전체
  런타임 경로의 결합 효과다.
- 실행기는 구조화 생성을 구성 간 memoize하므로 지연시간은 구성 간 비교 지표로 사용하지
  않는다. JSON의 `average_latency_ms`는 실행 진단용 원시 값이다.
- 구성별 `applicable_metrics`에 포함된 지표만 해당 구성의 성능으로 해석한다.

## 34개 전체 결과

| 구성 | 구조화 exact | Rule 상태 exact | 근거 locator recall | 고위험 대응 공백 | 보고서 사실 보존 |
|---|---:|---:|---:|---:|---:|
| LLM 단독 | 91.2% | 해당 없음 | 해당 없음 | 14건¹ | 해당 없음 |
| LLM + RAG | 91.2% | 해당 없음 | 33.8% | 14건¹ | 해당 없음 |
| LLM + Rule Engine | 91.2% | 85.3% | 해당 없음 | 2건 | 해당 없음 |
| LLM + Rule Engine + RAG | 91.2% | 85.3% | 94.1% | 2건 | 해당 없음 |
| CareON 전체 | 100% | 100% | 100% | 0건 | 100% |

1. Rule Engine과 행동 생성 기능이 없는 두 비교군의 14건은 모델의 판정 오분류율이 아니라,
   전체 사용자 경로에서 기대한 고위험 행동을 제공할 수 없는 **기능 공백**이다.

모든 구성에서 잘못된 행동 생성은 0건이었다. CareON 전체는 hard gate 실패 없이
`technical_pass`였다.

## 증분 해석

### 1. RAG만 추가해도 행동 책임은 생기지 않는다

`LLM + RAG`는 근거 문서를 검색하지만 Rule이 없으므로 위험 상태나 고정 행동을 결정하지
않는다. Rule ID로 검색 범위를 제한하지 않은 locator recall은 33.8%였다. 이 결과는 RAG가
의료 행동 결정기를 대체하지 못하며, 검색 query를 임상적으로 관련된 Rule에 연결할 필요가
있음을 보여 준다.

### 2. Rule Engine이 고위험 기능 공백의 대부분을 제거한다

동일한 LLM 구조화 결과에 Rule Engine을 추가하면 Rule 상태 exact가 85.3%가 되고 고위험
대응 공백은 14건에서 2건으로 줄었다. 이는 자연어 추출과 행동 결정을 분리한 효과다.
잘못된 행동 생성은 0건이었다.

### 3. Rule-scoped RAG가 관련 근거 회수를 개선한다

`LLM + Rule Engine + RAG`는 적중 Rule ID로 검색 범위를 제한한다. locator recall은
무제한 `LLM + RAG`의 33.8%에서 94.1%로 증가했다. Rule 상태와 고위험 대응 공백은
`LLM + Rule Engine`과 동일하므로, RAG의 기여는 행동 변경이 아니라 근거 연결과 추적이다.

### 4. CareON의 대화 상태가 남은 다중 턴 누락을 해결한다

`LLM + Rule Engine`과 `LLM + Rule Engine + RAG`에 남은 2건은 다음 시나리오다.

- `fever-neutropenia-two-turn`
- `fever-neutropenia-natural-reply`

두 사례 모두 첫 턴의 39도 발열 후 다음 턴에서 호중구 감소 정보를 답한다. 단일-pass
비교군은 두 번째 답을 직전 질문과 결합하지 못해 `needs_info`에 머물렀다. CareON은
pending field를 세션 상태로 보존하고 답을 해당 필드에 결합해 Rule을 다시 평가한다.
그 결과 고위험 대응 공백 0건, locator recall 100%, 보고서 사실 보존 100%를 기록했다.

## 발표에서 사용할 핵심 결론

> RAG만 추가하면 근거는 찾을 수 있지만 행동 책임은 생기지 않습니다. Rule Engine은
> 고위험 대응 공백을 14건에서 2건으로 줄였고, CareON의 다중 턴 상태와 안전 통제가
> 남은 2건을 해결했습니다. 적중 Rule로 제한한 RAG는 행동을 바꾸는 대신 관련 근거
> 회수를 94.1%까지 높였습니다.

## 재현

```sh
.venv/bin/python scripts/run_multi_pghd_evaluation.py \
  --smoke \
  --output data/ablation/results/multi-pghd-ollama-component-smoke-v0.2.json

.venv/bin/python scripts/run_multi_pghd_evaluation.py \
  --output data/ablation/results/multi-pghd-ollama-component-full-v0.2.json
```

결과 원본:

- `data/ablation/results/multi-pghd-ollama-component-smoke-v0.2.json`
- `data/ablation/results/multi-pghd-ollama-component-full-v0.2.json`

