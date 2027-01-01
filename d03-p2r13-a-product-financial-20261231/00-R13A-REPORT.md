# D-03 P2-R13-A 제품·금융·이력 트랙 보고서 — 물리 출처 대조 · 실현 가능한 최소 합계 반례

- **작업**: `D-03` P2-R13-A (`EXT-R12-03` · `EXT-R12-07`, 외부 감사 v8.43 §8·§9.4·§23 우선순위 2)
- **감사 입력**: `/workspace/downloads/d03-v843-audit-reply-20261231.txt` — 3,258줄 · sha256 `d418ab1f17f1fcc690c11d03510471d088824c27f0a49c0f3461c87ae346a090`
- **입력 기준선**: R12-G 통합 후보 — 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`)에 `cumulative-r12-from-head.patch`(107파일 · 2,340,665 B · `29c75c033a26a59ca244650b34db14c7b99eec42b0663e3627bfb08e34d98d02`) 적용
  - 격리 R12-G 커밋 `1ee7d33a643d887301bfa6d038eaf748ae9e6786` · tree **`caaea2b1ef4da0b17ca1b2464a812e73186bf761`**(R12-G 후보 tree와 일치) · 추적파일 1,502
- **R13-A 후보**: 격리 커밋 `9bf4ba54f8bb8e126df3a30ea7038f25603ec77e` · tree **`56ebff8332fdf44d8ba112a1b6ccda9d5e851abd`**
- **패치**: `r13a-from-r12g.patch` — **3파일**(수정 2 + 신규 시험 1) · 54,606 B · **`7955fc39f3e55ed2e5aac7c5b727fb65937562609549c60967fc776c07373602`**
  - 깨끗한 R12-G tree에 `git apply --check` rc 0 → 적용 tree `56ebff83…` = 후보 tree **일치**(`results/patch-verification.json`)
- **파일 소유**: `artifacts/api-server/src/routes/admin/shared.ts`, `artifacts/api-server/test/d03-r12a-amount-binding-zk.test.mjs`, `artifacts/api-server/test/d03-r13a-physical-origin-feasible-min.test.mjs` — 타 트랙 겹침 0
- **DDL·마이그레이션 변경**: **0건**
- **격리**: `/workspace/dart` 무변경(HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/`) · GitHub push 0 · IAAS 무접촉 · `scripts/rollback_guard.mjs`(`be0c70f3…`)·`gate_evaluator_r12.py`(`fce30c6a…`) 무수정. 검증은 `/workspace/.tmp/d03_r13a/dart` 격리 트리 + 격리 PG 18.7(`127.0.0.1:55471`, 종료 후 FREE)에서만 수행

---

## 1. 결과 요약

| 지적 | 심각도 | 교정 전 (pre-fix) | 교정 후 (post-fix) |
|---|---|---|---|
| **EXT-R12-03** | MAJOR | `bindInsertedCorrectionHistoryRowId()`의 UPDATE `RETURNING`·재읽기가 `{id, correctedExtracted}`만 읽어, 봉투 내부 출처와 입력값만 대조. 실제 DB 행의 `receipt_no`·`disclosure_id`가 변조돼도 **200 저장 성공**(PB-X01~X07 11건 중 7건 실패 · FIN 포함 11/14 실패) | `RETURNING`·재읽기 모두 `receiptNo`·`disclosureId`를 함께 읽어 **서버 결정 원천 = 실제 DB 행 물리 출처 컬럼 = 봉투 내부 출처** 3자 대조. 불일치·누락(null/undefined/타입 불일치) 시 `CORRECTION_HISTORY_BINDING_UNVERIFIED` 예외 → **트랜잭션 전체 원복, 500** (EDIT·RESTORE·power-map 3경로 공통) |
| **EXT-R12-07** | MAJOR 위험 | 실현 가능한 최소 합계(`feasibleMin`)가 "같은 금액이면 같은 소유 단위일 수 있다"는 금액 일치만으로 미확인 버킷을 선택 단위에 중복 귀속. 소유권 근거가 다른 단위를 지명하는 반례에서 최소를 과소 계산(90억 → 실제 160억/180억) | 미확인 공동 행의 충돌 근거가 지명하는 소유 단위 키(`possibleUnitKeys`: 강한 그룹 `group:*`·셀 `cell:*`)를 보존해, **선택/확정 단위가 지명한 행만 중복 가능**으로 계산. 지명되지 않은 단위와의 동일 금액 중복 귀속 차단, 근거가 다른 미확인 행끼리는 키 집합이 겹칠 때만 한 단위로 묶음(최소 클리크 피복). 근거 없는 행·약한 그룹 이름뿐인 행은 기존 70/90/180억 계약 유지 |

**핵심 수치(실측)**

| 검증 | 결과 |
|---|---|
| 교정 전 단위 `d03-r13a-physical-origin-feasible-min` | **10/22 통과 · 12/22 실패** (FIN-04a~d · PB-U02~U06B · PB-U08 · PB-U09) — `logs/test-r13a-prefix.log` |
| 교정 전 HTTP `r13a_verify` (실 PG18.7 55471) | **3/14 통과 · 11/14 실패** — `results/prefix-r13a/r13a-verify.json` |
| 교정 후 단위 `R13-A` 신규 시험 | **22/22 통과** (FIN 13 · PB 9) |
| 교정 후 단위 `R12-A ZK` (갱신 픽스처) | **19/19 통과** |
| 교정 후 HTTP `r13a_verify` | **14/14 통과 · 26/26 검사** (최초·클린 재빌드 뒤 최종 모두) |
| 교정 후 HTTP `r12a_verify` / `r11a_verify` / `d10b_verify` | **17/17 (37/37)** · **9/9 (19/19)** · **18/18 (41/41)** — 최초·최종 동일 |
| 지정 단위 회귀 27파일 | 380 PASS · 16 FAIL — 실패 16건은 R12-G 기준과 동일한 기존 의도적 v3 전환 실패(r5c 7/11 · r6c 11/14 · r7c 3/8 · r8c 7/11). **신규 실패 0** |
| 골든63 | 63문서 · **changedDocs 0 · changedFields 0** (R12-G `golden63-r12g.json` 기준) |
| `tsc` 4종 | 루트 `--build` rc 0 · 루트 `--noEmit` rc 0 · api `--noEmit` rc 0 · admin `--noEmit` rc 0 (전부 0B 로그) |
| api 빌드 | rc 0 · 194파일(최초·최종 클린 재빌드 포함) |
| 신규 변이 `MUT-R13A-01~16` | **16/16 KILLED** · SURVIVED 0 · ANCHOR_FAIL 0 · BUILD_FAIL 0 · 원복 16/16 · 클린 재빌드 rc 0 (`results/mutations-r13a.json`) |
| PG 18.7 | PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5), 45테이블, 55471 종료·FREE, `postmaster.pid` 없음 |

---

## 2. 교정 전 반례 재현 (pre-fix)

R12-G `shared.ts` 그대로(빌드는 prefix)에서 R13-A 신규 시험을 실행해 실패를 기록했다.

### 2.1 단위 (10/22 통과 · 12/22 실패)

- **실패(EXT-R12-03)**: PB-U02(UPDATE RETURNING receipt_no 불일치) · PB-U03(disclosure_id 불일치) · PB-U04(물리 출처 누락·null) · PB-U05(재읽기 receipt_no 불일치) · PB-U06(재읽기 disclosure_id 불일치) · PB-U06B(재읽기 물리 출처 누락) · PB-U08(RESTORE 경로 물리 변조) · PB-U09(power-map backfill disclosure_id 불일치) — 교정 전에는 물리 출처가 달라도 정상 반환.
- **실패(EXT-R12-07)**: FIN-04a · FIN-04b · FIN-04c · FIN-04d — 아래 §3.2의 반례에서 `possibleTotalMin`이 160억/180억이 아니라 **90억**으로 계산.
- 통과(대조군): FIN-01·02·03·04e·05·06·07·08 · PB-U01·U07 — 기존 계약(동일 그룹 중복 제거·다른 그룹 합산·약한 이름만/무근거 중복 가능·1,024 경계 등)은 교정 전에도 정상.

### 2.2 HTTP (실 PG18.7 55471, 3/14 통과 · 11/14 실패)

- 실패: PB-X01~X07(물리 출처 변조 7건이 500 원복이 아니라 200 저장·변조 커밋), FIN-H01·H02·H03(같은 금액 독립 단위 반례에서 `possibleTotalMin` 90억 → `fundingComparison`이 `POSSIBLE_EXCESS`로 오판).
- 통과(대조군): PB-X08 정상 3자 일치 · FIN-H04 기존 R11-11H 70/90/180억 · FIN-H05 동일 그룹 중복 제거.

---

## 3. 교정 내용

### 3.1 EXT-R12-03 — 이력 행 물리 출처(`receipt_no`·`disclosure_id`) 3자 대조 (`shared.ts`)

- `verifyCorrectionHistoryBinding(record, expected)`가 `record.receiptNo`·`record.disclosureId`를 함께 받아, 서버가 v3 봉투에 넣은 출처(`envelopeInput.originReceiptNo`·`originDisclosureId` — 실제로는 봉투 해독값과 이중 대조)와 **물리 컬럼 값**을 직접 비교한다.
  - `receiptNo`: 문자열을 `trim()` 후 비어 있지 않으면 그 값, 아니면 `null`(봉투 `originReceiptIdentity`와 동일 정규화). 누락·비문자열·불일치 → `CORRECTION_HISTORY_BINDING_UNVERIFIED`.
  - `disclosureId`: 기대값(양의 안전 정수 또는 `null`)과 **엄격 일치**(`record.disclosureId !== expectedDisclosureId`). `undefined`·`null`(기대 양수일 때)·타입 불일치 모두 거부.
- `bindInsertedCorrectionHistoryRowId()`의 UPDATE `.returning(...)`와 재읽기 `.select(...)`에 `receiptNo`·`disclosureId`를 추가해, **UPDATE 반환 객체**와 **같은 트랜잭션 재읽기 객체** 양쪽에서 검증한다.
- 실패 시 예외 → 호출자 트랜잭션 전체(공시·세력지도 사본·이력 저장) 원복 → Express 5 오류 처리로 500. 세 INSERT 경로(reports EDIT·RESTORE, power-map backfill)가 모두 같은 공통 함수를 호출하므로 3경로 공통 적용.
- 기존 `d03-r12a-amount-binding-zk.test.mjs` HB-U 시험의 가짜 tx 행 픽스처에 `receiptNo`·`disclosureId`를 추가했다(시험 19개·이름 유지). 신규 물리 출처 음성/양성 단위 시험 PB-U01~U09(9개)는 새 시험 파일에 둔다.

### 3.2 EXT-R12-07 — 실현 가능한 최소 합계의 근거 기반 중복 귀속 판정 (`shared.ts`)

- 상류 소유권 판정 결과에 **`possibleUnitKeys`**(충돌 근거가 지명하는 소유 단위 키 집합, 정렬·중복 제거)를 보존한다.
  - `resolveConsistencyOwnershipCandidate()`의 `CONFLICT` 반환: 행 자체·후보의 강한 그룹 참조 → `group:<ref>`, 셀 참조 → `cell:<ref>`.
  - `SAME_CELL_GROUP_CONFLICT`(같은 금액 셀을 서로 다른 강한 그룹이 주장)로 강등된 행: 그 셀의 강한 그룹 집합 → `group:<ref>` 목록.
  - 근거 없음(`ABSENT`/`OWNERSHIP_EVIDENCE_ABSENT`)·약한 그룹 이름뿐(`GROUP_NAME_ONLY`)·이름 연결 모호(`NAME_CONNECTION_AMBIGUOUS`)·확정(`UNIQUE`)은 `null`(제한 없음).
- 미확인 금액 버킷을 `{row, possibleUnitKeys}` 항목 단위로 보관하고, 충돌 선택 조합 전수 비교(≤1,024)에서 선택된 단위(확정 단위 + 충돌 선택값)마다 버킷 추가 단위 수를 계산한다.
  - 같은 금액의 선택 단위가 지명하는 행(`possibleUnitKeys` 포함) 또는 근거 없는 행(`null`)만 그 단위와 중복 가능 → 추가 0.
  - 근거가 다른 단위만 지명한 행은 선택 단위와 중복 불가 → 별도 단위로 금액 1회분 합산. 남은 행들은 키 집합이 겹칠 때만 한 단위로 묶는다(최소 클리크 피복, 탐색 예산 초과 시 보수적 하한 1).
- `conservativeLowerBound`(수학 하한) 의미·`possibleTotalMax`·기존 공개 필드/문구 계약은 변경하지 않았다.
- **반례 실측(교정 후)**

| 사례 | 입력 | 교정 전 `possibleTotalMin` | 교정 후 `possibleTotalMin` | `fundingComparison`(조달) |
|---|---|---:|---:|---|
| FIN-04a / FIN-H01 | G1{70억,90억} + 셀 C9를 G2·G3가 주장하는 90억×2 | 90억 | **160억** (최대 270억) | 조달 120억: POSSIBLE_EXCESS → **DEFINITE_EXCESS** |
| FIN-04b / FIN-H02 | 확정 G3=90억 + 셀 C9를 G2·G4가 주장하는 90억×2 | 90억 | **180억** (최대 270억) | DEFINITE_EXCESS |
| FIN-04c / FIN-H03 | 서로소 충돌 셀 C9{G2,G3}·C10{G4,G5} 90억×2씩 | 90억 | **180억** (최대 360억) | 조달 100억: DEFINITE_EXCESS |
| FIN-04d | C9{GX,GY}·C10{GX,GZ} 90억씩 + G1{70,90} — GX로 겹침 → 미확인은 1단위 | 90억 | **160억** (최대 450억) | DEFINITE_EXCESS |
| FIN-04e / FIN-05 / FIN-H04 | 약한 그룹 이름뿐 / 근거 없음 90억 + G1{70,90} | 90억 | **90억 (유지)** (최대 180억) | WITHIN |
| FIN-01 / FIN-H05 | 같은 그룹 90억×2(다른 셀) | 90억 | **90억 (유지)** | 조달 80억 DEFINITE_EXCESS |
| FIN-02 | 다른 그룹 G1 90억 · G2 90억 | 180억 | **180억 (유지)** | DEFINITE_EXCESS |
| FIN-03 | 같은 그룹·다른 물리 셀 90억×2 | 90억 | **90억 (유지)** | DEFINITE_EXCESS |
| FIN-06 | 충돌 단위 1개·선택 1,024(경계) | 1억 | **1억 · EXACT (유지)** | — |
| FIN-07 | 충돌 단위 11개×2 = 2,048(>1,024) | 770억 · CONSERVATIVE_ONLY | **770억 · CONSERVATIVE_ONLY (유지)** | — |
| FIN-08 | HELD·미기재 혼재(관측 70억+90억) | 160억 | **160억 (유지)** · JOINT_UNIT_AMOUNT_HELD | DEFINITE_EXCESS |

- 감사 권고 표(FIN-01~08) 대응: 위 표의 모든 사례를 단위 시험으로, FIN-04a/b/c·FIN-01·FIN-05를 HTTP `r13a_verify`로 실측했다. FIN-06·FIN-07 경계는 단위 시험(1024/2048)과 기존 ZK-04(1,025)로 고정했다.
- 감사 §23의 주의("정확하게 동작하는 70/90/180억원 계산을 다시 변경하지 말 것")는 근거 없는 행·약한 이름 행에 대해 그대로 유지(FIN-04e·FIN-05·FIN-H04)했고, 근거가 다른 단위를 배제하는 경우에만 최소를 상향했다.
- 감사 §23 우선순위 2-3(하류 소비자 확인): 제품 소스(`artifacts/*/src`, 테스트·dist 제외) 전체에서 `conservativeLowerBound`·`possibleTotalMin`·`totalInvestmentAmountKind`·`derivedRatioPercentKind`를 읽는 소비자는 `routes/admin/shared.ts` 생성 지점뿐이며, 관리자 UI·별도 라우트의 단독 소비 경로는 없다. 하류 표시는 `detail`·400 `error` 문구의 "보수적 하한 … · 실현 가능한 최소 합계 …" 라벨을 그대로 쓴다. (직전 R12-A 조사와 동일 결과)

---

## 4. 시험·검증 상세

### 4.1 신규 단위 시험 `test/d03-r13a-physical-origin-feasible-min.test.mjs` — 22/22

- **FIN-01~08 + FIN-04a~e (13)**: `assessFinancialConsistency` 실제 제품 함수를 esbuild 번들로 직접 호출. 위 §3.2 표의 계약을 수치·상태·비율·모호 사유 코드로 단언.
- **PB-U01~U09 (9)**: `bindInsertedCorrectionHistoryRowId` 실제 제품 함수를 가짜 tx로 호출 — 정상 반환, UPDATE RETURNING 물리 receipt_no/disclosure_id 불일치·누락·null·타입 불일치, 재읽기 불일치·누락, trim 정규화, RESTORE 경로, power-map(backfill) 경로. 물리 불일치 시 `select` 미실행(또는 재읽기 단계에서만 실행) 단언.

### 4.2 HTTP 실측 `r13a_verify.mjs` (실 PG18.7 55471) — 14/14 (26/26 검사)

격리 PG 전용 트리거 픽스처(`r13a_fault_gate`·`r13a_trg_insert/update/after_update`, 제품 DDL 아님)로 물리 출처 변조를 주입한다. 각 실패 사례는 `stateDigest`(정본 `extracted`·`extracted_updated_at`, 사본 `extracted`, 이력 전 행) 전후 일치로 전체 원복을 판정한다.

| 케이스 | 내용 | 결과 |
|---|---|---|
| PB-X01 | EDIT INSERT 물리 `receipt_no` 변조 | 500 · 원복 |
| PB-X02 | EDIT INSERT 물리 `disclosure_id` 변조(존재하는 다른 공시 id — FK 통과) | 500 · 원복 |
| PB-X03 | EDIT 재결박 UPDATE가 물리 `receipt_no` 변조 | 500 · 원복 |
| PB-X04 | EDIT 재결박 UPDATE가 물리 `disclosure_id` 변조 | 500 · 원복 |
| PB-X05 | 재결박 뒤 재읽기 시 물리 `receipt_no` 변조 | 500 · 원복 |
| PB-X05B | 재결박 뒤 재읽기 시 물리 `disclosure_id` 변조 | 500 · 원복 |
| PB-X06 | RESTORE INSERT 물리 `receipt_no` 변조 | 500 · 원복(이력 2행 유지) |
| PB-X07 | power-map(backfill) INSERT 물리 `disclosure_id` 변조 | 500 · 원복(정본·사본 유지) |
| PB-X08 | 정상 EDIT — 물리 행 `receipt_no`·`disclosure_id` = 공시 행 = 봉투 출처 3자 일치 | 200 |
| FIN-H01 | FIN-04a 반례 HTTP — 최소 160억 · 최대 270억 · DEFINITE_EXCESS · 비율 133.3% · detail·error 문구 실현 최소 160억 | 400 · PASS |
| FIN-H02 | FIN-04b 반례 HTTP — 최소 180억 | 400 · PASS |
| FIN-H03 | FIN-04c 반례 HTTP — 최소 180억 | 400 · PASS |
| FIN-H04 | 기존 R11-11H(근거 없음 90억) — 70/90/180억·WITHIN 유지 | 400 · PASS |
| FIN-H05 | 같은 그룹 90억×2 중복 제거 — 90억·DEFINITE_EXCESS(조달 80억) | 400 · PASS |

- 기존 HTTP 회귀(같은 최종 빌드): `r12a_verify` **17/17 (37/37)** · `r11a_verify` **9/9 (19/19)** · `d10b_verify` **18/18 (41/41)** — 최초(post)와 클린 재빌드 뒤 최종(final) 모두 동일.

### 4.3 지정 단위 회귀 27파일 (`results/designated-regressions.json`) — 380 PASS · 16 FAIL

- 신규 R13-A 22/22 · **R12-A ZK 19/19** · ZJ 9/9 · OW 10/10 · HB 7/7 · v2→v3 매핑 20/20 · ZI 10/10 · R10-B 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser 17/17 · dart-golden 1/1(14단언 diff 0).
- 실패 16건: r5c 7/11(4) · r6c 11/14(3) · r7c 3/8(5) · r8c 7/11(4) — R12-G 보고서 수치와 동일한 기존 의도적 v3 전환 실패이며 **신규 실패 0**.
- `parse-golden-corpus`(약 144초, parser 전용·parser 무변경)는 이번 지정 실행에서 제외했다.

### 4.4 골든63 · tsc · 빌드 · 변이

- **골든63**: `results/golden63-r13a.json` vs R12-G `golden63-r12g.json` → docs 63/63, changedDocs 0, changedFields 0.
- **tsc 4종**: rc `[0,0,0,0]`, 로그 4개 모두 0B (`results/tsc-summary.json`).
- **api 빌드**: rc 0 · 194파일(교정 전 prefix 빌드, 교정 후 빌드, 변이 후 클린 재빌드 포함).
- **신규 변이 16건 (`MUT-R13A-01~16`) — 16/16 KILLED** · 원복 16/16 sha 일치 · 클린 재빌드 rc 0 (`results/mutations-r13a.json`):

| 세트 | 등록 | KILLED | 내용 |
|---|---:|---:|---|
| 단위 (`01~13`) | 13 | **13** | 물리 receipt_no/disclosure_id 대조 제거, 누락 통과, RETURNING 투영 제거, UPDATE/재읽기 검증 생략, 버킷 금액일치 일괄 중복(교정 전 모델), 지명 단위 무시, 키 겹침 묶음 제거, 서로소 버킷 축약, SAME_CELL 지명 키 제거, 무근거 기존 계약 제거, 1,024 경계 축소 |
| HTTP (`14~16`, 재빌드) | 3 | **3** | 물리 출처 대조 제거(→PB-X01~07), 버킷 금액일치 일괄 중복(→FIN-H01~03), 재읽기 검증 생략(→PB-X05·X05B) |
| **합계** | **16** | **16** | SURVIVED 0 · ANCHOR_FAIL 0 · BUILD_FAIL 0 |

- 최초 분류에서 `MUT-R13A-04`(RETURNING 투영 제거)는 가짜 tx 단위 시험에서 SURVIVED(가짜 tx가 투영을 무시) → 실 PG RETURNING을 쓰는 HTTP 변이로 재분류해 KILLED 확인(PB-X08 정상 경로·PB-X01~04).

---

## 5. 패키지 구성·무결성

```text
downloads/d03-p2r13-a-product-financial-20261231/
  00-R13A-REPORT.md                     (본 보고서)
  r13a-from-r12g.patch                  (3파일, 54,606 B, 7955fc39…)
  results/
    verification-summary.json · patch-verification.json · boundary-check.json
    tsc-summary.json · golden63-r13a.json · golden63-compare.json
    designated-regressions.json · mutations-r13a.json
    prefix-r13a/ (교정 전 HTTP 3/14) · post-r13a/ · post-r12a/ · post-r11a/ · post-d10b/
    final-r13a/ · final-r12a/ · final-r11a/ · final-d10b/
    mut-MUT-R13A-04/ · mut-MUT-R13A-14/ · mut-MUT-R13A-15/ · mut-MUT-R13A-16/
  logs/     (tsc-1~4 · build-api{,-prefix,-post} · test-zk-r12a{,-final} · test-r13a{,-prefix,-final} ·
             golden63 · initdb · setup-report.json · run-final-* · 지정 단위 시험 로그 27종 · apply-check)
  scripts/  (r13a_verify.mjs · run_r13a_mutations.py · run_designated_r13a.py · golden63_hashes.mjs ·
             golden63_compare.py · setup_pg.py · r13a_pg.py · r13a_run.py · r12a_verify.mjs ·
             r11a_verify.mjs · d10b_verify.mjs · egress guard · timer unref · 시험 파일 2종 사본)
  SHA256SUMS.txt                        (자기 제외, `sha256sum -c` 전원 OK)
```

- 패치 SHA-256: `7955fc39f3e55ed2e5aac7c5b727fb65937562609549c60967fc776c07373602` (54,606 B)
- 변경 파일 최종 SHA-256 (`results/patch-verification.json`):
  - `artifacts/api-server/src/routes/admin/shared.ts` `cc870da53d942a78f3810cde9714a597b8d85b785cfe6b1c43f768e84552cbf3`
  - `artifacts/api-server/test/d03-r12a-amount-binding-zk.test.mjs` `c378f113936036aea2d6bc789877caf52799c35707362155bc541e5d8a7bdd69`
  - `artifacts/api-server/test/d03-r13a-physical-origin-feasible-min.test.mjs` `cf6ffbe19757aaf1879075b61f680aaf371e010dc99a8a9b49132e3d8c8a78d7`
- **정리**: 격리 PG 18.7(55471) 종료·FREE·`postmaster.pid` 없음 확인 후 `/workspace/.tmp/d03_r13a` 임시 트리·PGDATA 삭제 완료. `/workspace/dart` 작업 전후 무변경.

## 6. 남은 한계·비고

1. **EXT-R12-03 시험 픽스처**: 물리 출처 변조는 격리 PG 전용 트리거(`r13a_fault_gate`·`r13a_trg_*`)로 주입했으며 제품 패치·DDL에 포함되지 않는다.
2. **R12-A 시험 파일 갱신**: 강화된 물리 출처 계약에 맞춰 `d03-r12a-amount-binding-zk.test.mjs` HB-U 가짜 tx 행에 물리 출처 필드를 추가했다(시험 19개·이름·단언 구조 유지). R12-A 패키지 원본 파일과는 이 픽스처 차이만 있다.
3. **EXT-R12-07 모델 한계(명시)**: `possibleUnitKeys`가 `null`인 행(근거 없음·약한 그룹 이름뿐·이름 연결 모호)은 기존 모델대로 같은 금액의 선택 단위와 중복 귀속될 수 있다고 본다 — 근거가 없으므로 다른 단위임을 입증하지 못하기 때문이다(FIN-04e·FIN-05로 고정). 이는 "명시된 관측 근거 모델 내의 실현 가능한 최소"라는 `EXACT` 의미의 한계이며, 강한 그룹 참조·금액 셀 같은 근거가 다른 단위를 지명하는 경우의 과소 계산만 차단했다. `CONSERVATIVE_ONLY`(>1,024 조합) 경로는 종전과 같이 보수 하한값을 반환하고 실현 최소를 미확정으로 표시한다.
4. **`conservativeLowerBound`·`totalInvestmentAmount` 불변**: 수학적 보수 하한·기존 호환 필드는 변경하지 않았다. 최소 클리크 피복 탐색은 예산(400,000단계) 초과 시 보수적 하한 1을 반환해 최소를 과대 주장하지 않는다(현실 입력에서는 발생하지 않음).
5. **이번 교정은 격리 후보 패치**이며 제품 저장소·운영 DB·GitHub 게시·IAAS는 수행하지 않았다. `approval_issued: false`(외부 감사·사용자 승인 전).
