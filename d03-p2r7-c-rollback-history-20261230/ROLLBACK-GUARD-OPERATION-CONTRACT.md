# D-03 P2-R7-C 부록 B — 롤백 가드 처리 순서·운용 계약 (EXT-R6-13·EXT-R6-14)

- 대상: `scripts/rollback_guard.mjs` (toolVersion `r7c-2`, 745줄) — 제품 저장소 밖 운영 도구(제품 패치 미포함, R6-C 와 동일 위치).
- 판정 로직은 제품 모듈 `dist/lib/correction-history-snapshot.mjs` 의 `classifyCorrectionHistoryRowForRollback`·`summarizeCorrectionHistoryRollback` 을 그대로 쓴다(무변경).

## 1. 교정 전(R6-C) 순서와 결함

```text
SELECT 전체 이력 (L70, 트랜잭션 밖) → 분류 → 백업 payload 메모리 구성 → sha256
→ BEGIN → UPDATE(원 봉투 → 초안) → rowCount 검사 → COMMIT (L110)
→ writeFileSync(백업) (L115) → 재조회·잔여 봉투 검사
```

- **EXT-R6-13**: `COMMIT` 뒤에 백업 파일 기록 → 디렉터리 부재·권한·ENOSPC·프로세스/VM 장애 시 DB 는 이미 변경됐는데 원본 봉투 복원 수단이 없다.
- **EXT-R6-14**:
  - 대상 조회가 트랜잭션 밖 → 조회 후 새 이력이 생기면 기존 행만 바꾸고 실패(부분 전환).
  - 쓰기 통제 없음 → 동시 정정 쓰기를 막지 못한다.
  - `restore-backup` 이 행별 불일치를 모은 뒤에도 나머지를 `COMMIT` → 실패 종료인데 DB 는 부분 복원.
  - 복원 대상 신원(환경·DB·접수번호) 미확인.

## 2. 교정 후 처리 순서 (`--mode downgrade`)

| # | 단계 | 실패/장애 시 |
|---:|---|---|
| 1 | 대상 DB·스키마 신원 확인 (`current_database`, `current_schema`, `system_identifier`, 테이블 OID, 열 목록·`schemaFingerprint`, 필수 열 누락) | 필수 열 누락 → rc 1, 변경 0 |
| 2 | `BEGIN` → `SET LOCAL lock_timeout` → `pg_advisory_xact_lock(hashtext('d03_rollback_guard'), hashtext(db||':'||schema))` → `LOCK TABLE public.dart_disclosure_extraction_corrections IN EXCLUSIVE MODE` | 락 획득 실패 → ROLLBACK rc 1, 변경 0 |
| 3 | 락 안에서 전체 이력 `SELECT`·분류(비신뢰 차단 rc 3) | 차단 시 ROLLBACK |
| 4 | 백업 payload 구성(v2: target 신원·summaryBefore·rows[원본 봉투·행 지문·치환 초안·초안 지문]·workId·environment) | — |
| 5 | `O_WRONLY|O_CREAT|O_EXCL(0600)` 로 **고유·비덮어쓰기** 생성 → write → `fsync(파일)` → `fsync(디렉터리)` → **재읽기 검증**(바이트 동일·JSON·sha256·행 전수·행/초안 지문) | EEXIST → `BACKUP_EXISTS` rc 1(기존 백업 보존)·변경 0. 그 밖 실패 → 이번 실행이 만든 파일만 제거(`backupFileRemoved`) 후 ROLLBACK rc 1·변경 0 |
| 6 | 디스크에서 다시 읽은 백업 행 ↔ 트랜잭션 안 실제 DB 행 대조(id·receipt_no·disclosure_id·원본 JSON 정규화 비교·행 지문·봉투 행 집합 일치) | 불일치 → ROLLBACK rc 1 (BACKUP_DB_COMPARE_MISMATCH)·변경 0 |
| 7 | 조건부 `UPDATE ... WHERE id=$1 AND receipt_no=$3 AND disclosure_id IS NOT DISTINCT FROM $4 AND corrected_extracted=$5::jsonb` — 전건 `rowCount=1` | 하나라도 0 → ROLLBACK rc 1·변경 0 |
| 8 | 같은 트랜잭션 검증: 모든 치환 값 일치 · 잔여 봉투 `0` · `summaryAfter.envelopeRows=0` | 불일치 → ROLLBACK rc 1·변경 0 |
| 9 | `COMMIT` | — |
| 10 | 별도 연결로 외부 재확인(봉투 0·행 값 일치) + `<backup>.committed.json` 기록(best-effort) | 재확인 실패 → `rollbackAllowed=false` rc 1 |

- 불변식: **DB 에서 원본 이력을 제거하기 전에, 원본을 복원할 수 있는 내구성 있는 백업이 디스크에 재읽기 검증까지 끝난 상태로 존재한다.**
- `check` 모드: 락 없이 신원 확인 + 분류 → 봉투 잔존 시 rc 2.

## 3. 백업 형식 v2

```json
{
  "version": 2, "tool": "rollback_guard.mjs", "toolVersion": "r7c-2",
  "generatedAt": "...", "workId": "--work-id 또는 null", "environment": "--environment 라벨 또는 null",
  "target": { "database": "...", "schema": "...", "role": "...", "serverVersion": "...", "serverAddr": "127.0.0.1",
              "serverPort": 55454, "dataDirectory": "...", "systemIdentifier": "...", "table": "dart_disclosure_extraction_corrections",
              "tableOid": "...", "columns": [...], "missingRequiredColumns": [], "schemaFingerprint": "..." },
  "summaryBefore": { ... },
  "rows": [ { "id", "disclosureId", "receiptNo", "action", "issue", "operation", "source", "restoreOfCorrectionId",
              "originalCorrectedExtracted", "originalRowFingerprint", "downgradedDraft", "downgradedDraftFingerprint" } ],
  "sha256": "<JSON.stringify(payload) 의 sha256>"
}
```

- `originalRowFingerprint = sha256(canonicalJson({id, disclosureId, receiptNo, correctedExtracted}))`, `downgradedDraftFingerprint = sha256(canonicalJson(downgradedDraft))`.
- v1(R6-C) 백업은 신원·행 지문이 없어 `restore-backup` 이 `UNSUPPORTED_BACKUP_VERSION` rc 4 로 거부한다(R6-C 는 배포 전이라 운영 v1 백업 없음).

## 4. `--mode restore-backup` (전체 원자성·신원 확인)

1. 백업 파일 읽기·파싱 → `version=2` 확인 → `sha256` 재계산 대조 → 행별 원본/초안 지문 대조 (불일치 → rc 1, DB 무변경).
2. 대상 신원 대조: `database`·`schema`·`table`·`schemaFingerprint`·`systemIdentifier`·`environment`(둘 다 있을 때) 불일치 → **rc 4 `TARGET_IDENTITY_MISMATCH`**, DB 무변경.
3. `BEGIN` → `LOCK TABLE ... IN EXCLUSIVE MODE` → 행별 현재 상태 분류:
   - `needs_restore` (현재 = 치환 초안) / `already_restored` (현재 = 원 봉투) / `missing` / `receipt_mismatch` / `disclosure_mismatch` / `unexpected_current`.
4. 판단:
   - 불일치 행이 하나라도 있으면 **전체 ROLLBACK · rc 4 `RESTORE_PRECONDITION_FAILED`** (`restored:0`, `mismatches[{id,reason}]`) — 부분 복원 커밋 없음, 삭제된 이력 임의 재생성 없음.
   - 전부 `already_restored` → 변경 0 **멱등 성공 rc 0** (`idempotentNoop:true`, `alreadyRestored:N`, 백업 무변경).
   - 일부만 `already_restored` 인 혼합 상태 → 기본 차단 rc 4 `PARTIAL_RESTORE_STATE`; `--allow-resume` 명시 시 `needs_restore` 행만 조건부 복원(`resumedFromPartial:true` 기록).
   - 전부 `needs_restore` 또는 재개 → 조건부 `UPDATE ... WHERE id AND receipt_no AND disclosure_id AND corrected_extracted=치환 초안` 전건 `rowCount=1` → 같은 트랜잭션에서 전 행이 원 봉투와 일치하는지 재검증 → **COMMIT**.
5. 별도 연결로 외부 재확인.

## 5. 종료 코드

| 코드 | 의미 |
|---:|---|
| 0 | 안전/완료 (check: 봉투 0행 · downgrade/restore 성공 · restore 멱등 무변경 포함) |
| 2 | check: 봉투 잔존 — 무다운그레이드 롤백 불가 |
| 3 | 비신뢰 봉투로 차단(대체 초안 없음은 `--allow-untrusted` 라도 항상 차단) |
| 4 | restore: 대상 신원 불일치 / 복원 precondition·부분 상태 불일치 — **DB 무변경** |
| 1 | 오류(백업 실패·검증 실패·동시 변경·락 시간 초과 등) — **DB 변경 0** |

## 6. 운용 절차(운영 롤백 계약 — 감사 §19.1 의 스크립트 외 항목 포함)

1. 관리자 정정·복원 쓰기 중지(관리자 트래픽 드레인) 및 이력 생성 백그라운드 경로 확인.
2. `--mode check` → rc 0 이면 다운그레이드 불필요(바로 구버전 전환 가능), rc 2 면 다음 단계.
3. `--mode downgrade --backup <고유경로> [--work-id <작번>] [--environment <운영라벨>]` → rc 0 확인(`remainingEnvelopeRows=0`, `externalRecheck.ok=true`).
4. 구버전 코드 배포·전환 완료 후 상태 재확인(가드 check rc 0 / 구버전 GET 이력 평문 확인) — 전환 직전 새 이력이 생기면 check 가 rc 2 로 잡는다.
5. 재전진이 필요하면 `--mode restore-backup --backup <같은 파일> --environment <같은 라벨>` → rc 0 및 외부 재확인.
- 가드의 `LOCK TABLE EXCLUSIVE` 는 **가드 실행 중**에만 유효하다. 가드 종료 후 전환 전까지의 쓰기 차단은 운영 절차(1번)가 담당한다 — 이는 스크립트 내부만으로 해결할 수 없는 항목임을 감사 §19.1 이 명시했고, 본 도구는 그 구간의 쓰기를 DB 락으로 강제하지 않는다.
- `--environment` 라벨은 격리·개발·운영 백업 혼동 방지용이며, 기록된 라벨과 복원 시 라벨이 다르면 차단된다.

## 7. 시험 전용 장애 주입(기본 비활성)

- `ROLLBACK_GUARD_TEST_FAULT=backup-write-enospc|backup-fsync-fail|backup-readback-corrupt|crash-after-backup|crash-mid-update|crash-after-commit`
  - `crash-*` 는 실제 `SIGKILL` 로 프로세스 비정상 종료를 재현한다(열린 트랜잭션은 연결 단절로 서버가 원복).
- `ROLLBACK_GUARD_TEST_HOLD_MS=<N>` — 락 획득·백업 검증 뒤 UPDATE 전까지 N ms 보유(동시 쓰기 차단 55P03 실측용).
- 환경 변수가 비어 있으면 정상 경로와 완전히 동일하게 동작한다.
