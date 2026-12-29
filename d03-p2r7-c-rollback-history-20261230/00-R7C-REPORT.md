# 🗂️ D-03 P2-R7-C — 롤백 백업 선행·원자성·귀속 최종 보고서

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R7-C
- 근거 원문: 외부 독립 기술감사 의견서 `v8.37` `/workspace/downloads/d03-v837-audit-reply-20261230.txt` §16~§21, §28, §29.2
- 대상 항목: **EXT-R6-13 (BLOCKER)** · **EXT-R6-14 (BLOCKER)** · **EXT-R6-12 (MAJOR)** · **EXT-R6-M02 (MINOR)** — 반례 **RB-01~16 · HT-01~08**
- 기준선: R6-G 통합 트리 = 제품 HEAD `2d06f5234018261301610ca72474a69fda299223` + `cumulative-r6-from-head.patch` (`0d0e2f05…`, 94파일) → 격리 트리 `/workspace/.tmp/d03_r7c/dart` (`p0`→`r6g` 태그)
- 전용 PG: **PostgreSQL 18.7** (`18.7-1.pgdg13+5`, PGDG/Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) `127.0.0.1:55454`, role/db `r7c_test`, 45테이블 스키마 리셋, 비루프백 egress preload 차단. 종료 후 **55454 FREE**, 임시 트리 삭제.
- 산출물: `/workspace/downloads/d03-p2r7-c-rollback-history-20261230/` (비순환 `SHA256SUMS.txt`)
- 산출 패치: **`r7c-from-r6g.patch`** — 2파일, +547 / -19 (`lib/correction-history-snapshot.ts` +273/-19, 신규 `test/d03-r7c-history-attribution.test.mjs` +274), 36,785 B, SHA-256 **`efb1345c386e7716a383576f75bdd2a6e14e0b997f7822c446de8a01e70b1dbd`** (`git apply --check` rc 0, 깨끗한 R6-G 적용 후 소스 diff 0 — tsbuildinfo 제외)
- 운영 도구(제품 패치 미포함): **`scripts/rollback_guard.mjs`** — toolVersion `r7c-2`, 750줄, SHA-256 **`fba2fbd83f2ee2a4482dc504b051f07b5c242182740183117e8bac55a8c63ea5`**

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| **EXT-R6-13** 백업 선행(내구성) | 처리 순서 전면 교정: `신원 확인 → BEGIN·쓰기 통제 락 → 트랜잭션 안 SELECT·분류 → O_CREAT|O_EXCL(0600) 백업 기록 → fsync(파일)+fsync(디렉터리) → 재읽기(바이트·sha256·행·지문) 검증 → 백업↔DB 대상 행 대조 → 조건부 UPDATE(rowCount=1) → 같은 트랜잭션 잔여 봉투 0·치환값 검증 → COMMIT → 별도 연결 외부 재확인`. 백업 실패 시 **DB 변경 0**(파일은 이번 실행이 만든 것만 제거). 기존 동명 백업은 **덮어쓰지 않음**(`BACKUP_EXISTS`) |
| **EXT-R6-14** 쓰기 통제·원자성·신원 | `pg_advisory_xact_lock` + `LOCK TABLE ... IN EXCLUSIVE MODE`(트랜잭션) 로 대상 조회를 락 안으로 이동 → 동시 신규 이력 개입 불가. `restore-backup` 은 **전체 원자성**(불일치·삭제·접수번호 불일치 시 전체 ROLLBACK rc 4, 부분 커밋 금지), **대상 신원 대조**(database·schema·table·schemaFingerprint·system_identifier·environment 라벨), 멱등 재실행(rc 0·변경 0), 삭제 이력 재생성 금지 |
| **EXT-R6-12** 이력 귀속 | `lib/correction-history-snapshot.ts` 에 **행 범위 귀속 계약** 추가: 행 신원(id+receiptNo)·범위 접수번호·기대 공시 id·RESTORE 대상 귀속(존재·외부 공시·직접 스냅샷 여부·원천 일치). 귀속 실패는 `attributionStatus="unverified"`·`restorable=false`·`ATTRIBUTION_MISMATCH` / 복원 `unverified`(기존 라우트 409 경로). 기존 필드·시험 계약 불변 |
| **EXT-R6-M02** 스키마 제안 | `SCHEMA-CHANGE-PROPOSAL-ADDENDUM-R7C.md` — 선택적 CHECK(연산 도메인·EDIT/RESTORE↔대상 링크·`restore_of < id` 선행·원천 도메인·원천/스냅샷 짝·객체 형상)와 **읽기 순서 명확화**(양쪽 존재→일치 검증→불일치 보류→일치/한쪽 해석→귀속) — **DDL 미실행** |
| **RB-01~16** | 교정 전 R6-C 가드: **1/16 PASS** (15 반례 재현) → 교정 후: **17/17 PASS** (RB-01~16 + RB-09b 후속검출) — `results/rb-pre`, `results/rb-post` |
| **HT-01~08** | 교정 전 프로브 **0/8** (HT-03~07 과허용 복원·restorable=true 재현) → 교정 후 **8/8 PASS** — `results/ht-pre`, `results/ht-post`, 단위시험 8/8 |
| 기존 회귀 | **H-01~14 14/14·113/113 PASS**(HTTP 141) · **R6C-01~04 4/4·34/34 PASS**(HTTP 39) · **R5-C+R6-C 단위 25/25 PASS**(수정 없음) · **롤백 호환 22/22 PASS**(HEAD·R4-G 실 dist + 새 가드) |
| 신규 변이 | **MUT-R7C-01~14 14/14 KILLED · SURVIVED 0** · 전건 원복(`restoredShaMatches=true`, `allRestored=true`) · 원복 후 최종 단위·빌드 PASS |
| 정적·빌드 | 루트 `tsc --build` rc 0(0B) · api `tsc --noEmit` rc 0(0B) · api `node ./build.mjs` rc 0 dist 194파일 |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…`·status 무변경(쓰기 0) · IAAS·GitHub·운영 DB·CI 접촉 0 · PG 정지 · **55454 FREE** · `/workspace/.tmp/d03_r7c` 삭제 |

---

## 1. 교정 설계

### 1.1 `scripts/rollback_guard.mjs` (EXT-R6-13 · EXT-R6-14) — 상세는 부록 B

**교정 전(R6-C)**: `SELECT 전체 이력(L70, 트랜잭션 밖) → 분류 → 메모리 백업 → BEGIN → UPDATE → COMMIT(L110) → writeFileSync(백업, L115) → 재조회`. 백업이 커밋 뒤이고, 락·신원·원자적 복원 계약이 없었다.

**교정 후 처리 순서 (`downgrade`)**:
1. 대상 신원 확인 — `current_database`·`current_schema`·`current_user`·서버주소/포트/버전·`system_identifier`(`pg_control_system()`)·테이블 OID·열 지문(`schemaFingerprint`)·필수 열 누락.
2. `BEGIN` → `SET LOCAL lock_timeout` → `pg_advisory_xact_lock(hashtext('d03_rollback_guard'), hashtext(db||':'||schema))` → `LOCK TABLE public.dart_disclosure_extraction_corrections IN EXCLUSIVE MODE`.
3. 락 안에서 전체 이력 조회·`classifyCorrectionHistoryRowForRollback` 분류(비신뢰 기본 차단 rc 3, 대체 초안 없는 행은 `--allow-untrusted` 로도 차단).
4. 백업 payload v2 구성 — 신원(target)·`summaryBefore`·`workId`·`environment`·rows(`id`·`disclosureId`·`receiptNo`·`action`·`issue`·`operation`·`source`·`restoreOfCorrectionId`·`originalCorrectedExtracted`·`originalRowFingerprint`·`downgradedDraft`·`downgradedDraftFingerprint`)·`sha256`.
5. **백업 선행 기록**: `open(path, O_WRONLY|O_CREAT|O_EXCL, 0600)` → write → `fsync(fd)` → `fsync(dir)` → 재읽기 검증(바이트 동일·JSON·sha256 재계산·행 전수·행/초안 지문). 실패 시 이번 실행이 만든 파일만 제거 후 ROLLBACK rc 1, **DB 변경 0**; 기존 파일 존재 시 `BACKUP_EXISTS` rc 1(기존 백업 보존).
6. 디스크 백업 행 ↔ 트랜잭션 안 DB 행 대조(id·receipt_no·disclosure_id·원본 JSON 정규화·행 지문·봉투 행 집합 일치).
7. 조건부 UPDATE `WHERE id=$1 AND receipt_no=$3 AND disclosure_id IS NOT DISTINCT FROM $4 AND corrected_extracted=$5::jsonb` — 전건 `rowCount=1`.
8. 같은 트랜잭션 검증: 치환값 일치·잔여 봉투 0·`summaryAfter.envelopeRows=0`.
9. `COMMIT`.
10. 별도 연결 외부 재확인(봉투 0·행 값 일치) + `<backup>.committed.json`(best-effort).

**`restore-backup`**: v2 백업 sha256·행 지문 검증 → **대상 신원 대조**(database·schema·table·schemaFingerprint·system_identifier·environment; 불일치 rc 4 `TARGET_IDENTITY_MISMATCH`, DB 무변경) → `BEGIN`+`LOCK TABLE EXCLUSIVE` → 행별 상태 분류(`needs_restore`/`already_restored`/`missing`/`receipt_mismatch`/`disclosure_mismatch`/`unexpected_current`):
- 불일치 행이 하나라도 → **전체 ROLLBACK rc 4 `RESTORE_PRECONDITION_FAILED`** (부분 복원 0, 삭제 이력 재생성 0)
- 전부 `already_restored` → 변경 0 **멱등 rc 0** (`idempotentNoop:true`, 백업 무변경)
- 혼합 상태 → 기본 rc 4 `PARTIAL_RESTORE_STATE`; `--allow-resume` 시 잔여 행만 재개(기록)
- 전부 `needs_restore`(또는 재개) → 조건부 UPDATE 전건 `rowCount=1` → 같은 트랜잭션 전건 원 봉투 일치 재검증 → COMMIT → 외부 재확인.

종료코드: 0 성공/안전 · 2 check 봉투 잔존 · 3 비신뢰 차단 · 4 restore 신원/상태 불일치(DB 무변경) · 1 오류(DB 변경 0).
시험 전용 장애 주입(기본 비활성): `ROLLBACK_GUARD_TEST_FAULT=backup-write-enospc|backup-fsync-fail|backup-readback-corrupt|crash-after-backup|crash-mid-update|crash-after-commit`(crash-* 는 실제 `SIGKILL`), `ROLLBACK_GUARD_TEST_HOLD_MS`.

> 개발 중 발견·수정: 초기 구현은 `current_setting('data_directory', true)` 가 비슈퍼유저에게 권한 오류를 내어 신원 조회 쿼리 전체가 실패(→ database/schema 가 null)했다. `pg_settings` 조회 + 개별 try/catch 로 분리한 뒤 RB-13 실측에서 `database:other_environment_db!=r7c_test` 를 확인했다(최종 가드 sha `fba2fbd8…`).

### 1.2 `lib/correction-history-snapshot.ts` (EXT-R6-12) — 상세는 부록 A

- 신규 타입: `CorrectionHistoryAttributionStatus`(verified/partial/unverified/not_applicable) · `CorrectionHistoryAttributionIssue`(8코드) · `CorrectionHistoryAttributionScope`(expectedReceiptNo/expectedDisclosureId/scopeComplete/scopeRows, 모두 선택).
- `CorrectionRestoreBlockedReason` 에 `"ATTRIBUTION_MISMATCH"` 추가. 뷰·판정에 `attributionStatus`/`attributionIssue` 추가(기존 필드·의미 불변).
- 귀속 판정 `evaluateDirectAttribution`: 행 신원(양의 안전 정수 id + 비어 있지 않은 receiptNo) → 범위 접수번호(명시 기대값 또는 범위 최빈값) → 기대 공시 id → RESTORE 대상(범위 밖+scopeComplete=`RESTORE_TARGET_MISSING`, 범위 밖=`partial/RESTORE_TARGET_OUT_OF_VIEW`, 다른 접수번호·공시=`RESTORE_TARGET_FOREIGN_SCOPE`, 비직접 스냅샷=`RESTORE_TARGET_UNVERIFIED`, 원천 불일치=`RESTORE_SOURCE_ATTRIBUTION_MISMATCH`).
- `describe`: 귀속 실패 시 `afterStored=null·afterStoredBasis="UNVERIFIED"·snapshotSource=null·restorable=false·restoreBlockedReason="ATTRIBUTION_MISMATCH"`. 레거시·비신뢰는 `not_applicable`.
- `resolve`: 귀속 실패 → `kind="unverified"`(issue=코드) → 기존 라우트가 409 `RESTORE_SNAPSHOT_UNVERIFIED` 로 응답(라우트 무수정). 행 신원 없는 기존 단위 호출 호환은 `kind="direct"` 유지 + `attributionStatus="unverified"·attributionIssue="ROW_IDENTITY_ABSENT"` 플래그.
- 라우트(`routes/admin/*`)는 R7-B 영역이라 **무수정** — 계약·한계는 §4·부록 A.

### 1.3 `EXT-R6-M02` — 부록 C
선택적 CHECK 보완(연산 도메인·링크·선행 `restore_of < id`·원천 도메인·짝·객체)과 읽기 우선순위 명확화(양쪽 존재→일치 검증→불일치 보류→한쪽만이면 그 계약 해석; 전용 열만 있고 씰 봉투 없으면 직접 스냅샷 승격 금지). **DDL 미실행**, 운영 DB 무접촉.

---

## 2. 검증 결과

### 2.1 RB-01~16 — 교정 전(R6-C 가드) vs 교정 후(R7-C 가드) (`scripts/r7c_rb_verify.mjs`, 격리 PG 55454)

| ID | 시나리오 | 교정 전(R6-C 가드) | 교정 후(R7-C 가드) |
|---|---|---|---|
| RB-01 | 백업 경로 생성 불가(상위 디렉터리 없음) | **DB 변경됨**(rc1·envelopes 0) FAIL | rc1 ENOENT · **DB 변경 0** PASS |
| RB-02 | 백업 쓰기 권한 부족(디렉터리 r-x) | **DB 변경됨** FAIL | rc1 EACCES · **DB 변경 0** PASS |
| RB-03 | 백업 쓰기 공간 부족(교정 전 `/dev/full` 실 ENOSPC / 후 `backup-write-enospc` 주입) | **DB 변경됨** FAIL | rc1 ENOSPC · DB 변경 0 · 실패 파일 제거 PASS |
| RB-04 | 백업 기록 후 읽기 검증 실패(후: `backup-readback-corrupt` 주입) | 재읽기 검증 기능 없음(정상 종료·DB 변경) FAIL | rc1 `BACKUP_READBACK_MISMATCH` · DB 변경 0 · 파일 제거 PASS |
| RB-05 | 동일 이름의 기존 정상 백업 존재 | **덮어쓰기·DB 변경** FAIL | rc1 `BACKUP_EXISTS` · 기존 백업 내용 보존 · DB 변경 0 PASS |
| RB-06 | 백업 완료 후 DB 변경 전 중단(후: `crash-after-backup` SIGKILL) | 백업이 커밋 뒤에만 있어 구간 부재 FAIL | SIGKILL · **DB 원본 보존** · 백업 유효(sha·rows 2) PASS |
| RB-07 | DB 변경 중 프로세스 중단(`crash-mid-update` SIGKILL) | fault 훅 부재로 미주입(구조상 단일 트랜잭션) FAIL* | SIGKILL · **전체 트랜잭션 원복·DB 변경 0** PASS |
| RB-08 | DB COMMIT 직후 장애 | 커밋 직후 백업 실패(ENOSPC 동등) → 복원 백업 없음 FAIL | SIGKILL · 다운그레이드됨·백업 유효·`restore-backup` 왕복 성공 PASS |
| RB-09 | 대상 조회 직후 신규 이력 생성(락 보유 중 INSERT) | **downgraded 2 · remaining 1 · rc1 — 부분 전환 커밋** FAIL | 락 안 조회로 신규 행 포함 **downgraded 3 · remaining 0 · rc0** PASS (+RB-09b: 전환 후 새 봉투는 check rc 2) |
| RB-10 | 구버전 전환 직전 신규 이력 생성(쓰기 통제) | INSERT **차단 없음**(성공) FAIL | INSERT **55P03 lock timeout 차단** · 가드 rc0 PASS |
| RB-11 | 복원 대상 3개 중 1개 불일치 | restored 1·mismatches[3]·**부분 커밋** FAIL | rc4 `RESTORE_PRECONDITION_FAILED` · **restored 0·DB 무변경** PASS |
| RB-12 | 복원 완료 작업 재실행 | rc1(비멱등) FAIL | rc0 `restored 0·alreadyRestored 2·idempotentNoop` · DB·백업 무변경 PASS |
| RB-13 | 다른 환경의 백업으로 복원 요청 | 차단 없음(복원 수행) FAIL | rc4 `TARGET_IDENTITY_MISMATCH` — `environment:staging!=production`, `database:other_environment_db!=r7c_test` · DB 무변경 PASS |
| RB-14 | 행 ID 일치·접수번호 불일치 | restored 2·DB 변경 FAIL | rc4 · mismatches `receipt_mismatch` · restored 0 PASS |
| RB-15 | 비신뢰 봉투에 대체 초안 없음 | rc3 차단(기존 보호) PASS | rc3 차단 · DB 무변경 · 백업 미생성 PASS |
| RB-16 | 백업에는 있으나 DB에서 삭제된 이력 | restored 1·mismatches[3]·부분 변경 FAIL | rc4 · mismatches `{id,reason:"missing"}` · restored 0 · **재생성 없음** PASS |

- 교정 전 결과: `results/rb-pre/r7c-rb-pre.json` — total 16 · **pass 1 · fail 15**.
- 교정 후 결과: `results/rb-post/r7c-rb-post.json` — total 17(RB-01~16 + RB-09b) · **pass 17 · fail 0**.
- \* RB-07 은 구 가드도 UPDATE 를 단일 트랜잭션으로 묶어 원복 성질은 있었으나, 장애 주입 지점이 없어 pre 스크립트에서는 주입 없이 정상 완료됐다(기록 그대로 공개). RB-06·RB-04 는 구 가드에 해당 단계 자체가 없어 "기능 부재 = 결함 재현"으로 FAIL 처리했다.
- 부가: `--mode downgrade` 재실행 시 같은 백업 경로를 재사용하면 `BACKUP_EXISTS` 로 거부된다(RB-05 계약). 기존 22검사 스위트의 3회차 다운그레이드만 새 경로(`rollback-backup-3.json`)를 쓰도록 1줄 적응했다(`r7c_rollback_legacy_verify.mjs`, 주석 명시) — 22개 단언 의미는 동일.

### 2.2 HT-01~08 — 교정 전(R6-G dist) vs 교정 후(R7-C dist) (`scripts/r7c_ht_probe.mjs`, 단위시험 `d03-r7c-history-attribution.test.mjs`)

| ID | 시나리오 | 교정 전 | 교정 후 |
|---|---|---|---|
| HT-01 | 동일 공시·동일 원천 정상 직접 스냅샷 | DIRECT_SNAPSHOT·restorable(귀속 개념 없음) | `verified`·DIRECT_SNAPSHOT·restorable·복원 direct |
| HT-02 | 동일 공시·다른 원천 | SOURCE_MISMATCH | `verified` + SOURCE_MISMATCH(유지) |
| HT-03 | 다른 공시의 이력·데이터 오연결 | **restorable=true·복원 direct(과허용)** | `RECEIPT_SCOPE_MISMATCH`/`DISCLOSURE_SCOPE_MISMATCH` → unverified·afterStored null·ATTRIBUTION_MISMATCH·복원 unverified |
| HT-04 | 선행 ID지만 대상 이력 부재(scopeComplete) | **restorable=true·복원 direct** | `RESTORE_TARGET_MISSING` → unverified·복원 unverified |
| HT-05 | 선행 ID지만 다른 공시 이력 참조 | **restorable=true·복원 direct** | `RESTORE_TARGET_FOREIGN_SCOPE` → unverified·복원 unverified |
| HT-06 | 이전 저장 이력과 복원 결과 출처 불일치 | **restorable=true·복원 direct** | `RESTORE_SOURCE_ATTRIBUTION_MISMATCH` → unverified(대상 레거시는 `RESTORE_TARGET_UNVERIFIED`) |
| HT-07 | 이력 ID 없는 호출부 | describe 무신원 행도 restorable=true | describe fail-closed(`ROW_IDENTITY_ABSENT`)·resolve direct+`attributionStatus="unverified"` 플래그·decode 내용만 |
| HT-08 | 레거시·신규 혼재 조회 | 분류 정상·귀속 필드 없음 | 신규 verified·RESTORE 대상 일치 / 레거시 not_applicable·추정 근거·restorable=false |

- 교정 전 프로브 `results/ht-pre/r7c-ht-pre.json` **0/8**, 교정 후 `results/ht-post/r7c-ht-post.json` **8/8**.
- 단위시험: 교정 전 dist `logs/test-r7c-ht-prefix.log` **0/8** → 교정 후 `logs/test-r7c-ht-unit-final.log` **8/8**.

### 2.3 기존 회귀 (수정 없음)

| 시험 | 결과 | 증거 |
|---|---:|---|
| H-01~14 (실 PG·실 HTTP) | **14/14 · 113/113** (HTTP 141, egress 0) | `results/h-post/r5c-h.json` |
| R6C-01~04 (실 PG·실 HTTP) | **4/4 · 34/34** (HTTP 39, egress 0) | `results/r6c-post/r6c-verify.json` |
| R5-C 11 + R6-C 14 단위 | **25/25** (시험 파일 무수정) | `logs/test-r5c-r6c-unit-final.log` |
| 롤백 호환성 22검사 (HEAD·R4-G 실 dist + 새 가드) | **22/22** (HTTP 20) | `results/rollback-legacy/r7c-rollback-legacy.json` |

### 2.4 신규 변이 14건 — **14/14 KILLED** (`results/mutations-r7c.json`)

| ID | 대상 | 변이 | 검출 |
|---|---|---|---|
| MUT-R7C-01 | guard | 백업 O_EXCL 보호 제거(덮어쓰기 허용) | RB-05 |
| MUT-R7C-02 | guard | 백업 재읽기·바이트·sha·행 검증 건너뜀 | RB-04 |
| MUT-R7C-03 | guard | EXCLUSIVE 쓰기 통제 락 제거 | RB-09·RB-10 |
| MUT-R7C-04 | guard | 복원 대상 환경·DB 신원 대조 제거 | RB-13 |
| MUT-R7C-05 | guard | 복원 precondition·사후 검증 제거(부분 복원 허용) | RB-11·RB-14·RB-16 |
| MUT-R7C-06 | guard | 복원 접수번호 불일치 사전 차단 제거 | RB-14 |
| MUT-R7C-07 | lib | 범위 접수번호 불일치 검사 무력화 | HT-03·HT-05 |
| MUT-R7C-08 | lib | scopeComplete 대상 부재 검사 무력화 | HT-04 |
| MUT-R7C-09 | lib | RESTORE 대상 외부 접수번호 검사 무력화 | HT-05 |
| MUT-R7C-10 | lib | RESTORE 대상 원천 불일치 검사 무력화 | HT-06 |
| MUT-R7C-11 | lib | 기대 공시 id 불일치 검사 무력화 | HT-03 |
| MUT-R7C-12 | lib | 행 id 부재 → verified 통과 | HT-07 |
| MUT-R7C-13 | lib | describe 귀속 실패 격리 제거 | HT-03~07 |
| MUT-R7C-14 | lib | RESTORE 대상 직접 스냅샷 검사 무력화 | HT-06 |

- 변이 1건(MUT-R7C-09)이 1차 실행에서 SURVIVED(공시 id 불일치 검사가 중복 방어) → HT-05 에 "같은 disclosure_id·다른 접수번호" 대조를 추가해 KILLED 확인.
- 전건 원복: 가드 sha `fba2fbd8…`, lib sha `6e97c5ea…` 복원 일치(`allRestored=true`) → 원복 후 빌드·HT 단위 8/8·R5C+R6C 25/25 재확인.

### 2.5 정적·빌드

- 루트 `tsc --build` rc 0 (0B) · api `tsc -p tsconfig.json --noEmit` rc 0 (0B) — `logs/tsc-root-build-final.log`, `logs/tsc-api-final.log`
- api `node ./build.mjs` rc 0 · dist **194파일** · 최종 빌드 스탬프 `version=20261230-0029 commit=19370f0 buildTime=2026-12-30T00:29:25+09:00` — `logs/build-api-r7c-3.log`
- `r7c-from-r6g.patch`: 깨끗한 R6-G 아카이브에 `git apply --check` rc 0 → 적용 → 소스 `diff -rq` 차이 0(tsbuildinfo·dist 제외).

---

## 3. 파일 경계·계보

| 구분 | 내용 |
|---|---|
| 제품 패치(2파일) | `artifacts/api-server/src/lib/correction-history-snapshot.ts` (+273/-19 → 843줄) · `artifacts/api-server/test/d03-r7c-history-attribution.test.mjs` (신규 274줄) — sha256 `6e97c5ea…` / `e85f31a1…` |
| 운영 도구(패치 밖) | `scripts/rollback_guard.mjs` 750줄 (R6-C 와 동일하게 제품 저장소 미추가) |
| 무수정 확인 | R7-A(`parse/*`) 0 · R7-B(`routes/admin/*` — shared.ts·reports.ts·power-map.ts) 0 · DDL·SQL 0 · admin UI 0 |
| 제품 저장소 | `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · status `?? BLOCKED.md`·`?? reports/` (작업 전과 동일) |

---

## 4. 한계·잔여 (정직 공개)

1. **라우트 호출부 무수정(파일 경계) — EXT-R6-12 의 범위 사실 일부는 호출부 제공 시에만 동작**: 현재 라우트는 `describe(rows, { expectedSource })` 만 넘긴다. rows 의 `id`·`receiptNo` 로 행 신원·범위 접수번호 균일성 검사는 상시 동작하고, `resolve` 는 행 전체(id·receiptNo 포함)를 받으므로 행 신원은 검증된다. 그러나 `expectedReceiptNo`(보고서 접수번호)·`expectedDisclosureId`·`scopeComplete`·`scopeRows` 는 라우트가 넘기지 않아 **운영 조회에서 RESTORE 대상이 최근 50건 밖이면 `partial(RESTORE_TARGET_OUT_OF_VIEW)` 로 표기**되며 기존 계약(restorable)을 유지한다. HT-04(대상 부재)·HT-05(외부 공시)·HT-06(원천 불일치)의 엄격 차단은 위 컨텍스트가 주어진 호출(단위·프로브 시험, 후속 라우트 작번)에서 동작한다. 대상 존재·소속은 쓰기 경로의 범위 한정 조회(보고서 `WHERE id AND disclosure_id`, power-map `WHERE id AND receipt_no` → 404)와 선행성 검사가 작성 시점에 강제한다(H-12 실측). 후속 라우트 작번 권고 한 줄: `describe(rows, { expectedSource, expectedReceiptNo: report.receiptNo, expectedDisclosureId: report.id, scopeComplete: rows.length < 50 })` 및 `resolve(targetRow, { …같은 범위 사실, scopeRows: 목록 })`. (부록 A §5)
2. **귀속 계약은 인증이 아니다** — 무결성 씰과 같은 비밀키 없는 해시 기반이며, 운영자 권한의 악의적 위조 방어는 별도 통제(HMAC/서명·전용 열) 대상이다.
3. **가드의 락은 실행 중에만 유효** — 커밋 후~구버전 전환 완료 전 구간의 쓰기 차단은 운영 절차(관리자 정정·복원 쓰기 중지·드레인, 감사 §19.1)가 담당한다. 가드는 그 구간에 새 이력이 생기면(외부 재확인에 걸리면) `rollbackAllowed=false` rc 1, 이후 `check` 가 rc 2 로 잡는다. 가드 운용 절차·종료코드·장애 주입은 부록 B.
4. **R6-C v1 백업은 거부** — 신원·행 지문·O_EXCL 계약이 없어 `restore-backup` 이 `UNSUPPORTED_BACKUP_VERSION` rc 4 로 거부한다. R6-C 는 제품 저장소에 병합·배포되지 않아 운영 v1 백업은 존재하지 않는다는 전제이며, 존재한다면 수동 확인이 필요하다.
5. **UI 복원 안내 문구**(R6-C §1.3 권고: “선택한 정정 이력의 대상 공시 저장값을 복원합니다. 연결된 사본에 독립적으로 추가된 정보는 유지될 수 있습니다.”)는 `artifacts/dart-admin/src/pages/reports/detail.tsx` 소관으로 파일 경계 밖이라 코드 수정하지 않았다(권고 유지).
6. **EXT-R6-M02** 는 제안 보완만 수행(DDL 미실행).
7. 전체 `node --test`·전체 DB54·기존 변이 122건·admin Chromium 은 이번 트랙 게이트에 포함되지 않아 재실행하지 않았다(신규 lib 는 순수 함수 추가라 기존 호출부는 타입·계약 불변이며, H·R6C 실 HTTP/PG·단위 25건으로 회귀를 확인했다).

---

## 5. 산출물 (`/workspace/downloads/d03-p2r7-c-rollback-history-20261230/`)

```text
00-R7C-REPORT.md                        (본 보고서)
HISTORY-ATTRIBUTION-CONTRACT-APPENDIX.md  (EXT-R6-12 귀속 계약·한계 — 부록 A)
ROLLBACK-GUARD-OPERATION-CONTRACT.md      (EXT-R6-13·14 순서·운용·종료코드 — 부록 B)
SCHEMA-CHANGE-PROPOSAL-ADDENDUM-R7C.md    (EXT-R6-M02 — 부록 C, DDL 미실행)
FINAL-GATE-MATRIX.json                   (G01~G14)
r7c-from-r6g.patch                       (2파일 +547/-19, efb1345c…)
scripts/
  rollback_guard.mjs                     (최종 가드 r7c-2, fba2fbd8…)
  r7c_rb_verify.mjs · r7c_ht_probe.mjs · r7c_rollback_legacy_verify.mjs
  r5c_h_verify.mjs · r6c_verify.mjs · r7c_iso_runner.py · r7c_iso_pg.py · setup_pg.py
  serve_tree.mjs · r1g_egress_guard.mjs · run_r7c_mutations.py
results/
  rb-pre/r7c-rb-pre.json                 (교정 전 1/16) · rb-post/r7c-rb-post.json (17/17 + rb-tmp 백업 실물)
  ht-pre/r7c-ht-pre.json (0/8) · ht-post/r7c-ht-post.json (8/8)
  h-post/r5c-h.json (14/14·113/113) · r6c-post/r6c-verify.json (4/4·34/34)
  rollback-legacy/r7c-rollback-legacy.json (22/22) + 백업 3개·committed 기록·server 로그
  mutations-r7c.json (14/14 KILLED) · mutations/mut-MUT-R7C-01..14/ (변이별 출력)
logs/
  build-api-r6g-pre.log · build-api-r7c-1/2/3.log · build-api-prefix-ht.log
  build-dart-head.log · build-dart-r4g.log · tsc-root-build-final.log (0B) · tsc-api-final.log (0B)
  test-r7c-ht-prefix.log (0/8) · test-r7c-ht-post.log · test-r7c-ht-unit-final.log (8/8)
  test-r5c-r6c-unit-final.log (25/25)
SHA256SUMS.txt                            (자기 제외 비순환 · sha256sum -c 전건 OK)
```

## 6. 경계·정리 확인

- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`, `git status --porcelain` = 작업 전과 동일(`?? BLOCKED.md`, `?? reports/`) — 쓰기 0, 커밋·푸시 0.
- 격리 PG18.7 `r7c_test` @ `127.0.0.1:55454`: 각 실행 후 `pg_ctl -m fast stop` rc 0, `postmaster.pid` 없음, **55454 FREE**.
- 임시 트리 `/workspace/.tmp/d03_r7c`(dart·dart-head·dart-r4g·pgdata·pgsetup·scripts·results·logs·patchcheck 등)와 PG 프로세스 삭제·종료 완료(본 보고서·산출물 복사 후 최종 삭제).
- 외부 통신 0(egress guard `egressBlocked=0`, IAAS·GitHub·CI·배포·운영 DB 접촉 없음).
