# CareON Phase 1 Evidence Manifest Review

## Review Metadata

- Phase: `1 - evidence gate`
- Artifact: `data/evidence/manifest/ablation/fever-infection-v0.1.json`
- Artifact version: `fever-infection-v0.1-ablation`
- Status: `blocked`
- Ablation status: `pass`
- Reviewer metadata: ablation 실험에서는 의도적으로 생략

## Scope Decision

- 세 문서는 의학 전공자가 CareON ablation에 사용할 근거자료로 선정한 자료다.
- 이 판정은 제품 출시 승인이나 임상 검증이 아니라 Rule/RAG 구성별 성능 비교에만
  적용한다.
- reviewer 이름·역할·검토일이 없어도 ablation loader는 사용할 수 있다.
- 기존 `RuntimeArtifactGate`는 reviewer와 검토일이 없으면 계속
  `configuration_blocked`를 반환한다.

## Checks

| Check | Passed | Evidence |
| --- | --- | --- |
| 세 문서의 공식 메타데이터와 SHA-256이 기록되었다 | `yes` | ablation manifest |
| ASCO-IDSA와 ELN의 발열·감염 locator가 원문 페이지와 대조되었다 | `yes` | manifest `source_locations` |
| ASCO-IDSA와 ELN은 로컬 ablation 텍스트 처리 대상으로 제한되었다 | `yes` | `storage_permission: local_only` |
| NCCN 원문은 Rule/RAG 내용 처리에서 제외되었다 | `yes` | `storage_permission: metadata_only`와 cover/TOC locator만 등록 |
| 원문·추출 chunk·Vector DB가 public Git에 포함되지 않는다 | `yes` | `.gitignore`의 pending-permission 및 local-ablation 경로 |
| reviewer 이름·역할·검토일 없이 제품 runtime을 활성화할 수 있다 | `no` | 기존 제품용 activation gate 유지 |

## Permission Boundary

- Git에는 문서 메타데이터, checksum, locator와 재현 명령만 기록한다.
- ASCO-IDSA·ELN의 텍스트 chunk와 이를 포함한 SQLite Vector DB는 로컬에서만
  생성하고 공유 저장소에는 올리지 않는다.
- NCCN은 판본 식별용 메타데이터로만 남기고 Rule Set, chunk, embedding 또는
  Vector DB 입력에 사용하지 않는다.

## Product Blockers

- 실제 서비스 활성화에는 저장소 계약에 맞는 정식 approval metadata가 필요하다.
- 제품용 고정 안내 문구와 Golden scenarios는 별도 의료 검토가 필요하다.
- public corpus 또는 Vector DB 공유에는 문서별 재배포·파생 데이터 허용 근거가
  필요하다.

## Ablation Result

- ablation manifest와 로컬 section 8개로 candidate SQLite Vector DB를 생성했다.
- 영문 hashing suite와 한국어 다국어 suite가 같은 문서 ID·locator 기대값을 사용한다.
- 한국어 suite의 locator 검색은 `qwen3-embedding:0.6b`에서 `3/3` technical pass였고,
  lexical hashing의 `0/3` 기준선과 비교 가능하게 결과 JSON을 보존했다.
- 검색 결과는 locator·문서 판본·checksum을 유지한 채 구성별 평가에만 사용한다.
