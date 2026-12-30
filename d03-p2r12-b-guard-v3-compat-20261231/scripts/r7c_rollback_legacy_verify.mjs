// D-03 R6-C — 롤백 호환성 실측 + 다운그레이드 안전 가드 검증 (격리 PG18.7 55464).
//   1) 새 코드(R6-C)로 무DDL 봉투 v2 행을 실제로 저장
//   2) 이전 버전 코드(HEAD 2d06f523, R4-G)를 실제 dist 로 띄워 같은 DB 를 읽게 하고 오인·오염 여부 실측
//   3) 다운그레이드 가드(check/downgrade/restore-backup) 동작·왕복 검증
//   4) 다운그레이드 후 이전 코드 재확인(봉투 오인 없음)
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const HEAD_TREE = process.env.R6C_HEAD_TREE || "/workspace/.tmp/d03_r6c/dart-head";
const R4G_TREE = process.env.R6C_R4G_TREE || "/workspace/.tmp/d03_r6c/dart-r4g";
const SCRIPTS = process.env.R2B_SCRIPTS || "/workspace/.tmp/d03_r6c/scripts";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;
const snap = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);

const TOKEN = "r6c-rollback-session";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 알파 검증 법인";
const STOCK = "654324";
const REPORT_DATE = "2099-12-31";
const REASON1 = "R6C 롤백 검증 정정#1 — 원문 대조 확인";
const REASON2 = "R6C 롤백 검증 정정#2 — 자동 재파싱 뒤";
const REASON3 = "R6C 롤백 검증 복원 — 이전 이력 복구 확인";
const REASON_HEAD = "R6C 롤백 검증 HEAD 구 UI 복구 시뮬레이션";

const clone = (v) => JSON.parse(JSON.stringify(v));
const checks = [];
function check(name, pass, detail) { checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail }); }
let client;
let baseUrl = "";
async function q(sql, params = []) { return client.query(sql, params); }
let receiptSeq = 0;
const nextReceipt = () => `20991231${String(++receiptSeq).padStart(7, "0")}`;
const baseShape = (note) => ({ fundingAmount: 10_000_000_000, conversionPrice: 5_000, legacyNote: note });
const hasMarker = (v) => Boolean(v) && typeof v === "object" && !Array.isArray(v) && Object.prototype.hasOwnProperty.call(v, "__d03CorrectionHistory");

async function httpCall(base, { method = "POST", path, body, csrf = true, csrfToken, log = true }) {
  const headers = { cookie: COOKIE };
  if (body !== undefined) headers["content-type"] = "application/json";
  if (csrf && csrfToken) headers["x-csrf-token"] = csrfToken;
  const started = Date.now();
  const res = await fetch(`${base}${path}`, {
    method, headers, body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(30000),
  });
  const text = await res.text();
  let json = null;
  try { json = text ? JSON.parse(text) : null; } catch { json = null; }
  if (log && HTTP_LOG) appendFileSync(HTTP_LOG, JSON.stringify({ ts: new Date().toISOString(), base: base.replace(/^http:\/\/127\.0\.0\.1:/, ":"), method, path, status: res.status, durationMs: Date.now() - started }) + "\n");
  return { status: res.status, json, text };
}

async function seedPair(receiptNo, normalV, backfillV) {
  const ins = await q(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, market_cap, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, NULL, $5::jsonb, 'summary', $6, 'sent') RETURNING id`,
    [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(normalV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  if (backfillV !== undefined) {
    await q(
      `INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
       VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, $6)`,
      [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(backfillV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  }
  return { id: ins.rows[0].id, receiptNo };
}
async function dbExtracted(receiptNo) {
  const n = await q("SELECT extracted::text AS t FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
  const b = await q("SELECT extracted::text AS t FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo]);
  return {
    normal: n.rows[0]?.t ? JSON.parse(n.rows[0].t) : null,
    backfill: b.rows[0]?.t ? JSON.parse(b.rows[0].t) : null,
  };
}
async function setStoredNormal(receiptNo, value) {
  await q("UPDATE dart_disclosures SET extracted = $2::jsonb WHERE receipt_no = $1", [receiptNo, JSON.stringify(value)]);
}
async function historyRows(receiptNo) {
  return (await q(
    `SELECT id, disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at
       FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY created_at ASC, id ASC`, [receiptNo])).rows;
}
async function insertRawRow({ disclosureId, receiptNo, prev, corr, reason }) {
  const res = await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     VALUES ($1, $2, $3::jsonb, $4::jsonb, $5, '2099-12-31T09:00:00+09:00'::timestamptz) RETURNING id`,
    [disclosureId ?? null, receiptNo, JSON.stringify(prev), JSON.stringify(corr), reason]);
  return res.rows[0].id;
}
async function readReportState(base, id, csrfToken) {
  const got = await httpCall(base, { method: "GET", path: `/api/admin/reports/${id}`, csrf: false });
  if (got.status !== 200) throw new Error(`GET report ${id} failed: ${got.status} ${got.text.slice(0, 200)}`);
  return { display: got.json.extracted, version: got.json.extractionVersion, json: got.json };
}
async function reportCorrectNew(id, mutate, reason, csrf) {
  const st = await readReportState(baseUrl, id, csrf);
  const body = { previousExtracted: clone(st.display), previousVersion: clone(st.version), extracted: mutate(clone(st.display)), reason };
  return httpCall(baseUrl, { method: "POST", path: `/api/admin/reports/${id}/extraction-corrections`, body, csrfToken: csrf });
}

/* ── 전체 public 테이블 스냅샷·복원(격리 PG 전용) ─────────────────────────── */
async function snapshotAll() {
  const t = await q(`SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE' ORDER BY table_name`);
  const data = {};
  for (const row of t.rows) {
    const name = row.table_name;
    const r = await q(`SELECT coalesce(jsonb_agg(row_to_json(x)), '[]'::jsonb)::text AS j FROM public."${name}" x`);
    data[name] = JSON.parse(r.rows[0].j);
  }
  const seq = await q(`SELECT sequencename, last_value::text AS last_value FROM pg_sequences WHERE schemaname='public' ORDER BY sequencename`);
  data.__seq = seq.rows;
  return data;
}
async function restoreAll(snapshot) {
  const tables = Object.keys(snapshot).filter((k) => k !== "__seq");
  await q(`TRUNCATE ${tables.map((t) => `public."${t}"`).join(", ")} RESTART IDENTITY CASCADE`);
  // 생성 컬럼(is_generated <> NEVER)은 INSERT 대상에서 제외한다.
  const colRows = await q(`SELECT table_name, column_name FROM information_schema.columns
    WHERE table_schema='public' AND is_generated='NEVER' ORDER BY table_name, ordinal_position`);
  const colsByTable = new Map();
  for (const row of colRows.rows) {
    if (!colsByTable.has(row.table_name)) colsByTable.set(row.table_name, []);
    colsByTable.get(row.table_name).push(`"${row.column_name}"`);
  }
  // FK 부모→자식 순서를 모르므로 부족한 행은 다음 패스로 미루며 반복 삽입한다.
  let pending = tables.filter((t) => snapshot[t].length > 0);
  for (let pass = 0; pending.length > 0 && pass < tables.length + 2; pass += 1) {
    const deferred = [];
    let lastError = null;
    for (const t of pending) {
      try {
        const cols = colsByTable.get(t) ?? [];
        const colList = cols.join(", ");
        await q(`INSERT INTO public."${t}" (${colList}) SELECT ${colList} FROM jsonb_populate_recordset(NULL::public."${t}", $1::jsonb)`, [JSON.stringify(snapshot[t])]);
      } catch (error) {
        if (error && error.code === "23503") { deferred.push(t); lastError = error; } else throw error;
      }
    }
    if (deferred.length === pending.length) throw lastError || new Error("restoreAll: FK 순서 해결 실패");
    pending = deferred;
  }
  for (const s of snapshot.__seq) {
    if (s.last_value !== null) await q(`SELECT setval($1, $2::bigint, true)`, [`public.${s.sequencename}`, s.last_value]);
  }
}

function startTreeServer(tree, port, mode = "app") {
  return new Promise((resolve, reject) => {
    const args = [`${SCRIPTS}/serve_tree.mjs`, tree, String(port)];
    if (mode === "index") args.push("index");
    const child = spawn(process.execPath, args, {
      cwd: `${tree}/artifacts/api-server`, env: { ...process.env }, stdio: ["ignore", "pipe", "pipe"],
    });
    let buf = "";
    let settled = false;
    const readyMarker = mode === "index" ? "발송 상태 열 확인" : "READY";
    const done = (err) => { if (!settled) { settled = true; err ? reject(err) : resolve(child); } };
    const checkReady = () => { if (buf.includes(readyMarker)) done(null); };
    child.stdout.on("data", (d) => { buf += d.toString(); checkReady(); });
    child.stderr.on("data", (d) => { buf += d.toString(); });
    child.on("exit", (code) => { if (!buf.includes(readyMarker)) done(new Error(`server exit ${code}: ${buf.slice(-800)}`)); });
    setTimeout(() => done(new Error(`server start timeout: ${buf.slice(-1200)}`)), 20000);
    child.__log = () => buf;
  });
}
async function stopTreeServer(child, logPath = null) {
  if (!child) return;
  await new Promise((resolve) => {
    let finished = false;
    const done = () => { if (!finished) { finished = true; resolve(); } };
    child.once("exit", done);
    child.kill("SIGTERM");
    setTimeout(() => { try { child.kill("SIGKILL"); } catch {} done(); }, 3000);
  });
  await new Promise((resolve) => setTimeout(resolve, 150));
  if (logPath) {
    try { writeFileSync(logPath, child.__log ? child.__log() : ""); } catch {}
  }
}
function runGuard(args) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, [`${SCRIPTS}/rollback_guard.mjs`, ...args], { env: { ...process.env }, stdio: ["ignore", "pipe", "pipe"] });
    let out = "", err = "";
    child.stdout.on("data", (d) => { out += d.toString(); });
    child.stderr.on("data", (d) => { err += d.toString(); });
    child.on("exit", (code) => {
      let json = null;
      try { json = JSON.parse(out.trim().split("\n").pop() || "null"); } catch {}
      resolve({ code, json, stdout: out, stderr: err });
    });
  });
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r6c-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const result = { startedAt: new Date().toISOString(), env: { TREE, HEAD_TREE, R4G_TREE }, phases: {} };
  let headChild = null, r4gChild = null;
  try {
    const s = await httpCall(baseUrl, { method: "GET", path: "/api/admin/auth/session", csrf: false });
    const csrf = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrf !== "string") throw new Error(`session bootstrap failed: ${s.status} ${s.text.slice(0, 200)}`);

    /* ── 1. 새 코드(R6-C)로 봉투 v2 상태 구성 ───────────────────────────── */
    // Report A: 정정#1(S1=100억) → 외부 재파싱(150억) → 정정#2(S2) : H-01 형상
    const rA = nextReceipt();
    const S0 = baseShape("RB-A 최초");
    const B0 = { ...S0, bfKeep: "bf-keep", bfReinforce: { seed: 1 } };
    const { id: idA } = await seedPair(rA, S0, B0);
    const ca1 = await reportCorrectNew(idA, (d) => ({ ...d, legacyNote: "RB-A 정정#1 직후" }), REASON1, csrf);
    check("새 코드(R6-C) 정본 정정#1 200", ca1.status === 200, { status: ca1.status, error: ca1.json?.error });
    const S1 = clone((await dbExtracted(rA)).normal);
    const rowsA1 = await historyRows(rA);
    const r1Id = rowsA1[0].id;
    await setStoredNormal(rA, { ...clone(S1), fundingAmount: 15_000_000_000, legacyNote: "RB-A 자동 재파싱" });
    const ca2 = await reportCorrectNew(idA, (d) => ({ ...d, legacyNote: "RB-A 정정#2 재파싱 후" }), REASON2, csrf);
    check("새 코드(R6-C) 정본 정정#2 200", ca2.status === 200, { status: ca2.status, error: ca2.json?.error });
    const S2 = clone((await dbExtracted(rA)).normal);
    const rowsA2 = await historyRows(rA);
    const r2Id = rowsA2[rowsA2.length - 1].id;
    const envA1 = rowsA2.find((x) => x.id === r1Id).corrected_extracted;
    const envVerOk = (v) => v === 2 || v === 3;
    check("Report A 이력 2건 모두 봉투 v2/v3 + integrity 씰 보유 (R12-B v3 후보 기준)",
      rowsA2.length === 2 && envVerOk(envA1?.__d03CorrectionHistory) && /^sha256:[0-9a-f]{64}$/.test(envA1?.integrity ?? "")
        && rowsA2.every((x) => envVerOk(x.corrected_extracted?.__d03CorrectionHistory)),
      { ids: rowsA2.map((x) => x.id), keys: Object.keys(envA1 ?? {}) });

    // Report B: 정정#1 → 복원 이력(RESTORE 봉투)
    const rB = nextReceipt();
    const { id: idB } = await seedPair(rB, baseShape("RB-B 최초"));
    const cb1 = await reportCorrectNew(idB, (d) => ({ ...d, legacyNote: "RB-B 정정#1" }), REASON1, csrf);
    check("새 코드 Report B 정정#1 200", cb1.status === 200, { status: cb1.status, error: cb1.json?.error });
    const rBFirstId = (await historyRows(rB))[0].id;
    await setStoredNormal(rB, { ...clone((await dbExtracted(rB)).normal), fundingAmount: 7_000_000_000, legacyNote: "RB-B 외부 변경" });
    const stB = await readReportState(baseUrl, idB, csrf);
    const rbRestore = await httpCall(baseUrl, {
      method: "POST", path: `/api/admin/reports/${idB}/extraction-corrections`, csrfToken: csrf,
      body: {
        previousExtracted: clone(stB.display), previousVersion: clone(stB.version),
        extracted: { ...clone(stB.version), legacyNote: "RB-B 외부 변경 후 복원" }, restoreCorrectionId: rBFirstId, reason: REASON3,
      },
    });
    if (rbRestore.status === 200) {
      check("Report B 복원으로 정본이 정정#1 직후 상태로 복귀", (await dbExtracted(rB)).normal?.fundingAmount === 10_000_000_000);
    }
    check("새 코드 Report B 이력 복원 200(RESTORE 봉투 기록)", rbRestore.status === 200, { status: rbRestore.status, error: rbRestore.json?.error });
    const rowsB = await historyRows(rB);
    check("Report B 이력 2건: EDIT 봉투 + RESTORE 봉투(restoreOfCorrectionId=첫 행)",
      rowsB.length === 2 && rowsB[0].corrected_extracted?.operation === "EDIT"
        && rowsB[1].corrected_extracted?.operation === "RESTORE" && rowsB[1].corrected_extracted?.restoreOfCorrectionId === rowsB[0].id,
      rowsB.map((x) => ({ id: x.id, op: x.corrected_extracted?.operation, of: x.corrected_extracted?.restoreOfCorrectionId })));

    // Report C: 평범한 레거시 초안(봉투 키 없음)
    const rC = nextReceipt();
    const { id: idC } = await seedPair(rC, baseShape("RB-C 최초"));
    const legacyId = await insertRawRow({ disclosureId: idC, receiptNo: rC, prev: baseShape("RB-C 최초"), corr: { fundingAmount: 3_000_000_000, legacyNote: "RB-C 옛 초안" }, reason: "RB-C 레거시 초안 이력" });
    // Report D: 비신뢰 봉투 (레거시 동형 초안 — 씰 없음)
    const rD = nextReceipt();
    const { id: idD } = await seedPair(rD, baseShape("RB-D 최초"));
    const unsealedShape = {
      __d03CorrectionHistory: 2, submittedDraft: { fundingAmount: 4_000_000_000, legacyNote: "RB-D 격리 초안" },
      afterStored: { fundingAmount: 4_000_000_000, legacyNote: "RB-D 위장 저장" },
      source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
    };
    const untrustedId = await insertRawRow({ disclosureId: idD, receiptNo: rD, prev: baseShape("RB-D 최초"), corr: unsealedShape, reason: "RB-D 비신뢰 봉투" });

    const pristine = await snapshotAll();
    const envCountBaseline = (await q(`SELECT count(*)::int AS n FROM dart_disclosure_extraction_corrections WHERE corrected_extracted ? '__d03CorrectionHistory'`)).rows[0].n;
    check("기준 상태: 예약 키 봉투 행 5개(정상 direct 4 = Report A 2 + Report B 2, 비신뢰 1) · 레거시 1개", envCountBaseline === 5, { envCountBaseline });
    Object.assign(result.phases, { setup: { rA, idA, r1Id, r2Id, S1, S2, rB, idB, rowsB: rowsB.map((x) => x.id), rC, legacyId, rD, untrustedId, envCountBaseline } });

    /* ── 2. 이전 버전 코드 실측 — HEAD 2d06f523 ───────────────────────────── */
    // HEAD 는 fresh 프로세스에서 ensureDisclosureDispatchSchema 가 트랜잭션 안에서 DDL 을 타 self-deadlock(R2-D 이전 코드)하므로
    // 운영 기동 경로(dist/index.mjs, schema warm-up 완료 후)로 띄워 "성숙한 운영 프로세스" 상태를 재현한다.
    headChild = await startTreeServer(HEAD_TREE, 55601, "index");
    const HEAD_BASE = "http://127.0.0.1:55601";
    const headSess = await httpCall(HEAD_BASE, { method: "GET", path: "/api/admin/auth/session", csrf: false });
    const headCsrf = headSess.json?.csrfToken;
    const headHist = await httpCall(HEAD_BASE, { method: "GET", path: `/api/admin/reports/${idA}/extraction-corrections`, csrf: false });
    const headRow1 = Array.isArray(headHist.json) ? headHist.json.find((x) => x.id === r1Id) : null;
    const headMisread = Boolean(headRow1) && hasMarker(headRow1.correctedExtracted) && (headRow1.correctedExtracted.__d03CorrectionHistory === 2 || headRow1.correctedExtracted.__d03CorrectionHistory === 3)
      && !("submittedDraft" in headRow1) && !("afterStored" in headRow1);
    check("HEAD GET 이력: 신규 봉투를 해독하지 않고 correctedExtracted 로 그대로 노출(봉투 객체 = 일반 초안으로 오인)",
      headHist.status === 200 && headMisread && headRow1.correctedExtracted.submittedDraft?.legacyNote === "RB-A 정정#1 직후",
      { status: headHist.status, row1Keys: headRow1 ? Object.keys(headRow1.correctedExtracted ?? {}) : null,
        row1EnvelopeKeys: headRow1 ? Object.keys(headRow1.correctedExtracted ?? {}) : null,
        row1EnvelopeDraftNote: headRow1?.correctedExtracted?.submittedDraft?.legacyNote ?? null });
    // HEAD 구 UI 복구 경로 그대로: GET 이력의 correctedExtracted(봉투)를 POST extracted 로 보낸다.
    const storedBeforeHead = (await dbExtracted(rA)).normal;
    const histCountBeforeHead = (await historyRows(rA)).length;
    const headPost = await httpCall(HEAD_BASE, {
      method: "POST", path: `/api/admin/reports/${idA}/extraction-corrections`, csrfToken: headCsrf,
      body: { previousExtracted: clone(storedBeforeHead), extracted: clone(headRow1.correctedExtracted), reason: REASON_HEAD },
    });
    const afterHeadDb = await dbExtracted(rA);
    const histAfterHead = await historyRows(rA);
    const headCorruptedNormal = hasMarker(afterHeadDb.normal) && (afterHeadDb.normal.__d03CorrectionHistory === 2 || afterHeadDb.normal.__d03CorrectionHistory === 3);
    const headCorruptedBackfill = hasMarker(afterHeadDb.backfill);
    check("HEAD 구 UI 복구 시뮬레이션 POST: 봉투를 extracted 로 보내면 200 후 보고서 extracted 에 봉투가 저장됨(오염 실측)",
      headPost.status === 200 && headCorruptedNormal && histAfterHead.length === histCountBeforeHead + 1,
      { postStatus: headPost.status, postError: headPost.json?.error,
        normalIsEnvelope: headCorruptedNormal, normalKeys: Object.keys(afterHeadDb.normal ?? {}),
        backfillIsEnvelope: headCorruptedBackfill, historyBefore: histCountBeforeHead, historyAfter: histAfterHead.length });
    result.phases.head = {
      historyStatus: headHist.status, row1Keys: headRow1 ? Object.keys(headRow1) : null,
      row1CorrectedExtractedKeys: headRow1 ? Object.keys(headRow1.correctedExtracted ?? {}) : null,
      misreadAsDraft: headMisread,
      restorePostStatus: headPost.status,
      normalAfter: afterHeadDb.normal, backfillAfter: afterHeadDb.backfill,
      historyCountBefore: histCountBeforeHead, historyCountAfter: histAfterHead.length,
      historyMaxIdAfter: histAfterHead[histAfterHead.length - 1]?.id ?? null,
    };
    await stopTreeServer(headChild, `${OUT_DIR}/head-server.log`); headChild = null;
    try { result.phases.head.serverLogTail = (await import("node:fs")).readFileSync(`${OUT_DIR}/head-server.log`, "utf8").slice(-4000); } catch {}
    await restoreAll(pristine);

    /* ── 3. 이전 버전 코드 실측 — R4-G ─────────────────────────────────────── */
    r4gChild = await startTreeServer(R4G_TREE, 55602);
    const R4G_BASE = "http://127.0.0.1:55602";
    const r4gSess = await httpCall(R4G_BASE, { method: "GET", path: "/api/admin/auth/session", csrf: false });
    const r4gCsrf = r4gSess.json?.csrfToken;
    const r4gHist = await httpCall(R4G_BASE, { method: "GET", path: `/api/admin/reports/${idA}/extraction-corrections`, csrf: false });
    const r4gRow1 = Array.isArray(r4gHist.json) ? r4gHist.json.find((x) => x.id === r1Id) : null;
    const r4gRow2 = Array.isArray(r4gHist.json) ? r4gHist.json.find((x) => x.id === r2Id) : null;
    const r4gDraftMisread = Boolean(r4gRow1) && hasMarker(r4gRow1.submittedDraft) && hasMarker(r4gRow1.correctedExtracted)
      && (r4gRow1.submittedDraft?.__d03CorrectionHistory === 2 || r4gRow1.submittedDraft?.__d03CorrectionHistory === 3);
    check("R4-G GET 이력: submittedDraft·correctedExtracted 가 봉투 객체(관리자 제출 초안으로 오인), afterStoredBasis 는 추정값",
      r4gHist.status === 200 && r4gDraftMisread && r4gRow1.afterStoredBasis === "next-before-stored"
        && r4gRow2?.afterStoredBasis === "current-stored",
      { status: r4gHist.status, row1: r4gRow1 && { basis: r4gRow1.afterStoredBasis, draftKeys: Object.keys(r4gRow1.submittedDraft ?? {}), afterFunding: r4gRow1.afterStored?.fundingAmount },
        row2: r4gRow2 && { basis: r4gRow2.afterStoredBasis } });
    const r4gAfterStored1Funding = r4gRow1?.afterStored?.fundingAmount;
    check("R4-G 이력#1 afterStored = 다음 정정 직전 추정값 150억(실제 정정#1 직후 S1=100억 아님 — EXT-R4-10 회귀)",
      r4gAfterStored1Funding === 15_000_000_000 && S1.fundingAmount === 10_000_000_000,
      { r4gAfter: r4gAfterStored1Funding, directSnapshotS1: S1.fundingAmount });
    // R4-G 복원: restoreCorrectionId 로 이력#1 복원 → 추정값 150억이 저장된다.
    const r4gReport = await httpCall(R4G_BASE, { method: "GET", path: `/api/admin/reports/${idA}`, csrf: false });
    const r4gState = { display: r4gReport.json?.extracted, version: r4gReport.json?.extractionVersion };
    const r4gRestore = await httpCall(R4G_BASE, {
      method: "POST", path: `/api/admin/reports/${idA}/extraction-corrections`, csrfToken: r4gCsrf,
      body: {
        previousExtracted: clone(r4gState.display), previousVersion: clone(r4gState.version),
        extracted: clone(r4gState.version), restoreCorrectionId: r1Id, reason: REASON3,
      },
    });
    const afterR4gDb = await dbExtracted(rA);
    const histAfterR4g = await historyRows(rA);
    const r4gRestoredEstimate = afterR4gDb.normal?.fundingAmount === 15_000_000_000 && afterR4gDb.normal?.legacyNote === "RB-A 자동 재파싱";
    const r4gRestoreRowEnv = histAfterR4g[histAfterR4g.length - 1]?.corrected_extracted;
    check("R4-G 이력#1 복원 200 후 저장값 = 추정 150억(직접 스냅샷 S1 100억 아님). 복원 이력은 봉투 없는 일반 초안",
      r4gRestore.status === 200 && r4gRestoredEstimate && !hasMarker(r4gRestoreRowEnv),
      { status: r4gRestore.status, error: r4gRestore.json?.error, fundingAfter: afterR4gDb.normal?.fundingAmount,
        noteAfter: afterR4gDb.normal?.legacyNote, restoreHistoryRowHasEnvelope: hasMarker(r4gRestoreRowEnv) });
    result.phases.r4g = {
      historyStatus: r4gHist.status,
      row1: r4gRow1 ? { basis: r4gRow1.afterStoredBasis, submittedDraftKeys: Object.keys(r4gRow1.submittedDraft ?? {}),
        submittedDraftIsEnvelope: hasMarker(r4gRow1.submittedDraft), afterStoredFunding: r4gRow1.afterStored?.fundingAmount } : null,
      row2: r4gRow2 ? { basis: r4gRow2.afterStoredBasis, submittedDraftIsEnvelope: hasMarker(r4gRow2.submittedDraft) } : null,
      restoreStatus: r4gRestore.status,
      normalAfterRestore: afterR4gDb.normal,
      restoreHistoryRow: r4gRestoreRowEnv ?? null,
      historyCountAfter: histAfterR4g.length,
    };
    await stopTreeServer(r4gChild, `${OUT_DIR}/r4g-server.log`); r4gChild = null;
    await restoreAll(pristine);

    /* ── 4. 다운그레이드 안전 가드 ────────────────────────────────────────── */
    const guardBase = ["--dsn", process.env.DATABASE_URL, "--module", `${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`,
      "--pg-module", `${TREE}/artifacts/api-server/package.json`];
    const backup1 = `${OUT_DIR}/rollback-backup-1.json`;
    const backup2 = `${OUT_DIR}/rollback-backup-2.json`;
    // R7-C: 가드는 기존 백업 파일을 덮어쓰지 않는다(RB-05). 재다운그레이드는 새 백업 경로를 쓴다.
    const backup3 = `${OUT_DIR}/rollback-backup-3.json`;

    const gCheck = await runGuard([...guardBase, "--mode", "check"]);
    check("가드 check: 봉투 잔존으로 롤백 차단(rc=2) · direct 4·untrusted 1·legacy 1",
      gCheck.code === 2 && gCheck.json?.summary?.directEnvelopeRows === 4 && gCheck.json?.summary?.untrustedEnvelopeRows === 1
        && gCheck.json?.summary?.legacyRows === 1 && gCheck.json?.rollbackAllowed === false,
      { code: gCheck.code, summary: gCheck.json?.summary, rows: gCheck.json?.nonLegacyRows });

    const gBlocked = await runGuard([...guardBase, "--mode", "downgrade", "--backup", backup1]);
    const envAfterBlocked = (await q(`SELECT count(*)::int AS n FROM dart_disclosure_extraction_corrections WHERE corrected_extracted ? '__d03CorrectionHistory'`)).rows[0].n;
    check("가드 downgrade(기본): 비신뢰 봉투가 있어 차단(rc=3) · DB 무변경(봉투 5행 유지)",
      gBlocked.code === 3 && gBlocked.json?.blocked === true && envAfterBlocked === 5,
      { code: gBlocked.code, json: gBlocked.json, envAfterBlocked });

    const gDown = await runGuard([...guardBase, "--mode", "downgrade", "--backup", backup1, "--allow-untrusted"]);
    const envAfterDown = (await q(`SELECT count(*)::int AS n FROM dart_disclosure_extraction_corrections WHERE corrected_extracted ? '__d03CorrectionHistory'`)).rows[0].n;
    const rowsAfterDown = (await q(`SELECT id, corrected_extracted FROM dart_disclosure_extraction_corrections ORDER BY id`)).rows;
    const rowCAfter = rowsAfterDown.find((x) => x.id === legacyId)?.corrected_extracted;
    const rowA1After = rowsAfterDown.find((x) => x.id === r1Id)?.corrected_extracted;
    const rowDAfter = rowsAfterDown.find((x) => x.id === untrustedId)?.corrected_extracted;
    const backupFile1 = JSON.parse((await import("node:fs")).readFileSync(backup1, "utf8"));
    check("가드 downgrade(--allow-untrusted): 봉투 0행 · direct 4행은 submittedDraft 로 · 비신뢰 1행은 대체 초안으로 · 레거시 불변 · 아카이브 sha256 기록",
      gDown.code === 0 && envAfterDown === 0 && gDown.json?.downgraded === 5 && gDown.json?.remainingEnvelopeRows === 0
        && !hasMarker(rowA1After) && rowA1After?.legacyNote === "RB-A 정정#1 직후"
        && !hasMarker(rowDAfter) && rowDAfter?.legacyNote === "RB-D 격리 초안"
        && !hasMarker(rowCAfter) && rowCAfter?.legacyNote === "RB-C 옛 초안"
        && backupFile1.rows?.length === 5 && /^[0-9a-f]{64}$/.test(backupFile1.sha256 ?? ""),
      { code: gDown.code, json: gDown.json, envAfterDown, rowA1After, rowDAfter, rowCAfter,
        backupRows: backupFile1.rows?.map((x) => ({ id: x.id, action: x.action, issue: x.issue })), backupSha256: backupFile1.sha256 });

    // 왕복: restore-backup 으로 원 봉투 복원
    const gRestore = await runGuard([...guardBase, "--mode", "restore-backup", "--backup", backup1]);
    const envAfterRoundtrip = (await q(`SELECT count(*)::int AS n FROM dart_disclosure_extraction_corrections WHERE corrected_extracted ? '__d03CorrectionHistory'`)).rows[0].n;
    const r1RawAfterRoundtrip = (await q(`SELECT corrected_extracted FROM dart_disclosure_extraction_corrections WHERE id=$1`, [r1Id])).rows[0].corrected_extracted;
    const pristineR1 = pristine.dart_disclosure_extraction_corrections.find((x) => x.id === r1Id).corrected_extracted;
    check("가드 restore-backup: 아카이브로 원 봉투 정확히 복원(봉투 5행·값 일치)",
      gRestore.code === 0 && gRestore.json?.mismatches?.length === 0 && envAfterRoundtrip === 5
        && JSON.stringify(r1RawAfterRoundtrip) === JSON.stringify(pristineR1),
      { code: gRestore.code, restored: gRestore.json?.restored, envAfterRoundtrip });

    // 다시 다운그레이드(롤백 상태)
    const gDown2 = await runGuard([...guardBase, "--mode", "downgrade", "--backup", backup2, "--allow-untrusted"]);
    check("가드 downgrade 2회차: 봉투 0행(롤백 가능 상태)",
      gDown2.code === 0 && gDown2.json?.remainingEnvelopeRows === 0, { code: gDown2.code, json: gDown2.json });

    /* ── 5. 다운그레이드 후 이전 코드 재확인(봉투 오인 없음) ───────────────── */
    const backupDrafts = new Map(backupFile1.rows.map((x) => [x.id, x.downgradedDraft]));
    headChild = await startTreeServer(HEAD_TREE, 55601, "index");
    const headHist2 = await httpCall(HEAD_BASE, { method: "GET", path: `/api/admin/reports/${idA}/extraction-corrections`, csrf: false });
    const headRow1b = Array.isArray(headHist2.json) ? headHist2.json.find((x) => x.id === r1Id) : null;
    const headPlainDraft = Boolean(headRow1b) && !hasMarker(headRow1b.correctedExtracted)
      && JSON.stringify(headRow1b.correctedExtracted) === JSON.stringify(backupDrafts.get(r1Id));
    check("다운그레이드 후 HEAD GET: 이력#1 correctedExtracted = 평문 제출 초안(봉투 키 없음)",
      headHist2.status === 200 && headPlainDraft,
      { status: headHist2.status, keys: headRow1b ? Object.keys(headRow1b.correctedExtracted ?? {}) : null,
        note: headRow1b?.correctedExtracted?.legacyNote ?? null });
    // HEAD 구 UI 복구 시뮬레이션 재실행 → 평문 초안이 저장되고 봉투 오염 없음
    const headSess2 = await httpCall(HEAD_BASE, { method: "GET", path: "/api/admin/auth/session", csrf: false });
    const storedBeforeHead2 = (await dbExtracted(rA)).normal;
    const headPost2 = await httpCall(HEAD_BASE, {
      method: "POST", path: `/api/admin/reports/${idA}/extraction-corrections`, csrfToken: headSess2.json?.csrfToken,
      body: { previousExtracted: clone(storedBeforeHead2), extracted: clone(headRow1b.correctedExtracted), reason: REASON_HEAD },
    });
    const afterHeadDb2 = await dbExtracted(rA);
    check("다운그레이드 후 HEAD 구 UI 복구 시뮬레이션: 200 · 저장 extracted 는 평문 초안(봉투 오염 없음)",
      headPost2.status === 200 && !hasMarker(afterHeadDb2.normal) && afterHeadDb2.normal?.legacyNote === "RB-A 정정#1 직후",
      { status: headPost2.status, normal: afterHeadDb2.normal });
    await stopTreeServer(headChild, `${OUT_DIR}/head-server-after-downgrade.log`); headChild = null;
    await restoreAll(pristine);
    const gDown3 = await runGuard([...guardBase, "--mode", "downgrade", "--backup", backup3, "--allow-untrusted"]);
    check("다운그레이드 후 R4-G 재확인 전 상태 복원·재다운그레이드 성공", gDown3.code === 0 && gDown3.json?.remainingEnvelopeRows === 0, { code: gDown3.code });

    r4gChild = await startTreeServer(R4G_TREE, 55602);
    const r4gHist2 = await httpCall(R4G_BASE, { method: "GET", path: `/api/admin/reports/${idA}/extraction-corrections`, csrf: false });
    const r4gRow1b = Array.isArray(r4gHist2.json) ? r4gHist2.json.find((x) => x.id === r1Id) : null;
    const r4gRow1bDraft = r4gRow1b?.submittedDraft ?? r4gRow1b?.correctedExtracted;
    const r4gPlainDraft = Boolean(r4gRow1b) && !hasMarker(r4gRow1bDraft) && !hasMarker(r4gRow1b.correctedExtracted)
      && JSON.stringify(r4gRow1bDraft) === JSON.stringify(backupDrafts.get(r1Id));
    check("다운그레이드 후 R4-G GET: submittedDraft·correctedExtracted = 평문 제출 초안(봉투 키 없음)",
      r4gHist2.status === 200 && r4gPlainDraft,
      { status: r4gHist2.status, keys: r4gRow1b ? Object.keys(r4gRow1bDraft ?? {}) : null, note: r4gRow1bDraft?.legacyNote ?? null });
    await stopTreeServer(r4gChild); r4gChild = null;

    result.phases.guard = {
      check: { code: gCheck.code, summary: gCheck.json?.summary, rows: gCheck.json?.nonLegacyRows },
      blocked: { code: gBlocked.code, json: gBlocked.json, envAfterBlocked },
      downgrade: { code: gDown.code, json: gDown.json, backupSha256: backupFile1.sha256,
        backupActions: backupFile1.rows?.map((x) => ({ id: x.id, action: x.action, issue: x.issue })) },
      restoreBackup: { code: gRestore.code, json: gRestore.json, envAfterRoundtrip },
      downgrade2: { code: gDown2.code, json: gDown2.json },
      headAfterDowngrade: {
        historyStatus: headHist2.status, rowKeys: headRow1b ? Object.keys(headRow1b.correctedExtracted ?? {}) : null,
        draftNote: headRow1b?.correctedExtracted?.legacyNote ?? null,
        restorePostStatus: headPost2.status, normalAfter: afterHeadDb2.normal,
      },
      r4gAfterDowngrade: { historyStatus: r4gHist2.status, draftKeys: r4gRow1b ? Object.keys(r4gRow1bDraft ?? {}) : null, draftNote: r4gRow1bDraft?.legacyNote ?? null },
    };
    result.summary = {
      total: checks.length, pass: checks.filter((x) => x.pass).length, fail: checks.filter((x) => !x.pass).length,
      failed: checks.filter((x) => !x.pass).map((x) => x.name),
    };
    result.checks = checks;
    result.finishedAt = new Date().toISOString();
    writeFileSync(`${OUT_DIR}/r7c-rollback-legacy.json`, JSON.stringify(result, null, 2) + "\n");
    for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.name}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 900)}`));
    console.log("SUMMARY", JSON.stringify(result.summary));
  } finally {
    if (headChild) await stopTreeServer(headChild);
    if (r4gChild) await stopTreeServer(r4gChild);
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve) => server.close(() => resolve()));
    await client.end();
  }
}
await main().then(() => process.exit(checks.length > 0 && checks.every((c) => c.pass) ? 0 : 1)).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r7c-rollback-legacy.json`, JSON.stringify({ error: String((error && error.stack) || error), checks }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
