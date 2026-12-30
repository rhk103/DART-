// D-03 P2-R8-C — EXT-R7-09·EXT-R7-10 실제 관리자 HTTP 경로(reports·power-map) 반례 실측.
//   env: DATABASE_URL · R2B_TREE (격리 트리) · R2B_OUT_DIR · R8C_PHASE (pre|post)
//   pre  = R7-G 기준선 dist (교정 전) — 결함 재현
//   post = R8-C 교정 dist — 전건 PASS + 거부 요청 시 공시·사본·이력 변경 0 검증
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const PHASE = process.env.R8C_PHASE || process.env.R7C_PHASE || "post";
const TAG = process.env.R2B_TAG || "route";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;
const snap = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);
const { encodeCorrectionHistoryEnvelope } = snap;

const TOKEN = "r8c-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 검증 법인";
const STOCK = "654322";
const REPORT_DATE = "2099-12-30";
const REASON = "R8-C 검증용 정정 사유 — 원문 대조 확인";
const REASON2 = "R8-C 검증용 두 번째 정정 사유 — 원문 대조 확인";
const REASON3 = "R8-C 검증용 복원 사유 — 이전 이력 복구 확인";

const clone = (v) => JSON.parse(JSON.stringify(v));
function stable(v) {
  if (Array.isArray(v)) return v.map(stable);
  if (v && typeof v === "object") return Object.fromEntries(Object.keys(v).sort().map((k) => [k, stable(v[k])]));
  return v;
}
const canon = (v) => JSON.stringify(stable(v));
const sha = (v) => createHash("sha256").update(typeof v === "string" ? v : canon(v)).digest("hex");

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
/** 거부 요청 전후 상태 지문 — 공시 정본·세력지도 사본·이력 전체(바이트 수준 정규화 해시). */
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

async function readReportState(id) {
  const got = await getReport(id);
  if (got.status !== 200) throw new Error(`GET report ${id} failed: ${got.status} ${got.text.slice(0, 200)}`);
  return { display: got.json.extracted, version: got.json.extractionVersion, json: got.json };
}
async function reportCorrect(id, mutate, reason = REASON, csrf = csrfTokenGlobal) {
  const st = await readReportState(id);
  const body = {
    previousExtracted: clone(st.display), previousVersion: clone(st.version),
    extracted: mutate(clone(st.display)), reason,
  };
  return { res: await postReport(id, body, csrf), beforeDisplay: st.display, beforeVersion: st.version };
}
async function reportRestore(id, correctionId, opts = {}) {
  const st = opts.state ?? await readReportState(id);
  const body = {
    previousExtracted: clone(st.display), previousVersion: clone(opts.version ?? st.version),
    extracted: clone(opts.extracted ?? st.version), restoreCorrectionId: correctionId, reason: opts.reason ?? REASON3,
  };
  return postReport(id, body, opts.csrf ?? csrfTokenGlobal);
}
async function pmRestore(receiptNo, sourceType, correctionId, opts = {}) {
  const src = await getPmSource(receiptNo, sourceType);
  const stored = src.json.extracted;
  const body = {
    previousExtracted: clone(stored), previousVersion: clone(opts.version ?? stored),
    extracted: clone(stored), restoreCorrectionId: correctionId, reason: opts.reason ?? REASON3,
  };
  return postPm(receiptNo, sourceType, body, opts.csrf ?? csrfTokenGlobal);
}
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

/* ── R01 (HT-09 정상 경로): reports 정정 2건 → #1 복원 → RESTORE 이력 봉투 생성·조회 verified ── */
async function r01() {
  const c = newCase("R8C-R01", "reports 정상 경로 — 편집 2건 후 #1 복원(RESTORE 봉투) 생성, 이력 조회 귀속 verified·restorable");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R01 최초"));
  const c1 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "R01 정정#1" }), REASON);
  const c2 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "R01 정정#2" }), REASON2);
  const hist1 = await historyRows(r);
  const id1 = hist1[0].id;
  c.add("정정 #1·#2 200", c1.res.status === 200 && c2.res.status === 200, [c1.res.status, c2.res.status]);
  const res = await reportRestore(id, id1);
  c.add("reports #1 복원 200(정확 직접 조회·귀속 verified)", res.status === 200, { status: res.status, error: res.json?.error, code: res.json?.code });
  const hist2 = await historyRows(r);
  const row3 = hist2[hist2.length - 1];
  const list = await getReportHistory(id);
  const show3 = historyById(list.json, row3.id);
  const show1 = historyById(list.json, id1);
  c.add("이력 조회: RESTORE 행 verified·restoreOfCorrectionId=#1·restorable=true · #1 verified",
    show3?.attributionStatus === "verified" && show3?.restorationOperation === "RESTORE" && show3?.restoreOfCorrectionId === id1 && show3?.restorable === true
      && show1?.attributionStatus === "verified" && show1?.attributionBinding === "V2_CONTENT_ONLY",
    { show3: show3 && { s: show3.attributionStatus, op: show3.restorationOperation, of: show3.restoreOfCorrectionId, r: show3.restorable },
      show1: show1 && { s: show1.attributionStatus, b: show1.attributionBinding } });
  return c.finish();
}

/* ── R02 (EXT-R7-09/10): reports 복원 대상 RESTORE 봉투가 없는 이력(restoreOf=999999)을 참조 → 거부·무변경 ── */
async function r02() {
  const c = newCase("R8C-R02", "reports RESTORE 봉투가 존재하지 않는 대상(restoreOf=999999) 참조 — 교정 전 과허용 200 재현 → 교정 후 409·무변경");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R02 최초"));
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "R02 정정#1" }), REASON);
  const cur = (await dbExtracted(r)).normal;
  // 존재하지 않는 선행 ID 를 만들기 위해 더미 행을 넣고 삭제한다(선행 ID < RESTORE 행 id → decode 는 통과, 대상만 부재).
  const deletedTargetId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: cur, corr: editEnv("R02 삭제될 대상"), reason: "R02 삭제될 대상 이력",
  });
  await q("DELETE FROM dart_disclosure_extraction_corrections WHERE id = $1", [deletedTargetId]);
  const rowId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: cur, corr: restoreEnv(deletedTargetId, "R02 없는 대상"), reason: "R02 없는 대상 참조 봉투",
  });
  const before = await stateDigest([r]);
  const res = await reportRestore(id, rowId);
  const after = await stateDigest([r]);
  c.add("교정 후: 409 RESTORE_SNAPSHOT_UNVERIFIED · attributionIssue=RESTORE_TARGET_MISSING",
    res.status === 409 && res.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && res.json?.attributionIssue === "RESTORE_TARGET_MISSING",
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue, note: PHASE === "pre" ? "pre: 결함 재현 시 200" : undefined });
  c.add("거부 후 공시 정본·사본·이력 변경 0", canon(before) === canon(after), { before, after });
  return c.finish();
}

/* ── R03 (EXT-R7-09/10): RESTORE 봉투가 다른 공시의 이력(다른 접수번호)을 참조 → FOREIGN_SCOPE 거부·무변경 ── */
async function r03() {
  const c = newCase("R8C-R03", "reports RESTORE 봉투가 다른 공시 이력 참조 — 교정 전 과허용 → 교정 후 FOREIGN_SCOPE 409·무변경");
  const rA = nextReceipt();
  const rB = nextReceipt();
  const a = await seedPair(rA, baseShape("R03 A 최초"));
  const b = await seedPair(rB, baseShape("R03 B 최초"));
  await reportCorrect(b.id, (d) => ({ ...d, legacyNote: "R03 B 정정#1" }), REASON);
  const b1 = (await historyRows(rB))[0].id;
  const curA = (await dbExtracted(rA)).normal;
  const rowId = await insertCorrectionRow({
    disclosureId: a.id, receiptNo: rA, prev: curA, corr: restoreEnv(b1, "R03 타 공시 참조"), reason: "R03 타 공시 대상 참조",
  });
  const before = await stateDigest([rA, rB]);
  const res = await reportRestore(a.id, rowId);
  const after = await stateDigest([rA, rB]);
  c.add("교정 후: 409 · attributionIssue=RESTORE_TARGET_FOREIGN_SCOPE",
    res.status === 409 && res.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && res.json?.attributionIssue === "RESTORE_TARGET_FOREIGN_SCOPE",
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue });
  c.add("거부 후 A·B 정본·사본·이력 변경 0", canon(before) === canon(after), { before, after });
  return c.finish();
}

/* ── R04: RESTORE 봉투가 레거시(비직접) 이력을 참조 → RESTORE_TARGET_UNVERIFIED 거부·무변경 ── */
async function r04() {
  const c = newCase("R8C-R04", "reports RESTORE 봉투가 레거시 이력을 참조 — 교정 전 과허용 → 교정 후 RESTORE_TARGET_UNVERIFIED 409·무변경");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R04 최초"));
  const legacyId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: baseShape("R04 직전"), corr: { legacyNote: "R04 레거시 초안" }, reason: "R04 레거시 대상",
  });
  const cur = (await dbExtracted(r)).normal;
  const rowId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: cur, corr: restoreEnv(legacyId, "R04 레거시 대상"), reason: "R04 레거시 대상 RESTORE 봉투",
  });
  const before = await stateDigest([r]);
  const res = await reportRestore(id, rowId);
  const after = await stateDigest([r]);
  c.add("교정 후: 409 · attributionIssue=RESTORE_TARGET_UNVERIFIED",
    res.status === 409 && res.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && res.json?.attributionIssue === "RESTORE_TARGET_UNVERIFIED",
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue });
  c.add("거부 후 변경 0", canon(before) === canon(after), { before, after });
  return c.finish();
}

/* ── R05: RESTORE 봉투가 다른 원천(backfill) 직접 스냅샷을 참조 → SOURCE_ATTRIBUTION_MISMATCH 거부·무변경 ── */
async function r05() {
  const c = newCase("R8C-R05", "reports RESTORE 봉투가 다른 원천(backfill) 대상 이력을 참조 — 교정 전 과허용 → 교정 후 409·무변경");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R05 최초"), baseShape("R05 최초"));
  const targetId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: baseShape("R05 직전"), corr: editEnv("R05 보강 대상", { source: "backfill" }), reason: "R05 backfill 대상 이력",
  });
  const cur = (await dbExtracted(r)).normal;
  const rowId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: cur, corr: restoreEnv(targetId, "R05 원천 불일치", { source: "disclosure" }), reason: "R05 원천 불일치 RESTORE 봉투",
  });
  const before = await stateDigest([r]);
  const res = await reportRestore(id, rowId);
  const after = await stateDigest([r]);
  c.add("교정 후: 409 · attributionIssue=RESTORE_SOURCE_ATTRIBUTION_MISMATCH",
    res.status === 409 && res.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && res.json?.attributionIssue === "RESTORE_SOURCE_ATTRIBUTION_MISMATCH",
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue });
  c.add("거부 후 변경 0", canon(before) === canon(after), { before, after });
  return c.finish();
}

/* ── R06 (HT-14): 대상 이력의 disclosure_id 가 NULL → DISCLOSURE_IDENTITY_ABSENT 거부·무변경 ── */
async function r06() {
  const c = newCase("R8C-R06", "reports 대상 이력 disclosure_id=NULL(기대 공시 ID 있는데 행 ID 누락) — 교정 전 과허용 → 교정 후 DISCLOSURE_IDENTITY_ABSENT 409·무변경");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R06 최초"));
  const targetId = await insertCorrectionRow({
    disclosureId: null, receiptNo: r, prev: baseShape("R06 직전"), corr: editEnv("R06 공시 ID 없는 대상"), reason: "R06 disclosure_id NULL 대상",
  });
  const cur = (await dbExtracted(r)).normal;
  const rowId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: cur, corr: restoreEnv(targetId, "R06 대상 ID 누락"), reason: "R06 대상 ID 누락 RESTORE 봉투",
  });
  const before = await stateDigest([r]);
  const res = await reportRestore(id, rowId);
  const after = await stateDigest([r]);
  c.add("교정 후: 409 · attributionIssue=DISCLOSURE_IDENTITY_ABSENT",
    res.status === 409 && res.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && res.json?.attributionIssue === "DISCLOSURE_IDENTITY_ABSENT",
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue });
  c.add("거부 후 변경 0", canon(before) === canon(after), { before, after });
  return c.finish();
}

/* ── R07: reports 이력 목록 — 이 보고서 범위와 다른 접수번호 행 격리 + RESTORE 대상 50건 밖 partial 은닉 ── */
async function r07() {
  const c = newCase("R8C-R07", "reports 이력 조회 범위 귀속 — 섞인 타 접수번호 행 RESTRICTED·RESTORE 대상 50건 밖 partial 은닉·정확 조회 복원 가능");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R07 최초"));
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "R07 기준 정정" }), REASON);
  const targetId = (await historyRows(r))[0].id;
  // 최근 50건 밖으로 밀기 위해 더 늦은 시각의 레거시 행 55건을 넣는다.
  await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     SELECT $1, $2, jsonb_build_object('legacyNote', 'R07 before ' || i), jsonb_build_object('legacyNote', 'R07 legacy ' || i),
            'R07 목록 밀기 ' || i, '2099-12-30T12:00:00+09:00'::timestamptz + (i * interval '1 second')
       FROM generate_series(1, 55) AS s(i)`, [id, r]);
  // 최신 행: 대상 targetId 를 참조하는 RESTORE 봉투(대상은 최근 50건 밖).
  const cur = (await dbExtracted(r)).normal;
  const restoreRowId = await insertCorrectionRow({
    disclosureId: id, receiptNo: r, prev: cur, corr: restoreEnv(targetId, "R07 50건 밖 대상"), reason: "R07 50건 밖 대상 RESTORE",
    createdAt: "2099-12-30T13:00:00+09:00",
  });
  // 같은 disclosure_id 에 다른 접수번호를 가진 손상 행 1건(범위 귀속 불일치).
  const foreignRowId = await insertCorrectionRow({
    disclosureId: id, receiptNo: "209912309999999", prev: cur, corr: editEnv("R07 타 접수번호 행"), reason: "R07 타 접수번호 손상 행",
    createdAt: "2099-12-30T13:00:01+09:00",
  });
  const listRes = await getReportHistory(id);
  const rows = listRes.json;
  const restoreShow = historyById(rows, restoreRowId);
  const foreignShow = historyById(rows, foreignRowId);
  c.add("이력 GET 50건 · RESTORE 행 partial·afterStored=null·restorable=false (검증 완료 오인 금지)",
    listRes.status === 200 && rows.length === 50 && restoreShow?.attributionStatus === "partial"
      && restoreShow?.attributionIssue === "RESTORE_TARGET_OUT_OF_VIEW" && restoreShow?.afterStored === null
      && restoreShow?.afterStoredBasis === "UNVERIFIED" && restoreShow?.restorable === false && restoreShow?.restoreBlockedReason === "ATTRIBUTION_MISMATCH",
    { len: rows.length, restoreShow: restoreShow && { s: restoreShow.attributionStatus, i: restoreShow.attributionIssue, after: restoreShow.afterStored, basis: restoreShow.afterStoredBasis, r: restoreShow.restorable } });
  c.add("같은 공시 ID·다른 접수번호 행 → RECEIPT_SCOPE_MISMATCH·restorable=false",
    foreignShow?.attributionStatus === "unverified" && foreignShow?.attributionIssue === "RECEIPT_SCOPE_MISMATCH" && foreignShow?.restorable === false,
    foreignShow && { s: foreignShow.attributionStatus, i: foreignShow.attributionIssue, r: foreignShow.restorable });
  // 정확 조회 복원(HT-10): 대상이 50건 밖이어도 실제 복원은 정확 조회로 가능해야 한다.
  const res = await reportRestore(id, restoreRowId);
  c.add("50건 밖 대상을 참조하는 RESTORE 행 복원 200(정확 조회·verified)", res.status === 200,
    { status: res.status, error: res.json?.error, code: res.json?.code });
  return c.finish();
}

/* ── R08 (EXT-R7-09 B — power-map 미수정 경로): RESTORE 봉투 복원 시 귀속 정보 없음 → partial 차단 ── */
async function r08() {
  const c = newCase("R8C-R08", "power-map(미수정 경로) RESTORE 봉투 복원 — 교정 전 partial→direct 200 재현 → 교정 후 409 거부·무변경");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R08 최초"), baseShape("R08 최초"));
  // reports 정상 복원으로 RESTORE 봉투(대상 참조) 생성
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "R08 정정#1" }), REASON);
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "R08 정정#2" }), REASON2);
  const id1 = (await historyRows(r))[0].id;
  const rres = await reportRestore(id, id1);
  const hist = await historyRows(r);
  const restoreRow = hist[hist.length - 1];
  // 외부 변경으로 현재 값이 스냅샷과 다르게 만든다(RESTORE_NO_CHANGE 로 가려지지 않게).
  await setStoredNormal(r, { ...clone((await dbExtracted(r)).normal), legacyNote: "R08 외부 변경" });
  const pmSrc = await getPmSource(r, "disclosure");
  const before = await stateDigest([r]);
  const res = await pmRestore(r, "disclosure", restoreRow.id);
  const after = await stateDigest([r]);
  c.add("사전: reports 복원으로 RESTORE 봉투 생성 200", rres.status === 200 && restoreRow.corrected_extracted?.operation === "RESTORE",
    { status: rres.status, op: restoreRow.corrected_extracted?.operation });
  // power-map.ts 는 수정 금지 경계(무수정)라 응답에 attributionIssue 를 싣지 않는다 — 거부 코드로만 확인한다.
  c.add("교정 후: power-map 복원 409 RESTORE_SNAPSHOT_UNVERIFIED(partial 거부)",
    res.status === 409 && res.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED"
      && (res.json?.attributionIssue === undefined || res.json?.attributionIssue === "RESTORE_TARGET_OUT_OF_VIEW"),
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue ?? null, pmSrcStatus: pmSrc.status });
  c.add("거부 후 공시 정본·사본·이력 변경 0", canon(before) === canon(after), { before, after });
  return c.finish();
}

/* ── R09 (HT-19): 조회 뒤 참조 대상의 접수번호가 바뀐 경우 — 저장 트랜잭션 내 재조회로 거부·무변경 ── */
async function r09() {
  const c = newCase("R8C-R09", "조회 뒤 참조 대상 접수번호 변경(HT-19) — 교정 전 과허용 → 교정 후 트랜잭션 내 재검증 FOREIGN_SCOPE 409·무변경");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R09 최초"));
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "R09 정정#1" }), REASON);
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "R09 정정#2" }), REASON2);
  const id1 = (await historyRows(r))[0].id;
  const rres = await reportRestore(id, id1);
  const restoreRow = (await historyRows(r)).slice(-1)[0];
  // 목록 조회(사용자 화면) 후 참조 대상 이력의 접수번호가 다른 값으로 바뀐 상태를 만든다.
  await getReportHistory(id);
  await setStoredNormal(r, { ...clone((await dbExtracted(r)).normal), legacyNote: "R09 외부 변경" });
  await q("UPDATE dart_disclosure_extraction_corrections SET receipt_no = $2 WHERE id = $1", [id1, "209912308888888"]);
  const before = await stateDigest([r, "209912308888888"]);
  const res = await reportRestore(id, restoreRow.id);
  const after = await stateDigest([r, "209912308888888"]);
  c.add("사전: reports 복원으로 RESTORE 봉투 생성 200", rres.status === 200, { status: rres.status });
  c.add("교정 후: 409 RESTORE_SNAPSHOT_UNVERIFIED · attributionIssue=RESTORE_TARGET_FOREIGN_SCOPE",
    res.status === 409 && res.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && res.json?.attributionIssue === "RESTORE_TARGET_FOREIGN_SCOPE",
    { status: res.status, code: res.json?.code, issue: res.json?.attributionIssue });
  c.add("거부 후 정본·사본·이력 변경 0", canon(before) === canon(after), { before, after });
  return c.finish();
}

/* ── R10 (HT-21): disclosure·backfill 같은 접수번호 — 원천별 독립 처리(교정 후에도 정상 경로 유지) ── */
async function r10() {
  const c = newCase("R8C-R10", "disclosure·backfill 동일 접수번호 — 원천 불일치 거부·원천 일치 복원 정상(양 경로)");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R10 최초"), baseShape("R10 최초"));
  // backfill 정정 1건
  const src = await getPmSource(r, "backfill");
  const stored = src.json.extracted;
  const pb = await postPm(r, "backfill", {
    previousExtracted: clone(stored), previousVersion: clone(stored),
    extracted: { ...clone(stored), legacyNote: "R10 보강 정정#1" }, reason: REASON,
  }, csrfTokenGlobal);
  const pbId = (await historyRows(r)).slice(-1)[0].id;
  c.add("사전: backfill 정정 200", pb.status === 200, { status: pb.status, error: pb.json?.error });
  const before = await stateDigest([r]);
  const wrong = await reportRestore(id, pbId);
  const afterWrong = await stateDigest([r]);
  c.add("reports(정본)로 backfill 이력 복원 → 409 RESTORE_SOURCE_MISMATCH·무변경",
    wrong.status === 409 && wrong.json?.code === "RESTORE_SOURCE_MISMATCH" && canon(before) === canon(afterWrong),
    { status: wrong.status, code: wrong.json?.code });
  // backfill 현재값 변경 후 power-map(backfill) 복원 200
  await q("UPDATE dart_power_map_disclosures SET extracted = jsonb_set(extracted, '{legacyNote}', '\"R10 보강 외부 변경\"') WHERE receipt_no = $1", [r]);
  const ok = await pmRestore(r, "backfill", pbId);
  c.add("power-map(backfill)로 같은 이력 복원 200(원천 일치·귀속 verified)",
    ok.status === 200, { status: ok.status, error: ok.json?.error, code: ok.json?.code });
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r8c-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    csrfTokenGlobal = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfTokenGlobal !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    for (const fn of [r01, r02, r03, r04, r05, r06, r07, r08, r09, r10]) {
      try { await fn(); } catch (error) {
        let c = cases[cases.length - 1];
        if (!c) c = newCase("R8C-RXX", "case execution");
        c.add("case execution", false, String((error && error.stack) || error).slice(0, 1200));
        c.pass = false;
      }
      const c = cases[cases.length - 1];
      console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId} ${c.title}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass)).slice(0, 1200)}`));
    }
    const summary = {
      phase: PHASE, tag: TAG, tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length, pass: cases.filter((c) => c.pass).length, fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
    };
    writeFileSync(`${OUT_DIR}/r8c-route.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}
await main().then(() => {
  process.exit(cases.length === 10 && cases.every((c) => c.pass) ? 0 : 1);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r8c-route.json`, JSON.stringify({ summary: { phase: PHASE, error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
