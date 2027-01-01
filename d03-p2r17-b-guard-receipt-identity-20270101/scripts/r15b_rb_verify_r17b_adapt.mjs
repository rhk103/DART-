// D-03 P2-R15-B (R17-B 적응본 r15b_rb_verify_r17b_adapt.mjs, r16b 적응본 기반) — EXT-R14-06 · EXT-R14-07 · EXT-R14-08 · EXT-R14-09 표적 시험 RB-146~159 (실 PG18.7 127.0.0.1:55484)
//   R17-B 적응(최소·투명 공개): EXT-R16-04 로 receipt 의 snapshotNowOnDisk·snapshotNowOnDiskSha256 이 제거되고 snapshotObservation{intended,disk} 로
//   분리됐으므로 RB-152·RB-153 의 그 두 필드 단언만 새 구조의 동치 단언(disk.replacementObserved/readbackStatus=MATCH, observedSha256=intended.sha256=파일 sha)으로 바꿨다.
//   r16b_rb_verify_r16b_adapt.mjs 원본은 무수정 보존한다.
//   R16-B 적응(최소·투명 공개): EXT-R15-07 로 최종 스냅샷의 `fallbackFinalized:true` 선기록이 제거되었으므로, 그 단언만
//   `finalizationSelfCertified:false` + 별도 receipt(`finalizationReceiptPath`)의 finalize.replaced/사후 관찰값 확인으로 바꿨다.
//   그 밖의 단언·기대값은 R15-B 원본과 동일하다(원본 r15b_rb_verify.mjs 는 무수정 보존).
//   EXT-R14-06 (RB-146~148): 손상 v3 RESTORE 대상 신원 부재·형상 오류·동일 공시 내 상충 복원 계보(원본 귀속) 강제 격리
//   EXT-R14-07 (RB-149~151): 미등록 commitOutcome·재대조 필요+자동 기동 허용 동시·상태 계약 위반 시 rollbackAllowed 잔존 차단
//   EXT-R14-08 (RB-152~153): fallback JSON 실제 관찰값 갱신(선기록 금지)·durable 4조건 분리(부모 fsync 실패 과대 주장 금지)
//   EXT-R14-09 (RB-154~157): 전체 전달 예산(하위 마감 분리·부분 쓰기 후 경과 검사)·rc 7 DB 재대조(runId)·rc 6 사실/전달 분리
//   적용 범위 확인 (RB-158~159): 비대상 행 신원 변화·부분 복원(resume) 상태 신원 변화 집합 검증
//   env: DATABASE_URL · R2B_TREE · R2B_OUT_DIR · R10C_GUARD (가드 경로) · R10C_PHASE (pre|post)
//   pre  = r14b-1 기준선(c2a71b79…) — 결함 재현 / post = r15b-1 — 전건 PASS 확인
//   실 PG18.7(127.0.0.1:55478) · R14-G v3 최종 후보 트리(tree 617ef63c…)의 dist/lib/correction-history-snapshot.mjs 사용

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


  /* ══════════ EXT-R14-06 — 손상 v3 RESTORE 대상 신원·원본 귀속(RB-146~148) ══════════ */

  const uuidRe = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
  const hasText = (t, ...needles) => needles.every((n) => t.includes(n));
  async function corruptSeal(row) {
    const tampered = clone(row.env);
    tampered.integrity = `sha256:${"1".repeat(64)}`;
    await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [row.id, JSON.stringify(tampered)]);
  }
  async function createV2Target({ disclosureId = D1, receiptNo = R1, note = "v2target" } = {}) {
    const id = (await q(`INSERT INTO ${T_NAME} (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
      VALUES ($1, $2, '{"note":"S0"}'::jsonb, '{"r15bPlaceholder":true}'::jsonb, $3, '2099-12-31T09:00:00+09:00'::timestamptz) RETURNING id`,
      [disclosureId, receiptNo, `R15B ${note}`])).rows[0].id;
    const env = encodeCorrectionHistoryEnvelope({ submittedDraft: draft(`${note} 초안`), afterStored: stored(`${note} 직후`),
      source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null });
    await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [id, JSON.stringify(env)]);
    return { id, env };
  }

  /* ── RB-146: 손상 RESTORE 의 대상 접수번호 부재 → 입증 불가 강제 격리 ── */
  {
    await resetTable();
    let schemaAltered = false;
    try {
      // 실 스키마 dart_disclosure_extraction_corrections.receipt_no 는 NOT NULL 이다 — 이 반례는 제약이 사라진
      // 수동 백업 재구성/사본에서 생기는 "대상 신원 부재"를 가드 자체가 fail-closed 로 막는지 본다(샌드박스에서만 제약 해제).
      await q(`ALTER TABLE ${T_NAME} ALTER COLUMN receipt_no DROP NOT NULL`);
      schemaAltered = true;
      const target = await createV2Target({ receiptNo: null, note: "RB146 target" });
      const row = await insertV3Row({ operation: "RESTORE", note: "RB146", restoreOfCorrectionId: target.id, submittedDraft: draft("RB146 대체초안") });
      await corruptSeal(row);
      const before = await rawSnapshot();
      const chk = await runGuard(["--mode", "check"]);
      const cj = chk.json || {};
      const nl = (cj.nonLegacyRows ?? []).find((x) => x.id === row.id) ?? {};
      const backup = freshPath("rb-146.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await rawSnapshot();
      const b = (dj.blocking ?? []).find((x) => x.id === row.id) ?? {};
      const postPass = chk.code === 2 && nl.kind === "block_untrusted" && nl.issueClass === "provenance"
        && nl.provenanceStatus === "unproven" && nl.provenanceIssue === "RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT"
        && nl.shapeIssue === "ENVELOPE_INTEGRITY_MISMATCH" && nl.exemptibleWithAllowUntrusted === false
        && dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
        && b.provenanceStatus === "unproven" && b.provenanceIssue === "RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT"
        && b.shapeIssue === "ENVELOPE_INTEGRITY_MISMATCH" && b.hasFallbackDraft === false && b.fallbackDraftWithheld === true
        && b.exemptibleWithAllowUntrusted === false
        && JSON.stringify(dj.forcedQuarantineRowIds ?? []) === JSON.stringify([row.id])
        && sameJson(before, after) && (await envelopeCount()) === 2 && !existsSync(backup) && stateOk(dj) && stateOk(cj);
      // pre(r14b-1): 대상 접수번호 null 이면 불일치 검사를 건너뛰어 손상 RESTORE 가 provenanceStatus=proven·exemptible=true 로 분류된다(결함).
      const prePass = nl.kind === "block_untrusted" && nl.issueClass === "shape" && nl.provenanceStatus === "proven"
        && nl.exemptibleWithAllowUntrusted === true;
      check("RB-146", "EXT-R14-06 손상 RESTORE 의 대상 접수번호 부재(제약 이탈 수동 재구성 스키마) → 입증 불가 강제 격리(rc 3·UNTRUSTED_PROVENANCE_QUARANTINED·provenanceStatus=unproven·RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT·대체 초안 미보존·DB 무변경)",
        PHASE === "post" ? postPass : prePass,
        { phase: PHASE, schemaAlteredForReachability: "receipt_no NOT NULL → DROP NOT NULL(반례 도달용)", chk: chk.code, dg: dg.code,
          code: dj.code ?? null, nl, blocking: b, forced: dj.forcedQuarantineRowIds ?? null, stateErrors: stateOk(dj) ? [] : stateContractErrors(dj) });
    } finally {
      if (schemaAltered) { try { await q(`ALTER TABLE ${T_NAME} ALTER COLUMN receipt_no SET NOT NULL`); } catch {} }
      await resetTable();
    }
  }

  /* ── RB-147: 손상 RESTORE 의 대상 공시 ID 형상 오류(NUL·양의 안전 정수 아님) → 입증 불가 강제 격리 ── */
  {
    await resetTable();
    const target = await createV2Target({ note: "RB147 target" });
    // disclosure_id 는 실 스키마에서도 nullable — 행 메타데이터만 형상 오류(NULL)로 만들고 봉투는 정상(v2 direct)으로 둔다.
    await q(`UPDATE ${T_NAME} SET disclosure_id = NULL WHERE id = $1`, [target.id]);
    const row = await insertV3Row({ operation: "RESTORE", note: "RB147", restoreOfCorrectionId: target.id, submittedDraft: draft("RB147 대체초안") });
    await corruptSeal(row);
    const before = await rawSnapshot();
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const nl = (cj.nonLegacyRows ?? []).find((x) => x.id === row.id) ?? {};
    const backup = freshPath("rb-147.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
    const dj = dg.json || {};
    const after = await rawSnapshot();
    const b = (dj.blocking ?? []).find((x) => x.id === row.id) ?? {};
    const postPass = chk.code === 2 && nl.kind === "block_untrusted" && nl.issueClass === "provenance"
      && nl.provenanceStatus === "unproven" && nl.provenanceIssue === "RESTORE_TARGET_DISCLOSURE_IDENTITY_INVALID"
      && nl.shapeIssue === "ENVELOPE_INTEGRITY_MISMATCH" && nl.exemptibleWithAllowUntrusted === false
      && dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
      && b.provenanceStatus === "unproven" && b.provenanceIssue === "RESTORE_TARGET_DISCLOSURE_IDENTITY_INVALID"
      && b.hasFallbackDraft === false && b.fallbackDraftWithheld === true
      && JSON.stringify(dj.forcedQuarantineRowIds ?? []) === JSON.stringify([row.id])
      && sameJson(before, after) && (await envelopeCount()) === 2 && !existsSync(backup) && stateOk(dj) && stateOk(cj);
    const prePass = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 2;
    check("RB-147", "EXT-R14-06 손상 RESTORE 의 대상 공시 ID 형상 오류(NULL — 실 스키마에서도 도달 가능) → 입증 불가 강제 격리(rc 3·provenanceStatus=unproven·RESTORE_TARGET_DISCLOSURE_IDENTITY_INVALID·대체 초안 미보존·DB 무변경)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, chk: chk.code, dg: dg.code, code: dj.code ?? null, nl, blocking: b, forced: dj.forcedQuarantineRowIds ?? null,
        stateErrors: stateOk(dj) ? [] : stateContractErrors(dj) });
    await resetTable();
  }

  /* ── RB-148: 동일 공시 내 상충 복원 계보 — 대상 행의 원천 귀속(originCorrectionId 불일치) 검증 ── */
  {
    const cases = {};
    // (a) 손상 RESTORE(봉인 훼손) + --allow-untrusted, 대상 행 봉투는 같은 공시 다른 행 id(999)에 결박된 유효 v3
    {
      await resetTable();
      const target = await insertV3Row({ operation: "EDIT", note: "RB148A-T", originCorrectionId: 999 });
      const row = await insertV3Row({ operation: "RESTORE", note: "RB148A", restoreOfCorrectionId: target.id, submittedDraft: draft("RB148A 대체초안") });
      await corruptSeal(row);
      const before = await rawSnapshot();
      const chk = await runGuard(["--mode", "check"]);
      const cj = chk.json || {};
      const nl = (cj.nonLegacyRows ?? []).find((x) => x.id === row.id) ?? {};
      const backup = freshPath("rb-148a.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await rawSnapshot();
      const b = (dj.blocking ?? []).find((x) => x.id === row.id) ?? {};
      const postPass = chk.code === 2 && nl.kind === "block_untrusted" && nl.issueClass === "provenance"
        && nl.provenanceStatus === "conflict" && nl.provenanceIssue === "RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH"
        && nl.shapeIssue === "ENVELOPE_INTEGRITY_MISMATCH" && nl.exemptibleWithAllowUntrusted === false
        && dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
        && b.provenanceStatus === "conflict" && b.provenanceIssue === "RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH"
        && b.hasFallbackDraft === false && b.fallbackDraftWithheld === true
        && (dj.forcedQuarantineRowIds ?? []).includes(row.id) && (dj.forcedQuarantineRowIds ?? []).includes(target.id)
        && sameJson(before, after) && (await envelopeCount()) === 2 && !existsSync(backup) && stateOk(dj) && stateOk(cj);
      // pre(r14b-1): 대상 봉투는 direct 로 해독되고 source 만 같으면 proven → 손상 RESTORE 가 --allow-untrusted 대상(proven·exemptible=true)으로 통과한다(결함).
      const prePass = nl.provenanceStatus === "proven" && nl.exemptibleWithAllowUntrusted === true;
      cases.damagedRestore = { pass: PHASE === "post" ? postPass : prePass, chk: chk.code, dg: dg.code, code: dj.code ?? null, nl, blocking: b, forced: dj.forcedQuarantineRowIds ?? null };
    }
    // (b) 정상(direct) RESTORE 행(봉인 정상) + 같은 상충 대상 → rollbackTrustIssue 경로도 차단
    {
      await resetTable();
      const target = await insertV3Row({ operation: "EDIT", note: "RB148B-T", originCorrectionId: 777 });
      const row = await insertV3Row({ operation: "RESTORE", note: "RB148B", restoreOfCorrectionId: target.id, submittedDraft: draft("RB148B 대체초안") });
      const before = await rawSnapshot();
      const chk = await runGuard(["--mode", "check"]);
      const cj = chk.json || {};
      const nl = (cj.nonLegacyRows ?? []).find((x) => x.id === row.id) ?? {};
      const backup = freshPath("rb-148b.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
      const dj = dg.json || {};
      const after = await rawSnapshot();
      const b = (dj.blocking ?? []).find((x) => x.id === row.id) ?? {};
      const postPass = chk.code === 2 && nl.kind === "block_untrusted" && nl.issueClass === "provenance"
        && nl.provenanceStatus === "conflict" && nl.provenanceIssue === "RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH"
        && nl.exemptibleWithAllowUntrusted === false
        && dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
        && b.provenanceStatus === "conflict" && b.provenanceIssue === "RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH"
        && b.hasFallbackDraft === false && (dj.forcedQuarantineRowIds ?? []).includes(row.id)
        && sameJson(before, after) && (await envelopeCount()) === 2 && !existsSync(backup) && stateOk(dj) && stateOk(cj);
      // pre(r14b-1): 상충 대상 행만 막히고 정상 direct RESTORE 행은 downgrade 대상으로 통과한다(결함).
      const prePass = nl.kind === "downgrade_to_draft";
      cases.directRestore = { pass: PHASE === "post" ? postPass : prePass, chk: chk.code, dg: dg.code, code: dj.code ?? null, nl, blocking: b, forced: dj.forcedQuarantineRowIds ?? null };
    }
    check("RB-148", "EXT-R14-06 동일 공시 내 상충 복원 계보(대상 행 originCorrectionId 가 다른 행 id 에 결박) → 원본 귀속 검증 실패로 강제 격리(rc 3·RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH·conflict) — 손상 경로·정상 direct 경로 모두",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ══════════ EXT-R14-07 — 상태 계약: 닫힌 commitOutcome 목록·행동 권한(RB-149~151) ══════════ */

  /* ── RB-149: 미등록 commitOutcome → 계약 위반·rc 0 금지 ── */
  {
    await resetTable();
    await insertRow({ corr: { fundingAmount: 1, legacyNote: "RB149 legacy" }, reason: "RB149 legacy" }); // check rc 0 경로
    const run = await runGuard(["--mode", "check"], { ROLLBACK_GUARD_TEST_FAULT: "state-contract-corrupt:unregistered-commit-outcome" });
    const j = run.json || {};
    const v = j.stateContractViolations ?? [];
    const postPass = run.code === 1 && j.stateContractValid === false
      && v.some((x) => String(x).includes("commitOutcome:unregistered:UNRECOGNIZED_STATE"))
      && j.commitOutcome === "UNRECOGNIZED_STATE" // NOT_STARTED 로 자동 해석하지 않는다
      && j.stateContractEnforcedExitCode === 1 && j.stateContractOriginalExitCode === 0 && j.exitCode === 1
      && j.legacyCodeStartAllowed === false && j.operationalCutoverPrerequisitesMet === false && j.rollbackAllowed === false
      && j.reconciliationRequired === true && j.operatorInterventionRequired === true
      && j.databaseReconciliationRequired === true && j.evidenceRepairRequired === true;
    // pre(r14b-1): 새 주입 토큰 미지원 → 주입 없이 정상 rc 0·stateContractValid=true (r14b-1 의 미등록 상태 통과 결함은 별도 applyStateContract 추출 단위 시험으로 증명).
    const prePass = run.code === 0 && j.stateContractValid === true && j.commitOutcome === "NOT_STARTED";
    check("RB-149", "EXT-R14-07 미등록 commitOutcome(UNRECOGNIZED_STATE) → 닫힌 허용목록 위반(stateContractValid=false·rc 0 금지 1 강제·NOT_STARTED 강등 금지·행동 권한 전부 false·재대조/개입 요구)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: run.code, valid: j.stateContractValid ?? null, commitOutcome: j.commitOutcome ?? null, violations: v,
        enforced: j.stateContractEnforcedExitCode ?? null, rollbackAllowed: j.rollbackAllowed ?? null });
    await resetTable();
  }

  /* ── RB-150: 재대조 필요(파생) + 자동 기동 허용(legacyCodeStartAllowed=true) 동시 존재 → 행동 권한 차단 ── */
  {
    await seedV3Single("RB150");
    const run = await runGuard(["--mode", "check"], { ROLLBACK_GUARD_TEST_FAULT: "state-contract-corrupt:recheck-required-with-start-allowed" });
    const j = run.json || {};
    const v = j.stateContractViolations ?? [];
    const postPass = run.code === 2 && j.stateContractValid === false
      && v.some((x) => String(x).includes("legacyCodeStartAllowed:with-reconciliation-or-intervention-required"))
      && j.commitOutcome === "COMMITTED_RECHECK_FAILED" && j.externalRecheckVerified === false
      && j.reconciliationRequired === true && j.operatorInterventionRequired === true
      && j.legacyCodeStartAllowed === false && j.rollbackAllowed === false && j.operationalCutoverPrerequisitesMet === false
      && j.operationalCutoverReady === false && j.operationalCutoverComplete === false;
    // pre(r14b-1): 새 주입 토큰 미지원(주입 없음) → 정상 rc 2·stateContractValid=true. 결함은 applyStateContract 추출 단위 시험으로 증명.
    const prePass = run.code === 2 && j.stateContractValid === true && j.legacyCodeStartAllowed === false;
    check("RB-150", "EXT-R14-07 재대조 필요(COMMITTED_RECHECK_FAILED·externalRecheck=false)와 자동 기동 허용(legacyCodeStartAllowed=true) 동시 존재 → 최종 불변식 위반·행동 권한 전부 false(stateContractValid=false·legacyCodeStartAllowed=false·rollbackAllowed=false)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: run.code, valid: j.stateContractValid ?? null, violations: v,
        legacyCodeStartAllowed: j.legacyCodeStartAllowed ?? null, rollbackAllowed: j.rollbackAllowed ?? null, reconciliationRequired: j.reconciliationRequired ?? null });
    await resetTable();
  }

  /* ── RB-151: 상태 계약 위반 + rollbackAllowed 잔존 → 필드 의미 일관성(위반 시 행동 권한 false) ── */
  {
    await seedV3Single("RB151");
    const run = await runGuard(["--mode", "check"], { ROLLBACK_GUARD_TEST_FAULT: "state-contract-corrupt:rollback-allowed-residual" });
    const j = run.json || {};
    const v = j.stateContractViolations ?? [];
    const postPass = run.code === 2 && j.stateContractValid === false
      && v.some((x) => String(x).includes("databaseChanged:must-be-null-when-commit-unknown"))
      && j.rollbackAllowed === false && j.legacyCodeStartAllowed === false && j.operationalCutoverPrerequisitesMet === false
      && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null && j.databaseOperationSucceeded === null
      && j.reconciliationRequired === true && j.operatorInterventionRequired === true;
    // pre(r14b-1): 새 주입 토큰 미지원(주입 없음) → 정상 rc 2·stateContractValid=true. 결함은 applyStateContract 추출 단위 시험으로 증명.
    const prePass = run.code === 2 && j.stateContractValid === true;
    check("RB-151", "EXT-R14-07 상태 계약 위반 + rollbackAllowed 잔존 → fail-closed 가 행동 권한을 일괄 false 로 강하(rollbackAllowed=false·legacyCodeStartAllowed=false·operationalCutoverPrerequisitesMet=false·stateContractValid=false)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: run.code, valid: j.stateContractValid ?? null, rollbackAllowed: j.rollbackAllowed ?? null, violations: v });
    await resetTable();
  }

  /* ══════════ EXT-R14-08 — fallback JSON 실제 사실 기록·내구성 분리(RB-152~153) ══════════ */

  /* ── RB-152: stdout 실패 · fallback 성공 · stderr 실패 → 실제 실패를 성공으로 기록 금지 ── */
  {
    await seedV3Single("RB152");
    const fb = freshPath("rb-152.fallback.json");
    const r = await runGuardAllFull(["--mode", "check"], {}, fb);
    const fbText = existsSync(fb) ? readFileSync(fb, "utf8") : null;
    let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
    const rd = fbJson?.resultDelivery ?? {};
    const rcptPath = rd.finalizationReceiptPath;
    let rcpt = null; try { rcpt = rcptPath && existsSync(rcptPath) ? JSON.parse(readFileSync(rcptPath, "utf8")) : null; } catch {}
    const postPass = r.code === 2 && fbJson !== null
      && rd.stdoutAttempted === true && rd.stdoutWritten === false && typeof rd.stdoutError === "string"
      && rd.stderrAttempted === true && rd.stderrWritten === false && typeof rd.stderrError === "string"
      && rd.stderrDelivery === "FAILED"
      && rd.fallbackWritten === true && rd.fallbackContentWritten === true && rd.fallbackFileSynced === true
      && rd.fallbackDirectorySynced === true && rd.fallbackReadbackVerified === true
      && rd.fallbackFinalized === undefined && rd.finalizationSelfCertified === false
      && rcpt !== null && rcpt.finalize?.replaced === true && rcpt.finalize?.directorySyncedAfterReplace === true
      && rcpt.finalize?.postReplaceReadbackVerified === true && rcpt.snapshotObservation?.disk?.replacementObserved === true
      && rcpt.snapshotObservation?.disk?.readbackStatus === "MATCH"
      && rcpt.snapshotObservation?.disk?.observedSha256 === sha256Hex(fbText)
      && rcpt.snapshotObservation?.intended?.sha256 === sha256Hex(fbText) && rcpt.runId === fbJson.runId
      && rd.delivered === true && rd.durable === true && rd.durableScope === "PROVISIONAL_SNAPSHOT_AFTER_STAGE1_WRITE" && rd.exitCode === 2
      && rd.snapshotPhase === "FINAL_AFTER_DELIVERY" && typeof rd.deliveryElapsedMs === "number"
      && rd.completedAt === null && rd.totalDeliveryElapsedMs === null
      && rd.fallbackAttempted === true && rd.fallbackError === null
      && stateOk(fbJson);
    // pre(r14b-1): fallback JSON 이 stderr 시도 전에 stderrWritten=true·delivered=true 를 선기록했다.
    const prePass = fbJson !== null && fbJson.resultDelivery?.stderrWritten === true && r.code === 2;
    check("RB-152", "EXT-R14-08 stdout 실패·fallback 성공·stderr 실패 — fallback JSON 을 실제 관찰값으로 갱신(stderrWritten=false·stderrDelivery=FAILED·stderrError 기록·delivered=true 는 fallback 경유·durable=true 4조건 충족) → 실제 실패를 성공으로 선기록 금지",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, fbExists: fbText !== null, rd, receipt: rcpt, stateErrors: fbJson ? stateContractErrors(fbJson) : ["no-json"] });
    await resetTable();
  }

  /* ── RB-153: fallback 파일 fsync 성공 · 부모 디렉터리 fsync 실패 → durable 과대 주장 금지 ── */
  {
    await seedV3Single("RB153");
    const fb = freshPath("rb-153.fallback.json");
    const r = await runGuardStdoutFull(["--mode", "check"], { ROLLBACK_GUARD_TEST_FAULT: "result-fallback-dirfsync-fail" }, fb);
    const fbText = existsSync(fb) ? readFileSync(fb, "utf8") : null;
    let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
    let stderrJson = null; try { stderrJson = JSON.parse(jsonLineOf(r.stderr)); } catch {}
    const rd = fbJson?.resultDelivery ?? {};
    const srd = stderrJson?.resultDelivery ?? {};
    const marker = markerOf(r.stderr);
    let rcpt = null; try { rcpt = rd.finalizationReceiptPath && existsSync(rd.finalizationReceiptPath) ? JSON.parse(readFileSync(rd.finalizationReceiptPath, "utf8")) : null; } catch {}
    const postPass = r.code === 2 && fbJson !== null
      && rd.fallbackContentWritten === true && rd.fallbackFileSynced === true
      && rd.fallbackDirectorySynced === false && rd.fallbackReadbackVerified === true
      && rd.fallbackWritten === true && rd.durable === false && rd.delivered === true
      && rd.stderrWritten === true && rd.stderrDelivery === "DELIVERED"
      && rd.fallbackFinalized === undefined && rd.finalizationSelfCertified === false
      && rcpt !== null && rcpt.finalize?.replaced === true && rcpt.finalize?.directorySyncedAfterReplace === true
      && rcpt.snapshotObservation?.disk?.replacementObserved === true && rcpt.snapshotObservation?.disk?.readbackStatus === "MATCH"
      && srd.fallbackDirectorySynced === false && srd.durable === false && srd.delivered === true
      && marker.includes("durable=false") && marker.includes("directorySynced=false")
      && stateOk(fbJson) && stateOk(stderrJson);
    // pre(r14b-1): 토큰 미구현 — 부모 fsync 실패 시나리오 없음, durable=written.
    const prePass = fbJson !== null && fbJson.resultDelivery?.durable === true && fbJson.resultDelivery?.fallbackDirectorySynced === undefined;
    check("RB-153", "EXT-R14-08 fallback 파일 fsync 성공·부모 디렉터리 fsync 실패(주입) → durable=false(과대 주장 금지)·contentWritten/fileSynced/readbackVerified=true 와 directorySynced=false 를 분리 기록·파일은 남아 stderr 로 전달",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, fbExists: fbText !== null, rd, stderrRd: srd, marker, receipt: rcpt,
        stateErrors: fbJson ? stateContractErrors(fbJson) : ["no-json"] });
    await resetTable();
  }

  /* ══════════ EXT-R14-09 — 전달 전체 마감시간·전달 사실 분리(RB-154~157) ══════════ */

  function runGuardSlowStdout(args, extraEnv, fallbackPath, opts) {
    return new Promise((resolve) => {
      const env = { ...process.env, ...extraEnv };
      if (fallbackPath !== undefined) env.ROLLBACK_GUARD_RESULT_FALLBACK = fallbackPath;
      const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), ...args], { env, stdio: ["ignore", "pipe", "pipe"] });
      const t0 = Date.now();
      let readBytes = 0; let err = "";
      child.stderr.on("data", (d) => { err += d.toString(); });
      let pumping = false;
      child.stdout.on("readable", () => {
        if (pumping) return; pumping = true;
        const pump = () => {
          const buf = child.stdout.read(opts.chunk);
          if (buf === null) { pumping = false; return; }
          readBytes += buf.length;
          setTimeout(pump, opts.intervalMs);
        };
        pump();
      });
      let timedOut = false;
      const timer = setTimeout(() => { timedOut = true; try { child.kill("SIGKILL"); } catch {} }, opts.timeoutMs || 10000);
      child.on("exit", (code, signal) => { clearTimeout(timer); try { child.stdout.destroy(); } catch {}
        resolve({ code, signal, timedOut, readBytes, stderr: err, elapsedMs: Date.now() - t0, exitAt: Date.now() }); });
    });
  }
  function runGuardUnreadPipes(args, extraEnv, fallbackPath) {
    return new Promise((resolve) => {
      const env = { ...process.env, ...extraEnv };
      if (fallbackPath !== undefined) env.ROLLBACK_GUARD_RESULT_FALLBACK = fallbackPath;
      const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), ...args], { env, stdio: ["ignore", "pipe", "pipe"] });
      const t0 = Date.now();
      let timedOut = false;
      const timer = setTimeout(() => { timedOut = true; try { child.kill("SIGKILL"); } catch {} }, 12000);
      child.on("exit", (code, signal) => { clearTimeout(timer); try { child.stdout.destroy(); } catch {} try { child.stderr.destroy(); } catch {}
        resolve({ code, signal, timedOut, elapsedMs: Date.now() - t0, exitAt: Date.now() }); });
    });
  }

  /* ── RB-154: 부분 쓰기가 계속 성공하는 느린 소비자 + 전체 마감 초과 → 하나의 전체 마감 계약 ── */
  {
    const BUDGET = 600;
    await insertLargeV3(4000);
    const fb = freshPath("rb-154.fallback.json");
    const r = await runGuardSlowStdout(["--mode", "check"], { ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS: String(BUDGET) }, fb, { chunk: 2048, intervalMs: 4, timeoutMs: 10000 });
    const fbText = existsSync(fb) ? readFileSync(fb, "utf8") : null;
    let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
    const rd = fbJson?.resultDelivery ?? {};
    const fbBytes = fbText ? Buffer.byteLength(fbText) : 0;
    const postPass = !r.timedOut && r.code === 2 && fbJson !== null && fbJson.nonLegacyRows?.length === 4000
      && rd.stdoutWritten === false && rd.stdoutError === "DELIVERY_TIMEOUT"
      && typeof rd.stdoutDeadlineMs === "number" && rd.stdoutDeadlineMs > 0 && rd.stdoutDeadlineMs <= Math.floor(BUDGET * 0.5) + 5
      && rd.deliveryBudgetMs === BUDGET && typeof rd.deliveryElapsedMs === "number" && rd.deliveryElapsedMs <= BUDGET
      && rd.deliveryDeadlineExceeded === false && rd.fallbackWritten === true && rd.fallbackDirectorySynced === true
      && rd.delivered === true && rd.durable === true && rd.exitCode === 2
      && rd.fallbackFinalized === undefined && rd.finalizationSelfCertified === false
      && (() => { try { const rc = JSON.parse(readFileSync(rd.finalizationReceiptPath, "utf8")); return rc.finalize?.replaced === true && rc.finalize?.directorySyncedAfterReplace === true && rc.completionObservation?.deadlineStatus === "WITHIN_BUDGET"; } catch { return false; } })()
      && (r.exitAt - Date.parse(rd.deliveryStartedAt)) <= BUDGET + 300 // 전달 시작(마감 기준)부터 종료까지 한 예산 안
      && r.readBytes > 0 && r.readBytes < fbBytes // 소비자는 일부만 받았다 — 부분 쓰기 성공이 이어졌지만 전체 마감에서 중단
      && stateOk(fbJson);
    // pre(r14b-1): 단일 전체 예산이 없고(채널마다·마감은 EAGAIN 에서만 검사), resultDelivery 에 전체 시간 계약 필드가 없다.
    const prePass = fbJson !== null && fbJson.resultDelivery?.deliveryBudgetMs === undefined && fbJson.resultDelivery?.deliveryElapsedMs === undefined;
    check("RB-154", "EXT-R14-09 부분 쓰기가 계속 성공하는 느린 소비자(stdout) + 예산 600ms — 채널 하위 마감(stdoutDeadlineMs≤절반)과 전체 마감(deliveryBudgetMs=600·deliveryElapsedMs≤600·완료 elapsed≤950ms)을 한 예산으로 보장·DELIVERY_TIMEOUT 후 fallback durable/전달",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, timedOut: r.timedOut, elapsedMs: r.elapsedMs, readBytes: r.readBytes, fbBytes, rd,
        stateErrors: fbJson ? stateContractErrors(fbJson) : ["no-json"] });
    await resetTable();
  }

  /* ── RB-155: stdout·stderr 지연 동시 발생 → 전체 처리시간 기록·단일 예산 종료 ── */
  {
    const BUDGET = 600;
    await insertLargeV3(4000);
    const fb = freshPath("rb-155.fallback.json");
    const r = await runGuardUnreadPipes(["--mode", "check"], { ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS: String(BUDGET) }, fb);
    const fbText = existsSync(fb) ? readFileSync(fb, "utf8") : null;
    let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
    const rd = fbJson?.resultDelivery ?? {};
    const postPass = !r.timedOut && r.code === 2 && fbJson !== null && fbJson.nonLegacyRows?.length === 4000
      && rd.stdoutWritten === false && rd.stdoutError === "DELIVERY_TIMEOUT"
      && rd.stderrWritten === false && rd.stderrError === "DELIVERY_TIMEOUT" && rd.stderrDelivery === "FAILED"
      && rd.fallbackWritten === true && rd.fallbackDirectorySynced === true && rd.delivered === true && rd.durable === true
      && rd.deliveryBudgetMs === BUDGET && typeof rd.deliveryElapsedMs === "number" && rd.deliveryElapsedMs <= BUDGET
      && rd.deliveryDeadlineExceeded === false && rd.exitCode === 2
      && rd.fallbackFinalized === undefined && rd.finalizationSelfCertified === false
      && (() => { try { const rc = JSON.parse(readFileSync(rd.finalizationReceiptPath, "utf8")); return rc.finalize?.replaced === true && rc.finalize?.directorySyncedAfterReplace === true && rc.completionObservation?.deadlineStatus === "WITHIN_BUDGET"; } catch { return false; } })()
      && typeof rd.stdoutDeadlineMs === "number" && rd.stdoutDeadlineMs <= Math.floor(BUDGET * 0.5) + 5
      && typeof rd.stderrDeadlineMs === "number" && rd.stderrDeadlineMs <= BUDGET
      && (r.exitAt - Date.parse(rd.deliveryStartedAt)) <= BUDGET + 300 && stateOk(fbJson); // 전달 시작(마감 기준)부터 종료까지 한 예산 안
    // pre(r14b-1): stdout 이 자기 예산 600ms 를 다 쓰고, stderr 가 또 새 600ms 를 쓴다 → 전체 ~1.2s↑·전체 시간 기록 없음.
    const prePass = r.elapsedMs > BUDGET + 400 || fbJson?.resultDelivery?.deliveryBudgetMs === undefined;
    check("RB-155", "EXT-R14-09 stdout·stderr 동시 지연(소비자 미수신 파이프 2개) + 예산 600ms — 두 채널 모두 DELIVERY_TIMEOUT 이지만 하나의 전체 예산 안에서 종료(완료 ≤1000ms·deliveryElapsedMs≤600·두 채널 하위 마감 분리)·fallback durable 로 rc 2 유지·전체 처리시간 기록",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, timedOut: r.timedOut, elapsedMs: r.elapsedMs, rd, stateErrors: fbJson ? stateContractErrors(fbJson) : ["no-json"] });
    await resetTable();
  }

  /* ── RB-156: COMMIT 확정 + 결과 전체 유실 → rc 7 및 DB 재대조 정책(runId·완료 기록·문서) ── */
  {
    await seedV3Pair("RB156");
    const backup = freshPath("rb-156.json");
    const missingDir = `${TMP}/no-such-dir-156-${Date.now()}/fb.json`;
    const r = await runGuardAllFull(["--mode", "downgrade", "--backup", backup], {}, missingDir);
    const rowsAfter = await snapshotRows();
    const envLeft = await envelopeCount();
    const backupJson = existsSync(backup) ? JSON.parse(readFileSync(backup, "utf8")) : null;
    const recPath = `${backup}.committed.json`;
    const recJson = existsSync(recPath) ? JSON.parse(readFileSync(recPath, "utf8")) : null;
    const guardText = readFileSync(GUARD, "utf8");
    const docPolicy = hasText(guardText, "rc 7 은 DB 무변경을 뜻하지 않는다", "자동 재시도하지 말고", "runId 로 DB 변경과 운영 증거를 재대조");
    const chkAfter = await runGuard(["--mode", "check"]); // rc7 뒤 운영자 재대조(읽기 전용 check) → 변경이 이미 반영돼 안전(rc 0)
    const postPass = r.code === 7 && rowsAfter.length === 2 && envLeft === 0
      && backupJson !== null && typeof backupJson.runId === "string" && uuidRe.test(backupJson.runId)
      && recJson !== null && recJson.commitOutcome === "COMMITTED" && recJson.runId === backupJson.runId
      && JSON.stringify(recJson.downgradedIds ?? []) === JSON.stringify([1, 2])
      && docPolicy && chkAfter.code === 0 && chkAfter.json?.stateContractValid === true
      && chkAfter.json?.observedEnvelopeCount === 0;
    // pre(r14b-1): rc 7 과 DB COMMIT 은 같지만 백업·완료 기록에 runId 가 없어 실행 ID 로 재대조할 수 없고 문서 정책도 없다.
    const prePass = r.code === 7 && envLeft === 0 && backupJson !== null && backupJson.runId === undefined && recJson !== null && recJson.runId === undefined;
    check("RB-156", "EXT-R14-09 COMMIT 확정·결과 전체 유실(전 채널 실패) → rc 7·DB COMMIT 유지(downgraded 2·봉투 0)·백업·완료 기록의 동일 runId 로 DB 변경·운영 증거 재대조·rc 7 DB 재대조 정책 문서·이후 읽기 전용 check rc 0",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, envLeft, backupRunId: backupJson?.runId ?? null, recordRunId: recJson?.runId ?? null, docPolicy, chkAfter: chkAfter.code });
    await resetTable();
  }

  /* ── RB-157: rc 6 과 결과 전달 실패 동시 발생 → COMMIT 사실과 전달 상태 분리 ── */
  {
    const cases = {};
    // (a) rc 6(완료 기록 fsync 실패) + stdout 실패 + stderr/fallback 정상 → COMMIT 사실은 rc 6·commitOutcome·dbChanged 로, 전달 상태는 resultDelivery 로 분리
    {
      await seedV3Pair("RB157A");
      const fb = freshPath("rb-157a.fallback.json");
      const backup = freshPath("rb-157a.json");
      const r = await runGuardStdoutFull(["--mode", "downgrade", "--backup", backup], { ROLLBACK_GUARD_TEST_FAULT: "commit-record-fsync-fail" }, fb);
      let stderrJson = null; try { stderrJson = JSON.parse(jsonLineOf(r.stderr)); } catch {}
      let fbJson = null; try { fbJson = JSON.parse(readFileSync(fb, "utf8")); } catch {}
      const srd = stderrJson?.resultDelivery ?? {};
      const frd = fbJson?.resultDelivery ?? {};
      const aPass = r.code === 6 && stderrJson !== null && fbJson !== null
        && stderrJson.exitCode === 6 && stderrJson.commitOutcome === "COMMITTED" && stderrJson.databaseChanged === true
        && stderrJson.dbChanged === 2 && stderrJson.databaseOperationSucceeded === true
        && stderrJson.operationalEvidenceComplete === false && stderrJson.evidenceRepairRequired === true
        && stderrJson.reconciliationRequired === true && stderrJson.writeRequired === true && stderrJson.commitConfirmed === true
        && srd.stdoutWritten === false && srd.stderrWritten === true && srd.stderrDelivery === "DELIVERED"
        && srd.fallbackWritten === true && srd.delivered === true && srd.durable === true && srd.exitCode === 6
        && frd.exitCode === 6 && frd.stderrWritten === true && frd.delivered === true && frd.durable === true
        && frd.fallbackFinalized === undefined && frd.finalizationSelfCertified === false && frd.snapshotPhase === "FINAL_AFTER_DELIVERY"
        && (() => { try { const rc = JSON.parse(readFileSync(frd.finalizationReceiptPath, "utf8")); return rc.finalize?.replaced === true && rc.runId === fbJson.runId; } catch { return false; } })()
        && stateOk(stderrJson) && stateOk(fbJson);
      cases.rc6StderrFallback = { pass: PHASE === "post" ? aPass : (r.code === 6 && fbJson !== null),
        code: r.code, srd, frd, commitOutcome: stderrJson?.commitOutcome ?? null };
    }
    // (b) rc 6 + 전 채널 실패 → COMMIT 사실(rc 6)을 유지하고 rc 7 로 덮지 않는다. DB 는 COMMITTED 유지.
    {
      await seedV3Pair("RB157B");
      const backup = freshPath("rb-157b.json");
      const missingDir = `${TMP}/no-such-dir-157-${Date.now()}/fb.json`;
      const r = await runGuardAllFull(["--mode", "downgrade", "--backup", backup], { ROLLBACK_GUARD_TEST_FAULT: "commit-record-fsync-fail" }, missingDir);
      const envLeft = await envelopeCount();
      cases.rc6AllChannelsFail = { pass: r.code === 6 && envLeft === 0, code: r.code, envLeft };
    }
    check("RB-157", "EXT-R14-09 rc 6(COMMIT 확정·증거 미완성)과 결과 전달 실패 동시 — (a) stdout 실패에도 stderr·fallback JSON 에 COMMIT 사실(commitOutcome·dbChanged·rc 6)과 전달 상태(resultDelivery)를 분리 기록·durable=true (b) 전 채널 실패 시 COMMIT 사실을 담은 rc 6 유지(rc 7 로 덮지 않음)·DB COMMITTED 유지",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ══════════ 집합 검증 적용 범위(RB-158~159) ══════════ */

  /* ── RB-158: 비대상 행의 변경 후 신원 차이 → 전체 신원 집합 지문 검증이 차단 ── */
  {
    await seedV3Pair("RB158");
    const nonTarget = await insertRow({ corr: { fundingAmount: 1, legacyNote: "RB158 비대상" }, reason: "RB158 비대상" });
    await q(`CREATE OR REPLACE FUNCTION r15b_nontarget_tamper_fn() RETURNS trigger AS $$
      BEGIN
        IF NEW.id = 1 THEN UPDATE ${T_NAME} SET receipt_no = 'TAMPERED-RB158' WHERE id = ${nonTarget}; END IF;
        RETURN NEW;
      END $$ LANGUAGE plpgsql`);
    await q(`CREATE TRIGGER r15b_nontarget_tamper_trg BEFORE UPDATE ON ${T_NAME} FOR EACH ROW EXECUTE FUNCTION r15b_nontarget_tamper_fn()`);
    const before = await rawSnapshot();
    const backup = freshPath("rb-158.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    await q(`DROP TRIGGER IF EXISTS r15b_nontarget_tamper_trg ON ${T_NAME}`);
    await q(`DROP FUNCTION IF EXISTS r15b_nontarget_tamper_fn()`);
    const after = await rawSnapshot();
    const postPass = dg.code === 1 && dj.code === "POST_UPDATE_IDENTITY_MISMATCH" && dj.commitOutcome === "ROLLED_BACK"
      && dj.databaseChanged === false && dj.dbChanged === 0
      && String(dj.error ?? "").includes("identitySetStable=false")
      && sameJson(before, after) && (await envelopeCount()) === 2 && stateOk(dj);
    // r14b-1 에서도 전체 행 신원 집합 지문이 이미 검출한다 — 이 반례는 적용 범위 확인이다.
    const prePass = postPass;
    check("RB-158", "EXT-R13-06 적용 범위 확인 — 대상이 아닌 비대상 행의 신원(receipt_no)이 UPDATE 트리거로 바뀌어도 전체 행 신원 집합 지문이 차이를 검출(POST_UPDATE_IDENTITY_MISMATCH·identitySetStable=false·전체 원복 rc 1·DB 원상)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, dg: dg.code, code: dj.code ?? null, error: dj.error ?? null, stateErrors: stateOk(dj) ? [] : stateContractErrors(dj) });
    await resetTable();
  }

  /* ── RB-159: 부분 복원 완료 상태(resume)의 행 신원 변화 → 부정확한 정상 복구 선언 금지 ── */
  {
    await seedV3Pair("RB159");
    const backup = freshPath("rb-159.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    if (dg.code !== 0) throw new Error(`RB-159 setup downgrade failed rc=${dg.code}`);
    // 부분 복원 상태: 백업 row1 만 먼저 복원해 둔다(already_restored) → row2 는 needs_restore.
    const b = JSON.parse(readFileSync(backup, "utf8"));
    const row1 = b.rows.find((r) => r.id === 1);
    await q(`UPDATE ${T_NAME} SET corrected_extracted = $1::jsonb WHERE id = 1`, [JSON.stringify(row1.originalCorrectedExtracted)]);
    const before = await rawSnapshot();
    await q(`CREATE OR REPLACE FUNCTION r15b_already_restored_tamper_fn() RETURNS trigger AS $$
      BEGIN
        IF NEW.id = 2 THEN UPDATE ${T_NAME} SET receipt_no = 'TAMPERED-RB159' WHERE id = 1; END IF;
        RETURN NEW;
      END $$ LANGUAGE plpgsql`);
    await q(`CREATE TRIGGER r15b_already_restored_tamper_trg BEFORE UPDATE ON ${T_NAME} FOR EACH ROW EXECUTE FUNCTION r15b_already_restored_tamper_fn()`);
    const rs = await runGuard(["--mode", "restore-backup", "--backup", backup, "--allow-resume"]);
    const rj = rs.json || {};
    await q(`DROP TRIGGER IF EXISTS r15b_already_restored_tamper_trg ON ${T_NAME}`);
    await q(`DROP FUNCTION IF EXISTS r15b_already_restored_tamper_fn()`);
    const after = await rawSnapshot();
    const postPass = rs.code === 1 && rj.code === "POST_RESTORE_IDENTITY_MISMATCH" && rj.commitOutcome === "ROLLED_BACK"
      && rj.restoreSucceeded !== true && rj.restorationVerified !== true && rj.operationSucceeded === false
      && rj.databaseChanged === false && rj.dbChanged === 0
      && sameJson(before, after) && (await envelopeCount()) === 1 && stateOk(rj);
    const prePass = postPass;
    check("RB-159", "EXT-R13-06 부분 복원 완료(resume) 상태의 행 신원 변화 — already_restored 행의 신원이 트리거로 바뀌면 트랜잭션 내부 재대조가 검출(POST_RESTORE_IDENTITY_MISMATCH·ROLLED_BACK rc 1·restoreSucceeded/restorationVerified 비-true·DB 원상) → 부정확한 정상 복구 선언 금지",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, rs: rs.code, code: rj.code ?? null, error: rj.error ?? null,
        restoreSucceeded: rj.restoreSucceeded ?? null, stateErrors: stateOk(rj) ? [] : stateContractErrors(rj) });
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
  writeFileSync(`${OUT_DIR}/r15b-rb.json`, JSON.stringify(results, null, 2) + "\n");
  for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 1500)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
  process.exit(results.summary.fail === 0 ? 0 : 1);
}

await main().catch(async (error) => {
  try { writeFileSync(`${OUT_DIR}/r15b-rb.json`, JSON.stringify({ summary: { error: String(error && error.stack) }, checks }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
}).finally(async () => { try { await client?.end(); } catch {} });
