# D-03 P2-R12-B — 롤백 가드 R11-G v3 후보 호환·COMMIT 확정 예외 분류·상태 필드 계약 격리 보완 보고서

- 대상: `D-03 P2-R11` 최종 외부 감사 의견서 v8.42(`/workspace/downloads/d03-v842-audit-reply-20261230.txt`, Case ID `D03-P2R11-FINAL-AUDIT-001`) §13·§14·§15 — **`EXT-R11-03`(BLOCKER — 운영 전환 한정)·`EXT-R11-08`(MAJOR 위험)·`EXT-R11-09`(MAJOR)**
- 범위: **저장소 밖 별도 운영 도구 `scripts/rollback_guard.mjs` 1개 파일 전용** (`/workspace/dart`·운영 DB·GitHub·IAAS 무접촉, 제품 코드 무변경; 타 트랙 겹침 `0`)
- 기준선: `r11b-1` `/workspace/downloads/d03-p2r11-b-guard-public-durability-20261230/scripts/rollback_guard.mjs` sha256 `ae1c6ffada6f7a6ad20107b581f23d8ae17f86b5e0fc245d68142e8e0199666c` (1,884줄 · 109,855 B)
- 결과물: **`r12b-1` sha256 `be0c70f35abe55d985c4fc94c400b29b3a7acebae7b2fdaec4aeab34a45ced78`** (2,125줄 · 125,605 B)
- 패치: `r12b-from-r11b.patch` (620줄 · 38,039 B · sha256 `553c67f50e8e5753fc51bdb973a9a03b587706c362c35180098c382d7aeef033`) · `git apply --check` OK · 적용 결과 sha256 `be0c70f3…` (원본과 바이트 동일)
- 실행 환경: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`) **`127.0.0.1:55469`**, role/db `r12b_test`, 45테이블, Node **v22.14.0**
- **가드 회귀 기준 제품 트리 = 최종 R11-G v3 후보**: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 깨끗한 `git archive` + `cumulative-r11-from-head.patch` (`d10abc9be829d73d90511f51691c845804b7898f51597e91f2f0f7dcf138387e`, 106파일) → api 빌드 194 dist 파일. 스냅샷 모듈 `dist/lib/correction-history-snapshot.mjs` 는 `originCorrectionId` 포함 **v3 봉투 계약**. (R9-G v2 참조 트리 **미사용** — 이번 라운드의 모든 RB 시험은 R11-G v3 후보 트리에서 실행)
- 작업장: `/workspace/.tmp/d03_r12b` (완료 후 삭제) · 산출물: `/workspace/downloads/d03-p2r12-b-guard-v3-compat-20261231/`

---

## 1. 결론

| 항목 | 결과 |
|---|---|
| **EXT-R11-03** R11-G v3 후보 호환 | **R11-G v3 후보 트리 + 실 PG18.7(55469)에서 전체 RB 회귀 실행** — 신규 **RB-88~98 11검사**(v3 EDIT·RESTORE·backfill / 기존 v3 / v2·v3·레거시 혼합 / 미확인 봉투 / 행 ID·출처 불일치 / RESTORE 계보 이상) 전건 PASS, 기존 **RB-01~87 88검사**도 r12b-1·r11b-1 양쪽에서 전건 PASS |
| **EXT-R11-03 보완 발견** | R11-G v3 봉투의 `originCorrectionId`(개별 이력 행 id)·공시 출처·RESTORE 계보를 가드가 검증하지 않아, 동일 공시 다른 행에서 복사된 봉투·다른 공시 출처 봉투·대상 없는/타 공시 RESTORE 봉투를 `downgrade_to_draft` 로 신뢰하던 **신뢰 오판**을 `r11b-1` 에서 반례로 재현(RB-95~98) → `r12b-1` 에서 제품 모듈의 귀속 판정과 같은 기준으로 **`block_untrusted` fail-closed** 처리 |
| **EXT-R11-08** COMMIT 확정 후 예외 | ¬`r11b-1` 반례 재현: downgrade·restore 모두 COMMIT 응답 수신(확정) 뒤 결과 직렬화 예외 시 **`ROLLED_BACK`·`databaseChanged=false`·`dbChanged=0`** 으로 오분류(RB-99·RB-101) → `r12b-1` 은 트랜잭션 사실(`transactionFact`)을 추적해 **`COMMITTED`·`databaseChanged=true`·`dbChanged=N`·`operationalEvidenceComplete=false`·`legacyCodeStartAllowed=false`·`reconciliationRequired=true`·rc 6(`POST_COMMIT_PROCESSING_FAILED`)** 으로 보고. `COMMIT_ATTEMPTED/OUTCOME_UNKNOWN` 은 rc 5·`databaseChanged=null` 계약 유지(RB-103) |
| **EXT-R11-09** 상태 필드 계약 | ¬`r11b-1` 비변경·검증 실패·예외 28개 분기 중 25개에서 상태 키 누락 재현(RB-104~106 detail) → `r12b-1` 은 출력 래퍼 `applyStateContract` 로 **모든 결과에 10개 상태 키**(`databaseOperationSucceeded`·`dataCompatibleWithLegacyCode`·`operationalEvidenceComplete`·`operationalCutoverReady(false)`·`operationalCutoverComplete(false)`·`operationalCutoverPrerequisitesMet(false)`·`legacyCodeStartAllowed`·`databaseChanged`(3값)·`reconciliationRequired`·`commitOutcome`)를 보장, 3값 도메인·불변식 전 분기 충족 |
| 표적 시험 | **RB-88~106 19/19 PASS** (post `r12b-1`) · pre `r11b-1` 19/19(결함 재현·호환 대조 assertion) |
| 기존 회귀 | **RB-01~73 74/74**(17+18+21+18) · **RB-74~87 14/14** · **RB-88~106 19/19** = **107검사 전건 PASS** (`r12b-1`, R11-G v3 트리) · `r11b-1` 기준선에서도 RB-01~87 88/88 PASS |
| `IS TRUE` CHECK | **10/10** (`newAllMatch:true` · 기존 CHECK `oldAllMatch:false` 레거시 1건 불일치 유지 · `leftoverScratchTables:[]`) |
| 신규 변이 | **MUT-R12B-01~14 14/14 KILLED**, 실행 전후 원본 복원 sha 일치(`be0c70f3…`), survived `[]` |
| 경계 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`,`?? reports/` 무변경 · `IAAS` 무접촉 · PG `55469` 종료·FREE(`postmaster.pid` 없음) · 임시 작업장 삭제 · `operationalCutoverReady:false` 유지 |

**판정 요지**: 이번 라운드는 `EXT-R11-03` 의 "R9-G v2 참조 트리 대신 최종 R11-G v3 후보 트리에서 직접 실행" 요구를 충족했을 뿐 아니라, 그 실행 과정에서 R11-G v3 봉투 계약(`originCorrectionId`·출처 결박·RESTORE 계보)과 가드의 신뢰 판정 사이의 실제 간극(행 ID 불일치·출처 불일치·계보 이상 봉투를 direct 로 신뢰)을 반례로 확인하고 같은 제품 모듈 귀속 기준으로 차단하도록 닫았습니다. `EXT-R11-08` 은 COMMIT 확정을 후속 예외가 되돌리지 못하게 `transactionFact` 기반으로 재구성했고, `EXT-R11-09` 는 모든 종료 분기에 상태 계약을 일관되게 채웠습니다.

---

## 2. 교정 내역 (`r11b-1` → `r12b-1`)

### 2.1 `EXT-R11-03` — 최종 R11-G v3 후보 호환 입증 + v3 신뢰 판정

1. **기준선 전환(시험)**: `build_ref_trees.sh` 가 `HEAD 2d06f523` + `cumulative-r11-from-head.patch` 로 `dart-r11g` 트리를 빌드하고 기본 `dart` 링크로 사용. 회귀·표적 시험 전부 이 트리의 `dist/lib/correction-history-snapshot.mjs`(v3)와 194 dist 파일 트리에서 실행.
2. **가드 v3 신뢰 판정 추가**(`rollbackTrustIssue`·`classifyRowForRollback`·`planRollbackRows`·`summarizeRollbackPlans`):
   - 제품 모듈 `classifyCorrectionHistoryRowForRollback` 은 봉투 **형상·봉인**만 해독해 direct 를 반환하므로, v3 봉투에 대해 다음을 추가로 대조해 불일치 시 `block_untrusted` 로 전환한다(제품 `evaluateDirectAttribution` 의 귀속 기준과 동일한 issue 코드):
     - `ORIGIN_ROW_ID_MISMATCH` — 봉투 `originCorrectionId` 가 실제 행 `id` 와 다름(동일 공시 내 행 간 스냅샷 교환)
     - `ORIGIN_PROVENANCE_ABSENT` / `ORIGIN_PROVENANCE_MISMATCH` — `originReceiptNo`·`originDisclosureId` 가 행의 `receipt_no`·`disclosure_id` 와 다름
     - `RESTORE_TARGET_MISSING` — v3 RESTORE 의 `restoreOfCorrectionId` 대상 행 부재
     - `RESTORE_TARGET_FOREIGN_SCOPE` — 대상 행이 타 접수번호/공시
     - `RESTORE_TARGET_UNVERIFIED` — 대상 행이 비봉투(레거시 평문) 또는 비신뢰
     - `RESTORE_SOURCE_ATTRIBUTION_MISMATCH` — 대상 봉투 원천(source)과 RESTORE 원천 불일치
     - `ENVELOPE_DECODE_FAILED` / 기타 `decoded.issue`
   - `block_untrusted` 행은 `fallbackDraft`(plain object `submittedDraft` 존재 시)를 보존해 기존 `--allow-untrusted` 강제 경로 계약을 유지하되, 기본은 rc 3 차단·DB 무변경·백업 미생성. `summarizeRollbackPlans` 가 `blockedRowIds`·`rollbackSafeAfterDowngrade=false` 를 정확히 보고.
   - **v2 봉투(`envelopeVersion !== 3`)·레거시(비봉투)는 기존 계약 그대로** — RB-01~87 무영향.
3. **호환 매트릭스 시험 RB-88~98**: §3.2 참조.

### 2.2 `EXT-R11-08` — COMMIT 확정 이후 예상 외 예외의 상태 오분류 교정

- `transactionFact` 를 도입: `NOT_STARTED → IN_TRANSACTION → COMMIT_ATTEMPTED → COMMITTED_CONFIRMED | ROLLBACK_CONFIRMED | OUTCOME_UNKNOWN`.
- downgrade·restore-backup 공통:
  - `COMMIT` 응답 `command === "COMMIT"` 수신 → `COMMITTED_CONFIRMED`.
  - 바깥 `catch` 에서:
    - **`COMMITTED_CONFIRMED`**: `commitOutcome="COMMITTED"`, `commitResponseReceived=true`, `code="POST_COMMIT_PROCESSING_FAILED"`, `exitCodeMeaning="COMMITTED_POST_COMMIT_PROCESSING_FAILED"`, `postCommitFailure=true`, `databaseChanged=true`, `dbChanged=changedRowsCount`(downgrade=`updated`·restore=`restored`), `databaseOperationSucceeded=true`, `dataCompatibleWithLegacyCode=null`, `operationalEvidenceComplete=false`, `commitRecordDurable=false`, `legacyCodeStartAllowed=false`, `rollbackAllowed=false`, `reconciliationRequired=true`, `reconciliation`(별도 연결 재대조 시도 — 성공 시 `apparentState="COMMITTED"`), **rc 6**. `ROLLED_BACK`·`databaseChanged=false` 로 되돌리지 않는다.
    - **`COMMIT_ATTEMPTED`/`OUTCOME_UNKNOWN`**(응답 미확정): 기존 **rc 5 `COMMIT_OUTCOME_UNKNOWN`·`databaseChanged=null`·`reconciliationRequired=true`** 유지.
    - **`ROLLBACK_CONFIRMED` 또는 COMMIT 미시도**: 기존 `ROLLED_BACK` rc 1 유지(단 COMMIT 서버 거부 후 직렬화 실패도 ROLLED_BACK 로 일관).
- 시험 전용 주입 토큰 `ROLLBACK_GUARD_TEST_FAULT=post-commit-assemble-fail` 추가(COMMIT 확정 직후 후처리 예외). 실제 결과 직렬화 예외는 가드 무수정 preload(`r12b_postcommit_throw_preload.mjs`, `NODE_OPTIONS --import`)가 최종 결과 객체 `JSON.stringify` 에서 1회 예외를 주입해 재현(RB-99·RB-101).

### 2.3 `EXT-R11-09` — 비변경·예외 종료 분기 상태 필드 계약 일관화

- `STATE_CONTRACT_DEFAULTS` + `applyStateContract(payload)` 를 `out()` 직전에 적용해 **모든 출력**에 다음 키를 보장:
  `databaseOperationSucceeded(null)`·`dataCompatibleWithLegacyCode(null)`·`operationalEvidenceComplete(false)`·`operationalCutoverReady(false 강제)`·`operationalCutoverComplete(false 강제)`·`operationalCutoverPrerequisitesMet(false)`·`legacyCodeStartAllowed(false)`·`databaseChanged(null)`·`reconciliationRequired(false)`·`commitOutcome("NOT_STARTED")`.
- 3값 의미: `true`=확인 충족 · `false`=확인 불충족 · `null`=미확인/미판정. 각 분기에 의미에 맞는 값을 명시적으로 기록:
  - 진입·백업 검증 실패(12분기): `databaseOperationSucceeded:false`·`databaseChanged:false`·`dataCompatibleWithLegacyCode:null`·`reconciliationRequired:false`·`commitOutcome:"NOT_STARTED"`.
  - downgrade 비변경(봉투 0) 분기: `databaseOperationSucceeded:true`·`dataCompatibleWithLegacyCode:true`·`operationalEvidenceComplete:true`·`operationalCutoverPrerequisitesMet:false`(외부 재확인 미수행)·`legacyCodeStartAllowed:true`·`databaseChanged:false`·`commitOutcome:"NOT_STARTED"`.
  - 비신뢰 차단 분기: `databaseOperationSucceeded:false`·`dataCompatibleWithLegacyCode:(envelopeRows===0)`·`rollbackAllowed:false`·`commitOutcome:"NOT_STARTED"`.
  - ENV_IDENTITY_UNPROVEN·TARGET_IDENTITY_CHANGED·RESTORE_PRECONDITION_FAILED·PARTIAL_RESTORE_STATE·restore identity 불일치: `databaseOperationSucceeded:false`.
  - 예외·unknown 분기: `databaseOperationSucceeded:null`·`databaseChanged:null`·`reconciliationRequired:true`(unknown) / `false`(확정 롤백).
  - `unknown mode`: `commitOutcome:"NOT_STARTED"`·`databaseOperationSucceeded:false`·`databaseChanged:false`.
- 불변식(시험에서 검증): `operationalCutoverReady===false`·`operationalCutoverComplete===false` 전 분기, `legacyCodeStartAllowed===true ⇒ dataCompatibleWithLegacyCode===true && operationalEvidenceComplete===true`.

### 2.4 변경 규모

```
1 file changed (scripts/rollback_guard.mjs: 1,884 → 2,125 줄 · 109,855 → 125,605 B)
r12b-from-r11b.patch 620줄 · git apply --check OK · 적용 결과 sha256 be0c70f3… (원본과 바이트 동일)
새 시험 스크립트: r12b_rb_verify.mjs(RB-88~106) · r12b_postcommit_throw_preload.mjs · run_r12b_mutations.py
```

---

## 3. 시험 결과

### 3.1 기준선 확인 — R11-G v3 후보 트리 (RB-88)

- `TREE` 스냅샷 모듈: `originCorrectionId` 포함 v3 encode/decode 동작, origin 없는 encode 는 v2(기존 계약), origin만 있는 v3 는 `originCorrectionId:null`, R11-A 신규 시험 파일 3종 존재. R11-G 후보 트리(api dist 194파일)임을 확인.
- `rb-r12b-pre`/`rb-r12b-post` 결과 JSON의 `modulePath` 가 `/workspace/.tmp/d03_r12b/dart/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`(R11-G 후보 빌드)를 가리킨다.

### 3.2 EXT-R11-03 — v3 호환 매트릭스 (RB-89~98, post 11/11 PASS · pre 는 결함 재현 assertion 포함 11/11)

| ID | 입력·시나리오 | 교정 후(r12b-1) 실측 요지 |
|---|---|---|
| RB-89 | **R11 v3 EDIT**(`originCorrectionId`=행 id) | check rc2·direct 1·untrusted 0 → downgrade rc0 COMMITTED·dbChanged 1·백업 행 action `downgrade_to_draft`·operation EDIT·source disclosure·`originalCorrectedExtracted`=원 봉투 → DB 평문 `submittedDraft`(구버전 표시) → restore rc0·원 봉투 canonical 일치·제품 모듈 decode v3·`originCorrectionId=id`·describe `verified`·`EXACT_ROW_ID_BOUND`·`restorable=true` |
| RB-90 | **R11 v3 RESTORE**(신규 행 id 결박·`restoreOfCorrectionId`=EDIT 행) | check direct 2 → downgrade dbChanged 2·백업에 `operation=RESTORE`·`restoreOfCorrectionId`·계보 보존 → restore rc0 dbChanged 2·두 봉투 원본 일치·제품 모듈 `RESTORE` 계보 verified·`EXACT_ROW_ID_BOUND` |
| RB-91 | **R11 v3 backfill**(`source="backfill"`) | 백업 `source=backfill` 보존·구버전 평문 → 복원 뒤 원천·`originReceiptNo`/`originDisclosureId`/`originCorrectionId` 일치 |
| RB-92 | **v2·v3 혼합 집합**(레거시 평문 1 + v2 EDIT 1 + v3 EDIT/RESTORE/backfill 3) | check total 5·legacy 1·direct 4·untrusted 0 → downgrade dbChanged 4(레거시 무접촉)·백업 행 4건 id 일치·각 초안 표시 → restore dbChanged 4·버전 `[2,3,3,3]` 원본 완전 일치·legacy 불변 |
| RB-93 | **기존 v3**(R10-G: `originReceiptNo/originDisclosureId`만, `originCorrectionId` 없음) | direct 신뢰(차단 아님)·downgrade→restore 원본 일치·제품 모듈 귀속 `DISCLOSURE_SCOPE_ONLY` |
| RB-94 | **미확인 v3 봉투**(봉인 훼손 / 대체 초안 없는 합성 반례) | check untrusted 1·`rollbackSafeAfterDowngrade=false` → downgrade rc3 blocked·DB 무변경·백업 미생성 (`--allow-untrusted` 도 대체 초안 없으면 차단) |
| RB-95 | **정정 이력 행 ID 불일치**(`originCorrectionId=999` ≠ 행 id 1) | **pre(r11b-1)**: direct 1·`rollbackSafeAfterDowngrade=true`·downgrade rc0 COMMITTED(신뢰 오판) → **post(r12b-1)**: untrusted 1·`blockedRowIds=[1]`·issue `ORIGIN_ROW_ID_MISMATCH`·downgrade rc3 차단·DB 무변경·백업 미생성·제품 모듈 `unverified/ORIGIN_ROW_ID_MISMATCH` 와 일치 |
| RB-96 | **공시 출처 불일치**(행 D1/R1·origin D2/R2) | pre: direct 1·downgrade rc0 → post: `ORIGIN_PROVENANCE_MISMATCH` 차단·DB 무변경·제품 모듈 `unverified` 일치 |
| RB-97 | **v3 RESTORE 대상 행 부재**(선행 id 대상 행 삭제) | pre: direct 1·downgrade rc0 → post: `RESTORE_TARGET_MISSING` 차단·DB 무변경 |
| RB-98 | **v3 RESTORE 계보 이상 3종** — 타 공시 대상 / 비신뢰(레거시) 대상 / 원천 불일치 | pre: 3종 모두 direct 로 downgrade rc0 → post: 각각 `RESTORE_TARGET_FOREIGN_SCOPE`·`RESTORE_TARGET_UNVERIFIED`·`RESTORE_SOURCE_ATTRIBUTION_MISMATCH` 차단 |

- 각 시험은 종료코드뿐 아니라 변경 전 행 목록·백업↔행 대응·변환 후 구버전 평문 표시·외부 재확인(`externalRecheck.ok`·`identityStatus.verdict=MATCH`)·복원 후 원본 canonical 일치·단계별 `legacyCodeStartAllowed`(다운그레이드 후 true / 복원 후 false — 봉투 복원으로 호환 false)·상태 계약을 함께 대조합니다.
- RB-97 사전 고지: R11-G 모듈 decode 는 `restoreOfCorrectionId` 가 미래/자기 id 이면 먼저 `RESTORE_TARGET_NOT_PRECEDING`(malformed)으로 거부하므로, 가드의 "대상 행 부재" 판정은 **선행 id 이나 행이 실제로 없는** 경우로 구성했습니다.

### 3.3 EXT-R11-08 — COMMIT 확정 후 예외 (RB-99~103, post 5/5 · pre 5/5 결함 재현)

| ID | 시나리오 | pre `r11b-1` 실측(결함) | post `r12b-1` 실측 |
|---|---|---|---|
| RB-99 | downgrade COMMIT 확정 직후 결과 직렬화 예외(preload, 가드 무수정) | **rc 1 · `ROLLED_BACK` · `databaseChanged=false` · `dbChanged=0`** — 실제 DB 는 봉투 0(커밋 완료) | **rc 6 · `COMMITTED` · `commitResponseReceived=true` · `databaseChanged=true` · `dbChanged=2` · `databaseOperationSucceeded=true` · `operationalEvidenceComplete=false` · `legacyCodeStartAllowed=false` · `rollbackAllowed=false` · `reconciliationRequired=true` · `code=POST_COMMIT_PROCESSING_FAILED` · `reconciliation.apparentState=COMMITTED`** |
| RB-100 | downgrade COMMIT 확정 직후 내부 후처리 예외(`post-commit-assemble-fail`) | 토큰 없음 → 정상 rc 0 COMMITTED | rc 6 · COMMITTED · dbChanged 2 · 완료 기록 미생성 · `reconciliation=COMMITTED` |
| RB-101 | restore-backup COMMIT 확정 직후 결과 직렬화 예외(preload) | **rc 1 · `ROLLED_BACK` · `restored=0` · `databaseChanged=false`** — 실제 DB 봉투 2건 복원됨 | **rc 6 · `COMMITTED` · `restored=2` · `dbChanged=2` · `databaseChanged=true` · `reconciliationRequired=true` · `reconciliation.apparentState=COMMITTED`** |
| RB-102 | restore-backup COMMIT 확정 직후 내부 후처리 예외 | 토큰 없음 → 정상 rc 0 | rc 6 · COMMITTED · restored 2 · `reconciliation=COMMITTED` |
| RB-103 | COMMIT 응답 유실(`ECONNRESET after`, mock pg) — downgrade·restore | rc 5 · `COMMIT_OUTCOME_UNKNOWN` · `databaseChanged=null` · 재대조 COMMITTED (상태 키 일부 누락) | rc 5 · `COMMIT_OUTCOME_UNKNOWN` · `databaseChanged=null` · `reconciliationRequired=true` · `databaseOperationSucceeded=null` · `legacyCodeStartAllowed=false` · `reconciliation.apparentState=COMMITTED` · 상태 계약 충족 |

### 3.4 EXT-R11-09 — 상태 필드 계약 (RB-104~106, post 3/3 · pre 3/3 결함 재현)

| ID | 분기 | pre `r11b-1` | post `r12b-1` |
|---|---|---|---|
| RB-104 | 진입·백업 검증 실패 9분기(downgrade `--backup` 누락 / restore 누락·읽기 불가·미지원 버전·sha 불일치·rows 없음·행 지문 불일치·초안 지문 불일치 / 알 수 없는 모드) | 9/9 분기 상태 키 누락(14~20건 오류) | **9/9 분기 오류 0** (필수 키·3값 도메인·`operationalCutoverReady=false`) |
| RB-105 | downgrade 비변경·오류·예외 10분기(테이블 부재·필수 열 누락·락 후 신원 변동·신원 미입증·비신뢰 차단·변경 0건·백업 fsync 실패·COMMIT 전 트리거 예외·재확인 실패·COMMIT 서버 거부) | 9/10 분기 누락(특히 열 누락·신원 변동·변경 0건·백업 실패·예외·COMMIT 거부) | **10/10 분기 오류 0**·변경 0건 의미 필드(databaseOperationSucceeded true·dataCompatible true·operationalEvidenceComplete true·legacyCodeStartAllowed true·databaseChanged false·cutoverReady false)·COMMIT 전 예외 DB 무변경·ROLLED_BACK rc 1 |
| RB-106 | restore-backup 오류·예외·비변경 9분기(신원 불일치·테이블 부재·락 후 변동·신원 미입증·전제 실패·부분 복원·멱등 no-op·COMMIT 전 트리거 예외·재확인 실패) | 7/9 분기 누락 | **9/9 분기 오류 0**·멱등 no-op 의미 필드·COMMIT 전 예외 DB 무변경 |

### 3.5 기존 회귀 — R11-G v3 후보 기준선에서 RB-01~87 전체

| 시험 | `r12b-1` 결과(R11-G 트리) | `r11b-1` 기준선(R11-G 트리) | 증거 |
|---|---|---|---|
| `r7c_rb_verify.mjs` (RB-01~16+09b) | **17/17** | 17/17 | `results/r7c-rb-r12b-post/` · `…-base/` |
| `r8c_rb_verify.mjs` (RB-17~34) | **18/18** | 18/18 | `results/r8c-rb-r12b-post/` · `…-base/` |
| `r9c_rb_verify.mjs` (RB-35~55) | **21/21** | 21/21 | `results/r9c-rb-r12b-post/` · `…-base/` |
| `r10c_rb_verify.mjs` (RB-56~73) | **18/18** | 18/18 | `results/r10c-rb-r12b-post/` · `…-base/` |
| `r11b_rb_verify.mjs` (RB-74~87) | **14/14** | 14/14 | `results/rb-r11b-r12b-post/` · `…-base/` |
| `r12b_rb_verify.mjs` (RB-88~106) | **19/19** | pre 19/19(반례·호환) | `results/rb-r12b-post/` · `results/rb-r12b-pre/` |
| **합계** | **107/107** | RB-01~87 88/88 | |

- 모든 Node 시험은 비루프백 egress preload 차단 하 `egressBlocked:0`, PG 는 실행마다 `pg_ctl -m fast stop` rc 0 · `portFree:true` · `postmasterPidExists:false`.
- `r11b_rb_verify.mjs` 사본은 완료 기록 `toolVersion` 기대를 환경값(기본 `r12b-1`)으로 받도록 1곳 조정(그 외 경로·포트만 이번 라운드 값으로 치환).

### 3.6 `IS TRUE` CHECK (r10c_check_truth.py)

- `results/ext-r7-15-check-truth.json`: **`oldAllMatch:false` · `newAllMatch:true`** · `null7OldAllowed:true`/`null7NewAllowed:false` · `restoreSelfOldAllowed:false`/`restoreSelfNewAllowed:false` · `tablesAfterReset:45` · `leftoverScratchTables:[]` → 신규 CHECK 진리표 **10/10** PASS, 기존 CHECK 레거시 1건 불일치(NULL,7 허용) 유지. 실 PG 18.7(55469).

### 3.7 신규 변이 — MUT-R12B-01~14 (14/14 KILLED, `results/mutations-r12b/summary.json`)

| 변이 | 내용 | 검출 시험 |
|---|---|---|
| MUT-R12B-01 | EXT-R11-03: v3 신뢰 판정(`rollbackTrustIssue`) 전체 비활성 | RB-95·96·97·98 |
| MUT-R12B-02 | EXT-R11-03: `originCorrectionId` 행 ID 불일치 검사 제거 | RB-95 |
| MUT-R12B-03 | EXT-R11-03: 공시 출처 불일치 검사 제거 | RB-96 |
| MUT-R12B-04 | EXT-R11-03: v3 RESTORE 계보 검사 제거 | RB-97·98 |
| MUT-R12B-05 | EXT-R11-03: v3 trust 검사 일괄 생략(`envelopeVersion` 분기 무력화) | RB-95·96·97·98 |
| MUT-R12B-06 | EXT-R11-08: downgrade `COMMITTED_CONFIRMED` catch 분기 비활성 | RB-99·100 |
| MUT-R12B-07 | EXT-R11-08: downgrade 확정 후 예외에서 `databaseChanged=false·dbChanged=0` 오분류 | RB-99·100 |
| MUT-R12B-08 | EXT-R11-08: restore `COMMITTED_CONFIRMED` catch 분기 비활성 | RB-101·102 |
| MUT-R12B-09 | EXT-R11-08: downgrade 확정 후 예외를 rc 6 대신 rc 5 | RB-99·100 |
| MUT-R12B-10 | EXT-R11-08: downgrade 확정 후 예외에서 `legacyCodeStartAllowed=true` | RB-99·100 |
| MUT-R12B-11 | EXT-R11-09: 상태 계약 기본값 채움 비활성 | RB-89·90·92·93·95·96·97·98·103·104·105·106 |
| MUT-R12B-12 | EXT-R11-09: `operationalCutoverReady` 기본값 true·강제 false 제거 | RB-94·95·96·97·98·103·104·105·106 |
| MUT-R12B-13 | EXT-R11-09: `legacyCodeStartAllowed` 기본값 true | RB-104·105 |
| MUT-R12B-14 | EXT-R11-08: restore 확정 후 예외에서 `restored=0` 오보고 | RB-101·102 |

원본 복원: 변이마다 실행 직후 원본 바이트 복원·sha256 재확인, 최종 `originalSha256 == finalSha256 == be0c70f3…`, `restoredIdentical:true`, survived `[]`. (선행 R11-B 변이 MUT-R11B-01~19 는 r11b-1 기준선 라운드 산출물로 이번 라운드에서 재실행하지 않음.)

---

## 4. 보조 실행(범위 밖 참고) — v2-era 제품 하네스

- `rollback-r12b-post` (`r7c_rollback_legacy_verify.mjs`): **22/22 PASS**. 이 하네스 사본의 봉투 버전 확인 4곳을 R11-G v3 후보에 맞게 `v === 2 || v === 3` 으로 넓혔습니다(의미 동일: 봉투+integrity 씰 보유·HEAD/R4-G 구버전이 봉투를 초안으로 오인·다운그레이드 후 평문 초안). 다운그레이드 후 HEAD/R4-G 평문 복원·재다운그레이드 왕복 전건 PASS.
- `h-r12b-base` (`r5c_h_verify.mjs`) 13/14(112/113), `r6c-r12b-base` (`r6c_verify.mjs`) 1/4(31/34): 실패는 모두 v2-era 하네스 기대(`__d03CorrectionHistory === 2`, v3 10키 vs v2 7키, RESTORE 대조군 restorable)가 R11-G v3 계약과 다른 데서 오는 것이며 제품 라우트/스냅샷 모듈 계약 전환 범위입니다(가드는 이 시험들의 감독 대상 아님; R11-G 보고서 §0 지정 회귀 r5c 7/11·r6c 11/14 와 같은 계열).
- `ht-r12b-base.json` (`r8c_ht_probe.mjs`, R8-C-era 모듈 단위 프로브): 12/22 — v2 고정 봉투 합성 픽스처가 R11-G v3 모듈에서 `UNVERIFIED_LEGACY_V2` 로 분류되는 등 계약 전환으로 실패. 가드와 무관.

---

## 5. 한계·투명 고지

1. **가드 단독 라운드**: 제품 코드(`/workspace/dart`)·운영 DB·GitHub·IAAS 무접촉. 제품 소스·게이트 평가기·R11-A/B 제품 잔여 항목(EXT-R11-01·02·04~07·10~13 등)은 범위 밖입니다.
2. **`r12b-1` v3 신뢰 판정은 제품 모듈의 `decodeCorrectionHistoryRecord` + 귀속 기준을 가드 내부에서 재확인**하는 방식입니다. 제품 모듈이 `classifyCorrectionHistoryRowForRollback` 만으로 행 ID/출처/계보를 거부하지 않는 현재 구조를 그대로 두고, 가드가 `block_untrusted` 로 fail-closed 처리합니다. v2 봉투·레거시(비봉투)의 기존 동작은 변경하지 않았습니다.
3. **COMMIT 확정 후 예외 보고의 증거 필드**: `POST_COMMIT_PROCESSING_FAILED` catch 경로는 결과 전달 자체가 실패한 상황이므로 `operationalEvidenceComplete=false`·`commitRecordDurable=false`·`reconciliationRequired=true` 로 보수 보고합니다. 예외가 완료 기록 작성 **이후**(최종 결과 직렬화)에서 난 경우 디스크에 완료 기록 파일이 이미 존재할 수 있으나, 호출자는 결과를 받지 못했으므로 재대조(`reconciliation.apparentState`, 기본 `COMMITTED`)로 확인하도록 했습니다. 재실행 금지·기동 불허(rc 6) 계약은 유지됩니다.
4. **restore-backup 의 `databaseOperationSucceeded`**: 기존 R11-B 계약대로 `recheckOk` 를 따르므로 재확인 실패(rc 5) 시 `databaseChanged=true` 이되 `databaseOperationSucceeded=false` 로 보고됩니다(실제 DB 변경은 커밋됨). 이 조합은 상태 계약 시험에서 허용(3값 도메인 밖의 모순 아님)으로 명시했습니다.
5. **rc 계약**: 0=정상(증거 완성) · 1=오류(무변경/확정 롤백) · 2=봉투 잔존 관찰 · 3=비신뢰 봉투 차단 · 4=신원/상태 불일치 · 5=COMMIT 불명확 또는 재확인 실패 · **6=COMMITTED(확정) 이되 운영 증거 미완성/후처리 실패 — 재실행 금지, 재대조·기동 불허**. `operationalCutoverReady` 는 모든 결과에서 **false** 입니다.
6. **하네스 조정(투명 고지)**: ① 경로·포트·role 을 이번 라운드 값(`/workspace/.tmp/d03_r12b`, `55469`, `r12b_test`)으로 치환. ② `build_ref_trees.sh` 의 가드 회귀 기준 트리를 R9-G → **R11-G 후보**로 변경. ③ `r11b_rb_verify.mjs` 완료 기록 `toolVersion` 기대 1곳을 환경값(기본 `r12b-1`)으로 변경. ④ `r7c_rollback_legacy_verify.mjs` 봉투 버전 확인 4곳을 v2/v3 허용으로 변경. ⑤ 그 외 RB-01~87 시험 스크립트의 assertion 은 수정하지 않았습니다.
7. **시험 전용 주입**: post-commit 예외는 ㉠ 가드 내 `ROLLBACK_GUARD_TEST_FAULT=post-commit-assemble-fail`(환경변수 비어 있으면 무동작) ㉡ 가드 무수정 preload(`NODE_OPTIONS --import r12b_postcommit_throw_preload.mjs`)의 최종 결과 `JSON.stringify` 1회 예외 주입으로 재현했습니다. preload 는 가드 프로세스에만 적용되고 최종 결과 객체 형태를 정확히 식별해 1회만 throw 합니다.
8. **자원·정리**: PG 데이터·임시 트리는 완료 후 삭제. 실행 시점 PG `55469` stop rc 0 · `portFree:true` · `postmaster.pid` 없음. `results/boundary-check.json` 에 경계·입출력 sha 기록.
9. **승인 없음**: 본 패키지는 기술 증거이며 운영 전환·배포·제품 채택 승인이 아닙니다(`approvalIssued:false`, `operationalCutoverReady:false`).

---

## 6. 재현 방법

```bash
BASE=/workspace/.tmp/d03_r12b
mkdir -p $BASE/scripts $BASE/logs $BASE/results $BASE/pgsetup $BASE/run
cp -a <패키지>/scripts/. $BASE/scripts/
cp -a $BASE/scripts/rollback_guard_r11b-1-baseline.mjs $BASE/scripts/rollback_guard_r11b-1-baseline.mjs
python3 $BASE/scripts/setup_pg.py                  # PGDG 18.7 .deb SHA256 대조 + 무루트 전개
bash    $BASE/scripts/build_ref_trees.sh           # dart-head·dart-r4g·dart-r11g(R11-G 후보) 빌드 + dart 링크
python3 $BASE/scripts/r11b_iso_pg.py init          # 127.0.0.1:55469 · r12b_test · 45테이블

G=$BASE/scripts/rollback_guard.mjs
B=$BASE/scripts/rollback_guard_r11b-1-baseline.mjs
# pre 반례(r11b-1) · post(r12b-1)
R10C_GUARD=$B R10C_PHASE=pre  python3 $BASE/scripts/r11b_iso_runner.py script --tag rb-r12b-pre  --file r12b_rb_verify.mjs
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag rb-r12b-post --file r12b_rb_verify.mjs
# 기존 RB 회귀(R11-G v3 후보 트리)
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag rb-r11b-r12b-post --file r11b_rb_verify.mjs
R7C_GUARD=$G R7C_PHASE=post R8C_PHASE=post R9C_GUARD=$G R9C_PHASE=post R10C_GUARD=$G R10C_PHASE=post \
  python3 $BASE/scripts/r11b_iso_runner.py script --tag r7c-rb-r12b-post --file r7c_rb_verify.mjs
R7C_GUARD=$G R7C_PHASE=post R8C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag r8c-rb-r12b-post --file r8c_rb_verify.mjs
R7C_GUARD=$G R9C_GUARD=$G R9C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag r9c-rb-r12b-post --file r9c_rb_verify.mjs
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag r10c-rb-r12b-post --file r10c_rb_verify.mjs
python3 $BASE/scripts/r10c_check_truth.py
python3 $BASE/scripts/run_r12b_mutations.py
```

운영 적용: `scripts/rollback_guard.mjs` 를 `r12b-1`(sha256 `be0c70f3…`)로 교체. 가드는 저장소 추적 파일이 아니므로 제품 누적 패치와 별도 전환 단위로 관리합니다. **rc 6 은 성공(0)이 아니며** "DB COMMIT 은 확정됐으나 운영 증거 미완성/후처리 실패 — 재실행 금지, 재대조 후 기동"으로 소비해야 합니다.

---

## 7. 산출물 무결성

`SHA256SUMS.txt` — 자기 제외 비순환, 전 파일 `sha256sum -c` OK. 핵심 파일:

| 파일 | sha256 |
|---|---|
| `scripts/rollback_guard.mjs` (r12b-1) | `be0c70f35abe55d985c4fc94c400b29b3a7acebae7b2fdaec4aeab34a45ced78` |
| `scripts/rollback_guard_r11b-1-baseline.mjs` (r11b-1) | `ae1c6ffada6f7a6ad20107b581f23d8ae17f86b5e0fc245d68142e8e0199666c` |
| `r12b-from-r11b.patch` | `553c67f50e8e5753fc51bdb973a9a03b587706c362c35180098c382d7aeef033` |

디렉터리 구성:

```text
downloads/d03-p2r12-b-guard-v3-compat-20261231/
  00-R12B-REPORT.md
  r12b-from-r11b.patch
  scripts/  (rollback_guard.mjs r12b-1 · rollback_guard_r11b-1-baseline.mjs · r12b_rb_verify.mjs ·
             r12b_postcommit_throw_preload.mjs · r11b/r7c/r8c/r9c/r10c_rb_verify.mjs · r7c_rollback_legacy_verify.mjs ·
             r5c_h_verify.mjs · r6c_verify.mjs · r8c_ht_probe.mjs · r10c_check_truth.py · run_r12b_mutations.py ·
             r11b_iso_pg.py · r11b_iso_runner.py · setup_pg.py · build_ref_trees.sh · r1g_egress_guard.mjs · serve_tree.mjs)
  results/  (rb-r12b-pre/ · rb-r12b-post/ · rb-r11b-r12b-post/ · r7c..r10c-rb-r12b-post/ ·
             rb-r11b-r12b-base/ · r7c..r10c-rb-r12b-base/ · ext-r7-15-check-truth.json ·
             mutations-r12b/ · mut-MUT-R12B-01..14/ · rollback-r12b-post/ · h-r12b-base/ · r6c-r12b-base/ ·
             ht-r12b-base.json · boundary-check.json)
  logs/     (check-truth.log · initdb.log · setup_pg.out · build-dart-head.log · build-dart-r4g.log ·
             build-dart-r11g.log · pg-setup-report.json)
  SHA256SUMS.txt
```
