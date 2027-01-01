// D-03 P2-R17-B — EXT-R16-04 · EXT-R16-05 · EXT-R16-M03 · EXT-R16-M04 표적 시험 RB-178~192 (실 PG18.7 127.0.0.1:55485)
//   RB-178 (EXT-R16-04): 교체 성공·재읽기 실패 → 실제 SHA 미확인(UNAVAILABLE·observedSha256=null) 구분
//   RB-179 (EXT-R16-04): 교체 성공·내용 불일치 → 예상값(intended)과 실제값(observed=MISMATCH) 분리
//   RB-180 (EXT-R16-04·05): 교체 전 원본 신원 불일치 → 기존 스냅샷 확정 금지(provisional UNKNOWN·observed null)
//   RB-181 (EXT-R16-05): 임시 파일 쓰기 실패 → 최종(교체 직전) 신원 검사 NOT_ATTEMPTED 표시(최초 검사 MATCHED 와 분리)
//   RB-182 (EXT-R16-05): 최종 신원 재검사 stat 실패(EIO) → preReplaceTargetIdentity=UNAVAILABLE, 최초 MATCHED 와 별도 구분
//   RB-183 (EXT-R16-05): 디렉터리 fsync 실패 → 내구성 미확인(durability 분리·소비자 미승격)
//   RB-184 (EXT-R16-05): 마감 정확히 동일 시각 → 단일 경계(>=, REACHED→EXCEEDED) 일관된 시간 계약
//   RB-185/186 (EXT-R16-M04): 최종화 100ms/200ms 초과 → 기능 계약과 성능 임계값 분리(정상 소프트 마감 판정)
//   RB-187 (EXT-R16-05): 최종화 마감 초과 → 초과 관측(deadlineExceededDuring)과 완료 상태(EXCEEDED) 일치
//   RB-188 (EXT-R16-04): receipt 작성 실패 → 완료 증거 임의 승격 금지(소비자 RECEIPT_MISSING 거부)
//   RB-189 (EXT-R16-04): receipt와 실제 스냅샷 불일치 → 소비자 거부
//   RB-190 (EXT-R16-05): 잘못된 실행 신원 결합 → 소비자 재대조 실패
//   RB-191 (EXT-R16-M03): 실제 실행 시작·종료 시각 기록 순서 불변조건(startedAt 은 시험 시작 시점)
//   RB-192 (EXT-R16-M04): 최초 실패 및 재실행 → 양쪽 결과 보존(삭제·덮어쓰기 없음)
//   env: DATABASE_URL · R2B_TREE · R2B_OUT_DIR · R10C_GUARD (가드 경로) · R10C_PHASE (pre|post)
//   pre  = r16b-1 기준선(f4e4863a…) — 신규 토큰 미지원 정상 경로 또는 결함 재현 기록 / post = r17b-1 — 전건 PASS 확인
//   실 PG18.7(127.0.0.1:55485) · R15-G v3 최종 후보 트리(tree 47270803…)의 dist/lib/correction-history-snapshot.mjs 사용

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
const CONSUMER = new URL("./r17b_receipt_consumer.mjs", import.meta.url).pathname;

// R16-G 최초 실패·재실행 기록(읽기 전용 역사 증거 — 삭제·수정 금지)
const HISTORICAL_ATTEMPT1 = "/workspace/downloads/d03-p2r16-g-final-integrated-20270101/results/rb-r16b-post-attempt1/r16b-rb.json";
const HISTORICAL_RETRY = "/workspace/downloads/d03-p2r16-g-final-integrated-20270101/results/rb-r16b-post/r16b-rb.json";

const TMP = `${OUT_DIR}/rb-tmp`;
const R1 = "209912310000101";
const D1 = 101;
const R2 = "209912310000102";
const D2 = 102;
const T_NAME = "dart_disclosure_extraction_corrections";
const checks = [];
/** EXT-R16-M03: 각 check 의 시작·종료 시각을 함께 기록한다(순서 불변조건 검증용). */
const check = (id, name, pass, detail, startedAtMs = Date.now()) => checks.push({
  id, name, pass: Boolean(pass), detail,
  startedAt: new Date(startedAtMs).toISOString(), finishedAt: new Date().toISOString(), order: checks.length + 1,
});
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
  if (PHASE === "post") {
    if (j.stateContractValid !== true) errors.push(`stateContractValid:${JSON.stringify(j.stateContractValid)}`);
    if (Array.isArray(j.stateContractViolations) && j.stateContractViolations.length > 0) errors.push(`stateContractViolations:${j.stateContractViolations.join(",")}`);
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

async function resetTable() {
  await q(`DELETE FROM ${T_NAME}`);
  await q(`ALTER SEQUENCE ${T_NAME}_id_seq RESTART WITH 1`);
  for (const [id, r] of [[D1, R1], [D2, R2]]) {
    await q(`INSERT INTO dart_disclosures (id, receipt_no, report_date, title, category, corp_name, extracted, summary, dart_url, status)
             VALUES ($1, $2, '2099-12-31', 'R17B 검증 공시', '유상증자', 'R17B 검증 법인', '{}'::jsonb, 'summary', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $2, 'skipped')
             ON CONFLICT (id) DO NOTHING`, [id, r]);
  }
}
async function insertRow({ disclosureId = D1, receiptNo = R1, prev = { note: "S0" }, corr, reason = "R17B 이력", createdAt = "2099-12-31T09:00:00+09:00" }) {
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
  reason = "R17B v3 이력", prev = { note: "S0" },
}) {
  const id = await insertRow({ disclosureId, receiptNo, prev, corr: { r17bPlaceholder: true }, reason });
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
async function seedV3Single(prefix = "V3S") {
  await resetTable();
  return insertV3Row({ operation: "EDIT", note: prefix, submittedDraft: draft(`${prefix} 초안`), afterStored: stored(`${prefix} 직후`) });
}
async function seedLegacyOnly(prefix = "LEGACY") {
  await resetTable();
  return insertRow({ corr: { fundingAmount: 1, legacyNote: `${prefix} legacy` }, reason: `${prefix} legacy` });
}

function guardBaseArgs() {
  return ["--dsn", process.env.DATABASE_URL, "--module", PRODUCT_MODULE,
    "--pg-module", `${TREE}/artifacts/api-server/package.json`];
}
function runGuard(args, extraEnv = {}, opts = {}) {
  return new Promise((resolve) => {
    const env = { ...process.env, ...extraEnv };
    if (opts.fallbackPath !== undefined) {
      if (opts.fallbackPath === null) delete env.ROLLBACK_GUARD_RESULT_FALLBACK;
      else env.ROLLBACK_GUARD_RESULT_FALLBACK = opts.fallbackPath;
    }
    const t0 = Date.now();
    const child = spawn(process.execPath, [GUARD, ...guardBaseArgs(), ...args], { env, stdio: ["ignore", "pipe", "pipe"] });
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
const markerOf = (stderr) => (stderr.split("\n").find((l) => l.startsWith("ROLLBACK_GUARD_STDOUT_WRITE_FAILED:")) || "");
function readJsonIfExists(p) { try { return p && existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null; } catch { return null; } }
function readTextIfExists(p) { try { return p && existsSync(p) ? readFileSync(p, "utf8") : null; } catch { return null; } }
function leftoverTempFiles() {
  try { return requireFromTree("node:fs").readdirSync(TMP).filter((n) => /\.r16-[0-9a-f-]+\.finalize\.tmp$/.test(n)); }
  catch { return ["readdir-error"]; }
}
/** stdout=/dev/full, stderr=/dev/full 로 실행(전달 채널 전면 실패 → fallback 경로). */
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
/** stdout=/dev/full, stderr=pipe(수신) 로 실행 — stdout 실패·fallback 경로 + stderr 마커 수신. */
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
    child.on("exit", (code, signal) => {
      clearTimeout(timer); try { closeSync(fd); } catch {}
      const exitAt = Date.now();
      resolve({ code, signal, stderr: err, startedAtMs: t0, exitAtMs: exitAt, elapsedMs: exitAt - t0 });
    });
  });
}
/** 최종화 receipt 소비자(r17b_receipt_consumer.mjs) CLI 실행 — 블랙박스 판정. */
function runConsumer(receiptPath, snapshotPath, expectRunId = null) {
  return new Promise((resolve) => {
    const args = [CONSUMER, "--receipt", receiptPath ?? "none", "--snapshot", snapshotPath ?? "none"];
    if (expectRunId) args.push("--expect-run-id", expectRunId);
    const child = spawn(process.execPath, args, { stdio: ["ignore", "pipe", "pipe"] });
    let out = "", err = "";
    child.stdout.on("data", (d) => { out += d.toString(); });
    child.stderr.on("data", (d) => { err += d.toString(); });
    const timer = setTimeout(() => { try { child.kill("SIGKILL"); } catch {} }, 15000);
    child.on("exit", (code) => {
      clearTimeout(timer);
      let json = null; try { json = JSON.parse((out.trim().split("\n").filter(Boolean).pop()) || "null"); } catch {}
      resolve({ code, json, stdout: out, stderr: err });
    });
  });
}
const receiptTimes = []; // 실제 관측된 receipt.completionObservation.completedAt (RB-191 순서 불변조건용)

/** fallback 경로 1회 실행 + receipt·관측 구조 수집. */
async function runFallbackCase({ fault = null, extraEnv = {}, prefix = "R17", fbName = "rb.fallback.json", seed = "v3", runner = "allFull" } = {}) {
  if (seed === "v3") await seedV3Single(prefix); else await seedLegacyOnly(prefix);
  const fb = freshPath(fbName);
  const env = { ...extraEnv, ...(fault ? { ROLLBACK_GUARD_TEST_FAULT: fault } : {}) };
  const r = runner === "stdoutFull" ? await runGuardStdoutFull(["--mode", "check"], env, fb)
    : await runGuardAllFull(["--mode", "check"], env, fb);
  const fbText = readTextIfExists(fb);
  let fbJson = null; try { fbJson = JSON.parse(fbText); } catch {}
  const rd = fbJson?.resultDelivery ?? {};
  const receiptPath = rd.finalizationReceiptPath ?? null;
  const receiptText = readTextIfExists(receiptPath);
  let receipt = null; try { receipt = receiptText ? JSON.parse(receiptText) : null; } catch {}
  const completedAt = receipt?.completionObservation?.completedAt ?? null;
  if (completedAt) receiptTimes.push({ at: completedAt, id: prefix });
  const fileBytes = fbText !== null ? Buffer.byteLength(fbText, "utf8") : null;
  return { r, fb, fbText, fbJson, rd, receiptPath, receipt, receiptText,
    fileSha: fbText !== null ? sha256Hex(fbText) : null, fileBytes, marker: markerOf(r.stderr ?? "") };
}
/** 기능 계약 항목(최종화 100ms 성능 임계값과 분리) — receipt 구조·지문·상태 일치. */
function functionalFinalizationContract(c) {
  const { r, fbJson, receipt, fileSha } = c;
  const obs = receipt?.snapshotObservation ?? {};
  const co = receipt?.completionObservation ?? {};
  const fo = co.finalizationObservation ?? {};
  const total = co.totalDeliveryElapsedMs;
  const startedMs = Date.parse(receipt?.delivery?.deliveryStartedAt ?? "");
  return Boolean(r.code === 2 && fbJson !== null && receipt !== null
    && receipt.finalize?.replaced === true
    && obs.disk?.replacementObserved === true && obs.disk?.readbackStatus === "MATCH"
    && obs.disk?.observedSha256 === fileSha && obs.intended?.sha256 === fileSha
    && obs.disk?.observedSha256 === obs.intended?.sha256
    && Number.isFinite(startedMs) && Date.parse(co.completedAt) - startedMs === total
    && co.deliveryDeadlineExceededAtCompletion === (co.deadlineStatus === "EXCEEDED")
    && typeof fo.finalizationElapsedMs === "number" && fo.finalizationElapsedMs === total - receipt.delivery?.deliveryElapsedMs
    && typeof receipt.finalize?.startedAt === "string" && typeof receipt.finalize?.completedAt === "string"
    && Date.parse(receipt.finalize.completedAt) >= Date.parse(receipt.finalize.startedAt)
    && Date.parse(receipt.finalize.replacedAt) >= Date.parse(receipt.finalize.startedAt)
    && Date.parse(receipt.finalize.replacedAt) <= Date.parse(receipt.finalize.completedAt));
}

async function main() {
  // EXT-R16-M03: 시험 시작 시점에 최초 한 번 기록한다(결과 생성 시점이 아니라).
  const startedAt = new Date().toISOString();
  const startedMono = performance.now();
  const startedAtMs = Date.parse(startedAt);
  freshTmp();
  const GUARD_SHA = existsSync(GUARD) ? sha256Hex(readFileSync(GUARD, "utf8")) : null;
  const guardText = readFileSync(GUARD, "utf8");
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();

  /* ══════════ RB-178 — 교체 성공·재읽기 실패 → 실제 SHA 미확인 구분 ══════════ */
  {
    const ck0 = Date.now();
    const c = await runFallbackCase({ fault: "result-finalize-postreadback-eio", prefix: "RB178", fbName: "rb-178.fallback.json" });
    const { r, fbJson, fb, receiptPath, receipt, fileSha, fileBytes, rd } = c;
    const obs = receipt?.snapshotObservation ?? {};
    const consumer = await runConsumer(receiptPath, fb);
    const postPass = r.code === 2 && fbJson !== null && receipt !== null
      && receipt.finalize?.replaced === true && receipt.finalize?.postReplaceReadbackVerified === false
      && receipt.finalize?.postReplaceReadbackStatus === "UNAVAILABLE"
      && receipt.finalize?.error === "POST_REPLACE_READBACK_FAILED:EIO" && receipt.finalize?.errorStage === "POST_REPLACE_READBACK"
      && obs.intended?.sha256 === fileSha && obs.intended?.bytes === fileBytes
      && obs.disk?.replacementObserved === true && obs.disk?.readbackStatus === "UNAVAILABLE"
      && obs.disk?.readbackError === "EIO"
      && obs.disk?.observedSha256 === null && obs.disk?.observedBytes === null
      && obs.disk?.observedSha256 !== obs.intended?.sha256
      && rd.snapshotPhase === "FINAL_AFTER_DELIVERY" && stateOk(fbJson)
      && consumer.code === 3 && consumer.json?.accepted === false && consumer.json?.verdict === "REJECTED"
      && (consumer.json?.reasons ?? []).includes("READBACK_STATUS_UNAVAILABLE")
      && (consumer.json?.reasons ?? []).includes("RECEIPT_OBSERVED_SHA_NULL");
    // pre(r16b-1): 토큰 미지원 → 정상 재읽기 경로. 준비한 최종 문자열의 SHA 가 디스크 관측값 자리(snapshotNowOnDiskSha256)에 기록됨(결함 재현).
    const prePass = r.code === 2 && receipt !== null && receipt.snapshotObservation === undefined
      && receipt.snapshotNowOnDisk === "FINAL_AFTER_DELIVERY" && receipt.snapshotNowOnDiskSha256 === fileSha
      && receipt.finalize?.postReplaceReadbackVerified === true;
    check("RB-178", "EXT-R16-04 교체 성공·재읽기 실패(post-replace 재읽기 EIO 주입) — 예상값(intended=파일 sha)과 실제 관측을 분리: replacementObserved=true·readbackStatus=UNAVAILABLE·observedSha256=null(예상값으로 채우지 않음)·errorStage=POST_REPLACE_READBACK, 소비자는 READBACK_STATUS_UNAVAILABLE·RECEIPT_OBSERVED_SHA_NULL 로 거부(accepted=false)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, fbPhase: rd.snapshotPhase ?? null,
        intended: obs.intended ?? null, disk: obs.disk ?? null, finalize: receipt?.finalize ?? null,
        oldFields: receipt ? { snapshotNowOnDisk: receipt.snapshotNowOnDisk ?? null, snapshotNowOnDiskSha256: receipt.snapshotNowOnDiskSha256 ?? null } : null,
        fileSha, consumerVerdict: consumer.json?.verdict ?? null, consumerReasons: consumer.json?.reasons ?? null,
        preEvidence: PHASE === "post" && receipt && (receipt.snapshotNowOnDisk === "FINAL_AFTER_DELIVERY" ? "r16b-1 receipt 필드 잔존" : "제거됨") },
      ck0);
    await resetTable();
  }

  /* ══════════ RB-179 — 교체 성공·내용 불일치 → 예상값·실제값 분리 ══════════ */
  {
    const ck0 = Date.now();
    const c = await runFallbackCase({ fault: "result-finalize-postreadback-mismatch", prefix: "RB179", fbName: "rb-179.fallback.json" });
    const { r, fbJson, fb, receiptPath, receipt, fileSha, fileBytes } = c;
    const obs = receipt?.snapshotObservation ?? {};
    const consumer = await runConsumer(receiptPath, fb);
    const postPass = r.code === 2 && fbJson !== null && receipt !== null
      && receipt.finalize?.replaced === true && receipt.finalize?.postReplaceReadbackVerified === false
      && receipt.finalize?.postReplaceReadbackStatus === "MISMATCH"
      && receipt.finalize?.error === "FALLBACK_POST_REPLACE_READBACK_MISMATCH" && receipt.finalize?.errorStage === "POST_REPLACE_READBACK"
      && obs.intended?.sha256 === fileSha && obs.intended?.bytes === fileBytes
      && obs.disk?.replacementObserved === true && obs.disk?.readbackStatus === "MISMATCH"
      && typeof obs.disk?.observedSha256 === "string" && obs.disk.observedSha256 !== obs.intended?.sha256
      && obs.disk.observedSha256 !== fileSha && obs.disk?.observedBytes === fileBytes
      && stateOk(fbJson)
      && consumer.code === 3 && consumer.json?.accepted === false && consumer.json?.verdict === "REJECTED"
      && (consumer.json?.reasons ?? []).includes("READBACK_STATUS_MISMATCH")
      && (consumer.json?.reasons ?? []).includes("RECEIPT_OBSERVED_NOT_INTENDED")
      && (consumer.json?.reasons ?? []).includes("SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION");
    // pre(r16b-1): 토큰 지원(재읽기 불일치) 하나 snapshotNowOnDisk= FINAL·snapshotNowOnDiskSha256=예상값(준비한 문자열)만 있고 실제 관측값 필드 없음(결함 재현).
    const prePass = r.code === 2 && receipt !== null && receipt.snapshotObservation === undefined
      && receipt.finalize?.postReplaceReadbackVerified === false && receipt.snapshotNowOnDisk === "FINAL_AFTER_DELIVERY"
      && receipt.snapshotNowOnDiskSha256 === fileSha;
    check("RB-179", "EXT-R16-04 교체 성공·내용 불일치(교체 후 재읽기 바이트 변조 주입) — intended.sha256(=디스크 파일 sha)과 disk.observedSha256(실제 읽은 변조 바이트 지문)이 서로 다른 필드로 분리·readbackStatus=MISMATCH·replacementObserved=true, 소비자는 MISMATCH·NOT_INTENDED·STALE 로 거부",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, intended: obs.intended ?? null, disk: obs.disk ?? null, fileSha,
        oldFields: receipt ? { snapshotNowOnDisk: receipt.snapshotNowOnDisk ?? null, snapshotNowOnDiskSha256: receipt.snapshotNowOnDiskSha256 ?? null } : null,
        consumerVerdict: consumer.json?.verdict ?? null, consumerReasons: consumer.json?.reasons ?? null }, ck0);
    await resetTable();
  }

  /* ══════════ RB-180 — 교체 전 원본 신원 불일치 → 기존 스냅샷 확정 금지 ══════════ */
  {
    const ck0 = Date.now();
    const c = await runFallbackCase({ fault: "result-finalize-prerename-target-changed", prefix: "RB180", fbName: "rb-180.fallback.json" });
    const { r, fbJson, fb, receiptPath, receipt, fileSha, rd } = c;
    const obs = receipt?.snapshotObservation ?? {};
    const ic = receipt?.identityChecks ?? {};
    const consumer = await runConsumer(receiptPath, fb);
    const postPass = r.code === 2 && fbJson !== null && receipt !== null
      && receipt.finalize?.replaced === false && receipt.finalize?.error === "FINALIZE_TARGET_CHANGED"
      && receipt.finalize?.errorStage === "TARGET_IDENTITY_RECHECK_BEFORE_RENAME"
      && receipt.finalize?.renameAttempted === false && receipt.finalize?.tempPathCleaned === true
      && ic.initialTargetIdentity === "MATCHED" && ic.preReplaceTargetIdentity === "MISMATCHED"
      && ic.initial?.state === "MATCHED" && ic.preReplace?.state === "MISMATCHED"
      && ic.preReplace?.observed?.ino === ic.preReplace?.expected?.ino + 1
      && obs.disk?.replacementObserved === false && obs.disk?.readbackStatus === "NOT_ATTEMPTED" && obs.disk?.observedSha256 === null
      && obs.provisional?.expectedSha256 === fileSha
      && obs.provisional?.readbackStatus === "UNKNOWN" && obs.provisional?.observedSha256 === null && obs.provisional?.identityVerified === false
      && obs.provisional?.observationMethod === "SKIPPED_TARGET_IDENTITY_NOT_CONFIRMED"
      && rd.snapshotPhase === "PROVISIONAL_BEFORE_VERIFICATION" && leftoverTempFiles().length === 0
      && consumer.code === 3 && consumer.json?.accepted === false && consumer.json?.verdict === "REJECTED"
      && (consumer.json?.reasons ?? []).includes("REPLACEMENT_NOT_OBSERVED")
      && (consumer.json?.reasons ?? []).includes("PRE_REPLACE_TARGET_IDENTITY_NOT_MATCHED:MISMATCHED")
      && (consumer.json?.reasons ?? []).includes("READBACK_STATUS_NOT_ATTEMPTED");
    // pre(r16b-1): 토큰 미지원 → 정상 교체 경로(교체 전 신원 불일치 반례 자체가 없음).
    const prePass = r.code === 2 && receipt !== null && receipt.identityChecks === undefined
      && receipt.finalize?.replaced === true && receipt.snapshotNowOnDisk === "FINAL_AFTER_DELIVERY";
    check("RB-180", "EXT-R16-04·05 교체 전 원본 신원 불일치(교체 직전 재확인에서 다른 inode 관측 주입) — initial=MATCHED·preReplace=MISMATCHED 분리, rename 미시도·replaced=false, provisional.readbackStatus=UNKNOWN·observedSha256=null(identityVerified=false)로 기존 스냅샷 보존을 확정하지 않음, 소비자 거부",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, fbPhase: rd.snapshotPhase ?? null, identityChecks: { initial: ic.initialTargetIdentity ?? null, preReplace: ic.preReplaceTargetIdentity ?? null,
        initialDetail: ic.initial ?? null, preReplaceDetail: ic.preReplace ?? null },
        finalize: receipt?.finalize ? { replaced: receipt.finalize.replaced, error: receipt.finalize.error, errorStage: receipt.finalize.errorStage } : null,
        disk: obs.disk ?? null, provisional: obs.provisional ?? null, leftoverTemp: leftoverTempFiles(),
        consumerVerdict: consumer.json?.verdict ?? null, consumerReasons: consumer.json?.reasons ?? null }, ck0);
    await resetTable();
  }

  /* ══════════ RB-181 — 임시 파일 쓰기 실패 → 최종 신원 검사 미시행 표시 ══════════ */
  {
    const ck0 = Date.now();
    const c = await runFallbackCase({ fault: "result-finalize-write-enospc", prefix: "RB181", fbName: "rb-181.fallback.json" });
    const { r, fbJson, fb, receiptPath, receipt, fileSha } = c;
    const obs = receipt?.snapshotObservation ?? {};
    const ic = receipt?.identityChecks ?? {};
    const consumer = await runConsumer(receiptPath, fb);
    const postPass = r.code === 2 && fbJson !== null && receipt !== null
      && receipt.finalize?.error === "ENOSPC" && receipt.finalize?.errorStage === "TEMP_WRITE" && receipt.finalize?.replaced === false
      && ic.initialTargetIdentity === "MATCHED" && ic.preReplaceTargetIdentity === "NOT_ATTEMPTED"
      && ic.preReplace?.state === "NOT_ATTEMPTED" && ic.preReplace?.checkedAt === null
      && obs.disk?.replacementObserved === false && obs.disk?.readbackStatus === "NOT_ATTEMPTED" && obs.disk?.observedSha256 === null
      && obs.provisional?.expectedSha256 === fileSha && obs.provisional?.observedSha256 === fileSha
      && obs.provisional?.readbackStatus === "MATCH" && obs.provisional?.identityVerified === true
      && obs.provisional?.observationMethod === "DIRECT_REREAD_AFTER_FINALIZE_DID_NOT_REPLACE"
      && consumer.code === 3 && consumer.json?.accepted === false && consumer.json?.verdict === "REJECTED";
    // pre(r16b-1): 단일 불리언 targetInodeRechecked=true — 최초 검사만 하고 최종 검사는 미시행인데도 마지막 검사 통과처럼 읽힘(결함 재현).
    const prePass = r.code === 2 && receipt !== null && receipt.identityChecks === undefined
      && receipt.finalize?.targetInodeRechecked === true && receipt.finalize?.errorStage === "TEMP_WRITE";
    check("RB-181", "EXT-R16-05 임시 파일 쓰기 실패(ENOSPC 주입) — 최초 신원 검사 MATCHED 와 별도로 교체 직전 최종 신원 검사는 NOT_ATTEMPTED(checkedAt=null)로 표시(단일 불리언 targetInodeRechecked 제거), provisional 직접 재읽기 MATCH(디스크 파일 sha)·final 은 NOT_ATTEMPTED, 소비자 거부",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, identityChecks: { initial: ic.initialTargetIdentity ?? null, preReplace: ic.preReplaceTargetIdentity ?? null },
        preReplaceDetail: ic.preReplace ?? null,
        oldTargetInodeRechecked: receipt?.finalize?.targetInodeRechecked ?? null,
        disk: obs.disk ?? null, provisional: obs.provisional ?? null, fileSha,
        consumerVerdict: consumer.json?.verdict ?? null, consumerReasons: consumer.json?.reasons ?? null }, ck0);
    await resetTable();
  }

  /* ══════════ RB-182 — 최종 신원 재검사 실패(stat EIO) → 최초 검사와 별도 구분 ══════════ */
  {
    const ck0 = Date.now();
    const c = await runFallbackCase({ fault: "result-finalize-prerename-stat-fail", prefix: "RB182", fbName: "rb-182.fallback.json" });
    const { r, fbJson, fb, receiptPath, receipt, fileSha } = c;
    const obs = receipt?.snapshotObservation ?? {};
    const ic = receipt?.identityChecks ?? {};
    const consumer = await runConsumer(receiptPath, fb);
    const postPass = r.code === 2 && fbJson !== null && receipt !== null
      && receipt.finalize?.replaced === false && receipt.finalize?.error === "FINALIZE_TARGET_STAT_FAILED:EIO"
      && receipt.finalize?.errorStage === "TARGET_IDENTITY_RECHECK_BEFORE_RENAME"
      && ic.initialTargetIdentity === "MATCHED" && ic.preReplaceTargetIdentity === "UNAVAILABLE"
      && ic.preReplace?.state === "UNAVAILABLE" && ic.preReplace?.error === "EIO" && ic.preReplace?.observed === null
      && obs.disk?.replacementObserved === false && obs.disk?.readbackStatus === "NOT_ATTEMPTED" && obs.disk?.observedSha256 === null
      && obs.provisional?.expectedSha256 === fileSha
      && obs.provisional?.readbackStatus === "UNKNOWN" && obs.provisional?.observedSha256 === null && obs.provisional?.identityVerified === false
      && consumer.code === 3 && consumer.json?.accepted === false && consumer.json?.verdict === "REJECTED"
      && (consumer.json?.reasons ?? []).includes("PRE_REPLACE_TARGET_IDENTITY_NOT_MATCHED:UNAVAILABLE");
    const prePass = r.code === 2 && receipt !== null && receipt.identityChecks === undefined
      && receipt.finalize?.replaced === true && receipt.snapshotNowOnDisk === "FINAL_AFTER_DELIVERY";
    check("RB-182", "EXT-R16-05 교체 직전 최종 신원 재검사 stat 실패(EIO 주입) — initialTargetIdentity=MATCHED 와 별도로 preReplaceTargetIdentity=UNAVAILABLE(error=EIO·observed=null), replaced=false, provisional UNKNOWN·observedSha256=null, 소비자 거부",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, identityChecks: { initial: ic.initialTargetIdentity ?? null, preReplace: ic.preReplaceTargetIdentity ?? null },
        preReplaceDetail: ic.preReplace ?? null,
        finalize: receipt?.finalize ? { replaced: receipt.finalize.replaced, error: receipt.finalize.error, errorStage: receipt.finalize.errorStage } : null,
        disk: obs.disk ?? null, provisional: obs.provisional ?? null,
        consumerVerdict: consumer.json?.verdict ?? null, consumerReasons: consumer.json?.reasons ?? null }, ck0);
    await resetTable();
  }

  /* ══════════ RB-183 — 디렉터리 fsync 실패 → 내구성 미확인 ══════════ */
  {
    const ck0 = Date.now();
    const c = await runFallbackCase({ fault: "result-finalize-dirfsync-fail", prefix: "RB183", fbName: "rb-183.fallback.json" });
    const { r, fbJson, fb, receiptPath, receipt, fileSha } = c;
    const obs = receipt?.snapshotObservation ?? {};
    const dur = receipt?.durability ?? {};
    const consumer = await runConsumer(receiptPath, fb);
    const postPass = r.code === 2 && fbJson !== null && receipt !== null
      && receipt.finalize?.replaced === true && receipt.finalize?.directorySyncedAfterReplace === false
      && receipt.finalize?.directorySyncError === "EIO" && receipt.finalize?.postReplaceReadbackVerified === true
      && receipt.finalize?.postReplaceReadbackStatus === "MATCH"
      && obs.disk?.replacementObserved === true && obs.disk?.readbackStatus === "MATCH"
      && obs.disk?.observedSha256 === fileSha && obs.intended?.sha256 === fileSha
      && dur.tempFileFsyncCompleted === true && dur.directoryFsyncAfterReplaceCompleted === false
      && dur.postReplaceReadbackCompleted === true
      && dur.finalSnapshotDurability === "NOT_CONFIRMED_DIRECTORY_FSYNC_FAILED_OR_SKIPPED"
      && receipt.completionObservation?.finalSnapshotDurability === "NOT_CONFIRMED_DIRECTORY_FSYNC_FAILED_OR_SKIPPED"
      && dur.externalConsumerVerificationCompleted === false
      && consumer.code === 3 && consumer.json?.accepted === false
      && consumer.json?.verdict === "CONTENT_OBSERVED_DURABILITY_UNCONFIRMED"
      && JSON.stringify(consumer.json?.reasons ?? []) === JSON.stringify(["DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED"]);
    const prePass = r.code === 2 && receipt !== null && receipt.durability === undefined && receipt.snapshotObservation === undefined
      && receipt.finalize?.directorySyncedAfterReplace === false
      && receipt.completionObservation?.finalSnapshotDurability === "NOT_CONFIRMED_DIRECTORY_FSYNC_FAILED_OR_SKIPPED";
    check("RB-183", "EXT-R16-05 교체 후 디렉터리 fsync 실패(EIO 주입) — 내용 재읽기는 MATCH(observed=intended=파일 sha)이지만 durability.directoryFsyncAfterReplaceCompleted=false·finalSnapshotDurability=NOT_CONFIRMED…, 소비자는 CONTENT_OBSERVED_DURABILITY_UNCONFIRMED(accepted=false)로 정상 복구 완료로 승격하지 않음",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, durability: dur, disk: obs.disk ?? null,
        completionDurability: receipt?.completionObservation?.finalSnapshotDurability ?? null,
        consumerVerdict: consumer.json?.verdict ?? null, consumerReasons: consumer.json?.reasons ?? null }, ck0);
    await resetTable();
  }

  /* ══════════ RB-184 — 마감 정확히 동일 시각 → 일관된 시간 계약 ══════════ */
  {
    const ck0 = Date.now();
    const BUDGET = 600;
    await seedLegacyOnly("RB184"); // check rc 0 경로(전달 전면 실패 시 rc 7 로 강제되는지도 함께 본다)
    const r = await runGuard(["--mode", "check"], {
      ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS: String(BUDGET),
      ROLLBACK_GUARD_TEST_FAULT: "delivery-clock-pin-at-deadline",
    });
    const marker = markerOf(r.stderr ?? "");
    // 경계 비교 함수 자체를 가드 원문에서 추출해 동일 시각에서의 계약을 직접 평가한다.
    let eqReached = null; let eqStatus = null; let boundarySourcePresent = false;
    try {
      const m1 = guardText.match(/function deadlineReachedAt\([^)]*\) \{ return ([^;]+); \}/);
      const m2 = guardText.match(/function deadlineStatusFor\([^)]*\) \{ return ([^;]+); \}/);
      if (m1 && m2) {
        boundarySourcePresent = true;
        const f1 = new Function("instantMs", "deadlineAt", `return (${m1[1]});`);
        const f2 = new Function("instantMs", "deadlineAt", `const deadlineReachedAt = (a, b) => a >= b; return (${m2[1]});`);
        eqReached = f1(1000, 1000); eqStatus = f2(1000, 1000);
      }
    } catch { /* pre(r16b-1)에는 경계 함수가 없다 */ }
    const postPass = r.code === 7 && r.stdout === ""
      && marker.includes("delivered=false") && marker.includes("deadlineStatus=EXCEEDED")
      && marker.includes("deliveryDeadlineExceeded=true") && marker.includes(`deliveryElapsedMs=${BUDGET}`)
      && marker.includes(`deliveryBudgetMs=${BUDGET}`) && marker.includes("stdoutWriteStage=PRE_WRITE_ENTRY_BEFORE_DEADLINE_CHECK")
      && marker.includes("deadlineBoundary=REACHED_AT_EQUALITY")
      && boundarySourcePresent && eqReached === true && eqStatus === "EXCEEDED";
    // pre(r16b-1): 토큰 미지원 → 정상 check rc 0(경계 계약 함수 부재, 완료 상태는 > 비교라 동일 시각을 WITHIN_BUDGET 으로 판정).
    const prePass = r.code === 0 && r.json !== null && !boundarySourcePresent
      && guardText.includes("totalDeliveryElapsedMs > RESULT_DELIVERY_TIMEOUT_MS ? \"EXCEEDED\" : \"WITHIN_BUDGET\"");
    check("RB-184", "EXT-R16-05 마감 정확히 동일 시각(시계를 전달 마감 시각으로 고정 주입·예산 600ms) — 단일 경계 비교(instant >= deadline = REACHED): 경계에서 새 단계 진입 금지(stdout 쓰기 PRE_WRITE_ENTRY_BEFORE_DEADLINE_CHECK·stdout 0바이트)와 완료 상태 EXCEEDED 가 일치(deadlineStatus=EXCEEDED·deliveryDeadlineExceeded=true·elapsed=600), 전달 전면 실패로 rc 7 강제, 경계 함수 동일 시각 평가 REACHED→EXCEEDED",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, budgetMs: BUDGET, code: r.code, stdoutBytes: Buffer.byteLength(r.stdout ?? "", "utf8"),
        marker: marker.slice(0, 1100), boundarySourcePresent, equalityProbe: { reached: eqReached, status: eqStatus } }, ck0);
    await resetTable();
  }

  /* ══════════ RB-185 — 최종화 100ms 초과 → 기능·성능 구분 ══════════ */
  let rb185 = null;
  {
    const ck0 = Date.now();
    const c = await runFallbackCase({ fault: "result-finalize-fsync-delay:150", prefix: "RB185", fbName: "rb-185.fallback.json" });
    const { r, receipt, fb, receiptPath } = c;
    const fo = receipt?.completionObservation?.finalizationObservation ?? {};
    const finMs = fo.finalizationElapsedMs ?? null;
    const consumer = await runConsumer(receiptPath, fb);
    const functional = PHASE === "post" ? functionalFinalizationContract(c) : false;
    const perf100 = typeof finMs === "number" ? finMs <= 100 : null;
    const perf200 = typeof finMs === "number" ? finMs <= 200 : null;
    const postPass = functional
      && typeof finMs === "number" && finMs >= 140 && finMs > 100
      && perf100 === false && perf200 === true
      && receipt.completionObservation?.deadlineStatus === "WITHIN_BUDGET"
      && receipt.completionObservation?.deliveryDeadlineExceededAtCompletion === false
      && receipt.finalize?.deadlineExceededDuring === null
      && consumer.code === 0 && consumer.json?.accepted === true && consumer.json?.verdict === "CONFIRMED_FINAL_SNAPSHOT";
    const prePass = r.code === 2 && receipt !== null && receipt.snapshotObservation === undefined
      && receipt.finalize?.replaced === true && receipt.completionObservation?.finalizationObservation === undefined;
    rb185 = { finalizationElapsedMs: finMs, functionalContractSatisfied: functional, performanceThreshold100msSatisfied: perf100,
      performanceThreshold200msSatisfied: perf200 };
    check("RB-185", "EXT-R16-M04 최종화 100ms 초과(최종화 fsync 150ms 지연 주입·예산 30000ms) — 기능 계약(교체·재읽기 MATCH·지문 일치·시각 관계·WITHIN_BUDGET)은 충족, 성능 임계값 100ms 만 미충족(performanceThreshold100msSatisfied=false·200ms=true)으로 분리 기록 — 기대 완화 아님·소프트 마감 정상(deadlineExceededDuring=null)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, finalizationObservation: fo, functionalContractSatisfied: functional,
        performanceThresholds: { 100: perf100, 200: perf200 },
        completion: receipt?.completionObservation ? { deadlineStatus: receipt.completionObservation.deadlineStatus,
          deliveryDeadlineExceededAtCompletion: receipt.completionObservation.deliveryDeadlineExceededAtCompletion,
          totalDeliveryElapsedMs: receipt.completionObservation.totalDeliveryElapsedMs } : null,
        consumerVerdict: consumer.json?.verdict ?? null }, ck0);
    await resetTable();
  }

  /* ══════════ RB-186 — 최종화 200ms 초과 → 정상 소프트 마감 판정 ══════════ */
  {
    const ck0 = Date.now();
    const c = await runFallbackCase({ fault: "result-finalize-fsync-delay:260", prefix: "RB186", fbName: "rb-186.fallback.json" });
    const { r, receipt, fb, receiptPath } = c;
    const fo = receipt?.completionObservation?.finalizationObservation ?? {};
    const finMs = fo.finalizationElapsedMs ?? null;
    const consumer = await runConsumer(receiptPath, fb);
    const functional = PHASE === "post" ? functionalFinalizationContract(c) : false;
    const perf100 = typeof finMs === "number" ? finMs <= 100 : null;
    const perf200 = typeof finMs === "number" ? finMs <= 200 : null;
    const postPass = functional && typeof finMs === "number" && finMs >= 250 && finMs > 200
      && perf100 === false && perf200 === false
      && receipt.completionObservation?.deadlineStatus === "WITHIN_BUDGET"
      && receipt.completionObservation?.deliveryDeadlineExceededAtCompletion === false
      && receipt.finalize?.deadlineExceededDuring === null
      && consumer.code === 0 && consumer.json?.accepted === true && consumer.json?.verdict === "CONFIRMED_FINAL_SNAPSHOT";
    const prePass = r.code === 2 && receipt !== null && receipt.snapshotObservation === undefined
      && receipt.finalize?.replaced === true && receipt.completionObservation?.finalizationObservation === undefined;
    check("RB-186", "EXT-R16-M04 최종화 200ms 초과(최종화 fsync 260ms 지연 주입·예산 30000ms) — 100ms·200ms 성능 임계값은 모두 미충족으로 기록되지만 소프트 마감 예산 안이므로 정상 소프트 마감 판정(WITHIN_BUDGET·deadlineExceededDuring=null·기능 계약 충족·소비자 CONFIRMED_FINAL_SNAPSHOT)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, finalizationObservation: fo, functionalContractSatisfied: functional,
        performanceThresholds: { 100: perf100, 200: perf200 },
        completion: receipt?.completionObservation ? { deadlineStatus: receipt.completionObservation.deadlineStatus,
          deliveryDeadlineExceededAtCompletion: receipt.completionObservation.deliveryDeadlineExceededAtCompletion,
          totalDeliveryElapsedMs: receipt.completionObservation.totalDeliveryElapsedMs } : null,
        consumerVerdict: consumer.json?.verdict ?? null }, ck0);
    await resetTable();
  }

  /* ══════════ RB-187 — 최종화 마감 초과 → 초과 관측과 상태 일치 ══════════ */
  {
    const ck0 = Date.now();
    const BUDGET = 600;
    const c = await runFallbackCase({ fault: "result-finalize-fsync-delay:700", prefix: "RB187", fbName: "rb-187.fallback.json",
      extraEnv: { ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS: String(BUDGET) } });
    const { r, fbJson, fb, receiptPath, receipt, fileSha, fileBytes, rd } = c;
    const obs = receipt?.snapshotObservation ?? {};
    const co = receipt?.completionObservation ?? {};
    const consumer = await runConsumer(receiptPath, fb);
    const snapSelfConsistent = rd.deliveryDeadlineExceeded === (typeof rd.deliveryElapsedMs === "number" && rd.deliveryElapsedMs >= BUDGET)
      && rd.deadlineStatus === (rd.deliveryDeadlineExceeded ? "EXCEEDED_AT_SNAPSHOT" : "WITHIN_BUDGET_AT_SNAPSHOT");
    const postPass = r.code === 2 && fbJson !== null && receipt !== null
      && rd.snapshotPhase === "PROVISIONAL_BEFORE_VERIFICATION" && stateOk(fbJson)
      && receipt.finalize?.replaced === false && receipt.finalize?.deadlineExceededDuring === "TEMP_FSYNC"
      && receipt.finalize?.error === "DELIVERY_TIMEOUT" && receipt.finalize?.errorStage === "TEMP_FSYNC"
      && receipt.finalize?.fileSynced === true && receipt.finalize?.tempPathCleaned === true
      && co.deadlineStatus === "EXCEEDED" && co.deliveryDeadlineExceededAtCompletion === true
      && co.totalDeliveryElapsedMs >= BUDGET
      && snapSelfConsistent
      && obs.disk?.replacementObserved === false && obs.disk?.readbackStatus === "NOT_ATTEMPTED" && obs.disk?.observedSha256 === null
      && obs.provisional?.expectedSha256 === fileSha && obs.provisional?.observedSha256 === fileSha
      && obs.provisional?.observedBytes === fileBytes && obs.provisional?.readbackStatus === "MATCH"
      && consumer.code === 3 && consumer.json?.accepted === false
      && (consumer.json?.reasons ?? []).includes("REPLACEMENT_NOT_OBSERVED")
      && (consumer.json?.reasons ?? []).includes("READBACK_STATUS_NOT_ATTEMPTED");
    const prePass = r.code === 2 && receipt !== null && receipt.snapshotObservation === undefined
      && receipt.snapshotNowOnDisk === "PROVISIONAL_BEFORE_VERIFICATION"
      && receipt.completionObservation?.deadlineStatus === "EXCEEDED" && receipt.finalize?.deadlineExceededDuring === "TEMP_FSYNC";
    check("RB-187", "EXT-R16-05 최종화 마감 초과(최종화 fsync 700ms 지연·예산 600ms) — 초과 관측(deadlineExceededDuring=TEMP_FSYNC·error=DELIVERY_TIMEOUT)과 완료 상태(deadlineStatus=EXCEEDED·deliveryDeadlineExceededAtCompletion=true·total>=600) 일치, replaced=false·replacementObserved=false·provisional 직접 재읽기 MATCH, 스냅샷 내부 상태도 elapsed>=budget⇔EXCEEDED 로 일치, 소비자 거부",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, budgetMs: BUDGET, code: r.code, snapshotPhase: rd.snapshotPhase ?? null,
        finalize: receipt?.finalize ? { replaced: receipt.finalize.replaced, deadlineExceededDuring: receipt.finalize.deadlineExceededDuring,
          error: receipt.finalize.error, errorStage: receipt.finalize.errorStage, fileSynced: receipt.finalize.fileSynced } : null,
        completion: { deadlineStatus: co.deadlineStatus ?? null, deliveryDeadlineExceededAtCompletion: co.deliveryDeadlineExceededAtCompletion ?? null,
          totalDeliveryElapsedMs: co.totalDeliveryElapsedMs ?? null },
        snapshotDelivery: { deliveryElapsedMs: rd.deliveryElapsedMs ?? null, deadlineStatus: rd.deadlineStatus ?? null, deliveryDeadlineExceeded: rd.deliveryDeadlineExceeded ?? null },
        disk: obs.disk ?? null, provisional: obs.provisional ?? null,
        consumerVerdict: consumer.json?.verdict ?? null, consumerReasons: consumer.json?.reasons ?? null }, ck0);
    await resetTable();
  }

  /* ══════════ RB-188 — receipt 작성 실패 → 완료 증거 임의 승격 금지 ══════════ */
  {
    const ck0 = Date.now();
    const c = await runFallbackCase({ fault: "result-receipt-write-enospc", prefix: "RB188", fbName: "rb-188.fallback.json", runner: "stdoutFull" });
    const { r, fbText, fbJson, fb, receiptPath, rd, marker } = c;
    const receiptExists = Boolean(receiptPath) && existsSync(receiptPath);
    const consumer = await runConsumer(receiptPath, fb);
    const postPass = r.code === 2 && fbJson !== null && fbText !== null
      && receiptExists === false
      && rd.snapshotPhase === "FINAL_AFTER_DELIVERY" && stateOk(fbJson)
      && rd.finalizationSelfCertified === false && rd.fallbackFinalized === undefined
      && rd.finalizationPendingExternalConfirmation === true
      && rd.completedAt === null && rd.totalDeliveryElapsedMs === null
      && typeof rd.finalizationReceiptPath === "string"
      && !/"fallbackFinalized"\s*:\s*true/.test(fbText)
      && marker.includes("receiptWritten=false") && marker.includes("receiptError=ENOSPC") && marker.includes("finalizeReplaced=true")
      && consumer.code === 3 && consumer.json?.accepted === false && consumer.json?.verdict === "REJECTED"
      && (consumer.json?.reasons ?? []).includes("RECEIPT_MISSING");
    const prePass = r.code === 2 && fbJson !== null && receiptExists === false
      && rd.snapshotPhase === "FINAL_AFTER_DELIVERY" && rd.finalizationSelfCertified === false;
    check("RB-188", "EXT-R16-04 receipt 작성 실패(ENOSPC 주입) — 스냅샷은 최종 단계(FINAL_AFTER_DELIVERY)지만 자기 인증 없음(finalizationSelfCertified=false·fallbackFinalized 없음·completedAt/total null), 부분 receipt 파일 제거(receiptWritten=false·receiptError=ENOSPC), 소비자는 RECEIPT_MISSING 으로 거부 — 완료 증거 임의 승격 금지",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, receiptPath, receiptExists, fbPhase: rd.snapshotPhase ?? null,
        selfCertified: rd.finalizationSelfCertified ?? null, fallbackFinalizedPresent: rd.fallbackFinalized !== undefined,
        marker: marker.slice(0, 500), consumerVerdict: consumer.json?.verdict ?? null, consumerReasons: consumer.json?.reasons ?? null }, ck0);
    await resetTable();
  }

  /* ══════════ RB-189 — receipt와 실제 스냅샷 불일치 → 소비자 거부 ══════════ */
  {
    const ck0 = Date.now();
    const c = await runFallbackCase({ prefix: "RB189", fbName: "rb-189.fallback.json" });
    const { r, fbText, fbJson, fb, receiptPath, receipt, receiptText, fileSha } = c;
    const baseline = await runConsumer(receiptPath, fb, fbJson?.runId ?? null);
    let tampered = { code: null, json: null };
    let forgedVerdict = { code: null, json: null };
    if (PHASE === "post" && receipt?.snapshotObservation?.disk) {
      // (a) 디스크 스냅샷을 사후 변조(같은 경로의 바이트 변경) → receipt 관측과 불일치
      writeFileSync(fb, fbText + " ");
      tampered = await runConsumer(receiptPath, fb);
      writeFileSync(fb, fbText); // 원복
      // (b) receipt 위조: disk.readbackStatus 는 MATCH 인데 observedSha256 을 실제/예상과 다른 값으로 바꿔 record
      const forged = JSON.parse(receiptText);
      forged.snapshotObservation.disk.observedSha256 = "0".repeat(64);
      writeFileSync(receiptPath, JSON.stringify(forged, null, 2) + "\n");
      forgedVerdict = await runConsumer(receiptPath, fb);
    }
    const postPass = r.code === 2 && fbJson !== null && receipt !== null
      && baseline.code === 0 && baseline.json?.accepted === true && baseline.json?.verdict === "CONFIRMED_FINAL_SNAPSHOT"
      && tampered.code === 3 && tampered.json?.accepted === false && tampered.json?.verdict === "REJECTED"
      && (tampered.json?.reasons ?? []).includes("SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION")
      && (tampered.json?.reasons ?? []).includes("SNAPSHOT_CONTENT_NOT_INTENDED")
      && (tampered.json?.reasons ?? []).includes("SNAPSHOT_BYTES_NOT_INTENDED")
      && forgedVerdict.code === 3 && forgedVerdict.json?.accepted === false && forgedVerdict.json?.verdict === "REJECTED"
      && (forgedVerdict.json?.reasons ?? []).includes("RECEIPT_OBSERVED_NOT_INTENDED")
      && (forgedVerdict.json?.reasons ?? []).includes("SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION");
    // pre(r16b-1): receipt schema v1(예상/실제 분리 없음) → 소비자가 스키마 미지원으로 거부(분리 관측 부재).
    const prePass = r.code === 2 && receipt !== null && receipt.schema !== "d03-rollback-guard-finalization-receipt-v2"
      && baseline.code === 3 && (baseline.json?.reasons ?? []).some((x) => String(x).startsWith("RECEIPT_SCHEMA_UNSUPPORTED"));
    check("RB-189", "EXT-R16-04 receipt와 실제 스냅샷 불일치 → 소비자 거부 — (대조) 정상 receipt·스냅샷은 CONFIRMED_FINAL_SNAPSHOT(accepted=true, exit 0), (a) 스냅샷 바이트 사후 변조 시 STALE·NOT_INTENDED·BYTES_NOT_INTENDED 로 거부, (b) observedSha256 만 바꾼 위조 receipt 도 NOT_INTENDED·STALE 로 거부",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, code: r.code, fileSha, baseline: { code: baseline.code, verdict: baseline.json?.verdict ?? null, reasons: baseline.json?.reasons ?? null },
        tampered: { code: tampered.code, verdict: tampered.json?.verdict ?? null, reasons: tampered.json?.reasons ?? null },
        forgedReceipt: { code: forgedVerdict.code, verdict: forgedVerdict.json?.verdict ?? null, reasons: forgedVerdict.json?.reasons ?? null } }, ck0);
    await resetTable();
  }

  /* ══════════ RB-190 — 잘못된 실행 신원 결합 → 소비자 재대조 실패 ══════════ */
  {
    const ck0 = Date.now();
    const A = await runFallbackCase({ prefix: "RB190A", fbName: "rb-190a.fallback.json" });
    const B = await runFallbackCase({ prefix: "RB190B", fbName: "rb-190b.fallback.json" });
    const runIdA = A.fbJson?.runId ?? null; const runIdB = B.fbJson?.runId ?? null;
    const baseline = await runConsumer(A.receiptPath, A.fb, runIdA);
    // (a) receipt.runId 를 다른 실행(runIdB)으로 바꿔 결합 → 내부 delivery.runId·스냅샷 runId 와 불일치
    const forged = JSON.parse(A.receiptText);
    forged.runId = runIdB;
    writeFileSync(A.receiptPath, JSON.stringify(forged, null, 2) + "\n");
    const wrongReceiptRunId = await runConsumer(A.receiptPath, A.fb);
    writeFileSync(A.receiptPath, A.receiptText); // 원복
    // (b) 스냅샷 A 자리에 실행 B 스냅샷을 결합(receipt A 유지)
    const origAContent = readFileSync(A.fb, "utf8");
    writeFileSync(A.fb, B.fbText);
    const crossBound = await runConsumer(A.receiptPath, A.fb);
    writeFileSync(A.fb, origAContent); // 원복
    // (c) 기대 실행 ID 불일치
    const expectMismatch = await runConsumer(A.receiptPath, A.fb, runIdB);
    const postPass = A.r.code === 2 && B.r.code === 2 && uuidRe.test(runIdA ?? "") && uuidRe.test(runIdB ?? "") && runIdA !== runIdB
      && baseline.code === 0 && baseline.json?.accepted === true
      && wrongReceiptRunId.code === 3 && wrongReceiptRunId.json?.accepted === false
      && (wrongReceiptRunId.json?.reasons ?? []).includes("RUN_ID_RECEIPT_DELIVERY_MISMATCH")
      && (wrongReceiptRunId.json?.reasons ?? []).includes("RUN_ID_SNAPSHOT_MISMATCH")
      && crossBound.code === 3 && crossBound.json?.accepted === false
      && (crossBound.json?.reasons ?? []).includes("RUN_ID_SNAPSHOT_MISMATCH")
      && (crossBound.json?.reasons ?? []).includes("RUN_ID_SNAPSHOT_DELIVERY_MISMATCH")
      && expectMismatch.code === 3 && expectMismatch.json?.accepted === false
      && (expectMismatch.json?.reasons ?? []).includes("RUN_ID_EXPECTED_MISMATCH");
    const prePass = A.r.code === 2 && A.receipt !== null && A.receipt.schema !== "d03-rollback-guard-finalization-receipt-v2"
      && baseline.code === 3 && (baseline.json?.reasons ?? []).some((x) => String(x).startsWith("RECEIPT_SCHEMA_UNSUPPORTED"));
    check("RB-190", "EXT-R16-05 잘못된 실행 신원 결합 → 소비자 재대조 실패 — (대조) 자기 실행(runId) 결합은 CONFIRMED_FINAL_SNAPSHOT, (a) receipt.runId 를 다른 실행 runId 로 바꾸면 RUN_ID_RECEIPT_DELIVERY_MISMATCH·RUN_ID_SNAPSHOT_MISMATCH 로 거부, (b) 다른 실행의 스냅샷을 결합하면 RUN_ID_SNAPSHOT_MISMATCH·RUN_ID_SNAPSHOT_DELIVERY_MISMATCH 로 거부, (c) 기대 실행 ID 불일치도 거부",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, runIdA, runIdB, baseline: { code: baseline.code, verdict: baseline.json?.verdict ?? null },
        wrongReceiptRunId: { code: wrongReceiptRunId.code, verdict: wrongReceiptRunId.json?.verdict ?? null, reasons: wrongReceiptRunId.json?.reasons ?? null },
        crossBound: { code: crossBound.code, verdict: crossBound.json?.verdict ?? null, reasons: crossBound.json?.reasons ?? null },
        expectMismatch: { code: expectMismatch.code, verdict: expectMismatch.json?.verdict ?? null, reasons: expectMismatch.json?.reasons ?? null } }, ck0);
    await resetTable();
  }

  /* ══════════ RB-191 — 실제 실행 시작·종료 시각 → 기록 순서 불변조건 (EXT-R16-M03) ══════════ */
  {
    const ck0 = Date.now();
    const prior = checks.slice(); // 이 check 이전까지 기록된 항목들
    const startedMs = Date.parse(startedAt);
    let monotonic = prior.length > 0;
    for (let i = 0; i < prior.length; i += 1) {
      const c = prior[i];
      const s = Date.parse(c.startedAt); const f = Date.parse(c.finishedAt);
      if (!(s >= startedMs && f >= s)) monotonic = false;
      if (i > 0 && !(s >= Date.parse(prior[i - 1].finishedAt))) monotonic = false;
    }
    const nowIso = new Date().toISOString();
    const elapsedMs = Number((performance.now() - startedMono).toFixed(3));
    const wallMs = Date.parse(nowIso) - startedMs;
    const receiptTimesSorted = receiptTimes.map((x) => Date.parse(x.at)).filter(Number.isFinite);
    const earliestReceipt = receiptTimesSorted.length ? Math.min(...receiptTimesSorted) : null;
    const startedBeforeAllReceipts = receiptTimesSorted.length > 0 && receiptTimesSorted.every((t) => startedMs <= t);
    const elapsedConsistent = elapsedMs > 0 && elapsedMs >= wallMs - 50 && elapsedMs <= wallMs + 500;
    const lastPriorFinished = prior.length ? Date.parse(prior[prior.length - 1].finishedAt) : startedMs;
    const endAfterLastCheck = Date.parse(nowIso) >= lastPriorFinished;
    // 역사적 결함 증거(r16b-1 하네스는 결과 작성 시점에 startedAt 을 기록해 RB-175 receiptCompletedAt 보다 늦었다)
    const hist = readJsonIfExists(HISTORICAL_ATTEMPT1);
    const hist175 = hist?.checks?.find((c) => c.id === "RB-175");
    const histStarted = hist?.startedAt ?? null;
    const histReceiptCompletedAt = hist175?.detail?.cases?.fallbackReceiptVsExternal?.receiptCompletedAt ?? null;
    const historicalDefectConfirmed = Boolean(histStarted && histReceiptCompletedAt && Date.parse(histStarted) > Date.parse(histReceiptCompletedAt));
    const pass = monotonic && startedBeforeAllReceipts && elapsedConsistent && endAfterLastCheck
      && prior.length >= 13 && startedMs <= Date.parse(prior[0].startedAt) && historicalDefectConfirmed;
    check("RB-191", "EXT-R16-M03 실제 실행 시작·종료 시각 기록 순서 불변조건 — startedAt 은 시험 시작 시점(첫 check 이전·모든 receipt completedAt 이전), 각 check 는 startedAt<=finishedAt·이전 check 종료 이후 순차 실행, 지금 시각은 마지막 check 종료 이후, elapsedMs 는 단조 경과와 일치. 역사 대조: r16b-1 하네스의 startedAt 은 RB-175 receiptCompletedAt 보다 늦게 기록됨(결함 확인)",
      pass,
      { phase: PHASE, startedAt, finishedAt: nowIso, elapsedMs, wallMs, priorCheckCount: prior.length,
        firstCheckStartedAt: prior[0]?.startedAt ?? null, lastPriorCheckFinishedAt: prior[prior.length - 1]?.finishedAt ?? null,
        monotonic, startedBeforeAllReceipts, receiptTimeCount: receiptTimesSorted.length,
        earliestReceiptCompletedAt: earliestReceipt ? new Date(earliestReceipt).toISOString() : null,
        elapsedConsistent, endAfterLastCheck,
        historicalDefect: { file: HISTORICAL_ATTEMPT1, harnessStartedAt: histStarted, rb175ReceiptCompletedAt: histReceiptCompletedAt,
          startedAfterReceipt: historicalDefectConfirmed } }, ck0);
  }

  /* ══════════ RB-192 — 최초 실패 및 재실행 → 양쪽 결과 보존 (EXT-R16-M04) ══════════ */
  {
    const ck0 = Date.now();
    // (1) 역사 기록(R16-G 최초 실패·재실행) 재분류 — 실패를 삭제하지 않고 기능/성능으로 다시 판정.
    const a1Text = readTextIfExists(HISTORICAL_ATTEMPT1);
    const a1 = a1Text ? JSON.parse(a1Text) : null;
    const rtText = readTextIfExists(HISTORICAL_RETRY);
    const rt = rtText ? JSON.parse(rtText) : null;
    const c1 = a1?.checks?.find((c) => c.id === "RB-175");
    const c2 = rt?.checks?.find((c) => c.id === "RB-175");
    const f1 = c1?.detail?.cases?.fallbackReceiptVsExternal ?? {};
    const f1FinMs = typeof f1.totalDeliveryElapsedMs === "number" && typeof f1.snapshotElapsed === "number"
      ? f1.totalDeliveryElapsedMs - f1.snapshotElapsed : null;
    const f1Functional = f1FinMs !== null && f1.totalDeliveryElapsedMs >= f1.snapshotElapsed
      && f1.totalDeliveryElapsedMs <= f1.externalElapsedMs && f1.deadlineStatus === "WITHIN_BUDGET"
      && (f1.externalElapsedMs - f1.totalDeliveryElapsedMs) <= 800;
    const f1Perf = f1FinMs !== null && f1FinMs <= 100;
    const historical = {
      firstAttempt: { file: HISTORICAL_ATTEMPT1, sha256: a1Text ? sha256Hex(a1Text) : null, rb175Pass: c1?.pass ?? null,
        totalDeliveryElapsedMs: f1.totalDeliveryElapsedMs ?? null, snapshotElapsedMs: f1.snapshotElapsed ?? null,
        finalizationMs: f1FinMs, deadlineStatus: f1.deadlineStatus ?? null, externalElapsedMs: f1.externalElapsedMs ?? null,
        firstAttemptPassed: false, functionalContractSatisfied: f1Functional, performanceThresholdSatisfied: f1Perf },
      retry: { file: HISTORICAL_RETRY, sha256: rtText ? sha256Hex(rtText) : null, rb175Pass: c2?.pass ?? null },
    };
    // (2) 이번 실행에서의 최초 시도(성능 미충족)·재실행 두 결과를 모두 보존한다.
    const attempt1 = await runFallbackCase({ fault: "result-finalize-fsync-delay:150", prefix: "RB192A1", fbName: "rb-192-attempt1.fallback.json" });
    const retry = await runFallbackCase({ prefix: "RB192R", fbName: "rb-192-retry.fallback.json" });
    const classify = (c) => {
      const fo = c.receipt?.completionObservation?.finalizationObservation ?? {};
      const finMs = fo.finalizationElapsedMs ?? null;
      const functional = PHASE === "post" ? functionalFinalizationContract(c) : null;
      const perf = typeof finMs === "number" ? finMs <= 100 : null;
      return { guardSha256: GUARD_SHA, code: c.r.code, runId: c.fbJson?.runId ?? null,
        snapshotPhase: c.rd.snapshotPhase ?? null, receiptSha256: c.receiptText ? sha256Hex(c.receiptText) : null,
        finalizationElapsedMs: finMs, deadlineStatus: c.receipt?.completionObservation?.deadlineStatus ?? null,
        functionalContractSatisfied: functional, performanceThresholdSatisfied: perf,
        legacyCombinedPass: functional === null ? null : Boolean(functional && perf) };
    };
    const live = { firstAttempt: classify(attempt1), retry: classify(retry) };
    const attempts = {
      schema: "d03-rb-175-attempts-v1",
      phase: PHASE,
      functionalContract: "시각 관계·합계 일치(total=completedAt−deliveryStartedAt)·deadlineStatus 일치·교체/재읽기/지문 일치",
      performanceThreshold: { finalizationTargetMs: 100, note: "성능 목표는 기능 계약과 별도 축으로 기록한다(기대 완화 아님)" },
      historical,
      live,
      aggregate: {
        historicalFirstAttemptPassed: false, historicalRetryPassed: historical.retry.rb175Pass === true,
        historicalFunctionalContractSatisfied: f1Functional, historicalPerformanceThresholdSatisfied: f1Perf,
        liveFirstAttemptPassed: live.firstAttempt.legacyCombinedPass, liveRetryPassed: live.retry.legacyCombinedPass,
        functionalContractSatisfied: live.firstAttempt.functionalContractSatisfied === true && live.retry.functionalContractSatisfied === true,
        performanceThresholdSatisfied: { firstAttempt: live.firstAttempt.performanceThresholdSatisfied, retry: live.retry.performanceThresholdSatisfied },
        retryReason: "최초 시도는 최종화 100ms 성능 임계값만 미충족(기능 계약 충족). 최초 시도 결과를 삭제하지 않고 재실행 결과와 나란히 보존한다.",
      },
    };
    const attemptsPath = `${OUT_DIR}/rb-175-attempts.json`;
    writeFileSync(attemptsPath, JSON.stringify(attempts, null, 2) + "\n");
    const postPass = a1 !== null && rt !== null && c1?.pass === false && c2?.pass === true
      && f1FinMs !== null && f1FinMs > 100 && f1Functional === true && f1Perf === false
      && historical.firstAttempt.firstAttemptPassed === false && historical.retry.rb175Pass === true
      && live.firstAttempt.functionalContractSatisfied === true && live.firstAttempt.performanceThresholdSatisfied === false
      && live.firstAttempt.legacyCombinedPass === false && typeof live.firstAttempt.finalizationElapsedMs === "number" && live.firstAttempt.finalizationElapsedMs > 100
      && live.retry.functionalContractSatisfied === true
      && typeof live.retry.performanceThresholdSatisfied === "boolean"
      && live.firstAttempt.runId !== live.retry.runId
      && attempts.aggregate.functionalContractSatisfied === true
      && existsSync(attemptsPath) && JSON.parse(readTextIfExists(attemptsPath)).live.firstAttempt.runId === live.firstAttempt.runId;
    const prePass = a1 !== null && rt !== null && c1?.pass === false && c2?.pass === true
      && live.firstAttempt.code === 2 && live.retry.code === 2 && existsSync(attemptsPath);
    check("RB-192", "EXT-R16-M04 최초 실패 및 재실행 → 양쪽 결과 보존 — 역사: R16-G 최초 시도(rb-r16b-post-attempt1) RB-175 FAIL 은 최종화 358ms>100ms 성능 임계값 미충족(기능 계약은 충족)이고 재실행 결과는 PASS — 두 파일 모두 보존(해시 기록). 이번 실행: 최초 시도(150ms 지연 주입) functional=true·performance=false·legacyCombinedPass=false, 재실행 functional=true, 두 runId·결과를 rb-175-attempts.json 에 나란히 보존(집계: firstAttemptPassed=false·functionalContractSatisfied=true)",
      PHASE === "post" ? postPass : prePass,
      { phase: PHASE, attemptsPath, historical: { firstAttempt: historical.firstAttempt, retry: historical.retry }, live, aggregate: attempts.aggregate }, ck0);
    await resetTable();
  }

  const finishedAt = new Date().toISOString();
  const elapsedMs = Number((performance.now() - startedMono).toFixed(3));
  const results = {
    phase: PHASE, guard: GUARD, guardSha256: GUARD_SHA, modulePath: PRODUCT_MODULE,
    startedAt, finishedAt, elapsedMs, checks,
  };
  results.timing = {
    startedAt, finishedAt, elapsedMs,
    startedAtRecordedAtTestStart: true,
    firstCheckStartedAt: checks[0]?.startedAt ?? null,
    lastCheckFinishedAt: checks[checks.length - 1]?.finishedAt ?? null,
    orderInvariant: Date.parse(startedAt) <= Date.parse(checks[0]?.startedAt ?? new Date().toISOString())
      && checks.every((c, i) => Date.parse(c.finishedAt) >= Date.parse(c.startedAt) && (i === 0 || Date.parse(c.startedAt) >= Date.parse(checks[i - 1].finishedAt)))
      && Date.parse(finishedAt) >= Date.parse(checks[checks.length - 1]?.finishedAt ?? new Date().toISOString()),
  };
  results.summary = {
    total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length,
    failed: checks.filter((c) => !c.pass).map((c) => c.id),
  };
  writeFileSync(`${OUT_DIR}/r17b-rb.json`, JSON.stringify(results, null, 2) + "\n");
  for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 1800)}`));
  console.log("SUMMARY", JSON.stringify(results.summary));
  process.exit(results.summary.fail === 0 ? 0 : 1);
}

await main().catch(async (error) => {
  try { writeFileSync(`${OUT_DIR}/r17b-rb.json`, JSON.stringify({ startedAt: null, error: String(error && error.stack), checks }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
}).finally(async () => { try { await client?.end(); } catch {} });
