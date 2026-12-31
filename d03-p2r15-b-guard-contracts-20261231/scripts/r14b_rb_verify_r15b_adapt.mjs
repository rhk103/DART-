// D-03 P2-R14-B — EXT-R13-05 · EXT-R13-06 · EXT-R13-07 · EXT-R13-08 · EXT-R13-09 표적 시험 RB-120~145
//   EXT-R13-05 : 형상(shape)과 원천 귀속(provenance) 2축 분리 — 동일 행 복합(손상+출처 충돌/미입증/미지원/링크 오류) 강제 격리
//   EXT-R13-06 : downgrade·restore 트랜잭션 내부 변경 후 물리 행 신원·행 수 재대조 → 불일치 시 같은 트랜잭션에서 전체 원복
//   EXT-R13-07 : applyStateContract 의미 불변식 강제(모순 boolean·COMMIT 상태별 사실·rc 0 미해결 재대조 금지) + 위반 시 rc 0 금지
//   EXT-R13-08 : 정상 무변경(no-op)·조회와 실제 변경의 의미 분리(writeRequired·commitConfirmed 추가, 기존 호환 유지)
//   EXT-R13-09 : 결과 JSON 전달 축(resultDelivery)·전용 fallback O_EXCL·충돌 금지·벽시계 마감·전달 전면 실패 시 rc 7 (OUT-01~10 = RB-134~143)
//   env: DATABASE_URL · R2B_TREE · R2B_OUT_DIR · R10C_GUARD (가드 경로) · R10C_PHASE (pre|post)
//   pre  = r13b-1 기준선(sha 49eeea79…) — 결함 재현 / post = r14b-1 — 전건 PASS 확인
//   실 PG18.7(127.0.0.1:55476) · R13-G v3 최종 후보 트리의 dist/lib/correction-history-snapshot.mjs(v3) 사용
import { createHash } from "node:crypto";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { closeSync, existsSync, mkdirSync, openSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const GUARD = process.env.R10C_GUARD;
const PHASE = process.env.R10C_PHASE || "post";
const SCRIPTS = process.env.R2B_SCRIPTS || `${OUT_DIR.replace(/\/results\/[^/]+$/, "")}/scripts`;
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const PRODUCT_MODULE = `${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`;
const PRODUCT_URL = pathToFileURL(PRODUCT_MODULE).href;
const snap = await import(PRODUCT_URL);
const { encodeCorrectionHistoryEnvelope, decodeCorrectionHistoryRecord } = snap;

const TMP = `${OUT_DIR}/rb-tmp`;
const MOCK_DIR = `${OUT_DIR}/mockpg-r14b`;
const MOCK_PKG = `${MOCK_DIR}/package.json`;
const REAL_PG = requireFromTree.resolve("pg");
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

/** EXT-R11-09 상태 필드 계약 + EXT-R13-07·08·09 신규 불변식 검사(post 전용). */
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
  if (PHASE === "post") {
    if (j.stateContractValid !== true) errors.push(`stateContractValid:${JSON.stringify(j.stateContractValid)}`);
    if (Array.isArray(j.stateContractViolations) && j.stateContractViolations.length > 0) errors.push(`stateContractViolations:${j.stateContractViolations.join(",")}`);
    if (typeof j.writeRequired !== "boolean") errors.push(`writeRequired:${JSON.stringify(j.writeRequired)}`);
    if (!(j.commitConfirmed === true || j.commitConfirmed === false || j.commitConfirmed === null)) errors.push(`commitConfirmed:${JSON.stringify(j.commitConfirmed)}`);
    if (j.reconciliationRequired !== j.operatorInterventionRequired) errors.push("reconciliationRequired!=operatorInterventionRequired");
    if (j.operatorInterventionRequired !== (j.databaseReconciliationRequired === true || j.evidenceRepairRequired === true)) errors.push("operatorInterventionRequired!=derived");
    const conf = j.commitOutcome === "COMMITTED" || j.commitOutcome === "COMMITTED_RECHECK_FAILED";
    if (conf && j.commitConfirmed !== true) errors.push("commitConfirmed:not-true-on-committed");
    if (j.commitOutcome === "NOT_STARTED" && !(j.writeRequired === false && j.commitConfirmed === null)) errors.push("not-started:writeRequired/commitConfirmed");
    if (j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && !(j.writeRequired === true && j.commitConfirmed === null)) errors.push("unknown:writeRequired/commitConfirmed");
    if (j.commitOutcome === "ROLLED_BACK" && !(j.writeRequired === true && j.commitConfirmed === false)) errors.push("rolled-back:writeRequired/commitConfirmed");
    if (typeof j.runId !== "string" || j.runId.length === 0) errors.push("runId:missing");
    if (!j.resultDelivery || typeof j.resultDelivery !== "object" || j.resultDelivery.runId !== j.runId) errors.push("resultDelivery.runId:mismatch");
  }
  return errors;
}
const stateOk = (j) => stateContractErrors(j).length === 0;
const compatStateOk = (j) => PHASE !== "post" || stateOk(j);

function ensureMockPg() {
  mkdirSync(`${MOCK_DIR}/node_modules/pg`, { recursive: true });
  writeFileSync(MOCK_PKG, JSON.stringify({ name: "r14b-mockpg", version: "1.0.0" }) + "\n");
  const code = [
    '"use strict";',
    `const realPg = require(${JSON.stringify(REAL_PG)});`,
    "let mainAssigned = false;",
    "class Client extends realPg.Client {",
    "  constructor(config) {",
    "    super(config);",
    "    this.__r14bMain = !mainAssigned;",
    "    mainAssigned = true;",
    "  }",
    "  async query(text, params) {",
    '    const sql = typeof text === "string" ? text : (text && text.text) || "";',
    '    const norm = sql.replace(/\\s+/g, " ").trim();',
    '    const commit = /^COMMIT\\s*;?\\s*$/i.test(norm);',
    "    const fault = process.env.R14B_COMMIT_FAULT_CODE;",
    '    const faultMode = process.env.R14B_COMMIT_FAULT_MODE || "after";',
    "    if (this.__r14bMain && commit && fault && faultMode === 'before') {",
    "      const err = new Error('r14b injected client-side COMMIT failure (before): ' + fault);",
    "      if (fault !== '__NOCODE__') err.code = fault;",
    "      throw err;",
    "    }",
    "    const res = params === undefined ? await super.query(text) : await super.query(text, params);",
    "    if (this.__r14bMain && commit && fault && faultMode === 'after') {",
    "      const err = new Error('r14b injected client-side COMMIT failure (after): ' + fault);",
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
const clone = (v) => JSON.parse(JSON.stringify(v));

async function resetTable() {
  for (const name of ["r14b_tamper_trg", "r14b_reject_trg", "r13b_guard_trg", "r10c_guard_trg"]) {
    await q(`DROP TRIGGER IF EXISTS ${name} ON ${T_NAME}`);
  }
  for (const fn of ["r14b_tamper_fn()", "r14b_reject_fn()", "r13b_guard_fn()", "r10c_guard_fn()"]) {
    await q(`DROP FUNCTION IF EXISTS ${fn}`);
  }
  await q(`DELETE FROM ${T_NAME}`);
  await q(`ALTER SEQUENCE ${T_NAME}_id_seq RESTART WITH 1`);
  for (const [id, r] of [[D1, R1], [D2, R2]]) {
    await q(`INSERT INTO dart_disclosures (id, receipt_no, report_date, title, category, corp_name, extracted, summary, dart_url, status)
             VALUES ($1, $2, '2099-12-31', 'R14B 검증 공시', '유상증자', 'R14B 검증 법인', '{}'::jsonb, 'summary', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $2, 'skipped')
             ON CONFLICT (id) DO NOTHING`, [id, r]);
  }
}
async function insertRow({ disclosureId = D1, receiptNo = R1, prev = { note: "S0" }, corr, reason = "R14B 이력", createdAt = "2099-12-31T09:00:00+09:00" }) {
  const res = await q(
    `INSERT INTO ${T_NAME} (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     VALUES ($1, $2, $3::jsonb, $4::jsonb, $5, $6::timestamptz) RETURNING id`,
    [disclosureId, receiptNo, JSON.stringify(prev), JSON.stringify(corr), reason, createdAt]);
  return res.rows[0].id;
}
async function insertV3Row({
  operation = "EDIT", source = "disclosure", disclosureId = D1, receiptNo = R1,
  note = "v3", submittedDraft, afterStored, restoreOfCorrectionId = null,
  originCorrectionId = "self", originReceiptNo = "same", originDisclosureId = "same",
  reason = "R14B v3 이력", prev = { note: "S0" },
}) {
  const id = await insertRow({ disclosureId, receiptNo, prev, corr: { r14bPlaceholder: true }, reason });
  const env = encodeCorrectionHistoryEnvelope({
    submittedDraft: submittedDraft ?? draft(`${note} 초안`),
    afterStored: afterStored ?? stored(`${note} 직후`),
    source, operation, restoreOfCorrectionId,
    originReceiptNo: originReceiptNo === "same" ? receiptNo : originReceiptNo,
    originDisclosureId: originDisclosureId === "same" ? disclosureId : originDisclosureId,
    originCorrectionId: originCorrectionId === "self" ? id : originCorrectionId,
  });
  await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [id, JSON.stringify(env)]);
  return { id, env, disclosureId, receiptNo };
}
async function insertV2DirectRow({ note = "v2", disclosureId = D1, receiptNo = R1, submittedDraft, afterStored }) {
  const id = await insertRow({ disclosureId, receiptNo, prev: { note: "S0" }, corr: { r14bPlaceholder: true }, reason: "R14B v2" });
  const env = encodeCorrectionHistoryEnvelope({
    submittedDraft: submittedDraft ?? draft(`${note} v2초안`), afterStored: afterStored ?? stored(`${note} v2직후`),
    source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
  });
  await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [id, JSON.stringify(env)]);
  return { id, env };
}
async function snapshotRows() {
  const res = await q(`SELECT id, disclosure_id, receipt_no, corrected_extracted FROM ${T_NAME} ORDER BY id ASC`);
  return res.rows.map((r) => ({ id: r.id, disclosureId: r.disclosure_id, receiptNo: r.receipt_no, correctedExtracted: r.corrected_extracted }));
}
async function rawSnapshot() {
  const res = await q(`SELECT id, disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at FROM ${T_NAME} ORDER BY id ASC`);
  return res.rows;
}
async function envelopeCount() {
  const res = await q(`SELECT count(*)::int AS n FROM ${T_NAME} WHERE corrected_extracted ? '__d03CorrectionHistory'`);
  return res.rows[0].n;
}
function guardBaseArgs(pgModule, modulePathOverride, dsnOverride) {
  return ["--dsn", dsnOverride || process.env.DATABASE_URL,
    "--module", modulePathOverride || PRODUCT_MODULE,
    "--pg-module", pgModule || `${TREE}/artifacts/api-server/package.json`];
}
function runGuard(args, extraEnv = {}, opts = {}) {
  return new Promise((resolve) => {
    const env = { ...process.env, ...extraEnv };
    if (opts.preload) env.NODE_OPTIONS = `${process.env.NODE_OPTIONS || ""} --import ${opts.preload}`.trim();
    if (opts.fallbackPath !== undefined) {
      if (opts.fallbackPath === null) delete env.ROLLBACK_GUARD_RESULT_FALLBACK;
      else env.ROLLBACK_GUARD_RESULT_FALLBACK = opts.fallbackPath;
    }
    const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(opts.pgModule, opts.module, opts.dsn), ...args], {
      env, stdio: ["ignore", "pipe", "pipe"],
    });
    let outText = "", err = "";
    child.stdout.on("data", (d) => { outText += d.toString(); });
    child.stderr.on("data", (d) => { err += d.toString(); });
    let timedOut = false;
    const timer = setTimeout(() => { timedOut = true; try { child.kill("SIGKILL"); } catch {} }, opts.timeoutMs || 60000);
    child.on("exit", (code, signal) => {
      clearTimeout(timer);
      let json = null; let parseError = null;
      try { json = JSON.parse((outText.trim().split("\n").filter(Boolean).pop()) || "null"); }
      catch (e) { parseError = String(e && e.message); }
      resolve({ code, signal, json, stdout: outText, stderr: err, timedOut, parseError });
    });
  });
}
const bfile = (name) => `${TMP}/${name}`;
function freshTmp() { rmSync(TMP, { recursive: true, force: true }); mkdirSync(TMP, { recursive: true }); }
const freshPath = (name) => { const p = bfile(name); rmSync(p, { force: true }); return p; };

async function seedV3Pair(prefix = "V3") {
  await resetTable();
  const a = await insertV3Row({ operation: "EDIT", note: `${prefix}A`, submittedDraft: draft(`${prefix}A 초안`), afterStored: stored(`${prefix}A 직후`) });
  const b = await insertV3Row({
    operation: "RESTORE", note: `${prefix}B`, restoreOfCorrectionId: a.id,
    submittedDraft: stored(`${prefix}B 초안`), afterStored: stored(`${prefix}B 직후`),
  });
  return { a, b };
}
async function seedV3Single(prefix = "V3S") {
  await resetTable();
  return insertV3Row({ operation: "EDIT", note: prefix, submittedDraft: draft(`${prefix} 초안`), afterStored: stored(`${prefix} 직후`) });
}
async function insertLargeV3(n) {
  await resetTable();
  await q(`INSERT INTO ${T_NAME} (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
           SELECT $1, $2, '{"note":"S0"}'::jsonb, '{"r14bPlaceholder":true}'::jsonb, 'R14B 대량', '2099-12-31T09:00:00+09:00'::timestamptz
             FROM generate_series(1, $3::int)`, [D1, R1, n]);
  const idRes = await q(`SELECT id FROM ${T_NAME} ORDER BY id ASC`);
  const ids = idRes.rows.map((r) => r.id);
  const envelopes = ids.map((id) => encodeCorrectionHistoryEnvelope({
    submittedDraft: draft(`R14B-${id}`), afterStored: stored(`R14B-${id}`),
    source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
    originReceiptNo: R1, originDisclosureId: D1, originCorrectionId: id,
  }));
  for (let start = 0; start < ids.length; start += 500) {
    const chunk = ids.slice(start, start + 500);
    const params = [];
    const values = chunk.map((id, i) => {
      params.push(id, JSON.stringify(envelopes[start + i]));
      return `($${i * 2 + 1}::int, $${i * 2 + 2}::jsonb)`;
    });
    await q(`UPDATE ${T_NAME} AS t SET corrected_extracted = v.env FROM (VALUES ${values.join(",")}) AS v(id, env) WHERE t.id = v.id`, params);
  }
  return ids;
}
const markerOf = (stderr) => (stderr.split("\n").find((l) => l.startsWith("ROLLBACK_GUARD_STDOUT_WRITE_FAILED:")) || "");
const jsonLineOf = (text) => text.split("\n").find((l) => l.startsWith("{")) || "";

/** stdout = /dev/full, stderr = pipe 로 실행(OUT-03/04/06/07/08a/09 공통). */
function runGuardStdoutFull(args, extraEnv = {}, fallbackPath = undefined) {
  return new Promise((resolve) => {
    const fd = openSync("/dev/full", "w");
    const env = { ...process.env, ...extraEnv };
    if (fallbackPath === null) delete env.ROLLBACK_GUARD_RESULT_FALLBACK;
    else if (fallbackPath !== undefined) env.ROLLBACK_GUARD_RESULT_FALLBACK = fallbackPath;
    const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), ...args], { env, stdio: ["ignore", fd, "pipe"] });
    let err = "";
    child.stderr.on("data", (d) => { err += d.toString(); });
    const timer = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} }, 30000);
    child.on("exit", (code, signal) => { clearTimeout(timer); try { closeSync(fd); } catch {} resolve({ code, signal, stderr: err }); });
  });
}
/** stdout·stderr 모두 /dev/full 로 실행(OUT-05/08b 공통). */
function runGuardAllFull(args, extraEnv = {}, fallbackPath = undefined) {
  return new Promise((resolve) => {
    const fdOut = openSync("/dev/full", "w");
    const fdErr = openSync("/dev/full", "w");
    const env = { ...process.env, ...extraEnv };
    if (fallbackPath === null) delete env.ROLLBACK_GUARD_RESULT_FALLBACK;
    else if (fallbackPath !== undefined) env.ROLLBACK_GUARD_RESULT_FALLBACK = fallbackPath;
    const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), ...args], { env, stdio: ["ignore", fdOut, fdErr] });
    const timer = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} }, 30000);
    child.on("exit", (code, signal) => {
      clearTimeout(timer); try { closeSync(fdOut); } catch {} try { closeSync(fdErr); } catch {} resolve({ code, signal });
    });
  });
}

async function main() {
  freshTmp();
  ensureMockPg();
  const GUARD_SHA = existsSync(GUARD) ? sha256Hex(readFileSync(GUARD, "utf8")) : null;
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();

  /* ══════════ EXT-R13-05 — 형상·출처 2축 분리(동일 행 복합 경로 강제 격리) ══════════ */

  /* ── RB-120: 동일 행 형상 손상(봉인 훼손) + 출처 충돌(originCorrectionId 행 id 불일치) 복합 + 대체 초안 + --allow-untrusted ── */
  {
    await resetTable();
    const row = await insertV3Row({ operation: "EDIT", note: "RB120", submittedDraft: draft("RB120 대체초안") });
    const tampered = clone(row.env);
    tampered.originCorrectionId = 999;
    tampered.integrity = `sha256:${"0".repeat(64)}`;
    await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [row.id, JSON.stringify(tampered)]);
    const before = await rawSnapshot();
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const backup = freshPath("rb-120.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
    const dj = dg.json || {};
    const after = await rawSnapshot();
    const nl = cj.nonLegacyRows?.[0] ?? {};
    const b = dj.blocking?.[0] ?? {};
    const postPass = chk.code === 2 && nl.kind === "block_untrusted" && nl.issueClass === "provenance"
      && nl.shapeIssue === "ENVELOPE_INTEGRITY_MISMATCH" && nl.provenanceStatus === "conflict"
      && nl.provenanceIssue === "ORIGIN_ROW_ID_MISMATCH" && nl.exemptibleWithAllowUntrusted === false
      && dg.code === 3 && dj.blocked === true && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
      && b.issue === "ORIGIN_ROW_ID_MISMATCH" && b.issueClass === "provenance"
      && b.shapeIssue === "ENVELOPE_INTEGRITY_MISMATCH" && b.provenanceStatus === "conflict"
      && b.provenanceIssue === "ORIGIN_ROW_ID_MISMATCH" && b.hasFallbackDraft === false
      && b.fallbackDraftWithheld === true && b.exemptibleWithAllowUntrusted === false
      && JSON.stringify(dj.forcedQuarantineRowIds ?? []) === JSON.stringify([row.id])
      && dj.allowUntrustedRequested === true && sameJson(before, after) && (await envelopeCount()) === 1
      && !existsSync(backup) && !existsSync(`${backup}.committed.json`) && stateOk(dj) && stateOk(cj);
    // pre(r13b-1): 형상 분류로 --allow-untrusted 가 통했고 대체 초안이 이 행의 데이터로 커밋됐다.
    const prePass = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1
      && !hasEnvelopeMarker((await snapshotRows())[0].correctedExtracted)
      && sameJson((await snapshotRows())[0].correctedExtracted, draft("RB120 대체초안"));
    check("RB-120",
      "EXT-R13-05 동일 행 형상 손상(봉인 훼손)+출처 충돌(originCorrectionId 불일치) 복합 + 대체 초안 + --allow-untrusted → 강제 격리(rc 3·UNTRUSTED_PROVENANCE_QUARANTINED·provenanceStatus=conflict·대체 초안 미보존·DB 무변경)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, chk: chk.code, dg: dg.code, code: dj.code ?? null, nl, blocking: b, forced: dj.forcedQuarantineRowIds ?? null,
        stateErrors: stateContractErrors(dj), preNote: PHASE === "pre" ? "r13b-1 은 --allow-untrusted 로 대체 초안을 커밋했다" : null });
    await resetTable();
  }

  /* ── RB-121: 동일 행 형상 손상 + 공시 출처 불일치(originReceiptNo/originDisclosureId = 타 공시) 복합 ── */
  {
    await resetTable();
    const row = await insertV3Row({ operation: "EDIT", note: "RB121", submittedDraft: draft("RB121 대체초안") });
    const tampered = clone(row.env);
    tampered.originReceiptNo = R2;
    tampered.originDisclosureId = D2;
    tampered.integrity = `sha256:${"0".repeat(64)}`;
    await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [row.id, JSON.stringify(tampered)]);
    const before = await rawSnapshot();
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const backup = freshPath("rb-121.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
    const dj = dg.json || {};
    const after = await rawSnapshot();
    const nl = cj.nonLegacyRows?.[0] ?? {};
    const b = dj.blocking?.[0] ?? {};
    const postPass = chk.code === 2 && nl.issueClass === "provenance" && nl.provenanceStatus === "conflict"
      && nl.provenanceIssue === "ORIGIN_PROVENANCE_MISMATCH" && nl.shapeIssue === "ENVELOPE_INTEGRITY_MISMATCH"
      && dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
      && b.issue === "ORIGIN_PROVENANCE_MISMATCH" && b.shapeIssue === "ENVELOPE_INTEGRITY_MISMATCH"
      && b.provenanceStatus === "conflict" && b.hasFallbackDraft === false && b.fallbackDraftWithheld === true
      && b.exemptibleWithAllowUntrusted === false && sameJson(before, after) && (await envelopeCount()) === 1
      && !existsSync(backup) && stateOk(dj);
    const prePass = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1;
    check("RB-121",
      "EXT-R13-05 동일 행 형상 손상+공시 출처 불일치(타 공시) 복합 + 대체 초안 + --allow-untrusted → 강제 격리(rc 3·ORIGIN_PROVENANCE_MISMATCH·DB 무변경)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, chk: chk.code, dg: dg.code, code: dj.code ?? null, nl, blocking: b, stateErrors: stateContractErrors(dj) });
    await resetTable();
  }

  /* ── RB-122: 출처 필드 자체가 해독되지 않는 경우(누락·형식 오류 → 제품 분류기 INVALID_ENVELOPE_SHAPE) ── */
  {
    const cases = {};
    const variants = [
      ["originMissing", (env) => { delete env.originReceiptNo; delete env.originDisclosureId; }],
      ["originInvalidType", (env) => { env.originReceiptNo = 12345; env.originDisclosureId = "not-an-id"; }],
      ["originCorrectionIdInvalid", (env) => { env.originCorrectionId = "1"; }],
    ];
    for (const [key, mutate] of variants) {
      await resetTable();
      const row = await insertV3Row({ operation: "EDIT", note: `RB122-${key}`, submittedDraft: draft(`RB122 ${key} 대체초안`) });
      const env = clone(row.env);
      mutate(env);
      await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [row.id, JSON.stringify(env)]);
      const before = await rawSnapshot();
      const chk = await runGuard(["--mode", "check"]);
      const cj = chk.json || {};
      const backup = freshPath(`rb-122-${key}.json`);
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await rawSnapshot();
      const nl = cj.nonLegacyRows?.[0] ?? {};
      const b = dj.blocking?.[0] ?? {};
      const postOk = chk.code === 2 && nl.issueClass === "provenance" && nl.provenanceStatus === "unproven"
        && nl.shapeIssue === "INVALID_ENVELOPE_SHAPE" && nl.exemptibleWithAllowUntrusted === false
        && dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
        && b.shapeIssue === "INVALID_ENVELOPE_SHAPE" && b.provenanceStatus === "unproven"
        && ["ORIGIN_PROVENANCE_ABSENT", "ORIGIN_PROVENANCE_INVALID"].includes(b.provenanceIssue)
        && b.hasFallbackDraft === false && b.fallbackDraftWithheld === true && b.exemptibleWithAllowUntrusted === false
        && sameJson(before, after) && (await envelopeCount()) === 1 && !existsSync(backup) && stateOk(dj);
      const preOk = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1;
      cases[key] = { pass: PHASE === "post" ? postOk : preOk, chk: chk.code, dg: dg.code, code: dj.code ?? null,
        shapeIssue: nl.shapeIssue ?? null, provenanceStatus: nl.provenanceStatus ?? null,
        provenanceIssue: nl.provenanceIssue ?? null };
    }
    check("RB-122", "EXT-R13-05 출처 필드 자체가 해독되지 않는 경우(출처 누락·형식 오류·originCorrectionId 형식 오류) → 출처 미입증 강제 격리(--allow-untrusted 불가·대체 초안 미보존·DB 무변경)",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-123: operation/restore 대상 링크 불일치(OPERATION_TARGET_LINK_MISMATCH·RESTORE_TARGET_NOT_PRECEDING) → 형상+계보 미입증/충돌 강제 격리 ── */
  {
    const cases = {};
    // (a) EDIT 인데 restoreOfCorrectionId 비-null
    {
      await resetTable();
      const row = await insertV3Row({ operation: "EDIT", note: "RB123A", submittedDraft: draft("RB123A 대체초안") });
      const env = clone(row.env); env.restoreOfCorrectionId = 5;
      await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [row.id, JSON.stringify(env)]);
      const before = await rawSnapshot();
      const backup = freshPath("rb-123a.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await rawSnapshot();
      const b = dj.blocking?.[0] ?? {};
      const postOk = dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED" && b.shapeIssue === "OPERATION_TARGET_LINK_MISMATCH"
        && b.provenanceIssue === "OPERATION_TARGET_LINK_MISMATCH" && b.issueClass === "provenance"
        && b.fallbackDraftWithheld === true && sameJson(before, after) && stateOk(dj);
      const preOk = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1;
      cases.editWithRestoreOf = { pass: PHASE === "post" ? postOk : preOk, dg: dg.code, code: dj.code ?? null,
        blocking: b };
    }
    // (b) RESTORE 인데 restoreOfCorrectionId=null
    {
      await resetTable();
      const target = await insertV3Row({ operation: "EDIT", note: "RB123B-T" });
      const row = await insertV3Row({ operation: "RESTORE", note: "RB123B", restoreOfCorrectionId: target.id, submittedDraft: draft("RB123B 대체초안") });
      const env = clone(row.env); env.restoreOfCorrectionId = null;
      await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [row.id, JSON.stringify(env)]);
      const before = await rawSnapshot();
      const backup = freshPath("rb-123b.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await rawSnapshot();
      const b = (dj.blocking ?? []).find((x) => x.id === row.id) ?? {};
      const postOk = dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
        && b.shapeIssue === "OPERATION_TARGET_LINK_MISMATCH" && b.provenanceStatus === "unproven"
        && b.fallbackDraftWithheld === true && sameJson(before, after) && stateOk(dj);
      const preOk = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 2;
      cases.restoreWithoutTarget = { pass: PHASE === "post" ? postOk : preOk, dg: dg.code, code: dj.code ?? null, blocking: b };
    }
    // (c) RESTORE 대상 id 가 자기·미래 행(선행하지 않음) → RESTORE_TARGET_NOT_PRECEDING
    {
      await resetTable();
      const row = await insertV3Row({ operation: "EDIT", note: "RB123C", submittedDraft: draft("RB123C 대체초안") });
      const env = clone(row.env);
      env.operation = "RESTORE"; env.restoreOfCorrectionId = 999999;
      await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [row.id, JSON.stringify(env)]);
      const before = await rawSnapshot();
      const backup = freshPath("rb-123c.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await rawSnapshot();
      const b = dj.blocking?.[0] ?? {};
      const postOk = dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
        && b.shapeIssue === "RESTORE_TARGET_NOT_PRECEDING" && b.provenanceIssue === "RESTORE_TARGET_NOT_PRECEDING"
        && b.provenanceStatus === "conflict" && b.fallbackDraftWithheld === true && sameJson(before, after) && stateOk(dj);
      const preOk = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1;
      cases.restoreNotPreceding = { pass: PHASE === "post" ? postOk : preOk, dg: dg.code, code: dj.code ?? null, blocking: b };
    }
    check("RB-123", "EXT-R13-05 operation/restore 대상 링크 불일치(EDIT+restoreOf·RESTORE restoreOf=null·RESTORE 미래 대상) → 형상+계보 미입증/충돌 강제 격리(--allow-untrusted 불가·DB 무변경)",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-124: 지원되지 않는 봉투 버전(v4) + 대체 초안 + --allow-untrusted → 출처 미입증 강제 격리 ── */
  {
    await resetTable();
    const id = await insertRow({
      corr: { __d03CorrectionHistory: 4, submittedDraft: draft("RB124 대체초안"), afterStored: stored("RB124"), source: "disclosure",
        operation: "EDIT", restoreOfCorrectionId: null, integrity: `sha256:${"0".repeat(64)}` },
      reason: "RB124 미지원 버전",
    });
    const before = await rawSnapshot();
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const backup = freshPath("rb-124.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    const backupAllow = freshPath("rb-124-allow.json");
    const dgAllow = await runGuard(["--mode", "downgrade", "--backup", backupAllow, "--allow-untrusted"]);
    const djAllow = dgAllow.json || {};
    const after = await rawSnapshot();
    const nl = cj.nonLegacyRows?.[0] ?? {};
    const b = djAllow.blocking?.[0] ?? {};
    const postPass = chk.code === 2 && nl.issue === "UNSUPPORTED_ENVELOPE_VERSION" && nl.shapeIssue === "UNSUPPORTED_ENVELOPE_VERSION"
      && nl.issueClass === "provenance" && nl.provenanceStatus === "unproven" && nl.provenanceIssue === "UNSUPPORTED_ENVELOPE_VERSION"
      && nl.exemptibleWithAllowUntrusted === false
      && dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
      && dgAllow.code === 3 && djAllow.code === "UNTRUSTED_PROVENANCE_QUARANTINED" && djAllow.blocked === true
      && b.shapeIssue === "UNSUPPORTED_ENVELOPE_VERSION" && b.provenanceStatus === "unproven"
      && b.hasFallbackDraft === false && b.fallbackDraftWithheld === true && b.exemptibleWithAllowUntrusted === false
      && JSON.stringify(djAllow.forcedQuarantineRowIds ?? []) === JSON.stringify([id])
      && sameJson(before, after) && (await envelopeCount()) === 1 && !existsSync(backup) && !existsSync(backupAllow) && stateOk(djAllow);
    const prePass = dg.code === 3 && dgAllow.code === 0 && djAllow.commitOutcome === "COMMITTED" && djAllow.dbChanged === 1;
    check("RB-124", "EXT-R13-05 지원되지 않는 봉투 버전(v4) + 대체 초안 + --allow-untrusted → 출처 미입증 강제 격리(기본·allow 모두 rc 3·UNTRUSTED_PROVENANCE_QUARANTINED·대체 초안 미보존·DB 무변경)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, chk: chk.code, dg: dg.code, dgAllow: dgAllow.code, code: djAllow.code ?? null, nl, blocking: b, stateErrors: stateContractErrors(djAllow) });
    await resetTable();
  }

  /* ── RB-125: v2 손상 봉투(출처 미결박) vs 정상 호환(v2 direct·legacy) 구분 ── */
  {
    const cases = {};
    // (a) v2 형상 손상(잘린 봉투) + 대체 초안 + --allow-untrusted → 출처 미입증 강제 격리
    {
      await resetTable();
      const id = await insertRow({ corr: { __d03CorrectionHistory: 2, submittedDraft: draft("RB125 v2 대체초안") }, reason: "RB125 v2 손상" });
      const before = await rawSnapshot();
      const chk = await runGuard(["--mode", "check"]);
      const cj = chk.json || {};
      const backup = freshPath("rb-125a.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await rawSnapshot();
      const b = dj.blocking?.[0] ?? {};
      const postOk = chk.code === 2 && cj.nonLegacyRows?.[0]?.issueClass === "provenance"
        && cj.nonLegacyRows?.[0]?.provenanceStatus === "unproven" && cj.nonLegacyRows?.[0]?.provenanceIssue === "V2_ORIGIN_UNBOUND"
        && dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
        && b.provenanceIssue === "V2_ORIGIN_UNBOUND" && b.fallbackDraftWithheld === true && b.hasFallbackDraft === false
        && sameJson(before, after) && (await envelopeCount()) === 1 && !existsSync(backup) && stateOk(dj);
      const preOk = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1;
      cases.v2DamagedAllow = { pass: PHASE === "post" ? postOk : preOk, chk: chk.code, dg: dg.code, code: dj.code ?? null,
        issue: cj.nonLegacyRows?.[0]?.issue ?? null, provenanceIssue: b.provenanceIssue ?? null, id };
    }
    // (b) 정상 v2 direct(출처 미결박이지만 봉인 정상) + 레거시 평문 → 기존 계약대로 정상 다운그레이드(차단 아님)
    {
      await resetTable();
      const legacyId = await insertRow({ corr: { fundingAmount: 1, legacyNote: "RB125 레거시 평문" }, reason: "RB125 legacy" });
      const v2 = await insertV2DirectRow({ note: "RB125" });
      const before = await snapshotRows();
      const chk = await runGuard(["--mode", "check"]);
      const cj = chk.json || {};
      const backup = freshPath("rb-125b.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
      const dj = dg.json || {};
      const after = await snapshotRows();
      const postOk = chk.code === 2 && cj.summary?.legacyRows === 1 && cj.summary?.directEnvelopeRows === 1
        && cj.summary?.untrustedEnvelopeRows === 0 && cj.nonLegacyRows?.[0]?.kind === "downgrade_to_draft"
        && dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1
        && sameJson(after.find((r) => r.id === legacyId).correctedExtracted, before.find((r) => r.id === legacyId).correctedExtracted)
        && !hasEnvelopeMarker(after.find((r) => r.id === v2.id).correctedExtracted)
        && sameJson(after.find((r) => r.id === v2.id).correctedExtracted, draft("RB125 v2초안")) && stateOk(dj);
      const preOk = dg.code === 0 && dj.dbChanged === 1;
      cases.v2NormalCompatible = { pass: PHASE === "post" ? postOk : preOk, chk: chk.code, dg: dg.code, summary: cj.summary ?? null };
    }
    check("RB-125", "EXT-R13-05 원천 입증 불가 손상 v2 봉투(출처 미결박·대체 초안)는 강제 격리(--allow-untrusted 불가) · 정상 v2 direct·레거시 평문은 기존 호환 계약대로 정상 다운그레이드(구분 유지)",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-126: 형상 손상 + 출처 독립 입증(RESTORE 계보 확인) vs 같은 손상이라도 계보 미입증(대상 부재) → 강제 격리 ── */
  {
    const cases = {};
    // (a) target 정상 + RESTORE 행 봉인 훼손(출처·계보 일치) → 손상+독립 입증 → 기존 호환 경로(--allow-untrusted rc 0)
    {
      await resetTable();
      const target = await insertV3Row({ operation: "EDIT", note: "RB126A-T" });
      const row = await insertV3Row({ operation: "RESTORE", note: "RB126A", restoreOfCorrectionId: target.id, submittedDraft: draft("RB126A 대체초안") });
      const tampered = clone(row.env); tampered.integrity = `sha256:${"1".repeat(64)}`;
      await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [row.id, JSON.stringify(tampered)]);
      const chk = await runGuard(["--mode", "check"]);
      const cj = chk.json || {};
      const rowInfo = (cj.nonLegacyRows ?? []).find((x) => x.id === row.id) ?? {};
      const backup = freshPath("rb-126a.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await snapshotRows();
      const postOk = chk.code === 2 && rowInfo.kind === "block_untrusted" && rowInfo.issueClass === "shape"
        && rowInfo.shapeIssue === "ENVELOPE_INTEGRITY_MISMATCH" && rowInfo.provenanceStatus === "proven"
        && rowInfo.exemptibleWithAllowUntrusted === true
        && dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 2 && (await envelopeCount()) === 0
        && sameJson(after.find((r) => r.id === row.id).correctedExtracted, draft("RB126A 대체초안")) && stateOk(dj);
      const preOk = dg.code === 0 && dj.dbChanged === 2;
      cases.provenRestore = { pass: PHASE === "post" ? postOk : preOk, chk: chk.code, dg: dg.code, rowInfo,
        code: dj.code ?? null, commit: dj.commitOutcome ?? null };
    }
    // (b) 같은 손상이지만 RESTORE 대상 행 삭제(계보 미입증) → 강제 격리
    {
      await resetTable();
      const target = await insertV3Row({ operation: "EDIT", note: "RB126B-T" });
      const row = await insertV3Row({ operation: "RESTORE", note: "RB126B", restoreOfCorrectionId: target.id, submittedDraft: draft("RB126B 대체초안") });
      const tampered = clone(row.env); tampered.integrity = `sha256:${"1".repeat(64)}`;
      await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [row.id, JSON.stringify(tampered)]);
      await q(`DELETE FROM ${T_NAME} WHERE id = $1`, [target.id]);
      const before = await rawSnapshot();
      const backup = freshPath("rb-126b.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await rawSnapshot();
      const b = dj.blocking?.[0] ?? {};
      const postOk = dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
        && b.shapeIssue === "ENVELOPE_INTEGRITY_MISMATCH" && b.provenanceStatus === "conflict"
        && b.provenanceIssue === "RESTORE_TARGET_MISSING" && b.fallbackDraftWithheld === true
        && sameJson(before, after) && (await envelopeCount()) === 1 && !existsSync(backup) && stateOk(dj);
      const preOk = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1;
      cases.unprovenRestoreLineage = { pass: PHASE === "post" ? postOk : preOk, dg: dg.code, code: dj.code ?? null, blocking: b };
    }
    check("RB-126", "EXT-R13-05 형상 손상 + 출처 독립 입증(RESTORE 계보 일치)만 기존 호환 예외 유지 · 같은 손상이라도 계보 미입증(대상 부재)이면 강제 격리",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-127: 복합 집합(레거시+정상 v3+손상·출처입증+손상·출처충돌+미지원 v4) + --allow-untrusted → 강제 격리 대상 존재 시 업무 데이터 전체 무변경 ── */
  {
    await resetTable();
    const legacyId = await insertRow({ corr: { fundingAmount: 7, legacyNote: "RB127 legacy" }, reason: "RB127 legacy" });
    const direct = await insertV3Row({ operation: "EDIT", note: "RB127-D", submittedDraft: draft("RB127 D 초안") });
    const proven = await insertV3Row({ operation: "EDIT", note: "RB127-P", submittedDraft: draft("RB127 P 대체초안") });
    const provenEnv = clone(proven.env); provenEnv.integrity = `sha256:${"2".repeat(64)}`;
    await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [proven.id, JSON.stringify(provenEnv)]);
    const conflict = await insertV3Row({ operation: "EDIT", note: "RB127-C", submittedDraft: draft("RB127 C 대체초안") });
    const conflictEnv = clone(conflict.env); conflictEnv.originCorrectionId = 999; conflictEnv.integrity = `sha256:${"3".repeat(64)}`;
    await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [conflict.id, JSON.stringify(conflictEnv)]);
    const unsupportedId = await insertRow({
      corr: { __d03CorrectionHistory: 4, submittedDraft: draft("RB127 U 대체초안"), afterStored: stored("RB127 U"),
        source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null, integrity: `sha256:${"4".repeat(64)}` },
      reason: "RB127 U",
    });
    const before = await rawSnapshot();
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const backup = freshPath("rb-127.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
    const dj = dg.json || {};
    const after = await rawSnapshot();
    const byId = new Map((cj.nonLegacyRows ?? []).map((x) => [x.id, x]));
    const bById = new Map((dj.blocking ?? []).map((x) => [x.id, x]));
    const forcedSorted = [...(dj.forcedQuarantineRowIds ?? [])].sort((a, b) => a - b);
    const expectedForced = [conflict.id, unsupportedId].sort((a, b) => a - b);
    const postPass = chk.code === 2 && cj.summary?.legacyRows === 1 && cj.summary?.directEnvelopeRows === 1
      && cj.summary?.untrustedEnvelopeRows === 3
      && byId.get(direct.id)?.kind === "downgrade_to_draft"
      && byId.get(proven.id)?.issueClass === "shape" && byId.get(proven.id)?.provenanceStatus === "proven"
      && byId.get(conflict.id)?.issueClass === "provenance" && byId.get(conflict.id)?.provenanceStatus === "conflict"
      && byId.get(unsupportedId)?.issueClass === "provenance" && byId.get(unsupportedId)?.provenanceStatus === "unproven"
      && dg.code === 3 && dj.blocked === true && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
      && (dj.blocking ?? []).length === 3 && JSON.stringify(forcedSorted) === JSON.stringify(expectedForced)
      && bById.get(proven.id)?.exemptibleWithAllowUntrusted === true
      && bById.get(conflict.id)?.exemptibleWithAllowUntrusted === false
      && bById.get(unsupportedId)?.exemptibleWithAllowUntrusted === false
      && sameJson(before, after) && (await envelopeCount()) === 4 && !existsSync(backup) && !existsSync(`${backup}.committed.json`)
      && stateOk(dj) && stateOk(cj);
    const prePass = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 4;
    check("RB-127", "EXT-R13-05 복합 집합(레거시+정상 v3+손상·출처입증+손상·출처충돌+미지원 v4) + --allow-untrusted → 강제 격리 행 존재 시 전체 rc 3 차단·업무 데이터 전체 무변경(부분 다운그레이드 0)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, chk: chk.code, dg: dg.code, code: dj.code ?? null, forced: forcedSorted, expectedForced,
        blocking: (dj.blocking ?? []).map((b) => ({ id: b.id, issue: b.issue, cls: b.issueClass, ps: b.provenanceStatus, ex: b.exemptibleWithAllowUntrusted })),
        stateErrors: stateContractErrors(dj) });
    await resetTable();
  }

  /* ══════════ EXT-R13-06 — 변경 후 트랜잭션 내부 물리 행 신원 재대조 ══════════ */

  /* ── RB-128: downgrade UPDATE 시 물리 신원(receipt_no) 변조 → 트랜잭션 내부에서 검출·전체 원복(rc 1 ROLLED_BACK·DB 무변경) ── */
  {
    await seedV3Pair("RB128");
    await q(`CREATE OR REPLACE FUNCTION r14b_tamper_fn() RETURNS trigger AS $$
             BEGIN NEW.receipt_no := 'TAMPERED-RCPT-128'; RETURN NEW; END; $$ LANGUAGE plpgsql`);
    await q(`CREATE TRIGGER r14b_tamper_trg BEFORE UPDATE ON ${T_NAME} FOR EACH ROW EXECUTE FUNCTION r14b_tamper_fn()`);
    const before = await rawSnapshot();
    const backup = freshPath("rb-128.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    const after = await rawSnapshot();
    await q(`DROP TRIGGER IF EXISTS r14b_tamper_trg ON ${T_NAME}`);
    await q(`DROP FUNCTION IF EXISTS r14b_tamper_fn()`);
    const postPass = dg.code === 1 && dj.code === "POST_UPDATE_IDENTITY_MISMATCH"
      && dj.commitOutcome === "ROLLED_BACK" && dj.databaseChanged === false && dj.dbChanged === 0
      && dj.databaseOperationSucceeded === false && dj.operationSucceeded === false && dj.reconciliationRequired === false
      && sameJson(before, after) && (await envelopeCount()) === 2 && stateOk(dj);
    // pre(r13b-1): 트랜잭션 내부 검사가 JSON 만 봐서 통과 → COMMIT → 외부 재확인에서야 발견(rc 5, DB 신원 변조 커밋)
    const preRows = await rawSnapshot();
    const prePass = dg.code === 5 && dj.commitOutcome === "COMMITTED_RECHECK_FAILED"
      && preRows.some((r) => r.receipt_no === "TAMPERED-RCPT-128") && (await envelopeCount()) === 0;
    check("RB-128", "EXT-R13-06 downgrade 트랜잭션 내부 물리 행 신원 변조(receipt_no) → 트랜잭션 내부 재대조에서 검출(POST_UPDATE_IDENTITY_MISMATCH)·전체 원복 rc 1·DB 신원·봉투 무변경",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, dg: dg.code, code: dj.code ?? null, commit: dj.commitOutcome ?? null,
        dbReceipts: (await rawSnapshot()).map((r) => r.receipt_no), envelopes: await envelopeCount(), stateErrors: stateContractErrors(dj) });
    await resetTable();
  }

  /* ── RB-129: restore UPDATE 시 물리 신원(disclosure_id) 변조 → 트랜잭션 내부에서 검출·전체 원복(rc 1 ROLLED_BACK·DB 원복 상태 유지) ── */
  {
    await seedV3Pair("RB129");
    const backup = freshPath("rb-129.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    if (dg.code !== 0) throw new Error(`RB-129 setup downgrade failed rc=${dg.code}`);
    const beforeRestore = await rawSnapshot();
    await q(`CREATE OR REPLACE FUNCTION r14b_tamper_fn() RETURNS trigger AS $$
             BEGIN NEW.disclosure_id := ${D2}; RETURN NEW; END; $$ LANGUAGE plpgsql`);
    await q(`CREATE TRIGGER r14b_tamper_trg BEFORE UPDATE ON ${T_NAME} FOR EACH ROW EXECUTE FUNCTION r14b_tamper_fn()`);
    const rs = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const rj = rs.json || {};
    const after = await rawSnapshot();
    await q(`DROP TRIGGER IF EXISTS r14b_tamper_trg ON ${T_NAME}`);
    await q(`DROP FUNCTION IF EXISTS r14b_tamper_fn()`);
    const postPass = rs.code === 1 && rj.code === "POST_RESTORE_IDENTITY_MISMATCH"
      && rj.commitOutcome === "ROLLED_BACK" && rj.databaseChanged === false && rj.dbChanged === 0 && rj.restored === 0
      && rj.operationSucceeded === false && rj.restoreSucceeded === false
      && sameJson(beforeRestore, after) && (await envelopeCount()) === 0 && stateOk(rj);
    const prePass = rs.code === 5 && rj.commitOutcome === "COMMITTED_RECHECK_FAILED"
      && after.some((r) => r.disclosure_id === D2) && after.every((r) => hasEnvelopeMarker(r.corrected_extracted));
    check("RB-129", "EXT-R13-06 restore-backup 트랜잭션 내부 물리 행 신원 변조(disclosure_id) → 트랜잭션 내부 재대조에서 검출(POST_RESTORE_IDENTITY_MISMATCH)·전체 원복 rc 1·DB 다운그레이드 상태 무변경",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, rs: rs.code, code: rj.code ?? null, commit: rj.commitOutcome ?? null,
        dbDisclosures: after.map((r) => r.disclosure_id), stateErrors: stateContractErrors(rj) });
    await resetTable();
  }

  /* ══════════ EXT-R13-07 — 공통 상태 계약 의미 불변식 강제 ══════════ */

  /* ── RB-130: COMMIT 불명확 + 파생 false 기존 boolean 모순(문제 1) → 상태 계약 위반·fail-closed·rc 0 금지 ── */
  {
    await seedV3Pair("RB130");
    const backup = freshPath("rb-130.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup],
      { ROLLBACK_GUARD_TEST_FAULT: "state-contract-corrupt:unknown-derived-false" });
    const dj = dg.json || {};
    const v = dj.stateContractViolations ?? [];
    const hasViolation = (needle) => v.some((x) => String(x).includes(needle));
    const postPass = dg.code === 1 && dj.stateContractValid === false && Array.isArray(v) && v.length >= 5
      && hasViolation("databaseReconciliationRequired:contradicts-commitOutcome")
      && hasViolation("evidenceRepairRequired:contradicts-commitOutcome")
      && hasViolation("databaseChanged:must-be-null-when-commit-unknown")
      && hasViolation("databaseOperationSucceeded:must-be-null-when-commit-unknown")
      && hasViolation("exitCode:0-with-unresolved-reconciliation")
      && dj.stateContractEnforcedExitCode === 1 && dj.stateContractOriginalExitCode === 0 && dj.exitCode === 1
      && dj.legacyCodeStartAllowed === false && dj.operationalCutoverReady === false && dj.operationalCutoverComplete === false
      && dj.operationalCutoverPrerequisitesMet === false && dj.operationSucceeded === false
      && dj.reconciliationRequired === true && dj.operatorInterventionRequired === true
      && dj.databaseReconciliationRequired === true && dj.evidenceRepairRequired === true
      && dj.databaseChanged === null && dj.databaseOperationSucceeded === null;
    // pre(r13b-1): 주입 토큰 없음 → 정상 rc 0·stateContractValid true(모순 판정 자체가 없다).
    const prePass = dg.code === 0 && dj.stateContractValid === true;
    check("RB-130", "EXT-R13-07 COMMIT 불명확 + 기존 boolean(dbReconciliationRequired·evidenceRepairRequired)=false 의미 모순 → stateContractValid=false·위반 기록·fail-closed·rc 0 금지(1 강제)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, dg: dg.code, valid: dj.stateContractValid ?? null, violations: v,
        enforced: dj.stateContractEnforcedExitCode ?? null, stateErrors: stateContractErrors(dj) });
    await resetTable();
  }

  /* ── RB-131: 상태 계약 모순 반례 4종(split-false·rc0 미해결 재대조·재확인 실패인데 전체 성공·거부인데 DB 성공) + 타입 오류 ── */
  {
    const cases = {};
    for (const [key, variant, expect] of [
      ["splitFalse", "split-false", ["operatorInterventionRequired:not-equal-derived", "reconciliationRequired:not-equal-operatorInterventionRequired"]],
      ["rc0UnresolvedReconciliation", "rc0-unresolved-reconciliation", ["exitCode:0-with-unresolved-reconciliation"]],
      ["recheckFailedWithSuccess", "recheck-failed-with-success", ["operationSucceeded:true-without-recheck+evidence", "restoreSucceeded:true-without-recheck+evidence"]],
      ["rejectedWithDbSuccess", "rejected-with-db-success", ["databaseOperationSucceeded:must-be-false-when-commit-rejected", "databaseChanged:must-be-false-when-commit-rejected"]],
      ["typeInvalid", "type-invalid", ["reconciliationRequired:type", "databaseChanged:type"]],
    ]) {
      await seedV3Pair(`RB131-${key}`);
      const backup = freshPath(`rb-131-${key}.json`);
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup],
        { ROLLBACK_GUARD_TEST_FAULT: `state-contract-corrupt:${variant}` });
      const dj = dg.json || {};
      const v = dj.stateContractViolations ?? [];
      const violationsHit = expect.every((n) => v.some((x) => String(x).includes(n)));
      let postOk = dg.code === 1 && dj.stateContractValid === false && violationsHit
        && dj.stateContractEnforcedExitCode === 1 && dj.stateContractOriginalExitCode === 0
        && dj.legacyCodeStartAllowed === false && dj.operationalCutoverReady === false
        && dj.reconciliationRequired === true && dj.operatorInterventionRequired === true
        && dj.databaseReconciliationRequired === true && dj.evidenceRepairRequired === true
        && dj.operationSucceeded === false;
      if (key === "rc0UnresolvedReconciliation") {
        postOk = postOk && v.length === 1 && dj.reconciliationRequired === true && dj.commitOutcome === "COMMITTED_RECHECK_FAILED";
      }
      if (key === "recheckFailedWithSuccess") {
        postOk = postOk && dj.restoreSucceeded === false && dj.commitOutcome === "COMMITTED_RECHECK_FAILED";
      }
      if (key === "rejectedWithDbSuccess") {
        postOk = postOk && dj.commitOutcome === "ROLLED_BACK" && dj.databaseChanged === false && dj.databaseOperationSucceeded === false
          && dj.commitConfirmed === false && dj.writeRequired === true;
      }
      const preOk = dg.code === 0 && dj.stateContractValid === true;
      cases[key] = { pass: PHASE === "post" ? postOk : preOk, dg: dg.code, valid: dj.stateContractValid ?? null,
        violations: v, enforced: dj.stateContractEnforcedExitCode ?? null };
    }
    check("RB-131", "EXT-R13-07 상태 계약 의미 모순 반례 5종(split-false·rc 0 미해결 재대조·재확인 실패인데 전체 성공·COMMIT 거부인데 DB 성공·타입 오류) → 전부 stateContractValid=false·fail-closed·rc 0 금지",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-132: 정상 분기 무위반 회귀 + r14b-1 버전/문서(rc 7·R14-B 절) + 신규 축 존재 ── */
  {
    // R15-B adapt: TOOL_VERSION 기대값만 환경변수화한다(R14-B 원본은 r14b-1 하드코딩). 그 밖의 단언은 원본과 동일.
    const EXPECT_VERSION = process.env.R15B_EXPECT_TOOL_VERSION || process.env.R14B_EXPECT_TOOL_VERSION || "r14b-1";
    const guardText = readFileSync(GUARD, "utf8");
    const hasR14BSection = guardText.includes("R14-B (v8.44 EXT-R13-05·06·07·08·09) 교정")
      && guardText.includes("7 결과 JSON 전달 실패")
      && guardText.includes(`const TOOL_VERSION = "${EXPECT_VERSION}";`);
    const cases = {};
    await seedV3Pair("RB132");
    const chk = await runGuard(["--mode", "check"]);
    cases.check = { code: chk.code, errors: stateContractErrors(chk.json), version: chk.json?.toolVersion ?? null };
    const backup = freshPath("rb-132.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    cases.downgrade = { code: dg.code, errors: stateContractErrors(dg.json), version: dg.json?.toolVersion ?? null };
    const rs = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    cases.restore = { code: rs.code, errors: stateContractErrors(rs.json), version: rs.json?.toolVersion ?? null };
    const rsAgain = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    cases.restoreNoop = { code: rsAgain.code, errors: stateContractErrors(rsAgain.json), version: rsAgain.json?.toolVersion ?? null };
    const postPass = hasR14BSection
      && chk.code === 2 && chk.json?.toolVersion === EXPECT_VERSION && chk.json?.stateContractValid === true
      && dg.code === 0 && dg.json?.toolVersion === EXPECT_VERSION && dg.json?.stateContractValid === true
      && rs.code === 0 && rs.json?.toolVersion === EXPECT_VERSION && rs.json?.stateContractValid === true
      && rsAgain.code === 0 && rsAgain.json?.idempotentNoop === true && rsAgain.json?.stateContractValid === true
      && Object.values(cases).every((c) => c.errors.length === 0)
      && typeof dg.json?.writeRequired === "boolean" && typeof dg.json?.commitConfirmed === "boolean"
      && typeof chk.json?.resultDelivery?.runId === "string" && chk.json?.resultDelivery?.runId === chk.json?.runId;
    const prePass = !hasR14BSection && chk.json?.toolVersion === "r13b-1" && chk.json?.stateContractValid === true;
    check("RB-132", "EXT-R13-07 정상 분기(check·downgrade·restore·idempotent no-op) 전부 stateContractValid=true·위반 0 · r14b-1 버전·R14-B 문서(rc 7 포함)·신규 축(writeRequired·commitConfirmed·resultDelivery.runId) 존재",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, hasR14BSection, cases, version: chk.json?.toolVersion ?? null });
    await resetTable();
  }

  /* ══════════ EXT-R13-08 — 정상 무변경(no-op)·조회 vs 실제 변경 의미 분리 ══════════ */

  /* ── RB-133: writeRequired·commitConfirmed 매트릭스(조회·무변경·실제 변경·COMMIT 불명확·서버 거부·COMMIT 확정 후 증거 실패) ── */
  {
    const cases = {};
    // (a) 정상 조회(check, 레거시만)
    await resetTable();
    await insertRow({ corr: { fundingAmount: 1, legacyNote: "RB133 legacy" }, reason: "RB133 legacy" });
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    cases.checkRead = { pass: PHASE === "post" ? (chk.code === 0 && cj.writeRequired === false && cj.commitConfirmed === null
        && cj.operationSucceeded === true && cj.databaseChanged === false && cj.commitOutcome === "NOT_STARTED" && stateOk(cj))
      : (cj.writeRequired === undefined && cj.commitConfirmed === undefined && cj.operationSucceeded === true),
      code: chk.code, wr: cj.writeRequired, cc: cj.commitConfirmed, dbo: cj.databaseOperationSucceeded };
    // (b) 정상 무변경(downgrade, 대상 봉투 없음)
    const backupNoop = freshPath("rb-133-noop.json");
    const dgNoop = await runGuard(["--mode", "downgrade", "--backup", backupNoop]);
    const djNoop = dgNoop.json || {};
    cases.downgradeNoop = { pass: PHASE === "post" ? (dgNoop.code === 0 && djNoop.downgraded === 0 && djNoop.writeRequired === false
        && djNoop.commitConfirmed === null && djNoop.databaseOperationSucceeded === true && djNoop.operationSucceeded === true
        && djNoop.databaseChanged === false && djNoop.commitOutcome === "NOT_STARTED" && djNoop.operationalEvidenceComplete === true && stateOk(djNoop))
      : (dgNoop.code === 0 && djNoop.databaseOperationSucceeded === true && djNoop.writeRequired === undefined),
      code: dgNoop.code, wr: djNoop.writeRequired, cc: djNoop.commitConfirmed, dbo: djNoop.databaseOperationSucceeded };
    // (c) 정상 무변경(restore 멱등: 이미 복원 완료)
    await seedV3Pair("RB133");
    const backup = freshPath("rb-133.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const rs1 = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const rs2 = await runGuard(["--mode", "restore-backup", "--backup", backup]);
    const rj2 = rs2.json || {};
    cases.restoreIdempotentNoop = { pass: PHASE === "post" ? (rs2.code === 0 && rj2.idempotentNoop === true && rj2.writeRequired === false
        && rj2.commitConfirmed === null && rj2.databaseOperationSucceeded === true && rj2.operationSucceeded === true
        && rj2.restoreSucceeded === true && rj2.databaseChanged === false && rj2.commitOutcome === "NOT_STARTED" && stateOk(rj2))
      : (rs2.code === 0 && rj2.idempotentNoop === true && rj2.writeRequired === undefined),
      code: rs2.code, wr: rj2.writeRequired, cc: rj2.commitConfirmed, dbo: rj2.databaseOperationSucceeded };
    // (d) 실제 변경 downgrade · (e) 실제 변경 restore
    const dj = dg.json || {};
    const rj1 = rs1.json || {};
    cases.downgradeChange = { pass: PHASE === "post" ? (dg.code === 0 && dj.writeRequired === true && dj.commitConfirmed === true
        && dj.databaseOperationSucceeded === true && dj.databaseChanged === true && dj.operationSucceeded === true
        && dj.commitOutcome === "COMMITTED" && stateOk(dj))
      : (dg.code === 0 && dj.databaseOperationSucceeded === true && dj.writeRequired === undefined),
      code: dg.code, wr: dj.writeRequired, cc: dj.commitConfirmed, dbo: dj.databaseOperationSucceeded };
    cases.restoreChange = { pass: PHASE === "post" ? (rs1.code === 0 && rj1.writeRequired === true && rj1.commitConfirmed === true
        && rj1.databaseOperationSucceeded === true && rj1.databaseChanged === true && rj1.restoreSucceeded === true
        && rj1.commitOutcome === "COMMITTED" && stateOk(rj1))
      : (rs1.code === 0 && rj1.databaseOperationSucceeded === true && rj1.writeRequired === undefined),
      code: rs1.code, wr: rj1.writeRequired, cc: rj1.commitConfirmed, dbo: rj1.databaseOperationSucceeded };
    // (f) COMMIT 결과 불명확(mock pg: COMMIT 응답 유실) — 쓰기 필요 true·COMMIT 확정 null·DB 변경 null
    await seedV3Pair("RB133-U");
    const dgUnknown = await runGuard(["--mode", "downgrade", "--backup", freshPath("rb-133-unknown.json")],
      { R14B_COMMIT_FAULT_CODE: "ECONNRESET", R14B_COMMIT_FAULT_MODE: "after" }, { pgModule: MOCK_PKG });
    const uj = dgUnknown.json || {};
    cases.commitUnknown = { pass: PHASE === "post" ? (dgUnknown.code === 5 && uj.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
        && uj.writeRequired === true && uj.commitConfirmed === null && uj.databaseOperationSucceeded === null
        && uj.databaseChanged === null && uj.operationSucceeded === null && uj.reconciliationRequired === true && stateOk(uj))
      : (dgUnknown.code === 5 && uj.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && uj.writeRequired === undefined),
      code: dgUnknown.code, wr: uj.writeRequired, cc: uj.commitConfirmed, outcome: uj.commitOutcome ?? null };
    // (g) 서버 COMMIT 거부(지연 제약 23514) — 쓰기 필요 true·COMMIT 확정 false·DB 작업 성공 false
    await seedV3Pair("RB133-R");
    await q(`CREATE OR REPLACE FUNCTION r14b_reject_fn() RETURNS trigger AS $$
             BEGIN RAISE EXCEPTION 'r14b commit guard: downgraded row rejected at COMMIT' USING ERRCODE = '23514'; END; $$ LANGUAGE plpgsql`);
    await q(`CREATE CONSTRAINT TRIGGER r14b_reject_trg AFTER UPDATE ON ${T_NAME} DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION r14b_reject_fn()`);
    const dgRejected = await runGuard(["--mode", "downgrade", "--backup", freshPath("rb-133-rejected.json")]);
    const rejJson = dgRejected.json || {};
    await q(`DROP TRIGGER IF EXISTS r14b_reject_trg ON ${T_NAME}`);
    await q(`DROP FUNCTION IF EXISTS r14b_reject_fn()`);
    cases.commitRejected = { pass: PHASE === "post" ? (dgRejected.code === 1 && rejJson.commitOutcome === "ROLLED_BACK"
        && rejJson.writeRequired === true && rejJson.commitConfirmed === false && rejJson.databaseOperationSucceeded === false
        && rejJson.databaseChanged === false && rejJson.operationSucceeded === false && rejJson.reconciliationRequired === false
        && (await envelopeCount()) === 2 && stateOk(rejJson))
      : (dgRejected.code === 1 && rejJson.commitOutcome === "ROLLED_BACK" && rejJson.writeRequired === undefined),
      code: dgRejected.code, wr: rejJson.writeRequired, cc: rejJson.commitConfirmed, outcome: rejJson.commitOutcome ?? null };
    // (h) COMMIT 확정 후 증거 실패(완료 기록 fsync 실패 rc 6) — 쓰기 필요 true·COMMIT 확정 true·전체 성공 false
    await seedV3Pair("RB133-E");
    const dgEvidenceFail = await runGuard(["--mode", "downgrade", "--backup", freshPath("rb-133-ev.json")],
      { ROLLBACK_GUARD_TEST_FAULT: "commit-record-fsync-fail" });
    const ej = dgEvidenceFail.json || {};
    cases.commitConfirmedEvidenceFailed = { pass: PHASE === "post" ? (dgEvidenceFail.code === 6 && ej.commitOutcome === "COMMITTED"
        && ej.writeRequired === true && ej.commitConfirmed === true && ej.databaseOperationSucceeded === true
        && ej.databaseChanged === true && ej.operationSucceeded === false && ej.operationalEvidenceComplete === false
        && ej.reconciliationRequired === true && stateOk(ej))
      : (dgEvidenceFail.code === 6 && ej.commitOutcome === "COMMITTED" && ej.writeRequired === undefined),
      code: dgEvidenceFail.code, wr: ej.writeRequired, cc: ej.commitConfirmed, outcome: ej.commitOutcome ?? null };
    check("RB-133", "EXT-R13-08 writeRequired·commitConfirmed 매트릭스 — 조회·정상 무변경(false/null, 기존 databaseOperationSucceeded=true 호환 유지) / 실제 변경(true/true) / COMMIT 불명확(true/null) / 서버 거부(true/false) / COMMIT 확정 후 증거 실패(true/true, 전체 성공 false)",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ══════════ EXT-R13-09 — 결과 전달 축·fallback 전용 경로·마감시간·전달 실패 종료코드 (OUT-01~10) ══════════ */

  /* ── RB-134 OUT-01: stdout 정상 — resultDelivery.runId 대응·1차 채널 stdout ── */
  {
    await seedV3Single("RB134");
    const r = await runGuard(["--mode", "check"]);
    const j = r.json || {};
    const uuidRe = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
    const postPass = r.code === 2 && j.stateContractValid === true && typeof j.runId === "string" && uuidRe.test(j.runId)
      && j.resultDelivery?.runId === j.runId && j.resultDelivery?.primaryChannel === "stdout"
      && j.resultDelivery?.fallbackConfigured === false && j.resultDelivery?.fallbackPath === null
      && j.resultDelivery?.deliveryTimeoutMs === 30000 && stateOk(j);
    const prePass = r.code === 2 && j.runId === undefined && j.resultDelivery === undefined;
    check("RB-134 (OUT-01)", "EXT-R13-09 stdout 정상 — 결과 JSON 에 runId·resultDelivery(runId 대응·primaryChannel=stdout·fallback 미설정·기본 마감 30000ms)·상태 계약 유효",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, runId: j.runId ?? null, resultDelivery: j.resultDelivery ?? null, stateErrors: stateContractErrors(j) });
    await resetTable();
  }

  /* ── RB-135 OUT-02: 부분 쓰기·느린 소비자(256B/3ms) — 전체 JSON 도착·마감시간 내 완료 ── */
  {
    const LARGE_N = 1200;
    const ids = await insertLargeV3(LARGE_N);
    const beforeCount = await envelopeCount();
    const t0 = Date.now();
    const run = await new Promise((resolve) => {
      const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), "--mode", "check"], {
        env: { ...process.env }, stdio: ["ignore", "pipe", "pipe"],
      });
      const chunks = [];
      let err = "";
      child.stderr.on("data", (d) => { err += d.toString(); });
      let pumping = false; let ended = false; let exited = null; let finished = false; let timer = null;
      const finish = () => {
        if (finished) return;
        finished = true;
        clearTimeout(timer);
        const text = Buffer.concat(chunks).toString("utf8");
        let json = null; let parseError = null;
        try { json = JSON.parse(text); } catch (e) { parseError = String(e && e.message); }
        resolve({ code: exited?.code ?? null, bytes: Buffer.byteLength(text), json, parseError, err, elapsedMs: Date.now() - t0 });
      };
      const maybeFinish = () => { if (exited !== null && ended) finish(); };
      child.stdout.on("readable", () => {
        if (pumping) return;
        pumping = true;
        const pump = () => {
          const buf = child.stdout.read(256);
          if (buf === null) { pumping = false; return; }
          chunks.push(buf);
          setTimeout(pump, 3);
        };
        pump();
      });
      child.stdout.on("end", () => { ended = true; maybeFinish(); });
      timer = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} }, 60000);
      child.on("exit", (code, signal) => { exited = { code, signal }; maybeFinish(); });
    });
    const j = run.json || {};
    const postPass = beforeCount === LARGE_N && run.code === 2 && j !== null
      && j.summary?.directEnvelopeRows === LARGE_N && j.nonLegacyRows?.length === LARGE_N
      && j.nonLegacyRows[0]?.id === ids[0] && j.nonLegacyRows[LARGE_N - 1]?.id === ids[ids.length - 1]
      && run.bytes > 100000 && typeof j.resultDelivery?.runId === "string" && j.resultDelivery?.runId === j.runId
      && run.elapsedMs < 30000 && stateOk(j);
    const prePass = run.code === 2 && (run.json === null || j.nonLegacyRows?.length !== LARGE_N || j.resultDelivery === undefined);
    check("RB-135 (OUT-02)", "EXT-R13-09 부분 쓰기·느린 소비자(256B/3ms) — 1,200행 결과 JSON 전체 도착·파싱 성공·resultDelivery.runId 대응·마감시간 내 완료",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: run.code, bytes: run.bytes, rows: j.nonLegacyRows?.length ?? null, parseError: run.parseError,
        elapsedMs: run.elapsedMs, stateErrors: stateContractErrors(j) });
    await resetTable();
  }

  /* ── RB-136 OUT-03: stdout 실패·fallback 정상 — 전용 파일 O_EXCL·stderr 병행·전달 축 기록·원래 rc 유지 ── */
  {
    await seedV3Single("RB136");
    const fb = freshPath("rb-136.fallback.json");
    const r = await runGuardStdoutFull(["--mode", "check"], {}, fb);
    const fbText = existsSync(fb) ? readFileSync(fb, "utf8") : null;
    let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
    const marker = markerOf(r.stderr);
    const rd = fbJson?.resultDelivery ?? {};
    const postPass = r.code === 2 && fbJson !== null && rd.stdoutWritten === false && typeof rd.stdoutError === "string"
      && rd.stderrWritten === true && rd.fallbackWritten === true && rd.delivered === true && rd.durable === true
      && rd.channel === "stderr+fallback" && rd.exitCode === 2 && rd.runId === fbJson.runId
      && Buffer.byteLength(fbText) > 0
      && fbJson.observedEnvelopeCount === 1 && stateOk(fbJson)
      && marker.includes(`runId=${fbJson.runId}`) && marker.includes("delivered=true") && marker.includes("fallbackWritten=true")
      && marker.includes(`fallback=${fb}`) && marker.includes("exitCode=2");
    const prePass = r.code === 2 && fbJson !== null && fbJson.resultDelivery === undefined
      && r.stderr.includes("ROLLBACK_GUARD_STDOUT_WRITE_FAILED") && r.stderr.includes(fb);
    check("RB-136 (OUT-03)", "EXT-R13-09 stdout 실패(/dev/full)·fallback 정상 — 전용 경로 O_EXCL 생성·재읽기 sha 일치·stderr 병행·resultDelivery(stdoutWritten=false·fallbackWritten=true·delivered/durable=true·runId 대응)·원래 rc 2 유지",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, fbExists: fbText !== null, rd, marker, stateErrors: fbJson ? stateContractErrors(fbJson) : ["no-json"] });
    await resetTable();
  }

  /* ── RB-137 OUT-04: stdout 실패·fallback 미설정 — stderr 로만 전달(delivered=true·durable=false)·원래 rc 유지 ── */
  {
    await seedV3Single("RB137");
    const r = await runGuardStdoutFull(["--mode", "check"], {}, null);
    let j = null; try { j = JSON.parse(jsonLineOf(r.stderr)); } catch {}
    const rd = j?.resultDelivery ?? {};
    const marker = markerOf(r.stderr);
    const postPass = r.code === 2 && j !== null && rd.fallbackConfigured === false && rd.fallbackPath === null
      && rd.stdoutWritten === false && rd.stderrWritten === true && rd.fallbackAttempted === false && rd.fallbackWritten === false
      && rd.delivered === true && rd.durable === false && stateOk(j)
      && marker.includes("fallback=none") && marker.includes("delivered=true") && marker.includes("durable=false");
    const prePass = r.code === 2 && r.stderr.includes("ROLLBACK_GUARD_STDOUT_WRITE_FAILED") && marker.includes("fallback=none");
    check("RB-137 (OUT-04)", "EXT-R13-09 stdout 실패·fallback 미설정 — stderr JSON 으로 전달(delivered=true·durable=false·fallbackConfigured=false)·마커 fallback=none·원래 rc 2 유지",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, rd, marker, stateErrors: j ? stateContractErrors(j) : ["no-json"] });
    await resetTable();
  }

  /* ── RB-138 OUT-05: stdout·stderr·fallback 동시 실패 — 원래 rc 0 이면 rc 7(RESULT_DELIVERY_FAILED), 비정상 rc 는 유지 ── */
  {
    const cases = {};
    // (a) 정상 무변경 downgrade(원래 rc 0) → 전달 전면 실패 → rc 7
    await resetTable();
    await insertRow({ corr: { fundingAmount: 1, legacyNote: "RB138 legacy" }, reason: "RB138 legacy" });
    const missingDir = `${TMP}/no-such-dir-${Date.now()}/fb.json`;
    const r0 = await runGuardAllFull(["--mode", "downgrade", "--backup", freshPath("rb-138.json")], {}, missingDir);
    cases.originalRc0 = { pass: PHASE === "post" ? r0.code === 7 : r0.code === 0, code: r0.code };
    // (b) check(원래 rc 2) → 전달 전면 실패 → rc 2 유지(비정상 rc 는 COMMIT/업무 사실을 담으므로 유지)
    await seedV3Single("RB138");
    const r2 = await runGuardAllFull(["--mode", "check"], {}, missingDir);
    cases.originalRc2 = { pass: PHASE === "post" ? r2.code === 2 : r2.code === 2, code: r2.code };
    check("RB-138 (OUT-05)", "EXT-R13-09 stdout·stderr·fallback 동시 실패 — 원래 rc 0 이면 rc 7(RESULT_DELIVERY_FAILED) 강제(증거 미수신을 정상 종료로 오인 금지)·이미 비정상 rc 2 는 유지",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-139 OUT-06: fallback 기록 중 저장 공간 부족(ENOSPC) — 실패 기록·부분 파일 제거·stderr 전달로 rc 유지 ── */
  {
    await seedV3Single("RB139");
    const fb = freshPath("rb-139.fallback.json");
    const r = await runGuardStdoutFull(["--mode", "check"], { ROLLBACK_GUARD_TEST_FAULT: "result-fallback-enospc" }, fb);
    let j = null; try { j = JSON.parse(jsonLineOf(r.stderr)); } catch {}
    const rd = j?.resultDelivery ?? {};
    const marker = markerOf(r.stderr);
    const postPass = r.code === 2 && j !== null && rd.fallbackAttempted === true && rd.fallbackWritten === false
      && rd.fallbackError === "ENOSPC" && rd.stderrWritten === true && rd.delivered === true && rd.durable === false
      && !existsSync(fb) && stateOk(j) && marker.includes("fallbackError=ENOSPC") && marker.includes("fallbackWritten=false");
    const prePass = r.code === 2 && existsSync(fb); // pre: 토큰 무시하고 fallback 파일을 그대로 기록
    check("RB-139 (OUT-06)", "EXT-R13-09 fallback 기록 중 저장 공간 부족(ENOSPC) — 부분 쓰기 실패를 fallbackWritten=false·fallbackError=ENOSPC 로 기록·부분 파일 제거(!exists)·stderr 전달로 원래 rc 2 유지",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, fbExists: existsSync(fb), rd, marker, stateErrors: j ? stateContractErrors(j) : ["no-json"] });
    await resetTable();
  }

  /* ── RB-140 OUT-07: 기존 증거 파일과 fallback 경로 중복(백업 경로) — 덮어쓰기 거부·백업 무손상 ── */
  {
    await seedV3Pair("RB140");
    const backup = freshPath("rb-140-backup.json");
    const r = await runGuardStdoutFull(["--mode", "downgrade", "--backup", backup], {}, backup);
    let j = null; try { j = JSON.parse(jsonLineOf(r.stderr)); } catch {}
    const rd = j?.resultDelivery ?? {};
    let backupJson = null; try { backupJson = JSON.parse(readFileSync(backup, "utf8")); } catch {}
    const backupIntact = backupJson !== null && Array.isArray(backupJson.rows) && backupJson.rows.length === 2
      && backupJson.resultDelivery === undefined && backupJson.tool === "rollback_guard.mjs";
    const postPass = r.code === 0 && j !== null && rd.fallbackAttempted === true && rd.fallbackWritten === false
      && rd.fallbackError === "FALLBACK_PATH_CONFLICTS_BACKUP" && rd.stderrWritten === true && rd.delivered === true
      && backupIntact && (await envelopeCount()) === 0 && stateOk(j);
    const prePass = r.code === 0 && backupJson !== null && !backupIntact && backupJson.rows === undefined; // pre: writeFileSync 이 백업 파일을 결과 JSON 으로 덮어썼다
    check("RB-140 (OUT-07)", "EXT-R13-09 fallback 경로가 백업 파일과 동일 — 덮어쓰기 거부(FALLBACK_PATH_CONFLICTS_BACKUP)·백업 원본 무손상·stderr 전달로 rc 0 유지",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, rd, backupIntact, backupKeys: backupJson ? Object.keys(backupJson).slice(0, 8) : null,
        stateErrors: j ? stateContractErrors(j) : ["no-json"] });
    await resetTable();
  }

  /* ── RB-141 OUT-07(계속): 기존 완료 기록 경로와 fallback 경로 중복 — 완료 기록 무손상 ── */
  {
    await seedV3Pair("RB141");
    const backup = freshPath("rb-141-backup.json");
    const commitRecord = `${backup}.committed.json`;
    rmSync(commitRecord, { force: true });
    const r = await runGuardStdoutFull(["--mode", "downgrade", "--backup", backup], {}, commitRecord);
    let j = null; try { j = JSON.parse(jsonLineOf(r.stderr)); } catch {}
    const rd = j?.resultDelivery ?? {};
    let recJson = null; try { recJson = JSON.parse(readFileSync(commitRecord, "utf8")); } catch {}
    const recordIntact = recJson !== null && recJson.commitOutcome === "COMMITTED" && recJson.backupSha256 === j?.backupSha256
      && Array.isArray(recJson.downgradedIds) && typeof recJson.committedAt === "string"
      && recJson.backupPath === backup && recJson.resultDelivery === undefined;
    const postPass = r.code === 0 && j !== null && rd.fallbackAttempted === true && rd.fallbackWritten === false
      && rd.fallbackError === "FALLBACK_PATH_CONFLICTS_COMMIT_RECORD" && rd.delivered === true
      && recordIntact && (await envelopeCount()) === 0 && stateOk(j);
    const prePass = r.code === 0 && recJson !== null && !recordIntact && recJson.mode === "downgrade" && recJson.downgradedIds === undefined;
    check("RB-141 (OUT-07 완료기록)", "EXT-R13-09 fallback 경로가 완료 기록(<backup>.committed.json)과 동일 — 덮어쓰기 거부(FALLBACK_PATH_CONFLICTS_COMMIT_RECORD)·완료 기록 원본 무손상·stderr 전달로 rc 0 유지",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, rd, recordIntact, recordKeys: recJson ? Object.keys(recJson).slice(0, 8) : null,
        stateErrors: j ? stateContractErrors(j) : ["no-json"] });
    await resetTable();
  }

  /* ── RB-142 OUT-08: COMMIT 확정 이후 전달 실패 — DB COMMIT 사실 유지(롤백 아님)·fallback 정상 시 rc 0, 전 채널 실패 시 rc 7 ── */
  {
    const cases = {};
    // (a) COMMIT 확정 + stdout 실패 + fallback 정상 → fallback 에 COMMIT 사실 보존, rc 0
    {
      await seedV3Pair("RB142A");
      const fb = freshPath("rb-142a.fallback.json");
      const backup = freshPath("rb-142a.json");
      const r = await runGuardStdoutFull(["--mode", "downgrade", "--backup", backup], {}, fb);
      const fbText = existsSync(fb) ? readFileSync(fb, "utf8") : null;
      let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
      const rd = fbJson?.resultDelivery ?? {};
      const after = await snapshotRows();
      const postOk = r.code === 0 && fbJson !== null && fbJson.commitOutcome === "COMMITTED" && fbJson.databaseChanged === true
        && fbJson.dbChanged === 2 && fbJson.databaseOperationSucceeded === true && fbJson.operationSucceeded === true
        && fbJson.operationalEvidenceComplete === true && rd.stdoutWritten === false && rd.fallbackWritten === true
        && rd.delivered === true && rd.durable === true && rd.exitCode === 0 && stateOk(fbJson)
        && (await envelopeCount()) === 0 && after.length === 2;
      const preOk = r.code === 0 && fbJson !== null && fbJson.commitOutcome === "COMMITTED" && fbJson.databaseChanged === true;
      cases.commitConfirmedFallbackOk = { pass: PHASE === "post" ? postOk : preOk, code: r.code,
        commit: fbJson?.commitOutcome ?? null, dbChanged: fbJson?.dbChanged ?? null, rd };
    }
    // (b) COMMIT 확정 + stdout·stderr·fallback 전면 실패 → rc 7 이지만 DB COMMIT 은 유지(롤백 아님)
    {
      await seedV3Pair("RB142B");
      const backup = freshPath("rb-142b.json");
      const missingDir = `${TMP}/no-such-dir-b-${Date.now()}/fb.json`;
      const r = await runGuardAllFull(["--mode", "downgrade", "--backup", backup], {}, missingDir);
      const after = await snapshotRows();
      const committedInDb = after.length === 2 && after.every((x) => !hasEnvelopeMarker(x.correctedExtracted))
        && sameJson(after[0].correctedExtracted, draft("RB142BA 초안")) && (await envelopeCount()) === 0;
      const postOk = r.code === 7 && committedInDb;
      const preOk = r.code === 0 && committedInDb;
      cases.commitConfirmedDeliveryLost = { pass: PHASE === "post" ? postOk : preOk, code: r.code, committedInDb };
    }
    check("RB-142 (OUT-08)", "EXT-R13-09 COMMIT 확정 이후 전달 실패 — (a) fallback 정상: COMMIT 사실·dbChanged 보존·rc 0 (b) 전 채널 실패: DB COMMIT 유지(롤백 아님)·rc 0 대신 rc 7",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-143 OUT-09: 이전 실행의 결과 파일 존재 — O_EXCL 거부(덮어쓰기 0)·오래된 결과와 runId 구분 ── */
  {
    await seedV3Single("RB143");
    const fb = freshPath("rb-143.fallback.json");
    const staleText = JSON.stringify({ runId: "previous-run-rb143", stale: true }) + "\n";
    writeFileSync(fb, staleText);
    const r = await runGuardStdoutFull(["--mode", "check"], {}, fb);
    let j = null; try { j = JSON.parse(jsonLineOf(r.stderr)); } catch {}
    const rd = j?.resultDelivery ?? {};
    const marker = markerOf(r.stderr);
    const fbText = readFileSync(fb, "utf8");
    const staleIntact = fbText === staleText;
    const postPass = r.code === 2 && j !== null && rd.fallbackAttempted === true && rd.fallbackWritten === false
      && rd.fallbackError === "FALLBACK_EXISTS" && rd.stderrWritten === true && rd.delivered === true && rd.durable === false
      && staleIntact && typeof j.runId === "string" && j.runId !== "previous-run-rb143"
      && marker.includes(`runId=${j.runId}`) && marker.includes("fallbackError=FALLBACK_EXISTS") && stateOk(j);
    const prePass = r.code === 2 && fbText !== staleText; // pre: 기존 결과 파일을 새 결과로 덮어썼다
    check("RB-143 (OUT-09)", "EXT-R13-09 이전 실행의 결과 파일 존재 — O_EXCL 로 덮어쓰기 거부(FALLBACK_EXISTS)·오래된 파일 내용 보존·새 runId 로 구분(마커·JSON 대응)·stderr 전달로 rc 2 유지",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, rd, staleIntact, runId: j?.runId ?? null, marker,
        stateErrors: j ? stateContractErrors(j) : ["no-json"] });
    await resetTable();
  }

  /* ── RB-144 OUT-10: 읽는 소비자가 중단된 장시간 대기 — 마감시간(700ms) 내 포기·fallback 기록·무한 대기 금지 ── */
  {
    const LARGE_N = 4000;
    await insertLargeV3(LARGE_N);
    const fb = freshPath("rb-144.fallback.json");
    const t0 = Date.now();
    const run = await new Promise((resolve) => {
      // stdout 파이프를 아무도 읽지 않는다(소비자 중단). stderr 는 ignore(/dev/null) — 정상 수신.
      // pre(r13b-1) 는 벽시계 마감이 없어(스핀 200000회) 오래 막힌다 → 6초 제한 후 SIGKILL 로 결함 재현.
      const env = { ...process.env, ROLLBACK_GUARD_RESULT_FALLBACK: fb, ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS: "700" };
      const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), "--mode", "check"], {
        env, stdio: ["ignore", "pipe", "ignore"],
      });
      let timedOut = false;
      const timer = setTimeout(() => { timedOut = true; try { child.kill("SIGKILL"); } catch {} }, 6000);
      child.on("exit", (code, signal) => {
        clearTimeout(timer);
        try { child.stdout.destroy(); } catch {}
        resolve({ code, signal, timedOut, elapsedMs: Date.now() - t0 });
      });
    });
    const fbText = existsSync(fb) ? readFileSync(fb, "utf8") : null;
    let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
    const rd = fbJson?.resultDelivery ?? {};
    const postPass = !run.timedOut && run.code === 2 && run.elapsedMs < 5000 && fbJson !== null
      && fbJson.nonLegacyRows?.length === LARGE_N && rd.stdoutWritten === false && rd.stdoutError === "DELIVERY_TIMEOUT"
      && rd.stderrWritten === true && rd.fallbackWritten === true && rd.delivered === true && rd.durable === true
      && rd.exitCode === 2 && stateOk(fbJson);
    // pre: 6초 안에 끝나지 못했다(무기한 대기 — 200000회 스핀까지 수천 초).
    const prePass = run.timedOut === true;
    check("RB-144 (OUT-10)", "EXT-R13-09 읽는 소비자가 중단된 장시간 대기 — stdout 마감시간(700ms) 초과 시 DELIVERY_TIMEOUT 으로 포기·fallback 기록(durable)·stderr 전달로 rc 2·5초 내 종료(무한 대기 금지)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: run.code, timedOut: run.timedOut, elapsedMs: run.elapsedMs,
        fbExists: fbText !== null, rd, stateErrors: fbJson ? stateContractErrors(fbJson) : ["no-json"] });
    await resetTable();
  }

  /* ── RB-145: 실행 ID(runId) 고유성·대응 — 두 실행은 서로 다른 runId, 실패 사본·마커·fallback JSON 이 같은 runId ── */
  {
    await seedV3Single("RB145");
    const r1 = await runGuard(["--mode", "check"]);
    const r2 = await runGuard(["--mode", "check"]);
    const j1 = r1.json || {};
    const j2 = r2.json || {};
    const fb = freshPath("rb-145.fallback.json");
    const r3 = await runGuardStdoutFull(["--mode", "check"], {}, fb);
    let fbJson = null; try { fbJson = JSON.parse(readFileSync(fb, "utf8")); } catch {}
    const marker = markerOf(r3.stderr);
    const uuidRe = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
    const postPass = typeof j1.runId === "string" && uuidRe.test(j1.runId) && typeof j2.runId === "string"
      && j1.runId !== j2.runId && j1.resultDelivery?.runId === j1.runId && j2.resultDelivery?.runId === j2.runId
      && fbJson !== null && fbJson.runId !== j1.runId && fbJson.runId !== j2.runId
      && fbJson.resultDelivery?.runId === fbJson.runId && marker.includes(`runId=${fbJson.runId}`)
      && fbJson.resultDelivery?.fallbackWritten === true && fbJson.resultDelivery?.delivered === true
      && existsSync(fb) && stateOk(fbJson);
    const prePass = j1.runId === undefined && j2.runId === undefined && fbJson !== null && fbJson.runId === undefined;
    check("RB-145", "EXT-R13-09 실행 ID 고유·대응 — 연속 실행은 서로 다른 runId, 실패 사본 JSON·stderr 마커·fallback 파일이 같은 실행 runId 로 묶이고 sha256 일치",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, run1: j1.runId ?? null, run2: j2.runId ?? null, failRun: fbJson?.runId ?? null, marker });
    await resetTable();
  }

  const results = {
    phase: PHASE, guard: GUARD, guardSha256: GUARD_SHA, modulePath: PRODUCT_MODULE,
    startedAt: new Date().toISOString(), checks,
  };
  results.summary = {
    total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length,
    failed: checks.filter((c) => !c.pass).map((c) => c.id),
  };
  writeFileSync(`${OUT_DIR}/r14b-rb.json`, JSON.stringify(results, null, 2) + "\n");
  for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 1500)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
  process.exit(results.summary.fail === 0 ? 0 : 1);
}

await main().catch(async (error) => {
  try { writeFileSync(`${OUT_DIR}/r14b-rb.json`, JSON.stringify({ summary: { error: String(error && error.stack) }, checks }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
}).finally(async () => { try { await client?.end(); } catch {} });
