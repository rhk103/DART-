// D-03 P2-R10-B — EXT-R9-05(혼합 소유권 보수적 하한) · EXT-R9-06(동일 행 복수 후보) · EXT-R9-07(근거 충돌 독립 보고) ·
//                  EXT-R9-08(안전 정수·확인 표지 신원) · EXT-R9-09(v3 공시 출처 결박 · v2 자동복원 분리) 실제 HTTP 실측.
//   env: DATABASE_URL · R2B_TREE (격리 트리) · R2B_OUT_DIR · R10B_PHASE (pre|post)
//   pre  = R9-G 기준선 dist (교정 전) — 결함 재현, post = R10-B 교정 dist — 전건 PASS
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const PHASE = process.env.R10B_PHASE || process.env.R9B_PHASE || "post";
const TAG = process.env.R2B_TAG || "r10b";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;
const snap = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);
const {
  encodeCorrectionHistoryEnvelope, decodeCorrectionHistoryRecord,
  describeExtractionCorrectionHistory, resolveCorrectionRestoreTarget, isCorrectionRestoreAuthorized,
} = snap;

const TOKEN = "r10b-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 R10B 검증 법인";
const STOCK = "654324";
const REPORT_DATE = "2099-12-30";
const REASON = "R10-B 검증용 정정 사유 — 원문 대조 확인";
const REASON2 = "R10-B 검증용 두 번째 정정 사유 — 원문 대조 확인";
const REASON3 = "R10-B 검증용 복원 사유 — 이전 이력 복구 확인";
const REASON_ACK = "R10-B 검증용 확인 사유 — 범위 확인 후 저장";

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
const nextReceipt = () => `20991230${String(9_000_000 + ++receiptSeq).padStart(7, "0")}`;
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
async function insertCorrectionRow({ disclosureId, receiptNo, prev, corr, reason, createdAt = null }) {
  const r = await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     VALUES ($1, $2, $3::jsonb, $4::jsonb, $5, COALESCE($6::timestamptz, now())) RETURNING id`,
    [disclosureId ?? null, receiptNo, JSON.stringify(prev), JSON.stringify(corr), reason, createdAt]);
  return r.rows[0].id;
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
const getPmHistory = (receiptNo) =>
  httpCall({ method: "GET", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}/extraction-corrections`, csrf: false });
const postPm = (receiptNo, sourceType, body, csrfToken) =>
  httpCall({ method: "POST", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}/extraction-corrections?sourceType=${sourceType}`, body, csrfToken });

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
const conflictWarnings = (res, label) => {
  const conflicts = Array.isArray(res.json?.financialConsistencyConflicts) ? res.json.financialConsistencyConflicts : [];
  const picked = label === undefined ? conflicts : conflicts.filter((x) => (label === "정정 extracted" ? x.label === "정정 extracted" : String(x.label).includes(label)));
  return { conflicts, picked, warnings: picked.flatMap((x) => (Array.isArray(x.warnings) ? x.warnings : [])) };
};
const overlap = (warnings) => warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");

/* ══════════ A. EXT-R9-05 — 명시·미확인 혼합 공동 소유의 보수적 하한 (v8.40 §9.2~9.3) ══════════ */

/* R10B-01: 명시 그룹 60억 + 미확인 60억 → 최소 60억~최대 120억 (교정 전: 최소 120억 과대) */
async function r10b01() {
  const c = newCase("R10B-01", "EXT-R9-05 — 명시 그룹 60억 + 근거 없는 60억(조달 100억): 최소 60억~최대 120억 · 하한 60% · UNVERIFIED");
  const r = nextReceipt();
  const { id } = await seedPair(r, { fundingAmount: 10_000_000_000, legacyNote: "R10B01 혼합", recipientDetails: [] });
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "그룹 A", allocationRowKey: "ROW-R10B01A", ownership: "GROUP_TOTAL", ownershipRef: "G-A", investmentAmount: 6_000_000_000, investmentRatio: 60 },
      { name: "미확인 B", allocationRowKey: "ROW-R10B01B", ownership: "GROUP_TOTAL", investmentAmount: 6_000_000_000, investmentRatio: 60 },
    ];
    return d;
  });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · possibleTotalMin 60억 · possibleTotalMax 120억(교정 전 최소 120억 과대 계산) · totalInvestmentAmount=하한 60억",
    res.res.status === 400 && Boolean(w) && w.possibleTotalMin === 6_000_000_000 && w.possibleTotalMax === 12_000_000_000
      && w.totalInvestmentAmount === 6_000_000_000,
    { status: res.res.status, w });
  c.add("소유권 상태 UNVERIFIED · 조달 대비 POSSIBLE_EXCESS · 하한 기준 비율 60%",
    Boolean(w) && w.ownershipEvidenceStatus === "UNVERIFIED" && w.fundingComparison === "POSSIBLE_EXCESS" && w.derivedRatioPercent === 60,
    { st: w?.ownershipEvidenceStatus, fc: w?.fundingComparison, dr: w?.derivedRatioPercent });
  return c.finish();
}

/* R10B-02: 명시 그룹 2개(각 60억) + 미확인 60억 → 120억~180억 */
async function r10b02() {
  const c = newCase("R10B-02", "EXT-R9-05 — 서로 다른 명시 그룹 2개(각 60억) + 근거 없는 60억: 최소 120억~최대 180억 · 하한 120% · DEFINITE_EXCESS");
  const r = nextReceipt();
  const { id } = await seedPair(r, { fundingAmount: 10_000_000_000, legacyNote: "R10B02 2그룹+미확인", recipientDetails: [] });
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "그룹 A", allocationRowKey: "ROW-R10B02A", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b02:t0:r1:c2", investmentAmount: 6_000_000_000, investmentRatio: 60 },
      { name: "그룹 B", allocationRowKey: "ROW-R10B02B", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b02:t0:r2:c2", investmentAmount: 6_000_000_000, investmentRatio: 60 },
      { name: "미확인 C", allocationRowKey: "ROW-R10B02C", ownership: "GROUP_TOTAL", investmentAmount: 6_000_000_000, investmentRatio: 60 },
    ];
    return d;
  });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · 최소 120억 · 최대 180억 · 확정 초과(DEFINITE_EXCESS) — 미확인 1건이 하한을 부풀리지 않음",
    res.res.status === 400 && Boolean(w) && w.possibleTotalMin === 12_000_000_000 && w.possibleTotalMax === 18_000_000_000
      && w.fundingComparison === "DEFINITE_EXCESS",
    { status: res.res.status, w });
  return c.finish();
}

/* R10B-03/04: 저장본에 상충하는 복수 소유 후보(같은 키·다른 원문 셀)가 남아 있을 때 — 첫 후보 자동 선택 금지 · 순서 무관 */
async function r10b03() {
  const c = newCase("R10B-03", "EXT-R9-06 — 저장된 같은 키·다른 원문 셀 상충 후보: 첫 후보 자동 선택 없이 CONFLICT 보존(모호 사유 명시)");
  const r = nextReceipt();
  const { id } = await seedPair(r, {
    fundingAmount: 10_000_000_000, legacyNote: "R10B03 상충 후보",
    recipientDetails: [{ name: "후보행", allocationRowKey: "ROW-R10B03", amountStatus: "HELD", investmentAmount: null }],
    amountCandidates: [
      { index: 0, name: "후보행", candidateAmount: 6_000_000_000, amountStatus: "HELD", ownership: "GROUP_TOTAL", allocationRowKey: "ROW-R10B03", sourceCellId: "doc-r10b03:c1" },
      { index: 0, name: "후보행", candidateAmount: 6_000_000_000, amountStatus: "HELD", ownership: "GROUP_TOTAL", allocationRowKey: "ROW-R10B03", sourceCellId: "doc-r10b03:c2" },
    ],
  });
  const res = await reportCorrect(id, (d) => { d.legacyNote = "R10B03 후속"; return d; }, REASON_ACK, { acknowledgeFinancialConflict: true });
  const marker = (await dbExtracted(r)).normal.financialConsistency;
  const w = Array.isArray(marker?.warnings) ? marker.warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP") : null;
  c.add("200 · 서버 표지 경고에 CONFLICT · CANDIDATE_OWNERSHIP_CONFLICT(첫 후보 자동 선택 금지) · 조달 대비 UNKNOWN(금액 미확정)",
    res.res.status === 200 && Boolean(w) && w.ownershipEvidenceStatus === "CONFLICT"
      && Array.isArray(w.ownershipAmbiguityCodes) && w.ownershipAmbiguityCodes.includes("CANDIDATE_OWNERSHIP_CONFLICT")
      && w.fundingComparison === "UNKNOWN",
    { status: res.res.status, w, err: String(res.res.json?.error ?? "").slice(0, 300), code: res.res.json?.code });
  // 순서 반전(stored) — 경고 신원·상태 동일해야 한다(후보 배열 순서 의존 0).
  const r2 = nextReceipt();
  const { id: id2 } = await seedPair(r2, {
    fundingAmount: 10_000_000_000, legacyNote: "R10B04 상충 후보 반전",
    recipientDetails: [{ name: "후보행", allocationRowKey: "ROW-R10B03", amountStatus: "HELD", investmentAmount: null }],
    amountCandidates: [
      { index: 0, name: "후보행", candidateAmount: 6_000_000_000, amountStatus: "HELD", ownership: "GROUP_TOTAL", allocationRowKey: "ROW-R10B03", sourceCellId: "doc-r10b03:c2" },
      { index: 0, name: "후보행", candidateAmount: 6_000_000_000, amountStatus: "HELD", ownership: "GROUP_TOTAL", allocationRowKey: "ROW-R10B03", sourceCellId: "doc-r10b03:c1" },
    ],
  });
  const res2 = await reportCorrect(id2, (d) => { d.legacyNote = "R10B04 후속"; return d; }, REASON_ACK, { acknowledgeFinancialConflict: true });
  const marker2 = (await dbExtracted(r2)).normal.financialConsistency;
  const w2 = Array.isArray(marker2?.warnings) ? marker2.warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP") : null;
  c.add("R10B-04 후보 순서 반전에도 경고 신원·상태 동일(순서 의존 0)",
    res2.res.status === 200 && Boolean(w) && Boolean(w2) && w.identity === w2.identity && w.ownershipEvidenceStatus === w2.ownershipEvidenceStatus,
    { sameIdentity: w?.identity === w2?.identity, s1: w?.ownershipEvidenceStatus, s2: w2?.ownershipEvidenceStatus });
  return c.finish();
}

async function r10b04() {
  const c = newCase("R10B-04", "R10B-03 후보 순서 반전 — R10B-03 케이스 내 실측(저장본 순서 반전에도 경고 신원 동일)");
  const prior = cases.find((x) => x.caseId === "R10B-03");
  c.add("R10B-03 순서 반전 단언 존재·통과", Boolean(prior) && prior.checks.some((x) => x.name.startsWith("R10B-04") && x.pass),
    { priorPass: prior?.pass });
  return c.finish();
}

/* R10B-05: 같은 sourceCellId·다른 groupId → 소유 근거 교차 충돌 감지 */
async function r10b05() {
  const c = newCase("R10B-05", "EXT-R9-06 — 같은 원문 셀에 서로 다른 groupId: 셀 교차 충돌(SAME_CELL_GROUP_CONFLICT) · 확정 PROVEN 합산 금지");
  const r = nextReceipt();
  const { id } = await seedPair(r, { fundingAmount: 10_000_000_000, legacyNote: "R10B05 셀 교차 충돌", recipientDetails: [] });
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "그룹 A", allocationRowKey: "ROW-R10B05A", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b05:c1", groupId: "G-A", investmentAmount: 6_000_000_000, investmentRatio: 60 },
      { name: "그룹 B", allocationRowKey: "ROW-R10B05B", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b05:c1", groupId: "G-B", investmentAmount: 4_000_000_000, investmentRatio: 40 },
    ];
    return d;
  });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("같은 셀에 다른 그룹 → CONFLICT · SAME_CELL_GROUP_CONFLICT · 같은 셀 1회 확정 금지",
    Boolean(w) && w.ownershipEvidenceStatus === "CONFLICT"
      && Array.isArray(w.ownershipAmbiguityCodes) && w.ownershipAmbiguityCodes.includes("SAME_CELL_GROUP_CONFLICT"),
    { status: res.res.status, w });
  return c.finish();
}

/* R10B-06: 다른 sourceCellId·같은 그룹명 → 이름만으로 소유 단위 확정 금지 */
async function r10b06() {
  const c = newCase("R10B-06", "EXT-R9-05 — 다른 원문 셀·같은 groupName: 이름만으로 하나의 소유 단위로 병합하지 않는다(독립 합산 120억)");
  const r = nextReceipt();
  const { id } = await seedPair(r, { fundingAmount: 10_000_000_000, legacyNote: "R10B06 이름 병합 금지", recipientDetails: [] });
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "그룹 A", allocationRowKey: "ROW-R10B06A", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b06:c1", groupName: "같은그룹명", investmentAmount: 6_000_000_000, investmentRatio: 60 },
      { name: "그룹 B", allocationRowKey: "ROW-R10B06B", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b06:c2", groupName: "같은그룹명", investmentAmount: 6_000_000_000, investmentRatio: 60 },
    ];
    return d;
  });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · 최소=최대 120억(이름 병합 0·셀 2개 독립) · PROVEN · DEFINITE_EXCESS",
    res.res.status === 400 && Boolean(w) && w.possibleTotalMin === 12_000_000_000 && w.possibleTotalMax === 12_000_000_000
      && w.ownershipEvidenceStatus === "PROVEN" && w.fundingComparison === "DEFINITE_EXCESS",
    { status: res.res.status, w });
  const r2 = nextReceipt();
  const seeded2 = await seedPair(r2, { fundingAmount: 10_000_000_000, legacyNote: "R10B06 이름만", recipientDetails: [] });
  const res2 = await reportCorrect(seeded2.id, (d) => {
    d.recipientDetails = [
      { name: "그룹 A", allocationRowKey: "ROW-R10B06C", ownership: "GROUP_TOTAL", groupName: "이름만그룹", investmentAmount: 6_000_000_000, investmentRatio: 60 },
      { name: "그룹 B", allocationRowKey: "ROW-R10B06D", ownership: "GROUP_TOTAL", groupName: "이름만그룹", investmentAmount: 6_000_000_000, investmentRatio: 60 },
    ];
    return d;
  });
  const w2 = overlap(conflictWarnings(res2.res, "정정 extracted").warnings);
  c.add("이름 근거만 있는 두 행 → UNVERIFIED · GROUP_NAME_ONLY 명시(이름으로 소유 단위 확정 금지) · 범위 60~120억",
    Boolean(w2) && w2.ownershipEvidenceStatus === "UNVERIFIED"
      && Array.isArray(w2.ownershipAmbiguityCodes) && w2.ownershipAmbiguityCodes.includes("GROUP_NAME_ONLY")
      && w2.possibleTotalMin === 6_000_000_000 && w2.possibleTotalMax === 12_000_000_000,
    { status: res2.res.status, w: w2 });
  return c.finish();
}

/* R10B-07: 그룹 금액 충돌 + 미확인 그룹 동시 존재 → 충돌 상태 보존 */
async function r10b07() {
  const c = newCase("R10B-07", "EXT-R9-07 — 그룹 금액 충돌(70억·90억)과 미확인 그룹(60억)이 동시 존재: CONFLICT 보존(UNVERIFIED 로 덮이지 않음)");
  const r = nextReceipt();
  const { id } = await seedPair(r, { fundingAmount: 20_000_000_000, legacyNote: "R10B07 충돌+미확인", recipientDetails: [] });
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "충돌 그룹", allocationRowKey: "ROW-R10B07A", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b07:c1", investmentAmount: 7_000_000_000, investmentRatio: 35 },
      { name: "충돌 그룹", allocationRowKey: "ROW-R10B07B", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b07:c1", investmentAmount: 9_000_000_000, investmentRatio: 45 },
      { name: "미확인 그룹", allocationRowKey: "ROW-R10B07C", ownership: "GROUP_TOTAL", investmentAmount: 6_000_000_000, investmentRatio: 30 },
    ];
    return d;
  });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("CONFLICT 상태 유지 · 범위 하한 130억(충돌 셀 최소 70억 + 미확인 60억) / 상한 150억(90억 + 60억)",
    Boolean(w) && w.ownershipEvidenceStatus === "CONFLICT" && w.possibleTotalMin === 13_000_000_000 && w.possibleTotalMax === 15_000_000_000,
    { status: res.res.status, w });
  return c.finish();
}

/* R10B-08: 조달액 이내의 소유 근거 금액 충돌 → 근거 충돌 독립 기록(경고 생성이 초과 여부에 종속되지 않음) */
async function r10b08() {
  const c = newCase("R10B-08", "EXT-R9-07 §9.5 — 조달 200억 이내(70억/90억 같은 셀 충돌): 초과 0 이지만 근거 충돌을 독립 보고(WITHIN + CONFLICT)");
  const r = nextReceipt();
  const { id } = await seedPair(r, { fundingAmount: 200_000_000_000, legacyNote: "R10B08 이내 충돌", recipientDetails: [] });
  const before = await readReportState(id);
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "충돌 그룹", allocationRowKey: "ROW-R10B08A", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b08:c1", investmentAmount: 7_000_000_000, investmentRatio: 3.5 },
      { name: "충돌 그룹", allocationRowKey: "ROW-R10B08B", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b08:c1", investmentAmount: 9_000_000_000, investmentRatio: 4.5 },
    ];
    return d;
  });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · 근거 충돌 기록(CONFLICT) + 조달 대비 WITHIN(초과 없음) — 충돌이 초과 판정에 종속되지 않음",
    res.res.status === 400 && Boolean(w) && w.ownershipEvidenceStatus === "CONFLICT" && w.fundingComparison === "WITHIN",
    { status: res.res.status, w, before: sha(before.version) });
  const after = await dbExtracted(r);
  c.add("거부 시 공시 저장값 무변경(비확인 저장 0)", sha(after.normal) === sha(before.version), { same: sha(after.normal) === sha(before.version) });
  const acked = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "충돌 그룹", allocationRowKey: "ROW-R10B08A", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b08:c1", investmentAmount: 7_000_000_000, investmentRatio: 3.5 },
      { name: "충돌 그룹", allocationRowKey: "ROW-R10B08B", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b08:c1", investmentAmount: 9_000_000_000, investmentRatio: 4.5 },
    ];
    return d;
  }, REASON_ACK, { acknowledgeFinancialConflict: true });
  c.add("명시 확인(ack) 시 저장 200 — 근거 충돌도 확인 후 기록 가능", acked.res.status === 200,
    { status: acked.res.status, error: String(acked.res.json?.error ?? "").slice(0, 200) });
  return c.finish();
}

/* R10B-09: 같은 이름의 키 없는 행 복수 — 이름만으로 소유 단위·행을 확정하지 않는다(상류 병합 거부 실측) */
async function r10b09() {
  const c = newCase("R10B-09", "EXT-R9-06 — 같은 이름의 키 없는 행 2개: 이름으로 행·소유 단위를 확정하지 않고 400 거부(모호성 은폐 금지)");
  const r = nextReceipt();
  const { id } = await seedPair(r, { fundingAmount: 10_000_000_000, legacyNote: "R10B09 이름 모호", recipientDetails: [] });
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "동일명 조합", investmentAmount: 6_000_000_000, investmentRatio: 60 },
      { name: "동일명 조합", investmentAmount: 6_000_000_000, investmentRatio: 60 },
    ];
    return d;
  });
  const code = res.res.json?.code;
  c.add("400 · 이름 동일 키 없는 행은 병합 신원 확정 불가로 거부(DUPLICATE_ARRAY_IDENTITY/AMBIGUOUS_EXISTING_ITEM 등) — 이름으로 소유 단위 확정 0",
    res.res.status === 400 && typeof code === "string" && /IDENTITY|AMBIGUOUS/.test(code),
    { status: res.res.status, code, err: String(res.res.json?.error ?? "").slice(0, 260) });
  // 저장본에 이미 있는 이름만 근거(그룹명) 두 행은 이름으로 병합하지 않고 각각 독립 단위로 합산한다(이름 확정 금지·R10B-06 대조).
  const r2 = nextReceipt();
  const { id: id2 } = await seedPair(r2, { fundingAmount: 10_000_000_000, legacyNote: "R10B09 이름 근거", recipientDetails: [] });
  const res2 = await reportCorrect(id2, (d) => {
    d.recipientDetails = [
      { name: "그룹 A", allocationRowKey: "ROW-R10B09A", ownership: "GROUP_TOTAL", groupName: "동일명", investmentAmount: 6_000_000_000, investmentRatio: 60 },
      { name: "그룹 B", allocationRowKey: "ROW-R10B09B", ownership: "GROUP_TOTAL", groupName: "동일명", investmentAmount: 6_000_000_000, investmentRatio: 60 },
    ];
    return d;
  });
  const w2 = overlap(conflictWarnings(res2.res, "정정 extracted").warnings);
  c.add("이름 근거(그룹명)만 있는 별개 행 2개 → UNVERIFIED · GROUP_NAME_ONLY · 이름 병합 없이 범위 60~120억",
    Boolean(w2) && w2.ownershipEvidenceStatus === "UNVERIFIED"
      && Array.isArray(w2.ownershipAmbiguityCodes) && w2.ownershipAmbiguityCodes.includes("GROUP_NAME_ONLY")
      && w2.possibleTotalMin === 6_000_000_000 && w2.possibleTotalMax === 12_000_000_000,
    { status: res2.res.status, w: w2 });
  return c.finish();
}

/* R10B-10: 동일 대형 그룹 금액 반복 → 중복 제거 전후 안전 정수 판정 대조 */
async function r10b10() {
  const c = newCase("R10B-10", "EXT-R9-08 ② — 같은 원문 셀 5,000조×2(행 합계 1경 초과·단위 합계는 안전 정수): 중복 제거 후 안전 정수면 보류하지 않는다");
  const r = nextReceipt();
  const huge = 5_000_000_000_000_000; // 5e15 (< 2^53-1)
  const { id } = await seedPair(r, { fundingAmount: 9_000_000_000_000_000, legacyNote: "R10B10 대형 중복", recipientDetails: [] });
  const res = await reportCorrect(id, (d) => {
    d.recipientDetails = [
      { name: "대형 그룹", allocationRowKey: "ROW-R10B10A", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b10:c1", investmentAmount: huge, investmentRatio: 55.5 },
      { name: "대형 그룹", allocationRowKey: "ROW-R10B10B", ownership: "GROUP_TOTAL", sourceCellId: "doc-r10b10:c1", investmentAmount: huge, investmentRatio: 55.5 },
    ];
    return d;
  });
  const warnings = conflictWarnings(res.res, "정정 extracted").warnings;
  c.add("200 · 같은 셀 중복 제거(1회 5e15 ≤ 조달 9e15) → 불필요한 안전 정수 보류 없음 · UNSAFE_INTEGER 경고 0",
    res.res.status === 200 && warnings.every((x) => x.code !== "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT"),
    { status: res.res.status, error: String(res.res.json?.error ?? "").slice(0, 240), codes: warnings.map((x) => x.code) });
  return c.finish();
}

/* R10B-11: 안전 합계 실패 시 경고 — 부정확한 합계를 확정 필드에 쓰지 않음 */
async function r10b11() {
  const c = newCase("R10B-11", "EXT-R9-08 ① — 안전 정수 실패 경고에 부정확한 합계(totalInvestmentAmount)를 기록하지 않는다");
  const r = nextReceipt();
  const { id } = await seedPair(r, { fundingAmount: null, legacyNote: "R10B11 비안전 합계", recipientDetails: [] });
  const res = await reportCorrect(id, (d) => {
    d.fundingAmount = 9_000_000_000_000_000;
    d.recipientDetails = [
      { name: "오버플로A", allocationRowKey: "ROW-R10B11A", investmentAmount: 5_000_000_000_000_000, investmentRatio: 55.5 },
      { name: "오버플로B", allocationRowKey: "ROW-R10B11B", investmentAmount: 5_000_000_000_000_000, investmentRatio: 55.5 },
    ];
    return d;
  });
  const warnings = conflictWarnings(res.res, "정정 extracted").warnings;
  const w = warnings.find((x) => x.code === "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT");
  c.add("400 · 안전 정수 보류 경고 · 정확한 합계 필드 미기록(undefined) · 비율 미기록 · 확정 CONFLICT 0",
    res.res.status === 400 && Boolean(w) && w.totalInvestmentAmount === undefined && w.derivedRatioPercent === undefined
      && warnings.every((x) => x.classification !== "CONFLICT"),
    { status: res.res.status, w });
  c.add("경고 문구에 '정확한 합계·비율을 기록하지 않습니다' 명시",
    Boolean(w) && String(w.detail).includes("정확한 합계·비율을 기록하지 않습니다"), { detail: String(w?.detail).slice(0, 200) });
  return c.finish();
}

/* R10B-12: 수치 동일·분모 후보 역할 변경 → 경고별 표지 승계 계약 */
async function r10b12() {
  const c = newCase("R10B-12", "EXT-R9-08 ③ — 선언 비율 초과 경고 신원이 분모 후보 역할 구성에 결박(같은 금액·다른 역할이면 새 신원)");
  const r = nextReceipt();
  const { id } = await seedPair(r, {
    fundingAmount: 2_000_000_000, legacyNote: "R10B12 분모역할",
    issuanceResult: { issuedAmount: 2_000_000_000, paidAmount: null, plannedAmount: null },
    recipientDetails: [{ name: "비율초과조합", allocationRowKey: "ROW-R10B12", investmentAmount: 1_000_000_000, investmentRatio: 50 }],
  });
  // 1) 비율 150% 유입 + 분모 후보 = fundingAmount(decision) + issuedAmount(issued_result)
  const first = await reportCorrect(id, (d) => { d.recipientDetails[0] = { ...d.recipientDetails[0], investmentRatio: 150 }; return d; });
  const w1 = conflictWarnings(first.res, "정정 extracted").warnings.find((x) => x.code === "DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE");
  c.add("비율 150% 유입 → 400 경고 · 시점 검증 수준 NUMERICALLY_EQUIVALENT · 후보 2건",
    first.res.status === 400 && Boolean(w1) && w1.denominatorTimepointVerification === "NUMERICALLY_EQUIVALENT"
      && Array.isArray(w1.denominatorCandidates) && w1.denominatorCandidates.length === 2,
    { status: first.res.status, w: w1 });
  // 2) 같은 금액이지만 후보 역할이 issued_result → paid_result 로 바뀐 경우
  const second = await reportCorrect(id, (d) => {
    d.recipientDetails[0] = { ...d.recipientDetails[0], investmentRatio: 150 };
    d.issuanceResult = { issuedAmount: null, paidAmount: 2_000_000_000, plannedAmount: null };
    return d;
  });
  const w2 = conflictWarnings(second.res, "정정 extracted").warnings.find((x) => x.code === "DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE");
  c.add("후보 역할(issued_result → paid_result)이 바뀌면 같은 금액이라도 경고 신원이 다르다(자동 승계 0)",
    second.res.status === 400 && Boolean(w2) && Boolean(w1) && w1.identity !== w2.identity,
    { status: second.res.status, same: w1?.identity === w2?.identity });
  return c.finish();
}

/* R10B-13: revision 안전 정수 경계 — 비안전 revision 표지는 손상 처리(증가 정밀도 손실 금지) */
async function r10b13() {
  const c = newCase("R10B-13", "EXT-R9-08 ④ — revision 이 안전 정수 범위 밖인 기존 표지는 손상(DAMAGED) 으로 분리하고 새 확인을 요구한다");
  const r = nextReceipt();
  const { id } = await seedPair(r, {
    fundingAmount: 2_000_000_000, legacyNote: "R10B13 revision 경계",
    recipientDetails: [{ name: "revision조합", allocationRowKey: "ROW-R10B13", investmentAmount: 3_000_000_000, investmentRatio: 150 }],
  });
  const storedBefore = await dbExtracted(r);
  const markerIds = (storedBefore.normal.financialConsistency?.warningIdentities ?? []);
  const brokenMarker = {
    status: "ACKNOWLEDGED_CONFLICT", basis: "admin_correction_acknowledgement",
    generatedBy: "server_financial_consistency_guard",
    codes: ["DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE"], classifications: ["INVALID_DECLARED_RATIO"],
    warnings: storedBefore.normal.financialConsistency?.warnings ?? [],
    warningIdentities: markerIds,
    revision: 9_007_199_254_740_992, // 2^53 — Number.isInteger true, 안전 정수 아님
    acknowledgedAt: "2026-12-30T00:00:00.000Z", acknowledgedReason: "R10B13 사전 확인",
    evidenceSha256: createHash("sha256").update(JSON.stringify(markerIds), "utf8").digest("hex"),
  };
  await setStoredNormal(r, { ...storedBefore.normal, financialConsistency: brokenMarker });
  const res = await reportCorrect(id, (d) => { d.legacyNote = "R10B13 후속"; return d; }, REASON2);
  const conflicts = Array.isArray(res.res.json?.financialConsistencyConflicts) ? res.res.json.financialConsistencyConflicts : [];
  c.add("비안전 revision 표지 → 승계 거부(400 · damaged_acknowledgement · 새 확인 요구)",
    res.res.status === 400 && conflicts.some((x) => x.acknowledgementReason === "damaged_acknowledgement"),
    { status: res.res.status, reasons: conflicts.map((x) => x.acknowledgementReason) });
  const acked = await reportCorrect(id, (d) => { d.legacyNote = "R10B13 후속"; return d; }, REASON_ACK, { acknowledgeFinancialConflict: true });
  const after = (await dbExtracted(r)).normal.financialConsistency;
  c.add("새 확인 저장 200 · 새 revision 은 양의 안전 정수(1 이상) 로 재기록",
    acked.res.status === 200 && Number.isSafeInteger(after?.revision) && after.revision > 0,
    { status: acked.res.status, revision: after?.revision });
  return c.finish();
}

/* R10B-14: 해소 경고 50건 초과 후 재발·재해소 — 생략 건수(고유 신원 수) 의미 일관성 */
async function r10b14() {
  const c = newCase("R10B-14", "EXT-R9-08 ④ — 해소 신원 50건 초과 보존 후 재발·재해소: 생략 건수는 고유 신원 수(재해소 중복 누적 0)");
  const r = nextReceipt();
  const { id } = await seedPair(r, {
    fundingAmount: 2_000_000_000, legacyNote: "R10B14 생략 건수",
    recipientDetails: [
      { name: "해소조합", allocationRowKey: "ROW-R10B14", investmentAmount: 1_000_000_000, investmentRatio: 150 },
      { name: "초과조합", allocationRowKey: "ROW-R10B14B", investmentAmount: 3_000_000_000, investmentRatio: 100 },
    ],
  });
  // 1) 자연 확인 저장 → 서버 표지(경고 2건: 개인 초과 + 선언 비율) 생성
  const seeded = await reportCorrect(id, (d) => { d.legacyNote = "R10B14 최초 확인"; return d; }, REASON_ACK, { acknowledgeFinancialConflict: true });
  const marker1 = (await dbExtracted(r)).normal.financialConsistency;
  c.add("사전: ack 저장 200 · 서버 표지 revision 1 · 경고 3건(개인 초과·합계 초과·선언 비율)", seeded.res.status === 200 && marker1?.revision === 1
    && Array.isArray(marker1?.warnings) && marker1.warnings.length === 3,
    { status: seeded.res.status, rev: marker1?.revision, warns: marker1?.warnings?.length });
  // 2) 과거 해소 신원 60건(보존 50 + 생략 10)을 DB 에 주입 — 표지 신뢰(실드)는 경고 신원에 걸려 있어 영향 없음
  const fakes = Array.from({ length: 60 }, (_, i) => `fake-resolved-${String(i).padStart(3, "0")}`).sort();
  const digests = fakes.slice(50).map((x) => createHash("sha256").update(x, "utf8").digest("hex").slice(0, 16)).sort();
  const storedNow = (await dbExtracted(r)).normal;
  await setStoredNormal(r, {
    ...storedNow,
    financialConsistency: {
      ...storedNow.financialConsistency,
      resolvedWarningIdentities: fakes.slice(0, 50),
      resolvedWarningIdentitiesOmitted: 10,
      resolvedWarningIdentityOmittedDigests: digests,
    },
  });
  // 3) 무관 정정(사유만) → 표지 재구성: 생략 건수 10 유지
  const step2 = await reportCorrect(id, (d) => { d.legacyNote = "R10B14 재구성"; return d; }, REASON_ACK, { acknowledgeFinancialConflict: true });
  const m2 = (await dbExtracted(r)).normal.financialConsistency;
  c.add("재구성 후: 생략 건수 10 유지 · 보존 목록 50건", step2.res.status === 200 && m2?.resolvedWarningIdentitiesOmitted === 10
    && m2?.resolvedWarningIdentities?.length === 50,
    { status: step2.res.status, omitted: m2?.resolvedWarningIdentitiesOmitted, kept: m2?.resolvedWarningIdentities?.length });
  // 4) 선언 비율 해소(150→50) → 새 해소 1건이 상한을 넘어 생략 → 고유 11
  const step3 = await reportCorrect(id, (d) => { d.recipientDetails[0] = { ...d.recipientDetails[0], investmentRatio: 50 }; return d; }, REASON_ACK, { acknowledgeFinancialConflict: true });
  const m3 = (await dbExtracted(r)).normal.financialConsistency;
  c.add("새 해소 1건 유입 → 생략 건수 11(고유 60→61) · 보존 50건", step3.res.status === 200 && m3?.resolvedWarningIdentitiesOmitted === 11
    && m3?.resolvedWarningIdentities?.length === 50,
    { status: step3.res.status, omitted: m3?.resolvedWarningIdentitiesOmitted });
  // 5) 같은 경고 재발(50→150) → 생략 건수 10 으로 되돌아감(해소 아님)
  const step4 = await reportCorrect(id, (d) => { d.recipientDetails[0] = { ...d.recipientDetails[0], investmentRatio: 150 }; return d; }, REASON_ACK, { acknowledgeFinancialConflict: true });
  const m4 = (await dbExtracted(r)).normal.financialConsistency;
  c.add("경고 재발 → 생략 건수 10 복귀(재발을 해소로 세지 않음)", step4.res.status === 200 && m4?.resolvedWarningIdentitiesOmitted === 10,
    { status: step4.res.status, omitted: m4?.resolvedWarningIdentitiesOmitted });
  // 6) 같은 경고 재해소 → 11(중복 누적 0, 고유 수 유지)
  const step5 = await reportCorrect(id, (d) => { d.recipientDetails[0] = { ...d.recipientDetails[0], investmentRatio: 50 }; return d; }, REASON_ACK, { acknowledgeFinancialConflict: true });
  const m5 = (await dbExtracted(r)).normal.financialConsistency;
  c.add("같은 경고 재해소 → 11 유지(12 로 부풀지 않음 — 생략 신원 다이제스트 보존)", step5.res.status === 200 && m5?.resolvedWarningIdentitiesOmitted === 11
    && Array.isArray(m5?.resolvedWarningIdentityOmittedDigests) && m5.resolvedWarningIdentityOmittedDigests.length === 11,
    { status: step5.res.status, omitted: m5?.resolvedWarningIdentitiesOmitted, digests: m5?.resolvedWarningIdentityOmittedDigests?.length });
  return c.finish();
}

/* R10B-15: 정정 후 사본에 같은 이름·금액의 레거시 근거 행 유지 → 이중 합산 여부 */
async function r10b15() {
  const c = newCase("R10B-15", "R10B-15 — 같은 이름·금액의 키 있는 행 + 레거시(키 없는) 행 공존: 근거 보존과 금액 집계 분리(최소 1회·최대 2회)");
  const r = nextReceipt();
  const { id } = await seedPair(r, {
    fundingAmount: 2_000_000_000, legacyNote: "R10B15 레거시 중복",
    recipientDetails: [
      { name: "테스트 인수인", allocationRowKey: "ROW-R10B15", investmentAmount: 1_000_000_000, investmentRatio: 50 },
      { name: "테스트 인수인", investmentAmount: 1_000_000_000, investmentRatio: 50 },
    ],
  });
  const res = await reportCorrect(id, (d) => { d.fundingAmount = 1_500_000_000; return d; });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · 중복 레거시 후보 명시(DUPLICATE_LEGACY_ROW_CANDIDATE) · 최소 10억~최대 20억(이중 합산 확정 금지)",
    res.res.status === 400 && Boolean(w) && w.possibleTotalMin === 1_000_000_000 && w.possibleTotalMax === 2_000_000_000
      && Array.isArray(w.ownershipAmbiguityCodes) && w.ownershipAmbiguityCodes.includes("DUPLICATE_LEGACY_ROW_CANDIDATE"),
    { status: res.res.status, w, err: String(res.res.json?.error ?? "").slice(0, 260), code: res.res.json?.code });
  const stored = await dbExtracted(r);
  c.add("거부 시 두 근거 행이 모두 보존(근거 삭제 0)", Array.isArray(stored.normal?.recipientDetails) && stored.normal.recipientDetails.length === 2,
    { rows: stored.normal?.recipientDetails?.length });
  const acked = await reportCorrect(id, (d) => { d.fundingAmount = 1_500_000_000; return d; }, REASON_ACK, { acknowledgeFinancialConflict: true });
  const marker = (await dbExtracted(r)).normal.financialConsistency;
  const w2 = Array.isArray(marker?.warnings) ? marker.warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP") : null;
  c.add("명시 확인 저장 200 · 표지에 최소~최대 범위와 중복 후보 사유 보존", acked.res.status === 200 && Boolean(w2)
    && w2.possibleTotalMin === 1_000_000_000 && w2.possibleTotalMax === 2_000_000_000
    && Array.isArray(w2.ownershipAmbiguityCodes) && w2.ownershipAmbiguityCodes.includes("DUPLICATE_LEGACY_ROW_CANDIDATE"),
    { status: acked.res.status, w: w2 });
  return c.finish();
}

/* ══════════ B. EXT-R9-09 — v3 공시 출처 결박 · v2 자동복원 분리 (v8.40 §12) ══════════ */

/* HT-23: 다른 공시에서 복사된 v3 봉투 → 출처 불일치로 거부 */
async function ht23() {
  const c = newCase("HT-23", "EXT-R9-09 — 정상 EDIT 봉투를 다른 공시 이력 행에 복사하면 출처 불일치(ORIGIN_PROVENANCE_MISMATCH)로 조회 은닉·복원 거부");
  const rA = nextReceipt();
  const rB = nextReceipt();
  const a = await seedPair(rA, baseShape("HT23 A 최초"));
  const b = await seedPair(rB, baseShape("HT23 B 최초"));
  const editA = await reportCorrect(a.id, (d) => ({ ...d, legacyNote: "HT23 A 정정" }), REASON);
  const histA = await historyRows(rA);
  const envA = histA[histA.length - 1].corrected_extracted;
  const decodedA = decodeCorrectionHistoryRecord({ correctedExtracted: envA });
  c.add("사전: A 정정 200 · 봉투 v3 · origin 접수번호 A·공시 id A", editA.res.status === 200
    && envA?.__d03CorrectionHistory === 3 && decodedA.kind === "direct" && decodedA.envelopeVersion === 3
    && decodedA.originReceiptNo === rA && decodedA.originDisclosureId === a.id,
    { status: editA.res.status, ver: envA?.__d03CorrectionHistory, rc: decodedA?.originReceiptNo, di: decodedA?.originDisclosureId, expR: rA, expD: a.id });
  const copiedId = await insertCorrectionRow({ disclosureId: b.id, receiptNo: rB, prev: baseShape("HT23 B 최초"), corr: envA, reason: "HT23 타 공시 봉투 복사" });
  const view = await getReportHistory(b.id);
  const row = Array.isArray(view.json) ? view.json.find((x) => x.id === copiedId) : null;
  c.add("조회: 복사 봉투 행은 ORIGIN_PROVENANCE_MISMATCH · afterStored 은닉 · restorable=false",
    view.status === 200 && row?.attributionStatus === "unverified" && row?.attributionIssue === "ORIGIN_PROVENANCE_MISMATCH"
      && row?.afterStored === null && row?.restorable === false,
    { status: view.status, s: row?.attributionStatus, issue: row?.attributionIssue, restorable: row?.restorable });
  const digestBefore = await stateDigest(rB);
  const restore = await reportRestore(b.id, copiedId);
  const digestAfter = await stateDigest(rB);
  c.add("복원 409 · attributionIssue ORIGIN_PROVENANCE_MISMATCH · 공시·사본·이력 무변경",
    restore.status === 409 && restore.json?.attributionIssue === "ORIGIN_PROVENANCE_MISMATCH" && digestBefore === digestAfter,
    { status: restore.status, issue: restore.json?.attributionIssue, same: digestBefore === digestAfter });
  return c.finish();
}

/* HT-24: 과거 v2 봉투(출처 미결박) → 자동 쓰기 복원 차단(UNVERIFIED_LEGACY_V2) · 신규 쓰기는 v3 */
async function ht24() {
  const c = newCase("HT-24", "EXT-R9-09 — 과거 v2 봉투(출처 미결박): 조회는 내용 표시 · 자동 쓰기 복원은 UNVERIFIED_LEGACY_V2 로 거부 · 신규 정정은 v3");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("HT24 최초"));
  const legacyEnv = encodeCorrectionHistoryEnvelope({
    submittedDraft: { ...baseShape("HT24 옛 초안") },
    afterStored: { ...baseShape("HT24 옛 저장"), lowestAdjustmentPrice: 8_000 },
    source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
  });
  const legacyId = await insertCorrectionRow({ disclosureId: id, receiptNo: r, prev: baseShape("HT24 최초"), corr: legacyEnv, reason: "HT24 과거 v2 봉투" });
  const view = await getReportHistory(id);
  const row = Array.isArray(view.json) ? view.json.find((x) => x.id === legacyId) : null;
  c.add("조회: v2 행은 내용 스냅샷 표시(basis DIRECT_SNAPSHOT) 이지만 restorable=false · UNVERIFIED_LEGACY_V2 · binding V2_CONTENT_ONLY",
    view.status === 200 && row?.afterStoredBasis === "DIRECT_SNAPSHOT" && row?.restorable === false
      && row?.restoreBlockedReason === "UNVERIFIED_LEGACY_V2" && row?.attributionBinding === "V2_CONTENT_ONLY",
    { status: view.status, basis: row?.afterStoredBasis, restorable: row?.restorable, blocked: row?.restoreBlockedReason, binding: row?.attributionBinding });
  const digestBefore = await stateDigest(r);
  const restore = await reportRestore(id, legacyId);
  const digestAfter = await stateDigest(r);
  c.add("복원 409 · attributionIssue UNVERIFIED_LEGACY_V2 · 무변경",
    restore.status === 409 && (restore.json?.attributionIssue === "UNVERIFIED_LEGACY_V2" || String(restore.json?.error ?? "").includes("UNVERIFIED_LEGACY_V2"))
      && digestBefore === digestAfter,
    { status: restore.status, issue: restore.json?.attributionIssue, error: String(restore.json?.error ?? "").slice(0, 200), same: digestBefore === digestAfter });
  const edit = await reportCorrect(id, (d) => ({ ...d, legacyNote: "HT24 신규 v3" }), REASON2);
  const hist = await historyRows(r);
  const newest = hist[hist.length - 1].corrected_extracted;
  const decodedNew = decodeCorrectionHistoryRecord({ correctedExtracted: newest });
  c.add("신규 정정 200 · 새 봉투 v3 · origin 접수번호·공시 id 결박",
    edit.res.status === 200 && newest?.__d03CorrectionHistory === 3 && decodedNew.envelopeVersion === 3
      && decodedNew.originReceiptNo === r && decodedNew.originDisclosureId === id,
    { status: edit.res.status, ver: newest?.__d03CorrectionHistory, rc: decodedNew?.originReceiptNo, di: decodedNew?.originDisclosureId });
  const view2 = await getReportHistory(id);
  const newestRow = Array.isArray(view2.json) ? view2.json.find((x) => x.correctedExtracted?.legacyNote === "HT24 신규 v3") : null;
  c.add("목록: 새 v3 행 verified · restorable=true · binding V3_ROW_BOUND",
    newestRow?.attributionStatus === "verified" && newestRow?.restorable === true && newestRow?.attributionBinding === "V3_ROW_BOUND",
    { s: newestRow?.attributionStatus, r: newestRow?.restorable, b: newestRow?.attributionBinding });
  return c.finish();
}

/* HT-25: v3 봉투인데 공시 id 신원이 없으면 출처 대조 불가(ORIGIN_PROVENANCE_ABSENT) */
async function ht25() {
  const c = newCase("HT-25", "EXT-R9-09 — v3 봉투를 공시 id 가 없는(disclosure_id NULL) 이력 행에서 판정: 출처 대조 불가로 ORIGIN_PROVENANCE_ABSENT · 복원 거부");
  const r = nextReceipt();
  // backfill 전용 접수번호(정본 dart_disclosures 없음) — power-map 기대 공시 id 는 null 이 된다.
  const insB = await q(
    `INSERT INTO dart_power_map_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, dart_url)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5::jsonb, $6) RETURNING id`,
    [r, REPORT_DATE, CORP, STOCK, JSON.stringify(baseShape("HT25 backfill 최초")), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${r}`]);
  const backfillId = insB.rows[0].id;
  const v3 = encodeCorrectionHistoryEnvelope({
    submittedDraft: baseShape("HT25 초안"), afterStored: baseShape("HT25 저장"),
    source: "backfill", operation: "EDIT", restoreOfCorrectionId: null,
    originReceiptNo: r, originDisclosureId: 987654,
  });
  const nullIdRow = await insertCorrectionRow({ disclosureId: null, receiptNo: r, prev: baseShape("HT25 최초"), corr: v3, reason: "HT25 공시 id 없는 행" });
  const view = await getPmHistory(r);
  const row = Array.isArray(view.json) ? view.json.find((x) => x.id === nullIdRow) : null;
  c.add("조회(power-map): ORIGIN_PROVENANCE_ABSENT · afterStored 은닉 · restorable=false",
    view.status === 200 && row?.attributionIssue === "ORIGIN_PROVENANCE_ABSENT" && row?.afterStored === null && row?.restorable === false,
    { status: view.status, issue: row?.attributionIssue, restorable: row?.restorable, s: row?.attributionStatus });
  const src = await httpCall({ method: "GET", path: `/api/admin/power-map/disclosures/${encodeURIComponent(r)}?sourceType=backfill`, csrf: false });
  const restore = await postPm(r, "backfill", {
    previousExtracted: clone(src.json.extracted), previousVersion: clone(src.json.extracted),
    extracted: clone(src.json.extracted), restoreCorrectionId: nullIdRow, reason: REASON3,
  }, csrfTokenGlobal);
  c.add("복원 409(출처 대조 불가)", restore.status === 409,
    { status: restore.status, issue: restore.json?.attributionIssue, error: String(restore.json?.error ?? "").slice(0, 200), backfillId });
  // 모듈 수준 대조: v3 봉투는 공시 접수번호·id 를 씰 대상에 포함한다(출처만 바꾼 위조 탐지) · v2 에 출처 키를 덧붙이면 허용 키 위반.
  const tampered = { ...v3, originReceiptNo: "209912309999999" };
  const decodedTampered = decodeCorrectionHistoryRecord({ correctedExtracted: tampered });
  const v2Base = encodeCorrectionHistoryEnvelope({ submittedDraft: baseShape("x"), afterStored: baseShape("y"), source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null });
  const v2Tampered = { ...v2Base, originReceiptNo: r };
  c.add("모듈: v3 출처 변조는 씰 불일치(malformed) · v2 에 출처 키를 덧붙이면 허용 키 위반(malformed)",
    decodedTampered.kind === "malformed" && decodedTampered.issue === "ENVELOPE_INTEGRITY_MISMATCH"
      && decodeCorrectionHistoryRecord({ correctedExtracted: v2Tampered }).kind === "malformed",
    { t: decodedTampered.kind + ":" + decodedTampered.issue, v2: decodeCorrectionHistoryRecord({ correctedExtracted: v2Tampered }).kind });
  c.add("모듈: v3 봉투는 출처 결박(V3_ROW_BOUND) · 원 행 신원 일치 시에만 authorized",
    describeExtractionCorrectionHistory([{ id: 5, receiptNo: r, disclosureId: 987654, previousExtracted: {}, correctedExtracted: v3, reason: "x", createdAt: new Date() }],
      { expectedSource: "backfill", expectedReceiptNo: r, expectedDisclosureId: 987654, scopeComplete: true })[0]?.attributionBinding === "V3_ROW_BOUND"
      && (() => {
        const d = resolveCorrectionRestoreTarget({ id: 5, receiptNo: r, disclosureId: 987654, correctedExtracted: v3 },
          { expectedSource: "backfill", expectedReceiptNo: r, expectedDisclosureId: 987654, scopeComplete: true, scopeRows: [{ id: 5, receiptNo: r, disclosureId: 987654, correctedExtracted: v3 }] });
        return d.kind === "direct" && d.authorized === true && isCorrectionRestoreAuthorized(d);
      })(), {});
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r10b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    csrfTokenGlobal = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfTokenGlobal !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    const fns = [r10b01, r10b02, r10b03, r10b04, r10b05, r10b06, r10b07, r10b08, r10b09, r10b10, r10b11, r10b12, r10b13, r10b14, r10b15, ht23, ht24, ht25];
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
    writeFileSync(`${OUT_DIR}/r10b-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}
await main().then(() => {
  process.exit(cases.length === 18 && cases.every((c) => c.pass) ? 0 : 1);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r10b-verify.json`, JSON.stringify({ summary: { phase: PHASE, error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
