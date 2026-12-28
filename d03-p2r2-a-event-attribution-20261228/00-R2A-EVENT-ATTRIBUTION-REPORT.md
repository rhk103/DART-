# 🛡️ D-03 P2-R2-A — 미표제 타 사건 정정표의 현재 사건 혼입(Z90-2 사건 귀속 계층) 원인 규명 · 교정 · ZA-01~10

- 작성: 2026-12-28 (Asia/Seoul) · 격리 단일 담당
- 승인 근거: 사용자 승인 `#175946` · 외부 독립 기술감사 `DART 외부 독립 기술감사 v8.32` `§7 EXT-R1-04`(BLOCKER)
- 범위: `PX-03` 관찰 재현 → Z90-2 사건 귀속 계층의 구조적 원인 규명 → 물리 표 단위 사건 귀속 교정(`r2a-from-r1g.patch`) → `ZA-01~10` 반례 작성·교정 전후 비교 → 지정 회귀·골든63·전체 스위트·신규 변이 검증
- 기준선: 제품 저장소 `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`**(영구 읽기 전용, 무변경) · 출발 트리 = 제품 HEAD 깨끗한 아카이브 + `downloads/d03-p2r1-g-final-integrated-20261228/cumulative-final-from-head.patch`(70파일, sha256 `fa68613a9fff5d3ffa23e364825d8e6e01cb63d984f8d9b282b0652e173a006d`, R1-G 최종 지문 `8d0ba2d3…`)
- 산출물: `/workspace/downloads/d03-p2r2-a-event-attribution-20261228/` (비순환 `SHA256SUMS.txt`, `sha256sum -c` 전항목 OK)
- 경계: 운영 DB 접속 0 · 외부 수집/통신 0 · 실발송 0 · AI 호출 0 · GitHub 업로드 0. 임시 실행 루트 `/workspace/.tmp/d03_r2a/`(완료 후 삭제).

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| `EXT-R1-04`/`PX-03` 관찰 재현 | 기준선(R1-G)에서 **재현** — 현재 자기 표(1,527원 · 1,000,000주 · 1,527,000,000원) 뒤에 **표제 없는 타 사건 정정 비교표**(정정 전 1,527 → 정정 후 1,387 · 1,441,961주 · 1,999,999,907원)가 있으면 `issuePrice=1387 · newShares=1,441,961 · fundingAmount=1,999,999,907` 로 **세 금융 필드가 함께 혼입**. 정정표가 먼저 있어도 `issuePrice=1387`. 표제가 있는 정정표(`[주요사항보고서(유상증자결정) (2025.03.14)]`)는 기존 Z90-2 로 정상 차단됨(대조군 유지). |
| 원인 (구조) | 기존 `document-attribution.ts` 는 **표제(제목 줄) 기반** Z90-2 인용 구역만 감지했다. 미표제 정정 비교표는 어떤 구역에도 걸리지 않아 `currentDocumentText`/`currentMainDoc`(현재 사건 구역)에 그대로 남았고, `structured-assemble.ts` 의 `tableIssuePrice`(물리 표 가격 근거)·`resolvedRightsIssueShares`·`resolvedFundingAmount`·`readCorrection`(전문 `document` 의 정정사항 항목)이 모두 그 표의 정정 후 값을 현재 사건 값으로 읽었다. **가격 추출기가 아니라 사건 귀속 계층의 공백**이다. |
| 교정 (구조) | 신규 `parse/table-event-attribution.ts`: **① 물리 표 식별(최상위 `<TABLE>` 경계 + `expandTableRows` + 본문 줄 오프셋 매핑) → ② 문서 구역(기존 Z90-2/U/C 여부·정정사항 절) → ③ 사건·증권·시점(문서 자신의 표제 사건 종류 · 표 내용의 증권 역할 · 정정 전/후) → ④ 현재 사건 귀속 증거 → ⑤ 추출 → ⑥ 동일 사건 산술 검증** 순서. 긍정 근거가 있을 때만 현재 사건으로 통과, 없으면 **표 전체**를 Z90-2 제외 구역(`unproven_correction_table:*`)으로 돌려 가격·주식수·금액·정정사항 항목이 처음부터 현재 사건 구역에 들어오지 않게 했다. `price-evidence.ts` 는 **무수정**(예외 땜질 0). |
| `r2a-from-r1g.patch` | **7파일 +825/−10 · 57,196 B · sha256 `ad6ac88c6ba555dcf1cd1b7725d2bdc6cc99479a5b063001c200885edc9271cd`** · 깨끗한 R1-G 아카이브 `git apply --check` OK → 적용 후 7파일 해시 일치 |
| `ZA-01~10` 반례 | 신설 `test/d03-r2a-event-attribution.test.mjs` **교정 전 0/10 → 교정 후 10/10 PASS** (`ZA-06` 은 업무값은 기준선에도 정상이었고 신규 귀속 증거 단언으로 전후 차이 확인) |
| 지정 회귀 | 루트·api `tsc --noEmit` **exit 0(0B)** · `node ./build.mjs` **exit 0** · P2-A **18/18** · PX-01~04 **4/4** · P2-C **36/36** · P1-D **14/14** · R1-B semantic **6/6** · 골든63 **changedDocs 0 · changedFields 0** · 렌더 골든 **14/14 diff 0** · `parse-golden-corpus` 3/4(기존 스냅샷 불일치 88건 동일) |
| 전체 `node --test` | **1,377 tests · 1,316 PASS · 59 FAIL · 2 SKIP** — R1-G 기준선(1,367·1,306·59·2) 대비 **신규 실패 0**(실패 테스트 이름 집합 diff 0), 신규 ZA 10건 전부 PASS |
| 신규 변이 | `R2A-MUT-01`(표 제외 해제) **KILLED**(ZA 9건 FAIL) · `R2A-MUT-02`(정상 미표제 정정표 긍정 귀속 제거 = 과잉 제외) **KILLED**(PX-01·02 + P2-A 14건 FAIL) · 원복 소스·정규화 dist 지문 일치 |
| 실공시 63건 감사 | 63건 중 정정 비교표 13개 — 모두 `CURRENT_EVENT`(정정 문서 §정정사항 표) 또는 `EXISTING_CITATION`(기존 Z90-2 인용 구역), **오귀속 제외 0 · 줄 매핑 실패 0 · 골든 변화 0** |
| 무변경·정리 | `/workspace/dart` HEAD·status 무변경 · 동결 증거(`d03-p2r1-g`·`d03-p2r1-b`) `sha256sum -c` OK · `/workspace/.tmp/d03_r2a/` 삭제 완료 |

---

## 1. 기준선·격리 트리·재현

- 임시 격리 트리 `/workspace/.tmp/d03_r2a/r1g/`:
  - 제품 HEAD `2d06f523` `git archive`(1,440파일) → `cumulative-final-from-head.patch` 1회 적용(`git apply --check` OK, 경고 1건 = P2G 패치 EOF 빈 줄, 내용 무관) → `node ./build.mjs` exit 0, `dist/dart-bot/dart-client.mjs` 810,811 B(R1-G 값과 동일).
  - 비교용 기준선 트리 `/workspace/.tmp/d03_r2a/r1g_before/` = 같은 R1-G 커밋의 깨끗한 아카이브 빌드(교정 전 `ZA` 실행용).
  - node_modules·`artifacts/api-server/node_modules` 등은 제품 트리에서 복사(읽기만). `tsc --build` 는 `lib/*/dist` 를 임시 트리 안에만 생성.
- 기준선 지정 시험: P2-A 18/18 · P2-C 36/36 · P1-D 14/14 · R1-B semantic 6/6 · PX 4/4 · dart-golden 14/14 diff 0 — R1-G 보고와 동일.

### 1.1 `PX-03` 관찰 재현(기준선 → 교정 후)

합성 입력은 `d03-r1b-price-conflict.test.mjs` 의 PX-03 헬퍼와 같은 구조다. `TITLE`= `<P>(2026.09.16) 주요사항보고서(유상증자결정)</P>`, 현재 자기 표 `ownPriceXml("1,527")`(1. 신주의 종류와 수 1,000,000주 · 6. 신주 발행가액 1,527원 · 7. 기준주가 2,500원 · 운영자금 1,527,000,000원), 타 사건 정정 비교표 `correctedXml()`(정정 전/후: 1,309,757→1,441,961주 · 1,999,998,939→1,999,999,907원 · 1,527→1,387원).

| 변형 | 기준선(R1-G) | 교정 후(R2-A) |
|---|---|---|
| 표제형 과거 정정표 `[주요사항보고서(유상증자결정) (2025.03.14)]` (대조군) | issuePrice 1,527 · newShares 1,000,000 · funding 1,527,000,000 (PASS) | **동일** (1,527 · 1,000,000 · 1,527,000,000) |
| **미표제** 정정표(현재 표 뒤) — `PX-03` 관찰 | **issuePrice 1,387 · newShares 1,441,961 · funding 1,999,999,907 (혼입)** | **issuePrice 1,527 · newShares 1,000,000 · funding 1,527,000,000** |
| **미표제** 정정표가 물리적으로 먼저 | issuePrice **1,387** · newShares 1,000,000 · funding 1,527,000,000 | **issuePrice 1,527 · newShares 1,000,000 · funding 1,527,000,000** |

- 기준선에서 미표제 표의 값이 세 필드에 함께 섞이는 이유: `tableIssuePrice` 가 정정 후 1,387을 확정해 `raw=1,527`(정정 전 `beforeValues`)을 교체했고, `resolvedRightsIssueShares`·`resolvedFundingAmount` 는 현재 사건 구역 텍스트의 마지막 `1. 신주의 종류와 수`·`운영자금` 행(정정 후 값)을 읽었다. 세 값은 서로 정합(1,387×1,441,961=1,999,999,907)해 기존 산술 검증도 통과했다.

---

## 2. 원인 규명 (Z90-2 사건 귀속 계층)

1. `structured-context.ts` 는 `buildDocumentAttribution(documentText)` 로 문서 귀속을 만든 뒤 `currentDocumentText = buildCurrentScopeText(attribution)` · `currentMainDoc = buildCurrentScopeHtml(mainDoc, attribution)` 으로 "현재 사건 구역"을 만든다.
2. `document-attribution.ts` 의 Z90-2 는 **표제(heading) 규칙**으로만 구역을 열었다: 날짜·정정/참고 표시·대괄호/따옴표·타 주체·다른 회차·다른 사건 서식 표제(`parseHeadingUnit`), 발행실적/추이표 규칙(`PAST_HEADING_RULES`).
3. 정정 비교표(`정정 전`/`정정 후` 열 머리글)는 **표 안에 표제가 없는 경우가 있다**. 이때 표제 기반 규칙은 아무 구역도 만들지 않아(`forbiddenSpans=[]`), 그 표의 모든 줄이 현재 사건 구역에 남고, 아래 추출 경로가 그 표를 현재 사건으로 읽는다.
   - 가격: `structured-assemble.ts` `tableIssuePrice = collectTablePriceEvidence(currentMainDoc, …)` + PR-11(`raw` 가 `beforeValues` 에 있으면 정정 후 값으로 교체).
   - 주식 수: `structured-fields/issuance.ts` `rightsIssueCounts`(현재 구역의 **마지막** `1. 신주의 종류와 수` 절) · `rowNumberAfterLabel(mainDoc=currentMainDoc, …)`.
   - 조달금액: `structured-fields/funding.ts` `rightsIssuePurpose`(현재 구역 텍스트의 `4. 자금조달의 목적` 절, 행의 마지막=정정 후 금액).
   - 정정사항 항목: `structured-fields/correction.ts` `extractCorrectionTable(document)` — **전문 `document`** 를 읽어 미표제 표가 `항 목|정정 사유|정정 전|정정 후` 형식이면 `correctionTableItems` 로 들어가고 `structured-align.ts` `alignSharesWithCorrectionTable` 이 `issuePrice`·`newShares` 를 정정 후 값으로 바꿨다(기준선에서 항목형 변형은 `issuePrice=null` 로 보류됨).
4. 불변식 위반: **"과거 사건 표식 없음 ≠ 현재 사건임이 증명됨"**. 기존 계층은 표제가 없다는 사실을 현재 사건의 긍정 근거로 삼았고(암묵 기본값), 반대로 제목이 없다는 이유로 정상 현재 표를 무조건 제외하지도 않아야 한다(`ZA-06`).

---

## 3. 교정 설계 — 물리 표 단위 사건 귀속 계층

### 3.1 처리 순서 (v8.32 §7.3 그대로)

```
① 물리 표 식별   topLevelTableRanges(mainDocHtml) — 여닫는 횟수로 최상위 <TABLE> 경계(중첩 표 안쪽 </TABLE> 무시)
                 expandTableRows(range.inner) — 표 구조 SSOT 로 ROWSPAN/COLSPAN 전개
                 stripMarkup(mainDoc.slice(outerStart, outerEnd)) 줄 목록을 attribution.lines 와 문서 순서대로 대조 →
                 표의 줄 범위(startLine..endLine) + HTML 오프셋(outerStart..outerEnd)
                 머리글 행에 `정정 전`/`정정 후`(공백 무시) 셀이 함께 있는 표만 정정 비교표로 식별
② 문서 구역      이미 표제 기반 Z90-2/U/C 구역 안인지(전 줄이 안이면 EXISTING_CITATION — 중복 판정 없음)
                 정정사항 절(앞 40줄에 정정사항/정정내용/정정대상 공시서류)인지
③ 사건·증권·시점  문서 자신의 표제(과거 인용 구역 밖 제목 줄 → classifyReportForm, 없으면 headerTitle)로 현재 사건 종류
                 표 내용 어휘의 증권 역할: 강한 사채 구조 / 강한 주식 구조 우선, 약한 어휘(전환가액·기준주가 등)는 뒤
                 정정 비교표 시점: 정정 후(AFTER) 열이 현재 값 후보
④ 현재 사건 귀속 증거(긍정 근거가 있을 때만 CURRENT_EVENT)
   C1 문서가 정정 문서(정정신고(보고)·정정대상 공시서류·[기재정정]·정정사유+정정사항)이고 증권 역할이 충돌하지 않음
      → correction-report-own-correction-table
   C2 정정표 밖에 현재 사건 발행 조건 구조가 없고(표가 문서의 유일한 발행 구조) 증권 역할이 문서의 현재 사건과
      충돌하지 않음 → sole-current-event-correction-table (제목 없는 정상 현재 표를 무조건 제외하지 않는다)
   부정 근거(표 전체를 현재 사건 구역에서 제외 — Z90-2 span, reason `unproven_correction_table:<사유>`)
   E1 문서 표제가 증권 발행이 아닌 다른 사건(예: 회사분할결정) → document-event-not-securities-issuance
   E2 표의 증권 역할이 문서의 현재 증권과 다름 → security-role-mismatch:<문서>!=<표>
   E3 정정표 밖에 현재 사건 발행 구조가 이미 있음 → unproven-correction-table-with-current-structure
   E4 표의 사건·증권 정체 근거 불충분(역할 mixed/unknown) → mixed-security-correction-table /
      insufficient-event-identity-evidence
⑤ 가격·주식 수·금액 추출  제외 표 줄 범위를 forbiddenSpans(Z90-2) 에 합침 → buildCurrentScopeText/Html 이
                 처음부터 그 표를 보지 않는다. 정정사항 항목 추출(extractCorrectionTable)도 표 HTML 오프셋 범위로
                 그 표를 건너뛴다(skipRanges — mainDoc→document 좌표 이동량 반영).
⑥ 동일 사건 내 산술 검증  기존 가격·주식수·조달금액 정합·충돌 계약(PR-01~16·PX-01~04)을 현재 사건 값만으로 수행.
```

- 판정 근거는 `DocumentAttribution.tableAttributions` 에 표별로 보존한다: `tableId · outerStart/outerEnd · startLine/endLine · decision(CURRENT_EVENT|OTHER_EVENT|OTHER_SECURITY|UNATTRIBUTED|EXISTING_CITATION) · temporalRole · securityRole · reasonCodes · evidence · excluded`. 공개 `structured` 계약에는 노출하지 않는다(내부 전용 — `analyzeDocumentSemantics(document).attribution` 으로 접근).
- `price-evidence.ts` 는 **한 줄도 수정하지 않았다**(가격 추출기 예외 땜질 금지).

### 3.2 변경 파일 (7)

| 파일 | 변경 요지 |
|---|---|
| `artifacts/api-server/src/dart-bot/parse/table-event-attribution.ts` **(신규 485줄)** | 물리 표 범위 탐색·표→본문 줄 매핑·정정 비교표 식별·문서 사건/증권 역할 판별·귀속 결정(C1/C2·E1~E4)·근거 기록 |
| `artifacts/api-server/src/dart-bot/parse/document-attribution.ts` | `buildDocumentAttribution(documentText, mainDocHtml?, { correctionDocumentSignal? })` — 표제 Z90-2 판정 뒤 물리 표 귀속 실행, 제외 span 병합·표지 문구 재계산, `tableAttributions` 반환 |
| `artifacts/api-server/src/dart-bot/parse/structured-context.ts` | `buildDocumentAttribution(documentText, mainDoc, { correctionDocumentSignal })` 배선 — 정정 문서 신호는 `readCorrection` 과 같은 전문 머리 200,000자 기준(`정정신고(보고)`·`정정대상 공시서류`·`[기재정정]`) |
| `artifacts/api-server/src/dart-bot/parse/correction-table.ts` | `extractCorrectionTable(document, { skipRanges })` · `extractCorrectionTableItems(document, options)` · `excludedCorrectionTableRanges(attribution, mainDoc, document)` 공용 도우미 |
| `artifacts/api-server/src/dart-bot/parse/structured-fields/correction.ts` | 제외 표 범위를 건너뛰고 정정사항 항목 추출(전문 `document` 경로 포함) |
| `artifacts/api-server/src/dart-bot/parse/structured-fields/treasury-bond.ts` | 자기사채 취득·매도 정정사항 항목 조회 2곳에 같은 제외 범위 적용 |
| `artifacts/api-server/test/d03-r2a-event-attribution.test.mjs` **(신규 270줄)** | `ZA-01~10` 반례 시험(실제 `parseReportDocumentHtml`·`analyzeDocumentSemantics`·`applyParsedStructuredToExtracted` 사용) |

### 3.3 패치 검증

- `r2a-from-r1g.patch`: **57,196 B · sha256 `ad6ac88c6ba555dcf1cd1b7725d2bdc6cc99479a5b063001c200885edc9271cd` · 7파일 +825/−10**
- 깨끗한 R1-G 아카이브(`git archive aa656f8`: HEAD + cumulative-final)에서 `git apply --check` OK → 적용 후 7파일 `cmp` 전부 일치.
- `results/fingerprints.json`: 7파일 sha256/bytes, 패치 해시, 정규화 dist 지문.

---

## 4. `ZA-01~10` 반례 — 교정 전(R1-G) → 교정 후(R2-A)

시험: `artifacts/api-server/test/d03-r2a-event-attribution.test.mjs` (결과 원문 `results/za-before-after.json`, 로그 `logs/before-za-r1g.log`·`logs/after-za-r2a.log`).
현재 사건 자기 표 기대값(주식 발행): **issuePrice 1,527 · newShares 1,000,000 · fundingAmount 1,527,000,000**, referencePrice 2,500.

| ID | 반례(입력 요약) | 기대 업무 결과 | 교정 전(R1-G) 관측 | 교정 후(R2-A) |
|---|---|---|---|---|
| `ZA-01` | 현재 표 + 미표제 과거 정정표(정정 후 1,387·1,441,961·1,999,999,907) 혼재 | 현재 사건 정보 유지 | **FAIL** — 1,387 · 1,441,961 · 1,999,999,907 (혼입) | **PASS** — 1,527 · 1,000,000 · 1,527,000,000 · 제외 사유 `unproven-correction-table-with-current-structure` |
| `ZA-02` | 미표제 과거 정정표가 현재 표보다 **물리적으로 먼저** | 표 순서 무관 | **FAIL** — issuePrice 1,387 | **PASS** — 1,527 · 1,000,000 · 1,527,000,000 |
| `ZA-03` | 과거 정정표가 **행 8개 더 많음** | 행 수 무관 | **FAIL** — 1,387 · 1,441,961 · 1,999,999,907 | **PASS** — 현재 값 유지 |
| `ZA-04` | 과거 표가 **산술 정합**(1,400×1,400,000=1,960,000,000 · 1,387×1,441,961=1,999,999,907) | 현재 귀속 금지 | **FAIL** — issuePrice null · 1,441,961 · 1,999,999,907 | **PASS** — 현재 값 유지 |
| `ZA-05` | 과거 표의 정정 후 가격이 현재 가격과 **동일(1,527)** · 주식수 3,000,000·총액 4,581,000,000 | 가격 일치만으로 연결 금지 | **FAIL** — newShares 3,000,000 · funding 4,581,000,000 | **PASS** — 1,527 · 1,000,000 · 1,527,000,000 |
| `ZA-06` | 정상 현재 표에 **별도 표제 없음**(문서 표제 + 자기 표만) | 독립 근거로 정상 정보 유지 | 업무값 PASS(1,527·1,000,000·1,527,000,000) · 신규 증거 필드 부재로 단언 FAIL | **PASS** — 현재 값 유지 · `tableAttributions=[]` · `forbiddenSpans=[]` |
| `ZA-07` | 전환사채 문서(전환가액 2,500 · 권면총액 20,000,000,000) + 미표제 **주식** 정정표 | 증권별 분리 | **FAIL** — 전환가액 null · 1,387 · 1,441,961 · 1,999,999,907 | **PASS** — conversionPrice 2,500 · funding 20,000,000,000 · issuePrice null · newShares null(대조군과 동일) · 제외 사유 `security-role-mismatch:bond!=share` |
| `ZA-08` | (a) 표제가 **회사분할결정**(증권 발행 아님) + 미표제 주식 정정표 (b) 제목 없음 + 어휘 없는 일반 정정표 | 임의 확정 금지 · 근거 보존 | **FAIL** — (a) 1,387·1,441,961·1,999,999,907 | **PASS** — (a)(b) 모두 null · (a) `document-event-not-securities-issuance` · (b) `insufficient-event-identity-evidence` · Z90-2 span·evidence 보존 |
| `ZA-09` | 정상 현재 사건 저장 레코드(1527·1,000,000·1,527,000,000) + 같은 접수번호 재파싱에 미표제 정정표 혼입 → `applyParsedStructuredToExtracted` | 불확실한 표로 교체 금지 | **FAIL** — 재파싱 유입 1,387·1,441,961·1,999,999,907 이 저장값을 덮음 | **PASS** — 유입·저장 모두 1,527 · 1,000,000 · 1,527,000,000 · `replaced:false` |
| `ZA-10` | 과거 표의 **가격만** 현재(1,527)와 일치 · 주식수 1,441,961·총액 2,201,874,447(정합) (＋`항 목\|정정 사유\|정정 전\|정정 후` 항목형 변형) | 다른 금융 필드 혼입 금지 | **FAIL** — newShares 1,441,961 · funding 2,201,874,447 · (항목형) issuePrice null · correctionTableItems 오염 | **PASS** — 1,527 · 1,000,000 · 1,527,000,000 · referencePrice 2,500 · (항목형) issuePrice 1,527 · `correctionTableItems=[]` |

- **교정 전 0/10 → 교정 후 10/10 PASS**.
- `ZA-06` 은 업무 결과가 기준선에도 정상이었던 대조(과잉 제외 방지 확인)다 — 기준선 FAIL 은 `attribution.tableAttributions` 필드 부재 단언 때문이며, 기준선 probe 값도 1,527·1,000,000·1,527,000,000 로 동일했다.

---

## 5. 회귀 검증 (교정 후 최종 트리, 깨끗한 재빌드)

| 항목 | 결과 | 근거 로그 |
|---|---|---|
| 루트 `tsc -p tsconfig.json --noEmit` | **exit 0 (0 B)** | `logs/tsc-root.log` |
| `artifacts/api-server` `tsc -p tsconfig.json --noEmit` | **exit 0 (0 B)** | `logs/tsc-api.log` |
| `artifacts/dart-admin` `tsc -p tsconfig.json --noEmit` | exit 0 (0 B, 소스 무변경 확인) | (기준선 R1-G 값) |
| `node ./build.mjs` (api-server) | **exit 0** (빌드 스탬프 `version=20261228-2251 commit=aa656f8 buildTime=2026-12-28T22:51:27+09:00`) | `logs/build-api.log` |
| `test/d03-p2a-price-regression.test.mjs` | **18/18 PASS** | `logs/after-d03-p2a-price-regression.log` |
| `test/d03-r1b-price-conflict.test.mjs` (`PX-01~04`) | **4/4 PASS** (PX-01 1,387 · PX-02 null · PX-03 1,527 · PX-04 2,025) | `logs/after-d03-r1b-price-conflict.log` |
| `test/d03-p2c-identity-evidence.test.mjs` | **36/36 PASS** | `logs/after-d03-p2c-identity-evidence.log` |
| `test/d03-p1d-structural-fixes.test.mjs` | **14/14 PASS** | `logs/after-d03-p1d-structural-fixes.log` |
| `test/d03-r1b-rc2-semantic.test.mjs` | **6/6 PASS** | `logs/after-d03-r1b-rc2-semantic.log` |
| `test/d03-r2a-event-attribution.test.mjs` (`ZA-01~10`) | **10/10 PASS** | `logs/after-za-r2a.log` |
| `test/dart-golden.test.mjs` (렌더 골든) | **14/14 · diff 0** | `logs/after-dart-golden.log` |
| 골든 63 (`parseDocumentZip`→`parseReportDocumentHtml`, 필드별 해시) | **changedDocs 0 · changedFields 0** (R1-G golden63 대비) | `results/golden63-compare.json` · `results/golden63-final.json` · `logs/golden63.log` |
| `test/parse-golden-corpus.test.mjs` | 3/4 PASS — 스냅샷 불일치 **88건**(R1-G 기준선과 동일, 신규 0) | `logs/after-parse-golden-corpus.log` |
| 전체 `node --test test/*.test.mjs` | **1,377 tests · 1,316 PASS · 59 FAIL · 2 SKIP** — 실패 이름 집합 R1-G 59건과 **diff 0**(신규 실패 0), 신규 ZA 10건 PASS | `logs/full-node-test.log` · `results/full-node-test-fail-names.txt` |
| 실공시 63건 표 귀속 감사 | 정정 비교표 13개 전부 CURRENT_EVENT/EXISTING_CITATION · 오귀속 제외 0 · 줄 매핑 실패 0 | `results/attribution-63-audit.json` |

### 5.1 신규 변이 검증 — `R2A-MUT-01`·`R2A-MUT-02` (2/2 KILLED)

실행기 `scripts/run-r2a-mutations.mjs` · 결과 `results/mutation-verification.json` · 로그 `logs/mutations/`. 대상: `parse/table-event-attribution.ts` 1곳 정확 치환 → `node ./build.mjs` → 담당 시험 → 원복 → 재빌드 → 소스 sha·정규화 dist 지문 대조.

| 변이 | 제거·무력화한 규칙 | 담당 시험 | 검출된 실패 | 판정 | 원복 |
|---|---|---|---|---|---|
| `R2A-MUT-01` | 미표제 타 사건 정정표 제외 해제(`excluded=false`) | `d03-r2a-event-attribution.test.mjs` | **9건 FAIL** — ZA-01·02·03·04·05·07·08·09·10 (ZA-06 은 정정표 없음이라 통과) | **KILLED** | 소스 sha 일치 · 정규화 dist 지문 일치 |
| `R2A-MUT-02` | 제목 없는 정상 현재 정정표의 긍정 귀속 제거(모든 미표제 정정표를 제외 = 과잉 차단) | `d03-r1b-price-conflict.test.mjs` · `d03-p2a-price-regression.test.mjs` | **PX-01·PX-02 2건 FAIL** + **P2-A 14건 FAIL**(PR-01·02·03·05 등) | **KILLED** | 소스 sha 일치 · 정규화 dist 지문 일치 |

- 정규화 dist 지문(빌드 스탬프 version·commit·buildTime 정규화, api dist 전체 매니페스트): `results/mutation-verification.json:baseline.distFingerprint` · 원복 후 두 변이 모두 일치(`allRestored=true`).

---

## 6. 경계·무변경·정리

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f5234018261301610ca72474a69fda299223` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일, 쓰기·커밋·푸시·PR 0.
- **동결 증거**: `downloads/d03-p2r1-g-final-integrated-20261228/SHA256SUMS.txt` `sha256sum -c --quiet` exit 0 · `downloads/d03-p2r1-b-rc2-price-20261228/SHA256SUMS.txt` exit 0 — 수정 0 (`logs/frozen-r1g-verify.log`·`logs/frozen-r1b-verify.log`).
- **외부·운영**: 운영 DB 접속 0 · 외부 수집/네트워크 0 · 실 텔레그램 발송 0 · AI 호출 0 · GitHub 업로드 0. 시험은 DB 비의존 로컬 실행만 수행.
- **정리**: `/workspace/.tmp/d03_r2a/` 삭제 완료(임시 트리·빌드·프로브 포함). 산출물 폴더 밖에 새로 만든 파일 없음.

---

## 7. 잔여·한계

1. **cohort33 재실행 없음**: 33건 실문서 ZIP 저장소(84,404문서 보관소)는 이 격리 환경에 없어 재실행하지 않았다. 대신 실공시 골든 63건(정정 비교표 13개 포함) `changedDocs 0`, 전체 `node --test` 1,377건 신규 실패 0, 지정 회귀 전건 PASS 로 확인했다.
2. **ZA-09 는 저장 병합 진입점(`applyParsedStructuredToExtracted`) 수준 시험**이다 — DB·HTTP 경로의 실 재파싱은 R1-G `DB51`·`F6` 계약과 별개이며 본 작업은 DB 비의존 시험만 수행했다.
3. `alignIssuePriceWithFunding` 의 전문 폴백 가격 근거 수집(`collectPriceEvidence(fullText)`)은 이번 교정에서 손대지 않았다 — `issuePrice` 가 null 일 때만 도달하는 기존 계약이고, 현재 사건 가격 역할 지지 조건(PR-계약)을 별도로 통과해야 한다. 이번 표 혼입 경로(정정표의 가격·주식수·금액·항목)는 현재 사건 구역 제외와 정정사항 항목 제외로 모두 막혔다.
4. `ZA-06` 의 교정 전 FAIL 은 신규 증거 필드 부재 단언 때문이며 업무값 자체는 기준선에서도 정상이었다(§4).
5. 규칙의 긍정 근거 C1/C2 는 문서 자체의 정정 문서 신호·표제 사건·표 내용의 증권 역할 어휘에 근거한다. 실문서에서 새 유형의 정정 비교표가 나타나면 `attribution.tableAttributions` 의 reason/evidence 로 추적해 규칙을 확장할 수 있다.

---

## 8. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```
downloads/d03-p2r2-a-event-attribution-20261228/
  00-R2A-EVENT-ATTRIBUTION-REPORT.md      (본 보고서)
  r2a-from-r1g.patch                       (R1-G 기준 7파일, 57,196 B, ad6ac88c…)
  patch-files/                             (적용 후 7파일 사본)
  tests/d03-r2a-event-attribution.test.mjs (ZA-01~10 시험 사본)
  scripts/run-r2a-mutations.mjs            (신규 변이 실행기)
  results/
    za-before-after.json
    mutation-verification.json
    golden63-compare.json · golden63-final.json
    regression-summary.json · fingerprints.json
    attribution-63-audit.json · full-node-test-fail-names.txt
  logs/
    before-za-r1g.log · after-za-r2a.log
    after-d03-p2a-price-regression.log · after-d03-p2c-identity-evidence.log
    after-d03-p1d-structural-fixes.log · after-d03-r1b-rc2-semantic.log
    after-d03-r1b-price-conflict.log · after-dart-golden.log · after-parse-golden-corpus.log
    tsc-root.log · tsc-api.log · build-api.log · golden63.log · full-node-test.log
    mutations/R2A-MUT-01-*.log · R2A-MUT-02-*.log
    frozen-r1g-verify.log · frozen-r1b-verify.log
  SHA256SUMS.txt                           (자기 제외 비순환)
```
