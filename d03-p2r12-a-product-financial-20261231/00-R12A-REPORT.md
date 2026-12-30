# D-03 P2-R12-A 제품·금융·이력 저장 트랙 보고서 — 문구·비율·UPDATE 0행

- **작업**: `D-03` P2-R12-A (`EXT-R11-01` · `EXT-R11-07` · `EXT-R11-02`, 외부 감사 v8.42 §7·§8·§10.2)
- **입력 기준선**: R11-G 통합 후보 (제품 HEAD `2d06f5234018261301610ca72474a69fda299223` + `cumulative-r11-from-head.patch`)
  - 격리 저장소 내 R11-G 기준 커밋: `d8571675770839e78dda725a1f59ce0810400418` · tree `b4f224026188c2db4aaf70607e3d35cd555d9269`
- **R12-A 후보**: 격리 커밋 `55291489602a797a46111bb7204c5fc1bd3a79c2` · tree **`caaea2b1ef4da0b17ca1b2464a812e73186bf761`**
- **패치**: `r12a-from-r11g.patch` — **4파일**(소스 수정 3 + 신규 시험 1) · 50,950 B · **`2bda69e46fd5e892d4fc2cc65c59adb812b9bd58bebdb812d1fd9f8bfd74228c`**
  - 깨끗한 R11-G tree(`b4f22402…`)에 `git apply --check` rc 0 → 적용 tree `caaea2b1…` = 후보 tree **일치**
- **파일 소유**: `artifacts/api-server/src/routes/admin/shared.ts`, `power-map.ts`, `reports.ts` — 타 트랙 겹침 0. 신규 시험 `artifacts/api-server/test/d03-r12a-amount-binding-zk.test.mjs`.
- **DDL·마이그레이션 변경**: **0건**
- **격리**: `/workspace/dart`·운영 DB·GitHub·IAAS 무접촉. 검증은 `/workspace/.tmp/d03_r12a/dart` 격리 트리 + 격리 PG 18.7(`127.0.0.1:55468`, 종료 후 FREE)에서만 수행.

---

## 1. 결과 요약

| 지적 | 심각도 | 교정 전 (pre-fix) | 교정 후 (post-fix) |
|---|---|---|---|
| **EXT-R11-01** | BLOCKER | `R11-11H`: 기계 `possibleTotalMin = 9,000,000,000`인데 `detail`·400 오류 문구는 `합산 투자금액 7,000,000,000`·`가능한 합계 범위: 최소 7,000,000,000 ~ 최대 18,000,000,000`으로 표시 | `detail`·저장 표지 경고·400 오류 문구·하류 조립 문구가 모두 **`실현 가능한 최소 합계 9,000,000,000원`**을 사용. `7,000,000,000원`은 **`보수적 하한`** 라벨로만 표시 |
| **EXT-R11-07** | MAJOR | `derivedRatioPercent = 35`(보수 하한 70억/200억)가 의미 표지 없이 확정 비율처럼 노출. 조달 80억 반례는 `POSSIBLE_EXCESS`(보수 하한 70억 기준) | `derivedRatioPercent = 35`는 **`derivedRatioPercentKind: "CONSERVATIVE_LOWER_BOUND_ESTIMATE"`**(하한 추정치)로 표지. **`feasibleMinRatioPercent = 45`**·**`possibleMaxRatioPercent = 90`** 분리. 조달 80억 → **`DEFINITE_EXCESS`**. CONSERVATIVE_ONLY(>1,024 조합)는 **`실현 가능한 최소 합계/비율 미확정`** 표기 및 `feasibleMinRatioPercent: null` |
| **EXT-R11-02** | BLOCKER 위험 | `if (insertedEdit)` 조건만 검사 → INSERT 0행·UPDATE 0행·다른 행 id·미결박 봉투·재읽기 소실에서도 **200 저장 성공**. 6가지 주입 반례 중 5가지가 200+변경 커밋 | 공통 경계 `bindInsertedCorrectionHistoryRowId()`가 INSERT 1행 유효 id · UPDATE returning 1행·같은 id · v3 씰의 id·접수번호·공시 id·원천·처리 유형·초안/저장 스냅샷 일치 · 재읽기 1행·재검증을 모두 확인. 하나라도 실패하면 예외 → **트랜잭션 전체 원복, 500**(EDIT·RESTORE·power-map 3경로 공통) |

**핵심 수치(실측)**

| 검증 | 결과 |
|---|---|
| 교정 전 반례 HTTP `r12a_verify` | **4/17 통과 · 13/17 실패** (37검사 중 7 통과) — `results/r12a-prefix/r12a-verify.json` |
| 교정 후 HTTP `r12a_verify` (실 PG18.7 55468) | **17/17 통과 · 37/37 검사** — `results/r12a-post/r12a-verify.json` |
| 기존 HTTP `r11a_verify` | **9/9 통과 · 19/19 검사** — `results/r12a-post-r11a/r11a-verify.json` |
| 기존 HTTP `d10b_verify` | **18/18 통과 · 41/41 검사** — `results/r12a-post-d10b/r10b-verify.json` |
| 신규 단위 `ZK`+`HB-U` | **19/19 통과** (`ZK-01~08` 8 · `HB-U01~11` 11) |
| 골든63 | 63문서 · **changedDocs 0 · changedFields 0** (R11-G 기준) |
| `tsc` 4종 | 루트 `--build` rc 0 · 루트 `--noEmit` rc 0 · api `--noEmit` rc 0 · admin `--noEmit` rc 0 |
| 신규 변이 `MUT-R12A-01~22` | **22/22 KILLED** · SURVIVED 0 · ANCHOR_FAIL 0 · BUILD_FAIL 0 · 원복 22/22 · 클린 재빌드 rc 0 (`results/mutations-r12a.json`) |
| PG 18.7 | 55468 종료·FREE, `postmaster.pid` 없음 |

---

## 2. 교정 전 반례 재현 (pre-fix)

교정 전 R11-G tree(`d857167`)에서 새 시험 `r12a_verify.mjs`(17케이스)를 그대로 실행해 13케이스가 실패함을 기록했습니다.

- **ZK-H01 (EXT-R11-01)**: 400 응답의 `detail`이 `소유권 범위 미확인: 합산 투자금액 7,000,000,000원 (소유 단위 근거에 따라 가능한 합계 범위: 최소 7,000,000,000원 ~ 최대 18,000,000,000원)이 조달금액 20,000,000,000원과 비교해 WITHIN 상태…` — 같은 응답의 `possibleTotalMin`은 `9,000,000,000`. `derivedRatioPercent=35` 외에 비율 의미 필드 없음.
- **ZK-H02 (EXT-R11-07 조달 80억 반례)**: `possibleTotalMin 9,000,000,000 > 조달금액 8,000,000,000`인데 `fundingComparison = "POSSIBLE_EXCESS"`(보수 하한 7,000,000,000 기준). 모든 선택 조합이 초과하는데도 확정 초과로 판정하지 않음.
- **ZK-H04 (선택 조합 1,025, CONSERVATIVE_ONLY)**: `detail`이 `가능한 합계 범위: 최소 100,000,000원 ~ 최대 102,500,000,000원`으로 하한을 실현 최소처럼 표시. `feasibleMinRatioPercent`/`feasibleMinRatioKind`/`derivedRatioPercentKind` 없음.
- **HB-X01 (EDIT INSERT 0행 주입)**: 200 저장 성공, 공시 `legacyNote` 변경, 이력 0행.
- **HB-X02 (EDIT UPDATE 0행 주입)**: 200 저장 성공, 공시 변경, 이력 1행이 `originCorrectionId` 없는 봉투로 저장.
- **HB-X04 (UPDATE가 다른 행 id 반환)**: 200 저장 성공, 이력 1행 존재.
- **HB-X05 (UPDATE가 행 id 결박을 잃은 봉투 저장)**: 200 저장 성공, 이력 1행 존재.
- **HB-X05B (재읽기 행 소실)**: 200 저장 성공, 공시 변경.
- **HB-X09 (RESTORE UPDATE 0행)**: 200 저장 성공, 공시가 첫 정정으로 되돌려짐, 이력 3행.
- **HB-X10 (RESTORE INSERT 0행)**: 200 저장 성공, 공시 변경, 이력 3행.
- **HB-X11 (power-map backfill UPDATE 0행)**: 200 저장 성공, 정본·사본 변경, 이력 1행.
- **HB-X12 (power-map backfill INSERT 0행)**: 200 저장 성공, 정본·사본 변경, 이력 0행.
- 정상 경로 3건(HB-X06 EDIT · HB-X07 RESTORE · HB-X08 power-map)과 SQL 예외(HB-X03)는 교정 전에도 통과(예외는 이미 롤백됐고 정상 경로는 유지돼야 함).

증거: `results/r12a-prefix/r12a-verify.json`(케이스별 실패 상세), `results/r12a-prefix/node.log`.

---

## 3. 교정 내용

### 3.1 EXT-R11-01 — 문구·기계 금액·하류 설명의 단일 실현 최소값 (`shared.ts`)

- `describeFinancialAmountRange()` 신설(shared.ts L2441): `보수적 하한` · `실현 가능한 최소 합계` · `가능한 최대 합계`를 기계 필드(`conservativeLowerBound`·`possibleTotalMin`·`possibleTotalMax`)와 같은 값으로 서술하는 단일 함수.
  - `feasibleMinStatus === "EXACT"`일 때만 `실현 가능한 최소 합계 <possibleTotalMin>원`을 출력.
  - `CONSERVATIVE_ONLY`이면 `실현 가능한 최소 합계 미확정(보수적 하한값만 제공)`을 출력하고 하한 숫자를 최소로 제시하지 않음.
- `UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP` · `TOTAL_INVESTMENT_EXCEEDS_FUNDING` 경고 `detail`을 모두 이 함수 출력으로 교체(shared.ts L3094~L3220). 기존 `합산 투자금액 <comparedMin>원 … (가능한 합계 범위: 최소 … ~ 최대 …)` 문구 제거.
- 400 `error` 본문은 `warning.detail`을 그대로 조립하므로(shared.ts L3829), 하류 오류 문구도 같은 실현 최소값을 사용.
- `acknowledgeFinancialConflict: true` 저장 시 `financialConsistency.warnings` 표지에도 같은 `detail`·필드가 보존됨을 HTTP ZK-H03으로 실측.
- **교정 후 ZK-H01 실제 문구**:
  `소유권 범위 미확인: 보수적 하한 7,000,000,000원 · 실현 가능한 최소 합계 9,000,000,000원 · 가능한 최대 합계 18,000,000,000원 — 비율: 보수적 하한 비율 35.0%(하한 추정치) · 실현 가능한 최소 비율 45.0% · 가능한 최대 비율 90.0%; 조달금액 20,000,000,000원 대비 WITHIN 상태이고, …`

### 3.2 EXT-R11-07 — 파생 비율 의미 분리·정합 (`shared.ts`)

- 기존 공개 계약은 유지하고(별도 의사결정 없이 의미를 바꾸지 않음) 의미 표지·별도 비율 필드를 추가:
  - `derivedRatioPercent`(기존 값 유지, 예: 35) + **`derivedRatioPercentKind: "CONSERVATIVE_LOWER_BOUND_ESTIMATE"`** — 확정 투자비율이 아니라 보수 하한 기준 **하한 추정치**.
  - **`feasibleMinRatioPercent`** — `possibleTotalMin`이 `EXACT` 실현 최소일 때만 숫자(예: 45), 아니면 `null`.
  - **`feasibleMinRatioKind`** — `EXACT_FEASIBLE_MIN` | `UNCONFIRMED_CONSERVATIVE_ONLY` | `NOT_CALCULATED_ZERO_DENOMINATOR`.
  - **`possibleMaxRatioPercent`** — `possibleTotalMax` 기준 비율(예: 90), 계산 불가 시 `null`.
- `describeFinancialRatioSemantics()` 신설(shared.ts L2465): `보수적 하한 비율 35.0%(하한 추정치) · 실현 가능한 최소 비율 45.0% · 가능한 최대 비율 90.0%` / 미확정 시 `실현 가능한 최소 비율 미확정` / 0원·미확인 분모 시 `0원·미확인 분모로 비율은 계산하지 않습니다`.
- `fundingComparison`을 실현 가능한 최소 기준으로 교정(shared.ts L3121~L3124): `effectiveMinimum = feasibleMinStatus === "EXACT" ? feasibleMin : comparedMin`. 조달 80억 반례(보수 하한 70억 · 실현 최소 90억)에서 `POSSIBLE_EXCESS` → **`DEFINITE_EXCESS`**.
- 새 의미 필드를 경고 `identity` payload에도 포함해 비율 의미가 바뀐 경고를 이전 확인 표지가 덮지 못하게 함.
- **비율 단독 소비 경로 조사**: 제품 소스(`artifacts/*/src`, 테스트·dist 제외) 전체 grep 결과 `derivedRatioPercent`를 읽는 소비자는 `routes/admin/shared.ts`(생성 지점)뿐이며 관리자 UI·별도 라우트에서 비율만 단독 노출하는 경로는 없음. 공개 응답은 경고 객체와 저장 표지(`financialConsistency.warnings`)를 함께 전달.

### 3.3 EXT-R11-02 — 이력 행 id 재결박 fail-closed (`shared.ts` · `reports.ts` · `power-map.ts`)

- 공통 경계 **`bindInsertedCorrectionHistoryRowId(exec, { insertedRows, envelopeInput })`** 신설(shared.ts L3613). 세 경로(reports EDIT L1053 · reports RESTORE L984 · power-map L4458)이 모두 이 함수를 `await`한다.
- 검사 순서(실패 시 각각 코드성 `Error`를 던져 `db.transaction` 전체 원복):
  1. INSERT `returning({id})` 결과가 정확히 1행이고 `id`가 양의 안전 정수 → 아니면 `CORRECTION_HISTORY_INSERT_FAILED`.
  2. 같은 트랜잭션에서 `UPDATE … SET corrected_extracted = v3 씰(originCorrectionId=id) … WHERE id=id RETURNING id, corrected_extracted` → 0행·복수행·다른 id면 `CORRECTION_HISTORY_BINDING_FAILED`.
  3. 반환 봉투를 `decodeCorrectionHistoryRecord`로 해독해 `kind="direct"`, `envelopeVersion=3`, `originCorrectionId=id`, `originReceiptNo`, `originDisclosureId`, `source`, `operation`, `restoreOfCorrectionId`, `submittedDraft`·`afterStored` 일치를 확인 → 불일치·손상 시 `CORRECTION_HISTORY_BINDING_UNVERIFIED`.
  4. 같은 트랜잭션에서 `SELECT id, corrected_extracted WHERE id=id LIMIT 1` 재읽기 → 0행·다른 id면 `CORRECTION_HISTORY_BINDING_REREAD_FAILED`, 봉투 재검증 실패 시 `CORRECTION_HISTORY_BINDING_UNVERIFIED`.
- 라우트에는 기존 `if (inserted…) { await tx.update… }` 무검사 분기를 제거하고 공통 함수 호출로 교체. 예외는 Express 5 오류 처리로 전파되어 500을 반환하며(성공 응답 없음), 트랜잭션은 롤백된다.
- 실패 주입 시험(격리 PG 시험 픽스처, 제품 DDL 아님): PG 트리거 `r12a_fault_gate` + `r12a_trg_*`로 INSERT RETURN NULL(0행) · UPDATE RETURN NULL(0행) · UPDATE RAISE EXCEPTION · UPDATE 다른 id 반환 · UPDATE 시 `originCorrectionId` 키 제거 · AFTER UPDATE 대상 행 삭제(재읽기 소실)를 주입. 제품 패치에는 이 픽스처가 포함되지 않음.

---

## 4. 시험·검증 상세

### 4.1 신규 단위 시험 `test/d03-r12a-amount-binding-zk.test.mjs` — 19/19

- **ZK-01**: R11-11H `detail`에 보수 하한 70억·실현 최소 합계 90억·최대 180억·비율 35.0%(하한 추정치)·45.0%·90.0% 표기, 구 오표기(`합산 투자금액 70,000,000,000원`) 부재.
- **ZK-02**: `derivedRatioPercent 35` + `CONSERVATIVE_LOWER_BOUND_ESTIMATE`, `feasibleMinRatioPercent 45`/`EXACT_FEASIBLE_MIN`, `possibleMaxRatioPercent 90`, 기존 `totalInvestmentAmount 70억`·`UNCONFIRMED_CONSERVATIVE_LOWER_BOUND` 유지.
- **ZK-03**: 조달 80억 반례 → `DEFINITE_EXCESS`, 비율 87.5/112.5/225.
- **ZK-04**: 1,025 선택 조합 → `CONSERVATIVE_ONLY`, `실현 가능한 최소 합계 미확정(보수적 하한값만 제공)`·`실현 가능한 최소 비율 미확정`, `feasibleMinRatioPercent null`·`UNCONFIRMED_CONSERVATIVE_ONLY`, 최대 비율 51.2.
- **ZK-05**: `TOTAL_INVESTMENT_EXCEEDS_FUNDING` 경로도 같은 서술기(실현 최소 120억·비율 120%) 사용.
- **ZK-06**: 행 순서 반전에도 신원·필드·문구 불변.
- **ZK-07**: 0원 분모 → 비율 미계산(`undefined`/`null`/`NOT_CALCULATED_ZERO_DENOMINATOR`), 사유 문구 포함.
- **ZK-08**: 순수 서술기 직접 검증(EXACT·CONSERVATIVE_ONLY·0원 분모).
- **HB-U01~U11**: INSERT 0행/누락/복수/비정상 id, UPDATE 0행/다른 id/동기·비동기 예외, 봉투 id 미결박, 접수번호·공시 id·원천·처리 유형·초안·저장 스냅샷 변조, 재읽기 0행/다른 id/변조/예외, 정상 경로의 UPDATE set 봉투·반환 검증.

### 4.2 HTTP 실측 `r12a_verify.mjs` (실 PG18.7 55468) — 17/17

| 케이스 | 내용 | 결과 |
|---|---|---|
| ZK-H01~H04 | R11-11H 문구·비율 정합 / 조달 80억 DEFINITE_EXCESS / 저장 표지 / CONSERVATIVE_ONLY 1,025 | PASS |
| HB-X01~X05B | EDIT: INSERT 0행 · UPDATE 0행 · UPDATE 예외 · 다른 id · 미결박 · 재읽기 소실 → 500 + 전체 원복 | PASS |
| HB-X06~X08 | 정상 EDIT · RESTORE · power-map backfill → 200 + v3 씰 행 id 결박 | PASS |
| HB-X09~X10 | RESTORE: UPDATE 0행 · INSERT 0행 → 500 + 공시·이력 원복 | PASS |
| HB-X11~X12 | power-map backfill: UPDATE 0행 · INSERT 0행 → 500 + 정본·사본·이력 원복 | PASS |

- 원복 판정은 실패 시도 전후의 `stateDigest`(정본 `extracted`·`extracted_updated_at`, 사본 `extracted`, 이력 전 행 `id·previous_extracted·corrected_extracted·reason·created_at`) 일치와 이력 행 수로 확인.
- 교정 후 `r12a_verify`는 `results/r12a-post/r12a-verify.json`, 교정 전은 `results/r12a-prefix/r12a-verify.json`.
- 기존 `r11a_verify` 9/9(19/19) · `d10b_verify` 18/18(41/41)를 같은 최종 빌드에서 재실행해 통과.

### 4.3 단위 회귀 (`results/designated-regressions.json`)

신규 ZK 19/19 포함 R11-G 지정 목록 27파일 전부를 실행해 R11-G 기준과 동일한 결과를 확인:
- 통과: ZK 19/19 · ZJ 9/9 · OW 10/10 · HB 7/7 · v2→v3 매핑 20/20 · ZI 10/10 · R10-B 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1(14단언 diff 0) · parse-golden 3/4(기존 불일치 88) · r5c 7/11 · r6c 11/14 · r7c 3/8 · r8c 7/11(기존 동결 v2 16건 — 교정 전후 동일).
- 참고: `d03-r8b-admin-financial-scope.test.mjs`는 DB 픽스처(127.0.0.1:5499)가 필요한 별도 시험이라 DB-free 지정 목록에서 제외(교정 후보 코드 변경과 무관한 `ECONNREFUSED` — 로그 `logs/test-d03-r8b-admin-financial-scope.log`는 패키지에 넣지 않음).

### 4.4 골든63 · tsc · 변이

- **골든63**: `results/golden63-r12a.json` vs R11-G `golden63-r11g.json` → docs 63/63, changedDocs 0, changedFields 0.
- **tsc 4종**: `logs/tsc-1-build.log`~`tsc-4-admin-noemit.log` 모두 0바이트·rc 0.
- **변이 22건(`MUT-R12A-01~22`)**: 단위 17건(ZK 11·HB-U 6) + HTTP 5건(라우트 3경로 되돌림·금액 서술기 되돌림·조달 80억 판정 되돌림). 전부 **KILLED**, 원복 sha 일치 22/22, 최종 클린 재빌드 rc 0. 상세 `results/mutations-r12a.json`, HTTP 변이 증거 `results/mut-MUT-R12A-18~22/`.

---

## 5. 패키지 구성·무결성

```
d03-p2r12-a-product-financial-20261231/
  00-R12A-REPORT.md
  r12a-from-r11g.patch
  SHA256SUMS.txt
  results/  (verification-summary.json, r12a-prefix, r12a-post, r12a-post-r11a, r12a-post-d10b,
             mutations-r12a.json, mut-MUT-R12A-18~22, golden63-r12a.json, golden63-compare.json,
             designated-regressions.json)
  scripts/  (r12a_verify.mjs, run_r12a_mutations.py, run_designated_r12a.py, golden63_*.mjs/py,
             setup_pg.py, r12a_pg.py, r12a_run.py, r1g_egress_guard.mjs, r11a_verify.mjs, d10b_verify.mjs,
             d03-r12a-amount-binding-zk.test.mjs)
  logs/     (build-post.log, tsc-1~4, unit-zk-final.tap, designated-run.out, mutations-r12a.out,
             initdb.log, setup-pg-report.json)
```

- `SHA256SUMS.txt`는 패키지 내 전 파일(자기 자신 제외)의 SHA-256 목록이며 `cd <패키지> && sha256sum -c SHA256SUMS.txt`로 검증합니다.
- 패치 파일 SHA-256: `2bda69e46fd5e892d4fc2cc65c59adb812b9bd58bebdb812d1fd9f8bfd74228c` (50,950 B).
- 변경 파일 3개의 최종 SHA-256은 `results/verification-summary.json` 및 `SHA256SUMS.txt` 참조.
- **정리**: 격리 PG 18.7(55468) 종료·FREE 확인 후 `/workspace/.tmp/d03_r12a` 임시 트리·PGDATA·다운로드 산출물 삭제 완료.

## 6. 남은 한계·비고

- `totalInvestmentAmount`(70억)·`conservativeLowerBound`(70억)는 기존 공개 계약대로 **보수적 수학 하한**을 유지하고 `UNCONFIRMED_CONSERVATIVE_LOWER_BOUND` 표지로 확정 금액 재사용을 금지합니다. 실현 최소·최대는 `possibleTotalMin`·`possibleTotalMax`, 비율은 새 의미 필드(`feasibleMinRatioPercent` 등)로 분리했습니다.
- `CONSERVATIVE_ONLY`(선택 조합 > 1,024)에서는 기존 계약대로 `possibleTotalMin`에 보수 하한값이 들어가며, `feasibleMinStatus: "CONSERVATIVE_ONLY"`·`feasibleMinRatioPercent: null`·`실현 가능한 최소 합계 미확정` 문구로 확정 최소가 아님을 표시합니다.
- 이번 교정은 격리 후보 패치이며 제품 저장소·운영 DB·GitHub 게시·IAAS는 수행하지 않았습니다. `approval_issued: false`(외부 감사·사용자 승인 전).
