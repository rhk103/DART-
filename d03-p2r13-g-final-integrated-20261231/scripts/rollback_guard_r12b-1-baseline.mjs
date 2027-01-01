#!/usr/bin/env node
/**
 * D-03 P2-R6-C → P2-R7-C → P2-R8-C → P2-R9-C → P2-R10-C → P2-R11-B → P2-R12-B — 정정 이력 봉투 v2/v3 롤백 안전 가드 (무DDL 다운그레이드 도구).
 *
 * R12-B (v8.42 EXT-R11-03·EXT-R11-08·EXT-R11-09) 교정:
 *   · EXT-R11-03: 최종 R11-G v3 후보 트리의 정정 이력 봉투(originReceiptNo·originDisclosureId·originCorrectionId)를
 *     신뢰 판정에 반영한다 — v3 봉투의 개별 이력 행 id(originCorrectionId)가 실제 행 id 와 다르거나 공시 출처
 *     (originReceiptNo·originDisclosureId)가 행의 접수번호·공시 id 와 다르면 classify 결과(direct)를 그대로 믿지 않고
 *     block_untrusted(ORIGIN_ROW_ID_MISMATCH·ORIGIN_PROVENANCE_MISMATCH 등)로 차단한다. v3 RESTORE 계보(대상 행
 *     부재·타 공시·비신뢰 대상·원천 불일치)도 같은 신뢰 판정에 포함한다. v2 봉투·레거시 계약은 그대로 유지한다.
 *   · EXT-R11-08: 트랜잭션 사실(transactionFact: NOT_STARTED→IN_TRANSACTION→COMMIT_ATTEMPTED→COMMITTED_CONFIRMED|
 *     ROLLBACK_CONFIRMED|OUTCOME_UNKNOWN)을 추적한다. COMMIT 응답을 정상 수신(COMMITTED_CONFIRMED)한 뒤 예상하지 못한
 *     예외가 발생해도 ROLLED_BACK 으로 되돌리지 않는다 — commitOutcome=COMMITTED·databaseChanged=true·
 *     databaseOperationSucceeded=true·operationalEvidenceComplete=false·legacyCodeStartAllowed=false·
 *     reconciliationRequired=true·rc 6(POST_COMMIT_PROCESSING_FAILED). COMMIT_ATTEMPTED/OUTCOME_UNKNOWN 은 rc 5
 *     COMMIT_OUTCOME_UNKNOWN(databaseChanged=null)을 유지한다.
 *   · EXT-R11-09: 모든 종료 분기(비변경·검증 실패·예외 분기 포함)에 상태 필수 키를 일관되게 채운다 —
 *     databaseOperationSucceeded·dataCompatibleWithLegacyCode·operationalEvidenceComplete·operationalCutoverReady(false)·
 *     operationalCutoverComplete(false)·operationalCutoverPrerequisitesMet(false)·legacyCodeStartAllowed·
 *     databaseChanged(3값 true/false/null)·reconciliationRequired·commitOutcome.
 *
 * R11-B (v8.41 EXT-R10-14~18) 교정:
 *   · EXT-R10-14 (BLOCKER): 실제 DML 대상(`public.dart_disclosure_extraction_corrections`)과 환경 신원 조회·락 식별의
 *     기준을 단일 상수 TARGET 하나로 통일했다. 이전 코드는 OID·열·schemaFingerprint 를 current_schema() 에서 읽어,
 *     search_path 가 다른 스키마를 가리키면 동명의 다른 테이블을 신원으로 확인한 채 실제로는 public 테이블을
 *     변경할 수 있었다. 이제 모든 신원 조회는 TARGET.schema 로 명시 제한하며 current_schema()/search_path 는
 *     관측 진단 필드(currentSchemaObserved·searchPathObserved)로만 기록한다. 대상 테이블 부재는 TARGET_TABLE_ABSENT(rc 4).
 *   · EXT-R10-15: check 모드는 승인 기준 신원을 비교하지 못하므로 배포 대상 환경 동일성을 UNVERIFIED 로 분리 보고한다 —
 *     관찰 봉투 수·dataCompatibleWithLegacyCode(관측 대상 내부)와 deploymentTargetIdentityMatch(UNVERIFIED),
 *     legacyCompatibilityVerified=false, legacyCodeStartAllowed=false, operationalCutoverComplete=false 를 구분한다.
 *   · EXT-R10-16: 스냅샷은 요청값(snapshotRequested)과 서버 관측값(serverIsolation/serverReadOnly)을 분리하고
 *     snapshotBeginAccepted·snapshotServerSettingsVerified·snapshotConsistencyConfirmed 를 판정에 넣는다.
 *     서버 관측 설정이 기대와 다르거나 설정 조회가 실패하면 externalRecheckVerified=true 의 근거로 쓰지 않는다.
 *   · EXT-R10-17: COMMIT 완료 기록도 백업과 같은 내구성 절차를 따른다 — 신규 배타 생성(O_EXCL, 기존 기록 덮어쓰기 거부) →
 *     전체 쓰기 → fsync(파일) → fsync(부모 디렉터리) → 재읽기 바이트·sha256·필수 필드 대조. 모든 단계 성공에만
 *     commitRecordDurable=true, 실패 시 이번 호출이 만든 파일만 제거하고 단계·코드를 기록한다.
 *   · EXT-R10-18: DB 작업 성공(databaseOperationSucceeded)·구버전 데이터 호환(dataCompatibleWithLegacyCode)·
 *     운영 증거 완성(operationalEvidenceComplete)·운영 전환 준비를 분리한다. 운영 증거 미완료 COMMITTED 는
 *     rc 0 이 아니라 신규 rc 6(COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE) 으로 종료하고 legacyCodeStartAllowed=false,
 *     operationalCutoverReady=false 로 보고한다.
 *
 * R10-C (v8.40 EXT-R9-10·EXT-R9-11) 교정:
 *   · EXT-R9-11(a): 필수 환경 신원 필드가 한쪽 또는 양쪽 결측(null/undefined/"")이면 일치로 승격하지 않고
 *     ENV_IDENTITY_UNPROVEN 으로 fail-closed 처리한다(락 전후 비교·외부 재확인·재대조 모두 동일 3값 판정).
 *     양쪽 결측("" == "")을 MATCH 로 보던 결함을 제거했다.
 *   · EXT-R9-11(b): 커밋 후 외부 재확인·COMMIT 불명확 재대조의 여러 조회(대상 신원 → 봉투 잔여 수 → 대상 행)를
 *     하나의 REPEATABLE READ READ ONLY 트랜잭션(단일 스냅샷)으로 묶어 서로 다른 시점의 결과를 결합하지 않는다.
 *     결과의 snapshot 필드에 격리 수준·읽기 전용·단일 트랜잭션 및 서버가 보고한 실제 설정을 기록한다.
 *   · EXT-R9-11(§14.3): 커밋 성공 뒤 운영 증거를 DB 성공과 분리 기록한다 — externalRecheckVerified·
 *     commitRecordDurable·operationalEvidenceComplete(완료 기록 파일 fsync 성공 여부 실측).
 *   · EXT-R9-10: COMMIT 거부 판정(serverRejectedCommit)은 SQLSTATE 허용목록(23000/23001/23502/23503/23505/23514/
 *     23P01/27000/44000)에 더해 실제 PostgreSQL 서버 ErrorResponse 증거(severity + code + file/line/routine)를
 *     요구한다. 클라이언트·드라이버 수준 예외(서버 응답 미입증)는 허용목록 코드가 같아도 ROLLED_BACK 으로
 *     단정하지 않고 COMMIT_OUTCOME_UNKNOWN 으로 보존한다. COMMIT 응답의 명령 태그가 COMMIT 이 아니면
 *     (COMMIT_TAG_MISMATCH) 성공을 확정하지 않고 COMMIT_OUTCOME_UNKNOWN 으로 처리한다.
 *
 * R9-C (v8.39 EXT-R8-09·10·11) 교정:
 *   · EXT-R8-09: COMMIT 예외를 5자리 코드 형태(^[0-9A-Z]{5}$)만으로 확정 롤백 처리하던 판정을 폐기하고,
 *     PostgreSQL 공식 SQLSTATE 중 커밋 이전 확정 거부가 보장되는 화이트리스트(23xxx·44xxx·27000)만
 *     ROLLED_BACK 으로 분류한다. 08xxx 연결 오류·57P01~03 종료·XX000·40001/40P01·EPIPE·ECONNRESET·무코드 오류는
 *     모두 COMMIT_OUTCOME_UNKNOWN(rc 5)으로 보존하고 별도 연결 재대조 결과에 따라 판정한다.
 *   · EXT-R8-10: restore-backup 결과에서 작업 성공(restoreSucceeded/operationSucceeded)과 구버전 호환
 *     (legacyCompatible/legacyCodeStartAllowed/rollbackAllowed/remainingV2Count)을 분리한다. v2 봉투를 다시 만든
 *     성공·멱등 결과는 restoreSucceeded=true 이되 rollbackAllowed=false · legacyCompatible=false 이다.
 *   · EXT-R8-11: 커밋 후 외부 재확인·결과 불명확 재대조에서 대상 환경 신원(identityChanged)과 행 신원 집합
 *     (id+receipt_no+disclosure_id)을 함께 대조하고 불일치를 거부한다.
 *   · EXT-R8-M02: 백업 정리(unlink) 실패를 무시하고 backupFileRemoved 를 기록하지 않도록 실제 삭제 성공 여부로 기록한다.
 *
 * R8-C (v8.38 EXT-R7-11~14) 교정:
 *   · EXT-R7-11: 백업 부모 디렉터리 open/fsync 실패(미지원 포함)를 무시하지 않고 BACKUP_DIR_FSYNC_FAILED/
 *     BACKUP_DIR_OPEN_FAILED 로 중단(fail-closed, 파일 제거·DB 변경 0).
 *   · EXT-R7-12: COMMIT 을 분리 try 로 실행하고 결과 불명확(연결 단절·응답 유실) 시 dbChanged 0 을 보고하지 않고
 *     commitOutcome="COMMIT_OUTCOME_UNKNOWN" · databaseChanged=null · rollbackAllowed=false ·
 *     reconciliationRequired=true · rc 5 로 분리 보고한다(별도 연결 재대조 결과는 reconciliation 필드에 기록).
 *     COMMIT 성공 후 외부 재확인 실패도 COMMITTED_RECHECK_FAILED 로 분리한다.
 *   · EXT-R7-13: 대상 신원을 MATCH/MISMATCH/UNVERIFIED 로 판정(fail-closed)하고, 쓰기 락 획득 뒤 같은 연결에서
 *     신원을 재확인해 락 전후 오브젝트 변경 시 중단한다(TARGET_IDENTITY_CHANGED).
 *   · EXT-R7-14: 결과 JSON 에 atomicity.database(단일 트랜잭션 원자성) 와 atomicity.operationalCutover(보장 안 됨·
 *     운영 절차 필요) 를 분리 기록하고 rollbackAllowed 는 "검사 시점 DB 호환" 으로 한정한다(rollbackAllowedScope).
 *
 * R7-C (v8.37 EXT-R6-13·EXT-R6-14) 교정 — 안전한 처리 순서:
 *
 * 이전 버전 코드(HEAD·R4-G 이전)는 `dart_disclosure_extraction_corrections.corrected_extracted` 를
 * 그대로 제출 초안으로 읽는다. 무DDL 봉투 v2 가 남아 있는 DB 로 이전 코드를 되돌리면 봉투 객체가
 * 관리자 초안으로 오인되고(HEAD 구 UI 복구는 봉투를 보고서 extracted 에 저장할 수 있음) 위험하다.
 *
 * R7-C (v8.37 EXT-R6-13·EXT-R6-14) 교정 — 안전한 처리 순서:
 *   1. 대상 DB·스키마 신원 확인 (database·schema·system_identifier·테이블 OID·열 지문).
 *   2. 정정 이력 테이블 쓰기 통제: BEGIN → SET LOCAL lock_timeout → LOCK TABLE ... IN EXCLUSIVE MODE
 *      (읽기는 허용, INSERT/UPDATE/DELETE 는 커밋까지 차단) + 세션 advisory lock(가드 동시 실행 배제).
 *   3. 락 안에서 대상 행·원본 봉투 확보(전체 이력 조회는 트랜잭션 밖에 두지 않는다 — EXT-R6-14).
 *   4. 고유하고 덮어쓰지 않는 백업 생성(O_CREAT|O_EXCL, 기존 파일 있으면 거부).
 *   5. 백업 내구성: write → fsync(파일) → fsync(디렉터리) → 재읽기 바이트·sha256·행 전수 검증.
 *   6. 백업 파일의 행과 트랜잭션 안의 실제 DB 대상 행 대조(id·접수번호·disclosure_id·원본 JSON·지문).
 *   7. 같은 트랜잭션에서 조건부 UPDATE (id + receipt_no + disclosure_id + 원본 JSON 일치).
 *   8. 모든 대상 rowCount=1 · 잔여 봉투 0 · 치환값 일치를 같은 트랜잭션 안에서 검사.
 *   9. 모든 조건 충족 시에만 COMMIT. 실패·장애 시 ROLLBACK → DB 변경 0.
 *  10. 커밋 완료 기록(출력 JSON + `<backup>.committed.json` best-effort) 및 별도 연결로 외부 재확인.
 *
 * restore-backup (EXT-R6-14 원자성·신원 확인):
 *   · 백업 sha256·행 지문 검증 → 대상 DB 신원(환경 라벨 포함) 대조 불일치 시 차단.
 *   · BEGIN → LOCK TABLE EXCLUSIVE → 행별 현재 상태 분류(needs_restore / already_restored / 불일치).
 *     - missing(삭제된 이력)·접수번호·disclosure 불일치·예기치 않은 현재값이 하나라도 있으면 전체 ROLLBACK
 *       (임의 재생성·부분 복원 금지).
 *     - 전부 already_restored → 변경 0 의 멱등 성공(중복 변경·백업 훼손 금지).
 *     - 일부만 already_restored(혼합) → 기본 차단(--allow-resume 명시 시 needs_restore 행만 재개, 기록).
 *   · 조건부 UPDATE 전건 rowCount=1 + 같은 트랜잭션 재검증 후에만 COMMIT(전체 원자성).
 *
 * 판정 로직 자체는 제품 모듈(`dist/lib/correction-history-snapshot.mjs`)의
 * `classifyCorrectionHistoryRowForRollback`·`summarizeCorrectionHistoryRollback` 을 그대로 쓴다.
 *
 * 사용:
 *   node rollback_guard.mjs --dsn postgres://... --module <api>/dist/lib/correction-history-snapshot.mjs \
 *        --pg-module <api>/package.json --mode check [--environment LABEL]
 *   ... --mode downgrade --backup rollback-backup.json [--allow-untrusted] [--work-id ID] [--environment LABEL]
 *   ... --mode restore-backup --backup rollback-backup.json [--environment LABEL] [--allow-resume]
 *
 * 환경 변수(시험 전용 장애 주입 — 설정하지 않으면 정상 경로와 완전히 동일):
 *   ROLLBACK_GUARD_TEST_FAULT=backup-write-enospc|backup-fsync-fail|backup-readback-corrupt|
 *                               crash-after-backup|crash-mid-update|crash-after-commit
 *   ROLLBACK_GUARD_TEST_HOLD_MS=<N>  락 획득·백업 검증 뒤 UPDATE 전까지 N ms 보유(동시 쓰기 차단 실측용)
 *
 * 종료코드: 0 안전/완료 · 2 봉투 잔존(무다운그레이드 롤백 불가) · 3 비신뢰 봉투로 차단 ·
 *           4 복원 대상 신원/상태 불일치(원자적 무변경) · 1 오류(백업 실패 등 DB 무변경) ·
 *           5 COMMIT_OUTCOME_UNKNOWN 또는 COMMITTED_RECHECK_FAILED — 별도 연결 재대조·운영자 판정 필요 ·
 *           6 COMMITTED(외부 재확인 성공) 이되 운영 증거(완료 기록) 미완성 — DB 변경은 존재, 구버전 기동·전환 보류
 */
import { createRequire } from "node:module";
import { createHash } from "node:crypto";
import {
  closeSync, constants as fsConstants, fsyncSync, openSync, readFileSync, unlinkSync, writeSync, writeFileSync,
} from "node:fs";
import { dirname } from "node:path";
import { pathToFileURL } from "node:url";

const TOOL_VERSION = "r12b-1";
const BACKUP_VERSION = 2;
/** EXT-R10-14: 실제 DML 대상과 환경 신원 조회·락 식별의 단일 근거(SSOT).
 *  이전 구현은 DML 은 `public.dart_disclosure_extraction_corrections` 로 고정하면서
 *  OID·열·schemaFingerprint 와 advisory lock 은 `current_schema()` 를 썼다. search_path 가 다른 스키마를 먼저
 *  가리키면 동명의 다른 테이블을 "대상 신원"으로 확인한 채 실제로는 public 테이블을 변경할 수 있다.
 *  스키마 이름·OID·열·지문·락 식별·백업/재확인 대상이 모두 이 TARGET 하나에서 파생한다. */
const TARGET = Object.freeze({ schema: "public", table: "dart_disclosure_extraction_corrections" });
const TABLE = `${TARGET.schema}.${TARGET.table}`;

function arg(name, fallback = null) {
  const i = process.argv.indexOf(`--${name}`);
  if (i >= 0 && i + 1 < process.argv.length) return process.argv[i + 1];
  return fallback;
}
function flag(name) { return process.argv.includes(`--${name}`); }
/** EXT-R11-09: 모든 결과에 반드시 존재해야 하는 상태 계약 키와 기본값.
 *  · false → 확인 결과 불충족, null → 결과 미확인(미판정), true → 확인 결과 충족.
 *  · operationalCutoverReady·operationalCutoverComplete 는 어떤 결과에서도 false(가드 단독으로 전환 완료를 선언하지 않는다). */
const STATE_CONTRACT_DEFAULTS = Object.freeze({
  databaseOperationSucceeded: null,
  dataCompatibleWithLegacyCode: null,
  operationalEvidenceComplete: false,
  operationalCutoverReady: false,
  operationalCutoverComplete: false,
  operationalCutoverPrerequisitesMet: false,
  legacyCodeStartAllowed: false,
  databaseChanged: null,
  reconciliationRequired: false,
});
const STATE_CONTRACT_KEYS = Object.freeze(Object.keys(STATE_CONTRACT_DEFAULTS));
function applyStateContract(payload) {
  const result = { ...payload };
  for (const key of STATE_CONTRACT_KEYS) {
    if (!Object.prototype.hasOwnProperty.call(result, key)) result[key] = STATE_CONTRACT_DEFAULTS[key];
  }
  // 불변식: 운영 전환 준비·완료는 모든 분기에서 false, 나머지 필수 키는 존재해야 한다.
  result.operationalCutoverReady = false;
  result.operationalCutoverComplete = false;
  result.reconciliationRequired = Boolean(result.reconciliationRequired);
  result.operationalEvidenceComplete = Boolean(result.operationalEvidenceComplete);
  result.operationalCutoverPrerequisitesMet = Boolean(result.operationalCutoverPrerequisitesMet);
  result.legacyCodeStartAllowed = Boolean(result.legacyCodeStartAllowed);
  if (result.commitOutcome === undefined) result.commitOutcome = "NOT_STARTED";
  return result;
}
const out = (obj, code) => { process.stdout.write(JSON.stringify(applyStateContract(obj)) + "\n"); process.exit(code); };

const dsn = arg("dsn") || process.env.DATABASE_URL;
const modulePath = arg("module");
const pgModulePath = arg("pg-module");
const mode = arg("mode", "check");
const backupPath = arg("backup");
const workId = arg("work-id");
const environment = arg("environment");
const lockTimeoutMs = Number(arg("lock-timeout-ms", "5000"));
const TEST_FAULT = process.env.ROLLBACK_GUARD_TEST_FAULT || "";
const TEST_HOLD_MS = Number(process.env.ROLLBACK_GUARD_TEST_HOLD_MS || "0");

let pg = null;
let snap = null;

/** 시험 전용 장애 주입 지점 — env 가 비어 있으면 아무 동작도 하지 않는다. */
function fault(point) {
  if (!TEST_FAULT) return;
  const tokens = TEST_FAULT.split(",").map((x) => x.trim()).filter(Boolean);
  if (!tokens.includes(point)) return;
  if (point === "backup-write-enospc") {
    const e = new Error("fault injected: ENOSPC during backup write");
    e.code = "ENOSPC";
    throw e;
  }
  if (point === "backup-fsync-fail") {
    const e = new Error("fault injected: EIO during backup fsync");
    e.code = "EIO";
    throw e;
  }
  if (point === "backup-dir-open-fail") {
    const e = new Error("fault injected: EACCES opening backup parent directory");
    e.code = "EACCES";
    throw e;
  }
  if (point === "backup-dir-fsync-fail") {
    const e = new Error("fault injected: EIO during backup parent directory fsync");
    e.code = "EIO";
    throw e;
  }
  if (point === "backup-dir-fsync-unsupported") {
    const e = new Error("fault injected: EINVAL (fsync unsupported) during backup parent directory fsync");
    e.code = "EINVAL";
    throw e;
  }
  if (point === "commit-record-fsync-fail") {
    const e = new Error("fault injected: EIO during commit record fsync");
    e.code = "EIO";
    throw e;
  }
  if (point === "commit-record-write-enospc") {
    const e = new Error("fault injected: ENOSPC during commit record write");
    e.code = "ENOSPC";
    throw e;
  }
  if (point === "commit-record-dir-open-fail") {
    const e = new Error("fault injected: EACCES opening commit record parent directory");
    e.code = "EACCES";
    throw e;
  }
  if (point === "commit-record-dir-fsync-fail") {
    const e = new Error("fault injected: EIO during commit record parent directory fsync");
    e.code = "EIO";
    throw e;
  }
  if (point === "commit-record-dir-fsync-unsupported") {
    const e = new Error("fault injected: EINVAL (fsync unsupported) during commit record parent directory fsync");
    e.code = "EINVAL";
    throw e;
  }
  if (point === "recheck-connect-fail") {
    const e = new Error("fault injected: external recheck connection failed");
    e.code = "ECONNREFUSED";
    throw e;
  }
  if (point === "post-commit-assemble-fail") {
    // EXT-R11-08 시험 전용: COMMIT 응답 수신 뒤 예상하지 못한 후처리 예외.
    const e = new Error("fault injected: unexpected exception after confirmed COMMIT");
    e.code = "POST_COMMIT_UNEXPECTED";
    throw e;
  }
  if (point === "crash-after-backup" || point === "crash-mid-update" || point === "crash-after-commit") {
    // 실제 프로세스 비정상 종료 재현 — 열린 트랜잭션은 연결 단절로 서버가 원복한다.
    process.kill(process.pid, "SIGKILL");
  }
}

/** 키 순서를 제거한 정규화 JSON (해시·비교용). */
function canonicalJson(value) {
  if (value === null) return "null";
  if (Array.isArray(value)) return `[${value.map((item) => canonicalJson(item === undefined ? null : item)).join(",")}]`;
  if (typeof value === "object") {
    const obj = value;
    const keys = Object.keys(obj).filter((k) => obj[k] !== undefined).sort();
    return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalJson(obj[k])}`).join(",")}}`;
  }
  if (typeof value === "number") return Number.isFinite(value) ? JSON.stringify(value) : "null";
  if (typeof value === "string" || typeof value === "boolean") return JSON.stringify(value);
  return "null";
}
const sha256Hex = (text) => createHash("sha256").update(text).digest("hex");
const jsonEqual = (a, b) => canonicalJson(a) === canonicalJson(b);
const draftFingerprint = (draft) => sha256Hex(canonicalJson(draft));
const rowFingerprint = (row) => sha256Hex(canonicalJson({
  id: row.id, disclosureId: row.disclosureId ?? null, receiptNo: row.receiptNo, correctedExtracted: row.correctedExtracted,
}));

/** EXT-R8-11: 행 신원(이력 id · 접수번호 · 공시 ID)을 정규화한다(백업 행·DB 행 공통). */
function rowIdentityOf(row) {
  const disclosureRaw = row.disclosureId !== undefined ? row.disclosureId : row.disclosure_id;
  return {
    id: row.id ?? null,
    receiptNo: row.receiptNo !== undefined ? row.receiptNo : row.receipt_no,
    disclosureId: disclosureRaw === undefined ? null : disclosureRaw,
  };
}
function rowIdentityMatches(expected, actual) {
  const e = rowIdentityOf(expected);
  const a = rowIdentityOf(actual);
  if (e.id === null || a.id === null || Number(e.id) !== Number(a.id)) return false;
  if (String(e.receiptNo ?? "") !== String(a.receiptNo ?? "")) return false;
  if (e.disclosureId === null || a.disclosureId === null) return e.disclosureId === a.disclosureId;
  return Number(e.disclosureId) === Number(a.disclosureId);
}
function identitySetFingerprint(rows) {
  const tuples = rows.map((r) => rowIdentityOf(r))
    .map((x) => [x.id === null ? null : Number(x.id), x.receiptNo === undefined ? null : x.receiptNo, x.disclosureId === null ? null : Number(x.disclosureId)])
    .sort((a, b) => Number(a[0]) - Number(b[0]));
  return sha256Hex(canonicalJson(tuples));
}

const hasEnvelopeMarker = (v) => Boolean(v) && typeof v === "object" && !Array.isArray(v)
  && Object.prototype.hasOwnProperty.call(v, "__d03CorrectionHistory");

let client;
let advisoryLocked = false;

async function readTargetIdentity(targetClient = client) {
  // EXT-R9-11: 신원 조회 실패를 "확인된 빈 값"으로 대체하지 않는다. 실패한 필드는 null + readErrors 에 남기고,
  // 필수 신원 비교(compareRequiredIdentity)가 이를 ENV_IDENTITY_UNPROVEN 으로 차단한다.
  // EXT-R10-14: 테이블 OID·열·지문은 current_schema() 가 아니라 TARGET.schema(public) 로 명시 제한해 조회한다.
  //   현재 연결의 current_schema()/search_path 는 판정에 쓰지 않고 관측 진단 필드로만 남긴다.
  const readErrors = { server: null, dataDirectory: null, systemIdentifier: null, table: null, columns: null };
  let server = {};
  try {
    const r = await targetClient.query(
      `SELECT current_database() AS database, current_schema() AS current_schema_observed,
              current_setting('search_path') AS search_path_observed, current_user AS role,
              coalesce(inet_server_addr()::text,'') AS server_addr, coalesce(inet_server_port(),0) AS server_port,
              current_setting('server_version') AS server_version`);
    server = r.rows[0] ?? {};
  } catch (error) {
    readErrors.server = String(error && error.message);
    server = {};
  }
  // data_directory 는 비슈퍼유저에게 current_setting 권한 오류를 내므로 pg_settings 에서 별도로 읽는다(오류 시 null).
  let dataDirectory = null;
  try {
    const d = await targetClient.query(`SELECT setting AS data_directory FROM pg_settings WHERE name = 'data_directory'`);
    dataDirectory = d.rows[0]?.data_directory ?? null;
  } catch (error) { dataDirectory = null; readErrors.dataDirectory = String(error && error.message); }
  let systemIdentifier = null;
  try {
    const r = await targetClient.query(`SELECT system_identifier::text AS sid FROM pg_control_system()`);
    systemIdentifier = r.rows[0]?.sid ?? null;
  } catch (error) { systemIdentifier = null; readErrors.systemIdentifier = String(error && error.message); }
  let tableOid = null;
  try {
    const table = await targetClient.query(
      `SELECT c.oid::text AS oid FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = $1 AND c.relname = $2`, [TARGET.schema, TARGET.table]);
    tableOid = table.rows[0]?.oid ?? null;
  } catch (error) { tableOid = null; readErrors.table = String(error && error.message); }
  let columns = [];
  try {
    const cols = await targetClient.query(
      `SELECT column_name, data_type, is_nullable FROM information_schema.columns
        WHERE table_schema = $1 AND table_name = $2
        ORDER BY ordinal_position`, [TARGET.schema, TARGET.table]);
    columns = cols.rows.map((r) => ({ name: r.column_name, type: r.data_type, nullable: r.is_nullable }));
  } catch (error) { columns = []; readErrors.columns = String(error && error.message); }
  const requiredColumns = ["id", "disclosure_id", "receipt_no", "previous_extracted", "corrected_extracted", "reason", "created_at"];
  const columnNames = columns.map((c) => c.name);
  const schemaFingerprint = sha256Hex(canonicalJson({ table: TARGET.table, columns }));
  return {
    database: server.database ?? null,
    schema: TARGET.schema,
    currentSchemaObserved: server.current_schema_observed ?? null,
    searchPathObserved: server.search_path_observed ?? null,
    role: server.role ?? null,
    serverVersion: server.server_version ?? null,
    serverAddr: server.server_addr ?? "",
    serverPort: Number(server.server_port ?? 0),
    dataDirectory,
    systemIdentifier,
    readErrors,
    table: TARGET.table,
    tableOid,
    tablePresent: tableOid !== null,
    columns,
    missingRequiredColumns: requiredColumns.filter((c) => !columnNames.includes(c)),
    schemaFingerprint,
  };
}

async function acquireWriteGate() {
  await client.query(`SET LOCAL lock_timeout = '${Number.isFinite(lockTimeoutMs) ? Math.trunc(lockTimeoutMs) : 5000}ms'`);
  // 가드 인스턴스 간 상호 배제(세션 단위). 실패 시 lock_timeout 으로 끊는다.
  // EXT-R10-14: advisory lock 식별 키도 current_schema() 가 아니라 단일 TARGET.schema 에서 파생한다
  // (search_path 가 public 이 아닌 스키마를 가리켜도 같은 실제 대상에 대해 같은 키로 직렬화된다).
  await client.query(`SELECT pg_advisory_xact_lock(hashtext('d03_rollback_guard'), hashtext(current_database() || ':' || $1::text))`, [TARGET.schema]);
  advisoryLocked = true;
  // 이력 테이블 쓰기 통제: ACCESS SHARE(읽기) 외 모든 잠금과 충돌. INSERT/UPDATE/DELETE 는 COMMIT/ROLLBACK 까지 대기한다.
  await client.query(`LOCK TABLE ${TABLE} IN EXCLUSIVE MODE`);
  return { lock: "EXCLUSIVE", advisory: "pg_advisory_xact_lock", lockTimeoutMs };
}

async function selectAll() {
  const res = await client.query(
    `SELECT id, disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at
       FROM ${TABLE} ORDER BY id ASC`);
  return res.rows.map((r) => ({
    id: r.id,
    disclosureId: r.disclosure_id,
    receiptNo: r.receipt_no,
    previousExtracted: r.previous_extracted,
    correctedExtracted: r.corrected_extracted,
    reason: r.reason,
    createdAt: r.created_at,
  }));
}

/** write(2) 전체 기록 — 부분 쓰기·ENOSPC 를 호출자에게 그대로 전달한다. */
function writeAll(fd, buffer) {
  let offset = 0;
  while (offset < buffer.length) {
    const size = Math.min(64 * 1024, buffer.length - offset);
    let written;
    try {
      written = writeSync(fd, buffer, offset, size);
    } catch (error) {
      if (TEST_FAULT.split(",").includes("backup-write-enospc")) {
        const e = new Error("fault injected: ENOSPC during backup write");
        e.code = "ENOSPC";
        throw e;
      }
      throw error;
    }
    if (written <= 0) {
      const e = new Error("short write while writing backup");
      e.code = "EIO";
      throw e;
    }
    offset += written;
  }
}

/**
 * 백업·완료 기록 부모 디렉터리 등록 내구성(EXT-R7-11, EXT-R10-17) — 실패를 절대 무시하지 않는다(fail-closed).
 *   · open 실패          → <KIND>_DIR_OPEN_FAILED
 *   · fsync I/O 오류     → <KIND>_DIR_FSYNC_FAILED
 *   · fsync 미지원(EINVAL/ENOTSUP/EOPNOTSUPP/ENOSYS) → <KIND>_DIR_FSYNC_UNSUPPORTED
 * kind="backup"(기본) 은 기존 코드·문구를 그대로 보존하고, kind="commit-record" 는 완료 기록 전용 코드를 쓴다.
 */
function fsyncDirectory(dir, kind = "backup") {
  const commitRecord = kind === "commit-record";
  const tokenPrefix = commitRecord ? "commit-record" : "backup";
  const label = commitRecord ? "commit record parent directory" : "backup parent directory";
  const codes = commitRecord
    ? { open: "COMMIT_RECORD_DIR_OPEN_FAILED", fsync: "COMMIT_RECORD_DIR_FSYNC_FAILED", unsupported: "COMMIT_RECORD_DIR_FSYNC_UNSUPPORTED" }
    : { open: "BACKUP_DIR_OPEN_FAILED", fsync: "BACKUP_DIR_FSYNC_FAILED", unsupported: "BACKUP_DIR_FSYNC_UNSUPPORTED" };
  const tokens = TEST_FAULT.split(",").map((x) => x.trim()).filter(Boolean);
  let dfd = null;
  try {
    try {
      if (tokens.includes(`${tokenPrefix}-dir-open-fail`)) fault(`${tokenPrefix}-dir-open-fail`);
      dfd = openSync(dir, "r");
    } catch (error) {
      const e = new Error(`${label} open failed (${error?.code ?? "ERR"}) — ${commitRecord ? "durability not proven" : "backup durability not proven, aborting before any DB change"}`);
      e.code = codes.open;
      e.dirFsync = { status: "open-failed", code: error?.code ?? "ERR" };
      throw e;
    }
    try {
      if (tokens.includes(`${tokenPrefix}-dir-fsync-fail`)) fault(`${tokenPrefix}-dir-fsync-fail`);
      if (tokens.includes(`${tokenPrefix}-dir-fsync-unsupported`)) fault(`${tokenPrefix}-dir-fsync-unsupported`);
      fsyncSync(dfd);
    } catch (error) {
      const code = error?.code ?? "ERR";
      const unsupported = ["EINVAL", "ENOTSUP", "EOPNOTSUPP", "ENOSYS"].includes(code);
      const e = new Error(`${label} fsync failed (${unsupported ? "unsupported" : "io-error"}: ${code}) — ${commitRecord ? "durability not proven" : "backup durability not proven, aborting before any DB change"}`);
      e.code = unsupported ? codes.unsupported : codes.fsync;
      e.dirFsync = { status: unsupported ? "unsupported" : "io-error", code };
      throw e;
    }
  } finally {
    if (dfd !== null) { try { closeSync(dfd); } catch {} }
  }
  return { status: "ok", code: null };
}

/**
 * EXT-R10-17: COMMIT 완료 기록의 내구성 절차 — 백업과 같은 수준을 적용한다.
 *   1. 신규 배타 생성(O_CREAT|O_EXCL — 기존 완료 기록이 있으면 덮어쓰지 않고 거부)
 *   2. 전체 쓰기   3. fsync(파일)   4. fsync(부모 디렉터리)
 *   5. 재읽기 검증 — 바이트 동일성 · sha256 · 필수 필드 대조
 * 모든 단계가 성공한 경우에만 durable=true 를 반환한다. 실패 시 이번 호출이 만든 파일만 제거하고
 * 어떤 단계에서 왜 실패했는지(commitRecordStage·commitRecordStages·code)를 error 에 실어 throw 한다.
 */
function writeCommitRecordDurable(path, recordText, expectedFields = {}) {
  const bytes = Buffer.from(recordText, "utf8");
  const expectedSha = sha256Hex(recordText);
  const stages = { created: false, fileWrite: false, fileFsync: false, dirFsync: false, readBack: false, fieldsVerified: false };
  let fd = null;
  let created = false;
  const fail = (code, stage, message, cause) => {
    const e = new Error(message);
    e.code = code;
    e.commitRecordStage = stage;
    if (cause !== undefined) e.cause = cause;
    return e;
  };
  try {
    try {
      fd = openSync(path, fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_EXCL, 0o600);
      created = true;
      stages.created = true;
    } catch (error) {
      if (error && error.code === "EEXIST") {
        throw fail("COMMIT_RECORD_EXISTS", "create", "commit record already exists — refusing to overwrite an existing completion record", error);
      }
      throw fail("COMMIT_RECORD_OPEN_FAILED", "create", `commit record open failed (${error?.code ?? "ERR"})`, error);
    }
    const tokens = TEST_FAULT.split(",").map((x) => x.trim()).filter(Boolean);
    if (tokens.includes("commit-record-write-enospc")) {
      writeSync(fd, bytes, 0, Math.floor(bytes.length / 2));
      fault("commit-record-write-enospc");
    }
    try {
      writeAll(fd, bytes);
      stages.fileWrite = true;
    } catch (error) {
      throw fail("COMMIT_RECORD_WRITE_FAILED", "write", `commit record write failed (${error?.code ?? "ERR"})`, error);
    }
    try {
      if (tokens.includes("commit-record-fsync-fail")) fault("commit-record-fsync-fail");
      fsyncSync(fd);
      stages.fileFsync = true;
    } catch (error) {
      throw fail("COMMIT_RECORD_FSYNC_FAILED", "file-fsync", `commit record file fsync failed (${error?.code ?? "ERR"})`, error);
    }
    closeSync(fd);
    fd = null;
    let dirFsyncResult;
    try {
      dirFsyncResult = fsyncDirectory(dirname(path), "commit-record");
      stages.dirFsync = true;
    } catch (error) {
      error.commitRecordStage = "dir-fsync";
      throw error;
    }
    // 재읽기 검증 — 바이트 동일성 · sha256 · 필수 필드
    if (tokens.includes("commit-record-readback-corrupt")) {
      const buf = readFileSync(path);
      buf[buf.length - 5] = buf[buf.length - 5] ^ 0x01;
      writeFileSync(path, buf);
    }
    const readBackBuffer = readFileSync(path);
    if (!readBackBuffer.equals(bytes)) {
      throw fail("COMMIT_RECORD_READBACK_MISMATCH", "readback", "commit record read-back verification failed: bytes differ from written content");
    }
    const readBackText = readBackBuffer.toString("utf8");
    if (sha256Hex(readBackText) !== expectedSha) {
      throw fail("COMMIT_RECORD_READBACK_SHA_MISMATCH", "readback", "commit record read-back verification failed: sha256 mismatch");
    }
    let parsed;
    try {
      parsed = JSON.parse(readBackText);
    } catch (error) {
      throw fail("COMMIT_RECORD_READBACK_INVALID_JSON", "readback", `commit record read-back verification failed: invalid JSON (${error?.message})`, error);
    }
    for (const [key, value] of Object.entries(expectedFields)) {
      if (!jsonEqual(parsed?.[key] ?? null, value ?? null)) {
        throw fail("COMMIT_RECORD_READBACK_FIELD_MISMATCH", "fields", `commit record read-back verification failed: field ${key} differs`);
      }
    }
    stages.readBack = true;
    stages.fieldsVerified = true;
    return {
      durable: true, sha256: expectedSha, bytes: bytes.length,
      fileFsync: true, dirFsync: dirFsyncResult.status, dirFsyncDetail: dirFsyncResult,
      readBackVerified: true, fieldsVerified: true, stages,
    };
  } catch (error) {
    if (fd !== null) { try { closeSync(fd); } catch {} }
    let removed = false;
    if (created) {
      try { unlinkSync(path); removed = true; } catch (unlinkError) {
        removed = false;
        error.commitRecordRemoveError = String(unlinkError && unlinkError.message);
      }
    }
    error.commitRecordCreated = created;
    error.commitRecordRemoved = removed;
    error.commitRecordStages = stages;
    throw error;
  }
}

/**
 * 고유·비덮어쓰기 백업 기록 + 내구성(fsync) + 재읽기 검증.
 *  - O_CREAT|O_EXCL: 같은 이름의 기존 파일이 있으면 절대 덮어쓰지 않는다(기존 정상 백업 보존).
 *  - 실패 시 이번 실행이 만든 파일만 제거하고 throw (기존 파일은 건드리지 않는다).
 */
function writeBackupDurable(path, payload, sha256) {
  const text = JSON.stringify({ ...payload, sha256 }, null, 2) + "\n";
  const bytes = Buffer.from(text, "utf8");
  let fd = null;
  let created = false;
  try {
    try {
      fd = openSync(path, fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_EXCL, 0o600);
      created = true;
    } catch (error) {
      if (error && error.code === "EEXIST") {
        const e = new Error("backup file already exists — refusing to overwrite an existing backup");
        e.code = "BACKUP_EXISTS";
        throw e;
      }
      throw error;
    }
    // 공간 부족 모의: 절반만 쓴 시점에 ENOSPC 로 실패한다.
    if (TEST_FAULT.split(",").includes("backup-write-enospc")) {
      writeSync(fd, bytes, 0, Math.floor(bytes.length / 2));
      fault("backup-write-enospc");
    }
    writeAll(fd, bytes);
    if (TEST_FAULT.split(",").includes("backup-fsync-fail")) {
      fault("backup-fsync-fail");
    }
    fsyncSync(fd);
    closeSync(fd);
    fd = null;
    // 디렉터리 항목 내구성 — 실패는 필수 중단 조건이다(EXT-R7-11, fail-closed).
    const dirFsyncResult = fsyncDirectory(dirname(path));
    // 재읽기 검증 — 바이트 동일성 · sha256 · 행 전수 일치
    if (TEST_FAULT.split(",").includes("backup-readback-corrupt")) {
      const buf = readFileSync(path);
      buf[buf.length - 5] = buf[buf.length - 5] ^ 0x01;
      writeFileSync(path, buf);
    }
    const readBackBuffer = readFileSync(path);
    const readBackText = readBackBuffer.toString("utf8");
    if (!readBackBuffer.equals(bytes)) {
      const e = new Error("backup read-back verification failed: bytes differ from written content");
      e.code = "BACKUP_READBACK_MISMATCH";
      throw e;
    }
    let parsed;
    try {
      parsed = JSON.parse(readBackText);
    } catch (error) {
      const e = new Error(`backup read-back verification failed: invalid JSON (${error?.message})`);
      e.code = "BACKUP_READBACK_INVALID_JSON";
      throw e;
    }
    const { sha256: parsedSha, ...parsedPayload } = parsed;
    const recomputed = sha256Hex(JSON.stringify(parsedPayload));
    if (parsedSha !== sha256 || recomputed !== sha256) {
      const e = new Error("backup read-back verification failed: sha256 mismatch");
      e.code = "BACKUP_READBACK_SHA_MISMATCH";
      throw e;
    }
    if (!Array.isArray(parsed.rows) || parsed.rows.length !== payload.rows.length
      || JSON.stringify(parsed.rows) !== JSON.stringify(payload.rows)) {
      const e = new Error("backup read-back verification failed: rows differ from planned backup rows");
      e.code = "BACKUP_READBACK_ROWS_MISMATCH";
      throw e;
    }
    // 행별 지문 재검증
    for (const row of parsed.rows) {
      if (rowFingerprint({
        id: row.id, disclosureId: row.disclosureId, receiptNo: row.receiptNo, correctedExtracted: row.originalCorrectedExtracted,
      }) !== row.originalRowFingerprint) {
        const e = new Error(`backup read-back verification failed: row fingerprint mismatch (id=${row.id})`);
        e.code = "BACKUP_READBACK_ROW_FINGERPRINT_MISMATCH";
        throw e;
      }
      if (draftFingerprint(row.downgradedDraft) !== row.downgradedDraftFingerprint) {
        const e = new Error(`backup read-back verification failed: draft fingerprint mismatch (id=${row.id})`);
        e.code = "BACKUP_READBACK_DRAFT_FINGERPRINT_MISMATCH";
        throw e;
      }
    }
    return {
      bytes: bytes.length, sha256, dirFsync: dirFsyncResult.status, dirFsyncDetail: dirFsyncResult,
      readBackVerified: true, readBackBytes: readBackBuffer.length, readBackSha256: recomputed,
    };
  } catch (error) {
    if (fd !== null) { try { closeSync(fd); } catch {} }
    let removed = false;
    if (created) {
      try { unlinkSync(path); removed = true; } catch (unlinkError) {
        removed = false;
        error.backupFileRemoveError = String(unlinkError && unlinkError.message);
      }
    }
    // EXT-R8-M02: 실제 삭제가 성공했는지로 기록한다(생성 여부만으로 성공 보고하지 않는다).
    error.backupFileRemoved = removed;
    error.backupFileRemoveAttempted = created;
    throw error;
  }
}

/**
 * 대상 신원 판정(EXT-R7-13) — MATCH / MISMATCH / UNVERIFIED (fail-closed).
 *   · 강한 식별자(systemIdentifier·tableOid·schemaFingerprint·database·schema·table)가 양쪽에 없으면
 *     차이를 못 찾은 상태를 일치로 승격하지 않고 UNVERIFIED(차단) 로 판정한다.
 *   · 환경 라벨은 한쪽이라도 제시되면 양쪽 일치를 요구한다(불일치 MISMATCH, 누락 UNVERIFIED 차단).
 *     양쪽 다 없을 때만 기록상 UNVERIFIED(비차단) — 이때는 강한 식별자 MATCH 가 전제다.
 *   · dataDirectory 는 보조 식별자(둘 다 있을 때만 비교, 불일치 시 MISMATCH).
 */
function identityAssessment(backupTarget, currentTarget, backupEnvironment, currentEnvironment) {
  const attributes = {};
  const mismatches = [];
  const unverified = [];
  const blockingUnverified = [];
  if (!backupTarget || typeof backupTarget !== "object") {
    return { verdict: "MISMATCH", attributes, mismatches: ["BACKUP_TARGET_IDENTITY_ABSENT"], unverified, blockingUnverified };
  }
  const compare = (name, b, c, opts = {}) => {
    const bMissing = b === null || b === undefined || b === "";
    const cMissing = c === null || c === undefined || c === "";
    if (!bMissing && !cMissing) {
      if (String(b) === String(c)) { attributes[name] = "MATCH"; return; }
      attributes[name] = "MISMATCH";
      mismatches.push(opts.plain ? name : `${name}:${b}!=${c}`);
      return;
    }
    attributes[name] = "UNVERIFIED";
    unverified.push(name);
    if (opts.blocking !== false) blockingUnverified.push(name);
  };
  compare("database", backupTarget.database, currentTarget.database);
  compare("schema", backupTarget.schema, currentTarget.schema);
  compare("table", backupTarget.table, currentTarget.table);
  compare("schemaFingerprint", backupTarget.schemaFingerprint, currentTarget.schemaFingerprint, { plain: true });
  compare("systemIdentifier", backupTarget.systemIdentifier, currentTarget.systemIdentifier, { plain: true });
  compare("tableOid", backupTarget.tableOid, currentTarget.tableOid, { plain: true });
  compare("dataDirectory", backupTarget.dataDirectory, currentTarget.dataDirectory, { plain: true, blocking: false });
  if (currentTarget.missingRequiredColumns.length > 0) {
    mismatches.push(`missingColumns:${currentTarget.missingRequiredColumns.join("|")}`);
  }
  const bEnv = backupEnvironment === null || backupEnvironment === undefined || backupEnvironment === "" ? null : String(backupEnvironment);
  const cEnv = currentEnvironment === null || currentEnvironment === undefined || currentEnvironment === "" ? null : String(currentEnvironment);
  if (bEnv !== null || cEnv !== null) {
    if (bEnv !== null && cEnv !== null) {
      if (bEnv === cEnv) attributes.environment = "MATCH";
      else { attributes.environment = "MISMATCH"; mismatches.push(`environment:${bEnv}!=${cEnv}`); }
    } else {
      attributes.environment = "UNVERIFIED";
      unverified.push("environment");
      blockingUnverified.push("environment");
    }
  } else {
    // 환경 라벨 미제시(양쪽 없음): 기록상 UNVERIFIED 이나 차단 사유는 아니다(강한 식별자 MATCH 전제).
    attributes.environment = "UNVERIFIED";
    unverified.push("environment");
  }
  const verdict = mismatches.length > 0 ? "MISMATCH" : (blockingUnverified.length > 0 ? "UNVERIFIED" : "MATCH");
  return { verdict, attributes, mismatches, unverified, blockingUnverified };
}

/** EXT-R9-11: 필수 환경 신원 필드의 3값 판정.
 *   · 양쪽 확인·일치 → MATCH
 *   · 확인된 값 상충    → MISMATCH
 *   · 한쪽 또는 양쪽 결측(null/undefined/"") → ENV_IDENTITY_UNPROVEN (fail-closed — 결측끼리 일치로 보지 않는다)
 *   락 획득 전후 비교(EXT-R7-13/RB-26), 외부 재확인(EXT-R8-11), COMMIT 불명확 재대조가 모두 이 판정을 쓴다. */
const REQUIRED_IDENTITY_FIELDS = ["database", "schema", "table", "tableOid", "schemaFingerprint", "systemIdentifier"];
const IDENTITY_LOCK_FIELDS = REQUIRED_IDENTITY_FIELDS;
const isMissingIdentityValue = (v) => v === null || v === undefined || v === "";
function compareRequiredIdentity(expected, current) {
  const attributes = {};
  const mismatches = [];
  const unproven = [];
  if (!expected || typeof expected !== "object") {
    return { verdict: "MISMATCH", attributes, mismatches: ["EXPECTED_IDENTITY_ABSENT"], unproven, drift: ["EXPECTED_IDENTITY_ABSENT"] };
  }
  if (!current || typeof current !== "object") {
    for (const field of REQUIRED_IDENTITY_FIELDS) { attributes[field] = "UNVERIFIED"; unproven.push(field); }
    return { verdict: "ENV_IDENTITY_UNPROVEN", attributes, mismatches, unproven, drift: mismatches };
  }
  for (const field of REQUIRED_IDENTITY_FIELDS) {
    const a = expected[field] ?? null;
    const b = current[field] ?? null;
    if (isMissingIdentityValue(a) || isMissingIdentityValue(b)) {
      attributes[field] = "UNVERIFIED";
      unproven.push(field);
      continue;
    }
    if (String(a) !== String(b)) {
      attributes[field] = "MISMATCH";
      mismatches.push(`${field}:${a}!=${b}`);
    } else {
      attributes[field] = "MATCH";
    }
  }
  const verdict = mismatches.length > 0 ? "MISMATCH" : (unproven.length > 0 ? "ENV_IDENTITY_UNPROVEN" : "MATCH");
  return { verdict, attributes, mismatches, unproven, drift: mismatches };
}
/** 락 획득 전후 대상 신원의 상충 필드 목록(하위 호환 — 결측은 drift 가 아니라 ENV_IDENTITY_UNPROVEN 이다). */
function identityChanged(before, after) {
  return compareRequiredIdentity(before, after).mismatches;
}

/** EXT-R7-14: DB 원자성(단일 트랜잭션)과 운영 전환 원자성(보장 안 됨)을 결과 구조에서 분리한다. */
function atomicityInfo(commitOutcome) {
  return {
    database: {
      atomic: true,
      singleTransaction: true,
      lockScope: "transaction-only (released at COMMIT/ROLLBACK)",
      commitOutcome,
    },
    operationalCutover: {
      atomic: false,
      guaranteed: false,
      requiresOperatorProcedure: true,
      note: "가드가 보장하는 것은 검사·커밋 시점의 DB 상태가 구버전과 호환된다는 사실뿐이다. 커밋 뒤 구버전 코드 전환 완료까지 신규 비호환 봉투가 생성되지 않음은 보장하지 않는다.",
      requiredControls: [
        "관리자 정정·복원 쓰기 중지(관리자 트래픽 드레인)",
        "이력 작성자 전체 목록 확인(관리자 정정·자동 정정·백필·복구 작업)",
        "실행 중 기존 프로세스·큐·예약 작업 확인",
        "구버전 기동 전 --mode check rc 0 최종 재확인",
        "전환 중 중복 실행 방지 및 원복 순서 문서화",
      ],
    },
  };
}

const ROLLBACK_ALLOWED_SCOPE = "CHECK_TIME_ONLY — 검사/커밋 시점의 DB 상태가 구버전과 호환됨만 의미한다(운영 전환 원자성 보장 아님)";
const ROLLBACK_ALLOWED_SEMANTICS = "rollbackAllowed 는 '현재 DB가 구버전과 호환됨(legacyCompatible)'만 뜻하며 요청 작업 성공(operationSucceeded/restoreSucceeded)과 분리된다.";

function sleep(ms) { return new Promise((resolve) => setTimeout(resolve, ms)); }

const requireFromApi = createRequire(pgModulePath || `${process.cwd()}/package.json`);
pg = requireFromApi("pg");
snap = await import(pathToFileURL(modulePath).href);
const { classifyCorrectionHistoryRowForRollback, summarizeCorrectionHistoryRollback, decodeCorrectionHistoryRecord } = snap;

/**
 * EXT-R11-03: 최종 R11-G v3 봉투 호환 신뢰 판정.
 *   product 모듈의 classifyCorrectionHistoryRowForRollback 은 봉투 "형상·봉인"만 해독하므로,
 *   동일 공시의 다른 행에서 복사된 v3 봉투(originCorrectionId != 이 행 id)나 다른 공시의 출처를
 *   결박한 v3 봉투(originReceiptNo/originDisclosureId != 행 접수번호·공시 id)도 direct 로 통과한다.
 *   제품 모듈의 귀속 판정(evaluateDirectAttribution)은 이들을 unverified 로 거부하므로, 가드도 같은 기준으로
 *   fail-closed(block_untrusted) 처리한다. v2 봉투·레거시(비봉투)의 기존 계약은 바꾸지 않는다.
 */
function rollbackTrustIssue(record, action, rowsById) {
  if (action.kind !== "downgrade_to_draft") return null;
  if (typeof decodeCorrectionHistoryRecord !== "function") return null;
  let decoded;
  try {
    decoded = decodeCorrectionHistoryRecord({ correctedExtracted: record.correctedExtracted, id: record.id ?? action.rowId ?? null });
  } catch (error) {
    return "ENVELOPE_DECODE_FAILED";
  }
  if (!decoded || decoded.kind !== "direct") return decoded?.issue ?? "UNVERIFIED_ENVELOPE";
  if (decoded.envelopeVersion !== 3) return null;
  const rowId = typeof record.id === "number" && Number.isSafeInteger(record.id) && record.id > 0 ? record.id : action.rowId;
  if (decoded.originCorrectionId !== null && decoded.originCorrectionId !== undefined && decoded.originCorrectionId !== rowId) {
    return "ORIGIN_ROW_ID_MISMATCH";
  }
  const receiptRaw = record.receiptNo !== undefined ? record.receiptNo : record.receipt_no;
  const receipt = typeof receiptRaw === "string" && receiptRaw.length > 0 ? receiptRaw : null;
  const disclosureRaw = record.disclosureId !== undefined ? record.disclosureId : record.disclosure_id;
  const disclosureId = typeof disclosureRaw === "number" && Number.isSafeInteger(disclosureRaw) && disclosureRaw > 0 ? disclosureRaw : null;
  if (decoded.originReceiptNo === null || decoded.originDisclosureId === null) return "ORIGIN_PROVENANCE_ABSENT";
  if (receipt === null || disclosureId === null) return "ORIGIN_PROVENANCE_ABSENT";
  if (decoded.originReceiptNo !== receipt || decoded.originDisclosureId !== disclosureId) return "ORIGIN_PROVENANCE_MISMATCH";
  if (decoded.operation === "RESTORE" && decoded.restoreOfCorrectionId !== null) {
    const target = rowsById ? rowsById.get(decoded.restoreOfCorrectionId) : undefined;
    if (!target) return "RESTORE_TARGET_MISSING";
    const targetReceiptRaw = target.receiptNo !== undefined ? target.receiptNo : target.receipt_no;
    const targetDisclosureRaw = target.disclosureId !== undefined ? target.disclosureId : target.disclosure_id;
    if (targetReceiptRaw !== undefined && targetReceiptRaw !== null && String(targetReceiptRaw) !== receipt) {
      return "RESTORE_TARGET_FOREIGN_SCOPE";
    }
    if (typeof targetDisclosureRaw === "number" && Number.isSafeInteger(targetDisclosureRaw) && targetDisclosureRaw !== disclosureId) {
      return "RESTORE_TARGET_FOREIGN_SCOPE";
    }
    let targetDecoded = null;
    try {
      targetDecoded = decodeCorrectionHistoryRecord({ correctedExtracted: target.correctedExtracted, id: target.id ?? decoded.restoreOfCorrectionId });
    } catch (error) { targetDecoded = null; }
    if (!targetDecoded || targetDecoded.kind !== "direct") return "RESTORE_TARGET_UNVERIFIED";
    if (targetDecoded.source !== decoded.source) return "RESTORE_SOURCE_ATTRIBUTION_MISMATCH";
  }
  return null;
}
function classifyRowForRollback(record, rowsById) {
  const base = classifyCorrectionHistoryRowForRollback(record);
  if (!base || base.kind !== "downgrade_to_draft") return base;
  const issue = rollbackTrustIssue(record, base, rowsById);
  if (issue === null) return base;
  const raw = record.correctedExtracted;
  const fallbackDraft = raw && typeof raw === "object" && !Array.isArray(raw)
    && raw.submittedDraft && typeof raw.submittedDraft === "object" && !Array.isArray(raw.submittedDraft)
    ? raw.submittedDraft : null;
  return { kind: "block_untrusted", rowId: base.rowId ?? (typeof record.id === "number" ? record.id : null), issue, fallbackDraft };
}
function planRollbackRows(records) {
  const rowsById = new Map();
  for (const record of records) {
    const id = typeof record.id === "number" && Number.isSafeInteger(record.id) && record.id > 0 ? record.id : null;
    if (id !== null) rowsById.set(id, record);
  }
  return records.map((record) => ({ record, action: classifyRowForRollback(record, rowsById) }));
}
/** product summarize 와 같은 형식이되, v3 신뢰 판정이 반영된 분류 결과로 집계한다. */
function summarizeRollbackPlans(records, plans) {
  let legacyRows = 0;
  let directEnvelopeRows = 0;
  let untrustedEnvelopeRows = 0;
  const blockedRowIds = [];
  for (const { record, action } of plans) {
    if (action.kind === "keep_legacy") legacyRows += 1;
    else if (action.kind === "downgrade_to_draft") directEnvelopeRows += 1;
    else {
      untrustedEnvelopeRows += 1;
      blockedRowIds.push(action.rowId ?? (typeof record.id === "number" ? record.id : null));
    }
  }
  const envelopeRows = directEnvelopeRows + untrustedEnvelopeRows;
  return {
    total: records.length, legacyRows, directEnvelopeRows, untrustedEnvelopeRows, envelopeRows, blockedRowIds,
    rollbackSafeWithoutDowngrade: envelopeRows === 0,
    rollbackSafeAfterDowngrade: untrustedEnvelopeRows === 0,
  };
}

client = new pg.Client({ connectionString: dsn });
// 연결 단절(COMMIT 응답 유실 등)에서 pg 가 내는 'error' 이벤트를 삼키지 않으면 프로세스가 즉시 종료되어
// 불명확 상태를 보고할 수 없다 — 여기서 보관하고 해당 query 예외로 판정한다(EXT-R7-12).
let clientSocketError = null;
client.on("error", (error) => { clientSocketError = error; });
await client.connect();

/** EXT-R9-11(b): 외부 재확인·재대조의 모든 조회를 하나의 읽기 전용 REPEATABLE READ 스냅샷으로 묶는다.
 *  PostgreSQL 은 트랜잭션의 첫 질의 시점에 스냅샷을 고정하므로, 대상 신원·봉투 잔여 수·대상 행이
 *  모두 같은 시점의 상태를 본다(서로 다른 조회 시점의 결과를 결합하지 않는다). */
const RECHECK_SNAPSHOT_BEGIN_SQL = "BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY";
/**
 * EXT-R10-16: 스냅샷은 "요청한 설정"과 "서버가 실제로 보고한 설정"을 나눠 기록한다.
 *   · snapshotRequested           — 요청한 BEGIN 문·격리수준·읽기 전용
 *   · snapshotBeginAccepted       — 서버가 BEGIN 문을 오류 없이 수락했는지
 *   · snapshotServerSettingsVerified — 서버 관측값이 repeatable read + read only 인지
 *   · snapshotConsistencyConfirmed   — BEGIN 수락 && 서버 설정 확인 (단일 스냅샷 일관성이 입증된 상태)
 *   서버 설정 조회가 실패하거나 관측값이 기대와 다르면 snapshotConsistencyConfirmed=false 이며,
 *   이 상태를 externalRecheckVerified=true 의 근거로 쓰지 않는다.
 *   (하위 호환 별칭 isolationLevel/readOnly/singleTransaction/beginStatement 는 "요청값"이며,
 *    관측값은 serverIsolation/serverReadOnly 에 들어간다.)
 */
async function beginConsistentSnapshot(ext) {
  const snapshotRequested = {
    isolationLevel: "REPEATABLE READ", readOnly: true, singleTransaction: true, statement: RECHECK_SNAPSHOT_BEGIN_SQL,
  };
  const aliases = {
    isolationLevel: "REPEATABLE READ", readOnly: true, singleTransaction: true, beginStatement: RECHECK_SNAPSHOT_BEGIN_SQL,
  };
  try {
    await ext.query(RECHECK_SNAPSHOT_BEGIN_SQL);
  } catch (error) {
    return {
      snapshotRequested, snapshotBeginAccepted: false, snapshotBeginError: String(error && error.message),
      snapshotServerSettingsVerified: false, snapshotConsistencyConfirmed: false, snapshotSettingsError: null,
      ...aliases, serverIsolation: null, serverReadOnly: null,
    };
  }
  let serverIsolation = null;
  let serverReadOnly = null;
  let snapshotSettingsError = null;
  try {
    const st = await ext.query(
      `SELECT current_setting('transaction_isolation') AS isolation, current_setting('transaction_read_only') AS read_only`);
    serverIsolation = st.rows[0]?.isolation ?? null;
    serverReadOnly = st.rows[0]?.read_only === "on" ? true : (st.rows[0]?.read_only === "off" ? false : null);
  } catch (error) {
    snapshotSettingsError = String(error && error.message);
  }
  const snapshotServerSettingsVerified = serverIsolation === "repeatable read" && serverReadOnly === true;
  return {
    snapshotRequested, snapshotBeginAccepted: true, snapshotBeginError: null,
    snapshotServerSettingsVerified, snapshotConsistencyConfirmed: snapshotServerSettingsVerified,
    snapshotSettingsError,
    ...aliases, serverIsolation, serverReadOnly,
  };
}

/** EXT-R8-11 + EXT-R9-11(a): 별도 연결의 대상 환경 신원이 커밋 시점(락 보유) 신원과 같은지 검사한다.
 *  결측(양쪽 결측 포함)은 일치가 아니라 ENV_IDENTITY_UNPROVEN 이다. */
async function verifyExternalIdentity(ext, expectedIdentity) {
  const extIdentity = await readTargetIdentity(ext);
  const comparison = compareRequiredIdentity(expectedIdentity, extIdentity);
  const pick = (t) => (t ? {
    database: t.database, schema: t.schema, table: t.table, tableOid: t.tableOid,
    systemIdentifier: t.systemIdentifier, schemaFingerprint: t.schemaFingerprint,
    currentSchemaObserved: t.currentSchemaObserved ?? null, searchPathObserved: t.searchPathObserved ?? null,
  } : null);
  return {
    verdict: comparison.verdict,
    code: comparison.verdict === "ENV_IDENTITY_UNPROVEN" ? "ENV_IDENTITY_UNPROVEN" : null,
    drift: comparison.mismatches,
    unproven: comparison.unproven,
    attributes: comparison.attributes,
    expected: pick(expectedIdentity),
    current: pick(extIdentity),
    currentReadErrors: extIdentity?.readErrors ?? null,
  };
}

/** 커밋 성공 뒤 별도 연결로 다운그레이드 결과를 확인한다(실패 시 호출자가 COMMITTED_RECHECK_FAILED 로 분리).
 *  EXT-R8-11: 대상 환경 신원 + 행 신원 집합(id·receipt_no·disclosure_id) + 기대 내용을 함께 대조한다.
 *  EXT-R9-11(a): 신원 결측은 ENV_IDENTITY_UNPROVEN 으로 MATCH 불인정. (b): 단일 REPEATABLE READ 스냅샷. */
async function externalVerifyDowngrade(rows, expectedIdentity) {
  const ext = new pg.Client({ connectionString: dsn });
  let snapshot = null;
  let snapshotOpen = false;
  try {
    if (TEST_FAULT.split(",").includes("recheck-connect-fail")) fault("recheck-connect-fail");
    await ext.connect();
    snapshot = await beginConsistentSnapshot(ext);
    snapshotOpen = true;
    const identityStatus = await verifyExternalIdentity(ext, expectedIdentity);
    const c = await ext.query(`SELECT count(*)::int AS n FROM ${TABLE} WHERE corrected_extracted ? '__d03CorrectionHistory'`);
    const res = await ext.query(
      `SELECT id, receipt_no, disclosure_id, corrected_extracted FROM ${TABLE} WHERE id = ANY($1::int[])`,
      [rows.map((r) => r.id)]);
    const byId = new Map(res.rows.map((r) => [r.id, r]));
    const mismatchIds = [];
    const identityMismatchIds = [];
    for (const row of rows) {
      const dbRow = byId.get(row.id);
      if (!dbRow) { mismatchIds.push(row.id); identityMismatchIds.push(row.id); continue; }
      if (!rowIdentityMatches(row, dbRow)) { identityMismatchIds.push(row.id); continue; }
      if (!jsonEqual(dbRow.corrected_extracted, row.downgradedDraft)) mismatchIds.push(row.id);
    }
    return {
      envelopesAfter: c.rows[0].n, rowValueMismatchIds: mismatchIds, rowIdentityMismatchIds: identityMismatchIds,
      expectedRowIdentityFingerprint: identitySetFingerprint(rows), identityStatus, snapshot,
      snapshotConsistencyConfirmed: snapshot?.snapshotConsistencyConfirmed === true,
      ok: identityStatus.verdict === "MATCH" && c.rows[0].n === 0
        && mismatchIds.length === 0 && identityMismatchIds.length === 0
        && snapshot?.snapshotConsistencyConfirmed === true,
    };
  } finally {
    if (snapshotOpen) { try { await ext.query("ROLLBACK"); } catch {} }
    await ext.end().catch(() => {});
  }
}

async function externalVerifyRestore(rows, expectedIdentity) {
  const ext = new pg.Client({ connectionString: dsn });
  let snapshot = null;
  let snapshotOpen = false;
  try {
    if (TEST_FAULT.split(",").includes("recheck-connect-fail")) fault("recheck-connect-fail");
    await ext.connect();
    snapshot = await beginConsistentSnapshot(ext);
    snapshotOpen = true;
    const identityStatus = await verifyExternalIdentity(ext, expectedIdentity);
    const c = await ext.query(`SELECT count(*)::int AS n FROM ${TABLE} WHERE corrected_extracted ? '__d03CorrectionHistory'`);
    const res = await ext.query(
      `SELECT id, receipt_no, disclosure_id, corrected_extracted FROM ${TABLE} WHERE id = ANY($1::int[])`,
      [rows.map((r) => r.id)]);
    const byId = new Map(res.rows.map((r) => [r.id, r]));
    const mismatchIds = [];
    const identityMismatchIds = [];
    for (const row of rows) {
      const dbRow = byId.get(row.id);
      if (!dbRow) { mismatchIds.push(row.id); identityMismatchIds.push(row.id); continue; }
      if (!rowIdentityMatches(row, dbRow)) { identityMismatchIds.push(row.id); continue; }
      if (!jsonEqual(dbRow.corrected_extracted, row.originalCorrectedExtracted)) mismatchIds.push(row.id);
    }
    return {
      envelopesAfter: c.rows[0].n, mismatchIds, rowIdentityMismatchIds: identityMismatchIds,
      expectedRowIdentityFingerprint: identitySetFingerprint(rows), identityStatus, snapshot,
      snapshotConsistencyConfirmed: snapshot?.snapshotConsistencyConfirmed === true,
      ok: identityStatus.verdict === "MATCH" && mismatchIds.length === 0 && identityMismatchIds.length === 0
        && snapshot?.snapshotConsistencyConfirmed === true,
    };
  } finally {
    if (snapshotOpen) { try { await ext.query("ROLLBACK"); } catch {} }
    await ext.end().catch(() => {});
  }
}

/** COMMIT 결과 불명확 시 별도 연결로 DB 실제 모습을 조사한다(정보 제공용 — commitOutcome 은 UNKNOWN 유지).
 *  EXT-R8-11: 재대조 연결의 대상 환경 신원과 행 신원(id+receipt_no+disclosure_id) 집합이 불일치하면
 *  커밋/원복 어느 쪽으로도 단정하지 않고 거부한다. */
async function reconcileDowngradeOutcome(backupRows, expectedIdentity) {
  const recon = { performed: true, reachedDatabase: false, apparentState: "UNREACHABLE", envelopesAfter: null,
    rowStates: [], identityStatus: null, rowIdentityMismatchIds: [], expectedRowIdentityFingerprint: identitySetFingerprint(backupRows),
    snapshot: null, snapshotConsistencyConfirmed: false, error: null };
  let ext = null;
  let snapshotOpen = false;
  try {
    if (TEST_FAULT.split(",").includes("recheck-connect-fail")) fault("recheck-connect-fail");
    ext = new pg.Client({ connectionString: dsn });
    await ext.connect();
    recon.reachedDatabase = true;
    recon.snapshot = await beginConsistentSnapshot(ext);
    recon.snapshotConsistencyConfirmed = recon.snapshot?.snapshotConsistencyConfirmed === true;
    snapshotOpen = true;
    recon.identityStatus = await verifyExternalIdentity(ext, expectedIdentity);
    const res = await ext.query(
      `SELECT id, disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at FROM ${TABLE} ORDER BY id ASC`);
    const rows = res.rows.map((r) => ({
      id: r.id, disclosureId: r.disclosure_id, receiptNo: r.receipt_no, correctedExtracted: r.corrected_extracted,
    }));
    const byId = new Map(rows.map((r) => [r.id, r]));
    let downgraded = 0;
    let original = 0;
    let identityMismatch = 0;
    for (const bRow of backupRows) {
      const dbRow = byId.get(bRow.id);
      let state;
      if (!dbRow) state = "missing";
      else if (!rowIdentityMatches(bRow, dbRow)) {
        state = "identity_mismatch"; identityMismatch += 1; recon.rowIdentityMismatchIds.push(bRow.id);
      } else if (jsonEqual(dbRow.correctedExtracted, bRow.downgradedDraft)) { state = "downgraded"; downgraded += 1; }
      else if (jsonEqual(dbRow.correctedExtracted, bRow.originalCorrectedExtracted)) { state = "original"; original += 1; }
      else state = "unexpected";
      recon.rowStates.push({ id: bRow.id, state });
    }
    recon.envelopesAfter = rows.filter((r) => hasEnvelopeMarker(r.correctedExtracted)).length;
    if (recon.identityStatus.verdict === "MISMATCH") recon.apparentState = "TARGET_IDENTITY_MISMATCH";
    else if (recon.identityStatus.verdict !== "MATCH") recon.apparentState = "ENV_IDENTITY_UNPROVEN";
    else if (!recon.snapshotConsistencyConfirmed) recon.apparentState = "SNAPSHOT_NOT_CONFIRMED";
    else if (identityMismatch > 0) recon.apparentState = "ROW_IDENTITY_MISMATCH";
    else if (downgraded === backupRows.length && recon.envelopesAfter === 0) recon.apparentState = "COMMITTED";
    else if (original === backupRows.length) recon.apparentState = "ROLLED_BACK";
    else recon.apparentState = "MIXED_OR_UNEXPECTED";
  } catch (error) {
    recon.error = String(error && error.message);
  } finally {
    if (ext && snapshotOpen) { try { await ext.query("ROLLBACK"); } catch {} }
    if (ext) await ext.end().catch(() => {});
  }
  return recon;
}

async function reconcileRestoreOutcome(backupRows, expectedIdentity) {
  const recon = { performed: true, reachedDatabase: false, apparentState: "UNREACHABLE", envelopesAfter: null,
    rowStates: [], identityStatus: null, rowIdentityMismatchIds: [], expectedRowIdentityFingerprint: identitySetFingerprint(backupRows),
    snapshot: null, snapshotConsistencyConfirmed: false, error: null };
  let ext = null;
  let snapshotOpen = false;
  try {
    if (TEST_FAULT.split(",").includes("recheck-connect-fail")) fault("recheck-connect-fail");
    ext = new pg.Client({ connectionString: dsn });
    await ext.connect();
    recon.reachedDatabase = true;
    recon.snapshot = await beginConsistentSnapshot(ext);
    recon.snapshotConsistencyConfirmed = recon.snapshot?.snapshotConsistencyConfirmed === true;
    snapshotOpen = true;
    recon.identityStatus = await verifyExternalIdentity(ext, expectedIdentity);
    const res = await ext.query(`SELECT id, disclosure_id, receipt_no, corrected_extracted FROM ${TABLE} ORDER BY id ASC`);
    const rows = res.rows.map((r) => ({
      id: r.id, disclosureId: r.disclosure_id, receiptNo: r.receipt_no, correctedExtracted: r.corrected_extracted,
    }));
    const byId = new Map(rows.map((r) => [r.id, r]));
    let restored = 0;
    let stillDowngraded = 0;
    let identityMismatch = 0;
    for (const bRow of backupRows) {
      const dbRow = byId.get(bRow.id);
      let state;
      if (!dbRow) state = "missing";
      else if (!rowIdentityMatches(bRow, dbRow)) {
        state = "identity_mismatch"; identityMismatch += 1; recon.rowIdentityMismatchIds.push(bRow.id);
      } else if (jsonEqual(dbRow.correctedExtracted, bRow.originalCorrectedExtracted)) { state = "restored"; restored += 1; }
      else if (jsonEqual(dbRow.correctedExtracted, bRow.downgradedDraft)) { state = "still_downgraded"; stillDowngraded += 1; }
      else state = "unexpected";
      recon.rowStates.push({ id: bRow.id, state });
    }
    recon.envelopesAfter = rows.filter((r) => hasEnvelopeMarker(r.correctedExtracted)).length;
    if (recon.identityStatus.verdict === "MISMATCH") recon.apparentState = "TARGET_IDENTITY_MISMATCH";
    else if (recon.identityStatus.verdict !== "MATCH") recon.apparentState = "ENV_IDENTITY_UNPROVEN";
    else if (!recon.snapshotConsistencyConfirmed) recon.apparentState = "SNAPSHOT_NOT_CONFIRMED";
    else if (identityMismatch > 0) recon.apparentState = "ROW_IDENTITY_MISMATCH";
    else if (restored === backupRows.length) recon.apparentState = "COMMITTED";
    else if (stillDowngraded === backupRows.length) recon.apparentState = "ROLLED_BACK";
    else recon.apparentState = "MIXED_OR_UNEXPECTED";
  } catch (error) {
    recon.error = String(error && error.message);
  } finally {
    if (ext && snapshotOpen) { try { await ext.query("ROLLBACK"); } catch {} }
    if (ext) await ext.end().catch(() => {});
  }
  return recon;
}

/**
 * EXT-R8-09: COMMIT 단계에서 서버가 트랜잭션을 "커밋 이전 확정 거부" 했다고 공식 SQLSTATE 의미상
 * 보장되는 코드만 화이트리스트로 인정한다.
 *   · 이전 구현의 /^[0-9A-Z]{5}$/ 형태 검사는 Node 오류(EPIPE 등)·연결 오류(08006/08007)·서버 종료
 *     (57P01~03)·내부 오류(XX000)·트랜잭션 클래스(40001/40P01)를 확정 롤백으로 오분류했다.
 *   · 화이트리스트 외의 모든 오류(코드 없음 포함)는 COMMIT_OUTCOME_UNKNOWN 으로 보존한다.
 */
const COMMIT_REJECTED_SQLSTATES = new Set([
  // Class 23 — integrity_constraint_violation (DEFERRABLE INITIALLY DEFERRED 제약·트리거가 COMMIT 시 실패 → 확정 롤백)
  "23000", "23001", "23502", "23503", "23505", "23514", "23P01",
  // Class 27 — triggered_data_change_violation
  "27000",
  // Class 44 — WITH CHECK OPTION violation (지연 검사가 COMMIT 시 실패 → 확정 롤백)
  "44000",
]);
function serverErrorEvidence(error) {
  if (!error || typeof error !== "object") return { serverResponse: false };
  const severity = typeof error.severity === "string" ? error.severity : null;
  const code = typeof error.code === "string" ? error.code : null;
  const routine = typeof error.routine === "string" ? error.routine : null;
  const file = typeof error.file === "string" ? error.file : null;
  const line = typeof error.line === "string" ? error.line : (typeof error.line === "number" ? String(error.line) : null);
  const serverResponse = Boolean(severity && code && (routine || file || line));
  return {
    serverResponse, severity, code, routine, file, line,
    schema: typeof error.schema === "string" ? error.schema : null,
    table: typeof error.table === "string" ? error.table : null,
    constraint: typeof error.constraint === "string" ? error.constraint : null,
    detail: typeof error.detail === "string" ? error.detail : null,
  };
}
/** EXT-R9-10: 숫자 코드 일치만으로 서버 거부를 단정하지 않는다.
 *  실제 PostgreSQL ErrorResponse 증거(severity + code + file/line/routine)가 있는 예외만 허용목록 코드와 대조한다.
 *  드라이버·클라이언트 수준 예외(서버 응답 미입증)는 허용목록 코드라도 ROLLED_BACK 이 아니라 COMMIT_OUTCOME_UNKNOWN 이다. */
function serverRejectedCommit(error) {
  const evidence = serverErrorEvidence(error);
  return Boolean(evidence.serverResponse && evidence.code && COMMIT_REJECTED_SQLSTATES.has(evidence.code));
}

try {
  if (mode === "check") {
    const targetIdentity = await readTargetIdentity();
    if (targetIdentity.tableOid === null) {
      out({
        mode, toolVersion: TOOL_VERSION,
        error: "target table not found in target schema (explicit schema lookup; search_path independent)",
        code: "TARGET_TABLE_ABSENT", targetIdentity,
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        rollbackAllowed: false, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
        operationalEvidenceComplete: false, operationalCutoverReady: false, operationalCutoverComplete: false,
        atomicity: atomicityInfo("NOT_STARTED"),
      }, 4);
    }
    const records = await selectAll();
    const allPlans = planRollbackRows(records);
    const summary = summarizeRollbackPlans(records, allPlans);
    const plans = allPlans
      .filter((x) => x.action.kind !== "keep_legacy")
      .map((x) => ({
        id: x.record.id,
        kind: x.action.kind,
        issue: x.action.kind === "block_untrusted" ? x.action.issue : null,
      }));
    const remainingV2Count = summary.envelopeRows;
    // EXT-R10-15: check 는 "이번 연결이 읽은 public 대상 내부의 관찰"이다.
    //   관찰 봉투 수·그 대상 내부의 데이터 호환성과, 배포 대상 환경 동일성(승인 기준 신원 부재로 입증 불가)을
    //   분리 보고한다. check 단독으로 구버전 기동 허가(legacyCodeStartAllowed=true)나 운영 전환 완료를 선언하지 않는다.
    const dataCompatibleWithLegacyCode = remainingV2Count === 0;
    const observedAttributes = {};
    const identityUnverified = [];
    for (const field of REQUIRED_IDENTITY_FIELDS) {
      if (isMissingIdentityValue(targetIdentity[field])) { observedAttributes[field] = "UNVERIFIED"; identityUnverified.push(field); }
      else observedAttributes[field] = "OBSERVED";
    }
    out({
      mode, toolVersion: TOOL_VERSION, targetIdentity, summary, nonLegacyRows: plans,
      observedEnvelopeCount: remainingV2Count,
      remainingV2Count, remainingEnvelopeRows: remainingV2Count,
      dataCompatibleWithLegacyCode,
      legacyCompatible: dataCompatibleWithLegacyCode,
      deploymentTargetIdentityMatch: "UNVERIFIED",
      deploymentTargetIdentityVerified: false,
      deploymentTargetIdentityNote: "check 모드는 비교할 승인 기준 신원을 받지 않는다 — 이 연결이 public 대상에서 관찰한 결과일 뿐이며 배포 대상 환경과 같다는 입증이 아니다.",
      legacyCompatibilityVerified: false,
      legacyCodeStartAllowed: false,
      operationalEvidenceComplete: false,
      operationalCutoverReady: false,
      operationalCutoverComplete: false,
      rollbackAllowed: summary.rollbackSafeWithoutDowngrade,
      rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE,
      rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
      operationSucceeded: true,
      commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
      identityStatus: {
        verdict: "UNVERIFIED", code: "CHECK_MODE_NO_APPROVED_REFERENCE_IDENTITY",
        attributes: observedAttributes, mismatches: [], unverified: identityUnverified, blockingUnverified: [],
        note: "check 모드에는 비교할 승인 기준 신원이 없어 배포 대상 환경 동일성을 UNVERIFIED 로 분리 보고한다. 봉투 0건은 이 연결이 읽은 public 테이블 내부의 관찰이다.",
      },
      atomicity: atomicityInfo("NOT_STARTED"),
    }, summary.rollbackSafeWithoutDowngrade ? 0 : 2);
  }

  if (mode === "downgrade") {
    if (!backupPath) {
      out({ mode, toolVersion: TOOL_VERSION, error: "--backup FILE required for downgrade",
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false, rollbackAllowed: false, operationSucceeded: false }, 1);
    }
    const targetIdentity = await readTargetIdentity();
    if (targetIdentity.tableOid === null) {
      out({ mode, toolVersion: TOOL_VERSION,
        error: "target table not found in target schema (explicit schema lookup; search_path independent)",
        code: "TARGET_TABLE_ABSENT", targetIdentity,
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        rollbackAllowed: false, operationSucceeded: false, remainingV2Count: null, remainingEnvelopeRows: null,
        legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
        databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
        operationalCutoverReady: false, operationalCutoverComplete: false,
        atomicity: atomicityInfo("NOT_STARTED") }, 4);
    }
    if (targetIdentity.missingRequiredColumns.length > 0) {
      out({ mode, toolVersion: TOOL_VERSION, error: "target table missing required columns", targetIdentity,
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false, rollbackAllowed: false, operationSucceeded: false }, 1);
    }
    const generatedAt = new Date().toISOString();
    let writeGate = null;
    let lockedIdentity = null;
    let result = null;
    let summary = null;
    let onDisk = null;
    let sha256 = null;
    let commitAttempted = false;
    let commitResponseReceived = false;
    let transactionFact = "NOT_STARTED";
    let changedRowsCount = null;
    await client.query("BEGIN");
    transactionFact = "IN_TRANSACTION";
    let txOpen = true;
    try {
      writeGate = await acquireWriteGate();
      lockedIdentity = await readTargetIdentity();
      if (TEST_FAULT.split(",").includes("identity-drift-after-lock")) lockedIdentity.tableOid = `${lockedIdentity.tableOid}-drift`;
      const lockIdentityComparison = compareRequiredIdentity(targetIdentity, lockedIdentity);
      const drift = lockIdentityComparison.mismatches;
      if (drift.length > 0) {
        try { await client.query("ROLLBACK"); } catch {}
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION, error: "target identity changed while acquiring write lock",
          code: "TARGET_IDENTITY_CHANGED", identityDrift: drift, databaseChanged: false, dbChanged: 0,
          commitOutcome: "NOT_STARTED", rollbackAllowed: false, reconciliationRequired: false,
          databaseOperationSucceeded: false, operationSucceeded: false,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("NOT_STARTED"),
        }, 4);
      }
      if (lockIdentityComparison.verdict === "ENV_IDENTITY_UNPROVEN") {
        try { await client.query("ROLLBACK"); } catch {}
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION,
          error: "required target identity cannot be confirmed before/after write lock — missing identity is not treated as match (fail-closed)",
          code: "ENV_IDENTITY_UNPROVEN", identityUnproven: lockIdentityComparison.unproven,
          identityComparison: lockIdentityComparison, databaseChanged: false, dbChanged: 0,
          commitOutcome: "NOT_STARTED", rollbackAllowed: false, reconciliationRequired: false,
          databaseOperationSucceeded: false,
          operationSucceeded: false, remainingV2Count: null, remainingEnvelopeRows: null,
          legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("NOT_STARTED"),
        }, 4);
      }
      const records = await selectAll();
      const plans = planRollbackRows(records);
      summary = summarizeRollbackPlans(records, plans);
      const blocking = plans.filter((x) => x.action.kind === "block_untrusted");
      const unblockable = blocking.filter((x) => !x.action.fallbackDraft);
      if ((blocking.length > 0 && !flag("allow-untrusted")) || unblockable.length > 0) {
        await client.query("ROLLBACK");
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION, blocked: true, summary,
          reason: unblockable.length > 0
            ? "비신뢰 봉투 중 대체 초안(submittedDraft)이 없는 행이 있어 자동 다운그레이드할 수 없습니다."
            : "비신뢰 봉투가 있어 기본 차단합니다(--allow-untrusted 로 submittedDraft 대체 강제 가능).",
          blocking: blocking.map((x) => ({ id: x.record.id, issue: x.action.issue, hasFallbackDraft: Boolean(x.action.fallbackDraft) })),
          commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, rollbackAllowed: false, reconciliationRequired: false,
          operationSucceeded: false, remainingV2Count: summary.envelopeRows, remainingEnvelopeRows: summary.envelopeRows,
          databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: summary.envelopeRows === 0,
          legacyCompatible: summary.envelopeRows === 0, legacyCompatibilityVerified: true, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("NOT_STARTED"),
        }, 3);
      }
      const backupRows = [];
      for (const { record, action } of plans) {
        if (action.kind === "keep_legacy") continue;
        const downgradedDraft = action.kind === "downgrade_to_draft" ? action.draft : action.fallbackDraft;
        backupRows.push({
          id: record.id,
          disclosureId: record.disclosureId ?? null,
          receiptNo: record.receiptNo,
          action: action.kind,
          issue: action.kind === "block_untrusted" ? action.issue : null,
          operation: action.kind === "downgrade_to_draft" ? action.operation : null,
          source: action.kind === "downgrade_to_draft" ? action.source : null,
          restoreOfCorrectionId: action.kind === "downgrade_to_draft"
            ? (record.correctedExtracted?.restoreOfCorrectionId ?? null) : null,
          originalCorrectedExtracted: record.correctedExtracted,
          originalRowFingerprint: rowFingerprint(record),
          downgradedDraft,
          downgradedDraftFingerprint: draftFingerprint(downgradedDraft),
        });
      }
      if (backupRows.length === 0) {
        await client.query("ROLLBACK");
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION, downgraded: 0, remainingEnvelopeRows: 0, rollbackAllowed: true,
          rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS, summaryBefore: summary,
          note: "다운그레이드 대상 봉투가 없습니다(레거시만 존재).", targetIdentity, lockedIdentity,
          commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
          operationSucceeded: true, remainingV2Count: 0,
          databaseOperationSucceeded: true, dataCompatibleWithLegacyCode: true,
          operationalEvidenceComplete: true, operationalCutoverPrerequisitesMet: false,
          legacyCompatible: true, legacyCompatibilityVerified: true, legacyCodeStartAllowed: true,
          writeGate, atomicity: atomicityInfo("NOT_STARTED"),
        }, 0);
      }

      // 4~6. 백업 생성(내구성·재읽기) → 백업 행 ↔ 실제 DB 대상 행 대조 (DB 변경 0 상태, 락 보유)
      const payload = {
        version: BACKUP_VERSION,
        tool: "rollback_guard.mjs",
        toolVersion: TOOL_VERSION,
        generatedAt,
        workId: workId ?? null,
        environment: environment ?? null,
        target: targetIdentity,
        summaryBefore: summary,
        rows: backupRows,
      };
      sha256 = sha256Hex(JSON.stringify(payload));
      let backupInfo;
      try {
        backupInfo = writeBackupDurable(backupPath, payload, sha256);
      } catch (error) {
        if (txOpen) { try { await client.query("ROLLBACK"); } catch {} }
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        advisoryLocked = false;
        out({
          mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: error?.code ?? "BACKUP_FAILED",
          dirFsync: error?.dirFsync ?? null,
          backupFileRemoved: Boolean(error?.backupFileRemoved),
          backupFileRemoveAttempted: Boolean(error?.backupFileRemoveAttempted),
          backupFileRemoveError: error?.backupFileRemoveError ?? null,
          dbChanged: 0, databaseChanged: false,
          commitOutcome: "ROLLED_BACK", rollbackAllowed: false, reconciliationRequired: false,
          databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null,
          operationSucceeded: false, remainingV2Count: null, remainingEnvelopeRows: null,
          legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("ROLLED_BACK"),
        }, 1);
      }
      fault("crash-after-backup");

      // 백업 파일 재독해 결과(디스크에 있는 것)를 다시 읽어 트랜잭션 안의 실제 DB 행과 대조한다.
      onDisk = JSON.parse(readFileSync(backupPath, "utf8"));
      const dbNow = await selectAll();
      const dbById = new Map(dbNow.map((r) => [r.id, r]));
      const compareErrors = [];
      for (const bRow of onDisk.rows) {
        const dbRow = dbById.get(bRow.id);
        if (!dbRow) { compareErrors.push(`row ${bRow.id}: missing in DB`); continue; }
        if (dbRow.receiptNo !== bRow.receiptNo) compareErrors.push(`row ${bRow.id}: receiptNo mismatch`);
        if ((dbRow.disclosureId ?? null) !== (bRow.disclosureId ?? null)) compareErrors.push(`row ${bRow.id}: disclosureId mismatch`);
        if (!jsonEqual(dbRow.correctedExtracted, bRow.originalCorrectedExtracted)) compareErrors.push(`row ${bRow.id}: original JSON mismatch`);
        if (rowFingerprint(dbRow) !== bRow.originalRowFingerprint) compareErrors.push(`row ${bRow.id}: row fingerprint mismatch`);
      }
      const envelopeIdsNow = dbNow.filter((r) => hasEnvelopeMarker(r.correctedExtracted)).map((r) => r.id).sort((a, b) => a - b);
      const backupIds = onDisk.rows.map((r) => r.id).sort((a, b) => a - b);
      if (JSON.stringify(envelopeIdsNow) !== JSON.stringify(backupIds)) {
        compareErrors.push(`envelope row set mismatch: db=[${envelopeIdsNow.join(",")}] backup=[${backupIds.join(",")}]`);
      }
      if (compareErrors.length > 0) {
        const e = new Error(`backup rows do not match DB target rows: ${compareErrors.join("; ")}`);
        e.code = "BACKUP_DB_COMPARE_MISMATCH";
        throw e;
      }
      if (TEST_HOLD_MS > 0) await sleep(TEST_HOLD_MS);

      // 7. 같은 트랜잭션에서 조건부 UPDATE (id + receipt_no + disclosure_id + 원본 JSON 일치)
      let updated = 0;
      for (const row of onDisk.rows) {
        const res = await client.query(
          `UPDATE ${TABLE}
              SET corrected_extracted = $2::jsonb
            WHERE id = $1 AND receipt_no = $3 AND disclosure_id IS NOT DISTINCT FROM $4
              AND corrected_extracted = $5::jsonb`,
          [row.id, JSON.stringify(row.downgradedDraft), row.receiptNo, row.disclosureId ?? null,
            JSON.stringify(row.originalCorrectedExtracted)],
        );
        if (res.rowCount !== 1) {
          const e = new Error(`row ${row.id} changed concurrently or identity mismatch (rowCount=${res.rowCount})`);
          e.code = "CONCURRENT_ROW_CHANGE";
          throw e;
        }
        updated += 1;
        if (updated === 1) fault("crash-mid-update");
      }
      changedRowsCount = updated;

      // 8. 같은 트랜잭션 안 검증: 잔여 봉투 0 · 치환값 일치 · 요약
      const rowsAfter = await selectAll();
      const remaining = rowsAfter.filter((r) => hasEnvelopeMarker(r.correctedExtracted));
      const remainingEnvelopeRows = remaining.length;
      const afterById = new Map(rowsAfter.map((r) => [r.id, r]));
      for (const row of onDisk.rows) {
        const dbRow = afterById.get(row.id);
        if (!dbRow || !jsonEqual(dbRow.correctedExtracted, row.downgradedDraft)) {
          const e = new Error(`post-update verification failed for row ${row.id}`);
          e.code = "POST_UPDATE_VERIFY_FAILED";
          throw e;
        }
      }
      if (remainingEnvelopeRows !== 0) {
        const e = new Error(`post-update verification failed: ${remainingEnvelopeRows} envelope row(s) remain`);
        e.code = "RESIDUAL_ENVELOPE_ROWS";
        throw e;
      }
      const summaryAfter = summarizeCorrectionHistoryRollback(rowsAfter);
      if (summaryAfter.envelopeRows !== 0) {
        const e = new Error("post-update verification failed: summary reports envelope rows");
        e.code = "RESIDUAL_ENVELOPE_SUMMARY";
        throw e;
      }

      // 9. 모든 조건 충족 시에만 COMMIT — 결과 불명확을 dbChanged 0 으로 보고하지 않는다(EXT-R7-12).
      // EXT-R9-10: 서버 ErrorResponse 증거(severity+code+file/line/routine)가 있는 허용목록 SQLSTATE 만 ROLLED_BACK,
      //   COMMIT 응답 명령 태그가 COMMIT 이 아니면 성공을 확정하지 않는다(COMMIT_TAG_MISMATCH → UNKNOWN).
      commitAttempted = true;
      transactionFact = "COMMIT_ATTEMPTED";
      let commitOutcome = "COMMIT_OUTCOME_UNKNOWN";
      let commitError = null;
      let commitErrorEvidence = null;
      try {
        const commitResult = await client.query("COMMIT");
        txOpen = false;
        if (commitResult && typeof commitResult === "object" && commitResult.command === "COMMIT") {
          commitResponseReceived = true;
          commitOutcome = "COMMITTED";
          transactionFact = "COMMITTED_CONFIRMED";
        } else {
          const e = new Error(`COMMIT command tag mismatch: expected COMMIT, got ${commitResult?.command ?? "missing"}`);
          e.code = "COMMIT_TAG_MISMATCH";
          commitError = e;
          commitErrorEvidence = serverErrorEvidence(e);
          commitOutcome = "COMMIT_OUTCOME_UNKNOWN";
          transactionFact = "OUTCOME_UNKNOWN";
        }
      } catch (error) {
        txOpen = false;
        commitError = error;
        commitErrorEvidence = serverErrorEvidence(error);
        commitOutcome = serverRejectedCommit(error) ? "ROLLED_BACK" : "COMMIT_OUTCOME_UNKNOWN";
        transactionFact = commitOutcome === "ROLLED_BACK" ? "ROLLBACK_CONFIRMED" : "OUTCOME_UNKNOWN";
      }
      const committedAt = new Date().toISOString();
      if (commitOutcome === "ROLLED_BACK") {
        advisoryLocked = false;
        out({
          mode, toolVersion: TOOL_VERSION,
          error: `COMMIT rejected by server: ${commitError?.message ?? "error"}`,
          code: commitError?.code ?? "COMMIT_REJECTED",
          commitOutcome, databaseChanged: false, dbChanged: 0, rollbackAllowed: false, reconciliationRequired: false,
          operationSucceeded: false, remainingV2Count: null, remainingEnvelopeRows: null,
          legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
          operationalCutoverReady: false, operationalCutoverComplete: false,
          commitErrorCode: commitError?.code ?? null, commitErrorEvidence,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo(commitOutcome),
        }, 1);
      }
      if (commitOutcome === "COMMIT_OUTCOME_UNKNOWN") {
        advisoryLocked = false;
        const reconciliation = await reconcileDowngradeOutcome(onDisk.rows, lockedIdentity);
        out({
          mode, toolVersion: TOOL_VERSION,
          error: `COMMIT outcome unknown (${commitError?.message ?? commitError?.code ?? "connection error"}) — DB state must be reconciled before any retry or version change`,
          code: "COMMIT_OUTCOME_UNKNOWN",
          commitOutcome: "COMMIT_OUTCOME_UNKNOWN",
          commitResponseReceived: false,
          databaseChanged: null,
          dbChanged: null,
          rollbackAllowed: false,
          rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
          reconciliationRequired: true,
          reconciliation,
          backup: backupPath, backupSha256: sha256, backupBytes: backupInfo.bytes,
          remainingEnvelopeRows: reconciliation.envelopesAfter,
          remainingV2Count: reconciliation.envelopesAfter,
          operationSucceeded: null,
          legacyCompatible: false, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          databaseOperationSucceeded: null, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
          operationalCutoverReady: false, operationalCutoverComplete: false,
          commitErrorCode: commitError?.code ?? null, commitErrorEvidence,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("COMMIT_OUTCOME_UNKNOWN"),
        }, 5);
      }
      fault("post-commit-assemble-fail");
      fault("crash-after-commit");

      // 10. 외부 재확인(별도 연결) + 커밋 완료 기록
      // EXT-R9-11(§14.3): DB COMMIT 성공·외부 재확인·완료 기록 보존을 각각 별도 필드로 구분한다.
      let externalRecheck = null;
      try {
        externalRecheck = await externalVerifyDowngrade(onDisk.rows, lockedIdentity);
      } catch (error) {
        externalRecheck = { ok: false, error: String(error && error.message) };
      }
      const recheckOk = Boolean(externalRecheck?.ok);
      const finalOutcome = recheckOk ? "COMMITTED" : "COMMITTED_RECHECK_FAILED";
      const remainingV2Count = recheckOk ? (externalRecheck?.envelopesAfter ?? null) : null;
      const legacyCompatible = recheckOk && remainingV2Count === 0;
      // EXT-R10-17: 완료 기록은 백업과 같은 내구성 절차(배타 생성 → 쓰기 → fsync(파일) → fsync(디렉터리) → 재읽기 대조)를 따른다.
      let commitRecordPath = null;
      let commitRecordDurable = false;
      let commitRecordWriteError = null;
      let commitRecordStage = null;
      let commitRecordVerification = null;
      let commitRecordSha256 = null;
      let commitRecordBytes = null;
      try {
        commitRecordPath = `${backupPath}.committed.json`;
        const recordText = JSON.stringify({
          toolVersion: TOOL_VERSION, workId: workId ?? null, environment: environment ?? null,
          backupPath, backupSha256: sha256, committedAt, downgradedIds: onDisk.rows.map((r) => r.id),
          target: { database: targetIdentity.database, schema: targetIdentity.schema, table: targetIdentity.table },
          commitOutcome: finalOutcome, externalRecheck,
        }, null, 2) + "\n";
        const recordInfo = writeCommitRecordDurable(commitRecordPath, recordText, {
          commitOutcome: finalOutcome, backupSha256: sha256, backupPath, toolVersion: TOOL_VERSION,
        });
        commitRecordDurable = recordInfo.durable === true;
        commitRecordSha256 = recordInfo.sha256;
        commitRecordBytes = recordInfo.bytes;
        commitRecordVerification = {
          created: recordInfo.stages.created, fileWrite: recordInfo.stages.fileWrite, fileFsync: recordInfo.fileFsync,
          dirFsync: recordInfo.dirFsync, dirFsyncDetail: recordInfo.dirFsyncDetail, readBackVerified: recordInfo.readBackVerified,
          fieldsVerified: recordInfo.fieldsVerified, bytes: recordInfo.bytes,
        };
      } catch (error) {
        commitRecordDurable = false;
        commitRecordWriteError = String(error?.code ?? "ERR");
        commitRecordStage = error?.commitRecordStage ?? null;
        commitRecordPath = `failed:${commitRecordWriteError}`;
        commitRecordVerification = {
          created: Boolean(error?.commitRecordCreated), removed: Boolean(error?.commitRecordRemoved),
          removeError: error?.commitRecordRemoveError ?? null, stages: error?.commitRecordStages ?? null,
          dirFsync: error?.dirFsync ?? null,
        };
      }
      // EXT-R10-18: DB 작업 성공·구버전 데이터 호환·운영 증거 완성·운영 전환 준비를 별도 계약으로 분리한다.
      //   운영 증거(완료 기록)가 미완성이면 DB 변경은 존재하되 구버전 기동을 허가하지 않고 rc 6 으로 종료한다.
      const operationalEvidenceComplete = recheckOk && commitRecordDurable;
      const operationalCutoverPrerequisitesMet = recheckOk && legacyCompatible && commitRecordDurable;
      const legacyCodeStartAllowed = recheckOk && legacyCompatible && commitRecordDurable;
      const downgradeExitCode = recheckOk ? (operationalEvidenceComplete ? 0 : 6) : 5;

      result = {
        mode, toolVersion: TOOL_VERSION, downgraded: onDisk.rows.length, backup: backupPath, backupSha256: sha256,
        backupBytes: backupInfo.bytes, readBackVerified: backupInfo.readBackVerified, dirFsync: backupInfo.dirFsync,
        dirFsyncDetail: backupInfo.dirFsyncDetail,
        summaryBefore: summary, summaryAfter, remainingEnvelopeRows: externalRecheck?.envelopesAfter ?? null,
        remainingV2Count,
        commitOutcome: finalOutcome,
        exitCodeMeaning: downgradeExitCode === 0 ? "COMMITTED_OPERATIONAL_EVIDENCE_COMPLETE"
          : (downgradeExitCode === 6 ? "COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE" : "COMMITTED_RECHECK_FAILED"),
        databaseChanged: true,
        dbChanged: onDisk.rows.length,
        operationSucceeded: recheckOk,
        externalRecheckVerified: recheckOk,
        databaseOperationSucceeded: true,
        dataCompatibleWithLegacyCode: recheckOk ? legacyCompatible : null,
        commitRecordDurable,
        commitRecordWriteError,
        commitRecordStage,
        commitRecordSha256,
        commitRecordBytes,
        commitRecordVerification,
        operationalEvidenceComplete,
        operationalCutoverReady: false,
        operationalCutoverPrerequisitesMet,
        operationalCutoverComplete: false,
        operationalCutoverNote: "가드 단독으로 운영 전환 준비를 선언하지 않는다(별도 통제 확인 필요). operationalCutoverPrerequisitesMet 는 DB 호환·외부 재확인·운영 증거 완성이라는 가드 관찰 조건만 뜻한다.",
        legacyCompatible,
        legacyCompatibilityVerified: recheckOk,
        legacyCodeStartAllowed,
        rollbackAllowed: legacyCompatible,
        rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE,
        rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
        operationalCutoverGuaranteed: false,
        reconciliationRequired: !recheckOk,
        order: ["identity", "write-gate", "lock-identity-recheck", "select-in-tx", "backup-write+fsync(file)+fsync(dir)+readback",
          "backup-vs-db-compare", "conditional-update", "in-tx-verify", "commit", "external-recheck"],
        writeGate, targetIdentity, lockedIdentity, committedAt, commitRecordPath, externalRecheck,
        atomicity: atomicityInfo(finalOutcome),
      };
      out(result, downgradeExitCode);
    } catch (error) {
      if (txOpen) { try { await client.query("ROLLBACK"); } catch {} }
      advisoryLocked = false;
      if (transactionFact === "COMMITTED_CONFIRMED") {
        // EXT-R11-08: COMMIT 응답 수신으로 확정된 DB 변경 사실을 후속 애플리케이션 예외가 되돌리지 않는다.
        //   ROLLED_BACK(databaseChanged=false)으로 보고하면 이미 커밋된 DB 를 재실행·오판하게 되므로
        //   COMMITTED·databaseChanged=true 를 유지하고 운영 증거 미완성·재대조 필요·기동 불허로 rc 6 종료한다.
        let reconciliation = null;
        if (onDisk && Array.isArray(onDisk.rows)) {
          try { reconciliation = await reconcileDowngradeOutcome(onDisk.rows, lockedIdentity); }
          catch (reconError) {
            reconciliation = { performed: true, reachedDatabase: false, apparentState: "UNREACHABLE", error: String(reconError && reconError.message) };
          }
        }
        out({
          mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: "POST_COMMIT_PROCESSING_FAILED",
          postCommitFailure: true, postCommitFailureStage: "after-commit-confirmed",
          commitOutcome: "COMMITTED", commitResponseReceived: true,
          exitCodeMeaning: "COMMITTED_POST_COMMIT_PROCESSING_FAILED",
          databaseChanged: true, dbChanged: changedRowsCount,
          databaseOperationSucceeded: true, dataCompatibleWithLegacyCode: null,
          commitRecordDurable: false, operationalEvidenceComplete: false,
          operationalCutoverReady: false, operationalCutoverComplete: false, operationalCutoverPrerequisitesMet: false,
          legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          rollbackAllowed: false, rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
          reconciliationRequired: true, reconciliation,
          backup: backupPath, backupSha256: sha256,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("COMMITTED"),
        }, 6);
      }
      if (commitAttempted && transactionFact !== "ROLLBACK_CONFIRMED") {
        out({
          mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: "COMMIT_OUTCOME_UNKNOWN",
          commitOutcome: "COMMIT_OUTCOME_UNKNOWN", databaseChanged: null, dbChanged: null, rollbackAllowed: false,
          operationSucceeded: null, remainingV2Count: null, remainingEnvelopeRows: null,
          legacyCompatible: false, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          databaseOperationSucceeded: null, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
          operationalCutoverReady: false, operationalCutoverComplete: false,
          reconciliationRequired: true, targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("COMMIT_OUTCOME_UNKNOWN"),
        }, 5);
      }
      out({
        mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: error?.code ?? "DOWNGRADE_FAILED",
        commitOutcome: "ROLLED_BACK", databaseChanged: false, dbChanged: 0, rollbackAllowed: false, reconciliationRequired: false,
        operationSucceeded: false, remainingV2Count: null, remainingEnvelopeRows: null,
        legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
        databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
        operationalCutoverReady: false, operationalCutoverComplete: false,
        targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("ROLLED_BACK"),
      }, 1);
    }
  }

  if (mode === "restore-backup") {
    if (!backupPath) {
      out({ mode, toolVersion: TOOL_VERSION, error: "--backup FILE required for restore-backup",
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false }, 1);
    }
    let backup;
    let backupText;
    try {
      backupText = readFileSync(backupPath, "utf8");
      backup = JSON.parse(backupText);
    } catch (error) {
      out({ mode, toolVersion: TOOL_VERSION, error: `backup read/parse failed: ${error?.message}`, code: "BACKUP_UNREADABLE",
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false }, 1);
    }
    if (backup.version !== BACKUP_VERSION) {
      out({ mode, toolVersion: TOOL_VERSION, error: `unsupported backup version ${backup.version} (expected ${BACKUP_VERSION})`, code: "UNSUPPORTED_BACKUP_VERSION",
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false }, 4);
    }
    const { sha256, ...payload } = backup;
    const actual = sha256Hex(JSON.stringify(payload));
    if (actual !== sha256) {
      out({ mode, toolVersion: TOOL_VERSION, error: "backup sha256 mismatch", expected: sha256, actual, code: "BACKUP_SHA_MISMATCH",
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false }, 1);
    }
    if (!Array.isArray(backup.rows)) {
      out({ mode, toolVersion: TOOL_VERSION, error: "backup rows missing", code: "BACKUP_ROWS_MISSING",
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false }, 1);
    }
    for (const row of backup.rows) {
      if (rowFingerprint({
        id: row.id, disclosureId: row.disclosureId, receiptNo: row.receiptNo, correctedExtracted: row.originalCorrectedExtracted,
      }) !== row.originalRowFingerprint) {
        out({ mode, toolVersion: TOOL_VERSION, error: `backup row fingerprint mismatch (id=${row.id})`, code: "BACKUP_ROW_FINGERPRINT_MISMATCH",
          commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
          databaseOperationSucceeded: false }, 1);
      }
      if (draftFingerprint(row.downgradedDraft) !== row.downgradedDraftFingerprint) {
        out({ mode, toolVersion: TOOL_VERSION, error: `backup draft fingerprint mismatch (id=${row.id})`, code: "BACKUP_DRAFT_FINGERPRINT_MISMATCH",
          commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
          databaseOperationSucceeded: false }, 1);
      }
    }
    const targetIdentity = await readTargetIdentity();
    if (targetIdentity.tableOid === null) {
      out({ mode, toolVersion: TOOL_VERSION,
        error: "target table not found in target schema (explicit schema lookup; search_path independent)",
        code: "TARGET_TABLE_ABSENT", targetIdentity,
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, rollbackAllowed: false, reconciliationRequired: false,
        operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
        remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
        databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
        operationalCutoverReady: false, operationalCutoverComplete: false },
        4);
    }
    const assessment = identityAssessment(backup.target, targetIdentity, backup.environment ?? null, environment ?? null);
    if (assessment.verdict !== "MATCH") {
      const code = assessment.verdict === "MISMATCH" ? "TARGET_IDENTITY_MISMATCH" : "TARGET_IDENTITY_UNVERIFIED";
      out({
        mode, toolVersion: TOOL_VERSION,
        error: assessment.verdict === "MISMATCH"
          ? "backup target identity does not match this database environment"
          : "backup target identity cannot be verified — strong identifier(s) missing (fail-closed)",
        code,
        identityStatus: assessment,
        identityMismatches: assessment.mismatches,
        identityUnverified: assessment.unverified,
        blockingUnverified: assessment.blockingUnverified,
        backupTarget: backup.target ?? null,
        currentTarget: { database: targetIdentity.database, schema: targetIdentity.schema, table: targetIdentity.table,
          tableOid: targetIdentity.tableOid, systemIdentifier: targetIdentity.systemIdentifier, schemaFingerprint: targetIdentity.schemaFingerprint },
        backupEnvironment: backup.environment ?? null, currentEnvironment: environment ?? null,
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, rollbackAllowed: false, reconciliationRequired: false,
        databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null,
        operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
        remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
      }, 4);
    }
    let writeGate = null;
    let lockedIdentity = null;
    let result = null;
    let commitAttempted = false;
    let commitResponseReceived = false;
    let transactionFact = "NOT_STARTED";
    let changedRowsCount = null;
    await client.query("BEGIN");
    transactionFact = "IN_TRANSACTION";
    let txOpen = true;
    try {
      writeGate = await acquireWriteGate();
      lockedIdentity = await readTargetIdentity();
      if (TEST_FAULT.split(",").includes("identity-drift-after-lock")) lockedIdentity.tableOid = `${lockedIdentity.tableOid}-drift`;
      const lockIdentityComparison = compareRequiredIdentity(targetIdentity, lockedIdentity);
      const drift = lockIdentityComparison.mismatches;
      if (drift.length > 0) {
        try { await client.query("ROLLBACK"); } catch {}
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION, error: "target identity changed while acquiring write lock",
          code: "TARGET_IDENTITY_CHANGED", identityDrift: drift, commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0,
          restored: 0, rollbackAllowed: false, reconciliationRequired: false, databaseOperationSucceeded: false,
          operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
          remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, identityStatus: assessment, atomicity: atomicityInfo("NOT_STARTED"),
        }, 4);
      }
      if (lockIdentityComparison.verdict === "ENV_IDENTITY_UNPROVEN") {
        try { await client.query("ROLLBACK"); } catch {}
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION,
          error: "required target identity cannot be confirmed before/after write lock — missing identity is not treated as match (fail-closed)",
          code: "ENV_IDENTITY_UNPROVEN", identityUnproven: lockIdentityComparison.unproven,
          identityComparison: lockIdentityComparison, commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0,
          restored: 0, rollbackAllowed: false, reconciliationRequired: false, databaseOperationSucceeded: false,
          operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
          remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, identityStatus: assessment, atomicity: atomicityInfo("NOT_STARTED"),
        }, 4);
      }
      const dbNow = await selectAll();
      const dbById = new Map(dbNow.map((r) => [r.id, r]));
      const states = [];
      for (const row of backup.rows) {
        const dbRow = dbById.get(row.id);
        if (!dbRow) { states.push({ row, state: "missing" }); continue; }
        if (dbRow.receiptNo !== row.receiptNo) { states.push({ row, state: "receipt_mismatch", dbReceiptNo: dbRow.receiptNo }); continue; }
        if ((dbRow.disclosureId ?? null) !== (row.disclosureId ?? null)) {
          states.push({ row, state: "disclosure_mismatch", dbDisclosureId: dbRow.disclosureId ?? null }); continue;
        }
        if (jsonEqual(dbRow.correctedExtracted, row.originalCorrectedExtracted)) { states.push({ row, state: "already_restored" }); continue; }
        if (jsonEqual(dbRow.correctedExtracted, row.downgradedDraft)) { states.push({ row, state: "needs_restore" }); continue; }
        states.push({ row, state: "unexpected_current", current: dbRow.correctedExtracted });
      }
      const bad = states.filter((s) => !["needs_restore", "already_restored"].includes(s.state));
      if (bad.length > 0) {
        await client.query("ROLLBACK");
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION, error: "restore precondition failed — nothing changed (all-or-nothing)",
          databaseOperationSucceeded: false,
          code: "RESTORE_PRECONDITION_FAILED", restored: 0, backupSha256: sha256,
          mismatches: bad.map((s) => ({ id: s.row.id, reason: s.state, ...(s.dbReceiptNo ? { dbReceiptNo: s.dbReceiptNo } : {}),
            ...(s.dbDisclosureId !== undefined ? { dbDisclosureId: s.dbDisclosureId } : {}) })),
          states: states.map((s) => ({ id: s.row.id, state: s.state })),
          dbChanged: 0, databaseChanged: false, commitOutcome: "NOT_STARTED", rollbackAllowed: false, reconciliationRequired: false,
          operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
          remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, identityStatus: assessment, atomicity: atomicityInfo("NOT_STARTED"),
        }, 4);
      }
      const needs = states.filter((s) => s.state === "needs_restore");
      const already = states.filter((s) => s.state === "already_restored");
      if (needs.length === 0) {
        // 재실행 멱등: 이미 전건 복원 완료 — 어떤 행도 변경하지 않고 성공을 돌려준다(백업 파일 무변경).
        // EXT-R8-10: 복원 성공(restoreSucceeded)과 구버전 호환(legacyCompatible/rollbackAllowed)을 분리한다.
        const remainingV2Count = dbNow.filter((r) => hasEnvelopeMarker(r.correctedExtracted)).length;
        const legacyCompatible = remainingV2Count === 0;
        await client.query("ROLLBACK");
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION, restored: 0, alreadyRestored: already.length, mismatches: [], backupSha256: sha256,
          idempotentNoop: true, states: states.map((s) => ({ id: s.row.id, state: s.state })),
          targetIdentity, lockedIdentity, dbChanged: 0, databaseChanged: false, commitOutcome: "NOT_STARTED",
          operationSucceeded: true, restoreSucceeded: true, restorationVerified: true,
          databaseOperationSucceeded: true, dataCompatibleWithLegacyCode: legacyCompatible,
          operationalEvidenceComplete: true, operationalCutoverReady: false, operationalCutoverPrerequisitesMet: legacyCompatible,
          operationalCutoverComplete: false,
          remainingV2Count, remainingEnvelopeRows: remainingV2Count,
          legacyCompatible, legacyCompatibilityVerified: true, legacyCodeStartAllowed: legacyCompatible,
          rollbackAllowed: legacyCompatible, rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
          operationalCutoverGuaranteed: false, reconciliationRequired: false,
          writeGate, identityStatus: assessment, atomicity: atomicityInfo("NOT_STARTED"),
        }, 0);
      }
      if (already.length > 0 && !flag("allow-resume")) {
        await client.query("ROLLBACK");
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION,
          error: "partial restore state detected (some rows already restored) — pass --allow-resume to restore the remaining rows",
          code: "PARTIAL_RESTORE_STATE", restored: 0, alreadyRestored: already.length, databaseOperationSucceeded: false,
          mismatches: [], states: states.map((s) => ({ id: s.row.id, state: s.state })),
          dbChanged: 0, databaseChanged: false, commitOutcome: "NOT_STARTED", rollbackAllowed: false, reconciliationRequired: false,
          operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
          remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, identityStatus: assessment, atomicity: atomicityInfo("NOT_STARTED"),
        }, 4);
      }
      let restored = 0;
      const restoredIds = [];
      for (const { row } of needs) {
        const res = await client.query(
          `UPDATE ${TABLE}
              SET corrected_extracted = $2::jsonb
            WHERE id = $1 AND receipt_no = $3 AND disclosure_id IS NOT DISTINCT FROM $4
              AND corrected_extracted = $5::jsonb`,
          [row.id, JSON.stringify(row.originalCorrectedExtracted), row.receiptNo, row.disclosureId ?? null,
            JSON.stringify(row.downgradedDraft)],
        );
        if (res.rowCount !== 1) {
          const e = new Error(`row ${row.id} restore failed (rowCount=${res.rowCount}) — rolling back entire transaction`);
          e.code = "RESTORE_ROW_CHANGE_FAILED";
          throw e;
        }
        restored += 1;
        restoredIds.push(row.id);
      }
      changedRowsCount = restored;
      // 같은 트랜잭션 안 재검증: 모든 백업 행이 원 봉투와 일치해야 한다.
      const rowsAfter = await selectAll();
      const afterById = new Map(rowsAfter.map((r) => [r.id, r]));
      const verifyFailures = [];
      for (const row of backup.rows) {
        const dbRow = afterById.get(row.id);
        if (!dbRow || !jsonEqual(dbRow.correctedExtracted, row.originalCorrectedExtracted)) verifyFailures.push(row.id);
      }
      if (verifyFailures.length > 0) {
        const e = new Error(`post-restore verification failed for rows [${verifyFailures.join(",")}] — rolling back`);
        e.code = "POST_RESTORE_VERIFY_FAILED";
        throw e;
      }
      // COMMIT — 결과 불명확을 복원 0건으로 단정하지 않는다(EXT-R7-12, RB-22).
      // EXT-R9-10: 서버 ErrorResponse 증거가 있는 허용목록 SQLSTATE 만 ROLLED_BACK, 명령 태그 불일치는 UNKNOWN.
      commitAttempted = true;
      transactionFact = "COMMIT_ATTEMPTED";
      let commitOutcome = "COMMIT_OUTCOME_UNKNOWN";
      let commitError = null;
      let commitErrorEvidence = null;
      try {
        const commitResult = await client.query("COMMIT");
        txOpen = false;
        if (commitResult && typeof commitResult === "object" && commitResult.command === "COMMIT") {
          commitResponseReceived = true;
          commitOutcome = "COMMITTED";
          transactionFact = "COMMITTED_CONFIRMED";
        } else {
          const e = new Error(`COMMIT command tag mismatch: expected COMMIT, got ${commitResult?.command ?? "missing"}`);
          e.code = "COMMIT_TAG_MISMATCH";
          commitError = e;
          commitErrorEvidence = serverErrorEvidence(e);
          commitOutcome = "COMMIT_OUTCOME_UNKNOWN";
          transactionFact = "OUTCOME_UNKNOWN";
        }
      } catch (error) {
        txOpen = false;
        commitError = error;
        commitErrorEvidence = serverErrorEvidence(error);
        commitOutcome = serverRejectedCommit(error) ? "ROLLED_BACK" : "COMMIT_OUTCOME_UNKNOWN";
        transactionFact = commitOutcome === "ROLLED_BACK" ? "ROLLBACK_CONFIRMED" : "OUTCOME_UNKNOWN";
      }
      if (commitOutcome === "ROLLED_BACK") {
        advisoryLocked = false;
        out({
          mode, toolVersion: TOOL_VERSION, error: `COMMIT rejected by server: ${commitError?.message ?? "error"}`,
          code: commitError?.code ?? "COMMIT_REJECTED", commitOutcome, restored: 0, backupSha256: sha256,
          dbChanged: 0, databaseChanged: false, rollbackAllowed: false, reconciliationRequired: false,
          operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
          remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          commitErrorCode: commitError?.code ?? null, commitErrorEvidence,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo(commitOutcome),
        }, 1);
      }
      if (commitOutcome === "COMMIT_OUTCOME_UNKNOWN") {
        advisoryLocked = false;
        const reconciliation = await reconcileRestoreOutcome(backup.rows, lockedIdentity);
        out({
          mode, toolVersion: TOOL_VERSION,
          error: `COMMIT outcome unknown (${commitError?.message ?? commitError?.code ?? "connection error"}) — restore result must be reconciled before retry`,
          code: "COMMIT_OUTCOME_UNKNOWN", commitOutcome: "COMMIT_OUTCOME_UNKNOWN", commitResponseReceived: false,
          restored: null, restoredCount: null, backupSha256: sha256,
          databaseChanged: null, dbChanged: null, rollbackAllowed: false, reconciliationRequired: true,
          operationSucceeded: null, restoreSucceeded: null, restorationVerified: false,
          remainingV2Count: reconciliation.envelopesAfter, remainingEnvelopeRows: reconciliation.envelopesAfter,
          legacyCompatible: false, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          commitErrorCode: commitError?.code ?? null, commitErrorEvidence,
          reconciliation, targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("COMMIT_OUTCOME_UNKNOWN"),
        }, 5);
      }
      fault("post-commit-assemble-fail");
      let externalRecheck = null;
      try {
        externalRecheck = await externalVerifyRestore(backup.rows, lockedIdentity);
      } catch (error) {
        externalRecheck = { ok: false, error: String(error && error.message) };
      }
      const recheckOk = Boolean(externalRecheck?.ok);
      const finalOutcome = recheckOk ? "COMMITTED" : "COMMITTED_RECHECK_FAILED";
      // EXT-R8-10: 복원 작업 성공과 구버전 호환을 분리한다. v2 봉투를 되살린 restore-backup 은
      // 성공했더라도 remainingV2Count > 0 이므로 legacyCompatible·rollbackAllowed 는 false 다.
      const remainingV2Count = recheckOk ? (externalRecheck?.envelopesAfter ?? null) : null;
      const legacyCompatible = recheckOk && remainingV2Count === 0;
      result = {
        mode, toolVersion: TOOL_VERSION, restored, alreadyRestored: already.length, restoredIds,
        resumedFromPartial: already.length > 0, mismatches: [], backupSha256: sha256,
        atomic: true, allOrNothing: true, backupFileUntouched: true,
        commitOutcome: finalOutcome, databaseChanged: true, dbChanged: restored,
        operationSucceeded: recheckOk, restoreSucceeded: recheckOk, restorationVerified: recheckOk,
        databaseOperationSucceeded: recheckOk, dataCompatibleWithLegacyCode: recheckOk ? legacyCompatible : null,
        operationalEvidenceComplete: recheckOk, operationalCutoverReady: false,
        operationalCutoverPrerequisitesMet: recheckOk && legacyCompatible, operationalCutoverComplete: false,
        remainingV2Count, remainingEnvelopeRows: remainingV2Count,
        legacyCompatible, legacyCompatibilityVerified: recheckOk, legacyCodeStartAllowed: legacyCompatible,
        rollbackAllowed: legacyCompatible, rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
        operationalCutoverGuaranteed: false, reconciliationRequired: !recheckOk,
        identityStatus: assessment,
        writeGate, targetIdentity, lockedIdentity, externalRecheck, atomicity: atomicityInfo(finalOutcome),
      };
      out(result, recheckOk ? 0 : 5);
    } catch (error) {
      if (txOpen) { try { await client.query("ROLLBACK"); } catch {} }
      advisoryLocked = false;
      if (transactionFact === "COMMITTED_CONFIRMED") {
        // EXT-R11-08: restore-backup 의 COMMIT 확정 사실도 후속 예외가 되돌리지 않는다 — COMMITTED·rc 6.
        let reconciliation = null;
        try { reconciliation = await reconcileRestoreOutcome(backup.rows, lockedIdentity); }
        catch (reconError) {
          reconciliation = { performed: true, reachedDatabase: false, apparentState: "UNREACHABLE", error: String(reconError && reconError.message) };
        }
        out({
          mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: "POST_COMMIT_PROCESSING_FAILED",
          postCommitFailure: true, postCommitFailureStage: "after-commit-confirmed",
          commitOutcome: "COMMITTED", commitResponseReceived: true,
          exitCodeMeaning: "COMMITTED_POST_COMMIT_PROCESSING_FAILED",
          restored: changedRowsCount, restoredCount: changedRowsCount, backupSha256: sha256,
          databaseChanged: true, dbChanged: changedRowsCount,
          databaseOperationSucceeded: true, dataCompatibleWithLegacyCode: null,
          operationalEvidenceComplete: false, operationalCutoverReady: false, operationalCutoverComplete: false,
          operationalCutoverPrerequisitesMet: false, legacyCompatible: null, legacyCompatibilityVerified: false,
          legacyCodeStartAllowed: false, rollbackAllowed: false,
          rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
          reconciliationRequired: true, reconciliation,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("COMMITTED"),
        }, 6);
      }
      if (commitAttempted && transactionFact !== "ROLLBACK_CONFIRMED") {
        out({
          mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: "COMMIT_OUTCOME_UNKNOWN",
          commitOutcome: "COMMIT_OUTCOME_UNKNOWN", restored: null, restoredCount: null, backupSha256: sha256,
          databaseChanged: null, dbChanged: null, rollbackAllowed: false, reconciliationRequired: true,
          operationSucceeded: null, restoreSucceeded: null, restorationVerified: false,
          databaseOperationSucceeded: null, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
          operationalCutoverReady: false, operationalCutoverComplete: false,
          remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: false, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("COMMIT_OUTCOME_UNKNOWN"),
        }, 5);
      }
      out({
        mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: error?.code ?? "RESTORE_FAILED",
        commitOutcome: "ROLLED_BACK", restored: 0, backupSha256: sha256, dbChanged: 0, databaseChanged: false,
        rollbackAllowed: false, reconciliationRequired: false,
        operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
        databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
        operationalCutoverReady: false, operationalCutoverComplete: false,
        remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
        targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("ROLLED_BACK"),
      }, 1);
    }
  }

  out({ mode, toolVersion: TOOL_VERSION, error: `unknown mode ${mode}`, code: "UNKNOWN_MODE",
    commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
    databaseOperationSucceeded: false, operationSucceeded: false }, 1);
} finally {
  await client.end().catch(() => {});
}
