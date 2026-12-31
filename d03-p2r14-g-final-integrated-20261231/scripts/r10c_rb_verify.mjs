// D-03 P2-R10-C — EXT-R9-11(환경 신원 결측·단일 스냅샷)·EXT-R9-10(COMMIT 허용목록 실서버 대조) 표적 시험 RB-56~70.
//   env: DATABASE_URL · R2B_TREE (격리 트리) · R2B_OUT_DIR · R10C_GUARD (가드 경로) · R10C_PHASE (pre|post)
//   pre  = R9-C 가드(r9c-1, sha dcbb8f84…) — 결함 재현 / post = R10-C 가드(r10c-1) — 전건 PASS 확인
//   실 PG18.7(127.0.0.1:55463). COMMIT 오류·신원 결측·동시 변경 주입은 임시 mock pg 모듈(실 pg.Client 상속)로만 수행한다.
//   R10C_ENV_IDENTITY_FAULT=all|external  (pg_control_system 조회 실패 → systemIdentifier 결측)
//   R10C_COMMIT_FAULT_CODE=<SQLSTATE>  R10C_COMMIT_FAULT_MODE=after|before  (서버 응답 필드 없는 클라이언트 예외)
//   R10C_COMMIT_TAG_MODE=1  (COMMIT 응답 명령 태그를 COMMIT 이 아닌 값으로 변조)
//   R10C_MUTATE_AFTER_COUNT_SQL / R10C_MUTATE_AFTER_SID_SQL  (외부 연결 조회 사이에 별도 연결로 동시 변경 1회)
//   R10C_SQL_LOG  (실행 SQL 문장 로그 — 외부 연결 트랜잭션 경계/스냅샷 검증)
import { createHash } from "node:crypto";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const GUARD = process.env.R10C_GUARD;
const PHASE = process.env.R10C_PHASE || "post";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const snap = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);
const { encodeCorrectionHistoryEnvelope } = snap;

const TMP = `${OUT_DIR}/rb-tmp`;
const MOCK_DIR = `${OUT_DIR}/mockpg`;
const MOCK_PKG = `${MOCK_DIR}/package.json`;
const REAL_PG = requireFromTree.resolve("pg");
const R1 = "209912310000101";
const D1 = 101;
const WHITELIST = ["23000", "23001", "23502", "23503", "23505", "23514", "23P01", "27000", "44000"];
const checks = [];
const check = (id, name, pass, detail) => checks.push({ id, name, pass: Boolean(pass), detail });

function canonicalJson(value) {
  if (value === null) return "null";
  if (Array.isArray(value)) return `[${value.map((x) => canonicalJson(x === undefined ? null : x)).join(",")}]`;
  if (typeof value === "object") {
    const keys = Object.keys(value).filter((k) => value[k] !== undefined).sort();
    return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalJson(value[k])}`).join(",")}}`;
  }
  if (typeof value === "number") return Number.isFinite(value) ? JSON.stringify(value) : "null";
  if (typeof value === "string" || typeof value === "boolean") return JSON.stringify(value);
  return "null";
}
const sha256Hex = (t) => createHash("sha256").update(t).digest("hex");

function ensureMockPg() {
  mkdirSync(`${MOCK_DIR}/node_modules/pg`, { recursive: true });
  writeFileSync(MOCK_PKG, JSON.stringify({ name: "r10c-mockpg", version: "1.0.0" }) + "\n");
  const code = [
    '"use strict";',
    `const realPg = require(${JSON.stringify(REAL_PG)});`,
    'const fs = require("fs");',
    "let mainAssigned = false;",
    "let connSeq = 0;",
    "let mutateCountFired = false;",
    "let mutateSidFired = false;",
    "function logSql(conn, connId, sql) {",
    "  const p = process.env.R10C_SQL_LOG;",
    "  if (!p) return;",
    '  try { fs.appendFileSync(p, JSON.stringify({ conn, connId, sql: sql.replace(/\\s+/g, " ").trim() }) + "\\n"); } catch {}',
    "}",
    "async function runMutation(sql) {",
    "  const c = new realPg.Client({ connectionString: process.env.DATABASE_URL });",
    "  await c.connect();",
    "  try { await c.query(sql); } finally { await c.end().catch(() => {}); }",
    "}",
    "class Client extends realPg.Client {",
    "  constructor(config) {",
    "    super(config);",
    "    connSeq += 1;",
    "    this.__connId = connSeq;",
    "    this.__r10cMain = !mainAssigned;",
    "    mainAssigned = true;",
    "  }",
    "  async query(text, params) {",
    '    const sql = typeof text === "string" ? text : (text && text.text) || "";',
    '    const norm = sql.replace(/\\s+/g, " ").trim();',
    '    logSql(this.__r10cMain ? "main" : "ext", this.__connId, norm);',
    '    const identFault = process.env.R10C_ENV_IDENTITY_FAULT || "";',
    '    if (/pg_control_system/i.test(sql) && (identFault === "all" || (!this.__r10cMain && identFault === "external"))) {',
    '      throw new Error("r10c injected pg_control_system read failure");',
    "    }",
    '    const commit = /^COMMIT\\s*;?\\s*$/i.test(norm);',
    "    const fault = process.env.R10C_COMMIT_FAULT_CODE;",
    '    const faultMode = process.env.R10C_COMMIT_FAULT_MODE || "after";',
    "    if (this.__r10cMain && commit && fault && faultMode === 'before') {",
    "      const err = new Error('r10c injected client-side COMMIT failure (before): ' + fault);",
    "      if (fault !== '__NOCODE__') err.code = fault;",
    "      throw err;",
    "    }",
    "    const res = params === undefined ? await super.query(text) : await super.query(text, params);",
    "    if (!this.__r10cMain) {",
    "      const isCount = /count\\(\\*\\)::int AS n/i.test(sql) && /__d03CorrectionHistory/i.test(sql);",
    "      if (isCount && !mutateCountFired && process.env.R10C_MUTATE_AFTER_COUNT_SQL) {",
    "        mutateCountFired = true;",
    "        await runMutation(process.env.R10C_MUTATE_AFTER_COUNT_SQL);",
    "      }",
    "      const isSid = /pg_control_system/i.test(sql) && res && Array.isArray(res.rows) && res.rows[0] && res.rows[0].sid !== undefined;",
    "      if (isSid && !mutateSidFired && process.env.R10C_MUTATE_AFTER_SID_SQL) {",
    "        mutateSidFired = true;",
    "        await runMutation(process.env.R10C_MUTATE_AFTER_SID_SQL);",
    "      }",
    "    }",
    "    if (this.__r10cMain && commit && fault && faultMode === 'after') {",
    "      const err = new Error('r10c injected client-side COMMIT failure (after): ' + fault);",
    "      if (fault !== '__NOCODE__') err.code = fault;",
    "      throw err;",
    "    }",
    "    if (this.__r10cMain && commit && process.env.R10C_COMMIT_TAG_MODE === '1') {",
    "      return { ...res, command: 'SELECT' };",
    "    }",
    "    return res;",
    "  }",
    "}",
    "module.exports = Object.assign({}, realPg, { Client });",
  ].join("\n") + "\n";
  writeFileSync(`${MOCK_DIR}/node_modules/pg/index.js`, code);
}

let client;
const q = (sql, params = []) => client.query(sql, params);

async function resetTable() {
  await q("DROP TRIGGER IF EXISTS r9c_commit_guard ON dart_disclosure_extraction_corrections");
  await q("DROP FUNCTION IF EXISTS r9c_commit_guard_fn()");
  await q("DROP TRIGGER IF EXISTS r10c_guard_trg ON dart_disclosure_extraction_corrections");
  await q("DROP FUNCTION IF EXISTS r10c_guard_fn()");
  await q("DROP TRIGGER IF EXISTS r10c_probe_trg ON dart_disclosure_extraction_corrections");
  await q("DROP FUNCTION IF EXISTS r10c_probe_fn()");
  await q("ALTER TABLE dart_disclosure_extraction_corrections DROP CONSTRAINT IF EXISTS r10c_fk_guard");
  await q("ALTER TABLE dart_disclosure_extraction_corrections DROP CONSTRAINT IF EXISTS r10c_uq_guard");
  await q("ALTER TABLE dart_disclosure_extraction_corrections DROP CONSTRAINT IF EXISTS r10c_ex_guard");
  await q("ALTER TABLE dart_disclosure_extraction_corrections DROP COLUMN IF EXISTS fk_probe");
  await q("ALTER TABLE dart_disclosure_extraction_corrections DROP COLUMN IF EXISTS r10c_range");
  await q("DROP TABLE IF EXISTS public.r10c_ssi_probe");
  await q("DELETE FROM dart_disclosure_extraction_corrections");
  await q("ALTER SEQUENCE dart_disclosure_extraction_corrections_id_seq RESTART WITH 1");
  await q(`INSERT INTO dart_disclosures (id, receipt_no, report_date, title, category, corp_name, extracted, summary, dart_url, status)
           VALUES ($1, $2, '2099-12-31', 'R10C 검증 공시', '유상증자', 'R10C 검증 법인', '{}'::jsonb, 'summary', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $2, 'skipped')
           ON CONFLICT (id) DO NOTHING`, [D1, R1]);
}
async function insertRow({ disclosureId = D1, receiptNo = R1, prev, corr, reason = "R10C 반례 이력", createdAt = "2099-12-31T09:00:00+09:00" }) {
  const res = await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     VALUES ($1, $2, $3::jsonb, $4::jsonb, $5, $6::timestamptz) RETURNING id`,
    [disclosureId, receiptNo, JSON.stringify(prev), JSON.stringify(corr), reason, createdAt]);
  return res.rows[0].id;
}
async function snapshot() {
  const res = await q("SELECT id, disclosure_id, receipt_no, corrected_extracted FROM dart_disclosure_extraction_corrections ORDER BY id ASC");
  return res.rows.map((r) => ({ id: r.id, disclosureId: r.disclosure_id, receiptNo: r.receipt_no, fp: sha256Hex(canonicalJson(r.corrected_extracted)) }));
}
async function envelopeCount() {
  const res = await q("SELECT count(*)::int AS n FROM dart_disclosure_extraction_corrections WHERE corrected_extracted ? '__d03CorrectionHistory'");
  return res.rows[0].n;
}

const draft = (note, extra = {}) => ({ fundingAmount: 10_000_000_000, legacyNote: note, ...extra });
const stored = (note) => ({ fundingAmount: 10_000_000_000, legacyNote: note, lowestAdjustmentPrice: 9_000 });
const editEnv = (note, overrides = {}) => encodeCorrectionHistoryEnvelope({
  submittedDraft: draft(`${note} 초안`), afterStored: stored(`${note} 직후`),
  source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null, ...overrides,
});
const restoreEnv = (note, restoreOf, overrides = {}) => encodeCorrectionHistoryEnvelope({
  submittedDraft: stored(`${note} 초안`), afterStored: stored(`${note} 복원직후`),
  source: "disclosure", operation: "RESTORE", restoreOfCorrectionId: restoreOf, ...overrides,
});

/** 표준 상태: 1=legacy 평문 · 2=direct EDIT 봉투 · 3=direct RESTORE 봉투(restoreOf=2) */
async function seedStandard() {
  await resetTable();
  const id1 = await insertRow({ prev: { note: "S0" }, corr: { fundingAmount: 1, legacyNote: "legacy 평문" }, createdAt: "2099-12-31T09:00:01+09:00" });
  const id2 = await insertRow({ prev: { note: "S0" }, corr: editEnv("RB2"), createdAt: "2099-12-31T09:00:02+09:00" });
  const id3 = await insertRow({ prev: { note: "S1" }, corr: restoreEnv("RB3", id2), createdAt: "2099-12-31T09:00:03+09:00" });
  return { id1, id2, id3 };
}
async function seedCustom(editOverrides = {}, restoreOverrides = {}) {
  await resetTable();
  const id1 = await insertRow({ prev: { note: "S0" }, corr: { fundingAmount: 1, legacyNote: "legacy 평문" }, createdAt: "2099-12-31T09:00:01+09:00" });
  const id2 = await insertRow({ prev: { note: "S0" }, corr: editEnv("RB2", editOverrides), createdAt: "2099-12-31T09:00:02+09:00" });
  const id3 = await insertRow({ prev: { note: "S1" }, corr: restoreEnv("RB3", id2, restoreOverrides), createdAt: "2099-12-31T09:00:03+09:00" });
  return { id1, id2, id3 };
}

function guardBaseArgs(pgModule) {
  return ["--dsn", process.env.DATABASE_URL,
    "--module", `${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`,
    "--pg-module", pgModule || `${TREE}/artifacts/api-server/package.json`];
}
function runGuard(args, extraEnv = {}, opts = {}) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(opts.pgModule), ...args], {
      env: { ...process.env, ...extraEnv }, stdio: ["ignore", "pipe", "pipe"],
    });
    let outText = "", err = "";
    child.stdout.on("data", (d) => { outText += d.toString(); });
    child.stderr.on("data", (d) => { err += d.toString(); });
    const timer = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} }, opts.timeoutMs || 40000);
    child.on("exit", (code, signal) => {
      clearTimeout(timer);
      let json = null;
      try { json = JSON.parse((outText.trim().split("\n").filter(Boolean).pop()) || "null"); } catch {}
      resolve({ code, signal, json, stdout: outText, stderr: err });
    });
  });
}
const bfile = (name) => `${TMP}/${name}`;
function freshTmp() { rmSync(TMP, { recursive: true, force: true }); mkdirSync(TMP, { recursive: true }); }

function sqlLogEntries(path) {
  if (!existsSync(path)) return [];
  return readFileSync(path, "utf8").split("\n").filter(Boolean).map((l) => JSON.parse(l));
}
function analyzeExtTransaction(entries) {
  const ext = entries.filter((e) => e.conn === "ext");
  const groups = new Map();
  for (const e of ext) { if (!groups.has(e.connId)) groups.set(e.connId, []); groups.get(e.connId).push(e.sql); }
  let tx = null;
  for (const [connId, sqls] of groups) {
    if (!/^BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY\b/i.test(sqls[0] || "")) continue;
    const rollbackIdx = sqls.findIndex((s, i) => i > 0 && /^ROLLBACK\b/i.test(s));
    const insideEnd = rollbackIdx === -1 ? sqls.length : rollbackIdx;
    tx = {
      connId, statements: sqls.length, begin: sqls[0], settingsSelect: sqls[1] ?? null,
      rollbackLast: rollbackIdx === sqls.length - 1, rollbackIndex: rollbackIdx,
      commitPresent: sqls.some((s) => /^COMMIT\b/i.test(s)),
      allReadsInsideTx: sqls.slice(1, insideEnd).every((s) => /^SELECT\b/i.test(s)),
      selectCount: sqls.slice(1, insideEnd).filter((s) => /^SELECT\b/i.test(s)).length,
      statements: sqls,
    };
  }
  return { extConnections: groups.size, extStatements: ext.length, tx };
}
const snapshotEvidenceOk = (snapObj) => Boolean(snapObj) && snapObj.isolationLevel === "REPEATABLE READ"
  && snapObj.readOnly === true && snapObj.singleTransaction === true
  && snapObj.serverIsolation === "repeatable read" && snapObj.serverReadOnly === true;
const txEvidenceOk = (analysis) => Boolean(analysis?.tx) && analysis.tx.rollbackLast === true
  && analysis.tx.commitPresent === false && analysis.tx.allReadsInsideTx === true && analysis.tx.selectCount >= 5;

/** 실제 서버 거부 응답 판정 공통 검사 */
function serverRejectPass(r, code, expectConstraint = null) {
  const j = r.json || {};
  if (PHASE === "pre") {
    return r.code === 1 && j.commitOutcome === "ROLLED_BACK" && j.databaseChanged === false && j.dbChanged === 0
      && j.reconciliationRequired === false && j.rollbackAllowed === false && j.commitErrorCode === code;
  }
  return r.code === 1 && j.commitOutcome === "ROLLED_BACK" && j.databaseChanged === false && j.dbChanged === 0
    && j.reconciliationRequired === false && j.rollbackAllowed === false && j.commitErrorCode === code
    && j.commitErrorEvidence?.serverResponse === true && j.commitErrorEvidence?.severity === "ERROR"
    && typeof j.commitErrorEvidence?.routine === "string" && j.commitErrorEvidence.routine.length > 0
    && typeof j.commitErrorEvidence?.code === "string" && j.commitErrorEvidence.code === code
    && (expectConstraint ? j.commitErrorEvidence?.constraint === expectConstraint : true)
    && j.atomicity?.database?.commitOutcome === "ROLLED_BACK";
}

async function main() {
  freshTmp();
  ensureMockPg();
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();

  /* ── RB-56: EXT-R9-11(a) 환경 신원 양쪽 결측 → ENV_IDENTITY_UNPROVEN fail-closed (락 전후 비교) ── */
  {
    const ids = await seedStandard();
    const before = await snapshot();
    const backup = bfile("rb-56.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup],
      { R10C_ENV_IDENTITY_FAULT: "all" }, { pgModule: MOCK_PKG });
    const after = await snapshot();
    const envelopes = await envelopeCount();
    const j = r.json || {};
    const postPass = r.code === 4 && j.code === "ENV_IDENTITY_UNPROVEN" && j.commitOutcome === "NOT_STARTED"
      && j.databaseChanged === false && j.dbChanged === 0 && j.rollbackAllowed === false
      && j.identityComparison?.verdict === "ENV_IDENTITY_UNPROVEN"
      && Array.isArray(j.identityUnproven) && j.identityUnproven.includes("systemIdentifier")
      && j.identityComparison?.attributes?.systemIdentifier === "UNVERIFIED"
      && JSON.stringify(before) === JSON.stringify(after) && envelopes === 2 && !existsSync(backup);
    const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.databaseChanged === true && j.dbChanged === 2
      && j.rollbackAllowed === true && envelopes === 0;
    check("RB-56",
      "환경 신원 양쪽 결측(systemIdentifier 조회 실패) → ENV_IDENTITY_UNPROVEN rc 4 · DB 무변경 · 결측을 일치로 승격 금지",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, errCode: j.code ?? null, commitOutcome: j.commitOutcome ?? null,
        dbChanged: j.dbChanged ?? null, identityComparison: j.identityComparison ?? null,
        targetSid: j.targetIdentity?.systemIdentifier ?? null, lockedSid: j.lockedIdentity?.systemIdentifier ?? null,
        readErrors: j.targetIdentity?.readErrors ?? null, envelopes, ids,
        note: PHASE === "pre" ? "교정 전 r9c-1 은 양쪽 \"\" 를 일치로 보아 COMMITTED(databaseChanged=true) 보고" : null });
    await resetTable();
  }

  /* ── RB-57: EXT-R9-11(a) 외부 재확인 연결만 신원 결측 → ENV_IDENTITY_UNPROVEN 분류(fail-closed) ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-57.json");
    const sqlLog = bfile("rb-57.sql.jsonl");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup],
      { R10C_ENV_IDENTITY_FAULT: "external", R10C_SQL_LOG: sqlLog }, { pgModule: MOCK_PKG });
    const envelopes = await envelopeCount();
    const j = r.json || {};
    const ext = j.externalRecheck || {};
    const analysis = analyzeExtTransaction(sqlLogEntries(sqlLog));
    const postPass = r.code === 5 && j.commitOutcome === "COMMITTED_RECHECK_FAILED" && j.databaseChanged === true
      && j.dbChanged === 2 && j.rollbackAllowed === false && j.legacyCompatibilityVerified === false
      && j.legacyCompatible === false && j.legacyCodeStartAllowed === false && j.reconciliationRequired === true
      && ext.ok === false && ext.identityStatus?.verdict === "ENV_IDENTITY_UNPROVEN"
      && ext.identityStatus?.code === "ENV_IDENTITY_UNPROVEN"
      && Array.isArray(ext.identityStatus?.unproven) && ext.identityStatus.unproven.includes("systemIdentifier")
      && snapshotEvidenceOk(ext.snapshot) && txEvidenceOk(analysis) && envelopes === 0;
    const prePass = r.code === 5 && j.commitOutcome === "COMMITTED_RECHECK_FAILED"
      && ext.identityStatus?.verdict === "MISMATCH" && ext.snapshot === undefined;
    check("RB-57",
      "외부 재확인 연결 신원 결측 → identityStatus.verdict=ENV_IDENTITY_UNPROVEN · COMMITTED_RECHECK_FAILED rc 5 · rollbackAllowed=false",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, identityStatus: ext.identityStatus ?? null,
        recheckOk: ext.ok ?? null, snapshot: ext.snapshot ?? null, tx: analysis.tx ? {
          begin: analysis.tx.begin, rollbackLast: analysis.tx.rollbackLast, commitPresent: analysis.tx.commitPresent,
          selectCount: analysis.tx.selectCount } : null, envelopes, ids });
  }

  /* ── RB-58: EXT-R9-11(b) 외부 재확인(downgrade) 단일 REPEATABLE READ 스냅샷 ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-58.json");
    const sqlLog = bfile("rb-58.sql.jsonl");
    const mutateSql = `UPDATE dart_disclosure_extraction_corrections SET corrected_extracted = '${JSON.stringify(editEnv("RB2")).replace(/'/g, "''")}'::jsonb WHERE id = ${ids.id2}`;
    const r = await runGuard(["--mode", "downgrade", "--backup", backup],
      { R10C_MUTATE_AFTER_COUNT_SQL: mutateSql, R10C_SQL_LOG: sqlLog }, { pgModule: MOCK_PKG });
    const row2 = await q("SELECT corrected_extracted FROM dart_disclosure_extraction_corrections WHERE id = $1", [ids.id2]);
    const mutatedApplied = Boolean(row2.rows[0]?.corrected_extracted?.__d03CorrectionHistory === 2);
    const j = r.json || {};
    const ext = j.externalRecheck || {};
    const analysis = analyzeExtTransaction(sqlLogEntries(sqlLog));
    const postPass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.rollbackAllowed === true
      && ext.ok === true && ext.envelopesAfter === 0 && ext.rowValueMismatchIds?.length === 0
      && snapshotEvidenceOk(ext.snapshot) && txEvidenceOk(analysis) && mutatedApplied;
    const prePass = r.code === 5 && j.commitOutcome === "COMMITTED_RECHECK_FAILED" && ext.ok === false
      && Array.isArray(ext.rowValueMismatchIds) && ext.rowValueMismatchIds.includes(ids.id2)
      && ext.snapshot === undefined && mutatedApplied;
    check("RB-58",
      "외부 재확인(downgrade) 단일 REPEATABLE READ READ ONLY 스냅샷 — 봉투 수 조회 뒤 동시 변경이 행 조회 판정을 오염시키지 않음",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, recheckOk: ext.ok ?? null,
        envelopesAfter: ext.envelopesAfter ?? null, rowValueMismatchIds: ext.rowValueMismatchIds ?? null,
        snapshot: ext.snapshot ?? null, mutatedApplied,
        tx: analysis.tx ? { begin: analysis.tx.begin, rollbackLast: analysis.tx.rollbackLast, commitPresent: analysis.tx.commitPresent,
          allReadsInsideTx: analysis.tx.allReadsInsideTx, selectCount: analysis.tx.selectCount } : null, ids,
        note: PHASE === "pre" ? "교정 전 r9c-1 은 봉투 수(0)와 행 조회(변경 반영)가 다른 시점 결과를 결합" : null });
  }

  /* ── RB-59: EXT-R9-11(b) 외부 재확인(restore) 단일 REPEATABLE READ 스냅샷 ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-59.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const parsed = JSON.parse(readFileSync(backup, "utf8"));
    const row2 = parsed.rows.find((x) => x.id === ids.id2);
    const sqlLog = bfile("rb-59.sql.jsonl");
    const mutateSql = `UPDATE dart_disclosure_extraction_corrections SET corrected_extracted = '${JSON.stringify(row2.downgradedDraft).replace(/'/g, "''")}'::jsonb WHERE id = ${ids.id2}`;
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup],
      { R10C_MUTATE_AFTER_COUNT_SQL: mutateSql, R10C_SQL_LOG: sqlLog }, { pgModule: MOCK_PKG });
    const row2After = await q("SELECT corrected_extracted FROM dart_disclosure_extraction_corrections WHERE id = $1", [ids.id2]);
    const mutatedApplied = Boolean(row2After.rows[0] && !row2After.rows[0].corrected_extracted?.__d03CorrectionHistory);
    const j = r.json || {};
    const ext = j.externalRecheck || {};
    const analysis = analyzeExtTransaction(sqlLogEntries(sqlLog));
    const postPass = d.code === 0 && r.code === 0 && j.commitOutcome === "COMMITTED" && ext.ok === true
      && ext.mismatchIds?.length === 0 && snapshotEvidenceOk(ext.snapshot) && txEvidenceOk(analysis) && mutatedApplied;
    const prePass = d.code === 0 && r.code === 5 && j.commitOutcome === "COMMITTED_RECHECK_FAILED" && ext.ok === false
      && Array.isArray(ext.mismatchIds) && ext.mismatchIds.includes(ids.id2) && ext.snapshot === undefined && mutatedApplied;
    check("RB-59",
      "외부 재확인(restore) 단일 REPEATABLE READ READ ONLY 스냅샷 — 봉투 수 조회 뒤 동시 변경을 같은 스냅샷으로 판정",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, downgradeCode: d.code, code: r.code, commitOutcome: j.commitOutcome ?? null, recheckOk: ext.ok ?? null,
        mismatchIds: ext.mismatchIds ?? null, snapshot: ext.snapshot ?? null, mutatedApplied,
        tx: analysis.tx ? { begin: analysis.tx.begin, rollbackLast: analysis.tx.rollbackLast, commitPresent: analysis.tx.commitPresent,
          allReadsInsideTx: analysis.tx.allReadsInsideTx, selectCount: analysis.tx.selectCount } : null, ids });
    await resetTable();
  }

  /* ── RB-60: EXT-R9-11(b) COMMIT 불명확 재대조(downgrade) 단일 REPEATABLE READ 스냅샷 ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-60.json");
    const sqlLog = bfile("rb-60.sql.jsonl");
    const mutateSql = `UPDATE dart_disclosure_extraction_corrections SET corrected_extracted = '${JSON.stringify(editEnv("RB2")).replace(/'/g, "''")}'::jsonb WHERE id = ${ids.id2}`;
    const r = await runGuard(["--mode", "downgrade", "--backup", backup],
      { R10C_COMMIT_FAULT_CODE: "ECONNRESET", R10C_COMMIT_FAULT_MODE: "after",
        R10C_MUTATE_AFTER_SID_SQL: mutateSql, R10C_SQL_LOG: sqlLog }, { pgModule: MOCK_PKG });
    const row2 = await q("SELECT corrected_extracted FROM dart_disclosure_extraction_corrections WHERE id = $1", [ids.id2]);
    const mutatedApplied = Boolean(row2.rows[0]?.corrected_extracted?.__d03CorrectionHistory === 2);
    const j = r.json || {};
    const recon = j.reconciliation || {};
    const analysis = analyzeExtTransaction(sqlLogEntries(sqlLog));
    const postPass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null
      && recon.apparentState === "COMMITTED" && recon.envelopesAfter === 0
      && Array.isArray(recon.rowStates) && recon.rowStates.every((s) => s.state === "downgraded")
      && recon.identityStatus?.verdict === "MATCH"
      && snapshotEvidenceOk(recon.snapshot) && txEvidenceOk(analysis) && mutatedApplied;
    const prePass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
      && recon.apparentState === "MIXED_OR_UNEXPECTED" && recon.snapshot === undefined
      && Array.isArray(recon.rowStates) && recon.rowStates.some((s) => s.state === "original") && mutatedApplied;
    check("RB-60",
      "COMMIT 불명확 재대조(downgrade) 단일 REPEATABLE READ 스냅샷 — 신원 조회 뒤 동시 변경을 결합하지 않고 COMMITTED 판정",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, apparentState: recon.apparentState ?? null,
        rowStates: recon.rowStates ?? null, snapshot: recon.snapshot ?? null, mutatedApplied,
        tx: analysis.tx ? { begin: analysis.tx.begin, rollbackLast: analysis.tx.rollbackLast, commitPresent: analysis.tx.commitPresent,
          allReadsInsideTx: analysis.tx.allReadsInsideTx, selectCount: analysis.tx.selectCount } : null, ids,
        note: PHASE === "pre" ? "교정 전 r9c-1 은 신원 조회 시점 뒤의 동시 변경을 뒤 행 조회에서 보아 MIXED_OR_UNEXPECTED" : null });
  }

  /* ── RB-61: EXT-R9-11(b) COMMIT 불명확 재대조(restore) 단일 REPEATABLE READ 스냅샷 ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-61.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const parsed = JSON.parse(readFileSync(backup, "utf8"));
    const row2 = parsed.rows.find((x) => x.id === ids.id2);
    const sqlLog = bfile("rb-61.sql.jsonl");
    const mutateSql = `UPDATE dart_disclosure_extraction_corrections SET corrected_extracted = '${JSON.stringify(row2.downgradedDraft).replace(/'/g, "''")}'::jsonb WHERE id = ${ids.id2}`;
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup],
      { R10C_COMMIT_FAULT_CODE: "ECONNRESET", R10C_COMMIT_FAULT_MODE: "after",
        R10C_MUTATE_AFTER_SID_SQL: mutateSql, R10C_SQL_LOG: sqlLog }, { pgModule: MOCK_PKG });
    const row2After = await q("SELECT corrected_extracted FROM dart_disclosure_extraction_corrections WHERE id = $1", [ids.id2]);
    const mutatedApplied = Boolean(row2After.rows[0] && !row2After.rows[0].corrected_extracted?.__d03CorrectionHistory);
    const j = r.json || {};
    const recon = j.reconciliation || {};
    const analysis = analyzeExtTransaction(sqlLogEntries(sqlLog));
    const postPass = d.code === 0 && r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.restored === null
      && recon.apparentState === "COMMITTED" && recon.envelopesAfter === 2
      && Array.isArray(recon.rowStates) && recon.rowStates.every((s) => s.state === "restored")
      && recon.identityStatus?.verdict === "MATCH"
      && snapshotEvidenceOk(recon.snapshot) && txEvidenceOk(analysis) && mutatedApplied;
    const prePass = d.code === 0 && r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
      && recon.apparentState === "MIXED_OR_UNEXPECTED" && recon.snapshot === undefined
      && Array.isArray(recon.rowStates) && recon.rowStates.some((s) => s.state === "still_downgraded") && mutatedApplied;
    check("RB-61",
      "COMMIT 불명확 재대조(restore) 단일 REPEATABLE READ 스냅샷 — 신원 조회 뒤 동시 변경을 결합하지 않고 COMMITTED 판정",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, downgradeCode: d.code, code: r.code, restored: j.restored ?? null,
        apparentState: recon.apparentState ?? null, rowStates: recon.rowStates ?? null, snapshot: recon.snapshot ?? null,
        mutatedApplied, ids });
    await resetTable();
  }

  /* ── RB-62: RC-01 실제 지연 외래키 위반(23503) COMMIT 거부 → ROLLED_BACK ── */
  {
    const ids = await seedCustom({ submittedDraft: draft("RB62 초안", { fkProbe: 999999 }) });
    await q("ALTER TABLE dart_disclosure_extraction_corrections ADD COLUMN fk_probe integer");
    await q(`CREATE OR REPLACE FUNCTION r10c_probe_fn() RETURNS trigger LANGUAGE plpgsql AS $$
             BEGIN
               IF NEW.corrected_extracted ? '__d03CorrectionHistory' THEN NEW.fk_probe := NULL;
               ELSE NEW.fk_probe := (NEW.corrected_extracted->>'fkProbe')::integer; END IF;
               RETURN NEW;
             END $$`);
    await q("CREATE TRIGGER r10c_probe_trg BEFORE UPDATE ON dart_disclosure_extraction_corrections FOR EACH ROW EXECUTE FUNCTION r10c_probe_fn()");
    await q("ALTER TABLE dart_disclosure_extraction_corrections ADD CONSTRAINT r10c_fk_guard FOREIGN KEY (fk_probe) REFERENCES dart_disclosures(id) DEFERRABLE INITIALLY DEFERRED");
    const before = await snapshot();
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-62.json")]);
    const after = await snapshot();
    const j = r.json || {};
    check("RB-62",
      "RC-01 실제 지연 외래키 위반(23503) COMMIT 서버 거부 → ROLLED_BACK rc 1 · serverResponse 증거 · DB 원본 유지",
      serverRejectPass(r, "23503", "r10c_fk_guard")
        && JSON.stringify(before) === JSON.stringify(after) && (await envelopeCount()) === 2,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, commitErrorCode: j.commitErrorCode ?? null,
        evidence: j.commitErrorEvidence ?? null, error: String(j.error ?? "").slice(0, 200), ids });
    await resetTable();
  }

  /* ── RB-63: RC-02 실제 지연 유일성 위반(23505) COMMIT 거부 → ROLLED_BACK ── */
  {
    const sameDraft = draft("RB63 동일 초안", { sharedMarker: "same" });
    const ids = await seedCustom({ submittedDraft: sameDraft }, { submittedDraft: sameDraft });
    await q("ALTER TABLE dart_disclosure_extraction_corrections ADD CONSTRAINT r10c_uq_guard UNIQUE (corrected_extracted) DEFERRABLE INITIALLY DEFERRED");
    const before = await snapshot();
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-63.json")]);
    const after = await snapshot();
    const j = r.json || {};
    check("RB-63",
      "RC-02 실제 지연 유일성 위반(23505) COMMIT 서버 거부 → ROLLED_BACK rc 1 · serverResponse 증거 · DB 원본 유지",
      serverRejectPass(r, "23505", "r10c_uq_guard")
        && JSON.stringify(before) === JSON.stringify(after) && (await envelopeCount()) === 2,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, commitErrorCode: j.commitErrorCode ?? null,
        evidence: j.commitErrorEvidence ?? null, error: String(j.error ?? "").slice(0, 200), ids });
    await resetTable();
  }

  /* ── RB-64: 실제 지연 배제 제약 위반(23P01) COMMIT 거부 → ROLLED_BACK ── */
  {
    const ids = await seedStandard();
    await q("ALTER TABLE dart_disclosure_extraction_corrections ADD COLUMN r10c_range int4range");
    await q(`CREATE OR REPLACE FUNCTION r10c_probe_fn() RETURNS trigger LANGUAGE plpgsql AS $$
             BEGIN
               IF NEW.corrected_extracted ? '__d03CorrectionHistory' THEN NEW.r10c_range := NULL;
               ELSE NEW.r10c_range := int4range(1, 2); END IF;
               RETURN NEW;
             END $$`);
    await q("CREATE TRIGGER r10c_probe_trg BEFORE UPDATE ON dart_disclosure_extraction_corrections FOR EACH ROW EXECUTE FUNCTION r10c_probe_fn()");
    await q("ALTER TABLE dart_disclosure_extraction_corrections ADD CONSTRAINT r10c_ex_guard EXCLUDE USING gist (r10c_range WITH &&) DEFERRABLE INITIALLY DEFERRED");
    const before = await snapshot();
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-64.json")]);
    const after = await snapshot();
    const j = r.json || {};
    check("RB-64",
      "실제 지연 배제 제약 위반(23P01) COMMIT 서버 거부 → ROLLED_BACK rc 1 · serverResponse 증거 · DB 원본 유지",
      serverRejectPass(r, "23P01", "r10c_ex_guard")
        && JSON.stringify(before) === JSON.stringify(after) && (await envelopeCount()) === 2,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, commitErrorCode: j.commitErrorCode ?? null,
        evidence: j.commitErrorEvidence ?? null, error: String(j.error ?? "").slice(0, 200), ids });
    await resetTable();
  }

  /* ── RB-65: 지연 제약 트리거 27000(triggered_data_change_violation) COMMIT 거부 → ROLLED_BACK ── */
  {
    const ids = await seedStandard();
    await q(`CREATE OR REPLACE FUNCTION r10c_guard_fn() RETURNS trigger LANGUAGE plpgsql AS $$
             BEGIN
               IF NEW.corrected_extracted ? '__d03CorrectionHistory' = false THEN
                 RAISE EXCEPTION 'r10c commit guard: downgraded row rejected at COMMIT (27000)' USING ERRCODE = '27000';
               END IF;
               RETURN NULL;
             END $$`);
    await q("CREATE CONSTRAINT TRIGGER r10c_guard_trg AFTER UPDATE ON dart_disclosure_extraction_corrections DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION r10c_guard_fn()");
    const before = await snapshot();
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-65.json")]);
    const after = await snapshot();
    const j = r.json || {};
    check("RB-65",
      "지연 제약 트리거 27000 COMMIT 서버 거부 → ROLLED_BACK rc 1 · serverResponse 증거 · DB 원본 유지",
      serverRejectPass(r, "27000")
        && JSON.stringify(before) === JSON.stringify(after) && (await envelopeCount()) === 2,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, commitErrorCode: j.commitErrorCode ?? null,
        evidence: j.commitErrorEvidence ?? null, error: String(j.error ?? "").slice(0, 200), ids });
    await resetTable();
  }

  /* ── RB-66: 허용목록 나머지 SQLSTATE(23514·44000·23502·23000·23001) 서버 ErrorResponse 일관 판정 ── */
  {
    const codes = ["23514", "44000", "23502", "23000", "23001"];
    const results = [];
    for (const code of codes) {
      const ids = await seedStandard();
      await q(`CREATE OR REPLACE FUNCTION r10c_guard_fn() RETURNS trigger LANGUAGE plpgsql AS $$
               BEGIN
                 IF NEW.corrected_extracted ? '__d03CorrectionHistory' = false THEN
                   RAISE EXCEPTION 'r10c commit guard: deferred trigger rejection %', '${code}' USING ERRCODE = '${code}';
                 END IF;
                 RETURN NULL;
               END $$`);
      await q("CREATE CONSTRAINT TRIGGER r10c_guard_trg AFTER UPDATE ON dart_disclosure_extraction_corrections DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION r10c_guard_fn()");
      const before = await snapshot();
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile(`rb-66-${code}.json`)]);
      const after = await snapshot();
      const j = r.json || {};
      const pass = serverRejectPass(r, code) && JSON.stringify(before) === JSON.stringify(after) && (await envelopeCount()) === 2;
      results.push({ code, pass, rc: r.code, commitOutcome: j.commitOutcome ?? null, commitErrorCode: j.commitErrorCode ?? null,
        evidence: j.commitErrorEvidence ?? null, dbUnchanged: JSON.stringify(before) === JSON.stringify(after) });
      await resetTable();
    }
    check("RB-66",
      "허용목록 SQLSTATE 23514·44000·23502·23000·23001 서버 ErrorResponse(deferred trigger) → 전건 ROLLED_BACK · serverResponse 증거",
      results.every((x) => x.pass), { phase: PHASE, results });
  }

  /* ── RB-67: RC-03 드라이버/클라이언트 수준 예외(서버 응답 미입증, 허용목록 코드 23514) → 결과 미확정 ── */
  {
    const results = {};
    // (a) 서버 COMMIT 은 실제 수행됐으나 클라이언트 예외가 뒤에 발생한 경우
    {
      const ids = await seedStandard();
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-67-after.json")],
        { R10C_COMMIT_FAULT_CODE: "23514", R10C_COMMIT_FAULT_MODE: "after" }, { pgModule: MOCK_PKG });
      const j = r.json || {};
      const envelopes = await envelopeCount();
      const postPass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null
        && j.dbChanged === null && j.reconciliationRequired === true && j.rollbackAllowed === false
        && j.commitErrorCode === "23514" && j.commitErrorEvidence?.serverResponse === false
        && j.reconciliation?.apparentState === "COMMITTED" && j.reconciliation?.identityStatus?.verdict === "MATCH"
        && envelopes === 0;
      const prePass = r.code === 1 && j.commitOutcome === "ROLLED_BACK" && j.databaseChanged === false
        && j.dbChanged === 0 && envelopes === 0;
      results.after = { pass: PHASE === "post" ? postPass : prePass, rc: r.code, commitOutcome: j.commitOutcome ?? null,
        databaseChanged: j.databaseChanged ?? null, dbChanged: j.dbChanged ?? null,
        commitErrorCode: j.commitErrorCode ?? null, evidence: j.commitErrorEvidence ?? null,
        recon: j.reconciliation?.apparentState ?? null, envelopes, ids };
    }
    // (b) 서버로 COMMIT 을 보내기 전 클라이언트 예외 — 서버 tx 는 원복 상태
    {
      const ids = await seedStandard();
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-67-before.json")],
        { R10C_COMMIT_FAULT_CODE: "23514", R10C_COMMIT_FAULT_MODE: "before" }, { pgModule: MOCK_PKG });
      const j = r.json || {};
      const envelopes = await envelopeCount();
      const postPass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null
        && j.dbChanged === null && j.reconciliationRequired === true && j.rollbackAllowed === false
        && j.commitErrorCode === "23514" && j.commitErrorEvidence?.serverResponse === false
        && j.reconciliation?.apparentState === "ROLLED_BACK" && j.reconciliation?.identityStatus?.verdict === "MATCH"
        && envelopes === 2;
      const prePass = r.code === 1 && j.commitOutcome === "ROLLED_BACK" && j.databaseChanged === false
        && j.dbChanged === 0 && envelopes === 2;
      results.before = { pass: PHASE === "post" ? postPass : prePass, rc: r.code, commitOutcome: j.commitOutcome ?? null,
        databaseChanged: j.databaseChanged ?? null, dbChanged: j.dbChanged ?? null,
        commitErrorCode: j.commitErrorCode ?? null, evidence: j.commitErrorEvidence ?? null,
        recon: j.reconciliation?.apparentState ?? null, envelopes, ids };
    }
    check("RB-67",
      "RC-03 클라이언트 예외(서버 ErrorResponse 미입증, 코드 23514) → COMMIT_OUTCOME_UNKNOWN rc 5 · ROLLED_BACK 단정 금지 · 재대조로 실제 상태 분리",
      results.after.pass && results.before.pass, { phase: PHASE, results });
  }

  /* ── RB-68: RC-06 COMMIT 응답 명령 태그 불일치 → 성공 확정 금지(UNKNOWN) ── */
  {
    const results = {};
    {
      const ids = await seedStandard();
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-68-dg.json")],
        { R10C_COMMIT_TAG_MODE: "1" }, { pgModule: MOCK_PKG });
      const j = r.json || {};
      const envelopes = await envelopeCount();
      const postPass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null
        && j.dbChanged === null && j.reconciliationRequired === true && j.rollbackAllowed === false
        && j.commitErrorCode === "COMMIT_TAG_MISMATCH" && j.commitResponseReceived === false
        && j.reconciliation?.apparentState === "COMMITTED" && envelopes === 0;
      const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.rollbackAllowed === true && envelopes === 0;
      results.downgrade = { pass: PHASE === "post" ? postPass : prePass, rc: r.code, commitOutcome: j.commitOutcome ?? null,
        commitErrorCode: j.commitErrorCode ?? null, recon: j.reconciliation?.apparentState ?? null, envelopes, ids };
    }
    {
      const ids = await seedStandard();
      const backup = bfile("rb-68-rs.json");
      const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
      const r = await runGuard(["--mode", "restore-backup", "--backup", backup],
        { R10C_COMMIT_TAG_MODE: "1" }, { pgModule: MOCK_PKG });
      const j = r.json || {};
      const envelopes = await envelopeCount();
      const postPass = d.code === 0 && r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
        && j.restored === null && j.databaseChanged === null && j.dbChanged === null
        && j.reconciliationRequired === true && j.rollbackAllowed === false
        && j.commitErrorCode === "COMMIT_TAG_MISMATCH" && j.reconciliation?.apparentState === "COMMITTED" && envelopes === 2;
      const prePass = d.code === 0 && r.code === 0 && j.commitOutcome === "COMMITTED" && envelopes === 2;
      results.restore = { pass: PHASE === "post" ? postPass : prePass, downgradeCode: d.code, rc: r.code,
        commitOutcome: j.commitOutcome ?? null, commitErrorCode: j.commitErrorCode ?? null,
        recon: j.reconciliation?.apparentState ?? null, envelopes, ids };
    }
    check("RB-68",
      "RC-06 COMMIT 응답 명령 태그가 COMMIT 이 아님 → COMMIT_OUTCOME_UNKNOWN rc 5 · 성공 확정 금지(downgrade·restore)",
      results.downgrade.pass && results.restore.pass, { phase: PHASE, results });
  }

  /* ── RB-69: EXT-R9-11(a) COMMIT 불명확 재대조 신원 결측(외부 연결만) → ENV_IDENTITY_UNPROVEN, COMMITTED 단정 금지 ── */
  {
    const ids = await seedStandard();
    const sqlLog = bfile("rb-69.sql.jsonl");
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-69.json")],
      { R10C_COMMIT_FAULT_CODE: "ECONNRESET", R10C_COMMIT_FAULT_MODE: "after",
        R10C_ENV_IDENTITY_FAULT: "external", R10C_SQL_LOG: sqlLog }, { pgModule: MOCK_PKG });
    const j = r.json || {};
    const recon = j.reconciliation || {};
    const analysis = analyzeExtTransaction(sqlLogEntries(sqlLog));
    const postPass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null
      && recon.apparentState === "ENV_IDENTITY_UNPROVEN" && recon.apparentState !== "COMMITTED"
      && recon.identityStatus?.verdict === "ENV_IDENTITY_UNPROVEN"
      && recon.identityStatus?.code === "ENV_IDENTITY_UNPROVEN"
      && Array.isArray(recon.identityStatus?.unproven) && recon.identityStatus.unproven.includes("systemIdentifier")
      && snapshotEvidenceOk(recon.snapshot) && txEvidenceOk(analysis);
    const prePass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
      && recon.apparentState === "TARGET_IDENTITY_MISMATCH" && recon.identityStatus?.verdict === "MISMATCH";
    check("RB-69",
      "재대조 신원 결측 → apparentState=ENV_IDENTITY_UNPROVEN(≠COMMITTED) · identityStatus.verdict=ENV_IDENTITY_UNPROVEN · 단일 스냅샷",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, apparentState: recon.apparentState ?? null,
        identityStatus: recon.identityStatus ?? null, snapshot: recon.snapshot ?? null, ids });
  }

  /* ── RB-70: 실 PG18.7 직렬화 실패(40001)는 COMMIT 시점 서버 ErrorResponse 로 발생 · 가드 허용목록 외(UNKNOWN 유지) ── */
  {
    await seedStandard();
    const url = process.env.DATABASE_URL;
    const c1 = new pg.Client({ connectionString: url });
    const c2 = new pg.Client({ connectionString: url });
    await c1.connect(); await c2.connect();
    let commitError = null; let c1Outcome = null; let c2Outcome = null;
    try {
      await q("CREATE TABLE public.r10c_ssi_probe (id integer PRIMARY KEY, v integer)");
      await q("INSERT INTO public.r10c_ssi_probe VALUES (1, 0), (2, 0)");
      await c1.query("BEGIN ISOLATION LEVEL SERIALIZABLE");
      await c2.query("BEGIN ISOLATION LEVEL SERIALIZABLE");
      await c1.query("SELECT count(*) FROM public.r10c_ssi_probe");
      await c2.query("SELECT count(*) FROM public.r10c_ssi_probe");
      await c1.query("UPDATE public.r10c_ssi_probe SET v = v + 1 WHERE id = 1");
      await c2.query("UPDATE public.r10c_ssi_probe SET v = v + 1 WHERE id = 2");
      await c1.query("COMMIT");
      c1Outcome = "COMMITTED";
      try { await c2.query("COMMIT"); c2Outcome = "COMMITTED"; } catch (error) { commitError = error; try { await c2.query("ROLLBACK"); } catch {} }
    } catch (error) {
      commitError = error;
    } finally {
      await c1.end().catch(() => {}); await c2.end().catch(() => {});
    }
    const evidence = commitError ? {
      code: commitError.code ?? null, severity: commitError.severity ?? null, routine: commitError.routine ?? null,
      file: commitError.file ?? null, serverResponse: Boolean(commitError.severity && commitError.code && (commitError.routine || commitError.file)),
    } : null;
    const pass = c1Outcome === "COMMITTED" && c2Outcome === null && evidence?.code === "40001"
      && evidence?.serverResponse === true && !WHITELIST.includes(evidence.code);
    check("RB-70",
      "실 PG18.7 직렬화 실패(40001)는 COMMIT 시점 서버 ErrorResponse · 가드 SQLSTATE 허용목록(9종) 밖 → COMMIT_OUTCOME_UNKNOWN 유지(RB-41)",
      pass, { phase: PHASE, c1Outcome, c2Outcome, evidence, whitelist: WHITELIST });
    await resetTable();
  }

  /* ── RB-71: 실서버 ErrorResponse 라도 허용목록 밖 SQLSTATE(55000) → ROLLED_BACK 단정 금지(UNKNOWN) + 재대조 ROLLED_BACK ── */
  {
    const ids = await seedStandard();
    await q(`CREATE OR REPLACE FUNCTION r10c_guard_fn() RETURNS trigger LANGUAGE plpgsql AS $$
             BEGIN
               IF NEW.corrected_extracted ? '__d03CorrectionHistory' = false THEN
                 RAISE EXCEPTION 'r10c commit guard: deferred trigger rejection 55000' USING ERRCODE = '55000';
               END IF;
               RETURN NULL;
             END $$`);
    await q("CREATE CONSTRAINT TRIGGER r10c_guard_trg AFTER UPDATE ON dart_disclosure_extraction_corrections DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION r10c_guard_fn()");
    const before = await snapshot();
    const sqlLog = bfile("rb-71.sql.jsonl");
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-71.json")], { R10C_SQL_LOG: sqlLog }, { pgModule: MOCK_PKG });
    const after = await snapshot();
    const j = r.json || {};
    const recon = j.reconciliation || {};
    const analysis = analyzeExtTransaction(sqlLogEntries(sqlLog));
    const postPass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null
      && j.dbChanged === null && j.reconciliationRequired === true && j.rollbackAllowed === false
      && j.commitErrorCode === "55000" && j.commitErrorEvidence?.serverResponse === true
      && j.commitErrorEvidence?.severity === "ERROR" && j.commitErrorEvidence?.code === "55000"
      && recon.apparentState === "ROLLED_BACK" && recon.envelopesAfter === 2
      && recon.identityStatus?.verdict === "MATCH" && snapshotEvidenceOk(recon.snapshot)
      && txEvidenceOk(analysis) && JSON.stringify(before) === JSON.stringify(after);
    const prePass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null
      && recon.apparentState === "ROLLED_BACK" && recon.envelopesAfter === 2
      && JSON.stringify(before) === JSON.stringify(after);
    check("RB-71",
      "실서버 ErrorResponse 라도 허용목록 밖 SQLSTATE(55000) → COMMIT_OUTCOME_UNKNOWN rc 5 · ROLLED_BACK 단정 금지 · 재대조 ROLLED_BACK",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, commitErrorCode: j.commitErrorCode ?? null,
        evidence: j.commitErrorEvidence ?? null, apparentState: recon.apparentState ?? null,
        snapshot: recon.snapshot ?? null, envelopesAfter: recon.envelopesAfter ?? null, ids });
    await resetTable();
  }

  /* ── RB-72: §14.3 커밋 성공 후 완료 기록 보존 실패 → DB 성공과 운영 증거 완성을 분리 보고 ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-72.json");
    // 완료 기록 경로(<backup>.committed.json)를 디렉터리로 선점해 O_CREAT|O_TRUNC 를 EISDIR 로 실패시킨다.
    mkdirSync(`${backup}.committed.json`, { recursive: true });
    const r = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const envelopes = await envelopeCount();
    const j = r.json || {};
    // R11-B EXT-R10-18 계약 갱신: 운영 증거(완료 기록) 미완료 COMMITTED 는 rc 0 이 아니라 rc 6 이고,
    // databaseOperationSucceeded=true·dataCompatibleWithLegacyCode=true·legacyCodeStartAllowed=false·operationalCutoverReady=false 로 분리한다.
    const postPass = r.code === 6 && j.commitOutcome === "COMMITTED" && j.databaseChanged === true && j.dbChanged === 2
      && j.externalRecheckVerified === true && j.commitRecordDurable === false
      && j.operationalEvidenceComplete === false && typeof j.commitRecordWriteError === "string"
      && String(j.commitRecordPath ?? "").startsWith("failed:") && envelopes === 0
      && j.databaseOperationSucceeded === true && j.dataCompatibleWithLegacyCode === true
      && j.legacyCodeStartAllowed === false && j.operationalCutoverReady === false
      && j.exitCodeMeaning === "COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE";
    const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.commitRecordDurable === undefined
      && j.operationalEvidenceComplete === undefined;
    check("RB-72",
      "§14.3 완료 기록 보존 실패(EISDIR) → databaseChanged=true·commitOutcome=COMMITTED 이되 commitRecordDurable=false·operationalEvidenceComplete=false·rc 6(EXT-R10-18)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, databaseChanged: j.databaseChanged ?? null,
        dbChanged: j.dbChanged ?? null, externalRecheckVerified: j.externalRecheckVerified ?? null,
        commitRecordDurable: j.commitRecordDurable ?? null, operationalEvidenceComplete: j.operationalEvidenceComplete ?? null,
        commitRecordWriteError: j.commitRecordWriteError ?? null, commitRecordPath: j.commitRecordPath ?? null,
        envelopes, ids });
  }

  /* ── RB-73: §14.3 정상 경로 — DB 성공·외부 재확인·완료 기록 내구성 모두 참(bool 타입) ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-73.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const j = r.json || {};
    const recordExists = existsSync(`${backup}.committed.json`);
    const record = recordExists ? JSON.parse(readFileSync(`${backup}.committed.json`, "utf8")) : null;
    const postPass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.databaseChanged === true
      && j.externalRecheckVerified === true && j.commitRecordDurable === true
      && j.operationalEvidenceComplete === true && j.commitRecordWriteError === null
      && j.commitRecordPath === `${backup}.committed.json` && recordExists
      && record?.commitOutcome === "COMMITTED" && record?.externalRecheck?.ok === true;
    const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && recordExists && record?.commitOutcome === "COMMITTED";
    check("RB-73",
      "§14.3 정상 downgrade — externalRecheckVerified=true·commitRecordDurable=true·operationalEvidenceComplete=true · 완료 기록 파일 실재",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null,
        externalRecheckVerified: j.externalRecheckVerified ?? null, commitRecordDurable: j.commitRecordDurable ?? null,
        operationalEvidenceComplete: j.operationalEvidenceComplete ?? null, commitRecordPath: j.commitRecordPath ?? null,
        recordExists, recordOutcome: record?.commitOutcome ?? null, ids });
  }

  const results = {
    phase: PHASE, guard: GUARD, guardSha256: existsSync(GUARD) ? sha256Hex(readFileSync(GUARD, "utf8")) : null,
    startedAt: new Date().toISOString(), checks,
  };
  results.summary = {
    total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length,
    failed: checks.filter((c) => !c.pass).map((c) => c.id),
  };
  writeFileSync(`${OUT_DIR}/r10c-rb.json`, JSON.stringify(results, null, 2) + "\n");
  for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 900)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
  process.exit(results.summary.fail === 0 ? 0 : 1);
}

await main().catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r10c-rb.json`, JSON.stringify({ summary: { error: String(error && error.stack) }, checks }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
}).finally(async () => { try { await client?.end(); } catch {} });
