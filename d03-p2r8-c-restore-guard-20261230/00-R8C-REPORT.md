# 🗂️ D-03 P2-R8-C — 이력 복원 귀속 fail-closed · 롤백 가드 내구성/원자성 교정 보고서

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R8-C
- 근거 원문: 외부 독립 기술감사 의견서 **`v8.38`** `/workspace/downloads/d03-v838-audit-reply-20261230.txt`
  (sha256 `4ebaec14133962b85adf3e98b5ac3eab94a12bc825f31d4a3db1909259e66877`) — §11(EXT-R7-09·10), §12(EXT-R7-11~14), §13(EXT-R7-15), §12.6(RB-17~30), §11.5(HT-09~22)
- 대상 항목: **EXT-R7-09 BLOCKER · EXT-R7-10 · EXT-R7-11 BLOCKER · EXT-R7-12 BLOCKER · EXT-R7-13 · EXT-R7-14 · EXT-R7-15**
- 기준선: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r7-from-head.patch`(`3a77e843…`, 96파일) → 격리 트리 `/workspace/.tmp/d03_r8c/dart`(태그 `p0`→`r7g`, 1,491파일)
- 가드 기준선: R7-C `rollback_guard.mjs` (`r7c-2`, sha256 `fba2fbd8…`, 750줄) → R8-C **`r8c-1`** (1,181줄)
- 격리 PG: **PostgreSQL 18.7** (`18.7-1.pgdg13+5`, PGDG 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) `127.0.0.1:55457`, role/db `r8c_test`, 45테이블 리셋, 비루프백 egress preload 차단. **종료 후 정지 · 55457 FREE**
- 산출물: `/workspace/downloads/d03-p2r8-c-restore-guard-20261230/` (자기 제외 비순환 `SHA256SUMS.txt`)
- 산출 패치: **`r8c-from-r7g.patch`** — 4파일(+354 / −18), 36,455 B, sha256 **`5ddc4d15dce6776a8cd802c93c2388968faf9ea2cedc96233ded94dc57a08fc3`** (깨끗한 R7-G 아카이브 `git apply --check` rc 0 → 적용 후 `diff -rq` 0줄)

---

## 0. 결론 요약

| 항목 | 교정 전(R7-G / r7c-2) | 교정 후(R8-C) |
|---|---|---|
| **EXT-R7-09 BLOCKER** — 실제 관리자 복원 경로가 귀속 정보를 넘기지 않음 | 실 HTTP 10건 중 **9건 FAIL**: 없는 대상·타 공시 이력·레거시 대상·다른 원천 대상·`disclosure_id` NULL 대상을 참조해도 **200으로 복원 수행**, power-map 경로 partial도 200 | **10/10 PASS** — 참조 대상 1건을 범위 필터 없이 직접 조회해 범위 사실과 함께 판정, 거부 시 공시·사본·이력 지문 변경 0 |
| **EXT-R7-10** — 귀속 판정 자체의 미확인 허용 | HT-01~22 프로브 **9/22** (최빈값 동률·중복 ID·공시 ID 누락 통과, partial이 `direct`로 복원) | **22/22** — `DISCLOSURE_IDENTITY_ABSENT`·`RECEIPT_SCOPE_AMBIGUOUS`·`SCOPE_ROWS_DUPLICATE` 추가, partial은 `unverified`로 거부, 쓰기 권한 술어 `isCorrectionRestoreAuthorized` |
| **EXT-R7-11 BLOCKER** — 디렉터리 fsync 실패 무시 | RB-17·18·19 모두 **다운그레이드 완료(rc 0)** — 내구성 미입증인데 DB 변경 | `BACKUP_DIR_OPEN_FAILED` / `BACKUP_DIR_FSYNC_FAILED` / `BACKUP_DIR_FSYNC_UNSUPPORTED` rc 1 · **DB 변경 0** · 생성 파일 제거 |
| **EXT-R7-12 BLOCKER** — COMMIT 불명확 시 `dbChanged: 0` | RB-20·21·22에서 프로세스 예외 종료 또는 `dbChanged: 0`/`restored: 0` 오보 | `COMMIT_OUTCOME_UNKNOWN` rc 5 · `databaseChanged=null`·`dbChanged=null`·`rollbackAllowed=false`·`reconciliationRequired=true` + 별도 연결 재대조(`apparentState`) |
| **EXT-R7-13** — 신원 미확인 관대 | 강한 식별자 없음·환경 라벨 한쪽 누락 시 **복원 수행(rc 0)**, 락 후 신원 미확인 | `MATCH/MISMATCH/UNVERIFIED` fail-closed(`TARGET_IDENTITY_UNVERIFIED` rc 4), 락 획득 후 같은 연결 재확인(`TARGET_IDENTITY_CHANGED` rc 4) |
| **EXT-R7-14** — DB 원자성/운영 전환 원자성 미구분 | 결과에 구분 필드 없음(`rollbackAllowed:true`의 의미 범위 불명) | `atomicity.database`(단일 트랜잭션) vs `atomicity.operationalCutover`(guaranteed=false·requiredControls) 분리 + `rollbackAllowedScope=CHECK_TIME_ONLY` |
| **EXT-R7-15** — CHECK NULL 삼값 공백 | 실 PG18.7 진리표 **9/10** (`NULL`/`7` 조합 **허용**) | `(...) IS TRUE` 안 **10/10** |
| 신규 변이 | — | **MUT-R8C-01~14 = 14/14 KILLED · SURVIVED 0** · 전건 원복(3파일 sha·바이트 동일, 재빌드 rc 0) |
| 기존 회귀 | — | H-01~14 **14/14·113/113** · R6C-01~04 **4/4·34/34** · RB-01~16 **17/17** · HT 단위 **8/8** · 롤백 호환 **22/22** · 단위 R5C+R6C **25/25** · Chromium 이력 **25/25**(console 0) · 지정 회귀 17파일 전건 PASS(parse-golden 3/4는 R7-G와 동일한 기존 불일치) |
| 경계·정리 | — | `/workspace/dart` HEAD·tree·status 무변경 · 입력 3종 sha 일치 · 동결 5폴더 `sha256sum -c` **2,128 OK / FAILED 0** · DDL/운영 스키마 변경 0 · GitHub/CI/운영DB/IAAS 접촉 0 · PG 정지 · **55457 FREE** · `/workspace/.tmp/d03_r8c` 삭제 |

---

## 1. EXT-R7-09 — 실제 관리자 복원 경로에 귀속 정보 연결 (BLOCKER)

### 1.1 감사 지적(원문 §11.2)

`resolveCorrectionRestoreTarget()` 호출부가 `{ expectedSource, hasLaterRow }` 만 넘기므로 `expectedReceiptNo·expectedDisclosureId·scopeComplete·scopeRows` 가 전달되지 않는다. 그 결과 `scopeRows` 에 복원 대상 행만 들어가 RESTORE 봉투의 참조 대상이 목록에 없으면 `partial` 이 되고, **`partial` 은 `unverified` 가 아니어서** `kind:"direct"` + 실제 스냅샷이 반환되며 라우트는 `kind` 만 확인한다.

### 1.2 교정 (`artifacts/api-server/src/routes/admin/reports.ts`)

**이력 목록** (`GET /admin/reports/:id/extraction-corrections`)

- SELECT 에 `disclosureId` 추가(감사 §11.4 문제 A: WHERE 조건에는 쓰지만 반환 필드에 없어 비교가 생략되던 원인).
- 범위 사실 전달:
  ```ts
  describeExtractionCorrectionHistory(rows, {
    expectedSource: "disclosure",
    expectedReceiptNo: report[0].receiptNo,
    expectedDisclosureId: report[0].id,
    scopeComplete: rows.length < 50,   // 필터 없는 disclosure_id 조회(limit 50)이므로 50건 미만일 때만 전체집합 보증
  })
  ```

**복원** (`POST /admin/reports/:id/extraction-corrections`, 트랜잭션 안)

- RESTORE 봉투를 해독해 `restoreOfCorrectionId` 가 있으면 **참조 대상 이력 1건을 범위 필터 없이 직접 조회**(감사 §11.3 “조회 경로와 복원 권한 분리”).
- `scopeRows = [참조 대상, 복원 대상]`, `expectedReceiptNo: row.receiptNo`, `expectedDisclosureId: row.id`, `scopeComplete: true` 로 판정.
- `kind:"unverified"` 는 409 `RESTORE_SNAPSHOT_UNVERIFIED` + `attributionIssue` 로 응답(문구 분기 추가), `isCorrectionRestoreAuthorized(decision)` 로 **쓰기 권한을 한 번 더 확인**.

**power-map 경로(파일 경계로 무수정)** — `power-map.ts` 는 브리프 수정 금지 영역이라 손대지 않았다. 대신 lib 계약을 fail-closed 로 바꿔(§2) power-map 경로도 409로 막힌다(실 HTTP 실측 R8C-R08). 남은 차이는 **응답 본문에 `attributionIssue` 를 싣지 않는 것**뿐이며, 보고서 §7에 후속 과제로 공개한다.

### 1.3 실측 (`results/route-pre` ↔ `results/route-post`, 실 PG18.7 + 실 HTTP)

| ID | 시나리오 | 교정 전 | 교정 후 |
|---|---|---|---|
| R01 | 정상: 편집 2건 후 #1 복원 → RESTORE 봉투 생성·조회 | FAIL(귀속 필드 없음) | **200 · verified · restoreOf=#1 · restorable=true** |
| R02 | RESTORE 봉투가 **존재하지 않는 대상**(삭제된 이력) 참조 | **200 복원 수행** | **409 RESTORE_TARGET_MISSING** · 변경 0 |
| R03 | RESTORE 봉투가 **다른 공시(다른 접수번호)** 이력 참조 | **200** · 두 공시 모두 변경 | **409 RESTORE_TARGET_FOREIGN_SCOPE** · 변경 0 |
| R04 | RESTORE 봉투가 **레거시(비직접)** 이력 참조 | **200** | **409 RESTORE_TARGET_UNVERIFIED** · 변경 0 |
| R05 | RESTORE 봉투가 **다른 원천(backfill)** 이력 참조 | **200** | **409 RESTORE_SOURCE_ATTRIBUTION_MISMATCH** · 변경 0 |
| R06 | 대상 이력 `disclosure_id` NULL | **200** | **409 DISCLOSURE_IDENTITY_ABSENT** · 변경 0 |
| R07 | 목록에 타 접수번호 행 혼입 + RESTORE 대상이 최근 50건 밖 | partial 행이 `afterStored` 노출·restorable=true | partial 행 **afterStored=null·restorable=false**, 혼입 행 RECEIPT_SCOPE_MISMATCH, **50건 밖 대상도 정확 조회 복원 200** |
| R08 | power-map 경로로 위 RESTORE 봉투 복원(미수정 라우트) | **200** | **409 RESTORE_SNAPSHOT_UNVERIFIED** · 변경 0 |
| R09 | 조회 뒤 참조 대상 접수번호 변경(HT-19) | **200** | **409 RESTORE_TARGET_FOREIGN_SCOPE**(트랜잭션 내 재조회) · 변경 0 |
| R10 | 정상 disclosure·backfill 같은 접수번호 원천 독립 처리 | PASS | **PASS** |

- 합계: 교정 전 **1/10**(검사 9/25) → 교정 후 **10/10**(25/25). 거부 경로는 모두 공시 정본·세력지도 사본·이력 전체의 정규화 sha 지문이 요청 전후 동일함을 단언했다.

---

## 2. EXT-R7-10 — 귀속 판정 자체의 미확인 허용 차단

### 2.1 `artifacts/api-server/src/lib/correction-history-snapshot.ts`

| 추가·변경 | 내용 |
|---|---|
| `DISCLOSURE_IDENTITY_ABSENT` (신규 코드) | 기대 공시 ID 가 있는데 행/대상의 `disclosureId` 가 없으면 비교를 건너뛰지 않고 격리(감사 §11.4 문제 A, HT-14) |
| `RECEIPT_SCOPE_AMBIGUOUS` (신규) | 범위 접수번호 최빈값이 동률이면 대표를 임의 확정하지 않고 격리(감사 §11.4 문제 B, HT-15) |
| `SCOPE_ROWS_DUPLICATE` (신규) | `scopeRows` 에 같은 id 가 중복되면 Map 마지막 값 자동 선택 금지(HT-16) |
| `describe` 부분 은닉 | 범위 사실이 주어진 엄격 조회에서 `partial` 행도 `afterStored=null · afterStoredBasis="UNVERIFIED" · restorable=false · ATTRIBUTION_MISMATCH`(HT-22 — “부분 검증을 검증 완료로 오인시키지 않음”) |
| `resolve` fail-closed | `partial` 도 `kind="unverified"` 로 거부 — partial 은 더 이상 직접 복원 결정이 아니다(감사 §11.3) |
| `isCorrectionRestoreAuthorized()` (신규) | `kind==="direct" && attributionStatus==="verified"` — 라우트가 이 술어로 쓰기 권한을 확인(감사 §11.3 `mayRestore`) |
| `attributionBinding` (신규 뷰 필드) | `V2_CONTENT_ONLY` / `NONE` — v2 씰이 **내용만** 결박하고 행·공시 결박은 없다는 한계를 응답에 명시(HT-17) |
| 행 신원 없는 합성 호출 | 기존 단위 호출 호환(H-13 등)을 위해 `kind:"direct"` 는 유지하되 `attributionStatus="unverified"`·`authorized=false` 로 고정 — 실제 쓰기 라우트는 모두 행 전체를 넘기고 술어를 확인하므로 이 예외로는 복원 불가(HT-20) |

### 2.2 HT-01~22 프로브 (`results/ht-pre` ↔ `results/ht-post`)

| ID | 교정 전 | 교정 후 |
|---|---|---|
| HT-01·02·03·04·05·06·08·12·13·19 | (01·07·09·10·11·14·15·16·17·18·20·21·22가 실패) | PASS |
| HT-07 | 관련 필드 부재 | fail-closed(describe) + `authorized=false`(resolve) |
| HT-09·10 | (`authorized` 필드 자체 없음) | 대상 범위 안 verified·authorized / 50건 밖 partial 은닉 후 정확 조회 복원 |
| HT-11 | — | 부재는 `RESTORE_TARGET_MISSING`, partial 조회는 은닉 |
| HT-14 | 행 `disclosureId` NULL 통과 | `DISCLOSURE_IDENTITY_ABSENT` |
| HT-15 | 최빈값 동률 통과 | `RECEIPT_SCOPE_AMBIGUOUS` |
| HT-16 | 중복 ID 마지막 행 선택 | `SCOPE_ROWS_DUPLICATE` |
| HT-17 | — | `attributionBinding=V2_CONTENT_ONLY` — **v2 씰은 행·공시 결박을 입증하지 못한다는 한계를 표시**(탐지 불가 케이스임을 공개) |
| HT-18 | — | RESTORE→RESTORE 참조는 1단계 신뢰(대상이 범위 안 직접 스냅샷일 때만 허용), 범위 밖이면 거부 |
| HT-20 | — | 행 신원 없는 호출 `authorized=false` |
| HT-21 | — | 원천별 독립 처리 유지 |
| HT-22 | partial 행 `afterStored` 노출 | 은닉 |

- 교정 전 **9/22**(실패 13) → 교정 후 **22/22 · knownLimitations ["HT-17"]**.

---

## 3. EXT-R7-11 — 백업 디렉터리 동기화 실패를 필수 중단 조건으로 (BLOCKER)

### 3.1 교정 (`scripts/rollback_guard.mjs`, `r8c-1`)

```js
function fsyncDirectory(dir) {   // 실패는 절대 무시하지 않는다
  try { dfd = openSync(dir, "r"); }
  catch (e) { e.code = "BACKUP_DIR_OPEN_FAILED";  throw e; }
  try { fsyncSync(dfd); }
  catch (e) {   // EINVAL/ENOTSUP/EOPNOTSUPP/ENOSYS → 미지원, 그 밖 → I/O 오류
    e.code = unsupported ? "BACKUP_DIR_FSYNC_UNSUPPORTED" : "BACKUP_DIR_FSYNC_FAILED";
    throw e;
  }
}
```

- 백업 조건 = **생성 + 파일 내용 내구성 + 디렉터리 등록 내구성 + 재읽기 일치 + DB 실제 대상 대조**. 하나라도 실패하면 이번 실행이 만든 파일만 제거하고 ROLLBACK → **DB 변경 0**.
- 파일 fsync 실패(`backup-fsync-fail`)와 디렉터리 open/fsync/미지원을 **각각 다른 코드**로 분리 기록(감사 “지원되지 않는 기능과 실제 디스크 I/O 오류·권한 문제도 구분”).
- 시험 주입: `backup-dir-open-fail`, `backup-dir-fsync-fail`, `backup-dir-fsync-unsupported`(기본 비활성).

### 3.2 실측

| 반례 | 교정 전 (r7c-2) | 교정 후 (r8c-1) |
|---|---|---|
| RB-17 백업 디렉터리 접근 불가 | **rc 0 · 다운그레이드 완료**(DB 변경) | rc 1 `BACKUP_DIR_OPEN_FAILED` · DB 변경 0 · 파일 미잔존 |
| RB-18 디렉터리 fsync I/O 오류 | **rc 0**(`dirFsync:"ok"` 로 기록) | rc 1 `BACKUP_DIR_FSYNC_FAILED` · 파일 제거 · DB 변경 0 |
| RB-19 파일 fsync 성공·디렉터리 미지원(EINVAL) | **rc 0** | rc 1 `BACKUP_DIR_FSYNC_UNSUPPORTED` · DB 변경 0 |

---

## 4. EXT-R7-12 — COMMIT 결과 불명확을 `dbChanged: 0` 으로 보고하지 않는다 (BLOCKER)

### 4.1 교정

- COMMIT 을 **분리된 try** 로 실행하고 결과를 4분기한다.
  - 정상 응답 → `COMMITTED`
  - 서버가 SQLSTATE 5자 코드로 거부(예: `23514`) → `ROLLED_BACK`(rc 1)
  - 그 밖(연결 단절·응답 유실·프로토콜 오류) → **`COMMIT_OUTCOME_UNKNOWN`**
- `COMMIT_OUTCOME_UNKNOWN` 보고: `commitOutcome`, `databaseChanged: null`, `dbChanged: null`, `rollbackAllowed: false`, `reconciliationRequired: true`, **rc 5**, 그리고 별도 연결 재대조 `reconciliation`(`apparentState`, `rowStates[]`, `envelopesAfter`, `error`).
- 커밋 후 외부 재확인 실패는 `COMMITTED_RECHECK_FAILED`(커밋 사실과 사후 검증 실패 분리).
- pg `Client` 의 `error` 이벤트를 반드시 소비한다 — 소비하지 않으면 연결 단절 시 프로세스가 스택과 함께 종료되어 상태를 보고할 수 없다(교정 전 실측이 정확히 그렇게 죽었다).

### 4.2 실측 — 응답 유실을 실제로 재현

시험 하네스가 **투명 TCP 프록시**를 띄워 `DATABASE_URL` 을 프록시 포트로 돌렸다.

- `drop-after`: 클라이언트의 `COMMIT` 을 서버로 전달한 뒤(서버는 커밋 완료) 응답을 클라이언트에 주지 않고 소켓을 끊는다 → 클라이언트는 예외만 본다.
- `drop-before`: `COMMIT` 을 서버로 전달하지 않고 끊는다 → 서버는 연결 단절로 원복.

| 반례 | 교정 전 | 교정 후 |
|---|---|---|
| RB-20 COMMIT 전달 전 연결 종료 | 프로세스 이벤트 예외로 **상태 보고 없음** | rc 5 · `COMMIT_OUTCOME_UNKNOWN` · `databaseChanged=null` · 재대조 **ROLLED_BACK** · DB 원본 유지 |
| RB-21 COMMIT 처리 후 응답 유실 | 프로세스 예외 종료(보고 없음) | rc 5 · `COMMIT_OUTCOME_UNKNOWN` · 재대조 **COMMITTED** · 봉투 0 |
| RB-22 복원 COMMIT 응답 유실 | **`restored: 0` 오류 보고**(실제로는 복원됨) | rc 5 · `restored: null`(0건 단정 금지) · 재대조 **COMMITTED** · 봉투 2 |
| RB-23 커밋 후 별도 확인 연결 실패 | rc 0(재확인 실패 은폐) | rc 5 · `COMMITTED_RECHECK_FAILED` · `databaseChanged=true` · `reconciliationRequired=true` |
| RB-31 COMMIT 서버 거부(지연 제약 트리거 23514) | rc 1(구분 없음) | rc 1 · `ROLLED_BACK` · `databaseChanged=false` · DB 원본 유지 |

---

## 5. EXT-R7-13 — 운영 대상 환경 신원 fail-closed

- `identityAssessment()` 신설: 속성별 `MATCH / MISMATCH / UNVERIFIED` 와 종합 판정.
  - `database`·`schema`·`table`·`schemaFingerprint`·`systemIdentifier`·`tableOid` 가 **양쪽에 없으면** 차이를 못 찾은 상태를 일치로 승격하지 않고 `UNVERIFIED`(**차단**).
  - 환경 라벨은 한쪽이라도 제시되면 양쪽 일치를 요구(불일치 MISMATCH, 누락 UNVERIFIED·차단).
  - `dataDirectory` 는 보조 식별자(둘 다 있을 때만 비교).
- 락 획득 **후** 같은 연결에서 신원을 다시 읽어 `database·schema·table·tableOid·schemaFingerprint·systemIdentifier` 변화를 검출 → `TARGET_IDENTITY_CHANGED` rc 4.
- `check` 모드도 결과에 `identityStatus`(NOT_APPLICABLE)를 포함해 계약을 일관되게 유지.

| 반례 | 교정 전 | 교정 후 |
|---|---|---|
| RB-24 `systemIdentifier`·`tableOid` 없음 | rc 0(복원 수행) | rc 4 `TARGET_IDENTITY_UNVERIFIED` |
| RB-25 같은 스키마·다른 DB(`r8c_other_env`) | rc 4 `TARGET_IDENTITY_MISMATCH`(이미 차단) | rc 4 · `database:r8c_test!=r8c_other_env` |
| RB-26 락 획득 중 테이블 OID 변경 | rc 0(진행) | rc 4 `TARGET_IDENTITY_CHANGED` · 백업 미생성 |
| RB-33 백업에 라벨 `production`, 복원 호출 라벨 없음 | rc 0(복원 수행) | rc 4 `TARGET_IDENTITY_UNVERIFIED` · `unverified:["environment"]` |

---

## 6. EXT-R7-14 — DB 원자성과 운영 전환 원자성의 분리

- 결과 JSON 에 `atomicity.database`(`atomic:true`·`singleTransaction:true`·`lockScope:"transaction-only (released at COMMIT/ROLLBACK)"`) 와 `atomicity.operationalCutover`(`atomic:false`·`guaranteed:false`·`requiresOperatorProcedure:true`·`requiredControls[5]`) 를 분리 기록.
- `rollbackAllowedScope` 고정 문구 `CHECK_TIME_ONLY — 검사/커밋 시점의 DB 상태가 구버전과 호환됨만 의미한다(운영 전환 원자성 보장 아님)`.
- `commitOutcome` 5값 계약(`NOT_STARTED/ROLLED_BACK/COMMITTED/COMMIT_OUTCOME_UNKNOWN/COMMITTED_RECHECK_FAILED`)을 결과·문서에 동일하게 반영.
- 계약 문서: **`ROLLBACK-GUARD-OPERATIONAL-CUTOVER-CONTRACT-R8C.md`** (이 폴더)
- 실측: RB-27(다운그레이드 직후 신규 봉투 → `check` rc 2, atomicity 필드 존재), RB-32(정상 결과 구조), RB-34(check 모드 `NOT_STARTED`·`databaseChanged=false`·범위 문구), RB-30(완료 기록 `COMMITTED` 만 신뢰하지 않고 `check` 재대조가 신규 봉투 1건 검출).

---

## 7. EXT-R7-15 — 선택적 CHECK 의 NULL 삼값 논리 (설계·실측)

- 문서: **`EXT-R7-15-CHECK-NULL-LOGIC-PROPOSAL-R8C.md`** (이 폴더) · 결과: `results/ext-r7-15-check-truth.json`
- 실 PG18.7 격리 DB 의 **임시 시험 테이블**(`scratch_*`, 측정 후 삭제·잔여 0)로 10행 진리표 측정:
  - R7-C 제안 CHECK: **9/10** — `operation IS NULL` + `restore_of_correction_id = 7` 조합이 **허용**(UNKNOWN 통과) = 감사 지적 재현
  - `(...) IS TRUE` 로 감싼 v8.38 권고안: **10/10** — 레거시(NULL/NULL) 허용, NULL/7·EDIT/7·RESTORE/NULL·RESTORE/0·자기 ID·미래 ID·`PATCH` 전부 거부, 유효 선행 ID 허용
- **DDL 은 실행하지 않았다**(제품·운영 스키마 무변경). 채택은 별도 승인 대상이며, 채택 시 `IS NOT DISTINCT FROM` 등가형으로 재측정할 것을 문서에 명시.

---

## 8. 신규 변이 시험 — 14/14 KILLED

| 변이 | 대상 | 무력화한 것 | 검출 |
|---|---|---|---|
| MUT-R8C-01 | lib | 기대 공시 ID 있는데 행 `disclosureId` 누락 통과 | HT-14 |
| MUT-R8C-02 | lib | 접수번호 최빈값 동률 허용 | HT-15 |
| MUT-R8C-03 | lib | 중복 ID 마지막 행 자동 선택 | HT-16 |
| MUT-R8C-04 | lib | partial 을 직접 복원 결정으로 | HT-10 (재판정) |
| MUT-R8C-05 | lib | 엄격 조회 partial 스냅샷 은닉 제거 | HT-22 |
| MUT-R8C-06 | reports.ts | 이력 조회 범위 사실 미전달 | R8C-R07 |
| MUT-R8C-07 | reports.ts | 참조 대상 조회에 공시 범위 필터 재삽입 | R8C-R03·R06 |
| MUT-R8C-08 | guard | 디렉터리 내구성 실패 무시 | RB-17·18·19 |
| MUT-R8C-09 | guard | COMMIT 예외 전부 ROLLED_BACK 단정 | RB-20·21 |
| MUT-R8C-10 | guard | 신원 UNVERIFIED → MATCH 승격 | RB-24·33 |
| MUT-R8C-11 | guard | 락 후 신원 재확인 제거 | RB-26 |
| MUT-R8C-12 | guard | 운영 전환 원자성 보장 표기 | RB-27·32·34 |
| MUT-R8C-13 | guard | 커밋 후 재확인 실패를 COMMITTED 로 | RB-23 |
| MUT-R8C-14 | guard | COMMIT 불명확 시 재대조 제거 | RB-21 |

- **14/14 KILLED · SURVIVED 0** · 전건 원복 후 3파일 sha·바이트 동일(`correction-history-snapshot.ts dd8a173d…`, `reports.ts 47afb901…`, `rollback_guard.mjs 34db540e…`) · 재빌드 rc 0 (`results/mutations-r8c.json`).
- 개발 중 MUT-R8C-04 가 1차 실행에서 SURVIVED → HT-10 에 “범위 밖 partial 상태에서 `resolve` 는 직접 결정을 내리지 않는다” 단언을 추가하고 단위시험에도 같은 단언을 넣어 KILLED 확인(변이가 실제로 잡아낸 공백이었다).

---

## 9. 기존 회귀

| 시험 | 결과 | 증거 |
|---|---|---|
| H-01~14 (실 PG·실 HTTP) | **14/14 · 113/113**(HTTP 141, egress 0) | `results/h-post-r8c/r5c-h.json` |
| R6C-01~04 | **4/4 · 34/34**(HTTP 39) | `results/r6c-post-r8c/r6c-verify.json` |
| RB-01~16(r7c-2 회귀, r8c 가드) | **17/17** (RB-09b 포함) | `results/rb-legacy16-r8c/r7c-rb-post.json` |
| HT 단위(R7-C 8건, 1건 기대값만 새 계약으로 교체) | **8/8** | `logs/unit/test-d03-r7c-history-attribution.log` |
| 단위 R5-C 11 + R6-C 14 | **25/25**(시험 파일 무수정) | `logs/unit/` |
| 신규 단위 R8-C | **11/11** | `logs/unit/test-d03-r8c-restore-attribution.log` |
| 롤백 호환 22검사(HEAD·R4-G 실 dist + r8c 가드) | **22/22**(HTTP 20) | `results/rollback-legacy-r8c/r7c-rollback-legacy.json` |
| Chromium 관리자 이력 종단 | **25/25**(console 0, 비루프백 4차단, 93.1s) | `results/history-browser-r8c/r5c-admin-browser.json` + 스크린샷 3장 |
| 지정 회귀 17파일 | ZF 18 · ZE 18 · ZC 18 · R5-A 30 · ZB/FB 22 · ZA 10 · P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · dart-golden 1(14 단언 diff 0) · parser-root-cause 17 · R5-C 11 · R6-C 14 · R7-C 8 · R8-C 11 — **전건 PASS** | `results/designated-regressions.json` |
| parse-golden-corpus | **3/4**(snapshotMismatch 88) — **R7-G 기준선과 동일한 기존 불일치** | `logs/unit/test-parse-golden-corpus.log` |

- 참고: R7-C 단위시험 1건(HT-04)의 “완전성 미보증 조회는 partial 표시 + 기존 restorable 유지” 단언을 **새 계약(partial 은닉)** 으로 교체했다. 교체 사유·변경 전후 단언은 §10.3에 적었다(덮어서 숨기지 않고 남긴다).

---

## 10. 정직 공개 (한계·판단 근거·잔여 위험)

### 10.1 power-map 라우트는 파일 경계로 무수정

- 브리프가 `routes/admin/power-map.ts` 수정을 금지했으므로 그대로 두었다. 그 결과 power-map 경로는 **partial 만 `unverified` 로 거부**되고(실측 R08 409), “참조 대상 직접 조회 + expectedReceiptNo/DisclosureId 전달”은 하지 않는다.
- 영향: power-map 경로에서 RESTORE 봉투가 **범위 안 대상**을 참조하면 lib 판정상 `partial`(대상 행을 넘기지 않으므로) 이 되어 **정상 복원도 409로 막힌다**. 실측 R10이 보여주듯 power-map의 *일반 편집 복원*(EDIT 봉투)은 정상 200이고, 막히는 것은 RESTORE 봉투 복원뿐이다.
- 후속 과제: power-map 라우트에 reports 와 같은 범위 사실 전달을 넣는 별도 작번(권고 코드는 R7-C 부록 A §5.1 과 동일 형태).

### 10.2 HT-17 — v2 봉투 씰의 근본 한계

v2 씰은 봉투 **내용**만 보호하고 “이 봉투가 어느 공시·행에서 생성됐는지”를 결박하지 않는다. 따라서 다른 공시의 EDIT 봉투가 행 메타(접수번호·공시 ID)와 일치하도록 복사되면 현재 계약으로는 탐지할 수 없다. R8-C 는 이것을 **응답 필드(`attributionBinding="V2_CONTENT_ONLY"`)와 문서로 공개**하고, 근본 해결(봉투 v3 에 행·공시 범위 결박)은 후속 설계 과제로 남긴다(감사 §11.4 C).

### 10.3 기존 단위시험 기대값 1건 교체 (HT-04)

- 변경 전: 완전성 미보증 조회에서 `afterStoredBasis="DIRECT_SNAPSHOT"`·`restorable=true`·`attributionStatus="partial"`.
- 변경 후: `afterStoredBasis="UNVERIFIED"`·`afterStored=null`·`restorable=false`·`restoreBlockedReason="ATTRIBUTION_MISMATCH"` (partial 상태·issue 코드는 그대로 유지).
- 근거: v8.38 §11.5 HT-22 “부분 검증된 행의 관리자 화면 — 검증 완료로 오인시키지 않음” 및 §11.3 “partial 은 unverified 가 아니다” 지적. 다른 7건(HT-01·02·03·05·06·07·08)의 단언은 손대지 않았다.

### 10.4 롤백 가드 운영 절차 의존성

- `LOCK TABLE EXCLUSIVE` 는 가드 트랜잭션 동안만 유효하다. 커밋 후 구버전 전환 완료까지의 쓰기 차단은 운영 절차가 담당한다(§6, 계약 문서 §5). 도구가 이 구간을 강제하지 못한다는 사실을 결과 구조(`operationalCutover.guaranteed=false`)로 남겼다.

### 10.5 시험 환경·투명 기록

- 모든 DB 시험은 격리 PG18.7(55457)에서 실행했고, `NODE_OPTIONS` egress preload 로 비루프백 연결을 차단했다(차단 기록은 각 결과 폴더의 `*.egress.jsonl`).
- COMMIT 응답 유실은 실제 TCP 프록시로 재현했으며, 서버 측 커밋 여부는 별도 연결 재대조로 확인했다. 프록시는 시험 하네스에만 있고 제품·가드 코드에는 없다(가드에는 표준 장애 주입 훅만 존재, 기본 비활성).
- 롤백 호환 22검사는 첫 실행에서 결과 폴더의 이전 백업 파일(`rollback-backup-1.json`) 때문에 `BACKUP_EXISTS` 로 15/22가 났다. 이는 **도구 계약(덮어쓰기 금지)이 정상 작동한 결과**이고, 결과 폴더를 비운 뒤 재실행해 22/22를 확인했다(기록 왜곡 방지를 위해 이 사실을 남긴다).

---

## 11. 파일·계보

| 구분 | 내용 |
|---|---|
| 제품 패치 | `r8c-from-r7g.patch` — 4파일(+354/−18) · `artifacts/api-server/src/lib/correction-history-snapshot.ts`(+101/−… ) · `src/routes/admin/reports.ts`(+56) · `test/d03-r7c-history-attribution.test.mjs`(기대값 1건) · **신규** `test/d03-r8c-restore-attribution.test.mjs`(206줄) |
| 제품 파일 sha256 | `correction-history-snapshot.ts` `dd8a173df2d9608d4d1295b511e64bcdb832e87271ddaf74fe59901d97c0d281` · `reports.ts` `47afb9014a75a6a7b07b0710e8ee019ca147f7def6f7588d547fec74ea9830ee` · `d03-r7c-history-attribution.test.mjs` `876eeb37…` · `d03-r8c-restore-attribution.test.mjs` `cf871611…` |
| 운영 도구(제품 패치 미포함) | `scripts/rollback_guard.mjs` — toolVersion **`r8c-1`**, 1,181줄, sha256 **`34db540ec593d2ce5b0a8a120f4d5a56bef6e4d187f091547d9f750aaa04e3a5`** |
| 문서 | `ROLLBACK-GUARD-OPERATIONAL-CUTOVER-CONTRACT-R8C.md` · `EXT-R7-15-CHECK-NULL-LOGIC-PROPOSAL-R8C.md` · 본 보고서 |
| 시험 스크립트 | `scripts/` — `r8c_ht_probe.mjs`(HT-01~22) · `r8c_route_verify.mjs`(R01~R10, 실 HTTP) · `r8c_rb_verify.mjs`(RB-17~34, TCP 프록시 포함) · `r8c_check_truth.py` · `run_r8c_mutations.py` · `run_designated_r8c.py` · `r8c_iso_pg.py`/`r8c_iso_runner.py` · 회귀 스크립트 사본 |
| 결과 | `results/` — `ht-pre`·`ht-post`·`route-pre`·`route-post`·`rb-r8c-pre`·`rb-r8c-post`·`rb-legacy16-r8c`·`rollback-legacy-r8c`·`h-post-r8c`·`r6c-post-r8c`·`history-browser-r8c`·`designated-regressions.json`·`mutations-r8c.json`·`ext-r7-15-check-truth.json`·`boundary-check.json` |
| 로그 | `logs/` (빌드·단위·프로브) · `logs/unit/` |

### 11.1 교정 계보

| 순서 | 태그 | 내용 |
|---|---|---|
| 0 | `p0` | 제품 HEAD `2d06f523` 깨끗한 `git archive` |
| 1 | `r7g` | `cumulative-r7-from-head.patch`(`3a77e843…`, 96파일) 적용 · 1,491파일 |
| 2 | 작업 트리 | R8-C 4파일(+354/−18) · `git apply --check` rc 0(깨끗한 R7-G) → 적용 후 `diff -rq` 0줄 |

---

## 12. 경계·정리

| 항목 | 결과 |
|---|---|
| `/workspace/dart` | HEAD `2d06f523…` · tree `95eee996…` **무변경**(status 는 기존 미추적 `BLOCKED.md`·`reports/` 그대로) |
| 입력 아티팩트 | `cumulative-r7` `3a77e843…` · `rollback_guard r7c-2` `fba2fbd8…` · `v8.38` `4ebaec14…` — **3/3 일치** |
| 동결 증거 | R6-G 466 · R7-A 69 · R7-B 439 · R7-C 243 · R7-G 911 = **2,128 OK / FAILED 0** |
| DDL·운영 스키마 | 변경 0(EXT-R7-15 는 임시 시험 테이블 측정 후 삭제, 잔여 0) |
| GitHub · CI · 운영 DB · IAAS | 접촉 0 |
| PG | `pg_ctl -m fast stop` 완료 · postmaster.pid 없음 · **55457 FREE**(55454·55455 도 FREE) |
| 임시 트리 | `/workspace/.tmp/d03_r8c` 삭제(잔여 0) |
