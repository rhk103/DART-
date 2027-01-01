// D-03 P2-R11-A — PRODUCT-FINANCIAL 실제 HTTP+PG 실측 (격리 PG 18.7 55465).
//   · HB-R1~R3: 라우트 신규 정정이 v3 봉투에 개별 이력 행 id(originCorrectionId)를 결박하고,
//               같은 공시 안 이력 행 간 스냅샷 교환이 ORIGIN_ROW_ID_MISMATCH 로 거부되는지.
//   · OW-H01~05: EXT-R10-10 명시적 0원·미기재(null)·HELD 구분 HTTP 실측.
//   · R11-11H: EXT-R10-11 보수 하한(70억) vs 실현 가능 최소 합계(90억) HTTP 실측.
// env: DATABASE_URL · R2B_TREE · R2B_OUT_DIR · R2B_HTTP_LOG · R2B_TAG
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const TAG = process.env.R2B_TAG || "r11a";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;
const snap = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);
const { decodeCorrectionHistoryRecord } = snap;

const TOKEN = "r11a-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 R11A 검증 법인";
const STOCK = "654325";
const REPORT_DATE = "2099-12-31";
const REASON = "R11-A 검증용 정정 사유 — 원문 대조 확인";
const REASON2 = "R11-A 검증용 두 번째 정정 사유 — 원문 대조 확인";
const REASON_ACK = "R11-A 검증용 확인 사유 — 범위 확인 후 저장";

const EOK = 100_000_000;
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
const nextReceipt = () => `20991231${String(9_100_000 + ++receiptSeq).padStart(7, "0")}`;
async function q(sql, params = []) { return client.query(sql, params); }
const baseShape = (note) => ({ fundingAmount: 200 * EOK, conversionPrice: 5_000, legacyNote: note });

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
async function stateDigest(receiptNo) {
  const ex = await dbExtracted(receiptNo);
  const hist = await historyRows(receiptNo);
  return sha({ normal: ex.normal, backfill: ex.backfill, history: hist.map((h) => ({ id: h.id, corr: h.corrected_extracted })) });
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
const getPmHistory = (receiptNo, sourceType) =>
  httpCall({ method: "GET", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}/extraction-corrections${sourceType ? `?sourceType=${sourceType}` : ""}`, csrf: false });
const getPm = (receiptNo, sourceType) =>
  httpCall({ method: "GET", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}?sourceType=${sourceType}`, csrf: false });
const postPm = (receiptNo, sourceType, body, csrfToken) =>
  httpCall({ method: "POST", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}/extraction-corrections?sourceType=${sourceType}`, body, csrfToken });

async function readReportState(id) {
  const got = await getReport(id);
  if (got.status !== 200) throw new Error(`GET report ${id} failed: ${got.status} ${got.text.slice(0, 200)}`);
  return { display: got.json.extracted, version: got.json.extractionVersion, json: got.json };
}
async function reportCorrect(id, mutate, reason = REASON, extra = {}, csrf = csrfTokenGlobal) {
  const st = await readReportState(id);
  const body = { previousExtracted: clone(st.display), previousVersion: clone(st.version), extracted: mutate(clone(st.display)), reason, ...extra };
  return { res: await postReport(id, body, csrf), beforeDisplay: st.display, beforeVersion: st.version };
}
async function reportRestore(id, correctionId, extra = {}) {
  const st = await readReportState(id);
  const body = {
    previousExtracted: clone(st.display), previousVersion: clone(st.version), extracted: clone(st.display),
    restoreCorrectionId: correctionId, reason: REASON_ACK, ...extra,
  };
  return postReport(id, body, csrfTokenGlobal);
}
const conflictWarnings = (res, label) => {
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  const picked = label === undefined ? conflicts : conflicts.filter((x) => (label === "정정 extracted" ? x.label === "정정 extracted" : String(x.label).includes(label)));
  return { conflicts, picked, warnings: picked.flatMap((x) => (Array.isArray(x.warnings) ? x.warnings : [])) };
};
const overlap = (warnings) => warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");

/* ══════════ A. EXT-R10-12 라우트 행 id 결박 · 동일 공시 행 간 교환 차단 ══════════ */

async function hbR1() {
  const c = newCase("HB-R1", "R11-A EXT-R10-12 — 라우트 EDIT 봉투는 행 id 를 씰 결박하고, 같은 공시 EDIT 행 사이 봉투 교환은 ORIGIN_ROW_ID_MISMATCH 로 409 거부");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("HBR1 최초"));
  const e1 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "HBR1 첫 정정" }), REASON);
  const e2 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "HBR1 둘째 정정" }), REASON2);
  const hist = await historyRows(r);
  const row1 = hist[0];
  const row2 = hist[1];
  const d1 = decodeCorrectionHistoryRecord({ correctedExtracted: row1.corrected_extracted, id: row1.id });
  const d2 = decodeCorrectionHistoryRecord({ correctedExtracted: row2.corrected_extracted, id: row2.id });
  c.add("EDIT 2회 200 · 각 봉투 v3 + originCorrectionId = 자기 이력 행 id",
    e1.res.status === 200 && e2.res.status === 200 && d1.kind === "direct" && d1.originCorrectionId === row1.id
      && d2.kind === "direct" && d2.originCorrectionId === row2.id && row1.id !== row2.id,
    { s1: e1.res.status, s2: e2.res.status, i1: d1.originCorrectionId, id1: row1.id, i2: d2.originCorrectionId, id2: row2.id });
  const v0 = await getReportHistory(id);
  const rv1 = Array.isArray(v0.json) ? v0.json.find((x) => x.id === row1.id) : null;
  const rv2 = Array.isArray(v0.json) ? v0.json.find((x) => x.id === row2.id) : null;
  c.add("조회: 두 행 모두 verified · eventRowBinding EXACT_ROW_ID_BOUND · restorable=true",
    rv1?.attributionStatus === "verified" && rv1?.eventRowBinding === "EXACT_ROW_ID_BOUND" && rv1?.restorable === true
      && rv2?.attributionStatus === "verified" && rv2?.eventRowBinding === "EXACT_ROW_ID_BOUND" && rv2?.restorable === true,
    { v1: [rv1?.attributionStatus, rv1?.eventRowBinding, rv1?.restorable], v2: [rv2?.attributionStatus, rv2?.eventRowBinding, rv2?.restorable] });
  // 같은 공시·같은 접수번호·같은 원천인 두 EDIT 행 사이 봉투 교환(공시 출처 대조는 통과하는 교환).
  await q("UPDATE dart_disclosure_extraction_corrections SET corrected_extracted = $2::jsonb WHERE id = $1", [row1.id, JSON.stringify(row2.corrected_extracted)]);
  const swapped = await q("SELECT id, corrected_extracted FROM dart_disclosure_extraction_corrections WHERE id = $1", [row1.id]);
  const swappedDecoded = decodeCorrectionHistoryRecord({ correctedExtracted: swapped.rows[0].corrected_extracted, id: row1.id });
  c.add("교환 후 행 봉투는 씰 정상(direct)이지만 originCorrectionId 가 다른 행 id 를 가리킨다",
    swappedDecoded.kind === "direct" && swappedDecoded.originCorrectionId === row2.id && swappedDecoded.originReceiptNo === r,
    { kind: swappedDecoded.kind, originRow: swappedDecoded.originCorrectionId, thisRow: row1.id });
  const v1 = await getReportHistory(id);
  const sv = Array.isArray(v1.json) ? v1.json.find((x) => x.id === row1.id) : null;
  c.add("조회: 교환된 행 ORIGIN_ROW_ID_MISMATCH · afterStored 은닉 · restorable=false",
    sv?.attributionStatus === "unverified" && sv?.attributionIssue === "ORIGIN_ROW_ID_MISMATCH" && sv?.afterStored === null && sv?.restorable === false,
    { s: sv?.attributionStatus, issue: sv?.attributionIssue, restorable: sv?.restorable });
  const digestBefore = await stateDigest(r);
  const restore = await reportRestore(id, row1.id);
  const digestAfter = await stateDigest(r);
  c.add("복원 409 ORIGIN_ROW_ID_MISMATCH · 공시·이력 무변경", restore.status === 409 && restore.json?.attributionIssue === "ORIGIN_ROW_ID_MISMATCH" && digestBefore === digestAfter,
    { status: restore.status, issue: restore.json?.attributionIssue, same: digestBefore === digestAfter });
  return c.finish();
}

async function hbR2() {
  const c = newCase("HB-R2", "R11-A EXT-R10-12 — 라우트 RESTORE 봉투도 새 이력 행 id 결박 · 정상 복원 200 후 verified");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("HBR2 최초"));
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "HBR2 첫 정정" }), REASON);
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "HBR2 둘째 정정" }), REASON2);
  const hist1 = await historyRows(r);
  const targetId = hist1[0].id; // 첫 정정 시점으로 복원 — 현재 저장본(둘째 정정)과 달라 변경 발생
  const restored = await reportRestore(id, targetId);
  const hist2 = await historyRows(r);
  const newest = hist2[hist2.length - 1];
  const dn = decodeCorrectionHistoryRecord({ correctedExtracted: newest.corrected_extracted, id: newest.id });
  c.add("RESTORE 200 · 새 봉투 v3 originCorrectionId = 새 행 id · operation RESTORE",
    restored.status === 200 && dn.kind === "direct" && dn.operation === "RESTORE" && dn.originCorrectionId === newest.id && dn.restoreOfCorrectionId === targetId,
    { status: restored.status, kind: dn.kind, op: dn.operation, oc: dn.originCorrectionId, newId: newest.id, ref: dn.restoreOfCorrectionId, err: String(restored.json?.error ?? "").slice(0, 300), code: restored.json?.code });
  const view = await getReportHistory(id);
  const nv = Array.isArray(view.json) ? view.json.find((x) => x.id === newest.id) : null;
  c.add("조회: 새 RESTORE 행 verified · EXACT_ROW_ID_BOUND · restorable=true",
    nv?.attributionStatus === "verified" && nv?.eventRowBinding === "EXACT_ROW_ID_BOUND" && nv?.restorable === true,
    { s: nv?.attributionStatus, e: nv?.eventRowBinding, r: nv?.restorable });
  return c.finish();
}

async function hbR3() {
  const c = newCase("HB-R3", "R11-A EXT-R10-12/EXT-R10-13 — power-map backfill 경로도 행 id 결박, disclosure·backfill 동일 접수번호 독립 처리");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("HBR3 최초"), baseShape("HBR3 backfill 최초"));
  // backfill 원천 정정 — GET power-map backfill 로 현재 extracted 를 읽어 한 필드를 바꾼다.
  const src = await getPm(r, "backfill");
  const before = clone(src.json.extracted);
  const after = { ...before, legacyNote: "HBR3 backfill 정정" };
  const pm = await postPm(r, "backfill", {
    previousExtracted: before, previousVersion: clone(before), extracted: after, reason: REASON,
  }, csrfTokenGlobal);
  const hist = await historyRows(r);
  const row = hist[hist.length - 1];
  const dec = row ? decodeCorrectionHistoryRecord({ correctedExtracted: row.corrected_extracted, id: row.id }) : null;
  c.add("backfill 정정 200 · 봉투 v3 originCorrectionId = 이력 행 id · originDisclosureId = 정본 공시 id",
    pm.status === 200 && dec?.kind === "direct" && dec.originCorrectionId === row.id && dec.originDisclosureId === id && dec.source === "backfill",
    { status: pm.status, kind: dec?.kind, oc: dec?.originCorrectionId, rowId: row?.id, od: dec?.originDisclosureId, expD: id, src: dec?.source, err: String(pm.json?.error ?? "").slice(0, 200) });
  const view = await getPmHistory(r, "backfill");
  const rowView = Array.isArray(view.json) ? view.json.find((x) => x.id === row.id) : null;
  c.add("power-map 조회(backfill): verified · EXACT_ROW_ID_BOUND · restorable=true",
    rowView?.attributionStatus === "verified" && rowView?.eventRowBinding === "EXACT_ROW_ID_BOUND" && rowView?.restorable === true,
    { s: rowView?.attributionStatus, e: rowView?.eventRowBinding, r: rowView?.restorable, issue: rowView?.attributionIssue });
  const asDisclosure = await getPmHistory(r, "disclosure");
  const rowAsDisclosure = Array.isArray(asDisclosure.json) ? asDisclosure.json.find((x) => x.id === row.id) : null;
  c.add("같은 이력을 disclosure 기대 원천으로 조회하면 원천 불일치로 restorable=false(행 결박과 별개 축 유지)",
    rowAsDisclosure?.restorable === false && rowAsDisclosure?.restoreBlockedReason === "SOURCE_MISMATCH",
    { r: rowAsDisclosure?.restorable, b: rowAsDisclosure?.restoreBlockedReason });
  return c.finish();
}

/* ══════════ B. EXT-R10-10 — 0원·미기재·HELD 구분 HTTP 실측 ══════════ */

async function owH1() {
  const c = newCase("OW-H01", "R11-A EXT-R10-10 — 같은 그룹 0원·70억(조달 200억): 400 CONFLICT · EXPLICIT_ZERO_VS_POSITIVE_CONFLICT");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("OWH01 최초"));
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "그룹 G", allocationRowKey: "ROW-OWH01A", ownership: "GROUP_TOTAL", ownershipRef: "G-OWH01", investmentAmount: 0 },
      { name: "그룹 G", allocationRowKey: "ROW-OWH01B", ownership: "GROUP_TOTAL", ownershipRef: "G-OWH01", investmentAmount: 70 * EOK },
    ];
    return d;
  });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · ownershipEvidenceStatus CONFLICT · ambiguity EXPLICIT_ZERO_VS_POSITIVE_CONFLICT · WITHIN",
    res.res.status === 400 && Boolean(w) && w.ownershipEvidenceStatus === "CONFLICT"
      && Array.isArray(w.ownershipAmbiguityCodes) && w.ownershipAmbiguityCodes.includes("EXPLICIT_ZERO_VS_POSITIVE_CONFLICT")
      && w.fundingComparison === "WITHIN",
    { status: res.res.status, code: res.res.json?.code, w });
  c.add("필드: conservativeLowerBound 0 · possibleTotalMin 0 · possibleTotalMax 70억 · totalInvestmentAmountKind 표지",
    Boolean(w) && w.conservativeLowerBound === 0 && w.possibleTotalMin === 0 && w.possibleTotalMax === 70 * EOK
      && w.totalInvestmentAmountKind === "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND",
    { clb: w?.conservativeLowerBound, min: w?.possibleTotalMin, max: w?.possibleTotalMax, kind: w?.totalInvestmentAmountKind });
  const acked = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "그룹 G", allocationRowKey: "ROW-OWH01A", ownership: "GROUP_TOTAL", ownershipRef: "G-OWH01", investmentAmount: 0 },
      { name: "그룹 G", allocationRowKey: "ROW-OWH01B", ownership: "GROUP_TOTAL", ownershipRef: "G-OWH01", investmentAmount: 70 * EOK },
    ];
    return d;
  }, REASON_ACK, { acknowledgeFinancialConflict: true });
  const stored = await dbExtracted(r);
  c.add("명시 확인 저장 200 · 0원 행이 0 그대로 보존(양수로 승격 금지)",
    acked.res.status === 200 && stored.normal?.recipientDetails?.[0]?.investmentAmount === 0
      && stored.normal?.recipientDetails?.[1]?.investmentAmount === 70 * EOK,
    { status: acked.res.status, rows: stored.normal?.recipientDetails?.map((x) => x.investmentAmount), err: String(acked.res.json?.error ?? "").slice(0, 200) });
  return c.finish();
}

async function owH2() {
  const c = newCase("OW-H02", "R11-A EXT-R10-10 — 같은 그룹 0원·0원: 정상 0원 유지(충돌 아님, 200)");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("OWH02 최초"));
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "그룹 G", allocationRowKey: "ROW-OWH02A", ownership: "GROUP_TOTAL", ownershipRef: "G-OWH02", investmentAmount: 0 },
      { name: "그룹 G", allocationRowKey: "ROW-OWH02B", ownership: "GROUP_TOTAL", ownershipRef: "G-OWH02", investmentAmount: 0 },
    ];
    return d;
  });
  const stored = await dbExtracted(r);
  c.add("200 저장 · 두 0원 행 그대로 · financialConsistency 표지 없음",
    res.res.status === 200 && stored.normal?.recipientDetails?.length === 2
      && stored.normal.recipientDetails.every((x) => x.investmentAmount === 0) && stored.normal?.financialConsistency === undefined,
    { status: res.res.status, rows: stored.normal?.recipientDetails?.map((x) => x.investmentAmount), err: String(res.res.json?.error ?? "").slice(0, 300) });
  return c.finish();
}

async function owH3() {
  const c = newCase("OW-H03", "R11-A EXT-R10-10 — 같은 그룹 null(미기재)·70억: 충돌 아님(200) · null 보존");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("OWH03 최초"));
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "그룹 G", allocationRowKey: "ROW-OWH03A", ownership: "GROUP_TOTAL", ownershipRef: "G-OWH03", investmentAmount: null },
      { name: "그룹 G", allocationRowKey: "ROW-OWH03B", ownership: "GROUP_TOTAL", ownershipRef: "G-OWH03", investmentAmount: 70 * EOK },
    ];
    return d;
  });
  const stored = await dbExtracted(r);
  c.add("200 저장 · 미기재 null 을 0원으로 승격하지 않는다",
    res.res.status === 200 && stored.normal?.recipientDetails?.[0]?.investmentAmount === null
      && stored.normal?.recipientDetails?.[1]?.investmentAmount === 70 * EOK,
    { status: res.res.status, rows: stored.normal?.recipientDetails?.map((x) => x.investmentAmount), err: String(res.res.json?.error ?? "").slice(0, 300) });
  return c.finish();
}

async function owH4() {
  const c = newCase("OW-H04", "R11-A EXT-R10-10 — 같은 그룹 HELD(보류)·70억: 보류 근거 보존(UNVERIFIED · JOINT_UNIT_AMOUNT_HELD)");
  const r = nextReceipt();
  const seeded = {
    ...baseShape("OWH04 최초"),
    recipientDetails: [
      { name: "그룹 G", allocationRowKey: "ROW-OWH04A", ownership: "GROUP_TOTAL", ownershipRef: "G-OWH04", amountStatus: "HELD", investmentAmount: null },
      { name: "그룹 G", allocationRowKey: "ROW-OWH04B", ownership: "GROUP_TOTAL", ownershipRef: "G-OWH04", investmentAmount: 70 * EOK },
    ],
    amountCandidates: [
      { index: 0, name: "그룹 G", candidateAmount: 70 * EOK, amountStatus: "HELD", ownership: "GROUP_TOTAL", allocationRowKey: "ROW-OWH04A", ownershipRef: "G-OWH04", sourceCellId: "owh04:c1" },
    ],
  };
  const { id } = await seedPair(r, seeded);
  const res = await reportCorrect(id, (d) => ({ ...d, legacyNote: "OWH04 후속" }), REASON_ACK, { acknowledgeFinancialConflict: true });
  const stored = await dbExtracted(r);
  const w = Array.isArray(stored.normal?.financialConsistency?.warnings)
    ? stored.normal.financialConsistency.warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP") : null;
  c.add("저장 표지 경고: UNVERIFIED · JOINT_UNIT_AMOUNT_HELD · 0원 충돌 코드 아님",
    res.res.status === 200 && Boolean(w) && w.ownershipEvidenceStatus === "UNVERIFIED"
      && Array.isArray(w.ownershipAmbiguityCodes) && w.ownershipAmbiguityCodes.includes("JOINT_UNIT_AMOUNT_HELD")
      && !w.ownershipAmbiguityCodes.includes("EXPLICIT_ZERO_VS_POSITIVE_CONFLICT")
      && w.possibleTotalMin === 70 * EOK && w.possibleTotalMax === 70 * EOK,
    { status: res.res.status, w, err: String(res.res.json?.error ?? "").slice(0, 300) });
  return c.finish();
}

async function owH5() {
  const c = newCase("OW-H05", "R11-A EXT-R10-10 — 서로 다른 그룹 0원·70억: 독립 정상값(충돌 아님, 200)");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("OWH05 최초"));
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "그룹 A", allocationRowKey: "ROW-OWH05A", ownership: "GROUP_TOTAL", ownershipRef: "G-OWH05A", investmentAmount: 0 },
      { name: "그룹 B", allocationRowKey: "ROW-OWH05B", ownership: "GROUP_TOTAL", ownershipRef: "G-OWH05B", investmentAmount: 70 * EOK },
    ];
    return d;
  });
  const stored = await dbExtracted(r);
  c.add("200 저장 · 그룹별 독립(0원 그룹·70억 그룹 근거 유지) · 충돌 표지 없음",
    res.res.status === 200 && stored.normal?.recipientDetails?.[0]?.investmentAmount === 0
      && stored.normal?.recipientDetails?.[1]?.investmentAmount === 70 * EOK
      && stored.normal?.financialConsistency === undefined,
    { status: res.res.status, rows: stored.normal?.recipientDetails?.map((x) => x.investmentAmount), err: String(res.res.json?.error ?? "").slice(0, 300) });
  return c.finish();
}

/* ══════════ C. EXT-R10-11 — 보수 하한 vs 실현 가능한 최소 합계 HTTP 실측 ══════════ */

async function r11h() {
  const c = newCase("R11-11H", "R11-A EXT-R10-11 — 그룹 {70억,90억} + 미확인 90억(조달 200억): conservativeLowerBound 70억 · possibleTotalMin 90억 · max 180억");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R11H 최초"));
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "충돌 그룹", allocationRowKey: "ROW-R11H1", ownership: "GROUP_TOTAL", ownershipRef: "G-R11H", investmentAmount: 70 * EOK },
      { name: "충돌 그룹", allocationRowKey: "ROW-R11H2", ownership: "GROUP_TOTAL", ownershipRef: "G-R11H", investmentAmount: 90 * EOK },
      { name: "미확인", allocationRowKey: "ROW-R11HU", ownership: "GROUP_TOTAL", investmentAmount: 90 * EOK },
    ];
    return d;
  });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · CONFLICT · conservativeLowerBound 70억 · possibleTotalMin 90억(교정 전 70억) · possibleTotalMax 180억",
    res.res.status === 400 && Boolean(w) && w.ownershipEvidenceStatus === "CONFLICT"
      && w.conservativeLowerBound === 70 * EOK && w.possibleTotalMin === 90 * EOK && w.possibleTotalMax === 180 * EOK,
    { status: res.res.status, clb: w?.conservativeLowerBound, min: w?.possibleTotalMin, max: w?.possibleTotalMax, st: w?.ownershipEvidenceStatus, w });
  c.add("feasibleMinStatus EXACT · totalInvestmentAmount=보수 하한 70억 + UNCONFIRMED 표지 · WITHIN",
    Boolean(w) && w.feasibleMinStatus === "EXACT" && w.totalInvestmentAmount === 70 * EOK
      && w.totalInvestmentAmountKind === "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND" && w.fundingComparison === "WITHIN",
    { st: w?.feasibleMinStatus, tia: w?.totalInvestmentAmount, kind: w?.totalInvestmentAmountKind, fc: w?.fundingComparison });
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r11a-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    csrfTokenGlobal = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfTokenGlobal !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    const fns = [hbR1, hbR2, hbR3, owH1, owH2, owH3, owH4, owH5, r11h];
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
      phase: "post", tag: TAG, tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length, pass: cases.filter((c) => c.pass).length, fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
      passedCases: cases.filter((c) => c.pass).map((c) => c.caseId),
    };
    writeFileSync(`${OUT_DIR}/r11a-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}
await main().then(() => {
  process.exit(cases.length === 9 && cases.every((c) => c.pass) ? 0 : 1);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r11a-verify.json`, JSON.stringify({ summary: { phase: "post", error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch { /* ignore */ }
  console.error(error);
  process.exit(2);
});
