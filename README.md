# CareON

AML 퇴원 환자의 환자 생성 건강 데이터(PGHD)를 구조화하고, 승인된 임상 규칙과 근거 문서를 바탕으로 안전한 행동 안내를 제공하기 위한 의료 AI 프로토타입입니다.

> CareON은 진단이나 치료를 제공하는 시스템이 아닙니다. 현재 저장소는 실제 임상 사용이 아닌 공모전용 안전 통제 프로토타입을 개발하고 있습니다.

## 프로젝트 배경

AML 환자는 퇴원 후에도 감염, 발열성 호중구감소증, 출혈 등 중대한 합병증 위험이 지속될 수 있습니다. 그러나 외래 진료 사이에 발생한 증상은 환자와 보호자가 먼저 인지해야 하며, 범용 LLM의 근거 없는 안내나 과신은 오히려 의료진 평가를 지연시킬 위험이 있습니다.

CareON은 LLM을 단독 판단자로 사용하지 않습니다. 자연어 처리, 결정론적 임상 규칙, 승인 문서 검색과 답변 보류를 분리하여 안전성과 추적 가능성을 확보하는 것을 목표로 합니다.

## 핵심 접근

```text
환자 입력
  -> 자유서술 증상 구조화
  -> 필수정보 확인 및 추가 문진
  -> 승인된 Rule Engine으로 위험 단계 판정
  -> 긴급 상황이면 고정 안전 안내
  -> 비응급 상황이면 승인 문서 RAG
  -> 근거가 충분하면 제한된 설명 생성
  -> 정보 또는 근거가 부족하면 답변 보류
  -> 판단 과정과 출처를 감사 로그에 기록
```

시스템은 다음 원칙을 따릅니다.

- LLM은 언어 구조화와 설명만 담당합니다.
- 위험 단계와 권장 행동은 승인된 규칙이 결정합니다.
- 긴급 상황에서는 자유 생성 답변을 사용하지 않습니다.
- 승인되지 않은 문서와 구버전 문서는 검색하지 않습니다.
- 필수정보 또는 근거가 부족하면 추가 문진하거나 답변을 보류합니다.
- 입력, 적용 규칙, 검색 근거와 최종 출력을 같은 trace ID로 추적합니다.

## MVP 범위

첫 번째 MVP는 발열·감염 영역에 집중합니다.

- 비식별 가상 환자 및 가상 PGHD
- 한국어 자유서술 증상 구조화
- 결정론적 Rule Engine
- 승인 문서 3~5개를 이용한 로컬 RAG
- 추가 문진, 의료진 연락, 긴급 평가와 답변 보류 상태
- 세션별 근거 및 감사 로그
- Flutter Web 기반 환자 화면
- LLM 단독, LLM+RAG, CareON 비교 평가

실제 환자 데이터, 진단·처방, EMR·웨어러블 연동과 실제 임상 사용은 MVP 범위에 포함하지 않습니다.

## 현재 개발 상태

현재는 의료 승인 전 기술 scaffold 단계입니다. 임상 근거·규칙·평가 시나리오의
승인 과정을 강제하는 meta-harness와, 자료 없이 안전하게 구현 가능한 backend,
Flutter Web 및 평가 기반을 로컬에서 구축했습니다.

- 단계별 `pass / fix / blocked` handoff와 runtime artifact gate
- 결정론적 Rule Engine, append-only 감사 저장과 fail-closed 세션 API
- fake-first LLM, candidate/active RAG와 Evidence Workbench
- 다회차 Flutter Web 채팅 화면과 로컬 ablation Vector DB 검토 화면
- 기술 평가 실행기와 합성 E2E fixture

제품 Phase 3 진입 전에는 승인된 근거 문서, 임상 규칙과 Golden scenario가
필요합니다. 현재 구조 검사는 통과하지만 제품 readiness는 의도적으로
`blocked`입니다. 자세한 내용은
[사전 임상 기술 구현 상태](docs/preclinical_implementation_status.md)를 참고합니다.

## 저장소 구성

```text
.agents/skills/               repo-local workflow skill
docs/
  careon_기획서.md             프로젝트 기획서
  careon_구현_및_하네스_계획.md 구현 및 검증 계획
  harness/careon/             schema, template, team spec
data/                         공유 근거자료, 추출값, RAG와 Vector DB 산출물
_workspace/                   단계별 검토 및 handoff
tests/harness/                하네스 검증 테스트
```

## 안전 및 데이터 정책

- 실제 이름, 생년월일, 병원번호와 연락처를 저장하지 않습니다.
- 실제 사례를 그대로 옮기지 않고 완전한 가상 시나리오만 사용합니다.
- 공식 원문·추출값·Vector DB는 `data/`에서 공유하되, public 재배포 권한이 확인되지 않은 자료는 Git에 올리지 않습니다.
- API key, 비밀번호와 접속 토큰을 저장소에 기록하지 않습니다.
- AI가 작성한 임상 규칙은 반드시 의료 담당자가 원문과 대조하고 승인해야 합니다.
- 자동 검증은 형식과 참조 무결성을 확인하며 의학적 타당성을 대신하지 않습니다.

## 문서

- [프로젝트 기획서](docs/careon_기획서.md)
- [구현 및 하네스 계획](docs/careon_구현_및_하네스_계획.md)
- [공유 데이터 구조](data/README.md)
- [하네스 팀 명세](docs/harness/careon/team-spec.md)
- [현재 작업 범위](_workspace/00_scope.md)

## 로컬 개발

Python 3.12 이상이 필요합니다. macOS에서는 다음 명령으로 격리된 개발 환경을
만들고 전체 품질 게이트를 실행할 수 있습니다.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python scripts/run_quality_gates.py
```

임상 승인 자료가 준비되기 전에는 하네스 구조가 통과하더라도
`Product readiness: blocked`가 표시되는 것이 정상입니다.

로컬 API는 다음 명령으로 실행합니다.

```sh
uvicorn careon.api.app:create_default_app --factory --reload
```

기본 endpoint는 `GET /health`, `POST /api/v1/sessions`,
`POST /api/v1/sessions/{session_id}/messages`,
`GET /api/v1/sessions/{session_id}/audit`입니다. 승인된 runtime artifact가 없으면
메시지 endpoint는 임상 처리기를 호출하지 않고 `configuration_blocked`를
반환하는 것이 정상입니다.

별도 터미널에서 Flutter Web shell을 실행할 수 있습니다.

```sh
cd frontend
flutter run -d chrome --web-port 3000
```

API 주소를 바꾸려면 `--dart-define=CAREON_API_BASE_URL=http://호스트:포트`를
추가합니다. Flutter 정적 분석과 테스트만 실행하려면 저장소 root에서
`python scripts/run_flutter_gates.py`를 사용합니다.

### 로컬 Vector DB 확인

발열·감염 ablation index를 만든 뒤, 원본 벡터 숫자 대신 인덱스 정보·근거 청크·검색
점수를 사람이 읽기 쉬운 형태로 확인할 수 있습니다. 이 기능은 `candidate`와
`-ablation` 표기가 모두 있는 로컬 index만 읽으며 제품 RAG를 활성화하지 않습니다.

터미널에서 JSON, Markdown 또는 CSV로 확인하려면 다음 명령을 사용합니다.

```sh
.venv/bin/python scripts/inspect_vector_db.py --format markdown

.venv/bin/python scripts/inspect_vector_db.py \
  --query "외래 치료 중 열이 내렸다가 다시 발열이 발생한 경우" \
  --format json
```

현재 로컬 index가 hashing으로 생성되었다면 `--provider hashing`을 추가합니다.
파일로 저장하려면 `--output /tmp/careon-vector-db.md`처럼 출력 경로를 지정합니다.

Flutter 화면에서 확인하려면 API를 ablation inspector 모드로 명시적으로 실행합니다.

```sh
CAREON_ABLATION_INSPECTOR_ENABLED=true \
CAREON_ABLATION_EMBEDDING_PROVIDER=ollama \
uvicorn careon.api.app:create_default_app --factory --reload
```

그다음 Flutter Web 우측 상단의 `개발자 모드`로 이동해 `Vector DB 보기`를
선택합니다. 조회 API는
`GET /api/v1/ablation/vector-db`, `GET /api/v1/ablation/vector-db/chunks`,
`POST /api/v1/ablation/vector-db/search`입니다. 검색 입력은 합성 데이터로만
표시해야 하며, 실제 환자 정보는 입력하지 않습니다.

### 로컬 Ollama 전체 ablation 실행

메인 화면은 제품용 임상 API가 아니라 합성 데이터 전용 ablation API를 호출하는
다회차 채팅 UI입니다. Ollama에 구조화 추출 모델과 embedding 모델을 준비합니다.

```sh
ollama pull qwen3.5:4b
ollama pull qwen3-embedding:0.6b
```

저장소 root에서 Rule Engine, RAG inspector, 로컬 LLM을 함께 활성화합니다.

```sh
source .venv/bin/activate
CAREON_ABLATION_DEMO_ENABLED=true \
CAREON_ABLATION_INSPECTOR_ENABLED=true \
CAREON_ABLATION_EMBEDDING_PROVIDER=ollama \
CAREON_ABLATION_LLM_MODEL=qwen3.5:4b \
uvicorn careon.api.app:create_default_app --factory --reload
```

별도 터미널에서 Flutter Web을 실행하고 `http://localhost:3000`을 엽니다.

```sh
cd frontend
flutter run -d chrome --web-port 3000
```

다음처럼 실제 대화와 유사한 합성 문진 흐름을 확인할 수 있습니다.

- 사용자 `열이 39도예요`: 체온과 발열 여부를 누적하고, 필요한 정보 한 가지만
  추가로 질문한다. 이 단계에서는 RAG를 실행하지 않는다.
- 사용자 `네`: 직전 질문에 대한 답으로 저장하고 이전 턴의 체온·발열 정보와 합쳐
  Rule Engine을 다시 평가한다.
- `호중구 감소가 있었어`처럼 자연스럽게 답해도 직전 질문의 문맥 안에서 별도
  yes/no 구조화 계약으로 해석한다. 모호하거나 관련 없는 답은 알 수 없음으로 남긴다.
- 판정 가능한 경우 사용자 화면에는 `확인된 내용`과 Rule Engine이 선택한
  `지금 해야 할 일`을 표시한다. 행동 문구는 LLM이나 RAG가 생성하지 않고
  `_workspace/fever-infection-fixed-actions-v0.1-ablation.json`의 고정 문구만 사용한다.
- 상단 `테스트 시나리오`에서 17개의 합성 채팅 스크립트를 선택하면 첫 문장이 입력되고,
  전송할 때마다 다음 문장이 자동으로 준비된다. 이 스크립트는 데모 동작 확인용이며
  의료 승인을 받은 Golden scenario가 아니다.
- Rule이 의료진 평가 필요 상태를 선택하고 RAG가 관련 locator를 검색하면
  `근거에서 확인한 정보`에 source-traceable 한국어 검토 초안을 표시한다. 검색이
  실패하거나 Rule source와 일치하지 않으면 이 정보는 생성하지 않는다.
- 같은 턴에서 확인 사실, 환자 입력 기록, 고정 조치와 검색 근거를 조립한
  `의료진 전달용 합성 요약`이 자동 생성된다. `보고서 보기`에서 Markdown을 확인하고
  복사할 수 있으며, 응답과 함께 SQLite 세션 기록에 저장된다.
- Rule ID, RAG locator·score, 추출 필드, 모델·artifact 버전과 trace ID는
  우측 상단의 별도 `개발자 모드`에서만 확인한다.
- 사용자용 오류 메시지는 기술 코드를 노출하지 않고, 오류 코드는 개발자
  모드에서만 확인한다.

한 세션 안의 사용자·도우미 메시지는 SQLite에 순서대로 저장되며, 새로고침 전까지
화면에도 누적됩니다. 상단의 `새 대화 시작`으로 로컬 대화와 개발자 기록을 초기화할
수 있습니다. RAG는 판정 근거를 검색하지만 행동 문구를 만들거나 바꾸지 않습니다.
`urgent_evaluation` 같은 상태값과 연결된 고정 조치는 합성 ablation 검증용이며,
제품용 의료 문구 승인이나 실제 서비스 활성화를 의미하지 않습니다. 기본 제품 API의
`configuration_blocked` 상태도 그대로 유지됩니다.

## 면책

이 저장소의 결과물은 연구·교육·공모전용 프로토타입입니다. 실제 의료적 판단, 진단, 치료 또는 응급상황 대응을 대신하지 않습니다.
