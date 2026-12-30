# 🛠️ D-03 P2-R9-B — power-map RESTORE 귀속 연결 · 관리자 금융 정합성 경계(EXT-R8-08 · EXT-R8-06 · EXT-R8-04 · EXT-R8-05) 교정 보고서

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R9-B
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r8-from-head.patch`(`4d9373b8…`, 99파일) = **R8-G 기준선** 을 격리 트리 `/workspace/.tmp/d03_r9b/dart`(태그 `r8g` `9a16da8`)에 전개하고, 외부 독립 기술감사 의견서 **v8.39**(`d03-v839-audit-reply-20261230.txt`)의 **EXT-R8-08(§13.3) · EXT-R8-06(§12)** 과, 이관 지시로 추가된 **EXT-R8-04(§10.2~10.4, BLOCKER) · EXT-R8-05(§11, MAJOR)** 를 일괄 교정했다.
- 교정 파일(고유 3파일): `artifacts/api-server/src/routes/admin/shared.ts` (+445/−121) · `artifacts/api-server/src/routes/admin/power-map.ts` (+56/−3) · `artifacts/api-server/test/d03-r8b-admin-financial-scope.test.mjs` (R8B-03 기대값 갱신, +32/−4 — 이관 지시에 따른 갱신, 사유 §5.3). `parse/*` · `routes/admin/reports.ts` · `lib/correction-history-snapshot.ts` · `scripts/rollback_guard.mjs` 무수정. DDL·SQL 변경 0건. `/workspace/dart` 쓰기·커밋·푸시 0.
- 산출물: `/workspace/downloads/d03-p2r9-b-powermap-restore-20261230/` — `r9b-from-r8g.patch`(3파일, 63,282 B, `8a7922b7…`) · `00-R9B-REPORT.md` · `SHA256SUMS.txt`(자기 제외 비순환, 전건 OK) · `results/` · `logs/` · `scripts/`(신규 `r9b_verify.mjs`·`run_r9b_mutations.py`, 갱신 `r8b_verify.mjs` 사본)
- 격리 후보: commit `26b1f9b17a80618fe0dd92ca8a4a9d68acf08ce9` · tree `5eb5be6f64fdc4be57866ca222228efa71fa1541` (r8g `9a16da8`의 자식 1커밋, 변경 3파일)
- 샌드박스: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG/Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55459`**, role/db `r9b_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r9b`(완료 후 삭제·잔여 0·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 교정 항목 | **EXT-R8-08**(power-map 정상 RESTORE 연결·귀속/참조 검증·목록 범위 사실) · **EXT-R8-06**(분모 시점 검증 수준·name 대체 신원 명시·resolvedWarningIdentities 상한·안전 정수·revision 계보) · **EXT-R8-04**(BLOCKER, 소유 단위 근거 분리·가능 범위 보류) · **EXT-R8-05**(MAJOR, 강한 물리 행 키 우선) — 4건 전부 |
| 산출 패치 | **`r9b-from-r8g.patch`** — 3파일 · 63,282 B · `8a7922b73b3a33600ca48abc8726a561c7d3a7a44538ad4fa4529a733cc24d46` · 533 insertions / 128 deletions. 깨끗한 `r8g` archive에 `git apply --check` rc 0 → 적용 → `diff -rq` 소스 차이 0줄(빌드 산출물 dist·tsbuildinfo만 "Only in" 11줄) |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 exit 0 (0B)** · api `node ./build.mjs` exit 0 **194파일**(commit `9a16da8`, buildTime 2026-12-30T13:34:19+09:00) · admin `vite build` exit 0 **104파일** |
| 교정 전 반례 재현 | R8-G 기준선 dist 재빌드(`dart-pre`, `R9B_TREE` 지정)로 신규 `r9b_verify` 실행 → **1/15 (11/42)**. 감사 지적 그대로 재현: 정상 RESTORE power-map **409**(R8C-R08), 다른 그룹 60억+60억 **200**(EXT-R8-04), 같은 이름 키 있는 행 공동소유 오분류(EXT-R8-05), ack 복원 revision **3**(계보 역행), resolved **61건**(무한), 2^53 분모 **200** 통과 |
| 교정 후 신규 시험 | `r9b_verify` **15/15 PASS (42/42 검사, HTTP 85, egress 0)** — 교정 후·원복 뒤 클린 최종 빌드 재실행 모두 15/15 (`results/r9b-post/`, `results/r9b-final/`) |
| 저장소 시험 | `d03-r8b-admin-financial-scope.test.mjs` **9/9 PASS**(실 PG18.7, `results/repo-r8b/`; 전체 DB 미설정 실행에서는 종전과 동일 9 skip) |
| 기존 회귀 게이트 | **r8b_verify 18/18(65/65)** · **FC 16/16(65/65)** · **M05 5/5(12/12)** · **W+W2 33/33(172/172)** · **r6b 20/20(70/70)** · **r3b 22/22(104/104)** · **r2b 26/26(111/111)** · **F6 51/51(17/17/17)** · **F1 76/76(9·11·14·15·9·6·12)** · **unit-admin 358/358**(fail 0·skip 0·todo 0) · **Chromium r6b-browser 15/15**(blocked 8, 93.4s) · 추가 확인 H 14/14(113/113) · R6C 4/4(34/34) |
| 신규 변이 | **13/13 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 전건 원복(shared.ts `e2cca166…` · power-map.ts `d722c3e9…` 복원 sha 일치) · 원복 뒤 클린 빌드·`r9b_verify` 15/15 재확인 |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·`git status --porcelain`(`?? BLOCKED.md`, `?? reports/`) 작업 전후 동일 · PG 정지 · **55459 FREE** · `/workspace/.tmp/d03_r9b` 삭제 완료 |

---

## 1. 입력·기준선·경계

| 구분 | 값 |
|---|---|
| 감사 의견서 v8.39 | `/workspace/downloads/d03-v839-audit-reply-20261230.txt` (3,117줄) — §10.2~10.4(EXT-R8-04)·§11(EXT-R8-05)·§12(EXT-R8-06)·§13.3(EXT-R8-08) 정독 |
| 기준선 패치 | `cumulative-r8-from-head.patch` · `4d9373b8eabf624d94f8172ca7570d3281dbc666aef9875318ef1f5e19f6f3d4` (브리프 값 일치) |
| 기준선 전개 | `git archive HEAD`(1,440파일) → `p0` `7e66e1e` → r8g 패치 적용 → `r8g` `9a16da8` · 1,494파일 · HEAD 대비 변경 99파일. node_modules는 `/workspace/dart`에서 복사(502MB) |
| 수정 허용 | `routes/admin/shared.ts`, `routes/admin/power-map.ts`, 신규 시험 파일 + 이관 지시가 허용한 기존 R8B-03/05 단언 갱신 |
| 금지 준수 | `routes/admin/reports.ts` · `lib/correction-history-snapshot.ts` · `parse/*` · `scripts/rollback_guard.mjs` · `/workspace/dart` 무수정. DDL 0. 외부 통신은 PG18.7 공식 PGDG/Debian 패키지 인덱스·.deb 다운로드(SHA256 대조)뿐(egress guard 차단, 실제 외부 연결 0) |

---

## 2. 감사 지적 → 교정 매핑

### 2.1 EXT-R8-08 (MAJOR, §13.3) — power-map 정상 RESTORE 미연결

**지적**: R8-C가 `power-map.ts`를 무수정 경계로 두어, 정상 RESTORE 봉투 복원까지 `409 RESTORE_SNAPSHOT_UNVERIFIED`(attributionIssue null)로 차단(R8C-R08). reports와 오류 사유 표현도 비대칭.

**교정 (`power-map.ts`)**:

| 지점 | 이전 | 이후 |
|---|---|---|
| POST restore 대상 조회 | `disclosureId` 미선택 | `disclosureId` 선택 |
| 참조 대상 | 없음 | `decodeCorrectionHistoryRecord(restoreTargetRow)` → direct·RESTORE·`restoreOfCorrectionId` 있으면 참조 행 1건을 **범위 필터 없이** 직접 조회 |
| 권위 판정 호출 | `resolveCorrectionRestoreTarget(row, { expectedSource, hasLaterRow })` | `{ expectedSource, hasLaterRow, expectedReceiptNo: params.receiptNo, expectedDisclosureId: normalRows[0]?.id ?? null, scopeComplete: true, scopeRows: [참조행?, 대상행] }` — reports와 동일 |
| 거부 분류 | `{ kind:"restore_unverified", basis }`만 | `attributionIssue` 동봉, `isCorrectionRestoreAuthorized && attributionStatus==="verified"` 가드 추가 |
| 409 응답 | `code·afterStoredBasis·error`(일반 문구) | reports와 동일하게 `attributionIssue` 동봉 + 귀속 실패 전용 문구 |
| GET 이력 목록 | 행 `disclosureId` 미선택, `{ expectedSource }`만 | 행 `disclosureId` 선택 + `dart_disclosures`에서 공시 id 조회 → `expectedReceiptNo·expectedDisclosureId·scopeComplete: rows.length < 50` 전달(reports 목록과 대칭) |

**결과**: 정상 RESTORE(disclosure·backfill, EDIT 봉투 복원 포함) 200 통과 / 타 공시·타 접수번호 참조 `RESTORE_TARGET_FOREIGN_SCOPE` · 부재 `RESTORE_TARGET_MISSING` · 레거시 `RESTORE_TARGET_UNVERIFIED` · 원천 불일치 `RESTORE_SOURCE_ATTRIBUTION_MISMATCH` · 대상 공시 id 누락 `DISCLOSURE_IDENTITY_ABSENT` 모두 409 + 무변경.

### 2.2 EXT-R8-06 (MAJOR, §12) — 분모 시점·경고 신원·확인 표지 잔여 한계

| 절 | 지적 | 교정 (`shared.ts`) |
|---|---|---|
| §12.1 | 금액이 같다는 사실은 시점 입증이 아니다(NUMERICALLY_EQUIVALENT ≠ TIMEPOINT_VERIFIED). 금액 동치로 확인 효력을 승계하면 안 된다 | 복수 분모 후보의 금액이 같으면 `denominator.timepointVerification="NUMERICALLY_EQUIVALENT"`(단일 후보는 `SINGLE_SOURCE`)와 후보 목록을 보존. 경고 필드 `denominatorTimepointVerification`·`denominatorCandidates` + **경고 신원**(`denominatorTimepointVerification`, `denominatorCandidateTimepoints` 정렬 토큰)에 결박 → 후보 구성이 바뀌면(3후보 60억 → 결정 1후보 60억) 같은 금액이어도 새 신원으로 400(기존 확인 자동 승계 0). 동일 금액 대조군의 초과 비교(CONFLICT·133.3%)는 기존 계약 유지 |
| §12.2 | 표지 재사용 범위·resolvedWarningIdentities 무한 보존 | ① 이름 대체 신원 행에 `rowIdentityBasis:"NAME_FALLBACK"`·`identityNotice`(안내문) 명시, 신원 JSON에 `rowIdentityBasis`, 합계 신원 토큰의 이름-fallback 행에 선언 비율(`|dr:`) 추가로 같은 이름·금액 대상 충돌 축소 ② `resolvedWarningIdentities` 상한 **50**(정렬·중복 제거 뒤 앞 50건), 누락 건수 `resolvedWarningIdentitiesOmitted` 명시 ③ 합계·개별·선언비율 경고 신원에 `rowIdentityBasis` 결박 |
| §12.3 | `revision` 계보 역행(현재 rev8·스냅샷 rev2 → 복원 ack 시 rev3) | `revision = max(prevRevision, baselineRevision, carriedRevision) (+1: ack 또는 신원 변경)` — 현재 계보 하한 유지. 표지에 `revisionLineage{baselineRevision, carriedRevision, continuedFrom}` 보존. rev8·스냅샷 rev2 ack 복원 → **rev9** |
| §12.4 | 관리자 비교 합계 일반 덧셈·분모 값 상한 미검증 | `safeAmountSum`(원소·누적 합 모두 `Number.isSafeInteger`) 적용. 비안전·비정수 분모 → `INVALID_DENOMINATOR_AMOUNT`(`invalidReason:"unsafe_integer"`, 문구에 안전 정수 명시). 투자금액 합계 오버플로 → 신규 `UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT`(UNVERIFIED_SCOPE 보류, 확정 CONFLICT 미승격) |

### 2.3 EXT-R8-04 (BLOCKER, §10.2~10.4, 이관) — 서로 다른 공동 투자그룹의 동일 금액 축약

**지적**: 공동·그룹 금액 중복 제거 키가 `${ownershipClass}|${amount}`라 같은 금액의 **서로 다른 두 그룹**이 하나로 축약(반례: 그룹 A 60억·그룹 B 60억·조달 100억 → 60억만 비교). 행 순서에 따라 대표가 바뀌어 신원·구성 변동.

**교정 (`shared.ts` `assessFinancialConsistency`)**:

- 소유 단위(그룹) 근거 `ownershipRef` 도입: 명시 그룹 참조(`ownershipRef`·`groupId`·`groupKey`·`groupName` → `group:…`) 또는 원문 금액 셀(`sourceCellId` → `cell:…`, 행 또는 `amountCandidates`의 paired 후보에서 해석).
- 합산 계약(감사 §10.4 표 반영):

| 입력 | 처리 |
|---|---|
| 같은 소유 단위 근거 + 같은 금액 | **1회 집계** (예: 같은 `sourceCellId` 60억×2 → 60억) |
| 다른 소유 단위 근거 + 같은 금액 | **각각 독립 합산** (그룹 A 60억 + 그룹 B 60억 = 120억 → 400) |
| 근거 없는 같은 금액 | **가능 범위 보류** — 최소(1회)·최대(전건) → `totalInvestmentAmount`=하한, `possibleTotalMin/Max`, `ownershipEvidenceStatus:"UNVERIFIED"` |
| 같은 소유 단위 근거 + 다른 금액 | **충돌 보류** — `ownershipEvidenceStatus:"CONFLICT"`, 범위 [min,max] |
| 보류·충돌 금액 | 확정 CONFLICT로 승격하지 않고 `UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP`로 기록 |

- 범위 판정: `최소 합 ≥ 하한 … 최대 합 > 조달금액`일 때만 경고. `totalInvestmentAmount`는 보수적 하한(기존 단언·표시 호환), `derivedRatioPercent`는 하한 기준, 경고 detail에 가능 합계 범위 문구.
- 신원 결박: `ownershipEvidenceStatus`·`ownershipUnits`(ref/token 정렬)·`possibleTotalMin/Max`·composition(정렬) — **행 순서 반전에도 identity 동일** (R9B-14(d) 실측).

### 2.4 EXT-R8-05 (MAJOR, §11, 이관) — 강한 물리 행 신원보다 이름 대체 연결 우선

**지적**: 공동 소유 판정이 `groupRefs.has(key) || groupRefs.has(name)` OR라, 키 있는 다른 행(ROW-02, 이름만 같은 개인 금액)이 공동 소유로 분류되어 개인 초과 모순에서 빠짐.

**교정**: `amountCandidateOwnershipEvidence`로 후보를 `keyed`(물리 키)와 `unkeyedByName`(키 없는 후보만)으로 분리. **행에 `allocationRowKey`가 있으면 키 일치만**으로 공동 소유 후보를 판정(이름 OR 제거). 키 있는 후보의 이름은 다른 행으로 번지지 않는다(같은 이름의 키 있는 행이 있으면 키 없는 행의 이름 호환도 미적용). 키 없는 후보만, 같은 이름의 키 있는 행이 없고 근거가 유일할 때 제한적 이름 호환.

---

## 3. 교정 전 반례 재현 → 교정 후 (실 PG18.7 55459 · 실 HTTP)

`r9b_verify.mjs`(신규, 15케이스·42검사)를 ① R8-G 기준선 dist(`dart-pre`, r8g archive 재빌드 — `R9B_TREE` 환경으로 지정)와 ② R9-B 교정 dist에 각각 실행.

| 케이스 | 지적 | 교정 전(`r9b-pre`) | 교정 후(`r9b-post`/`r9b-final`) |
|---|---|---|---|
| R9B-01 | EXT-R8-08 정상 power-map RESTORE | **FAIL** — 409 `RESTORE_SNAPSHOT_UNVERIFIED`("추정 근거" 문구), 정본 미복원 | **PASS** — 200, 정본·사본 스냅샷 복원, 새 RESTORE 봉투, 목록 verified |
| R9B-02 | 타 공시 참조 | FAIL — attributionIssue 없음 | PASS — 409 `RESTORE_TARGET_FOREIGN_SCOPE`·무변경 |
| R9B-03 | 없는 대상 참조 | FAIL | PASS — 409 `RESTORE_TARGET_MISSING`·무변경 |
| R9B-04 | 레거시 대상 참조 | FAIL | PASS — 409 `RESTORE_TARGET_UNVERIFIED`·무변경 |
| R9B-05 | 원천 불일치 참조·backfill 정상 복원 | FAIL — 정상 backfill 복원도 409 | PASS — 409 `RESTORE_SOURCE_ATTRIBUTION_MISMATCH`·무변경, 원천 일치 backfill 복원 200 |
| R9B-06 | 대상 `disclosure_id` NULL | FAIL | PASS — 409 `DISCLOSURE_IDENTITY_ABSENT`·무변경 |
| R9B-07 | power-map 목록 범위 귀속·50건 밖·정확 조회 복원 | FAIL — 50건 밖 RESTORE 행이 afterStored 노출·restorable true, 타 공시 ID 행 verified | PASS — partial·`RESTORE_TARGET_OUT_OF_VIEW`·afterStored null·restorable false, 타 공시 ID 행 `DISCLOSURE_SCOPE_MISMATCH`, 정확 조회 복원 200 |
| R9B-08 | power-map EDIT 복원 회귀 | PASS(기존 동작) | PASS(유지) |
| R9B-09 | §12.1 동일 금액 3후보·후보 구성 변경 승계 | FAIL — 검증 수준 없음, 후보 구성 변경 후 200 자동 승계 | PASS — NUMERICALLY_EQUIVALENT·후보 3건·신원 토큰, 구성 변경 시 400 새 신원 |
| R9B-10 | §12.2 name 대체 신원 명시 | FAIL | PASS — `rowIdentityBasis=NAME_FALLBACK`·`identityNotice`·`|dr:` 토큰 / 키 행은 ROW_KEY |
| R9B-11 | §12.2 resolved 상한 | FAIL — 61건 보존 | PASS — 50건 + `resolvedWarningIdentitiesOmitted=11` |
| R9B-12 | §12.3 revision 계보 역행 | FAIL — rev **3** | PASS — rev **9**, `revisionLineage{8,2,8}` |
| R9B-13 | §12.4 안전 정수 | FAIL — 2^53 분모 200 통과, 1e16 합계는 확정 CONFLICT | PASS — `INVALID_DENOMINATOR_AMOUNT(detail 안전 정수)`, `UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT` |
| R9B-14 | EXT-R8-04 소유 단위 분리·범위·순서 | FAIL — (a) 다른 그룹 120억이 **200**(BLOCKER), (c) 근거 없는 60억×2 200, (e) 미검출 | PASS — (a) PROVEN 120억 400, (b) 같은 셀 1회 60억 200, (c) 범위 60~120억 UNVERIFIED 400, (d) 순서 반전 identity 동일, (e) CONFLICT 70~90억 |
| R9B-15 | EXT-R8-05 키 우선 | FAIL — 같은 이름 키 있는 ROW-02가 공동소유로 오분류(INDIVIDUAL 누락) | PASS — ROW-02 개인 초과 INDIVIDUAL 검출·OWNERSHIP_OVERLAP 없음, 키 있는 후보 이름 차단 |
| **합계** | | **1/15 (11/42)** | **15/15 (42/42)** × 2회(post·final) |

---

## 4. 회귀 게이트 (교정 후, 실 PG18.7 55459 / 실 HTTP)

| 시험 | 결과 | HTTP | egress | 증거 |
|---|---:|---:|---:|---|
| 신규 `r9b_verify` | **15/15 (42/42)** | 85 | 0 | `results/r9b-post/`, `results/r9b-final/` |
| `r8b_verify` (R8B-01~18, R8B-05 새 계약 갱신) | **18/18 (65/65)** | 81 | 0 | `results/r8b-final/`, `results/r8b/` |
| `r7b_fc_verify` (FC-01~16) | **16/16 (65/65)** | 60 | 0 | `results/fc-final/`, `results/fc/` |
| `r7b_m05_verify` (M05-01~05) | **5/5 (12/12)** | 11 | 0 | `results/m05/` |
| `r7b_verify_w` (W+W2 33) | **33/33 (172/172)** | 118 | 0 | `results/w/` |
| `r6b_verify` | **20/20 (70/70)** | 47 | 0 | `results/r6b/` |
| `r3b_verify` | **22/22 (104/104)** | 56 | 0 | `results/r3b/` |
| `r2b_verify` | **26/26 (111/111)** | 40 | 0 | `results/r2b/` |
| `F6` 3경로 | **51/51** (reports 17·pm-disclosure 17·pm-backfill 17) | 61 | 0 | `results/f6/` |
| `F1` 7태그 | **76/76** (S1 9·S2 11·S3 14·S4 15·S5 9·S5b 6·S6 12) | – | – | `results/f1/` |
| `unit-admin` (tsx 60파일) | **358/358** (fail 0·skip 0·todo 0) | – | – | `results/f1/unit-admin/` |
| Chromium 관리자 종단 `r6b_admin_consistency_browser` | **15/15** (blocked 8·93.4s) | – | 2 | `results/r6b-browser/` |
| 저장소 시험 `d03-r8b-admin-financial-scope.test.mjs` (실 PG) | **9/9** | – | – | `results/repo-r8b/` |
| 추가 확인 `r5c_h_verify` (H-01~14) | 14/14 (113/113) | 141 | 0 | `results/h/` |
| 추가 확인 `r6c_verify` (R6C-01~04) | 4/4 (34/34) | 39 | 0 | `results/r6c/` |

- 모든 PG 실행은 시작→리셋(45테이블)→실행→`pg_ctl -m fast stop` rc 0, `portFree:true`, `postmasterPidExists:false`.
- 교정 후 클린 최종 빌드(`buildTime 13:34:19`)로 `r9b-final`·`r8b-final`·`fc-final` 재실행 전건 PASS (§7 원복 뒤 재확인).

### 4.1 기대값 변경·초과(상위 계약 전환) 기록 — 투명 고지

1. **`r8b_verify.mjs` R8B-05 갱신** (작업 사본 `scripts/r8b_verify.mjs`만 수정, R8-G 원본 `downloads/d03-p2r8-g-final-integrated-20261230/scripts/r8b_verify.mjs` 무수정): EXT-R8-04(BLOCKER)가 "서로 다른 행 키·소유 단위 근거 없는 같은 금액 반복 60억×2 + 구성원 30억 → 중복 제거 90억 → 200"을 기대값으로 고정하고 있었다. 새 정합 계약에서는 **범위 보류(최소 90억~최대 150억·`UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP`·400)** 로 바뀌었으므로 해당 단언을 교체하고(같은 케이스 안에 "같은 원문 금액 셀(sourceCellId) 반복은 1회 집계 → 200" 대조 추가), 120억×2 케이스에 `possibleTotalMin/Max`·`ownershipEvidenceStatus` 단언 보강. 18/18 유지.
2. **저장소 시험 `d03-r8b-admin-financial-scope.test.mjs` R8B-03 갱신**: 이관 지시("기존 R8B-03/05 중 BLOCKER를 기대값으로 고정한 단언이 있다면 새 정합 계약으로 갱신하고 보고서에 변경 사유를 투명 기재")에 따라 같은 이유로 ② 블록 기대값(200)을 범위 보류 400으로 교체, 같은 소유 단위 셀 1회 집계 200 대조 블록 추가, 기존 3번째 블록에 `possibleTotalMin/Max` 단언 보강. 9/9 PASS.
3. **기존 `r8c_route_verify.mjs` R8C-R08은 이번 교정으로 의도적으로 뒤집힘**: 재실행 결과 **9/10**, 유일 실패 케이스는 R8C-R08이며 내용은 "power-map 복원이 409를 반환"이라는 구 기대값에 대해 실제 **200**(정본이 스냅샷으로 복원됨)이 나온 것 — EXT-R8-08이 요구한 정상 기능 차단 해소 그 자체다(`results/r8c-route-recheck/r8c-route.json`). 이 시험은 브리프 회귀 목록에 없으며, 신규 `r9b_verify` R9B-01/02~07이 새 계약을 실측한다. 원본 스크립트는 무수정(재실행만).

---

## 5. 변이 — 신규 방어선 13건 전수 (KILLED 확인·원복)

`scripts/run_r9b_mutations.py` — 앵커 유일성(count==1) 확인 → 교체 → api 재빌드 → `r9b_verify`(실 PG·HTTP) → 기대 케이스 FAIL 확인 → 원복 → 재빌드. 결과 `results/mutations-r9b.json`, 변이 정의 `results/mutations-r9b/*.src.patch`.

| ID | 무력화 대상 | 기대 FAIL | 실제 FAIL | 판정 |
|---|---|---|---|---:|
| R9B-MUT-01 | EXT-R8-08 power-map restore `scopeRows` 제거 | R9B-01/02 | 01,02,04,05,06,07 | KILLED |
| R9B-MUT-02 | EXT-R8-08 restore `expectedDisclosureId` 제거 | R9B-06 | 06 | KILLED |
| R9B-MUT-03 | EXT-R8-08 목록 `scopeComplete` 항상 true | R9B-07 | 07 | KILLED |
| R9B-MUT-13 | EXT-R8-08 목록 `expectedDisclosureId` null | R9B-07 | 07 | KILLED |
| R9B-MUT-12 | EXT-R8-08 409 응답 `attributionIssue` 제거 | R9B-02 | 02,03,04,05,06 | KILLED |
| R9B-MUT-04 | §12.1 `timepointVerification` 항상 SINGLE_SOURCE | R9B-09 | 09 | KILLED |
| R9B-MUT-05 | §12.2 `consistencyRowIdentityBasis` 항상 ROW_KEY | R9B-10 | 10 | KILLED |
| R9B-MUT-06 | §12.2 resolved 상한 무제한(100000) | R9B-11 | 11 | KILLED |
| R9B-MUT-07 | §12.3 revision 계보 하한 제거 | R9B-12 | 12 | KILLED |
| R9B-MUT-08 | §12.4 분모 안전 정수 검사 무력화 | R9B-13 | 13 | KILLED |
| R9B-MUT-09 | §12.4 합계 오버플로 검사 제거 | R9B-13 | 13 | KILLED |
| R9B-MUT-10 | EXT-R8-04 `ownershipRef` 분기 무력화 | R9B-14 | 14 | KILLED |
| R9B-MUT-11 | EXT-R8-05 키 있는 후보 이름 지도 등록+키 행 이름 fallback 허용 | R9B-15 | 15 | KILLED |
| **합계** | **13** | | | **13 KILLED · 0 SURVIVED · 0 ANCHOR_FAIL** |

- 원복: 변이마다 원본 백업 복원 후 sha256 일치 확인, 최종 `sourceSha == sourceShaAfter` — shared.ts `e2cca1669ba196c6e4ae6137d72ccee4a7d20d0d0868bc3ca6e31c960d957911` · power-map.ts `d722c3e93ac37590e2e22999831c2ffdbda561f66a8d158e4069e98de6ab2dd9`. 원복 뒤 클린 빌드 + `r9b_verify` 15/15.
- **투명 고지**: R9B-MUT-03은 초기 변이(`scopeComplete:false`)가 이 시나리오(목록 50건→`rows.length<50` 이미 false)에서 no-op으로 SURVIVED가 되어, 변이를 `scopeComplete:true`(절단을 전체집합으로 오인)로 교정하고 목록 `expectedDisclosureId` 누락 변이(R9B-MUT-13)를 추가해 13건 전수 KILLED로 마감했다. 초기 12건 실행에서 11 KILLED·1 SURVIVED(no-op 변이)였음을 공개한다.

---

## 6. 교정 상세 (파일별)

### 6.1 `routes/admin/power-map.ts` (+56/−3)
- import: `decodeCorrectionHistoryRecord`, `isCorrectionRestoreAuthorized` 추가.
- GET `/admin/power-map/disclosures/:receiptNo/extraction-corrections`: `disclosureId` 선택, `dart_disclosures`에서 id 조회, `describeExtractionCorrectionHistory(rows, { expectedSource, expectedReceiptNo, expectedDisclosureId, scopeComplete: rows.length < 50 })`.
- POST `.../extraction-corrections`: restore 대상 select에 `disclosureId` 추가, 참조 행 직접 조회, `scopeRows`, `expectedReceiptNo/expectedDisclosureId/scopeComplete:true`, 권위 가드, 409 응답 `attributionIssue`.

### 6.2 `routes/admin/shared.ts` (+445/−121)
- 타입: `FinancialConsistencyWarningCode`에 `UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT`; `FinancialConsistencyWarning`에 `denominatorTimepointVerification·possibleTotalMin/Max·ownershipEvidenceStatus·rowIdentityBasis·identityNotice`; `denominator`에 `timepointVerification·invalidReason`; 상단 계약 주석에 R9-B 절 추가.
- `safeAmountSum`, `resolveConsistencyDenominator`(안전 정수 검사·invalidReason·NUMERICALLY_EQUIVALENT).
- `isGroupOwnershipLabel`, `consistencyExplicitGroupRef`, `consistencySourceCellRef`, `amountCandidateOwnershipEvidence`(keyed/unkeyedByName 분리) — 기존 `amountCandidateGroupOwnershipRefs` 대체.
- `ConsistencyRowEvidence`에 `nameFallback·ownershipRef`; `consistencyRowToken`의 name-fallback 행 `|dr:`; `NAME_FALLBACK_IDENTITY_NOTICE`, `consistencyRowIdentityBasis`.
- `assessFinancialConsistency`: 행 분류(키 우선), ownershipRef 해석, 선언비율 경고 확장, `safePositiveTotal`, invalid 분모 문구(음수/안전 정수 분기), positive/zero 분기 전면 재작성(안전 정수 보류·개별 경고 확장·소유 단위 그룹핑·가능 범위 보류·신원 확장).
- `RESOLVED_WARNING_IDENTITIES_LIMIT=50`, `safePositiveRevision`, `buildServerFinancialConsistencyMarker`(상한·누락 건수·계보 하한·revisionLineage), `prepareCorrection` 호출부(baseline/carried revision 전달).

### 6.3 `test/d03-r8b-admin-financial-scope.test.mjs` (+32/−4)
- R8B-03(FD-06·FD-07)만 갱신(§4.1-2). 다른 8개 시험 무수정.

---

## 7. 산출물·정리

```text
downloads/d03-p2r9-b-powermap-restore-20261230/
  00-R9B-REPORT.md
  r9b-from-r8g.patch                (3파일, 63,282 B, 8a7922b7…)
  SHA256SUMS.txt                    (자기 제외 비순환, sha256sum -c 전원 OK)
  results/
    r9b-pre/ (교정 전 반증 1/15) · r9b-post/ · r9b-final/ (15/15)
    r8b/ · r8b-final/ · fc/ · fc-final/ · m05/ · w/ · r6b/ · r3b/ · r2b/ · f6/ · h/ · r6c/
    r6b-browser/ · repo-r8b/ · r8c-route-recheck/ · r8b-r9b-check/ (갱신 전 r8b 1건 실패 기록)
    mutations-r9b.json · mutations-r9b/ (MUT-01..13 src.patch)
    f1/ (f1-s1…s6·s5b·unit-admin)
  logs/ (tsc/build-api·build-admin·apply-check·r9b-diff-after-apply·gate-*·final-*·f1-*·unit-admin-run 등)
  scripts/ (r9b_verify.mjs · run_r9b_mutations.py · r8b_verify.mjs(갱신 사본) · r6b_run.py(R9B_PHASE·R9B_TREE 전달 패치) · r5g_pg.py 등 R8-G 스크립트 R9-B 경로/포트 치환본)
```

- **경계**: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일. 쓰기·커밋·푸시·PR 0, 운영 DB 0, 외부 수집 0, 실 텔레그램 발송 0, GitHub/CI/배포 0.
- **정리**: 모든 테스트 러너가 실행 종료 시 `pg_ctl -m fast stop` rc 0, `postmaster.pid` 없음, **55459 FREE** 확인. `/workspace/.tmp/d03_r9b` **삭제 완료**(잔여 0).

---

## 8. 한계·잔여 (투명 고지)

1. **TIMEPOINT_VERIFIED 미도입**: 저장 스키마·계약에 분모/분자 기준 시점을 선언하는 필드가 없어(DDL 0) 시점 "입증"을 주장할 근거가 없다. 따라서 상태는 `SINGLE_SOURCE`(후보 1개) / `NUMERICALLY_EQUIVALENT`(금액만 동일한 복수 후보 — 초과 비교만 동일, 시점 입증 아님) 두 가지만 사용하며 `TIMEPOINT_VERIFIED`는 표시하지 않는다.
2. **§12.2 "동일 업무 사건" 조건**: 경고 신원의 `factScope.eventRef`가 레코드의 `receiptNo`에서 오므로, 추출 JSON에 `receiptNo`가 없는 레코드에서는 사건 참조가 null이다. `reports.ts` 무수정 경계로 라우트 컨텍스트의 접수번호를 prepareCorrection에 새로 전달하지 못했다(기존 `factScope`·구성·소유 단위·시점 신원으로 범위를 결박).
3. **EXT-R8-04 근거 필드**: 소유 단위 근거는 추출 JSON 내 `sourceCellId`·`ownershipRef`·`groupId`·`groupKey`·`groupName`을 읽는다(DDL 0). 실제 파서 산출의 `GROUP_TOTAL` 행은 공개 상태 HELD·금액 null이라 합산 대상(positiveRows)이 아니므로, 이 교정의 주 적용 대상은 관리자 정정으로 `ownership` 표식+수치 금액이 들어온 행이다. `amountCandidates` 경유 그룹 후보는 paired HELD 행(금액 null)에만 붙을 수 있어 합산에는 직접 기여하지 않는다.
4. **EXT-R8-05 이름 호환 잔여**: 물리 키가 전혀 없는 레거시 행끼리는 이름 호환이 유지된다. 다만 같은 이름의 키 없는 행 2개는 병합 단계에서 `DUPLICATE_ARRAY_IDENTITY`로 이미 거부됨을 실측 확인했다(R9B-15 초기 설계 검증).
5. **감사 §13.5(중복 이력 ID 조회/복원 비대칭) 미교정**: `describeExtractionCorrectionHistory`가 `scopeRowsDuplicate`를 받지 않는 문제는 `lib/correction-history-snapshot.ts`(수정 금지 경계) 안에 있어 이번 라운드 범위 밖이다. power-map 목록은 `expectedReceiptNo/expectedDisclosureId/scopeComplete`를 넘기도록 맞췄다.
6. **재실행 범위**: 브리프 게이트 목록(r8b·FC·M05·W+W2·r6b·r3b·r2b·F6·F1·unit-admin·Chromium r6b)을 전부 실측했고 추가로 H·R6C·저장소 R8B 시험·r8c_route 재확인을 돌렸다. 전체 `node --test`(1,551건)·DB54 51파일 전체 배치·이력/identity Chromium 2종은 이번 라운드에서 재실행하지 않았다. HT/RB/롤백 가드 시험은 `lib/correction-history-snapshot.ts`·`scripts/rollback_guard.mjs` 무수정이라 재실행 목록에서 제외했다(무수정 파일 sha 동일).
7. **테스트 스크립트 수정 범위**: `scripts/r8b_verify.mjs` 사본(R8B-05 기대값)과 저장소 시험 `d03-r8b-admin-financial-scope.test.mjs`(R8B-03 기대값)만 이관 지시에 따라 갱신했다. `r8c_route_verify.mjs` 등 다른 기존 스크립트는 무수정(재실행만).
8. **교정 전 기준선 빌드**: `dart-pre`는 r8g archive에 node_modules를 심볼릭 링크해 재빌드한 기준선 dist다(`commit=unknown`, 빌드 스탬프 13:19:45). 소스·dist 파일 수(194)는 R8-G 산출물과 동일하다.
9. **운영 반영 없음**: 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았다. 패치 채택·게시·업로드는 완료 보고 후 별도 단계다.
