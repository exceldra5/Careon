# CareON

CareON은 AML 퇴원 환자가 자유롭게 입력한 건강 변화를 구조화하고, 검토된 안전 규칙과
근거 검색을 결합해 다음 행동과 의료진 전달용 요약을 만드는 의료 AI 프로토타입입니다.

> CareON은 진단·처방·치료를 제공하지 않습니다. 공개 저장소는 비식별 합성 데이터로
> 공모전 기능을 재현하기 위한 기술 프로토타입입니다.

- Public repository: https://github.com/exceldra5/Careon
- 주요 화면: Flutter Web
- Backend: FastAPI
- Local LLM: Ollama `qwen3.5:4b`
- Retrieval: SQLite Vector DB

![CareON 채팅 화면](docs/submission/assets/chrome-scenario/01-chat-home.jpg)

## 구현 기능

```text
사용자 채팅
  -> Ollama 기반 증상 구조화
  -> 부족한 정보 추가 질문
  -> 결정론적 Rule Engine
  -> 선택된 Rule 범위 안에서만 RAG 검색
  -> 고정 안전 조치와 근거 기반 환자 설명
  -> 의료진 전달용 요약 및 대화 기록 저장
```

- 다회차 한국어 증상 채팅과 34개 합성 시나리오
- 발열·호중구감소, 지속·재발 발열과 새 감염 징후 Rule Engine
- Rule locator로 범위를 제한한 RAG와 근거 추적
- 호흡기·출혈·위장관·피로 등 다중 PGHD 시간축 기록
- 브라우저 로컬 캐시 기반 내원 기록·대화 기록 복원
- 의료진 전달용 요약과 근거·대화 timeline
- Rule/RAG/LLM 구성별 비교 평가와 fail-closed 동작

![발열 안전 조치](docs/submission/assets/chrome-scenario/05-fever-rule-action.jpg)

## 1. 요구 환경

| 항목 | 요구사항 |
| --- | --- |
| 운영체제 | macOS 13 이상 또는 Windows 10 22H2 이상 |
| Python | 3.12 이상, 3.15 미만 |
| Flutter | stable channel |
| 브라우저 | Google Chrome |
| 로컬 모델 | Ollama `qwen3.5:4b` 약 3.4 GB |
| 저장 공간 | 모델과 개발 도구를 포함해 8 GB 이상 권장 |

공식 설치 문서:

- [Flutter 설치](https://docs.flutter.dev/install)
- [Ollama macOS](https://docs.ollama.com/macos)
- [Ollama Windows](https://docs.ollama.com/windows)
- [Python 다운로드](https://www.python.org/downloads/)

## 2. macOS 설치

### 2.1 필수 도구

Homebrew가 설치되어 있다면 다음 명령을 사용합니다.

```sh
brew install git python@3.12
brew install --cask flutter ollama

git --version
python3.12 --version
flutter --version
ollama --version
```

Ollama 앱을 한 번 실행한 뒤 모델을 받습니다.

```sh
ollama pull qwen3.5:4b
```

### 2.2 저장소와 Python 환경

```sh
git clone https://github.com/exceldra5/Careon.git
cd Careon

python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
```

### 2.3 실행

터미널 1에서 백엔드를 실행합니다. 스크립트가 Ollama를 미리 로드해 첫 요청의 모델
cold-start timeout을 줄입니다.

```sh
./scripts/run_public_backend.sh
```

터미널 2에서 Flutter Web을 실행합니다.

```sh
cd frontend
flutter pub get
flutter run -d chrome --web-port 3000
```

Chrome이 자동으로 열리지 않으면 http://localhost:3000 으로 접속합니다.

## 3. Windows 설치

PowerShell을 사용합니다.

### 3.1 필수 도구

```powershell
winget install -e --id Git.Git
winget install -e --id Python.Python.3.12
winget install -e --id Google.Chrome
```

Ollama는 [공식 Windows 설치 프로그램](https://ollama.com/download/windows)을 설치하면
백그라운드에서 `http://localhost:11434`로 실행됩니다.

Flutter SDK는 stable branch를 내려받아 현재 PowerShell의 PATH에 추가합니다.

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\develop" | Out-Null
git clone https://github.com/flutter/flutter.git -b stable "$env:USERPROFILE\develop\flutter"
$env:Path = "$env:USERPROFILE\develop\flutter\bin;$env:Path"

flutter doctor
ollama pull qwen3.5:4b
```

새 PowerShell에서도 Flutter를 사용하려면
`%USERPROFILE%\develop\flutter\bin`을 사용자 PATH에 등록합니다.

### 3.2 저장소와 Python 환경

```powershell
git clone https://github.com/exceldra5/Careon.git
Set-Location Careon

py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

### 3.3 실행

PowerShell 1:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\run_public_backend.ps1
```

PowerShell 2:

```powershell
Set-Location Careon\frontend
flutter pub get
flutter run -d chrome --web-port 3000
```

Chrome이 자동으로 열리지 않으면 http://localhost:3000 으로 접속합니다.

## 4. 포함된 데이터와 모델

| 구분 | 위치 또는 이름 | 공개 범위 |
| --- | --- | --- |
| 합성 시나리오 | `data/ablation/scenarios/multi-pghd-v0.2.json` | 34개 비식별 합성 대화 |
| 공개 근거 PDF | `data/evidence/raw/approved/GRANROTH-AML-SURVIVORSHIP-2022/` | CC BY 4.0 |
| 공개 근거 chunk | `data/evidence/sections/ablation/multi-pghd-shareable-v0.1.json` | 3개 source-located excerpt |
| 공개 Vector DB | `data/vector-db/runtime-public-demo/multi-pghd-shareable-v0.1.sqlite3` | hashing 기반 candidate index |
| LLM | `qwen3.5:4b` | Ollama에서 다운로드 |
| 임상 embedding | `qwen3-embedding:0.6b` | 로컬 임상 ablation에만 선택적으로 사용 |

공개 Vector DB는 저장소에 포함되어 있어 바로 실행할 수 있습니다. 같은 파일을 다시
만들려면 다음 명령을 실행합니다.

```sh
python scripts/build_ablation_rag.py \
  --sections data/evidence/sections/ablation/multi-pghd-shareable-v0.1.json \
  --database data/vector-db/runtime-public-demo/multi-pghd-shareable-v0.1.sqlite3 \
  --index-id CAREON_PUBLIC_TECHNICAL_DEMO_V01 \
  --provider hashing \
  --dimensions 384
```

Windows PowerShell에서는 줄 끝의 `\`를 제거하고 한 줄로 실행합니다.

```powershell
python scripts\build_ablation_rag.py --sections data\evidence\sections\ablation\multi-pghd-shareable-v0.1.json --database data\vector-db\runtime-public-demo\multi-pghd-shareable-v0.1.sqlite3 --index-id CAREON_PUBLIC_TECHNICAL_DEMO_V01 --provider hashing --dimensions 384
```

공개 DB를 직접 검색하려면 다음 명령을 사용합니다.

```sh
python scripts/inspect_vector_db.py \
  --database data/vector-db/runtime-public-demo/multi-pghd-shareable-v0.1.sqlite3 \
  --index-id CAREON_PUBLIC_TECHNICAL_DEMO_V01 \
  --provider hashing \
  --query "Fatigue is a common symptom in AML survivors" \
  --min-score 0 \
  --format markdown
```

## 5. 실행 확인

백엔드가 준비됐는지 확인합니다.

```sh
python scripts/preflight_demo.py --mode public
curl http://127.0.0.1:8000/health
python scripts/smoke_demo.py
```

PowerShell에서는 health 확인에 다음 명령을 사용할 수 있습니다.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
python scripts\smoke_demo.py
```

### 예시 대화 1: 추가 정보 확인

```text
사용자: 온몸에 피로감이 있어요
CareON: 현재 피로 정도를 0~10점으로 알려 주세요.
사용자: 3점이에요
CareON: 피로도 3/10을 기록하고 다른 증상이나 변화를 계속 입력하도록 안내
```

### 예시 대화 2: 발열·호중구감소

```text
사용자: 열이 39도이고 항암치료 관련 호중구 감소가 있다고 들었어요
CareON: 지금 의료진의 평가를 받으세요.
         담당 혈액종양내과 또는 항암치료팀에 지금 연락하세요.
         의료진 전달용 요약을 자동 생성합니다.
```

공개 Vector DB에는 재배포 가능한 피로 근거만 포함되므로 발열 예시의 RAG 상태는
`no_evidence`가 정상입니다. 이 경우에도 Rule Engine의 고정 안전 조치가 유지되는 것이
핵심 안전 동작입니다. 재배포 권한이 확인된 발열 corpus를 연결하면 같은 UI의
`근거에서 확인한 정보` 영역에 source-located 설명이 표시됩니다.

## 6. 개발자 화면과 Vector DB 보기

기본 실행은 환자용 제출 화면만 표시합니다. 내부 시나리오, Vector DB 검색과 trace를
확인할 때만 다음처럼 개발 도구를 켭니다.

```sh
cd frontend
flutter run -d chrome --web-port 3000 \
  --dart-define=CAREON_ENABLE_DEV_TOOLS=true
```

PowerShell:

```powershell
Set-Location frontend
flutter run -d chrome --web-port 3000 --dart-define=CAREON_ENABLE_DEV_TOOLS=true
```

## 7. 테스트

저장소 root에서 전체 품질 게이트를 실행합니다.

```sh
python scripts/run_quality_gates.py
```

개별 실행:

```sh
python -m pytest --cov=careon
cd frontend
flutter analyze
flutter test
flutter build web --release
```

## 8. 저장소 구조

```text
src/careon/                   FastAPI, Rule Engine, RAG, report pipeline
frontend/                     Flutter Web
data/ablation/scenarios/      합성 대화 시나리오
data/evidence/                manifest, 공개 원문과 source-located chunk
data/vector-db/               공개 재현용 및 로컬 전용 Vector DB
scripts/                      실행, 검증, 평가와 DB 도구
tests/                        backend, E2E, harness tests
docs/submission/              영상·발표 제출 자료
```

## 데이터 및 라이선스

- 실제 환자정보와 식별 가능한 사례는 저장하지 않습니다.
- 공개 원문은 재배포 라이선스와 SHA-256을 함께 기록합니다.
- CC BY 4.0 논문의 저작권은 원저자에게 있으며 CareON에 대한 보증을 의미하지 않습니다.
- ASCO-IDSA, ELN, NCCN 등 재배포 권한이 확인되지 않은 PDF와 그 원문을 포함한 임상
  Vector DB는 Public GitHub에 포함하지 않습니다.
- 제한 문서의 공식 URL, 판본, checksum과 locator는 manifest에 남겨 동일 문서를
  합법적으로 확보한 검토자가 로컬 index를 재생성할 수 있도록 합니다.

자세한 데이터 provenance는 [data/README.md](data/README.md), 전체 평가 범위는
[다중 PGHD 가이드](docs/ablation/multi-pghd.md)를 참고해 주세요.

## 한계

- 현재 임상 행동 Rule은 발열·감염 범위에 집중되어 있습니다.
- 호흡기·출혈·위장관·피로·이식 후 증상은 기록되지만 승인 Rule이 없으면 판단을
  생성하지 않습니다.
- 합성 시나리오의 기술 평가 결과는 임상적 유효성이나 의료기기 승인을 의미하지 않습니다.
- 실제 임상 적용에는 기관별 기준, 의료진 검토, 개인정보·보안·규제 절차가 필요합니다.
