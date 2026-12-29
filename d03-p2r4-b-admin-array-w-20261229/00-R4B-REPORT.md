# 🔧 D-03 P2-R4-B — 관리자 객체 배열 신원 병합·이력 의미 분리 (`W-01~16`) 보고서

- 작성: 2026-12-29 (Asia/Seoul)
- 승인 근거: 외부 독립 기술감사 **v8.34** `D03-P2R3-FINAL-AUDIT-001` — **`EXT-R3-06` (BLOCKER)**, **`EXT-R3-07` (MAJOR)**, **`EXT-R3-08` (MAJOR)**, **`EXT-R3-09` (MAJOR)**
- 출발점: `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`** (tree `95eee996c889d0c798efe51148efaf2d13bf49b8`) — 깨끗한 `git archive` → `d03-p2r3-g-final-integrated-20261229/cumulative-r3-from-head.patch` (`44122405…`, 87파일) 적용한 `r3g` 기준선(`e088ac6`) 위에서 작업
- 산출물: `/workspace/downloads/d03-p2r4-b-admin-array-w-20261229/` (자기 제외 비순환 `SHA256SUMS.txt`)
- 샌드박스: 실 PostgreSQL **18.7** (`18.7-1.pgdg13+5`, PGDG/Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55445`**, role/db `r4b_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell 1148), 임시 루트 `/workspace/.tmp/d03_r4b`(완료 후 삭제·잔여 0·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 교정 패치 | **`r4b-from-r3g.patch`** — **4파일**, **54,715 B**, sha256 **`3af82ef0ff14236cf3d184a8e3b66440b86db9f98c5bb61a10c40b32f4b659d0`**. 깨끗한 `r3g` worktree `git apply --check` **OK** → 적용 후 4파일 sha가 r4b HEAD와 **4/4 일치** |
| 수정 영역 | `routes/admin/{shared,reports,power-map}.ts`, `dart-admin/src/pages/reports/detail.tsx` **4파일만**. `parse/*` **0건 수정**(R4-A 소유), `EXT-R1-06` 분리 패치 미혼합 |
| 사전 재현(pre-fix) | R3-G 기준선 빌드에서 동일 스크립트 실행 — **5/16 케이스 · 49/81 단언 PASS**. 필수 `W-01~14`는 **4/14 PASS · 10/14 FAIL** (W-09·W-10·W-13·W-14는 기존 계약 유지 확인, W-01~08·W-11·W-12 반례 실측 재현) → `results/pre-fix-repro.json` |
| 사후 검증(post-fix) | **16/16 케이스 · 81/81 단언 PASS** — `W-01~14` **14/14 PASS** + 추가 `W-15`(신원 미해결 객체 배열 명시적 400)·`W-16`(power-map 경로 신원 병합) PASS → `results/post-fix-w.json` |
| `EXT-R3-06` (BLOCKER) | `applyIntentionalExtractionChanges()`의 index 위치 병합을 **업무 신원 기반 `mergeIdentifiedArray`**로 교체. 순서 교환 소유자 교환 0건(W-01), 같은 길이 삭제+추가 신규 항목 상속 0건(W-02), 마지막 추가·중간 삭제 시 기존 정규화 원본 보존(W-03·04), 같은 이름·다른 물리 키 분리(W-05), 정본/사본 순서 불일치 신원별 병합(W-06), `conversionPriceHistory` 숨김 꼬리 보존(W-07), 신원 미해결 객체 배열은 **명시적 400**(W-15) |
| `EXT-R3-07` (MAJOR) | 이력 응답에 **`beforeStored` · `submittedDraft` · `afterStored` · `afterStoredBasis`** 분리 필드 추가(기존 `previousExtracted`·`correctedExtracted` 계약 유지). 복원은 `restoreCorrectionId`로 서버가 **그 정정 직후의 실제 저장 스냅샷(afterStored)**을 확정해 복원 → 표시 null의 확정 null 승격 0건(W-12), 파생 비율 역유입 0건(W-11) |
| `EXT-R3-08` (MAJOR) | `resolveCorrectionDisplayBaseline`이 **표시 기준선이 실제 저장 버전의 편집 시작점인지 검증**(reports=표시 투영, power-map=저장 원본, `marketCapRatio`만 시점 의존으로 제외) → 혼합 기준선 409(W-08). 사본 `recipientDetails` 병합도 신원 기반(W-05·W-06). 두 탭·백그라운드 재조회 stale 계약 유지(W-09·W-10) |
| `EXT-R3-09` (MAJOR) | 금액 변경 시 저장 `investmentRatio` **자동 재산출/삭제 금지**·표시 비율은 렌더러가 `investmentAmount ÷ fundingAmount × 100`로 재계산하는 기존 계약 확인·명시 기록. W-13에서 조달금 2.0B→2.3B 후 렌더러 `전체 조달규모의 87.0%` 실측 |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 exit 0 (0B)** · api `node ./build.mjs` exit 0(190파일) · admin `vite build` exit 0(104파일) |
| 회귀 | `r3b_verify` **22/22 (104/104)** · `r2b_verify` **26/26 (111/111)** · `F6` **51/51**(17·17·17) · `F1` **76/76**(S1 9·S2 11·S3 14·S4 15·S5 9·S5b 6·S6 12) · `unit-admin` **358/358** · Chromium r3b **15/15** · Chromium r4b **20/20** |
| 변이 시험 | 신규 변이 **7건 전부 KILLED**(R4B-MUT-01~07), 전건 원복(소스 sha·재빌드 exit 0)·최종 원복 후 W 16/16 PASS → `results/mutations-r4b.json` |
| 경계·정리 | `/workspace/dart` HEAD·tree·status **무변경** · 동결 증거 4폴더 `sha256sum -c` FAILED 0 · PG18.7 종료·`postmaster.pid` 없음·포트 **55445 FREE** · `/workspace/.tmp/d03_r4b`(약 911 MB) 삭제 완료 · 운영 DB/외부 수집/실발송/AI 호출/GitHub 쓰기 **0건** |

---

## 1. 교정 범위·패치

### 1.1 변경 4파일

| 파일 | 내용 |
|---|---|
| `artifacts/api-server/src/routes/admin/shared.ts` | `mergeIdentifiedArray`·신원 해석기·`CorrectionIdentityError`·`mergeProjectedTailValueArray`(W-07) 신규, `applyIntentionalExtractionChanges` 배열 분기 재작성, `updatePowerMapExtraction` recipientDetails 신원 병합, `resolveCorrectionDisplayBaseline` 검증 결과 타입(`{ok,baseline}|{ok:false}`), `prepareCorrection` `siblingBaseline` 옵션·신원 오류 400 변환, 이력 스냅샷 헬퍼(`withExtractionCorrectionHistorySnapshots`·`resolveCorrectionRestoreSnapshot`) |
| `artifacts/api-server/src/routes/admin/reports.ts` | 이력 GET에 스냅샷 필드 부착, 정정 POST: `restoreCorrectionId` 원문 파싱·복원 스냅샷 트랜잭션 경로(정본+사본 동시), 기준선 불일치 409, 복원/기준선 응답 코드 |
| `artifacts/api-server/src/routes/admin/power-map.ts` | 이력 GET 스냅샷 부착(zod strip 우회 위해 직접 응답), 정정 POST: 기준선 검증·`restoreCorrectionId` 복원 경로(disclosure·backfill 양 방향), 기준선/복원 응답 코드 |
| `artifacts/dart-admin/src/pages/reports/detail.tsx` | 이력 카드 `변경 항목(실제 저장 결과 기준)` 표시, 복구 버튼이 `restoreCorrectionId`+`afterStored` 스냅샷을 전송하는 전용 mutation 사용(복구 성공 안내 문구) |

### 1.2 패치 검증

- `r4b-from-r3g.patch`: **4파일**, 54,715 B, sha256 `3af82ef0ff14236cf3d184a8e3b66440b86db9f98c5bb61a10c40b32f4b659d0`.
- 깨끗한 `r3g` worktree(`git worktree add --detach r3g`)에서 `git apply --check` rc 0 → `git apply` → 4파일 sha가 r4b HEAD와 **4/4 일치**(`boundary-check.json`).

---

## 2. 교정 설계 (최소 충분 변경)

### 2.1 `EXT-R3-06` — 업무 신원 기반 배열 병합 (`mergeIdentifiedArray`)

`applyIntentionalExtractionChanges(storedOriginal, displayBaseline, displayDraft, path=[])`의 배열 처리를 **길이 동일·index zip**에서 **신원 기반**으로 바꿨다.

| 배열(path) | 업무 신원 규칙 |
|---|---|
| `recipientDetails` | `allocationRowKey`(강한 물리 키) → 없으면 압축 이름. 레거시 호환: 키 없는 기준선 행이 저장 원본의 키 있는 행과 이름이 **유일하게** 일치할 때만 연결(F6-X 400 재검증 보존) |
| `amountCandidates` | `allocationRowKey` → 없으면 `index+이름`(레거시 후보) |
| `outstandingBonds` | `round` → 없으면 `name`/`bondName` |
| `useOfFundsItems`, `useOfFundsTranches[].items` | `purpose` |
| `useOfFundsTranches` | `round`(+label) → `label` |
| `conversionExercise.rounds` | `round`+`bondKind` |
| `mergerAdjustment.rows` | `round` |
| `treasuryBondSale.buyers` · `treasuryBondAcquisition.buyers` | `name` |
| `companyExecutives` · `recipientDetails[].executives` | `name`+`role` |
| `corporateOwners` | `root|depth|entity|owner|relation` |

- 초안 항목을 신원으로 기준선·저장 원본에 연결: 기준선에 있으면 **저장 원본에서 같은 신원을 찾아** 재귀 변경분 병합(없으면 `MISSING_STORED_ITEM`), 기준선에 없으면 **신규 항목으로 초안 그대로 저장(상속 0건)**, 같은 신원이 저장 원본에 이미 있으면 `AMBIGUOUS_EXISTING_ITEM`, 신원 중복은 `DUPLICATE_ARRAY_IDENTITY`, 신원 해석 불가는 `UNRESOLVED_ARRAY_IDENTITY` → `prepareCorrection`이 **HTTP 400**으로 명시 거부.
- 기준선·초안에 없는 저장 원본 항목은 표시에서 숨겨진 원본으로 보고 **삭제하지 않고 보존**.
- 신원 규칙이 없는 객체 배열은 index 상속 대신 **명시적 오류 400**(W-15). 값 배열(`subscribers` 등)은 기존처럼 초안 대체.
- **W-07**: `conversionPriceHistory`는 기준선이 저장 원본의 표시 투영(`normalizeExtractedTerms`)과 정확히 같고 더 짧을 때, 화면에 보이는 앞부분에만 편집 의도를 적용하고 정규화가 감춘 저장 꼬리를 그대로 보존(`mergeProjectedTailValueArray`).
- `updatePowerMapExtraction`의 `recipientDetails` 사본 병합도 이름 사전 대신 **신원 병합**으로 교체(같은 이름·다른 물리 키의 출처 혼합 0건 W-05, 정본/사본 순서 불일치 흡수 W-06). P2-C(EXT-P1-07) 상태·숫자 모순 차단과 `amountCandidates` 교체 계약은 유지.

### 2.2 `EXT-R3-08` — 표시 기준선 검증

- `resolveCorrectionDisplayBaseline`이 `{ok:true, baseline}` 또는 `{ok:false, reason:"baseline-version-mismatch"}`를 돌려준다.
- 신규 편집기(`previousVersion` 제공): `previousExtracted`가 (a) 저장 원본 자체(power-map 원천 GET) 또는 (b) 그 저장 원본의 표시 투영(`buildDisplayExtracted`)과 일치해야 한다. 시점 의존 파생 키 **`marketCapRatio`만 예외**(시가총액 변경 시 표시 비율만 달라지는 V-05 200 유지).
- 불일치면 두 경로 모두 **HTTP 409** `"편집 기준선이 현재 저장 버전과 일치하지 않습니다. 새로고침 후 다시 수정해 주세요."` → 혼합 기준선으로 다른 관리자의 최신 값을 무의도 덮어쓰기 차단(W-08).
- 구 클라이언트(`previousVersion` 없음)는 종전처럼 서버가 현재 저장 원본에서 표시 투영을 기준선으로 삼는다(변경 없음).

### 2.3 `EXT-R3-07` — 이력 의미 분리·실제 저장 스냅샷 복원

- DB 스키마·저장 계약(`previous_extracted`=직전 저장 원본, `corrected_extracted`=요청 초안)은 그대로 유지(허용 영역 밖 스키마 무변경, R2-B `hist.corrected == 요청본` 계약 보존).
- 이력 GET 응답에 의미 분리 필드를 추가:
  - `beforeStored` = `previousExtracted`(실제 변경 직전 저장본)
  - `submittedDraft` = `correctedExtracted`(표시 기반 요청 초안 — 실제 저장 결과와 다를 수 있음)
  - `afterStored` = 실제 저장 결과 스냅샷 — **다음 정정 행의 `previous_extracted`**(같은 접수번호 오름차순 체인, `afterStoredBasis:"next-before-stored"`), 가장 최근 정정 행만 현재 저장본(`"current-stored"`)
- 복원: UI 「이 버전 복구」가 `restoreCorrectionId`+`afterStored`를 보내면 서버가 요청 본문을 신뢰하지 않고 **체인에서 직접 스냅샷을 확정**해 `prepareCorrection(storedOriginal=snapshot, displayBaseline=snapshot)`으로 저장하고, 사본은 `updatePowerMapExtraction(사본 저장본, 현재 저장본, snapshot)`으로 동기화한다(사본 고유 확장 필드 보존). 복원도 새 이력 1건(`previous=복원 전 저장본`, `corrected=스냅샷`)을 남긴다. 최신 이력처럼 스냅샷이 현재 저장본과 같으면 400 안내.
- 결과: 첫 정정 직후의 실제 저장값(하한 9000)이 복원되고(W-12), 요청 초안에 들어 있던 표시 파생 비율·표시 null이 저장본으로 역유입되지 않는다(W-11).

### 2.4 `EXT-R3-09` — 비율 계약 (정책 명시)

- 코드 확인: `gemini.ts` 프롬프트 `investmentRatio는 해당 투자금액이 전체 조달규모(fundingAmount)에서 차지하는 비율(%)`, 렌더러 `renderers/index.ts:229-243`은 `calculateRatio(investmentAmount, totalFundingAmount)`로 **항상 전체 조달규모 대비 비율을 재계산**해 `전체 조달규모의 X%`로 표시한다.
- 정책: **저장 `investmentRatio`는 기재 비율(원문·입력값)로 보존**하고 금액 변경 시 자동 재산출·삭제하지 않는다. 표시 비율은 렌더러가 `investmentAmount ÷ fundingAmount × 100`으로 파생한다. W-13에서 2.0B→2.3B 변경 후 정본·사본 `investmentRatio 100` 보존, 렌더러 출력 `전체 조달규모의 87.0%` 실측.

---

## 3. `W-01~16` 실측 결과 (R3-G pre → R4-B post)

동일 스크립트 `scripts/r4b_verify.mjs`, 실 PG18.7(55445)·실 HTTP(`dist/app.mjs`).

| ID | 시나리오 | pre (R3-G) | post (R4-B) |
|---|---|---:|---:|
| W-01 | 객체 배열 A/B 순서 교환 — 각 객체 숨겨진 원본값 소유자 보존 | **FAIL** (2회차에 9,000,000 교차 상속) | PASS |
| W-02 | A 삭제·C 추가(길이 동일) — 신규 C에 A 원본 상속 금지 | **FAIL** (C회차 lowest 9,000,000 상속) | PASS |
| W-03 | 배열 마지막 신규 행 추가 — 기존 정규화 원본 보존 | **FAIL** (1회차 9,000,000→null 소실) | PASS |
| W-04 | 배열 중간 행 삭제 — 남은 원소 원본 유지 | **FAIL** (1·3회차 9,000,000/700,000→null) | PASS |
| W-05 | 같은 이름·다른 물리 키 — 별도 대상자 유지 | **FAIL** (사본 ROW-1에 ROW-2 identityEvidence 혼합) | PASS |
| W-06 | 정본/사본 배열 순서 불일치 — 동일 신원별 적용 | **FAIL** (사본 2회차에 1회차 잔액 9.5M 적용) | PASS |
| W-07 | conversionPriceHistory 숨김 꼬리 보존(값 수정·추가) | **FAIL** (5→3·4구간 절단) | PASS |
| W-08 | 표시 기준선·저장 버전 불일치 — 무의도 변경 차단 | **FAIL** (200·타 경로 2.5B를 2.2B로 덮음) | PASS (409·DB 유지) |
| W-09 | 두 탭 동시 편집 — stale 계약 유지 | PASS | PASS |
| W-10 | 백그라운드 재조회와 편집 초안 충돌 — 시작 버전·기준선 고정 | PASS | PASS |
| W-11 | 비금액 정정 후 과거 이력 복원 — 실제 저장 스냅샷·파생 비율 역유입 0 | **FAIL** (파생 ratio 10 저장·afterStored 없음) | PASS |
| W-12 | 실제 값 변경 후 이전 이력 복원 — 표시 null 확정값 오인 금지 | **FAIL** (9000 대신 null 로 복원) | PASS |
| W-13 | 조달금 변경·대상자 금액 유지 — 비율 계약 | PASS (렌더 재계산 87.0% 확인) | PASS |
| W-14 | 검증 실패 — 정본·사본·이력·파생 변경 없음 | PASS | PASS |
| W-15 | (추가) 신원 미해결 객체 배열 — 명시적 400 | **FAIL** (200·위치 병합) | PASS |
| W-16 | (추가) power-map(disclosure) 키 있는 행 순서 교환 | PASS | PASS |
| **합계** | **16 케이스 · 81 단언** | **5/16 · 49/81** | **16/16 · 81/81** |

- `results/pre-fix-repro.json` · `results/post-fix-w.json`(=`results/r4b-post-fix/r4b-w.json`) · HTTP 로그·node/PostgreSQL 로그 동봉.
- W-14 스냅샷: 정본·사본 `extracted::text` 바이트 동일, 이력·이벤트·세력지도 엣지 수 동일.

---

## 4. 회귀 게이트

| 시험 | 결과 | 증거 |
|---|---:|---|
| `unit-admin` 전체 (`test/*.test.ts`, 실 PG) | **358/358 PASS** | `results/f1/unit-admin-postpatch/` |
| `r3b_verify` (V-01~08 · E-01~13) | **22/22 · 104/104** | `results/r3b-verify-postpatch/r3b-verify.json` |
| `r2b_verify` (EXT-R1-07·03 회귀) | **26/26 · 111/111** | `results/r2b-api-postpatch/r2b-api.json` |
| `F6` 3경로 | **51/51** (reports 17 · pm-disclosure 17 · pm-backfill 17) | `results/f6-postpatch/f6.json` |
| `F1` 7태그 | **76/76** — S1 9 · S2 11 · S3 14 · S4 15 · S5 9 · S5b 6 · S6 12 | `results/f1/f1-s*/` |
| Chromium 기존 r3b 관리자 종단 | **15/15**, 비루프백 8건 abort, console error 0 | `results/r3b-admin-browser/r3b-admin-browser.json` |
| Chromium 신규 r4b 관리자 종단 | **20/20**, 비루프백 8건 abort, console error 0 | `results/r4b-admin-browser/r4b-admin-browser.json` |
| 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` | 전부 **exit 0 (0B)** | `logs/tsc-*.log` |
| api build / admin build | exit 0 · 190파일 / 104파일 (스탬프 `20261229-0751 commit=a7b66f5`) | `logs/build-api-postfix.log`, `logs/build-admin-postfix.log` |

### 4.1 신규 Chromium r4b 종단 (실 admin 빌드 104파일 + 실 `dist/app.mjs` + 실 PG18.7)

- P0~P3: 하한 9000 저장 → 정정 #1(비금액, 9000 보존) → 정정 #2(하한 3000) → 이력 2건.
- W-11/W-12 UI: 이력 GET `afterStored.lowestAdjustmentPrice=9000`·`submittedDraft.lowestAdjustmentPrice=null`·basis `next-before-stored`; 카드 `변경 항목(실제 저장 결과 기준)` 표시.
- 「이 버전 복구」 클릭 → UI 요청 `restoreCorrectionId=첫 정정`·`extracted.lowestAdjustmentPrice=9000`·`previousVersion/previousExtracted.lowestAdjustmentPrice=3000` → **200**, DB 정본·사본 하한 **9000**(null 승격 0)·`siblingOnlyField` 유지·이력 3건(3건째 previous 3000·corrected 9000).
- W-10 UI: 편집기 초안(하한 null·2.0B) 고정 중 타 경로가 저장 원본을 2.5B로 변경 → focus/visibilitychange 재조회 후에도 초안·시작 버전 유지 → 저장 요청 `previousVersion.fundingAmount=2,000,000,000` → **409**, DB 2.5B 유지·이력 3건 유지, 안내 토스트 표시.
- 스크린샷 4장(`screenshots/`):
  - `d03-r4b-admin-01-history-restore-ready.png` (이력 카드·복구 버튼)
  - `d03-r4b-admin-02-after-snapshot-restore.png` (복원 후 3건 카드)
  - `d03-r4b-admin-03-editor-before-conflict.png` (편집 중 초안)
  - `d03-r4b-admin-04-conflict-409.png` (409 안내)

---

## 5. 변이 시험 — **7/7 KILLED · 전건 원복** (`results/mutations-r4b.json`)

| 변이 | 방어선 | 검출 | 판정 | 원복 |
|---|---|---|---:|---:|
| R4B-MUT-01 | 신원 기반 배열 병합 → 위치(index) 병합 회귀 | W-01·02·04·06 | **KILLED** | sha·빌드 일치 |
| R4B-MUT-02 | W-07 conversionPriceHistory 숨김 꼬리 보존 비활성 | W-07 | **KILLED** | 일치 |
| R4B-MUT-03 | W-08 기준선·저장 버전 정합 검증 무력화 | W-08 | **KILLED** | 일치 |
| R4B-MUT-04 | 복원 스냅샷 대신 요청 초안으로 복원 | W-11·W-12 | **KILLED** | 일치 |
| R4B-MUT-05 | 이력 응답 afterStored를 요청 초안으로 혼동 | W-11·W-12 | **KILLED** | 일치 |
| R4B-MUT-06 | 신원 미해결 객체 배열 조용히 초안 대체 | W-15 | **KILLED** | 일치 |
| R4B-MUT-07 | 사본 recipientDetails 신원 병합 → 이름 사전 병합 회귀 | W-05 | **KILLED** | 일치 |

- 기준 상태(baseline) 16/16 PASS → 각 변이 적용·api 재빌드(`node build.mjs`)·W 실행 → 검출 → 원복·재빌드·소스 sha 일치. 최종 원복 트리에서 W 재실행 **16/16 PASS**(`results/post-fix-w-final-restored/r4b-w.json`). `allKilled:true · allRestored:true · sourceMatchesBaseline:true`.

---

## 6. 경계·동결·정리 (`results/boundary-check.json`)

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일, 쓰기·커밋·푸시·PR 0.
- **허용 영역**: 4파일 모두 `routes/admin/*`·`dart-admin/*`. `parse/*` 0건, `EXT-R1-06` 미혼합.
- **동결 증거**: `d03-p2r3-audit-pack-20261229`·`d03-p2r3-b-admin-integrity-20261228`·`d03-p2r3-g-final-integrated-20261229`·`d03-p2r2-g-final-integrated-20261228` `sha256sum -c` **FAILED 0**(읽기만).
- **외부·운영**: 운영 DB 0 · 외부 수집 0 · 실 텔레그램 0 · AI 호출 0 · GitHub 쓰기 0. 모든 Node 실행 preload egress guard(비루프백 ENETUNREACH), Chromium 비루프백 8건 abort. 외부 통신은 PG18.7 공식 PGDG/Debian `.deb` 다운로드(SHA256 대조)뿐.
- **정리**: 임시 루트 `/workspace/.tmp/d03_r4b` 약 **911 MB** 삭제 완료(잔여 0) · PG18.7 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · 포트 **55445 FREE**.

---

## 7. 산출물 목록

```
/workspace/downloads/d03-p2r4-b-admin-array-w-20261229/
├── 00-R4B-REPORT.md                       (본 보고서)
├── r4b-from-r3g.patch                     (4파일, 54,715 B, 3af82ef0…)
├── screenshots/
│   ├── d03-r4b-admin-01-history-restore-ready.png
│   ├── d03-r4b-admin-02-after-snapshot-restore.png
│   ├── d03-r4b-admin-03-editor-before-conflict.png
│   └── d03-r4b-admin-04-conflict-409.png
├── results/
│   ├── pre-fix-repro.json                 (R3-G 기준선: 5/16·49/81, W-01~14 4/14)
│   ├── post-fix-w.json                    (R4-B: 16/16·81/81, W-01~14 14/14)
│   ├── mutations-r4b.json                 (7/7 KILLED·allRestored)
│   ├── boundary-check.json
│   ├── r4b-pre-fix/ · r4b-post-fix/ · post-fix-w-final-restored/ (r4b-w.json·http.jsonl·node.log·summary.json·postgres-server.log)
│   ├── mutations-r4b/ · mutations-r4b/cases/R4B-MUT-01…07/
│   ├── r3b-verify-postpatch/ · r2b-api-postpatch/ · f6-postpatch/
│   ├── f1/ (unit-admin-postpatch · f1-s1…s6, f1-s5b 각 json·summary·postgres-server.log)
│   ├── r3b-admin-browser/ · r4b-admin-browser/
├── logs/                                  (tsc×4 · build-api/admin · setup_pg · pg-init · 각 검증 실행 로그 · mutations-r4b-run.log)
├── scripts/                               (r4b_verify.mjs · r4b_admin_browser.mjs · run_r4b_mutations.py · r4b_run.py · r4b_pg.py · r4b_f1_pg.py · setup_pg.py · run_tsx_test.py · egress guards · f1/)
└── SHA256SUMS.txt                         (자기 제외 비순환, sha256sum -c OK)
```

---

## 8. 한계·잔여

1. **afterStored 체인 근거**: `afterStored`는 같은 접수번호 정정 이력의 **다음 행 `previous_extracted`**에서 얻는다(마지막 행만 현재 저장본). 정정 이력 밖 경로(재파싱 등)가 두 정정 사이에 저장본을 바꾸면 그 중간 상태는 스냅샷이 아니지만, 이력 행의 `previous_extracted`가 곧 다음 정정 직전의 실제 저장본이라는 사실은 변하지 않는다. `afterStoredBasis`로 근거를 표시한다. DB 컬럼 추가(스키마 변경)는 허용 영역 밖이라 하지 않았다.
2. **복원 스냅샷의 사본 동기화**: 사본은 `updatePowerMapExtraction(사본, 현재 저장본, 스냅샷)`으로 현재→스냅샷 차이를 적용한다(사본 고유 확장 필드 보존). 정본과 사본의 값도메인 게이트 차이(전환가능주식수 0→null 등)는 기존 계약대로 정본 저장 시 `enforceValueDomain`이 다시 적용된다.
3. **신원 규칙 없는 객체 배열**은 이제 편집 시 **400**으로 거부된다(예: `gateIssues`·`invariants`·`correctionItems`·미지의 신규 객체 배열). 이는 감사 권고("모호한 상속 대신 명시적 오류/제한적 보류")에 따른 의도된 계약이며, 대상 배열의 신원 규칙은 위 표에 등록된 것들이다. 실제 UI에서 이들 메타 배열을 편집하는 경로는 없다.
4. **레거시 키-없음 행 ↔ 키-있는 사본 호환**(F6-X 400 유지): 기준선 행에 `allocationRowKey`가 없고 저장 사본에만 있을 때 이름이 유일하게 일치하면 잇는다. 키가 기준선에 있는데 저장에 없으면 강한 키를 약한 이름으로 대체하지 않는다.
5. **`admin-reports-api` 기존 실패**(`deepEqual(correctedReport.extracted, correctedExtracted)` — 표시 정규화 `lowestAdjustmentPrice: null` 키)는 R3-G와 동일한 기존 비게이트 실패이며 DB54 51파일 전체는 이번 브리프 필수 게이트가 아니어서 재실행하지 않았다. 브리프 지정 회귀(unit-admin·r3b_verify·r2b_verify·F6·F1·Chromium·tsc)는 전부 PASS다.
6. **EXT-R3-09 정책**: 저장 `investmentRatio` 자동 재산출/삭제 금지·표시 재계산은 코드·프롬프트에서 확인한 계약으로 기록했다. 추후 "저장 비율도 재산출" 같은 업무 정책 변경이 결정되면 별도 승인 사항이다.
7. **운영 반영 없음**: 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았다. 채택·업로드는 완료 보고 후 별도 단계.
