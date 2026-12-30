# D-03 P2-R11-B — 롤백 가드 public 스키마 고정·운영 증거 내구성 격리 보완 보고서

- 대상: `D-03 v8.41`(`/workspace/downloads/d03-v841-audit-reply-20261230.txt`, 3,276줄) §13.2~§14.3 — **`EXT-R10-14`(BLOCKER)·`EXT-R10-15`·`EXT-R10-16`·`EXT-R10-17`·`EXT-R10-18`**
- 범위: **저장소 밖 운영 도구 `scripts/rollback_guard.mjs` 1개 파일 전용** (제품 코드 `/workspace/dart` 무변경, `IAAS` 무접촉)
- 기준선: `r10c-1` `/workspace/downloads/d03-p2r10-c-guard-env-snapshot-20261230/scripts/rollback_guard.mjs` sha256 `5909bd0754ea697cc016ace901bda8fbc96468eb4465791430a100d82ccdcfaf`
- 결과물: **`r11b-1` sha256 `ae1c6ffada6f7a6ad20107b581f23d8ae17f86b5e0fc245d68142e8e0199666c`** (1,555 → 1,884 LF, 109,855 B)
- 패치: `r11b-from-r10c.patch` (748줄) · `git apply --check` OK · 적용 결과 sha256 `ae1c6ffa…` (원본과 바이트 동일)
- 실행 환경: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55466`**, role/db `r11b_test`, 45테이블, Node **v22.14.0**
- 가드 회귀 기준 제품 트리: R10-C 라운드와 동일한 **R9-G 통합 트리**(`/workspace/dart` HEAD `2d06f523…` + `cumulative-r9-from-head.patch`, 스냅샷 모듈 `dist/lib/correction-history-snapshot.mjs` = v2 봉투 계약). HEAD·실패·R4-G 트리는 롤백 호환 시험용으로 별도 빌드.
- 작업장: `/workspace/.tmp/d03_r11b` (완료 후 삭제) · 산출물: `/workspace/downloads/d03-p2r11-b-guard-public-durability-20261230/`

---

## 1. 결론

| 항목 | 결과 |
|---|---|
| 교정 전 반례 재현(`r10c-1`) | **RB-74~87 14/14 결함 재현**(신원 조회·advisory lock 이 `current_schema()` 를 사용해 `audit_fixture` 동명 테이블을 MATCH 확인한 채 public 을 변경, check 기동 허가 오보고, 스냅샷 관측 불일치/실패에도 재확인 성공, 완료 기록 fsync·재읽기·충돌 처리 부재, 증거 미완료 rc 0·기동 허가) |
| 교정 후 표적 시험(`r11b-1`) | **RB-74~87 14/14 PASS** (실 PG18.7 55466) |
| 기존 회귀 | RB-01~16+09b **17/17** · RB-17~34 **18/18** · RB-35~55 **21/21** · RB-56~73 **18/18**(합 **74/74**) · H-01~14 **14/14(113/113)** · R6C-01~04 **4/4(34/34)** · 롤백 호환 **22/22** · HT-01~22 **22/22** · `IS TRUE` CHECK **10/10**(기존 9/10) |
| 신규 변이 | **MUT-R11B-01~19 19/19 KILLED**, 실행 전후 원본 복원 sha 일치 |
| 경계 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…` 무변경 · `IAAS` 무접촉 · PG `55466` 종료·FREE(`postmaster.pid` 없음) · 임시 작업장 삭제 |

`EXT-R10-14`(BLOCKER)는 단일 상수 `TARGET = {schema:"public", table:"dart_disclosure_extraction_corrections"}` 하나에서 DML 대상·스키마 이름·OID·열·schemaFingerprint·백업/재확인 대상·advisory lock 식별을 모두 파생하도록 통일했습니다. `search_path` 가 `audit_fixture` 를 먼저 가리키는 연결에서도 신원·락이 public 테이블 기준으로 판정되고, 실제로 public 만 변경되며 동명 fixture 테이블은 무접촉임을 `pg_locks` 관측까지 포함해 실측했습니다.

`EXT-R10-15~18` 도 함께 닫았습니다. check 모드의 관찰 결과와 배포 대상 환경 동일성을 분리 보고하고, 스냅샷은 요청값과 서버 관측값을 나눠 `snapshotConsistencyConfirmed` 를 판정에 반영하며, COMMIT 완료 기록은 백업과 같은 내구성 절차(O_EXCL → 쓰기 → 파일 fsync → 부모 디렉터리 fsync → 재읽기 바이트/sha256/필드 대조)를 따릅니다. 운영 증거가 미완성인 `COMMITTED` 는 이제 **rc 0 이 아니라 신규 rc 6** 으로 종료하고 `legacyCodeStartAllowed=false`·`operationalCutoverReady=false` 로 보고합니다.

---

## 2. 교정 내역 (`r10c-1` → `r11b-1`)

### 2.1 `EXT-R10-14` (BLOCKER) — public 스키마 단일 기준

- `TARGET = Object.freeze({ schema: "public", table: "dart_disclosure_extraction_corrections" })`, `TABLE = ${TARGET.schema}.${TARGET.table}` 신설. DML(`LOCK TABLE`·`SELECT`·`UPDATE`)·백업 대상은 이 `TABLE` 을 그대로 사용.
- `readTargetIdentity()`:
  - OID 조회: `WHERE n.nspname = $1 AND c.relname = $2` (params `[TARGET.schema, TARGET.table]`) — `current_schema()` 제거.
  - 열 조회: `WHERE table_schema = $1 AND table_name = $2` (params `[TARGET.schema, TARGET.table]`) — `current_schema()` 제거.
  - 반환 `schema: TARGET.schema`, `table: TARGET.table`, `tablePresent` 추가 → `TARGET_TABLE_ABSENT` 판정 근거.
  - `current_schema()`·`current_setting('search_path')` 는 **관측 진단 필드**(`currentSchemaObserved`·`searchPathObserved`)로만 기록하고 어떤 판정에도 쓰지 않는다.
  - `schemaFingerprint` 형식 `{table, columns}` 유지(기존 `r10c-1` 백업과 호환).
  - OID/열 조회 실패를 `readErrors.table/columns` 로 흡수(예외로 프로세스가 죽지 않고 JSON 으로 차단).
- `acquireWriteGate()`: advisory lock 키를 `hashtext(current_database() || ':' || $1::text)` + `[TARGET.schema]` 로 변경. `current_schema()='public'` 인 정상 환경에서는 기존과 같은 키(호환), `search_path` 오염 시에도 public 기준 키로 직렬화.
- `verifyExternalIdentity()`: 진단용 `current` 에 `currentSchemaObserved`·`searchPathObserved` 포함.
- 대상 테이블 부재(`tableOid === null`): downgrade·restore-backup·check 모두 **`TARGET_TABLE_ABSENT` rc 4** 로 DB 변경·백업·`BEGIN` 전에 차단(이전에는 fixture 유무에 따라 42P01 로 늦게 실패하거나 check 가 스택트레이스로 죽었음).

### 2.2 `EXT-R10-15` — check 모드의 관찰과 환경 동일성 분리

check 결과에서 아래를 분리합니다(기존 `remainingV2Count`·`summary`·`rollbackAllowed`·`rollbackAllowedScope`·`atomicity` 는 유지, 종료코드도 기존 0 관찰 여유 / 2 봉투 잔존 유지 — 단순 조회용):

| 필드 | 의미 |
|---|---|
| `observedEnvelopeCount` / `remainingV2Count` | 이번 연결이 읽은 public 대상의 봉투 수(관찰) |
| `dataCompatibleWithLegacyCode` (`legacyCompatible`) | 관측 대상 내부의 데이터가 구버전과 호환되는지(관찰) |
| `deploymentTargetIdentityMatch: "UNVERIFIED"` / `deploymentTargetIdentityVerified: false` | 승인 기준 신원이 없어 배포 대상 환경과 같다는 입증은 불가 |
| `legacyCompatibilityVerified: false` | 환경 동일성이 입증되지 않은 상태에서의 호환 '검증' 주장 금지 |
| `legacyCodeStartAllowed: false` | check 단독으로 구버전 기동을 허가하지 않는다(항상 false) |
| `operationalCutoverComplete: false` / `operationalCutoverReady: false` / `operationalEvidenceComplete: false` | 운영 전환 완료 주장 금지 |
| `identityStatus: { verdict: "UNVERIFIED", code: "CHECK_MODE_NO_APPROVED_REFERENCE_IDENTITY", attributes: {필드별 OBSERVED/UNVERIFIED}, … }` | 이전 `NOT_APPLICABLE` 대체 |

### 2.3 `EXT-R10-16` — 스냅샷 요청값과 서버 관측값 분리

- `beginConsistentSnapshot()` 반환: `snapshotRequested {isolationLevel, readOnly, singleTransaction, statement}` · `snapshotBeginAccepted` · `snapshotBeginError` · `snapshotServerSettingsVerified`(서버 관측이 `repeatable read` + `read only` 일 때만 true) · `snapshotConsistencyConfirmed`(= BEGIN 수락 && 서버 설정 확인) · `snapshotSettingsError` · `serverIsolation`/`serverReadOnly`(관측값). 하위 호환 별칭 `isolationLevel/readOnly/singleTransaction/beginStatement` 는 **요청값**임을 주석으로 명시.
- `externalVerifyDowngrade` / `externalVerifyRestore`: `ok` 에 `snapshotConsistencyConfirmed === true` 를 추가하고 `snapshotConsistencyConfirmed` 를 결과에 기록. 서버 관측 설정 불일치·설정 조회 실패 시 `externalRecheckVerified=false` → `COMMITTED_RECHECK_FAILED` rc 5.
- `reconcileDowngradeOutcome` / `reconcileRestoreOutcome`: `snapshotConsistencyConfirmed` 기록, 미확정이면 `apparentState = "SNAPSHOT_NOT_CONFIRMED"` (COMMITTED/ROLLED_BACK 단정 금지).
- 실제 PG 에서 설정 조회가 SQL 오류로 실패하면 트랜잭션이 aborted 되어 후속 조회가 실패하고 `UNREACHABLE` 로 남는다. 어댑터 수준 오류(서버 tx 는 살아 있으나 확인값 미확보)는 시험 전용 mock pg 로 별도 확인(RB-83).

### 2.4 `EXT-R10-17` — 완료 기록 내구성

- `writeCommitRecordDurable(path, recordText, expectedFields)` 신설:
  1) `O_WRONLY|O_CREAT|O_EXCL` 배타 생성 — 기존 완료 기록이 있으면 `COMMIT_RECORD_EXISTS` 로 거부(덮어쓰기 금지, 기존 파일 보존)
  2) 전체 쓰기(`COMMIT_RECORD_WRITE_FAILED`)
  3) `fsync` 파일(`COMMIT_RECORD_FSYNC_FAILED`)
  4) `fsync` 부모 디렉터리(`fsyncDirectory(dir, "commit-record")` — `COMMIT_RECORD_DIR_OPEN_FAILED`/`COMMIT_RECORD_DIR_FSYNC_FAILED`/`COMMIT_RECORD_DIR_FSYNC_UNSUPPORTED`; 기존 백업용 `BACKUP_DIR_*` 코드·문구는 그대로 보존)
  5) 재읽기 검증 — 바이트 동일성(`COMMIT_RECORD_READBACK_MISMATCH`) · sha256(`…_SHA_MISMATCH`) · JSON(`…_INVALID_JSON`) · 필수 필드 `commitOutcome/backupSha256/backupPath/toolVersion`(`COMMIT_RECORD_READBACK_FIELD_MISMATCH`)
  - 모든 단계 성공 시에만 `commitRecordDurable=true`. 실패 시 **이번 호출이 만든 파일만** 제거(`commitRecordRemoved` 기록). 실패 단계·코드는 `commitRecordStage`·`commitRecordWriteError`·`commitRecordVerification` 에 남긴다.
- 결과에 `commitRecordSha256`·`commitRecordBytes`·`commitRecordStage`·`commitRecordVerification {created, fileWrite, fileFsync, dirFsync, dirFsyncDetail, readBackVerified, fieldsVerified, bytes}` 추가. 정상 경로의 파일 sha256 = `commitRecordSha256` 임을 시험에서 대조(RB-84).
- `ROLLBACK_GUARD_TEST_FAULT` 토큰 추가: `commit-record-fsync-fail`·`commit-record-write-enospc`·`commit-record-dir-open-fail`·`commit-record-dir-fsync-fail`·`commit-record-dir-fsync-unsupported`·`commit-record-readback-corrupt`.

### 2.5 `EXT-R10-18` — DB 성공·데이터 호환·운영 증거·운영 전환 준비 분리 + rc 6

- downgrade 최종 결과(COMMITTED / COMMITTED_RECHECK_FAILED 공용 구조):

| 필드 | COMMITTED(증거 완성) | COMMITTED(증거 미완성) | COMMITTED_RECHECK_FAILED | COMMIT_OUTCOME_UNKNOWN | ROLLED_BACK |
|---|---|---|---|---|---|
| `databaseOperationSucceeded` | true | true | true | null | false |
| `dataCompatibleWithLegacyCode` | true/false(관측) | true/false(관측) | null | null | null |
| `operationalEvidenceComplete` | true | false | false | false | false |
| `operationalCutoverReady` | **false**(항상) | false | false | false | false |
| `operationalCutoverPrerequisitesMet` | true(호환+증거) | false | false | false | false |
| `legacyCodeStartAllowed` | legacyCompatible && 증거 | **false** | false | false | false |
| `exitCodeMeaning` | `COMMITTED_OPERATIONAL_EVIDENCE_COMPLETE` | `COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE` | `COMMITTED_RECHECK_FAILED` | — | — |
| 종료코드 | **0** | **6 (신규)** | 5 | 5 | 1 |

- `operationalCutoverReady` 는 항상 false 이며 `operationalCutoverNote` 로 "가드 단독으로 운영 전환 준비를 선언하지 않는다(별도 통제 확인 필요)"를 명시. `operationalCutoverPrerequisitesMet` 는 가드 관찰 조건(DB 호환·외부 재확인·운영 증거 완성)만 뜻한다.
- restore-backup 도 `databaseOperationSucceeded`·`dataCompatibleWithLegacyCode`·`operationalEvidenceComplete(=recheckOk)`·`operationalCutoverReady(false)`·`operationalCutoverPrerequisitesMet` 추가(완료 기록 파일은 원래 없고 외부 재확인·재검증이 증거). restore 의 `legacyCodeStartAllowed` 계약(legacyCompatible)과 종료코드(0/5)는 유지.
- 헤더 종료코드 주석에 `6 COMMITTED(외부 재확인 성공) 이되 운영 증거(완료 기록) 미완성 — DB 변경은 존재, 구버전 기동·전환 보류` 추가.

### 2.6 변경 규모

```
1 file changed (rollback_guard.mjs: 1,555 → 1,884 줄 · 109,855 B)
r11b-from-r10c.patch 748줄 · git apply --check OK · 적용 결과 sha256 ae1c6ffa… (원본과 바이트 동일)
```

---

## 3. 교정 전 반례 실측 (`r10c-1`, `R10C_PHASE=pre`, `results/rb-r11b-pre/r11b-rb.json`)

`search_path` 오염은 시험 전용 mock pg(실 `pg.Client` 상속)가 가드 연결의 첫 질의 전에 실제 `SET search_path TO audit_fixture, public` 을 실행해 만든다(서버는 실제 PG18.7). `audit_fixture` 에는 public 과 동명인 `dart_disclosure_extraction_corrections` 표지 봉투 행 1건이 있다.

| ID | 반례 | 교정 전 `r10c-1` 실제 출력 |
|---|---|---|
| RB-74 | ENV-01 기본 search_path=public | 정상(기준선 회귀): `rc 0 · COMMITTED · dbChanged 2 · schema public` |
| RB-75 | ENV-02/03 search_path=audit_fixture 우선 + 동명 테이블 | **`rc 0 · COMMITTED · dbChanged 2` 이나 `targetIdentity.schema="audit_fixture"`·`tableOid=fixture OID`·재확인 `MATCH`(fixture 기준), advisory lock 키 `:audit_fixture`(`fixture_key=true`) — 실제로는 public 테이블을 변경, fixture 무접촉** |
| RB-76 | ENV-04 두 테이블 열 구조 동일 | `targetIdentity.schema="audit_fixture"`·`tableOid=fixture OID`(public OID 아님), `schemaFingerprint` 동일 → OID·스키마 구분 없이 fixture 를 대상으로 통과 |
| RB-77 | ENV-05 fixture 완전·public 에 `reason` 열 없음 | fixture 열로 `missingRequiredColumns=[]` → 통과 뒤 public `SELECT` 에서 `42703 column "reason" does not exist` 로 늦게 실패 |
| RB-78 | ENV-06 최초 연결 public·외부 재확인 연결 search_path=audit_fixture | 외부 연결이 fixture 테이블과 비교해 `MISMATCH` → 정상 대상을 `COMMITTED_RECHECK_FAILED rc 5` 로 차단 |
| RB-79 | ENV-07 public 업무 테이블 부재 | downgrade: fixture OID·schema=audit_fixture 를 신원으로 읽은 뒤 `LOCK TABLE public…` 에서 `42P01` rc 1 / check: JSON 없이 스택트레이스와 rc 1 |
| RB-80 | EXT-R10-15 check(봉투 0, search_path 오염) | **`rc 0 · legacyCompatibilityVerified=true · legacyCodeStartAllowed=true · identityStatus.verdict="NOT_APPLICABLE" · targetIdentity.schema="audit_fixture"`** |
| RB-81 | EXT-R10-15 check(봉투 2) | `rc 2 · legacyCompatibilityVerified=true · identityStatus.verdict="NOT_APPLICABLE"` |
| RB-82 | EXT-R10-16 서버 관측 격리수준 `read committed` / 읽기전용 `off` | 두 경우 모두 **`rc 0 · COMMITTED · externalRecheck.ok=true`**(관측값을 판정에 반영하지 않음) |
| RB-83 | EXT-R10-16 스냅샷 설정 조회 실패 / 재대조 스냅샷 미확정(`off`) | 설정 조회 실패에도 `rc 0 · COMMITTED · ok=true`(`serverIsolation=null`), 재대조 `apparentState="COMMITTED"` |
| RB-84 | EXT-R10-17 정상 완료 기록 | `commitRecordDurable=true` 이나 `commitRecordVerification`/`commitRecordSha256` 없음(디렉터리 fsync·재읽기 증거 없음) |
| RB-85 | EXT-R10-17 완료 기록 실패 4종 | 디렉터리 fsync·파일 fsync·재읽기 손상 주입 모두 무시하고 **`rc 0 · durable=true`**, 기존 완료 기록은 O_TRUNC 로 **덮어씀**(원본 소실) |
| RB-86 | EXT-R10-18 완료 기록 생성 불가(EISDIR) | **`rc 0 · COMMITTED · operationalEvidenceComplete=false · legacyCodeStartAllowed=true`** |
| RB-87 | EXT-R10-18 상태 분리 계약 | 정상 `rc 0`, 재확인 실패 조건(관측 불일치)도 `rc 0 · COMMITTED`, restore `rc 0` — 신규 분리 필드 부재 |

---

## 4. 교정 후 표적 시험 — RB-74~87 (14/14 PASS, `results/rb-r11b-post/r11b-rb.json`)

| ID | 시험 | 기대·실측 요지 |
|---|---|---|
| RB-74 | ENV-01 기본 경로 | `rc 0 · COMMITTED · dbChanged 2` · `targetIdentity.schema="public"`·`tableOid=public OID`·`currentSchemaObserved="public"` · 재확인 `current.schema="public"`·`MATCH` · `commitRecordDurable=true`·`operationalEvidenceComplete=true`·`databaseOperationSucceeded=true`·`dataCompatibleWithLegacyCode=true`·`operationalCutoverReady=false`·`operationalCutoverPrerequisitesMet=true`·`legacyCodeStartAllowed=true`·`exitCodeMeaning=COMMITTED_OPERATIONAL_EVIDENCE_COMPLETE` |
| RB-75 | ENV-02/03 오염 + 동명 테이블 | `rc 0 · COMMITTED` · `targetIdentity.schema="public"`·`tableOid=public OID`·`currentSchemaObserved="audit_fixture"`·`searchPathObserved` 에 `audit_fixture` · `lockedIdentity` 동일 public · 재확인 `MATCH`·`current.schema="public"`·`tableOid=public OID` · **`pg_locks` 관측 advisory lock 은 `public_key=true`·`fixture_key=false`**(락 보유 1.4s 중 실측) · public 봉투 0 · fixture 행/지문 동일(무접촉) |
| RB-76 | ENV-04 동일 열 구조 | `schema="public"`·`tableOid=public OID ≠ fixture OID` · `schemaFingerprint` 동일값이라도 재확인 `attributes.schema/tableOid="MATCH"`·`current.tableOid=public OID` · `rc 0` |
| RB-77 | ENV-05 열 구조 상이 | `rc 1 · error="target table missing required columns"`·`targetIdentity.schema="public"`·`missingRequiredColumns=["reason"]`·`NOT_STARTED`·DB 무변경·백업 미생성 |
| RB-78 | ENV-06 연결별 검색 경로 상이 | `rc 0 · COMMITTED` · 메인·외부 모두 `schema="public"`·`tableOid=public OID` · 외부 `currentSchemaObserved="audit_fixture"` 인데도 `MATCH` · public 봉투 0·fixture 봉투 1 유지 |
| RB-79 | ENV-07 대상 테이블 부재 | downgrade `rc 4 · TARGET_TABLE_ABSENT`·`tableOid=null`·`tablePresent=false`·`NOT_STARTED`·`dbChanged 0`·백업 미생성 · check 도 `rc 4 · TARGET_TABLE_ABSENT` |
| RB-80 | EXT-R10-15 check(봉투 0, 오염) | `rc 0` · `observedEnvelopeCount=0`·`dataCompatibleWithLegacyCode=true`·`legacyCompatible=true` · `deploymentTargetIdentityMatch="UNVERIFIED"`·`legacyCompatibilityVerified=false`·`legacyCodeStartAllowed=false`·`operationalCutoverComplete=false`·`operationalCutoverReady=false` · `identityStatus.verdict="UNVERIFIED"`·`code="CHECK_MODE_NO_APPROVED_REFERENCE_IDENTITY"` · `targetIdentity.schema="public"`·`tableOid=public OID`·`currentSchemaObserved="audit_fixture"` · `rollbackAllowed=true` |
| RB-81 | EXT-R10-15 check(봉투 2) | `rc 2`·`observedEnvelopeCount=2`·`summary.envelopeRows=2`·`dataCompatibleWithLegacyCode=false`·`deploymentTargetIdentityMatch="UNVERIFIED"`·`legacyCompatibilityVerified=false`·`legacyCodeStartAllowed=false`·`rollbackAllowed=false`·`identityStatus.verdict="UNVERIFIED"` |
| RB-82 | EXT-R10-16 관측 불일치 2종 | 격리수준 `read committed`·읽기전용 `on` / `repeatable read`·읽기전용 `off`: 각각 `rc 5 · COMMITTED_RECHECK_FAILED`·`externalRecheckVerified=false`·`ext.ok=false` · `snapshot.snapshotRequested={isolationLevel:"REPEATABLE READ", readOnly:true,…}` · `snapshotBeginAccepted=true`·`snapshotServerSettingsVerified=false`·`snapshotConsistencyConfirmed=false`·`serverIsolation/serverReadOnly`=관측값 · `identityStatus.verdict="MATCH"`·DB 는 실제 변경(봉투 0)·`legacyCodeStartAllowed=false` |
| RB-83 | EXT-R10-16 설정 조회 실패 + 재대조 | (a) `rc 5 · COMMITTED_RECHECK_FAILED`·`snapshotServerSettingsVerified=false`·`snapshotConsistencyConfirmed=false`·`snapshotSettingsError` 문자열·`serverIsolation=null` · (b) COMMIT 불명확 재대조: `rc 5 · COMMIT_OUTCOME_UNKNOWN`·`apparentState="SNAPSHOT_NOT_CONFIRMED"`(≠COMMITTED)·`recon.snapshotConsistencyConfirmed=false`·`serverReadOnly=false` |
| RB-84 | EXT-R10-17 정상 완료 기록 | `rc 0`·`commitRecordDurable=true`·`commitRecordWriteError=null`·`commitRecordStage=null` · `commitRecordVerification {created:true, fileWrite:true, fileFsync:true, dirFsync:"ok", readBackVerified:true, fieldsVerified:true}` · `commitRecordSha256` = 실제 파일 sha256 · `commitRecordBytes` 일치 · 기록 JSON `commitOutcome=COMMITTED`·`backupSha256`·`backupPath`·`toolVersion=r11b-1` 일치 |
| RB-85 | EXT-R10-17 실패 4종 | (a) `commit-record-dir-fsync-fail`: `rc 6`·`COMMIT_RECORD_DIR_FSYNC_FAILED`·stage `dir-fsync` · (b) `commit-record-fsync-fail`: `COMMIT_RECORD_FSYNC_FAILED`·`file-fsync` · (c) `commit-record-readback-corrupt`: `COMMIT_RECORD_READBACK_MISMATCH`·`readback` — 셋 다 `created=true`·`removed=true`·파일 미존재·`operationalEvidenceComplete=false`·`legacyCodeStartAllowed=false`·`operationalCutoverReady=false`·`externalRecheckVerified=true`·`databaseOperationSucceeded=true`·`dataCompatibleWithLegacyCode=true` · (d) 기존 기록 존재: `rc 6`·`COMMIT_RECORD_EXISTS`·stage `create`·`created=false`·`removed=false`·원본 파일 내용 `ORIGINAL-SENTINEL-CONTENT` 보존 |
| RB-86 | EXT-R10-18 증거 미완료 COMMITTED(EISDIR) | **`rc 6`**·`commitOutcome="COMMITTED"`·`databaseChanged=true`·`dbChanged=2`·`externalRecheckVerified=true` · `databaseOperationSucceeded=true`·`dataCompatibleWithLegacyCode=true`·`operationalEvidenceComplete=false`·`commitRecordDurable=false`·`legacyCodeStartAllowed=false`·`operationalCutoverReady=false`·`operationalCutoverPrerequisitesMet=false`·`operationalCutoverComplete=false`·`rollbackAllowed=true`·`exitCodeMeaning="COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE"`·`commitRecordWriteError="COMMIT_RECORD_EXISTS"`·`commitRecordPath="failed:…"`·봉투 0 |
| RB-87 | EXT-R10-18 상태 분리 계약 | 정상: `rc 0`·`databaseOperationSucceeded=true`·`dataCompatibleWithLegacyCode=true`·`operationalEvidenceComplete=true`·`operationalCutoverReady=false`·`operationalCutoverPrerequisitesMet=true`·`legacyCodeStartAllowed=true` · 재확인 실패: `rc 5`·`COMMITTED_RECHECK_FAILED`·`databaseOperationSucceeded=true`·`dataCompatibleWithLegacyCode=null`·증거/준비/기동허가 false · restore: `rc 0`·`databaseOperationSucceeded=true`·`dataCompatibleWithLegacyCode=false`(봉투 2 복원)·`operationalEvidenceComplete=true`·`operationalCutoverReady=false`·`legacyCodeStartAllowed=false` |

---

## 5. 회귀 (최종 `r11b-1` sha 에서 재실행, R9-G 기준 트리)

| 시험 | 결과 | 증거 |
|---|---|---|
| `r7c_rb_verify.mjs` (RB-01~16 + RB-09b) | **17/17** | `results/r7c-rb/r7c-rb-post.json` |
| `r8c_rb_verify.mjs` (RB-17~34) | **18/18** | `results/r8c-rb/r8c-rb.json` |
| `r9c_rb_verify.mjs` (RB-35~55) | **21/21** | `results/r9c-rb/r9c-rb.json` |
| `r10c_rb_verify.mjs` (RB-56~73) | **18/18** | `results/r10c-rb/r10c-rb.json` (RB-72 는 §7-1 계약 변경으로 기대값 rc 6 갱신) |
| `r5c_h_verify.mjs` (H-01~14) | **14/14 · 113/113** · HTTP 141 · egress 0 | `results/h-r11b/r5c-h.json` |
| `r6c_verify.mjs` (R6C-01~04) | **4/4 · 34/34** · HTTP 39 | `results/r6c-r11b/r6c-verify.json` |
| `r7c_rollback_legacy_verify.mjs` (롤백 호환) | **22/22** · HTTP 20 | `results/rollback-r11b/r7c-rollback-legacy.json` |
| `r8c_ht_probe.mjs` (HT-01~22) | **22/22** · knownLimitations `["HT-17"]` | `results/ht-r11b/ht.json` |
| `r10c_check_truth.py` (`(...) IS TRUE`) | **10/10** (기존 CHECK 9/10) | `results/ext-r7-15-check-truth.json` |

RB 합계 = **74(RB-01~73) + 14(RB-74~87) = 88검사** 전건 PASS. 모든 Node 시험은 비루프백 egress preload 차단 하(차단 기록 0건 = 외부 연결 시도 없음), PG 는 실행마다 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · `portFree: true`.

---

## 6. 신규 변이 — MUT-R11B-01~19 (19/19 KILLED, `results/mutations-r11b-consolidated.json`)

| 변이 | 내용 | 검출 시험 |
|---|---|---|
| MUT-R11B-01 | EXT-R10-14: 테이블 OID 조회를 `current_schema()` 로 되돌림 | RB-75·76·78·79·80 |
| MUT-R11B-02 | EXT-R10-14: 열 조회를 `current_schema()` 로 되돌림 | RB-77 |
| MUT-R11B-03 | EXT-R10-14: 신원 `schema` 필드를 관측 `current_schema()` 로 | RB-75·76·77·78·79·80 |
| MUT-R11B-04 | EXT-R10-14: advisory lock 키를 `current_schema()` 로 되돌림 | RB-75 (`pg_locks` 관측) |
| MUT-R11B-05 | EXT-R10-15: check `legacyCodeStartAllowed` 를 데이터 호환만으로 | RB-80 |
| MUT-R11B-06 | EXT-R10-15: check `identityStatus.verdict="NOT_APPLICABLE"` | RB-80·81 |
| MUT-R11B-07 | EXT-R10-15: check `legacyCompatibilityVerified=true` | RB-80·81 |
| MUT-R11B-08 | EXT-R10-16: 서버 관측 설정 검증을 null 여부만으로 완화 | RB-82·83·87 |
| MUT-R11B-09 | EXT-R10-16: 외부 재확인 ok 에서 `snapshotConsistencyConfirmed` 요구 제거 | RB-82·83·87 |
| MUT-R11B-10 | EXT-R10-16: 재대조 `SNAPSHOT_NOT_CONFIRMED` 게이트 제거 | RB-83 |
| MUT-R11B-11 | EXT-R10-16: BEGIN 스냅샷을 항상 confirmed=true 로 승격 | RB-82·83·87 |
| MUT-R11B-12 | EXT-R10-17: 완료 기록 부모 디렉터리 fsync 생략 | RB-85 |
| MUT-R11B-13 | EXT-R10-17: 완료 기록 재읽기·sha256·필드 대조 생략 | RB-85 |
| MUT-R11B-14 | EXT-R10-17: 완료 기록 O_EXCL → O_TRUNC 덮어쓰기 | RB-85 |
| MUT-R11B-15 | EXT-R10-17: 완료 기록 실패를 `commitRecordDurable=true` 로 | RB-85·86 |
| MUT-R11B-16 | EXT-R10-18: 증거 미완료 COMMITTED 의 rc 6 제거(rc 0) | RB-85·86 |
| MUT-R11B-17 | EXT-R10-18: downgrade `legacyCodeStartAllowed` 에서 증거 요구 제거 | RB-85·86 |
| MUT-R11B-18 | EXT-R10-14: downgrade `TARGET_TABLE_ABSENT` 차단 비활성 | RB-79 |
| MUT-R11B-19 | EXT-R10-18: 준비 조건 충족 시 `operationalCutoverReady=true` | RB-74·87 |

원본 복원: 변이마다 실행 직후 원본 바이트 복원·sha256 재확인, 최종 `originalSha256 == finalSha256 == ae1c6ffa…`, `restoredIdentical: true`.

---

## 7. 남은 한계·계약 변경·미검증 (투명 고지)

1. **RB-72 기대값 계약 변경(EXT-R10-18)**: `r10c_rb_verify.mjs` 사본의 RB-72 post 기대를 `rc 0` → `rc 6` 및 분리 필드 확인으로 갱신했습니다. 기존 패키지의 원본 스크립트와 기준선 `r10c-1` 은 변경하지 않았고, pre 단계에서는 이전 동작(rc 0·필드 부재)을 그대로 재현합니다. 상위 전환 절차는 **rc 0 만 성공**으로, rc 6 은 "DB COMMIT·외부 재확인 성공, 운영 증거 미완성 — 구버전 기동·전환 보류"로 소비해야 합니다.
2. **`operationalCutoverReady` 는 항상 false** 입니다. 가드는 관찰 조건 충족 여부(`operationalCutoverPrerequisitesMet`)만 보고하고, 운영 전환 완료·기동 최종 결정은 기존 `atomicity.operationalCutover.requiredControls`(드레인·작성자 확인·중단 방지 등)와 승인 절차의 몫입니다(EXT-R9-12 운영 전환 비원자성 유지).
3. **check 모드 종료코드는 기존 0/2 유지**(단순 조회 결과: 0 관찰 여유, 2 봉투 잔존). `legacyCodeStartAllowed` 는 항상 false 이므로 rc 0 만으로 기동을 허가하지 않는다는 소비자 계약이 필요합니다.
4. **restore-backup** 은 완료 기록 파일이 없는 경로라 `operationalEvidenceComplete = recheckOk`(외부 재확인·재검증)로 정의했고 `legacyCodeStartAllowed` 계약(legacyCompatible)과 종료코드(0/5)는 유지했습니다.
5. **기존 백업 호환**: `schemaFingerprint` 형식(`{table, columns}`) 유지. `r10c-1` 이 만든 정상 백업(`target.schema="public"`)은 그대로 복원 판정됩니다. 단 `r10c-1` 이 search_path 오염 상태에서 잘못 생성한 백업(`target.schema="audit_fixture"`)은 이제 `restore-backup` 신원 대조에서 `MISMATCH` 로 차단됩니다(의도).
6. **advisory lock 키**: 정상 `current_schema()='public'` 환경에서는 기존 키와 동일 문자열(`db:public`)로 호환되며, 오염 시에만 public 기준으로 교정됩니다.
7. **서버 관측 스냅샷 설정 조회 실패**는 실제 PG 에서는 SQL 오류 시 트랜잭션이 aborted 되어 후속 조회도 실패합니다. 클라이언트 어댑터 수준에서 오류가 나거나 잘못된 값이 반환되는 경우는 시험 전용 mock pg 로 확인했고, 두 경우 모두 `externalRecheckVerified=false`(rc 5) 또는 `apparentState="SNAPSHOT_NOT_CONFIRMED"` 로 닫힙니다.
8. **하네스 조정(투명 고지)**: ① `r8c_rb_verify.mjs` RB-25 의 별도 격리 DB 생성 클러스터 경로/포트는 이전 패키지 값(`/workspace/.tmp/d03_r10g/run:55464`, role `r10g_test`)이 박혀 있어 이번 라운드(`/workspace/.tmp/d03_r11b/run:55466`, `r11b_test`)로 사본에서 치환했습니다. ② 회귀 기준 제품 트리는 R10-C 라운드와 같은 R9-G 통합 트리입니다. R10-G 통합 트리(R10-B v3 봉투 전환 포함)를 기준으로 하면 H-13·R6C-01~03 등 v2 계약 시험이 신규 실패합니다(감사 v8.41 §12 의 신규 실패 16건과 같은 원인 계열이며, 이번 가드 단독 라운드 범위 밖). ③ RB-75 의 `pg_locks` 관측은 `ROLLBACK_GUARD_TEST_HOLD_MS=1400` 보유 창 안에서 40ms 간격 폴링합니다.
9. **범위 밖 미해결(감사 v8.41 의 다른 항목)**: `EXT-R10-01~13`·`EXT-R10-19`(게이트 판정기·R10-A/B 제품 코드·기존 변이 영향도 매트릭스 등)는 이번 가드 단독 라운드에서 다루지 않았습니다.
10. `check` 의 `identityStatus.attributes` 는 각 필수 필드가 관측되었는지(`OBSERVED`)와 결측(`UNVERIFIED`)만 보여줍니다. 승인 기준 신원과의 비교는 상위 절차가 `--environment`·별도 기준으로 해야 합니다.

---

## 8. 재현 방법

작업장(`/workspace/.tmp/d03_r11b`)은 완료 후 삭제했습니다. 재현 시 이 패키지의 `scripts/` 를 같은 경로로 복사하면 하드코딩 경로(`BASE=/workspace/.tmp/d03_r11b`, 포트 55466)를 수정하지 않고 그대로 쓸 수 있습니다.

```bash
mkdir -p /workspace/.tmp/d03_r11b
cp -a <패키지>/scripts /workspace/.tmp/d03_r11b/scripts
mkdir -p /workspace/.tmp/d03_r11b/logs /workspace/.tmp/d03_r11b/results /workspace/.tmp/d03_r11b/pgsetup /workspace/.tmp/d03_r11b/run
BASE=/workspace/.tmp/d03_r11b
python3 $BASE/scripts/setup_pg.py            # PGDG 18.7 .deb SHA256 대조 + 무루트 전개
bash    $BASE/scripts/build_ref_trees.sh     # dart-head·dart-r4g·dart-r9(R9-G 통합, 가드 회귀 기준) 빌드 + dart 링크
python3 $BASE/scripts/r11b_iso_pg.py init    # 127.0.0.1:55466 · r11b_test · 45테이블

# 교정 전 반례 (기준선 r10c-1)
R10C_GUARD=$BASE/scripts/rollback_guard_r10c-1-baseline.mjs R10C_PHASE=pre \
  python3 $BASE/scripts/r11b_iso_runner.py script --tag rb-r11b-pre --file r11b_rb_verify.mjs
# 교정 후 표적 (r11b-1)
R10C_GUARD=$BASE/scripts/rollback_guard.mjs R10C_PHASE=post \
  python3 $BASE/scripts/r11b_iso_runner.py script --tag rb-r11b-post --file r11b_rb_verify.mjs
# 기존 RB 회귀
G=$BASE/scripts/rollback_guard.mjs
R7C_GUARD=$G R7C_PHASE=post R8C_PHASE=post R9C_GUARD=$G R9C_PHASE=post R10C_GUARD=$G R10C_PHASE=post \
  python3 $BASE/scripts/r11b_iso_runner.py script --tag r7c-rb --file r7c_rb_verify.mjs
R7C_GUARD=$G R7C_PHASE=post R8C_PHASE=post \
  python3 $BASE/scripts/r11b_iso_runner.py script --tag r8c-rb --file r8c_rb_verify.mjs
R7C_GUARD=$G R9C_GUARD=$G R9C_PHASE=post \
  python3 $BASE/scripts/r11b_iso_runner.py script --tag r9c-rb --file r9c_rb_verify.mjs
R10C_GUARD=$G R10C_PHASE=post \
  python3 $BASE/scripts/r11b_iso_runner.py script --tag r10c-rb --file r10c_rb_verify.mjs
python3 $BASE/scripts/r11b_iso_runner.py script --tag h-r11b --file r5c_h_verify.mjs
python3 $BASE/scripts/r11b_iso_runner.py script --tag r6c-r11b --file r6c_verify.mjs
python3 $BASE/scripts/r11b_iso_runner.py script --tag rollback-r11b --file r7c_rollback_legacy_verify.mjs   # 실행 전 폴더 비울 것
node $BASE/scripts/r8c_ht_probe.mjs $BASE/dart/artifacts/api-server/dist/lib/correction-history-snapshot.mjs $BASE/results/ht.json r11b-1
python3 $BASE/scripts/r10c_check_truth.py
# 변이
python3 $BASE/scripts/run_r11b_mutations.py
```

운영 적용: `scripts/rollback_guard.mjs` 를 `r11b-1`(sha256 `ae1c6ffa…`)로 교체하고 기존 운영 절차(`--mode check` 로 관찰 → `downgrade --backup` → 이전 코드 배포 → `restore-backup`)를 그대로 따릅니다. 단 **downgrade 종료코드 6**(COMMITTED·외부 재확인 성공·운영 증거 미완성)은 성공(0)이 아니며 구버전 기동 보류 상태입니다. 가드는 저장소 추적 파일이 아니므로 제품 누적 패치와 별도 전환 단위로 관리해야 합니다(감사 §14.4).

---

## 9. 산출물 무결성

`SHA256SUMS.txt` — 전 파일 `sha256sum -c` OK. 핵심 파일:

| 파일 | sha256 |
|---|---|
| `scripts/rollback_guard.mjs` (r11b-1) | `ae1c6ffada6f7a6ad20107b581f23d8ae17f86b5e0fc245d68142e8e0199666c` |
| `scripts/rollback_guard_r10c-1-baseline.mjs` | `5909bd0754ea697cc016ace901bda8fbc96468eb4465791430a100d82ccdcfaf` |
| `r11b-from-r10c.patch` | `c3b693ad25443ca96f7daf0acc442bf94426a5661e359de83d4770fa10de7c65` |
