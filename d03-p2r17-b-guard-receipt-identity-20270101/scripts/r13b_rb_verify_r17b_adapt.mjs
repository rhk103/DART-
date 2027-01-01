// R17-B 적응(최소·투명 공개): R16-B 적응본(r13b_rb_verify_r16b_adapt.mjs)의 TOOL_VERSION 기대 분기에 r17b-1 을 추가한 사본이다(원본 무수정 보존).
// D-03 P2-R13-B — EXT-R12-01 · EXT-R12-02 · EXT-R12-04 · EXT-R12-05 · EXT-R12-06 · EXT-R12-M04 표적 시험 RB-107~119
//   EXT-R12-01 : 필수 v3 해독 함수(decodeCorrectionHistoryRecord) 부재/비함수/해독 예외 → 실행 전 fail-closed(ENV_CONTRACT_MISSING)
//   EXT-R12-02 : v3 원천 귀속(originCorrectionId·출처·RESTORE 계보) 충돌은 --allow-untrusted 로 해제 불가(강제 격리)
//   EXT-R12-04 : 확정 COMMIT 이후 상태 필드 의미의 downgrade/restore 통일(databaseOperationSucceeded·externalRecheckVerified·operationSucceeded)
//   EXT-R12-05 : rc 6·rc 5 재대조/증거복구 요구 필드 전 분기 통일(reconciliationRequired·databaseReconciliationRequired·evidenceRepairRequired)
//   EXT-R12-06 : 큰 결과 완전 출력(느린 소비자)·출력 채널 장애 fallback·초기 예외 상태 계약 JSON
//   EXT-R12-M04 : 사용 설명 rc 6 의미 갱신·TOOL_VERSION r13b-1·stateContractValid
//   env: DATABASE_URL · R2B_TREE · R2B_OUT_DIR · R10C_GUARD (가드 경로) · R10C_PHASE (pre|post)
//   pre  = r12b-1 기준선(sha be0c70f3…) — 결함 재현 / post = r13b-1 — 전건 PASS 확인
//   실 PG18.7(127.0.0.1:55472) · R12-G v3 통합 트리의 dist/lib/correction-history-snapshot.mjs(v3) 사용
import { createHash } from "node:crypto";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { existsSync, mkdirSync, openSync, readFileSync, rmSync, writeFileSync } from "node:fs";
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
const { encodeCorrectionHistoryEnvelope, decodeCorrectionHistoryRecord, describeExtractionCorrectionHistory } = snap;

const TMP = `${OUT_DIR}/rb-tmp`;
const MOCK_DIR = `${OUT_DIR}/mockpg-r13b`;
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

/** EXT-R11-09 상태 필드 계약(필수 키·3값 판정·불변식) + r13b 신규 키 누락/불일치 검출. */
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
  if (PHASE === "post") {
    if (j.stateContractValid !== true) errors.push(`stateContractValid:${JSON.stringify(j.stateContractValid)}`);
    if (Array.isArray(j.stateContractViolations) && j.stateContractViolations.length > 0) errors.push(`stateContractViolations:${j.stateContractViolations.join(",")}`);
  }
  return errors;
}
const stateOk = (j) => stateContractErrors(j).length === 0;
const compatStateOk = (j) => PHASE !== "post" || stateOk(j);

function ensureMockPg() {
  mkdirSync(`${MOCK_DIR}/node_modules/pg`, { recursive: true });
  writeFileSync(MOCK_PKG, JSON.stringify({ name: "r13b-mockpg", version: "1.0.0" }) + "\n");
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
    "    this.__r13bMain = !mainAssigned;",
    "    mainAssigned = true;",
    "  }",
    "  async query(text, params) {",
    '    const sql = typeof text === "string" ? text : (text && text.text) || "";',
    '    const norm = sql.replace(/\\s+/g, " ").trim();',
    '    const settingsMode = process.env.R11B_SNAPSHOT_SETTINGS_MODE || "";',
    "    if (!this.__r13bMain && settingsMode && /current_setting\\('transaction_isolation'\\)/.test(sql)) {",
    '      if (settingsMode === "error") { throw new Error("r13b injected snapshot settings read failure"); }',
    '      if (settingsMode === "wrong_isolation") { return { rows: [{ isolation: "read committed", read_only: "on" }], command: "SELECT", rowCount: 1 }; }',
    '      if (settingsMode === "not_read_only") { return { rows: [{ isolation: "repeatable read", read_only: "off" }], command: "SELECT", rowCount: 1 }; }',
    "    }",
    '    const commit = /^COMMIT\\s*;?\\s*$/i.test(norm);',
    "    const fault = process.env.R10C_COMMIT_FAULT_CODE;",
    '    const faultMode = process.env.R10C_COMMIT_FAULT_MODE || "after";',
    "    if (this.__r13bMain && commit && fault && faultMode === 'before') {",
    "      const err = new Error('r13b injected client-side COMMIT failure (before): ' + fault);",
    "      if (fault !== '__NOCODE__') err.code = fault;",
    "      throw err;",
    "    }",
    "    const res = params === undefined ? await super.query(text) : await super.query(text, params);",
    "    if (this.__r13bMain && commit && fault && faultMode === 'after') {",
    "      const err = new Error('r13b injected client-side COMMIT failure (after): ' + fault);",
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
  await q("DROP TRIGGER IF EXISTS r13b_guard_trg ON dart_disclosure_extraction_corrections");
  await q("DROP FUNCTION IF EXISTS r13b_guard_fn()");
  await q("DELETE FROM dart_disclosure_extraction_corrections");
  await q("ALTER SEQUENCE dart_disclosure_extraction_corrections_id_seq RESTART WITH 1");
  for (const [id, r] of [[D1, R1], [D2, R2]]) {
    await q(`INSERT INTO dart_disclosures (id, receipt_no, report_date, title, category, corp_name, extracted, summary, dart_url, status)
             VALUES ($1, $2, '2099-12-31', 'R13B 검증 공시', '유상증자', 'R13B 검증 법인', '{}'::jsonb, 'summary', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $2, 'skipped')
             ON CONFLICT (id) DO NOTHING`, [id, r]);
  }
}
async function insertRow({ disclosureId = D1, receiptNo = R1, prev = { note: "S0" }, corr, reason = "R13B 이력", createdAt = "2099-12-31T09:00:00+09:00" }) {
  const res = await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     VALUES ($1, $2, $3::jsonb, $4::jsonb, $5, $6::timestamptz) RETURNING id`,
    [disclosureId, receiptNo, JSON.stringify(prev), JSON.stringify(corr), reason, createdAt]);
  return res.rows[0].id;
}
async function insertV3Row({
  operation = "EDIT", source = "disclosure", disclosureId = D1, receiptNo = R1,
  note = "v3", submittedDraft, afterStored, restoreOfCorrectionId = null,
  originCorrectionId = "self", originReceiptNo = "same", originDisclosureId = "same",
  omitOrigin = false, omitOriginCorrectionId = false, reason = "R13B v3 이력", prev = { note: "S0" },
}) {
  const id = await insertRow({ disclosureId, receiptNo, prev, corr: { r13bPlaceholder: true }, reason });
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
  await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [id, JSON.stringify(env)]);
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
function guardBaseArgs(pgModule, modulePathOverride, dsnOverride) {
  return ["--dsn", dsnOverride || process.env.DATABASE_URL,
    "--module", modulePathOverride || PRODUCT_MODULE,
    "--pg-module", pgModule || `${TREE}/artifacts/api-server/package.json`];
}
function runGuard(args, extraEnv = {}, opts = {}) {
  return new Promise((resolve) => {
    const env = { ...process.env, ...extraEnv };
    if (opts.preload) env.NODE_OPTIONS = `${process.env.NODE_OPTIONS || ""} --import ${opts.preload}`.trim();
    const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(opts.pgModule, opts.module, opts.dsn), ...args], {
      env, stdio: ["ignore", "pipe", "pipe"],
    });
    let outText = "", err = "";
    child.stdout.on("data", (d) => { outText += d.toString(); });
    child.stderr.on("data", (d) => { err += d.toString(); });
    const timer = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} }, opts.timeoutMs || 60000);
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

const MODULE_DIR = `${TMP}/modules`;
function writeCustomModule(name, text) {
  mkdirSync(MODULE_DIR, { recursive: true });
  const p = `${MODULE_DIR}/${name}.mjs`;
  writeFileSync(p, text);
  return p;
}
function moduleWithout(names) {
  const all = ["classifyCorrectionHistoryRowForRollback", "summarizeCorrectionHistoryRollback", "decodeCorrectionHistoryRecord"];
  const keep = all.filter((n) => !names.includes(n));
  return `export { ${keep.join(", ")} } from ${JSON.stringify(PRODUCT_URL)};\n`;
}
function moduleWithDecodeThrowing() {
  return `export { classifyCorrectionHistoryRowForRollback, summarizeCorrectionHistoryRollback } from ${JSON.stringify(PRODUCT_URL)};
export function decodeCorrectionHistoryRecord() { throw new Error("r13b injected decode exception"); }
`;
}
function moduleWithNonFunctionDecode() {
  return `export { classifyCorrectionHistoryRowForRollback, summarizeCorrectionHistoryRollback } from ${JSON.stringify(PRODUCT_URL)};
export const decodeCorrectionHistoryRecord = "not-a-function";
`;
}
function moduleWithClassifyThrowing() {
  return `export { summarizeCorrectionHistoryRollback, decodeCorrectionHistoryRecord } from ${JSON.stringify(PRODUCT_URL)};
export function classifyCorrectionHistoryRowForRollback() { throw new Error("r13b injected classify exception"); }
`;
}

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

async function main() {
  freshTmp();
  ensureMockPg();
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();

  /* ══════════ EXT-R12-01 — 필수 v3 해독 함수 부재/예외/미지원 버전 ══════════ */

  /* ── RB-107: 필수 모듈 인터페이스 부재(해독 함수 없음·비함수·분류기 없음) → 실행 전 fail-closed 중단 ── */
  {
    const cases = {};
    for (const [key, modText, expectMissing, expectNonFn] of [
      ["noDecode", moduleWithout(["decodeCorrectionHistoryRecord"]), ["decodeCorrectionHistoryRecord"], []],
      ["decodeNotFunction", moduleWithNonFunctionDecode(), [], ["decodeCorrectionHistoryRecord"]],
      ["noClassify", moduleWithout(["classifyCorrectionHistoryRowForRollback"]), ["classifyCorrectionHistoryRowForRollback"], []],
    ]) {
      await seedV3Pair(`RB107-${key}`);
      const before = await snapshotRows();
      const mod = writeCustomModule(`rb107-${key}`, modText);
      const chk = await runGuard(["--mode", "check"], {}, { module: mod });
      const backup = bfile(`rb-107-${key}.json`);
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup], {}, { module: mod });
      const after = await snapshotRows();
      const cj = chk.json || {};
      const dj = dg.json || {};
      const postPass = chk.code === 1 && dg.code === 1
        && cj.code === "ENV_CONTRACT_MISSING" && dj.code === "ENV_CONTRACT_MISSING"
        && cj.initializationFailed === true && dj.initializationFailed === true
        && cj.initializationStage === "module-contract" && dj.initializationStage === "module-contract"
        && JSON.stringify(cj.moduleContract?.missingExports ?? []) === JSON.stringify(expectMissing)
        && JSON.stringify(cj.moduleContract?.nonFunctionExports ?? []) === JSON.stringify(expectNonFn)
        && (cj.moduleContract?.requiredExports ?? []).length === 3
        && cj.commitOutcome === "NOT_STARTED" && dj.commitOutcome === "NOT_STARTED"
        && cj.databaseChanged === false && dj.databaseChanged === false
        && cj.databaseOperationSucceeded === false && dj.legacyCodeStartAllowed === false
        && stateOk(cj) && stateOk(dj)
        && sameJson(before, after) && (await envelopeCount()) === 2
        && !existsSync(backup) && !existsSync(`${backup}.committed.json`);
      // pre(r12b-1): 해독 함수가 없으면(누락·비함수) 신뢰 검사(rollbackTrustIssue)가 null 을 반환해 검사를 생략하고
      //   check 는 direct 2 로, downgrade 는 정상 커밋(rc 0)으로 진행했다(봉투 2행 다운그레이드).
      //   분류기 부재는 계약 검사 없이 실행돼 rc 1(DOWNGRADE_FAILED/미보고)로만 실패하고 ENV_CONTRACT_MISSING 보고가 없었다.
      const skipDefect = key === "noClassify"
        ? (chk.code !== 0 && dj.code !== "ENV_CONTRACT_MISSING" && dg.code !== 0)
        : (chk.code === 2 && cj.summary?.directEnvelopeRows === 2 && cj.summary?.untrustedEnvelopeRows === 0
          && dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 2);
      const prePass = skipDefect && (await envelopeCount()) === (key === "noClassify" ? 2 : 0);
      cases[key] = { pass: PHASE === "post" ? postPass : prePass, chkCode: chk.code, dgCode: dg.code,
        chkError: cj.code ?? null, dgError: dj.code ?? null, missing: cj.moduleContract?.missingExports ?? null,
        nonFunction: cj.moduleContract?.nonFunctionExports ?? null, stateErrors: stateContractErrors(dj) };
      await resetTable();
    }
    check("RB-107",
      "EXT-R12-01 필수 해독 함수 부재(누락·비함수)/분류기 부재 → 신뢰 검사 생략 없이 DB 연결·실행 전 ENV_CONTRACT_MISSING(rc 1)·missingExports/nonFunctionExports 보고·DB 무변경(fail-closed)",
      Object.values(cases).every((c) => c.pass),
      { phase: PHASE, cases });
  }

  /* ── RB-108: 해독 함수가 예외를 던짐 → 신뢰 불가 차단(ENVELOPE_DECODE_FAILED)·--allow-untrusted 로도 불가 ── */
  {
    await seedV3Single("RB108");
    const mod = writeCustomModule("rb108-decode-throws", moduleWithDecodeThrowing());
    const before = await snapshotRows();
    const chk = await runGuard(["--mode", "check"], {}, { module: mod });
    const cj = chk.json || {};
    const backup = bfile("rb-108.json");
    const backupAllow = bfile("rb-108-allow.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup], {}, { module: mod });
    const dgAllow = await runGuard(["--mode", "downgrade", "--backup", backupAllow, "--allow-untrusted"], {}, { module: mod });
    const dj = dg.json || {};
    const djAllow = dgAllow.json || {};
    const after = await snapshotRows();
    const postPass = chk.code === 2 && cj.summary?.directEnvelopeRows === 0 && cj.summary?.untrustedEnvelopeRows === 1
      && cj.nonLegacyRows?.[0]?.kind === "block_untrusted" && cj.nonLegacyRows?.[0]?.issue === "ENVELOPE_DECODE_FAILED"
      && cj.nonLegacyRows?.[0]?.issueClass === "provenance" && cj.nonLegacyRows?.[0]?.exemptibleWithAllowUntrusted === false
      && dg.code === 3 && dj.blocked === true && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
      && dgAllow.code === 3 && djAllow.blocked === true && djAllow.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
      && djAllow.blocking?.[0]?.issue === "ENVELOPE_DECODE_FAILED" && djAllow.blocking?.[0]?.fallbackDraftWithheld === true
      && djAllow.blocking?.[0]?.hasFallbackDraft === false && stateOk(djAllow)
      && sameJson(before, after) && (await envelopeCount()) === 1
      && !existsSync(backup) && !existsSync(backupAllow);
    // pre(r12b-1): 해독 예외는 ENVELOPE_DECODE_FAILED 로 차단되지만 fallbackDraft(submittedDraft)가 보존돼
    //   --allow-untrusted 를 주면 초안으로 다운그레이드(rc 0)했다.
    const prePass = chk.code === 2 && cj.summary?.untrustedEnvelopeRows === 1
      && dg.code === 3 && dgAllow.code === 0 && djAllow.commitOutcome === "COMMITTED" && djAllow.dbChanged === 1;
    check("RB-108",
      "EXT-R12-01 해독 중 예외 → ENVELOPE_DECODE_FAILED 로 신뢰 불가(provenance 강제 격리)·기본/--allow-untrusted 모두 rc 3 차단·DB 무변경",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, chk: chk.code, dg: dg.code, dgAllow: dgAllow.code, chkIssue: cj.nonLegacyRows?.[0]?.issue ?? null,
        dgAllowCode: djAllow.code ?? null, stateErrors: stateContractErrors(djAllow) });
    await resetTable();
  }

  /* ── RB-109: 지원되지 않는 봉투 버전 → 신뢰 불가(UNSUPPORTED_ENVELOPE_VERSION)·기본 차단 ──
   *  [R14-B 조정 고지] EXT-R13-05 두 축 분리 교정으로 미지원 버전은 출처 미입증(provenanceStatus=unproven)으로
   *  강제 격리된다(issueClass=provenance·exemptibleWithAllowUntrusted=false·fallbackDraftWithheld=true·
   *  code=UNTRUSTED_PROVENANCE_QUARANTINED) — 구 r13b-1 은 issueClass=shape·exemptible=true 로 --allow-untrusted
   *  해제가 가능했다. pre(r13b-1) 기대는 종전 그대로 유지한다. */
  {
    await resetTable();
    const id = await insertRow({
      corr: { __d03CorrectionHistory: 4, submittedDraft: draft("RB109"), afterStored: stored("RB109"), source: "disclosure",
        operation: "EDIT", restoreOfCorrectionId: null, integrity: `sha256:${"0".repeat(64)}` },
      reason: "RB109 미지원 버전",
    });
    const before = await snapshotRows();
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const backup = bfile("rb-109.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    const after = await snapshotRows();
    const commonPass = chk.code === 2 && cj.summary?.untrustedEnvelopeRows === 1
      && cj.nonLegacyRows?.[0]?.issue === "UNSUPPORTED_ENVELOPE_VERSION"
      && dg.code === 3 && dj.blocked === true && dj.blocking?.[0]?.issue === "UNSUPPORTED_ENVELOPE_VERSION"
      && sameJson(before, after) && (await envelopeCount()) === 1 && !existsSync(backup) && compatStateOk(dj);
    const legacyShapeExtra = dj.code === "UNTRUSTED_ENVELOPE_BLOCKED" && dj.blocking?.[0]?.issueClass === "shape"
      && dj.blocking?.[0]?.exemptibleWithAllowUntrusted === true && cj.nonLegacyRows?.[0]?.issueClass === "shape";
    const r14bExtra = dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED" && dj.blocking?.[0]?.issueClass === "provenance"
      && dj.blocking?.[0]?.exemptibleWithAllowUntrusted === false && dj.blocking?.[0]?.provenanceStatus === "unproven"
      && dj.blocking?.[0]?.shapeIssue === "UNSUPPORTED_ENVELOPE_VERSION" && dj.blocking?.[0]?.fallbackDraftWithheld === true
      && dj.blocking?.[0]?.hasFallbackDraft === false && cj.nonLegacyRows?.[0]?.issueClass === "provenance"
      && cj.nonLegacyRows?.[0]?.exemptibleWithAllowUntrusted === false;
    const postExtra = PHASE !== "post" || ((process.env.R14B_EXPECT_TOOL_VERSION === "r14b-1" || process.env.R14B_EXPECT_TOOL_VERSION === "r15b-1" || process.env.R14B_EXPECT_TOOL_VERSION === "r16b-1" || process.env.R14B_EXPECT_TOOL_VERSION === "r17b-1" || process.env.R15B_EXPECT_TOOL_VERSION === "r15b-1" || process.env.R15B_EXPECT_TOOL_VERSION === "r16b-1" || process.env.R15B_EXPECT_TOOL_VERSION === "r17b-1") ? r14bExtra : legacyShapeExtra);
    check("RB-109",
      "EXT-R12-01/R13-05 지원되지 않는 봉투 버전 → 신뢰 불가(UNSUPPORTED_ENVELOPE_VERSION)·기본 rc 3 차단·DB 무변경 (r14b-1: 출처 미입증으로 강제 격리)",
      commonPass && postExtra,
      { phase: PHASE, chk: chk.code, dg: dg.code, issue: cj.nonLegacyRows?.[0]?.issue ?? null, blocking: dj.blocking?.[0] ?? null, id });
    await resetTable();
  }

  /* ══════════ EXT-R12-02 — v3 원천 귀속 충돌은 일반 예외로 해제 불가 ══════════ */

  /* ── RB-110: originCorrectionId 행 ID 불일치 + 대체 초안 존재 + --allow-untrusted → 강제 격리 ── */
  {
    await resetTable();
    const row = await insertV3Row({ operation: "EDIT", note: "RB110", originCorrectionId: 999, submittedDraft: draft("RB110 외부 초안") });
    const before = await snapshotRows();
    const backup = bfile("rb-110.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
    const dj = dg.json || {};
    const after = await snapshotRows();
    const b = dj.blocking?.[0] ?? null;
    const postPass = dg.code === 3 && dj.blocked === true && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED" && dj.allowUntrustedRequested === true
      && b?.issue === "ORIGIN_ROW_ID_MISMATCH" && b?.issueClass === "provenance" && b?.hasFallbackDraft === false && b?.fallbackDraftWithheld === true
      && b?.exemptibleWithAllowUntrusted === false && JSON.stringify(dj.forcedQuarantineRowIds ?? []) === JSON.stringify([row.id])
      && sameJson(before, after) && (await envelopeCount()) === 1 && !existsSync(backup) && !existsSync(`${backup}.committed.json`) && stateOk(dj);
    // pre(r12b-1): fallbackDraft(submittedDraft) 로 강제 다운그레이드(rc 0) — 다른 행의 초안이 이 행의 데이터로 승격됐다.
    const prePass = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1
      && sameJson(after[0].correctedExtracted, draft("RB110 외부 초안"));
    check("RB-110",
      "EXT-R12-02 originCorrectionId 불일치 v3 봉투 + 대체 초안 보유 + --allow-untrusted → 일반 예외로 해제 불가(강제 격리 rc 3·UNTRUSTED_PROVENANCE_QUARANTINED·fallbackDraft 미보존·DB 무변경)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, dg: dg.code, code: dj.code ?? null, blocking: b, forced: dj.forcedQuarantineRowIds ?? null,
        stateErrors: stateContractErrors(dj), preNote: PHASE === "pre" ? "r12b-1 은 외부 초안을 이 행의 초안으로 강제 다운그레이드했다" : null });
    await resetTable();
  }

  /* ── RB-111: 공시 출처 불일치 + 대체 초안 + --allow-untrusted → 강제 격리 ── */
  {
    await resetTable();
    const row = await insertV3Row({ operation: "EDIT", note: "RB111", originReceiptNo: R2, originDisclosureId: D2, submittedDraft: draft("RB111 타공시 초안") });
    const before = await snapshotRows();
    const backup = bfile("rb-111.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
    const dj = dg.json || {};
    const after = await snapshotRows();
    const b = dj.blocking?.[0] ?? null;
    const postPass = dg.code === 3 && dj.blocked === true && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
      && b?.issue === "ORIGIN_PROVENANCE_MISMATCH" && b?.issueClass === "provenance" && b?.fallbackDraftWithheld === true && b?.exemptibleWithAllowUntrusted === false
      && sameJson(before, after) && (await envelopeCount()) === 1 && !existsSync(backup) && stateOk(dj);
    const prePass = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1
      && sameJson(after[0].correctedExtracted, draft("RB111 타공시 초안"));
    check("RB-111",
      "EXT-R12-02 공시 출처(originReceiptNo/originDisclosureId) 불일치 v3 봉투 + --allow-untrusted → 강제 격리(rc 3·ORIGIN_PROVENANCE_MISMATCH·대체 초안 미보존·DB 무변경)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, dg: dg.code, code: dj.code ?? null, blocking: b, forced: dj.forcedQuarantineRowIds ?? null, ids: row.id,
        stateErrors: stateContractErrors(dj) });
    await resetTable();
  }

  /* ── RB-112: v3 RESTORE 계보 이상 3종 + 대체 초안 + --allow-untrusted → 강제 격리 ── */
  {
    const cases = {};
    // (a) RESTORE_TARGET_MISSING — 선행 대상 행이 사라진 RESTORE 봉투
    {
      await resetTable();
      const target = await insertV3Row({ operation: "EDIT", note: "RB112A-T" });
      const row = await insertV3Row({ operation: "RESTORE", note: "RB112A", restoreOfCorrectionId: target.id, submittedDraft: draft("RB112A 초안") });
      await q(`DELETE FROM ${T_NAME} WHERE id = $1`, [target.id]);
      const ids = await snapshotRows();
      const before = await snapshotRows();
      const backup = bfile("rb-112a.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await snapshotRows();
      const postPass = dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED" && dj.blocked === true
        && dj.blocking?.[0]?.issue === "RESTORE_TARGET_MISSING" && dj.blocking?.[0]?.issueClass === "provenance"
        && dj.blocking?.[0]?.fallbackDraftWithheld === true && sameJson(before, after) && !existsSync(backup) && stateOk(dj);
      const prePass = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1 && (await envelopeCount()) === 0;
      cases.targetMissing = { pass: PHASE === "post" ? postPass : prePass, dg: dg.code, code: dj.code ?? null, issue: dj.blocking?.[0]?.issue ?? null, ids: { rowId: row.id, rows: ids.length } };
    }
    // (b) RESTORE_TARGET_FOREIGN_SCOPE — 타 공시(D2/R2) 대상 행을 가리키는 RESTORE 봉투
    {
      await resetTable();
      const target = await insertV3Row({ operation: "EDIT", note: "RB112B-T", disclosureId: D2, receiptNo: R2 });
      const row = await insertV3Row({ operation: "RESTORE", note: "RB112B", restoreOfCorrectionId: target.id, submittedDraft: draft("RB112B 초안") });
      const before = await snapshotRows();
      const backup = bfile("rb-112b.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await snapshotRows();
      const postPass = dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED" && dj.blocked === true
        && dj.blocking?.[0]?.issue === "RESTORE_TARGET_FOREIGN_SCOPE" && dj.blocking?.[0]?.issueClass === "provenance"
        && dj.blocking?.[0]?.fallbackDraftWithheld === true && sameJson(before, after) && !existsSync(backup) && stateOk(dj);
      const prePass = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 2 && (await envelopeCount()) === 0;
      cases.foreignScope = { pass: PHASE === "post" ? postPass : prePass, dg: dg.code, code: dj.code ?? null, issue: dj.blocking?.[0]?.issue ?? null, ids: { rowId: row.id, targetId: target.id } };
    }
    // (c) RESTORE_SOURCE_ATTRIBUTION_MISMATCH — target 원천 backfill vs RESTORE 원천 disclosure
    {
      await resetTable();
      const target = await insertV3Row({ operation: "EDIT", note: "RB112C-T", source: "backfill" });
      const row = await insertV3Row({ operation: "RESTORE", note: "RB112C", restoreOfCorrectionId: target.id, source: "disclosure", submittedDraft: draft("RB112C 초안") });
      const before = await snapshotRows();
      const backup = bfile("rb-112c.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await snapshotRows();
      const postPass = dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED" && dj.blocked === true
        && dj.blocking?.[0]?.issue === "RESTORE_SOURCE_ATTRIBUTION_MISMATCH" && dj.blocking?.[0]?.issueClass === "provenance"
        && dj.blocking?.[0]?.fallbackDraftWithheld === true && sameJson(before, after) && !existsSync(backup) && stateOk(dj);
      const prePass = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 2 && (await envelopeCount()) === 0;
      cases.sourceMismatch = { pass: PHASE === "post" ? postPass : prePass, dg: dg.code, code: dj.code ?? null, issue: dj.blocking?.[0]?.issue ?? null, ids: { rowId: row.id, targetId: target.id } };
    }
    check("RB-112",
      "EXT-R12-02 v3 RESTORE 계보 이상 3종(대상 부재·타 공시 대상·원천 불일치) + 대체 초안 + --allow-untrusted → 전부 강제 격리(rc 3·provenance·DB 무변경)",
      Object.values(cases).every((c) => c.pass),
      { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-113: 형상 손상 봉투(--allow-untrusted 호환 유지) vs 혼합 집합(원천 귀속 충돌 포함 → 격리) ── */
  {
    const results = {};
    // (a) 형상 손상(봉인 불일치) + 대체 초안 존재 + --allow-untrusted → 기존 호환 경로 유지(pre/post 동일)
    {
      await resetTable();
      const good = await insertV3Row({ operation: "EDIT", note: "RB113A", submittedDraft: draft("RB113A 초안") });
      const tampered = JSON.parse(JSON.stringify(good.env));
      tampered.integrity = `sha256:${"0".repeat(64)}`;
      await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [good.id, JSON.stringify(tampered)]);
      const backup = bfile("rb-113a.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await snapshotRows();
      const pass = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 1
        && sameJson(after[0].correctedExtracted, draft("RB113A 초안")) && (await envelopeCount()) === 0
        && compatStateOk(dj);
      results.shapeOnlyAllow = { pass, dg: dg.code, commit: dj.commitOutcome ?? null, code: dj.code ?? null };
    }
    // (b) 혼합: 형상 손상(대체 초안 있음) + 원천 귀속 충돌(origin mismatch) + --allow-untrusted →
    //   post 는 provenance 행이 있어 전체 강제 격리. pre 는 두 행 모두 대체 초안으로 커밋했다.
    {
      await resetTable();
      const shapeRow = await insertV3Row({ operation: "EDIT", note: "RB113B-S", submittedDraft: draft("RB113B 형상 초안") });
      const p = shapeRow.env;
      p.integrity = `sha256:${"1".repeat(64)}`;
      await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [shapeRow.id, JSON.stringify(p)]);
      const provRow = await insertV3Row({ operation: "EDIT", note: "RB113B-P", originCorrectionId: 999, submittedDraft: draft("RB113B 원천 초안") });
      const before = await snapshotRows();
      const backup = bfile("rb-113b.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await snapshotRows();
      const postPass = dg.code === 3 && dj.blocked === true && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
        && JSON.stringify(dj.forcedQuarantineRowIds ?? []) === JSON.stringify([provRow.id])
        && sameJson(before, after) && (await envelopeCount()) === 2 && !existsSync(backup) && stateOk(dj);
      const prePass = dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 2 && (await envelopeCount()) === 0;
      results.mixedAllow = { pass: PHASE === "post" ? postPass : prePass, dg: dg.code, code: dj.code ?? null,
        forced: dj.forcedQuarantineRowIds ?? null, blocking: (dj.blocking ?? []).map((b) => ({ id: b.id, issue: b.issue, class: b.issueClass ?? null })) };
    }
    check("RB-113",
      "EXT-R12-02 형상 손상 봉투만 있을 때 --allow-untrusted 호환 경로 유지(rc 0·대체 초안 다운그레이드) · 원천 귀속 충돌이 섞이면 형상 행이 있어도 전체 강제 격리(rc 3·DB 무변경)",
      PHASE === "post" ? (results.shapeOnlyAllow.pass && results.mixedAllow.pass) : results.mixedAllow.pass,
      { phase: PHASE, results });
    await resetTable();
  }

  /* ══════════ EXT-R12-04 — 확정 COMMIT 이후 상태 필드 의미 통일 ══════════ */

  /* ── RB-114: downgrade·restore × (정상 / 재확인 실패 / COMMIT 확정 후 처리 예외) 6경로 교차대조 ── */
  {
    const cases = {};
    const failureExpect = {
      databaseOperationSucceeded: true, databaseChanged: true, dbChanged: 2,
      externalRecheckVerified: false, operationSucceeded: false, operationalEvidenceComplete: false,
      reconciliationRequired: true, databaseReconciliationRequired: true, evidenceRepairRequired: true, operatorInterventionRequired: true,
      legacyCodeStartAllowed: false, operationalCutoverReady: false, operationalCutoverComplete: false,
    };
    const pick = (j) => ({
      dbo: j.databaseOperationSucceeded, dbc: j.databaseChanged, dbChanged: j.dbChanged, ext: j.externalRecheckVerified,
      op: j.operationSucceeded, rs: j.restoreSucceeded, rv: j.restorationVerified, ev: j.operationalEvidenceComplete,
      rec: j.reconciliationRequired, dbRec: j.databaseReconciliationRequired, evr: j.evidenceRepairRequired,
      opr: j.operatorInterventionRequired, legacy: j.legacyCodeStartAllowed, outcome: j.commitOutcome,
    });
    const matchesFailure = (j, expect) => expect && j.commitOutcome
      && j.databaseOperationSucceeded === expect.databaseOperationSucceeded && j.databaseChanged === expect.databaseChanged
      && j.dbChanged === expect.dbChanged && j.externalRecheckVerified === expect.externalRecheckVerified
      && j.operationSucceeded === expect.operationSucceeded && j.operationalEvidenceComplete === expect.operationalEvidenceComplete
      && j.reconciliationRequired === expect.reconciliationRequired && j.databaseReconciliationRequired === expect.databaseReconciliationRequired
      && j.evidenceRepairRequired === expect.evidenceRepairRequired && j.operatorInterventionRequired === expect.operatorInterventionRequired
      && j.legacyCodeStartAllowed === false && j.operationalCutoverReady === false && j.operationalCutoverComplete === false;
    const matchesSuccess = (j) => j.commitOutcome === "COMMITTED" && j.databaseOperationSucceeded === true
      && j.databaseChanged === true && j.dbChanged === 2 && j.externalRecheckVerified === true
      && j.operationSucceeded === true && j.operationalEvidenceComplete === true
      && j.reconciliationRequired === false && j.databaseReconciliationRequired === false
      && j.evidenceRepairRequired === false && j.operatorInterventionRequired === false;

    // (1) downgrade 정상
    {
      await seedV3Pair("RB114-1");
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-114-1.json")]);
      const j = r.json || {};
      const ok = r.code === 0 && matchesSuccess(j) && stateOk(j);
      cases.dgNormal = { ok, code: r.code, ...pick(j) };
    }
    // (2) restore 정상
    {
      await seedV3Pair("RB114-2");
      await runGuard(["--mode", "downgrade", "--backup", bfile("rb-114-2.json")]);
      const r = await runGuard(["--mode", "restore-backup", "--backup", bfile("rb-114-2.json")]);
      const j = r.json || {};
      const ok = r.code === 0 && matchesSuccess(j) && j.restoreSucceeded === true && j.restorationVerified === true && stateOk(j);
      cases.rsNormal = { ok, code: r.code, ...pick(j) };
    }
    // (3) downgrade COMMIT 확정 + 외부 재확인 실패(rc 5)
    {
      await seedV3Pair("RB114-3");
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-114-3.json")],
        { R11B_SNAPSHOT_SETTINGS_MODE: "wrong_isolation" }, { pgModule: MOCK_PKG });
      const j = r.json || {};
      const ok = r.code === 5 && j.commitOutcome === "COMMITTED_RECHECK_FAILED" && matchesFailure(j, failureExpect) && stateOk(j);
      cases.dgRecheckFail = { ok, code: r.code, ...pick(j) };
    }
    // (4) restore COMMIT 확정 + 외부 재확인 실패(rc 5) — 교정 전에는 databaseOperationSucceeded=false 로 갈렸다.
    {
      await seedV3Pair("RB114-4");
      await runGuard(["--mode", "downgrade", "--backup", bfile("rb-114-4.json")]);
      const r = await runGuard(["--mode", "restore-backup", "--backup", bfile("rb-114-4.json")],
        { R11B_SNAPSHOT_SETTINGS_MODE: "wrong_isolation" }, { pgModule: MOCK_PKG });
      const j = r.json || {};
      const ok = r.code === 5 && j.commitOutcome === "COMMITTED_RECHECK_FAILED" && matchesFailure(j, failureExpect)
        && j.restoreSucceeded === false && j.restorationVerified === false && stateOk(j);
      cases.rsRecheckFail = { ok, code: r.code, ...pick(j) };
    }
    // (5) downgrade COMMIT 확정 직후 처리 예외(rc 6)
    {
      await seedV3Pair("RB114-5");
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-114-5.json")],
        { ROLLBACK_GUARD_TEST_FAULT: "post-commit-assemble-fail" });
      const j = r.json || {};
      const ok = r.code === 6 && j.commitOutcome === "COMMITTED" && matchesFailure(j, failureExpect)
        && j.code === "POST_COMMIT_PROCESSING_FAILED" && stateOk(j);
      cases.dgPostCommitException = { ok, code: r.code, ...pick(j), codeField: j.code ?? null };
    }
    // (6) restore COMMIT 확정 직후 처리 예외(rc 6)
    {
      await seedV3Pair("RB114-6");
      await runGuard(["--mode", "downgrade", "--backup", bfile("rb-114-6.json")]);
      const r = await runGuard(["--mode", "restore-backup", "--backup", bfile("rb-114-6.json")],
        { ROLLBACK_GUARD_TEST_FAULT: "post-commit-assemble-fail" });
      const j = r.json || {};
      const ok = r.code === 6 && j.commitOutcome === "COMMITTED" && matchesFailure(j, failureExpect)
        && j.restored === 2 && j.restoreSucceeded === false && j.restorationVerified === false && stateOk(j);
      cases.rsPostCommitException = { ok, code: r.code, ...pick(j) };
    }
    const postPass = Object.values(cases).every((c) => c.ok === true);
    // pre(r12b-1): restore 재확인 실패는 databaseOperationSucceeded=false, restore rc 6 예외는 true — 같은 이름의 필드가 path/예외에 따라 갈렸다.
    const prePass = cases.rsRecheckFail.code === 5 && cases.rsRecheckFail.dbo === false && cases.dgRecheckFail.dbo === true
      && cases.rsPostCommitException.dbo === true && cases.rsRecheckFail.ext === undefined;
    check("RB-114",
      "EXT-R12-04 downgrade·restore × (정상·외부 재확인 실패 rc 5·COMMIT 확정 후 처리 예외 rc 6) 6경로 — databaseOperationSucceeded(서버 COMMIT 확정)=true·externalRecheckVerified=false·operationSucceeded/restoreSucceeded=false·operationalEvidenceComplete=false·재대조/증거복구 요구=true 로 의미 통일",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, cases });
    await resetTable();
  }

  /* ══════════ EXT-R12-05 — rc 6 재대조/증거복구 요구 필드 전 분기 통일 ══════════ */

  /* ── RB-115: rc 6(완료 기록 미완성·COMMIT 후 예외 dg/rs)·rc 5(불명확·재확인 실패)·rc 0 정상 전 분기 ── */
  {
    const cases = {};
    // (a) downgrade 외부 재확인 성공 + 완료 기록 보존 실패(rc 6) — 교정 전 reconciliationRequired=false 가능 분기
    {
      await seedV3Pair("RB115-A");
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-115-a.json")],
        { ROLLBACK_GUARD_TEST_FAULT: "commit-record-fsync-fail" });
      const j = r.json || {};
      const postOk = r.code === 6 && j.commitOutcome === "COMMITTED" && j.dbChanged === 2 && j.databaseChanged === true
        && j.databaseOperationSucceeded === true && j.externalRecheckVerified === true
        && j.operationalEvidenceComplete === false && j.commitRecordDurable === false && j.operationSucceeded === false
        && j.reconciliationRequired === true && j.databaseReconciliationRequired === false
        && j.evidenceRepairRequired === true && j.operatorInterventionRequired === true
        && j.legacyCodeStartAllowed === false && j.exitCodeMeaning === "COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE" && stateOk(j);
      const preOk = r.code === 6 && j.reconciliationRequired === false; // r12b-1 결함 재현
      cases.recordFailure = { pass: PHASE === "post" ? postOk : preOk, code: r.code,
        rec: j.reconciliationRequired, dbRec: j.databaseReconciliationRequired, evRepair: j.evidenceRepairRequired,
        opInt: j.operatorInterventionRequired, exit: j.exitCodeMeaning ?? null };
    }
    // (b) downgrade COMMIT 확정 후 처리 예외(rc 6)
    {
      await seedV3Pair("RB115-B");
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-115-b.json")],
        { ROLLBACK_GUARD_TEST_FAULT: "post-commit-assemble-fail" });
      const j = r.json || {};
      const ok = r.code === 6 && j.reconciliationRequired === true && j.databaseReconciliationRequired === true
        && j.evidenceRepairRequired === true && j.operatorInterventionRequired === true && stateOk(j);
      cases.dgPostCommitException = { pass: ok, code: r.code, rec: j.reconciliationRequired, dbRec: j.databaseReconciliationRequired,
        evRepair: j.evidenceRepairRequired, opInt: j.operatorInterventionRequired };
    }
    // (c) restore COMMIT 확정 후 처리 예외(rc 6)
    {
      await seedV3Pair("RB115-C");
      await runGuard(["--mode", "downgrade", "--backup", bfile("rb-115-c.json")]);
      const r = await runGuard(["--mode", "restore-backup", "--backup", bfile("rb-115-c.json")],
        { ROLLBACK_GUARD_TEST_FAULT: "post-commit-assemble-fail" });
      const j = r.json || {};
      const ok = r.code === 6 && j.reconciliationRequired === true && j.databaseReconciliationRequired === true
        && j.evidenceRepairRequired === true && j.operatorInterventionRequired === true && stateOk(j);
      cases.rsPostCommitException = { pass: ok, code: r.code, rec: j.reconciliationRequired, dbRec: j.databaseReconciliationRequired,
        evRepair: j.evidenceRepairRequired, opInt: j.operatorInterventionRequired };
    }
    // (d) downgrade COMMIT 응답 유실(rc 5)
    {
      await seedV3Pair("RB115-D");
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-115-d.json")],
        { R10C_COMMIT_FAULT_CODE: "ECONNRESET", R10C_COMMIT_FAULT_MODE: "after" }, { pgModule: MOCK_PKG });
      const j = r.json || {};
      const ok = r.code === 5 && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.databaseChanged === null
        && j.databaseOperationSucceeded === null && j.reconciliationRequired === true
        && j.databaseReconciliationRequired === true && j.evidenceRepairRequired === true && j.operatorInterventionRequired === true && stateOk(j);
      cases.commitUnknown = { pass: ok, code: r.code, rec: j.reconciliationRequired, dbRec: j.databaseReconciliationRequired,
        evRepair: j.evidenceRepairRequired, opInt: j.operatorInterventionRequired };
    }
    // (e) downgrade 외부 재확인 실패(rc 5)
    {
      await seedV3Pair("RB115-E");
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-115-e.json")],
        { R11B_SNAPSHOT_SETTINGS_MODE: "wrong_isolation" }, { pgModule: MOCK_PKG });
      const j = r.json || {};
      const ok = r.code === 5 && j.reconciliationRequired === true && j.databaseReconciliationRequired === true
        && j.evidenceRepairRequired === true && j.operatorInterventionRequired === true && stateOk(j);
      cases.recheckFail = { pass: ok, code: r.code, rec: j.reconciliationRequired, dbRec: j.databaseReconciliationRequired,
        evRepair: j.evidenceRepairRequired, opInt: j.operatorInterventionRequired };
    }
    // (f) 정상(rc 0) — 재대조/증거복구 요구 전부 false
    {
      await seedV3Pair("RB115-F");
      const r = await runGuard(["--mode", "downgrade", "--backup", bfile("rb-115-f.json")]);
      const j = r.json || {};
      const ok = r.code === 0 && j.reconciliationRequired === false && j.databaseReconciliationRequired === false
        && j.evidenceRepairRequired === false && j.operatorInterventionRequired === false && stateOk(j);
      cases.normal = { pass: ok, code: r.code, rec: j.reconciliationRequired, dbRec: j.databaseReconciliationRequired,
        evRepair: j.evidenceRepairRequired, opInt: j.operatorInterventionRequired };
    }
    const postPass = Object.values(cases).every((c) => c.pass === true);
    check("RB-115",
      "EXT-R12-05 rc 6(완료 기록 미완성·COMMIT 후 예외 dg/rs)·rc 5(COMMIT 불명확·재확인 실패)·rc 0 정상 — reconciliationRequired=true(rc6 포함)·databaseReconciliationRequired/evidenceRepairRequired/operatorInterventionRequired 전 분기 일관",
      PHASE === "post" ? postPass : cases.recordFailure.pass === true,
      { phase: PHASE, cases });
    await resetTable();
  }

  /* ══════════ EXT-R12-06 — 결과 JSON 완전 출력·출력 채널 장애 fallback·초기 예외 상태 계약 ══════════ */

  /* ── RB-116: 수천 행 결과를 느린 소비자(파이프)로 받아도 JSON 이 잘리지 않고 전체 도착 ── */
  {
    const LARGE_N = 6000;
    await resetTable();
    await q(`INSERT INTO ${T_NAME} (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
             SELECT $1, $2, '{"note":"S0"}'::jsonb, '{"r13bPlaceholder":true}'::jsonb, 'RB116 대량', '2099-12-31T09:00:00+09:00'::timestamptz
               FROM generate_series(1, $3::int)`, [D1, R1, LARGE_N]);
    const idRes = await q(`SELECT id FROM ${T_NAME} ORDER BY id ASC`);
    const ids = idRes.rows.map((r) => r.id);
    const envelopes = ids.map((id) => encodeCorrectionHistoryEnvelope({
      submittedDraft: draft(`RB116-${id}`), afterStored: stored(`RB116-${id}`),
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
    const beforeCount = await envelopeCount();
    const run = await new Promise((resolve) => {
      const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), "--mode", "check"], {
        env: { ...process.env }, stdio: ["ignore", "pipe", "pipe"],
      });
      const chunks = [];
      let err = "";
      child.stderr.on("data", (d) => { err += d.toString(); });
      // 느린 소비자: 256B 씩 3ms 간격으로 읽는다(출력 ~300KB → 수 초).
      let pumping = false;
      let ended = false;
      let exited = null;
      let finished = false;
      const finish = () => {
        if (finished) return;
        finished = true;
        clearTimeout(timer);
        const text = Buffer.concat(chunks).toString("utf8");
        let json = null; let parseError = null;
        try { json = JSON.parse(text); } catch (e) { parseError = String(e && e.message); }
        resolve({ code: exited?.code ?? null, signal: exited?.signal ?? null, bytes: Buffer.byteLength(text), textLength: text.length, json, parseError, err });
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
      const timer = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} }, 180000);
      child.on("exit", (code, signal) => { exited = { code, signal }; maybeFinish(); });
    });
    const json = run.json || {};
    const postPass = beforeCount === LARGE_N && run.code === 2 && json !== null
      && json.summary?.directEnvelopeRows === LARGE_N && json.summary?.total === LARGE_N
      && Array.isArray(json.nonLegacyRows) && json.nonLegacyRows.length === LARGE_N
      && json.nonLegacyRows[0]?.id === ids[0] && json.nonLegacyRows[LARGE_N - 1]?.id === ids[ids.length - 1]
      && run.bytes > 300000 && stateOk(json);
    // pre(r12b-1): process.stdout.write 직후 process.exit → 느린 소비자에서 JSON 절단(파싱 실패) 또는 미완
    const prePass = run.code === 2 && (run.json === null || json.nonLegacyRows?.length !== LARGE_N);
    check("RB-116",
      "EXT-R12-06 큰 결과(봉투 6,000행 >300KB)를 느린 소비자가 파이프로 읽어도 결과 JSON 이 잘리지 않고 전체 도착(동기 writeSync 완료 후 종료)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: run.code, bytes: run.bytes, parseError: run.parseError,
        rows: run.json?.nonLegacyRows?.length ?? null, summary: run.json?.summary ?? null,
        stderrTail: run.err.slice(-300) });
    await resetTable();
  }

  /* ── RB-117: stdout 출력 채널 장애(ENOSPC) → 같은 결과 JSON 을 fallback 파일·stderr 에 보존 ── */
  {
    const cases = {};
    // (a) check rc 2 결과를 /dev/full 로 출력
    {
      await seedV3Single("RB117-A");
      const fb = bfile("rb-117-a.fallback.json");
      rmSync(fb, { force: true });
      const fd = openSync("/dev/full", "w");
      const r = await new Promise((resolve) => {
        const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), "--mode", "check"], {
          env: { ...process.env, ROLLBACK_GUARD_RESULT_FALLBACK: fb }, stdio: ["ignore", fd, "pipe"],
        });
        let err = "";
        child.stderr.on("data", (d) => { err += d.toString(); });
        child.on("exit", (code, signal) => resolve({ code, signal, err }));
      });
      const fbText = existsSync(fb) ? readFileSync(fb, "utf8") : null;
      let fbJson = null;
      try { fbJson = JSON.parse(fbText); } catch {}
      const postPass = r.code === 2 && fbJson !== null && fbJson.observedEnvelopeCount === 1 && stateOk(fbJson)
        && r.err.includes("ROLLBACK_GUARD_STDOUT_WRITE_FAILED") && r.err.includes(fb);
      cases.checkChannelFail = { pass: PHASE === "post" ? postPass : (fbText === null), code: r.code,
        fallbackExists: fbText !== null, marker: r.err.includes("ROLLBACK_GUARD_STDOUT_WRITE_FAILED"),
        stateErrors: fbJson ? stateContractErrors(fbJson) : ["no-fallback-json"] };
    }
    // (b) rc 6(완료 기록 fsync 실패) 결과를 /dev/full 로 출력 — COMMIT 확정 사실이 fallback 증거에 남아야 한다
    {
      await seedV3Pair("RB117-B");
      const fb = bfile("rb-117-b.fallback.json");
      rmSync(fb, { force: true });
      const fd = openSync("/dev/full", "w");
      const r = await new Promise((resolve) => {
        const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), "--mode", "downgrade", "--backup", bfile("rb-117-b.json")], {
          env: { ...process.env, ROLLBACK_GUARD_RESULT_FALLBACK: fb, ROLLBACK_GUARD_TEST_FAULT: "commit-record-fsync-fail" }, stdio: ["ignore", fd, "pipe"],
        });
        let err = "";
        child.stderr.on("data", (d) => { err += d.toString(); });
        child.on("exit", (code, signal) => resolve({ code, signal, err }));
      });
      const fbText = existsSync(fb) ? readFileSync(fb, "utf8") : null;
      let fbJson = null;
      try { fbJson = JSON.parse(fbText); } catch {}
      const postPass = r.code === 6 && fbJson !== null && fbJson.commitOutcome === "COMMITTED"
        && fbJson.databaseChanged === true && fbJson.dbChanged === 2 && fbJson.databaseOperationSucceeded === true
        && fbJson.operationalEvidenceComplete === false && fbJson.reconciliationRequired === true
        && fbJson.exitCodeMeaning === "COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE" && stateOk(fbJson)
        && r.err.includes("ROLLBACK_GUARD_STDOUT_WRITE_FAILED") && (await envelopeCount()) === 0;
      cases.rc6ChannelFail = { pass: PHASE === "post" ? postPass : (fbText === null), code: r.code,
        fallbackExists: fbText !== null, outcome: fbJson?.commitOutcome ?? null, stateErrors: fbJson ? stateContractErrors(fbJson) : ["no-fallback-json"] };
    }
    check("RB-117",
      "EXT-R12-06 stdout 쓰기 실패(ENOSPC) — rc 2 check·rc 6 완료기록 실패 결과 JSON 전체를 ROLLBACK_GUARD_RESULT_FALLBACK 파일과 stderr 에 보존(COMMIT 확정 사실 유지·상태 계약 충족)",
      Object.values(cases).every((c) => c.pass === true),
      { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-118: 초기 예외(모듈 import·pg 로드·DB 연결·실행 중 예외)도 10개 상태 키 JSON 으로 보고 ── */
  {
    const cases = {};
    await seedV3Single("RB118");
    // (a) 모듈 파일 부재
    {
      const r = await runGuard(["--mode", "check"], {}, { module: `${MODULE_DIR}/does-not-exist-r13b.mjs` });
      const j = r.json || {};
      const postPass = r.code === 1 && j.code === "ENV_MODULE_LOAD_FAILED" && j.initializationStage === "module-import"
        && j.initializationFailed === true && stateOk(j) && j.databaseChanged === false && j.databaseOperationSucceeded === false;
      cases.moduleLoadFail = { pass: PHASE === "post" ? postPass : r.json === null, code: r.code, json: r.json !== null, errCode: j.code ?? null };
    }
    // (b) pg 모듈 로드 실패
    {
      const r = await runGuard(["--mode", "check"], {}, { pgModule: `${MODULE_DIR}/no-such-pg/package.json` });
      const j = r.json || {};
      const postPass = r.code === 1 && j.code === "ENV_PG_MODULE_UNAVAILABLE" && j.initializationStage === "pg-module"
        && j.initializationFailed === true && stateOk(j);
      cases.pgModuleMissing = { pass: PHASE === "post" ? postPass : r.json === null, code: r.code, json: r.json !== null, errCode: j.code ?? null };
    }
    // (c) DB 연결 실패(닫힌 포트)
    {
      const r = await runGuard(["--mode", "check"], {}, { dsn: "postgres://r13b_test:x@127.0.0.1:1/r13b_test" });
      const j = r.json || {};
      const postPass = r.code === 1 && j.code === "DB_CONNECT_FAILED" && j.initializationStage === "db-connect"
        && j.initializationFailed === true && stateOk(j) && j.databaseChanged === false && j.commitOutcome === "NOT_STARTED";
      cases.dbConnectFail = { pass: PHASE === "post" ? postPass : r.json === null, code: r.code, json: r.json !== null, errCode: j.code ?? null };
    }
    // (d) 실행 중 분류기 예외(초기 try 바깥) → GUARD_UNHANDLED_ERROR JSON
    {
      const mod = writeCustomModule("rb118-classify-throws", moduleWithClassifyThrowing());
      const r = await runGuard(["--mode", "check"], {}, { module: mod });
      const j = r.json || {};
      const postPass = r.code === 1 && j.code === "GUARD_UNHANDLED_ERROR" && j.unexpectedError === true
        && stateOk(j) && j.databaseChanged === false && j.commitOutcome === "NOT_STARTED";
      cases.unhandledRuntime = { pass: PHASE === "post" ? postPass : r.json === null, code: r.code, json: r.json !== null, errCode: j.code ?? null };
    }
    check("RB-118",
      "EXT-R12-06 초기 예외 상태 계약 — 모듈 import 실패(ENV_MODULE_LOAD_FAILED)·pg 로드 실패(ENV_PG_MODULE_UNAVAILABLE)·DB 연결 실패(DB_CONNECT_FAILED)·실행 중 예외(GUARD_UNHANDLED_ERROR) 모두 rc 1 + 10개 상태 키 JSON(DB 무변경·NOT_STARTED)",
      PHASE === "post" ? Object.values(cases).every((c) => c.pass === true) : Object.values(cases).every((c) => c.pass === true),
      { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-119: EXT-R12-M04 사용 설명 rc 6 의미 갱신·TOOL_VERSION(r14b-1)·응답 상태 계약 유효 ── */
  {
    const expectVersion = process.env.R15B_EXPECT_TOOL_VERSION || process.env.R14B_EXPECT_TOOL_VERSION || "r14b-1";
    const guardText = readFileSync(GUARD, "utf8");
    const hasNewRc6 = guardText.includes("rc 6 은 \"외부 재확인까지 성공했다\"는 뜻이 아니다")
      && guardText.includes("자동 재실행 금지 · 구버전 기동 불허 · 별도 상태 대조 필요")
      && guardText.includes("외부 재확인 성공 후 완료 기록 미완성, 또는 COMMIT 확정 직후");
    const hasOldRc6 = guardText.includes("6 COMMITTED(외부 재확인 성공) 이되 운영 증거(완료 기록) 미완성");
    const hasVersion = guardText.includes(`const TOOL_VERSION = \"${expectVersion}\";`);
    // 실 응답 확인: 정상 check·알 수 없는 모드·downgrade --backup 누락
    await seedV3Single("RB119");
    const probes = [];
    for (const [tag, args] of [["check", ["--mode", "check"]], ["unknownMode", ["--mode", "bogus-mode"]], ["dgNoBackup", ["--mode", "downgrade"]]]) {
      const r = await runGuard(args);
      probes.push({ tag, code: r.code, version: r.json?.toolVersion ?? null, valid: r.json?.stateContractValid ?? null,
        errors: stateContractErrors(r.json) });
    }
    const postPass = hasNewRc6 && !hasOldRc6 && hasVersion
      && probes.every((p) => p.version === expectVersion && p.valid === true && p.errors.length === 0);
    const prePass = hasOldRc6 && !hasNewRc6 && guardText.includes("const TOOL_VERSION = \"r12b-1\"");
    check("RB-119",
      "EXT-R12-M04 사용 설명·help rc 6 의미 갱신(DB COMMIT 확정·전체 후처리 성공 미입증·자동 재실행 금지·기동 불허·재대조 필요, 외부 재확인 성공 뜻 아님)·TOOL_VERSION 기대값·모든 응답 stateContractValid=true",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, expectVersion, hasNewRc6, hasOldRc6, hasVersion, probes });
  }

  const results = {
    phase: PHASE, guard: GUARD, guardSha256: existsSync(GUARD) ? sha256Hex(readFileSync(`${GUARD}`, "utf8")) : null,
    modulePath: PRODUCT_MODULE, startedAt: new Date().toISOString(), checks,
  };
  results.summary = {
    total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length,
    failed: checks.filter((c) => !c.pass).map((c) => c.id),
  };
  writeFileSync(`${OUT_DIR}/r13b-rb.json`, JSON.stringify(results, null, 2) + "\n");
  for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 1500)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
  process.exit(results.summary.fail === 0 ? 0 : 1);
}

await main().catch(async (error) => {
  try { writeFileSync(`${OUT_DIR}/r13b-rb.json`, JSON.stringify({ summary: { error: String(error && error.stack) }, checks }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
}).finally(async () => { try { await client?.end(); } catch {} });
