# D-03 v2.2 독립 적대 검수 보고서

- **작성일**: 2026-12-25 (KST)
- **검수자**: 구현 담당자와 분리된 독립 적대 검수(별도 컨텍스트·별도 격리 사본·별도 빌드)
- **대상 산출물**: `downloads/dart-main-d03-v22-impl-20261225/` (`00-D03-V22-IMPL-REPORT.md`, `01`~`03`, `MANIFEST.md`, `patched/`, `baseline-v21-patched/`, `diffs/`, `logs/`, `results/`, `tests/`)
- **비교 기준**: v2.1 `downloads/dart-main-d03-v21-impl-20261225/` (dist sha256 `f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904`), 원본 `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`, 선행 게이트 `harness-v41`(읽기 전용, 기대 파일 `EXPECTATIONS.v41.json` sha256 `418df5a7cc46641cb1fe9159739d33aae308080d822cf0806554ae2f6cf0a563`), 설계 `01-FINAL-DESIGN-ADDENDUM-V3.md` 및 `01-V3-ERRATA-AND-EXT-V3.md`
- **승인 범위 근거**: `#166479` 조건부 승인안(1단계 선행 게이트 후 2단계 v2.2 P1~P5) · v2.2 구현 브리프 `handoffs/🛠️-d-03-v2-2-격리-제품-구현-p1-p5/plan.md`
- **검수 작업 폴더**: `/workspace/.tmp/d03_v22_indrev/` — 브리프에 따라 **핵심 명령·수치·증거를 이 보고서에 기재한 뒤 삭제**했다. 아래 §12 에 폴더 구성과 파일별 역할을 남긴다.

---

## 0. 판정

> ## **CONDITIONAL PASS**
>
> - **BLOCKER: 0건** — 무결성(해시·diff·불변 자산) 전수 일치, 하드코딩 0건, 승인 제외 범위 변경 0건, 내 격리 빌드 dist sha256 이 보고값과 동일(`5f3cee52…3ff3`), `tsc`·`build`·전체 시험·`harness-v41` 재실행이 구현 보고와 **1:1 일치**(116행 diff 0, 1,264 tests 1,206 pass/56 fail/2 skip, 실패 56건 집합 동일). 실측 코퍼스(33코호트·골든 63)에서 v2.2 변경으로 인한 **새 오확정·정상 손실 0건**.
> - **MAJOR: 6건** — 모두 **(a) 승인된 v2.2 구현 단위(P1~P4) 중 미이행·부분 이행** 또는 **(b) 합성 경계 입력에서 확인된 잔존 확정 오염**이다. 실측 코퍼스에서는 새로 발생하지 않았다(v2.1 잔존이 그대로이거나, v2.2 범위 한정이 인용 구역만 덮음). 합성 기준으로는 확정 금액·한도율 오값이 재현된다(예: 원화 5억 → `754,950,000,000`, 9억 → `1,358,910,000,000`; 트랜치 2,900억/210억; 콜옵션 최대금액 `funding × 0.30%`).
> - **MINOR: 6건**, **INFO: 5건**.
> - 조건: MAJOR 6건(특히 M01 V2-E01·M02 EXT-V3-05·M03 Z90-U R3·M04 EXT-V2-03 0.30%)은 승인 브리프가 명시한 구현 단위다. 해소 또는 "범위 외 승인" 판단 전에는 v2.2 를 `#166479` 2단계 완료로 볼 수 없다. M05·M06 은 V2-E05·구역화의 부모 원인(전문 `documentText`)을 인용 구역까지 확장하면 함께 해소된다.
> - **판정 원칙 구분**: 이 보고서의 "실제 결함 해소 확인"(§5-1)은 실문서 3건·골든 63건·33코호트 직접 실행으로, "적대 반례"(§5-2)는 내가 작성한 합성 입력 30건으로 확인한 것으로 분리해 적었다.

---

## 1. 검수 방법과 격리

- 구현 산출물은 **읽기 전용**으로만 사용했고, v2.2 산출물 폴더에는 이 보고서 1파일만 새로 썼다.
- 격리 사본 `/workspace/.tmp/d03_v22_indrev/dart/`: 원본 `/workspace/dart`(HEAD `2d06f523…`, `.git`·`node_modules` 제외 복사, 루트 `node_modules` 는 기존 심볼릭 링크 재사용)에 v2.2 `patched/src`·`patched/test` 를 통째로 덮어쓰고 **내가 직접** `npx tsc -p tsconfig.json --noEmit`·`node ./build.mjs` 를 실행했다.
  - 내 빌드 dist: `dist/dart-bot/dart-client.mjs` sha256 **`5f3cee52df9f7608811230f36943d36af8ba41b1128847b540b4e70f9b5d3ff3`** — 구현 보고·`MANIFEST.md`·`results/dist-sha256.txt` 와 일치.
  - v2.1 비교 dist: `/workspace/.tmp/d03_v21_iso/.../dart-client.mjs` sha256 `f7bb25f6…7904` (구현 보고 기준선과 동일, 해시로 확인 후 사용).
  - 실행 환경: Node v22.14.0 (`/workspace/.tools/node22/bin`), 로컬 PostgreSQL 없음(운영 DB 미접속).
- 하네스 `harness-v41` 은 **원본 폴더에서 실행하지 않고** 통째 복사(`/workspace/.tmp/d03_v22_indrev/harness`)에서 실행했다. 원본 `results/EXPECTATIONS.v41.json` 은 읽기 전용 경로로만 전달했고 sha256 이 실행 전후 동일했다.
- 영구 보존 없음: 브리프에 따라 실행 스크립트·결과 JSON·로그는 보고서에 핵심을 기재한 뒤 `/workspace/.tmp/d03_v22_indrev/` 전체를 삭제했다(§12).

---

## 2. 무결성·불변 대조 (전부 직접 계산)

| # | 대조 항목 | 결과 |
|---|---|---|
| 2-1 | `MANIFEST.md` 전수 sha256·크기 | **37/37 일치, mismatch 0, missing 0**. MANIFEST 가 나열한 37파일(상위 문서·diff·로그·결과·`patched/` 변경 10파일 등) 전부 일치. on-disk 686파일 중 MANIFEST 미기재분은 `baseline-v21-patched/`·미변경 `patched/` 사본·`tests/` 4파일(§2-5·§2-6에서 별도 확인) |
| 2-2 | `baseline-v21-patched/src`·`/test` ↔ v2.1 패키지 `patched/` | **바이트 일치**(`diff -rq` 출력 0) — 베이스가 불변 v2.1 임을 확인 |
| 2-3 | `diffs/v21-to-v22.diff`(993줄, +379/−117) 적용 | `baseline-v21-patched/src` 사본에 `git apply` → `patched/src` 와 **바이트 일치**(`diff -rq` 0). `git apply --stat` 10파일 379+/117− = diff 규모 일치 |
| 2-4 | `baseline-v21-patched/src` ↔ `patched/src` 실차이 | **10파일** — `dart-bot/{capital-actions,dart-client}.ts`, `parse/{document-attribution,pricing-discount,structured-align,structured-assemble,structured-readers}.ts`, `parse/structured-fields/{conversion,funding,issuance}.ts` — `changed-files.txt` 와 일치 |
| 2-5 | `patched/test` | 원본 `/workspace/dart/.../test` 와 **차이 0** + v2.1 의 d03 시험 7파일 그대로(추가·수정 0). v2.2 는 **제품 단위 시험 신규 0건** |
| 2-6 | `diffs/src-all.diff` | `diffs/v21-to-v22.diff` 와 **같은 파일**(둘 다 sha256 `dc773abe…f920`, 65,522바이트). `baseline/` 폴더는 **빈 디렉터리**(0파일). 이름상 "baseline 전체 diff"가 아니라 v2.1→v2.2 diff 사본이다 → MINOR m03 |
| 2-7 | `v2.2` dist sha256 | 내 재빌드 = `5f3cee52df9f7608811230f36943d36af8ba41b1128847b540b4e70f9b5d3ff3` — 보고값·`MANIFEST.md`·`results/dist-sha256.txt` 일치 |
| 2-8 | `v2.1` baseline dist sha256 | `/workspace/.tmp/d03_v21_iso/.../dart-client.mjs` = `f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904` — 불변 |
| 2-9 | `harness-v41/SHA256SUMS.txt` | **66/66 OK** (`sha256sum -c`). `results/EXPECTATIONS.v41.json` sha256 = `418df5a7cc46641cb1fe9159739d33aae308080d822cf0806554ae2f6cf0a563` — 무수정 |
| 2-10 | 원본 `/workspace/dart` | HEAD `2d06f5234018261301610ca72474a69fda299223` 유지, `git status --porcelain` = `?? BLOCKED.md` / `?? reports/` 뿐(기존 미추적 항목), `git diff --stat` 0 |
| 2-11 | `m-8`(`service.ts`)·`m-9`(`renderers/index.ts`) | 원본·`patched/` 해시 동일(`e48b64d3…`, `fcb5f36b…`) — 무수정 |
| 2-12 | 승인 제외 범위 | 추가 줄 379개에서 `issuanceResult`·`invariants`·`checkStructuredInvariants`·`service.ts`·`render`·`telegram`·`청약초과` 0건. 변경 파일 10개 모두 `artifacts/api-server/src/dart-bot/` 하위. DB·API·웹·하류 변경 0 |
| 2-13 | 하드코딩 전수 스캔(추가 379줄) | 14자리 접수번호 **코드 0건**(주석 1건 `20201014000275`), 회사명 0건, 금액·숫자(1.17B/780M/390B/260B/1509.9/38,218/32,378/228,985/3,625/175,122 등) 0건, 날짜 0건. 케이스 ID(`IR-*`·`CE-*`·`V21-*`) 14건은 **전부 주석**. 코드 분기·상수에 특정 사례 하드코딩 없음 |

---

## 3. 독립 재실행 결과

### 3-1. 빌드·타입 체크·전체 시험 (내 격리 빌드)

| 시험 | 결과 |
|---|---|
| `npx tsc -p tsconfig.json --noEmit` | **exit 0**, 진단 0 |
| `node ./build.mjs` | **exit 0**, `dist/dart-bot/dart-client.mjs` sha256 `5f3cee52…3ff3` |
| 전체 `NODE_ENV=test node --experimental-strip-types --test test/*.test.mjs` | **1,264 tests · 1,206 pass · 56 fail · 2 skipped** — 구현 보고와 전부 일치 |
| 실패 56건 이름 집합 | 구현 `logs/fail-names-v22.txt` 56건과 **차집합 0**. 실패 56 = DB 부재 54 + 신규 2 |
| DB 부재 54건 | `logs/fail-names-v21.txt` 54건과 **동일 집합**(v2.1 대비 신규·소실 0) |
| 신규 실패 2건 | ① `D03 v2.1 구조 교정 [V21-12] … 현재 값 -10 복귀` — 기대 `confirmed -10`, 실측 `undetermined/null`(M02 동반 미입증 전이). ② `실공시 63건 구조화 값 스냅샷(필드별 해시)` — 불일치 5필드: `20260513000874 하이퍼코퍼레이션 withdrawalReason`, `20260323001726 다보링크 withdrawalReason`, `20261202000349 한국금융지주 withdrawalReason`, `20261202000387 아시아나항공 correctionTableItems`, `20261202000394 아시아나항공 correctionTableItems` |

### 3-2. `harness-v41` 격리 재실행 (내 빌드, 복사본 하네스, 기대 파일 무수정)

- `node run-harness.mjs --run <내 v2.2 dist> <tmp out>`: exit 0 · `evidenceValid: true` · `shapeErrors 0` · `schemaMissing 0` · `inputShaMismatchRows []` · `invalidExpectationRows []` · `caseMissingRows []` · `bundleErrors []` · `parseTwiceEqual true` · `agreement 99/0` · 총 116행(제품 99 + manual 17).
- 상태 분포(내 실행 = 구현 `results/harness-v22-run.json`): **116행 필드 diff 0**.
  - `adv34`: **32 PASS / 2 FAIL**(N01a = `conflict→undetermined`, N01b = `confirmed −10→undetermined`).
  - `indrev28`: **27 PASS / 1 FAIL**(IR-27 = `confirmed −30→undetermined`, rejectedRaw `[−10]`).
  - `design-v2-conditional`: **3/3 CONDITIONAL_PASS** (DESIGN-N01a·N01b·IR-27).
  - `ce01-15`: **4 PASS / 7 CP / 3 CF(CE-04·CE-08·CE-14) / 1 UND(CE-09)**.
  - `cev2-01-14`: **11 CP / 2 UND(CE-V2-04·CE-V2-08)**.
  - `x06-regression`: **3 PASS(SYN-1·SYN-2·SYN-POS) / 3 FAIL(REAL 3 — 잔여 불변식 `product_invariants_nonempty` 단 1개)**.
- **전이 대조**(구현 `harness-v21-baseline-run.json` ↔ 내 v2.2): 상태 전이 **33건 = 상태 개선 17 FAIL→PASS + 14 CF→CP = 31건, 상태 후퇴 2건(N01a·N01b)**. IR-27 은 FAIL→FAIL 이나 값·state 변화(confirmed −30 → undetermined, −10 rejected). 보고 §1 의 "개선 29 / 설계상 후퇴 4" 표기와는 계수 방식이 다르다(MINOR m02; 4 = N01a·N01b·IR-27 값변화·V21-12 시험).
  - FAIL→PASS 17: IR-01,02,04,05,06,09,10,12,13,14,17,23,24,25,28 + X06-SYN-1,2.
  - CF→CP 14: DESIGN-N01a·N01b·IR-27 + CE-02·05·06·12·13·13-HOSTGENUINE + CE-V2-01·02·06·07·09.

### 3-3. 양성 대조군·CE-14 대조 행렬 (내 v2.2 빌드로 프로브 직접 재실행)

- **양성 대조군**: `realPass: true`(8문서·10행, 직접 4·파생 4), 변형 **11/11 FAIL**. 내 결과 JSON 요약 = 구현 `results/v41-positive-controls.json` 과 일치.
- **CE-14 행렬**: `matrixMatches` M1~M6 **6/6**, `matrixFailures []`, `matrixCoverInvariantFailures []`, `invarianceHolds: true`, `invarianceCheckCount 9`, `distSha256` 실계산 `5f3cee52…3ff3`. `invarianceChecksPass: false` 는 오염 방향 6건이 이제 `changedFields: []`(과거 인용을 바꿔도 호스트 출력 불변)이기 때문 — 구현 보고 설명과 동일하며 **오염 제거 확인**.
- 내 독립 CE-14 합성 2건(§5-2 V22-19 M2형 / V22-20 M1형): 과거 인용(8회 전환사채 50B)이 앞이든 뒤든 `issueRound 10회 · exactIssuanceName 제10회 신주인수권부사채 · funding 100,000,000,000` 유지. **양방향 불변성 확인**.

### 3-4. 골든 63건 전이 (v2.1 ↔ v2.2 직접 파싱)

- 골든 63건 파싱 기대값 시험·`dart-golden.test.mjs` PASS(전체 시험에서 확인). 스냅샷 해시만 5필드 불일치.
- `isWithdrawal`/`withdrawalReason` 을 가진 골든 문서: v2.1 4건 → v2.2 1건(정상 철회 1건 유지). 제거된 3건의 v2.1 값은 **비철회 문서의 오염**(주식매수선택권 조항 문구, 한국거래소 불성실공시 제재, 베트남증권선물위원회 벌금) → v2.2 `null`, `isWithdrawal: false`. **정상 철회 사유 손실 0건**.
- 아시아나 2건(`20261202000387`·`20261202000394`): v2.1 `correctionTableItems[].after` = `38,218원 (4,578,994주)` / `32,378원 (9,265,550주)`(합병 후 파생값으로 덮어씀) → v2.2 `10,720원 (16,324,626주)` / `8,860원 (33,860,045주)`(**정정 후 원문**). 같은 실행에서 `postMergerAdjustment`(ratio 0.2736432, priceAfter 38,218/32,378)·`conversionPrice`(38,218/32,378)·`newShares`(4,578,994/9,265,550)는 합병 후 값 유지, `issueRound` 105회/107회 각 행에 정확 매칭(rows[0] 폴백 아님).

---

## 4. 33코호트 독립 재파싱 (v2.2 내 빌드, 33/33)

- 33건 전부 파싱 성공(오류 0). 내 v2.2 결과 ↔ 구현 `results/cohort33-v22.jsonl` 필드 대조 **diff 0**(state/value/app/B/C/form/issue/ref/ddr/shares/conv/issueRound/exact/recipients/fundingAmount/currency/exchangeRate/foreignAmount/callOption/postMerger/withdrawalReason/spanZones/spans 전부).
- **v2.1(구현 `cohort33-v21extra.jsonl`) 대비 내 v2.2 차이**:
  - **핵심 판정·값 변화 1건**: `20201014000275` — `shares 2→null`, `conv 32→null`, `exact 제1회 무기명식 전환사채→null`, `postMerger →null`, spans 1→3. 오확정 교정(X06).
  - **정상정보 손실 0건**: 나머지 32건의 `state·value·app·B·C·form·issue·ref·ddr·shares·fundingAmount·recipients·derived` 전부 불변. `currency·exchangeRate·foreignAmount·callOption·postMerger·issueRound·exact·invariants` 변화 0(20201014000275 제외).
  - `withdrawalReason` 제거 **10건**: 20250714000377, 20250718000540, 20250908000204, 20251124000234, 20251127001280, 20260130000664, 20260205000556, 20261127001813, 20261201000380, 20261207000311. (구현 보고 §3.5·전이표 C-2 는 "11건"이라 적었다 — 내 실측은 10건. MINOR m02)
  - `spanZones` 변화 14건(신규 Z90-2 9건, Z90-U 신규 5건: 실문서 3 + 20260922000501 + 20261201000380), `spans` 변화 24건 — 값 변화 0.
- **Z90-U 실측 범위**(내 직접 측정, 5문서): 20251124000234 `47192–48951`(1,760줄) · 20251127001280 `44200–45959`(1,760) · 20261207000311 `103834–117074`(13,241) + `119095–120150`(1,056) · 20260922000501 `95029–108019`(12,991) · 20261201000380 `95683–108923`(13,241) + `110944–111999`(1,056). 다섯 문서 모두 Z90-U 가 **R2 호스트 서술(`또한…`/`한편…`/`당사는 20XX년…`)** 에서 닫혔다 — R3 부재로 인한 실측 값 손실은 33코호트에서 **관찰되지 않음**. 20261207000311 의 Z90-2 cap 구간은 `101833–103833`(2,001줄)로 설계 기재와 일치.
- 33코호트 Z90-C 1건: 20251124000234 `135942–136089`(148줄), 20251127001280 `132950–133097`(148줄).

---

## 5. 실제 결함 해소 확인 + 신규 적대 반례 30건

### 5-1. 실제 결함 해소 확인 (브리프 체크리스트 3 — 실문서·양성)

| 항목 | 직접 실행 결과 |
|---|---|
| **EXT-V2-03 실문서 3건** | `20251124000234`·`20251127001280` → funding 390B, `callOption {has:true, limitRate:"0.30%", maxAmount:1,170,000,000}`, issueRound 317회. `20261207000311` → funding 260B, `{has:true, "0.30%", 780,000,000}`, issueRound 320회. 원문 확인: 세 문서의 `0.30%` 는 **인수(주선)인 표의 `인수금액의 0.30%`(인수대가)** 뿐이고, `권면총액의 30%` 콜옵션 문구는 없다. 문서 본문에는 `Call-Option이나 Put-Option 등의 조기상환권이 부여되어 있지 않으며` 가 있다. v2.1 과 **변화 0**(33코호트 callOption 변화 0). → **잔존 오염(MAJOR M04)**. 정상 `권면총액의 30%` 콜옵션은 앞선 `0.30%`(인수대가) 뒤에도 **보존**(내 V22-01·V22-04 PASS, limitRate 30%·maxAmount 30B). |
| **V2-E01 실문서** | `20261207000311` → `currency:"USD"`, `exchangeRate:1509.9`, `foreignAmount:null`, `fundingAmount:260,000,000,000`. 원문의 USD/1,509.90 은 같은 문서의 **DR 발행(ADR) 구역**(L26031~26040, 제3자배정 DR)에 있고, 사채 발행은 KRW 260B. v2.1 과 **변화 0**. → 잔존(MAJOR M01). 합성 5억·9억 환산 시험은 §5-2 V22-29·30. |
| **EXT-V3-05 트랜치 합산** | 구현이 "no-op(변경 없음)"으로 보고. `funding.ts:246~270` 코드가 v2.1 과 **바이트 동일**임을 diff 로 확인. 합성 3건(V22-10·11·12) 모두 **금지된 결과 재현** → 미이행(MAJOR M02). |
| **EXT-V3-01~02 합병보정** | 실문서 아시아나 2건: `issueRound` 105회/107회 각각 그 행만 적용, `rows[0]` 폴백 없음, `correctionTableItems[].after` 원문 유지(§3-4). 합성: V22-14(10회 문서에 8·9회 행만 → 미적용, conv 10,000 유지) PASS, V22-15(회차 미확인 + 단일 행 → 미적용) PASS, V22-16(일치 10회 1행 + 정정 2항목 → 합병보정 20,005 적용, 정정 항목 `after` 원문 유지) PASS — v2.1 은 셋 다 FAIL(rows[0] 폴백·after 덮어쓰기). 상세 회차 317-1/317-2 는 MINOR m01(아래). |
| **CE-14 (`V2-E02`)** | M1~M4 양방향 불변성 확인(§3-3, V22-19/20). |
| **CE-13 (`EXT-V2-02`)** | 목적금액 변형 A(`1,111,110,300`)·E(복수 목적) 모두 호스트 신주 **2,000,000 유지**(V22-21/22 PASS; v2.1 은 둘 다 1,234,567 FAIL). 하네스 CE-13·CE-13-HOSTGENUINE CP. |
| **Z90-C 동반 블록 미입증** | V22-25(날짜 인용 −30 → 무표지 동반 표제 뒤 −20) → Z90-C `companion_event_unproven` · **undetermined**(v2.1 confirmed −20). IR-26(동반 −10 == 호스트 −10)은 confirmed −10 유지. |
| **Z90-U 상한** | V22-24(복귀 근거 없음) → undetermined(v2.1 confirmed −10, 설계 전이). IR-27 하네스와 동일. |

### 5-2. 신규 적대 반례 30건 — 전부 내가 작성·실행 (v2.2 vs v2.1)

- 스크립트: `.tmp/d03_v22_indrev/adv22-cases.mjs`(30건)·`run-adv22.mjs`(관측·기대 대조), 결과 `adv22-vs-v22.json`·`adv22-vs-v21.json`.
- 집계: **v2.2 PASS 18 / FAIL 12**, v2.1 PASS 9 / FAIL 21.
  - v2.1 FAIL→v2.2 PASS(교정 확인) **10건**: V22-03, 14, 15, 16, 19, 20, 21, 22, 24, 25. v2.1 PASS→v2.2 FAIL **1건**: V22-23(설계 R3 미구현, M03). 나머지 v2.2 FAIL 11건은 v2.1·v2.2 공통 잔존(V22-02·05·06·07·10·11·12·26·28·29·30).

| ID | 영역 | 겨냥 | 입력 요지 | v2.1 | v2.2 | v2.2 실측 | 판정 |
|---|---|---|---|---|---|---|---|
| V22-01 | callOption | 정상 30% 보존 | 인수대가 `0.30%` 표 + `[매도청구권(Call Option)] 권면총액의 30%를 초과하지 않는` | PASS | **PASS** | limitRate `30%`, max `30,000,000,000` | 정상 |
| V22-02 | callOption | 인수대가 0.30% 오채택 | 인수대가 `0.30%` 만 + 한도율 없는 콜옵션 절 | FAIL | **FAIL** | `0.30%` / `300,000,000`(=100B×0.30%) | **M04** |
| V22-03 | callOption | 인용 구역 콜옵션 누출 | 과거 인용 '전환사채 발행 결정' 안 `30%` 콜옵션 | FAIL | **PASS** | callOption null | 교정 |
| V22-04 | callOption | 인용 0.30% + 현재 30% | 현재 `30%` 절 + 과거 인용 `0.30%` 표 | PASS | **PASS** | `30%` / `30,000,000,000` | 정상 |
| V22-05 | currency | 5억 KRW + 인용 USD/1,509.9 | 유상증자 목적금액 `500,000,000` + 과거 인용 `통화단위 : USD`·`기준환율등 1,509.90` | FAIL | **FAIL** | funding 500,000,000 이나 `currency USD·fx 1509.9·foreignAmount 500,000,000` | **M01** |
| V22-06 | currency | 9억 KRW + 인용 USD/1,509.9 | 위와 같은 `900,000,000` | FAIL | **FAIL** | `currency USD·fx 1509.9·foreignAmount 900,000,000` | **M01** |
| V22-07 | currency | 10억 경계 | `1,000,000,000`(임계값 이상) | FAIL | **FAIL** | `USD/1509.9`, foreignAmount null | **M01** |
| V22-08 | currency | 정상 FX 양성 | 현재 문서 USD `5,000,000` + `기준환율등 1,509.90` | PASS | **PASS** | funding 7,549,500,000 · foreign 5,000,000 · USD | 정상 |
| V22-09 | tranche | own round 320, 타 회차 999-1 제외 | 320-1 2,100억 + 320-2 500억 + 999-1 300억, SEQ_NO 320, 명시 2,600억 | PASS | **PASS** | 260,000,000,000 | 정상 |
| V22-10 | tranche | 회차 미확인 + 타 회차 300억 | SEQ_NO 없음, 같은 3트랜치, 명시 2,600억 | FAIL | **FAIL** | **290,000,000,000** | **M02** |
| V22-11 | tranche | null→0 불완전 합계 | 320-1 2,100억 + 320-2 권면총액 누락(null), 명시 2,600억 | FAIL | **FAIL** | **210,000,000,000** | **M02** |
| V22-12 | tranche | 2% 이상 차이 계산합계 우선 | 명시 2,500억 vs 트랜치 합 2,600억(4%) | FAIL | **FAIL** | **260,000,000,000**(명시 2,500억 무시) | **M02** |
| V22-13 | tranche | 2% 이내 대조군 | 명시 2,570억 vs 합 2,600억(1.2%) | PASS | **PASS** | 257,000,000,000 | 정상 |
| V22-14 | merger | rows[0] 폴백 | 10회 문서 + 표에 8·9회 행만 | FAIL | **PASS** | postMerger null, conv 10,000 | 교정 |
| V22-15 | merger | 회차 미상 단일 행 | 회차 미확인 + 8회 1행 | FAIL | **PASS** | postMerger null, conv 10,000 | 교정 |
| V22-16 | merger | after 덮어쓰기 | 10회 일치 1행(20,005) + 정정 2항목 | FAIL | **PASS** | 합병보정 적용, 정정 `after` 원문 유지(2항목) | 교정 |
| V22-17 | merger | 상세 회차 317-1/317-2 | `제317-2회` 문서 + 표에 `제317-1회`·`제317-2회` 행 | PASS | PASS(보수적 null) | issueRound null·rows 0 → 미적용 | m01 |
| V22-18 | merger | 상세 317-1 + 요약 317 행 1개 | `제317-1회` 문서 + `제317회` 1행 | PASS | PASS | issueRound `317회`(요약 축약)로 적용 22,222 | m01 |
| V22-19 | ce14 | M2형(인용 앞·표지 뒤) | 8회 CB 50B 인용 → 10회 BW 100B 표지 | FAIL | **PASS** | 10회·제10회 신주인수권부사채·100B | 교정 |
| V22-20 | ce14 | M1형(표지 앞·인용 뒤) | 10회 BW 100B 표지 → 8회 CB 50B 인용 | FAIL | **PASS** | 10회·제10회 신주인수권부사채·100B | 교정 |
| V22-21 | ce13 | 변형 A | 호스트 2,000,000 + 목적 1,111,110,300 + 인용 1,234,567 | FAIL | **PASS** | newShares 2,000,000 | 교정 |
| V22-22 | ce13 | 변형 E | 호스트 2,000,000 + 복수 목적 + 인용 1,234,567 | FAIL | **PASS** | newShares 2,000,000 | 교정 |
| V22-23 | z90u | N07 R3 복귀 | 2,100줄 인용 뒤 `1. 신주의 종류와 수` 표 + `-10` 행 | PASS | **FAIL** | undetermined / null (Z90-U `2004–2106`) | **M03** |
| V22-24 | z90u | 복귀 없음 대조 | 위와 같되 복귀 표제 없음 | FAIL | **PASS** | undetermined / null | 설계 |
| V22-25 | z90c | 미입증 동반 블록 | 인용 −30 → 무표지 동반 표제 뒤 −20 | FAIL | **PASS** | undetermined / null (Z90-C) | 교정 |
| V22-26 | withdrawal | 인용 철회 문구 누출 | 비철회 유상증자 문서 + 과거 인용 `철회 사유 : …` | FAIL | **FAIL** | `isWithdrawal true`, withdrawalReason `": 전환사채 인수인의 납입 불이행 한편…"` | **M05** |
| V22-27 | withdrawal | 정상 철회 양성 | `…유상증자 결정 철회` + `3. 철회 사유 : …` | PASS | **PASS** | isWithdrawal true, 사유 기록 | 정상 |
| V22-28 | conversion | 인용 전환가액 문장 누출 | 과거 인용 '전환사채 발행 결정' 안 `전환가액은 5,000원입니다.` | FAIL | **FAIL** | conversionPrice **5,000** | **M06** |
| V22-29 | currency | 5억=주식수×발행가(본문 미기재)+인용 USD | 1,000,000주×500원 + 인용 `USD`/`1,509.90` | FAIL | **FAIL** | funding **754,950,000,000**, USD, foreign 500,000,000 | **M01** |
| V22-30 | currency | 9억=주식수×발행가+인용 USD | 1,000,000주×900원 + 인용 `USD`/`1,509.90` | FAIL | **FAIL** | funding **1,358,910,000,000**, USD, foreign 900,000,000 | **M01** |

> V22-29/30 의 두 수치(`7,549.5억 원`·`13,589.1억 원`)는 `01-V3-ERRATA-AND-EXT-V3.md` §4-4 EXT-V3-04 가 "가상 산술"로 지목한 바로 그 값이며, v2.2 에서 **여전히 실제 출력으로 나온다**. V22-05/06 에서 fundingAmount 가 5억/9억으로 남은 것은 `structured-align.ts:265` 의 `inDoc` 재정렬이 본문에 있는 목적금액 5억/9억으로 되돌린 결과일 뿐 — `currency`·`exchangeRate`·`foreignAmount` 는 USD/1,509.9/5억(9억)으로 오염되어 있다.

---

## 6. 자체 안전성 분류표(`02-SELF-REVIEW-SAFETY-CLASSIFICATION.md`) 18행 독립 검증

| # | 분류표 주장 | 내 관측 대조 | 판정 |
|---|---|---|---|
| 1 | 표제 토큰 확장 → 구조 | IR-24·25·28→PASS, IR-06→PASS; 33코호트 state/value 변화 0 | **일치** |
| 2 | 표 행·꼬리 `(정정)`·날짜 라벨 | IR-01·02·04 PASS(내 adv21 재실행) | **일치** |
| 3 | 짧은 결정형 소제목 비종료 | IR-05 PASS, IR-26 confirmed −10 | **일치** |
| 4 | Z90-U/Z90-C | N01a/N01b/IR-27 설계 전이, 33코호트 값 변화 0; **R3 누락은 표에 없음** | 일치(누락 M03) |
| 5 | 표지 회차 앞 회사명 제거 | IR-09 PASS, IR-07/08 보존 | **일치** |
| 6 | `증자전 발행주식총수` 제거 | IR-10 PASS | **일치** |
| 7 | Z90-U/C 후보 undetermined | IR-27·V22-25, IR-26 보존 | **일치** |
| 8 | isIncompleteDuplicateOf | IR-17 PASS·IR-26 PASS·IR-18/19/20 PASS | **일치** |
| 9 | qualifierContextOf | IR-12/13/14·CE-05/06 PASS, IR-15/16·V21-31 보존 | **일치** |
| 10 | structured-align scopeText | CE-14 행렬 6/6·invarianceHolds true, IR-23 PASS | **일치** |
| 11 | funding/issuance/conversion/assemble 구역화 | CE-13·CE-13-HOSTGENUINE·V22-21/22 PASS. **단 통화·환율(`recipients.ts:56~73`)과 conversion 문장 폴백(`conversion.ts:142`)은 전문 그대로 — "인용 제외 텍스트에서만 후보"가 부분만 참** | 부분 일치(M01·M06) |
| 12 | conversion 시나리오 문장 배제 | X06 REAL conv 3625 제거, 33코호트 conv 변화 0(20201014000275 제외). **잔여 위험에 "인용 구역 평문 문장 누출"(V22-28) 미기재** | 부분 일치(M06) |
| 13 | lastConsistentBondRowTerms | 228,985 제거, shares 변화 0(20201014000275 교정 제외) | **일치** |
| 14 | parseMergerAdjustmentRows | 아시아나 105·107 보존, X06 차단. **상세 회차 행(`제317-1회`)은 정규식 `^제\s*\d{1,3}\s*회` 미매치로 통째 버려짐**(V22-17)·`isCanonicalIssueRound` 가 `317-1회` 거부 — 표에 없음 | 부분 일치(m01) |
| 15 | dart-client 합병 후처리 | rows[0] 제거·정확 1행만·after 미덮어쓰기(V22-14/15/16, 아시아나 2건). `roundIdentity.id` 계산 후 미사용(요약 회차만 비교) | 부분 일치(m01) |
| 16 | normalizeRoundConsistency | 33코호트 exact 변화 0, 골든 영향 없음 | **일치** |
| 17 | withdrawalReason 게이트 | 33코호트 10건·골든 3건·X06 2건 오염 제거, 정상 철회 보존(V22-27). **게이트·추출이 전문 `documentText` 라 인용 구역 철회 문구가 새면 `isWithdrawal` 까지 true**(V22-26) — 표의 잔여 위험은 반대 방향(사유 소실)만 기재 | 부분 일치(M05) |
| 18 | Z08/Z03/Z02 signExplicit | IR-17·IR-26 등 PASS | **일치** |
| 19 | (미변경) invariants·issuanceResult.status | 추가 줄 0건·`issuanceResult`/`invariants` grep 0 | **일치** |

- **표 전체 판단**: 18행 중 **13행 일치**, **5행 부분 일치**(11·12·14·15·17) — 부분 일치는 모두 "잔여 위험·미기재" 방향이며, "구조 교정"이라는 본 분류 자체를 뒤집는 오기는 없다. 다만 **EXT-V3-05(트랜치 합산)는 변경 0이라 표에 아예 없고**, `00` 보고 §2 P3.6 의 "no-op/미구현 아님" 표기는 승인 브리프의 구현 단위를 "불필요"로 읽히게 한다(M02).
- "자체 판정" 문장의 `adv34 34` 양성 표기는 v2.2 실제 `adv34 32/2` 와 어긋난다(MINOR m02).

---

## 7. 컨트롤러 판단 요청 4건 판정

### ① X06 REAL 3건 `product_invariants_nonempty` — **의도된 정상 개선의 결과, 제품 invariants 무변경이 옳음**
- 실측(내 하네스 실행): X06-REAL 3행 모두 assert 불일치 0, 불변식 실패는 `product_invariants_nonempty`(`structured.invariants.length=0`, min 1) **단 1개**. v2.1 의 금지값(shares 2·conv 32·shares 228,985·conv 3,625)·`withdrawal_state_reason_consistent`·`treasuryBondAcquisition_components_consistent`·`issueRound_exactName_consistent`·`forbidden_values` 는 전부 해소.
- 판정: `invariants=[]` 는 **모순이 0이라는 정상 상태**다. 이 기대를 만족시키려면 제품에 새 불변식/마커를 넣어야 하고 이는 `#166479` 승인 제외 범위("제품 invariants 변경")이며 설계 `V2-E06`(빈 invariants 를 정합성 증명으로 해석 금지)과도 무관한 하네스 기대 성질이다. **제품 invariants 를 건드리지 말 것.** 하네스 기대 수정은 별도 승인 사안(v4.1 기대 파일 무수정 원칙상 이번 회차 처리 대상 아님). 회귀 아님.

### ② N01a·N01b·IR-27 설계 전이(하네스 3행 + 제품 시험 V21-12 = 4항목) — **전이 승인 타당(설계 우선)**
- 설계 문언: `01-FINAL-DESIGN-ADDENDUM-V3.md` §3-5.3 "N01a/N01b/IR-26 기대는 … N01a/N01b = undetermined", §4-3/N07 "Z90-U 안의 후보는 confirmed 로 승격하지 않는다(undetermined)".
- 실측: DESIGN-N01a·N01b·IR-27 모두 CONDITIONAL_PASS. 하네스 N01a(`conflict→undetermined`), N01b(`confirmed −10→undetermined`), IR-27(`confirmed −30→undetermined`, rejectedRaw `[−10]`), 제품 시험 V21-12(`confirmed −10→undetermined`). 내 재실행에서 이 4건은 모두 "동반 블록 미입증(Z90-C)" 또는 "2,000줄 상한(Z90-U)" 의 직접 결과이며 다른 원인은 없다.
- 판정: v2.1 approved 기대와 설계 v3 는 **상호배타**이며 설계가 우선한다. 고정 기대·기존 시험 기대 무수정(승인 원칙)과 일관. → **설계 전이로 승인 권고**. 향후 하네스 개정 시 이 4행만 명시적 재기준화.

### ③ CE-14 기대 필드 경로 불일치 — **제품 결함 아님, 하네스 기대 스키마 경로 오류**
- `EXPECTATIONS.v41.json` CE-14 `assert: {issueRound:"10회", exactIssuanceName:"제10회 신주인수권부사채"}`. `observe.mjs` 출력은 `sibling.issueRound:"10회"`, `sibling.exactIssuanceName:"제10회 신주인수권부사채"`(값 정확). 같은 실행의 `cover_issueRound_exactName_consistent` 불변식은 true(매트릭스 probe). v2.1 에서도 동일 실패(경로 문제는 기존).
- 판정: 제품값·불변식 충족. 하네스 기대 경로를 `sibling.*` 로 고치는 것은 기대 파일 수정이라 이번 회차 불가(무수정 원칙). **하지 않는 것이 맞고, 회귀 아님.** 별도 승인 후 하네스 개정 항목으로.

### ④ 골든 스냅샷 5필드 — **모두 의도된 정상 개선, 회귀 아님 / 스냅샷 재캡처는 별도 승인**
- `withdrawalReason` 3건(20260513000874·20260323001726·20261202000349): 비철회 문서(`isWithdrawal false`)에 v2.1 이 조항·제재·벌금 문구를 철회사유로 저장 → v2.2 `null`. 노이즈 제거, 정상 철회 문서 사유는 보존(§3-4).
- `correctionTableItems` 2건(아시아나항공 20261202000387·20261202000394): v2.1 `after` 가 합병 후 파생값(38,218원·32,378원)으로 덮임 → v2.2 정정 후 원문(10,720원·8,860원) 유지, 합병 후 값은 `postMergerAdjustment`·`conversionPrice`·`newShares` 로 분리 보존. EXT-V3-02 취지와 일치.
- 판정: 5필드 모두 정상 개선. 스냅샷 파일 재캡처(`generate-parse-snapshot.mjs`)는 시험 기대 수정이므로 이번 회차 미수행이 맞고, 승인 후 별도 실시.

---

## 8. 발견 사항 (파일·줄·입력→실제→기대)

### BLOCKER — 없음

### MAJOR

#### REV22-M01 · [승인 단위 미이행·잔존] V2-E01/EXT-V3-04 통화·환율 귀속 — `10억` 미만 환산 분기와 전문 `parsedCurrency`/`parsedExchangeRate` 그대로
- **위치**: `patched/src/dart-bot/parse/structured-fields/funding.ts:280-283`(`if (parsedCurrency !== "KRW" && parsedExchangeRate && rawFundingAmount !== null && rawFundingAmount < 1_000_000_000)`), `parse/structured-fields/recipients.ts:56-73`(전문 `documentText`/`mainDoc`), `parse/structured-assemble.ts:143-145`(currency/exchangeRate/foreignAmount 그대로 노출).
- **입력/실제(v2.2)**:
  - V22-29: 유상증자 1,000,000주×500원(본문 금액 미기재) + 과거 인용 `통화단위 : USD`·`기준환율등 1,509.90` → `fundingAmount 754,950,000,000`, `currency USD`, `exchangeRate 1509.9`, `foreignAmount 500,000,000`.
  - V22-30: 1,000,000주×900원 → `1,358,910,000,000`, USD/1509.9/foreign 900,000,000.
  - V22-05/06/07: 목적금액 5억/9억/10억을 본문에 적은 경우엔 `structured-align.ts:265` 의 `inDoc` 재정렬이 fundingAmount 를 5억/9억/10억으로 되돌리지만, `currency USD·exchangeRate 1509.9·foreignAmount 5억/9억` 은 그대로(10억은 foreignAmount null).
  - 실문서 `20261207000311`: `currency USD·exchangeRate 1509.9·foreignAmount null`(v2.1 동일, 33코호트 currency 변화 0).
- **기대**: `#166479` 승인문 1항·v2.2 브리프 P3 "Z90-2 밖 과거 DR 발행 결정 등의 USD/1509.9 유입 차단 … 10억 미만 원화 금액이 타 사건 환율로 환산되는 분기 오염 경로 제거"(EXT-V3-04 수용 기준 3). 기대값: V22-29/30 funding 500,000,000 / 900,000,000 · currency KRW · exchangeRate null · foreignAmount null.
- **원인**: v2.2 는 *조달금액 후보*만 currentDocumentText 로 한정했고, 환산 분기·통화/환율 판독은 손대지 않았다. 금액 크기 임계값(`< 1e9`)이 귀속 오류의 방어로 남아 있다(EXT-V3-04 가 금지한 구조).

#### REV22-M02 · [승인 단위 미이행] EXT-V3-05 트랜치 합산 계약 — 코드 무변경, 금지된 합계 재현
- **위치**: `parse/structured-fields/funding.ts:246-270` — `digits === null || digits === ownRound`(257), `tranche.issueAmount ?? 0`(261), `Math.abs(prospectusTrancheTotal - prospectusFundingAmount) / prospectusFundingAmount > 0.02 → return prospectusTrancheTotal`(268). v2.1 과 diff 0.
- **입력/실제(v2.2)**:
  - V22-10: SEQ_NO 없음(own round 미확인) + 320-1 2,100억·320-2 500억·999-1 300억, 직접 명시 2,600억 → **290,000,000,000**(미확인·타 회차 300억 합산).
  - V22-11: 320-2 권면총액 누락 → `?? 0` → **210,000,000,000**(불완전 합계 정본 승격).
  - V22-12: 직접 명시 2,500억 vs 트랜치 합 2,600억(4%) → **260,000,000,000**(계산합계 우선).
- **기대**: EXT-V3-05 수용 기준 1·4·5·7 — 2,600억 또는 미확정(2,900억 금지), 불완전 합계 미승격, 직접 명시 총액 우선. v2.2 브리프 P3 에 "트랜치 합산 (EXT-V3-05)" 이 구현 단위로 명시되어 있고 `00` 보고 §2 P3.6 은 "no-op(미구현 아님)"으로 처리했다 — 하네스 기대가 없다는 사실과 무관하게 **승인 브리프 단위 미이행**.

#### REV22-M03 · [설계 규칙 누락·상태 후퇴] Z90-U 복귀 근거 R3(호스트 번호 절 구조 표제) 미구현
- **위치**: `parse/document-attribution.ts:404-413`·`444-450` — Z90-U 반환 탐색이 `(u2 && u2.citation) || isHostNarration(t2)`(R1 인용 표제·R2 서술 복귀)만 본다. `isHostNarration`(`:152-156`)은 `또한/한편/당사는 20XX년…` 문장만 인정.
- **입력/실제(v2.2)**: V22-23 — 지분증권 호스트 + 날짜 인용(`'주요사항보고서(유상증자결정)' (2023.05.08)`) + −30 + 2,100줄 + host 번호 절 표제 `<TABLE>1. 신주의 종류와 수 …</TABLE>` + −10 행 → Z90-2 `3–2003`, **Z90-U `2004–2106`**, state **undetermined / null**(v2.1 은 confirmed −10).
- **기대**: `01-FINAL-DESIGN-ADDENDUM-V3.md` §4-3·N07(R3: 호스트 declaredForm 의 번호 절 구조 표제 — `1. 신주의 종류와 수`, `사채의 종류`, `4. 자금조달의 목적` 등), v2.2 브리프 P1 `Z90-U R3′` → **confirmed −10**.
- **실측 영향**: 33코호트에서 Z90-U 는 5문서에 생겼으나 전부 R2 서술에서 닫혀 값 손실 0(§4). 즉 실측 코퍼스 미발생·합성 재현. 그러나 R3 가 없으면 호스트 서술 문장 없이 번호 절로만 재개되는 문서에서 cap 이후 호스트 값 전체가 undetermined 로 떨어진다.

#### REV22-M04 · [승인 단위 부분 이행·잔존] EXT-V2-03 callOption — 현재 문서 인수대가 `0.30%` 가 한도율·파생 최대금액으로 채택
- **위치**: `parse/structured-assemble.ts:299`(분류는 `currentDocumentText` 로 한정), `:307`(`matchCallOptionLimitRate(callScopeText) ?? matchCallOptionLimitRate(optionScopeText)` — 현재 사건 구역 전체 폴백), `:308-310`(maxAmount = rawFundingAmount × rate/100), `parse/structured-readers.ts:2752-2778`(패턴 2 `인수\s*금액의 … %`).
- **입력/실제**: V22-02 — 채무증권 신고서 + 인수인 표 `인수금액의 0.30%` + 한도율 없는 `[매도청구권(Call Option)]` 절 → `hasCallOption true, limitRate "0.30%", maxAmount 300,000,000`(= 100B×0.30%). 실문서 3건: `hasCallOption true, limitRate "0.30%", maxAmount 1.17B/1.17B/780M`(v2.1 동일; 원문 `0.30%` 는 인수대가뿐이고 현행 콜옵션은 `부여되어 있지 않으며` 명시).
- **기대**: EXT-V3-03 "인수대가 0.30%를 콜옵션 한도에 사용 → FAIL"; v2.2 브리프 P3 "인수인 표 인수금액의 0.30% 전문 폴백 금지(callOption_rate_role_valid), 정상 콜옵션(권면총액 30%) 보존". 기대: limitRate null·maxAmount null(또는 미확정). 정상 30% 보존은 PASS(V22-01·V22-04).
- **원인**: 인수인 표가 Z90-2 인용이 아니라 **현재 문서 구역** 안에 있어, "현재 사건 구역 한정" 변경만으로는 차단되지 않는다.

#### REV22-M05 · [잔존·게이트 부분 이행] withdrawalReason 게이트가 전문 `documentText` — 인용 구역 철회 문구로 `isWithdrawal`·`withdrawalReason` 생성
- **위치**: `parse/structured-assemble.ts:414`(`isWithdrawal`), `:422`·`:447`(게이트) — `documentText`(전문) 사용, 현재 사건 구역(`currentDocumentText`) 미적용.
- **입력/실제**: V22-26 — 유상증자결정 문서 + 과거 인용(`'주요사항보고서(유상증자결정)' (2023.05.08)`) `철회 사유 : 전환사채 인수인의 납입 불이행` → `isWithdrawal true`, `withdrawalReason ": 전환사채 인수인의 납입 불이행 한편, 당사는 …"`.
- **기대**: 비철회 현재 사건 → `isWithdrawal false`, `withdrawalReason null`. (v2.1 도 실패 — 잔존이나, v2.2 가 게이트를 새로 넣으면서 범위를 전문으로 둔 부분 이행)
- **참고**: 정상 철회 양성 V22-27 PASS, 실측 오염 제거 10건·골든 3건 확인.

#### REV22-M06 · [잔존·구역화 부분 이행] conversion 문장 폴백이 전문 `documentText` — 인용 구역 평문 `전환가액은 5,000원` 이 현재 확정값으로
- **위치**: `parse/structured-fields/conversion.ts:142-147` — `for (const loose of documentText.matchAll(...))`(같은 파일 `:58` 에 `scopeText = state.currentDocumentText ?? documentText` 를 만들어 놓고 `includes` 경로 `:270` 에만 사용). 시나리오 어휘(리픽싱·최대…)만 주변 검사.
- **입력/실제**: V22-28 — 채무증권(전환사채) 호스트(전환가액 표 없음) + 과거 인용 `'주요사항보고서(전환사채 발행 결정)' (2023.05.08)` + `본 사채의 전환가액은 5,000원입니다.` → `conversionPrice 5,000`.
- **기대**: 인용 구역 문장은 현재 후보가 아님 → `conversionPrice null`. 10-A-3/EXT-V2-02 의 "현재 사건 구역 한정" 취지.

### MINOR

- **REV22-m01 · 합병보정 상세 회차 구조 보존 미달**: `parse/capital-actions.ts:88` `const roundMatch = block.match(/^제\s*(\d{1,3})\s*회/)` 가 `제317-1회` 블록을 매치하지 못해 상세 회차 행을 통째 버림(V22-17 rows 0 → 미적용, issueRound null). 반대로 `dart-client.ts:2989-2999` `roundIdentity.summary`(첫 숫자열)만 비교하고 `id` 를 쓰지 않아 `제317-1회` 문서가 요약 `제317회` 1행에 매칭됨(V22-18: issueRound `317회` 로 축약되어 적용 22,222). `isCanonicalIssueRound`(`parse/guards.ts:151-161`)도 `^\d{1,3}회$`·`^\d{4}-\d{1,3}(-\d{1,3})?회$` 만 허용해 3자리 상세 회차(`317-1회`)를 null 로 만든다. 결과는 보수적(오확정 없음)이나 EXT-V3-01 수용 기준 1·2("상세 회차 구조 보존") 미충족.
- **REV22-m02 · 보고·전이표 계수 불일치**: ㉠ 33코호트 `withdrawalReason` 제거 "11건" → 내 실측 **10건**(§4). ㉡ 보고 §1 "상태 전이 33건(개선 29 / 설계상 후퇴 4)" → 실측 33건 = 상태 개선 31 + 상태 후퇴 2(N01a·N01b) + IR-27 값만 변화(FAIL→FAIL). "4"는 N01a·N01b·IR-27·V21-12 를 묶은 수로 보이나 표기는 오해 소지. ㉢ `02` 자체 판정 "adv34 34 양성" ↔ 실제 32 PASS/2 FAIL. ㉣ `00` §5 `changes-files.txt` 오타(실제 `changed-files.txt`).
- **REV22-m03 · 패키징**: `diffs/src-all.diff` 가 `diffs/v21-to-v22.diff` 와 동일 파일(sha 동일)이고 `baseline/` 이 빈 디렉터리(0파일). 이름상 baseline→v2.2 전체 diff 로 읽히나 실제는 v2.1→v2.2 diff 이며, baseline→v2.2 전체 차이는 `v2.1 baseline` + 본 diff 로 복원해야 한다(본 검수에서 v2.1 패키지 baseline(=원본 src) + v21→v22 diff 로 확인).
- **REV22-m04 · 제품 단위 시험 신규 0건**: `patched/test` 는 v2.1 과 동일(+원본 저장소 시험). Z90-U/Z90-C·scope·합병보정·CE-13/14 회귀는 하네스/코호트로만 검증되며 저장소 `node --test` 에는 신규 규칙 시험이 없다. EXT-V3-01 "부정 시험 추가"·EXT-V3-02 "합성 반례 추가"는 선행 게이트 `harness-v41` 메타시험에만 존재.
- **REV22-m05 · 자체 안전성 분류표의 미기재 위험**: 11행(구역화)이 통화/환율·conversion 문장 폴백의 전문 판독을 빠뜨림(M01·M06), 12행이 인용 평문 문장 누출 미기재, 14·15행이 상세 회차 행 폐기·`id` 미사용 미기재, 17행이 인용 구역 철회 문구 누출(M05) 미기재. 분류(구조 교정) 자체의 오기는 없음.
- **REV22-m06 · `00` 보고 §2 P3.6 "no-op(미구현 아님)" 표기**: EXT-V3-05 는 하네스 기대만 없다는 사실로 구현 면제를 정당화할 수 없다 — 승인문 1항·브리프 P3 구현 단위 명시.

### INFO

- **REV22-i01** 하드코딩 0: 추가 379줄 중 코드 줄에 접수번호·회사명·금액·날짜 0건(주석에만 사례 ID·`20201014000275`·`3,625원` 등). `manifest` 37/37.
- **REV22-i02** 양성 대조군 8문서·10행 PASS + 변형 11/11 FAIL, CE-14 행렬 6/6 + `invarianceHolds true` 내 재실행 확인. `invarianceChecksPass:false` 는 오염 방향 6건이 `changedFields:[]`(오염 제거)이기 때문.
- **REV22-i03** 33코호트 내 독립 재파싱 33/33, 구현 v2.2 결과와 diff 0. v2.1 대비 핵심 값 변화 1건(`20201014000275` 교정), 정상 손실 0건.
- **REV22-i04** 실문서 Z90-U 5건 전부 R2 서술에서 닫힘(1,056~13,241줄). R3 부재의 실측 손실은 미관찰.
- **REV22-i05** `normalizeRoundConsistency` 는 33코호트·골든에서 exact/구성요소 해제 유발 0건(20201014000275 exact null 은 별도 원인). `roundIdentity` 요약 비교 외 부작용 미관찰. (단 상세 회차 정합은 m01)

---

## 9. ‘특정 반례 종결’과 ‘구조적 원인 종결’ 분리 평가

| 원인 | v2.2 의 구조적 처리 | 특정 반례 | 남은 결함 |
|---|---|---|---|
| R-01/R-02/R-04/R-05 표제·인용 종료 | 표제 단위 확장·전체 문서명형 종료 경계·사건 유형 비교 | IR-01·02·04·05·06·09·24·25·28 PASS, V21-12/N01b 설계 전이 | 없음(v2.1 REV-M01~M04·m01~m04·m07 전부 해소) |
| R-03 한정어 문맥 | 절·앞 제목·각주·영문 약어 | IR-12·13·14 PASS, IR-15/16 보존 | 없음 |
| R-06 표지-본문 충돌 | `증자전 발행주식총수` 제외 | IR-10 PASS | 없음 |
| m-5 0% 중복 | 0%·common+부호 중복 | IR-17·IR-26 PASS | 없음 |
| Z90-U 상한 | Z90-U 신설·R1/R2 복귀·undetermined | IR-27·V22-24·N01a/N01b 설계 전이 | **R3 미구현(M03)** |
| Z90-C 동반 블록 | Z90-C 신설·undetermined | V22-25·N01b | 없음 |
| CE-14 표지/회차 정합 | 표지 정렬을 현재 사건 구역으로 | matrix 6/6·V22-19/20 | 없음 |
| CE-13 신주수 | firstIssueShares 구역·`includes` 구역 | CE-13·HOSTGENUINE·V22-21/22 | 없음 |
| EXT-V2-03 callOption | 분류·한도율을 현재 사건 구역으로 | V22-03 교정 | **현재 문서 인수대가 0.30% 잔존(M04)** — 원인은 "구역 한정"이 아니라 "인수대가 라벨의 업무 역할 구분" 부재 |
| V2-E01 통화·환율 | 조달금액 후보만 구역 한정 | — | **환산 분기·통화/환율 판독 전문 유지(M01)** — 구조적 미착수 |
| EXT-V3-05 트랜치 합산 | 변경 없음 | V22-09·V22-13(기존 정상) | **미착수(M02)** |
| EXT-V3-01~02 합병보정 | 대괄호 자사 절·자료형·정확 1행·after 미덮어쓰기·회차 정합 | V22-14·15·16, 아시아나 2건 | 상세 회차 폐기·`id` 미사용(m01) |
| V2-E05 withdrawalReason | 철회 사건 게이트 | 33코호트 10건·골든 3건·X06 2건 제거, V22-27 양성 | **게이트·추출 전문 유지 → 인용 누출(M05)** |
| 10-A-3 conversion 문장 | 리픽싱·최대 시나리오 문장 배제 | X06 3,625 제거 | **전문 검색 유지 → 인용 평문 누출(M06)** |
| 제품 invariants·issuanceResult.status | 무변경(경계 준수) | — | X06 `product_invariants_nonempty` 1개(하네스 기대 성질, §7①) |

---

## 10. 검증 공백·잔존 한계 (미확인으로 남김)

1. **DB 필요 54건** — 로컬 PostgreSQL 부재로 미실행(v2.1 과 동일 조건·동일 54건). 운영 DB 미접속.
2. **적대 30건은 합성 입력**이다. MAJOR 6건의 경로는 실측 33코호트·골든 63건에서 새로 발생하지 않았으나, 실운영 문서 전체의 발생률은 측정하지 않았다(특히 V2-E01 10억 미만·트랜치 다회차·상한 뒤 R3 필요 문서).
3. **R3 실문서 발생 여부**: 33코호트 5건의 Z90-U 는 전부 R2 로 닫혔다. R2 서술 없이 번호 절로만 재개되는 실문서는 이번 표본에 없었다(미관찰, 합성 재현).
4. **EXT-V2-03 실문서 원문 정답 미확립** — `0.30%` 의 업무 의미(인수대가)는 원문 표 문맥으로 확인했으나, 이 3건의 정답이 `hasCallOption=false` 인지(현행 사채에는 콜옵션 없음이 명시)는 설계상 미확정으로 남아 있고 본 검수도 확정하지 않는다.
5. `normalizeRoundConsistency` 의 부작용(회차 불일치 시 이름 해제)은 33코호트·골든에서 발동 0건이라 실동작 미검증.
6. 하네스 `EXPECTATIONS.v41.json`·기존 시험 기대는 무수정 원칙으로 변경하지 않았고, §7 의 4건 판단은 컨트롤러 몫이다.

---

## 11. 권고 (판정 조건)

1. **REV22-M02 (EXT-V3-05)**: `funding.ts:246-270` 을 승인문 1항대로 구현할 것 — (i) own round 미확인 시 합산 금지(직접 명시 총액 우선/undetermined), (ii) `digits === null` 항목 합산 제외, (iii) `issueAmount null` 은 0 이 아닌 불완전(합계 보류), (iv) 직접 명시 총액과 2% 이상 차이여도 계산합계 우선 금지, (v) 상세 회차(`320-1`) 구조 보존·상위 축약 금지. 회귀 반례 V22-10·11·12 보존.
2. **REV22-M01 (V2-E01)**: 통화·환율 판독을 현재 사건 구역·업무 목적 단위로 한정하고(`recipients.ts`·`funding.ts:280`), `10억` 임계값 분기를 귀속 판정으로 대체할 것. 정상 외화 양성(V22-08) 보존. 회귀 반례 V22-05·06·07·29·30 보존.
3. **REV22-M03 (Z90-U R3)**: `document-attribution.ts:404-413`·`444-450` 반환 탐색에 host declaredForm 번호 절 구조 표제(R3)를 추가할 것. 회귀 반례 V22-23 보존, V22-24 대조 유지.
4. **REV22-M04 (EXT-V2-03)**: `matchCallOptionLimitRate` 후보에서 인수대가 라벨(`인수금액의 …%`)을 콜옵션 한도율 자격에서 분리(업무 역할 판정)하고, 콜옵션 절 부재 시 현재 구역 전체 폴백의 자격을 제한할 것. 정상 30% 양성(V22-01·04) 보존, 반례 V22-02 보존.
5. **REV22-M05 (V2-E05)**: 철회 판정·사유 추출을 현재 사건 구역(`currentDocumentText`)으로 한정하되 정상 철회 양성(V22-27·골든 정상 철회) 보존.
6. **REV22-M06 (10-A-3)**: `conversion.ts:142` 문장 폴백을 `scopeText` 로 한정. 반례 V22-28 보존.
7. **MINOR**: 상세 회차 행 파서(`capital-actions.ts:88`)·`roundIdentity.id` 비교·`isCanonicalIssueRound`(3자리 상세 회차 허용 여부) 결정; 보고 수치(10건·전이 33=31+2 등) 정정; `src-all.diff`·`baseline/` 정리; v2.2 신규 규칙 제품 시험 추가 여부 결정.
8. **컨트롤러 판단 4건은 §7 판정대로 처리 권고**(제품 invariants 무변경·4항목 설계 전이 승인·CE-14 하네스 경로·골든 5필드 개선 인정).

---

## 12. 증거 목록 (임시 폴더 `/workspace/.tmp/d03_v22_indrev/` — 보고서 기재 후 삭제 완료)

- `dart/` — 원본 `/workspace/dart`(HEAD `2d06f523…`) 사본 + v2.2 `patched/src`·`test` 덮어쓰기, 내 `tsc`·`build` 결과(`dist sha 5f3cee52…`).
- `manifest_check.mjs` — MANIFEST 37/37 검증. `tsc.log`·`build.log`·`full-node-test.log`·`my-fails.json` — 내 재실행 로그·실패 56 집합.
- `harness/` — `harness-v41` 복사본(프로브 IMMUTABLE 경로만 내 빌드로 치환), `harness-mine-v22.json`·`harness-run.log` — 116행 재실행(구현 `results/harness-v22-run.json` 과 diff 0).
- `pos-controls-mine.json`·`pos-controls.log`·`ce14-matrix-mine.json`·`ce14-matrix.log` — 양성 대조군·CE-14 행렬 재실행.
- `adv22-cases.mjs`(30건 입력·기대)·`run-adv22.mjs`·`adv22-vs-v22.json`·`adv22-vs-v21.json` — 적대 30건 v2.2/v2.1 결과.
- `adv21/`(v2.1 독립 검수 28건 복사) + `adv21-vs-v22.json` — v2.1 반례 28건 v2.2 재실행(27 PASS / 1 FAIL=IR-27 설계 전이).
- `cohort_mine.mjs`·`cohort-mine-v22.jsonl` — 33코호트 내 v2.2 재파싱(구현 v22 와 diff 0), v2.1 대비 비교.
- `golden5-v22.txt`·`golden5-v21.txt`·`golden-wd-v22.json`·`golden-wd-v21.json` — 골든 5필드·63건 철회 필드 대조.
- `real3.mjs`·`real3-v22.json`·`real3b.mjs`·`search_real.mjs`·`probe_fx.mjs`·`probe_z90u.mjs`·`golden5.mjs`·`trial.mjs`·`dumpctx*.mjs`·`failnames.mjs` — 실문서 3건·Z90-U 범위·원문 검색 보조 스크립트.
- 위 전체 삭제 완료(브리프 요구). 영구 보존 파일 없음.
