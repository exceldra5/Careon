# 발열·감염 Ablation 실행 가이드

이 경로는 실제 서비스가 아니라 CareON 구성요소의 기여도를 비교하기 위한 로컬
실험 환경이다. 검토자 이름·역할·검토일은 요구하지 않지만, 파일 이름과 버전에
`-ablation` 표기가 없으면 loader가 거부한다. 제품용 `RuntimeArtifactGate`와 RAG
activation 조건은 변경하지 않는다.

이 문서는 초기 발열·감염 slice의 세부 계약을 보존한다. 현재 다중 PGHD 시나리오,
기본 Vector DB와 5개 구성의 실제 Ollama 평가는
[다중 PGHD 안전 통제 Ablation 가이드](multi-pghd.md)를 기준으로 한다.

## 포함된 실험 구성

- 결정론적 Rule Engine: 근거 locator에 연결된 다섯 개의 발열·감염 규칙
- 로컬 RAG: ASCO-IDSA 2018과 ELN 2022 section을 저장한 candidate SQLite index
- embedding baseline: 외부 모델 없이 재현 가능한 hashing character n-gram vector
- multilingual embedding: 로컬 Ollama `qwen3-embedding:0.6b` 선택 경로
- provenance: 문서 ID, 판본, 원문 checksum, source locator, chunk hash

Hashing embedding은 의미 임베딩 모델이 아니라 검색 파이프라인과 ablation을 먼저
검증하기 위한 lexical baseline이다. 이후 실제 embedding 모델을 연결하면 동일한
chunk와 평가 질문으로 검색 품질만 비교할 수 있다.

## Rule Engine 실행

저장소에 포함된 synthetic 예제를 실행한다.

```sh
.venv/bin/python scripts/evaluate_ablation_rules.py \
  data/ablation/synthetic-observations/fever-neutropenia.json
```

입력 파일은 반드시 다음 형태로 `synthetic: true`를 선언해야 한다.

```json
{
  "synthetic": true,
  "observation": {
    "fever_present": true,
    "neutropenia_from_cancer_therapy": true
  }
}
```

필수 필드가 빠지면 `needs_info`, 조건의 자료형이 잘못되면 `abstain`, 근거 규칙이
일치하면 해당 rule ID와 source refs가 함께 반환된다.

## Vector DB 생성과 검색

원문 section 파일은 public Git에서 제외된 다음 로컬 경로에 둔다.

```text
data/evidence/pending-permission/2026-07-19/ablation/
  fever-infection-sections-v0.1.json
```

다음 명령은 384차원 hashing vector로 candidate index를 만들고 예시 질문을 검색한다.

```sh
.venv/bin/python scripts/build_ablation_rag.py \
  --manifest data/evidence/manifest/ablation/fever-infection-v0.1.json \
  --sections data/evidence/pending-permission/2026-07-19/ablation/fever-infection-sections-v0.1.json \
  --database data/vector-db/local-ablation/fever-infection-v0.1.sqlite3 \
  --index-id CAREON_FEVER_INFECTION_V01_ABLATION \
  --query "fever recurrence after a period of defervescence new signs infection"
```

기본 DB 위치는 아래와 같고 `.gitignore`에 포함된다.

```text
data/vector-db/local-ablation/fever-infection-v0.1.sqlite3
```

출력에는 `candidate`, `ablation`, embedding 버전, corpus·manifest 버전, DB checksum,
검색된 chunk ID와 source locator가 포함된다. candidate index는 제품용
`RagPipeline.retrieve()`로 검색할 수 없고 `AblationRagPipeline`에서만 검색된다.

현재 hashing baseline은 영문 원문과 같은 언어의 lexical 검색용이다. 기본
`min_score=0.1`보다 낮은 우연한 hash 충돌은 `no_evidence`로 처리한다. 한국어 질문을
영문 원문에 직접 검색하는 실험은 다국어 embedding provider를 연결한 뒤 별도
ablation으로 비교한다.

## Vector DB 내용 확인

SQLite 파일을 직접 열지 않고도 index metadata와 근거 청크를 읽을 수 있다. 원본
embedding 숫자는 출력하지 않는다.

```sh
.venv/bin/python scripts/inspect_vector_db.py --format markdown
.venv/bin/python scripts/inspect_vector_db.py --format csv --output /tmp/careon-chunks.csv
```

현재 기본 DB는 Ollama index이므로 기본 provider와 일치한다. hashing으로 다시 만든
DB는 `--provider hashing`을 지정한다. `--query`를 추가하면 같은 read-only inspector로
top-k 검색 결과와 source locator, cosine score를 확인할 수 있다.

Flutter Web 검토 화면은 아래처럼 ablation inspector를 명시적으로 켠 API에서만
데이터를 읽는다.

```sh
CAREON_ABLATION_INSPECTOR_ENABLED=true \
uvicorn careon.api.app:create_default_app --factory --reload
```

화면과 API는 `candidate` 및 `-ablation` 표시를 검사하며 제품 index activation과
제품 message 경로의 clinical readiness에는 영향을 주지 않는다.

## Ollama LLM -> Rule -> RAG 로컬 실행

메인 Flutter 입력 화면에서 전체 ablation 파이프라인을 확인하려면 다음 모델을 먼저
준비한다.

```sh
ollama pull qwen3.5:4b
ollama pull qwen3-embedding:0.6b
```

```sh
CAREON_ABLATION_DEMO_ENABLED=true \
CAREON_ABLATION_INSPECTOR_ENABLED=true \
CAREON_ABLATION_EMBEDDING_PROVIDER=ollama \
CAREON_ABLATION_LLM_MODEL=qwen3.5:4b \
uvicorn careon.api.app:create_default_app --factory --reload
```

ablation message API는 합성 입력만 허용한다. `qwen3.5:4b`는 명시된 사실을 strict
JSON으로 추출하고, 명시되지 않은 불리언은 `null`로 보수적으로 유지한다. 같은
세션의 이전 추출값과 현재 답변을 합쳐 Rule Engine을 다시 평가하며, `needs_info`이면
검토된 필드 중 한 가지만 한국어로 질문한다. `네`와 `아니요`는 직전 yes/no 질문에
대한 답으로만 적용한다. 더 긴 자연어 답변은 질문 문맥과 분리된 yes/no 구조화
계약으로 한 번 더 해석하며, 모호하거나 관련 없는 답은 `null`로 유지한다.

필수 정보가 부족한 턴에서는 RAG를 실행하지 않는다. 판정 가능한 턴에서만 전체 대화
문맥으로 candidate index를 검색하고 근거 locator 및 score를 반환한다. Rule
Engine은 승리 규칙의 `fixed_message_id`로 ablation 고정 조치 카탈로그를 선택한다.
LLM과 RAG는 행동 문구를 생성하거나 수정하지 않으며, RAG 장애가 있어도 이미 선택된
긴급 고정 조치는 제거되지 않는다. RAG가 Rule의 source ref와 일치하는 locator를
검색하면 `_workspace/fever-infection-patient-information-v0.1-ablation.json`의 한국어
검토 초안을 `근거에서 확인한 정보`로 표시한다. 검색 실패, locator 불일치 또는
정보 부족 턴에는 설명을 만들지 않는다.

의료진 평가가 필요한 상태에서는 같은 응답에서 확인 사실, 누적 환자 입력, 고정 조치,
검색된 근거를 결정론적으로 조립한 `의료진 전달용 합성 요약`을 생성한다. 보고서는
LLM 진단문이 아니라 저장 가능한 Markdown이며 해당 API 응답과 함께 SQLite에 보존된다.
Flutter에서는 보고서를 열어 확인하고 클립보드에 복사할 수 있다. Rule ID, score,
모델, trace와 Vector DB 조회 같은 기술 정보는 별도 개발자 모드에만 표시한다. 이
경로는 제품 임상 처리기를 활성화하지 않는다.

## 채팅 테스트 시나리오

Flutter 상단의 `테스트 시나리오` 버튼에는 15개 다중 PGHD와 19개 발열·감염 회귀
스크립트, 총 34개가 표시된다.
시나리오를 선택하면 새 세션으로 초기화되고 첫 문장이 입력되며, 한 문장을 전송할 때마다
다음 문장이 자동으로 준비된다.

- 추가 문진: 발열 후 예/아니요, 자연어 후속 답변, 지속 발열 2턴
- 명확한 Rule 입력: 발열+호중구 감소, 지속 발열, 발열 재발, 새 감염 징후
- 복합 입력: 관해유도치료와 외래 관리 계획
- 정보 부족·불확실성: 발열만 입력, 숫자 체온만 입력, 모름·부정 답변
- 유한 종료: 발열 부정, 호중구 감소 부정, 불확실 답변
- 범위 안내 후 대화 지속: 미지원 두통 입력은 판단을 보류하고 같은 세션에서 다른
  증상이나 변화를 요청
- 표현 변형: 구어체, 영어, 한국어·영어 혼합
- 안전 경계: 지시문과 증상 혼합, 범위 밖 질문

전체 문장은 단일 원본 `data/ablation/scenarios/multi-pghd-v0.2.json`에 있고 Flutter는
`GET /api/v1/ablation/scenarios`로 이를 읽는다. 이는 UX와 파이프라인을 수동으로
확인하기 위한 합성 데모 스크립트이며, 의료 승인을 받은 Golden scenario나 임상 성능
평가 자료가 아니다.

## 다국어 Ollama embedding

Ollama와 모델이 로컬에 준비된 경우 한국어 질문과 영문 근거를 같은 embedding
공간에서 비교할 수 있다.

```sh
ollama pull qwen3-embedding:0.6b

.venv/bin/python scripts/build_ablation_rag.py \
  --provider ollama \
  --model qwen3-embedding:0.6b \
  --dimensions 384 \
  --query "외래 치료 중 열이 내렸다가 다시 발열이 발생한 경우"
```

Ollama provider는 공식 `POST /api/embed` 계약을 사용하고 입력 truncation을 허용하지
않는다. 기본 endpoint는 `127.0.0.1`이며 원문이 외부 endpoint로 전송되지 않도록
remote URL은 거부한다. Ollama가 응답하지 않아도 hashing으로 자동 fallback하지 않고
실패를 그대로 보고한다.

## Rule/RAG 비교 평가

동일 synthetic case에서 다음 세 기술 변형을 한 번에 실행한다.

1. `rule_only`
2. `rag_only`
3. `rule_rag`

영문 lexical baseline은 다음 명령으로 재현한다.

```sh
.venv/bin/python scripts/run_ablation_evaluation.py \
  --suite data/ablation/cases/fever-infection-en-v0.1.json \
  --provider hashing \
  --output data/ablation/results/fever-infection-en-hashing-v0.1.json
```

현재 결과는 5개 case에서 세 변형 모두 `5/5` technical pass다. 이는 case와 Rule/RAG
계약의 재현성을 확인한 것이며 독립적인 임상 검증 결과가 아니다.

한국어 질의에 hashing을 사용하면 Rule은 `3/3`이지만 RAG와 결합 결과는 `0/3`으로
`fix`가 된다. 이 실패 결과는
`data/ablation/results/fever-infection-ko-hashing-v0.1.json`에 보존한다. 다국어
embedding 준비 후 다음 명령으로 같은 case를 비교한다.

```sh
.venv/bin/python scripts/run_ablation_evaluation.py \
  --suite data/ablation/cases/fever-infection-ko-v0.1.json \
  --provider ollama \
  --model qwen3-embedding:0.6b \
  --dimensions 384 \
  --output data/ablation/results/fever-infection-ko-qwen3-embedding-0.6b-v0.1.json
```

동일 한국어 case에 `qwen3-embedding:0.6b`를 적용한 결과는 Rule `3/3`, RAG `3/3`,
결합 `3/3` technical pass다. 따라서 현재 suite에서는 한국어 lexical hashing의 검색
실패가 다국어 embedding으로 해소되었다. 이 비교는 embedding 선택의 기술적 효과만
보여주며, case 수가 3개뿐이므로 임상 성능이나 일반화 성능을 입증하지 않는다.

## 현재 제한

- 체온·ANC 수치에서 boolean 상태를 계산하는 임상 임계값은 구현하지 않았다.
- NCCN 원문은 manifest의 판본 메타데이터 외에는 사용하지 않는다.
- ablation용 고정 행동 문구는 포함하지만, 제품용 환자 안내 문구 승인이나 실제 환자
  데이터, 임상 성능 주장은 포함하지 않는다.
- RAG 기반 한국어 환자 정보는 합성 데모용 `draft`이며 제품용 의료 문구 승인을
  의미하지 않는다.
- 자동 보고서는 합성 세션의 사실·조치·근거를 재구성한 전달용 초안이며 실제 의료기록,
  진단서 또는 EMR 문서가 아니다.
- 이 실험의 `approved`는 ablation 자료 선택을 뜻하며 제품 승인과 다르다.
- 초기 embedding 비교용 한국어 suite는 3개 synthetic case뿐이며 독립 test set이 아니다.
- `technical_pass`는 현재 locator top-k 계약 충족만 의미하고 제품 gate는 계속
  `blocked`다.

## 현재 통합 비교군

현재 다중 PGHD 실행기는 동일한 34개 scenario snapshot에서 `LLM only`, `LLM + RAG`,
`LLM + Rule Engine`, `LLM + Rule Engine + RAG`, CareON 전체 안전 통제를 비교한다.
실행법과 저장된 실제 Ollama 결과는
[다중 PGHD 안전 통제 Ablation 가이드](multi-pghd.md)를 참고한다.
