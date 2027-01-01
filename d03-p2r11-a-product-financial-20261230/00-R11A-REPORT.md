# 🛡️ D-03 P2-R11-A — PRODUCT-FINANCIAL 교정 보고서 (`EXT-R10-08~13`)

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R11-A (단위: `PRODUCT-FINANCIAL`)
- 감사 원문: `/workspace/downloads/d03-v841-audit-reply-20261230.txt` (`c9ab5dc392ba1a8ba0506cb2d6633e6bb5b1d1a11c71e30562f3be034aeff1a3`) §9.3~9.4 · §10.4~10.5 · §11.3 · §12
- 기준선: R10-G 누적 패치 `/workspace/downloads/d03-p2r10-g-final-integrated-20261230/cumulative-r10-from-head.patch` (`f8427b1846bad0c7095b9c7bf6428235fe95e0ee0b86eee18ebc8118e9e43586`, candidate `6214bcf5…`) — 제품 HEAD `2d06f523` + 누적 R10 패치의 격리 트리에서 작업
- 격리 트리: `/workspace/.tmp/d03_r11a/dart` (완료 후 삭제) · 실 PostgreSQL **18.7** `127.0.0.1:55465` (role/db `r11a_test`, 45테이블) — 종료 시 **FREE**
- 산출물: 본 폴더 `/workspace/downloads/d03-p2r11-a-product-financial-20261230/` — `00-R11A-REPORT.md`, `r11a-from-r10g.patch`(10파일·157,009 B·`1da80fb9…`), `v2-v3-permission-mapping-16.json`(`fd96da18…`), `scripts/`, `results/`, `logs/`, `SHA256SUMS.txt`(전수 OK)

---

## 0. 결론 요약

| 감사 항목 | 심각도 | 교정 계약 | 교정 전 반례 | 교정 후 |
|---|---|---|---|---|
| **EXT-R10-13** | BLOCKER | 동결 16건 → `FROZEN-V2`(유지) / `LEGACY-V2` 4건 / `SEMANTIC-V3` 16건 3분류 + 1:1 대응표 | 매핑 시험 15/20(5 실패) | **20/20 PASS** · 매핑표 16건 전건 연결 · 동결 16건 이름·건수 동일 |
| **EXT-R10-08** | MAJOR | 포함배제 종류 번호 키를 `{신원,수량}` Map 으로 — 같은 번호의 다른 증권 신원·다른 수량은 덮어쓰지 않고 보류 | ZJ 1/9(8 실패) | **9/9 PASS** (ZJ-01~06 포함) |
| **EXT-R10-09** | MAJOR | 확정 합집합(40만) / 부분 범위 합계(30만×2) / 교집합 차감(20만) / 반복 근거 분리 + 역할 재합산 차단 | ZJ·R11-09 7/9 실패 | **9/9 PASS** · `roleReaggregationSafe=false` · 재합산 가드 거부 · 40만 전 경로 유지 |
| **EXT-R10-10** | MAJOR | 명시적 0원 포함 금액 근거 집합 vs 양수 기여 집합 분리 · 0원 vs 양수 CONFLICT · null/HELD 구분 | OW 0/10 · HTTP OW-H01 200(충돌 누락) | **10/10 PASS** · HTTP OW-H01 400 CONFLICT · OW-H04 HELD 보존 |
| **EXT-R10-11** | MAJOR | `conservativeLowerBound`(보수 하한) vs `possibleTotalMin`(실현 가능 최소 합계) 분리 · `totalInvestmentAmountKind` 표지 | HTTP R11-11H `possibleTotalMin` 70억 | **90억**(하한 70억·최대 180억) · R10B-01/07 회귀 유지 |
| **EXT-R10-12** | MAJOR | 공시 출처 결박(v3)과 개별 정정 이력 행 id 결박(`originCorrectionId`) 분리 · 동일 공시 행 간 스냅샷 교환 거부 | HB 0/7 · HTTP HB-R1~R3 실패 | **7/7 PASS** · HTTP HB-R1~R3 PASS(`ORIGIN_ROW_ID_MISMATCH` 409) |

**검증 총괄**: tsc 4종 rc 0(0B) · api 빌드 194파일 rc 0 · 신규 시험 **46/46**(ZJ 9 · OW 10 · HB 7 · 매핑 20) · 기존 필수 `ZF 18/18 · ZG 15/15 · ZH 18/18 · ZI 10/10 · ZE 18/18 · R10B 단위 10/10` · `d10b_verify 18/18(41/41)` · **골든63 `changedDocs 0 · changedFields 0`** · HTTP `r11a_verify` **9/9(19/19 checks)** · 신규 변이 **20/20 KILLED·SURVIVED 0·원복 20/20** · 동결 16건 전후 동일 · PG 55465 FREE · 임시 삭제.

---

## 1. 산출 패치·입력

- `r11a-from-r10g.patch` — **10파일**(소스 6 + 신규 시험 4), 157,009 B, sha256 `1da80fb9de8d1d505f8830085438938b897d2e50a981f0f8af18c53581f27bbd`.
  - 소스: `artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts`, `.../parse/table-event-attribution.ts`, `.../lib/correction-history-snapshot.ts`, `.../routes/admin/{shared,power-map,reports}.ts`
  - 신규 시험: `artifacts/api-server/test/d03-r11a-{finance-v3-zj,ownership-ow,history-binding-hb,v3-semantic-mapping}.test.mjs`
- 적용 검증: 깨끗한 r10g(`2649ee5` = HEAD + cumulative-r10, candidate `6214bcf5…`)에 `git apply --check`·`git apply` rc 0 → 10파일 sha256 전부 현재 작업 트리와 일치(`PATCH_APPLY_OK files=10`).
- DDL·SQL 스키마 변경 **0** · `/workspace/dart` 무변경(HEAD `2d06f523`, status `?? BLOCKED.md`, `?? reports/` 그대로) · `scripts/rollback_guard.mjs` 무변경 · `IAAS` 무접촉 · 동결 산출물 폴더 무수정 · 운영 DB/텔레그램/AI/GitHub/CI 0.

**경계 고지(투명)**: 브리프의 소유 파일 목록에는 `routes/admin/{shared,power-map}.ts` 만 적혀 있었으나, EXT-R10-12의 **개별 이력 행 id 결박**을 실제 관리자 정정 라우트(주 경로인 `reports` 포함)에 적용하기 위해 `routes/admin/reports.ts` 의 INSERT 2곳(EDIT·RESTORE)에 `returning(id)` 후 같은 트랜잭션 UPDATE 재씰 2훅만 추가했다. 형제 과제(R11-B `rollback_guard.mjs`, R11-C 게이트 스크립트)와 파일 겹침 없음. 이 수정이 없으면 실제 보고서 정정 쓰기가 `DISCLOSURE_SCOPE_ONLY`(공시 출처만)로 남아 EXT-R10-12의 행 간 교환 차단이 운영 경로에서 작동하지 않는다. 패치에 포함되어 있으며 되돌리려면 `reports.ts` 훅과 HTTP `HB-R1·HB-R2` 기대만 제외하면 된다.

---

## 2. 항목별 교정 내역

### 2.1 EXT-R10-13 (BLOCKER) — v2→v3 전환에 가려진 16건 업무 의미 복원

- **3분류 구현**
  - `FROZEN-V2`: 기존 4파일(`d03-r5c-history-restore`, `d03-r6c-history-trust`, `d03-r7c-history-attribution`, `d03-r8c-restore-attribution`)의 16건 실패는 **삭제·기대 교체 없이 그대로 동결**. 교정 전후 실패 이름 16/16 동일(r5c 4 · r6c 3 · r7c 5 · r8c 4).
  - `LEGACY-V2` (`LV2-01~04`): 과거 v2 봉투(출처 미결박)는 내용 스냅샷만 표시하고 자동 쓰기 복원은 `UNVERIFIED_LEGACY_V2`로 차단, 원천 분기·대상 분기 앞을 v2 게이트가 가리는 경계 자체를 시험으로 고정.
  - `SEMANTIC-V3` (`SV3-01~16`): 동결 16건이 보호하던 업무 의미를 현행 v3(공시 출처 `originReceiptNo/originDisclosureId` + 개별 행 id `originCorrectionId`)에서 검증. 각 시험은 차단 사유가 `UNVERIFIED_LEGACY_V2` 가 아니라 **원래 업무 분기**(`SOURCE_MISMATCH`·`RESTORE_TARGET_FOREIGN_SCOPE`·`RECEIPT_SCOPE_MISMATCH`·`ROW_IDENTITY_ABSENT`·`RESTORE_TARGET_OUT_OF_VIEW`·`RESTORE_TARGET_MISSING` 등)에 도달함을 단언한다.
- **대응표**: `v2-v3-permission-mapping-16.json` — 16건 각각 `oldTestFile/oldTestName/businessMeaning/v2FailureCause/semanticV3Test/ branchReached/legacyV2`.
- **분기 도달 입증**: SV3-03·04·05·07·10·13·14·16 등에서 `kind=direct/source_mismatch`, `issue=RESTORE_TARGET_FOREIGN_SCOPE`, `restorable=true/false` 등 업무 결과값을 직접 단언. SV3-06은 v3 형상 오류 코드(`UNEXPECTED_ENVELOPE_KEY`·`INVALID_ENVELOPE_SHAPE`·`UNSUPPORTED_ENVELOPE_VERSION`·`ENVELOPE_INTEGRITY_MISSING`)를 코드별 격리.
- **방어 제거 검출**: `MUT-R11A-13~17`(행 id 대조 제거·인코딩 결박 무력화·형상 검사 제거·스코프 표시 무력화·출처 필수 검사 제거) 전건 `KILLED` + `MUT-R11A-18~20`(라우트 재씰 제거) 전건 `KILLED`.
- 결과: 교정 전 매핑 시험 15/20 → 교정 후 **20/20 PASS**.

### 2.2 EXT-R10-08 — 포함배제 종류 번호 키와 전체 증권 신원

- **원인**: `deriveCompositeUnionTotal()` 이 `Map<number, number>` 로 종류 번호만 키로 쓰고 `byNumber.set(number, detail.value)` 로 덮어써, 같은 번호의 다른 세부 신원(`제2종 전환우선주` vs `제2종 상환우선주`)이 오면 먼저 값이 조용히 사라졌다.
- **교정**: `resolveCompositeUnionTotal()` 로 재구성 — `Map<number, {identity, value}>` 이고 같은 번호에 다른 신원 또는 다른 수량이 오면 `null`(보류), 같은 신원·같은 수량 반복만 1회 계산(`deriveCompositeUnionTotal` 은 그 total 래퍼로 유지). 종류 번호는 증권 신원의 부분 키일 뿐 동일 증권의 증거가 아님을 계약 주석으로 명시.
- **시험** `ZJ-01~06` (`test/d03-r11a-finance-v3-zj.test.mjs`): ZJ-01 같은 신원·같은 수량 반복=반복 근거 1회·40만 / ZJ-02 같은 신원·다른 수량=충돌 보류(직접 호출 포함) / ZJ-03 같은 번호·다른 신원(값 동일 포함)=`null` 보류 / ZJ-04 입력 순서 반전 불변 / ZJ-05 다른 사건 그룹 교집합 금지 / ZJ-06 정상 포함배제 40만 유지.
- 교정 전 ZJ 1/9 → 교정 후 **9/9**; 변이 `MUT-R11A-01·02` KILLED.

### 2.3 EXT-R10-09 — 확정 합집합과 부분 TOTAL 역할의 하류 재집계 차단

- **원인**: 합집합 확정 시 두 복합 라벨에 `TOTAL`, 교집합 세부에 `COMPONENT` 역할을 주어, 역할만 보고 재합산하면 60만(TOTAL 합)·20만(COMPONENT 합)·30만(TOTAL 하나)이 나올 수 있었다.
- **교정** (기존 ZI-02 의 `aggregationRole` 단언 호환 유지 — 의미는 별도 축으로 분리):
  - `FinancialFactAggregation.breakdown`: `resultKind`, `confirmedTotal`(확정 집계 결과), `contributions[]`(각 기여에 `kind`·`countsTowardConfirmedTotal`), `compositeUnion`(`confirmedUnionTotal`·`rangeSubtotals`·`intersectionDeduction{identities,values,sum}`·`detailComponents`), `roleReaggregationSafe=false`+안내.
  - 셀 주석 `aggregationContribution`: `PARTIAL_RANGE_SUBTOTAL`(부분 범위 합계 30만×2) · `INTERSECTION_DEDUCTION`(교집합 차감 20만) · `PARENT_TOTAL` · `COMPONENT` · `DIRECT_TOTAL` · `REPEATED_EVIDENCE` · `UNKNOWN` (타입: `parse/table-event-attribution.ts`).
  - 단일 통로 `reaggregateShareEvidenceByRole()`: 부분 범위 TOTAL·교집합 차감·상위 TOTAL 이 있으면 `{ok:false, reason:"COMPOSITE_UNION_REQUIRES_CONFIRMED_TOTAL" | "PARTIAL_TOTAL_REQUIRES_CONFIRMED_TOTAL"}` 로 재합산을 거부하고, 독립 구성요소만 있을 때만 합을 돌려준다.
- **시험**: `R11-09A`(5요소 분리·역할 합 60만/20만/30만 ≠ 확정 40만), `R11-09B`(재합산 거부·독립 구성요소 허용·보류 거부), `R11-09C`(추출 40만 → 저장 JSON 왕복 → v3 정정 스냅샷 왕복 → 재파싱 40만 → 종단 판독기 셀에서도 재합산 차단).
- 변이 `MUT-R11A-03~06` KILLED.

### 2.4 EXT-R10-10 — 동일 공동 소유 단위의 명시적 0원 vs 양수 충돌

- **원인**: `assessFinancialConsistency` 가 `positiveFiniteNumber`(>0)만 모으고 소유 단위 집계에서 `(amount ?? 0) <= 0 continue` 로 0원 행을 제외해 `0원 vs 70억` 충돌이 누락됐다.
- **교정** (`routes/admin/shared.ts`):
  - 행마다 `explicitAmount`(0 포함 유한수, null=미기재)와 `amountHeld`(`amountStatus` HELD/CONFLICT)를 분리 기록.
  - 소유 단위별 `explicitAmounts`(0 포함 근거 집합 — 충돌 판정) / `positiveAmounts`(합계 기여) / `zeroRows` / `missingRows` / `heldRows` 분리. 0원 vs 양수는 `amountConflict=true`·`ownershipEvidenceStatus=CONFLICT`·`ownershipAmbiguityCodes += "EXPLICIT_ZERO_VS_POSITIVE_CONFLICT"`, 0원끼리는 정상 0, null 은 0·충돌 어느 쪽도 아님, HELD 는 `"JOINT_UNIT_AMOUNT_HELD"` 로 UNVERIFIED 보존(조달 이내라도 경고).
  - 진단 `FinancialConsistencyAssessment.ownershipAmountSummary`(단위별 explicitAmounts·zeroAmountClaims·missingAmountRows·heldAmountRows·amountConflict·zeroPositiveConflict) 추가 — 경고 유무와 무관하게 계산.
- **시험** `OW-01~06` + HTTP `OW-H01~H05`: OW-01 CONFLICT·WITHIN·ambiguous code / OW-02 0원·0원 정상 / OW-03 null·70억 미기재 보존 / OW-04 HELD·70억 UNVERIFIED·HELD 코드 / OW-05 다른 그룹 독립 / OW-06 순서 반전 불변. HTTP OW-H01 교정 전 200(충돌 누락) → 교정 후 400 CONFLICT, OW-H04 교정 전 200(무경고) → 교정 후 저장 표지에 UNVERIFIED·`JOINT_UNIT_AMOUNT_HELD`.
- 변이 `MUT-R11A-07~10` KILLED.

### 2.5 EXT-R10-11 — 충돌 금액 존재 시 보수적 하한과 실현 가능한 최소 합계 구분

- **교정**:
  - `conservativeLowerBound`(수학적 보수 하한 = 충돌 단위 최소 주장 + 같은 금액 미확인 버킷 제외)와 `possibleTotalMin`(실현 가능한 업무 해석 중 최소 합계)을 분리. 충돌 단위의 주장값 선택 조합을 전수 비교(조합 수 ≤1024 → `feasibleMinStatus="EXACT"`, 초과 시 `"CONSERVATIVE_ONLY"` 로 보수 하한을 명확히 표기).
  - `possibleTotalMax` 유지(충돌 단위 최대 + 미확인 행 독립 최대). `totalInvestmentAmount` 는 기존 호환을 위해 보수 하한을 유지하되 `totalInvestmentAmountKind="UNCONFIRMED_CONSERVATIVE_LOWER_BOUND"` 표지 추가, 경고 `identity` 에도 새 필드 결박.
  - 감사 반례: 그룹 G `{70억, 90억}` + 미확인 `90억`(조달 200억) → `conservativeLowerBound 70억`, **`possibleTotalMin 90억`**, `possibleTotalMax 180억`, `EXACT`, `WITHIN`, 하한 비율 35%.
  - 회귀: `R10B-01` 60억~120억, `R10B-07` 130억~150억 그대로 PASS(HTTP d10b_verify 18/18·41/41).
- **시험**: `R11-11A~D`(단위) + HTTP `R11-11H`. 교정 전 HTTP `possibleTotalMin` 70억 → 교정 후 90억. 변이 `MUT-R11A-11·12` KILLED.

### 2.6 EXT-R10-12 — 공시 신원 결박과 개별 정정 이력 행 신원 범위 분리

- **계약 분리**: `attributionBinding` 의 `V3_ROW_BOUND` 는 역사적 이름으로 **공시 행(disclosure row) 출처 결박**을 뜻함을 명시하고, 개별 정정 이력 행 결박은 새 축 `eventRowBinding`(`EXACT_ROW_ID_BOUND` | `DISCLOSURE_SCOPE_ONLY` | `NOT_APPLICABLE`)과 `originCorrectionId` 로 표시.
- **v3 봉투 확장**(DDL 없음): 선택 키 `originCorrectionId`(양의 안전 정수)를 v3 씰 대상에 포함(없으면 종전 v3 와 같은 씰·호환 → `DISCLOSURE_SCOPE_ONLY`). 있으면 조회·복원에서 이력 행 `id` 와 대조해 불일치 시 `ORIGIN_ROW_ID_MISMATCH` 로 은닉·409 거부. 형상 오류(0·음수·문자열·소수·안전정수 밖)는 `INVALID_ENVELOPE_SHAPE`, 변조는 `ENVELOPE_INTEGRITY_MISMATCH`.
- **라우트**(reports·power-map): INSERT `returning({id})` 직후 같은 트랜잭션에서 `originCorrectionId=새 행 id` 로 재씰 UPDATE. 신규 쓰기 전부 `EXACT_ROW_ID_BOUND`.
- **시험** `HB-01~06 + HB-S1`: HB-01 동일 공시 다른 EDIT 행 교환 / HB-02 다른 RESTORE 행 교환 / HB-03 다른 사유·시각 행 + 종전 v3 스코프 분리 / HB-04 과거 스냅샷 신규 행 연결 / HB-05 같은 내용 두 번 정정(거짓 양성 0, 씰 다름) / HB-06 동일 접수번호 disclosure·backfill 독립 처리·교환 검출 / HB-S1 씰·형상·인코딩 거부·v3 이전 호환·v2 키 위반. HTTP `HB-R1~R3`(라우트 EDIT/RESTORE/backfill 행 id 결박, 교환 후 `ORIGIN_ROW_ID_MISMATCH` 409·무변경).
- 변이 `MUT-R11A-13~20` KILLED.

---

## 3. 검증 결과 (실측)

### 3.1 교정 전 → 교정 후 시험
| 시험 파일 | 교정 전(r10g baseline) | 교정 후(r11a) |
|---|---:|---:|
| `d03-r11a-finance-v3-zj` (ZJ·R11-09) | 1/9 | **9/9** |
| `d03-r11a-ownership-ow` (OW·R11-11) | 0/10 | **10/10** |
| `d03-r11a-history-binding-hb` (HB) | 0/7 | **7/7** |
| `d03-r11a-v3-semantic-mapping` (LV2·SV3) | 15/20 | **20/20** |
| HTTP `r11a_verify` (HB-R1~3·OW-H01~05·R11-11H) | 3/9 (4/19 checks) | **9/9 (19/19 checks)** |

### 3.2 기존 회귀(0/0 요구)
| 시험 | 결과 |
|---|---|
| `d03-r7a-…-zf` | 18/18 |
| `d03-r8a-…-zg` | 15/15 |
| `d03-r9a-…-zh` | 18/18 |
| `d03-r10a-…-zi` | 10/10 |
| `d03-r6a-…-ze` | 18/18 |
| `d03-r10b-ownership-envelope` | 10/10 |
| **`d10b_verify` (실 PG+HTTP)** | **18/18 (41/41 checks)** |
| **골든63 구조화 해시 대조** | **63문서 · changedDocs 0 · changedFields 0** |
| 동결 4파일(r5c/r6c/r7c/r8c) | 7/11·11/14·3/8·7/11 — **실패 16건 이름 전후 동일(FROZEN-V2)** |

### 3.3 정적·빌드·변이·자원
- `tsc --build`(루트) rc 0 / 루트 `--noEmit` rc 0 / api `--noEmit` rc 0 / dart-admin `--noEmit` rc 0 — **전부 0B** (`results/tsc-summary.json`).
- api `node ./build.mjs` rc 0, dist 194파일.
- **신규 변이 20건** (`results/mutations-r11a.json`): KILLED **20/20** · SURVIVED 0 · ANCHOR_FAIL 0 · BUILD_FAIL 0 · 원복 sha 일치 20/20 · 원복 뒤 클린 재빌드 rc 0. (identity 6 · shared 6 · snapshot 5 · routes 3)
- PG 18.7(`55465`) 매 실행 `pg_ctl -m fast stop` rc 0 · 종료 후 포트 FREE·`postmaster.pid` 없음 · 격리 트리 `/workspace/.tmp/d03_r11a` 삭제 완료.

---

## 4. 한계·투명 고지

1. **소유 파일 목록 이탈 1건**: 위 §1 의 `routes/admin/reports.ts` 2훅(EXT-R10-12 행 id 재씰). 형제 과제와 겹침 없음, 패치·시험·고지 포함.
2. **기존 v3 봉투(originCorrectionId 없음)**: 소급 결박 불가 — `DISCLOSURE_SCOPE_ONLY` 로 명시하고 개별 행 결박을 주장하지 않는다. 신규 라우트 쓰기만 `EXACT_ROW_ID_BOUND`.
3. **라우트 쓰기 방식**: INSERT `returning(id)` 후 같은 트랜잭션 UPDATE 재씰(2문) — DDL 변경 없음. 트랜잭션 실패 시 롤백으로 반쪽 봉투 저장 없음.
4. **`possibleTotalMin` 계산**: 충돌 단위 선택 조합 수 ≤1024 전수 비교, 초과 시 `feasibleMinStatus="CONSERVATIVE_ONLY"` 로 보수 하한을 그대로 사용(감사 §10.5 의 "정확 최적화 미요구" 허용 범위). 합집합 전체 최적화·다른 단위 상호 배제 해석은 다루지 않는다.
5. **동결 16건**: 삭제·기대 교체 없이 남겨 둔 상태(브리프·감사 권고에 따른 FROZEN-V2). 전체 `node --test` 221파일 재실행은 이번 브리프 범위 밖이라 하지 않았고, 지정 회귀(§3.2)·신규 시험·HTTP 만 실행했다.
6. **응답 계약 추가 필드**: `breakdown`, `aggregationContribution`, `conservativeLowerBound`, `feasibleMinStatus`, `totalInvestmentAmountKind`, `ownershipAmountSummary`, `originCorrectionId`, `eventRowBinding` — 전부 **추가(additive)** 이며 기존 필드 의미·기존 시험 기대는 바꾸지 않았다.
7. **로컬 테스트 하네스**: OW 시험은 `routes/admin/shared.ts` 순수 함수를 esbuild 로 단일 번들해 직접 호출(DB 없음). 같은 동작을 실제 HTTP+PG(`r11a_verify` OW-H01~05)로도 실측했다.
8. **운영 반영 없음**: `/workspace/dart`·GitHub·CI·배포·운영 DB 무접촉.
