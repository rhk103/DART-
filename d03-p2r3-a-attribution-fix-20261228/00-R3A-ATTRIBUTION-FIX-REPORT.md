# 🛡️ D-03 P2-R3-A — 사건 귀속·폴백·형제 어휘 구조 보완 보고서

- 작성: 2026-12-29 (Asia/Seoul)
- 승인 근거: 사용자 승인 `#176277` — `DART 외부 독립 기술감사 v8.33` (`D03-P2R2-FINAL-AUDIT-001`, 대상 `rhk103/DART-` 커밋 `b35c3f0a322ef056d87a93235133512791c8b89d`) `① D-03 P2-R3 병렬 보완`
- 요청 범위: `§5` `EXT-R2-02~06` (C1·C2·줄 매핑 실패/인용표·형제 어휘·전체 문서 가격 폴백) 및 `§6` `ZB-01~16`·`FB-01~06`
- 고정 출발점: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223` + `R2-G 최종 누적패치` `cumulative-r2-from-head.patch`(80파일, sha256 `df9b8107ea591994037be00970a7a074d53f2c1497d15093a486f8da9e97a3c9`) = R2-G 최종 지문(raw `d199b8a354bd535f3b50014f51034e6cd40efdaa87b8aea4f517825ffd62d743`)
- 격리 작업 트리: `/workspace/.tmp/d03_r3a/dart` (완료 후 삭제)
- 산출물: `/workspace/downloads/d03-p2r3-a-attribution-fix-20261228/` (자기 제외 비순환 `SHA256SUMS.txt`)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 출발점 바이트 검증 | R2-G 최종 소스 매니페스트(`results/source-files-final.sha256`, 1,479파일) `sha256sum -c` **전원 OK** (출발점 바이트 완전 일치) |
| 패치 전 반례 재현 | `ZB-01~16` + `FB-01~06` **22건: 4 PASS / 18 FAIL** (`results/pre-fix-repro.json`, `logs/pre-fix-test.log`). `EXT-R2-02~06` 5종 모두 실측 재현 |
| 구조 교정 패치 | **`r3a-from-r2g.patch`** — **11파일**(소스 10 + 신규 시험 1), 89,100 B, sha256 **`41bb038595cddabccbb70391a580f8b93d745220f83a11ae8d2feecb22601047`**. 깨끗한 R2-G 아카이브(`de4263e`)에 `git apply --check` OK → 적용 후 추적 파일 content diff 0(`.tsbuildinfo`만 차이) |
| 패치 후 ZB/FB | **22/22 PASS** (`logs/test-d03-r3a-attribution-fallback.log`, `results/post-fix-repro.json`) |
| 정적·빌드 | api-server `tsc -p tsconfig.json --noEmit` **exit 0(0B)**, 루트 `tsc -p tsconfig.json --noEmit` **exit 0(0B)**, `node ./build.mjs` **exit 0** |
| 지정 회귀 | `ZA-01~10` **10/10** · P2-A **18/18** · `PX-01~04` **4/4** · P2-C **36/36** · P1-D **14/14** · R1-B semantic **6/6** · 렌더 골든 **14/14 diff 0** · 실공시 골든63 **changedDocs 0 · changedFields 0** · `parse-golden-corpus` 3/4(기존 스냅샷 불일치 88건 동일) |
| 전체 `node --test` | **1,399 tests · 1,338 PASS · 59 FAIL · 2 SKIP** — 실패 이름 집합이 R2-G 기준선(59건)과 **완전 동일(diff 0), 신규 실패 0건** (신규 추가 시험 22건이 1,377→1,399 증가분) |
| 변이 시험 | 신규 방어선별 **10건 전건 KILLED**(10/10), 원복 후 소스 지문 완전 일치 · dist 정규화(빌드 스탬프 2토큰) 지문 일치 |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…`·tree·status 무변경 · 동결 산출물 읽기 전용만 사용(입력 패치 sha256 일치) · `/workspace/.tmp/d03_r3a` 삭제 완료 · 운영 DB/외부 수집/실발송/GitHub/CI/배포/병합 0 · `R3-B` 파일(`routes/admin/*`, 관리자 UI/API) 무수정 |
| 미검증·위임 | 실 PostgreSQL이 필요한 `DB54` 51파일(특히 `dart-template` 72/72)과 관리자 단위·빌드는 **`R3-G` 통합 실측**으로 위임(본 단계 변경은 전부 `artifacts/api-server` 파서 계층, admin 소스 무변경) |

---

## 1. 패치 전 반례 실측 재현 (EXT-R2-02~06 · ZB/FB 22건)

출발점(순수 R2-G 코드) 위에서 신규 시험 `d03-r3a-attribution-fallback.test.mjs`를 실행한 결과를 그대로 보존했다.
- `results/pre-fix-repro.json` — 케이스별 PASS/FAIL, 오류, `EXT-R2-02~06` 직접 관찰값(귀속 기록·structured 값·봉쇄 구역)
- `logs/pre-fix-test.log` — TAP 원문
- 사전 참고: ZB-10 단위 시험이 내부 함수(`attributeCorrectionTables`·`buildCurrentScopeHtml`·`excludedCorrectionTableRanges`)를 직접 부르기 위해 패치의 `build.mjs` 내부 모듈 엔트리 3개(`table-event-attribution.ts`·`document-attribution.ts`·`correction-table.ts`)만 먼저 노출해 빌드했다. **로직 변경 0**, 최종 패치에도 같은 엔트리가 포함된다.

### 1.1 패치 전 22건 결과 (4 PASS / 18 FAIL)

| ID | 패치 전 | 실측 관찰 (요약) |
|---|---|---|
| ZB-01 | **FAIL** | `[기재정정]` 문서 + 현재 표(2,000원×5,000,000주=100억) + 미표제 과거 표 → 과거 표가 `CURRENT_EVENT`(`correction-report-own-correction-table`, `other-current-structure:true`, `in-correction-section:false`) → structured `newShares=3,000,000 · fundingAmount=3,000,000,000`, `issuePrice=null`(가격 충돌) |
| ZB-02 | **FAIL** | `[기재정정] 주요사항보고서(회사분할결정)` + 주식 정정표 → `CURRENT_EVENT` → `issuePrice=1,387 · newShares=1,441,961 · fundingAmount=1,999,999,907` 생성 |
| ZB-03 | **FAIL** | 정정 문서의 mixed 역할 표가 `CURRENT_EVENT` → 1,387원 등 채택 |
| ZB-04 | **FAIL** | 정정 문서의 unknown 역할 표가 `CURRENT_EVENT`(사유 `correction-report-own-correction-table`) |
| ZB-05 | **FAIL** | 현재 정정사항 절 밖 비교표가 `CURRENT_EVENT` → 1,387원·1,441,961주·1,999,999,907원 |
| ZB-06 | **FAIL** | 서로 다른 사건 정정표 2개가 둘 다 `CURRENT_EVENT`(`sole-current-event-correction-table`) → 뒤 표 값(2,000,000주·5,500,000,000원) 채택 |
| ZB-07 | PASS | 동일 사건 정정표 2개 — 패치 전에도 두 표 모두 `CURRENT_EVENT`(긍정 대조군) |
| ZB-08 | **FAIL** | 두 표 순서 교환 시 판정·값 차이(패치 전 표별 `CURRENT_EVENT` 근거가 순서에 따라 달라짐) |
| ZB-09 | **FAIL** | 과거 인용 구역 안 `정정신고(보고)` 문구가 문서 정정 신호를 오염 → 인용표 evidence `correction-report:true` |
| ZB-10 | **FAIL** | 줄 매핑 실패 시 `decision=UNATTRIBUTED · excluded=false · startLine=-1 · spans=[]` (분리 필드 `lineRangeKnown`·`physicalRangeKnown`·`maySupplyFinancialFields` 부재, 물리 차단 없음) |
| ZB-11 | PASS | 동일 줄 내용 반복 표 2개 — 물리 줄 범위·오프셋 비겹침 정상(패치 전에도 유지) |
| ZB-12 | **FAIL** | `신주의 발행가액`만 있는 현재 구조 → `other-current-structure:false` 오판 → 과거 표 `CURRENT_EVENT`, `issuePrice=1,387 · newShares=1,441,961 · fundingAmount=1,999,999,907` |
| ZB-13 | PASS | 첫머리 표 vs 패딩 표 판정 동일(패치 전에도 유지) |
| ZB-14 | **FAIL** | CB 문서 첫머리 인용 구역 안 `[기재정정]…`·`정정신고(보고)` 문구가 문서 정정 신호를 오염 → 인용표 evidence `correction-report:true` |
| ZB-15 | **FAIL** | 재파싱 structured가 오염(`issuePrice=null`, 과거 표 주식수·조달금액) → 저장본 교체 방어 시험 실패 |
| ZB-16 | **FAIL** | 정정 문서 + 산술 정합(1,200×1,100,000=1,320,000,000) 과거 표 → `CURRENT_EVENT`로 값 승격 |
| FB-01 | **FAIL** | 로직값 `issuePrice=null`은 정상이나(가드) 신규 분리 필드(`maySupplyFinancialFields`) 부재로 분리 계약 미충족 |
| FB-02 | **FAIL** | 현재 표 가격 없음(산술 단가 1,000) + 제외 표에 `6. 신주 발행가액 1,000` → `alignIssuePriceWithFunding` 전체 문서 텍스트 폴백이 **`issuePrice=1,000`** 재유입 |
| FB-03 | **FAIL** | 로직값 `issuePrice=1,400` 유지(가드) — 신규 분리 필드 부재로 계약 미충족 |
| FB-04 | PASS | 현재 표 1,387 vs 현재 문장 1,400 충돌 → `issuePrice=null` 보류 유지(패치 전에도 유지) |
| FB-05 | **FAIL** | 제외 표에 `6. 발행가액` 머리글(`1,000`) → 전체 문서 폴백 재유입(`issuePrice=1,000`) 및 분리 필드 부재 |
| FB-06 | **FAIL** | 기존 저장 가격 2,000 → 재파싱 미입증 후보 1,000이 저장 가격을 **1,000으로 교체** |

### 1.2 EXT 별 패치 전 관찰값 (`pre-fix-repro.json:extObservations`)

| EXT | 재현 입력 | 패치 전 관찰 |
|---|---|---|
| `EXT-R2-02` (C1, BLOCKER) | `[기재정정] 유상증자결정` + 현재 표 + 미표제 과거 동일증권 표 | 과거 표 `CURRENT_EVENT`, `evidence: correction-report:true · other-current-structure:true · in-correction-section:false` → `newShares 3,000,000 · fundingAmount 3,000,000,000 · issuePrice null` |
| `EXT-R2-02` 보조 | `[기재정정] 회사분할결정` + 주식 정정표 | `CURRENT_EVENT`, `document-event:other`인데도 1,387원·1,441,961주·1,999,999,907원 생성 |
| `EXT-R2-03` (C2, BLOCKER) | 동일증권 다른 사건 정정표 2개(두 값 모두 산술 정합) | 두 표 모두 `CURRENT_EVENT`(`sole-current-event-correction-table`) → 2,000,000주·5,500,000,000원 채택 |
| `EXT-R2-04` (MAJOR) | 물리 표 확인 + 줄 미대응 | `records=[UNATTRIBUTED, excluded=false, startLine=-1, endLine=-1]`, `spans=[]` |
| `EXT-R2-05` (MAJOR) | `6. 신주의 발행가액`만 현재 구조 | `other-current-structure:false` → 과거 표 `CURRENT_EVENT` → `issuePrice=1,387 · newShares=1,441,961 · fundingAmount=1,999,999,907` |
| `EXT-R2-06` (MAJOR) | 현재 표 가격 없음(주식수 5,000,000·조달 5,000,000,000 → 단가 1,000), 제외 표 `OTHER_EVENT/excluded=true`에 `6. 신주 발행가액 1,000` 명시 | `issuePrice=1,000` 재유입(제외 표는 정확히 `excluded=true`였는데도 폴백이 읽음) |

---

## 2. 구조 교정 상세 (`r3a-from-r2g.patch`, 11파일)

### 2.1 `parse/table-event-attribution.ts` (+338/−85 중 이 파일 대부분)

1. **C1 — 문서 전역 신호와 개별 표 권한 분리 (EXT-R2-02, BLOCKER)**
   - `hasCorrectionReportSignal()`(L263): 종전 `contextSignal` 불리언 즉시 반환을 제거. 문서 정정 신호는 **인용 구역(baseSpans) 밖 줄**과 `isolateReportBody` 가 잘라낸 **문서 머리(`correctionCoverHtml`)** 에서만 읽는다. → ZB-09·ZB-14(과거 인용 문구·첫머리 인용 구역의 `정정신고(보고)`·`[기재정정]` 오염) 차단.
   - `inCorrectionSection`(L635~647): 종전 표 앞 40줄만 보던 판정에 **표 자신의 줄 안 `정정사항`·`정정내용` 절 표제** 인식을 추가(정정신고(보고) 서식이 표 하나로 정정일자·정정사유·정정사항 절을 감싸는 형태 — 이지스밸류플러스리츠 20261117800594 등 실문서 유지).
   - 판정 순서 재배치(L652~707):
     1. `mixed` → `UNATTRIBUTED`(`mixed-security-correction-table`) — 직접 연결이 있어도 증권 정체 모순이라 확정 금지(ZB-03).
     2. 증권 역할 모순 → `OTHER_SECURITY`(E2).
     3. **`directCurrentCorrectionLink = correctionReport && inCorrectionSection`** 일 때만 C1(`correction-report-own-correction-table`) → CURRENT_EVENT(ZB-01·05·16의 무조건 승격 차단).
     4. `docEvent=other`(직접 연결 없음) → `OTHER_EVENT`(E1, ZB-02).
     5. 정정표 밖 현재 구조 있음 → `OTHER_EVENT`(E3, ZA-01~05·10 계약 유지).
     6. `unknown` 역할 → `UNATTRIBUTED`(E4, ZB-04).
     7. 정정 문서인데 정정사항 절 밖 → `UNATTRIBUTED`(`correction-table-outside-current-correction-section`, ZB-05 밖·ZB-16).
     8. C2(아래 2) → CURRENT_EVENT.
2. **C2 — 표 개수가 아니라 사건 그룹 유일성 (EXT-R2-03, BLOCKER)**
   - `correctionEventFacts()`(L366): 정정표마다 사건 정체성 속성을 수집 — 라벨 기반 날짜(발행일·납입일·회차 등, `YYYY-MM-DD` 정규화), 정정 후 마지막 수치(주식수·조달금액·발행가·액면가), 보조 단위 키(`보통주식[주]` vs `보통주식[원]`) 구분.
   - `sameCorrectionEventGroup()`(L416): 같은 증권 역할 + 공유 라벨 항목의 값 충돌 없음 + 공유 라벨 일치(또는 핵심 수치 집합 동일)일 때만 같은 사건 그룹. **가격류 한 항목만 다른 경우는 같은 사건의 가격 후보 경합**(후속 `resolveTableIssuePriceEvidence` 충돌 보류가 담당 — P2-A `PR-Conflict` 계약 유지), 주식수·조달금액·날짜 등 정체성 항목 충돌이나 2개 이상 항목 충돌은 다른 사건으로 분리.
   - `countEventGroups()`(L444): 유니온-파인드 연결 요소 수(표 순서 무관·대칭 → ZB-08). C2 후보(줄 확인·비인용·share|bond·문서 사건과 모순 없음) 중 사건 그룹 수가 1일 때만 `sole-current-event-correction-table`, 2 이상이면 전원 `UNATTRIBUTED`(`ambiguous-multiple-correction-event-groups`, ZB-06). 동일 사건 2표(ZB-07)는 1그룹 → 둘 다 CURRENT_EVENT 보존.
3. **EXT-R2-04 — 상태 분리·물리 차단**
   - `TableEventAttribution`에 `lineRangeKnown` · `physicalRangeKnown` · `currentEventProven` · `maySupplyFinancialFields` 추가(L288~301).
   - 줄 매핑 실패: `UNATTRIBUTED · reason table-line-mapping-failed · excluded=true · lineRangeKnown=false · physicalRangeKnown=true · maySupplyFinancialFields=false` (L600~612). 이전엔 `excluded=false`에 줄 범위도 없어 어떤 경로도 막지 못했다.
   - `EXISTING_CITATION`도 `excluded=true · maySupplyFinancialFields=false`(L619~634) — 가격 근거·정정항목 추출 근거로 쓰지 않는다.
   - `isOwnCorrectedTitleSpan()`(L477·L562): 기저 Z90-2 구역이 **이 문서 자신의 정정 표지**에서 열린 경우 판정 — 머리 `정정대상 공시서류` 값과 `[기재정정]` 제목이 같으면 그 구역은 인용 시작으로 보지 않는다. 실문서 `제주은행 20260916000291`(정정신고(보고) 머리 → `[증권신고서 제출 및 정정 연혁]`의 `[기재정정]증권신고서(채무증권)` 행이 `corrected_or_reference_disclosure_title` Z90-2 15–244를 열어 현재 정정사항 표 18–101까지 덮던 오포착)에서 표가 정정사항 절 직접 연결(C1)로 귀속돼, 인용표 차단이 현행 실문서 시험을 깨지 않게 했다. 기저 Z90-2 구역 자체는 유지한다.
4. **EXT-R2-05 — 형제 어휘 통일**
   - `CURRENT_SHARE_PRICE_STRUCTURE_RE`(L229) `신주\s*발행가액` → `신주의?\s*발행가액`(두 분기 모두). `document-attribution.ts` L727·L887·L988의 같은 형제 판정식도 `신주의?` 로 통일.
   - 추가 형제 추출·판정식 통일(같은 '의' 누락 편차 제거): `price-evidence.ts` `ISSUE_PRICE_LABEL`·`ISSUE_ROLE_LABEL`, `structured-fields/issuance.ts` 4곳+fallback, `structured-align.ts` 정정항목 필드 판정, `structured-assemble.ts` 문장형 패턴, `pricing-discount.ts` 2곳, `funding-flow.ts` 비조달 성격 패턴.

### 2.2 `parse/document-attribution.ts`

- `buildCurrentScopeHtml()`(L1075~1123): **물리 표 오프셋 차단 선행** — `tableAttributions` 중 `maySupplyFinancialFields=false`(또는 `excluded=true`)인 표를 `outerStart..outerEnd` 범위로 HTML에서 먼저 삭제한 뒤 기존 인용 줄 행 제거를 수행한다. 줄 매핑에 실패한 표(줄 범위 없음)나 첫 줄 문구가 겹치는 인용표도 현재 구역 HTML에서 빠진다(EXT-R2-04). → `collectTablePriceEvidence`(표 가격 근거)·`currentIssuePriceRowValues`·`extractTargetRecipients` 등 `currentMainDoc` 소비 경로가 같은 권한을 쓴다.
- `buildDocumentAttribution()` 옵션 `correctionDocumentSignal` → `correctionCoverHtml` 로 교체해 `attributeCorrectionTables` 에 전달(L757~760·808~813).
- `parse/structured-context.ts`: 원문 전문 앞 200,000자에서 정규식으로 뽑던 `correctionDocumentSignal` 제거 → `document !== mainDoc && document.endsWith(mainDoc)` 일 때 잘린 머리(`correctionCoverHtml`)만 전달(L53~59).

### 2.3 `parse/structured-align.ts` (EXT-R2-06)

- `alignStructuredFields`(L143~164): 현재 사건 구역 텍스트 `priceScopeText = buildCurrentScopeText(attribution)`, 전체 문서 폴백용 `priceScopeFullText`(① `rawDocument === mainDoc` → scopeText, ② `rawDocument` 가 `mainDoc` 접미만 남긴 경우 → 잘린 머리 + scopeText, ③ 그 외 → `stripCitedLines`)를 만들어 `alignIssuePriceWithFunding` 에 `scopeHtml`·`scopeText`·`scopeFullText` 로 전달.
- `alignIssuePriceWithFunding`(L326~365): 텍스트 가격 근거 수집 `collectPriceEvidence(documentText/fullText)` → `collectPriceEvidence(evidenceText/fullText)`(scope 한정), 문장형 폴백 `supportsIssuePrice(..., documentText)` → `evidenceText` 로 교체. 제외 표·인용 표의 `발행가액` 라벨/숫자가 조달금액÷주식수와 우연히 같아도 재유입되지 않는다(FB-01·02·05·06).
- `build.mjs`: 내부 모듈 엔트리 3개 추가(`table-event-attribution.ts`·`document-attribution.ts`·`correction-table.ts`) — 신규 시험의 직접 단위 검증 전용.

---

## 3. 패치 후 검증 결과

### 3.1 ZB/FB 22건 — **22/22 PASS** (`logs/test-d03-r3a-attribution-fallback.log`)

| ID | 패치 후 판정 | 핵심 단언 |
|---|---|---|
| ZB-01 | PASS | 현재 값 2,000·5,000,000·10,000,000,000 유지, 과거 표 `OTHER_EVENT`(`unproven-correction-table-with-current-structure`) 제외, `correction-report:true`·`in-correction-section:false` 근거 보존 |
| ZB-02 | PASS | `OTHER_EVENT`(`document-event-not-securities-issuance`), 발행 3필드 null |
| ZB-03 | PASS | 정정사항 절 안팎 모두 `UNATTRIBUTED`(`mixed-security-correction-table`), 3필드 null |
| ZB-04 | PASS | `UNATTRIBUTED`(`insufficient-event-identity-evidence`), 3필드 null |
| ZB-05 | PASS | 절 밖 `UNATTRIBUTED`(`correction-table-outside-current-correction-section`) / 절 안 대조군 `CURRENT_EVENT`(1,387·1,441,961·1,999,999,907) |
| ZB-06 | PASS | 2표 모두 `UNATTRIBUTED`(`ambiguous-multiple-correction-event-groups`), 3필드 null |
| ZB-07 | PASS | 동일 사건 2표 모두 `CURRENT_EVENT`, 1,387·1,441,961·1,999,999,907 보존 |
| ZB-08 | PASS | 순서 교환 시 값·판정·사유 완전 동일 |
| ZB-09 | PASS | 인용표 `EXISTING_CITATION`·`correction-report:false`·`maySupplyFinancialFields:false`, 현재 값 유지 |
| ZB-10 | PASS | `UNATTRIBUTED`·`lineRangeKnown:false`·`physicalRangeKnown:true`·`maySupplyFinancialFields:false`·`excluded:true`; `buildCurrentScopeHtml` 후 `<TABLE>` 제거, `collectTablePriceEvidence=[]`, `excludedCorrectionTableRanges` 1건, `extractCorrectionTableItems=[]` |
| ZB-11 | PASS | 두 표 줄 범위·오프셋 비겹침, 각 범위가 자기 표 머리글~끝 행과 정확히 대응 |
| ZB-12 | PASS | `신주의 발행가액` vs `신주 발행가액` 대조군과 문서 사건·대상 증권·발행가 동일 판정, 과거 표 `OTHER_EVENT` 제외, 1,387 등 비혼입 |
| ZB-13 | PASS | 첫머리 표·패딩 표 판정 동일 |
| ZB-14 | PASS | CB 현재 값(전환가액 2,500·권면총액 20,000,000,000) 유지, 인용 주식표 `EXISTING_CITATION`·`correction-report:false`, `issuePrice/newShares=null` |
| ZB-15 | PASS | 재파싱 structured 정상(2,000·5,000,000·10,000,000,000), `applyParsedStructuredToExtracted` `replaced:false`, 저장값 유지 |
| ZB-16 | PASS | `UNATTRIBUTED`(`correction-table-outside-current-correction-section`), 3필드 null |
| FB-01 | PASS | `issuePrice=null`, 제외 표 `OTHER_EVENT`, 현재 주식수·조달금액 유지 |
| FB-02 | PASS | `issuePrice=null`(과거 1,000 승격 금지), 주식수 5,000,000·조달금액 5,000,000,000 유지 |
| FB-03 | PASS | 문장형 현재 가격 1,400 유지, 과거 표 제외 |
| FB-04 | PASS | 현재 표 1,387 vs 문장 1,400 → `issuePrice=null` 보류 유지 |
| FB-05 | PASS | `issuePrice=null`(제외 표 `6. 발행가액 1,000` 재유입 금지) |
| FB-06 | PASS | 신규 판독 `issuePrice=null`, 기존 저장 가격 2,000 유지 |

### 3.2 지정 회귀 (`results/post-fix-tests.json:designatedRegressions`)

| 시험 | 결과 | 로그 |
|---|---:|---|
| `d03-r3a-attribution-fallback` (ZB/FB) | **22/22** | `logs/test-d03-r3a-attribution-fallback.log` |
| `d03-r2a-event-attribution` (`ZA-01~10`) | **10/10** | `logs/test-d03-r2a-event-attribution.log` |
| `d03-p2a-price-regression` (P2-A) | **18/18** | `logs/test-d03-p2a-price-regression.log` |
| `d03-r1b-price-conflict` (`PX-01~04`) | **4/4** | `logs/test-d03-r1b-price-conflict.log` |
| `d03-p2c-identity-evidence` (P2-C) | **36/36** | `logs/test-d03-p2c-identity-evidence.log` |
| `d03-p1d-structural-fixes` (P1-D) | **14/14** | `logs/test-d03-p1d-structural-fixes.log` |
| `d03-r1b-rc2-semantic` (R1-B) | **6/6** | `logs/test-d03-r1b-rc2-semantic.log` |
| `dart-golden` (렌더 골든) | **14/14 · diff 0** | `logs/test-dart-golden.log` |
| 실공시 골든63 (`golden63_hashes.mjs`) | **changedDocs 0 · changedFields 0** (63건) | `logs/golden63-post.json` (R2-G `golden63-final.json` 대조) |
| `parse-golden-corpus` | 3/4 (스냅샷 불일치 **88건** — R2-G 기준선과 동일, 신규 없음) | `logs/test-parse-golden-corpus.log` |
| `parser-root-cause` (제주은행 등) | **17/17** | `logs/test-parser-root-cause.log` |

### 3.3 정적·빌드·전체 시험

| 항목 | 결과 | 로그 |
|---|---|---|
| api-server `tsc -p tsconfig.json --noEmit` | **exit 0 (0B)** | `logs/tsc-api.log` |
| 루트 `tsc -p tsconfig.json --noEmit` | **exit 0 (0B)** | `logs/tsc-root.log` |
| api-server `node ./build.mjs` | **exit 0** (빌드 스탬프 정상) | `logs/build-api.log` |
| 전체 `node --test` (`NODE_ENV=test node --experimental-strip-types --test test/*.test.mjs`, DATABASE_URL 미설정) | **1,399 tests · 1,338 PASS · 59 FAIL · 2 SKIP** — 실패 59건 이름 집합이 R2-G 기준선(`results/full-node-test-fail-names.txt`)과 **완전 동일(diff 0)**, 신규 실패 **0건** | `logs/full-node-test.log`, `logs/final-fail-names.txt` |
| `dart-admin` 단위·빌드 | 미실시(변경 없음: `artifacts/dart-admin`·`routes/admin/*` 무수정 — R2-B 영역) | — |
| `dart-template.test.mjs` (실 PG 필요) | **`R3-G` 통합 실측 위임** — 대신 정적 픽스처 XML(`정정사항/정정 전/후` + `신주의 발행가액`)로 `parseReportDocumentHtml` 직접 실행 결과 `correctionTableItems` 2건 유지 확인(`CURRENT_EVENT` via `sole-current-event-correction-table`) | — |

> 전체 `node --test`의 기준선 59 실패는 R2-G 시점과 동일한 `DATABASE_URL` 미설정 계열(DB 의존 파일)이며 이번 변경으로 인한 신규 실패는 0건이다. 실제 PostgreSQL 18.7 기반 `DB54` 51파일 재집계(특히 `dart-template 72/72`)는 `R3-G`가 수행한다.

---

## 4. 변이 시험 — 10/10 KILLED (`results/mutations.json`, `logs/mutations-run.log`)

신규 교정 방어선마다 변이를 1개씩 주입 → `node ./build.mjs` → `d03-r3a-attribution-fallback` 실행 → 실패 확인 → 원복.

| 변이 | 대상 방어선 | 변이 요약 | 실패 시험 (KILLED) |
|---|---|---|---|
| `MUT-R3A-01` | EXT-R2-02 C1 직접 연결 필수 | `directCurrentCorrectionLink = correctionReport && inCorrectionSection` → `= correctionReport` | ZB-01·02·04·05·15·16 |
| `MUT-R3A-02` | EXT-R2-03 C2 사건 그룹 유일성 | `if (c2EventGroups > 1)` → `> 999` | ZB-06·08 |
| `MUT-R3A-03` | EXT-R2-03 사건 그룹 충돌 분리 | `if (identityConflict \|\| conflicts > 1) return false` → `return true` | ZB-06·08 |
| `MUT-R3A-04` | EXT-R2-02 mixed 역할 차단 | `if (role === "mixed")` → `if (role === "mixed" && !directCurrentCorrectionLink)` | ZB-03 |
| `MUT-R3A-05` | EXT-R2-04 줄 매핑 실패 차단 | `excluded:true·maySupplyFinancialFields:false` → `false·true` | ZB-10 |
| `MUT-R3A-06` | EXT-R2-04 HTML 물리 범위 차단 | `buildCurrentScopeHtml` blocked range filter `→ false` | ZB-10 |
| `MUT-R3A-07` | EXT-R2-05 `CURRENT_SHARE_PRICE_STRUCTURE_RE` `의?` | `신주의?\s*발행가액` → `신주\s*발행가액` | ZB-12 |
| `MUT-R3A-08` | EXT-R2-06 폴백 스코프 텍스트 | `const evidenceText = options.scopeText ?? documentText` → `const evidenceText = documentText` | FB-02·05·06 |
| `MUT-R3A-09` | EXT-R2-02·ZB-09·14 정정 신호 인용 격리 | `hasCorrectionReportSignal` 줄 루프의 baseSpans 건너뛰기 제거 | ZB-09·14 |
| `MUT-R3A-10` | EXT-R2-02 비발행 사건 정정문서 차단(E1) | `docEvent==="other"` + `correctionReport` → CURRENT_EVENT 분기 삽입 | ZB-02 |

- 요약: **total 10 · KILLED 10 · SURVIVED 0 · NOT_APPLIED 0**
- 원복 확인: 변이 전후 소스 4파일 sha256 완전 일치(`sourceRestored: true`), dist 184파일 정규화(빌드 스탬프 2토큰 `version`·`buildTime`만 치환) 매니페스트 일치(`distRestored: true`, 184파일).

---

## 5. 변경 파일 목록 (11파일 · `r3a-from-r2g.patch`, 89,100 B)

| 파일 | sha256 | bytes |
|---|---|---:|
| `artifacts/api-server/build.mjs` | `b310eb78b6418e47…` | 19,749 |
| `artifacts/api-server/src/dart-bot/funding-flow.ts` | `22d33054a8010033…` | 12,188 |
| `artifacts/api-server/src/dart-bot/parse/document-attribution.ts` | `89dd677fcda5f032…` | 69,023 |
| `artifacts/api-server/src/dart-bot/parse/price-evidence.ts` | `91ed4597e1e74d22…` | 31,510 |
| `artifacts/api-server/src/dart-bot/parse/pricing-discount.ts` | `5d5bbca638aa3b0a…` | 67,083 |
| `artifacts/api-server/src/dart-bot/parse/structured-align.ts` | `dea0994a2456a95d…` | 46,023 |
| `artifacts/api-server/src/dart-bot/parse/structured-assemble.ts` | `486fa0b875c152a7…` | 56,712 |
| `artifacts/api-server/src/dart-bot/parse/structured-context.ts` | `0ff63734e681d6b3…` | 48,511 |
| `artifacts/api-server/src/dart-bot/parse/structured-fields/issuance.ts` | `4037afe002ba7ae2…` | 31,005 |
| `artifacts/api-server/src/dart-bot/parse/table-event-attribution.ts` | `0fa9c3dc9a63cd01…` | 37,747 |
| `artifacts/api-server/test/d03-r3a-attribution-fallback.test.mjs` (신규) | `ad1e1da98a702217…` | 32,006 |

- 전체 sha256·bytes는 `results/post-fix-tests.json:patch.changedFiles`, 패치 전체 sha256 `41bb038595cddabccbb70391a580f8b93d745220f83a11ae8d2feecb22601047`.
- 깨끗한 R2-G 아카이브(`de4263e`) 추출 트리에 `git apply --check` rc 0 → `git apply` rc 0 → 적용 후 `diff -r`(dist·node_modules·.git·.tsbuildinfo 제외) 차이 0.

---

## 6. 경계·미검증 항목

- **경계**: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`·tree·status 무변경(`?? BLOCKED.md`, `?? reports/`는 작업 전부터 존재) · 동결 입력 폴더(`downloads/d03-p2r2-g-final-integrated-20261228/` 등) 읽기 전용만 사용(입력 `cumulative-r2-from-head.patch` sha256 `df9b8107…` 일치) · 제품 GitHub/CI/병합/배포/운영 DB/외부 수집/실발송 **0** · `routes/admin/*`·관리자 UI/API 등 `R3-B` 파일 무수정 · 임시 트리 `/workspace/.tmp/d03_r3a` 완료 후 삭제.
- **미검증·위임**:
  1. 실 PostgreSQL 18.7 `DB54` 51파일 재집계 — 특히 `dart-template.test.mjs` 72/72와 정정표 실문서 추출 회귀: **`R3-G` 통합 실측**. 본 보고서에서는 정적 픽스처 1건(`신주의 발행가액` 정정표 → `correctionTableItems` 2건)만 직접 확인했다.
  2. `dart-admin` 단위·빌드: R3-A는 admin 소스·API를 변경하지 않았으므로 미실시.
  3. 최종 통합 지문·패키징·관리자 저장/버전/파생 역유입(R3-B) 및 최종 게이트 매트릭스: `R3-G` 범위.
  4. `parse-golden-corpus` 기존 스냅샷 불일치 88건은 R2-G 기준선과 동일한 기존 항목(구조화 스냅샷 재캡처 전)으로 이번 범위에서 변경하지 않았다.

---

## 7. 산출물 목록

- `00-R3A-ATTRIBUTION-FIX-REPORT.md` (본 보고서)
- `r3a-from-r2g.patch` — R2-G(`de4263e`) → R3-A, 11파일
- `results/pre-fix-repro.json` — 패치 전 ZB/FB 22건(4/18) + EXT-R2-02~06 관찰값
- `results/post-fix-repro.json` — 패치 후 ZB/FB 22건(22/0) + 같은 관찰값
- `results/post-fix-tests.json` — 패치 후 전체 검증 집계·변경 파일 해시·패치 검증
- `results/mutations.json` — 변이 10건·원복 확인
- `logs/` — `tsc-api.log`·`tsc-root.log`·`build-api.log`·`pre-fix-test.log`·`post-fix-test.log`·지정 회귀 TAP 로그·`full-node-test.log`·`final-fail-names.txt`·`golden63-post.json`·`mutations-run.log`·`patch-content-diff.txt`
- `scripts/` — `r3a_repro.mjs`(전후 반례 기록기)·`r3a_mutations.py`(변이 실행기)·`r3a_assemble_postfix.py`(결과 집계)
- `SHA256SUMS.txt` — 자기 제외 비순환, `sha256sum -c` 전원 OK
