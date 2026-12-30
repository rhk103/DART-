// D-03 P2-R9-B — EXT-R8-08(power-map RESTORE 귀속 연결) · EXT-R8-06(분모 시점·경고 신원·확인 표지) ·
//                  EXT-R8-04(소유 단위 분리) · EXT-R8-05(강한 물리 행 신원 우선) 실제 HTTP 실측.
//   env: DATABASE_URL · R2B_TREE (격리 트리) · R2B_OUT_DIR · R9B_PHASE (pre|post)
//   pre  = R8-G 기준선 dist (교정 전) — 결함 재현
//   post = R9-B 교정 dist — 전건 PASS + 거부 요청 시 공시·사본·이력 변경 0 검증
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const PHASE = process.env.R9B_PHASE || process.env.R8C_PHASE || process.env.R8B_PHASE || "post";
const TAG = process.env.R2B_TAG || "r9b";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;
const snap = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);
const { encodeCorrectionHistoryEnvelope } = snap;

const TOKEN = "r9b-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 R9B 검증 법인";
const STOCK = "654323";
const REPORT_DATE = "2099-12-30";
const REASON = "R9-B 검증용 정정 사유 — 원문 대조 확인";
const REASON2 = "R9-B 검증용 두 번째 정정 사유 — 원문 대조 확인";
const REASON3 = "R9-B 검증용 복원 사유 — 이전 이력 복구 확인";
const REASON_ACK = "R9-B 검증용 확인 사유 — 범위 확인 후 저장";

const clone = (v) => JSON.parse(JSON.stringify(v));
function stable(v) {
  if (Array.isArray(v)) return v.map(stable);
  if (v && typeof v === "object") return Object.fromEntries(Object.keys(v).sort().map((k) => [k, stable(v[k])]));
  return v;
}
const canon = (v) => JSON.stringify(stable(v));
const sha = (v) => createHash("sha256").update(typeof v === "string" ? v : canon(v)).digest("hex");
const has = (obj, key) => Boolean(obj) && typeof obj === "object" && Object.prototype.hasOwnProperty.call(obj, key);
const recips = (e) => (Array.isArray(e?.recipientDetails) ? e.recipientDetails : []);
const parseIdentity = (warning) => { try { return JSON.parse(warning.identity); } catch { return null; } };

const cases = [];
let baseUrl = "";
let client;
let csrfTokenGlobal = "";

function newCase(caseId, title) {
  const c = { caseId, title, checks: [], pass: false };
  cases.push(c);
  c.add = (name, pass, detail) => c.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });
  c.finish = () => { c.pass = c.checks.length > 0 && c.checks.every((x) => x.pass); return c; };
  return c;
}
let receiptSeq = 0;
const nextReceipt = () => `20991230${String(++receiptSeq).padStart(7, "0")}`;
async function q(sql, params = []) { return client.query(sql, params); }

const baseShape = (note) => ({ fundingAmount: 10_000_000_000, conversionPrice: 5_000, legacyNote: note });

async function seedPair(receiptNo, normalV, backfillV) {
  const ins = await q(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, market_cap, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5, $6::jsonb, 'summary', $7, 'sent') RETURNING id`,
    [receiptNo, REPORT_DATE, CORP, STOCK, null, JSON.stringify(normalV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  const id = ins.rows[0].id;
  if (backfillV !== undefined) {
    await q(
      `INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
       VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, $6)`,
      [receiptNo, REPORT_DATE, CORP, STOCK, JSON.stringify(backfillV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
  }
  return { id, receiptNo };
}
async function setStoredNormal(receiptNo, value) {
  await q("UPDATE dart_disclosures SET extracted = $2::jsonb WHERE receipt_no = $1", [receiptNo, JSON.stringify(value)]);
}
async function setStoredBackfill(receiptNo, value) {
  await q("UPDATE dart_power_map_disclosures SET extracted = $2::jsonb WHERE receipt_no = $1", [receiptNo, JSON.stringify(value)]);
}
async function dbExtracted(receiptNo) {
  const n = await q("SELECT extracted::text AS t FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
  const b = await q("SELECT extracted::text AS t FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo]);
  return { normal: n.rows[0]?.t ? JSON.parse(n.rows[0].t) : null, backfill: b.rows[0]?.t ? JSON.parse(b.rows[0].t) : null };
}
async function historyRows(receiptNo) {
  const r = await q(
    `SELECT id, disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at
       FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY id ASC`, [receiptNo]);
  return r.rows;
}
async function stateDigest(receiptNos) {
  const out = { normal: {}, backfill: {}, history: {} };
  for (const r of receiptNos) {
    const ex = await dbExtracted(r);
    out.normal[r] = sha(ex.normal);
    out.backfill[r] = sha(ex.backfill);
    const hist = await historyRows(r);
    out.history[r] = sha(hist.map((h) => ({
      id: h.id, disclosureId: h.disclosure_id, receiptNo: h.receipt_no,
      prev: h.previous_extracted, corr: h.corrected_extracted, reason: h.reason, createdAt: h.created_at,
    })));
  }
  return out;
}
async function insertCorrectionRow({ disclosureId, receiptNo, prev, corr, reason, createdAt = null }) {
  const r = await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     VALUES ($1, $2, $3::jsonb, $4::jsonb, $5, COALESCE($6::timestamptz, now())) RETURNING id`,
    [disclosureId ?? null, receiptNo, JSON.stringify(prev), JSON.stringify(corr), reason, createdAt]);
  return r.rows[0].id;
}

async function httpCall({ method = "POST", path, body, csrf = true, csrfToken }) {
  const headers = { cookie: COOKIE };
  if (body !== undefined) headers["content-type"] = "application/json";
  if (csrf && csrfToken) headers["x-csrf-token"] = csrfToken;
  const started = Date.now();
  const res = await fetch(`${baseUrl}${path}`, {
    method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal: AbortSignal.timeout(30000),
  });
  const text = await res.text();
  let json = null;
  try { json = text ? JSON.parse(text) : null; } catch { json = null; }
  if (HTTP_LOG) appendFileSync(HTTP_LOG, JSON.stringify({ ts: new Date().toISOString(), method, path, status: res.status, durationMs: Date.now() - started }) + "\n");
  return { status: res.status, json, text };
}
const getReport = (id) => httpCall({ method: "GET", path: `/api/admin/reports/${id}`, csrf: false });
const postReport = (id, body, csrfToken) => httpCall({ method: "POST", path: `/api/admin/reports/${id}/extraction-corrections`, body, csrfToken });
const getReportHistory = (id) => httpCall({ method: "GET", path: `/api/admin/reports/${id}/extraction-corrections`, csrf: false });
const postPm = (receiptNo, sourceType, body, csrfToken) =>
  httpCall({ method: "POST", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}/extraction-corrections?sourceType=${sourceType}`, body, csrfToken });
const getPmSource = (receiptNo, sourceType) =>
  httpCall({ method: "GET", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}?sourceType=${sourceType}`, csrf: false });
const getPmHistory = (receiptNo) =>
  httpCall({ method: "GET", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}/extraction-corrections`, csrf: false });

async function readReportState(id) {
  const got = await getReport(id);
  if (got.status !== 200) throw new Error(`GET report ${id} failed: ${got.status} ${got.text.slice(0, 200)}`);
  return { display: got.json.extracted, version: got.json.extractionVersion, json: got.json };
}
async function reportCorrect(id, mutate, reason = REASON, extra = {}, csrf = csrfTokenGlobal) {
  const st = await readReportState(id);
  const body = {
    previousExtracted: clone(st.display), previousVersion: clone(st.version),
    extracted: mutate(clone(st.display)), reason, ...extra,
  };
  return { res: await postReport(id, body, csrf), beforeDisplay: st.display, beforeVersion: st.version };
}
async function reportRestore(id, correctionId, opts = {}) {
  const st = opts.state ?? await readReportState(id);
  const body = {
    previousExtracted: clone(st.display), previousVersion: clone(opts.version ?? st.version),
    extracted: clone(opts.extracted ?? st.version), restoreCorrectionId: correctionId, reason: opts.reason ?? REASON3,
    ...(opts.extra ?? {}),
  };
  return postReport(id, body, opts.csrf ?? csrfTokenGlobal);
}
async function pmRestore(receiptNo, sourceType, correctionId, opts = {}) {
  const src = await getPmSource(receiptNo, sourceType);
  const stored = src.json.extracted;
  const body = {
    previousExtracted: clone(stored), previousVersion: clone(opts.version ?? stored),
    extracted: clone(stored), restoreCorrectionId: correctionId, reason: opts.reason ?? REASON3,
    ...(opts.extra ?? {}),
  };
  return postPm(receiptNo, sourceType, body, opts.csrf ?? csrfTokenGlobal);
}
const conflictWarnings = (res, label) => {
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  const picked = label === undefined ? conflicts : conflicts.filter((x) => (label === "정정 extracted" ? x.label === "정정 extracted" : String(x.label).includes(label)));
  return { conflicts, picked, warnings: picked.flatMap((x) => (Array.isArray(x.warnings) ? x.warnings : [])) };
};
const ISSUANCE = (over = {}) => ({
  subscriptionCompetitionRate: null, subscriptionShares: null, subscriptionRate: null, subscriptionAmount: null,
  paidAmount: null, plannedAmount: null, issuedAmount: null, plannedShares: null, issuedShares: null,
  resultDate: null, status: null, unissuedTreatment: null, ...over,
});
const historyById = (rows, id) => (Array.isArray(rows) ? rows.find((r) => r.id === id) : undefined);

const editEnv = (note, overrides = {}) => encodeCorrectionHistoryEnvelope({
  submittedDraft: baseShape(`${note} 초안`),
  afterStored: { fundingAmount: 10_000_000_000, conversionPrice: 5_000, legacyNote: `${note} 직후`, lowestAdjustmentPrice: 9_000 },
  source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null, ...overrides,
});
const restoreEnv = (restoreOf, note, overrides = {}) => encodeCorrectionHistoryEnvelope({
  submittedDraft: baseShape(`${note} 초안`),
  afterStored: { fundingAmount: 10_000_000_000, conversionPrice: 4_000, legacyNote: `${note} 복원 직후`, lowestAdjustmentPrice: 8_000 },
  source: "disclosure", operation: "RESTORE", restoreOfCorrectionId: restoreOf, ...overrides,
});

/* ══════════ A. EXT-R8-08 — power-map RESTORE 귀속·참조 검증 연결 ══════════ */

/* ── R9B-01 (정상 RESTORE): reports 정상 경로로 만든 RESTORE 봉투를 power-map 에서 복원 → 200 ── */
async function r9b01() {
  const c = newCase("R9B-01", "power-map 정상 RESTORE — reports 복원으로 만든 RESTORE 봉투를 power-map(disclosure)에서 복원 → 200·정본/사본 복원·이력 RESTORE 봉투·목록 verified");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R9B01 최초"), baseShape("R9B01 최초"));
  const c1 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "R9B01 정정#1" }), REASON);
  const c2 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "R9B01 정정#2" }), REASON2);
  const id1 = (await historyRows(r))[0].id;
  const rres = await reportRestore(id, id1);
  const restoreRow = (await historyRows(r)).slice(-1)[0];
  c.add("사전: reports 편집 2건·복원 200 → RESTORE 봉투 생성(restoreOf=#1)", c1.res.status === 200 && c2.res.status === 200 && rres.status === 200
    && restoreRow.corrected_extracted?.operation === "RESTORE" && restoreRow.corrected_extracted?.restoreOfCorrectionId === id1,
    { c1: c1.res.status, c2: c2.res.status, restore: rres.status, op: restoreRow.corrected_extracted?.operation });
  const snapshot = restoreRow.corrected_extracted?.afterStored;
  // 외부 변경으로 현재 값이 스냅샷과 다르게 만든다(RESTORE_NO_CHANGE 로 가려지지 않게).
  await setStoredNormal(r, { ...clone((await dbExtracted(r)).normal), legacyNote: "R9B01 외부 변경" });
  const beforeHist = (await historyRows(r)).length;
  const res = await pmRestore(r, "disclosure", restoreRow.id);
  const dbAfter = await dbExtracted(r);
  c.add("교정 후: power-map 복원 200(정상 RESTORE — 이전 409 RESTORE_SNAPSHOT_UNVERIFIED 차단 해소)", res.status === 200,
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue, error: String(res.json?.error ?? "").slice(0, 240),
      preNote: PHASE === "pre" ? "pre: 기준선은 409 재현" : undefined });
  c.add("정본·사본 legacyNote 가 스냅샷 값으로 복원", dbAfter.normal?.legacyNote === snapshot?.legacyNote && dbAfter.backfill?.legacyNote === snapshot?.legacyNote,
    { normalNote: dbAfter.normal?.legacyNote, backfillNote: dbAfter.backfill?.legacyNote, snapshotNote: snapshot?.legacyNote });
  const hist = await historyRows(r);
  const newRow = hist[hist.length - 1];
  c.add("이력 +1 · 새 봉투 operation RESTORE · restoreOfCorrectionId=복원 대상 RESTORE 행", hist.length === beforeHist + 1
    && newRow?.corrected_extracted?.operation === "RESTORE" && newRow?.corrected_extracted?.restoreOfCorrectionId === restoreRow.id
    && newRow?.disclosure_id === id,
    { before: beforeHist, after: hist.length, op: newRow?.corrected_extracted?.operation, of: newRow?.corrected_extracted?.restoreOfCorrectionId, target: restoreRow.id });
  const list = await getPmHistory(r);
  const show = historyById(list.json, newRow.id);
  c.add("power-map 이력 목록 GET: 새 RESTORE 행 attributionStatus verified · restorable true", list.status === 200
    && show?.attributionStatus === "verified" && show?.restorationOperation === "RESTORE" && show?.restorable === true,
    { status: list.status, s: show?.attributionStatus, op: show?.restorationOperation, r: show?.restorable });
  return c.finish();
}

/* ── R9B-02: power-map RESTORE 봉투가 다른 공시 이력 참조 → FOREIGN_SCOPE 거부·무변경 ── */
async function r9b02() {
  const c = newCase("R9B-02", "power-map RESTORE 봉투가 다른 공시 이력 참조 → 교정 후 409 RESTORE_TARGET_FOREIGN_SCOPE·무변경");
  const rA = nextReceipt();
  const rB = nextReceipt();
  const a = await seedPair(rA, baseShape("R9B02 A 최초"), baseShape("R9B02 A 최초"));
  const b = await seedPair(rB, baseShape("R9B02 B 최초"), baseShape("R9B02 B 최초"));
  await reportCorrect(b.id, (d) => ({ ...d, legacyNote: "R9B02 B 정정#1" }), REASON);
  const b1 = (await historyRows(rB))[0].id;
  const curA = (await dbExtracted(rA)).normal;
  const rowId = await insertCorrectionRow({
    disclosureId: a.id, receiptNo: rA, prev: curA, corr: restoreEnv(b1, "R9B02 타 공시 참조"), reason: "R9B02 타 공시 대상 참조",
  });
  const before = await stateDigest([rA, rB]);
  const res = await pmRestore(rA, "disclosure", rowId);
  const after = await stateDigest([rA, rB]);
  c.add("교정 후: 409 RESTORE_SNAPSHOT_UNVERIFIED · attributionIssue=RESTORE_TARGET_FOREIGN_SCOPE",
    res.status === 409 && res.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && res.json?.attributionIssue === "RESTORE_TARGET_FOREIGN_SCOPE",
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue, error: String(res.json?.error ?? "").slice(0, 200) });
  c.add("거부 후 A·B 정본·사본·이력 변경 0", canon(before) === canon(after), { before, after });
  return c.finish();
}

/* ── R9B-03: 존재하지 않는 대상(restoreOf=삭제된 ID) 참조 → RESTORE_TARGET_MISSING ── */
async function r9b03() {
  const c = newCase("R9B-03", "power-map RESTORE 봉투가 존재하지 않는 대상 참조 → 교정 후 409 RESTORE_TARGET_MISSING·무변경");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R9B03 최초"), baseShape("R9B03 최초"));
  const cur = (await dbExtracted(r)).normal;
  const deletedTargetId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: cur, corr: editEnv("R9B03 삭제될 대상"), reason: "R9B03 삭제될 대상 이력",
  });
  await q("DELETE FROM dart_disclosure_extraction_corrections WHERE id = $1", [deletedTargetId]);
  const rowId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: cur, corr: restoreEnv(deletedTargetId, "R9B03 없는 대상"), reason: "R9B03 없는 대상 참조 봉투",
  });
  const before = await stateDigest([r]);
  const res = await pmRestore(r, "disclosure", rowId);
  const after = await stateDigest([r]);
  c.add("교정 후: 409 · attributionIssue=RESTORE_TARGET_MISSING",
    res.status === 409 && res.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && res.json?.attributionIssue === "RESTORE_TARGET_MISSING",
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue });
  c.add("거부 후 변경 0", canon(before) === canon(after), { before, after });
  return c.finish();
}

/* ── R9B-04: RESTORE 봉투가 레거시 이력 참조 → RESTORE_TARGET_UNVERIFIED ── */
async function r9b04() {
  const c = newCase("R9B-04", "power-map RESTORE 봉투가 레거시 이력 참조 → 교정 후 409 RESTORE_TARGET_UNVERIFIED·무변경");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R9B04 최초"), baseShape("R9B04 최초"));
  const legacyId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: baseShape("R9B04 직전"), corr: { legacyNote: "R9B04 레거시 초안" }, reason: "R9B04 레거시 대상",
  });
  const cur = (await dbExtracted(r)).normal;
  const rowId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: cur, corr: restoreEnv(legacyId, "R9B04 레거시 대상"), reason: "R9B04 레거시 대상 RESTORE 봉투",
  });
  const before = await stateDigest([r]);
  const res = await pmRestore(r, "disclosure", rowId);
  const after = await stateDigest([r]);
  c.add("교정 후: 409 · attributionIssue=RESTORE_TARGET_UNVERIFIED",
    res.status === 409 && res.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && res.json?.attributionIssue === "RESTORE_TARGET_UNVERIFIED",
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue });
  c.add("거부 후 변경 0", canon(before) === canon(after), { before, after });
  return c.finish();
}

/* ── R9B-05: 원천 불일치 참조(disclosure RESTORE → backfill 대상) 거부 · 원천 일치 backfill RESTORE 200 ── */
async function r9b05() {
  const c = newCase("R9B-05", "power-map disclosure RESTORE→backfill 대상 참조 409 SOURCE_ATTRIBUTION_MISMATCH · 원천 일치 backfill RESTORE 200");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R9B05 최초"), baseShape("R9B05 최초"));
  const src = await getPmSource(r, "backfill");
  const stored = src.json.extracted;
  const pb = await postPm(r, "backfill", {
    previousExtracted: clone(stored), previousVersion: clone(stored),
    extracted: { ...clone(stored), legacyNote: "R9B05 보강 정정#1" }, reason: REASON,
  }, csrfTokenGlobal);
  const targetId = (await historyRows(r)).slice(-1)[0].id;
  c.add("사전: backfill 정정 200(backfill EDIT 봉투 생성)", pb.status === 200, { status: pb.status, error: String(pb.json?.error ?? "").slice(0, 200) });
  const cur = (await dbExtracted(r)).normal;
  // disclosure 원천 RESTORE 봉투가 backfill 원천 EDIT 대상 참조 → 원천 불일치.
  const wrongRowId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: cur, corr: restoreEnv(targetId, "R9B05 원천 불일치", { source: "disclosure" }), reason: "R9B05 원천 불일치 RESTORE 봉투",
  });
  const before = await stateDigest([r]);
  const wrong = await pmRestore(r, "disclosure", wrongRowId);
  const afterWrong = await stateDigest([r]);
  c.add("교정 후: 409 · attributionIssue=RESTORE_SOURCE_ATTRIBUTION_MISMATCH · 무변경",
    wrong.status === 409 && wrong.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED"
    && wrong.json?.attributionIssue === "RESTORE_SOURCE_ATTRIBUTION_MISMATCH" && canon(before) === canon(afterWrong),
    { status: wrong.status, code: wrong.json?.code, issue: wrong.json?.attributionIssue });
  // 원천 일치(backfill) RESTORE 봉투 → 200(정상 복원)
  const curB = (await dbExtracted(r)).backfill;
  const okRowId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: curB, corr: restoreEnv(targetId, "R9B05 원천 일치", { source: "backfill" }), reason: "R9B05 원천 일치 RESTORE 봉투",
  });
  await setStoredBackfill(r, { ...clone(curB), legacyNote: "R9B05 보강 외부 변경" });
  const ok = await pmRestore(r, "backfill", okRowId);
  const dbAfter = await dbExtracted(r);
  c.add("원천 일치 backfill RESTORE → 200 · 사본 legacyNote 복원", ok.status === 200 && dbAfter.backfill?.legacyNote === "R9B05 원천 일치 복원 직후",
    { status: ok.status, code: ok.json?.code, issue: ok.json?.attributionIssue, note: dbAfter.backfill?.legacyNote, error: String(ok.json?.error ?? "").slice(0, 200) });
  return c.finish();
}

/* ── R9B-06: 대상 이력 disclosure_id=NULL → DISCLOSURE_IDENTITY_ABSENT ── */
async function r9b06() {
  const c = newCase("R9B-06", "power-map 대상 이력 disclosure_id=NULL(기대 공시 ID 있는데 누락) → 교정 후 409 DISCLOSURE_IDENTITY_ABSENT·무변경");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R9B06 최초"), baseShape("R9B06 최초"));
  const targetId = await insertCorrectionRow({
    disclosureId: null, receiptNo: r, prev: baseShape("R9B06 직전"), corr: editEnv("R9B06 공시 ID 없는 대상"), reason: "R9B06 disclosure_id NULL 대상",
  });
  const cur = (await dbExtracted(r)).normal;
  const rowId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: cur, corr: restoreEnv(targetId, "R9B06 대상 ID 누락"), reason: "R9B06 대상 ID 누락 RESTORE 봉투",
  });
  const before = await stateDigest([r]);
  const res = await pmRestore(r, "disclosure", rowId);
  const after = await stateDigest([r]);
  c.add("교정 후: 409 · attributionIssue=DISCLOSURE_IDENTITY_ABSENT",
    res.status === 409 && res.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && res.json?.attributionIssue === "DISCLOSURE_IDENTITY_ABSENT",
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue });
  c.add("거부 후 변경 0", canon(before) === canon(after), { before, after });
  return c.finish();
}

/* ── R9B-07: power-map 목록 GET 귀속 — 타 접수번호 행 격리·50건 밖 대상 partial 은닉·정확 조회 복원 200 ── */
async function r9b07() {
  const c = newCase("R9B-07", "power-map 이력 목록 범위 귀속 — 다른 접수번호 행 RECEIPT_SCOPE_MISMATCH·50건 밖 RESTORE 대상 partial 은닉·정확 조회 복원 200");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R9B07 최초"), baseShape("R9B07 최초"));
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "R9B07 기준 정정" }), REASON);
  const targetId = (await historyRows(r))[0].id;
  await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     SELECT $1, $2, jsonb_build_object('legacyNote', 'R9B07 before ' || i), jsonb_build_object('legacyNote', 'R9B07 legacy ' || i),
            'R9B07 목록 밀기 ' || i, '2099-12-30T12:00:00+09:00'::timestamptz + (i * interval '1 second')
       FROM generate_series(1, 55) AS s(i)`, [id, r]);
  const cur = (await dbExtracted(r)).normal;
  const restoreRowId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: cur, corr: restoreEnv(targetId, "R9B07 50건 밖 대상"), reason: "R9B07 50건 밖 대상 RESTORE",
    createdAt: "2099-12-30T13:00:00+09:00",
  });
  const rOther = nextReceipt();
  const other = await seedPair(rOther, baseShape("R9B07 다른 공시"));
  const foreignRowId = await insertCorrectionRow({
    disclosureId: other.id, receiptNo: r, prev: cur, corr: editEnv("R9B07 타 공시 ID 행"), reason: "R9B07 타 공시 ID 손상 행",
    createdAt: "2099-12-30T13:00:01+09:00",
  });
  const listRes = await getPmHistory(r);
  const rows = listRes.json;
  const restoreShow = historyById(rows, restoreRowId);
  const foreignShow = historyById(rows, foreignRowId);
  c.add("power-map 목록 GET 50건 · 범위 밖 RESTORE 행 partial·afterStored=null·restorable=false·ATTRIBUTION_MISMATCH",
    listRes.status === 200 && Array.isArray(rows) && rows.length === 50 && restoreShow?.attributionStatus === "partial"
      && restoreShow?.attributionIssue === "RESTORE_TARGET_OUT_OF_VIEW" && restoreShow?.afterStored === null
      && restoreShow?.afterStoredBasis === "UNVERIFIED" && restoreShow?.restorable === false
      && restoreShow?.restoreBlockedReason === "ATTRIBUTION_MISMATCH",
    { status: listRes.status, len: rows?.length, show: restoreShow && { s: restoreShow.attributionStatus, i: restoreShow.attributionIssue, after: restoreShow.afterStored, r: restoreShow.restorable } });
  c.add("같은 접수번호·다른 공시 ID(disclosure_id) 행 → DISCLOSURE_SCOPE_MISMATCH·restorable=false",
    foreignShow?.attributionStatus === "unverified" && foreignShow?.attributionIssue === "DISCLOSURE_SCOPE_MISMATCH" && foreignShow?.restorable === false,
    foreignShow && { s: foreignShow.attributionStatus, i: foreignShow.attributionIssue, r: foreignShow.restorable });
  const res = await pmRestore(r, "disclosure", restoreRowId);
  c.add("50건 밖 대상을 참조하는 RESTORE 행 power-map 복원 200(정확 조회·verified)", res.status === 200,
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue, error: String(res.json?.error ?? "").slice(0, 200) });
  return c.finish();
}

/* ── R9B-08: 기존 기능 회귀 — power-map 정상 EDIT 복원(EDIT 봉투) 200 ── */
async function r9b08() {
  const c = newCase("R9B-08", "power-map 정상 편집 복원(EDIT 봉투) 유지 — 편집 1건 후 외부 변경 → 복원 200");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R9B08 최초"), baseShape("R9B08 최초"));
  const c1 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "R9B08 정정#1" }), REASON);
  const editId = (await historyRows(r))[0].id;
  await setStoredNormal(r, { ...clone((await dbExtracted(r)).normal), legacyNote: "R9B08 외부 변경" });
  const res = await pmRestore(r, "disclosure", editId);
  const dbAfter = await dbExtracted(r);
  c.add("사전: 정정 200 · power-map EDIT 복원 200 · 정본 legacyNote 복원", c1.res.status === 200 && res.status === 200 && dbAfter.normal?.legacyNote === "R9B08 정정#1",
    { c1: c1.res.status, status: res.status, note: dbAfter.normal?.legacyNote, code: res.json?.code, issue: res.json?.attributionIssue });
  return c.finish();
}

/* ══════════ B. EXT-R8-06 — 분모 시점 · 경고 신원 · 확인 표지 잔여 한계 ══════════ */

/* ── R9B-09: 같은 금액 3후보 → NUMERICALLY_EQUIVALENT 표시·신원 결박·후보 구성 변경 시 승계 금지 ── */
async function r9b09() {
  const c = newCase("R9B-09", "결정·발행·납입 60억 동일 금액 3후보 — NUMERICALLY_EQUIVALENT(시점 입증 아님) 표시 + 후보 시점 신원 결박 → 후보 구성 변경 시 기존 확인 승계 400");
  const r = nextReceipt();
  const reportV = { fundingAmount: null, issuanceResult: ISSUANCE({}), legacyNote: "R9B09 동일 금액", recipientDetails: [] };
  const { id } = await seedPair(r, reportV, clone(reportV));
  const mutate = (d) => {
    d.fundingAmount = 60_000_000_000;
    d.issuanceResult = ISSUANCE({ issuedAmount: 60_000_000_000, paidAmount: 60_000_000_000 });
    d.recipientDetails = [{ name: "동일금액조합", allocationRowKey: "ROW-R9B09", investmentAmount: 80_000_000_000, investmentRatio: 133.3 }];
    return d;
  };
  const first = await reportCorrect(id, mutate);
  const { warnings } = conflictWarnings(first.res, "정정 extracted");
  const ind = warnings.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING");
  const payload = ind ? parseIdentity(ind) : null;
  c.add("POST 400 · INDIVIDUAL 경고에 denominatorTimepointVerification=NUMERICALLY_EQUIVALENT · denominatorCandidates 3건",
    first.res.status === 400 && ind?.classification === "CONFLICT" && ind?.denominatorTimepointVerification === "NUMERICALLY_EQUIVALENT"
      && Array.isArray(ind?.denominatorCandidates) && ind.denominatorCandidates.length === 3,
    { status: first.res.status, v: ind?.denominatorTimepointVerification, cands: ind?.denominatorCandidates });
  c.add("신원 JSON: denominatorTimepointVerification · denominatorCandidateTimepoints(3건 정렬) 결박 · 같은 금액 비교 결과(CONFLICT 133.3%)는 유지",
    payload?.denominatorTimepointVerification === "NUMERICALLY_EQUIVALENT"
      && Array.isArray(payload?.denominatorCandidateTimepoints) && payload.denominatorCandidateTimepoints.length === 3
      && payload.denominatorCandidateTimepoints.includes("fundingAmount:decision:60000000000")
      && payload.denominatorCandidateTimepoints.includes("issuanceResult.issuedAmount:issued_result:60000000000")
      && payload.denominatorCandidateTimepoints.includes("issuanceResult.paidAmount:paid_result:60000000000")
      && ind?.derivedRatioPercent === 133.3,
    payload);
  const ack = await reportCorrect(id, mutate, REASON_ACK, { acknowledgeFinancialConflict: true });
  const storedAfterAck = (await dbExtracted(r)).normal;
  const marker = storedAfterAck.financialConsistency;
  c.add("ack=true 저장 200 · 표지 경고에 NUMERICALLY_EQUIVALENT·후보 3건 보존",
    ack.res.status === 200 && marker?.warnings?.some((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && x.denominatorTimepointVerification === "NUMERICALLY_EQUIVALENT"),
    { status: ack.res.status, error: String(ack.res.json?.error ?? "").slice(0, 200), v: marker?.warnings?.[0]?.denominatorTimepointVerification });
  // 후보 구성을 바꾼다(발행·납입 후보 제거 → 결정 단일 후보 60억) — 금액은 같지만 시점 입증 수준이 달라 기존 확인을 승계하면 안 된다.
  const second = await reportCorrect(id, (d) => {
    d.issuanceResult = ISSUANCE({});
    return d;
  });
  const w2 = conflictWarnings(second.res, "정정 extracted").warnings;
  const ind2 = w2.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING");
  c.add("후보 구성 변경(3후보 → 결정 단일 후보 60억) → 같은 금액이지만 400 · 새 신원(SINGLE_SOURCE) · 기존 확인 자동 승계 0",
    second.res.status === 400 && second.res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT" && ind2?.denominatorTimepointVerification === "SINGLE_SOURCE"
      && !marker?.warningIdentities?.includes(ind2?.identity),
    { status: second.res.status, code: second.res.json?.code, v: ind2?.denominatorTimepointVerification, w: w2.slice(0, 2) });
  return c.finish();
}

/* ── R9B-10: name: 대체 신원 명시 경고 ── */
async function r9b10() {
  const c = newCase("R9B-10", "행 키 없는 대상자 — rowIdentityBasis=NAME_FALLBACK·identityNotice 명시·토큰 dr 포함 · 행 키 있는 대상자는 ROW_KEY");
  const r = nextReceipt();
  const { id } = await seedPair(r, { fundingAmount: 2_000_000_000, legacyNote: "R9B10 키 없음", recipientDetails: [] });
  const unkeyed = await reportCorrect(id, (d) => {
    d.recipientDetails = [{ name: "이름만조합", investmentAmount: 3_000_000_000, investmentRatio: 100 }];
    return d;
  });
  const wu = conflictWarnings(unkeyed.res, "정정 extracted").warnings;
  const indU = wu.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING");
  const payloadU = indU ? parseIdentity(indU) : null;
  c.add("키 없는 행: INDIVIDUAL 경고 rowIdentityBasis=NAME_FALLBACK · identityNotice 존재 · 신원 JSON rowIdentityBasis=NAME_FALLBACK",
    Boolean(indU) && indU.rowIdentityBasis === "NAME_FALLBACK" && typeof indU.identityNotice === "string" && indU.identityNotice.includes("이름 기반 대체 신원")
      && payloadU?.rowIdentityBasis === "NAME_FALLBACK",
    { rowIdentityBasis: indU?.rowIdentityBasis, notice: indU?.identityNotice, payload: payloadU && { b: payloadU.rowIdentityBasis, r: payloadU.rowRef } });
  const totalU = wu.find((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING");
  const payloadT = totalU ? parseIdentity(totalU) : null;
  c.add("합계 경고에도 NAME_FALLBACK·identityNotice · rows 토큰에 dr(선언 비율) 포함(같은 이름 대상을 더 구분)",
    Boolean(totalU) && totalU.rowIdentityBasis === "NAME_FALLBACK" && typeof totalU.identityNotice === "string"
      && Array.isArray(payloadT?.composition) && payloadT.composition.some((t) => String(t).includes("name:이름만조합") && String(t).includes("|dr:100")),
    { total: totalU && { b: totalU.rowIdentityBasis, comp: payloadT?.composition } });
  const keyed = await reportCorrect(id, (d) => {
    d.recipientDetails = [{ name: "이름만조합", allocationRowKey: "ROW-R9B10", investmentAmount: 3_000_000_000, investmentRatio: 100 }];
    return d;
  });
  const wk = conflictWarnings(keyed.res, "정정 extracted").warnings;
  const indK = wk.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING");
  c.add("행 키 있는 대상자: rowIdentityBasis=ROW_KEY · identityNotice 없음 · 토큰에 dr 없음", Boolean(indK) && indK.rowIdentityBasis === "ROW_KEY"
    && !has(indK, "identityNotice") && String(parseIdentity(indK)?.rowRef) === "key:ROW-R9B10",
    { b: indK?.rowIdentityBasis, notice: indK?.identityNotice, payload: parseIdentity(indK) });
  return c.finish();
}

/* ── R9B-11: resolvedWarningIdentities 안전 상한(50) · 누락 건수 명시 ── */
async function r9b11() {
  const c = newCase("R9B-11", "resolvedWarningIdentities 상한 — 과거 해소 60건 + 새 해소 1건 → 50건만 보존·resolvedWarningIdentitiesOmitted=11 명시");
  const r = nextReceipt();
  const { id } = await seedPair(r, { fundingAmount: 20_000_000_000, legacyNote: "R9B11 상한", recipientDetails: [] });
  const mutateBoth = (d) => {
    d.recipientDetails = [
      { name: "에이조합", allocationRowKey: "ROW-R9B11A", investmentAmount: 1_000_000_000, investmentRatio: 150 },
      { name: "비조합", allocationRowKey: "ROW-R9B11B", investmentAmount: 1_000_000_000, investmentRatio: 150 },
    ];
    return d;
  };
  const first = await reportCorrect(id, mutateBoth);
  const w = conflictWarnings(first.res, "정정 extracted").warnings;
  if (first.res.status !== 400 || w.length !== 2) {
    c.add("사전: 선언 비율 경고 2건 400", false, { status: first.res.status, warnings: w });
    return c.finish();
  }
  const ids = w.map((x) => x.identity).sort();
  const fakes = Array.from({ length: 60 }, (_, i) => `fake-resolved-${String(i).padStart(3, "0")}`);
  const marker = {
    status: "ACKNOWLEDGED_CONFLICT", basis: "admin_correction_acknowledgement",
    generatedBy: "server_financial_consistency_guard",
    codes: ["DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE"], classifications: ["INVALID_DECLARED_RATIO"],
    warnings: w, warningIdentities: ids, resolvedWarningIdentities: fakes,
    revision: 1, acknowledgedAt: "2026-12-30T00:00:00.000Z", acknowledgedReason: "R9B11 상한 사전 확인",
    evidenceSha256: createHash("sha256").update(JSON.stringify(ids), "utf8").digest("hex"),
  };
  const ackedRecord = { fundingAmount: 20_000_000_000, legacyNote: "R9B11 상한", ...mutateBoth({}), financialConsistency: marker };
  await setStoredNormal(r, ackedRecord);
  // A 만 해소(ratio 150→50) → 경고 1건(B) 유지 · 새 해소 1건(A) 추가.
  const second = await reportCorrect(id, (d) => { d.recipientDetails[0] = { ...d.recipientDetails[0], investmentRatio: 50 }; return d; });
  const stored = (await dbExtracted(r)).normal;
  const m2 = stored.financialConsistency;
  c.add("A 해소 저장 200 · 표지 경고 1건(B) · revision 2", second.res.status === 200 && m2?.warnings?.length === 1 && m2?.revision === 2,
    { status: second.res.status, error: String(second.res.json?.error ?? "").slice(0, 200), rev: m2?.revision, warns: m2?.warnings?.length });
  c.add("resolvedWarningIdentities 상한 50건만 보존 · resolvedWarningIdentitiesOmitted=11 명시(60 과거 + 1 신규 = 61)",
    Array.isArray(m2?.resolvedWarningIdentities) && m2.resolvedWarningIdentities.length === 50 && m2?.resolvedWarningIdentitiesOmitted === 11,
    { len: m2?.resolvedWarningIdentities?.length, omitted: m2?.resolvedWarningIdentitiesOmitted });
  return c.finish();
}

/* ── R9B-12: revision 계보 역행 금지(현재 rev8 · 복원 스냅샷 rev2 → ack 복원 rev9) ── */
async function r9b12() {
  const c = newCase("R9B-12", "revision 계보 역행 금지 — 현재 저장본 rev8 · 복원 스냅샷 rev2 에서 명시 확인 복원 → rev3 이 아니라 rev9 · revisionLineage 보존");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "rev0", recipientDetails: [{ name: "계보조합", allocationRowKey: "ROW-R9B12", investmentAmount: 3_000_000_000, investmentRatio: 100 }] };
  const { id } = await seedPair(r, reportV);
  for (let i = 1; i <= 8; i += 1) {
    const res = await reportCorrect(id, (d) => ({ ...d, legacyNote: `rev${i}` }), REASON_ACK, { acknowledgeFinancialConflict: true });
    if (res.res.status !== 200) { c.add(`사전: ack 저장 #${i} 200`, false, { status: res.res.status, error: String(res.res.json?.error ?? "").slice(0, 200) }); return c.finish(); }
  }
  const hist = await historyRows(r);
  const rev8 = (await dbExtracted(r)).normal.financialConsistency;
  const secondRow = hist[1];
  c.add("사전: ack 저장 8회 → 현재 표지 revision 8 · 스냅샷 #2 의 afterStored 표지 revision 2",
    rev8?.revision === 8 && hist.length === 8 && secondRow?.corrected_extracted?.afterStored?.financialConsistency?.revision === 2,
    { rev8: rev8?.revision, hist: hist.length, snapRev2: secondRow?.corrected_extracted?.afterStored?.financialConsistency?.revision });
  const restored = await reportRestore(id, secondRow.id, { reason: "R9B12 과거 스냅샷(rev2) 명시 확인 복원", extra: { acknowledgeFinancialConflict: true } });
  const after = (await dbExtracted(r)).normal;
  const m = after.financialConsistency;
  c.add("ack 복원 200 · legacyNote rev2 로 복원 · 표지 revision 9(현재 계보 8 이어받음 — 3 으로 역행하지 않음)",
    restored.status === 200 && after.legacyNote === "rev2" && m?.revision === 9,
    { status: restored.status, note: after.legacyNote, rev: m?.revision, error: String(restored.json?.error ?? "").slice(0, 240) });
  c.add("revisionLineage: baselineRevision 8 · carriedRevision 2 · continuedFrom 8 보존",
    m?.revisionLineage?.baselineRevision === 8 && m?.revisionLineage?.carriedRevision === 2 && m?.revisionLineage?.continuedFrom === 8,
    m?.revisionLineage);
  return c.finish();
}

/* ── R9B-13: 안전 정수 경계(분모 무효 · 합계 오버플로 보류) ── */
async function r9b13() {
  const c = newCase("R9B-13", "안전 정수 경계 — 분모 2^53 무효(INVALID_DENOMINATOR_AMOUNT) · 투자금액 합계 안전 정수 초과 → 보류(UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT)");
  {
    const r = nextReceipt();
    const { id } = await seedPair(r, { fundingAmount: null, legacyNote: "R9B13 비안전 분모", recipientDetails: [] });
    const res = await reportCorrect(id, (d) => {
      d.fundingAmount = 9_007_199_254_740_992; // 2^53 — Number.isSafeInteger=false
      d.recipientDetails = [{ name: "비안전분모조합", allocationRowKey: "ROW-R9B13A", investmentAmount: 1_000_000_000, investmentRatio: 50 }];
      return d;
    });
    const { warnings } = conflictWarnings(res.res, "정정 extracted");
    const w = warnings.find((x) => x.code === "INVALID_DENOMINATOR_AMOUNT");
    c.add("분모 2^53 → 400 INVALID_DENOMINATOR_AMOUNT · detail 안전 정수 · 초과 모순 확정 0",
      res.res.status === 400 && Boolean(w) && w.classification === "INVALID_DENOMINATOR_AMOUNT" && String(w.detail).includes("안전 정수")
        && warnings.every((x) => x.code !== "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" && x.code !== "TOTAL_INVESTMENT_EXCEEDS_FUNDING"),
      { status: res.res.status, warnings: warnings.slice(0, 2) });
  }
  {
    const r = nextReceipt();
    const { id } = await seedPair(r, { fundingAmount: null, legacyNote: "R9B13 합계 오버플로", recipientDetails: [] });
    const res = await reportCorrect(id, (d) => {
      d.fundingAmount = 9_000_000_000_000_000; // 안전 정수 최대(9.007e15) 이하
      d.recipientDetails = [
        { name: "오버플로A", allocationRowKey: "ROW-R9B13B", investmentAmount: 5_000_000_000_000_000, investmentRatio: 55.5 },
        { name: "오버플로B", allocationRowKey: "ROW-R9B13C", investmentAmount: 5_000_000_000_000_000, investmentRatio: 55.5 },
      ];
      return d;
    });
    const { warnings } = conflictWarnings(res.res, "정정 extracted");
    const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT");
    c.add("합계 1e16(안전 정수 초과) → 400 UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT(UNVERIFIED_SCOPE) · 확정 CONFLICT 0",
      res.res.status === 400 && res.res.json?.code === "FINANCIAL_CONSISTENCY_CONFLICT" && Boolean(w) && w.classification === "UNVERIFIED_SCOPE"
        && w.scopeReason === "unsafe_integer_amount"
        && warnings.every((x) => x.classification !== "CONFLICT"),
      { status: res.res.status, warnings: warnings.slice(0, 2) });
  }
  return c.finish();
}

/* ── R9B-14: EXT-R8-04 소유 단위 분리·범위 보류·행 순서 불변 ── */
async function r9b14() {
  const c = newCase("R9B-14", "EXT-R8-04 — 같은 금액 다른 그룹 독립 합산(120억) · 같은 원문 셀만 1회 · 근거 없으면 범위 보류(최소~최대)·행 순서 불변 · 같은 그룹 다른 금액 충돌 보류");
  {
    // (a) 서로 다른 두 그룹(다른 원문 금액 셀) 60억 + 60억 → 120억 > 100억 → 확정 120억 초과(보수 범위 120~120).
    const r = nextReceipt();
    const { id } = await seedPair(r, { fundingAmount: 10_000_000_000, legacyNote: "R9B14 다른 그룹", recipientDetails: [] });
    const res = await reportCorrect(id, (d) => {
      d.recipientDetails = [
        { name: "투자그룹 A", allocationRowKey: "ROW-R9B14A", ownership: "GROUP_TOTAL", sourceCellId: "doc-r9b14:t0:r1:c2", investmentAmount: 6_000_000_000, investmentRatio: 60 },
        { name: "투자그룹 B", allocationRowKey: "ROW-R9B14B", ownership: "GROUP_TOTAL", sourceCellId: "doc-r9b14:t0:r2:c2", investmentAmount: 6_000_000_000, investmentRatio: 60 },
      ];
      return d;
    });
    const { warnings } = conflictWarnings(res.res, "정정 extracted");
    const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
    c.add("(a) 서로 다른 두 그룹(다른 소유 단위 셀) 60억+60억 → 각각 합산 120억(120%) · PROVEN · 범위 120억~120억",
      res.res.status === 400 && Boolean(w) && w.totalInvestmentAmount === 12_000_000_000 && w.possibleTotalMin === 12_000_000_000
        && w.possibleTotalMax === 12_000_000_000 && w.ownershipEvidenceStatus === "PROVEN" && w.derivedRatioPercent === 120,
      { status: res.res.status, w });
  }
  {
    // (b) 같은 소유 단위(같은 원문 금액 셀) 60억×2 → 1회 집계 60억 ≤ 100억 → 200.
    const r = nextReceipt();
    const { id } = await seedPair(r, { fundingAmount: 10_000_000_000, legacyNote: "R9B14 같은 그룹", recipientDetails: [] });
    const res = await reportCorrect(id, (d) => {
      d.recipientDetails = [
        { name: "그룹 총액", allocationRowKey: "ROW-R9B14S1", ownership: "GROUP_TOTAL", sourceCellId: "doc-r9b14s:t0:r1:c2", investmentAmount: 6_000_000_000, investmentRatio: 60 },
        { name: "그룹 총액", allocationRowKey: "ROW-R9B14S2", ownership: "GROUP_TOTAL", sourceCellId: "doc-r9b14s:t0:r1:c2", investmentAmount: 6_000_000_000, investmentRatio: 60 },
      ];
      return d;
    });
    c.add("(b) 같은 원문 금액 셀 60억×2 → 1회만 집계 60억 ≤ 100억 → 200", res.res.status === 200,
      { status: res.res.status, error: String(res.res.json?.error ?? "").slice(0, 200) });
  }
  {
    // (c)+(d) 그룹 신원 미확인 같은 금액 60억×2 → 범위 보류(60억~120억) + 행 순서 반전에도 신원 동일.
    const r = nextReceipt();
    const { id } = await seedPair(r, { fundingAmount: 10_000_000_000, legacyNote: "R9B14 신원 미확인", recipientDetails: [] });
    const rowA = { name: "미확인 그룹 A", allocationRowKey: "ROW-R9B14U1", ownership: "GROUP_TOTAL", investmentAmount: 6_000_000_000, investmentRatio: 60 };
    const rowB = { name: "미확인 그룹 B", allocationRowKey: "ROW-R9B14U2", ownership: "GROUP_TOTAL", investmentAmount: 6_000_000_000, investmentRatio: 60 };
    const res1 = await reportCorrect(id, (d) => { d.recipientDetails = [clone(rowA), clone(rowB)]; return d; });
    const w1 = conflictWarnings(res1.res, "정정 extracted").warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
    const res2 = await reportCorrect(id, (d) => { d.recipientDetails = [clone(rowB), clone(rowA)]; return d; });
    const w2 = conflictWarnings(res2.res, "정정 extracted").warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
    c.add("(c) 소유 단위 근거 없는 같은 금액 60억×2 → 60억으로 축약하지 않고 범위 보류(최소 60억~최대 120억 · UNVERIFIED) · 하한 60% 기준 400",
      res1.res.status === 400 && Boolean(w1) && w1.totalInvestmentAmount === 6_000_000_000 && w1.possibleTotalMin === 6_000_000_000
        && w1.possibleTotalMax === 12_000_000_000 && w1.ownershipEvidenceStatus === "UNVERIFIED" && w1.derivedRatioPercent === 60,
      { status: res1.res.status, w: w1 });
    c.add("(d) 행 순서 반전에도 경고 신원(identity) 동일 — 순서 의존 없음", Boolean(w1) && Boolean(w2) && w1.identity === w2.identity,
      { same: w1?.identity === w2?.identity });
  }
  {
    // (e) 같은 그룹 근거에 다른 금액 70억·90억 → 충돌 보류(범위 70억~90억 · CONFLICT) → 조달 80억 초과 가능 → 400.
    const r = nextReceipt();
    const { id } = await seedPair(r, { fundingAmount: 8_000_000_000, legacyNote: "R9B14 같은 그룹 다른 금액", recipientDetails: [] });
    const res = await reportCorrect(id, (d) => {
      d.recipientDetails = [
        { name: "같은 그룹", allocationRowKey: "ROW-R9B14C1", ownership: "GROUP_TOTAL", sourceCellId: "doc-r9b14c:t0:r1:c2", investmentAmount: 7_000_000_000, investmentRatio: 87.5 },
        { name: "같은 그룹", allocationRowKey: "ROW-R9B14C2", ownership: "GROUP_TOTAL", sourceCellId: "doc-r9b14c:t0:r1:c2", investmentAmount: 9_000_000_000, investmentRatio: 112.5 },
      ];
      return d;
    });
    const w = conflictWarnings(res.res, "정정 extracted").warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
    c.add("(e) 같은 소유 단위 근거에 다른 금액 70억·90억 → 충돌 보류(범위 70억~90억 · CONFLICT)",
      res.res.status === 400 && Boolean(w) && w.ownershipEvidenceStatus === "CONFLICT" && w.possibleTotalMin === 7_000_000_000
        && w.possibleTotalMax === 9_000_000_000 && w.totalInvestmentAmount === 7_000_000_000,
      { status: res.res.status, w });
  }
  return c.finish();
}

/* ── R9B-15: EXT-R8-05 강한 물리 행 키 우선(이름 OR 연결 금지) · 키 없는 행만 제한적 이름 호환 ── */
async function r9b15() {
  const c = newCase("R9B-15", "EXT-R8-05 — 강한 물리 행 키 우선: 키 있는 행은 키 일치만(같은 이름 후보여도 개인 금액 초과 INDIVIDUAL 검출) · 키 있는 그룹 후보 이름이 다른 행에 번지지 않음");
  {
    const r = nextReceipt();
    const { id } = await seedPair(r, { fundingAmount: 10_000_000_000, legacyNote: "R9B15 키 우선", recipientDetails: [] });
    const res = await reportCorrect(id, (d) => {
      d.recipientDetails = [
        { name: "투자조합 A", allocationRowKey: "ROW-01", amountStatus: "HELD", investmentAmount: null },
        { name: "투자조합 A", allocationRowKey: "ROW-02", investmentAmount: 12_000_000_000, investmentRatio: 120 },
      ];
      d.amountCandidates = [
        { index: 0, name: "투자조합 A", candidateAmount: 6_000_000_000, amountStatus: "HELD", ownership: "GROUP_TOTAL", allocationRowKey: "ROW-01" },
      ];
      return d;
    });
    const { warnings } = conflictWarnings(res.res, "정정 extracted");
    const ind = warnings.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING");
    c.add("키 있는 ROW-02(같은 이름 '투자조합 A') — 이름 OR 로 공동 소유 분류되지 않고 개인 초과 INDIVIDUAL CONFLICT 검출",
      res.res.status === 400 && Boolean(ind) && ind.allocationRowKey === "ROW-02" && ind.classification === "CONFLICT"
        && ind.investmentAmount === 12_000_000_000,
      { status: res.res.status, warnings: warnings.slice(0, 3) });
    c.add("같은 경우 OWNERSHIP_OVERLAP(공동 소유) 경고 없음 — ROW-02 는 개인 금액, ROW-01 은 HELD(금액 null)로 합산 대상 아님",
      warnings.every((x) => x.code !== "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"), warnings.map((x) => x.code));
  }
  {
    // 키 있는 그룹 후보의 이름이 키 없는 다른 행에 번지지 않는다(같은 이름의 키 있는 행이 있으면 이름 호환 판정 미적용).
    const r = nextReceipt();
    const { id } = await seedPair(r, { fundingAmount: 10_000_000_000, legacyNote: "R9B15 키 있는 후보 이름 차단", recipientDetails: [] });
    const res = await reportCorrect(id, (d) => {
      d.recipientDetails = [
        { name: "투자조합 C", allocationRowKey: "ROW-03", amountStatus: "HELD", investmentAmount: null },
        { name: "투자조합 C", investmentAmount: 12_000_000_000, investmentRatio: 120 },
      ];
      d.amountCandidates = [
        { index: 0, name: "투자조합 C", candidateAmount: 6_000_000_000, amountStatus: "HELD", ownership: "GROUP_TOTAL", allocationRowKey: "ROW-03" },
      ];
      return d;
    });
    const { warnings } = conflictWarnings(res.res, "정정 extracted");
    const ind = warnings.find((x) => x.code === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING");
    c.add("같은 이름의 키 있는 그룹 후보(ROW-03)가 있어도 키 없는 ROW 없음 행은 이름으로 공동 소유 분류되지 않음 — 개인 초과 INDIVIDUAL 검출 · OWNERSHIP_OVERLAP 없음",
      res.res.status === 400 && Boolean(ind) && ind.investmentAmount === 12_000_000_000 && ind.classification === "CONFLICT"
        && warnings.every((x) => x.code !== "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP"),
      { status: res.res.status, error: String(res.res.json?.error ?? "").slice(0, 300), warnings: warnings.slice(0, 3) });
  }
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r9b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    csrfTokenGlobal = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfTokenGlobal !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    const fns = [r9b01, r9b02, r9b03, r9b04, r9b05, r9b06, r9b07, r9b08, r9b09, r9b10, r9b11, r9b12, r9b13, r9b14, r9b15];
    for (const fn of fns) {
      try { await fn(); } catch (error) {
        let c = cases[cases.length - 1];
        if (!c || c.caseId !== fn.name.toUpperCase()) c = newCase(fn.name.toUpperCase(), "case execution");
        c.add("case execution", false, String((error && error.stack) || error).slice(0, 1200));
        c.pass = false;
      }
      const c = cases[cases.length - 1];
      console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId} ${c.title}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass)).slice(0, 1400)}`));
    }
    const summary = {
      phase: PHASE, tag: TAG, tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length, pass: cases.filter((c) => c.pass).length, fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
      passedCases: cases.filter((c) => c.pass).map((c) => c.caseId),
    };
    writeFileSync(`${OUT_DIR}/r9b-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}
await main().then(() => {
  process.exit(cases.length === 15 && cases.every((c) => c.pass) ? 0 : 1);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r9b-verify.json`, JSON.stringify({ summary: { phase: PHASE, error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
