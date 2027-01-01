// D-03 P2-R9-C — EXT-R8-09·10·11 롤백 가드 반례 실측 (RB-35~54, 격리 PG18.7 55467).
//   env: DATABASE_URL · R2B_TREE (격리 트리) · R2B_OUT_DIR · R9C_GUARD (가드 경로) · R9C_PHASE (pre|post)
//   pre  = R8-C 가드(r8c-1, sha 34db540e…) — 결함 재현 / post = R9-C 가드(r9c-1) — 전건 PASS 확인
// COMMIT 오류 주입은 임시 mock pg 모듈(실 pg.Client 상속)로만 수행한다:
//   R9C_COMMIT_FAULT_CODE=<SQLSTATE|EPIPE|__NOCODE__>  R9C_COMMIT_FAULT_MODE=after|before
//   R9C_RECHECK_ROW_MUTATE=disclosure_id|receipt_no (별도 연결 SELECT 결과 행 신원 변조)
//   R9C_RECHECK_TARGET_MUTATE=1 (별도 연결 pg_control_system system_identifier 변조)
import { createHash } from "node:crypto";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const GUARD = process.env.R9C_GUARD || process.env.R7C_GUARD;
const PHASE = process.env.R9C_PHASE || "post";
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
const checks = [];
const check = (id, name, pass, detail) => checks.push({ id, name, pass: Boolean(pass), detail });

const clone = (v) => JSON.parse(JSON.stringify(v));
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
  writeFileSync(MOCK_PKG, JSON.stringify({ name: "r9c-mockpg", version: "1.0.0" }) + "\n");
  const code = [
    '"use strict";',
    `const realPg = require(${JSON.stringify(REAL_PG)});`,
    "let mainAssigned = false;",
    "class Client extends realPg.Client {",
    "  constructor(config) {",
    "    super(config);",
    "    this.__r9cMain = !mainAssigned;",
    "    mainAssigned = true;",
    "  }",
    "  async query(text, params) {",
    "    const sql = typeof text === 'string' ? text : (text && text.text) || '';",
    "    const commit = /^COMMIT\\s*;?\\s*$/i.test(sql.trim());",
    "    const fault = process.env.R9C_COMMIT_FAULT_CODE;",
    "    const faultMode = process.env.R9C_COMMIT_FAULT_MODE || 'after';",
    "    if (this.__r9cMain && commit && fault && faultMode === 'before') {",
    "      const err = new Error('r9c injected COMMIT failure (before): ' + fault);",
    "      if (fault !== '__NOCODE__') err.code = fault;",
    "      throw err;",
    "    }",
    "    const res = params === undefined ? await super.query(text) : await super.query(text, params);",
    "    if (this.__r9cMain && commit && fault && faultMode === 'after') {",
    "      const err = new Error('r9c injected COMMIT failure (after): ' + fault);",
    "      if (fault !== '__NOCODE__') err.code = fault;",
    "      throw err;",
    "    }",
    "    if (!this.__r9cMain) this.__r9cMutate(sql, res);",
    "    return res;",
    "  }",
    "  __r9cMutate(sql, res) {",
    "    if (!res || !Array.isArray(res.rows)) return;",
    "    if (process.env.R9C_RECHECK_TARGET_MUTATE && /pg_control_system/i.test(sql) && res.rows.length > 0 && res.rows[0].sid !== undefined) {",
    "      res.rows[0].sid = String(res.rows[0].sid) + '9';",
    "    }",
    "    const rowMut = process.env.R9C_RECHECK_ROW_MUTATE;",
    "    if (rowMut) {",
    "      for (const row of res.rows) {",
    "        if (row && Object.prototype.hasOwnProperty.call(row, 'corrected_extracted')) {",
    "          if (rowMut === 'disclosure_id') row.disclosure_id = (row.disclosure_id === null || row.disclosure_id === undefined) ? 999999 : Number(row.disclosure_id) + 777;",
    "          else if (rowMut === 'receipt_no') row.receipt_no = String(row.receipt_no) + 'MUT';",
    "        }",
    "      }",
    "    }",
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
  await q("DELETE FROM dart_disclosure_extraction_corrections");
  await q("ALTER SEQUENCE dart_disclosure_extraction_corrections_id_seq RESTART WITH 1");
  await q(`INSERT INTO dart_disclosures (id, receipt_no, report_date, title, category, corp_name, extracted, summary, dart_url, status)
           VALUES ($1, $2, '2099-12-31', 'R9C 검증 공시', '유상증자', 'R9C 검증 법인', '{}'::jsonb, 'summary', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $2, 'skipped')
           ON CONFLICT (id) DO NOTHING`, [D1, R1]);
}
async function insertRow({ disclosureId = D1, receiptNo = R1, prev, corr, reason = "R9C 반례 이력", createdAt = "2099-12-31T09:00:00+09:00" }) {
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

const draft = (note) => ({ fundingAmount: 10_000_000_000, legacyNote: note });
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

/** COMMIT 예외 코드 주입(서버 COMMIT 은 실제 수행 후 예외 — 감사 반례: 실제 커밋 + 확정 롤백 오보고). */
async function commitFaultScenario(faultCode, tag, faultMode = "after") {
  const ids = await seedStandard();
  const backup = bfile(`rb-${tag}.json`);
  const r = await runGuard(["--mode", "downgrade", "--backup", backup],
    { R9C_COMMIT_FAULT_CODE: faultCode, R9C_COMMIT_FAULT_MODE: faultMode }, { pgModule: MOCK_PKG });
  const envelopes = await envelopeCount();
  return { r, envelopes, ids };
}

function faultCheck(id, faultCode, label, extra = {}) {
  return async () => {
    const { r, envelopes, ids } = await commitFaultScenario(faultCode, id);
    const j = r.json || {};
    const postPass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.code === "COMMIT_OUTCOME_UNKNOWN"
      && j.databaseChanged === null && j.dbChanged === null && j.reconciliationRequired === true
      && j.rollbackAllowed === false && (j.commitErrorCode === faultCode)
      && j.reconciliation?.apparentState === "COMMITTED" && j.reconciliation?.identityStatus?.verdict === "MATCH"
      && envelopes === 0;
    const prePass = r.code === 1 && j.commitOutcome === "ROLLED_BACK" && j.dbChanged === 0
      && j.databaseChanged === false && envelopes === 0;
    check(id, `${label}(${faultCode}) → COMMIT_OUTCOME_UNKNOWN rc 5 · databaseChanged=null · 재대조 COMMITTED · 롤백 단정 금지`,
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, dbChanged: j.dbChanged ?? null,
        databaseChanged: j.databaseChanged ?? null, recon: j.reconciliation?.apparentState ?? null,
        reconIdentity: j.reconciliation?.identityStatus?.verdict ?? null, commitErrorCode: j.commitErrorCode ?? null,
        envelopes, ids, note: PHASE === "pre" ? "교정 전 r8c-1 은 5자리 코드를 확정 롤백으로 오분류(실제 커밋 완료인데 dbChanged 0 보고)" : null });
  };
}

async function main() {
  freshTmp();
  ensureMockPg();
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();

  /* ── EXT-R8-09: 결과 불명확 SQLSTATE·Node 오류를 확정 롤백으로 오분류하지 않는다 ── */
  await faultCheck("RB-35", "08007", "transaction_resolution_unknown")();
  await faultCheck("RB-36", "40003", "statement_completion_unknown")();
  await faultCheck("RB-37", "08006", "connection_failure")();
  await faultCheck("RB-38", "EPIPE", "Node 오류코드")();
  await faultCheck("RB-40", "XX000", "internal_error")();
  await faultCheck("RB-41", "40001", "serialization_failure(commit 단계)")();
  await faultCheck("RB-42", "40P01", "deadlock_detected(commit 단계)")();

  /* ── RB-39: 서버 종료 57P01·57P03 ── */
  {
    const results = [];
    for (const code of ["57P01", "57P03"]) {
      const { r, envelopes, ids } = await commitFaultScenario(code, `RB-39-${code}`);
      const j = r.json || {};
      const postPass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null
        && j.dbChanged === null && j.reconciliationRequired === true && j.rollbackAllowed === false
        && j.reconciliation?.apparentState === "COMMITTED" && envelopes === 0;
      const prePass = r.code === 1 && j.commitOutcome === "ROLLED_BACK" && j.dbChanged === 0 && envelopes === 0;
      results.push({ code, pass: PHASE === "post" ? postPass : prePass, rc: r.code, commitOutcome: j.commitOutcome ?? null,
        dbChanged: j.dbChanged ?? null, recon: j.reconciliation?.apparentState ?? null, envelopes, ids });
    }
    check("RB-39", "서버 종료 57P01·57P03 → COMMIT_OUTCOME_UNKNOWN rc 5 · 확정 롤백 오분류 금지",
      results.every((x) => x.pass), { phase: PHASE, results });
  }

  /* ── RB-43: restore-backup COMMIT 08007 → UNKNOWN · restored null ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-43.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup],
      { R9C_COMMIT_FAULT_CODE: "08007", R9C_COMMIT_FAULT_MODE: "after" }, { pgModule: MOCK_PKG });
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const postPass = d.code === 0 && r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
      && j.restored === null && j.restoredCount === null && j.databaseChanged === null && j.dbChanged === null
      && j.reconciliationRequired === true && j.rollbackAllowed === false
      && j.reconciliation?.apparentState === "COMMITTED" && envelopes === 2;
    const prePass = d.code === 0 && r.code === 1 && j.commitOutcome === "ROLLED_BACK" && j.restored === 0 && envelopes === 2;
    check("RB-43", "restore-backup COMMIT 08007 → COMMIT_OUTCOME_UNKNOWN rc 5 · restored=null(0건 단정 금지) · 재대조 COMMITTED",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, downgradeCode: d.code, code: r.code, commitOutcome: j.commitOutcome ?? null, restored: j.restored ?? null,
        databaseChanged: j.databaseChanged ?? null, recon: j.reconciliation?.apparentState ?? null, envelopes, ids });
  }

  /* ── RB-44: 실제 서버의 지연 제약 위반(23514) COMMIT 거부 → 확정 ROLLED_BACK (whitelist 유지) ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-44.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    await q(`CREATE OR REPLACE FUNCTION r9c_commit_guard_fn() RETURNS trigger LANGUAGE plpgsql AS $$
             BEGIN
               IF NEW.corrected_extracted ? '__d03CorrectionHistory' THEN
                 RAISE EXCEPTION 'r9c restore guard: envelope row rejected at COMMIT' USING ERRCODE = '23514';
               END IF;
               RETURN NULL;
             END $$`);
    await q(`CREATE CONSTRAINT TRIGGER r9c_commit_guard AFTER UPDATE ON dart_disclosure_extraction_corrections
             DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION r9c_commit_guard_fn()`);
    const before = await snapshot();
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const after = await snapshot();
    await q("DROP TRIGGER IF EXISTS r9c_commit_guard ON dart_disclosure_extraction_corrections");
    await q("DROP FUNCTION IF EXISTS r9c_commit_guard_fn()");
    const j = r.json || {};
    const pass = d.code === 0 && r.code === 1 && j.commitOutcome === "ROLLED_BACK" && j.restored === 0
      && j.databaseChanged === false && j.dbChanged === 0 && JSON.stringify(before) === JSON.stringify(after)
      && (await envelopeCount()) === 0;
    check("RB-44", "restore-backup COMMIT 실제 서버 거부(23514) → ROLLED_BACK rc 1 · restored 0 · DB 원본 유지",
      pass, { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, restored: j.restored ?? null, ids });
  }

  /* ── RB-45: restore-backup 성공 결과 — restoreSucceeded true vs rollbackAllowed false 분리 ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-45.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const postPass = d.code === 0 && r.code === 0 && j.commitOutcome === "COMMITTED"
      && j.restoreSucceeded === true && j.operationSucceeded === true && j.restorationVerified === true
      && j.rollbackAllowed === false && j.legacyCompatible === false && j.legacyCodeStartAllowed === false
      && j.remainingV2Count === 2 && j.remainingEnvelopeRows === 2 && Number.isInteger(j.remainingV2Count) && j.remainingV2Count > 0
      && j.databaseChanged === true && j.dbChanged === 2 && j.restored === 2 && j.mismatches?.length === 0
      && j.operationalCutoverGuaranteed === false && j.externalRecheck?.ok === true && envelopes === 2;
    const prePass = d.code === 0 && r.code === 0 && j.rollbackAllowed === true
      && j.restoreSucceeded === undefined && j.legacyCompatible === undefined && j.remainingV2Count === undefined;
    check("RB-45", "restore-backup 성공 → restoreSucceeded=true·operationSucceeded=true 이되 rollbackAllowed=false·legacyCompatible=false·remainingV2Count>0",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, downgradeCode: d.code, code: r.code, json: { commitOutcome: j.commitOutcome, restoreSucceeded: j.restoreSucceeded ?? null,
        operationSucceeded: j.operationSucceeded ?? null, restorationVerified: j.restorationVerified ?? null,
        rollbackAllowed: j.rollbackAllowed ?? null, legacyCompatible: j.legacyCompatible ?? null,
        remainingV2Count: j.remainingV2Count ?? null, databaseChanged: j.databaseChanged ?? null, dbChanged: j.dbChanged ?? null,
        restored: j.restored ?? null }, envelopes, ids });
  }

  /* ── RB-46: restore-backup 멱등 재실행 — 성공이되 구버전 호환 아님 ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-46.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const r1 = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const r2 = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const j = r2.json || {};
    const envelopes = await envelopeCount();
    const postPass = d.code === 0 && r1.code === 0 && r2.code === 0 && j.idempotentNoop === true && j.restored === 0
      && j.alreadyRestored === 2 && j.restoreSucceeded === true && j.operationSucceeded === true && j.restorationVerified === true
      && j.rollbackAllowed === false && j.legacyCompatible === false && j.legacyCodeStartAllowed === false
      && j.remainingV2Count === 2 && j.remainingV2Count > 0 && j.databaseChanged === false && j.commitOutcome === "NOT_STARTED"
      && envelopes === 2;
    const prePass = d.code === 0 && r1.code === 0 && r2.code === 0 && j.idempotentNoop === true && j.rollbackAllowed === true
      && j.restoreSucceeded === undefined;
    check("RB-46", "restore-backup 멱등 재실행 → idempotentNoop·restoreSucceeded=true 이되 rollbackAllowed=false·legacyCompatible=false·remainingV2Count>0",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, codes: [d.code, r1.code, r2.code], json: { idempotentNoop: j.idempotentNoop ?? null, restored: j.restored ?? null,
        restoreSucceeded: j.restoreSucceeded ?? null, rollbackAllowed: j.rollbackAllowed ?? null, legacyCompatible: j.legacyCompatible ?? null,
        remainingV2Count: j.remainingV2Count ?? null }, envelopes, ids });
  }

  /* ── RB-47: 정상 downgrade — rollbackAllowed=true·legacyCompatible=true·remainingV2Count 0 (회귀) ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-47.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const postPass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.databaseChanged === true && j.dbChanged === 2
      && j.rollbackAllowed === true && j.legacyCompatible === true && j.legacyCodeStartAllowed === true
      && j.remainingV2Count === 0 && j.operationSucceeded === true && j.legacyCompatibilityVerified === true && envelopes === 0;
    const basePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.rollbackAllowed === true
      && j.remainingEnvelopeRows === 0 && envelopes === 0;
    check("RB-47", "정상 downgrade → COMMITTED·rollbackAllowed=true·legacyCompatible=true·remainingV2Count=0 (분리 필드 회귀)",
      PHASE === "post" ? postPass : basePass,
      { phase: PHASE, code: r.code, json: { commitOutcome: j.commitOutcome ?? null, rollbackAllowed: j.rollbackAllowed ?? null,
        legacyCompatible: j.legacyCompatible ?? null, remainingV2Count: j.remainingV2Count ?? null,
        remainingEnvelopeRows: j.remainingEnvelopeRows ?? null, dbChanged: j.dbChanged ?? null }, envelopes, ids });
  }

  /* ── RB-48: COMMIT 불명확 재대조 — 행 신원(disclosure_id) 불일치 거부 (downgrade) ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-48.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup],
      { R9C_COMMIT_FAULT_CODE: "ECONNRESET", R9C_COMMIT_FAULT_MODE: "after", R9C_RECHECK_ROW_MUTATE: "disclosure_id" },
      { pgModule: MOCK_PKG });
    const j = r.json || {};
    const plus = j.reconciliation || {};
    const postPass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null
      && plus.apparentState === "ROW_IDENTITY_MISMATCH" && plus.apparentState !== "COMMITTED"
      && Array.isArray(plus.rowIdentityMismatchIds) && plus.rowIdentityMismatchIds.length === 2
      && plus.identityStatus?.verdict === "MATCH" && plus.reachedDatabase === true
      && plus.rowStates.every((s) => s.state === "identity_mismatch" || s.state === "unexpected");
    const prePass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && plus.apparentState === "COMMITTED";
    check("RB-48", "재대조(downgrade) 행 disclosure_id 불일치 → ROW_IDENTITY_MISMATCH 거부(COMMITTED 단정 금지)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, apparentState: plus.apparentState ?? null,
        identityStatus: plus.identityStatus?.verdict ?? null, rowIdentityMismatchIds: plus.rowIdentityMismatchIds ?? null,
        rowStates: plus.rowStates ?? null, ids });
  }

  /* ── RB-49: COMMIT 불명확 재대조 — 행 신원(disclosure_id) 불일치 거부 (restore) ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-49.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup],
      { R9C_COMMIT_FAULT_CODE: "ECONNRESET", R9C_COMMIT_FAULT_MODE: "after", R9C_RECHECK_ROW_MUTATE: "disclosure_id" },
      { pgModule: MOCK_PKG });
    const j = r.json || {};
    const plus = j.reconciliation || {};
    const envelopes = await envelopeCount();
    const postPass = d.code === 0 && r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.restored === null
      && plus.apparentState === "ROW_IDENTITY_MISMATCH" && plus.apparentState !== "COMMITTED"
      && Array.isArray(plus.rowIdentityMismatchIds) && plus.rowIdentityMismatchIds.length === 2
      && plus.identityStatus?.verdict === "MATCH" && envelopes === 2;
    const prePass = d.code === 0 && r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && plus.apparentState === "COMMITTED";
    check("RB-49", "재대조(restore) 행 disclosure_id 불일치 → ROW_IDENTITY_MISMATCH 거부(COMMITTED 단정 금지)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, downgradeCode: d.code, code: r.code, apparentState: plus.apparentState ?? null,
        identityStatus: plus.identityStatus?.verdict ?? null, rowIdentityMismatchIds: plus.rowIdentityMismatchIds ?? null,
        rowStates: plus.rowStates ?? null, envelopes, ids });
  }

  /* ── RB-50: 커밋 성공 후 외부 재확인 — disclosure_id 불일치 → COMMITTED_RECHECK_FAILED ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-50.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup],
      { R9C_RECHECK_ROW_MUTATE: "disclosure_id" }, { pgModule: MOCK_PKG });
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const postPass = r.code === 5 && j.commitOutcome === "COMMITTED_RECHECK_FAILED" && j.databaseChanged === true
      && j.dbChanged === 2 && j.reconciliationRequired === true && j.rollbackAllowed === false
      && j.externalRecheck?.ok === false && j.externalRecheck?.identityStatus?.verdict === "MATCH"
      && Array.isArray(j.externalRecheck?.rowIdentityMismatchIds) && j.externalRecheck.rowIdentityMismatchIds.length === 2
      && envelopes === 0;
    const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.rollbackAllowed === true && envelopes === 0;
    check("RB-50", "커밋 성공 후 외부 재확인 disclosure_id 불일치 → COMMITTED_RECHECK_FAILED rc 5 · rollbackAllowed=false",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, rollbackAllowed: j.rollbackAllowed ?? null,
        recheck: j.externalRecheck ? { ok: j.externalRecheck.ok, identity: j.externalRecheck.identityStatus?.verdict ?? null,
          rowIdentityMismatchIds: j.externalRecheck.rowIdentityMismatchIds ?? null } : null, envelopes, ids });
  }

  /* ── RB-51: COMMIT 불명확 재대조 — 대상 환경 신원(system_identifier) 불일치 거부 (downgrade) ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-51.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup],
      { R9C_COMMIT_FAULT_CODE: "ECONNRESET", R9C_COMMIT_FAULT_MODE: "after", R9C_RECHECK_TARGET_MUTATE: "1" },
      { pgModule: MOCK_PKG });
    const j = r.json || {};
    const plus = j.reconciliation || {};
    const postPass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
      && plus.apparentState === "TARGET_IDENTITY_MISMATCH" && plus.apparentState !== "COMMITTED"
      && plus.identityStatus?.verdict === "MISMATCH"
      && Array.isArray(plus.identityStatus?.drift) && plus.identityStatus.drift.some((x) => String(x).startsWith("systemIdentifier:"));
    const prePass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && plus.apparentState === "COMMITTED";
    check("RB-51", "재대조(downgrade) 대상 환경 신원 불일치 → TARGET_IDENTITY_MISMATCH 거부(COMMITTED 단정 금지)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, apparentState: plus.apparentState ?? null,
        identityStatus: plus.identityStatus?.verdict ?? null, drift: plus.identityStatus?.drift ?? null, ids });
  }

  /* ── RB-52: COMMIT 불명확 재대조 — 대상 환경 신원 불일치 거부 (restore) ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-52.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup],
      { R9C_COMMIT_FAULT_CODE: "ECONNRESET", R9C_COMMIT_FAULT_MODE: "after", R9C_RECHECK_TARGET_MUTATE: "1" },
      { pgModule: MOCK_PKG });
    const j = r.json || {};
    const plus = j.reconciliation || {};
    const postPass = d.code === 0 && r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
      && plus.apparentState === "TARGET_IDENTITY_MISMATCH" && plus.apparentState !== "COMMITTED"
      && plus.identityStatus?.verdict === "MISMATCH";
    const prePass = d.code === 0 && r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && plus.apparentState === "COMMITTED";
    check("RB-52", "재대조(restore) 대상 환경 신원 불일치 → TARGET_IDENTITY_MISMATCH 거부(COMMITTED 단정 금지)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, downgradeCode: d.code, code: r.code, apparentState: plus.apparentState ?? null,
        identityStatus: plus.identityStatus?.verdict ?? null, drift: plus.identityStatus?.drift ?? null, ids });
  }

  /* ── RB-53: restore-backup 성공 후 외부 재확인 — disclosure_id 불일치 → COMMITTED_RECHECK_FAILED ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-53.json");
    const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup],
      { R9C_RECHECK_ROW_MUTATE: "disclosure_id" }, { pgModule: MOCK_PKG });
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const postPass = d.code === 0 && r.code === 5 && j.commitOutcome === "COMMITTED_RECHECK_FAILED"
      && j.restoreSucceeded === false && j.operationSucceeded === false && j.restorationVerified === false
      && j.rollbackAllowed === false && j.reconciliationRequired === true && j.databaseChanged === true && j.dbChanged === 2
      && j.externalRecheck?.ok === false && Array.isArray(j.externalRecheck?.rowIdentityMismatchIds)
      && j.externalRecheck.rowIdentityMismatchIds.length === 2 && envelopes === 2;
    const prePass = d.code === 0 && r.code === 0 && j.commitOutcome === "COMMITTED" && j.rollbackAllowed === true && envelopes === 2;
    check("RB-53", "restore-backup 커밋 후 외부 재확인 disclosure_id 불일치 → COMMITTED_RECHECK_FAILED rc 5 · restoreSucceeded=false",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, downgradeCode: d.code, code: r.code, commitOutcome: j.commitOutcome ?? null,
        restoreSucceeded: j.restoreSucceeded ?? null, rollbackAllowed: j.rollbackAllowed ?? null,
        recheck: j.externalRecheck ? { ok: j.externalRecheck.ok, rowIdentityMismatchIds: j.externalRecheck.rowIdentityMismatchIds ?? null } : null,
        envelopes, ids });
  }

  /* ── RB-54: 코드 없는 연결 오류 — UNKNOWN 유지(회귀) ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-54.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup],
      { R9C_COMMIT_FAULT_CODE: "__NOCODE__", R9C_COMMIT_FAULT_MODE: "after" }, { pgModule: MOCK_PKG });
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const pass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null
      && j.reconciliationRequired === true && j.rollbackAllowed === false
      && j.reconciliation?.apparentState === "COMMITTED" && envelopes === 0;
    check("RB-54", "코드 없는 COMMIT 오류 → COMMIT_OUTCOME_UNKNOWN rc 5 · 재대조 COMMITTED (회귀)", pass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, recon: j.reconciliation?.apparentState ?? null, envelopes, ids });
  }

  /* ── RB-55: 재대조 자체의 실패 — UNKNOWN 유지·변경 0건 단정 금지(회귀) ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-55.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup],
      { R9C_COMMIT_FAULT_CODE: "ECONNRESET", R9C_COMMIT_FAULT_MODE: "after", ROLLBACK_GUARD_TEST_FAULT: "recheck-connect-fail" },
      { pgModule: MOCK_PKG });
    const j = r.json || {};
    const plus = j.reconciliation || {};
    const pass = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null && j.dbChanged === null
      && j.reconciliationRequired === true && j.rollbackAllowed === false
      && plus.performed === true && plus.reachedDatabase === false && plus.apparentState === "UNREACHABLE"
      && typeof plus.error === "string" && plus.error.length > 0;
    check("RB-55", "COMMIT 불명확 후 재대조 연결 자체 실패 → UNKNOWN rc 5 유지 · apparentState=UNREACHABLE · 변경 0건 단정 금지", pass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, databaseChanged: j.databaseChanged ?? null,
        apparentState: plus.apparentState ?? null, error: plus.error ?? null, ids });
  }

  const results = { phase: PHASE, guard: GUARD, guardSha256: existsSync(GUARD) ? sha256Hex(readFileSync(GUARD, "utf8")) : null,
    startedAt: new Date().toISOString(), checks };
  results.summary = {
    total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length,
    failed: checks.filter((c) => !c.pass).map((c) => c.id),
  };
  writeFileSync(`${OUT_DIR}/r9c-rb.json`, JSON.stringify(results, null, 2) + "\n");
  for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 800)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
  process.exit(results.summary.fail === 0 ? 0 : 1);
}

await main().catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r9c-rb.json`, JSON.stringify({ summary: { error: String(error && error.stack) }, checks }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
}).finally(async () => { try { await client?.end(); } catch {} });
