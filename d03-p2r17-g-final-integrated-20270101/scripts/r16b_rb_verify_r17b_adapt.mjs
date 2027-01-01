// D-03 P2-R16-B (R17-B 적응본 r16b_rb_verify_r17b_adapt.mjs) — EXT-R15-06 · EXT-R15-07 · EXT-R15-08 표적 시험 RB-160~177 (실 PG18.7 127.0.0.1:55485)
//   R17-B 적응(최소·투명 공개):
//     (1) EXT-R16-04 로 receipt 의 snapshotNowOnDisk·snapshotNowOnDiskSha256·provisionalSnapshotSha256 이 제거되고
//         snapshotObservation{intended,disk,provisional}·identityChecks·durability 로 분리됐으므로, 그 필드 단언을 새 구조의 동치 단언으로 바꿨다.
//     (2) EXT-R16-M04: RB-175(b) 의 기능 계약과 최종화 100ms 성능 임계값을 분리 기록한다(기대 완화 아님 — 기능 항목은 그대로, 성능은 별도 boolean).
//     (3) EXT-R16-M03: startedAt 을 시험 시작 시점에 기록하고 finishedAt·elapsedMs 를 끝에 기록한다.
//     원본 r16b_rb_verify.mjs 는 무수정 보존한다.
//   RB-160~162 (EXT-R14-06 잔여 계약 확인, v8.46 §10.3 · §26.3): 원천 정정 ID null 계약·손상 대상 귀속 미입증·연쇄 RESTORE 대상 귀속 변화
//   RB-163~167 (EXT-R15-06): 손상·잘못된 타입·빈 문자열·누락 commitOutcome 의 NOT_STARTED 환원 금지(명시적 불명확 상태·fail-closed)
//   RB-168~172 (EXT-R15-07): fallback 최종 갱신 원자적 교체(임시 파일+fsync+재읽기+inode 재확인+rename)·실패 시 1단계 증거 보존·선기록 제거·별도 receipt
//   RB-173~177 (EXT-R15-08): 최종 완전 쓰기 직후 마감 검사·동기화 중 마감 초과·경과시간 외부 관측 대조·실패 종료코드 보존·runId 재대조
//   env: DATABASE_URL · R2B_TREE · R2B_OUT_DIR · R10C_GUARD (가드 경로) · R10C_PHASE (pre|post)
//   pre  = r15b-1 기준선(4183a264…) — 결함 재현 또는 신규 토큰 미지원 정상 경로 기록 / post = r16b-1 — 전건 PASS 확인
//   실 PG18.7(127.0.0.1:55481) · R15-G v3 최종 후보 트리(tree 47270803…)의 dist/lib/correction-history-snapshot.mjs 사용

import { createHash } from "node:crypto";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { closeSync, existsSync, mkdirSync, openSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const GUARD = process.env.R10C_GUARD;
const PHASE = process.env.R10C_PHASE || "post";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const PRODUCT_MODULE = `${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`;
const snap = await import(pathToFileURL(PRODUCT_MODULE).href);
const { encodeCorrectionHistoryEnvelope, decodeCorrectionHistoryRecord } = snap;

const TMP = `${OUT_DIR}/rb-tmp`;
const R1 = "209912310000101";
const D1 = 101;
const R2 = "209912310000102";
const D2 = 102;
const T_NAME = "dart_disclosure_extraction_corrections";
const checks = [];
const check = (id, name, pass, detail) => checks.push({ id, name, pass: Boolean(pass), detail });
const uuidRe = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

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
const hasText = (t, ...needles) => needles.every((n) => t.includes(n));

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

let client;
const q = (sql, params = []) => client.query(sql, params);
const draft = (note, extra = {}) => ({ fundingAmount: 10_000_000_000, legacyNote: note, ...extra });
const stored = (note, extra = {}) => ({ fundingAmount: 10_000_000_000, legacyNote: note, lowestAdjustmentPrice: 9_000, ...extra });
const clone = (v) => JSON.parse(JSON.stringify(v));

async function resetTable() {
  for (const name of ["r16b_tamper_trg", "r16b_reject_trg", "r15b_nontarget_tamper_trg", "r15b_already_restored_tamper_trg", "r14b_tamper_trg", "r14b_reject_trg", "r13b_guard_trg", "r10c_guard_trg"]) {
    await q(`DROP TRIGGER IF EXISTS ${name} ON ${T_NAME}`);
  }
  for (const fn of ["r16b_tamper_fn()", "r16b_reject_fn()", "r15b_nontarget_tamper_fn()", "r15b_already_restored_tamper_fn()", "r14b_tamper_fn()", "r14b_reject_fn()", "r13b_guard_fn()", "r10c_guard_fn()"]) {
    await q(`DROP FUNCTION IF EXISTS ${fn}`);
  }
  await q(`DELETE FROM ${T_NAME}`);
  await q(`ALTER SEQUENCE ${T_NAME}_id_seq RESTART WITH 1`);
  for (const [id, r] of [[D1, R1], [D2, R2]]) {
    await q(`INSERT INTO dart_disclosures (id, receipt_no, report_date, title, category, corp_name, extracted, summary, dart_url, status)
             VALUES ($1, $2, '2099-12-31', 'R16B 검증 공시', '유상증자', 'R16B 검증 법인', '{}'::jsonb, 'summary', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $2, 'skipped')
             ON CONFLICT (id) DO NOTHING`, [id, r]);
  }
}
async function insertRow({ disclosureId = D1, receiptNo = R1, prev = { note: "S0" }, corr, reason = "R16B 이력", createdAt = "2099-12-31T09:00:00+09:00" }) {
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
  reason = "R16B v3 이력", prev = { note: "S0" },
}) {
  const id = await insertRow({ disclosureId, receiptNo, prev, corr: { r16bPlaceholder: true }, reason });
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
async function rawSnapshot() {
  const res = await q(`SELECT id, disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at FROM ${T_NAME} ORDER BY id ASC`);
  return res.rows;
}
async function rowSnapshot() {
  const res = await q(`SELECT id, disclosure_id, receipt_no, corrected_extracted FROM ${T_NAME} ORDER BY id ASC`);
  return res.rows.map((r) => ({ id: r.id, disclosureId: r.disclosure_id, receiptNo: r.receipt_no, correctedExtracted: r.corrected_extracted }));
}
async function envelopeCount() {
  const res = await q(`SELECT count(*)::int AS n FROM ${T_NAME} WHERE corrected_extracted ? '__d03CorrectionHistory'`);
  return res.rows[0].n;
}
async function rawEnvelopeOf(id) {
  const res = await q(`SELECT corrected_extracted FROM ${T_NAME} WHERE id = $1`, [id]);
  return res.rows[0].corrected_extracted;
}
function guardBaseArgs(pgModule, modulePathOverride, dsnOverride) {
  return ["--dsn", dsnOverride || process.env.DATABASE_URL,
    "--module", modulePathOverride || PRODUCT_MODULE,
    "--pg-module", pgModule || `${TREE}/artifacts/api-server/package.json`];
}
function runGuard(args, extraEnv = {}, opts = {}) {
  return new Promise((resolve) => {
    const env = { ...process.env, ...extraEnv };
    if (opts.fallbackPath !== undefined) {
      if (opts.fallbackPath === null) delete env.ROLLBACK_GUARD_RESULT_FALLBACK;
      else env.ROLLBACK_GUARD_RESULT_FALLBACK = opts.fallbackPath;
    }
    const t0 = Date.now();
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
      const exitAt = Date.now();
      let json = null; let parseError = null;
      try { json = JSON.parse((outText.trim().split("\n").filter(Boolean).pop()) || "null"); }
      catch (e) { parseError = String(e && e.message); }
      resolve({ code, signal, json, stdout: outText, stderr: err, timedOut, parseError,
        startedAtMs: t0, exitAtMs: exitAt, elapsedMs: exitAt - t0 });
    });
  });
}
const bfile = (name) => `${TMP}/${name}`;
function freshTmp() { rmSync(TMP, { recursive: true, force: true }); mkdirSync(TMP, { recursive: true }); }
const freshPath = (name) => { const p = bfile(name); rmSync(p, { force: true }); return p; };

async function seedV3Single(prefix = "V3S") {
  await resetTable();
  return insertV3Row({ operation: "EDIT", note: prefix, submittedDraft: draft(`${prefix} 초안`), afterStored: stored(`${prefix} 직후`) });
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
const markerOf = (stderr) => (stderr.split("\n").find((l) => l.startsWith("ROLLBACK_GUARD_STDOUT_WRITE_FAILED:")) || "");
const jsonLineOf = (text) => text.split("\n").find((l) => l.startsWith("{")) || "";
/** stdout=/dev/full, stderr=/dev/full 로 실행(전달 채널 전면 실패). */
function runGuardAllFull(args, extraEnv = {}, fallbackPath = undefined) {
  return new Promise((resolve) => {
    const fdOut = openSync("/dev/full", "w");
    const fdErr = openSync("/dev/full", "w");
    const env = { ...process.env, ...extraEnv };
    if (fallbackPath === null) delete env.ROLLBACK_GUARD_RESULT_FALLBACK;
    else if (fallbackPath !== undefined) env.ROLLBACK_GUARD_RESULT_FALLBACK = fallbackPath;
    const t0 = Date.now();
    const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), ...args], { env, stdio: ["ignore", fdOut, fdErr] });
    let timedOut = false;
    const timer = setTimeout(() => { timedOut = true; try { child.kill("SIGKILL"); } catch {} }, 30000);
    child.on("exit", (code, signal) => {
      clearTimeout(timer); const exitAt = Date.now();
      try { closeSync(fdOut); } catch {} try { closeSync(fdErr); } catch {}
      resolve({ code, signal, timedOut, startedAtMs: t0, exitAtMs: exitAt, elapsedMs: exitAt - t0 });
    });
  });
}
/** stdout=/dev/full, stderr=pipe(수신) 로 실행. */
function runGuardStdoutFull(args, extraEnv = {}, fallbackPath = undefined) {
  return new Promise((resolve) => {
    const fd = openSync("/dev/full", "w");
    const env = { ...process.env, ...extraEnv };
    if (fallbackPath === null) delete env.ROLLBACK_GUARD_RESULT_FALLBACK;
    else if (fallbackPath !== undefined) env.ROLLBACK_GUARD_RESULT_FALLBACK = fallbackPath;
    const t0 = Date.now();
    const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), ...args], { env, stdio: ["ignore", fd, "pipe"] });
    let err = "";
    child.stderr.on("data", (d) => { err += d.toString(); });
    const timer = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} }, 30000);
    child.on("exit", (code, signal) => { clearTimeout(timer); try { closeSync(fd); } catch {}
      const exitAt = Date.now();
      resolve({ code, signal, stderr: err, startedAtMs: t0, exitAtMs: exitAt, elapsedMs: exitAt - t0 }); });
  });
}
function readJsonIfExists(p) {
  try { return p && existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null; } catch { return null; }
}
function readTextIfExists(p) {
  try { return p && existsSync(p) ? readFileSync(p, "utf8") : null; } catch { return null; }
}
const receiptOf = (rd) => readJsonIfExists(rd?.finalizationReceiptPath);
/** TMP 하위에 남은 finalize 임시 파일 수(r16-<uuid>.finalize.tmp). */
function leftoverTempFiles() {
  try {
    const res = requireFromTree("node:fs").readdirSync(TMP).filter((n) => /\.r16-[0-9a-f-]+\.finalize\.tmp$/.test(n));
    return res;
  } catch { return ["readdir-error"]; }
}

async function main() {
  // EXT-R16-M03: 시험 시작 시점에 최초 한 번 기록한다(이전에는 결과 작성 시점에 기록돼 receiptCompletedAt 보다 늦었다).
  const startedAt = new Date().toISOString();
  const startedMono = performance.now();
  freshTmp();
  const GUARD_SHA = existsSync(GUARD) ? sha256Hex(readFileSync(GUARD, "utf8")) : null;
  const guardText = readFileSync(GUARD, "utf8");
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();

  async function corruptSeal(row) {
    const tampered = clone(row.env);
    tampered.integrity = `sha256:${"1".repeat(64)}`;
    await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [row.id, JSON.stringify(tampered)]);
  }

  /* ══════════ RB-160~162 — v8.46 §10.3 잔여 계약 확인 (R16-B) ══════════ */

  /* ── RB-160: 정상 v3 대상의 원천 정정 ID null 계약 ── */
  {
    const cases = {};
    // (a) 정상 v3 대상: originCorrectionId 키 생략(null) = DISCLOSURE_SCOPE_ONLY 결박 — 제품·가드 모두 정상 direct 로 허용해야 한다.
    {
      await resetTable();
      const target = await insertV3Row({ operation: "EDIT", note: "RB160A-T", originCorrectionId: null });
      const rawTarget = await rawEnvelopeOf(target.id);
      const decoded = decodeCorrectionHistoryRecord({ correctedExtracted: rawTarget, id: target.id });
      const row = await insertV3Row({ operation: "RESTORE", note: "RB160A", restoreOfCorrectionId: target.id, submittedDraft: draft("RB160A 대체초안") });
      const chk = await runGuard(["--mode", "check"]);
      const cj = chk.json || {};
      const tRow = (cj.nonLegacyRows ?? []).find((x) => x.id === target.id) ?? {};
      const rRow = (cj.nonLegacyRows ?? []).find((x) => x.id === row.id) ?? {};
      const backup = freshPath("rb-160a.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
      const dj = dg.json || {};
      const envLeft = await envelopeCount();
      const aPass = !Object.prototype.hasOwnProperty.call(rawTarget, "originCorrectionId")
        && decoded?.kind === "direct" && decoded?.envelopeVersion === 3 && decoded?.originCorrectionId === null
        && chk.code === 2 && tRow.kind === "downgrade_to_draft" && rRow.kind === "downgrade_to_draft"
        && dg.code === 0 && dj.commitOutcome === "COMMITTED" && dj.dbChanged === 2 && envLeft === 0
        && stateOk(cj) && stateOk(dj);
      cases.absentKeyAllows = { pass: aPass, chk: chk.code, dg: dg.code, decoded: { kind: decoded?.kind, envelopeVersion: decoded?.envelopeVersion, originCorrectionId: decoded?.originCorrectionId },
        tRow, rRow, dbChanged: dj.dbChanged ?? null, envLeft };
    }
    // (b) 원시 v3 봉투에 originCorrectionId:null 키를 명시한 경우는 형상 오류로 거부한다(제품·가드 동일 계약 — 누락≠명시 null).
    {
      await resetTable();
      const target = await insertV3Row({ operation: "EDIT", note: "RB160B-T", originCorrectionId: null });
      const rawTarget = await rawEnvelopeOf(target.id);
      const explicitNull = { ...rawTarget, originCorrectionId: null };
      await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [target.id, JSON.stringify(explicitNull)]);
      const decoded = decodeCorrectionHistoryRecord({ correctedExtracted: explicitNull, id: target.id });
      const row = await insertV3Row({ operation: "RESTORE", note: "RB160B", restoreOfCorrectionId: target.id, submittedDraft: draft("RB160B 대체초안") });
      const before = await rawSnapshot();
      const chk = await runGuard(["--mode", "check"]);
      const cj = chk.json || {};
      const tRow = (cj.nonLegacyRows ?? []).find((x) => x.id === target.id) ?? {};
      const rRow = (cj.nonLegacyRows ?? []).find((x) => x.id === row.id) ?? {};
      const backup = freshPath("rb-160b.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await rawSnapshot();
      const bPass = decoded?.kind !== "direct"
        && chk.code === 2 && tRow.kind === "block_untrusted" && tRow.issueClass === "provenance"
        && tRow.provenanceStatus === "unproven" && tRow.provenanceIssue === "ORIGIN_PROVENANCE_INVALID"
        && rRow.kind === "block_untrusted" && rRow.issueClass === "provenance" && rRow.provenanceStatus === "unproven"
        && rRow.provenanceIssue === "RESTORE_TARGET_UNVERIFIED"
        && dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
        && sameJson(before, after) && stateOk(cj) && stateOk(dj);
      cases.explicitNullRejected = { pass: bPass, decodedKind: decoded?.kind ?? null, chk: chk.code, dg: dg.code, code: dj.code ?? null, tRow, rRow };
    }
    const postPass = Object.values(cases).every((c) => c.pass === true);
    check("RB-160", "§10.3 정상 v3 대상의 원천 정정 ID null 계약 — originCorrectionId 키 생략(decoded null, DISCLOSURE_SCOPE_ONLY)은 정상 direct 로 RESTORE 허용(rc 2→downgrade COMMITTED 2행·봉투 0), 원시 봉투의 명시적 originCorrectionId:null 은 형상 오류로 거부(ORIGIN_PROVENANCE_INVALID unproven·RESTORE_TARGET_UNVERIFIED·rc 3 격리·DB 무변경)",
      postPass, { phase: PHASE, guardSha256: GUARD_SHA, cases });
    await resetTable();
  }

  /* ── RB-161: 손상 대상의 원천 귀속 미입증 ── */
  {
    const cases = {};
    // (a) 손상 RESTORE(봉인 훼손) + 대상 행 봉투도 손상 → targetDecoded 비-direct → RESTORE_TARGET_UNVERIFIED(unproven) 강제 격리
    {
      await resetTable();
      const target = await insertV3Row({ operation: "EDIT", note: "RB161A-T" });
      await corruptSeal(target);
      const row = await insertV3Row({ operation: "RESTORE", note: "RB161A", restoreOfCorrectionId: target.id, submittedDraft: draft("RB161A 대체초안") });
      await corruptSeal(row);
      const before = await rawSnapshot();
      const chk = await runGuard(["--mode", "check"]);
      const cj = chk.json || {};
      const nl = (cj.nonLegacyRows ?? []).find((x) => x.id === row.id) ?? {};
      const backup = freshPath("rb-161a.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup, "--allow-untrusted"]);
      const dj = dg.json || {};
      const after = await rawSnapshot();
      const b = (dj.blocking ?? []).find((x) => x.id === row.id) ?? {};
      const aPass = chk.code === 2 && nl.kind === "block_untrusted" && nl.issueClass === "provenance"
        && nl.provenanceStatus === "unproven" && nl.provenanceIssue === "RESTORE_TARGET_UNVERIFIED"
        && nl.exemptibleWithAllowUntrusted === false
        && dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
        && b.provenanceStatus === "unproven" && b.provenanceIssue === "RESTORE_TARGET_UNVERIFIED"
        && b.hasFallbackDraft === false && b.fallbackDraftWithheld === true
        && (dj.forcedQuarantineRowIds ?? []).includes(row.id)
        && sameJson(before, after) && stateOk(cj) && stateOk(dj);
      cases.damagedRestore = { pass: aPass, chk: chk.code, dg: dg.code, code: dj.code ?? null, nl, blocking: b, forced: dj.forcedQuarantineRowIds ?? null };
    }
    // (b) 정상(direct) RESTORE 행 + 손상 대상 → rollbackTrustIssue 경로도 RESTORE_TARGET_UNVERIFIED 로 차단
    {
      await resetTable();
      const target = await insertV3Row({ operation: "EDIT", note: "RB161B-T" });
      await corruptSeal(target);
      const row = await insertV3Row({ operation: "RESTORE", note: "RB161B", restoreOfCorrectionId: target.id, submittedDraft: draft("RB161B 대체초안") });
      const before = await rawSnapshot();
      const chk = await runGuard(["--mode", "check"]);
      const cj = chk.json || {};
      const nl = (cj.nonLegacyRows ?? []).find((x) => x.id === row.id) ?? {};
      const backup = freshPath("rb-161b.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
      const dj = dg.json || {};
      const after = await rawSnapshot();
      const b = (dj.blocking ?? []).find((x) => x.id === row.id) ?? {};
      const bPass = chk.code === 2 && nl.kind === "block_untrusted" && nl.issueClass === "provenance"
        && nl.provenanceStatus === "unproven" && nl.provenanceIssue === "RESTORE_TARGET_UNVERIFIED"
        && dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
        && b.provenanceIssue === "RESTORE_TARGET_UNVERIFIED" && b.hasFallbackDraft === false
        && (dj.forcedQuarantineRowIds ?? []).includes(row.id)
        && sameJson(before, after) && stateOk(cj) && stateOk(dj);
      cases.directRestore = { pass: bPass, chk: chk.code, dg: dg.code, code: dj.code ?? null, nl, blocking: b, forced: dj.forcedQuarantineRowIds ?? null };
    }
    const postPass = Object.values(cases).every((c) => c.pass === true);
    check("RB-161", "손상 대상의 원천 귀속 미입증 — 대상 행 봉투가 손상돼 직접 해독 불가(targetDecoded 비-direct)이면 손상·정상 두 RESTORE 경로 모두 RESTORE_TARGET_UNVERIFIED(unproven)·강제 격리(rc 3·대체 초안 미보존·DB 무변경)",
      postPass, { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-162: 연쇄 RESTORE에서 대상 행 귀속 변화 ── */
  {
    await resetTable();
    const r1 = await insertV3Row({ operation: "EDIT", note: "RB162-1" });
    const r2 = await insertV3Row({ operation: "RESTORE", note: "RB162-2", restoreOfCorrectionId: r1.id });
    const r3 = await insertV3Row({ operation: "RESTORE", note: "RB162-3", restoreOfCorrectionId: r2.id });
    const chkBefore = await runGuard(["--mode", "check"]);
    const beforeRows = (chkBefore.json?.nonLegacyRows ?? []);
    const beforeKinds = beforeRows.map((x) => `${x.id}:${x.kind}`).sort();
    // 대상 행(r2) 귀속 변화: r2 봉투를 r1.id 로 결박해 다시 봉인(유효 봉인·동일 공시 범위·RESTORE 계보 유지) → r2 자체는 ORIGIN_ROW_ID_MISMATCH,
    // r3 의 대상(r2) 귀속이 r2.id 와 달라져 연쇄 RESTORE 가 RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH 로 차단돼야 한다.
    const mutatedEnv = encodeCorrectionHistoryEnvelope({
      submittedDraft: stored("RB162-2 초안"), afterStored: stored("RB162-2 직후"), source: "disclosure",
      operation: "RESTORE", restoreOfCorrectionId: r1.id,
      originReceiptNo: R1, originDisclosureId: D1, originCorrectionId: r1.id,
    });
    await q(`UPDATE ${T_NAME} SET corrected_extracted = $2::jsonb WHERE id = $1`, [r2.id, JSON.stringify(mutatedEnv)]);
    const before = await rawSnapshot();
    const chk = await runGuard(["--mode", "check"]);
    const cj = chk.json || {};
    const rows = cj.nonLegacyRows ?? [];
    const rowOf = (id) => rows.find((x) => x.id === id) ?? {};
    const row1 = rowOf(r1.id); const row2 = rowOf(r2.id); const row3 = rowOf(r3.id);
    const backup = freshPath("rb-162.json");
    const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
    const dj = dg.json || {};
    const after = await rawSnapshot();
    const envLeft = await envelopeCount();
    const postPass = chkBefore.code === 2 && beforeKinds.join(",") === [`${r1.id}:downgrade_to_draft`, `${r2.id}:downgrade_to_draft`, `${r3.id}:downgrade_to_draft`].sort().join(",")
      && chk.code === 2
      && row1.kind === "downgrade_to_draft"
      && row2.kind === "block_untrusted" && row2.issueClass === "provenance" && row2.provenanceStatus === "conflict" && row2.provenanceIssue === "ORIGIN_ROW_ID_MISMATCH"
      && row3.kind === "block_untrusted" && row3.issueClass === "provenance" && row3.provenanceStatus === "conflict" && row3.provenanceIssue === "RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH"
      && dg.code === 3 && dj.code === "UNTRUSTED_PROVENANCE_QUARANTINED"
      && (dj.forcedQuarantineRowIds ?? []).includes(r2.id) && (dj.forcedQuarantineRowIds ?? []).includes(r3.id)
      && sameJson(before, after) && envLeft === 3 && stateOk(cj) && stateOk(dj);
    check("RB-162", "연쇄 RESTORE에서 대상 행 귀속 변화 — 유효 연쇄(r1→r2→r3, 전건 downgrade_to_draft)에서 r2 봉투의 originCorrectionId 가 r1.id 로 바뀌면 r2=ORIGIN_ROW_ID_MISMATCH(conflict), r3=RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH(conflict, 대상 귀속 변화 전파)·rc 3 강제 격리·DB 무변경",
      postPass, { phase: PHASE, chkBefore: chkBefore.code, beforeKinds, chk: chk.code, dg: dg.code, code: dj.code ?? null,
        row1, row2, row3, forced: dj.forcedQuarantineRowIds ?? null, envLeft });
    await resetTable();
  }

  /* ══════════ RB-163~167 — EXT-R15-06 손상 COMMIT 상태의 NOT_STARTED 환원 금지 ══════════ */
  async function runDamagedCommitCase(variant, expectViolationToken, extra = {}) {
    await resetTable();
    await insertRow({ corr: { fundingAmount: 1, legacyNote: `RB ${variant} legacy` }, reason: `RB ${variant} legacy` }); // check rc 0 경로
    const before = await rawSnapshot();
    const run = await runGuard(["--mode", "check"], { ROLLBACK_GUARD_TEST_FAULT: `state-contract-corrupt:${variant}` });
    const j = run.json || {};
    const v = j.stateContractViolations ?? [];
    const after = await rawSnapshot();
    const postPass = run.code === 1 && j.stateContractValid === false
      && v.some((x) => String(x).includes(expectViolationToken))
      && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN"
      && j.commitOutcome !== "NOT_STARTED"
      && j.databaseChanged === null && j.databaseOperationSucceeded === null && j.commitConfirmed === null
      && j.writeRequired === true
      && j.legacyCodeStartAllowed === false && j.operationalCutoverPrerequisitesMet === false
      && j.rollbackAllowed === false && j.operationalCutoverReady === false && j.operationalCutoverComplete === false
      && j.reconciliationRequired === true && j.operatorInterventionRequired === true
      && j.databaseReconciliationRequired === true && j.evidenceRepairRequired === true
      && j.stateContractEnforcedExitCode === 1 && j.stateContractOriginalExitCode === 0 && j.exitCode === 1
      && sameJson(before, after) && j.runId === j.resultDelivery?.runId
      && (extra.expectedObserved === undefined || j.commitOutcomeObserved === extra.expectedObserved);
    // pre(r15b-1): 새 손상 토큰 미지원 → 주입 없이 정상 rc 0·stateContractValid=true. NOT_STARTED 환원 결함은
    //   r16b_state_contract_probe.mjs 로 양쪽 applyStateContract 를 추출해 동일 payload 로 직접 호출해 증명한다.
    const prePass = run.code === 0 && j.stateContractValid === true && j.commitOutcome === "NOT_STARTED";
    const pass = PHASE === "post" ? postPass : prePass;
    return { pass, code: run.code, valid: j.stateContractValid ?? null, commitOutcome: j.commitOutcome ?? null,
      observed: j.commitOutcomeObserved, invalidKind: j.commitOutcomeInvalidKind ?? null, violations: v,
      databaseChanged: j.databaseChanged ?? null, databaseOperationSucceeded: j.databaseOperationSucceeded ?? null,
      commitConfirmed: j.commitConfirmed ?? null, writeRequired: j.writeRequired ?? null,
      permissions: { legacy: j.legacyCodeStartAllowed ?? null, rollback: j.rollbackAllowed ?? null, prereq: j.operationalCutoverPrerequisitesMet ?? null },
      reconciliationRequired: j.reconciliationRequired ?? null, dbReconciliationRequired: j.databaseReconciliationRequired ?? null,
      evidenceRepairRequired: j.evidenceRepairRequired ?? null, enforced: j.stateContractEnforcedExitCode ?? null };
  }

  /* ── RB-163: commitOutcome null (a) · undefined (b) ── */
  {
    const cases = {
      null: await runDamagedCommitCase("commit-outcome-null", "commitOutcome:invalid:null", { expectedObserved: null }),
      undefined: await runDamagedCommitCase("commit-outcome-undefined", "commitOutcome:invalid:undefined", { expectedObserved: null }),
    };
    check("RB-163", "EXT-R15-06 commitOutcome null/undefined — NOT_STARTED 환원 금지·커밋 불명확 상태로 fail-closed(commitOutcome=COMMIT_OUTCOME_UNKNOWN·databaseChanged/databaseOperationSucceeded/commitConfirmed=null·권한 전부 false·재대조/개입 요구·rc 0 금지 1 강제·DB 무변경)",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
  }

  /* ── RB-164: commitOutcome 빈 문자열 (a) · 공백 문자열 (b) ── */
  {
    const cases = {
      empty: await runDamagedCommitCase("commit-outcome-empty-string", "commitOutcome:invalid:empty-string", { expectedObserved: "" }),
      whitespace: await runDamagedCommitCase("commit-outcome-whitespace-string", "commitOutcome:invalid:whitespace-string", { expectedObserved: " " }),
    };
    check("RB-164", "EXT-R15-06 commitOutcome 빈 문자열·공백 문자열 — 손상 상태로 취급(NOT_STARTED 아님·COMMIT_OUTCOME_UNKNOWN·databaseChanged=null·권한 false·재대조/개입 요구·rc 1 강제·원관측값 보존)",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
  }

  /* ── RB-165: commitOutcome 타입 손상 (0·false·빈 배열·객체) ── */
  {
    const cases = {
      zero: await runDamagedCommitCase("commit-outcome-zero", "commitOutcome:invalid:number:0", { expectedObserved: 0 }),
      false: await runDamagedCommitCase("commit-outcome-false", "commitOutcome:invalid:boolean:false", { expectedObserved: false }),
      emptyArray: await runDamagedCommitCase("commit-outcome-empty-array", "commitOutcome:invalid:array", { expectedObserved: "array[0]" }),
      object: await runDamagedCommitCase("commit-outcome-object", "commitOutcome:invalid:object", { expectedObserved: "object" }),
    };
    check("RB-165", "EXT-R15-06 commitOutcome 타입 손상(0·false·빈 배열·객체) — NOT_STARTED 환원 금지·COMMIT_OUTCOME_UNKNOWN·databaseChanged=null·권한 false·재대조/개입 요구·rc 1 강제",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
  }

  /* ── RB-166: commitOutcome 키 누락 (a) · 누락 + 실제 변경 사실 충돌 (b) ── */
  {
    const cases = {
      missing: await runDamagedCommitCase("commit-outcome-missing", "commitOutcome:invalid:missing", { expectedObserved: null }),
      missingWithCommitFacts: await (async () => {
        // 누락 + databaseChanged=true·databaseOperationSucceeded=true·commitConfirmed=true → 미시작으로 환원 금지·변경사실 false 보정 금지
        await resetTable();
        await seedV3Single("RB166");
        const run = await runGuard(["--mode", "check"], { ROLLBACK_GUARD_TEST_FAULT: "state-contract-corrupt:commit-outcome-missing-with-commit-facts" });
        const j = run.json || {};
        const v = j.stateContractViolations ?? [];
        const postPass = run.code === 2 && j.stateContractValid === false
          && j.stateContractEnforcedExitCode === undefined && j.exitCode === 2
          && v.some((x) => String(x).includes("commitOutcome:invalid:missing"))
          && v.some((x) => String(x).includes("databaseChanged:must-be-null-when-commit-unknown"))
          && v.some((x) => String(x).includes("databaseOperationSucceeded:must-be-null-when-commit-unknown"))
          && v.some((x) => String(x).includes("commitConfirmed:contradicts-commitOutcome"))
          && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.commitOutcomeObserved === null && j.commitOutcomeInvalidKind === "missing"
          && j.databaseChanged === null && j.databaseOperationSucceeded === null && j.commitConfirmed === null
          && j.legacyCodeStartAllowed === false && j.rollbackAllowed === false && j.operationalCutoverPrerequisitesMet === false
          && j.reconciliationRequired === true && j.operatorInterventionRequired === true;
        const prePass = run.code === 2 && j.stateContractValid === true && j.commitOutcome === "NOT_STARTED";
        return { pass: PHASE === "post" ? postPass : prePass, code: run.code, commitOutcome: j.commitOutcome ?? null,
          databaseChanged: j.databaseChanged ?? null, databaseOperationSucceeded: j.databaseOperationSucceeded ?? null,
          commitConfirmed: j.commitConfirmed ?? null, violations: v };
      })(),
    };
    check("RB-166", "EXT-R15-06 commitOutcome 키 누락·누락+실제 변경 사실(databaseChanged=true·databaseOperationSucceeded=true·commitConfirmed=true) 충돌 — 미시작으로 추정하지 않음·COMMIT_OUTCOME_UNKNOWN·databaseChanged=null(false 보정 금지)·권한 false·재대조/개입 요구·rc 0 금지",
      Object.values(cases).every((c) => c.pass === true), { phase: PHASE, cases });
  }

  /* ── RB-167: COMMIT 완료 뒤 결과 계약 손상 — 실제 DB 변경을 부정하지 않는다 ── */
  {
    await seedV3Pair("RB167");
    const backup = freshPath("rb-167.json");
    const run = await runGuard(["--mode", "downgrade", "--backup", backup], { ROLLBACK_GUARD_TEST_FAULT: "state-contract-corrupt:commit-outcome-null-with-commit-facts" });
    const j = run.json || {};
    const v = j.stateContractViolations ?? [];
    const envLeft = await envelopeCount();
    const backupJson = readJsonIfExists(backup);
    const recJson = readJsonIfExists(`${backup}.committed.json`);
    const chkAfter = await runGuard(["--mode", "check"]);
    const postPass = run.code === 1 && j.stateContractValid === false
      && j.stateContractEnforcedExitCode === 1 && j.stateContractOriginalExitCode === 0
      && v.some((x) => String(x).includes("commitOutcome:invalid:null"))
      && v.some((x) => String(x).includes("databaseChanged:must-be-null-when-commit-unknown"))
      && v.some((x) => String(x).includes("databaseOperationSucceeded:must-be-null-when-commit-unknown"))
      && j.commitOutcome === "COMMIT_OUTCOME_UNKNOWN" && j.commitOutcomeObserved === null
      && j.databaseChanged === null && j.databaseOperationSucceeded === null && j.commitConfirmed === null
      && j.reconciliationRequired === true && j.operatorInterventionRequired === true
      && j.legacyCodeStartAllowed === false && j.rollbackAllowed === false && j.operationalCutoverPrerequisitesMet === false
      && envLeft === 0 // 실제 DB 에는 COMMIT 이 반영됐다 — 출력은 이를 부정(false)하지 않고 null+재대조로 보존한다.
      && backupJson !== null && backupJson.runId === j.runId
      && recJson !== null && recJson.commitOutcome === "COMMITTED" && recJson.runId === j.runId
      && JSON.stringify(recJson.downgradedIds ?? []) === JSON.stringify([1, 2])
      && chkAfter.code === 0 && chkAfter.json?.observedEnvelopeCount === 0
      && j.runId === j.resultDelivery?.runId && uuidRe.test(j.runId ?? "");
    // pre(r15b-1): 토큰 미지원 → 정상 rc 0 COMMITTED. 결함(COMMIT 사실과 충돌하는 손상 상태가 NOT_STARTED·databaseChanged=false 로 환원)은 probe 로 증명.
    const prePass = run.code === 0 && j.commitOutcome === "COMMITTED" && j.dbChanged === 2 && envLeft === 0;
    check("RB-167", "EXT-R15-06 COMMIT 완료 뒤 결과 계약 손상(commitOutcome null + databaseChanged=true·databaseOperationSucceeded=true·commitConfirmed=true) — COMMIT_OUTCOME_UNKNOWN·databaseChanged=null(변경 사실 부정 금지)·databaseOperationSucceeded=null·권한 false·재대조/개입 요구·rc 0 금지(1 강제)·실제 DB COMMITTED(봉투 0)·백업/완료 기록 runId 동일·이후 읽기 전용 check rc 0",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: run.code, commitOutcome: j.commitOutcome ?? null, databaseChanged: j.databaseChanged ?? null,
        dbChanged: j.dbChanged ?? null, envLeft, violations: v, backupRunId: backupJson?.runId ?? null, recordRunId: recJson?.runId ?? null });
    await resetTable();
  }

  /* ══════════ RB-168~172 — EXT-R15-07 원자적 최종 갱신·선기록 제거 ══════════ */
  async function runFinalizeFaultCase(fault, opts = {}) {
    await seedV3Single(`RBF${fault.replace(/[^a-z0-9]/gi, "").slice(-8)}`);
    const fb = freshPath(opts.fbName || `rb-${fault}.fallback.json`);
    const extra = { ROLLBACK_GUARD_TEST_FAULT: fault, ...(opts.extraEnv || {}) };
    const r = opts.stderrOk
      ? await runGuardStdoutFull(["--mode", "check"], extra, fb)
      : await runGuardAllFull(["--mode", "check"], extra, fb);
    const fbText = readTextIfExists(fb);
    let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
    const rd = fbJson?.resultDelivery ?? {};
    const receipt = receiptOf(rd);
    const receiptText = readTextIfExists(rd.finalizationReceiptPath);
    const tempPath = receipt?.finalize?.tempPath ?? null;
    return { r, fb, fbText, fbJson, rd, receipt, receiptText, tempPath,
      tempLeft: tempPath ? existsSync(tempPath) : null, marker: markerOf(r.stderr || ""),
      fileSha: fbText !== null ? sha256Hex(fbText) : null };
  }

  /* ── RB-168: fallback 최초 완료 후 최종 부분 쓰기 실패(ENOSPC) → 1단계 스냅샷 온전 보존 ── */
  {
    const c = await runFinalizeFaultCase("result-finalize-write-enospc", { fbName: "rb-168.fallback.json" });
    const { r, fbJson, rd, receipt, fbText, tempLeft, fb } = c;
    const postPass = r.code === 2 && fbJson !== null && fbText !== null
      && rd.snapshotPhase === "PROVISIONAL_BEFORE_VERIFICATION"
      && fbJson.nonLegacyRows?.length === 1 && stateOk(fbJson)
      && rd.stderrWritten === null && rd.delivered === null // 1단계 PENDING 스냅샷 그대로 — 최종 관찰 선기록 없음
      && rd.fallbackFinalized === undefined && rd.finalizationSelfCertified === false
      && rd.stdoutWritten === false && rd.stdoutError === "ENOSPC"
      && receipt !== null && receipt.finalize?.replaced === false && receipt.finalize?.error === "ENOSPC"
      && receipt.finalize?.errorStage === "TEMP_WRITE" && receipt.finalize?.tempPathCleaned === true
      && receipt.snapshotObservation?.disk?.replacementObserved === false
      && receipt.snapshotObservation?.disk?.readbackStatus === "NOT_ATTEMPTED" && receipt.snapshotObservation?.disk?.observedSha256 === null
      && receipt.snapshotObservation?.intended?.sha256 !== c.fileSha
      && receipt.snapshotObservation?.provisional?.expectedSha256 === c.fileSha
      && receipt.snapshotObservation?.provisional?.observedSha256 === c.fileSha
      && receipt.snapshotObservation?.provisional?.readbackStatus === "MATCH"
      && receipt.identityChecks?.initialTargetIdentity === "MATCHED" && receipt.identityChecks?.preReplaceTargetIdentity === "NOT_ATTEMPTED"
      && receipt.runId === fbJson.runId && receipt.delivery?.runId === fbJson.runId
      && tempLeft === false && leftoverTempFiles().length === 0;
    // pre(r15b-1): 신규 토큰 미지원 → 최종화가 제자리 쓰기로 '성공'하고 파일은 FINAL_AFTER_DELIVERY + fallbackFinalized:true(선기록)·receipt 없음.
    const prePass = r.code === 2 && fbJson !== null
      && fbJson.resultDelivery?.snapshotPhase === "FINAL_AFTER_DELIVERY"
      && fbJson.resultDelivery?.fallbackFinalized === true
      && fbJson.resultDelivery?.finalizationReceiptPath === undefined;
    check("RB-168", "EXT-R15-07 fallback 최초 완료 후 최종 부분 쓰기 실패(임시 파일 쓰기 ENOSPC 주입) — rename 전 실패로 1단계 PENDING 스냅샷이 혼합 손상 없이 온전히 보존(파싱 가능·비즈니스 결과 유지)·임시 파일 정리·receipt 에 사후 관찰(replaced=false·error=ENOSPC·errorStage=TEMP_WRITE·snapshotNowOnDiskSha256=파일 sha)·rc 2 유지",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, snapshotPhase: rd.snapshotPhase ?? null, receiptFinalize: receipt?.finalize ?? null,
        receiptSnapshot: receipt ? { disk: receipt.snapshotObservation?.disk ?? null, provisional: receipt.snapshotObservation?.provisional ?? null,
          identityChecks: { initial: receipt.identityChecks?.initialTargetIdentity ?? null, preReplace: receipt.identityChecks?.preReplaceTargetIdentity ?? null } } : null,
        tempLeft, leftover: leftoverTempFiles(), fbJsonKeys: fbJson ? Object.keys(fbJson).length : null });
    await resetTable();
  }

  /* ── RB-169: fallback 최종 동기화 실패 (a) 임시 파일 fsync 실패 (b) 교체 후 디렉터리 fsync 실패 ── */
  {
    const cases = {};
    {
      const c = await runFinalizeFaultCase("result-finalize-fsync-fail", { fbName: "rb-169a.fallback.json" });
      const { r, fbJson, rd, receipt, fbText, tempLeft } = c;
      const ok = r.code === 2 && fbJson !== null
        && rd.snapshotPhase === "PROVISIONAL_BEFORE_VERIFICATION" && stateOk(fbJson) && fbJson.nonLegacyRows?.length === 1
        && rd.fallbackFinalized === undefined && rd.finalizationSelfCertified === false
        && receipt !== null && receipt.finalize?.replaced === false && receipt.finalize?.error === "EIO"
        && receipt.finalize?.errorStage === "TEMP_FSYNC" && receipt.finalize?.fileSynced === false
        && receipt.finalize?.tempPathCleaned === true && receipt.snapshotObservation?.disk?.replacementObserved === false
        && receipt.snapshotObservation?.disk?.readbackStatus === "NOT_ATTEMPTED" && receipt.snapshotObservation?.disk?.observedSha256 === null
        && receipt.snapshotObservation?.provisional?.observedSha256 === c.fileSha
        && receipt.snapshotObservation?.provisional?.readbackStatus === "MATCH" && tempLeft === false;
      cases.tempFsyncFail = { pass: PHASE === "post" ? ok : (r.code === 2 && fbJson?.resultDelivery?.fallbackFinalized === true),
        code: r.code, snapshotPhase: rd.snapshotPhase ?? null, receiptFinalize: receipt?.finalize ?? null, tempLeft };
    }
    {
      const c = await runFinalizeFaultCase("result-finalize-dirfsync-fail", { fbName: "rb-169b.fallback.json" });
      const { r, fbJson, rd, receipt, marker, tempLeft } = c;
      const ok = r.code === 2 && fbJson !== null
        && rd.snapshotPhase === "FINAL_AFTER_DELIVERY" && stateOk(fbJson) && fbJson.nonLegacyRows?.length === 1
        && rd.fallbackFinalized === undefined && rd.finalizationSelfCertified === false && rd.finalizationPendingExternalConfirmation === true
        && receipt !== null && receipt.finalize?.replaced === true && receipt.finalize?.directorySyncedAfterReplace === false
        && receipt.finalize?.directorySyncError === "EIO" && receipt.finalize?.postReplaceReadbackVerified === true
        && receipt.snapshotObservation?.disk?.replacementObserved === true && receipt.snapshotObservation?.disk?.readbackStatus === "MATCH"
        && receipt.snapshotObservation?.disk?.observedSha256 === c.fileSha && receipt.snapshotObservation?.intended?.sha256 === c.fileSha
        && receipt.durability?.directoryFsyncAfterReplaceCompleted === false
        && receipt.completionObservation?.finalSnapshotDurability === "NOT_CONFIRMED_DIRECTORY_FSYNC_FAILED_OR_SKIPPED"
        && tempLeft === false;
      cases.dirFsyncAfterReplaceFail = { pass: PHASE === "post" ? ok : (r.code === 2 && fbJson?.resultDelivery?.fallbackFinalized === true),
        code: r.code, snapshotPhase: rd.snapshotPhase ?? null, receiptFinalize: receipt?.finalize ?? null,
        completion: receipt?.completionObservation?.finalSnapshotDurability ?? null, marker: marker.slice(0, 300) };
    }
    check("RB-169", "EXT-R15-07 fallback 최종 동기화 실패 — (a) 임시 파일 fsync EIO → rename 전 중단·1단계 PENDING 스냅샷 보존·임시 파일 정리·receipt(replaced=false·errorStage=TEMP_FSYNC) (b) 교체 후 디렉터리 fsync EIO → 새 스냅샷은 온전(재읽기 일치)하되 receipt.finalize.directorySyncedAfterReplace=false·finalSnapshotDurability=NOT_CONFIRMED…·최종 스냅샷은 자기 내구성을 주장하지 않음",
      Object.values(cases).every((x) => x.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-170: fallback 최종 재읽기 불일치 (a) rename 전 임시 파일 재읽기 불일치 (b) 교체 후 재읽기 불일치 ── */
  {
    const cases = {};
    {
      const c = await runFinalizeFaultCase("result-finalize-readback-mismatch", { fbName: "rb-170a.fallback.json" });
      const { r, fbJson, rd, receipt, tempLeft } = c;
      const ok = r.code === 2 && fbJson !== null
        && rd.snapshotPhase === "PROVISIONAL_BEFORE_VERIFICATION" && stateOk(fbJson) && fbJson.nonLegacyRows?.length === 1
        && receipt !== null && receipt.finalize?.replaced === false && receipt.finalize?.error === "FALLBACK_READBACK_MISMATCH"
        && receipt.finalize?.errorStage === "TEMP_READBACK" && receipt.finalize?.readbackVerified === false
        && receipt.finalize?.tempPathCleaned === true && receipt.snapshotObservation?.disk?.replacementObserved === false
        && receipt.snapshotObservation?.disk?.readbackStatus === "NOT_ATTEMPTED" && receipt.snapshotObservation?.disk?.observedSha256 === null
        && receipt.snapshotObservation?.provisional?.observedSha256 === c.fileSha
        && receipt.snapshotObservation?.provisional?.readbackStatus === "MATCH" && tempLeft === false;
      cases.tempReadbackMismatch = { pass: PHASE === "post" ? ok : (r.code === 2 && fbJson?.resultDelivery?.fallbackFinalized === true),
        code: r.code, snapshotPhase: rd.snapshotPhase ?? null, receiptFinalize: receipt?.finalize ?? null, tempLeft };
    }
    {
      const c = await runFinalizeFaultCase("result-finalize-postreadback-mismatch", { fbName: "rb-170b.fallback.json" });
      const { r, fbJson, rd, receipt } = c;
      const ok = r.code === 2 && fbJson !== null
        && rd.snapshotPhase === "FINAL_AFTER_DELIVERY" && stateOk(fbJson) && fbJson.nonLegacyRows?.length === 1
        && receipt !== null && receipt.finalize?.replaced === true && receipt.finalize?.postReplaceReadbackVerified === false
        && receipt.finalize?.error === "FALLBACK_POST_REPLACE_READBACK_MISMATCH" && receipt.finalize?.errorStage === "POST_REPLACE_READBACK"
        && receipt.snapshotObservation?.disk?.replacementObserved === true && receipt.snapshotObservation?.disk?.readbackStatus === "MISMATCH"
        && receipt.snapshotObservation?.disk?.observedSha256 !== null
        && receipt.snapshotObservation?.disk?.observedSha256 !== receipt.snapshotObservation?.intended?.sha256
        && receipt.snapshotObservation?.intended?.sha256 === c.fileSha;
      cases.postReplaceReadbackMismatch = { pass: PHASE === "post" ? ok : (r.code === 2 && fbJson?.resultDelivery?.fallbackFinalized === true),
        code: r.code, snapshotPhase: rd.snapshotPhase ?? null, receiptFinalize: receipt?.finalize ?? null };
    }
    check("RB-170", "EXT-R15-07 fallback 최종 재읽기 불일치 — (a) rename 전 임시 파일 재읽기 불일치 → 교체 중단·1단계 PENDING 스냅샷 보존·임시 파일 정리·receipt(replaced=false·errorStage=TEMP_READBACK) (b) 교체 후 재읽기 불일치 → replaced=true 이나 postReplaceReadbackVerified=false·errorStage=POST_REPLACE_READBACK 를 receipt 에 사후 기록",
      Object.values(cases).every((x) => x.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-171: 최종 파일 크기 조정 실패(임시 파일 ftruncate 주입) ── */
  {
    const c = await runFinalizeFaultCase("result-finalize-truncate-fail", { fbName: "rb-171.fallback.json" });
    const { r, fbJson, rd, receipt, tempLeft } = c;
    const postPass = r.code === 2 && fbJson !== null
      && rd.snapshotPhase === "PROVISIONAL_BEFORE_VERIFICATION" && stateOk(fbJson) && fbJson.nonLegacyRows?.length === 1
      && receipt !== null && receipt.finalize?.replaced === false && receipt.finalize?.error === "EIO"
      && receipt.finalize?.errorStage === "TEMP_TRUNCATE" && receipt.finalize?.truncateVerified === false
      && receipt.finalize?.tempPathCleaned === true && receipt.snapshotObservation?.disk?.replacementObserved === false
      && receipt.snapshotObservation?.disk?.readbackStatus === "NOT_ATTEMPTED" && receipt.snapshotObservation?.disk?.observedSha256 === null
      && receipt.snapshotObservation?.provisional?.observedSha256 === c.fileSha
      && receipt.snapshotObservation?.provisional?.readbackStatus === "MATCH" && tempLeft === false;
    // pre(r15b-1): ftruncateSync 오류를 try/catch 로 무시하고 최종 성공을 선기록한다 — 크기 조정 실패가 관찰되지 않는다.
    const prePass = r.code === 2 && fbJson !== null && fbJson.resultDelivery?.fallbackFinalized === true
      && fbJson.resultDelivery?.finalizationReceiptPath === undefined;
    check("RB-171", "EXT-R15-07 최종 파일 크기 조정 실패(임시 파일 ftruncate EIO 주입) — rename 전 중단·1단계 PENDING 스냅샷 보존·임시 파일 정리·receipt(replaced=false·errorStage=TEMP_TRUNCATE·truncateVerified=false)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, snapshotPhase: rd.snapshotPhase ?? null, receiptFinalize: receipt?.finalize ?? null, tempLeft });
    await resetTable();
  }

  /* ── RB-172: stdout·stderr 실패 및 최종화 실패 동시 발생 ── */
  {
    const c = await runFinalizeFaultCase("result-finalize-rename-fail", { fbName: "rb-172.fallback.json" });
    const { r, fbJson, rd, receipt, fbText, tempLeft, tempPath } = c;
    const postPass = r.code === 2 && fbJson !== null && fbText !== null
      && rd.snapshotPhase === "PROVISIONAL_BEFORE_VERIFICATION" && stateOk(fbJson) && fbJson.nonLegacyRows?.length === 1
      && rd.stdoutWritten === false && rd.stderrWritten === null // stdout/stderr 모두 실패, 1단계 보존
      && rd.fallbackFinalized === undefined && rd.finalizationSelfCertified === false
      && receipt !== null && receipt.finalize?.replaced === false && receipt.finalize?.error === "EIO"
      && receipt.finalize?.errorStage === "RENAME_ATOMIC_REPLACE" && receipt.finalize?.renameAttempted === true
      && receipt.finalize?.tempPathCleaned === true && receipt.snapshotObservation?.disk?.replacementObserved === false
      && receipt.snapshotObservation?.disk?.readbackStatus === "NOT_ATTEMPTED" && receipt.snapshotObservation?.disk?.observedSha256 === null
      && receipt.snapshotObservation?.provisional?.observedSha256 === c.fileSha
      && receipt.snapshotObservation?.provisional?.readbackStatus === "MATCH"
      && receipt.runId === fbJson.runId && receipt.delivery?.runId === fbJson.runId
      && receipt.completionObservation?.delivered === true && receipt.completionObservation?.deadlineStatus === "WITHIN_BUDGET"
      && tempLeft === false && leftoverTempFiles().length === 0;
    const prePass = r.code === 2 && fbJson !== null && fbJson.resultDelivery?.fallbackFinalized === true
      && fbJson.resultDelivery?.finalizationReceiptPath === undefined;
    check("RB-172", "EXT-R15-07 stdout·stderr 실패 및 최종화(rename) 실패 동시 발생 — 원래 비정상 rc 2 보존·1단계 PENDING 스냅샷이 유효 JSON 으로 보존(파싱 가능·비즈니스 결과 유지)·receipt(replaced=false·errorStage=RENAME_ATOMIC_REPLACE)·임시 파일 정리·runId 일치·잔여 임시 파일 0",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, snapshotPhase: rd.snapshotPhase ?? null, receiptFinalize: receipt?.finalize ?? null,
        tempLeft, leftover: leftoverTempFiles(), snapshotParseable: fbJson !== null });
    await resetTable();
  }

  /* ══════════ RB-173~177 — EXT-R15-08 마감·관측·종료코드·runId ══════════ */

  /* ── RB-173: 최종 완전 쓰기 직후 마감 초과 (stdout 단일 쓰기가 stdout 하위 마감 이후 완료) ── */
  {
    const BUDGET = 600;
    await seedV3Single("RB173");
    const fb = freshPath("rb-173.fallback.json");
    // stdout 쓰기 한 번에 delay 340ms: stdout 하위 마감(300ms) 이후·전체 예산(600ms) 이전 완료 → "마감 전 쓰기 시작, 마감 후 쓰기 완료" 반례.
    const run = await runGuard(["--mode", "check"], {
      ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS: String(BUDGET),
      ROLLBACK_GUARD_TEST_FAULT: "result-fd1-write-delay:340",
    }, { fallbackPath: fb });
    const stdoutJson = run.json;
    const srd = stdoutJson?.resultDelivery ?? {};
    const fbText = readTextIfExists(fb);
    let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
    const rd = fbJson?.resultDelivery ?? {};
    const receipt = receiptOf(rd);
    const wroteCompletedAt = rd.stdoutWriteCompletedAt ? Date.parse(rd.stdoutWriteCompletedAt) : null;
    const stdoutDeadlineAbs = rd.deliveryStartedAt ? Date.parse(rd.deliveryStartedAt) + rd.stdoutDeadlineMs : null;
    const postPass = run.code === 2 && stdoutJson !== null
      && srd.deliveryElapsedMs === null && srd.deliveryDeadlineExceeded === null && srd.completedAt === null
      && srd.totalDeliveryElapsedMs === null && srd.deadlineStatus === "UNKNOWN_AT_STDOUT_SNAPSHOT"
      && typeof srd.elapsedUntilSnapshotMs === "number" && typeof srd.snapshotAt === "string" && typeof srd.deliveryStartedAt === "string"
      && fbJson !== null && rd.snapshotPhase === "FINAL_AFTER_DELIVERY" && stateOk(fbJson)
      && rd.stdoutWritten === false && rd.stdoutError === "DELIVERY_TIMEOUT"
      && rd.stdoutCompletedAfterDeadline === true && rd.stdoutWriteStage === "FULL_WRITE_COMPLETED_AFTER_DEADLINE"
      && typeof rd.stdoutBytesWritten === "number" && rd.stdoutBytesExpected === rd.stdoutBytesWritten
      && rd.stdoutBytesWritten === Buffer.byteLength(run.stdout, "utf8")
      && wroteCompletedAt !== null && stdoutDeadlineAbs !== null && wroteCompletedAt >= stdoutDeadlineAbs
      && rd.stderrWritten === true && rd.stderrDelivery === "DELIVERED" && rd.delivered === true && rd.exitCode === 2
      && rd.fallbackFinalized === undefined && rd.finalizationSelfCertified === false
      && receipt !== null && receipt.finalize?.replaced === true && receipt.finalize?.postReplaceReadbackVerified === true
      && receipt.completionObservation?.totalDeliveryElapsedMs <= BUDGET + 200
      && run.elapsedMs <= BUDGET + 600;
    // pre(r15b-1): 토큰 미지원·마지막 쓰기 완료 시각 검사 없음 → stdout 정상 성공 JSON 에 deliveryElapsedMs:0·deliveryDeadlineExceeded:false 선기록.
    const prePass = run.code === 2 && stdoutJson !== null && stdoutJson.resultDelivery?.deliveryElapsedMs === 0
      && stdoutJson.resultDelivery?.deliveryDeadlineExceeded === false
      && stdoutJson.resultDelivery?.completedAt === undefined;
    check("RB-173", "EXT-R15-08 최종 완전 쓰기 직후 마감 초과(stdout 단일 쓰기 지연 340ms·예산 600ms·stdout 하위 마감 300ms) — 마지막 쓰기가 마감 이후 완료된 사실을 검출(FULL_WRITE_COMPLETED_AFTER_DEADLINE·stdoutCompletedAfterDeadline=true·stdoutBytesWritten=기대 바이트)·stdout 1차 JSON 은 완료 미관측 필드를 null/UNKNOWN 으로 유지·fallback 최종 스냅샷·receipt 원자 교체·rc 2 보존",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: run.code, elapsedMs: run.elapsedMs, stdoutRd: srd, stdoutWritten: rd.stdoutBytesWritten ?? null,
        stdoutExpected: rd.stdoutBytesExpected ?? null, stdoutReceivedBytes: Buffer.byteLength(run.stdout, "utf8"),
        stdoutWriteCompletedAt: rd.stdoutWriteCompletedAt ?? null, stdoutDeadlineAbs: stdoutDeadlineAbs ?? null,
        fbStdout: { stdoutError: rd.stdoutError ?? null, stage: rd.stdoutWriteStage ?? null, after: rd.stdoutCompletedAfterDeadline ?? null },
        receiptReplaced: receipt?.finalize?.replaced ?? null, receiptCompletion: receipt?.completionObservation ?? null });
    await resetTable();
  }

  /* ── RB-174: 동기화 중 마감 초과 (a) 최종화 임시 fsync 지연 (b) 1단계 fsync 지연 ── */
  {
    const BUDGET = 600;
    const cases = {};
    {
      await seedV3Single("RB174A");
      const fb = freshPath("rb-174a.fallback.json");
      const r = await runGuardAllFull(["--mode", "check"],
        { ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS: String(BUDGET), ROLLBACK_GUARD_TEST_FAULT: "result-finalize-fsync-delay:700" }, fb);
      const fbText = readTextIfExists(fb);
      let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
      const rd = fbJson?.resultDelivery ?? {};
      const receipt = receiptOf(rd);
      const tempLeft = receipt?.finalize?.tempPath ? existsSync(receipt.finalize.tempPath) : null;
      const ok = r.code === 2 && fbJson !== null && rd.snapshotPhase === "PROVISIONAL_BEFORE_VERIFICATION"
        && stateOk(fbJson) && fbJson.nonLegacyRows?.length === 1
        && rd.fallbackFinalized === undefined && rd.finalizationSelfCertified === false
        && receipt !== null && receipt.finalize?.replaced === false && receipt.finalize?.error === "DELIVERY_TIMEOUT"
        && receipt.finalize?.errorStage === "TEMP_FSYNC" && receipt.finalize?.deadlineExceededDuring === "TEMP_FSYNC"
        && receipt.finalize?.fileSynced === true && receipt.finalize?.tempPathCleaned === true
        && receipt.snapshotObservation?.disk?.replacementObserved === false && receipt.snapshotObservation?.disk?.readbackStatus === "NOT_ATTEMPTED"
        && receipt.snapshotObservation?.provisional?.observedSha256 === sha256Hex(fbText) && receipt.snapshotObservation?.provisional?.readbackStatus === "MATCH"
        && receipt.completionObservation?.deadlineStatus === "EXCEEDED"
        && receipt.completionObservation?.deliveryDeadlineExceededAtCompletion === true
        && receipt.completionObservation?.totalDeliveryElapsedMs >= BUDGET
        && tempLeft === false && r.elapsedMs <= BUDGET + 1000 + 700;
      cases.finalizeTempFsyncSlow = { pass: PHASE === "post" ? ok : (r.code === 2 && fbJson?.resultDelivery?.fallbackFinalized === true),
        code: r.code, elapsedMs: r.elapsedMs, snapshotPhase: rd.snapshotPhase ?? null,
        receiptFinalize: receipt?.finalize ?? null, completion: receipt?.completionObservation ?? null, tempLeft };
    }
    {
      await seedV3Single("RB174B");
      const fb = freshPath("rb-174b.fallback.json");
      const r = await runGuardAllFull(["--mode", "check"],
        { ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS: String(BUDGET), ROLLBACK_GUARD_TEST_FAULT: "result-fallback-fsync-delay:700" }, fb);
      const fbText = readTextIfExists(fb);
      let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
      const rd = fbJson?.resultDelivery ?? {};
      const receipt = receiptOf(rd);
      const ok = r.code === 2 && fbJson !== null && rd.snapshotPhase === "PROVISIONAL_BEFORE_VERIFICATION"
        && stateOk(fbJson) && fbJson.nonLegacyRows?.length === 1
        && receipt !== null && receipt.finalize?.replaced === false
        && (receipt.finalize?.deadlineExceededDuring === "BEFORE_ENTRY" || receipt.finalize?.deadlineExceededDuring === "BEFORE_RENAME")
        && receipt.delivery?.fallbackDeadlineExceededDuringStage === "FILE_FSYNC"
        && receipt.completionObservation?.deadlineStatus === "EXCEEDED"
        && receipt.completionObservation?.totalDeliveryElapsedMs >= BUDGET
        && receipt.snapshotObservation?.disk?.replacementObserved === false && receipt.snapshotObservation?.disk?.readbackStatus === "NOT_ATTEMPTED"
        && receipt.snapshotObservation?.provisional?.observedSha256 === sha256Hex(fbText) && receipt.snapshotObservation?.provisional?.readbackStatus === "MATCH"
        && receipt.delivery?.stderrWritten === false && receipt.delivery?.stderrWriteStage === "PRE_WRITE_ENTRY_BEFORE_DEADLINE_CHECK"
        && r.elapsedMs <= BUDGET + 1000 + 700;
      cases.stage1FsyncSlow = { pass: PHASE === "post" ? ok : (r.code === 2 && fbJson?.resultDelivery?.fallbackFinalized === true),
        code: r.code, elapsedMs: r.elapsedMs, snapshotPhase: rd.snapshotPhase ?? null,
        stage1Exceeded: receipt?.delivery?.fallbackDeadlineExceededDuringStage ?? null,
        finalizeDeadlineExceeded: receipt?.finalize?.deadlineExceededDuring ?? null,
        stderr: { written: receipt?.delivery?.stderrWritten ?? null, stage: receipt?.delivery?.stderrWriteStage ?? null },
        completion: receipt?.completionObservation ?? null };
    }
    check("RB-174", "EXT-R15-08 동기화 중 마감 초과 — (a) 최종화 임시 파일 fsync 가 마감을 넘겨 완료(700ms 지연·예산 600ms) → rename 진입 금지·1단계 PENDING 스냅샷 보존·receipt(deadlineExceededDuring=TEMP_FSYNC·replaced=false·deadlineStatus=EXCEEDED) (b) 1단계 fsync 지연 → 진행 중 스냅샷 완료 후 새 단계(stderr 쓰기·최종화) 진입 금지·receipt 에 초과 관찰·rc 2 보존·유예 안 종료",
      Object.values(cases).every((x) => x.pass === true), { phase: PHASE, budgetMs: BUDGET, cases });
    await resetTable();
  }

  /* ── RB-175: 전달 경과시간과 외부 관측값 비교 ── */
  {
    const cases = {};
    // (a) stdout 정상 성공 — stdout 1차 JSON 은 완료 미관측 필드를 null/UNKNOWN 으로 두고 실측 snapshotAt·elapsedUntilSnapshotMs 만 기록.
    {
      await seedV3Single("RB175A");
      const r = await runGuard(["--mode", "check"]);
      const j = r.json || {};
      const rd = j.resultDelivery ?? {};
      const startedMs = Date.parse(rd.deliveryStartedAt);
      const snapshotMs = Date.parse(rd.snapshotAt);
      const ok = r.code === 2 && j !== null
        && rd.deliveryElapsedMs === null && rd.deliveryDeadlineExceeded === null
        && rd.completedAt === null && rd.totalDeliveryElapsedMs === null
        && rd.deadlineStatus === "UNKNOWN_AT_STDOUT_SNAPSHOT"
        && rd.completionObservation === "NOT_OBSERVABLE_BEFORE_STDOUT_WRITE_COMPLETES"
        && Number.isFinite(startedMs) && Number.isFinite(snapshotMs)
        && rd.elapsedUntilSnapshotMs === snapshotMs - startedMs
        && rd.elapsedUntilSnapshotMs >= 0
        && r.elapsedMs >= rd.elapsedUntilSnapshotMs - 5 && r.elapsedMs <= 30000
        && stateOk(j);
      cases.stdoutSuccess = { pass: PHASE === "post" ? ok : (r.code === 2 && j.resultDelivery?.deliveryElapsedMs === 0 && j.resultDelivery?.deliveryDeadlineExceeded === false),
        code: r.code, elapsedUntilSnapshotMs: rd.elapsedUntilSnapshotMs ?? null, externalElapsedMs: r.elapsedMs,
        deadlineStatus: rd.deadlineStatus ?? null, completedAt: rd.completedAt ?? null, totalDeliveryElapsedMs: rd.totalDeliveryElapsedMs ?? null };
    }
    // (b) fallback 경로 — receipt 의 completedAt·totalDeliveryElapsedMs 가 실측이며 외부 관측(프로세스 시작→종료)과 모순되지 않는다.
    {
      await seedV3Single("RB175B");
      const fb = freshPath("rb-175b.fallback.json");
      const r = await runGuardAllFull(["--mode", "check"], {}, fb);
      const fbText = readTextIfExists(fb);
      let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
      const rd = fbJson?.resultDelivery ?? {};
      const receipt = receiptOf(rd);
      const startedMs = Date.parse(rd.deliveryStartedAt);
      const completedMs = receipt ? Date.parse(receipt.completionObservation?.completedAt) : NaN;
      const total = receipt?.completionObservation?.totalDeliveryElapsedMs;
      // EXT-R16-M04: 기능 계약(시각 관계·합계·상태 일치)과 성능 임계값(최종화 100ms)을 분리한다 — 기대 완화가 아니다.
      const finalizationMs = typeof rd.deliveryElapsedMs === "number" ? total - rd.deliveryElapsedMs : null;
      const functionalContract = r.code === 2 && fbJson !== null && receipt !== null
        && receipt.completionObservation?.completedAt === new Date(completedMs).toISOString()
        && total === completedMs - startedMs
        && rd.elapsedUntilSnapshotMs <= total
        && total <= r.elapsedMs && r.elapsedMs - total <= 800
        && Date.parse(receipt.receiptAssembledAt) >= completedMs
        && receipt.completionObservation?.deadlineStatus === "WITHIN_BUDGET"
        && receipt.completionObservation?.deliveryDeadlineExceededAtCompletion === false
        && receipt.completionObservation?.finalizationObservation?.finalizationElapsedMs === finalizationMs
        && receipt.finalize?.replaced === true && receipt.snapshotObservation?.disk?.readbackStatus === "MATCH";
      const performanceThresholdSatisfied = finalizationMs !== null && finalizationMs <= 100;
      const ok = functionalContract;
      // final snapshot 자신은 완료 미관측(null)을 유지한다 — 완료 관측은 receipt 에만 있다.
      const snapshotSelfNull = rd.completedAt === null && rd.totalDeliveryElapsedMs === null && rd.finalizationSelfCertified === false;
      cases.fallbackReceiptVsExternal = { pass: PHASE === "post" ? (ok && snapshotSelfNull) : (r.code === 2 && fbJson?.resultDelivery?.fallbackFinalized === true),
        functionalContractSatisfied: PHASE === "post" ? functionalContract : null,
        performanceThresholdSatisfied: PHASE === "post" ? performanceThresholdSatisfied : null,
        finalizationMs, performanceThresholds: { finalizationTargetMs: 100 },
        code: r.code, totalDeliveryElapsedMs: total ?? null, externalElapsedMs: r.elapsedMs,
        snapshotElapsed: rd.elapsedUntilSnapshotMs ?? null, snapshotCompletedAt: rd.completedAt ?? null,
        receiptCompletedAt: receipt?.completionObservation?.completedAt ?? null,
        receiptAssembledAt: receipt?.receiptAssembledAt ?? null, deadlineStatus: receipt?.completionObservation?.deadlineStatus ?? null };
    }
    check("RB-175", "EXT-R15-08 전달 경과시간과 외부 관측값 비교 — (a) stdout 정상 성공: 1차 JSON 은 deliveryElapsedMs/deliveryDeadlineExceeded=null·completedAt/totalDeliveryElapsedMs=null·deadlineStatus=UNKNOWN_AT_STDOUT_SNAPSHOT, 실측 snapshotAt·elapsedUntilSnapshotMs 일치·외부 경과 ≥ 스냅샷 경과 (b) fallback 경로: receipt completedAt−deliveryStartedAt = totalDeliveryElapsedMs ≤ 외부 관측 경과·최종 스냅샷은 완료 미관측(null) 유지",
      Object.values(cases).every((x) => x.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-176: 기존 실패 종료코드의 전달 실패 시 보존 (rc 3·rc 2·rc 1) ── */
  {
    const cases = {};
    // (a) rc 3 격리 차단 + 전 채널 실패 → rc 3 유지 (rc 7 로 덮지 않음)
    {
      await resetTable();
      const row = await insertV3Row({ operation: "EDIT", note: "RB176A", originCorrectionId: 999 });
      const missingDir = `${TMP}/no-such-dir-176a-${Date.now()}/fb.json`;
      const r = await runGuardAllFull(["--mode", "downgrade", "--backup", freshPath("rb-176a.json")], {}, missingDir);
      const envLeft = await envelopeCount();
      cases.rc3Preserved = { pass: r.code === 3 && envLeft === 1, code: r.code, envLeft, rowId: row.id };
    }
    // (b) rc 2 (비신뢰 봉투 잔존 check) + 전 채널 실패 → rc 2 유지
    {
      await seedV3Single("RB176B");
      const missingDir = `${TMP}/no-such-dir-176b-${Date.now()}/fb.json`;
      const r = await runGuardAllFull(["--mode", "check"], {}, missingDir);
      cases.rc2Preserved = { pass: r.code === 2, code: r.code };
    }
    // (c) rc 1 (상태 계약 위반으로 0→1 강제) + 전 채널 실패 → rc 1 유지
    {
      await resetTable();
      await insertRow({ corr: { fundingAmount: 1, legacyNote: "RB176C legacy" }, reason: "RB176C legacy" });
      const missingDir = `${TMP}/no-such-dir-176c-${Date.now()}/fb.json`;
      const r = await runGuardAllFull(["--mode", "check"], { ROLLBACK_GUARD_TEST_FAULT: "state-contract-corrupt:commit-outcome-null" }, missingDir);
      cases.rc1Preserved = { pass: PHASE === "post" ? (r.code === 1) : (r.code === 7), code: r.code };
    }
    check("RB-176", "EXT-R15-08 기존 실패 종료코드의 전달 실패 시 보존 — stdout·stderr·fallback 디렉터리 부재로 전달 전면 실패해도 원래 비정상 종료코드를 rc 7 로 덮지 않는다: rc 3(격리 차단) 유지·rc 2(봉투 잔존) 유지·rc 1(상태 계약 위반 강제) 유지·DB 무변경",
      Object.values(cases).every((x) => x.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  /* ── RB-177: 정상 결과 기록 후 runId 기반 재대조 ── */
  {
    const cases = {};
    // (a) 정상 stdout 성공 downgrade — stdout·백업·완료 기록의 runId 동일 + 읽기 전용 check 재대조 일치
    {
      await seedV3Pair("RB177A");
      const backup = freshPath("rb-177a.json");
      const dg = await runGuard(["--mode", "downgrade", "--backup", backup]);
      const j = dg.json || {};
      const backupText = readTextIfExists(backup);
      const backupJson = readJsonIfExists(backup);
      const recJson = readJsonIfExists(`${backup}.committed.json`);
      const chk = await runGuard(["--mode", "check"]);
      const ok = dg.code === 0 && j.commitOutcome === "COMMITTED" && j.dbChanged === 2
        && uuidRe.test(j.runId ?? "") && j.resultDelivery?.runId === j.runId && j.resultDelivery?.channel === "stdout"
        && backupJson !== null && backupJson.runId === j.runId
        && /^[0-9a-f]{64}$/.test(backupJson.sha256 ?? "") && backupJson.sha256 === recJson?.backupSha256
        && recJson !== null && recJson.runId === j.runId && recJson.commitOutcome === "COMMITTED"
        && JSON.stringify(recJson.downgradedIds ?? []) === JSON.stringify([1, 2])
        && chk.code === 0 && chk.json?.observedEnvelopeCount === 0 && stateOk(j) && stateOk(chk.json);
      cases.stdoutRunIdReconcile = { pass: PHASE === "post" ? ok : ok, code: dg.code, runId: j.runId ?? null,
        backupRunId: backupJson?.runId ?? null, recordRunId: recJson?.runId ?? null,
        chkAfter: chk.code, observedEnvelopeCount: chk.json?.observedEnvelopeCount ?? null };
    }
    // (b) stdout 실패·fallback 경로 downgrade — 스냅샷·receipt·stderr·백업·완료 기록의 runId 동일 + 재대조
    {
      await seedV3Pair("RB177B");
      const backup = freshPath("rb-177b.json");
      const fb = freshPath("rb-177b.fallback.json");
      const dg = await runGuardStdoutFull(["--mode", "downgrade", "--backup", backup], {}, fb);
      let stderrJson = null; try { stderrJson = JSON.parse(jsonLineOf(dg.stderr)); } catch {}
      const fbJson = readJsonIfExists(fb);
      const receipt = receiptOf(fbJson?.resultDelivery);
      const backupJson = readJsonIfExists(backup);
      const recJson = readJsonIfExists(`${backup}.committed.json`);
      const chk = await runGuard(["--mode", "check"]);
      const ok = dg.code === 0 && fbJson !== null && stderrJson !== null
        && fbJson.commitOutcome === "COMMITTED" && fbJson.dbChanged === 2 && fbJson.operationSucceeded === true
        && fbJson.resultDelivery?.snapshotPhase === "FINAL_AFTER_DELIVERY" && fbJson.resultDelivery?.fallbackFinalized === undefined
        && uuidRe.test(fbJson.runId ?? "") && fbJson.resultDelivery?.runId === fbJson.runId
        && stderrJson.runId === fbJson.runId && receipt !== null && receipt.runId === fbJson.runId
        && backupJson?.runId === fbJson.runId && recJson?.runId === fbJson.runId
        && receipt.finalize?.replaced === true && receipt.finalize?.postReplaceReadbackVerified === true
        && receipt.completionObservation?.deadlineStatus === "WITHIN_BUDGET"
        && chk.code === 0 && chk.json?.observedEnvelopeCount === 0 && stateOk(fbJson);
      // pre(r15b-1): receipt 개념 이전 버전 — 최종 스냅샷(fallbackFinalized:true 선기록)·stderr·백업·완료 기록 runId 동일함만 확인(적용 확인).
      const preOk = dg.code === 0 && fbJson !== null && stderrJson !== null
        && fbJson.commitOutcome === "COMMITTED" && fbJson.dbChanged === 2
        && fbJson.runId === stderrJson.runId && fbJson.runId === backupJson?.runId && fbJson.runId === recJson?.runId
        && fbJson.resultDelivery?.fallbackFinalized === true && receipt === null
        && chk.code === 0 && chk.json?.observedEnvelopeCount === 0;
      cases.fallbackRunIdReconcile = { pass: PHASE === "post" ? ok : preOk, code: dg.code,
        runId: fbJson?.runId ?? null, stderrRunId: stderrJson?.runId ?? null, receiptRunId: receipt?.runId ?? null,
        backupRunId: backupJson?.runId ?? null, recordRunId: recJson?.runId ?? null,
        chkAfter: chk.code, observedEnvelopeCount: chk.json?.observedEnvelopeCount ?? null };
    }
    check("RB-177", "EXT-R15-08 정상 결과 기록 후 runId 기반 재대조 — (a) stdout 성공 downgrade: stdout runId=resultDelivery.runId=백업 runId=완료 기록 runId·백업 sha 일치·이후 읽기 전용 check rc 0(봉투 0) (b) fallback 경로: 최종 스냅샷·receipt·stderr·백업·완료 기록 runId 동일·receipt 교체 확인·재대조 일치",
      Object.values(cases).every((x) => x.pass === true), { phase: PHASE, cases });
    await resetTable();
  }

  const results = {
    phase: PHASE, guard: GUARD, guardSha256: GUARD_SHA, modulePath: PRODUCT_MODULE,
    startedAt, finishedAt: new Date().toISOString(), elapsedMs: Number((performance.now() - startedMono).toFixed(3)), checks,
  };
  results.summary = {
    total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length,
    failed: checks.filter((c) => !c.pass).map((c) => c.id),
  };
  writeFileSync(`${OUT_DIR}/r16b-rb.json`, JSON.stringify(results, null, 2) + "\n");
  for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 1800)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
  process.exit(results.summary.fail === 0 ? 0 : 1);
}

await main().catch(async (error) => {
  try { writeFileSync(`${OUT_DIR}/r16b-rb.json`, JSON.stringify({ summary: { error: String(error && error.stack) }, checks }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
}).finally(async () => { try { await client?.end(); } catch {} });
