# 01 — EXT-V227-05~07 반례 재현 및 외부 참조 34시험 선동결 검토 보고서

- 작성: 2026-12-27 KST · D-03 v8.21 §17 트랙 C (반례 재현 · T3 선동결 검토)
- 승인: `#173058` (2026-12-27 17:39 KST)
- 성격: **격리 검증·선동결 설계**. 제품 코드·기존 시험·동결 번들·`/workspace/dart` 무수정. 운영 DB·외부 API·실발송·Gemini 호출 없음.
- 실행 스크립트: `scripts/track_c_counterexamples.mjs` · 선동결 스펙 생성기: `scripts/make_frozen_v821_spec.py`
- 결과 JSON: `01-counterexamples-ext05-07.json` · 선동결 스펙: `frozen-v821-spec.json`

## 0. 기준선·지문

| 대상 | 경로 | SHA256 | 바이트 |
|---|---|---|---:|
| v227 후보 dist | `/workspace/downloads/d03-v227-impl-20261227/dist-v227.mjs` | `aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608` | 735,201 |
| v227 프로브 번들 | `…/tests/bundles/probe-v227.mjs` | `bc02e862e790a96d7f58eaa6899984e4c745bab1f175a52a4e2ab0c859921516` | 610,932 |
| 기존 선동결 45시험 (1차) | `…/tests/frozen-spec.json` | `642ca691b2889498ea14e76525bfdf6abee2590666b310d97dcd5a148dea199c` | 69,432 |
| 기존 선동결 45시험 (2차) | `…/tests/frozen-spec-v2.json` | `21a22f64700dc7933b3c8b275fc16ad7a7ecd99175a79e159be7f1f2561d28f6` | 69,501 |
| 신규 선동결 34시험 | `frozen-v821-spec.json` | `39951e67a4c6534d7a0e9c994306fd61b33bce65e44ba1f9e5f71c102f68fc4c` | 50,151 |

- 실행 전후 5개 지문 모두 동일(변경 0). `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경.
- 소스 조사용 v227 트리는 고정 v226 트리(`/workspace/.tmp/d03_v226_impl/dart`) + 동결 `v226-to-v227.patch` 로 `/workspace/.tmp/d03_v821_cde/v227/` 에만 복원했다. 변경 12파일 SHA256 = `changed-files.txt` 전건 일치, 재빌드 dist = 동결 v227 지문. 종료 시 삭제.

---

## 1. 한눈 요약

| 감사 ID | 제기 | 실측 판정 | 핵심 증거 |
|---|---|---|---|
| **EXT-V227-05** | `identityProof` 미제공 → `VALID`+`identity-proven` 승격 | **재현(직접 판정·종단·보존 fixture 전부)** | 판정 1행 `identity VALID`·`reasonCodes ["identity-proven","amount-explicit"]`. 제품 소스 `identityProof` 생산 0곳, 유일 호출부 `funding.ts:1170`도 미전달 → 정상 문서 모든 비-라벨 행이 이 기본 경로. 기존 AL-03~09·문서 시험 35건이 같은 기본값에 의존 |
| **EXT-V227-06** | `section`/`eventId` 미확정 두 표가 빈 문자열로 수렴해 `same-fact` 중복 제거 | **재현(직접 판정·종단)** | 동일 블록·모양 두 표 `classification: same-fact`(`identical-table-block-same-section-and-event`) → 둘째 행 `duplicate` 제거. 종단(머리글만 있는 동일 표 2개·앞 제목 없음) 최종 recipientDetails 1행. KNOWN 동일은 same-fact, 미확정↔확정·KNOWN 다름은 unresolved 확인 |
| **EXT-V227-07** | `AMT-12`와 `TBL-05` 중복, 진짜 연속표 미검증 | **입력 중복 확정** | 두 시험 HTML 완전 동일(SHA `78c1d4d5…9f26dc6`), 두 표 모두 명시 머리글 `제3자배정 대상자` + `납입금액(억원)` → 경계 결정 `[HEADER, START_NEW]`(CONTINUE 미사용). 머리글 없는 연속표 시험 0건 → `CONT-01~08` 신규 선동결 |
| 외부 참조 34시험 | OWN-01~08 · EVT-09~16 · PRF-01~10 · CONT-01~08 | **34건 전부 신규 선동결**(기존 동치 0건) | `frozen-v821-spec.json`(34건: OWN 8·EVT 8·PRF 10·CONT 8). 기존 45시험 원본·결과 무변경 |

---

## 2. EXT-V227-05 — `identityProof` 미제공 → `VALID` + `identity-proven`

### 2.1 직접 판정 반례 (`resolveTargetAllocation`)
- 입력 행: `{ index:0, name:"가상투자조합", amount:1,000,000,000, shares:null, tableId:1, derivedAmount:false, allocationProven:false }` — **`identityProof` 속성 없음**.
- 관측: `disposition "valid"`, `identity "VALID"`, `reasonCodes ["identity-proven","amount-explicit"]`, `keptIndexes [0]`.
- 감사 권고 교정 계약: 미제공(또는 미등록 값)은 `UNPROVEN`·`hold` 이어야 하며 `identity-proven` 부여 금지.

### 2.2 분류표 (사전 정의 입력 → 관측)

| 입력 `identityProof` | 이름 | 관측 identity | 관측 disposition | reasonCodes |
|---|---|---|---|---|
| **미제공(undefined) [반례]** | 가상투자조합 | **VALID** | **valid** | `identity-proven`, `amount-explicit` |
| `PROVEN` | 가상투자조합 | VALID | valid | `identity-proven`, `amount-explicit` |
| `DISPROVEN` | 가상투자조합 | CONTAMINATED | contaminated | `identity-disproven-by-role-label-or-evidence`, … |
| `UNRESOLVED` | 가상투자조합 | UNPROVEN | hold | `identity-unproven`, … |
| 미제공 | `대표이사(대표조합원)` | **VALID** | **valid** | `identity-proven`, … |
| `"BOGUS"`(TS 타입 밖 런타임 참고) | 가상투자조합 | VALID | valid | `identity-proven`, … |

- 같은 파일의 라벨 필터 실측: `대표이사(대표조합원)`·`13,335,216주`·`(주)제이케이벤처스` 는 `isRecipientHeaderLabel=false`, `isRecipientRoleLabel=false` — 라벨 부정 필터 2종만으로는 오염 이름을 막지 못한다(`배정주식수(주)`·`합계` 는 true). 미제공 기본 `VALID` 와 겹치면 오염 이름도 `identity-proven` 이 된다.

### 2.3 실제 제품 파이프라인 종단 재현
- 합성 문서(`주요사항보고서(유상증자결정)`, 모집 총액 1,000,000,000, 대상자 표 1행) → `parseReportDocumentHtml(html, null)` → `internalDecisionsOf(parsed.structured).recipientAllocation.rowDecisions[0]`:
  `{ disposition:"valid", identity:"VALID", amountStatus:"CONFIRMED", reasonCodes:["identity-proven","amount-explicit"] }`.
- 보존 fixture 실측(읽기 전용 zip):
  - `20260513000874` (하이퍼코퍼레이션): 노출 7행 **전 행** identity `VALID` + `identity-proven` (금액 CONFIRMED, 억원 환산 37/35/29.6/15B).
  - `20260102000446` (스피어): 1행 `VALID` + `identity-proven`.

### 2.4 실제 호출부·호환 경로 도달 가능성 (정적 전수 검색)
- v227 api-server `src/` 전체에서 `identityProof` 문자열 출현 **4회 — 전부 `parse/target-allocation.ts`**(타입 선언 L55·주석 L147·분기 L151/L153). **생산 지점 0곳.**
- `resolveTargetAllocation` 호출부는 **1곳**: `parse/structured-fields/funding.ts:1170`.
- 그 호출부의 행 매핑(`funding.ts:1171` `rows: targetRecipients.recipientDetails.map(...)`)은 `index·name·amount·shares·tableId·derivedAmount·allocationProven` + `rowEvidence`(amountOrigin·amountConflict·amountHeld·amountReason)만 넘기고 **`identityProof` 를 넘기지 않는다**.
- 결론: `undefined` 분기는 제품 리더가 만든 모든 정상 행이 지나는 **유일한 기본 경로**다.
- 호환 경로: 기존 동결 45시험 중 **AL-03~09(7건)** 는 판정 입력에 `identityProof` 가 없고 `valid` 를 기대한다(AL-04·05·06·07·09 는 판정기 단위, AL-03 pipelineVariants·AL-08 recipientDoc). 문서 종류 시험 35건(파이프라인 경유)도 같은 기본값에 의존한다.
- 시사점: 감사 권고 교정(미제공→UNPROVEN)만 그대로 적용하면 정상정보 대량 보류·기존 기대 대량 실패가 발생한다. **호출부가 양성 신원 증거를 공급하는 경로와 기존 호환 경로를 분리**하는 정책 결정이 선행되어야 한다(기존 기대 변경 금지).

---

## 3. EXT-V227-06 — 미확정 두 표가 빈 문자열로 수렴해 `same-fact` 제거

### 3.1 직접 판정 반례
- 입력: 두 행(`index 0/1`, `name "공통투자조합"`, `amount 1,000,000,000`, `tableId 1/2`), 두 표 `{ tableId 1/2, signature "S", blockKey "B", section "", eventId: undefined }`, `fundingAmount null`.
- 관측: `duplicateGroups[0] = { classification:"same-fact", reason:"identical-table-block-same-section-and-event", tableIds:[1,2], keptTableId:1 }`, `rowDecisions [valid, duplicate]`, `keptIndexes [0]`, `tableNormalized true`.
- 판정식은 `meta.section ?? ""` / `meta.eventId ?? ""` 를 `"|"` 로 결합하므로 `undefined`·`""` 모두 같은 키 `"|"` 로 수렴한다.

### 3.2 변형표 (계약 대조)

| 입력 조건 | 관측 classification | 관측 dispositions | kept | 계약 해석 |
|---|---|---|---|---|
| 양쪽 미확정(undefined) [감사 반례] | **same-fact** | `[valid, duplicate]` | `[0]` | 🔴 미확정끼리 동일성 입증 — 금지 |
| 양쪽 미확정(빈 문자열, 리더 tableMeta 형태) | **same-fact** | `[valid, duplicate]` | `[0]` | 🔴 동일 |
| 한쪽만 확정(`sec-A/ev-1` vs 빈 값) | unresolved | `[hold-duplicate, hold-duplicate]` | `[0,1]` | 🟢 보존 |
| 양쪽 KNOWN 동일(`sec-A|ev-1`) | same-fact | `[valid, duplicate]` | `[0]` | 🟢 KNOWN==KNOWN 근거 있음 |
| 양쪽 KNOWN 다름(`sec-A/ev-1` vs `sec-B/ev-1`) | unresolved | `[hold-duplicate, hold-duplicate]` | `[0,1]` | 🟢 보존 |
| 양쪽 eventId KNOWN 동일·section 빈 값 | same-fact | `[valid, duplicate]` | `[0]` | 참고 — eventId 확정 동일이 근거 |
| 양쪽 알 수 없는 값(참고 없음) | — | — | — | (동일 메커니즘) |

### 3.3 종단 재현
- 합성 문서: 앞선 제목 없이 머리글 있는 동일 표 2개(각 `제3자배정 대상자/배정주식수(주)/납입금액(원)` + `공통투자조합 1,000,000 1,000,000,000`).
- 리더: 두 행 모두 읽음(`readerRecipientCount 2`), `tableMeta` 둘 다 `section:""`, `eventId:""`, `blockKey` 동일; 경계 결정 `[HEADER, START_NEW]`.
- 판정기: `duplicateGroups` same-fact → `rowDecisions [valid, duplicate]`, `keptIndexes [0]`, **최종 `structured.recipientDetails` 1행**.
- 정상 대조(앞에 `[제1회 유상증자 배정]`·`[제2회 유상증자 배정]` 제목이 각각 있어 사건이 확정히 다른 경우): 두 번째 표는 `SEPARATE` 로 읽지 않아 `duplicateGroups []`·final 1행(미확정 수렴 제거와 달리 제목 근거로 구분). 판정기 단위 KNOWN 다른 두 표는 `unresolved`·2행 보존(위 변형표).
- 부수 관찰: 같은 두 표에 대해 같은 실행에서 `same-fact`(표 서명 S) 와 `distinct-facts`(이름·금액 키) 그룹이 **동시에** 기록된다 — 같은 사실로 제거한다고 하면서 이름·금액 기준으로는 distinct-facts 를 덧붙이는 불일치.

---

## 4. EXT-V227-07 — AMT-12/TBL-05 중복 확인 및 CONT-01~08 검증 설계

### 4.1 AMT-12 ↔ TBL-05 비교 (기존 동결 45시험)

| 항목 | AMT-12 | TBL-05 |
|---|---|---|
| kind / 목표 | `recipientDocVariants` — 페이지 분할 후 단위 승계(연속성 입증 표에만 억원 승계) | `recipientDoc` — 페이지 분할 반복 머리글 표 정상 행 보존(START_NEW) |
| HTML SHA256 | `78c1d4d581b8e5bd899b07bbf5c899e6a683303564dd0bba9007c0abd8f26dc6` | **동일** |
| 표 수 / 표별 명시 대상자 머리글 | 2 / `[true, true]` | 2 / `[true, true]` |
| 표별 단위 표기 | 두 표 모두 `납입금액(억원)` | 동일 |
| 경계 결정 관측 | `[HEADER, START_NEW]` | `[HEADER, START_NEW]` |
| 관측 names / amounts | `[가상투자조합, 나상투자조합]` / `[1e9, 2e9]` | 동일 |

- **판정: 입력 중복 확정.** AMT-12 변형 HTML 과 TBL-05 HTML 이 완전 동일하다.
- 두 시험 모두 두 표에 각각 명시 머리글과 단위가 있어 `START_NEW` 로 처리된다 — **CONTINUE(머리글 없는 연속표 승계) 분기를 한 번도 거치지 않는다.** 연속표 승계 로직을 제거한 구현도 두 시험을 통과하며, 기존 45시험 중 머리글 없는 정상 연속표를 입력으로 가진 시험은 0건이다.

### 4.2 CONT-01~08 선동결 설계 (v8.21 §9) — `frozen-v821-spec.json`

| ID | 입력 요지 | 기대 |
|---|---|---|
| CONT-01 | 첫 표 억원(명시 머리글+10) → 연속표 머리글 없음(3열·`나상투자조합 2,000 20`) | 2행, `[1e9, 2e9]`, 둘째 표 `CONTINUE`(shape·column-count 근거) |
| CONT-02 | 첫 표 억원 + `[정관 변경 내역]` 동일 3열·숫자형 표 | 승계 금지, 1행, 둘째 표 `SEPARATE/UNRESOLVED` |
| CONT-03 | 첫 표 억원 → 머리글 없는 연속표 자체 `(단위: 백만원)` 선언 행 | 이전 억원 재사용 금지, 2행, 둘째 금액 20,000,000 |
| CONT-04 | 첫 표 억원 → 미확정(UNRESOLVED) 부기 표 경유 → 머리글 없는 동일 모양 표 | 승계 근거 재검증, 셋째 표 자동 승격 금지(`UNRESOLVED/SEPARATE`) |
| CONT-05 | `[제1회 사채 발행 배정]` 표 → `[제2회 사채 발행 배정]` 머리글 없는 동일 모양 표 | 다른 사건 승계 금지, 1행, `SEPARATE/UNRESOLVED` |
| CONT-06 | 첫 표 억원 → 둘째 표 셀 `20백만원` | 단위 충돌 → 둘째 금액 보류(null), 상태 HELD |
| CONT-07 | 연속표 승계 로직 제거 변이(`decideBoundary` 최종 CONTINUE→UNRESOLVED 또는 CONTINUE 분기 판독 제거) | 무변이 CONT-01 PASS → 변이 시 **CONT-01 FAIL**(판별력) |
| CONT-08 | 첫 표 억원 → 문맥 없는 동일 3열·숫자형 표(첫 칸 `구분` 역할 라벨) | 자동 승계 금지, 1행, `UNRESOLVED/SEPARATE` |

**v227 기준 사전 관찰** (선동결 해시 고정 후, 합격 판정 아님 — 대상 구현은 v2.2.8):

| ID | 결과 | 관측 요지 |
|---|---|---|
| CONT-01 | 기대 일치 | 2행 `[1e9, 2e9]`, `CONTINUE` |
| CONT-02 | 기대 일치 | 1행, `SEPARATE` |
| CONT-03 | **기대 불일치** | 1행만 판독 — 둘째 표의 `(단위: 백만원)` 행을 만나 `pushRecipientFromRow` 가 break(빈 금액 칸 + 3셀). 경계 로그는 `CONTINUE` |
| CONT-04 | **기대 불일치** | 미확정 표 경유 후 셋째 표가 첫 표의 `previousEvidence` 로 `CONTINUE` → 2행 승격(연속 근거 재검증 없음) |
| CONT-05 | 기대 일치 | 1행, `SEPARATE` |
| CONT-06 | 기대 일치 | 둘째 행 금액 null, `amountStatus HELD`(unit-conflict) |
| CONT-07 | 미실행(변이 설계 시험) | 변이 실행은 v2.2.8 구현 검증 단계 |
| CONT-08 | 기대 일치 | 1행, `UNRESOLVED`(same-column-count 만 있고 shape 미달) |

- 사전 관찰이므로 CONT-03·04 의 불일치는 v227 의 선동결 스펙 미충족 사실 기록이며, 스펙 기대를 v227 에 맞춰 바꾸지 않았다.

### 4.3 외부 참조 34시험 — 중복 대조·신규 선동결

- 대상: `OWN-01~08`(8) · `EVT-09~16`(8) · `PRF-01~10`(10) · `CONT-01~08`(8) = **34건**.
- 대조 코퍼스: 기존 동결 45시험(`frozen-spec.json`·`frozen-spec-v2.json`) · TG-00~15 · T3 84단언(6 합성 픽스처 14경로·계약 검사).
- **정확한 동입력·동기대 중복 0건 → 34건 전부 신규 선동결.** 인접 시험은 연결 근거만 남겼다:
  - OWN-05↔AL-08(같은 수탁자 다중 행—ROWSPAN 이름 열 아님) · OWN-06↔TBL-07(합계행—COLSPAN 없음) · OWN-07↔AMT-08(단위 불충분 0원 금지—병합 내부 빈칸 아님)
  - CONT-01↔AMT-12/TBL-05(명시 머리글 중복으로 공백) · CONT-02↔TBL-06(열 수 다른 표) · CONT-03↔AMT-07(일반 표 셀/머리글 충돌) · CONT-04↔TBL-04(미확정 표 뒤 명시 머리글 탐색) · CONT-06↔AMT-07 · CONT-08↔TBL-06
  - EVT-09↔TBL-01(변동내역 단일 표) · EVT-16↔AL-07(같은 블록·KNOWN 동일) · PRF-01↔AL-03~09(**충돌·호환 경로 분리 필요**) · PRF-02↔AL-10(금액 충돌) · PRF-04↔CPY-04(직렬화 판정 소실) · PRF-07↔TG-11~12 · PRF-10↔AMT-04
- `frozen-v821-spec.json` 구성: 34 테스트 각각 `id·group·unit·kind·verdictType(PRECOMMITTED)·required·basis·goal·input·expect·duplicateCheck`. 사후 기대 변경 금지 원칙.
- 기존 45시험 파일 SHA는 실행 전후 불변(§0 표). 원본 무수정.

---

## 5. 미실행·경계·한계

1. 34시험 중 OWN/EVT/PRF 는 **v2.2.8 구현 전 선동결 스펙**이며 v227 에서 실행하지 않았다(CONT 만 사전 관찰). 실행기는 v2.2.8 구현 트랙 소관.
2. CONT-07 변이(연속표 승계 제거)는 설계·변이 지점 명시만 했고 본 트랙에서 실행하지 않았다. v227 트리에서 실행할 수 있으나 대상 구현은 v2.2.8.
3. EXT-V227-05 의 `"BOGUS"` 행은 TypeScript 타입 밖 값의 런타임 참고 관측이다(정적 타입 유효 입력 아님).
4. 본 트랙은 판정기·리더 모듈의 직접·종단 관측이며, 운영 DB·공개 API·화면·발송은 다루지 않았다(트랙 E 소관).
5. `probe-v227.mjs` 와 소스 조사는 동결 v227 기준이며 v2.2.8 변경은 포함하지 않는다.

## 6. 변경·삭제 확인

- 동결 산출물(v227 dist·probe·frozen-spec 45시험) SHA 실행 전후 동일, `/workspace/dart` HEAD 무변경.
- 임시 작업 `/workspace/.tmp/d03_v821_cde/` 는 제출·검증 후 삭제(종료 확인).
- 이 폴더 `SHA256SUMS.txt` 는 비순환(자기 자신 제외)으로 생성·`sha256sum -c` 검증.
