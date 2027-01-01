#!/usr/bin/env node
/**
 * D-03 P2-R6-C → P2-R7-C — 정정 이력 봉투 v2 롤백 안전 가드 (무DDL 다운그레이드 도구).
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
 *           4 복원 대상 신원/상태 불일치(원자적 무변경) · 1 오류(백업 실패 등 DB 무변경)
 */
import { createRequire } from "node:module";
import { createHash } from "node:crypto";
import {
  closeSync, constants as fsConstants, fsyncSync, openSync, readFileSync, unlinkSync, writeSync, writeFileSync,
} from "node:fs";
import { dirname } from "node:path";
import { pathToFileURL } from "node:url";

const TOOL_VERSION = "r7c-2";
const BACKUP_VERSION = 2;
const TABLE = "public.dart_disclosure_extraction_corrections";

function arg(name, fallback = null) {
  const i = process.argv.indexOf(`--${name}`);
  if (i >= 0 && i + 1 < process.argv.length) return process.argv[i + 1];
  return fallback;
}
function flag(name) { return process.argv.includes(`--${name}`); }
const out = (obj, code) => { process.stdout.write(JSON.stringify(obj) + "\n"); process.exit(code); };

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

const hasEnvelopeMarker = (v) => Boolean(v) && typeof v === "object" && !Array.isArray(v)
  && Object.prototype.hasOwnProperty.call(v, "__d03CorrectionHistory");

let client;
let advisoryLocked = false;

async function readTargetIdentity() {
  let server = {};
  try {
    const r = await client.query(
      `SELECT current_database() AS database, current_schema() AS schema, current_user AS role,
              coalesce(inet_server_addr()::text,'') AS server_addr, coalesce(inet_server_port(),0) AS server_port,
              current_setting('server_version') AS server_version`);
    server = r.rows[0];
  } catch (error) {
    server = { error: String(error && error.message) };
  }
  // data_directory 는 비슈퍼유저에게 current_setting 권한 오류를 내므로 pg_settings 에서 별도로 읽는다(오류 시 null).
  let dataDirectory = null;
  try {
    const d = await client.query(`SELECT setting AS data_directory FROM pg_settings WHERE name = 'data_directory'`);
    dataDirectory = d.rows[0]?.data_directory ?? null;
  } catch { dataDirectory = null; }
  let systemIdentifier = "";
  try {
    const r = await client.query(`SELECT system_identifier::text AS sid FROM pg_control_system()`);
    systemIdentifier = r.rows[0]?.sid ?? "";
  } catch { systemIdentifier = ""; }
  const table = await client.query(
    `SELECT c.oid::text AS oid FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
      WHERE n.nspname = current_schema() AND c.relname = 'dart_disclosure_extraction_corrections'`);
  const tableOid = table.rows[0]?.oid ?? null;
  const cols = await client.query(
    `SELECT column_name, data_type, is_nullable FROM information_schema.columns
      WHERE table_schema = current_schema() AND table_name = 'dart_disclosure_extraction_corrections'
      ORDER BY ordinal_position`);
  const columns = cols.rows.map((r) => ({ name: r.column_name, type: r.data_type, nullable: r.is_nullable }));
  const requiredColumns = ["id", "disclosure_id", "receipt_no", "previous_extracted", "corrected_extracted", "reason", "created_at"];
  const columnNames = columns.map((c) => c.name);
  const schemaFingerprint = sha256Hex(canonicalJson({ table: "dart_disclosure_extraction_corrections", columns }));
  return {
    database: server.database ?? null,
    schema: server.schema ?? null,
    role: server.role ?? null,
    serverVersion: server.server_version ?? null,
    serverAddr: server.server_addr ?? "",
    serverPort: Number(server.server_port ?? 0),
    dataDirectory,
    systemIdentifier,
    table: "dart_disclosure_extraction_corrections",
    tableOid,
    columns,
    missingRequiredColumns: requiredColumns.filter((c) => !columnNames.includes(c)),
    schemaFingerprint,
  };
}

async function acquireWriteGate() {
  await client.query(`SET LOCAL lock_timeout = '${Number.isFinite(lockTimeoutMs) ? Math.trunc(lockTimeoutMs) : 5000}ms'`);
  // 가드 인스턴스 간 상호 배제(세션 단위). 실패 시 lock_timeout 으로 끊는다.
  await client.query(`SELECT pg_advisory_xact_lock(hashtext('d03_rollback_guard'), hashtext(current_database() || ':' || current_schema()))`);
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
    // 디렉터리 항목 내구성
    let dirFsync = "ok";
    try {
      const dfd = openSync(dirname(path), "r");
      try { fsyncSync(dfd); } catch (error) {
        dirFsync = `unsupported:${error?.code ?? "ERR"}`;
      } finally { closeSync(dfd); }
    } catch (error) {
      dirFsync = `open-failed:${error?.code ?? "ERR"}`;
    }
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
      bytes: bytes.length, sha256, dirFsync,
      readBackVerified: true, readBackBytes: readBackBuffer.length, readBackSha256: recomputed,
    };
  } catch (error) {
    if (fd !== null) { try { closeSync(fd); } catch {} }
    if (created) { try { unlinkSync(path); } catch {} }
    error.backupFileRemoved = created;
    throw error;
  }
}

function identifyMismatch(backupTarget, currentTarget, backupEnvironment, currentEnvironment) {
  const mismatches = [];
  if (!backupTarget || typeof backupTarget !== "object") return ["BACKUP_TARGET_IDENTITY_ABSENT"];
  if (backupTarget.database !== currentTarget.database) mismatches.push(`database:${backupTarget.database}!=${currentTarget.database}`);
  if (backupTarget.schema !== currentTarget.schema) mismatches.push(`schema:${backupTarget.schema}!=${currentTarget.schema}`);
  if (backupTarget.table !== currentTarget.table) mismatches.push(`table:${backupTarget.table}!=${currentTarget.table}`);
  if (backupTarget.schemaFingerprint !== currentTarget.schemaFingerprint) mismatches.push("schemaFingerprint");
  if (backupTarget.systemIdentifier && currentTarget.systemIdentifier
    && backupTarget.systemIdentifier !== currentTarget.systemIdentifier) mismatches.push("systemIdentifier");
  if (currentTarget.missingRequiredColumns.length > 0) mismatches.push(`missingColumns:${currentTarget.missingRequiredColumns.join("|")}`);
  if (backupEnvironment && currentEnvironment && backupEnvironment !== currentEnvironment) {
    mismatches.push(`environment:${backupEnvironment}!=${currentEnvironment}`);
  }
  return mismatches;
}

function sleep(ms) { return new Promise((resolve) => setTimeout(resolve, ms)); }

const requireFromApi = createRequire(pgModulePath || `${process.cwd()}/package.json`);
pg = requireFromApi("pg");
snap = await import(pathToFileURL(modulePath).href);
const { classifyCorrectionHistoryRowForRollback, summarizeCorrectionHistoryRollback } = snap;

client = new pg.Client({ connectionString: dsn });
await client.connect();

try {
  if (mode === "check") {
    const targetIdentity = await readTargetIdentity();
    const records = await selectAll();
    const summary = summarizeCorrectionHistoryRollback(records);
    const plans = records
      .map((r) => ({ record: r, action: classifyCorrectionHistoryRowForRollback(r) }))
      .filter((x) => x.action.kind !== "keep_legacy")
      .map((x) => ({
        id: x.record.id,
        kind: x.action.kind,
        issue: x.action.kind === "block_untrusted" ? x.action.issue : null,
      }));
    out({
      mode, toolVersion: TOOL_VERSION, targetIdentity, summary, nonLegacyRows: plans,
      rollbackAllowed: summary.rollbackSafeWithoutDowngrade,
    }, summary.rollbackSafeWithoutDowngrade ? 0 : 2);
  }

  if (mode === "downgrade") {
    if (!backupPath) out({ error: "--backup FILE required for downgrade" }, 1);
    const targetIdentity = await readTargetIdentity();
    if (targetIdentity.missingRequiredColumns.length > 0) {
      out({ mode, error: "target table missing required columns", targetIdentity }, 1);
    }
    const generatedAt = new Date().toISOString();
    let writeGate = null;
    let result = null;
    await client.query("BEGIN");
    try {
      writeGate = await acquireWriteGate();
      const records = await selectAll();
      const summary = summarizeCorrectionHistoryRollback(records);
      const plans = records.map((record) => ({ record, action: classifyCorrectionHistoryRowForRollback(record) }));
      const blocking = plans.filter((x) => x.action.kind === "block_untrusted");
      const unblockable = blocking.filter((x) => !x.action.fallbackDraft);
      if ((blocking.length > 0 && !flag("allow-untrusted")) || unblockable.length > 0) {
        await client.query("ROLLBACK");
        out({
          mode, blocked: true, summary,
          reason: unblockable.length > 0
            ? "비신뢰 봉투 중 대체 초안(submittedDraft)이 없는 행이 있어 자동 다운그레이드할 수 없습니다."
            : "비신뢰 봉투가 있어 기본 차단합니다(--allow-untrusted 로 submittedDraft 대체 강제 가능).",
          blocking: blocking.map((x) => ({ id: x.record.id, issue: x.action.issue, hasFallbackDraft: Boolean(x.action.fallbackDraft) })),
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
        out({
          mode, downgraded: 0, remainingEnvelopeRows: 0, rollbackAllowed: true, summaryBefore: summary,
          note: "다운그레이드 대상 봉투가 없습니다(레거시만 존재).", targetIdentity,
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
      const sha256 = sha256Hex(JSON.stringify(payload));
      let backupInfo;
      try {
        backupInfo = writeBackupDurable(backupPath, payload, sha256);
      } catch (error) {
        await client.query("ROLLBACK").catch(() => {});
        out({
          mode, error: String(error && error.message), code: error?.code ?? "BACKUP_FAILED",
          backupFileRemoved: Boolean(error?.backupFileRemoved), dbChanged: 0,
          targetIdentity,
        }, 1);
      }
      fault("crash-after-backup");

      // 백업 파일 재독해 결과(디스크에 있는 것)를 다시 읽어 트랜잭션 안의 실제 DB 행과 대조한다.
      const onDisk = JSON.parse(readFileSync(backupPath, "utf8"));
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

      // 9. 모든 조건 충족 시에만 COMMIT
      await client.query("COMMIT");
      advisoryLocked = false;
      const committedAt = new Date().toISOString();
      fault("crash-after-commit");

      // 10. 외부 재확인(별도 연결) + 커밋 완료 기록
      let externalRecheck = null;
      try {
        const ext = new pg.Client({ connectionString: dsn });
        await ext.connect();
        try {
          const c = await ext.query(
            `SELECT count(*)::int AS n FROM ${TABLE} WHERE corrected_extracted ? '__d03CorrectionHistory'`);
          const mismatchIds = [];
          for (const row of onDisk.rows) {
            const r = await ext.query(`SELECT corrected_extracted FROM ${TABLE} WHERE id = $1 AND receipt_no = $2`, [row.id, row.receiptNo]);
            if (r.rowCount !== 1 || !jsonEqual(r.rows[0].corrected_extracted, row.downgradedDraft)) mismatchIds.push(row.id);
          }
          externalRecheck = { envelopesAfter: c.rows[0].n, rowValueMismatchIds: mismatchIds, ok: c.rows[0].n === 0 && mismatchIds.length === 0 };
        } finally {
          await ext.end().catch(() => {});
        }
      } catch (error) {
        externalRecheck = { ok: false, error: String(error && error.message) };
      }
      let commitRecordPath = null;
      try {
        commitRecordPath = `${backupPath}.committed.json`;
        const recordText = JSON.stringify({
          toolVersion: TOOL_VERSION, workId: workId ?? null, environment: environment ?? null,
          backupPath, backupSha256: sha256, committedAt, downgradedIds: onDisk.rows.map((r) => r.id),
          target: { database: targetIdentity.database, schema: targetIdentity.schema, table: targetIdentity.table },
          externalRecheck,
        }, null, 2) + "\n";
        const fd = openSync(commitRecordPath, fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_TRUNC, 0o600);
        try { writeAll(fd, Buffer.from(recordText, "utf8")); fsyncSync(fd); } finally { closeSync(fd); }
      } catch (error) {
        commitRecordPath = `failed:${error?.code ?? "ERR"}`;
      }

      result = {
        mode, downgraded: onDisk.rows.length, backup: backupPath, backupSha256: sha256,
        backupBytes: backupInfo.bytes, readBackVerified: backupInfo.readBackVerified, dirFsync: backupInfo.dirFsync,
        summaryBefore: summary, summaryAfter, remainingEnvelopeRows: externalRecheck?.envelopesAfter ?? null,
        rollbackAllowed: Boolean(externalRecheck?.ok),
        order: ["identity", "write-gate", "select-in-tx", "backup-write+fsync+readback", "backup-vs-db-compare",
          "conditional-update", "in-tx-verify", "commit", "external-recheck"],
        writeGate, targetIdentity, committedAt, commitRecordPath, externalRecheck,
      };
    } catch (error) {
      try { await client.query("ROLLBACK"); } catch {}
      advisoryLocked = false;
      out({
        mode, error: String(error && error.message), code: error?.code ?? "DOWNGRADE_FAILED",
        dbChanged: 0, targetIdentity, writeGate,
      }, 1);
    }
    out(result, result.rollbackAllowed && result.remainingEnvelopeRows === 0 ? 0 : 1);
  }

  if (mode === "restore-backup") {
    if (!backupPath) out({ error: "--backup FILE required for restore-backup" }, 1);
    let backup;
    let backupText;
    try {
      backupText = readFileSync(backupPath, "utf8");
      backup = JSON.parse(backupText);
    } catch (error) {
      out({ mode, error: `backup read/parse failed: ${error?.message}`, code: "BACKUP_UNREADABLE" }, 1);
    }
    if (backup.version !== BACKUP_VERSION) {
      out({ mode, error: `unsupported backup version ${backup.version} (expected ${BACKUP_VERSION})`, code: "UNSUPPORTED_BACKUP_VERSION" }, 4);
    }
    const { sha256, ...payload } = backup;
    const actual = sha256Hex(JSON.stringify(payload));
    if (actual !== sha256) {
      out({ mode, error: "backup sha256 mismatch", expected: sha256, actual, code: "BACKUP_SHA_MISMATCH" }, 1);
    }
    if (!Array.isArray(backup.rows)) out({ mode, error: "backup rows missing", code: "BACKUP_ROWS_MISSING" }, 1);
    for (const row of backup.rows) {
      if (rowFingerprint({
        id: row.id, disclosureId: row.disclosureId, receiptNo: row.receiptNo, correctedExtracted: row.originalCorrectedExtracted,
      }) !== row.originalRowFingerprint) {
        out({ mode, error: `backup row fingerprint mismatch (id=${row.id})`, code: "BACKUP_ROW_FINGERPRINT_MISMATCH" }, 1);
      }
      if (draftFingerprint(row.downgradedDraft) !== row.downgradedDraftFingerprint) {
        out({ mode, error: `backup draft fingerprint mismatch (id=${row.id})`, code: "BACKUP_DRAFT_FINGERPRINT_MISMATCH" }, 1);
      }
    }
    const targetIdentity = await readTargetIdentity();
    const identityMismatches = identifyMismatch(backup.target, targetIdentity, backup.environment ?? null, environment ?? null);
    if (identityMismatches.length > 0) {
      out({
        mode, error: "backup target identity does not match this database environment",
        code: "TARGET_IDENTITY_MISMATCH", identityMismatches, backupTarget: backup.target ?? null,
        currentTarget: { database: targetIdentity.database, schema: targetIdentity.schema, table: targetIdentity.table,
          systemIdentifier: targetIdentity.systemIdentifier, schemaFingerprint: targetIdentity.schemaFingerprint },
        backupEnvironment: backup.environment ?? null, currentEnvironment: environment ?? null, dbChanged: 0,
      }, 4);
    }
    let writeGate = null;
    let result = null;
    await client.query("BEGIN");
    try {
      writeGate = await acquireWriteGate();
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
        out({
          mode, error: "restore precondition failed — nothing changed (all-or-nothing)",
          code: "RESTORE_PRECONDITION_FAILED", restored: 0, backupSha256: sha256,
          mismatches: bad.map((s) => ({ id: s.row.id, reason: s.state, ...(s.dbReceiptNo ? { dbReceiptNo: s.dbReceiptNo } : {}),
            ...(s.dbDisclosureId !== undefined ? { dbDisclosureId: s.dbDisclosureId } : {}) })),
          states: states.map((s) => ({ id: s.row.id, state: s.state })), dbChanged: 0, targetIdentity,
        }, 4);
      }
      const needs = states.filter((s) => s.state === "needs_restore");
      const already = states.filter((s) => s.state === "already_restored");
      if (needs.length === 0) {
        // 재실행 멱등: 이미 전건 복원 완료 — 어떤 행도 변경하지 않고 성공을 돌려준다(백업 파일 무변경).
        await client.query("ROLLBACK");
        out({
          mode, restored: 0, alreadyRestored: already.length, mismatches: [], backupSha256: sha256,
          idempotentNoop: true, states: states.map((s) => ({ id: s.row.id, state: s.state })),
          targetIdentity, dbChanged: 0,
        }, 0);
      }
      if (already.length > 0 && !flag("allow-resume")) {
        await client.query("ROLLBACK");
        out({
          mode, error: "partial restore state detected (some rows already restored) — pass --allow-resume to restore the remaining rows",
          code: "PARTIAL_RESTORE_STATE", restored: 0, alreadyRestored: already.length,
          mismatches: [], states: states.map((s) => ({ id: s.row.id, state: s.state })), dbChanged: 0, targetIdentity,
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
      await client.query("COMMIT");
      advisoryLocked = false;
      let externalRecheck = null;
      try {
        const ext = new pg.Client({ connectionString: dsn });
        await ext.connect();
        try {
          const mismatchIds = [];
          for (const row of backup.rows) {
            const r = await ext.query(`SELECT corrected_extracted FROM ${TABLE} WHERE id = $1 AND receipt_no = $2`, [row.id, row.receiptNo]);
            if (r.rowCount !== 1 || !jsonEqual(r.rows[0].corrected_extracted, row.originalCorrectedExtracted)) mismatchIds.push(row.id);
          }
          externalRecheck = { ok: mismatchIds.length === 0, mismatchIds };
        } finally { await ext.end().catch(() => {}); }
      } catch (error) {
        externalRecheck = { ok: false, error: String(error && error.message) };
      }
      result = {
        mode, restored, alreadyRestored: already.length, restoredIds,
        resumedFromPartial: already.length > 0, mismatches: [], backupSha256: sha256,
        atomic: true, allOrNothing: true, backupFileUntouched: true,
        writeGate, targetIdentity, externalRecheck,
      };
    } catch (error) {
      try { await client.query("ROLLBACK"); } catch {}
      advisoryLocked = false;
      out({
        mode, error: String(error && error.message), code: error?.code ?? "RESTORE_FAILED",
        restored: 0, backupSha256: sha256, dbChanged: 0, targetIdentity, writeGate,
      }, 1);
    }
    out(result, result.externalRecheck?.ok ? 0 : 1);
  }

  out({ error: `unknown mode ${mode}` }, 1);
} finally {
  await client.end().catch(() => {});
}
