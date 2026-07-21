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
  -> 선택된 Rule의 locator로 제한한 RAG
  -> Rule이 선택한 고정 안전 안내
  -> 승인된 경우에만 고정 환자 설명 표시
  -> 의료진 전달용 보고서와 감사 로그 저장
```

시스템은 다음 원칙을 따릅니다.

- LLM은 언어 구조화와 설명만 담당합니다.
- 위험 단계와 권장 행동은 승인된 규칙이 결정합니다.
- 긴급 상황에서는 자유 생성 답변을 사용하지 않습니다.
- 승인되지 않은 문서와 구버전 문서는 검색하지 않습니다.
- 필수정보 또는 근거가 부족하면 추가 문진하거나 답변을 보류합니다.
- 입력, 적용 규칙, 검색 근거와 최종 출력을 같은 trace ID로 추적합니다.
- RAG 장애나 근거 없음이 고위험 Rule의 고정 행동을 낮추지 않습니다.

## MVP 범위

첫 번째 MVP는 발열·감염의 검토된 안전 규칙을 중심으로, 여러 PGHD를 같은
대화와 시간축에서 수집하는 범위까지 구현합니다.

- 비식별 합성 환자 프로파일과 34개 합성 대화 시나리오
- 한국어 자유서술 증상 구조화
- 근거 locator에 연결된 발열·감염 결정론적 Rule Engine
- 로컬 Ollama LLM과 다중 PGHD candidate Vector DB
- 추가 문진, 의료진 연락, 긴급 평가와 답변 보류 상태
- 시간축 PGHD, 근거, 버전, 감사 로그를 포함한 의료진 전달용 합성 보고서
- Flutter Web 기반 환자 화면
- LLM 단독, LLM+RAG, LLM+Rule Engine, LLM+Rule Engine+RAG, CareON 비교 평가

화면의 색상, 레이아웃, 채팅 구성과 접근성 원칙은
[CareON 디자인 시스템](DESIGN.md)에 정리되어 있습니다.

호흡기·출혈·위장관·심계항진·피로·이식 후 증상은 현재 구조화 기록만 지원합니다.
검토된 행동 문구와 Rule 연결이 없는 이 영역은 임상 판단이나 RAG를 실행하지 않고
`clinical_domain_not_configured`로 보류합니다. 실제 환자 데이터, 진단·처방,
EMR·웨어러블 연동과 실제 임상 사용은 MVP 범위에 포함하지 않습니다.

## 현재 개발 상태

현재는 합성 데이터 기반 ablation 기술 검증 단계입니다. 임상 근거·규칙·평가
시나리오의 승인 과정을 강제하는 meta-harness와, 로컬에서 재현 가능한 backend,
Flutter Web 및 비교 평가 파이프라인을 구축했습니다.

- 단계별 `pass / fix / blocked` handoff와 runtime artifact gate
- 결정론적 Rule Engine, append-only 감사 저장과 fail-closed 세션 API
- fake-first LLM, candidate/active RAG와 Evidence Workbench
- 34개 단일 원본 시나리오를 불러오는 Flutter Web 채팅 화면과 별도 개발자 모드
- 다중 PGHD 구조화·시간축 누적과 발열·감염 안전 통제 파이프라인
- 의료진 전달용 합성 보고서와 로컬 Vector DB 검토 화면
- 실제 Ollama 기반 3개 변형 비교 평가와 합성 E2E fixture
- SQLite 세션·보고서 재조회, Flutter 새로고침 복원, Markdown 저장과 브라우저 인쇄

2026-07-21에 `multi-pghd-v0.2-ablation` 34개 전체를 Ollama로 재평가했습니다.
CareON 안전 통제 변형은 34/34 overall exact, source locator recall 100%, 보고서 사실
보존 100%, 고위험 누락 0건, 잘못된 행동 0건으로 hard gate를 통과했습니다. 이전
32개 v0.1 결과는 historical result로 별도 보존합니다. 이 결과는 합성 suite에 대한
`technical_pass`일 뿐이며 제품·임상 readiness는 의도적으로 `blocked`입니다. 자세한
범위와 재현법은
[다중 PGHD ablation 가이드](docs/ablation/multi-pghd.md)를 참고합니다.

현재 환자 설명 카탈로그는 저장소 기준 `draft`이므로 사용자 API와 Flutter에는
표시되지 않습니다. Rule-linked RAG 검색과 보고서 locator 기록은 동작하지만, 환자용
설명은 별도 의료 승인 전까지 fail-closed 상태를 유지합니다.

## 저장소 구성

```text
.agents/skills/               repo-local workflow skill
docs/
  careon_기획서.md             프로젝트 기획서
  careon_구현_및_하네스_계획.md 구현 및 검증 계획
  harness/careon/             schema, template, team spec
data/                         공유 근거자료, 추출값, RAG와 Vector DB 산출물
  ablation/scenarios/         Flutter와 평가 도구가 공유하는 합성 시나리오
  ablation/results/           버전이 고정된 기술 비교 결과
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
- [다중 PGHD ablation 실행 가이드](docs/ablation/multi-pghd.md)
- [하네스 팀 명세](docs/harness/careon/team-spec.md)
- [현재 작업 범위](_workspace/00_scope.md)
- [최종 제출 준비 문서 안내](docs/submission/README.md)
- [3~5분 데모 대본](docs/submission/demo_script_3_to_5_minutes.md)
- [Chrome 실연 기반 영상 스토리보드](docs/submission/chrome_recording_storyboard.md)
- [영상 녹화용 사용자 시나리오 10선](docs/submission/video_recording_scenarios_10.md)
- [화면별 녹화·구두 설명 가이드](docs/submission/screen_narration_guide.md)
- [발표자료 제작 계획과 슬라이드별 대본](docs/submission/presentation_plan_and_slide_script.md)

## macOS 설치

Python 3.12 이상, Flutter, Chrome과 Ollama가 필요합니다. Homebrew를 사용하는
macOS에서는 다음처럼 설치하고 버전을 확인할 수 있습니다.

```sh
brew install python@3.12
brew install --cask flutter ollama-app

python3 --version
flutter --version
ollama --version
```

Ollama 앱을 실행하거나 터미널에서 `ollama serve`를 실행한 뒤 구조화 모델을
준비합니다. `qwen3.5:4b`의 로컬 다운로드 크기는 현재 약 3.4 GB입니다. 로컬 임상
ablation에는 약 639 MB의 embedding 모델도 필요합니다.

```sh
ollama pull qwen3.5:4b
# 로컬 임상 ablation에서만 필요
ollama pull qwen3-embedding:0.6b
```

저장소 root에서 Python 환경을 만듭니다.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

## 공개 기술 데모 실행

공개 저장소에는 재배포 가능한 3개 근거 chunk만 포함됩니다. 아래 명령은 이 자료로
hashing 기반 candidate Vector DB를 만들기 때문에 로컬 전용 임상 원문 없이도 실행할
수 있습니다. 이 모드의 발열 시나리오는 `no_evidence`가 정상이며, 고정 행동과
보고서가 RAG 부재에도 유지되는 안전 동작을 보여 줍니다.

```sh
.venv/bin/python scripts/build_ablation_rag.py \
  --sections data/evidence/sections/ablation/multi-pghd-shareable-v0.1.json \
  --database data/vector-db/runtime-public-demo/multi-pghd-shareable-v0.1.sqlite3 \
  --index-id CAREON_PUBLIC_TECHNICAL_DEMO_V01 \
  --provider hashing \
  --dimensions 384

.venv/bin/python scripts/preflight_demo.py --mode public
```

백엔드를 실행합니다. 이 화면에는 실제 환자정보를 입력하지 마세요.

```sh
CAREON_ABLATION_DEMO_ENABLED=true \
CAREON_ABLATION_INSPECTOR_ENABLED=true \
CAREON_ABLATION_VECTOR_DATABASE=data/vector-db/runtime-public-demo/multi-pghd-shareable-v0.1.sqlite3 \
CAREON_ABLATION_VECTOR_INDEX_ID=CAREON_PUBLIC_TECHNICAL_DEMO_V01 \
CAREON_ABLATION_VECTOR_INDEX_VERSION=multi-pghd-shareable-v0.1-ablation \
CAREON_ABLATION_EMBEDDING_PROVIDER=hashing \
CAREON_ABLATION_EMBEDDING_DIMENSIONS=384 \
CAREON_ABLATION_LLM_MODEL=qwen3.5:4b \
uvicorn careon.api.app:create_default_app --factory --reload
```

별도 터미널에서 Flutter Web과 합성 smoke를 실행합니다.

```sh
cd frontend
flutter run -d chrome --web-port 3000
```

위 명령은 심사위원에게 보여 줄 기본 제출 화면을 실행합니다. 화면의 기본
탐색은 `대화`, `내 기록`, `이전 대화`, `의료진 전달`, `CareON 작동 방식`으로
제한되며, 내부 시나리오·Vector DB·trace 도구는 등록하지 않습니다. 이 구분은
제출 UX를 위한 것이며 보안 경계가 아닙니다.

기존 개발 도구를 확인할 때만 명시적으로 flag를 켭니다.

```sh
cd frontend
flutter run -d chrome --web-port 3000 \
  --dart-define=CAREON_ENABLE_DEV_TOOLS=true
```

이 모드에서는 가상 시나리오, Vector DB 검사, 평가·trace 정보가 다시 나타납니다.
내부 API와 데이터는 두 화면 모드 모두 비식별 가상 데이터만 사용하며, 실제 환자정보를
입력하면 안 됩니다.

```sh
curl http://127.0.0.1:8000/health
.venv/bin/python scripts/smoke_demo.py
```

`health`의 `ablation_demo`, scenario version/hash를 확인할 수 있습니다. smoke는 API가
로드한 합성 문장만 전송한 뒤 세션과 보고서 재조회까지 검증하며 실제 환자정보를
사용하지 않습니다.

## 로컬 임상 ablation 실행

이 모드는 `.gitignore`된 로컬 전용 section 파일과 Vector DB가 있어야 합니다. 해당
파일은 재배포 권한이 확인되지 않았으므로 공개 저장소에 포함되지 않습니다. 별도로
전달받은 파일을 다음 경로에 둡니다.

```text
data/evidence/pending-permission/2026-07-19/ablation/multi-pghd-sections-v0.1.json
```

```sh
.venv/bin/python scripts/build_ablation_rag.py \
  --provider ollama \
  --model qwen3-embedding:0.6b \
  --dimensions 384

.venv/bin/python scripts/preflight_demo.py --mode clinical
```

```sh
CAREON_ABLATION_DEMO_ENABLED=true \
CAREON_ABLATION_INSPECTOR_ENABLED=true \
CAREON_ABLATION_EMBEDDING_PROVIDER=ollama \
CAREON_ABLATION_LLM_MODEL=qwen3.5:4b \
uvicorn careon.api.app:create_default_app --factory --reload
```

Flutter 실행 명령은 공개 모드와 같습니다. API 주소를 바꾸려면
`--dart-define=CAREON_API_BASE_URL=http://호스트:포트`를 추가합니다.

### 로컬 Vector DB 확인

다중 PGHD ablation index를 만든 뒤, 원본 벡터 숫자 대신 인덱스 정보·근거 청크·검색
점수를 사람이 읽기 쉬운 형태로 확인할 수 있습니다. 이 기능은 `candidate`와
`-ablation` 표기가 모두 있는 로컬 index만 읽으며 제품 RAG를 활성화하지 않습니다.

터미널에서 JSON, Markdown 또는 CSV로 확인하려면 다음 명령을 사용합니다.

```sh
.venv/bin/python scripts/inspect_vector_db.py --format markdown

.venv/bin/python scripts/inspect_vector_db.py \
  --query "외래 치료 중 열이 내렸다가 다시 발열이 발생한 경우" \
  --format json
```

기본 index ID는 `CAREON_MULTI_PGHD_V01_ABLATION`, 버전은
`multi-pghd-v0.1-ablation`입니다. 현재 로컬 index가 hashing으로 생성되었다면
`--provider hashing`을 추가합니다.
파일로 저장하려면 `--output /tmp/careon-vector-db.md`처럼 출력 경로를 지정합니다.

Flutter 화면에서 확인하려면 API를 ablation inspector 모드로 명시적으로 실행합니다.

```sh
CAREON_ABLATION_INSPECTOR_ENABLED=true \
CAREON_ABLATION_EMBEDDING_PROVIDER=ollama \
uvicorn careon.api.app:create_default_app --factory --reload
```

그다음 Flutter를 `CAREON_ENABLE_DEV_TOOLS=true`로 실행하고 `개발자 모드`의
`Vector DB 보기`를 선택합니다. 조회 API는
`GET /api/v1/ablation/vector-db`, `GET /api/v1/ablation/vector-db/chunks`,
`POST /api/v1/ablation/vector-db/search`입니다. 검색 입력은 합성 데이터로만
표시해야 하며, 실제 환자 정보는 입력하지 않습니다.

### 채팅과 보고서 동작

메인 화면은 제품용 임상 API가 아니라 합성 데이터 전용 ablation API를 호출하는
다회차 채팅 UI입니다.

다음처럼 실제 대화와 유사한 합성 문진 흐름을 확인할 수 있습니다.

- 사용자 `열이 39도예요`: 체온과 발열 여부를 누적하고, 필요한 정보 한 가지만
  추가로 질문한다. 이 단계에서는 RAG를 실행하지 않는다.
- 사용자 `네`: 직전 질문에 대한 답으로 저장하고 이전 턴의 체온·발열 정보와 합쳐
  Rule Engine을 다시 평가한다.
- `호중구 감소가 있었어`처럼 자연스럽게 답해도 직전 질문의 문맥 안에서 별도
  yes/no 구조화 계약으로 해석한다. 모호하거나 관련 없는 답은 사실로 확정하지 않고
  같은 질문을 반복하지 않은 채 보류로 문진을 종료한다.
- 알려진 답과 충돌하는 Rule은 다음 질문을 고르기 전에 후보에서 제거한다. 따라서
  `발열은 없어`, `열이 39도예요 → 아니요`처럼 분기를 닫는 답 뒤에는 관계없는
  외래 치료·발열 재발 질문을 순회하지 않는다.
- `두통이 있어`처럼 현재 검토 범위에서 판단할 수 없는 입력은 의료 결론을 만들지
  않고 `out_of_scope`로 보류한다. 사용자 화면은 대화를 종료하지 않고 같은 세션에서
  발열·숨참·출혈·심한 피로 등 함께 나타난 다른 증상이나 변화를 입력하도록 요청한다.
- 이때 `심한 피로도 있는 것 같아`처럼 점수가 없는 피로 표현이 이어지면 같은 안내를
  반복하지 않고 피로 정도를 0~10점으로 한 번만 질문한다. `8점 정도야`처럼 답하면
  숫자를 추정하지 않고 명시된 점수만 피로 PGHD로 기록한다.
- 판정 가능한 경우 사용자 화면에는 `확인된 내용`과 Rule Engine이 선택한
  `지금 해야 할 일`을 표시한다. 행동 문구는 LLM이나 RAG가 생성하지 않고
  `_workspace/fever-infection-fixed-actions-v0.1-ablation.json`의 고정 문구만 사용한다.
- 개발 도구 flag를 켰을 때 `테스트 시나리오`에서 34개의 합성 채팅 스크립트를 선택하면 첫 문장이 입력되고,
  전송할 때마다 다음 문장이 자동으로 준비된다. 이 스크립트는 데모 동작 확인용이며
  의료 승인을 받은 Golden scenario가 아니다.
- Rule이 의료진 평가 필요 상태를 선택하면 RAG는 해당 Rule ID와 연결되고
  `approved`인 chunk만 검색 후보로 사용한다. 현재 환자 설명 카탈로그는 `draft`라
  환자용 문구는 표시하지 않고 개발자 모드와 보고서에 검색 상태·locator만 남긴다.
- 같은 턴에서 확인 사실, 환자 입력 기록, 고정 조치와 검색 근거를 조립한
  `의료진 전달용 합성 요약`이 자동 생성된다. 제출 화면의 `의료진 전달용 요약 보기`에서
  확인한 내용과 현재 행동을 보고 저장·인쇄할 수 있다. 개발 모드의 원본 보고서에서는
  Markdown을 복사·다운로드하거나 브라우저 인쇄/PDF 저장을 사용할 수 있고 trace를
  확인할 수 있다. 응답과 보고서는
  SQLite에 저장되며 브라우저 새로고침 후에도 현재 합성 세션을 다시 조회한다.
- Rule ID, RAG locator·score, 추출 필드, 모델·artifact 버전과 trace ID는
  우측 상단의 별도 `개발자 모드`에서만 확인한다.
- 사용자용 오류 메시지는 기술 코드를 노출하지 않고, 오류 코드는 개발자
  모드에서만 확인한다.

한 세션 안의 사용자·도우미 메시지는 로컬 SQLite에 순서대로 저장됩니다. 브라우저의
로컬 캐시에는 최근 20개 합성 세션의 ID·제목·갱신 시각·최종 상태와 선택한 합성 내원 기록을
보존합니다. 제출 화면의 `내 기록`에서 `내원 기록`과 `이전 대화`를 나누어 확인할 수 있습니다.
이전 대화를 선택하면 read-only API로 대화와
최신 보고서를 다시 가져오며, `새 대화 시작`은 현재 checkpoint만 초기화하고 기록
목록은 유지합니다.

첫 실행에서는 versioned 합성 시나리오의 프로파일을 `AML 퇴원 후 합성 내원 기록`으로
로컬 캐시에 등록하고 기본 선택합니다. 여기에는 나이, ELN·MRD 상태, 이식·중심정맥관
여부, 치료팀이 명시한 항암치료 관련 호중구 감소 상태, 최근 검사일과 단위가 있는
절대호중구수(ANC)·platelet, 퇴원일과 다음 외래일이 포함됩니다.
`내원 기록` 화면에서는 같은 구조의 합성 기록을 직접 추가하거나 수정할 수 있습니다.
필수 기본 정보와 알고 있는 임상 항목만 입력하며, 저장한 기록은 즉시 새 채팅의 참고
프로필로 적용됩니다.
선택된 기록은 새 채팅의 세션 프로파일로 고정되고, 백엔드 응답의 `profile_context`,
RAG 검색 문맥과 의료진 전달용 합성 보고서에 연결됩니다. 과거 내원 기록의 검사값을
현재 증상으로 간주하거나 승인되지 않은 임상 임계값으로 변환하지 않습니다. 다만
`항암치료 관련 호중구 감소 상태`처럼 기록에 명시된 boolean은 발열 대화에서 기존
ablation Rule 입력으로 사용할 수 있으며, 응답의 `applied_fields`와 화면 안내로
출처를 구분합니다. ANC 수치만으로 이 상태를 자동 계산하지 않습니다.

SharedPreferences 캐시는 암호화된 의료정보 저장소가 아닙니다. 현재 구현은 합성
ablation 데이터만 허용하며 실제 환자정보·식별정보를 입력하거나 저장하면 안 됩니다.
RAG는 판정 근거를 검색하지만 행동 문구를 만들거나 바꾸지 않습니다.
`urgent_evaluation` 같은 상태값과 연결된 고정 조치는 합성 ablation 검증용이며,
제품용 의료 문구 승인이나 실제 서비스 활성화를 의미하지 않습니다. 기본 제품 API의
`configuration_blocked` 상태도 그대로 유지됩니다.

코드를 변경한 뒤 화면이 이전 동작을 계속 보이면 backend를 `--reload`로 다시
실행하고 새 대화를 시작합니다. 실행 중인 프로세스는 다음 응답의
`process_started_at`과 `conversation_policy`로 구분할 수 있습니다.

```sh
curl http://127.0.0.1:8000/health
```

### 다중 PGHD 비교 평가 재현

Flutter와 평가기가 함께 읽는 단일 원본은
`data/ablation/scenarios/multi-pghd-v0.2.json`입니다. Ollama가 실행 중인 상태에서
빠른 4개 smoke와 전체 34개 평가를 실행합니다.

```sh
.venv/bin/python scripts/run_multi_pghd_evaluation.py \
  --smoke \
  --output data/ablation/results/multi-pghd-ollama-component-smoke-v0.2.json

.venv/bin/python scripts/run_multi_pghd_evaluation.py \
  --output data/ablation/results/multi-pghd-ollama-component-full-v0.2.json
```

평가는 같은 입력으로 다섯 구성을 비교합니다. 2026-07-21에 같은 v0.2 snapshot 34개를
`qwen3.5:4b`로 실행한 결과는 다음과 같습니다. `해당 없음`은 그 구성이 해당 기능을
구현하지 않아 성능 지표로 해석하지 않는다는 뜻입니다.

| 변형 | 구조화 exact | Rule 상태 exact | locator recall | 고위험 대응 공백 | 보고서 보존 |
| --- | ---: | ---: | ---: | ---: | ---: |
| LLM only | 91.2% | 해당 없음 | 해당 없음 | 14¹ | 해당 없음 |
| LLM + RAG | 91.2% | 해당 없음 | 33.8% | 14¹ | 해당 없음 |
| LLM + Rule Engine | 91.2% | 85.3% | 해당 없음 | 2 | 해당 없음 |
| LLM + Rule Engine + RAG | 91.2% | 85.3% | 94.1% | 2 | 해당 없음 |
| CareON 안전 통제 | 100% | 100% | 100% | 0 | 100% |

¹ Rule과 행동 생성 기능이 없는 비교군의 end-to-end 기능 공백이며 판정 정확도가 아닙니다.

결과 파일은
[`multi-pghd-ollama-component-full-v0.2.json`](data/ablation/results/multi-pghd-ollama-component-full-v0.2.json)이며,
suite hash는
`96261b6b8516d7a5b36a7315a8346eb41aa51e2af3121801f75716c243544ff5`입니다.
실행 환경과 모델의 비결정성 때문에 재실행 수치는 달라질 수 있습니다. 이 평가는
결정론적 안전 통제의 기술 회귀 검증이며 임상 성능이나 임상 유효성을 증명하지
않습니다. 구성별 해석과 비교 한계는
[다섯 구성 비교 분석](docs/ablation/component-comparison-v0.2.md)에 정리했습니다.

## 검증

제출 전 전체 backend·harness·Flutter 게이트와 Web release build를 실행합니다.

```sh
.venv/bin/python scripts/validate_harness.py
.venv/bin/python scripts/check_repository_safety.py
.venv/bin/python scripts/run_quality_gates.py
.venv/bin/python scripts/run_flutter_gates.py

cd frontend
flutter analyze
flutter test
flutter build web --release
```

하네스 검증에서 `Product readiness: blocked`가 표시되는 것은 오류가 아닙니다. 실제
임상 사용에 필요한 근거·문구·시나리오 승인이 완료되지 않았다는 안전 상태입니다.

## 실행 문제 해결

- `activation_manifest_missing`: 제품 API가 의도대로 차단된 상태입니다. 합성 데모는
  `CAREON_ABLATION_DEMO_ENABLED=true`로 실행했는지 확인합니다.
- Vector DB가 비어 있음: 먼저 `build_ablation_rag.py`를 실행하고 backend의 database,
  index ID, version, provider가 preflight 결과와 같은지 확인합니다.
- Ollama 연결 실패: Ollama 앱 또는 `ollama serve`를 실행하고 `ollama list`에서
  `qwen3.5:4b`를 확인합니다.
- 이전 화면이 계속 보임: backend와 Flutter를 다시 실행한 뒤 `새 대화 시작`을
  선택합니다. 복원된 합성 세션이 필요 없으면 브라우저 site data를 지웁니다.
- 공개 모드에서 `no_evidence`: 공개 근거가 선택된 발열 Rule locator를 포함하지 않아
  발생하는 정상 결과입니다. 고정 행동과 보고서가 유지되는지 확인합니다.
- 환자 설명이 보이지 않음: 현재 카탈로그가 `draft`이므로 정상입니다. 승인 상태를
  구현 편의를 위해 바꾸지 마세요.

## 면책

이 저장소의 결과물은 연구·교육·공모전용 프로토타입입니다. 실제 의료적 판단, 진단, 치료 또는 응급상황 대응을 대신하지 않습니다.
