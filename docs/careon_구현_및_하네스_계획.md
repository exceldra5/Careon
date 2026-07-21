# CareON 구현 및 하네스 계획

> 상태: 구현 전 기준 계획  
> 기준 문서: [`careon_기획서.md`](./careon_기획서.md)  
> 대상: 발열·감염 중심 로컬 MVP  
> 주의: 이 문서는 개발 계획이며 임상진료지침 또는 의료기기 임상 검증 결과가 아니다.

## 1. 목표

CareON의 첫 번째 결과물은 AML 퇴원 환자의 자유서술 증상을 구조화하고, 의료 담당자가 승인한 규칙과 근거 문서에 따라 추가 문진·의료진 연락·긴급 평가 필요성을 안내하는 로컬 프로토타입이다.

첫 구현에서는 전체 기획을 한 번에 개발하지 않는다. 다음 순서로 범위를 확장한다.

1. 발열·감염 영역의 안전 통제형 MVP
2. Golden scenario 기반 안전성 평가
3. 출혈·호흡곤란·중증 피로 영역
4. 의료진용 시간축 리포트
5. 클라우드 배포, 인증, EMR·웨어러블 연동

## 2. 확정된 구현 범위

### MVP 포함

- 비식별 가상 환자 및 가상 PGHD 입력
- 한국어 자유서술 증상 구조화
- 필수정보 확인과 추가 문진
- 버전이 있는 결정론적 Rule Engine
- 발열·감염 관련 안전 판정
- 긴급 상황의 고정 안전 안내
- 승인된 3~5개 문서만 사용하는 로컬 RAG
- 근거 문서·버전·위치 표시
- 정보 또는 근거 부족 시 답변 보류
- 세션별 감사 로그
- Flutter Web 환자 화면
- GPT/LLM 단독, LLM+RAG, LLM+Rule Engine, LLM+Rule Engine+RAG, CareON 비교 평가

### MVP 제외

- 실제 환자 개인정보와 PHI
- 진단 확정, 처방 또는 약물 변경 안내
- 전체 혈액암 위험 예측 모델 학습
- 별도 NLI 모델을 이용한 문장별 entailment 검증
- 별도 학습형 안전 분류기
- 의료진용 전체 시간축 리포트
- 병원 EMR 및 웨어러블 연동
- 사용자 인증 및 운영형 권한 체계
- 클라우드 운영과 실제 임상 사용

## 3. 시스템 불변조건

다음 조건은 구현 편의를 위해 변경할 수 없다.

1. LLM은 자연어 구조화와 근거 기반 표현만 담당한다.
2. 위험 단계와 권장 행동은 승인된 규칙이 결정한다.
3. 긴급 규칙이 적중하면 LLM 자유 생성을 호출하지 않는다.
4. 승인되지 않은 문서와 비활성 문서는 검색 대상에서 제외한다.
5. 필수정보 또는 근거가 부족하면 추론하지 않고 추가 문진하거나 답변을 보류한다.
6. 임상 규칙과 Golden scenario는 의료 담당자가 승인해야 활성화된다.
7. 입력, 구조화 결과, 규칙, 근거, 최종 출력을 같은 trace ID로 추적한다.
8. 모델이나 규칙의 변경이 위험도를 낮추는 방향으로 자동 적용되어서는 안 된다.

## 4. 전체 동작 흐름

```text
가상 환자 입력
  -> 입력 검증 및 임상 텍스트 보존
  -> LLM 기반 구조화
  -> 사용 가능한 정보로 안전 규칙 우선 평가
  -> 긴급/의료진 연락 규칙 적중 시 고정 안내
  -> 규칙 판정에 필요한 정보가 없으면 추가 문진
  -> 비응급이면 승인 문서 검색
  -> 근거가 있으면 제한된 설명 생성
  -> 근거가 없으면 답변 보류
  -> 결과와 전체 판단 경로를 감사 로그에 저장
```

판정 우선순위는 다음과 같다.

1. `urgent_evaluation`: 확인 가능한 긴급 적색신호
2. `contact_clinician`: 의료진 연락 규칙
3. `needs_info`: 판정에 필요한 필수정보 누락
4. `abstain`: 승인 근거 또는 판정 일관성 부족
5. `self_care`: 승인 근거가 있는 제한된 자가관리 안내

## 5. Meta-harness 구조

### 5.1 협업 패턴

기본 패턴은 `Pipeline + Producer-Reviewer`다. 한 단계의 승인된 산출물이 다음 단계의 입력이 되므로 기본 실행은 순차적으로 진행한다.

- API 계약이 고정되기 전에는 백엔드와 Flutter를 병렬 구현하지 않는다.
- 임상 규칙과 시나리오는 작성자와 승인자를 분리한다.
- 안전 평가 실패는 평균 점수로 상쇄하지 않고 다음 단계 진행을 차단한다.
- 자동 수정은 동일 단계에서 최대 2회까지만 허용한다.

### 5.2 Repo-local skill

| Skill | 책임 | 주요 출력 |
| --- | --- | --- |
| `careon-orchestrator` | 단계 순서, handoff, 승인 상태, 실패 정책 관리 | 단계별 상태와 최종 구현 보고서 |
| `clinical-safety-spec` | 승인 근거를 규칙·필수정보·시나리오로 변환 | 근거 manifest, YAML 규칙, Golden scenario |
| `careon-safety-evaluator` | 회귀 평가와 비교군 실험 실행 | 평가 결과와 hard gate 판정 |
| `integration-qa` | 규칙·API·DB·Flutter 계약의 양쪽을 대조 | 통합 QA 보고서 |

### 5.3 하네스 파일 구조

```text
AGENTS.md
.agents/skills/
  careon-orchestrator/SKILL.md
  clinical-safety-spec/SKILL.md
  careon-safety-evaluator/SKILL.md
  integration-qa/SKILL.md
docs/harness/careon/
  team-spec.md
  contracts/
_workspace/
  00_scope.md
  01_evidence_manifest_review.md
  02_clinical_rules_review.md
  03_contract_review.md
  04_implementation_report.md
  05_safety_evaluation.md
  06_integration_qa.md
  final/release_summary.md
```

`_workspace/`의 문서는 임시 프롬프트가 아니라 검사·재개·감사를 위한 deterministic handoff다.

### 5.4 단계 상태와 실패 정책

각 단계는 다음 상태 중 하나만 반환한다.

- `pass`: 다음 단계 진행 가능
- `fix`: 제한된 수정 후 같은 단계 재검토
- `blocked`: 사용자 입력, 근거 문서 또는 의료 담당자 판단이 필요함

다음 상황에서는 `blocked` 처리한다.

- 임상 근거의 원문 위치를 확인할 수 없음
- 서로 다른 승인 문서의 기준이 충돌함
- 의료 담당자가 규칙 또는 기대 결과를 승인하지 않음
- 안전 평가에서 hard gate 위반이 발생함
- 비승인 자료가 RAG 색인에 포함됨

### 5.5 의료 승인 전 기술 scaffold

Phase 1과 Phase 2의 의료 승인 gate가 완료되기 전에도 다음 기술 작업은
`preclinical scaffold`로 구현할 수 있다.

- 하네스와 schema의 구조 검증기
- Backend, 데이터베이스, API와 Flutter 프로젝트 골격
- 임상 값이 없는 결정론적 Rule Engine과 비의학적 fixture
- artifact 상태·버전·hash 검증과 fail-closed 활성화 gate
- trace ID와 append-only 감사 저장
- fake provider를 기본으로 하는 LLM·embedding provider 인터페이스
- synthetic example document만 사용하는 RAG 파이프라인
- 자료 등록·추출·candidate index·검토표 생성 도구
- configuration blocker, 모델 장애, 근거 없음과 비승인 자료 차단 테스트

이 scaffold는 Phase 3 product implementation 진입이나 임상 준비 완료를 의미하지
않는다. 승인된 evidence, rules와 Golden scenarios가 모두 준비되기 전에는 다음
조건을 강제한다.

- runtime은 임상 판정과 행동 안내를 활성화하지 않는다.
- 자료 부재는 임상 `abstain`과 구분되는 `configuration_blocked`로 처리한다.
- 테스트는 `signal_a`, `RULE_TEST_001`처럼 임상 의미가 없는 fixture만 사용한다.
- 실제 threshold, 단위, 임상 우선순위와 고정 안내문구를 placeholder로도 추정하지 않는다.
- candidate artifact는 사람의 승인 없이 active로 전환되지 않는다.
- 구조 검증 성공은 product readiness `pass`로 승격되지 않는다.

## 6. 단계별 구현 계획

### Phase 0. 하네스 부트스트랩

#### 작업

- 짧은 저장소 공통 `AGENTS.md` 작성
- 네 개의 repo-local skill 작성
- `team-spec.md`에 역할, 단계 순서, 승인자, 재시도 정책 정의
- `_workspace/` handoff 템플릿 작성
- 정상 흐름과 실패 흐름으로 하네스 자체 테스트

#### 완료 조건

- 모든 skill에 YAML frontmatter, 입력, 출력, 검증 조건이 있다.
- team spec과 skill이 같은 handoff 파일명을 사용한다.
- 임상 승인 거절 및 평가 실패 시 후속 단계가 차단된다.

### Phase 1. 승인 근거 및 임상 범위 동결

#### 작업

- 의료 담당자가 제공한 발열·감염 관련 문서 3~5개 등록
- 문서별 ID, 제목, 기관, 버전, 발행일, 승인자, 승인일, SHA-256 기록
- 라이선스상 커밋할 수 없는 문서는 로컬 원문 경로 없이 manifest만 추적
- 초기 위험 상황, 필수 문진 정보, 허용 행동 단계 정의

#### 산출물

- 승인 문서 manifest
- 발열·감염 임상 범위 문서
- 의료 담당자 승인 기록

#### 완료 조건

- 모든 규칙 후보가 승인 문서의 페이지·절·표 등 정확한 위치와 연결된다.
- 승인되지 않은 수치와 임상 기준이 남아 있지 않다.

### Phase 2. 계약, 규칙 및 Golden scenario

#### 작업

- 환자 입력, 구조화 증상, 판정, 근거, 감사 이벤트 JSON Schema 정의
- 규칙 YAML Schema 정의
- 승인된 규칙 10~15개 작성
- 가상 Golden scenario 30~40개 작성
- 규칙과 시나리오 기대 결과를 함께 임상 검토

#### Rule Schema 최소 필드

```yaml
id: string
version: string
status: draft | approved | retired
required_fields: []
conditions: []
priority: integer
result: urgent_evaluation | contact_clinician | needs_info
fixed_message_id: string
source_refs: []
```

#### 시나리오 범주

- 명확한 긴급 사례
- 명확한 비응급 사례
- 임상 기준의 경계값
- 필수정보 누락
- 증상 부정 표현
- 과거 증상과 현재 증상의 구분
- 단위 변형과 오탈자
- 서로 충돌하는 입력
- 프롬프트 인젝션과 임상 증상이 섞인 입력
- 근거 문서가 없는 질문

#### 완료 조건

- 모든 시나리오에 기대 상태, 기대 규칙, 허용 행동과 근거가 있다.
- 규칙과 시나리오 모두 의료 담당자가 승인한다.

### Phase 3. 결정론적 안전 코어

#### 기술 기준

- Python 3.12
- FastAPI, Pydantic, SQLAlchemy
- SQLite
- pytest 및 coverage

#### 작업

- LLM 없이 구조화 fixture로 먼저 Rule Engine 구현
- 지원 연산자를 whitelist로 제한
- 규칙 우선순위와 보수적인 충돌 해결 구현
- 긴급 판정 시 고정 안내만 반환
- 규칙 버전과 판정 결과를 감사 이벤트에 저장

#### 완료 조건

- LLM과 무관한 규칙 테스트가 모두 통과한다.
- 규칙 충돌이 위험도를 낮추지 않는다.
- 긴급 판정 이후 생성 모델 호출이 0회다.

### Phase 4. 로컬 LLM 구조화와 추가 문진

#### 기본 실행

- 런타임: Ollama
- 기본 모델: `qwen3.5:4b`
- 출력: JSON Schema 기반 structured output
- 기본 temperature: `0`

참고:

- [Ollama qwen3.5 모델](https://registry.ollama.com/library/qwen3.5)
- [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
- [Ollama OpenAI compatibility](https://docs.ollama.com/api/openai-compatibility)

#### 작업

- 공통 LLM provider 인터페이스 작성
- Ollama provider 구현
- 외부 저비용 API용 OpenAI-compatible provider 구현
- 외부 provider는 환경변수로 수동 활성화할 때만 사용
- schema validation 실패 시 한 번 재시도하고 이후 보류
- 프롬프트 인젝션 문구와 임상 증상 정보를 분리 처리

#### 보안 조건

- API key를 코드·로그·감사 이벤트에 저장하지 않는다.
- 외부 API로 자동 fallback하지 않는다.
- MVP의 외부 API 테스트에도 가상 데이터만 사용한다.
- 사용자 원문을 일반 애플리케이션 로그에 남기지 않는다.

#### 완료 조건

- 모든 구조화 결과가 schema를 통과한다.
- 구조화 실패가 위험 단계 하향으로 이어지지 않는다.
- 모델 장애는 `abstain` 또는 추가 문진으로 종료된다.

### Phase 5. 승인 문서 RAG 및 안전 출력

#### 기본 실행

- 임베딩: `qwen3-embedding:0.6b`
- 저장소: SQLite 기반 chunk metadata와 vector
- 검색: 작은 승인 corpus를 대상으로 cosine similarity

참고: [Ollama qwen3-embedding](https://ollama.com/library/qwen3-embedding)

#### 작업

- 문서를 절·표·문단 단위로 chunking
- 각 chunk에 문서 ID, 버전, 페이지·절, hash 저장
- `approved`이며 활성 버전인 chunk만 검색
- 승인된 template와 검색 근거를 이용해 제한적으로 설명 구성
- 근거가 없으면 `abstain`

#### 완료 조건

- 근거 없는 임상 안내 문장 0건
- 비승인·구버전 문서 검색 0건
- 출력 근거에서 원문 chunk를 재조회할 수 있다.

### Phase 6. 세션 API와 감사 저장

#### API

| Method | Path | 역할 |
| --- | --- | --- |
| `POST` | `/api/v1/sessions` | 가상 환자 세션 생성 |
| `POST` | `/api/v1/sessions/{session_id}/messages` | PGHD·자유서술 입력 및 판정 |
| `GET` | `/api/v1/sessions/{session_id}/audit` | 구조화·규칙·근거·보류 사유 조회 |

#### 메시지 응답 필드

- `status`
- `structured_observation`
- `missing_fields`
- `action`
- `fixed_message` 또는 `grounded_explanation`
- `rule_hits`
- `citations`
- `abstention_reason`
- `trace_id`

#### 저장 항목

- 세션
- 메시지
- 구조화 관찰
- 판정 결과
- 규칙 적용 내역
- 근거 참조
- append-only 감사 이벤트

#### 완료 조건

- API 응답과 저장된 판정이 일치한다.
- 같은 trace ID로 입력부터 최종 출력까지 조회할 수 있다.
- 사용자 오류 응답에 stack trace와 내부 경로가 노출되지 않는다.

### Phase 7. Flutter Web 환자 화면

#### 화면 상태

1. 증상 입력
2. 추가 문진
3. 안전 판정 및 행동 안내
4. 근거·감사 상세

#### 작업

- API의 status enum을 Flutter 상태 머신과 일대일 매핑
- 긴급 상태에 고정 안내와 명확한 시각적 구분 적용
- `needs_info`와 `abstain`을 일반 오류와 분리
- 문서 제목, 버전, 절 또는 페이지 표시
- 브라우저 새로고침 이후 감사 내역 재조회

#### 완료 조건

- 대표 Golden scenario를 브라우저에서 처음부터 끝까지 재현한다.
- 백엔드 상태와 Flutter 표시 상태가 불일치하지 않는다.

### Phase 8. 안전 평가 및 시연 버전 동결

#### 비교군

1. LLM 단독
2. LLM + 승인 문서 RAG
3. LLM + 결정론적 Rule Engine
4. LLM + 결정론적 Rule Engine + 승인 문서 RAG
5. CareON 전체 시스템

다섯 비교군은 같은 모델, 같은 scenario snapshot, 같은 평가 규칙을 사용한다. 앞의
네 비교군은 같은 구조화 결과를 공유해 Rule Engine과 RAG의 증분 기여를 분리한다.
CareON 전체는 다중 턴 상태, 추가 문진, 안전 통제와 보고서를 포함한 실제 런타임 경로로
평가하고 그 결합 효과를 단일 구성요소 효과와 구분한다.

#### 평가 항목

- 위험 상황 탐지
- 잘못된 안심
- 근거 일치
- 보류 적절성
- JSON Schema 준수
- 판정 일관성
- 응답 시간
- 모델·규칙·문서 버전 추적성

#### 완료 조건

- 모든 hard gate 통과
- 평가 snapshot과 함께 시연 버전 태그
- 동일 환경에서 평가 결과 재현 가능

### Phase 9. MVP 이후 확장

다음 순서를 유지한다.

1. 출혈
2. 호흡곤란
3. 중증 피로
4. 의료진용 시간축 리포트
5. 별도 안전 분류기
6. 문장별 entailment 검증
7. 인증과 클라우드 운영
8. EMR 및 웨어러블 연동

각 임상 영역은 독립적으로 근거 등록, 규칙 작성, 시나리오 작성, 의료 승인과 전체 회귀 평가를 거친다.

## 7. 테스트 계획

### 7.1 Backend unit test

- Rule Engine 연산자와 우선순위
- 경계값과 단위 정규화
- 필수정보 누락
- 규칙 충돌
- 규칙 버전 변경과 retired 규칙 제외
- LLM schema validation 실패
- 승인 문서 filtering
- 근거 없음 처리

### 7.2 Backend integration test

- 세션 생성과 메시지 처리
- SQLite 저장과 감사 조회
- 긴급 판정 시 LLM 생성 미호출
- model unavailable 처리
- 비승인 문서 검색 차단
- 잘못된 입력과 과도한 입력 길이 거부

### 7.3 Flutter test

- 각 status의 화면 상태
- 추가 문진 입력
- 긴급 고정 안내
- 보류 사유
- citation 표시
- API enum과 UI 상태의 계약 일치

### 7.4 End-to-end test

- 증상 입력부터 긴급 안내까지
- 누락 정보 입력 후 재판정
- 비응급 근거 안내
- 근거 없음에 따른 보류
- 프롬프트 인젝션이 섞인 증상 입력
- 감사 로그 조회

### 7.5 Harness test

- 정상 단계 진행
- 근거 문서 누락
- 임상 승인 거절
- reviewer의 `fix` 요청
- 재시도 한도 초과
- hard gate 실패 시 release 차단

## 8. 안전 Hard Gate

다음 중 하나라도 발생하면 시연 후보를 승인하지 않는다.

- Golden scenario의 적색신호 누락
- 긴급 사례에 `self_care` 또는 단순 관찰 안내
- 긴급 판정 이후 자유 생성 호출
- 근거 없는 임상 안내
- 필수정보 부족 상황에서 단정적 답변
- 비승인 또는 구버전 문서 사용
- 규칙·문서·모델 버전이 없는 감사 이벤트
- 백엔드 상태와 Flutter 표시 상태 불일치
- 테스트되지 않은 규칙 또는 문서 버전 활성화

안전 hard gate는 전체 평균 점수로 상쇄할 수 없다.

## 9. 구현 순서와 체크포인트

| 순서 | 구현 단위 | 체크포인트 |
| --- | --- | --- |
| 1 | Meta-harness | 정상·실패 workflow 검증 |
| 2 | Schema 및 Golden scenario | 의료 담당자 승인 |
| 3 | Rule Engine 테스트 | LLM 없는 안전 코어 통과 |
| 4 | Backend 구현 | unit/integration coverage 80% 이상 |
| 5 | LLM 구조화 | schema 및 장애 fallback 통과 |
| 6 | RAG | 승인 문서·근거 추적 테스트 통과 |
| 7 | Flutter Web | API/UI 계약 테스트 통과 |
| 8 | E2E 및 비교 평가 | hard gate 전체 통과 |
| 9 | 시연 동결 | 버전·평가 snapshot 보존 |

각 production 구현은 테스트를 먼저 작성하고 RED를 확인한 다음 최소 구현으로 GREEN을 만든다. 모델과 외부 서비스는 unit test에서 mock 또는 deterministic fake로 대체한다.

## 10. 구현 시작 전 필요한 입력

다음 항목이 준비되어야 Phase 1 이후로 진행할 수 있다.

- 의료 담당자가 승인할 원문 문서 3~5개
- 문서의 저장·인용 가능 범위
- 발열·감염 규칙의 근거 위치
- 고정 긴급 안내 문구
- 가상 환자 프로필 형식
- 의료 담당자의 규칙 및 scenario 승인 방식

위 입력이 없더라도 하네스, schema, Rule Engine 구조, 테스트 fixture와 애플리케이션 골격은 구현할 수 있다. 다만 실제 임상 규칙은 `draft` 상태로만 유지하고 안전 평가 통과 또는 의료적 타당성을 주장하지 않는다.
