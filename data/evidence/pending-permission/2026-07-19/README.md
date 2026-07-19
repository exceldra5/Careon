# 2026-07-19 근거자료 권한 확인 대기 배치

이 디렉터리는 업로드된 원문을 문서별로 식별하고 checksum을 보존하기 위한 로컬
분류 결과입니다. evidence manifest나 의료 승인 기록이 아니며, public 재배포 권한이
확인되기 전에는 이 디렉터리의 PDF와 원본 ZIP을 commit하지 않습니다.

## 원본 배치

- 파일: `source-archive/활용데이터-20260719T121151Z-1-001.zip`
- SHA-256: `95cfe70f4d95b28f489a45c97c232245de1dc1b5f40ce48b5fc42a9d39b3f97d`
- 포함 파일: PDF 11개

## 분류 결과

| document_id | 식별된 자료 | 파일 | SHA-256 |
| --- | --- | --- | --- |
| `ASCO-IDSA-FN-2018` | Outpatient Management of Fever and Neutropenia in Adults Treated for Malignancy: Guideline Update Summary | `ASCO-IDSA-FN-2018/04_체온(발열_감염)_2018.pdf` | `80fedc769d9d1658b3912b1f88590de767469ef10a1f5a5434ec6f9461957d57` |
| `ELN-AML-2022` | Diagnosis and Management of AML in Adults: 2022 ELN Recommendations | `ELN-AML-2022/05_위험군분류_MRD_혈액수치_호흡_출혈_부정맥_ELN2022.pdf` | `2e627889e0dd89b009ce0fb3b853b957cf24fe2a225abb0cf985a27fe2fb5f99` |
| `NCCN-AML-V4.2026` | NCCN Clinical Practice Guidelines in Oncology: Acute Myeloid Leukemia, Version 4.2026 | `NCCN-AML-V4.2026/06_MRD_혈액수치_호흡_NCCN2026.pdf` | `983e2874bcbfdb12baaa9902d453ba4ada3c2c36b53582063877a797d9df5cfc` |
| `VAUGHN-AML-OUTPATIENT-2016` | Outpatient Care of Patients with Acute Myeloid Leukemia | `VAUGHN-AML-OUTPATIENT-2016/07_논문3.2_2016.pdf` | `063c66e46b3239d42c634c87a46e74ac4655b68dd4f6704841a8fef549fba7a4` |
| `WALTER-AML-OUTPATIENT-2013` | Outpatient Management Following Intensive Induction or Salvage Chemotherapy for AML | `WALTER-AML-OUTPATIENT-2013/08_CVC_출혈_위장관_2013.pdf` | `68e1e83f94e2d12d1e44314320ccd3d74c06c2b74498a6ec45c03f9cdc1e8c1f` |
| `BRYANT-ACUTE-LEUKEMIA-ED-2015` | Use of ED and Hospital Services for Patients with Acute Leukemia After Induction Therapy | `BRYANT-ACUTE-LEUKEMIA-ED-2015/09_체온(발열_감염)_호흡_출혈_위장관_2015.pdf` | `8a989873530a9053a452fbebbb598f4f6c6b8c7bc3db7cc3af7d681f0980f363` |
| `ANSARIAN-AML-AI-2025` | Emerging Artificial Intelligence Technologies for Risk Assessment and Management in AML | `ANSARIAN-AML-AI-2025/11_호흡_2025.pdf` | `0d0997f2e53e9e2e17e336edf6c73312d18ee6665e28b96232ca526019cc59e6` |
| `GRANROTH-AML-SURVIVORSHIP-2022` | Progress and Challenges in Survivorship After AML in Adults | `GRANROTH-AML-SURVIVORSHIP-2022/14_조혈모세포이식_피로도_2022.pdf` | `9cf6cbb768ff0f5e2ad261070eb2052dbfb904e030b395cce037e2f25dc72e59` |
| `HALIM-AML-OUTPATIENT-2007` | Positive Impact of Selective Outpatient Management of High-Risk AML on Septicemia | `HALIM-AML-OUTPATIENT-2007/15_체온(발열_감염)_2007.pdf` | `283cef7f3f63369ca35e5b5661d3f495a8c64fd2523f819a76b87963ff076aa2` |
| `VAUGHN-AML-RESOURCE-2015` | Comparative Analysis of Resource Utilization and Safety of Outpatient AML Management | `VAUGHN-AML-RESOURCE-2015/16_논문4.6_2015.pdf` | `9c6a30261a65819ffb0f5adcd9715091bdd2dfa3a88d8354d9c4064703695ef3` |
| `SAVOIE-AML-OUTPATIENT-2006` | Shifting to Outpatient Management of Acute Myeloid Leukemia | `SAVOIE-AML-OUTPATIENT-2006/17_체온(발열_감염)_호흡_2006.pdf` | `08ffe92a65894a603d3acfc97ad1dac4450a470c27710b1800968a1984bec2ca` |

## 확인이 필요한 사항

- 모든 문서의 공식 URL, 판본, 발행기관, 적용 환자군과 사용할 정확한 페이지·절
- 원문 저장, public 재배포, 텍스트 추출, chunk 및 Vector DB 생성이 각각 허용되는지
- `NCCN-AML-V4.2026` PDF의 복사 제한과 사용 조건
- `ANSARIAN-AML-AI-2025` PDF에 표시된 재배포 및 텍스트·데이터 마이닝 제한
- 등록자와 의료 검토자, 승인 날짜 및 approval record

권한 확인 후에도 문서는 먼저 `draft` candidate로 등록합니다. 의료 담당자의 명시적
승인 전에는 RAG active corpus나 Rule Engine 근거로 승격하지 않습니다.
