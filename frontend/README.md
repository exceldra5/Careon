# CareON Flutter Web Shell

CareON backend의 상태를 재해석하지 않고 표시하는 합성 데이터 전용 Web 화면입니다.

```sh
flutter pub get
flutter analyze
flutter test
flutter run -d chrome --web-port 3000
```

기본 API 주소는 `http://127.0.0.1:8000`입니다. 다른 주소는 다음처럼 지정합니다.

```sh
flutter run -d chrome --web-port 3000 \
  --dart-define=CAREON_API_BASE_URL=http://127.0.0.1:8000
```

승인된 runtime artifact가 없을 때 `configuration_blocked` 화면이 보이는 것이
정상입니다. 이 화면은 backend가 금지한 행동 안내, 고정 문구, 생성 설명과 근거를
표시하지 않습니다.
