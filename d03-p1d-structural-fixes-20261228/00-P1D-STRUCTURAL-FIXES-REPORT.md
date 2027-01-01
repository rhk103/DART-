# D-03 P1-D — 구조 결함 반례 및 격리 최소 교정 보고

- 작성: 2026-12-28 (Asia/Seoul) · 단일 격리 담당
- 승인 근거: **`DART 외부 독립 기술감사 v8.29` §6 · §11 [4]** (2026-12-28 10:35 KST, hk 승인)
- 범위: `P0D-FIND-01~07` · `D03-FU-01~03` · `EXT-P0D-01`, 관련 동등 구현체·형제 필드·상하류 경로
- 격리 사본: `/workspace/.tmp/d03_p1d_fix/dart` (P1-A 동결 검증 트리 `/workspace/.tmp/d03_p1a_auths_verify` 와 완전 분리, 읽기·쓰기 0). 기준선 대조용 사본 `/workspace/.tmp/d03_p1d_fix/dart-baseline` (AUTH-S). **작업 종료 시 두 임시 트리와 임시 하네스·결과물을 삭제했다**(§8).
- 기준선(무변경): 제품 저장소 `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`** · 기준 트리 = 제품 HEAD + `d03-p0a-repro-audit-20261228/cumulative-diff-from-product-head.patch` (53파일) = AUTH-S(S8). 기준 소스 지문: `service.ts 5d7c4dea…` · `recipient-projection-authority.ts 15beb244…` · `structured-context.ts e7ba5b71…` · `guards.ts cb8abafc…` · `internal-decisions.ts 97fde4bf…` · `dart-client.ts bb58d1b3…`, `dart-client` dist `8b21e1b3…`(789,446 B 시점 → 본 사본 빌드 789,446 B와 일치).
- 산출물 폴더: `/workspace/downloads/d03-p1d-structural-fixes-20261228/`
  - `00-P1D-STRUCTURAL-FIXES-REPORT.md` (본 보고서)
  - `p1d-from-auths.patch` (AUTH-S 기준 · 11파일 +1,059/−156 · `git apply --check` OK)
  - `counterexamples-before-after.json` (반례 14건 전후 대조·지문·외부 관측·변이·회귀)
  - `telegram-render-capture.json` (실발송 없이 최종 생성 텔레그램 문자열·요약 전후 캡처)
  - `policy-decisions-needed.md` (공개 API/화면·표기·업무 규칙 정책 결정 필요 항목)
  - `results/` — `auth-s-observation-p1d.json` · `auth-01-04-p1d.json` · `rc2-safety-p1d.json` · `p1d-mutations.json` · `golden63-p1d-compare.json` · `telegram-capture-{baseline,fixed}.json`
  - `logs/` — `p1d-before-test.log` · `p1d-after-test.log` · `node-test-fixed.log` · `tsc-fixed.log`
  - `SHA256SUMS.txt` (비순환 — 자기 자신 제외 전 항목)

---

## 0. 결론 요약

| ID | 항목 | 결과 | 핵심 교정 |
|---|---|---|---|
| **EXT-P0D-01 · P0D-FIND-01** | 신규 레코드 사건·회차 정체성 오염 + 자기강화 순환 | **반례 재현 → 교정 → PASS** | `RoundEvidence`/`RoundAuthority`(mayEstablishIdentity/mayReplaceIdentity/mayPublishAsCurrent) 도입. 미입증 회차(`body`·출처 미표기·미등록)는 신규 레코드에서 `extractedEventId` 를 `unknown-round` 로 저장하고 `issueRound`·`exactIssuanceName` 의 현재 회차 표기를 보류(값·근거는 marker 보존). 다음 재수집은 가족 불일치→`UNRESOLVED_HOLD` 로 자기강화 차단, 정본 회차 확인 시 `PRIMARY_EVENT_REPROJECTION` 정상 교정. 대상자·금액 등 정상 데이터는 유지 |
| **D03-FU-01** | 미표기·미등록 `roundProvenance` 재투영 승인 | **반례 재현 → 교정 → PASS** | 회차 교체 권한은 정본 출처 집합(`title·seq_no·table·previous_cell·price_adjustment`)만. `body`·missing(null/undefined/빈 문자열)·미등록 문자열은 `UNPROVEN` → `UNRESOLVED_HOLD` |
| **D03-FU-02** | 제목 같은 줄 검사 `\s*` 줄바꿈 소비 | **반례 재현 → 교정 → PASS** | `titleLineRound` 정규식의 날짜 뒤 공백을 `[ \t]*` 로, 캡처를 `[^|\r\n]` 로 제한. 줄바꿈 너머 회차는 `body` 출처로 강등(회차 값 자체는 불변) |
| **D03-FU-03** | `table·previous_cell·price_adjustment` 출처가 항상 현재 사건 정본은 아님 | **반례 재현 → 교정 → PASS** | 현재 구역 HTML(`currentMainDoc`)에서 같은 리더로 재확인해 과거 인용(Z90-2·U·C) 구역 표 회차는 `table` 출처를 `body` 로 강등. 현재 구역 표/역순칸/가액조정은 정본 유지(대조군 PASS) |
| **P0D-FIND-02** | 텔레그램 `firstRowStatus` dead guard + 상태 유실 | **반례 재현 → 교정 → 캡처 검증 PASS** | `aggregateRecipients` 가 `amountStatus` 보존·정규화, 대상자 전원 상태 검사, 보류 행 필터 제외 방지(이름·관계 보존), 보류 존재 시 조달총액 폴백·부분합 `전체 조달규모의 X%` 비율 금지. 형제 `formatInvestorSummary` 도 동일. 단일 HELD 반례: before `투자 200.0억 원 (100.0%)` 재기입 → after 금액 없음 |
| **P0D-FIND-03** | `[첨부정정]` 상속 후 금액 상태 우회 | **반례 재현 → 교정 → PASS** | 공통 금액 투영기 `projectRecipientAmountStatus` 를 `parse/recipient-projection-authority.ts`(SSOT)로 이동, 상속된 `recipientDetails` 도 원천의 물리 키·`recipientAllocation` 판정으로 다시 투영(HELD/CONFLICT·null·`amountCandidates`) |
| **P0D-FIND-04** | 세력지도 백필 병합 덮어쓰기·관계 소실 | **반례 재현 → 교정 → PASS** | 병합에서 보류 행의 `amountStatus`·`investmentAmount=null` 보호(숫자 금액 덮어쓰기 차단), 그래프는 HELD/CONFLICT 대상자도 관계 유지(금액만 null). 정상 이름·관계 삭제 금지 준수 |
| **P0D-FIND-05** | 정정 비교가 `amountStatus` 무시 | **반례 재현 → 교정 → PASS** | 비교 정규화 값에 `amountStatus` 포함(HELD/CONFLICT/미기재 구분), 표시 라벨 `금액 보류`/`금액 충돌`. `HELD↔CONFLICT`, 미기재↔HELD 모두 변경으로 표시 |
| **P0D-FIND-06** | 관리자 추출 정정 일관성 미검증 | **반례 재현 → 교정 → PASS** | `validateAmountStatusConsistency` 신설(상태 어휘·보류 행 investmentAmount null·amountCandidates 대응·상태 일치·후보금액 형식) → `POST /admin/reports/:id/extraction-corrections` 400 차단(`amountStatusIssues`) |
| **P0D-FIND-07** | UI 상태 라벨 부재 | **미구현(정책 대기)** | 공개 API/화면 정책 결정 항목 — `policy-decisions-needed.md` §1 에 대안·영향도 정리(A 관리자 인스펙터 배지만 권장, B 공개+OpenAPI 별도 승인) |

**검증 요약**
- 반례 14건(결함 12 + 대조군 2): 기준선 빌드 **12 FAIL·2 PASS** → 교정 빌드 **14 PASS** (`logs/p1d-before-test.log` / `p1d-after-test.log`).
- 신규 변이 8개 **8/8 KILLED**, 전부 원복 지문 일치(`results/p1d-mutations.json`).
- `tsc --noEmit` **exit 0**.
- 전체 `node --test`: **1,303 tests · 1,242 pass · 59 fail · 2 skip** = AUTH-S 문서 기준(1,289·1,228·59·2) + 신규 시험 14건 전부 PASS. **신규 실패 0**, 실패 59건은 P0-D `NODE-59` 와 동일(DB-54 + #418·#462·#467·#862·#1072).
- 외부 동결/기존 관측: **AUTH-S01~03 12/12** · **AUTH-01~04·B05·A04c 6/6 케이스(14/14 변형 + 1/1)** · **RC2 안전성 16/16** · 골든63 공개 structured **changedDocs 0**(63/63 필드 해시 동일, 키 순서 동일).
- `REP-05A` 는 합성 decision 에 회차 출처를 주지 않아 구 계약에서 REPLACE 를 기대했으나, D03-FU-01 교정에 따라 `UNRESOLVED_HOLD` 로 바뀌었다(내부 계약 변경 영향 — §4.3, 정책 결정 아님).

---

## 1. 격리 기준선·경계

| 항목 | 값 |
|---|---|
| 제품 저장소 | `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · 변경 0 (`?? BLOCKED.md`, `?? reports/` 기존 untracked 그대로) |
| 격리 기준 트리 | `git archive HEAD` + `cumulative-diff-from-product-head.patch` 1회 적용 → `0e8d300`(AUTH-S). 주요 파일 sha256 6/6 일치, `dart-client` dist `8b21e1b3…` 일치 |
| 교정 격리 트리 | `/workspace/.tmp/d03_p1d_fix/dart` (기준선 커밋 + P1-D 변경 11파일). 산출 패치 `p1d-from-auths.patch` sha256 `cde28d59…` (102,903 B) — 깨끗한 AUTH-S 트리에서 `git apply --check` OK, 적용 후 11파일 sha256 11/11 교정 트리와 일치 |
| 금지 경계 | 제품 저장소·GitHub·CI 쓰기 0 · 운영 DB 접속/조회/쓰기 0 · 외부 수집·viewer 요청 0 · 실발송 0(텔레그램은 순수 `renderDisclosure`·mock 하네스 `processReport` 만) · Gemini/Codex 0 · 기존 동결 패키지 무수정 · 공개 API 계약·`invariants`·`issuanceResult.status` 무변경 |
| 하네스 경계 | mock-db(쓰기 호출 시 예외, processReport 의 설정 우회만 환경 폴백) · `globalThis.fetch` 즉시 거부 · processReport `allowAiSummary:false` · 외부 응답 0 |

---

## 2. 항목별 반례 → 구조적 원인 → 최소 교정

### 2.1 EXT-P0D-01 & P0D-FIND-01 — 최초 생성 사건·회차 정체성 오염과 자기강화 순환

**반례(실제 코드 경로)**
- 합성 전환사채 발행결정 원문: 제목 회차 없음 · `SEQ_NO` 없음 · `사채의 종류…회차` 표 없음 · 본문에 과거 `제3회` 설명만 존재 → 실제 판독기 `roundProvenance="body"`, `issueRound="3회"`, `eventId=event:20261227900101:debt_issuance:CB:3회:CURRENT:cb`.
- `processReport`(NEW_RECORD, 하네스 mock-db) 및 같은 초안으로 `applyParsedStructuredToExtracted(..., {recordLifecycle:"NEW_RECORD"})` 실행:
  - **before**: `extractedEventId=…:3회:…` · `issueRound="3회"` · `exactIssuanceName="제3회 무기명식 이권부 전환사채"` · 정형 요약·텔레그램 회차 헤더 `(제3회차)`·명칭에 `제3회` 유출(`telegram-render-capture.json` before).
  - **자기강화**: 그 저장본(사건ID 3회)에 같은 원문을 다시 적용(`EXISTING_RECORD`) → `SAME_DOCUMENT_SAME_EVENT` → `SAME_EVENT_REFRESH` → **REPLACE**(`replaced:true`) — 본문 오인 회차가 동일 사건 정체성으로 굳는다.
- **after**: 저장은 `extractedEventId=…:unknown-round:CURRENT:cb`, `issueRound=null`, `exactIssuanceName=null`(이후 일반명 `전환사채 발행결정`), 대상자 `[투자자B]`·조달금액·문서ID 유지, 내부 `recipientProjectionMarker` 에 `roundEvidence{value:"3회",provenance:"body",eventScope:"UNKNOWN",confidence:"UNPROVEN"}` · `roundAuthority{mayEstablishIdentity:false,mayReplaceIdentity:false,mayPublishAsCurrent:false}` · `withheldRoundIdentity:"3회"` 보존. 요약·텔레그램 `3회` 미표현.
  - 다음 재수집: `SAME_DOCUMENT_OTHER_EVENT` → `UNRESOLVED_HOLD`(replaced false, 저장본 유지).
  - 정본 회차(`제3회차` 제목) 재파싱: `SAME_DOCUMENT_OTHER_EVENT` → `PRIMARY_EVENT_REPROJECTION` → **REPLACE**로 `…:3회:…`, `issueRound="3회"`, 새 대상자로 정상 교정.
- 대조군: 제목 정본 회차가 있는 신규 레코드는 종전대로 `issueRound="3회"`·`eventId …:3회` 저장(PASS before/after) — 본문 회차 일괄 삭제 아님. 회차 값 자체는 파서·공개 structured 에서 삭제하지 않는다(골든63 changedDocs 0).

**교정(`parse/recipient-projection-authority.ts` · `service.ts`)**
- `RoundEvidence{value,provenance,eventScope,confidence}` · `RoundAuthority{mayEstablishIdentity,mayReplaceIdentity,mayPublishAsCurrent}` · `AUTHORITATIVE_ROUND_PROVENANCES` · `deriveRoundEvidence()` · `deriveRoundAuthority()` · `withholdRoundToken()` 신설.
- `deriveProjectionAuthorityMode` 가 판정 결과에 `roundEvidence`·`roundAuthority` 를 함께 돌려준다. `incomingPrimaryEventEvidence` 는 정본 출처가 확인된 구체 회차만 proven(§2.2).
- `applyStructuredFields`: 신규 레코드(`NEW_RECORD`·`ANONYMOUS_RECORD_FILL`)에서 `mayEstablishIdentity=false` 인 구체 회차는 (a) 저장 `extractedEventId` 의 회차 토큰을 `unknown-round` 로 치환, (b) `issueRound` 가 그 회차면 null, (c) `exactIssuanceName` 이 그 회차 표기를 포함하면 null, (d) 근거·권한을 marker 에 기록. `buildSeparateRecordFromSource` 도 같은 규칙 적용.
- 회차 개념 없음/미확정 토큰(`no-round`·`unknown-round`·`mixed-round`)은 구체 회차 주장이 아니므로 종전 계약 유지(저장 자체를 막지 않음). `unknown-round`/`mixed-round` 재투영은 기존 검사가 차단.
- 근거 있는 본문 회차는 향후 `RoundEvidence.eventScope/confidence` 승격으로 확장 가능(정책 결정 항목 — `policy-decisions-needed.md` §3).

### 2.2 D03-FU-01 — 미표기·미등록 회차 출처의 재투영 승인

**반례**: 저장 1회 A + 유입 사건ID `event:20261227900101:debt_issuance:CB:3회:CURRENT:cb`(CURRENT·COMPLETE_NONEMPTY·완전 읽기)에서 `roundProvenance` 를 각각 `undefined`, `null`, `""`, `"legacy-unknown"`, `"BODY"`, `"Title"` 로 둔 합성 판정 → **before**: 모두 `PRIMARY_EVENT_REPROJECTION`·`replaced:true`(기존 A 삭제·3회 혼입) → **after**: 모두 `UNRESOLVED_HOLD`·`replaced:false`(A 보존, 사건ID 1회 유지). 대조군 `"seq_no"` 는 `PRIMARY_EVENT_REPROJECTION`·REPLACE PASS.

**교정**: `incomingPrimaryEventEvidence` 가 `deriveRoundEvidence` 로 정본 출처 집합(`title`·`seq_no`·`table`·`previous_cell`·`price_adjustment`)만 `PROVEN` 으로 본다. `body` 는 종전 사유(`incoming-primary-round-body-fallback-unproven:<토큰>`), 미표기·미등록은 `incoming-primary-round-provenance-unproven:<출처|missing>:<토큰>`. `deriveProjectionAuthorityMode` 도 `roundAuthority.mayReplaceIdentity` 를 함께 확인(이중 방어).

### 2.3 D03-FU-02 — `title` 같은 줄 경계

**반례**: `<P>(2026.12.27)</P><P>(제2회차) 주요사항보고서(전환사채권발행결정)</P>…` — 표지 날짜가 줄 끝이고 회차는 다음 줄 제목. **before**: `documentHeaderTitle`·`titleLineRound` 의 `\)\s*` 가 줄바꿈을 소비해 `roundProvenance="title"` → 저장 1회에 `PRIMARY_EVENT_REPROJECTION`·REPLACE. **after**: `titleLineRound` 가 같은 줄만 보아 null → `roundProvenance="body"`, `issueRound` 값은 `"2회"` 그대로 → `UNRESOLVED_HOLD`·보존.

**교정**: `structured-context.ts` `titleLineRound` 두 정규식의 날짜 뒤 공백을 `[ \t]*`, 캡처를 `[^|\r\n]{0,300}` 로 제한.

### 2.4 D03-FU-03 — `table`·`previous_cell`·`price_adjustment` 의 현재 구역 귀속

**반례**: 현재 전환사채 발행결정 문서에 정본 회차가 없고, 과거 인용 구역 `[주요사항보고서(전환사채권발행결정) (2024.03.15)]` 안에 `사채의 종류|전환사채|회차|5` 표가 있는 문서. **before**: 전 문서 스캔이 과거 표에서 회차 5를 읽어 `roundProvenance="table"` → 재투영 REPLACE(기존 A 삭제). **after**: `currentMainDoc`(Z90-2·U·C 행 제거)에서 같은 리더로 재확인 결과 현재 구역 표에 해당 회차 없음 → `body` 로 강등 → `UNRESOLVED_HOLD`·보존(`issueRound` 값 `"5회"` 불변). 대조군(현재 구역 발행조건 표 회차 2 + 본문 과거 제1회)은 `table` 유지·REPLACE PASS.

**교정**: `structured-context.ts` — `scanBondTermsTable`·`readReversedRoundCell` 리더를 현재 구역 HTML 재확인에도 재사용(복제 금지). `tableRoundInCurrentScope` · `reversedRoundCellInCurrentScope` · `priceAdjustmentRoundInCurrentScope`(현재 구역 `extractPriceAdjustment` 재확인)를 통과할 때만 `table/previous_cell/price_adjustment` 출처 유지, 아니면 `body` 강등. 상세 회차(`detailedRoundKey`) 분류에도 같은 가드 적용. 공개 structured 값 변경 0(골든63 0).
- 한계: 과거 인용(Z90-2)이 아닌 재무주석 등 비인용 구역의 타 증권 표를 구분하는 문맥 규칙은 별도 판정 설계가 필요하다(잔여 관찰 — §7).

### 2.5 P0D-FIND-02 — 텔레그램 dead guard·상태 유실

**반례·캡처(`telegram-render-capture.json`)**
1. 단일 대상자 `보류투자조합` `investmentAmount:null, amountStatus:"HELD"`(`amountCandidates` 없음), `fundingAmount 200억`:
   - before: `• 보류투자조합 · 투자 200.0억 원 (전체 조달규모의 100.0%)` — **dead guard**: `aggregateRecipients` 가 `amountStatus` 를 버려 `firstRowStatus` 가 항상 `""` → 조달총액 폴백이 보류 행에 확정 금액을 다시 채움. CONFLICT 도 동일.
   - after: `• 보류투자조합` (금액 없음).
2. 다대상자 A 100억 정상 · B HELD(null) · C 20억 정상, `fundingAmount:null`:
   - before: B 행은 금액·지분율 null + 비보류 필터에 걸려 **이름·관계가 삭제**됨. A `투자 100.0억 원 (전체 조달규모의 83.3%)` · C `투자 20.0억 원 (전체 조달규모의 16.7%)` — 부분합 120억을 전체 조달규모로 표현.
   - after: `• 정상투자조합A · 투자 100.0억 원`(비율 없음) · `• 정상투자조합C · 투자 20.0억 원` · `• 보류투자조합 (회사와의 관계: 계열회사)` — 정상 금액 유지·보류 행 이름/관계 보존·부분합 비율 제거.
3. 본문 회차 유출: before 요약 `…제3회 무기명식 이권부 전환사채를 통해…`, 텔레그램 제목 `(제3회차)`·명칭 `제3회 …` → after 요약 `…전환사채 발행결정을 통해…`, 텔레그램 `3회` 미표현.

**교정**
- `renderers/shared.ts`: `AggregatedRecipient.amountStatus` 추가, `aggregateRecipients` 가 공개 상태(HELD|CONFLICT, 구 4상태·미등록은 HELD 정규화)를 보존·병합(CONFLICT 우선). 보류 상태 행은 숫자 금액이 들어와도 `investmentAmount=null` 로 둔다. `formatInvestorSummary` 도 보류 상태 행 합산 제외·비율 미표현·이름 유지.
- `renderers/index.ts`: 보류 행을 다대상자 필터에서 제외하지 않음. `heldAmountSingle = recipients.some(이름∈heldAmountNames) || hasDisputedRecipient(전원 상태 검사)` — 첫 행만 보지 않음. 보류가 있으면 대상자 합 기반 `totalFundingAmount` 생성 금지(조달총액 폴백·비율 계산 차단). 정상 금액은 유지.
- 부분합 문구 정책(명시 라벨 등)은 `policy-decisions-needed.md` §2.

### 2.6 P0D-FIND-03 — `[첨부정정]` 상속 후 상태 우회

**반례**
1. 실제 판독기: ROWSPAN 공유 금액 2행 → `recipientAllocation` 판정 `GROUP_TOTAL`(보류 HELD 대상). `[첨부정정]` 대상지에 `inheritAttachmentCorrectionValues` 실행 → **before**: 상속 행 2개에 `amountStatus` 없음·`amountCandidates` 없음. **after**: 두 행 `amountStatus:"HELD"`, `investmentAmount:null`, `amountCandidates` 2건(ownership `GROUP_TOTAL`, 물리 키·reasonCodes 보존).
2. 합성 원천: 행 `investmentAmount:5,000,000,000` + 판정 `CONFLICT` → **before**: 상속 행에 숫자 5,000,000,000 이 확정 금액처럼 남고 상태 없음. **after**: `investmentAmount:null`, `amountStatus:"CONFLICT"`, `amountCandidates[0].candidateAmount=5,000,000,000`.

**교정**: `projectRecipientAmountStatus` 와 관련 타입을 `parse/recipient-projection-authority.ts` 로 이동(service·첨부정정 상속 공통 SSOT — 로직 복제 금지). `attachment-inheritance.ts` `copyEmptyCoreValues` 가 `recipientDetails` 를 채웠을 때, 복제 전 원천 행의 물리 키(`recipientRowKeyOf`)와 `internalDecisionsOf(source)?.recipientAllocation` 으로 같은 투영기를 재실행한다. 판정 없는 원천(기존 시험 픽스처 등)은 종전대로 무변경.

### 2.7 P0D-FIND-04 — 세력지도 백필 덮어쓰기·관계 소실

**반례**
1. 병합: 기존 `{보류투자조합, investmentAmount:null, amountStatus:"HELD", representative:"김대표"}` + fresh `{investmentAmount:5,000,000,000, representative:null}` → **before**: fresh 우선 `{...existing,...fresh}` 로 `investmentAmount=5,000,000,000` + `amountStatus:"HELD"` 모순 상태(상태 ④). **after**: `investmentAmount:null`·`amountStatus:"HELD"`·`representative:"김대표"`·기존 `amountCandidates` 보존.
2. 그래프: 전환사채 발행결정 행의 `recipientDetails=[{보류투자조합, investmentAmount:null, amountStatus:"HELD"}]` → **before**: `powerMapRelations` 가 `amount===null && shareCount===null` 로 `continue` → 관계 0건(정상 이름·관계 삭제). **after**: `bond_purchase` 관계 1건 유지, `amount:null`.

**교정**: `power-map-backfill.ts` `powerMapRecipientsMerge` — 기존/fresh 어느 쪽이든 보류 상태면 기존 보류 상태를 보존하고 `investmentAmount`·`saleAmount`·`acquisitionAmount` 를 null 로 고정(테스트용 `powerMapExtractedMerge` export). `power-map-graph.ts` — 보류 상태(HELD/CONFLICT/구 4상태) 대상자는 금액·주식수가 null 이어도 관계를 유지(금액 재산출 없음).

### 2.8 P0D-FIND-05 — 정정 비교 상태 미비교

**반례**: 원본 `투자자A (investmentAmount:null, amountStatus:"HELD")` → 정정 `투자자A (null, "CONFLICT")`.
- **before**: `nonEmptyRecipientValue` 가 `{name, investmentAmount}` 만 만들어 `comparableKey` 동일 → `changedFieldCount 0`(상태 변경 미표시).
- **after**: `changes` 에 `recipientDetails`(`발행 대상 상세`) before `투자자A (금액 보류)` → after `투자자A (금액 충돌)`. 미기재(상태 없음)↔HELD 도 before `투자자A` → after `투자자A (금액 보류)` 로 표시.

**교정**: `correction-comparison.ts` `nonEmptyRecipientValue` 가 이름별 금액 상태(CONFLICT 우선, HELD/구 4상태→HELD)를 정규화 값에 포함. `formatComparable` 이 `금액 보류`/`금액 충돌` 라벨 표시(금액 있으면 `금액 · 라벨`). 상태 키 없는 기존 행은 종전 표기.

### 2.9 P0D-FIND-06 — 관리자 추출 정정 일관성

**반례**: `recipientDetails:[{name:"A", investmentAmount:100, amountStatus:"HELD"}]`, 미등록 상태 `"PENDING"`, `amountStatus` 만 있고 `amountCandidates` 없음, 후보 상태(`HELD`)↔행 상태(`CONFLICT`) 불일치 — **before**: 검사 없음(`applyGuards:false`) → 그대로 저장 가능. **after**: `validateAmountStatusConsistency` 가 각각 오류 메시지 반환, 유효 입력은 `[]`.

**교정**: `parse/recipient-projection-authority.ts` 에 `validateAmountStatusConsistency` 신설. `routes/admin/reports.ts` `POST /admin/reports/:id/extraction-corrections` 에서 본문 최소 검증 직후 실행, 위반 시 400 `{error:"금액 상태 일관성 오류: …", amountStatusIssues:[…]}`. 규칙: ① `amountStatus` 는 HELD·CONFLICT·구 GROUP_TOTAL·EVENT_TOTAL 만 ② 보류 상태 행의 `investmentAmount` 는 null/부재 ③ `amountCandidates` 항목 상태는 HELD|CONFLICT·candidateAmount 는 null/유한수·대응 행 존재·행 상태와 공개 상태 일치·모든 보류 행에 대응 근거 존재.

### 2.10 P0D-FIND-07 — UI 상태 라벨 부재

코드 변경 없음. `inspector-model.ts` `RecipientGroup` 에 상태 전달 없음, `disclosure-inspector.tsx` `recipientAmount` 는 '—'/지분율, `portal-instrument.ts` `recipientRows` 는 `investmentAmount` 만 사용(미호출 함수), `source-relation-record.ts` 금액 null 미표시, OpenAPI 자유 객체뿐 — 대안·영향도는 `policy-decisions-needed.md` §1·§4.

---

## 3. 변경 파일·diff

`p1d-from-auths.patch` (AUTH-S 기준, 11파일 **+1,059 / −156**, sha256 `cde28d5924e3f12419b831915fb54bbf0a2152caccc4fdc909cacd9272cc7d5a`, 102,903 B).

| 파일 | 변경 요지 | sha256 (교정 후) |
|---|---|---|
| `artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts` | RoundEvidence·RoundAuthority·deriveRoundEvidence·deriveRoundAuthority·withholdRoundToken, `incomingPrimaryEventEvidence` 정본 출처 화이트리스트, authority verdict 에 roundEvidence/Authority 반환, `projectRecipientAmountStatus`+타입 이전(SSOT), `validateAmountStatusConsistency` 신설 | `c296c08f…` (47,439 B) |
| `artifacts/api-server/src/dart-bot/parse/structured-context.ts` | FU-02 `titleLineRound` 같은 줄 경계, FU-03 `scanBondTermsTable`/`readReversedRoundCell` 리더 추출 + 현재 구역 재확인(`tableRoundInCurrentScope`·`reversedRoundCellInCurrentScope`·`priceAdjustmentRoundInCurrentScope`) | `f9766b97…` (43,359 B) |
| `artifacts/api-server/src/dart-bot/service.ts` | 공통 투영기 import 로 전환, 신규 레코드 미입증 회차 정체성·표시 보류(`withholdRoundToken`·issueRound/exactIssuanceName 보류·marker 근거), 별개 레코드 동일 가드, marker `roundEvidence/roundAuthority/withheldRoundIdentity` | `ce3ed4db…` (558,356 B) |
| `artifacts/api-server/src/dart-bot/attachment-inheritance.ts` | 상속 recipientDetails 원천 물리 키·판정으로 공통 투영기 재실행 | `1fa1caf4…` (16,895 B) |
| `artifacts/api-server/src/dart-bot/renderers/shared.ts` | `AggregatedRecipient.amountStatus`·정규화/병합, 보류 행 금액 null, `formatInvestorSummary` 보류 처리·부분합 비율 제거 | `afae3d6d…` (45,780 B) |
| `artifacts/api-server/src/dart-bot/renderers/index.ts` | 보류 행 필터 제외 방지, 전원 상태 검사(`hasDisputedRecipient`), 보류 시 조달총액 합산 폴백 금지 | `375b3455…` (46,101 B) |
| `artifacts/api-server/src/dart-bot/power-map-backfill.ts` | 병합 보류 금액·상태 보호, `powerMapExtractedMerge` export | `a067bba8…` (42,078 B) |
| `artifacts/api-server/src/dart-bot/power-map-graph.ts` | 보류 대상자 관계 유지(금액 null) | `4af7116d…` (235,671 B) |
| `artifacts/api-server/src/dart-bot/correction-comparison.ts` | 비교 키에 `amountStatus` 포함, `금액 보류`/`금액 충돌` 표시 | `17f7093b…` (39,266 B) |
| `artifacts/api-server/src/routes/admin/reports.ts` | 추출 정정 400 일관성 차단(`amountStatusIssues`) | `10e9fe88…` (84,079 B) |
| `artifacts/api-server/test/d03-p1d-structural-fixes.test.mjs` | 신규 반례·대조군 시험 14건 | `b9d60c9e…` (31,335 B) |

빌드 산출(교정): `dart-client.mjs` `27e42a0d0f2c95ea3ddd2a7e233d4fe35a8a53bcf593681b2e9f1890eed32c7b` (790,907 B — `structured-context.ts` 출처 판정 변경으로 기준선 `8b21e1b3…` 에서 변동, 공개 structured 는 골든63 changedDocs 0) · `service.mjs` `5a76a5e0f7324ce09277fdce7080e32b56632fde46b023a29fc672d3194ff124` (3,021,277 B). 기준선 사본 빌드: `dart-client 8b21e1b3…`(동결값 일치) · `service 90abc9e96908c73309f884776f1aaaf52a6cb56bf4f7a5f78c00c2086adc996f`(빌드 경로·스탬프 의존 — P0-A 동결 `9549d1ed…` 와 같은 원인).

---

## 4. 검증 결과

### 4.1 반례 시험 전후 대조 (`counterexamples-before-after.json` · `logs/`)
- 시험 파일: `test/d03-p1d-structural-fixes.test.mjs` (14건 — 결함 반례 12 + 대조군 2). 동일 파일·동일 단언을 기준선(AUTH-S) 빌드 dist 와 교정 빌드 dist 에서 각각 실행.
- **before: 14 tests · 2 pass · 12 fail** (`logs/p1d-before-test.log`) — 대조군 2건(P1D-01c·P1D-FU03 대조군)은 기준선에서도 PASS.
- **after: 14 tests · 14 pass · 0 fail** (`logs/p1d-after-test.log`).
- 전후 항목: P1D-01a · 01b · 01c(대조) · FU01 · FU02 · FU03 · FU03 대조 · FIND02a · FIND02b · FIND03 · FIND04a · FIND04b · FIND05 · FIND06.

### 4.2 전체 회귀·외부 관측
| 검증 | 결과 | 근거 |
|---|---|---|
| `tsc -p tsconfig.json --noEmit` | **exit 0** | `logs/tsc-fixed.log` (빈 로그) |
| 전체 `node --test` | **1,303 · 1,242P · 59F · 2skip · 144.0s** | `logs/node-test-fixed.log`. AUTH-S 문서 기준 `1,289 · 1,228 · 59 · 2` + 신규 14건 PASS = 정확히 1,303/1,242/59. **신규 실패 0**, 실패 이름 집합은 P0-D `NODE-59`(DB-54 + #418·#462·#467·#862·#1072)와 동일 |
| AUTH-S01~03 (동결 관측기, 원문→판독기→저장 경로) | **12/12** (S01 4/4 · S02 4/4 · S03 4/4) | `results/auth-s-observation-p1d.json` |
| 기존 AUTH-01~04 · B05 · A04c (동결 관측기) | **6/6 케이스** — AUTH-01 3/3 · 02 2/2 · 03 2/2 · 04 4/4 · B05 4/4 · A04c 1/1 (합 16/16 변형) | `results/auth-01-04-p1d.json` |
| RC2 안전성 16 | **16/16** (A 4/4 · B 4/4 · C 3/3 · D 5/5) | `results/rc2-safety-p1d.json` |
| 골든63 공개 structured 전 필드 해시(기준선 ↔ 교정 dist) | **63/63 문서 · changedDocs 0 · keyOrder 동일** | `results/golden63-p1d-compare.json` |
| `p1d-from-auths.patch` | AUTH-S 깨끗한 트리 `git apply --check` OK · 적용 후 11파일 sha 11/11 일치 | 본 보고 §1 |
| 공개 투영 번들 지문 | `public-projection-v228rc2.mjs` `ec7ac80f…` = 기준선과 동일(public.ts 무변경) | 하네스 번들 빌드 |

### 4.3 REP-05A 영향(내부 계약)
- `observe-auth.mjs` 의 `REP-05A` 는 합성 decision(`extractedEventId=event:doc-1:…:2회`, `roundProvenance` 없음)으로 REPLACE 를 기대하도록 사전 단계에서 만들어진 보조 관측이다. D03-FU-01 교정으로 **출처 미상 회차는 재투영 권한 없음**이 되어 `UNRESOLVED_HOLD`(기존 사건 보존)로 결과가 바뀐다. `REP-05` 원본은 종전부터 `EXPECTATION_CONFLICT`, `REP-05B1/B2`(권한 부족 보존)는 통과한다.
- 이는 v8.29 §6.1("출처가 미상이라는 이유만으로 적극적인 사건 정체성 생성·교체 권한을 부여해서도 안 된다")을 그대로 적용한 의도된 계약 변화이며, 동결된 제품 시험 기대값은 수정하지 않았다.

### 4.4 신규 변이 8종 (`results/p1d-mutations.json`)
| 변이 | 대상 | 내용 | 결과 |
|---|---|---|---|
| P1D-MUT-01 | `recipient-projection-authority.ts` | `deriveRoundAuthority` 를 항상 true(권한 무력화) | **KILLED** (2 tests) |
| P1D-MUT-02 | `structured-context.ts` | `titleLineRound` 날짜 뒤 `\s*` 로 되돌림 | **KILLED** (1) |
| P1D-MUT-03 | `renderers/index.ts` | `heldAmountSingle` 에서 `hasDisputedRecipient` 제거 | **KILLED** (1) |
| P1D-MUT-04 | `attachment-inheritance.ts` | 상속 후 금액 상태 재투영 제거 | **KILLED** (1) |
| P1D-MUT-05 | `power-map-backfill.ts` | 보류 금액 병합 보호 제거 | **KILLED** (1) |
| P1D-MUT-06 | `correction-comparison.ts` | 비교 값에서 `amountStatus` 제거 | **KILLED** (1) |
| P1D-MUT-07 | `recipient-projection-authority.ts` | `validateAmountStatusConsistency` 무력화 | **KILLED** (1) |
| P1D-MUT-08 | `power-map-graph.ts` | 보류 대상자 관계 유지 제거 | **KILLED** (1) |

전 8건 `restoreOk:true`(원본 파일 sha256 복귀) · 원복 후 교정 빌드 `dart-client 27e42a0d…` · `service 5a76a5e0…` 재확인 · 반례 시험 14/14 PASS.

---

## 5. 산출물 지문

| 산출물 | sha256 |
|---|---|
| `p1d-from-auths.patch` | `cde28d5924e3f12419b831915fb54bbf0a2152caccc4fdc909cacd9272cc7d5a` |
| `counterexamples-before-after.json` | `SHA256SUMS.txt` 참조 |
| `telegram-render-capture.json` | 〃 |
| `policy-decisions-needed.md` | 〃 |
| `00-P1D-STRUCTURAL-FIXES-REPORT.md` | 〃 |
| `results/*` · `logs/*` | 〃 (전 항목 `sha256sum -c SHA256SUMS.txt` OK, 비순환) |

---

## 6. 경계 준수

- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · `git status --porcelain` = `?? BLOCKED.md` · `?? reports/` 뿐 · 추적 파일 diff 0 (작업 전후 동일).
- 제품 저장소 변경·commit·push·PR·병합 0. GitHub/CI 쓰기 0. P1-A 동결 트리(`/workspace/.tmp/d03_p1a_auths_verify`) 접촉 0.
- 운영 DB 접속·조회·쓰기 0. 외부 수집·viewer/ZIP 요청 0. 실제 텔레그램 발송 0(순수 렌더러 + mock 하네스). Gemini/Codex 0.
- 공개 API 계약 변경 0(public.ts 무변경, 공개 투영 번들 지문 동일). `invariants`·`issuanceResult.status` 정책 변경 0. 기존 동결 패키지 무수정.
- 금지 항목 준수: 본문 회차 일괄 삭제 없음(파서 값·공개 structured 불변, 신규 저장 경로의 정체성·표시만 보류·근거 보존) · 출처 미상 임의 확정 없음 · 정상 금융정보 삭제 없음 · 금액 보류 시 정상 이름/관계 삭제 없음(오히려 텔레그램 필터·세력지도 그래프에서 보존) · HELD/CONFLICT 금액 재산출 없음 · 특정 회사/공시/회차 하드코딩 없음.

---

## 7. 미검증·잔여 항목

- **P0D-FIND-07**: 미구현(공개 API/화면 정책 결정 대기) — `policy-decisions-needed.md` §1·§4.
- **부분합 표기 정책**: 이번 교정은 부분합을 전체 조달규모로 표현하지 않도록 비율을 제거하는 최소 방어만 했다. 상태 라벨 표시·부분합 명시 문구는 정책 결정 필요(`policy-decisions-needed.md` §2).
- **본문 회차의 현재 사건 귀속 업무 규칙**: 현재는 정본 출처만 확정(보수적). 본문 문맥 입증 규칙은 별도 설계·승인(`policy-decisions-needed.md` §3).
- **D03-FU-03 잔여**: 과거 인용(Z90-2·U·C) 구역의 표는 차단했으나, 인용 표시가 없는 재무주석·타 증권 조건 표를 현재 사건 표와 구분하는 문맥 판정은 추가 설계가 필요하다(이번 반례·교정 범위 밖의 관찰).
- **동등 소비 경로 관찰(수정 안 함)**: `capital-ledger-extract.ts collectInvestors` 는 금액 null 을 그대로 원장 초안에 넣는다(금액 재산출·삭제 없음, CT-23). `power-map-corporate-refresh.ts`·`lib/power-map-edges.ts` 는 `recipientDetails` 를 통째 복사해 행 `amountStatus` 는 보존하지만 최상위 `amountCandidates` 는 복사하지 않는다(CT-27). 이 상태로 관리자 정정을 저장하면 FIND-06 검증이 후보 근거 누락으로 400 을 낼 수 있어, 제품 적용 전에 `amountCandidates` 동반 보존 여부를 정할 필요가 있다(정책 결정 필요 항목으로 별도 기재하지는 않았으며 후속 검토 권고).
- **미검증**: 실제 HTTP/웹 라우트·브라우저 종단(관리자 400 응답 화면 포함), 운영 DB 실데이터, 실제 텔레그램 발송, 실공시 재수집. 모든 관측은 격리 하네스(mock-db·fetch 차단·dry-run 성격)와 합성 원문·저장소 동결 픽스처 1건(`iel-20251023000367`)으로 수행했다.

---

## 8. 정리

- 임시 격리 트리(`/workspace/.tmp/d03_p1d_fix/` — `dart`, `dart-baseline`, `tools`, `tools-baseline`, 스크립트·로그·중간 결과) 삭제 완료. 기존 동결 패키지·감사 저장소는 수정하지 않았다.
- `SHA256SUMS.txt` 는 본 산출물 폴더에서 비순환(자기 자신 제외)으로 생성했고 `sha256sum -c` 전 항목 OK 로 확인했다.
