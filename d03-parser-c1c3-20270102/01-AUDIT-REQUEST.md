# D-03 파서 C-1~C-4 구조 교정 + 990건 재검증 — 외부 독립 감사 요청

- 제출일: 2027-01-02 (KST)
- 작업명: `D03-PARSER-C1C4-STRUCTURAL-FIX-01` — D-03 파서 `C-1~C-4` 구조 교정 + 13건 원문 1:1 대조 회귀 고정 + 990건 오프라인 재파싱 재검증
- 승인 근거: `[#187362]` ① `C-1~C-3 (+ 정정 전 오채택 가드)` 로컬 격리 패치 + 13건 회귀 테스트 고정 · 게시 승인 `[#187427]` ①
- 선행 보고: 990건 재파싱 표본 diff(`d03-db-reparse-sample-diff-20270102`, 패키지 `d03-phase-b-b0b3-tg02-audit-20270102`)의 회귀 의심 7건(R-1~R-7) → 13건 원문 1:1 대조 정답표(`d03-reparse-13cases-groundtruth-20270102.md`) → 이번 구조 교정
- 경계(구현·검증 단계): 정본 후보 저장소·운영 `dart2`·운영 DB·텔레그램·OpenDART·`rhk103/dart`·`rhk103/DART-` 변경 **0회**. 테스트 DB는 실행마다 폐기되는 격리 PostgreSQL 클러스터(`scripts/closeout-db-guard.mjs`). 재파싱 입력은 오프라인 표본 990건(`fetchBlocked=0`).
- 경계(게시 단계): `rhk103/DART-` 감사자료 전용 공개 저장소 `main`의 **신규 폴더 `d03-parser-c1c3-20270102/` 추가만**(`+A`만, 기존 파일 수정·삭제 0). `d03_only: true`, `iaas_mixed: false`, `production_changed: false`, `telegram_sent: 0`.

## 1. 요약

| 게이트 | 결과 |
|---|---|
| 신규 회귀 테스트(13건 + 구조 규칙 5건) | **18/18 PASS** (`artifacts/api-server/test/d03-parser-c1c3-regression.test.mjs`) |
| API 표적 스위트 | **297/297 PASS** (기존 33파일 279/279 + 신규 18/18) |
| R17-G 27파일 스위트 | **417/417 PASS** |
| golden63 | **61/63 무변화 + 2건 변동 공개**(둘 다 원문 근거 있는 개선; §5) |
| `tsc` 3종(libs·API·Admin) | **rc 0 / rc 0 / rc 0** |
| API 클린 빌드 | **rc 0** · dist 198파일 · manifest SHA-256 `6800518406e78f42e8d3851a214458561304853c1907dfa5f9f63fe0a0a05b18` (version `20270102-1318`, commit `d03-c1c3-r1`) |
| 990건 재파싱 diff (before `612053b8…` vs after `68005184…`) | **990/990 성공 · 예외 0 · `fetchBlocked=0` · 의도치 않은 새 회귀 0건** |

- **baseline API dist manifest**: `612053b8bbd2cd7718d3931e3d6bbaa82945ce7c8051e16b9728d40c332dc05d` (TG-02 allowlist guard 빌드, 198파일) — 같은 manifest 알고리즘으로 재현 확인.
- manifest 알고리즘: dist 폴더 전체 파일의 `relPath:bytes:sha256(file)` 줄을 정렬해 `\n`으로 이어 SHA-256. `dist/routes/health.mjs`에 빌드 시각 `version` 문자열이 박히므로 새 해시는 `20270102-1318` 빌드 식별자이며, 소스 내용은 990건 재파싱에 쓴 빌드와 동일하다.
- **하드코딩 0**: 회사명·접수번호·숫자 예외 없이 일반 구조 규칙으로만 구현(회사명을 가상 회사명으로 치환한 합성·변형 문서 시험으로 고정 — `C1-SYN`/`C1-SYN-2`/`C2-SYN`/`C3-SYN`/`C4-SYN`).

## 2. 변경 파일 (소스 6 + 신규 시험 1)

패치 diff: `d03-parser-c1c3-patch-20270102.diff` (995줄, 62,710 B, sha256 `5ba3f12f7765d58264cfec1eddaed8cf971fbdae8bb1850d80fdd1f1e549fe9a`)

| 파일 | 규모 | 내용 |
|---|---|---|
| `artifacts/api-server/src/dart-bot/format.ts` | +3/−0 | `<style>`·`<script>` 블록 본문 텍스트 제거 |
| `artifacts/api-server/src/dart-bot/parse/document-attribution.ts` | +71/−4 | C-1: `document.xml` 자체 `<title>` 표제 인식·자체 표제 줄을 인용 판정에서 배제 |
| `artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts` | +4/−2 | C-2: 물리 셀 키에 `nestedItemIndex` 반영 |
| `artifacts/api-server/src/dart-bot/parse/structured-fields/conversion.ts` | +66/−19 | C-3 정정 후 전환가액 우선 · C-4 `afterMissing` 가드 |
| `artifacts/api-server/src/dart-bot/parse/table-event-attribution.ts` | +123/−27 | C-2: 중첩 하위표 쌍 복원·정정 열 side 판정(미확정 `UNRESOLVED` 보류) |
| `artifacts/api-server/src/dart-bot/parse/tables.ts` | +128/−39 | C-2: 중첩 `<TABLE>` 깊이 인식 스캐너 · 홑따옴표 ROWSPAN/COLSPAN 속성 |
| `artifacts/api-server/test/d03-parser-c1c3-regression.test.mjs` | 신규 222줄 | 회귀 고정 시험 18건 (+ 원문 픽스처 13 html, diff 미포함·해시만 기록) |

### 구조 교정 내역

- **C-1 — `document.xml` 자체 `<title>` 표제·`<style>` 노이즈**: `format.ts` `preserveTableStructure`가 `<style>`·`<script>` 블록을 본문에서 제거하고, `document-attribution.ts` `documentXmlOwnTitle()`이 `document.xml`의 `<title>` 텍스트를 `ownTitle`로 먼저 등록해 같은 제목의 서식명 줄을 `documentTitleLineIndexes`로 지정 → 인용 판정(`dated_cited_disclosure_title` 등)에서 자체 표제 줄을 배제. `findOwnTitle`은 문서 첫 표제가 `subsidiary_disclosure_title`이어도 그 표제 사건이 호스트 문서 사건과 같으면 인용이 아닌 자체 표제로 인정. 결과: 하림지주 `20261218900786`·`20261218900787`, AK홀딩스 `20261222800756`의 `fundingAmount/newShares/issuePrice` 복원.
- **C-2 — 정정 비교표 안 중첩 하위표·홑따옴표 ROWSPAN/COLSPAN**: `tables.ts` `parseTableRowsWithOffsets`를 중첩 `<TABLE>` 깊이 인식 스캐너로 재작성(바깥 표 depth 0의 `<TR>/<TD>`만 수집, 짝 맞는 `<TABLE>…</TABLE>`에만 깊이 적용). `attribute()`가 `rowspan='5'` 홑따옴표 속성도 읽음. `table-event-attribution.ts`는 평탄화된 하위표 셀을 `라벨 (단위) 값` 쌍으로 복원하고, 열 물리 위치 우선·압축/반복 행은 라벨·값 그룹 순서·확정 불가는 `UNRESOLVED`(AFTER 집계 제외)로 보류. 하위표의 `-` 항목은 afterMissing 셀로 만들지 않음. 결과: 한솔아이원스 `20261210000176`(시설자금 `44,210,880,000`), 한울소재과학 `20261210000667`(`799,999,458` + `2,200,000,000` = `2,999,999,458`).
- **C-3 — 정정 후 전환가액 우선**: `correctedConversionPriceFromAfter()` 신설 — ① `(금번·최종) 조정 후 (전환·행사·교환)가액 : N원` 명시 문장은 문단 길이와 무관하게 마지막 값 채택, ② 짧은 정정 후 칸의 `(조정후) 전환가액(원) - N`(끝 `원` 선택) 채택, `조정 전`·`산정`·`최대/최저` 문맥 제외. 평문 `산정 (전환·행사·교환)가액은 N원`은 `looseValues`·`conversionUndeterminedConflict` 양쪽에서 배제. `price_adjustment` 서식은 파서가 이미 산출한 `priceAdjustment.after`를 표·평문 후보보다 먼저 연결. 결과: 씨유메디칼 `20261209900431` `conversionPrice` 2,317 → **2,500**(`lowestAdjustmentPrice 1,866` 유지). 990건에서 `price_adjustment` 서식 52건의 `conversionPrice`가 기존 `priceAdjustment.after` 값으로 채워짐.
- **C-4 — 정정 전 오채택 가드**: 정정 후 공란(`afterMissing=true`)인 CONFIRMED `NEW_SHARES` 셀이 있으면 전환주식수 텍스트·표 폴백(`convertibleShareFallback`, `rowTerms`)을 차단. 결과: 엑스플러스 `20261230000828`(3,800,217 → ∅), 제이에스링크 `20261231000476`(762,321 → ∅), 같은 서식 `20261218000295`·`20261231000603`도 ∅.

## 3. 13건 원문 1:1 대조 결과 (전건 PASS)

| 접수번호 | 회사 | 묶음 | 변동(before → after) | 판정 |
|---|---|---|---|---|
| `20261218900786` | 하림지주 | C-1 | fundingAmount ∅→20,000,000,000 · newShares ∅→20,000 · issuePrice ∅→1,000,000 | PASS |
| `20261218900787` | 하림지주 | C-1 | fundingAmount ∅→12,000,000,000 · newShares ∅→12,000 · issuePrice ∅→1,000,000 | PASS |
| `20261222800756` | AK홀딩스 | C-1 | fundingAmount ∅→30,268,300,000 · newShares ∅→5,300,000 · issuePrice ∅→5,711 | PASS |
| `20261210000176` | 한솔아이원스 | C-2 | fundingAmount ∅→44,210,880,000 · useOfFundsItems → `[{시설자금,44,210,880,000}]` | PASS |
| `20261210000667` | 한울소재과학 | C-2 | fundingAmount ∅→2,999,999,458 | PASS |
| `20261208000319` | 코아스템켐온 | 철회 정상 유지 | 변화 없음(∅ 유지, 오탐 없음) | PASS |
| `20261209900431` | 씨유메디칼 | C-3 | conversionPrice 2,317 → 2,500 | PASS |
| `20261230000828` | 엑스플러스 | C-4 | newShares 3,800,217 → ∅ | PASS |
| `20261231000476` | 제이에스링크 | C-4 | newShares 762,321 → ∅ | PASS |
| `20261210000713` | 아이티아이즈 | 기존 개선 유지 | 변화 없음(disclosedDiscountRate=-25) | PASS |
| `20261208000248` | 영진약품 | 기존 개선 유지 | 변화 없음(newShares=12,556,278) | PASS |
| `20261214800429` | 엘앤에프 | 기존 개선 유지 | 변화 없음(exactIssuanceName 유지) | PASS |
| `20261208900429` | 오가노이드사이언스 | 기존 개선 유지 | 변화 없음(lowestAdjustmentPrice=16,470) | PASS |

## 4. 신규 회귀 테스트 18건

- 13건 원문 대조 케이스 + 구조 규칙 합성/변형 5건: `C1-SYN`/`C1-SYN-2`(회사명 치환 문서에서도 동일 복원 — 회사명 하드코딩 아님을 고정, `<style>` 내용 비노출), `C2-SYN`(홑따옴표 `rowspan='2'` + 중첩 하위표 → AFTER 열만 채택), `C3-SYN`(조정후 전환가액 2,500 채택), `C4-SYN`(정정 후 `-` 신주수 칸 → 정정 전 폴백 금지).
- 원문 픽스처 13건 SHA-256은 결과 JSON `newTest.fixture_sha256`에 전건 기록(파일 경로 `artifacts/api-server/test/fixtures/c1c3-regression/<접수번호>.html`).

## 5. 기존 회귀 게이트

- **API 표적 34파일 297/297 PASS**(기존 279 + 신규 18), **R17-G 27파일 417/417 PASS**, **tsc 3종 rc 0**, **API 클린 빌드 rc 0**.
- **golden63**: 61/63 무변화, 2건 변동(공개) — 둘 다 `price_adjustment` 서식에서 C-3 `priceAdjustment.after` 우선 연결이 작동한 개선이며 원문과 일치:
  - 한진 `20261026800139` `conversionPrice` ∅→**16,690** (원문 `⑦ 조정 후 전환가액 : 16,690원(호가단위 절상)`)
  - 에이팩트 `20261117900359` `conversionPrice` ∅→**4,776** (원문 `3) 조정후 행사가액: 4,776원`)
  - 주의: 기존 golden 해시 기대값을 쓰는 다른 파이프라인이 있다면 이 2건 갱신이 필요(현 작업장에서는 비교 결과로만 기록).

## 6. 990건 오프라인 재파싱 재검증

- 입력: 오프라인 표본 990건(`sample-990.jsonl.gz`), before = baseline dist `612053b8…`, after = 새 dist `68005184…`. **990/990 파싱 성공 · 실패 0 · `fetchBlocked=0`**(외부 호출 0).
- 전체 구조화 필드 deep-diff: **112행 / 9필드 변동** — `conversionPrice 52 · outstandingBonds 44 · fundingAmount 5 · newShares 8 · issuePrice 3 · treasuryShare 3 · isWithdrawal 1 · callOption 1 · treasuryBondSale 1`.
- **핵심 필드 변동 68건 = 신규 채움 63 · 값 변경 1 · 신규 공란 4**. 신규 공란 4건(`20261218000295`·`20261230000828`·`20261231000476`·`20261231000603`)은 전부 정정 후 `-`인 `AFTER_MISSING` 셀이 확인된 의도된 C-4 대상. **의도치 않은 새 회귀 0건.**
- `conversionPrice` 변동 52건은 전부 `priceAdjustment.after`와 같은 값으로 정렬(51 신규 채움 + 1 값 변경). `outstandingBonds` 44건은 홑따옴표 ROWSPAN/COLSPAN 격자 교정으로 미상환 전환사채 표 첫 행 복원. 상세 전수 표는 보고서 §6.

## 7. 남긴 것 / 주의 (숨기지 않고 공개)

- 한솔아이원스 `20261210000176` `issuePrice` 9,120 vs 원문 정정 후 6,720 — **기존 불일치(선행 보고 §E-2)**, before=after=9,120으로 이번 C-1~C-4 범위 밖·재파싱 회귀 아님. 후속 과제 후보(비차단).
- golden63 변동 2건은 개선이나 기존 기대값 갱신 필요 가능(§5).

## 8. 검토·판정 요청 범위

1. **C-1~C-4 구조 교정의 타당성**: 땜질·하드코딩 없이 일반 구조 규칙으로 구현됐는지, 13건 원문 정답 대조 PASS와 합성·변형 시험 5건이 타당한지, 새 회귀 0(golden63 2건은 개선)이 충분한 근거인지.
2. **운영 배포 승인 권고 여부**: 새 API dist `68005184…`(`20270102-1318`)를 운영 `dart2`에 배포할 것을 권고하는지. (이 패키지 게시 자체는 운영 배포가 아니며, 본 요청은 판정 요청이다.)
3. **잔여 항목 분리**: 한솔아이원스 `issuePrice` 기존 불일치·golden63 기대값 2건 갱신을 비차단 백로그로 분리해도 되는지.

## 9. 패키지 파일

| 파일 | 내용 |
|---|---|
| `01-AUDIT-REQUEST.md` | 본 감사 요청서 |
| `00-CASE-MANIFEST.json` | 케이스 메타·플래그·파일 목록/바이트/SHA-256 |
| `02-SENSITIVE-SCAN.json` · `PASS_0_HITS` · `PASS_0_HITS.json` | 전 파일 민감정보 스캔(토큰·API 키·비밀번호·개인 chat_id·이메일·실명·IP·절대 개인 경로) 0 hits |
| `d03-parser-c1c3-patch-20270102.diff` | 구조 패치 diff(소스 6파일 + 신규 시험 1파일) |
| `d03-parser-c1c3-report-20270102.md` | 상세 보고서(게이트·변동 전수 표·산출물) |
| `d03-parser-c1c3-result-20270102.json` | 결과 JSON(게이트·13건·990건·잔여) |
| `SHA256SUMS.txt` | 폴더 내 나머지 전체 파일 SHA-256(`sha256sum -c` 검증용) |

- 공개 DART 공시 회사명·접수번호는 감사 대상 식별용 공개 기록이며 개인정보가 아니다. 스캔에서 허용한 항목은 루프백 표기 `127.0.0.1`(시험용 DB URL)과 공개 식별자뿐이다.

## 표준 문구

"안전 경계 유지 + 비차단 분리 + 실가동 최단 경로"

```json
{"d03_only": true, "iaas_mixed": false, "production_changed": false, "telegram_sent": 0, "product_repo_write": 0, "deployment_authorized": false, "operational_change": 0}
```
