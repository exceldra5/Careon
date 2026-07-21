# CareON 공유 데이터

이 디렉터리는 CareON의 승인된 공식 근거자료, 추출 결과, RAG 검색 산출물과 Vector DB를 collaborator 간에 공유하는 Git 추적 영역입니다.

> 이 저장소는 public입니다. 실제 환자정보, 식별 가능한 사례, 비밀번호·API 키, public 재배포 권한이 확인되지 않은 원문이나 파생 데이터는 추가하지 않습니다.

## 디렉터리 구조

```text
data/
  input-specs/
    candidates/        의료 승인·근거 연결 전 임상 입력 명세 후보
  evidence/
    manifest/          문서 ID, 판본, 출처, 라이선스와 승인 상태
    pending-permission/ 재배포 권한 확인 전 로컬 분류 영역(commit 금지)
    raw/               재배포가 허용된 공식 원문
    extracted/         원문에서 추출한 텍스트·표·OCR 결과
    chunks/            RAG 검색 단위와 원문 위치 정보
  vector-db/           승인 corpus로 생성한 검색 인덱스
  retrieval-preview/   의학 검토용 질문별 검색 결과
  ablation/
    scenarios/         Flutter와 평가기가 공유하는 versioned 합성 대화 원본
    results/           모델·index·snapshot이 기록된 구성별 비교 결과
    cases/             초기 Rule/RAG 단위 비교 case
```

빈 디렉터리는 Git에 기록되지 않습니다. 자료를 처음 등록할 때 위 구조에 맞춰 폴더를 만듭니다.

`input-specs/candidates/`의 파일은 화면·API·Rule Engine 입력 항목을 논의하기 위한
초안입니다. 근거 문서의 정확한 위치와 의료 담당자의 승인 기록이 연결되기 전에는
active 입력 계약이나 임상 규칙으로 사용하지 않습니다.

`evidence/pending-permission/`은 새 원문을 문서별로 식별하고 checksum을 확인하기
위한 임시 분류 영역입니다. 이 영역의 원문은 public 재배포 권한이 확인되지 않은
상태이므로 commit하지 않습니다. 권한이 확인되면 evidence workbench로 manifest를
등록하고 `raw/candidates/<document-id>/`로 옮깁니다. 권한을 확인할 수 없으면 원문은
저장소 밖의 승인된 공유 수단으로 이동하고 Git에는 공식 URL과 차단 사유만 남깁니다.

## 모든 자료에 필요한 추적 정보

- `document_id`
- 공식 제목과 발행기관
- 판본 또는 발행일
- 공식 출처 URL
- 적용 환자군과 포함·제외 범위
- public 재배포 가능 여부와 확인 근거
- 원본 파일 checksum
- 등록자, 의학 검토자, 등록·승인 날짜
- `draft`, `approved`, `blocked`, `retired` 상태

공식 웹사이트에서 무료로 열람할 수 있다는 사실만으로 public GitHub 재배포가 허용되는 것은 아닙니다. 라이선스나 이용 조건을 확인할 수 없으면 원문과 원문을 복원할 수 있는 파생 데이터는 `blocked`로 두고 commit하지 않습니다. 대신 manifest에 공식 URL과 보류 이유를 기록합니다.

## 추출값과 chunk에 추가할 정보

- 사용한 원문 `document_id`와 checksum
- 추출 도구와 버전
- 장·절·페이지 또는 원문 위치
- 추출·chunk 생성 설정과 버전
- 생성 날짜
- 원문과 대조한 검토 상태

추출 오류가 수정되면 기존 파일을 조용히 덮어쓰지 않고 변경 이유를 commit과 Pull Request에 기록합니다.

## Vector DB에 추가할 정보

- index ID와 버전
- 사용한 corpus·manifest 버전
- embedding 모델과 버전
- chunk 설정 버전
- 검색 필터와 거리·순위 설정
- 생성 도구와 명령
- 생성 날짜와 index checksum
- candidate 또는 active 상태
- 연결된 검색 검토 결과와 승인 기록

Vector DB는 승인 근거 자체가 아니라 재생성 가능한 검색 산출물입니다. 원문·manifest·설정과 함께 추적되어야 합니다.

`vector-db/local-ablation/`은 재배포가 허용되지 않은 로컬 section text를 포함할 수
있으므로 Git에서 제외합니다. 이 경로의 index는 제품용 active index가 아니며,
`docs/ablation/multi-pghd.md`의 ablation 명령으로만 재생성합니다. 현재 기본 index는
`CAREON_MULTI_PGHD_V01_ABLATION`, 버전은 `multi-pghd-v0.2-ablation`입니다.

`vector-db/runtime-public-demo/`는 CC BY 4.0 공개 근거 chunk만 사용한 hashing 기반
candidate index입니다. SQLite 파일, source section과 재생성 명령을 함께 추적하므로
원문 재배포 제한 자료 없이도 심사위원이 검색 파이프라인을 재현할 수 있습니다.

`ablation/scenarios/multi-pghd-v0.2.json`은 완전한 합성 프로파일과 34개 대화의 단일
원본입니다. 실제 환자 사례를 변형해 추가하지 않습니다. `ablation/results/`에는
시나리오별 expected/actual 값, 모델·Rule·manifest·index 버전과 checksum이 포함된
기술 평가 결과만 저장하며 이를 임상 승인 자료로 해석하지 않습니다.

## 대용량 파일

GitHub는 일반 Git에서 50 MiB를 넘는 파일에 경고하고 100 MiB를 넘는 파일을 차단합니다. 파일을 commit하기 전에 크기를 확인하고, 큰 PDF나 Vector DB는 개발 담당자가 Git LFS 또는 GitHub Release 같은 공유 방식을 정합니다.

Git LFS를 사용하기로 했다면 모든 collaborator가 먼저 설치하고, 파일을 추가하기 전에 추적 패턴을 `.gitattributes`에 합의하여 기록합니다. Mac 설치 예시는 다음과 같습니다.

```sh
brew install git-lfs
git lfs install
```

설치와 추적 방식은 [GitHub의 Git LFS 설치 안내](https://docs.github.com/en/repositories/working-with-files/managing-large-files/installing-git-large-file-storage)를 따릅니다.

## 자료 추가 branch 예시

```text
data/add-aml-guideline-v1
data/update-extracted-text-v2
data/rebuild-vector-index-v3
```

자료는 `main`에서 직접 추가하지 않습니다. 별도 branch에서 파일과 추적 정보를 함께 commit하고, Pull Request에서 재배포 권한·환자정보 부재·판본·checksum·재현 설정을 확인한 뒤 merge합니다.

## Candidate 등록 도구

개발 환경을 활성화한 뒤 다음 도구로 원문과 메타데이터를 검토 후보로 등록할
수 있습니다. 이 명령은 승인이나 active 전환을 수행하지 않습니다.

```sh
python scripts/evidence_workbench.py \
  --file "/원문/파일/경로" \
  --document-id "DOCUMENT_ID" \
  --title "공식 문서 제목" \
  --publisher "발행기관" \
  --version "판본" \
  --published-at "YYYY-MM-DD" \
  --source-url "https://공식-출처" \
  --registered-by "등록자" \
  --storage-permission metadata_only
```

`metadata_only`가 안전한 기본값입니다. 이 경우 원문이나 추출 텍스트를 `data/`에
복사하지 않고 checksum과 공식 메타데이터만 기록합니다. public 재배포 및 파생
데이터 공유 권한을 확인한 경우에만 `repository_allowed`를 사용합니다. UTF-8
`.txt`·`.md` 파일은 candidate paragraph와 chunk 검토표가 함께 생성되며, 그 외
파일은 원문만 candidate로 복사되고 추출 상태가 `manual_required`로 남습니다.
