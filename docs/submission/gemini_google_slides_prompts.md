# Google Slides Gemini용 CareON 슬라이드별 프롬프트

현재 사용 중인 Google Slides Gemini는 한 번에 하나의 슬라이드만 생성하거나 편집할 수 있다.
따라서 이 문서는 **빈 프레젠테이션에서 슬라이드 1번부터 차례로 하나씩 생성하는 방식**으로
구성한다. 각 프롬프트는 단독으로 복사해도 필요한 디자인·내용·안전 경계를 이해할 수 있도록
작성했다.

## 권장 사용 순서

1. Google Slides에서 빈 16:9 프레젠테이션을 만든다.
2. 아래 준비 자료를 Google Drive에 업로드한다.
3. `Ask Gemini` 또는 `Help me create a slide`를 연다.
4. 슬라이드 1 프롬프트부터 순서대로 하나씩 입력한다.
5. 결과가 맞으면 `Insert`를 누르고 다음 프롬프트로 넘어간다.
6. 실제 화면 이미지가 제대로 삽입되지 않으면 Gemini가 만든 가짜 UI를 제거하고 지정된 실제
   캡처를 수동으로 넣는다.
7. 13장 본편을 먼저 완성한 뒤 필요한 경우에만 부록 4장을 추가한다.
8. 마지막에 이 문서의 `전체 검토 프롬프트`를 사용한다.

새 슬라이드를 만들 때는 프롬프트 첫 문장의 `Create exactly one new slide`를 그대로 사용한다.
이미 생성된 슬라이드를 고칠 때는 이를 `Edit only the currently selected slide`로 바꾼다.

## Google Drive 준비 자료

다음 파일을 한 폴더에 업로드한다. Markdown 문서는 Google Docs로 변환하면 참조하기 쉽다.

- `presentation_plan_and_slide_script.md`
  - Google Docs 권장 이름: `CareON 발표 구성 및 대본`
- `chrome_recording_storyboard.md`
  - Google Docs 권장 이름: `CareON Chrome 실연 스토리보드`
- `careon_pipeline.svg`
- `01-chat-home.jpg`
- `02-fatigue-recorded.jpg`
- `03-gastrointestinal-recorded.jpg`
- `04-fever-follow-up.jpg`
- `05-fever-rule-action.jpg`
- `06-handoff-report.jpg`
- `07-report-evidence-and-timeline.jpg`
- `08-conversation-history.jpg`
- `09-conversation-restored.jpg`
- `10-pipeline-overview.jpg`

로컬 원본은 다음 위치에 있다.

- 발표 구성: `docs/submission/presentation_plan_and_slide_script.md`
- 촬영 스토리보드: `docs/submission/chrome_recording_storyboard.md`
- 파이프라인 이미지: `docs/submission/assets/careon_pipeline.svg`
- Chrome 캡처: `docs/submission/assets/chrome-scenario/`

프롬프트에 표기된 `@파일명`은 Google Drive에서 실제 파일을 선택해 연결한다. 이미지 파일이
`@` 소스로 선택되지 않으면 Gemini에는 이미지 자리만 만들게 하고, 생성 후 해당 이미지를 직접
삽입한다.

## 전체 디자인 기준

각 프롬프트에 핵심 디자인 조건을 반복해 넣었지만, 프레젠테이션 전체에서 다음 기준을 유지한다.

- 형식: 16:9
- 분위기: 차분하고 신뢰감 있는 현대적 의료 서비스
- 주색: CareON 청록색
- 배경: 따뜻한 미색
- 글자: 짙은 차콜색
- 위험 상태: 탁한 붉은색을 제한적으로 사용
- 표지 제목: 50pt 이상
- 각 슬라이드 제목: 35pt 이상
- 본문: 18pt 이상
- 원칙: 슬라이드 한 장에 주장 하나, bullet 최대 3개
- 금지: 일반 병원 stock image, AI 뇌 이미지, 빛나는 신경망, 가짜 앱 화면, 장식용 dashboard
- 본편 금지 용어: `fixture`, `trace ID`, `ablation`, `합성 데이터`
- 대체 표현: `비식별 가상 시나리오`, `구성별 기술 비교`, `기술 계약 평가`

## 본편 슬라이드 프롬프트

### 슬라이드 1 · 표지

```text
Create exactly one new 16:9 title slide for a Korean medical AI competition presentation.
Write every visible word in Korean.

Title: "퇴원 후 건강 변화를 안전하게 연결하는 CareON"
Subtitle: "AML 퇴원 후 자유서술 PGHD를 안전 규칙과 근거로 연결하는 프로토타입"
Small footer: "비식별 가상 데이터 기반 기술 검증"

Use the real uploaded @01-chat-home.jpg as the only hero visual. Do not redraw, regenerate, or alter the UI.
If the image cannot be inserted from Drive, leave one clean 16:9 image placeholder labeled "01-chat-home.jpg 삽입".

Use a calm modern medical design: deep CareON teal, warm off-white, dark charcoal text, generous whitespace.
Keep the cover minimal. Use a title of at least 50 pt. Do not add bullets, generic hospital photos,
AI brain graphics, decorative networks, or extra product claims.
```

### 슬라이드 2 · 문제 정의

```text
Create exactly one new 16:9 slide using the current presentation theme. Write every visible word in Korean.

Use this takeaway title:
"환자의 말과 의료진에게 필요한 정보 사이에는 단절이 있습니다"

Show two natural patient expressions on the left:
- "열이 나는 것 같아요"
- "어제보다 너무 피곤해요"

Show exactly three problems on the right:
- 자유서술 증상이 구조화되지 않음
- 여러 날의 변화가 흩어짐
- 범용 LLM은 근거와 행동 책임이 불명확함

At the bottom, show one simple consequence flow:
"대화 누락 → 판단 지연 → 다시 설명"

Make this a problem slide, not a CareON feature slide. Use one flat composition rather than a grid of cards.
Use CareON teal only for emphasis and muted red only for the consequence. Title at least 35 pt, body at least 18 pt.
Do not add statistics, clinical claims, stock photos, or invented patient stories.
```

### 슬라이드 3 · 안전한 역할 분리

```text
Create exactly one new 16:9 slide using the current presentation theme. Write every visible word in Korean.

Use this takeaway title:
"더 많이 답하기보다 안전하게 역할을 나눴습니다"

Center the statement "LLM ≠ 최종 의사결정자".
Below it, create one simple connected responsibility flow with editable text and arrows:
"LLM · 건강 정보 구조화"
→ "Rule Engine · 위험 단계와 고정 행동"
→ "RAG · 검토된 문서에서 근거 검색"
→ "Report · 확인된 사실을 시간축으로 요약"

Add only two small guardrail labels:
- "정보 부족 → 추가 질문"
- "근거 부족 → 보류"

Do not use a dashboard or four disconnected cards. Make the responsibility boundaries visually unmistakable.
Never imply that the LLM or RAG decides medical actions. Use CareON teal, warm off-white, and dark charcoal.
Use muted red only around the Rule Engine safety decision. Title at least 35 pt and body at least 18 pt.
```

### 슬라이드 4 · 사용자 여정

```text
Create exactly one new 16:9 slide using the current presentation theme. Write every visible word in Korean.

Use this takeaway title:
"기록 선택부터 의료진 전달용 요약까지 하나의 흐름입니다"

Create one left-to-right journey with exactly six steps:
"내원 기록 선택"
→ "자연어 채팅"
→ "필요한 추가 질문"
→ "고정 행동"
→ "근거가 기록된 요약"
→ "이전 대화 복원"

Add one short emphasis line below the journey:
"한 상담 안에서 여러 건강 변화와 시간 정보를 누적합니다."

Use small real screenshot crops from @01-chat-home.jpg, @05-fever-rule-action.jpg,
@06-handoff-report.jpg, @08-conversation-history.jpg, and @09-conversation-restored.jpg only if their text remains readable.
If Gemini cannot place the images, create clean image placeholders with those filenames; do not generate replacement UI.
Use one continuous visual path, not six independent cards. Title at least 35 pt and body at least 18 pt.
```

### 슬라이드 5 · 채팅 중심 UX

```text
Create exactly one new 16:9 slide using the current presentation theme. Write every visible word in Korean.

Use this takeaway title:
"실제 사용자 동선은 채팅을 중심으로 단순하게 구성했습니다"

Use the real @01-chat-home.jpg as the dominant visual. Do not redraw, regenerate, crop away important UI,
or create a new phone mockup. If the file cannot be inserted, leave a large placeholder labeled
"01-chat-home.jpg 삽입".

Add exactly three subtle callouts pointing to the real screen:
- "채팅 중심 입력"
- "내원 기록 참고"
- "기록·보고서 탐색"

Add one small line: "모바일에서는 한 열 채팅과 메뉴 서랍으로 전환됩니다."
Keep developer controls and internal terminology out of the slide. Use CareON teal, warm off-white,
and dark charcoal. Title at least 35 pt and body at least 18 pt. Keep the screenshot readable.
```

### 슬라이드 6 · 대표 다단계 시나리오

```text
Create exactly one new 16:9 slide using the current presentation theme. Write every visible word in Korean.

Use this takeaway title:
"건강 변화는 누적되고, 지원되는 조건에서만 행동이 바뀝니다"

Create one chronological three-step sequence:
1. "어제 피로도 7/10"
2. "오늘 아침 구역감과 설사"
3. "지금 39도 발열과 항암치료 관련 호중구 감소"

Use the real @02-fatigue-recorded.jpg, @03-gastrointestinal-recorded.jpg, and
@05-fever-rule-action.jpg as evidence for the three steps. If they cannot be inserted, use labeled placeholders;
do not generate replacement UI.

End with one highlighted conclusion:
"발열·감염 규칙 조건이 확인된 시점에만 고정 행동이 표시됩니다."

Do not claim that fatigue, nausea, or diarrhea caused the action. The Rule Engine selects the fixed action;
the LLM only structures the user's language. Use muted red only for the final supported safety action.
Title at least 35 pt and body at least 18 pt.
```

### 슬라이드 7 · 불확실성 처리

```text
Create exactly one new 16:9 slide using the current presentation theme. Write every visible word in Korean.

Use this takeaway title:
"모르면 묻고, 애매하면 추정하지 않습니다"

Create a simple A/B comparison from the same initial fever report:

A path:
"호중구 감소 상태를 모름"
→ "추가 정보 부족"
→ "판단 보류"

B path:
"항암치료 관련 호중구 감소가 명시됨"
→ "검토된 규칙 조건 확인"
→ "고정 행동 표시"

Use the real @04-fever-follow-up.jpg for path A and @05-fever-rule-action.jpg for path B.
If insertion fails, leave labeled placeholders and never create fake CareON screens.

Use the central statement "미입력 ≠ 아니요 · 불확실 ≠ 예".
Keep the two paths visually balanced. Use CareON teal for information gathering and muted red only for the
confirmed fixed-action state. Title at least 35 pt and body at least 18 pt.
```

### 슬라이드 8 · 근거와 보고서

```text
Create exactly one new 16:9 slide using the current presentation theme. Write every visible word in Korean.

Use this takeaway title:
"행동 결정과 근거 추적을 분리해 연결했습니다"

Use the real @06-handoff-report.jpg and @07-report-evidence-and-timeline.jpg.
Do not redraw or generate the UI. If insertion fails, create two labeled image placeholders.

Explain the separation with exactly three short points:
- "Rule Engine · 검토된 조건으로 고정 행동 결정"
- "RAG · 검토 문서에서 관련 근거 검색"
- "의료진 전달용 요약 · 확인된 사실과 시간 흐름 정리"

Add one clear boundary statement:
"저장·인쇄·복사 가능 · 병원 자동 전송 아님"

RAG must not appear to decide or generate a medical action. Keep the screenshots readable and use a flat,
clean composition instead of a card dashboard. Title at least 35 pt and body at least 18 pt.
```

### 슬라이드 9 · 전체 파이프라인

```text
Create exactly one new 16:9 slide using the current presentation theme. Write every visible word in Korean.

Use this takeaway title:
"CareON은 하나의 모델이 아니라 안전 통제 파이프라인입니다"

Use the real uploaded @careon_pipeline.svg as the main visual. If SVG insertion is unavailable, use the real
@10-pipeline-overview.jpg. Do not invent or redraw a different architecture.

Preserve this exact responsibility flow:
"입력 안전 확인 → LLM 구조화 → Rule Engine → 추가 질문 또는 고정 행동 → RAG 근거 검색
→ 대화·판정 저장 → 의료진 전달용 요약"

Add only this supporting sentence:
"생성 모델의 문장보다 검토된 규칙과 추적 가능한 근거가 우선합니다."

Do not imply that RAG chooses actions or that the report creates new clinical judgments.
Keep the pipeline large enough to read. Title at least 35 pt and body at least 18 pt.
```

### 슬라이드 10 · 구성별 기술 비교

```text
Create exactly one new 16:9 technical comparison slide using the current presentation theme.
Write every visible word in Korean except the configuration names LLM and RAG.

Use this takeaway title:
"구성요소를 단계적으로 추가해 안전 기여도를 분리했습니다"

Create one precise progressive comparison table with these exact values and no others:

구성 | 추출 exact | Rule 상태 exact | 근거 recall | 고위험 대응 공백
LLM 단독 | 91.2% | 해당 없음 | 해당 없음 | 14건¹
LLM + RAG | 91.2% | 해당 없음 | 33.8% | 14건¹
LLM + Rule Engine | 91.2% | 85.3% | 해당 없음 | 2건
LLM + Rule Engine + RAG | 91.2% | 85.3% | 94.1% | 2건
CareON 전체 | 100% | 100% | 100% | 0건

Add two small CareON result labels:
- "보고서 사실 보존 100%"
- "잘못된 행동·필수 안전 조건 실패 0건"

Add this explanatory note:
"¹ Rule과 행동 기능이 없는 구성의 end-to-end 기능 공백이며 판정 정확도가 아님"

Add one concise interpretation line:
"Rule Engine: 14→2 · 대화 상태·안전 통제: 2→0 · Rule-scoped RAG: 근거 recall 94.1%"

Add this mandatory footer:
"34개 비식별 가상 시나리오 기반 기술 계약 평가 · 임상 성능 아님"

Do not describe these numbers as diagnostic accuracy, medical effectiveness, or real-patient validation.
Do not compare latency because structured generations were memoized across variants. Do not use overall-contract
scores for configurations that do not implement the full contract. Do not use misleading axes, decorative gauges,
or invented statistics. Highlight the progressive component additions and the CareON row with deep teal.
Use muted red only for the high-risk gaps. Title at least 35 pt and body at least 18 pt.
```

### 슬라이드 11 · 추적 가능성과 재현성

```text
Create exactly one new 16:9 slide using the current presentation theme. Write every visible word in Korean
except unavoidable technical names.

Use this takeaway title:
"결과를 다시 확인할 수 있도록 버전과 근거를 남깁니다"

Create one editable trace chain:
"입력 → 구조화 값 → 규칙 ID·버전 → 근거 문서·위치 → 행동 → 보고서"

Below it, show exactly three engineering verification values:
- "Backend 테스트 210개"
- "Flutter 테스트 43개"
- "Python 커버리지 88.51%"

Add this mandatory footer:
"재현성과 회귀 검증을 위한 기술 지표 · 임상 검증 아님"

Present these as software verification, not medical validation. Avoid a dashboard grid; use one trace line
and a restrained metric band. Use CareON teal, warm off-white, and dark charcoal. Title at least 35 pt and body at least 18 pt.
```

### 슬라이드 12 · 현재 범위와 한계

```text
Create exactly one new 16:9 slide using the current presentation theme. Write every visible word in Korean.

Use this takeaway title:
"현재 구현 범위와 추가 검증이 필요한 경계를 구분했습니다"

Use two balanced columns.

Left heading: "현재 구현"
- "검토된 발열·감염 규칙 경로"
- "승인 문서 기반 근거 검색"
- "로컬 대화·내원 기록·보고서 저장"
- "보고서 저장·인쇄·복사"

Right heading: "추가 검증 필요"
- "임상 유효성과 실제 환자 적용"
- "병원 시스템 연동과 자동 전송"
- "더 넓은 증상 영역의 규칙·근거"
- "기관별 개인정보·보안 검토"

Add this mandatory footer:
"비식별 가상 데이터 기반 기술 프로토타입 · 임상 검증 아님"

Use transparent and neutral language, not an apologetic or warning-heavy design. Do not add future features
that are not listed. Title at least 35 pt and body at least 18 pt.
```

### 슬라이드 13 · 결론

```text
Create exactly one new 16:9 closing slide using the current presentation theme. Write every visible word in Korean.

Use this main conclusion:
"CareON은 자연스러운 대화와 결정론적 안전 통제를 연결합니다"

Show exactly three concise outcomes:
- "환자 · 평소 말로 건강 변화 기록"
- "시스템 · 규칙·근거·보류로 안전 통제"
- "의료진 · 시간축으로 정리된 전달 정보"

End with one next-step sentence:
"의학 검토를 거친 규칙과 근거를 확장하고, 전향적 사용성·안전성 평가로 이어갑니다."

Add this mandatory footer:
"비식별 가상 데이터 기반 기술 프로토타입 · 임상 검증 아님"

Use the CareON name or mark with a restrained teal accent. Resolve the opening problem without introducing
new performance claims. Do not make a generic "감사합니다" slide. Title at least 35 pt and body at least 18 pt.
```

## 선택 부록 슬라이드 프롬프트

### 부록 A1 · 평가 시나리오 구성

```text
Create exactly one new 16:9 appendix slide using the current presentation theme. Write every visible word in Korean.

Title: "부록 · 34개 비식별 가상 시나리오 평가 구성"

Using only @CareON 발표 구성 및 대본, summarize the versioned 34-scenario technical test set and its
evaluation dimensions. Include high-risk misses and invalid actions as hard-gate checks. Clearly distinguish
scenario count, configuration comparison, and evaluation criteria.

Add the footer "기술 동작 검증용 가상 시나리오 · 실제 환자 코호트 아님".
Do not invent scenario categories or counts that are absent from the source. Use a simple table or one flat diagram,
not a dashboard. Title at least 35 pt and body at least 18 pt.
```

### 부록 A2 · Rule Engine

```text
Create exactly one new 16:9 appendix slide using the current presentation theme. Write every visible word in Korean.

Title: "부록 · Rule Engine은 검토된 조건과 고정 행동을 연결합니다"

Create one deterministic contract flow:
"구조화 입력 → 버전이 고정된 조건 → 규칙 일치 여부 → 고정 행동 → 규칙 ID·근거 참조"

Add two safety branches:
- "정보 부족 → 추가 질문 또는 보류"
- "지원되지 않는 영역 → 행동 생성 안 함"

Make clear that the Rule Engine, not the LLM or RAG, selects supported actions. Do not invent thresholds,
rule IDs, or clinical recommendations. Use editable arrows and text, CareON teal, and muted red only for
the fixed-action branch. Title at least 35 pt and body at least 18 pt.
```

### 부록 A3 · RAG와 Vector DB

```text
Create exactly one new 16:9 appendix slide using the current presentation theme. Write every visible word in Korean
except RAG and Vector DB.

Title: "부록 · RAG는 승인 문서의 근거를 검색하고 위치를 남깁니다"

Create one lifecycle flow:
"승인 문서 → 근거 manifest → 청크 → embedding·Vector DB → 검색 → 문서 위치 → 근거 부족 시 보류"

Add one explicit boundary statement:
"RAG는 행동을 결정하지 않고 설명과 추적을 지원합니다."

Use only @CareON 발표 구성 및 대본 and @CareON Chrome 실연 스토리보드 as factual sources.
Do not invent document counts, similarity scores, embedding models, or clinical recommendations unless they
appear in the sources. Use one flat diagram, not a database dashboard. Title at least 35 pt and body at least 18 pt.
```

### 부록 A4 · 저장과 개인정보 경계

```text
Create exactly one new 16:9 appendix slide using the current presentation theme. Write every visible word in Korean.

Title: "부록 · 로컬 데모 저장과 실제 의료 환경의 개인정보 요구를 분리합니다"

Show two clearly separated scopes.

Current prototype:
- "비식별 가상 데이터"
- "로컬 대화·내원 기록·보고서 저장"
- "병원 자동 전송 없음"
- "공개 저장소에 실제 환자 데이터 없음"

Before real deployment:
- "기관별 개인정보·보안 검토"
- "접근 제어와 감사 기록"
- "병원 시스템 연동 승인"

Do not claim regulatory compliance or production security certification. Use neutral, transparent language and
a simple two-part composition. Title at least 35 pt and body at least 18 pt.
```

## 발표자 노트 작성 프롬프트

Google Slides Gemini가 발표자 노트를 직접 수정할 수 있다면 슬라이드마다 다음 프롬프트를 사용한다.
직접 삽입이 지원되지 않으면 결과를 복사해 발표자 노트 영역에 붙여 넣는다.

`[슬라이드 번호]`와 `[권장 시간]`만 바꿔서 사용한다.

```text
Edit only the presenter notes for slide [슬라이드 번호]. Do not change any visible slide content or layout.
Using @CareON 발표 구성 및 대본 as the single source of truth, write a natural Korean spoken script for
approximately [권장 시간]. Include one transition sentence to the next slide. Do not add claims, metrics,
clinical guidance, or product capabilities that are absent from the source.
```

권장 시간은 다음과 같다.

| 슬라이드 | 시간 |
|---:|---:|
| 1 | 20초 |
| 2 | 35초 |
| 3 | 35초 |
| 4 | 30초 |
| 5 | 35초 |
| 6 | 50초 |
| 7 | 35초 |
| 8 | 45초 |
| 9 | 45초 |
| 10 | 50초 |
| 11 | 35초 |
| 12 | 35초 |
| 13 | 30초 |

## 현재 슬라이드 수정용 프롬프트

특정 슬라이드의 글이 너무 많거나 디자인이 튀는 경우, 해당 슬라이드를 선택하고 다음을 입력한다.

```text
Edit only the currently selected slide. Do not create a new slide and do not change any other slide.
Preserve every factual value and the slide's main claim. Make the slide consistent with the existing CareON deck:
deep teal, warm off-white, dark charcoal, muted red only for urgent states, title at least 35 pt, body at least
18 pt, one claim, and no more than three short bullets. Shorten text before reducing font size. Remove internal
production language and generic AI imagery. Keep real CareON screenshots unchanged and readable.
```

## 전체 검토 프롬프트

Gemini가 한 번에 전체 자료를 편집하지 못하더라도, 완성된 자료의 문제 목록은 요청할 수 있다.
아래 프롬프트로 문제를 찾은 뒤, 해당 슬라이드만 선택해 수정용 프롬프트를 실행한다.

```text
Review this CareON presentation without editing it. Return a Korean issue list grouped by slide number.

Check:
1. The story flows from problem → role separation → user experience → safety pipeline → technical comparison
   → limitations → conclusion.
2. Each slide has one clear claim and no more than three short bullets.
3. Visible text is Korean except unavoidable product and technical names.
4. The terms "내원 기록", "의료진 전달용 요약", "고정 행동", "검토된 근거", and "보류" are consistent.
5. The LLM only structures language, the Rule Engine selects supported fixed actions, RAG only retrieves reviewed
   evidence, and the report only organizes confirmed information.
6. No slide claims diagnosis, treatment, emergency response, clinical effectiveness, or real-patient validation.
7. Slide 10 uses the exact approved technical comparison values and labels them as de-identified virtual-scenario
   technical-contract evaluation.
8. All CareON UI images are the uploaded real screenshots, not generated replicas.
9. No title wraps awkwardly, no text is too small, and no screenshot text is unreadable.
10. Slides 10–13 include the required non-clinical-validation footer.

Do not edit the deck. List only actionable problems and the exact slide number for each problem.
```

## 최종 수동 확인 체크리스트

- 총 본편 13장인지 확인한다.
- Gemini가 임의로 만든 CareON 앱 화면이 없는지 확인한다.
- 슬라이드 10의 숫자를 원본 평가 결과와 대조한다.
- `RAG가 행동을 결정한다`는 의미의 문장이 없는지 확인한다.
- `임상 효과`, `진단 정확도`, `환자 예후 개선`처럼 검증하지 않은 표현이 없는지 확인한다.
- 화면 글자가 발표 거리에서 읽히는지 전체 화면으로 확인한다.
- 발표자 노트의 합계가 약 7분 30초인지 확인한다.
- 부록은 본편 뒤에만 배치한다.

## Google 공식 안내

- [Collaborate with Gemini in Google Slides](https://support.google.com/docs/answer/14355071)
- [Generate presentations with Gemini in Google Slides](https://support.google.com/docs/answer/17111393)
- [Tips to write prompts for Gemini in Google Slides](https://support.google.com/docs/answer/15013615)
