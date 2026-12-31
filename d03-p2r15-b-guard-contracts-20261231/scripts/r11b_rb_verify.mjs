// D-03 P2-R11-B — EXT-R10-14~18 표적 시험 RB-74~87.
//   RB-74~79 : EXT-R10-14 (BLOCKER) public 스키마 고정 — 실제 DML 대상과 환경 신원 조회·락 식별 단일화
//   RB-80~81 : EXT-R10-15 check 모드의 관찰(데이터 호환)과 배포 대상 환경 동일성(UNVERIFIED) 분리
//   RB-82~83 : EXT-R10-16 스냅샷 요청값과 서버 관측값 분리 — 관측 불일치/조회 실패는 재확인 성공 근거가 아니다
//   RB-84~85 : EXT-R10-17 완료 기록 내구성(배타 생성·파일 fsync·디렉터리 fsync·재읽기 대조·충돌 거부)
//   RB-86~87 : EXT-R10-18 DB 성공·데이터 호환·운영 증거·운영 전환 준비 분리 + 증거 미완료 rc 6
//   env: DATABASE_URL · R2B_TREE · R2B_OUT_DIR · R10C_GUARD (가드 경로) · R10C_PHASE (pre|post)
//   pre  = r10c-1 기준선(sha 5909bd07…) — 결함 재현 / post = r11b-1 — 전건 PASS 확인
//   실 PG18.7(127.0.0.1:55469). search_path 오염·스냅샷 관측 조작은 시험 전용 mock pg 모듈
//   (실 pg.Client 상속 — 서버는 실제 PostgreSQL 이고 접속 첫 질의 전에 SET search_path 를 실행한다)로만 수행한다.
//   R11B_MAIN_SEARCH_PATH / R11B_EXT_SEARCH_PATH  (가드 연결의 세션 search_path 를 실제 SET 으로 오염)
//   R11B_SNAPSHOT_SETTINGS_MODE=wrong_isolation|not_read_only|error  (외부 연결의 스냅샷 설정 조회 응답 조작)
//   ROLLBACK_GUARD_TEST_FAULT=commit-record-fsync-fail|commit-record-dir-fsync-fail|commit-record-readback-corrupt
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
const MOCK_DIR = `${OUT_DIR}/mockpg-r11b`;
const MOCK_PKG = `${MOCK_DIR}/package.json`;
const REAL_PG = requireFromTree.resolve("pg");
const R1 = "209912310000101";
const D1 = 101;
const T_NAME = "dart_disclosure_extraction_corrections";
const FIXTURE_SCHEMA = "audit_fixture";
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
  writeFileSync(MOCK_PKG, JSON.stringify({ name: "r11b-mockpg", version: "1.0.0" }) + "\n");
  const code = [
    '"use strict";',
    `const realPg = require(${JSON.stringify(REAL_PG)});`,
    'const fs = require("fs");',
    "let mainAssigned = false;",
    "let connSeq = 0;",
    "function logSql(conn, connId, sql) {",
    "  const p = process.env.R10C_SQL_LOG;",
    "  if (!p) return;",
    '  try { fs.appendFileSync(p, JSON.stringify({ conn, connId, sql: sql.replace(/\\s+/g, " ").trim() }) + "\\n"); } catch {}',
    "}",
    "class Client extends realPg.Client {",
    "  constructor(config) {",
    "    super(config);",
    "    connSeq += 1;",
    "    this.__connId = connSeq;",
    "    this.__r10cMain = !mainAssigned;",
    "    mainAssigned = true;",
    "    this.__spApplied = false;",
    "  }",
    "  async applySearchPath() {",
    "    if (this.__spApplied) return;",
    "    this.__spApplied = true;",
    '    const raw = this.__r10cMain ? process.env.R11B_MAIN_SEARCH_PATH : process.env.R11B_EXT_SEARCH_PATH;',
    '    if (!raw) return;',
    '    if (!/^[A-Za-z0-9_, $"\\\\.]+$/.test(raw)) throw new Error("r11b mock: invalid search_path override");',
    "    await super.query(`SET search_path TO ${raw}`);",
    "  }",
    "  async query(text, params) {",
    '    const sql = typeof text === "string" ? text : (text && text.text) || "";',
    '    const norm = sql.replace(/\\s+/g, " ").trim();',
    "    await this.applySearchPath();",
    '    logSql(this.__r10cMain ? "main" : "ext", this.__connId, norm);',
    '    const settingsMode = process.env.R11B_SNAPSHOT_SETTINGS_MODE || "";',
    "    if (!this.__r10cMain && settingsMode && /current_setting\\('transaction_isolation'\\)/.test(sql)) {",
    '      if (settingsMode === "error") { throw new Error("r11b injected snapshot settings read failure"); }',
    '      if (settingsMode === "wrong_isolation") { return { rows: [{ isolation: "read committed", read_only: "on" }], command: "SELECT", rowCount: 1 }; }',
    '      if (settingsMode === "not_read_only") { return { rows: [{ isolation: "repeatable read", read_only: "off" }], command: "SELECT", rowCount: 1 }; }',
    "    }",
    '    const identFault = process.env.R10C_ENV_IDENTITY_FAULT || "";',
    '    if (/pg_control_system/i.test(sql) && (identFault === "all" || (!this.__r10cMain && identFault === "external"))) {',
    '      throw new Error("r11c injected pg_control_system read failure");',
    "    }",
    '    const commit = /^COMMIT\\s*;?\\s*$/i.test(norm);',
    "    const fault = process.env.R10C_COMMIT_FAULT_CODE;",
    '    const faultMode = process.env.R10C_COMMIT_FAULT_MODE || "after";',
    "    if (this.__r10cMain && commit && fault && faultMode === 'before') {",
    "      const err = new Error('r11b injected client-side COMMIT failure (before): ' + fault);",
    "      if (fault !== '__NOCODE__') err.code = fault;",
    "      throw err;",
    "    }",
    "    const res = params === undefined ? await super.query(text) : await super.query(text, params);",
    "    if (this.__r10cMain && commit && fault && faultMode === 'after') {",
    "      const err = new Error('r11b injected client-side COMMIT failure (after): ' + fault);",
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
           VALUES ($1, $2, '2099-12-31', 'R11B 검증 공시', '유상증자', 'R11B 검증 법인', '{}'::jsonb, 'summary', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $2, 'skipped')
           ON CONFLICT (id) DO NOTHING`, [D1, R1]);
}
async function insertRow({ disclosureId = D1, receiptNo = R1, prev, corr, reason = "R11B 반례 이력", createdAt = "2099-12-31T09:00:00+09:00" }) {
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
async function envelopeCount(schema = "public") {
  const res = await q(`SELECT count(*)::int AS n FROM ${schema}.dart_disclosure_extraction_corrections WHERE corrected_extracted ? '__d03CorrectionHistory'`);
  return res.rows[0].n;
}
async function publicTableOid() {
  const res = await q(`SELECT c.oid::text AS oid FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                        WHERE n.nspname = 'public' AND c.relname = $1`, [T_NAME]);
  return res.rows[0]?.oid ?? null;
}
async function fixtureTableOid() {
  const res = await q(`SELECT c.oid::text AS oid FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                        WHERE n.nspname = $1 AND c.relname = $2`, [FIXTURE_SCHEMA, T_NAME]);
  return res.rows[0]?.oid ?? null;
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
/** 봉투 0건(레거시 평문만) 상태 */
async function seedLegacyOnly() {
  await resetTable();
  const id1 = await insertRow({ prev: { note: "S0" }, corr: { fundingAmount: 1, legacyNote: "legacy 평문" }, createdAt: "2099-12-31T09:00:01+09:00" });
  return { id1 };
}

/** R11-B 시험용 audit_fixture 스키마 — 동명 테이블(완전 동일 열 구조 또는 구조 결여) + 표지 봉투 행 */
async function dropFixture() {
  await q(`DROP SCHEMA IF EXISTS ${FIXTURE_SCHEMA} CASCADE`);
}
async function createCompleteFixture() {
  await dropFixture();
  await q(`CREATE SCHEMA ${FIXTURE_SCHEMA}`);
  await q(`CREATE TABLE ${FIXTURE_SCHEMA}.${T_NAME} (
    id integer NOT NULL PRIMARY KEY, disclosure_id integer, receipt_no text NOT NULL,
    previous_extracted jsonb NOT NULL, corrected_extracted jsonb NOT NULL, reason text NOT NULL,
    created_at timestamptz DEFAULT now() NOT NULL)`);
  await q(`INSERT INTO ${FIXTURE_SCHEMA}.${T_NAME} (id, disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
           VALUES (9001, $1, $2, '{}'::jsonb, $3::jsonb, 'fixture marker', now())`, [D1, R1, JSON.stringify(editEnv("FIXTURE"))]);
  return fixtureTableOid();
}
async function createPartialFixture() {
  await dropFixture();
  await q(`CREATE SCHEMA ${FIXTURE_SCHEMA}`);
  await q(`CREATE TABLE ${FIXTURE_SCHEMA}.${T_NAME} (id integer NOT NULL, disclosure_id integer, corrected_extracted jsonb NOT NULL)`);
  return fixtureTableOid();
}
async function fixtureState() {
  const oid = await fixtureTableOid();
  if (!oid) return { oid: null, rows: 0, envelopes: null, fp: null };
  const r = await q(`SELECT id, corrected_extracted FROM ${FIXTURE_SCHEMA}.${T_NAME} ORDER BY id ASC`).catch(() => ({ rows: [] }));
  const rows = r.rows || [];
  const envelopes = rows.filter((x) => x.corrected_extracted && typeof x.corrected_extracted === "object" && Object.prototype.hasOwnProperty.call(x.corrected_extracted, "__d03CorrectionHistory")).length;
  return { oid, rows: rows.length, envelopes, fp: sha256Hex(canonicalJson(rows.map((x) => x.corrected_extracted))) };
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

/** RB-75: 락 보유 중(ROLLBACK_GUARD_TEST_HOLD_MS) pg_locks 에서 advisory lock 키를 관찰한다.
 *  기대 키 = (hashtext('d03_rollback_guard'), hashtext(current_database() || ':' || 'public')).
 *  search_path 오염 시 current_schema()='audit_fixture' 를 쓰는 구현은 :audit_fixture 키를 잡는다. */
async function observeAdvisoryLockWhileHeld(guardPromise, timeoutMs = 1600) {
  const sql = `SELECT
    EXISTS (SELECT 1 FROM pg_locks WHERE locktype = 'advisory' AND objsubid = 2 AND granted
      AND classid::bigint = ((hashtext('d03_rollback_guard')::bigint % 4294967296 + 4294967296) % 4294967296)
      AND objid::bigint = ((hashtext(current_database() || ':' || 'public')::bigint % 4294967296 + 4294967296) % 4294967296)) AS public_key,
    EXISTS (SELECT 1 FROM pg_locks WHERE locktype = 'advisory' AND objsubid = 2 AND granted
      AND classid::bigint = ((hashtext('d03_rollback_guard')::bigint % 4294967296 + 4294967296) % 4294967296)
      AND objid::bigint = ((hashtext(current_database() || ':' || '${FIXTURE_SCHEMA}')::bigint % 4294967296 + 4294967296) % 4294967296)) AS fixture_key`;
  const deadline = Date.now() + timeoutMs;
  let seen = null;
  while (Date.now() < deadline) {
    try {
      const res = await q(sql);
      const row = res.rows[0];
      if (row && (row.public_key === true || row.fixture_key === true)) { seen = row; break; }
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 40));
  }
  const r = await guardPromise;
  return { seen, r };
}

async function main() {
  freshTmp();
  ensureMockPg();
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await dropFixture();
  const PUBLIC_OID = await publicTableOid();

  /* ── RB-74: ENV-01 기본 search_path(public) — public 대상 신원 확인·정상 downgrade·신규 분리 필드 ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-74.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const recordExists = existsSync(`${backup}.committed.json`);
    const postPass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.dbChanged === 2
      && j.targetIdentity?.schema === "public" && j.targetIdentity?.table === T_NAME
      && j.targetIdentity?.tableOid === PUBLIC_OID && j.targetIdentity?.currentSchemaObserved === "public"
      && j.lockedIdentity?.schema === "public" && j.lockedIdentity?.tableOid === PUBLIC_OID
      && j.externalRecheck?.identityStatus?.verdict === "MATCH"
      && j.externalRecheck?.identityStatus?.current?.schema === "public"
      && j.externalRecheck?.identityStatus?.current?.tableOid === PUBLIC_OID
      && j.commitRecordDurable === true && j.operationalEvidenceComplete === true
      && j.legacyCodeStartAllowed === true && j.rollbackAllowed === true
      && j.databaseOperationSucceeded === true && j.dataCompatibleWithLegacyCode === true
      && j.operationalCutoverReady === false && j.operationalCutoverPrerequisitesMet === true
      && j.exitCodeMeaning === "COMMITTED_OPERATIONAL_EVIDENCE_COMPLETE"
      && envelopes === 0 && recordExists;
    const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.dbChanged === 2
      && j.targetIdentity?.schema === "public" && j.targetIdentity?.tableOid === PUBLIC_OID
      && j.externalRecheck?.identityStatus?.current?.schema === "public" && envelopes === 0;
    check("RB-74",
      "ENV-01 기본 search_path=public — 대상 신원 schema=public·OID=public 테이블, 정상 downgrade rc 0, 분리 필드(databaseOperationSucceeded·dataCompatibleWithLegacyCode·operationalCutoverReady=false) 기록",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, dbChanged: j.dbChanged ?? null,
        schema: j.targetIdentity?.schema ?? null, tableOid: j.targetIdentity?.tableOid ?? null, publicOid: PUBLIC_OID,
        currentSchemaObserved: j.targetIdentity?.currentSchemaObserved ?? null,
        extSchema: j.externalRecheck?.identityStatus?.current?.schema ?? null,
        commitRecordDurable: j.commitRecordDurable ?? null, operationalEvidenceComplete: j.operationalEvidenceComplete ?? null,
        databaseOperationSucceeded: j.databaseOperationSucceeded, operationalCutoverReady: j.operationalCutoverReady,
        exitCodeMeaning: j.exitCodeMeaning ?? null, envelopes, recordExists, ids });
  }

  /* ── RB-75: ENV-02/03 search_path 오염(audit_fixture 우선) + 동명 테이블 — 실제 대상 public 신원 확인, fixture 무접촉 ── */
  {
    const ids = await seedStandard();
    const fixtureOid = await createCompleteFixture();
    const fixtureBefore = await fixtureState();
    const backup = bfile("rb-75.json");
    const corrupt = { R11B_MAIN_SEARCH_PATH: `${FIXTURE_SCHEMA}, public`, R11B_EXT_SEARCH_PATH: `${FIXTURE_SCHEMA}, public`,
      ROLLBACK_GUARD_TEST_HOLD_MS: "1400" };
    const lockObs = await observeAdvisoryLockWhileHeld(
      runGuard(["--mode", "downgrade", "--backup", backup], corrupt, { pgModule: MOCK_PKG }));
    const r = lockObs.r;
    const lockSeen = lockObs.seen || {};
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const fixtureAfter = await fixtureState();
    const ext = j.externalRecheck || {};
    const postPass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.dbChanged === 2
      && j.targetIdentity?.schema === "public" && j.targetIdentity?.tableOid === PUBLIC_OID
      && j.targetIdentity?.currentSchemaObserved === FIXTURE_SCHEMA
      && String(j.targetIdentity?.searchPathObserved ?? "").includes(FIXTURE_SCHEMA)
      && j.lockedIdentity?.schema === "public" && j.lockedIdentity?.tableOid === PUBLIC_OID
      && ext.ok === true && ext.identityStatus?.verdict === "MATCH"
      && ext.identityStatus?.current?.schema === "public" && ext.identityStatus?.current?.tableOid === PUBLIC_OID
      && lockSeen.public_key === true && lockSeen.fixture_key === false
      && envelopes === 0 && JSON.stringify(fixtureBefore) === JSON.stringify(fixtureAfter)
      && fixtureAfter.oid === fixtureOid && fixtureAfter.oid !== PUBLIC_OID && fixtureAfter.envelopes === 1;
    const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.dbChanged === 2
      && j.targetIdentity?.schema === FIXTURE_SCHEMA && j.targetIdentity?.tableOid === fixtureOid
      && j.externalRecheck?.identityStatus?.verdict === "MATCH"
      && j.externalRecheck?.identityStatus?.current?.schema === FIXTURE_SCHEMA
      && lockSeen.fixture_key === true && lockSeen.public_key === false
      && envelopes === 0 && JSON.stringify(fixtureBefore) === JSON.stringify(fixtureAfter);
    check("RB-75",
      "ENV-02/03 search_path=audit_fixture 우선 + 동명 테이블 — 신원은 public OID/스키마로 확인·DML 도 public 만 변경·advisory lock 키도 public 기준·fixture 무접촉(동명 테이블 오인 금지)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, dbChanged: j.dbChanged ?? null,
        targetSchema: j.targetIdentity?.schema ?? null, targetOid: j.targetIdentity?.tableOid ?? null,
        publicOid: PUBLIC_OID, fixtureOid, currentSchemaObserved: j.targetIdentity?.currentSchemaObserved ?? null,
        searchPathObserved: j.targetIdentity?.searchPathObserved ?? null, advisoryLockObserved: lockObs.seen,
        extVerdict: ext.identityStatus?.verdict ?? null, extSchema: ext.identityStatus?.current?.schema ?? null,
        envelopes, fixtureBefore, fixtureAfter, ids,
        note: PHASE === "pre" ? "교정 전 r10c-1 은 current_schema()=audit_fixture 동명 테이블을 대상 신원으로 MATCH 확인하고 public 테이블을 변경했다(advisory lock 키도 :audit_fixture)" : null });
    await dropFixture();
  }

  /* ── RB-76: ENV-04 두 테이블 열 구조 동일 — schemaFingerprint 가 같아도 OID·스키마 구분 유지 ── */
  {
    const ids = await seedStandard();
    const fixtureOid = await createCompleteFixture();
    const backup = bfile("rb-76.json");
    const corrupt = { R11B_MAIN_SEARCH_PATH: `${FIXTURE_SCHEMA}, public`, R11B_EXT_SEARCH_PATH: `${FIXTURE_SCHEMA}, public` };
    const r = await runGuard(["--mode", "downgrade", "--backup", backup], corrupt, { pgModule: MOCK_PKG });
    const j = r.json || {};
    const ext = j.externalRecheck || {};
    const publicFp = j.targetIdentity?.schemaFingerprint ?? null;
    const postPass = r.code === 0 && j.commitOutcome === "COMMITTED"
      && j.targetIdentity?.schema === "public" && j.targetIdentity?.tableOid === PUBLIC_OID
      && fixtureOid !== PUBLIC_OID && typeof publicFp === "string" && publicFp.length === 64
      && ext.identityStatus?.verdict === "MATCH"
      && ext.identityStatus?.attributes?.schema === "MATCH" && ext.identityStatus?.attributes?.tableOid === "MATCH"
      && ext.identityStatus?.current?.tableOid === PUBLIC_OID
      && (await envelopeCount()) === 0;
    const prePass = r.code === 0 && j.commitOutcome === "COMMITTED"
      && j.targetIdentity?.schema === FIXTURE_SCHEMA && j.targetIdentity?.tableOid === fixtureOid
      && typeof publicFp === "string" && publicFp === j.externalRecheck?.identityStatus?.current?.schemaFingerprint
      && (await envelopeCount()) === 0;
    check("RB-76",
      "ENV-04 동명 테이블 열 구조 동일(schemaFingerprint 동일) — 그래도 schema=public·tableOid=public OID 로 구분(동명 fixture OID 아님)·재확인 schema/tableOid MATCH",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null,
        targetSchema: j.targetIdentity?.schema ?? null, targetOid: j.targetIdentity?.tableOid ?? null,
        publicOid: PUBLIC_OID, fixtureOid, schemaFingerprint: publicFp,
        extAttributes: ext.identityStatus?.attributes ?? null,
        extCurrentOid: ext.identityStatus?.current?.tableOid ?? null, ids });
    await dropFixture();
  }

  /* ── RB-77: ENV-05 열 구조 상이(fixture 는 완전, public 은 필수 열 reason 부재) — fixture 구조로 통과시키지 않고 public 열 기준 차단 ── */
  {
    await seedStandard();
    await createCompleteFixture();
    const before = await snapshot();
    const backup = bfile("rb-77.json");
    const corrupt = { R11B_MAIN_SEARCH_PATH: `${FIXTURE_SCHEMA}, public`, R11B_EXT_SEARCH_PATH: `${FIXTURE_SCHEMA}, public` };
    let r = null;
    try {
      await q(`ALTER TABLE public.${T_NAME} RENAME COLUMN reason TO reason_r11b_tmp`);
      r = await runGuard(["--mode", "downgrade", "--backup", backup], corrupt, { pgModule: MOCK_PKG });
    } finally {
      await q(`ALTER TABLE public.${T_NAME} RENAME COLUMN reason_r11b_tmp TO reason`);
      await dropFixture();
    }
    const after = await snapshot();
    const j = r.json || {};
    const postPass = r.code === 1 && /missing required columns/i.test(String(j.error ?? ""))
      && j.targetIdentity?.schema === "public"
      && Array.isArray(j.targetIdentity?.missingRequiredColumns) && j.targetIdentity.missingRequiredColumns.includes("reason")
      && j.databaseChanged === false && j.dbChanged === 0 && j.commitOutcome === "NOT_STARTED"
      && JSON.stringify(before) === JSON.stringify(after) && !existsSync(backup);
    const prePass = r.code === 1 && j.targetIdentity?.schema === FIXTURE_SCHEMA
      && Array.isArray(j.targetIdentity?.missingRequiredColumns) && j.targetIdentity.missingRequiredColumns.length === 0
      && /reason/.test(String(j.error ?? "")) && j.commitOutcome === "ROLLED_BACK"
      && JSON.stringify(before) === JSON.stringify(after) && !existsSync(backup);
    check("RB-77",
      "ENV-05 열 구조 상이(fixture 완전·public 에 reason 없음) — 신원을 public 열 기준으로 읽어 missingRequiredColumns=[reason] rc 1 차단·무변경·백업 미생성(fixture 구조로 허위 통과 금지)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, errCode: j.code ?? null, error: String(j.error ?? "").slice(0, 200),
        targetSchema: j.targetIdentity?.schema ?? null, missing: j.targetIdentity?.missingRequiredColumns ?? null,
        commitOutcome: j.commitOutcome ?? null, dbChanged: j.dbChanged ?? null, backupExists: existsSync(backup) });
  }

  /* ── RB-78: ENV-06 최초 연결(public)과 외부 재확인 연결(search_path=audit_fixture) 상이 — 같은 실제 관계(public) 검증 ── */
  {
    const ids = await seedStandard();
    const fixtureOid = await createCompleteFixture();
    const backup = bfile("rb-78.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup],
      { R11B_EXT_SEARCH_PATH: `${FIXTURE_SCHEMA}, public` }, { pgModule: MOCK_PKG });
    const j = r.json || {};
    const ext = j.externalRecheck || {};
    const postPass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.dbChanged === 2
      && j.targetIdentity?.schema === "public" && j.targetIdentity?.tableOid === PUBLIC_OID
      && ext.ok === true && ext.identityStatus?.verdict === "MATCH"
      && ext.identityStatus?.current?.schema === "public" && ext.identityStatus?.current?.tableOid === PUBLIC_OID
      && ext.identityStatus?.current?.currentSchemaObserved === FIXTURE_SCHEMA
      && (await envelopeCount()) === 0 && (await fixtureState()).envelopes === 1;
    const prePass = r.code === 5 && j.commitOutcome === "COMMITTED_RECHECK_FAILED"
      && ext.ok === false && ext.identityStatus?.verdict === "MISMATCH"
      && ext.identityStatus?.current?.schema === FIXTURE_SCHEMA && ext.identityStatus?.current?.tableOid === fixtureOid
      && (await envelopeCount()) === 0;
    check("RB-78",
      "ENV-06 최초 연결 public·외부 재확인 연결 search_path=audit_fixture — 두 연결 모두 실제 public 관계(schema=public·OID=public) 검증·COMMITTED rc 0",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null,
        extVerdict: ext.identityStatus?.verdict ?? null, extSchema: ext.identityStatus?.current?.schema ?? null,
        extOid: ext.identityStatus?.current?.tableOid ?? null, extObservedSchema: ext.identityStatus?.current?.currentSchemaObserved ?? null,
        publicOid: PUBLIC_OID, fixtureOid, ids,
        note: PHASE === "pre" ? "교정 전 r10c-1 은 외부 연결의 current_schema()=audit_fixture 테이블과 비교해 정상 대상을 MISMATCH 로 차단" : null });
    await dropFixture();
  }

  /* ── RB-79: ENV-07 실제 업무 테이블(public) 부재 — 동명 fixture 가 있어도 TARGET_TABLE_ABSENT rc 4 무변경·check 도 동일 ── */
  {
    await seedStandard();
    await createCompleteFixture();
    const backup = bfile("rb-79.json");
    const corrupt = { R11B_MAIN_SEARCH_PATH: `${FIXTURE_SCHEMA}, public`, R11B_EXT_SEARCH_PATH: `${FIXTURE_SCHEMA}, public` };
    let dg = null, chk = null;
    try {
      await q(`ALTER TABLE public.${T_NAME} RENAME TO ${T_NAME}_r11b_hidden`);
      dg = await runGuard(["--mode", "downgrade", "--backup", backup], corrupt, { pgModule: MOCK_PKG });
      chk = await runGuard(["--mode", "check"], corrupt, { pgModule: MOCK_PKG });
    } finally {
      await q(`ALTER TABLE public.${T_NAME}_r11b_hidden RENAME TO ${T_NAME}`);
      await dropFixture();
    }
    const j = dg.json || {};
    const cj = chk.json || {};
    const postPass = dg.code === 4 && j.code === "TARGET_TABLE_ABSENT" && j.targetIdentity?.schema === "public"
      && j.targetIdentity?.tableOid === null && j.targetIdentity?.tablePresent === false
      && j.databaseChanged === false && j.dbChanged === 0 && j.commitOutcome === "NOT_STARTED" && !existsSync(backup)
      && chk.code === 4 && cj.code === "TARGET_TABLE_ABSENT" && cj.targetIdentity?.tableOid === null;
    const prePass = dg.code === 1 && j.code === "42P01" && j.targetIdentity?.schema === FIXTURE_SCHEMA
      && typeof j.targetIdentity?.tableOid === "string" && j.targetIdentity.tableOid.length > 0
      && j.commitOutcome === "ROLLED_BACK" && !existsSync(backup)
      && chk.code === 1 && chk.json === null;
    check("RB-79",
      "ENV-07 public 업무 테이블 부재(동명 fixture 존재·search_path 오염) — TARGET_TABLE_ABSENT rc 4·DB 무변경·백업 미생성, check 도 동일 차단",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, dgCode: dg.code, dgErrCode: j.code ?? null, dgTargetSchema: j.targetIdentity?.schema ?? null,
        dgTargetOid: j.targetIdentity?.tableOid ?? null, dgCommitOutcome: j.commitOutcome ?? null,
        checkCode: chk.code, checkErrCode: cj.code ?? null, checkJson: chk.json === null ? null : "present",
        backupExists: existsSync(backup), stderr: String(chk.stderr ?? "").slice(0, 160),
        note: PHASE === "pre" ? "교정 전 r10c-1 은 audit_fixture 동명 테이블을 신원으로 읽은 뒤에야 LOCK TABLE public… 에서 42P01 로 실패" : null });
  }

  /* ── RB-80: EXT-R10-15 check 모드(봉투 0) — 관찰 데이터 호환과 배포 대상 환경 동일성(UNVERIFIED) 분리, 기동 허가 아님 ── */
  {
    const ids = await seedLegacyOnly();
    await createCompleteFixture();
    const corrupt = { R11B_MAIN_SEARCH_PATH: `${FIXTURE_SCHEMA}, public` };
    const r = await runGuard(["--mode", "check"], corrupt, { pgModule: MOCK_PKG });
    const j = r.json || {};
    const postPass = r.code === 0 && j.observedEnvelopeCount === 0 && j.remainingV2Count === 0
      && j.dataCompatibleWithLegacyCode === true && j.legacyCompatible === true
      && j.deploymentTargetIdentityMatch === "UNVERIFIED" && j.deploymentTargetIdentityVerified === false
      && j.legacyCompatibilityVerified === false && j.legacyCodeStartAllowed === false
      && j.operationalCutoverComplete === false && j.operationalCutoverReady === false && j.operationalEvidenceComplete === false
      && j.identityStatus?.verdict === "UNVERIFIED" && j.identityStatus?.code === "CHECK_MODE_NO_APPROVED_REFERENCE_IDENTITY"
      && j.targetIdentity?.schema === "public" && j.targetIdentity?.tableOid === PUBLIC_OID
      && j.targetIdentity?.currentSchemaObserved === FIXTURE_SCHEMA
      && j.rollbackAllowed === true && j.commitOutcome === "NOT_STARTED" && j.databaseChanged === false;
    const prePass = r.code === 0 && j.legacyCodeStartAllowed === true && j.legacyCompatibilityVerified === true
      && j.identityStatus?.verdict === "NOT_APPLICABLE" && j.targetIdentity?.schema === FIXTURE_SCHEMA
      && j.deploymentTargetIdentityMatch === undefined;
    check("RB-80",
      "EXT-R10-15 check(봉투 0·search_path 오염) — 관찰 데이터 호환 true 이되 deploymentTargetIdentityMatch=UNVERIFIED·legacyCodeStartAllowed=false·operationalCutoverComplete=false, 대상 신원은 public",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, observedEnvelopeCount: j.observedEnvelopeCount ?? null, remainingV2Count: j.remainingV2Count ?? null,
        dataCompatibleWithLegacyCode: j.dataCompatibleWithLegacyCode, legacyCompatibilityVerified: j.legacyCompatibilityVerified ?? null,
        legacyCodeStartAllowed: j.legacyCodeStartAllowed ?? null, deploymentTargetIdentityMatch: j.deploymentTargetIdentityMatch ?? null,
        identityStatus: j.identityStatus ?? null, targetSchema: j.targetIdentity?.schema ?? null,
        currentSchemaObserved: j.targetIdentity?.currentSchemaObserved ?? null, ids,
        note: PHASE === "pre" ? "교정 전 r10c-1 check 는 identityStatus NOT_APPLICABLE·legacyCompatibilityVerified=true·legacyCodeStartAllowed=true 로 기동 가능을 선언" : null });
    await dropFixture();
  }

  /* ── RB-81: EXT-R10-15 check 모드(봉투 2) — 봉투 잔존 관찰 rc 2 와 환경 동일성 UNVERIFIED 를 함께 분리 ── */
  {
    await seedStandard();
    const r = await runGuard(["--mode", "check"]);
    const j = r.json || {};
    const postPass = r.code === 2 && j.observedEnvelopeCount === 2 && j.summary?.envelopeRows === 2
      && j.dataCompatibleWithLegacyCode === false && j.legacyCompatible === false
      && j.deploymentTargetIdentityMatch === "UNVERIFIED" && j.deploymentTargetIdentityVerified === false
      && j.legacyCompatibilityVerified === false && j.legacyCodeStartAllowed === false
      && j.operationalCutoverComplete === false && j.rollbackAllowed === false
      && j.identityStatus?.verdict === "UNVERIFIED" && j.targetIdentity?.schema === "public"
      && j.targetIdentity?.tableOid === PUBLIC_OID;
    const prePass = r.code === 2 && j.legacyCodeStartAllowed === false && j.legacyCompatibilityVerified === true
      && j.identityStatus?.verdict === "NOT_APPLICABLE" && j.deploymentTargetIdentityMatch === undefined;
    check("RB-81",
      "EXT-R10-15 check(봉투 2) — 관찰 rc 2·dataCompatibleWithLegacyCode=false·deploymentTargetIdentityMatch=UNVERIFIED·legacyCompatibilityVerified=false 분리",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, observedEnvelopeCount: j.observedEnvelopeCount ?? null,
        dataCompatibleWithLegacyCode: j.dataCompatibleWithLegacyCode, deploymentTargetIdentityMatch: j.deploymentTargetIdentityMatch ?? null,
        legacyCompatibilityVerified: j.legacyCompatibilityVerified ?? null, legacyCodeStartAllowed: j.legacyCodeStartAllowed ?? null,
        identityStatus: j.identityStatus ?? null });
  }

  /* ── RB-82: EXT-R10-16 서버 관측 스냅샷 설정 불일치(격리수준/읽기전용) — 외부 재확인 성공의 근거로 쓰지 않는다 ── */
  {
    const results = {};
    for (const [mode, expectIso, expectRo] of [["wrong_isolation", "read committed", true], ["not_read_only", "repeatable read", false]]) {
      const ids = await seedStandard();
      const backup = bfile(`rb-82-${mode}.json`);
      const r = await runGuard(["--mode", "downgrade", "--backup", backup],
        { R11B_SNAPSHOT_SETTINGS_MODE: mode }, { pgModule: MOCK_PKG });
      const j = r.json || {};
      const ext = j.externalRecheck || {};
      const snapObj = ext.snapshot || {};
      const envelopes = await envelopeCount();
      const postPass = r.code === 5 && j.commitOutcome === "COMMITTED_RECHECK_FAILED" && j.databaseChanged === true
        && j.dbChanged === 2 && j.externalRecheckVerified === false && j.legacyCodeStartAllowed === false
        && j.legacyCompatible === false && j.operationalEvidenceComplete === false
        && ext.ok === false && ext.snapshotConsistencyConfirmed === false
        && snapObj.snapshotRequested?.isolationLevel === "REPEATABLE READ" && snapObj.snapshotRequested?.readOnly === true
        && snapObj.snapshotBeginAccepted === true && snapObj.snapshotServerSettingsVerified === false
        && snapObj.snapshotConsistencyConfirmed === false
        && snapObj.serverIsolation === expectIso && snapObj.serverReadOnly === expectRo
        && ext.identityStatus?.verdict === "MATCH" && envelopes === 0;
      const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.externalRecheckVerified === true
        && ext.ok === true && snapObj.serverIsolation === expectIso && snapObj.serverReadOnly === expectRo
        && snapObj.snapshotRequested === undefined && snapObj.snapshotConsistencyConfirmed === undefined && envelopes === 0;
      results[mode] = { pass: PHASE === "post" ? postPass : prePass, rc: r.code, commitOutcome: j.commitOutcome ?? null,
        extOk: ext.ok ?? null, snapshot: snapObj, envelopes, ids };
    }
    check("RB-82",
      "EXT-R10-16 서버 관측 스냅샷 설정 불일치(격리수준 read committed / 읽기전용 off) — snapshotServerSettingsVerified=false·snapshotConsistencyConfirmed=false → externalRecheckVerified=false·COMMITTED_RECHECK_FAILED rc 5",
      results.wrong_isolation.pass && results.not_read_only.pass,
      { phase: PHASE, results });
  }

  /* ── RB-83: EXT-R10-16 스냅샷 설정 조회 실패 + 재대조 스냅샷 미확정 — 요청값을 관측으로 승격하지 않고 COMMITTED 단정 금지 ── */
  {
    const ids = await seedStandard();
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-83-err.json")],
      { R11B_SNAPSHOT_SETTINGS_MODE: "error" }, { pgModule: MOCK_PKG });
    const j = r.json || {};
    const ext = j.externalRecheck || {};
    const snapObj = ext.snapshot || {};
    const postErrPass = r.code === 5 && j.commitOutcome === "COMMITTED_RECHECK_FAILED"
      && ext.ok === false && snapObj.snapshotBeginAccepted === true
      && snapObj.snapshotServerSettingsVerified === false && snapObj.snapshotConsistencyConfirmed === false
      && typeof snapObj.snapshotSettingsError === "string" && snapObj.snapshotSettingsError.length > 0
      && snapObj.serverIsolation === null && snapObj.serverReadOnly === null
      && ext.snapshotConsistencyConfirmed === false && j.externalRecheckVerified === false;
    const preErrPass = r.code === 0 && j.commitOutcome === "COMMITTED" && ext.ok === true
      && snapObj.serverIsolation === null && snapObj.serverReadOnly === null && snapObj.snapshotServerSettingsVerified === undefined;

    // (b) COMMIT 불명확 재대조 — 서버 관측 설정 불일치(not_read_only) → apparentState=SNAPSHOT_NOT_CONFIRMED
    const ids2 = await seedStandard();
    const r2 = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-83-recon.json")],
      { R10C_COMMIT_FAULT_CODE: "ECONNRESET", R10C_COMMIT_FAULT_MODE: "after", R11B_SNAPSHOT_SETTINGS_MODE: "not_read_only" },
      { pgModule: MOCK_PKG });
    const j2 = r2.json || {};
    const recon = j2.reconciliation || {};
    const postReconPass = r2.code === 5 && j2.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
      && recon.apparentState === "SNAPSHOT_NOT_CONFIRMED" && recon.apparentState !== "COMMITTED"
      && recon.snapshotConsistencyConfirmed === false && recon.snapshot?.snapshotServerSettingsVerified === false
      && recon.snapshot?.serverReadOnly === false && recon.identityStatus?.verdict === "MATCH"
      && recon.envelopesAfter === 0;
    const preReconPass = r2.code === 5 && j2.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
      && recon.apparentState === "COMMITTED" && recon.snapshotConsistencyConfirmed === undefined
      && recon.snapshot?.serverReadOnly === false;
    check("RB-83",
      "EXT-R10-16 스냅샷 설정 조회 실패(serverIsolation=null) → 판정에 반영(COMMITTED_RECHECK_FAILED rc 5), 재대조 스냅샷 미확정 → apparentState=SNAPSHOT_NOT_CONFIRMED(COMMITTED 단정 금지)",
      (PHASE === "post" ? postErrPass && postReconPass : preErrPass && preReconPass),
      { phase: PHASE, errCase: { rc: r.code, commitOutcome: j.commitOutcome ?? null, extOk: ext.ok ?? null, snapshot: snapObj },
        reconCase: { rc: r2.code, commitOutcome: j2.commitOutcome ?? null, apparentState: recon.apparentState ?? null,
          snapshotConsistencyConfirmed: recon.snapshotConsistencyConfirmed, snapshot: recon.snapshot ?? null }, ids, ids2 });
  }

  /* ── RB-84: EXT-R10-17 완료 기록 내구성 정상 경로 — 배타 생성·파일 fsync·디렉터리 fsync·재읽기 대조 증거 ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-84.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const j = r.json || {};
    const recordPath = `${backup}.committed.json`;
    const recordExists = existsSync(recordPath);
    const recordText = recordExists ? readFileSync(recordPath, "utf8") : null;
    const recordSha = recordText ? sha256Hex(recordText) : null;
    const record = recordText ? JSON.parse(recordText) : null;
    const v = j.commitRecordVerification || {};
    const postPass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.commitRecordDurable === true
      && j.commitRecordWriteError === null && j.commitRecordStage === null && j.commitRecordPath === recordPath
      && v.created === true && v.fileWrite === true && v.fileFsync === true && v.dirFsync === "ok"
      && v.readBackVerified === true && v.fieldsVerified === true && typeof v.bytes === "number" && v.bytes > 0
      && j.commitRecordSha256 === recordSha && j.commitRecordBytes === v.bytes
      && recordExists && record?.commitOutcome === "COMMITTED" && record?.backupSha256 === j.backupSha256
      && record?.backupPath === backup && record?.toolVersion === (process.env.R12B_EXPECT_TOOL_VERSION || "r12b-1");
    const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.commitRecordDurable === true
      && j.commitRecordVerification === undefined && recordExists && record?.commitOutcome === "COMMITTED";
    check("RB-84",
      "EXT-R10-17 정상 완료 기록 — 배타 생성·파일 fsync·부모 디렉터리 fsync(ok)·재읽기 바이트/sha256/필수 필드 대조 모두 성공 시에만 commitRecordDurable=true·commitRecordSha256=파일 sha256",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, commitRecordDurable: j.commitRecordDurable ?? null,
        commitRecordPath: j.commitRecordPath ?? null, commitRecordVerification: j.commitRecordVerification ?? null,
        commitRecordSha256: j.commitRecordSha256 ?? null, recordSha, recordExists, ids });
  }

  /* ── RB-85: EXT-R10-17 완료 기록 실패 4종 — 디렉터리 fsync 실패·파일 fsync 실패·재읽기 손상·기존 기록 충돌(덮어쓰기 금지) ── */
  {
    const results = {};
    // (a) 부모 디렉터리 fsync 실패
    for (const [key, faultToken, expectCode, expectStage] of [
      ["dirFsyncFail", "commit-record-dir-fsync-fail", "COMMIT_RECORD_DIR_FSYNC_FAILED", "dir-fsync"],
      ["fileFsyncFail", "commit-record-fsync-fail", "COMMIT_RECORD_FSYNC_FAILED", "file-fsync"],
      ["readbackCorrupt", "commit-record-readback-corrupt", "COMMIT_RECORD_READBACK_MISMATCH", "readback"],
    ]) {
      const ids = await seedStandard();
      const backup = bfile(`rb-85-${key}.json`);
      const recordPath = `${backup}.committed.json`;
      const r = await runGuard(["--mode", "downgrade", "--backup", backup],
        { ROLLBACK_GUARD_TEST_FAULT: faultToken });
      const j = r.json || {};
      const v = j.commitRecordVerification || {};
      const recordExists = existsSync(recordPath);
      const postPass = r.code === 6 && j.commitOutcome === "COMMITTED" && j.dbChanged === 2
        && j.commitRecordDurable === false && j.commitRecordWriteError === expectCode && j.commitRecordStage === expectStage
        && String(j.commitRecordPath ?? "").startsWith("failed:") && v.created === true && v.removed === true
        && recordExists === false && j.operationalEvidenceComplete === false && j.legacyCodeStartAllowed === false
        && j.operationalCutoverReady === false && j.externalRecheckVerified === true
        && j.databaseOperationSucceeded === true && j.dataCompatibleWithLegacyCode === true
        && (await envelopeCount()) === 0;
      const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.commitRecordDurable === true
        && j.commitRecordWriteError === null && recordExists === true;
      results[key] = { pass: PHASE === "post" ? postPass : prePass, rc: r.code, commitOutcome: j.commitOutcome ?? null,
        commitRecordDurable: j.commitRecordDurable ?? null, commitRecordWriteError: j.commitRecordWriteError ?? null,
        commitRecordStage: j.commitRecordStage ?? null, commitRecordPath: j.commitRecordPath ?? null,
        commitRecordVerification: j.commitRecordVerification ?? null, recordExists, ids };
    }
    // (d) 기존 완료 기록 충돌 — 덮어쓰지 않고 원본 보존
    {
      const ids = await seedStandard();
      const backup = bfile("rb-85-exists.json");
      const recordPath = `${backup}.committed.json`;
      writeFileSync(recordPath, "ORIGINAL-SENTINEL-CONTENT\n");
      const r = await runGuard(["--mode", "downgrade", "--backup", backup]);
      const j = r.json || {};
      const v = j.commitRecordVerification || {};
      const kept = existsSync(recordPath) ? readFileSync(recordPath, "utf8") : null;
      const postPass = r.code === 6 && j.commitOutcome === "COMMITTED" && j.dbChanged === 2
        && j.commitRecordDurable === false && j.commitRecordWriteError === "COMMIT_RECORD_EXISTS"
        && j.commitRecordStage === "create" && v.created === false && v.removed === false
        && kept === "ORIGINAL-SENTINEL-CONTENT\n" && j.operationalEvidenceComplete === false
        && j.legacyCodeStartAllowed === false && (await envelopeCount()) === 0;
      const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.commitRecordDurable === true
        && kept !== "ORIGINAL-SENTINEL-CONTENT\n" && kept.includes("\"commitOutcome\"");
      results.existingRecordConflict = { pass: PHASE === "post" ? postPass : prePass, rc: r.code,
        commitOutcome: j.commitOutcome ?? null, commitRecordDurable: j.commitRecordDurable ?? null,
        commitRecordWriteError: j.commitRecordWriteError ?? null, commitRecordStage: j.commitRecordStage ?? null,
        commitRecordVerification: j.commitRecordVerification ?? null, originalPreserved: kept === "ORIGINAL-SENTINEL-CONTENT\n", ids };
    }
    check("RB-85",
      "EXT-R10-17 완료 기록 실패 4종(디렉터리 fsync·파일 fsync·재읽기 손상·기존 기록 충돌) — commitRecordDurable=false·단계/코드 기록·이번 파일만 제거(기존 기록 보존)·rc 6",
      results.dirFsyncFail.pass && results.fileFsyncFail.pass && results.readbackCorrupt.pass && results.existingRecordConflict.pass,
      { phase: PHASE, results });
  }

  /* ── RB-86: EXT-R10-18 운영 증거 미완료 COMMITTED — rc 0 금지(신규 rc 6)·구버전 기동 허가·운영 전환 준비 오해 방지 ── */
  {
    const ids = await seedStandard();
    const backup = bfile("rb-86.json");
    // 완료 기록 경로를 디렉터리로 선점해 완료 기록 생성을 불가능하게 만든다(RB-72 와 동일 조건).
    mkdirSync(`${backup}.committed.json`, { recursive: true });
    const r = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const postPass = r.code === 6 && j.databaseChanged === true && j.dbChanged === 2
      && j.commitOutcome === "COMMITTED" && j.externalRecheckVerified === true
      && j.databaseOperationSucceeded === true && j.dataCompatibleWithLegacyCode === true
      && j.operationalEvidenceComplete === false && j.commitRecordDurable === false
      && j.operationalCutoverReady === false && j.operationalCutoverPrerequisitesMet === false
      && j.operationalCutoverComplete === false && j.legacyCodeStartAllowed === false
      && j.rollbackAllowed === true && j.exitCodeMeaning === "COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE"
      && typeof j.commitRecordWriteError === "string" && String(j.commitRecordPath ?? "").startsWith("failed:")
      && envelopes === 0;
    const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.databaseChanged === true
      && j.operationalEvidenceComplete === false && j.commitRecordDurable === false
      && j.legacyCodeStartAllowed === true && j.databaseOperationSucceeded === undefined
      && j.operationalCutoverReady === undefined && envelopes === 0;
    check("RB-86",
      "EXT-R10-18 운영 증거 미완료 COMMITTED(EISDIR) — rc 0 이 아니라 rc 6·databaseOperationSucceeded=true·dataCompatibleWithLegacyCode=true·operationalEvidenceComplete=false·legacyCodeStartAllowed=false·operationalCutoverReady=false",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, databaseChanged: j.databaseChanged ?? null,
        dbChanged: j.dbChanged ?? null, externalRecheckVerified: j.externalRecheckVerified ?? null,
        databaseOperationSucceeded: j.databaseOperationSucceeded, dataCompatibleWithLegacyCode: j.dataCompatibleWithLegacyCode,
        operationalEvidenceComplete: j.operationalEvidenceComplete ?? null, commitRecordDurable: j.commitRecordDurable ?? null,
        commitRecordWriteError: j.commitRecordWriteError ?? null, legacyCodeStartAllowed: j.legacyCodeStartAllowed ?? null,
        operationalCutoverReady: j.operationalCutoverReady, exitCodeMeaning: j.exitCodeMeaning ?? null, envelopes, ids,
        note: PHASE === "pre" ? "교정 전 r10c-1 은 같은 상태에서 rc 0·legacyCodeStartAllowed=true 로 종료" : null });
  }

  /* ── RB-87: EXT-R10-18 세 상태 분리 계약 — 정상 COMMITTED·재확인 실패·restore-backup 각 경로 ── */
  {
    const results = {};
    // (a) 정상 downgrade
    {
      const ids = await seedStandard();
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-87-normal.json")]);
      const j = r.json || {};
      const postPass = r.code === 0 && j.commitOutcome === "COMMITTED"
        && j.databaseOperationSucceeded === true && j.dataCompatibleWithLegacyCode === true
        && j.operationalEvidenceComplete === true && j.operationalCutoverReady === false
        && j.operationalCutoverPrerequisitesMet === true && j.legacyCodeStartAllowed === true
        && j.exitCodeMeaning === "COMMITTED_OPERATIONAL_EVIDENCE_COMPLETE";
      const prePass = r.code === 0 && j.commitOutcome === "COMMITTED"
        && j.databaseOperationSucceeded === undefined && j.operationalCutoverReady === undefined
        && j.operationalCutoverPrerequisitesMet === undefined && j.exitCodeMeaning === undefined;
      results.normal = { pass: PHASE === "post" ? postPass : prePass, rc: r.code, commitOutcome: j.commitOutcome ?? null,
        databaseOperationSucceeded: j.databaseOperationSucceeded, dataCompatibleWithLegacyCode: j.dataCompatibleWithLegacyCode,
        operationalEvidenceComplete: j.operationalEvidenceComplete ?? null, operationalCutoverReady: j.operationalCutoverReady,
        operationalCutoverPrerequisitesMet: j.operationalCutoverPrerequisitesMet,
        legacyCodeStartAllowed: j.legacyCodeStartAllowed ?? null, exitCodeMeaning: j.exitCodeMeaning ?? null, ids };
    }
    // (b) 외부 재확인 실패(스냅샷 설정 관측 불일치)
    {
      const ids = await seedStandard();
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-87-recheck.json")],
        { R11B_SNAPSHOT_SETTINGS_MODE: "wrong_isolation" }, { pgModule: MOCK_PKG });
      const j = r.json || {};
      const postPass = r.code === 5 && j.commitOutcome === "COMMITTED_RECHECK_FAILED"
        && j.databaseChanged === true && j.databaseOperationSucceeded === true
        && j.dataCompatibleWithLegacyCode === null && j.operationalEvidenceComplete === false
        && j.operationalCutoverReady === false && j.operationalCutoverPrerequisitesMet === false
        && j.legacyCodeStartAllowed === false && j.rollbackAllowed === false;
      const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && j.externalRecheckVerified === true
        && j.databaseOperationSucceeded === undefined && j.dataCompatibleWithLegacyCode === undefined
        && j.operationalCutoverReady === undefined;
      results.recheckFailed = { pass: PHASE === "post" ? postPass : prePass, rc: r.code, commitOutcome: j.commitOutcome ?? null,
        databaseOperationSucceeded: j.databaseOperationSucceeded, dataCompatibleWithLegacyCode: j.dataCompatibleWithLegacyCode,
        operationalEvidenceComplete: j.operationalEvidenceComplete ?? null, operationalCutoverReady: j.operationalCutoverReady,
        legacyCodeStartAllowed: j.legacyCodeStartAllowed ?? null, ids };
    }
    // (c) restore-backup 정상(봉투 복원 → legacyCompatible=false, 그러나 복원 작업 성공·증거 완성)
    {
      const ids = await seedStandard();
      const backup = bfile("rb-87-restore.json");
      const d = await runGuard(["--mode", "downgrade", "--backup", backup]);
      const r = await runGuard(["--mode", "restore-backup", "--backup", backup]);
      const j = r.json || {};
      const postPass = d.code === 0 && r.code === 0 && j.commitOutcome === "COMMITTED"
        && j.restoreSucceeded === true && j.restorationVerified === true
        && j.databaseOperationSucceeded === true && j.dataCompatibleWithLegacyCode === false
        && j.operationalEvidenceComplete === true && j.operationalCutoverReady === false
        && j.operationalCutoverPrerequisitesMet === false && j.legacyCodeStartAllowed === false
        && j.legacyCompatible === false && j.remainingV2Count === 2 && (await envelopeCount()) === 2;
      const prePass = d.code === 0 && r.code === 0 && j.commitOutcome === "COMMITTED"
        && j.restoreSucceeded === true && j.legacyCodeStartAllowed === false
        && j.databaseOperationSucceeded === undefined && j.operationalCutoverReady === undefined
        && (await envelopeCount()) === 2;
      results.restore = { pass: PHASE === "post" ? postPass : prePass, downgradeCode: d.code, rc: r.code,
        commitOutcome: j.commitOutcome ?? null, databaseOperationSucceeded: j.databaseOperationSucceeded,
        dataCompatibleWithLegacyCode: j.dataCompatibleWithLegacyCode, operationalEvidenceComplete: j.operationalEvidenceComplete ?? null,
        operationalCutoverReady: j.operationalCutoverReady, legacyCodeStartAllowed: j.legacyCodeStartAllowed ?? null, ids };
    }
    check("RB-87",
      "EXT-R10-18 세 상태 분리 계약 — 정상(준비 조건 충족·ready=false)·재확인 실패(DB 성공 true·호환 null·증거 false)·restore-backup(복원 성공·봉투 복원으로 호환 false) 구분",
      results.normal.pass && results.recheckFailed.pass && results.restore.pass,
      { phase: PHASE, results });
  }

  await dropFixture();
  const results = {
    phase: PHASE, guard: GUARD, guardSha256: existsSync(GUARD) ? sha256Hex(readFileSync(GUARD, "utf8")) : null,
    startedAt: new Date().toISOString(), checks,
  };
  results.summary = {
    total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length,
    failed: checks.filter((c) => !c.pass).map((c) => c.id),
  };
  writeFileSync(`${OUT_DIR}/r11b-rb.json`, JSON.stringify(results, null, 2) + "\n");
  for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 1200)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
  process.exit(results.summary.fail === 0 ? 0 : 1);
}

await main().catch(async (error) => {
  try { await dropFixture(); } catch {}
  try { writeFileSync(`${OUT_DIR}/r11b-rb.json`, JSON.stringify({ summary: { error: String(error && error.stack) }, checks }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
}).finally(async () => { try { await client?.end(); } catch {} });
