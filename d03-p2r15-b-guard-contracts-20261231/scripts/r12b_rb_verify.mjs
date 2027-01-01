// D-03 P2-R12-B — EXT-R11-03 · EXT-R11-08 · EXT-R11-09 표적 시험 RB-88~...
//   EXT-R11-03 : 최종 R11-G v3 후보 트리(HEAD 2d06f523 + cumulative-r11-from-head.patch)에서의 롤백 가드 호환
//                — R11-G v3 봉투(EDIT/RESTORE/backfill·originCorrectionId) · 기존 v3 · v2/레거시 혼합 ·
//                  미확인 봉투 · 행 ID 불일치/출처 불일치/RESTORE 계보 이상 차단
//   EXT-R11-08 : COMMIT 성공(확정) 이후 예상 외 예외 — ROLLED_BACK 오분류 금지(COMMITTED·databaseChanged=true·rc 6),
//                COMMIT_ATTEMPTED/OUTCOME_UNKNOWN 계약 유지(rc 5·databaseChanged=null)
//   EXT-R11-09 : 비변경·검증 실패·예외 종료 분기의 상태 필드 계약(필수 키·3값 판정) 일관성
//   env: DATABASE_URL · R2B_TREE · R2B_OUT_DIR · R10C_GUARD (가드 경로) · R10C_PHASE (pre|post)
//   pre  = r11b-1 기준선(sha ae1c6ffa…) — 결함 재현 / post = r12b-1 — 전건 PASS 확인
//   실 PG18.7(127.0.0.1:55469) · R11-G 후보 트리의 dist/lib/correction-history-snapshot.mjs(v3) 사용
import { createHash } from "node:crypto";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const GUARD = process.env.R10C_GUARD;
const PHASE = process.env.R10C_PHASE || "post";
const SCRIPTS = process.env.R2B_SCRIPTS || `${OUT_DIR.replace(/\/results\/[^/]+$/, "")}/scripts`;
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const snap = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);
const { encodeCorrectionHistoryEnvelope, decodeCorrectionHistoryRecord, describeExtractionCorrectionHistory } = snap;

const TMP = `${OUT_DIR}/rb-tmp`;
const MOCK_DIR = `${OUT_DIR}/mockpg-r12b`;
const MOCK_PKG = `${MOCK_DIR}/package.json`;
const REAL_PG = requireFromTree.resolve("pg");
const PRELOAD = `${SCRIPTS}/r12b_postcommit_throw_preload.mjs`;
const R1 = "209912310000101";
const D1 = 101;
const R2 = "209912310000102";
const D2 = 102;
const T_NAME = "dart_disclosure_extraction_corrections";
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
const sameJson = (a, b) => canonicalJson(a) === canonicalJson(b);
const hasEnvelopeMarker = (v) => Boolean(v) && typeof v === "object" && !Array.isArray(v)
  && Object.prototype.hasOwnProperty.call(v, "__d03CorrectionHistory");

/** EXT-R11-09 상태 필드 계약(필수 키·3값 판정·불변식). */
const STATE_CONTRACT_KEYS = [
  "databaseOperationSucceeded", "dataCompatibleWithLegacyCode", "operationalEvidenceComplete",
  "operationalCutoverReady", "operationalCutoverComplete", "operationalCutoverPrerequisitesMet",
  "legacyCodeStartAllowed", "databaseChanged", "reconciliationRequired", "commitOutcome",
];
function stateContractErrors(j) {
  const errors = [];
  if (!j || typeof j !== "object") return ["no-json"];
  for (const key of STATE_CONTRACT_KEYS) if (!Object.prototype.hasOwnProperty.call(j, key)) errors.push(`missing:${key}`);
  if (j.operationalCutoverReady !== false) errors.push(`operationalCutoverReady:${JSON.stringify(j.operationalCutoverReady)}`);
  if (j.operationalCutoverComplete !== false) errors.push(`operationalCutoverComplete:${JSON.stringify(j.operationalCutoverComplete)}`);
  for (const key of ["databaseOperationSucceeded", "dataCompatibleWithLegacyCode", "databaseChanged"]) {
    if (!(j[key] === true || j[key] === false || j[key] === null)) errors.push(`${key}:not-tri-state:${JSON.stringify(j[key])}`);
  }
  for (const key of ["operationalEvidenceComplete", "operationalCutoverPrerequisitesMet", "legacyCodeStartAllowed", "reconciliationRequired"]) {
    if (typeof j[key] !== "boolean") errors.push(`${key}:not-boolean:${JSON.stringify(j[key])}`);
  }
  if (typeof j.commitOutcome !== "string" || j.commitOutcome.length === 0) errors.push("commitOutcome:missing");
  if (j.legacyCodeStartAllowed === true && !(j.dataCompatibleWithLegacyCode === true && j.operationalEvidenceComplete === true)) {
    errors.push("legacyCodeStartAllowed-without-compatible+evidence");
  }
  if (j.databaseOperationSucceeded === true && j.reconciliationRequired === true && j.databaseChanged !== true) errors.push("reconciliation-without-changed");
  return errors;
}
const stateOk = (j) => stateContractErrors(j).length === 0;
// 호환 시험(RB-89~94)은 pre(r11b-1)에서도 같은 호환 동작을 확인한다(상태 계약 신규 키는 post 에서만 요구).
const compatStateOk = (j) => PHASE !== "post" || stateOk(j);

function ensureMockPg() {
  mkdirSync(`${MOCK_DIR}/node_modules/pg`, { recursive: true });
  writeFileSync(MOCK_PKG, JSON.stringify({ name: "r12b-mockpg", version: "1.0.0" }) + "\n");
  const code = [
    '"use strict";',
    `const realPg = require(${JSON.stringify(REAL_PG)});`,
    "let mainAssigned = false;",
    "let connSeq = 0;",
    "class Client extends realPg.Client {",
    "  constructor(config) {",
    "    super(config);",
    "    connSeq += 1;",
    "    this.__connId = connSeq;",
    "    this.__r12bMain = !mainAssigned;",
    "    mainAssigned = true;",
    "  }",
    "  async query(text, params) {",
    '    const sql = typeof text === "string" ? text : (text && text.text) || "";',
    '    const norm = sql.replace(/\\s+/g, " ").trim();',
    '    const identFault = process.env.R10C_ENV_IDENTITY_FAULT || "";',
    '    if (/pg_control_system/i.test(sql) && (identFault === "all" || (!this.__r12bMain && identFault === "external"))) {',
    '      throw new Error("r12b injected pg_control_system read failure");',
    "    }",
    '    const settingsMode = process.env.R11B_SNAPSHOT_SETTINGS_MODE || "";',
    "    if (!this.__r12bMain && settingsMode && /current_setting\\('transaction_isolation'\\)/.test(sql)) {",
    '      if (settingsMode === "error") { throw new Error("r12b injected snapshot settings read failure"); }',
    '      if (settingsMode === "wrong_isolation") { return { rows: [{ isolation: "read committed", read_only: "on" }], command: "SELECT", rowCount: 1 }; }',
    '      if (settingsMode === "not_read_only") { return { rows: [{ isolation: "repeatable read", read_only: "off" }], command: "SELECT", rowCount: 1 }; }',
    "    }",
    '    const commit = /^COMMIT\\s*;?\\s*$/i.test(norm);',
    "    const fault = process.env.R10C_COMMIT_FAULT_CODE;",
    '    const faultMode = process.env.R10C_COMMIT_FAULT_MODE || "after";',
    "    if (this.__r12bMain && commit && fault && faultMode === 'before') {",
    "      const err = new Error('r12b injected client-side COMMIT failure (before): ' + fault);",
    "      if (fault !== '__NOCODE__') err.code = fault;",
    "      throw err;",
    "    }",
    "    const res = params === undefined ? await super.query(text) : await super.query(text, params);",
    "    if (this.__r12bMain && commit && fault && faultMode === 'after') {",
    "      const err = new Error('r12b injected client-side COMMIT failure (after): ' + fault);",
    "      if (fault !== '__NOCODE__') err.code = fault;",
    "      throw err;",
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
const draft = (note, extra = {}) => ({ fundingAmount: 10_000_000_000, legacyNote: note, ...extra });
const stored = (note, extra = {}) => ({ fundingAmount: 10_000_000_000, legacyNote: note, lowestAdjustmentPrice: 9_000, ...extra });

async function resetTable() {
  await q("DROP TRIGGER IF EXISTS r12b_guard_trg ON dart_disclosure_extraction_corrections");
  await q("DROP FUNCTION IF EXISTS r12b_guard_fn()");
  await q("DELETE FROM dart_disclosure_extraction_corrections");
  await q("ALTER SEQUENCE dart_disclosure_extraction_corrections_id_seq RESTART WITH 1");
  for (const [id, r] of [[D1, R1], [D2, R2]]) {
    await q(`INSERT INTO dart_disclosures (id, receipt_no, report_date, title, category, corp_name, extracted, summary, dart_url, status)
             VALUES ($1, $2, '2099-12-31', 'R12B 검증 공시', '유상증자', 'R12B 검증 법인', '{}'::jsonb, 'summary', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $2, 'skipped')
             ON CONFLICT (id) DO NOTHING`, [id, r]);
  }
}
async function insertRow({ disclosureId = D1, receiptNo = R1, prev = { note: "S0" }, corr, reason = "R12B 이력", createdAt = "2099-12-31T09:00:00+09:00" }) {
  const res = await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     VALUES ($1, $2, $3::jsonb, $4::jsonb, $5, $6::timestamptz) RETURNING id`,
    [disclosureId, receiptNo, JSON.stringify(prev), JSON.stringify(corr), reason, createdAt]);
  return res.rows[0].id;
}
async function insertPlainRow(opts) {
  const id = await insertRow({ ...opts, corr: opts.corr });
  return id;
}
/** R11-G v3 봉투 행: 먼저 행을 만들어 id 를 얻고, originCorrectionId=자기 id 로 다시 씰해 저장한다(제품 라우트 흐름과 동일). */
async function insertV3Row({
  operation = "EDIT", source = "disclosure", disclosureId = D1, receiptNo = R1,
  note = "v3", submittedDraft, afterStored, restoreOfCorrectionId = null,
  originCorrectionId = "self", originReceiptNo = "same", originDisclosureId = "same",
  omitOrigin = false, omitOriginCorrectionId = false, reason = "R12B v3 이력", prev = { note: "S0" },
}) {
  const id = await insertRow({ disclosureId, receiptNo, prev, corr: { r12bPlaceholder: true }, reason });
  const origin = omitOrigin ? {} : {
    originReceiptNo: originReceiptNo === "same" ? receiptNo : originReceiptNo,
    originDisclosureId: originDisclosureId === "same" ? disclosureId : originDisclosureId,
  };
  if (!omitOrigin && !omitOriginCorrectionId) {
    origin.originCorrectionId = originCorrectionId === "self" ? id : originCorrectionId;
  }
  const env = encodeCorrectionHistoryEnvelope({
    submittedDraft: submittedDraft ?? draft(`${note} 초안`),
    afterStored: afterStored ?? stored(`${note} 직후`),
    source, operation, restoreOfCorrectionId, ...origin,
  });
  await q(`UPDATE dart_disclosure_extraction_corrections SET corrected_extracted = $2::jsonb WHERE id = $1`, [id, JSON.stringify(env)]);
  return { id, env, disclosureId, receiptNo };
}
async function snapshotRows() {
  const res = await q("SELECT id, disclosure_id, receipt_no, corrected_extracted FROM dart_disclosure_extraction_corrections ORDER BY id ASC");
  return res.rows.map((r) => ({ id: r.id, disclosureId: r.disclosure_id, receiptNo: r.receipt_no, correctedExtracted: r.corrected_extracted }));
}
async function envelopeCount() {
  const res = await q(`SELECT count(*)::int AS n FROM ${T_NAME} WHERE corrected_extracted ? '__d03CorrectionHistory'`);
  return res.rows[0].n;
}
async function rowById(id) {
  const res = await q("SELECT id, disclosure_id, receipt_no, corrected_extracted FROM dart_disclosure_extraction_corrections WHERE id = $1", [id]);
  const r = res.rows[0];
  return r ? { id: r.id, disclosureId: r.disclosure_id, receiptNo: r.receipt_no, correctedExtracted: r.corrected_extracted } : null;
}
function guardBaseArgs(pgModule) {
  return ["--dsn", process.env.DATABASE_URL,
    "--module", `${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`,
    "--pg-module", pgModule || `${TREE}/artifacts/api-server/package.json`];
}
function runGuard(args, extraEnv = {}, opts = {}) {
  return new Promise((resolve) => {
    const env = { ...process.env, ...extraEnv };
    if (opts.preload) env.NODE_OPTIONS = `${process.env.NODE_OPTIONS || ""} --import ${opts.preload}`.trim();
    const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(opts.pgModule), ...args], {
      env, stdio: ["ignore", "pipe", "pipe"],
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

/** v3 EDIT + v3 RESTORE(target=EDIT) 표준 상태. */
async function seedV3Pair(prefix = "V3") {
  await resetTable();
  const a = await insertV3Row({ operation: "EDIT", note: `${prefix}A`, submittedDraft: draft(`${prefix}A 초안`), afterStored: stored(`${prefix}A 직후`) });
  const b = await insertV3Row({
    operation: "RESTORE", note: `${prefix}B`, restoreOfCorrectionId: a.id,
    submittedDraft: stored(`${prefix}B 초안`), afterStored: stored(`${prefix}B 복원직후`),
  });
  return { a, b };
}
async function seedV3Single(prefix = "V3S") {
  await resetTable();
  return insertV3Row({ operation: "EDIT", note: prefix, submittedDraft: draft(`${prefix} 초안`), afterStored: stored(`${prefix} 직후`) });
}
/** 제품 모듈의 v3 귀속 판정(describe) — restored rows 에 대해 verified 여부 확인용. */
function describeRows(rowsNewestFirst) {
  try {
    const first = rowsNewestFirst[0];
    const out = describeExtractionCorrectionHistory(rowsNewestFirst.map((row) => ({
      id: row.id, receiptNo: row.receiptNo, disclosureId: row.disclosureId,
      previousExtracted: {}, correctedExtracted: row.correctedExtracted, reason: "x", createdAt: new Date().toISOString(),
    })), { expectedReceiptNo: first.receiptNo, expectedDisclosureId: first.disclosureId, scopeComplete: true, expectedSource: null });
    return out;
  } catch (error) { return [{ error: String(error && error.message) }]; }
}
function describeOne(row) { return describeRows([row])[0] ?? null; }

async function main() {
  freshTmp();
  ensureMockPg();
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();

  /* ══════════ EXT-R11-03 — 최종 R11-G v3 후보 트리 호환 ══════════ */

  /* ── RB-88: 시험 기준선 확인 — R11-G v3 후보 모듈(originCorrectionId·v3 encode)에서 실행 중 ── */
  {
    const modulePath = `${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`;
    const moduleText = readFileSync(modulePath, "utf8");
    const v3 = encodeCorrectionHistoryEnvelope({
      submittedDraft: draft("RB88"), afterStored: stored("RB88"),
      source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
      originReceiptNo: R1, originDisclosureId: D1, originCorrectionId: 77,
    });
    const v2 = encodeCorrectionHistoryEnvelope({
      submittedDraft: draft("RB88-v2"), afterStored: stored("RB88-v2"),
      source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
    });
    const decoded3 = decodeCorrectionHistoryRecord({ correctedExtracted: v3, id: 77 });
    const decodedNoRow = decodeCorrectionHistoryRecord({
      correctedExtracted: encodeCorrectionHistoryEnvelope({
        submittedDraft: draft("RB88-v3b"), afterStored: stored("RB88-v3b"),
        source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
        originReceiptNo: R1, originDisclosureId: D1,
      }), id: 78,
    });
    const candidateFiles = [
      "artifacts/api-server/src/lib/correction-history-snapshot.ts",
      "artifacts/api-server/test/d03-r11a-history-binding-hb.test.mjs",
      "artifacts/api-server/test/d03-r11a-finance-v3-zj.test.mjs",
    ];
    const filesPresent = candidateFiles.every((rel) => existsSync(`${TREE}/${rel}`));
    const pass = v3.__d03CorrectionHistory === 3 && v3.originCorrectionId === 77 && /^sha256:[0-9a-f]{64}$/.test(v3.integrity ?? "")
      && v2.__d03CorrectionHistory === 2
      && decoded3.kind === "direct" && decoded3.envelopeVersion === 3 && decoded3.originCorrectionId === 77
      && decodedNoRow.kind === "direct" && decodedNoRow.originCorrectionId === null
      && moduleText.includes("originCorrectionId") && filesPresent;
    check("RB-88",
      "기준선 R11-G v3 후보 확인 — 스냅샷 모듈이 originCorrectionId 포함 v3 봉투를 encode/decode(기존 v3 는 originCorrectionId null), R11-A 신규 파일 존재(최종 후보 트리에서 실행)",
      pass,
      { phase: PHASE, tree: TREE, v3Version: v3.__d03CorrectionHistory, v2Version: v2.__d03CorrectionHistory,
        decodedVersion: decoded3.envelopeVersion, decodedOriginCorrectionId: decoded3.originCorrectionId,
        decodedNoRowCorrectionId: decodedNoRow.originCorrectionId, filesPresent });
  }

  /* ── RB-89: R11 v3 EDIT(originCorrectionId=행 id) — check → downgrade → 구버전 표시 → restore 원본 일치 ── */
  {
    const row = await seedV3Single("RB89");
    const originalEnv = row.env;
    const before = await snapshotRows();
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const backup = bfile("rb-89.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    const preRows = await snapshotRows();
    const backupDoc = existsSync(backup) ? JSON.parse(readFileSync(backup, "utf8")) : null;
    const bRow = backupDoc?.rows?.[0] ?? null;
    const rs = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const rj = rs.json || {};
    const postRows = await snapshotRows();
    const postRow = postRows[0] ?? null;
    const decodedRestored = postRow ? decodeCorrectionHistoryRecord({ correctedExtracted: postRow.correctedExtracted, id: postRow.id }) : null;
    const described = postRow ? describeOne(postRow) : null;

    const pass = chk.code === 2 && cj.observedEnvelopeCount === 1 && cj.summary?.directEnvelopeRows === 1
      && cj.summary?.untrustedEnvelopeRows === 0 && cj.nonLegacyRows?.[0]?.kind === "downgrade_to_draft"
      && cj.dataCompatibleWithLegacyCode === false && cj.legacyCodeStartAllowed === false && compatStateOk(cj)
      && dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1 && dj.databaseChanged === true
      && dj.databaseOperationSucceeded === true && dj.dataCompatibleWithLegacyCode === true
      && dj.operationalEvidenceComplete === true && dj.operationalCutoverReady === false
      && dj.legacyCodeStartAllowed === true && dj.externalRecheck?.ok === true
      && dj.externalRecheck?.envelopesAfter === 0 && dj.externalRecheck?.identityStatus?.verdict === "MATCH" && compatStateOk(dj)
      && backupDoc?.rows?.length === 1 && bRow.action === "downgrade_to_draft" && bRow.operation === "EDIT"
      && bRow.source === "disclosure" && bRow.restoreOfCorrectionId === null
      && bRow.id === row.id && bRow.receiptNo === R1 && bRow.disclosureId === D1
      && sameJson(bRow.originalCorrectedExtracted, originalEnv) && sameJson(bRow.downgradedDraft, originalEnv.submittedDraft)
      && sameJson(bRow.originalCorrectedExtracted, before[0].correctedExtracted)
      && preRows.length === 1 && !hasEnvelopeMarker(preRows[0].correctedExtracted)
      && sameJson(preRows[0].correctedExtracted, originalEnv.submittedDraft)
      && (await envelopeCount()) === 1 // restore 완료 뒤 봉투 1건
      && rs.code === 0 && rj.commitOutcome === "COMMITTED" && rj.restoreSucceeded === true && rj.restorationVerified === true
      && rj.dbChanged === 1 && rj.databaseOperationSucceeded === true && rj.dataCompatibleWithLegacyCode === false
      && rj.legacyCodeStartAllowed === false && rj.operationalEvidenceComplete === true && rj.operationalCutoverReady === false
      && rj.reconciliationRequired === false && compatStateOk(rj)
      && sameJson(postRow.correctedExtracted, originalEnv)
      && decodedRestored?.kind === "direct" && decodedRestored?.envelopeVersion === 3
      && decodedRestored?.originCorrectionId === row.id && decodedRestored?.originReceiptNo === R1
      && decodedRestored?.originDisclosureId === D1 && decodedRestored?.operation === "EDIT"
      && described?.attributionStatus === "verified" && described?.eventRowBinding === "EXACT_ROW_ID_BOUND"
      && described?.restorable === true;
    check("RB-89",
      "R11-G v3 EDIT(행 ID 결박) — check 봉투 관찰·downgrade 백업↔행 대응·구버전 평문 초안 표시·restore 원본 봉투 완전 일치·제품 모듈 verify(EXACT_ROW_ID_BOUND) 재확인",
      PHASE === "post" ? pass : pass,
      { phase: PHASE, chk: chk.code, dg: dg.code, rs: rs.code, dgSummary: dj.summaryBefore ?? null,
        bRow: bRow ? { id: bRow.id, action: bRow.action, op: bRow.operation, source: bRow.source } : null,
        restoredVersion: decodedRestored?.envelopeVersion ?? null, restoredOriginCorrectionId: decodedRestored?.originCorrectionId ?? null,
        described: described ? { s: described.attributionStatus, b: described.eventRowBinding, r: described.restorable } : null,
        stateErrors: { chk: stateContractErrors(cj), dg: stateContractErrors(dj), rs: stateContractErrors(rj) } });
  }

  /* ── RB-90: R11 v3 RESTORE(originCorrectionId=신규 행, restoreOf=EDIT 행) — 참조 대상·계보 보존 ── */
  {
    const { a, b } = await seedV3Pair("RB90");
    const backup = bfile("rb-90.json");
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    const backupDoc = existsSync(backup) ? JSON.parse(readFileSync(backup, "utf8")) : null;
    const bRows = backupDoc?.rows ?? [];
    const preRows = await snapshotRows();
    const rs = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const rj = rs.json || {};
    const postRows = await snapshotRows();
    const dA = decodeCorrectionHistoryRecord({ correctedExtracted: postRows[0]?.correctedExtracted, id: postRows[0]?.id });
    const dB = decodeCorrectionHistoryRecord({ correctedExtracted: postRows[1]?.correctedExtracted, id: postRows[1]?.id });
    const descB = postRows.length === 2 ? describeRows([postRows[1], postRows[0]])[0] : null;

    const pass = chk.code === 2 && cj.summary?.directEnvelopeRows === 2 && cj.summary?.untrustedEnvelopeRows === 0 && compatStateOk(cj)
      && dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 2 && dj.legacyCodeStartAllowed === true && compatStateOk(dj)
      && bRows.length === 2 && bRows[0].id === a.id && bRows[1].id === b.id
      && bRows[1].operation === "RESTORE" && bRows[1].restoreOfCorrectionId === a.id
      && bRows[0].operation === "EDIT" && bRows[0].restoreOfCorrectionId === null
      && sameJson(bRows[1].originalCorrectedExtracted, b.env)
      && preRows.length === 2 && preRows.every((r) => !hasEnvelopeMarker(r.correctedExtracted))
      && sameJson(preRows[0].correctedExtracted, a.env.submittedDraft) && sameJson(preRows[1].correctedExtracted, b.env.submittedDraft)
      && rs.code === 0 && rj.commitOutcome === "COMMITTED" && rj.restored === 2 && rj.dbChanged === 2
      && rj.restorationVerified === true && rj.legacyCodeStartAllowed === false && compatStateOk(rj)
      && sameJson(postRows[0].correctedExtracted, a.env) && sameJson(postRows[1].correctedExtracted, b.env)
      && dA.kind === "direct" && dA.originCorrectionId === a.id && dA.operation === "EDIT"
      && dB.kind === "direct" && dB.originCorrectionId === b.id && dB.operation === "RESTORE" && dB.restoreOfCorrectionId === a.id
      && descB?.attributionStatus === "verified" && descB?.restorationOperation === "RESTORE"
      && descB?.restoreOfCorrectionId === a.id && descB?.eventRowBinding === "EXACT_ROW_ID_BOUND";
    check("RB-90",
      "R11-G v3 RESTORE(신규 행 ID 결박·restoreOf=이전 EDIT 행) — 다운그레이드 백업에 참조 대상·계보 보존, 복원 뒤 두 봉투 원본 일치·제품 모듈 RESTORE 계보 verified",
      pass,
      { phase: PHASE, chk: chk.code, dg: dg.code, rs: rs.code, bRows: bRows.map((x) => ({ id: x.id, op: x.operation, of: x.restoreOfCorrectionId })),
        dB: dB ? { k: dB.kind, v: dB.envelopeVersion, id: dB.originCorrectionId, op: dB.operation, of: dB.restoreOfCorrectionId } : null,
        descB: descB ? { s: descB.attributionStatus, op: descB.restorationOperation, of: descB.restoreOfCorrectionId } : null,
        stateErrors: { chk: stateContractErrors(cj), dg: stateContractErrors(dj), rs: stateContractErrors(rj) } });
  }

  /* ── RB-91: R11 v3 backfill(원천=backfill) — 원천·공시 신원 보존 ── */
  {
    await resetTable();
    const row = await insertV3Row({
      operation: "EDIT", source: "backfill", note: "RB91B",
      submittedDraft: draft("RB91 백필 초안"), afterStored: stored("RB91 백필 직후"),
    });
    const backup = bfile("rb-91.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    const backupDoc = existsSync(backup) ? JSON.parse(readFileSync(backup, "utf8")) : null;
    const bRow = backupDoc?.rows?.[0] ?? null;
    const preRow = (await snapshotRows())[0];
    const rs = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const rj = rs.json || {};
    const postRow = (await snapshotRows())[0];
    const decoded = decodeCorrectionHistoryRecord({ correctedExtracted: postRow.correctedExtracted, id: postRow.id });
    const pass = dg.code === 0 && dj.dbChanged === 1 && compatStateOk(dj)
      && bRow?.source === "backfill" && bRow?.id === row.id && sameJson(bRow.originalCorrectedExtracted, row.env)
      && !hasEnvelopeMarker(preRow.correctedExtracted) && sameJson(preRow.correctedExtracted, row.env.submittedDraft)
      && rs.code === 0 && rj.dbChanged === 1 && compatStateOk(rj)
      && sameJson(postRow.correctedExtracted, row.env)
      && decoded.kind === "direct" && decoded.envelopeVersion === 3 && decoded.source === "backfill"
      && decoded.originReceiptNo === R1 && decoded.originDisclosureId === D1 && decoded.originCorrectionId === row.id;
    check("RB-91",
      "R11-G v3 backfill 봉투 — 다운그레이드 백업 source=backfill 보존·구버전 평문 초안·복원 뒤 원천(backfill)·공시 신원·행 ID 일치",
      pass,
      { phase: PHASE, dg: dg.code, rs: rs.code, bRowSource: bRow?.source ?? null,
        decoded: decoded ? { k: decoded.kind, src: decoded.source, r: decoded.originReceiptNo, d: decoded.originDisclosureId, id: decoded.originCorrectionId } : null,
        stateErrors: { dg: stateContractErrors(dj), rs: stateContractErrors(rj) } });
  }

  /* ── RB-92: v2·v3 혼합 집합(레거시 평문 + v2 + v3 EDIT/RESTORE/backfill) — 버전별 처리 일관성 ── */
  {
    await resetTable();
    const legacyId = await insertPlainRow({ prev: { note: "S0" }, corr: { fundingAmount: 1, legacyNote: "RB92 레거시 평문" } });
    const v2env = encodeCorrectionHistoryEnvelope({
      submittedDraft: draft("RB92 v2 초안"), afterStored: stored("RB92 v2 직후"),
      source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
    });
    const v2Id = await insertRow({ prev: { note: "S0" }, corr: v2env, reason: "RB92 v2 이력" });
    const v3a = await insertV3Row({ operation: "EDIT", source: "disclosure", note: "RB92V3A" });
    const v3b = await insertV3Row({ operation: "RESTORE", source: "disclosure", note: "RB92V3B", restoreOfCorrectionId: v3a.id });
    const v3c = await insertV3Row({ operation: "EDIT", source: "backfill", note: "RB92V3C" });
    const before = await snapshotRows();
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const backup = bfile("rb-92.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    const backupDoc = existsSync(backup) ? JSON.parse(readFileSync(backup, "utf8")) : null;
    const preRows = await snapshotRows();
    const rs = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const rj = rs.json || {};
    const postRows = await snapshotRows();
    const legacyUnchanged = sameJson(preRows[0].correctedExtracted, before[0].correctedExtracted)
      && sameJson(postRows[0].correctedExtracted, before[0].correctedExtracted);
    const mirrored = [v2Id, v3a.id, v3b.id, v3c.id];
    const backupIds = (backupDoc?.rows ?? []).map((r) => r.id);
    const versions = postRows.slice(1).map((r) => decodeCorrectionHistoryRecord({ correctedExtracted: r.correctedExtracted, id: r.id })?.envelopeVersion);
    const pass = chk.code === 2 && cj.summary?.total === 5 && cj.summary?.legacyRows === 1 && cj.summary?.directEnvelopeRows === 4
      && cj.summary?.untrustedEnvelopeRows === 0 && cj.summary?.envelopeRows === 4 && compatStateOk(cj)
      && dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 4 && dj.legacyCodeStartAllowed === true && compatStateOk(dj)
      && backupDoc?.rows?.length === 4 && JSON.stringify(backupIds) === JSON.stringify(mirrored)
      && backupDoc.rows[0].originalCorrectedExtracted?.__d03CorrectionHistory === 2
      && backupDoc.rows[1].operation === "EDIT" && backupDoc.rows[2].operation === "RESTORE" && backupDoc.rows[2].restoreOfCorrectionId === v3a.id
      && backupDoc.rows[3].source === "backfill"
      && preRows.every((r) => !hasEnvelopeMarker(r.correctedExtracted))
      && sameJson(preRows[1].correctedExtracted, v2env.submittedDraft)
      && sameJson(preRows[2].correctedExtracted, v3a.env.submittedDraft)
      && sameJson(preRows[3].correctedExtracted, v3b.env.submittedDraft)
      && sameJson(preRows[4].correctedExtracted, v3c.env.submittedDraft)
      && rs.code === 0 && rj.dbChanged === 4 && compatStateOk(rj)
      && sameJson(postRows[1].correctedExtracted, v2env) && sameJson(postRows[2].correctedExtracted, v3a.env)
      && sameJson(postRows[3].correctedExtracted, v3b.env) && sameJson(postRows[4].correctedExtracted, v3c.env)
      && legacyUnchanged && (await envelopeCount()) === 4
      && JSON.stringify(versions) === JSON.stringify([2, 3, 3, 3]);
    check("RB-92",
      "v2·v3 혼합 집합(레거시 평문 1 + v2 1 + v3 EDIT/RESTORE/backfill 3) — check 집계 4, downgrade 4건만 변환·레거시 무접촉, 복원 뒤 버전별 원본 완전 일치(2/3/3/3)",
      pass,
      { phase: PHASE, chk: chk.code, summary: cj.summary ?? null, dg: dg.code, rs: rs.code,
        backupIds, mirrored, versions, legacyUnchanged, stateErrors: { chk: stateContractErrors(cj), dg: stateContractErrors(dj), rs: stateContractErrors(rj) } });
  }

  /* ── RB-93: 기존 v3(R10-G 계약 — originReceiptNo/originDisclosureId만, originCorrectionId 없음 → DISCLOSURE_SCOPE_ONLY) ── */
  {
    await resetTable();
    const row = await insertV3Row({
      operation: "EDIT", note: "RB93", omitOriginCorrectionId: true,
      submittedDraft: draft("RB93 기존v3 초안"), afterStored: stored("RB93 기존v3 직후"),
    });
    const backup = bfile("rb-93.json");
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    const preRow = (await snapshotRows())[0];
    const rs = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const rj = rs.json || {};
    const postRow = (await snapshotRows())[0];
    const decoded = decodeCorrectionHistoryRecord({ correctedExtracted: postRow.correctedExtracted, id: postRow.id });
    const described = describeOne(postRow);
    const pass = chk.code === 2 && cj.summary?.directEnvelopeRows === 1 && cj.summary?.untrustedEnvelopeRows === 0 && compatStateOk(cj)
      && dg.code === 0 && dj.dbChanged === 1 && compatStateOk(dj) && !hasEnvelopeMarker(preRow.correctedExtracted)
      && rs.code === 0 && rj.dbChanged === 1 && compatStateOk(rj) && sameJson(postRow.correctedExtracted, row.env)
      && decoded.kind === "direct" && decoded.envelopeVersion === 3 && decoded.originCorrectionId === null
      && decoded.originReceiptNo === R1 && decoded.originDisclosureId === D1
      && described?.attributionStatus === "verified" && described?.eventRowBinding === "DISCLOSURE_SCOPE_ONLY"
      && row.env.originCorrectionId === undefined;
    check("RB-93",
      "기존 v3(R10-G, 공시 출처만 결박·originCorrectionId 없음) — 신뢰되는 direct 로 처리(차단 아님), downgrade→restore 원본 일치, 제품 모듈 귀속 DISCLOSURE_SCOPE_ONLY",
      pass,
      { phase: PHASE, chk: chk.code, dg: dg.code, rs: rs.code,
        decoded: decoded ? { k: decoded.kind, v: decoded.envelopeVersion, id: decoded.originCorrectionId, r: decoded.originReceiptNo } : null,
        described: described ? { s: described.attributionStatus, b: described.eventRowBinding } : null,
        stateErrors: { chk: stateContractErrors(cj), dg: stateContractErrors(dj), rs: stateContractErrors(rj) } });
  }

  /* ── RB-94: 미확인 봉투(합성 반례) — 임의 변환 금지(기본 차단·대체 초안 없는 봉투는 강제 허용도 차단) ── */
  {
    // (a) 봉인 훼손 v3 — 기본 차단
    await resetTable();
    const good = await insertV3Row({ operation: "EDIT", note: "RB94A" });
    const tampered = JSON.parse(JSON.stringify(good.env));
    tampered.integrity = `sha256:${"0".repeat(64)}`;
    await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [good.id, JSON.stringify(tampered)]);
    const beforeA = await snapshotRows();
    const chkA = await runGuard(["--mode", "check"]);
    const cjA = chkA.json || {};
    const dgA = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-94a.json")]);
    const djA = dgA.json || {};
    const afterA = await snapshotRows();
    const aPass = chkA.code === 2 && cjA.summary?.untrustedEnvelopeRows === 1 && cjA.summary?.rollbackSafeAfterDowngrade === false
      && cjA.nonLegacyRows?.[0]?.kind === "block_untrusted" && typeof cjA.nonLegacyRows?.[0]?.issue === "string"
      && dgA.code === 3 && djA.blocked === true && djA.databaseChanged === false && djA.dbChanged === 0
      && sameJson(beforeA, afterA) && !existsSync(bfile("rb-94a.json")) && compatStateOk(djA);
    // (b) 대체 초안 없는 비신뢰 봉투 — --allow-untrusted 로도 차단
    await resetTable();
    const badId = await insertRow({ corr: { __d03CorrectionHistory: 3, submittedDraft: "not-an-object", originCorrectionId: 999, integrity: "sha256:bad" }, reason: "RB94B" });
    const beforeB = await snapshotRows();
    const dgB = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-94b.json"), "--allow-untrusted"]);
    const djB = dgB.json || {};
    const afterB = await snapshotRows();
    const bPass = dgB.code === 3 && djB.blocked === true && djB.databaseChanged === false
      && sameJson(beforeB, afterB) && !existsSync(bfile("rb-94b.json")) && compatStateOk(djB);
    check("RB-94",
      "미확인 v3 봉투(봉인 훼손·대체 초안 없는 합성 반례) — check untrusted 로 분류, downgrade 기본 rc 3 차단·DB 무변경, 대체 초안 없으면 --allow-untrusted 도 차단",
      aPass && bPass,
      { phase: PHASE, aPass, bPass, a: { chk: chkA.code, dg: dgA.code, issue: cjA.nonLegacyRows?.[0]?.issue ?? null, blocked: djA.blocked },
        b: { dg: dgB.code, blocked: djB.blocked, badId } });
  }

  /* ── RB-95: 정정 이력 행 ID 불일치(originCorrectionId ≠ 행 id) — 신뢰 오판 금지 ── */
  {
    await resetTable();
    const row = await insertV3Row({
      operation: "EDIT", note: "RB95", originCorrectionId: 999,
    });
    const described = describeOne((await snapshotRows())[0]);
    const before = await snapshotRows();
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const backup = bfile("rb-95.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    const after = await snapshotRows();
    const prePass = chk.code === 2 && cj.summary?.directEnvelopeRows === 1 && cj.summary?.untrustedEnvelopeRows === 0
      && cj.summary?.rollbackSafeAfterDowngrade === true
      && dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1
      && !hasEnvelopeMarker(after[0].correctedExtracted);
    const postPass = chk.code === 2 && cj.summary?.directEnvelopeRows === 0 && cj.summary?.untrustedEnvelopeRows === 1
      && JSON.stringify(cj.summary?.blockedRowIds) === JSON.stringify([row.id])
      && cj.summary?.rollbackSafeAfterDowngrade === false
      && cj.nonLegacyRows?.[0]?.kind === "block_untrusted" && cj.nonLegacyRows?.[0]?.issue === "ORIGIN_ROW_ID_MISMATCH"
      && stateOk(cj)
      && dg.code === 3 && dj.blocked === true && dj.databaseChanged === false && dj.dbChanged === 0 && stateOk(dj)
      && JSON.stringify(before) === JSON.stringify(after) && !existsSync(backup)
      && described?.attributionStatus === "unverified" && described?.attributionIssue === "ORIGIN_ROW_ID_MISMATCH";
    check("RB-95",
      "정정 이력 행 ID 불일치(originCorrectionId=999 ≠ 행 id) — 제품 모듈 unverified 와 동일하게 가드도 block_untrusted(ORIGIN_ROW_ID_MISMATCH) 로 차단·DB 무변경(신뢰 오판 금지)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, chk: chk.code, dg: dg.code, summary: cj.summary ?? null, issue: cj.nonLegacyRows?.[0]?.issue ?? null,
        blocked: dj.blocked ?? null, described: described ? { s: described.attributionStatus, i: described.attributionIssue } : null,
        stateErrors: stateContractErrors(cj), note: PHASE === "pre" ? "r11b-1 은 행 ID 가 다른 v3 봉투를 direct 로 믿고 downgrade 를 수행했다" : null });
    await resetTable();
  }

  /* ── RB-96: 공시 출처 불일치(originReceiptNo/originDisclosureId ≠ 행 출처) — 신뢰 오판 금지 ── */
  {
    await resetTable();
    const row = await insertV3Row({
      operation: "EDIT", note: "RB96", originReceiptNo: R2, originDisclosureId: D2,
    });
    const described = describeOne((await snapshotRows())[0]);
    const before = await snapshotRows();
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const backup = bfile("rb-96.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    const after = await snapshotRows();
    const prePass = chk.code === 2 && cj.summary?.directEnvelopeRows === 1 && cj.summary?.untrustedEnvelopeRows === 0
      && dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1 && !hasEnvelopeMarker(after[0].correctedExtracted);
    const postPass = chk.code === 2 && cj.summary?.directEnvelopeRows === 0 && cj.summary?.untrustedEnvelopeRows === 1
      && cj.summary?.rollbackSafeAfterDowngrade === false
      && cj.nonLegacyRows?.[0]?.kind === "block_untrusted" && cj.nonLegacyRows?.[0]?.issue === "ORIGIN_PROVENANCE_MISMATCH" && stateOk(cj)
      && dg.code === 3 && dj.blocked === true && dj.databaseChanged === false && stateOk(dj)
      && JSON.stringify(before) === JSON.stringify(after) && !existsSync(backup)
      && described?.attributionStatus === "unverified" && described?.attributionIssue === "ORIGIN_PROVENANCE_MISMATCH";
    check("RB-96",
      "공시 출처 불일치 v3 봉투(행은 D1/R1 인데 origin 은 D2/R2) — 제품 모듈 unverified 와 동일하게 block_untrusted(ORIGIN_PROVENANCE_MISMATCH) 차단·DB 무변경",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, chk: chk.code, dg: dg.code, summary: cj.summary ?? null, issue: cj.nonLegacyRows?.[0]?.issue ?? null,
        described: described ? { s: described.attributionStatus, i: described.attributionIssue } : null,
        note: PHASE === "pre" ? "r11b-1 은 출처가 다른 공시의 v3 봉투도 direct 로 믿고 downgrade 했다" : null });
    await resetTable();
  }

  /* ── RB-97: v3 RESTORE 계보 이상 1 — 참조 대상 행 부재(선행 id 이지만 실제 행 없음) ── */
  {
    await resetTable();
    const target = await insertV3Row({ operation: "EDIT", note: "RB97T" });
    const row = await insertV3Row({ operation: "RESTORE", note: "RB97", restoreOfCorrectionId: target.id });
    await q(`DELETE FROM ${T_NAME} WHERE id = $1`, [target.id]);
    const before = await snapshotRows();
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const backup = bfile("rb-97.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    const after = await snapshotRows();
    const prePass = dg.code === 0 && dj.commitOutcome === "COMMITTED" && !hasEnvelopeMarker(after[0].correctedExtracted);
    const postPass = chk.code === 2 && cj.summary?.untrustedEnvelopeRows === 1 && cj.summary?.directEnvelopeRows === 0
      && cj.nonLegacyRows?.[0]?.kind === "block_untrusted" && cj.nonLegacyRows?.[0]?.issue === "RESTORE_TARGET_MISSING" && stateOk(cj)
      && dg.code === 3 && dj.blocked === true && dj.databaseChanged === false && stateOk(dj)
      && JSON.stringify(before) === JSON.stringify(after) && !existsSync(backup) && row.id > target.id;
    check("RB-97",
      "v3 RESTORE 참조 대상 행 부재(restoreOfCorrectionId 가 선행 id 이나 대상 행 삭제) — block_untrusted(RESTORE_TARGET_MISSING) 차단·DB 무변경(임의 변환 금지)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, chk: chk.code, dg: dg.code, issue: cj.nonLegacyRows?.[0]?.issue ?? null, summary: cj.summary ?? null,
        note: PHASE === "pre" ? "r11b-1 은 대상 없는 RESTORE 봉투를 direct 로 믿고 downgrade 했다" : null });
    await resetTable();
  }

  /* ── RB-98: v3 RESTORE 계보 이상 2 — 타 공시 대상/비신뢰 대상/원천 불일치 ── */
  {
    const cases = {};
    // (a) 타 공시 대상
    await resetTable();
    const foreignTarget = await insertV3Row({ operation: "EDIT", source: "disclosure", disclosureId: D2, receiptNo: R2, note: "RB98-F" });
    await insertV3Row({ operation: "RESTORE", note: "RB98-A", restoreOfCorrectionId: foreignTarget.id });
    {
      const before = await snapshotRows();
      const chk = await runGuard(["--mode", "check"]); const cj = chk.json || {};
      const dg = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-98a.json")]); const dj = dg.json || {};
      const after = await snapshotRows();
      cases.foreign = {
        pass: chk.code === 2 && cj.summary?.untrustedEnvelopeRows === 1 && cj.summary?.directEnvelopeRows === 1
          && cj.nonLegacyRows?.some((x) => x.kind === "block_untrusted" && x.issue === "RESTORE_TARGET_FOREIGN_SCOPE") && stateOk(cj)
          && dg.code === 3 && dj.blocked === true && JSON.stringify(before) === JSON.stringify(after) && stateOk(dj),
        prePass: dg.code === 0 && dj.commitOutcome === "COMMITTED",
        issue: cj.nonLegacyRows?.map((x) => x.issue) ?? null, chk: chk.code, dg: dg.code,
      };
    }
    // (b) 대상이 비신뢰(레거시 평문)
    await resetTable();
    const legacyTarget = await insertPlainRow({ prev: { note: "S0" }, corr: { fundingAmount: 1, legacyNote: "RB98 레거시 대상" } });
    const restoreRowB = await insertV3Row({ operation: "RESTORE", note: "RB98-B", restoreOfCorrectionId: legacyTarget });
    {
      const chk = await runGuard(["--mode", "check"]); const cj = chk.json || {};
      const dg = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-98b.json")]); const dj = dg.json || {};
      cases.unverifiedTarget = {
        pass: chk.code === 2 && cj.summary?.untrustedEnvelopeRows === 1 && cj.nonLegacyRows?.[0]?.issue === "RESTORE_TARGET_UNVERIFIED" && stateOk(cj)
          && dg.code === 3 && dj.blocked === true && stateOk(dj) && restoreRowB.id > 0,
        prePass: dg.code === 0 && dj.commitOutcome === "COMMITTED",
        issue: cj.nonLegacyRows?.[0]?.issue ?? null, chk: chk.code, dg: dg.code,
      };
    }
    // (c) 대상은 v3 backfill 인데 RESTORE 원천은 disclosure → 원천 불일치
    await resetTable();
    const backfillTarget = await insertV3Row({ operation: "EDIT", source: "backfill", note: "RB98-C" });
    await insertV3Row({ operation: "RESTORE", source: "disclosure", note: "RB98-C2", restoreOfCorrectionId: backfillTarget.id });
    {
      const chk = await runGuard(["--mode", "check"]); const cj = chk.json || {};
      const dg = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-98c.json")]); const dj = dg.json || {};
      cases.sourceMismatch = {
        pass: chk.code === 2 && cj.summary?.untrustedEnvelopeRows === 1 && cj.summary?.directEnvelopeRows === 1
          && cj.nonLegacyRows?.some((x) => x.kind === "block_untrusted" && x.issue === "RESTORE_SOURCE_ATTRIBUTION_MISMATCH") && stateOk(cj)
          && dg.code === 3 && dj.blocked === true && stateOk(dj),
        prePass: dg.code === 0 && dj.commitOutcome === "COMMITTED",
        issue: cj.nonLegacyRows?.map((x) => x.issue) ?? null, chk: chk.code, dg: dg.code,
      };
    }
    const allPost = cases.foreign.pass && cases.unverifiedTarget.pass && cases.sourceMismatch.pass;
    const allPre = cases.foreign.prePass && cases.unverifiedTarget.prePass && cases.sourceMismatch.prePass;
    check("RB-98",
      "v3 RESTORE 계보 이상 — 타 공시 대상(RESTORE_TARGET_FOREIGN_SCOPE)·비신뢰 대상(RESTORE_TARGET_UNVERIFIED)·원천 불일치(RESTORE_SOURCE_ATTRIBUTION_MISMATCH) 전부 block_untrusted 차단",
      PHASE === "post" ? allPost : allPre,
      { phase: PHASE, cases, note: PHASE === "pre" ? "r11b-1 은 계보가 깨진 v3 RESTORE 봉투들도 direct 로 믿고 downgrade 했다" : null });
    await resetTable();
  }

  /* ══════════ EXT-R11-08 — COMMIT 성공 후 예상 외 예외 ══════════ */

  /* ── RB-99: downgrade COMMIT 확정 직후 결과 직렬화 예외(가드 무수정 preload) — pre 는 ROLLED_BACK 오분류 ── */
  {
    const { a, b } = await seedV3Pair("RB99");
    const backup = bfile("rb-99.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup], {}, { preload: PRELOAD });
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const rows = await snapshotRows();
    const dbChangedActually = rows.length === 2 && rows.every((x) => !hasEnvelopeMarker(x.correctedExtracted));
    const prePass = r.code === 1 && j.commitOutcome === "ROLLED_BACK" && j.databaseChanged === false && j.dbChanged === 0
      && dbChangedActually && envelopes === 0;
    const postPass = r.code === 6 && j.commitOutcome === "COMMITTED" && j.commitResponseReceived === true
      && j.databaseChanged === true && j.dbChanged === 2 && j.databaseOperationSucceeded === true
      && j.dataCompatibleWithLegacyCode === null && j.operationalEvidenceComplete === false
      && j.commitRecordDurable === false && j.legacyCodeStartAllowed === false && j.rollbackAllowed === false
      && j.operationalCutoverReady === false && j.operationalCutoverComplete === false && j.operationalCutoverPrerequisitesMet === false
      && j.reconciliationRequired === true && j.code === "POST_COMMIT_PROCESSING_FAILED" && j.postCommitFailure === true
      && j.exitCodeMeaning === "COMMITTED_POST_COMMIT_PROCESSING_FAILED"
      && j.reconciliation?.apparentState === "COMMITTED" && j.reconciliation?.envelopesAfter === 0
      && dbChangedActually && envelopes === 0 && stateOk(j);
    check("RB-99",
      "EXT-R11-08 downgrade — COMMIT 응답 수신(확정) 뒤 결과 직렬화 예외가 나도 ROLLED_BACK(databaseChanged=false) 으로 오분류하지 않고 COMMITTED·databaseChanged=true·dbChanged=2·운영증거 미완성·재대조 필요·rc 6",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, databaseChanged: j.databaseChanged ?? null,
        dbChanged: j.dbChanged ?? null, codeField: j.code ?? null, reconciliation: j.reconciliation?.apparentState ?? null,
        envelopes, dbChangedActually, stateErrors: stateContractErrors(j), ids: { a: a.id, b: b.id },
        note: PHASE === "pre" ? "r11b-1 은 COMMIT 응답 수신 뒤 예외를 ROLLED_BACK·databaseChanged=false·dbChanged=0 으로 보고했다(실제 DB 는 커밋됨)" : null });
  }

  /* ── RB-100: downgrade COMMIT 확정 직후 내부 후처리 예외(주입 토큰) — r12b-1 표적 ── */
  {
    const { a, b } = await seedV3Pair("RB100");
    const backup = bfile("rb-100.json");
    const r = await runGuard(["--mode", "downgrade", "--backup", backup], { ROLLBACK_GUARD_TEST_FAULT: "post-commit-assemble-fail" });
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const recordExists = existsSync(`${backup}.committed.json`);
    const prePass = r.code === 0 && j.commitOutcome === "COMMITTED" && envelopes === 0; // r11b-1 에는 토큰이 없어 정상 경로
    const postPass = r.code === 6 && j.commitOutcome === "COMMITTED" && j.databaseChanged === true && j.dbChanged === 2
      && j.databaseOperationSucceeded === true && j.operationalEvidenceComplete === false && j.legacyCodeStartAllowed === false
      && j.reconciliationRequired === true && j.code === "POST_COMMIT_PROCESSING_FAILED"
      && j.reconciliation?.apparentState === "COMMITTED" && envelopes === 0 && recordExists === false && stateOk(j);
    check("RB-100",
      "EXT-R11-08 downgrade 내부 후처리 예외(주입: post-commit-assemble-fail) — COMMITTED·databaseChanged=true·rc 6·재대조 COMMITTED·완료 기록 미생성·기동 불허",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, commitOutcome: j.commitOutcome ?? null, dbChanged: j.dbChanged ?? null,
        codeField: j.code ?? null, reconciliation: j.reconciliation?.apparentState ?? null, envelopes, recordExists,
        stateErrors: stateContractErrors(j), ids: { a: a.id, b: b.id } });
  }

  /* ── RB-101: restore-backup COMMIT 확정 직후 결과 직렬화 예외 — pre 는 ROLLED_BACK 오분류 ── */
  {
    const { a, b } = await seedV3Pair("RB101");
    const backup = bfile("rb-101.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup], {}, { preload: PRELOAD });
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const dbActuallyRestored = envelopes === 2;
    const prePass = dg.code === 0 && r.code === 1 && j.commitOutcome === "ROLLED_BACK" && j.databaseChanged === false
      && j.restored === 0 && dbActuallyRestored;
    const postPass = dg.code === 0 && r.code === 6 && j.commitOutcome === "COMMITTED" && j.commitResponseReceived === true
      && j.databaseChanged === true && j.dbChanged === 2 && j.restored === 2 && j.restoredCount === 2
      && j.databaseOperationSucceeded === true && j.dataCompatibleWithLegacyCode === null
      && j.operationalEvidenceComplete === false && j.legacyCodeStartAllowed === false && j.rollbackAllowed === false
      && j.operationalCutoverReady === false && j.operationalCutoverComplete === false && j.operationalCutoverPrerequisitesMet === false
      && j.reconciliationRequired === true && j.code === "POST_COMMIT_PROCESSING_FAILED" && j.postCommitFailure === true
      && j.exitCodeMeaning === "COMMITTED_POST_COMMIT_PROCESSING_FAILED"
      && j.reconciliation?.apparentState === "COMMITTED" && j.reconciliation?.envelopesAfter === 2
      && dbActuallyRestored && stateOk(j);
    check("RB-101",
      "EXT-R11-08 restore-backup — COMMIT 확정 뒤 결과 직렬화 예외가 나도 ROLLED_BACK 으로 오분류하지 않고 COMMITTED·databaseChanged=true·restored=2·재대조 필요·rc 6",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, dg: dg.code, code: r.code, commitOutcome: j.commitOutcome ?? null, databaseChanged: j.databaseChanged ?? null,
        restored: j.restored ?? null, dbChanged: j.dbChanged ?? null, reconciliation: j.reconciliation?.apparentState ?? null,
        envelopes, stateErrors: stateContractErrors(j), ids: { a: a.id, b: b.id },
        note: PHASE === "pre" ? "r11b-1 은 restore 완료(DB 봉투 2건 복원) 뒤 예외를 ROLLED_BACK·restored=0·databaseChanged=false 로 보고했다" : null });
  }

  /* ── RB-102: restore-backup COMMIT 확정 직후 내부 후처리 예외(주입 토큰) ── */
  {
    const { a, b } = await seedV3Pair("RB102");
    const backup = bfile("rb-102.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const r = await runGuard(["--mode", "restore-backup", "--backup", backup], { ROLLBACK_GUARD_TEST_FAULT: "post-commit-assemble-fail" });
    const j = r.json || {};
    const envelopes = await envelopeCount();
    const prePass = dg.code === 0 && r.code === 0 && j.commitOutcome === "COMMITTED" && envelopes === 2;
    const postPass = dg.code === 0 && r.code === 6 && j.commitOutcome === "COMMITTED" && j.databaseChanged === true
      && j.restored === 2 && j.dbChanged === 2 && j.databaseOperationSucceeded === true
      && j.operationalEvidenceComplete === false && j.legacyCodeStartAllowed === false
      && j.reconciliationRequired === true && j.code === "POST_COMMIT_PROCESSING_FAILED"
      && j.reconciliation?.apparentState === "COMMITTED" && envelopes === 2 && stateOk(j);
    check("RB-102",
      "EXT-R11-08 restore-backup 내부 후처리 예외(주입) — COMMITTED·restored=2·rc 6·재대조 COMMITTED·기동 불허",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, dg: dg.code, code: r.code, commitOutcome: j.commitOutcome ?? null, restored: j.restored ?? null,
        codeField: j.code ?? null, reconciliation: j.reconciliation?.apparentState ?? null, envelopes,
        stateErrors: stateContractErrors(j), ids: { a: a.id, b: b.id } });
  }

  /* ── RB-103: COMMIT_ATTEMPTED/OUTCOME_UNKNOWN 계약 유지 — rc 5·databaseChanged=null·stateOk ── */
  {
    // (a) downgrade: 서버 COMMIT 은 실행됐지만 클라이언트 응답 유실(ECONNRESET) → UNKNOWN → 재대조 COMMITTED
    const { a, b } = await seedV3Pair("RB103");
    const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-103.json")],
      { R10C_COMMIT_FAULT_CODE: "ECONNRESET", R10C_COMMIT_FAULT_MODE: "after" }, { pgModule: MOCK_PKG });
    const j = r.json || {};
    const dgCore = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null
      && j.reconciliationRequired === true && j.databaseOperationSucceeded === null
      && j.operationalEvidenceComplete === false && j.legacyCodeStartAllowed === false
      && j.operationalCutoverReady === false && j.reconciliation?.apparentState === "COMMITTED";
    const dgPass = dgCore && (PHASE !== "post" || stateOk(j));
    // (b) restore: 동일
    const { a: a2, b: b2 } = await seedV3Pair("RB103R");
    const bk = bfile("rb-103r.json");
    const d2 = await runGuard(["--mode", "downgrade", "--backup", bk]);
    const r2 = await runGuard(["--mode", "restore-backup", "--backup", bk],
      { R10C_COMMIT_FAULT_CODE: "ECONNRESET", R10C_COMMIT_FAULT_MODE: "after" }, { pgModule: MOCK_PKG });
    const j2 = r2.json || {};
    const rsCore = d2.code === 0 && r2.code === 5 && j2.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
      && j2.databaseChanged === null && j2.reconciliationRequired === true
      && j2.databaseOperationSucceeded === null
      && j2.operationalEvidenceComplete === false && j2.legacyCodeStartAllowed === false
      && j2.reconciliation?.apparentState === "COMMITTED";
    // pre(r11b-1) restore OUTCOME_UNKNOWN 분기는 databaseOperationSucceeded 키 자체가 없으므로(EXT-R11-09 결함) 핵심 의미만 본다.
    const rsPreCore = d2.code === 0 && r2.code === 5 && j2.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
      && j2.databaseChanged === null && j2.reconciliationRequired === true && j2.legacyCodeStartAllowed === false
      && j2.reconciliation?.apparentState === "COMMITTED";
    const rsPass = (PHASE === "post" ? rsCore : (rsCore || rsPreCore)) && (PHASE !== "post" || stateOk(j2));
    check("RB-103",
      "COMMIT 응답 유실(OUTCOME_UNKNOWN) 계약 유지 — downgrade·restore 모두 rc 5·databaseChanged=null·reconciliationRequired=true·기동 불허·상태 필수 키 완비",
      dgPass && rsPass,
      { phase: PHASE, dg: { code: r.code, outcome: j.commitOutcome ?? null, changed: j.databaseChanged ?? null, recon: j.reconciliation?.apparentState ?? null, errors: stateContractErrors(j) },
        rs: { code: r2.code, outcome: j2.commitOutcome ?? null, changed: j2.databaseChanged ?? null, recon: j2.reconciliation?.apparentState ?? null, errors: stateContractErrors(j2) },
        ids: { a: a.id, a2: a2.id } });
  }

  /* ══════════ EXT-R11-09 — 상태 필드 계약(필수 키·3값 판정) ══════════ */

  /* ── RB-104: 진입·백업 검증 실패 분기(12종) — 전 분기 상태 필수 키·3값 도메인 ── */
  {
    await resetTable();
    // 유효한 백업 하나를 만들어 두고 변조 케이스에 사용
    const base = await insertV3Row({ operation: "EDIT", note: "RB104" });
    const goodBackup = bfile("rb-104-good.json");
    await runGuard(["--mode", "downgrade", "--backup", goodBackup]);
    const goodText = readFileSync(goodBackup, "utf8");
    const goodDoc = JSON.parse(goodText);
    const writeMutated = (name, mutate) => {
      const doc = JSON.parse(JSON.stringify(goodDoc));
      delete doc.sha256;
      mutate(doc);
      const payloadText = JSON.stringify(doc);
      const sha = sha256Hex(payloadText);
      const path = bfile(name);
      writeFileSync(path, JSON.stringify({ ...doc, sha256: sha }));
      return path;
    };
    const cases = {};
    const record = (key, r, expectCode, expectOutcome) => {
      const j = r.json || {};
      const errors = stateContractErrors(j);
      cases[key] = { code: r.code, outcome: j.commitOutcome ?? null, errors, ok: errors.length === 0 && r.code === expectCode && j.commitOutcome === expectOutcome };
    };
    // downgrade: --backup 없음
    record("dgNoBackup", await runGuard(["--mode", "downgrade"]), 1, "NOT_STARTED");
    // restore: --backup 없음 / 읽기 불가 / 미지원 버전 / sha 불일치 / rows 없음 / 행 지문 불일치 / 초안 지문 불일치
    record("rsNoBackup", await runGuard(["--mode", "restore-backup"]), 1, "NOT_STARTED");
    record("rsUnreadable", await runGuard(["--mode", "restore-backup", "--backup", bfile("rb-104-missing.json")]), 1, "NOT_STARTED");
    const v1Path = bfile("rb-104-v1.json");
    { const d = { version: 1, rows: [] }; writeFileSync(v1Path, JSON.stringify({ ...d, sha256: sha256Hex(JSON.stringify(d)) })); }
    record("rsVersion", await runGuard(["--mode", "restore-backup", "--backup", v1Path]), 4, "NOT_STARTED");
    const shaBadPath = bfile("rb-104-shabad.json");
    writeFileSync(shaBadPath, JSON.stringify({ ...goodDoc, sha256: "0".repeat(64) }));
    record("rsShaMismatch", await runGuard(["--mode", "restore-backup", "--backup", shaBadPath]), 1, "NOT_STARTED");
    const rowsBadPath = writeMutated("rb-104-rowsbad.json", (d) => { d.rows = "not-array"; });
    record("rsRowsMissing", await runGuard(["--mode", "restore-backup", "--backup", rowsBadPath]), 1, "NOT_STARTED");
    const rowFpPath = writeMutated("rb-104-rowfp.json", (d) => { d.rows[0].originalRowFingerprint = "0".repeat(64); });
    record("rsRowFingerprint", await runGuard(["--mode", "restore-backup", "--backup", rowFpPath]), 1, "NOT_STARTED");
    const draftFpPath = writeMutated("rb-104-draftfp.json", (d) => { d.rows[0].downgradedDraftFingerprint = "0".repeat(64); });
    record("rsDraftFingerprint", await runGuard(["--mode", "restore-backup", "--backup", draftFpPath]), 1, "NOT_STARTED");
    // 알 수 없는 모드
    record("unknownMode", await runGuard(["--mode", "bogus-mode"]), 1, "NOT_STARTED");

    const keys = Object.keys(cases);
    const postPass = keys.every((k) => cases[k].ok);
    const prePass = keys.some((k) => cases[k].errors.length > 0);
    check("RB-104",
      "EXT-R11-09 진입·백업 검증 실패 9분기(downgrade --backup 누락·restore 누락/불가/버전/sha/rows/행지문/초안지문/알 수 없는 모드) — 전 분기 상태 필수 키·3값 도메인·operationalCutoverReady=false 충족",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, cases, ids: base.id });
  }

  /* ── RB-105: downgrade 비변경·오류·예외 분기 — 상태 계약 ── */
  {
    const cases = {};
    const see = async (key, r, expectCode, expectOutcome) => {
      const j = r.json || {};
      const errors = stateContractErrors(j);
      cases[key] = { code: r.code, outcome: j.commitOutcome ?? null, errors, dbOp: j.databaseOperationSucceeded,
        compat: j.dataCompatibleWithLegacyCode, changed: j.databaseChanged, start: j.legacyCodeStartAllowed,
        ok: errors.length === 0 && r.code === expectCode && j.commitOutcome === expectOutcome };
      return j;
    };
    // (1) TARGET_TABLE_ABSENT
    await resetTable();
    await insertV3Row({ operation: "EDIT", note: "RB105-1" });
    try {
      await q(`ALTER TABLE ${T_NAME} RENAME TO ${T_NAME}_r12b_hidden`);
      await see("targetTableAbsent", await runGuard(["--mode", "downgrade", "--backup", bfile("rb-105-1.json")]), 4, "NOT_STARTED");
    } finally {
      await q(`ALTER TABLE ${T_NAME}_r12b_hidden RENAME TO ${T_NAME}`);
    }
    // (2) 필수 열 누락
    await resetTable();
    await insertV3Row({ operation: "EDIT", note: "RB105-2" });
    try {
      await q(`ALTER TABLE ${T_NAME} RENAME COLUMN reason TO reason_r12b_tmp`);
      await see("missingColumns", await runGuard(["--mode", "downgrade", "--backup", bfile("rb-105-2.json")]), 1, "NOT_STARTED");
    } finally {
      await q(`ALTER TABLE ${T_NAME} RENAME COLUMN reason_r12b_tmp TO reason`);
    }
    // (3) 락 이후 신원 변동
    await resetTable();
    await insertV3Row({ operation: "EDIT", note: "RB105-3" });
    await see("identityChanged", await runGuard(["--mode", "downgrade", "--backup", bfile("rb-105-3.json")],
      { ROLLBACK_GUARD_TEST_FAULT: "identity-drift-after-lock" }), 4, "NOT_STARTED");
    // (4) 환경 신원 미입증(pg_control_system 실패)
    await resetTable();
    await insertV3Row({ operation: "EDIT", note: "RB105-4" });
    await see("envIdentityUnproven", await runGuard(["--mode", "downgrade", "--backup", bfile("rb-105-4.json")],
      { R10C_ENV_IDENTITY_FAULT: "all" }, { pgModule: MOCK_PKG }), 4, "NOT_STARTED");
    // (5) 비신뢰 봉투 차단
    await resetTable();
    await insertRow({ corr: { __d03CorrectionHistory: 3, submittedDraft: "bad" }, reason: "RB105-5" });
    await see("blockedUntrusted", await runGuard(["--mode", "downgrade", "--backup", bfile("rb-105-5.json")]), 3, "NOT_STARTED");
    // (6) 변경 대상 0건(레거시만)
    await resetTable();
    await insertPlainRow({ prev: { note: "S0" }, corr: { fundingAmount: 1, legacyNote: "RB105 레거시" } });
    const jNoop = await see("noChangeLegacyOnly", await runGuard(["--mode", "downgrade", "--backup", bfile("rb-105-6.json")]), 0, "NOT_STARTED");
    cases.noChangeLegacyOnly.semanticOk = jNoop.databaseOperationSucceeded === true && jNoop.dataCompatibleWithLegacyCode === true
      && jNoop.operationalEvidenceComplete === true && jNoop.legacyCodeStartAllowed === true
      && jNoop.databaseChanged === false && jNoop.operationalCutoverReady === false;
    // (7) 백업 실패(fsync)
    await resetTable();
    await insertV3Row({ operation: "EDIT", note: "RB105-7" });
    await see("backupFsyncFail", await runGuard(["--mode", "downgrade", "--backup", bfile("rb-105-7.json")],
      { ROLLBACK_GUARD_TEST_FAULT: "backup-fsync-fail" }), 1, "ROLLED_BACK");
    // (8) COMMIT 전 예외(트리거 UPDATE 예외) → ROLLED_BACK rc 1
    await resetTable();
    await insertV3Row({ operation: "EDIT", note: "RB105-8" });
    await q(`CREATE OR REPLACE FUNCTION r12b_guard_fn() RETURNS trigger LANGUAGE plpgsql AS $$
             BEGIN RAISE EXCEPTION 'r12b injected pre-commit runtime failure' USING ERRCODE = 'P0001'; END $$`);
    await q("CREATE TRIGGER r12b_guard_trg BEFORE UPDATE ON dart_disclosure_extraction_corrections FOR EACH ROW EXECUTE FUNCTION r12b_guard_fn()");
    const before8 = await snapshotRows();
    const j8 = await see("preCommitException", await runGuard(["--mode", "downgrade", "--backup", bfile("rb-105-8.json")]), 1, "ROLLED_BACK");
    const after8 = await snapshotRows();
    cases.preCommitException.unchanged = JSON.stringify(before8) === JSON.stringify(after8) && j8.databaseChanged === false;
    // (9) 외부 재확인 실패(스냅샷 설정 관측 불일치) → COMMITTED_RECHECK_FAILED rc 5
    await resetTable();
    await insertV3Row({ operation: "EDIT", note: "RB105-9" });
    await see("recheckFailed", await runGuard(["--mode", "downgrade", "--backup", bfile("rb-105-9.json")],
      { R11B_SNAPSHOT_SETTINGS_MODE: "wrong_isolation" }, { pgModule: MOCK_PKG }), 5, "COMMITTED_RECHECK_FAILED");
    // (10) COMMIT 서버 거부(지연 제약) → ROLLED_BACK rc 1
    await resetTable();
    await insertV3Row({ operation: "EDIT", note: "RB105-10", submittedDraft: draft("RB105-10 초안", { fkProbe: 999999 }) });
    // FK 트리거 준비
    await q("DROP TRIGGER IF EXISTS r12b_guard_trg ON dart_disclosure_extraction_corrections");
    await q("DROP FUNCTION IF EXISTS r12b_guard_fn()");
    await q("ALTER TABLE dart_disclosure_extraction_corrections ADD COLUMN fk_probe integer");
    await q(`CREATE OR REPLACE FUNCTION r12b_guard_fn() RETURNS trigger LANGUAGE plpgsql AS $$
             BEGIN
               IF NEW.corrected_extracted ? '__d03CorrectionHistory' THEN NEW.fk_probe := NULL;
               ELSE NEW.fk_probe := (NEW.corrected_extracted->>'fkProbe')::integer; END IF;
               RETURN NEW;
             END $$`);
    await q("CREATE TRIGGER r12b_guard_trg BEFORE UPDATE ON dart_disclosure_extraction_corrections FOR EACH ROW EXECUTE FUNCTION r12b_guard_fn()");
    try {
      await q("ALTER TABLE dart_disclosure_extraction_corrections DROP CONSTRAINT IF EXISTS r12b_fk_guard");
      await q("ALTER TABLE dart_disclosure_extraction_corrections ADD CONSTRAINT r12b_fk_guard FOREIGN KEY (fk_probe) REFERENCES dart_disclosures(id) DEFERRABLE INITIALLY DEFERRED");
      await see("commitRejected", await runGuard(["--mode", "downgrade", "--backup", bfile("rb-105-10.json")]), 1, "ROLLED_BACK");
    } finally {
      await resetTable();
      await q("ALTER TABLE dart_disclosure_extraction_corrections DROP COLUMN IF EXISTS fk_probe");
      await q("ALTER TABLE dart_disclosure_extraction_corrections DROP CONSTRAINT IF EXISTS r12b_fk_guard");
    }

    const keys = Object.keys(cases);
    const postPass = keys.every((k) => cases[k].ok !== false) && cases.preCommitException.unchanged === true
      && (cases.noChangeLegacyOnly.semanticOk === true || PHASE === "pre");
    const preSubset = ["missingColumns", "identityChanged", "noChangeLegacyOnly", "backupFsyncFail", "preCommitException"];
    const prePass = preSubset.some((k) => (cases[k]?.errors?.length ?? 0) > 0);
    check("RB-105",
      "EXT-R11-09 downgrade 비변경·오류·예외 10분기(테이블 부재·열 누락·락후 변동·신원 미입증·비신뢰 차단·변경 0건·백업 실패·COMMIT 전 예외·재확인 실패·COMMIT 서버 거부) — 상태 필수 키·3값 도메인·불변식 충족",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, cases });
  }

  /* ── RB-106: restore-backup 오류·예외·비변경 분기 — 상태 계약 ── */
  {
    const cases = {};
    const see = async (key, r, expectCode, expectOutcome) => {
      const j = r.json || {};
      const errors = stateContractErrors(j);
      cases[key] = { code: r.code, outcome: j.commitOutcome ?? null, errors, dbOp: j.databaseOperationSucceeded,
        compat: j.dataCompatibleWithLegacyCode, changed: j.databaseChanged, start: j.legacyCodeStartAllowed,
        ok: errors.length === 0 && r.code === expectCode && j.commitOutcome === expectOutcome };
      return j;
    };
    // 유효 백업 생성 헬퍼
    const makeBackup = async (prefix) => {
      const p = await seedV3Pair(prefix);
      const bk = bfile(`${prefix}.json`);
      const d = await runGuard(["--mode", "downgrade", "--backup", bk]);
      return { ...p, backup: bk, dgCode: d.code };
    };
    // (1) 신원 불일치(환경 라벨)
    {
      const { backup } = await makeBackup("rb-106-1");
      await see("identityMismatch", await runGuard(["--mode", "restore-backup", "--backup", backup, "--environment", "ENV-OTHER"]), 4, "NOT_STARTED");
    }
    // (2) 테이블 부재
    {
      const { backup } = await makeBackup("rb-106-2");
      try {
        await q(`ALTER TABLE ${T_NAME} RENAME TO ${T_NAME}_r12b_hidden`);
        await see("targetTableAbsent", await runGuard(["--mode", "restore-backup", "--backup", backup]), 4, "NOT_STARTED");
      } finally { await q(`ALTER TABLE ${T_NAME}_r12b_hidden RENAME TO ${T_NAME}`); }
    }
    // (3) 락 후 신원 변동
    {
      const { backup } = await makeBackup("rb-106-3");
      await see("identityChanged", await runGuard(["--mode", "restore-backup", "--backup", backup],
        { ROLLBACK_GUARD_TEST_FAULT: "identity-drift-after-lock" }), 4, "NOT_STARTED");
    }
    // (4) 환경 신원 미입증
    {
      const { backup } = await makeBackup("rb-106-4");
      await see("envIdentityUnproven", await runGuard(["--mode", "restore-backup", "--backup", backup],
        { R10C_ENV_IDENTITY_FAULT: "all" }, { pgModule: MOCK_PKG }), 4, "NOT_STARTED");
    }
    // (5) 복원 전제 실패(예상 밖 현재값)
    {
      const { backup, a } = await makeBackup("rb-106-5");
      await q(`UPDATE ${T_NAME} SET corrected_extracted = '{"unexpected":true}'::jsonb WHERE id = $1`, [a.id]);
      await see("preconditionFailed", await runGuard(["--mode", "restore-backup", "--backup", backup]), 4, "NOT_STARTED");
    }
    // (6) 부분 복원 상태(--allow-resume 없음)
    {
      const { backup, a } = await makeBackup("rb-106-6");
      await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [a.id, JSON.stringify(a.env)]);
      await see("partialRestoreState", await runGuard(["--mode", "restore-backup", "--backup", backup]), 4, "NOT_STARTED");
    }
    // (7) 멱등 no-op(이미 전건 복원됨)
    {
      const { backup } = await makeBackup("rb-106-7");
      const first = await runGuard(["--mode", "restore-backup", "--backup", backup]);
      const j = await see("idempotentNoop", await runGuard(["--mode", "restore-backup", "--backup", backup]), 0, "NOT_STARTED");
      cases.idempotentNoop.semanticOk = first.code === 0 && j.idempotentNoop === true && j.databaseOperationSucceeded === true
        && j.dataCompatibleWithLegacyCode === false && j.operationalEvidenceComplete === true
        && j.legacyCodeStartAllowed === false && j.databaseChanged === false && j.operationalCutoverReady === false;
    }
    // (8) COMMIT 전 예외(트리거 UPDATE 예외) → ROLLED_BACK rc 1
    {
      const { backup } = await makeBackup("rb-106-8");
      await q("DROP TRIGGER IF EXISTS r12b_guard_trg ON dart_disclosure_extraction_corrections");
      await q("DROP FUNCTION IF EXISTS r12b_guard_fn()");
      await q(`CREATE OR REPLACE FUNCTION r12b_guard_fn() RETURNS trigger LANGUAGE plpgsql AS $$
               BEGIN RAISE EXCEPTION 'r12b injected restore pre-commit failure' USING ERRCODE = 'P0001'; END $$`);
      await q("CREATE TRIGGER r12b_guard_trg BEFORE UPDATE ON dart_disclosure_extraction_corrections FOR EACH ROW EXECUTE FUNCTION r12b_guard_fn()");
      const before = await snapshotRows();
      await see("preCommitException", await runGuard(["--mode", "restore-backup", "--backup", backup]), 1, "ROLLED_BACK");
      const after = await snapshotRows();
      cases.preCommitException.unchanged = JSON.stringify(before) === JSON.stringify(after);
      await resetTable();
    }
    // (9) 외부 재확인 실패 → COMMITTED_RECHECK_FAILED rc 5
    {
      const { backup } = await makeBackup("rb-106-9");
      await see("recheckFailed", await runGuard(["--mode", "restore-backup", "--backup", backup],
        { R11B_SNAPSHOT_SETTINGS_MODE: "wrong_isolation" }, { pgModule: MOCK_PKG }), 5, "COMMITTED_RECHECK_FAILED");
    }

    const keys = Object.keys(cases);
    const postPass = keys.every((k) => cases[k].ok !== false) && cases.preCommitException.unchanged === true
      && (cases.idempotentNoop.semanticOk === true || PHASE === "pre");
    const preSubset = ["identityMismatch", "identityChanged", "preconditionFailed", "partialRestoreState", "preCommitException", "recheckFailed"];
    const prePass = preSubset.some((k) => (cases[k]?.errors?.length ?? 0) > 0);
    check("RB-106",
      "EXT-R11-09 restore-backup 오류·예외·비변경 9분기(신원 불일치·테이블 부재·락후 변동·신원 미입증·전제 실패·부분 복원·멱등 no-op·COMMIT 전 예외·재확인 실패) — 상태 필수 키·3값 도메인·불변식 충족",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, cases });
  }

  const results = {
    phase: PHASE, guard: GUARD, guardSha256: existsSync(GUARD) ? sha256Hex(readFileSync(GUARD, "utf8")) : null,
    modulePath: `${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`,
    startedAt: new Date().toISOString(), checks,
  };
  results.summary = {
    total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length,
    failed: checks.filter((c) => !c.pass).map((c) => c.id),
  };
  writeFileSync(`${OUT_DIR}/r12b-rb.json`, JSON.stringify(results, null, 2) + "\n");
  for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 1500)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
  process.exit(results.summary.fail === 0 ? 0 : 1);
}

await main().catch(async (error) => {
  try { await q("DROP TRIGGER IF EXISTS r12b_guard_trg ON dart_disclosure_extraction_corrections"); } catch {}
  try { writeFileSync(`${OUT_DIR}/r12b-rb.json`, JSON.stringify({ summary: { error: String(error && error.stack) }, checks }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
}).finally(async () => { try { await client?.end(); } catch {} });
