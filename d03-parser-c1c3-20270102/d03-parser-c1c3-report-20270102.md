# D-03 파서 C-1~C-3 구조교정 + 정정 전 오채택 가드 — 로컬 격리 패치·13건 회귀 고정·990건 재파싱 재검증 보고

- 작성: 2027-01-02 · 승인 근거: **`[#187362]` ① C-1~C-3 (+ 정정 전 오채택 가드) 로컬 격리 패치 + 13건 회귀 테스트 고정 (추천)**
- 근거 보고서: `/workspace/downloads/d03-reparse-13cases-groundtruth-20270102.md`
- 작업장: `/workspace/.tmp/d03-parser-c1c3-20270102/repo` (직전 allowlist 작업장 `d03-b23-allowlist-20270102/repo` 복제)
- **경계 준수**: 정본 후보 저장소·운영 `dart2`·운영 DB·텔레그램·`rhk103/dart`·`rhk103/DART-` 변경 **0회**. 외부 API/OpenDART/텔레그램 호출 **0회**(재파싱 `fetchBlocked=0`). 테스트 DB는 실행마다 폐기되는 격리 PostgreSQL 클러스터(`scripts/closeout-db-guard.mjs`).
- 하드코딩 0: 회사명·접수번호·숫자 예외 없이 일반 구조 규칙으로만 구현(합성·회사명 치환 문서 시험으로 고정).

## 1. 결론 요약

| 게이트 | 결과 |
|---|---|
| 신규 회귀 테스트(13건 + 구조 규칙 5건) | **18/18 PASS** (`artifacts/api-server/test/d03-parser-c1c3-regression.test.mjs`) |
| API 표적 스위트 | **297/297 PASS** (기존 33파일 279/279 + 신규 파일 18/18) |
| R17-G 27파일 스위트 | **417/417 PASS** |
| golden63 | 61/63 무변화 · **2건 변동 공개**(둘 다 원문 근거 있는 개선; §5) |
| `tsc` 3종(libs·API·Admin) | **rc 0 / rc 0 / rc 0** |
| API 클린 빌드 | **rc 0** · dist 198파일 · manifest SHA-256 `6800518406e78f42e8d3851a214458561304853c1907dfa5f9f63fe0a0a05b18` (version `20270102-1318`, commit `d03-c1c3-r1`) |
| 990건 재파싱 diff (before `612053b8` vs after `68005184`) | **990/990 예외 0** · `fetchBlocked=0` · 변동 112행/9필드 · 핵심 필드 신규 공란 회귀 **0건**(새로 비워진 4건은 전부 의도된 C-4 afterMissing 가드 대상) |

## 2. 구조 교정 내역 (땜질·하드코딩 없음)

### C-1 — `document.xml` 자체 `<title>` 표제·`<style>` 노이즈 (`format.ts`, `document-attribution.ts`)
- `format.ts` `preserveTableStructure`: `<style>…</style>`·`<script>…</script>` 블록을 본문 텍스트에서 제거(태그만 지우면 CSS 규칙이 `AttributionLine`·`documentText` 첫 줄들을 오염).
- `document-attribution.ts` `documentXmlOwnTitle()`: `document.xml`의 `<title>` 텍스트(`회사/서식명/(날짜)서식명`)를 `ownTitle`로 먼저 등록하고, 같은 제목의 서식명 줄(제목줄 +1~+4줄)을 짝지어 `documentTitleLineIndexes`로 지정 → `detectForbiddenSpans`의 인용 판정(`dated_cited_disclosure_title` 등)에서 자체 표제 줄을 배제.
- `findOwnTitle`: 문서 첫 표제가 `…(종속회사의 주요경영사항)` 같은 `subsidiary_disclosure_title`이어도 그 표제의 사건이 호스트 문서 사건(`declaredForm`)과 같으면 인용이 아닌 자체 표제로 인정.
- 결과: 하림지주 `20261218900786`·`20261218900787`, AK홀딩스 `20261222800756` — 문서 전체가 Z90-2(과거 인용)로 덮여 `fundingAmount/newShares/issuePrice`가 비던 문제 복원.

### C-2 — 정정 비교표 안 중첩 하위표·홑따옴표 ROWSPAN/COLSPAN (`tables.ts`, `table-event-attribution.ts`, `financial-fact-identity.ts`)
- `tables.ts` `parseTableRowsWithOffsets`: **중첩 `<TABLE>` 깊이 인식 스캐너**로 재작성. 바깥 표(depth 0)의 `<TR>/<TD>`만 행·셀로 수집하고, 정정 전/후 칸 안 하위표의 `<TR>`을 바깥 표 2셀 행으로 평탄화하지 않는다(하위표 글자는 셀 텍스트로 보존). 짝이 맞는 `<TABLE>…</TABLE>`에만 깊이를 적용해, 호출부가 바깥 표를 잘라 넘긴 조각(짝 없는 `<TABLE`)이 표 전체를 비우는 일을 방지(예: 스피어 `20260102000446`).
- `tables.ts` `attribute()`: `rowspan='5'` 같은 **홑따옴표 속성**도 읽는다(공개 뷰어 HTML은 홑따옴표를 씀 — 종전에는 ROWSPAN/COLSPAN이 무시돼 격자가 밀렸다).
- `table-event-attribution.ts`:
  - 평탄화된 하위표 셀을 `라벨 (단위) 값` 쌍(`FlattenedNestedPair`)으로 복원해 각각 사실로 등록. 한 물리 셀에서 나온 별개 하위 항목은 `nestedItemIndex`로 구분(`financial-fact-identity.ts` `physicalCellKey`에 반영) — 두 용도 합산이 물리 셀 중복 제거로 사라지지 않는다.
  - **side 판정**: 열 머리글에 맞게 놓인 행은 **열 물리 위치** 우선, 압축 행(헤더 폭에 맞지 않게 한쪽 정정 열에만 몰림)·반복 라벨 행은 라벨·값 그룹 순서, 어느 쪽으로도 확정되지 않으면 `UNRESOLVED`(AFTER 집계 제외)로 보류. 정정 전으로 단정하지 않는다.
  - 하위표의 `-` 항목은 afterMissing 셀로 만들지 않는다(한 용도만 유효한 목록 합계 보존). 셀 전체가 공란이거나 정정 후 셀이 `-`이면 기존대로 `AFTER_MISSING`.
- 결과: 한솔아이원스 `20261210000176`(시설자금 `44,210,880,000`, 정정 후 셀 AFTER), 한울소재과학 `20261210000667`(운영자금 `799,999,458` + 채무상환자금 `2,200,000,000` = `2,999,999,458`).

### C-3 — 정정 후 전환가액 우선 (`structured-fields/conversion.ts`)
- `correctedConversionPriceFromAfter()` 신설: ① `(금번·최종) 조정 후 (전환·행사·교환)가액 : N원` 명시 문장은 **문단 길이와 무관**하게 마지막 값을 채택, ② 짧은 정정 후 칸의 `(조정후) 전환가액(원) - N`(끝 `원` 선택)을 채택. `조정 전`·`산정`·`최대/최저` 문맥은 제외.
- 평문의 `산정 (전환·행사·교환)가액은 N원` 문맥을 `looseValues` 후보와 `conversionUndeterminedConflict` 양쪽에서 배제.
- `price_adjustment` 서식(전환가액 조정 안내공시)은 파서가 이미 산출한 `priceAdjustment.after`를 표·평문 후보보다 먼저 연결.
- 표 라벨 `조정후 전환가액(원)` 접두 허용(합병 문맥 표는 제외).
- 결과: 씨유메디칼 `20261209900431` `conversionPrice` 2,317 → **2,500**(`priceAdjustment.after`와 일치, `lowestAdjustmentPrice 1,866` 유지). 990건에서 `price_adjustment` 서식 52건의 `conversionPrice`가 기존 `priceAdjustment.after` 값으로 채워짐(§6).

### C-4 — 정정 전 오채택 가드 (`structured-fields/conversion.ts`)
- 정정 후 공란(`afterMissing=true`)인 CONFIRMED `NEW_SHARES` 셀이 있으면, 전환주식수 텍스트·표 폴백(`convertibleShareFallback`, `rowTerms`)을 차단해 정정 전 숫자를 되살리지 않는다.
- 결과: 엑스플러스 `20261230000828`(3,800,217 → ∅), 제이에스링크 `20261231000476`(762,321 → ∅). 같은 서식 990건의 `20261218000295`·`20261231000603`도 동일하게 ∅ 처리.

## 3. 13건 원문 정답 대조 (before → after)

| 접수번호 | 회사 | 묶음 | 변동(before → after) | 원문 정답 | 판정 |
|---|---|---|---|---|---|
| `20261218900786` | 하림지주 | C-1 | `fundingAmount` ∅ → **20,000,000,000**; `newShares` ∅ → **20,000**; `issuePrice` ∅ → **1,000,000** | fundingAmount=20,000,000,000; newShares=20,000; issuePrice=1,000,000 | PASS |
| `20261218900787` | 하림지주 | C-1 | `fundingAmount` ∅ → **12,000,000,000**; `newShares` ∅ → **12,000**; `issuePrice` ∅ → **1,000,000** | fundingAmount=12,000,000,000; newShares=12,000; issuePrice=1,000,000 | PASS |
| `20261222800756` | AK홀딩스 | C-1 | `fundingAmount` ∅ → **30,268,300,000**; `newShares` ∅ → **5,300,000**; `issuePrice` ∅ → **5,711** | fundingAmount=30,268,300,000; newShares=5,300,000; issuePrice=5,711 | PASS |
| `20261210000176` | 한솔아이원스 | C-2 | `fundingAmount` ∅ → **44,210,880,000**; useOfFundsItems `[{운영자금,20,000,000,000}]` → **`[{시설자금,44,210,880,000}]`**, 정정 후 셀 AFTER `USE_OF_FUNDS_AMOUNT=44,210,880,000` | fundingAmount=44,210,880,000; newShares=6,579,000; issuePrice=9,120 (기존 불일치 유지, 원문 정정 후 6,720) | PASS |
| `20261210000667` | 한울소재과학 | C-2 | `fundingAmount` ∅ → **2,999,999,458** | fundingAmount=2,999,999,458; newShares=3,667,481; issuePrice=818 | PASS |
| `20261208000319` | 코아스템켐온 | 정상(철회) 유지 | 변화 없음 (before=after, 정답 유지) | fundingAmount=∅; conversionPrice=∅; newShares=∅ | PASS |
| `20261209900431` | 씨유메디칼 | C-3 | `conversionPrice` 2,317 → **2,500** | conversionPrice=2,500 | PASS |
| `20261230000828` | 엑스플러스 | C-4 | `newShares` 3,800,217 → **∅** | newShares=∅ | PASS |
| `20261231000476` | 제이에스링크 | C-4 | `newShares` 762,321 → **∅** | newShares=∅ | PASS |
| `20261210000713` | 아이티아이즈 | 기존 개선 유지 | 변화 없음 (before=after, 정답 유지) | disclosedDiscountRate=-25 | PASS |
| `20261208000248` | 영진약품 | 기존 개선 유지 | 변화 없음 (before=after, 정답 유지) | newShares=12,556,278 | PASS |
| `20261214800429` | 엘앤에프 | 기존 개선 유지 | 변화 없음 (before=after, 정답 유지) | exactIssuanceName=제11회 무기명식 무이권부 무보증 사모 전환사채 | PASS |
| `20261208900429` | 오가노이드사이언스 | 기존 개선 유지 | 변화 없음 (before=after, 정답 유지) | lowestAdjustmentPrice=16,470 | PASS |

- `20261210000176` 한솔아이원스의 `issuePrice`는 before 9,120 / after 9,120 그대로다(원문 정정 후 예정발행가 6,720 — 지침 보고서 §E-2가 명시한 **기존 불일치**로, 이번 C-1~C-4 범위 밖·재파싱 회귀 아님). 숨기지 않고 남긴다.
- `20261208000319` 코아스템켐온은 철회(전체삭제) 정정본으로 조달·전환가·신주수 ∅가 원문 정답이며 before/after 동일(오탐 유지 없음).

## 4. 신규 회귀 테스트 (고정 시험 18건)

파일: `artifacts/api-server/test/d03-parser-c1c3-regression.test.mjs` · 원문 픽스처: `artifacts/api-server/test/fixtures/c1c3-regression/<접수번호>.html` (13건, 샘플 재파싱과 같은 문서 선택 규칙: 최신 zip 우선, 없으면 최신 viewer)
- 13건: `C1-01/C1-02`(하림지주), `C1-03`(AK홀딩스), `C2-01`(한솔아이원스), `C2-02`(한울소재과학), `C3-01`(씨유메디칼), `C4-01/C4-02`(엑스플러스·제이에스링크), `C4-03`(코아스템켐온 철회), 유지 4건(아이티아이즈·영진약품·엘앤에프·오가노이드사이언스).
- 구조 규칙 합성/변형 시험 5건:
  - `C1-SYN` / `C1-SYN-2`: 하림지주·AK홀딩스 원문의 **회사명만 가상 회사명으로 치환**한 문서도 동일 복원(회사명 하드코딩 아님을 고정), `<style>` 내용이 줄로 남지 않음.
  - `C2-SYN`: 홑따옴표 `rowspan='2'` 정정 비교표 + 정정 전/후 칸 안 중첩 하위표 → AFTER 열 값만 채택.
  - `C3-SYN`: `조정후 전환가액(원) - 2,500`(끝 원 없음) + `산정 전환가액은 2,317원이나 … 2,500원` 문단 → 2,500.
  - `C4-SYN`: 정정 후 `-` 신주수 칸 → 정정 전 숫자 폴백 금지.

## 5. 기존 회귀 게이트

- **API 표적**: 34파일 **297/297 PASS** rc 0 (기존 `d03-pcs-tg02-allowlist-guard` 포함 279건 + 신규 18건) — `logs/final-api.json`
- **R17-G 27파일**: **417/417 PASS** rc 0 — `logs/final-r17.json`
- **golden63**: 63문서 중 61문서 무변화, **2문서·2필드 변동(공개)** — `logs/final-golden63.json`

| 문서 | 회사 | 필드 | before | after | 원문 근거 |
|---|---|---|---|---|---|
| `20261026800139` | 한진 | `conversionPrice` | ∅ | 16,690 | `⑦ 조정 후 전환가액 : 16,690원(호가단위 절상)` |
| `20261117900359` | 에이팩트 | `conversionPrice` | ∅ | 4,776 | `3) 조정후 행사가액: 4,776원` |

  두 건 모두 `price_adjustment` 서식에서 C-3 `priceAdjustment.after` 우선 연결이 작동한 결과로 원문 값과 일치한다.

- **tsc 3종**: libs rc 0 · API rc 0 · Admin rc 0 — `logs/tsc-libs.log`, `logs/tsc-api.log`, `logs/tsc-admin.log`
- **API 클린 빌드**: rc 0 (4024ms, 198파일, version `20270102-1318`, commit `d03-c1c3-r1`)
  - **새 dist manifest SHA-256**: `6800518406e78f42e8d3851a214458561304853c1907dfa5f9f63fe0a0a05b18` (manifest = 정렬된 `rel:size:sha256` 줄들을 `
`으로 이어 sha256; 같은 알고리즘으로 baseline `612053b8bbd2cd7718d3931e3d6bbaa82945ce7c8051e16b9728d40c332dc05d` 재현 확인)
  - 참고: `dist/routes/health.mjs`에 빌드 `version`(빌드 시각) 문자열이 박혀 같은 소스라도 빌드 시각이 바뀌면 manifest 해시가 달라진다 — 위 해시는 `20270102-1318` 빌드 식별자다(소스 내용은 990건 재파싱에 쓴 빌드와 동일).

## 6. 표본 990건 전체 재파싱 diff (before C-1~C-4 vs after C-1~C-4)

- 입력: `/workspace/.tmp/d03-db-reparse-diff-20270102/data/sample-990.jsonl.gz` (990 공시)
- before: `parsed-990.jsonl` (dist `612053b8…`) · after: `/workspace/.tmp/d03-parser-c1c3-20270102/data/parsed-990-after.jsonl` (dist `68005184…`)
- 결과: **990/990 파싱 성공, 실패 0, `fetchBlocked=0`** (외부 호출 0)
- 전체 구조화 필드 deep-diff: **112행 / 9필드 변동** — `conversionPrice 52 · outstandingBonds 44 · fundingAmount 5 · newShares 8 · issuePrice 3 · treasuryShare 3 · isWithdrawal 1 · callOption 1 · treasuryBondSale 1`
- **핵심 필드 변동: 68건** = 신규 채움 63 · 값 변경 1 · 신규 공란 4(**전부 의도된 C-4 대상**). **의도치 않은 새 회귀 0건.**

### 6-1. `fundingAmount` 변동 전수 (5건, 공란화 0)
| 접수번호 | 필드 | 종류 | 변동 |
|---|---|---|---|
| `20261210000176` | fundingAmount | newly-filled | ∅ → 44210880000 |
| `20261210000667` | fundingAmount | newly-filled | ∅ → 2999999458 |
| `20261218900786` | fundingAmount | newly-filled | ∅ → 20000000000 |
| `20261218900787` | fundingAmount | newly-filled | ∅ → 12000000000 |
| `20261222800756` | fundingAmount | newly-filled | ∅ → 30268300000 |

### 6-2. `issuePrice` 변동 전수 (3건, 공란화 0)
| 접수번호 | 필드 | 종류 | 변동 |
|---|---|---|---|
| `20261218900786` | issuePrice | newly-filled | ∅ → 1000000 |
| `20261218900787` | issuePrice | newly-filled | ∅ → 1000000 |
| `20261222800756` | issuePrice | newly-filled | ∅ → 5711 |

### 6-3. `newShares` 변동 전수 (8건 — 채움 4 / 공란화 4)
| 접수번호 | 필드 | 종류 | 변동 |
|---|---|---|---|
| `20261216000232` | newShares | newly-filled | ∅ → 964000 |
| `20261218000295` | newShares | newly-emptied | 762321 → ∅ |
| `20261218900786` | newShares | newly-filled | ∅ → 20000 |
| `20261218900787` | newShares | newly-filled | ∅ → 12000 |
| `20261222800756` | newShares | newly-filled | ∅ → 5300000 |
| `20261230000828` | newShares | newly-emptied | 3800217 → ∅ |
| `20261231000476` | newShares | newly-emptied | 762321 → ∅ |
| `20261231000603` | newShares | newly-emptied | 456144 → ∅ |

- 공란화 4건(`20261218000295`·`20261230000828`·`20261231000476`·`20261231000603`)은 모두 정정 비교표 `전환에 관한 사항-전환에 따라 발행할 주식수` 가 **정정 전 숫자 → 정정 후 `-`** 이고 `AFTER_MISSING` 셀이 확인된 C-4 대상이다.
- 채움 1건(`20261216000232` 이원컴포텍, 964,000)은 원문 `1. 신주의 종류와 수` 정정 후 `보통주식 964,000주` 와 일치(표 격자 복원으로 채워짐).

### 6-4. `conversionPrice` 변동 전수 (52건 = 신규 채움 51 + 값 변경 1)
- 52건 **전부** `priceAdjustment.after`(기존 파서가 이미 산출한 조정 후 전환가액)과 같은 값으로 맞춰진 C-3 결과다. 값 변경 1건은 `20261209900431` 2,317 → **2,500**.

| 접수번호 | 종류 | 변동 |
|---|---|---|
| `20261204900634` | newly-filled | ∅ → 6786 |
| `20261208900449` | newly-filled | ∅ → 2500 |
| `20261208900564` | newly-filled | ∅ → 9619 |
| `20261209900431` | value-changed | 2317 → 2500 |
| `20261210900334` | newly-filled | ∅ → 2500 |
| `20261211900382` | newly-filled | ∅ → 2992 |
| `20261214900125` | newly-filled | ∅ → 67411 |
| `20261214900144` | newly-filled | ∅ → 9911 |
| `20261214900631` | newly-filled | ∅ → 8965 |
| `20261214900676` | newly-filled | ∅ → 3500 |
| `20261215901045` | newly-filled | ∅ → 18533 |
| `20261215901094` | newly-filled | ∅ → 12635 |
| `20261215801523` | newly-filled | ∅ → 1593 |
| `20261215901786` | newly-filled | ∅ → 2639 |
| `20261216900612` | newly-filled | ∅ → 2002 |
| `20261216901073` | newly-filled | ∅ → 1890 |
| `20261216901079` | newly-filled | ∅ → 1890 |
| `20261217900509` | newly-filled | ∅ → 2961 |
| `20261217800662` | newly-filled | ∅ → 6473 |
| `20261217900859` | newly-filled | ∅ → 6341 |
| `20261218900637` | newly-filled | ∅ → 13043 |
| `20261218900651` | newly-filled | ∅ → 17651 |
| `20261218900639` | newly-filled | ∅ → 2379 |
| `20261218800748` | newly-filled | ∅ → 4574 |
| `20261221900188` | newly-filled | ∅ → 1734 |
| `20261221900537` | newly-filled | ∅ → 7056 |
| `20261221900604` | newly-filled | ∅ → 4997 |
| `20261221900735` | newly-filled | ∅ → 5692 |
| `20261222900266` | newly-filled | ∅ → 5789 |
| `20261222900604` | newly-filled | ∅ → 1341 |
| `20261223900539` | newly-filled | ∅ → 12005 |
| `20261223900480` | newly-filled | ∅ → 2604 |
| `20261223900678` | newly-filled | ∅ → 14448 |
| `20261224900249` | newly-filled | ∅ → 9178 |
| `20261224900750` | newly-filled | ∅ → 6300 |
| `20261224800769` | newly-filled | ∅ → 977 |
| `20261224800797` | newly-filled | ∅ → 977 |
| `20261224900888` | newly-filled | ∅ → 3812 |
| `20261228900264` | newly-filled | ∅ → 32904 |
| `20261228900292` | newly-filled | ∅ → 1827 |
| `20261228900322` | newly-filled | ∅ → 5648 |
| `20261228900363` | newly-filled | ∅ → 2142 |
| `20261228800358` | newly-filled | ∅ → 14421 |
| `20261228900444` | newly-filled | ∅ → 6889 |
| `20261228900495` | newly-filled | ∅ → 1889 |
| `20261228900592` | newly-filled | ∅ → 2873 |
| `20261228900611` | newly-filled | ∅ → 848 |
| `20261229900634` | newly-filled | ∅ → 7936 |
| `20261230900643` | newly-filled | ∅ → 767 |
| `20261231800025` | newly-filled | ∅ → 3051 |
| `20261231900340` | newly-filled | ∅ → 2374 |
| `20261231800319` | newly-filled | ∅ → 5439 |

### 6-5. 핵심 외 변동 (전부 채움/정리 방향 — 신규 공란 0)
| 필드 | 건수 | 접수번호(전수) |
|---|---|---|
| outstandingBonds | 44 | `20261207000461`, `20261208000292`, `20261209000487`, `20261209000510`, `20261210000565`, `20261210000721`, `20261211000347`, `20261211000443`, `20261211000450`, `20261211000611`, `20261211000612`, `20261214000440`, `20261214000452`, `20261215000395`, `20261215000392`, `20261215000321`, `20261215000489`, `20261218000293`, `20261218000359`, `20261218000436`, `20261218000486`, `20261218000480`, `20261221000137`, `20261221000391`, `20261222000504`, `20261222000536`, `20261222000656`, `20261222000655`, `20261222000671`, `20261223000335`, `20261223000519`, `20261223000517`, `20261223000562`, `20261223000745`, `20261223000766`, `20261223000780`, `20261223000782`, `20261223000774`, `20261224000145`, `20261224000646`, `20261230000888`, `20261230001055`, `20261231000512`, `20261231000498` |
| treasuryShare | 3 | `20261209800725`, `20261214900511`, `20261229800641` |
| isWithdrawal | 1 | `20261209900335` |
| callOption | 1 | `20261211000463` |
| treasuryBondSale | 1 | `20261221900583` |

- `outstandingBonds` 44건: 전부 길이 0/1 → 2 등 **미상환 전환사채 표의 첫 행 복원**(홑따옴표 ROWSPAN/COLSPAN 격자 교정). 표본 확인: `20261207000461` 육일씨엔에쓰 — 원문 L497 `제3회 무기명식 이권부 무보증 사모 전환사채` 행 존재 확인.
- `treasuryShare` 3건: null → 자기주식 취득 결정(신탁/장내매수) 객체 채움.
- `isWithdrawal` 1건: `20261209900335` 청보 — 제목 `타법인주식및출자증권처분결정(철회)` → true.
- `callOption` 1건: `20261211000463` — `designatedParty: "url(/images/temp/add"`(CSS 오염) → null.
- `treasuryBondSale` 1건: `20261221900583` 엑스플러스 — `issueRound 2회`·`bondName`·`maturityDate` 채움.

## 7. 산출물

| 산출물 | 경로 |
|---|---|
| 구조 패치 diff (995줄, 소스 6파일 + 신규 시험 1파일, 비밀값 0) | `/workspace/downloads/d03-parser-c1c3-patch-20270102.diff` |
| 본 보고서 | `/workspace/downloads/d03-parser-c1c3-report-20270102.md` |
| 결과 JSON | `/workspace/downloads/d03-parser-c1c3-result-20270102.json` |

패치 파일 변경 규모: `format.ts` +3/−0 · `document-attribution.ts` +71/−4 · `financial-fact-identity.ts` +4/−2 · `conversion.ts` +66/−19 · `table-event-attribution.ts` +123/−27 · `tables.ts` +128/−39 · `d03-parser-c1c3-regression.test.mjs` 신규 222줄 (+ 원문 픽스처 13 html — diff에는 넣지 않고 해시 기록).

### 원문 픽스처 SHA-256 (repo `artifacts/api-server/test/fixtures/c1c3-regression/`)
| 접수번호 | SHA-256 |
|---|---|
| `20261208000248` | `d01943baedee6c82342654453fe89c359b618a2bd23ccd8f97942726e062afd5` |
| `20261208000319` | `54d2bd57b0be58154955a34f68e04f5c19c6e4ca782371cc0b684c940ed655cc` |
| `20261208900429` | `569c3cbfa3c8daac0d604240bb1dbc0330b8ed0f053343e5a16a670efad0f634` |
| `20261209900431` | `544eb00ffa891b719654cd8b0e920e644b9d70b0f230e47a53adbb458a5a7e45` |
| `20261210000176` | `16e39096d62b0ed3f76cb721a3cea5eac739922efb62f44bf734316ffb8689f3` |
| `20261210000667` | `1515b1135acab99615b096ea645f8830f828bd900f0130c389a4e38aedbabbb3` |
| `20261210000713` | `27773f8ceda2447536a8d75d6b513d04d845c0873417e059cf369bd9cf665ab6` |
| `20261214800429` | `73e66b4b84e92ec337435e8e47e0c09ed4c0f55deea3533769d05c5e6eb814d2` |
| `20261218900786` | `4d0756c581aca932935aae304963fb7aff4207daaaae0162ad37bb93c572e380` |
| `20261218900787` | `910836277701c33564aa7c478fdc8ce99945bb16ed48ae921fe6f3ab8b1d3edc` |
| `20261222800756` | `4cc717635ed212888a59662de5e4e6cec35b9d8eebef8ec16c6c00d385132611` |
| `20261230000828` | `cc0d56d8a57749231b4e8e5605473c62b57d667c3b8941a578fecd6abbb5cf93` |
| `20261231000476` | `0e20711c733d8cf3aa6ad6af3b8eb3de6470b418e812d0f92c8a4b547d6dbc21` |

### 작업장 로그·중간 산출물 (참고)
- `/workspace/.tmp/d03-parser-c1c3-20270102/logs/` — `final-api.json`(297), `final-r17.json`(417), `final-golden63.json`(+`final-golden63.compare.json`), `tsc-*.log`, `api-build-final.log`, `final-reparse.stdout`
- `/workspace/.tmp/d03-parser-c1c3-20270102/data/` — `before-13.json`, `after3-13.json`, `parsed-990-after.jsonl`, `compare-990-final.json`, `dist-manifest-after.json`
- `/workspace/.tmp/d03-parser-c1c3-20270102/scripts/` — `probe13.mjs`, `compare-990.mjs`, `golden-diff.mjs`, `dist-manifest.mjs`, `parse-sample-after.mjs` 등

## 8. 남긴 것 / 주의

- 한솔아이원스 `20261210000176` `issuePrice` 9,120 vs 원문 정정 후 6,720 — 기존 불일치(§E-2), 이번 범위 밖. 후속 과제 후보.
- golden63 변동 2건은 개선이나, 기존 golden 해시 기대값을 쓰는 다른 파이프라인이 있다면 2건 갱신이 필요하다(현 작업장에서는 `golden63.mjs` 비교 결과로만 기록).
