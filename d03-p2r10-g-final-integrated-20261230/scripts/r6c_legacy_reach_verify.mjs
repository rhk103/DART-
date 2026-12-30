// D-03 R6-C — EXT-R5-12 레거시 봉투 형상 충돌 도달 가능성 실측.
//   구 코드(R4-G) 관리자 정정 API 가 예약 키가 든 자유 형식 초안을 그대로 저장할 수 있는지(도달 가능성)
//   + 같은 행을 구 R5-C 디코더는 direct 로, R6-C 디코더는 비신뢰(격리)로 판정하는지 + 새 API 격리/복원 거부.
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const R4G_TREE = process.env.R6C_R4G_TREE || "/workspace/.tmp/d03_r10g/dart-r4g";
const R5G_MODULE = process.env.R6C_R5G_MODULE || "/workspace/.tmp/d03_r10g/dart-r5g/artifacts/api-server/dist/lib/correction-history-snapshot.mjs";
const SCRIPTS = process.env.R2B_SCRIPTS || "/workspace/.tmp/d03_r10g/scripts";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;
const newMod = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);
const oldMod = await import(`file://${R5G_MODULE}`);

const TOKEN = "r6c-reach-session";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const REASON = "R6C 레거시 봉투 형상 도달 검증 — 자유 형식 초안";
const clone = (v) => JSON.parse(JSON.stringify(v));
const checks = [];
const check = (name, pass, detail) => checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });
let client;
async function q(sql, params = []) { return client.query(sql, params); }

async function httpCall(base, { method = "GET", path, body, csrfToken }) {
  const headers = { cookie: COOKIE };
  if (body !== undefined) headers["content-type"] = "application/json";
  if (csrfToken) headers["x-csrf-token"] = csrfToken;
  const res = await fetch(`${base}${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal: AbortSignal.timeout(30000) });
  const text = await res.text();
  let json = null;
  try { json = text ? JSON.parse(text) : null; } catch {}
  if (HTTP_LOG) appendFileSync(HTTP_LOG, JSON.stringify({ ts: new Date().toISOString(), base: base.replace(/^http:\/\/127\.0\.0\.1:/, ":"), method, path, status: res.status }) + "\n");
  return { status: res.status, json, text };
}
function startTree(tree, port) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [`${SCRIPTS}/serve_tree.mjs`, tree, String(port)], { cwd: `${tree}/artifacts/api-server`, env: { ...process.env }, stdio: ["ignore", "pipe", "pipe"] });
    let buf = ""; let settled = false;
    const done = (err) => { if (!settled) { settled = true; err ? reject(err) : resolve(child); } };
    child.stdout.on("data", (d) => { buf += d.toString(); if (buf.includes("READY")) done(null); });
    child.stderr.on("data", (d) => { buf += d.toString(); });
    child.on("exit", (code) => { if (!buf.includes("READY")) done(new Error(`exit ${code}: ${buf.slice(-600)}`)); });
    setTimeout(() => done(new Error(`timeout: ${buf.slice(-600)}`)), 15000);
    child.__log = () => buf;
  });
}
async function stopTree(child) {
  if (!child) return;
  await new Promise((resolve) => { let f = false; const done = () => { if (!f) { f = true; resolve(); } }; child.once("exit", done); child.kill("SIGTERM"); setTimeout(() => { try { child.kill("SIGKILL"); } catch {} done(); }, 3000); });
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r6c-csrf', $2)", [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const receipt = "209912310099991";
  const S0 = { fundingAmount: 10_000_000_000, conversionPrice: 5_000, legacyNote: "legacy-reach 최초" };
  const ins = await q(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary, dart_url, status)
     VALUES ($1, '2099-12-31', '유상증자 결정', '유상증자', '알투비 레거시 검증 법인', '654325', $2::jsonb, 'summary', $3, 'sent') RETURNING id`,
    [receipt, JSON.stringify(S0), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receipt}`]);
  const id = ins.rows[0].id;
  const unsealedShape = {
    __d03CorrectionHistory: 2,
    submittedDraft: { fundingAmount: 4_000_000_000, legacyNote: "레거시 동형 초안" },
    afterStored: { fundingAmount: 4_000_000_000, legacyNote: "위장 저장값" },
    source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
  };

  // 구 R5-C 디코더는 이 모양을 direct 로 인정했다(씰 없음).
  const oldDecoded = oldMod.decodeCorrectionHistoryRecord({ correctedExtracted: unsealedShape });
  check("구 R5-C 디코더(씰 도입 전): 씰 없는 동형 초안을 DIRECT_SNAPSHOT 으로 인정", oldDecoded.kind === "direct" && oldDecoded.issue === null,
    { kind: oldDecoded.kind, issue: oldDecoded.issue });
  const newDecoded = newMod.decodeCorrectionHistoryRecord({ correctedExtracted: unsealedShape });
  check("R6-C 디코더: 같은 동형 초안을 ENVELOPE_INTEGRITY_MISSING 으로 격리", newDecoded.kind === "malformed" && newDecoded.issue === "ENVELOPE_INTEGRITY_MISSING",
    { kind: newDecoded.kind, issue: newDecoded.issue });

  // 구 코드(R4-G) 관리자 정정 API 로 같은 모양을 실제 저장할 수 있는가(도달 가능성).
  const r4g = await startTree(R4G_TREE, 55502);
  const R4G_BASE = "http://127.0.0.1:55502";
  let r4gResult;
  try {
    const sess = await httpCall(R4G_BASE, { method: "GET", path: "/api/admin/auth/session" });
    const csrf = sess.json?.csrfToken;
    const rep = await httpCall(R4G_BASE, { method: "GET", path: `/api/admin/reports/${id}` });
    const body = { previousExtracted: clone(rep.json.extracted), previousVersion: clone(rep.json.extractionVersion), extracted: clone(unsealedShape), reason: REASON };
    const post = await httpCall(R4G_BASE, { method: "POST", path: `/api/admin/reports/${id}/extraction-corrections`, body, csrfToken: csrf });
    const row = (await q("SELECT id, corrected_extracted FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY id DESC LIMIT 1", [receipt])).rows[0];
    r4gResult = { status: post.status, error: post.json?.error, rowId: row?.id ?? null, stored: row?.corrected_extracted ?? null };
    check("도달 가능성: 구 R4-G API 가 예약 키 포함 자유 형식 초안을 200 으로 corrected_extracted 에 그대로 저장한다(zod.record 통과)",
      post.status === 200 && row && row.corrected_extracted?.__d03CorrectionHistory === 2 && row.corrected_extracted?.integrity === undefined,
      r4gResult);
  } finally {
    await stopTree(r4g);
  }
  const historyId = (await q("SELECT id FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY id DESC LIMIT 1", [receipt])).rows[0].id;
  // 이제 R6-C 새 코드로 조회·복원한다.
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const base = `http://127.0.0.1:${server.address().port}`;
  try {
    const sess = await httpCall(base, { method: "GET", path: "/api/admin/auth/session" });
    const csrf = sess.json?.csrfToken;
    const hist = await httpCall(base, { method: "GET", path: `/api/admin/reports/${id}/extraction-corrections` });
    const row = Array.isArray(hist.json) ? hist.json.find((x) => x.id === historyId) : null;
    check("새 코드 이력 GET: 구 코드가 저장한 동형 초안을 UNVERIFIED·afterStored=null·restorable=false 로 격리",
      hist.status === 200 && row?.afterStoredBasis === "UNVERIFIED" && row?.afterStored === null && row?.restorable === false && row?.restoreBlockedReason === "UNVERIFIED_BASIS",
      row && { basis: row.afterStoredBasis, after: row.afterStored, restorable: row.restorable, reason: row.restoreBlockedReason });
    const before = { d: (await q("SELECT extracted::text AS t FROM dart_disclosures WHERE id=$1", [id])).rows[0].t, h: (await q("SELECT count(*)::int AS n FROM dart_disclosure_extraction_corrections WHERE receipt_no=$1", [receipt])).rows[0].n };
    const rep = await httpCall(base, { method: "GET", path: `/api/admin/reports/${id}` });
    const restore = await httpCall(base, { method: "POST", path: `/api/admin/reports/${id}/extraction-corrections`, csrfToken: csrf, body: {
      previousExtracted: clone(rep.json.extracted), previousVersion: clone(rep.json.extractionVersion), extracted: clone(rep.json.extractionVersion), restoreCorrectionId: historyId, reason: "R6C 격리 봉투 복원 거부 확인",
    } });
    const after = { d: (await q("SELECT extracted::text AS t FROM dart_disclosures WHERE id=$1", [id])).rows[0].t, h: (await q("SELECT count(*)::int AS n FROM dart_disclosure_extraction_corrections WHERE receipt_no=$1", [receipt])).rows[0].n };
    check("새 코드 복원 시도: 409 RESTORE_SNAPSHOT_UNVERIFIED · 보고서 extracted·이력 무변경",
      restore.status === 409 && restore.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && restore.json?.afterStoredBasis === "UNVERIFIED"
        && before.d === after.d && before.h === after.h,
      { status: restore.status, code: restore.json?.code, basis: restore.json?.afterStoredBasis, before, after });
    const result = { summary: { total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length }, checks, r4gResult, oldDecoded: { kind: oldDecoded.kind }, newDecoded: { kind: newDecoded.kind, issue: newDecoded.issue } };
    writeFileSync(`${OUT_DIR}/r6c-legacy-reach.json`, JSON.stringify(result, null, 2) + "\n");
    for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.name}`);
    console.log("SUMMARY", JSON.stringify(result.summary));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve) => server.close(() => resolve()));
    await client.end();
  }
}
await main().then(() => process.exit(checks.length > 0 && checks.every((c) => c.pass) ? 0 : 1)).catch((e) => { console.error(e); process.exit(2); });
