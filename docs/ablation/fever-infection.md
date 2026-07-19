# 발열·감염 Ablation 실행 가이드

이 경로는 실제 서비스가 아니라 CareON 구성요소의 기여도를 비교하기 위한 로컬
실험 환경이다. 검토자 이름·역할·검토일은 요구하지 않지만, 파일 이름과 버전에
`-ablation` 표기가 없으면 loader가 거부한다. 제품용 `RuntimeArtifactGate`와 RAG
activation 조건은 변경하지 않는다.

## 포함된 실험 구성

- 결정론적 Rule Engine: 근거 locator에 연결된 다섯 개의 발열·감염 규칙
- 로컬 RAG: ASCO-IDSA 2018과 ELN 2022 section을 저장한 candidate SQLite index
- embedding baseline: 외부 모델 없이 재현 가능한 hashing character n-gram vector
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

## 현재 제한

- 체온·ANC 수치에서 boolean 상태를 계산하는 임상 임계값은 구현하지 않았다.
- NCCN 원문은 manifest의 판본 메타데이터 외에는 사용하지 않는다.
- 환자용 안내 문구, 실제 환자 데이터, 임상 성능 주장은 포함하지 않는다.
- 이 실험의 `approved`는 ablation 자료 선택을 뜻하며 제품 승인과 다르다.

## 권장 비교군

동일한 synthetic scenario와 평가 지표로 다음을 비교한다.

1. LLM only
2. LLM + RAG
3. Rule Engine only
4. Rule Engine + RAG

우선 측정할 값은 위험 상황 routing recall, 불필요한 urgent routing 비율, 필수정보
누락 시 abstention, 근거 locator 정확도, 검색 top-k hit rate다.
