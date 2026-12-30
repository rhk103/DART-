# D-03 P2-R9-C — 롤백 가드 COMMIT 판정·restore 의미 분리·사후 재대조 신원 결박 보고서

- 작성일: 2026-12-30 (KST)
- 대상 감사: `/workspace/downloads/d03-v839-audit-reply-20261230.txt` — `§13.2 (EXT-R8-07)`, `§14.2 (EXT-R8-09)`, `§14.3 (EXT-R8-10)`, `§14.4 (EXT-R8-11)`, 부수 `§24.3 (EXT-R8-M02)`
- 기준선: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` + `/workspace/downloads/d03-p2r8-g-final-integrated-20261230/cumulative-r8-from-head.patch` (99파일) 적용 트리 + 기준 `scripts/rollback_guard.mjs` `r8c-1` (sha256 `34db540ec593d2ce5b0a8a120f4d5a56bef6e4d187f091547d9f750aaa04e3a5`)
- 격리 트리: `/workspace/.tmp/d03_r9c/dart` (태그 `r8g` 기준 → R9-C 변경 적용, 완료 후 삭제)
- 실 PostgreSQL **18.7** (`18.7-1.pgdg13+5`, PGDG 공식 인덱스 SHA256 대조·무루트 전개) 전용 포트 **`55460`** (`127.0.0.1:55460`, role/db `r9c_test`)
- 산출물: `/workspace/downloads/d03-p2r9-c-rollback-contract-20261230/` (`r9c-from-r8g.patch`, 이 보고서, `SHA256SUMS.txt`, `scripts/`, `results/`, `logs/`)

---

## 1. 결과 요약

| 항목 | 결과 |
|---|---|
| 수정 파일 | **`scripts/rollback_guard.mjs` 1개만** (`r8c-1` → `r9c-1`, `dcbb8f84abd8310d8397d05cce0128e658bcfb2ffd11bfca3163dfaeb4fc523b`) |
| 제품 코드·DDL | `artifacts/api-server/src/lib/correction-history-snapshot.ts` **무변경**(`dd8a173d…`), `parse/*`·`routes/admin/*`·`/workspace/dart` 무변경, **DDL 0건** |
| 패치 | `r9c-from-r8g.patch` — 1파일(`scripts/rollback_guard.mjs`), 38,699 B, sha256 `c35f46120d0369c685b8595843659af8e56b9525822a4265ade54013f89163a5`. 기준선 재구성 트리에 `git apply --check`/적용 후 바이트 동일 확인 |
| 신규 시험 `RB-35~55` | **post(r9c-1) 21/21 PASS** · **pre(r8c-1 기준) 21/21 PASS(결함 반례 전건 재현)** |
| 기존 게이트 | HT-01~22 **22/22**(knownLimitations `[HT-17]`) · RB-01~16(+09b) **17/17** · RB-17~34 **18/18** · H-01~14 **14/14**(113/113) · R6C-01~04 **4/4**(34/34) · 롤백 호환 **22/22** · 단위 **25/25**(R5-C 11 + R6-C 14; 추가 R7-C 8/8 · R8-C 11/11) · EXT-R7-15 `IS TRUE` CHECK **10/10**(기존 CHECK 9/10) |
| 신규 변이 | `MUT-R9C-01~15` **15/15 KILLED** → 원본 원복·sha 일치(`dcbb8f84…`) |
| 정리 | PG 55460 정지·`FREE`, `/workspace/.tmp/d03_r9c` 삭제, `SHA256SUMS.txt` 전건 OK |

---

## 2. 교정 내용 (원인 → 구현)

### 2.1 EXT-R8-09 (BLOCKER) — 5자리 오류코드 확정 롤백 오분류

**원인**: `serverRejectedCommit(error)`가 오류 `code`의 형태(`/^[0-9A-Z]{5}$/`)만으로 "서버의 확정 COMMIT 거부"를 판정했다. PostgreSQL 공식 SQLSTATE는 물론 Node 오류코드(`EPIPE`)까지 같은 형태여서, 실제로는 커밋되었거나 결과를 알 수 없는 오류를 `ROLLED_BACK`·`dbChanged:0`으로 단정했다.

**교정**: 형태 검사를 폐기하고, `COMMIT` 단계에서 서버의 트랜잭션 확정 거부(커밋 미적용)가 공식 의미상 보장되는 SQLSTATE만 **화이트리스트**로 인정한다.

```js
const COMMIT_REJECTED_SQLSTATES = new Set([
  "23000","23001","23502","23503","23505","23514","23P01", // Class 23 integrity_constraint_violation (DEFERRED 제약·트리거 COMMIT 실패)
  "27000",                                                  // Class 27 triggered_data_change_violation
  "44000",                                                  // Class 44 with_check_option_violation
]);
function serverRejectedCommit(error) {
  const code = error && typeof error.code === "string" ? error.code : null;
  return Boolean(code && COMMIT_REJECTED_SQLSTATES.has(code));
}
```

- 화이트리스트 밖의 모든 오류(예: `08007`, `40003`, `08006`, `EPIPE`, `57P01~03`, `XX000`, `40001`, `40P01`, `ECONNRESET`, 코드 없음)는 **`COMMIT_OUTCOME_UNKNOWN`** (rc 5, `databaseChanged:null`, `dbChanged:null`, `rollbackAllowed:false`, `reconciliationRequired:true`)으로 보존하고 별도 연결 재대조 결과를 `reconciliation`에 기록한다.
- downgrade·restore-backup **양쪽 동일 처리**이며, 결과 불명확 상태에서 자동 재시도·변경 0건 확정·구버전 전환 가능 표시가 일어나지 않는다(`legacyCompatible:false`, `legacyCodeStartAllowed:false`, `operationSucceeded:null`).
- 진단용 `commitErrorCode`를 결과에 추가했다.

### 2.2 EXT-R8-10 (BLOCKER) — restore-backup 성공 시 `rollbackAllowed:true` 의미 모순

**원인**: 한 boolean에 "요청한 작업의 성공"과 "현재 DB의 구버전 호환성"을 함께 담았다. v2 봉투를 되살린 restore-backup 성공(및 멱등 무변경) 결과가 `rollbackAllowed:true`로 나왔다.

**교정**: 두 의미를 결과 구조에서 분리했다.

restore-backup 성공 결과의 핵심 예(2건 복원, 표준 상태):

| 필드 | 값 | 의미 |
|---|---|---|
| `commitOutcome` | `COMMITTED` | DB 트랜잭션 결과 |
| `restoreSucceeded` · `operationSucceeded` · `restorationVerified` | `true` | 요청 작업 성공·원본 봉투 복원 확인 |
| `remainingV2Count` · `remainingEnvelopeRows` | `2` (>0) | 현재 남은 비호환 v2 봉투 수(재대조 실측) |
| `legacyCompatible` · `legacyCompatibilityVerified` | `false` · `true` | 구버전 호환 아님(실측됨) |
| `legacyCodeStartAllowed` | `false` | 구버전 기동 허용 근거 없음 |
| `rollbackAllowed` | `false` | (구버전 호환 boolean과 동일 의미로 한정) |
| `operationalCutoverGuaranteed` | `false` | 운영 전환 원자성 미보장 |

- 멱등 재실행(`idempotentNoop:true`, `restored:0`)도 동일하게 `restoreSucceeded:true` 이되 `rollbackAllowed:false`·`legacyCompatible:false`·`remainingV2Count>0`을 반환한다.
- `COMMITTED_RECHECK_FAILED`는 `restoreSucceeded:false`·`restorationVerified:false`·`remainingV2Count:null`·`rollbackAllowed:false`.
- `COMMIT_OUTCOME_UNKNOWN`은 `restoreSucceeded:null`·`remainingV2Count:reconciliation.envelopesAfter`·`legacyCompatible:false`.
- `rollbackAllowedSemantics` 문구를 추가해 "rollbackAllowed = 현재 DB 구버전 호환 legacyCompatible만 뜻하며 작업 성공과 분리"임을 결과에 명시했다. 기존 `rollbackAllowedScope`(`CHECK_TIME_ONLY…`)는 기존 시험 계약 유지.
- downgrade·check 결과에도 `operationSucceeded`·`remainingV2Count`·`legacyCompatible`·`legacyCompatibilityVerified`·`legacyCodeStartAllowed`·`rollbackAllowedSemantics`를 동일 의미로 추가했다(정상 downgrade는 `rollbackAllowed:true`·`legacyCompatible:true`·`remainingV2Count:0`).

### 2.3 EXT-R8-11 (MAJOR) — 사후 재대조 대상·행 신원 연결 강화

**원인**: 커밋 후 별도 연결 확인(`externalVerifyDowngrade`/`externalVerifyRestore`)은 `id+receipt_no`만, 결과 불명확 재대조(`reconcileDowngradeOutcome`/`reconcileRestoreOutcome`)는 주로 이력 ID+내용만 비교했다. 연결 대상 환경 신원·공시 ID(disclosure_id)·행 신원 집합 검증이 없었다.

**교정**:
- 신규 `verifyExternalIdentity(ext, expectedIdentity)`: 별도 연결에서 `readTargetIdentity(ext)`를 다시 읽어 커밋 시점(락 보유) 신원과 `identityChanged`(database·schema·table·tableOid·schemaFingerprint·systemIdentifier)로 대조하고 `identityStatus {verdict: MATCH|MISMATCH, drift, expected, current}`를 기록한다.
- 신규 `rowIdentityOf`/`rowIdentityMatches`/`identitySetFingerprint`: 행 신원을 **(id, receipt_no, disclosure_id)** 튜플로 정규화·대조하고 기대 신원 집합 지문(`expectedRowIdentityFingerprint`)을 남긴다.
- `externalVerifyDowngrade`·`externalVerifyRestore`: `SELECT id, receipt_no, disclosure_id, corrected_extracted … WHERE id = ANY($1::int[])`로 행 신원+내용을 함께 대조. 불일치 시 `ok:false` → `COMMITTED_RECHECK_FAILED`(rc 5, `rollbackAllowed:false`).
- `reconcileDowngradeOutcome`·`reconcileRestoreOutcome`: 재대조 연결의 대상 환경 신원 불일치 → `apparentState:"TARGET_IDENTITY_MISMATCH"`, 행 신원 불일치 → `apparentState:"ROW_IDENTITY_MISMATCH"`(둘 다 COMMITTED/ROLLED_BACK 단정 거부). `rowIdentityMismatchIds`·`identityStatus`·`envelopesAfter`를 기록한다. 커밋 응답을 받지 못한 사실 자체는 `commitOutcome:"COMMIT_OUTCOME_UNKNOWN"`으로 유지한다.
- 외부 재확인 실패·재대조 자체 실패에서도 UNKNOWN 유지·변경 0건 단정 금지를 시험으로 고정(RB-50·53·55).

### 2.4 부수 — EXT-R8-M02 (MINOR)

`writeBackupDurable`의 정리 경로에서 `unlinkSync` 실패를 무시하고 `backupFileRemoved = created`로 기록하던 것을 실제 삭제 성공 여부(`unlinkSync` 성공 시에만 true)로 기록하고 `backupFileRemoveAttempted`·`backupFileRemoveError`를 남기도록 교정했다(경로: downgrade 백업 실패 출력).

---

## 3. 신규 시험 RB-35~55 (실 PG 18.7 55460)

- 시험기: `scripts/r9c_rb_verify.mjs`
- COMMIT 예외 주입: 임시 mock `pg` 모듈(실 `pg.Client` 상속) — main 클라이언트의 `COMMIT`만 실제 서버 COMMIT 수행 후(after) 지정 코드의 예외를 던지거나(before) 던진다. 외부/재대조 연결의 SELECT 결과 행 신원(`disclosure_id`)·대상 신원(`pg_control_system.system_identifier`)을 변조해 EXT-R8-11 반례를 실측한다.
- **post** = 교정 `r9c-1`, **pre** = 기준 `r8c-1`(sha `34db540e…`). pre는 교정 전 결함 재현 조건으로 판정한다.

| ID | 시험 | pre(r8c-1) | post(r9c-1) |
|---|---|---|---|
| RB-35 | `08007` transaction_resolution_unknown → UNKNOWN rc5·재대조 COMMITTED | PASS(결함: rc1 ROLLED_BACK·dbChanged 0) | PASS |
| RB-36 | `40003` statement_completion_unknown | PASS(결함 재현) | PASS |
| RB-37 | `08006` connection_failure | PASS(결함 재현) | PASS |
| RB-38 | `EPIPE` Node 오류코드 | PASS(결함 재현) | PASS |
| RB-39 | `57P01`·`57P03` 서버 종료 (2코드) | PASS(결함 재현) | PASS |
| RB-40 | `XX000` internal_error | PASS(결함 재현) | PASS |
| RB-41 | `40001` serialization_failure (commit 단계) | PASS(결함 재현) | PASS |
| RB-42 | `40P01` deadlock_detected (commit 단계) | PASS(결함 재현) | PASS |
| RB-43 | restore-backup COMMIT `08007` → UNKNOWN·restored null·재대조 COMMITTED | PASS(결함: restored 0) | PASS |
| RB-44 | restore-backup 실제 서버 지연 제약 위반(`23514`) → ROLLED_BACK rc1·restored 0·DB 원본 유지 | PASS | PASS |
| RB-45 | restore-backup 성공 → restoreSucceeded=true·rollbackAllowed=false·legacyCompatible=false·remainingV2Count>0 | PASS(결함: rollbackAllowed true) | PASS |
| RB-46 | restore-backup 멱등 재실행 → restoreSucceeded=true·rollbackAllowed=false·legacyCompatible=false·remainingV2Count>0 | PASS(결함: rollbackAllowed true) | PASS |
| RB-47 | 정상 downgrade → rollbackAllowed=true·legacyCompatible=true·remainingV2Count=0 (회귀) | PASS | PASS |
| RB-48 | 재대조(downgrade) 행 `disclosure_id` 불일치 → ROW_IDENTITY_MISMATCH | PASS(결함: COMMITTED) | PASS |
| RB-49 | 재대조(restore) 행 `disclosure_id` 불일치 → ROW_IDENTITY_MISMATCH | PASS(결함: COMMITTED) | PASS |
| RB-50 | 커밋 성공 후 외부 재확인 `disclosure_id` 불일치 → COMMITTED_RECHECK_FAILED rc5 | PASS(결함: COMMITTED rc0) | PASS |
| RB-51 | 재대조(downgrade) 대상 환경 신원 불일치 → TARGET_IDENTITY_MISMATCH | PASS(결함: COMMITTED) | PASS |
| RB-52 | 재대조(restore) 대상 환경 신원 불일치 → TARGET_IDENTITY_MISMATCH | PASS(결함: COMMITTED) | PASS |
| RB-53 | restore-backup 커밋 후 외부 재확인 `disclosure_id` 불일치 → COMMITTED_RECHECK_FAILED rc5 | PASS(결함: COMMITTED rc0) | PASS |
| RB-54 | 코드 없는 COMMIT 오류 → UNKNOWN rc5·재대조 COMMITTED (회귀) | PASS | PASS |
| RB-55 | COMMIT 불명확 후 재대조 연결 자체 실패 → UNKNOWN 유지·UNREACHABLE (회귀) | PASS | PASS |
| **합계** | **21검사** | **21/21 (결함 재현)** | **21/21** |

증거: `results/rb-r9c-pre/r9c-rb.json`(guardSha256 `34db540e…`), `results/rb-r9c-post-final/r9c-rb.json`(guardSha256 `dcbb8f84…`).

---

## 4. 기존 게이트 재실행 (r9c-1 가드·격리 트리)

| 게이트 | 결과 | 비고 | 증거 |
|---|---|---|---|
| HT-01~22 | **22/22** | knownLimitations `["HT-17"]` | `results/ht-r9c-r8c-ht.json` |
| RB-01~16(+09b) | **17/17** | r9c-1 가드 | `results/rblegacy-r9c/r7c-rb-post.json` |
| RB-17~34 | **18/18** | r9c-1 가드 | `results/rb18-r9c-final/r8c-rb.json` |
| H-01~14 | **14/14** (checks 113/113) | 실 PG·HTTP | `results/h-r9c/r5c-h.json` |
| R6C-01~04 | **4/4** (checks 34/34) | 실 PG·HTTP | `results/r6c-r9c/r6c-verify.json` |
| 롤백 호환 | **22/22** | HEAD·R4-G 실 dist + r9c-1 가드 | `results/rollback-r9c/r7c-rollback-legacy.json` |
| 단위 25/25 | **25/25** | R5-C **11/11** + R6-C **14/14** (추가 R7-C 8/8 · R8-C 11/11) | `results/final-unit-sanity-r9c.json` |
| EXT-R7-15 `IS TRUE` CHECK | **10/10** | 기존 CHECK 9/10, `leftoverScratchTables:[]` | `results/ext-r7-15-check-truth.json` |

전체 요약: `results/final-gate-matrix.json`.

---

## 5. 신규 변이 시험 (MUT-R9C-01~15)

`scripts/run_r9c_mutations.py` — `scripts/rollback_guard.mjs` 원본에 정확히 1곳 변이 → `r9c_rb_verify.mjs`(post, 실 PG18.7 55460) 검출 → KILLED 판정 → 원본 원복·sha 검증.

| 변이 | 내용 | KILLED 검출 |
|---|---|---|
| MUT-R9C-01 | `serverRejectedCommit`를 5자리 형태검사로 회귀 | RB-35~43 (9검사) |
| MUT-R9C-02 | 화이트리스트에 `EPIPE` 허용 추가 | RB-38 |
| MUT-R9C-03 | `23514`를 화이트리스트에서 제외 | RB-44 |
| MUT-R9C-04 | restore 성공 `rollbackAllowed = recheckOk` 회귀 | RB-45 |
| MUT-R9C-05 | restore 성공 `remainingV2Count = 0` 단정 | RB-45 |
| MUT-R9C-06 | restore 멱등 재실행 `rollbackAllowed:true` 회귀 | RB-46 |
| MUT-R9C-07 | restore 성공 `restoreSucceeded:false` 회귀 | RB-45 |
| MUT-R9C-08 | 외부 재확인(downgrade) 행 신원 비교 제거 | RB-50 |
| MUT-R9C-09 | 재대조(downgrade) 행 신원 불일치 검사 무력화 | RB-48 |
| MUT-R9C-10 | 재대조(restore) 행 신원 불일치 검사 무력화 | RB-49 |
| MUT-R9C-11 | 재대조(downgrade) 대상 환경 신원 불일치 거부 무력화 | RB-51 |
| MUT-R9C-12 | 재대조(restore) 대상 환경 신원 불일치 거부 무력화 | RB-52 |
| MUT-R9C-13 | 외부 재확인(restore) 행 신원 비교 제거 | RB-53 |
| MUT-R9C-14 | restore COMMIT 불명확 시 `restored:0` 단정 회귀 | RB-43, RB-49 |
| MUT-R9C-15 | downgrade 성공 `legacyCompatible` true 고정 | RB-50 |

**15/15 KILLED**, 최종 원복 sha256 `dcbb8f84abd8310d8397d05cce0128e658bcfb2ffd11bfca3163dfaeb4fc523b`(원본 일치 `true`). 증거: `results/mutations-r9c/mutations-r9c.json`.

---

## 6. 파일 경계·검증 방식

- 변경 허용 파일 중 실제 수정: **`scripts/rollback_guard.mjs`**뿐. `artifacts/api-server/src/lib/correction-history-snapshot.ts`는 무변경(`dd8a173d…`) — R9-C의 결함 3건(EXT-R8-09·10·11)은 모두 가드 측 판정·결과 계약·사후 대조에 있고, v3 봉투 정책은 HK 별도 결정 대상이라 코드/DDL을 건드리지 않았다.
- `parse/*`, `routes/admin/*`, `/workspace/dart`: 무변경. **DDL 0건**(시험용 지연 트리거·scratch 테이블은 격리 PG에서만 생성·삭제, `leftoverScratchTables:[]`).
- 패치 적용 검증: 기준선 재구성 트리(HEAD `2d06f523` archive + `cumulative-r8-from-head.patch` + 기준 `rollback_guard.mjs`)에 `r9c-from-r8g.patch` `git apply --check` rc 0 → 적용 결과가 작업 트리와 바이트 동일(`dcbb8f84…`).
- 실행 검증 층: 실 PostgreSQL 18.7에서 가드 프로세스를 실제 spawn하고 HTTP/DB 결과를 대조(모듈 단위 아님). COMMIT 예외 반례 2건은 실제 서버 COMMIT 후 예외를 주입(after)해 "서버는 커밋했는데 가드는 롤백으로 보고"하는 감사의 반례를 그대로 재현했다.

---

## 7. 미해결·한계·남은 판단

1. **EXT-R8-07 (v2 봉투 출처 미결박)** — 코드/DDL 미변경. HT-17은 여전히 `attributionBinding:"V2_CONTENT_ONLY"`, `attributionStatus:"verified"`(knownLimitation)이다. 아래 부록에 현 한계와 v3 설계 A/B만 정리했다.
2. **운영 전환 원자성** — `atomicity.operationalCutover.guaranteed:false` 유지(가드는 검사·커밋 시점 DB 상태만 책임). restore-backup으로 v2 봉투가 되살아난 뒤에는 `rollbackAllowed:false`·`legacyCodeStartAllowed:false`이므로, "구버전 코드 계속 실행 중 v2 봉투 복원" 절차가 다시 비호환 상태를 만들 수 있다는 감사 지적(§14.3 운영 절차)은 운영 문서·절차에서 v2 읽기 가능한 호환 버전 선행을 명시해야 한다.
3. **재대조·외부 확인의 실제 네트워크 장애 주입** — `08007`·`EPIPE` 등은 감사 지적대로 공식 코드 대조·mock pg 예외 주입으로 검증했으며, 실제 네트워크 단절에서 드라이버가 어떤 코드를 표면화하는지는 이 라운드에서 별도 측정하지 않았다(기존 RB-20~22 실 프록시 단절 시험은 유지 통과). 판정 기준 자체는 코드 형태가 아니라 화이트리스트·재대조 결과에 근거한다.
4. **EXT-R8-M02** — `backupFileRemoved`를 실제 unlink 성공 여부로 고쳤으나, unlink 자체가 실패하는 경로의 주입 시험은 이번 RB-35~55에 포함하지 않았다(정적 교정·코드 검토).
5. **기존 잔여 한계(범위 밖 승계)** — EXT-R8-08(power-map 정상 RESTORE 차단) 등 product 파일 이슈는 이 라운드 허용 범위 밖이라 손대지 않았다.

---

## 부록 A. EXT-R8-07 — 현 v2 봉투 한계(HT-17)와 v3 출처 결박 설계안(A/B)

### A.1 현 v2 한계 (DB 무변경, 실측 그대로)

- v2 봉투 코어 키(`artifacts/api-server/src/lib/correction-history-snapshot.ts` `ENVELOPE_CORE_KEYS`): `__d03CorrectionHistory`(버전 2), `submittedDraft`, `afterStored`, `source`, `operation`, `restoreOfCorrectionId` + `integrity`(sha256 씰). 씰 도메인은 `dart-disclosure-extraction-correction-history-envelope/v2`.
- 씰은 **봉투 내용만** 결박한다. 원래 접수번호·원래 공시 ID·이력 행 ID/생성 식별자·생성 시점은 봉투에 없고 씰에도 포함되지 않는다.
- 따라서 다른 공시의 정상 v2 EDIT 봉투를 복사해 행 메타데이터(disclosure_id·receipt_no)가 대상 행과 일치하면 내용 무결성은 통과한다. HT-17 실측: `attributionBinding:"V2_CONTENT_ONLY"`, `attributionStatus:"verified"`, `knownLimitation:true`(PASS는 한계 공개 검증).
- 권고 계약: `내용 온전함 ≠ 현재 행 귀속 증명 ≠ 현재 공시 복원 가능`. 기존 v2 이력은 삭제·일괄 승격하지 않고 유지하되, 출처 입증 수준이 낮은 이력은 **자동 쓰기 복원과 조회 가능성을 분리**하는 것이 적절하다. **이번 라운드는 DB·DDL·제품 코드를 변경하지 않았고, 아래 A/B는 HK 별도 결정용 설계안이다.**

### A.2 설계안 A — 봉투 v3 내 출처 결박(무DDL, JSONB 내부 진화) 【권장】

- v3 봉투 씰(도메인 `…/v3`)에 다음 출처 필드를 코어로 포함한다: `originReceiptNo`, `originDisclosureId`, `originCorrectionId`(이력 행 ID 또는 독립 생성 UUID), `source`(disclosure/backfill), `operation`(EDIT/RESTORE), `restoreOfCorrectionId`, `createdAt`, `envelopeVersion:3`.
- 해독/귀속 판정: v3 봉투는 **현재 행의 disclosure_id·receipt_no와 원래 공시·접수번호가 일치하고 이력 행 ID·참조 계보가 일치할 때만** `verified`. 불일치·필드 누락은 fail-closed.
- 기존 v2 봉투는 `V2_CONTENT_ONLY`로 표시를 유지하고 자동 쓰기 복원 대상에서 제외(조회는 가능, 복원은 수동 확인/거부). 신규 쓰기부터 v3로 전환하며 소급 마이그레이션은 하지 않는다.
- 장점: **DDL 0건**, 롤백 가드·백업 형식과 정합(봉투 JSONB만 변경), 기존 이력 보존. 단점: 봉투 encode 호출 경로(관리자 정정·복원·백필) 전수 수정 필요, v2 이력의 출처는 영구히 낮은 입증 수준으로 남는다.

### A.3 설계안 B — 행 계보 테이블/컬럼으로 외부 결박(DDL 동반)

- 별도 계보 테이블(예: `dart_disclosure_extraction_correction_provenance`: correction_id PK/FK, envelope_sha256, origin_disclosure_id, origin_receipt_no, source, operation, restore_of_correction_id, created_at) 또는 이력 테이블의 계보 컬럼에 봉투 해시·행 신원을 기록하고 FK/UNIQUE로 결박한다.
- 복원·귀속 판정은 봉투 해시와 계보 행을 함께 대조하고, 계보 누락 이력은 fail-closed. 봉투 자체는 v2를 유지할 수 있다.
- 장점: 봉투 스키마를 바꾸지 않고 행 귀속을 DB 제약으로 강제·감사 질의 가능. 단점: **DDL·마이그레이션 필요(HK 승인 대상)**, 롤백 가드의 대상 신원(schemaFingerprint·tableOid)과 백업/복원 절차에 계보 테이블 추가 필요.

> 두 안 모두 "기존 v2 이력 유지 + 저입증 이력의 자동 복원 차단"을 전제로 하며, 채택·DDL 여부·마이그레이션 정책은 HK 별도 결정 사항이다.

---

## 부록 B. 산출물 목록(요약)

- `r9c-from-r8g.patch` — R8-G 기준 대비 R9-C 패치(1파일)
- `00-R9C-REPORT.md` — 이 보고서
- `SHA256SUMS.txt` — 산출물 전건 체크섬(비순환)
- `scripts/` — `rollback_guard.mjs`(r9c-1), `rollback_guard_r8c-1-baseline.mjs`, `r9c_rb_verify.mjs`, `run_r9c_mutations.py`, 게이트 실행 하네스(iso pg/runner, ht/h/r6c/rb/rollback/check_truth 등)
- `results/` — `rb-r9c-pre/`, `rb-r9c-post-final/`, `rblegacy-r9c/`, `rb18-r9c-final/`, `h-r9c/`, `r6c-r9c/`, `rollback-r9c/`, `ht-r9c-r8c-ht.json`, `ext-r7-15-check-truth.json`, `mutations-r9c/mutations-r9c.json`, `final-unit-sanity-r9c.json`, `final-gate-matrix.json`, `cleanup.json`
- `logs/` — 빌드·initdb·게이트·단위 시험 실행 로그
