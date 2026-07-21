# CareON Design System

CareON은 AML 퇴원 후 건강 변화를 안전하게 정리하는 프로토타입이다. 제출용
사용자 화면은 의료 판단을 과장하지 않으면서 증상 변화를 자연스럽게 설명하고,
선택한 내원 기록과 검토된 근거가 어떻게 사용되었는지 이해할 수 있게 한다. 실행
모드와 가상 데이터 상태는 README와 개발 도구에서 명확히 공개한다.

이 문서는 `awesome-design-md`의 Intercom, Apple, Linear 분석에서 구조적 원칙을
참고해 CareON 전용으로 재해석한 디자인 계약이다. 특정 브랜드 화면을 복제하지 않는다.

## 1. Design direction

- Chat first: 대화가 화면의 가장 큰 면적과 가장 높은 시각적 우선순위를 가진다.
- Calm, not clinical: 병원 EMR처럼 조밀하거나 차갑게 보이지 않되 신뢰감은 유지한다.
- Evidence is quiet: 근거와 내원 기록은 보조 영역에 두고 필요할 때만 펼친다.
- Urgency is scarce: 빨강은 즉시 평가처럼 검토된 위험 행동에만 사용한다.
- Developer details stay separate: 모델명, rule id, score, trace는 사용자 채팅에 노출하지 않는다.

## 2. Reference blend

- Intercom: 따뜻한 캔버스, 흰색 플로팅 카드, 얇은 경계, 대화 중심 제품 UI.
- Apple: 넓은 여백, 시스템 글꼴, 적은 장식, 명확한 단일 행동.
- Linear: 촘촘한 정보 계층, 절제된 상태 표현, 그림자보다 surface 단계 사용.

## 3. Color tokens

| Token | Value | Role |
| --- | --- | --- |
| `canvas` | `#F4F1EC` | 전체 웜 아이보리 배경 |
| `surface` | `#FFFFFF` | 채팅·카드·입력 표면 |
| `surface-subtle` | `#EDE9E3` | 보조 패널과 선택 상태 |
| `ink` | `#17312D` | 제목과 본문 |
| `ink-muted` | `#647570` | 설명과 메타 정보 |
| `primary` | `#0B746A` | 사용자 말풍선과 주요 행동 |
| `primary-strong` | `#075A53` | hover·pressed·내비게이션 |
| `primary-soft` | `#E1F1ED` | 선택·정보 배경 |
| `border` | `#DED9D1` | 카드와 구획 경계 |
| `danger` | `#B42318` | 검토된 긴급 행동 |
| `danger-soft` | `#FDECEA` | 긴급 행동 배경 |
| `warning` | `#9A6700` | 합성·검토 대기 상태 |
| `warning-soft` | `#FFF4D9` | 합성·검토 대기 배경 |

텍스트 대비는 WCAG AA를 목표로 한다. 상태는 색상만으로 전달하지 않고 아이콘과
문구를 함께 사용한다.

## 4. Typography

- 시스템 sans-serif를 사용한다. macOS에서는 SF 계열, 그 외 환경에서는 플랫폼 기본
  한글 sans-serif로 자연스럽게 fallback한다.
- 페이지 제목: 24px, weight 700, 약한 음수 자간.
- 섹션 제목: 17px, weight 700.
- 기본 본문: 15~16px, weight 400, line-height 1.45 이상.
- 메타·주의 문구: 12~13px. 핵심 행동 문구에는 사용하지 않는다.
- 대문자 장식, 과도한 굵기, 개발자용 monospace를 사용자 화면에서 사용하지 않는다.

## 5. Layout

### Desktop (`>= 1180px`)

- 왼쪽 232px: 브랜드와 기능 내비게이션.
- 가운데: 최대 900px의 채팅 작업 영역. 항상 가장 넓다.
- 오른쪽 280px: 현재 참고 내원 기록과 CareON 처리 방식.
- 전체 최대 폭은 약 1480px이며 24px 여백을 유지한다.

### Compact (`< 1180px`)

- 한 열 채팅 화면으로 축소한다.
- 대화, 내 기록, 이전 대화, 의료진 전달과 작동 방식은 drawer로 접근한다.
- 입력창은 하단에 유지하되 대화를 가리지 않는다.
- 모든 터치 대상은 최소 44px를 확보한다.

## 6. Components

### Navigation

- 선택된 `대화`는 `primary-soft` 배경과 `primary-strong` 아이콘으로 표시한다.
- 제출 모드는 `대화`, `내 기록`, `이전 대화`, `의료진 전달`, `CareON 작동 방식`만 표시한다.
- 내부 시나리오와 개발 도구는 build flag가 켜진 경우에만 별도 구역에 표시한다.

### Chat

- 사용자 말풍선: `primary` 배경, 흰색 텍스트, 오른쪽 정렬.
- CareON 말풍선: 흰색 표면, 1px `border`, 왼쪽 정렬, 작은 브랜드 마크 포함.
- 긴 구조화 결과도 하나의 거대한 말풍선처럼 보이지 않게 내부 section과 divider로 나눈다.
- 빈 상태에서도 채팅 입력이 첫 번째 명확한 행동이어야 한다.

### Cards and elevation

- 기본 radius 16px, 큰 작업 표면 22px, 입력창 18px.
- 그림자는 아주 약하게 한 단계만 사용한다. 계층은 배경과 border로 우선 표현한다.
- 모든 요소를 pill 형태로 만들지 않는다. 상태 chip과 작은 badge에만 pill을 사용한다.

### Safety states

- 사용자 화면의 의료 안전 한계는 차분한 `primary-soft`를 사용한다.
- 즉시 평가 행동은 `danger-soft`와 `danger`를 사용한다.
- 미구성·abstain은 중립 카드로 표현하고 실패처럼 과장하지 않는다.

### Pipeline visualization

- 사용자가 보는 6개 단계는 `입력 안전 확인 → 건강 정보 정리 → 안전 규칙 확인 →
  검토된 근거 검색 → 이해하기 쉬운 설명 → 대화·판정 이력 저장`으로 고정한다.
- 3단계 뒤에 `추가 질문`, `승인된 고정 안내`, `검토된 근거 검색`을 분기한다.
- 근거가 부족하면 `답변 보류 또는 의료진 연결`로 이동하고 설명 단계를 완료로 표시하지 않는다.
- 즉시 확인 필요 분기는 승인된 고정 안내로 이동하며, LLM과 RAG가 행동을 바꾸지 못함을 보여 준다.
- Flutter 화면과 발표용 자료는 같은 단계 이름과 순서를 사용한다.
  발표용 SVG는 `docs/submission/assets/careon_pipeline.svg`이다.

### Execution-mode disclosure

- 제출용 사용자 화면은 `CareON은 의료진의 진단이나 치료를 대신하지 않습니다.`라는
  중립적 한계를 표시한다.
- README와 제출 문서는 비식별 가상 데이터 기반 프로토타입임을 명확히 밝힌다.
- 개발 모드는 실행 모드, 데이터 상태, trace와 내부 모델 정보를 숨기지 않는다.
- 이 분리는 UX 경계이며 보안 경계가 아니다. 실제 임상 검증, EMR 연동이나 의료기관 운영을 암시하지 않는다.

## 7. Motion and accessibility

- 스크롤 이동과 hover 변화는 120~220ms 범위로 제한한다.
- 중요한 정보에 애니메이션을 의존하지 않는다.
- 키보드 focus ring, tooltip, semantic label을 유지한다.
- 모바일과 200% 확대에서 수평 스크롤이 생기지 않아야 한다.

## 8. Do / Don't

Do:

- 채팅, 지금 해야 할 일, 근거 정보 순으로 시선을 안내한다.
- 내원 기록이 판정에 사용되면 출처를 사용자 문장으로 표시한다.
- 화면당 하나의 강한 주요 행동만 둔다.

Don't:

- 모델명, embedding score, rule id를 사용자 화면에 섞지 않는다.
- 모든 의료 상태에 빨강을 사용하지 않는다.
- 과도한 gradient, glass effect, 큰 그림자로 의료 신뢰감을 약화하지 않는다.
- 제출용 화면의 중립적 안전 한계를 제거하거나 실제 임상 서비스로 오인할 표현을 쓰지 않는다.

## 9. Source references

- https://github.com/voltagent/awesome-design-md/tree/main/design-md/intercom
- https://github.com/voltagent/awesome-design-md/tree/main/design-md/apple
- https://github.com/voltagent/awesome-design-md/tree/main/design-md/linear.app
