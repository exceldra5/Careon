# CareON 사전 임상 기술 구현 상태

## 현재 결론

의료 승인 자료 없이 구현 가능한 기술 기반은 로컬에서 완성했습니다. 하네스 구조,
backend, Rule Engine, 감사 저장, fake-first LLM, candidate/active RAG, 근거자료
Workbench, 세션 API, Flutter Web, 평가 실행기와 E2E fixture가 포함됩니다.

다만 현재 상태는 제품 또는 임상 준비 완료가 아닙니다. 다음 세 자료가 의료 담당자의
검토와 승인을 받기 전까지 runtime과 Phase 3는 `configuration_blocked` / `blocked`를
유지합니다.

- 승인된 evidence manifest
- 승인된 clinical rules와 고정 message catalog
- 의학적으로 승인된 synthetic Golden scenarios

## 실행

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python scripts/run_quality_gates.py
```

Flutter release build는 다음과 같이 별도 확인합니다.

```sh
cd frontend
flutter build web --release
```

## 경계

- 테스트의 `approved` 표시는 임시 synthetic fixture 안에서만 사용됩니다.
- 테스트 fixture는 의료 승인이나 실제 active corpus가 아닙니다.
- 실제 임상 threshold, 단위, 행동 기준과 고정 안내문은 구현하지 않았습니다.
- `technical_pass`는 구조와 코드 동작만 의미하며 clinical validation이 아닙니다.

## 2026-07-19 로컬 검증 결과

- Backend·하네스·E2E: 92 tests passed
- Backend branch coverage: 91.32%
- Flutter: 5 tests passed, analyze pass
- Flutter Web release build: pass
- Product Phase 3 readiness: blocked
