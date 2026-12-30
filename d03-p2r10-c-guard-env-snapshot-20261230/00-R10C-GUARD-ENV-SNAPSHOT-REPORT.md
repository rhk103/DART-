# D-03 P2-R10-C — 롤백 가드 환경 신원 결측·단일 스냅샷·COMMIT 결과 판정 격리 보완 보고서

- 대상: `D-03 v8.40`(`/workspace/downloads/d03-v840-audit-reply-20261230.txt`, 3,126줄, sha256 `7ae6ea5b…`) §13~§14 (`EXT-R9-10`·`EXT-R9-11` + §14.3 권고 필드)
- 범위: **저장소 밖 운영 도구 `scripts/rollback_guard.mjs` 1개 파일 전용** (제품 `parse/*`·`routes/admin/*`·`lib/*`·DDL·`/workspace/dart`·`IAAS` 무수정)
- 기준선: `r9c-1` `/workspace/downloads/d03-p2r9-g-final-integrated-20261230/scripts/rollback_guard.mjs` sha256 `dcbb8f84abd8310d8397d05cce0128e658bcfb2ffd11bfca3163dfaeb4fc523b`
- 결과물: **`r10c-1` sha256 `5909bd0754ea697cc016ace901bda8fbc96468eb4465791430a100d82ccdcfaf`** (1,370 → 1,555줄)
- 실행 환경: 실 PostgreSQL **18.7** (`18.7-1.pgdg13+5`, PGDG 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55463`**, role/db `r10c_test`, 45테이블, Node **v22.14.0**
- 작업장: `/workspace/.tmp/d03_r10c` (완료 후 삭제) · 산출물: `/workspace/downloads/d03-p2r10-c-guard-env-snapshot-20261230/`

---

## 1. 결론

| 항목 | 결과 |
|---|---|
| 교정 전 반례 재현(`r9c-1`) | **RB-56~73 중 결함 재현 16건 확인**(결측 일치 승격·시점 혼합·클라 예외 확정 롤백 오분류·명령 태그 무시·§14.3 구분 필드 부재) |
| 교정 후 표적 시험(`r10c-1`) | **RB-56~73 18/18 PASS** |
| 기존 회귀 | RB-01~16+09b **17/17** · RB-17~34 **18/18** · RB-35~55 **21/21**(합 56) · HT-01~22 **22/22** · H-01~14 **14/14(113/113)** · R6C-01~04 **4/4(34/34)** · 롤백 호환 **22/22** · `IS TRUE` CHECK **10/10**(기존 9/10) |
| 신규 변이 | **MUT-R10C-01~17 17/17 KILLED**, 원본 복원 sha 일치 |
| 경계 | `/workspace/dart` HEAD `2d06f523…` · tree `95eee996…` 무변경(추적 diff 0) · PG `55463` 종료·FREE · 임시 삭제 |

`EXT-R9-11`(BLOCKER)은 두 축 모두 닫혔습니다. ① 결측을 일치로 승격하던 경로(`systemIdentifier` 조회 실패 → `""`, `"" == ""` → `MATCH`)를 폐기하고 `ENV_IDENTITY_UNPROVEN` fail-closed 로 전환했습니다. ② 커밋 후 외부 재확인·결과 불명확 재대조의 여러 조회를 `REPEATABLE READ READ ONLY` 단일 트랜잭션(단일 스냅샷)으로 묶었습니다.

`EXT-R9-10`(MAJOR)은 숫자 코드 일치만으로 서버 거부를 단정하지 않도록, **실제 PostgreSQL ErrorResponse 증거(`severity`+`code`+`file`/`line`/`routine`)** 를 요구하도록 좁혔고, `COMMIT` 응답의 명령 태그가 `COMMIT` 이 아니면 성공을 확정하지 않도록 했습니다. 실 PG18.7 에서 지연 FK/UNIQUE/EXCLUDE/트리거 제약 위반의 서버 응답을 직접 대조했습니다.

---

## 2. 교정 내역 (`r9c-1` → `r10c-1`)

### 2.1 `EXT-R9-11(a)` — 환경 신원 결측의 일치 처리 제거 (fail-closed)

- `readTargetIdentity()`: 조회 실패를 `""`(확인된 빈 값)로 대체하던 경로를 없애고 `systemIdentifier`는 실패 시 **`null`**, `readErrors`에 원인 기록.
- 신규 `compareRequiredIdentity(expected, current)`: 필수 신원 6필드(`database`·`schema`·`table`·`tableOid`·`schemaFingerprint`·`systemIdentifier`)에 대해 3값 판정.

| 상태 | 판정 | 구버전(`r9c-1`) |
|---|---|---|
| 양쪽 확인·일치 | `MATCH` | `MATCH` |
| 확인된 값 상충 | `MISMATCH` | `MISMATCH` |
| **한쪽 결측(null/undefined/"")** | **`ENV_IDENTITY_UNPROVEN`** | `MISMATCH`(신원 `""` 대 `값`) 또는 **결측을 drift 로 기록** |
| **양쪽 결측** | **`ENV_IDENTITY_UNPROVEN`** | **`MATCH` (결함)** |

- 적용 지점 3곳: ① 락 획득 전후 비교 — 상충이면 기존 `TARGET_IDENTITY_CHANGED`(rc 4), 결측이면 신규 **`ENV_IDENTITY_UNPROVEN`(rc 4)** 로 중단(백업 생성·DB 변경 전). ② 커밋 후 외부 재확인 — `identityStatus.verdict`/`code`/`unproven`/`attributes` 로 보고하고 `ok=false` → `COMMITTED_RECHECK_FAILED`(rc 5). ③ COMMIT 불명확 재대조 — `apparentState = ENV_IDENTITY_UNPROVEN`(COMMITTED 단정 금지).
- `restore-backup` 사전 신원 판정(`identityAssessment`, `TARGET_IDENTITY_UNVERIFIED`)은 **기존 계약 유지**(RB-24·RB-33 회귀 PASS) — 이번 변경은 잠금 전후·외부 연결 비교 경로에 한정했습니다.

### 2.2 `EXT-R9-11(b)` — 외부 재확인·재대조의 단일 일관 스냅샷

- `beginConsistentSnapshot()`: `BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY` 후 서버가 보고한 실제 설정(`transaction_isolation`/`transaction_read_only`)을 회수.
- 적용 지점 4곳: `externalVerifyDowngrade`·`externalVerifyRestore`·`reconcileDowngradeOutcome`·`reconcileRestoreOutcome`. 신원 조회 → 봉투 잔여 수 → 대상 행 조회 → (재대조) 전체 행 조회가 모두 **같은 스냅샷**이며, 종료는 `ROLLBACK`(읽기 전용이므로 쓰기 없음).
- 결과 필드 `snapshot = { isolationLevel:"REPEATABLE READ", readOnly:true, singleTransaction:true, beginStatement, serverIsolation:"repeatable read", serverReadOnly:true }` 를 `externalRecheck`·`reconciliation` 양쪽에 기록.

### 2.3 `§14.3` — DB 성공과 운영 증거 완성의 분리 기록

- `externalRecheckVerified` · `commitRecordDurable` · `operationalEvidenceComplete`(+`commitRecordWriteError`) 추가.
- 완료 기록(`<backup>.committed.json`)은 write→`fsync` 성공 여부로 `commitRecordDurable` 을 **실측**합니다. 실패해도 `commitOutcome:"COMMITTED"`·`databaseChanged:true` 는 유지하고, `operationalEvidenceComplete:false` 로 운영 증거 유실을 분리 보고합니다(`commitRecordPath:"failed:<CODE>"`).

### 2.4 `EXT-R9-10` — COMMIT 거부 판정을 서버 응답 증거로 한정

- `serverErrorEvidence(error)`: `severity`·`code`·(`routine`|`file`|`line`)가 모두 있는 경우만 `serverResponse:true`, 부가로 `schema`·`table`·`constraint`·`detail` 기록.
- `serverRejectedCommit(error)` = **`serverResponse` 이고 SQLSTATE 허용목록(9종)** 일 때만 참. 클라이언트·드라이버 수준 예외(허용목록 코드가 같아도 서버 응답 미입증)는 `COMMIT_OUTCOME_UNKNOWN`(rc 5) + 별도 연결 재대조.
- `COMMIT` 응답의 `command` 확인: `COMMIT` 이 아니면 `COMMIT_TAG_MISMATCH` → `COMMIT_OUTCOME_UNKNOWN`(rc 5). 성공 확정(`commitResponseReceived:true`)은 명령 태그가 `COMMIT` 일 때만.
- 결과에 `commitErrorEvidence` 를 추가(downgrade·restore 양쪽) — 운영자가 "서버가 거부했다"와 "클라이언트가 실패했다"를 구분할 수 있게 했습니다.

### 2.5 변경 규모

```
1 file changed (rollback_guard.mjs: 1,370 → 1,555 줄)
r10c-from-r9c.patch  546줄 · git apply --check OK · 적용 결과 sha256 5909bd07… (원본과 바이트 동일)
```

---

## 3. 교정 전 반례 실측 (`r9c-1`, `R10C_PHASE=pre`)

실제 실행 결과(`results/rb-r10c-pre/r10c-rb.json`)에서 확인한 결함입니다.

| ID | 반례 | 교정 전 실제 출력 |
|---|---|---|
| RB-56 | 양쪽 `systemIdentifier` 조회 실패 | **`rc 0 · COMMITTED · dbChanged 2 · rollbackAllowed true`** (결측끼리 일치로 승격, 봉투 0행 다운그레이드 완료) |
| RB-57 | 외부 재확인 연결만 결측 | `MISMATCH`(`systemIdentifier:7725023…!=`), 스냅샷 필드 없음 |
| RB-58 | 봉투 수 조회 뒤 동시 변경(downgrade 재확인) | 봉투 수 0(구 스냅샷) + 행 값 불일치(신 스냅샷)를 결합 → `COMMITTED_RECHECK_FAILED` |
| RB-60 | 신원 조회 뒤 동시 변경(downgrade 재대조) | `rowStates` 가 `original`+`downgraded` 혼합 → `MIXED_OR_UNEXPECTED`(커밋된 상태를 판정 불가로 오보고) |
| RB-67 | 클라이언트 예외(코드 23514, 서버 응답 없음) | **`ROLLED_BACK · dbChanged 0`** — 실제로는 서버가 커밋 완료(봉투 0행) |
| RB-68 | COMMIT 응답 명령 태그 변조 | `COMMITTED · rollbackAllowed true` |
| RB-72 | 완료 기록 fsync 실패(EISDIR) | 구분 필드 자체 없음(`commitRecordDurable`/`operationalEvidenceComplete` undefined) |

---

## 4. 교정 후 표적 시험 — RB-56~73 (18/18 PASS)

| ID | 시험 | 기대·실측 |
|---|---|---|
| RB-56 | 신원 양쪽 결측(락 전후) | `ENV_IDENTITY_UNPROVEN` rc 4 · `dbChanged 0` · DB 무변경 · 백업 미생성 · `attributes.systemIdentifier:"UNVERIFIED"` |
| RB-57 | 외부 재확인 결측 | `identityStatus.verdict=ENV_IDENTITY_UNPROVEN` · `COMMITTED_RECHECK_FAILED` rc 5 · `legacyCompatibilityVerified=false` · 단일 스냅샷 증거 |
| RB-58 | 재확인(다운그레이드) 단일 스냅샷 | 동시 변경 주입에도 `COMMITTED`·`rowValueMismatchIds=[]` · `ext snapshot` 6필드 · SQL 로그 `BEGIN … ROLLBACK` 경계 안 SELECT 8회 |
| RB-59 | 재확인(복원) 단일 스냅샷 | `COMMITTED`·`mismatchIds=[]` · 동시 변경 무영향 |
| RB-60 | 재대조(다운그레이드) 단일 스냅샷 | `apparentState=COMMITTED`·`envelopesAfter 0` · `rowStates` 전건 `downgraded` |
| RB-61 | 재대조(복원) 단일 스냅샷 | `apparentState=COMMITTED`·`envelopesAfter 2` · 전건 `restored` |
| RB-62 | RC-01 실제 지연 FK 위반 | `ROLLED_BACK` rc 1 · `23503` · `routine ri_ReportViolation` · `constraint r10c_fk_guard` |
| RB-63 | RC-02 실제 지연 UNIQUE 위반 | `ROLLED_BACK` rc 1 · `23505` · `_bt_check_unique` |
| RB-64 | 실제 지연 EXCLUDE 위반 | `ROLLED_BACK` rc 1 · `23P01` · `check_exclusion_or_unique_constraint` |
| RB-65 | 지연 트리거 27000 | `ROLLED_BACK` rc 1 · `27000` · `exec_stmt_raise` |
| RB-66 | 23514·44000·23502·23000·23001 | 5종 전건 `ROLLED_BACK` + 서버 증거 · DB 무변경 |
| RB-67 | RC-03 클라이언트 예외(코드 23514) | `COMMIT_OUTCOME_UNKNOWN` rc 5 · `databaseChanged null` · `serverResponse:false` · 재대조 `COMMITTED`/`ROLLED_BACK` 분리 |
| RB-68 | RC-06 명령 태그 불일치 | `COMMIT_TAG_MISMATCH` → `COMMIT_OUTCOME_UNKNOWN` rc 5 · `commitResponseReceived:false`(downgrade·restore) |
| RB-69 | 재대조 신원 결측 | `apparentState=ENV_IDENTITY_UNPROVEN`(≠COMMITTED) · 단일 스냅샷 |
| RB-70 | 실 PG18.7 직렬화 실패(40001) | COMMIT 시점 서버 응답(`PreCommit_CheckForSerializationFailure`, `predicate.c`) · 허용목록 밖 → UNKNOWN 유지 |
| RB-71 | 서버 응답이 있어도 허용목록 밖(55000) | `COMMIT_OUTCOME_UNKNOWN` rc 5 · 재대조 `ROLLED_BACK` — 증거 요구가 과잉 축소되지 않음 |
| RB-72 | §14.3 완료 기록 fsync 실패 | `COMMITTED`·`databaseChanged true` 이되 `commitRecordDurable false`·`operationalEvidenceComplete false`·`commitRecordWriteError:"EISDIR"` |
| RB-73 | §14.3 정상 경로 | `externalRecheckVerified true`·`commitRecordDurable true`·`operationalEvidenceComplete true` · 완료 기록 파일 실재 |

RB-71은 교정 전후 결과가 같은 **비회귀 구분 시험**입니다(`r9c-1`도 55000을 UNKNOWN으로 두었음). 변이 `MUT-R10C-08`(허용목록 검사 제거)을 검출하는 지점입니다.

### 4.1 RC-01~06 대응

| 감사 권고 | 시험 | 결과 |
|---|---|---|
| RC-01 실제 지연 외래키 위반 | RB-62 | 확정 서버 거부(`ROLLED_BACK`) |
| RC-02 실제 지연 유일성 위반 | RB-63 | 확정 서버 거부 |
| RC-03 드라이버 수준 예외, 서버 응답 미입증 | RB-67 | 결과 미확정(UNKNOWN) |
| RC-04 COMMIT 응답 유실 | RB-21·RB-22(회귀) · RB-60·RB-61 | 미확정 유지 + 단일 스냅샷 재대조 |
| RC-05 재대조 연결도 실패 | RB-55(회귀) | 무조건 0건 단정 금지(`UNREACHABLE`) |
| RC-06 종료 명령 태그가 예상과 다름 | RB-68 | 성공 확정 금지(UNKNOWN) |

---

## 5. 회귀 (최종 `r10c-1` sha에서 재실행)

| 시험 | 결과 | 증거 |
|---|---|---|
| `r7c_rb_verify.mjs` (RB-01~16 + RB-09b) | **17/17** | `results/r7c-rb/r7c-rb.json` |
| `r8c_rb_verify.mjs` (RB-17~34) | **18/18** | `results/r8c-rb/r8c-rb.json` |
| `r9c_rb_verify.mjs` (RB-35~55) | **21/21** | `results/r9c-rb/r9c-rb.json` (guardSha256 `5909bd07…`) |
| `r8c_ht_probe.mjs` (HT-01~22) | **22/22** · knownLimitations `["HT-17"]` | `results/ht-r10c.json` |
| `r5c_h_verify.mjs` (H-01~14) | **14/14 · 113/113** · HTTP 141 · egress 0 | `results/h-r10c/r5c-h.json` |
| `r6c_verify.mjs` (R6C-01~04) | **4/4 · 34/34** · HTTP 39 | `results/r6c-r10c/r6c-verify.json` |
| `r7c_rollback_legacy_verify.mjs` (롤백 호환) | **22/22** (HEAD dist + R4-G 실측, HTTP 20) | `results/rollback-r10c/r7c-rollback-legacy.json` |
| `r10c_check_truth.py` (`(...) IS TRUE`) | **10/10** (기존 CHECK 9/10 — `NULL`/`7` 조합 허용) | `results/ext-r7-15-check-truth.json` |

RB 합계 = **56검사 + 신규 18검사 = 74검사** 전건 PASS. 모든 Node 시험은 비루프백 egress preload 차단 하(차단 기록 0건 발생 = 외부 연결 시도 없음), PG는 실행마다 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음.

---

## 6. 신규 변이 — MUT-R10C-01~17 (전건 KILLED)

| 변이 | 내용 | 검출 시험 |
|---|---|---|
| 01 | 양쪽 결측을 MATCH 로 승격 | RB-56 |
| 02 | verdict 계산에서 unproven 무시 | RB-56·57·69 |
| 03 | 락 전후 ENV_IDENTITY_UNPROVEN 차단 비활성 | RB-56 |
| 04 | 재대조 ENV_IDENTITY_UNPROVEN → 다른 상태 흘림 | RB-69 |
| 05 | 단일 스냅샷 BEGIN 제거 | RB-57·58·59·60·61·69·71 |
| 06 | 재확인 ok 에서 신원 MATCH 요구 제거 | RB-57 |
| 07 | 서버 증거 요구 제거(클라 예외 허용목록) | RB-67 |
| 08 | SQLSTATE 허용목록 검사 제거 | RB-71 |
| 09 | COMMIT 명령 태그 확인 제거 | RB-68 |
| 10 | `serverResponse` 를 코드 존재만으로 판정 | RB-67 |
| 11 | `isMissingIdentityValue` 무력화 | RB-56·57·69 |
| 12 | 재대조 스냅샷 가짜 증거(실 BEGIN 없음) | RB-60·61·69·71 |
| 13 | 재확인 스냅샷 가짜 증거 | RB-57·58·59 |
| 14 | `identityStatus.code` 제거 | RB-57·69 |
| 15 | ROLLED_BACK 결과 `commitErrorEvidence` 누락 | RB-62~66 |
| 16 | 완료 기록 내구성 실패를 durable=true 오보고 | RB-72 |
| 17 | `operationalEvidenceComplete` 를 기록 내구성 없이 계산 | RB-72 |

원본 복원: 변이 실행 직후마다 원본 바이트 복원·sha256 재확인, 최종 `originalSha256 == finalSha256 == 5909bd07…`, `restoredIdentical: true` (`results/mutations-r10c-consolidated.json`).

---

## 7. 남은 한계·미검증 (투명 고지)

1. **운영 전환 비원자성**은 그대로입니다(도구 범위 밖). `atomicity.operationalCutover.guaranteed=false`·`requiredControls` 문구를 유지했고, 단일 스냅샷은 "재검증 내부 비일관성"만 닫습니다.
2. `restore-backup` 경로에는 완료 기록 파일이 원래 없어 §14.3의 `commitRecordDurable`/`operationalEvidenceComplete` 를 **downgrade에만** 적용했습니다(복원은 `restoreSucceeded`·`restorationVerified`·`externalRecheck` 로 구분).
3. `identityAssessment()`(restore-backup 사전 신원 대조)는 `UNVERIFIED` 차단이라는 기존 계약을 그대로 두었습니다. 이번 `ENV_IDENTITY_UNPROVEN` 은 락 전후·외부 연결·재대조 경로 전용 코드입니다 — 운영 문서에서 두 코드의 용도를 함께 적어야 합니다.
4. HT-17 은 이전 라운드와 동일하게 알려진 한계(`knownLimitations`)로 남아 있습니다(이번 범위 아님).
5. 40001/40P01 은 실서버 응답이 확인되어도 허용목록 밖이므로 UNKNOWN 유지입니다(감사 §13.2 의 `08007` 계열 판단과 일치).
6. **하네스 위생(투명 고지)**: 롤백 호환 시험을 같은 출력 폴더에서 재실행하면 이전 회차 백업 파일(`rollback-backup-1.json`)이 남아 `BACKUP_EXISTS`(rc 1)로 7건이 실패합니다. 가드가 "기존 백업 덮어쓰기 금지"를 지킨 결과이며, 폴더를 비우고 재실행해 22/22를 확인했습니다. 재현 스크립트는 실행 전 해당 폴더를 지우도록 안내합니다.
7. 계측 산출물의 SQL 로그(`R10C_SQL_LOG`)는 **시험 전용 mock pg** 가 남기는 것으로, 같은 파일이 없는 경우 `snapshot` 필드(서버 보고 값)만으로 단일 트랜잭션 여부를 판별할 수 있습니다.

---

## 8. 재현 방법

작업장(`/workspace/.tmp/d03_r10c`)은 완료 후 삭제했습니다. 재현 시 이 패키지의 `scripts/` 를 같은 경로로 복사하면 스크립트의 하드코딩 경로(`BASE`)를 수정하지 않고 그대로 쓸 수 있습니다.

```bash
mkdir -p /workspace/.tmp/d03_r10c
cp -a <패키지>/scripts /workspace/.tmp/d03_r10c/scripts
mkdir -p /workspace/.tmp/d03_r10c/{logs,results,pgsetup}
BASE=/workspace/.tmp/d03_r10c
python3 $BASE/scripts/setup_pg.py                 # PGDG 18.7 .deb SHA256 대조 + 무루트 전개
bash    $BASE/scripts/build_ref_trees.sh          # dart-head / dart-r4g 기준 트리 빌드
python3 $BASE/scripts/r10c_iso_pg.py init         # 127.0.0.1:55463 · r10c_test · 45테이블

# 교정 전 반례 (r9c-1)
R10C_GUARD=$BASE/scripts/rollback_guard_r9c-1-baseline.mjs R10C_PHASE=pre \
  python3 $BASE/scripts/r10c_iso_runner.py script --tag rb-r10c-pre --file r10c_rb_verify.mjs
# 교정 후 (r10c-1)
R10C_GUARD=$BASE/scripts/rollback_guard.mjs R10C_PHASE=post \
  python3 $BASE/scripts/r10c_iso_runner.py script --tag rb-r10c-post --file r10c_rb_verify.mjs
# 회귀
R7C_GUARD=$BASE/scripts/rollback_guard.mjs R7C_PHASE=post python3 $BASE/scripts/r10c_iso_runner.py script --tag r7c-rb --file r7c_rb_verify.mjs
R7C_GUARD=$BASE/scripts/rollback_guard.mjs R8C_PHASE=post python3 $BASE/scripts/r10c_iso_runner.py script --tag r8c-rb --file r8c_rb_verify.mjs
R9C_GUARD=$BASE/scripts/rollback_guard.mjs R9C_PHASE=post python3 $BASE/scripts/r10c_iso_runner.py script --tag r9c-rb --file r9c_rb_verify.mjs
python3 $BASE/scripts/r10c_iso_runner.py script --tag h-r10c   --file r5c_h_verify.mjs
python3 $BASE/scripts/r10c_iso_runner.py script --tag r6c-r10c --file r6c_verify.mjs
python3 $BASE/scripts/r10c_iso_runner.py script --tag rollback-r10c --file r7c_rollback_legacy_verify.mjs   # 실행 전 폴더 비울 것
node $BASE/scripts/r8c_ht_probe.mjs $BASE/dart/artifacts/api-server/dist/lib/correction-history-snapshot.mjs /tmp/ht.json r10c-1
python3 $BASE/scripts/r10c_check_truth.py
# 변이
python3 $BASE/scripts/run_r10c_mutations.py
```

운영 적용: `scripts/rollback_guard.mjs` 를 `r10c-1`(sha256 `5909bd07…`)로 교체하고, 기존 운영 절차(`--mode check` → `downgrade --backup` → 이전 코드 배포 → `restore-backup`)를 그대로 따릅니다. 가드는 저장소 추적 파일이 아니므로 제품 누적 패치와 별도 전환 단위로 관리해야 합니다(감사 §15).

---

## 9. 산출물 무결성

`SHA256SUMS.txt` — 전 파일 `sha256sum -c` OK.
