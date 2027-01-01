// D-03 P2-R12-A — PRODUCT-FINANCIAL 실제 HTTP+PG 실측 (격리 PG 18.7 55468).
//   · ZK-H01~H04: EXT-R11-01/07 실현 가능한 최소 합계·파생 비율 의미 정합 HTTP 실측.
//   · HB-X01~X12: EXT-R11-02 신규 정정 이력 행 id 재결박 fail-closed(전체 원복) HTTP 실측.
//     격리 PG 시험용 트리거 픽스처(r12a_fault_gate·r12a_fault_* 트리거)로 0행·예외·다른 id·미결박·재읽기 실패를 주입한다.
// env: DATABASE_URL · R2B_TREE · R2B_OUT_DIR · R2B_HTTP_LOG · R2B_TAG
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const TAG = process.env.R2B_TAG || "r12a";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;
const snap = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);
const { decodeCorrectionHistoryRecord } = snap;

const TOKEN = "r12a-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 R12A 검증 법인";
const STOCK = "654326";
const REPORT_DATE = "2099-12-31";
const REASON = "R12-A 검증용 정정 사유 — 원문 대조 확인";
const REASON2 = "R12-A 검증용 두 번째 정정 사유 — 원문 대조 확인";
const REASON_ACK = "R12-A 검증용 확인 사유 — 범위 확인 후 저장";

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
const nextReceipt = () => `20991231${String(9_200_000 + ++receiptSeq).padStart(7, "0")}`;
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
  const n = await q("SELECT id, extracted::text AS t, extracted_updated_at::text AS u FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
  const b = await q("SELECT id, extracted::text AS t, extracted_updated_at::text AS u FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo]);
  return {
    normal: n.rows[0] ? { id: n.rows[0].id, extracted: JSON.parse(n.rows[0].t), updatedAt: n.rows[0].u } : null,
    backfill: b.rows[0] ? { id: b.rows[0].id, extracted: JSON.parse(b.rows[0].t), updatedAt: b.rows[0].u } : null,
  };
}
async function historyRows(receiptNo) {
  const r = await q(
    `SELECT id, disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at::text AS created_at
       FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY id ASC`, [receiptNo]);
  return r.rows;
}
async function stateDigest(receiptNo) {
  const ex = await dbExtracted(receiptNo);
  const hist = await historyRows(receiptNo);
  return sha({ normal: ex.normal, backfill: ex.backfill, history: hist });
}

/* ── 격리 PG 시험 픽스처(제품 DDL 아님): fault gate + 트리거 ── */
async function installFaultFixtures() {
  await q(`CREATE TABLE IF NOT EXISTS r12a_fault_gate (receipt_no text NOT NULL, fault text NOT NULL, PRIMARY KEY (receipt_no, fault))`);
  await q(`CREATE OR REPLACE FUNCTION r12a_fault_active(p_receipt text, p_fault text) RETURNS boolean LANGUAGE sql STABLE AS $$
    SELECT EXISTS (SELECT 1 FROM r12a_fault_gate g WHERE g.receipt_no = p_receipt AND g.fault = p_fault) $$`);
  await q(`CREATE OR REPLACE FUNCTION r12a_trg_insert_zero() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN IF r12a_fault_active(NEW.receipt_no, 'insert_zero') THEN RETURN NULL; END IF; RETURN NEW; END $$`);
  await q(`CREATE OR REPLACE FUNCTION r12a_trg_update_fault() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF r12a_fault_active(NEW.receipt_no, 'update_zero') THEN RETURN NULL; END IF;
      IF r12a_fault_active(NEW.receipt_no, 'update_raise') THEN RAISE EXCEPTION 'R12A_FAULT_UPDATE_RAISED'; END IF;
      IF r12a_fault_active(NEW.receipt_no, 'update_wrong_id') THEN NEW.id := NEW.id + 1000000; RETURN NEW; END IF;
      IF r12a_fault_active(NEW.receipt_no, 'update_unbind') THEN NEW.corrected_extracted := NEW.corrected_extracted - 'originCorrectionId'; RETURN NEW; END IF;
      RETURN NEW;
    END $$`);
  await q(`CREATE OR REPLACE FUNCTION r12a_trg_after_update_delete() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF r12a_fault_active(NEW.receipt_no, 'reread_gone') THEN
        DELETE FROM dart_disclosure_extraction_corrections WHERE id = NEW.id;
      END IF;
      RETURN NULL;
    END $$`);
  await q(`DROP TRIGGER IF EXISTS r12a_trg_insert_zero ON dart_disclosure_extraction_corrections`);
  await q(`DROP TRIGGER IF EXISTS r12a_trg_update_fault ON dart_disclosure_extraction_corrections`);
  await q(`DROP TRIGGER IF EXISTS r12a_trg_after_update_delete ON dart_disclosure_extraction_corrections`);
  await q(`CREATE TRIGGER r12a_trg_insert_zero BEFORE INSERT ON dart_disclosure_extraction_corrections FOR EACH ROW EXECUTE FUNCTION r12a_trg_insert_zero()`);
  await q(`CREATE TRIGGER r12a_trg_update_fault BEFORE UPDATE ON dart_disclosure_extraction_corrections FOR EACH ROW EXECUTE FUNCTION r12a_trg_update_fault()`);
  await q(`CREATE TRIGGER r12a_trg_after_update_delete AFTER UPDATE ON dart_disclosure_extraction_corrections FOR EACH ROW EXECUTE FUNCTION r12a_trg_after_update_delete()`);
}
async function setFault(receiptNo, fault) {
  await q(`INSERT INTO r12a_fault_gate (receipt_no, fault) VALUES ($1, $2) ON CONFLICT DO NOTHING`, [receiptNo, fault]);
}
async function clearFault(receiptNo) {
  await q(`DELETE FROM r12a_fault_gate WHERE receipt_no = $1`, [receiptNo]);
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
const fmt = (v) => `${Number(v).toLocaleString("en-US")}원`;

/* ══════════ A. EXT-R11-01/07 — 실현 가능한 최소 합계·파생 비율 의미 정합 ══════════ */

const r12ConflictRows = () => ([
  { name: "충돌 그룹", allocationRowKey: "ROW-R12H1", ownership: "GROUP_TOTAL", ownershipRef: "G-R12H", investmentAmount: 70 * EOK },
  { name: "충돌 그룹", allocationRowKey: "ROW-R12H2", ownership: "GROUP_TOTAL", ownershipRef: "G-R12H", investmentAmount: 90 * EOK },
  { name: "미확인", allocationRowKey: "ROW-R12HU", ownership: "GROUP_TOTAL", investmentAmount: 90 * EOK },
]);

async function zkH01() {
  const c = newCase("ZK-H01", "R12-A EXT-R11-01 — R11-11H(조달 200억): 사람이 읽는 경고·기계 필드·하류 오류 문구가 모두 실현 가능한 최소 합계 90억을 쓴다");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R12H01 최초"));
  const res = await reportCorrect(id, (d) => { d.recipientDetails = r12ConflictRows(); return d; });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · CONFLICT · conservativeLowerBound 70억 · possibleTotalMin 90억 · possibleTotalMax 180억 · EXACT",
    res.res.status === 400 && Boolean(w) && w.ownershipEvidenceStatus === "CONFLICT"
      && w.conservativeLowerBound === 70 * EOK && w.possibleTotalMin === 90 * EOK && w.possibleTotalMax === 180 * EOK
      && w.feasibleMinStatus === "EXACT",
    { status: res.res.status, code: res.res.json?.code, w });
  const detail = String(w?.detail ?? "");
  c.add("detail: 보수적 하한 70억(하한 라벨) · 실현 가능한 최소 합계 90억 · 가능한 최대 합계 180억을 구분 표기",
    detail.includes(`보수적 하한 ${fmt(70 * EOK)}`) && detail.includes(`실현 가능한 최소 합계 ${fmt(90 * EOK)}`)
      && detail.includes(`가능한 최대 합계 ${fmt(180 * EOK)}`),
    { detail });
  c.add("detail 에 '합산 투자금액 70억' 또는 '최소 70억 ~ 최대' 같은 실현 불가 최소 표기 없음",
    !detail.includes(`합산 투자금액 ${fmt(70 * EOK)}`) && !detail.includes(`최소 ${fmt(70 * EOK)} ~ 최대`),
    { detail });
  c.add("비율 의미: derivedRatioPercent 35 + 하한 추정치 표지 · feasibleMinRatioPercent 45(EXACT) · possibleMaxRatioPercent 90",
    w?.derivedRatioPercent === 35 && w?.derivedRatioPercentKind === "CONSERVATIVE_LOWER_BOUND_ESTIMATE"
      && w?.feasibleMinRatioPercent === 45 && w?.feasibleMinRatioKind === "EXACT_FEASIBLE_MIN"
      && w?.possibleMaxRatioPercent === 90,
    { dr: w?.derivedRatioPercent, drk: w?.derivedRatioPercentKind, fr: w?.feasibleMinRatioPercent, frk: w?.feasibleMinRatioKind, mr: w?.possibleMaxRatioPercent });
  c.add("detail 비율 표기: '보수적 하한 비율 35.0%(하한 추정치) · 실현 가능한 최소 비율 45.0% · 가능한 최대 비율 90.0%'",
    detail.includes("보수적 하한 비율 35.0%(하한 추정치)") && detail.includes("실현 가능한 최소 비율 45.0%")
      && detail.includes("가능한 최대 비율 90.0%"),
    { detail });
  const errorText = String(res.res.json?.error ?? "");
  c.add("하류 오류 문구(400 error)도 같은 실현 가능한 최소 합계 90억·실현 가능한 최소 비율 45%를 포함",
    errorText.includes(`실현 가능한 최소 합계 ${fmt(90 * EOK)}`) && errorText.includes("실현 가능한 최소 비율 45.0%")
      && !errorText.includes(`합산 투자금액 ${fmt(70 * EOK)}`),
    { error: errorText.slice(0, 1600) });
  return c.finish();
}

async function zkH02() {
  const c = newCase("ZK-H02", "R12-A EXT-R11-07 — 조달금액 80억 반례: 보수 하한 70억·실현 최소 90억이면 모든 선택 조합이 초과 → DEFINITE_EXCESS");
  const r = nextReceipt();
  const { id } = await seedPair(r, { ...baseShape("R12H02 최초"), fundingAmount: 80 * EOK });
  const res = await reportCorrect(id, (d) => { d.fundingAmount = 80 * EOK; d.recipientDetails = r12ConflictRows(); return d; });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · possibleTotalMin 90억 > 조달 80억 · fundingComparison DEFINITE_EXCESS(교정 전 POSSIBLE_EXCESS)",
    res.res.status === 400 && Boolean(w) && w.possibleTotalMin === 90 * EOK && w.conservativeLowerBound === 70 * EOK
      && w.fundingComparison === "DEFINITE_EXCESS",
    { status: res.res.status, fc: w?.fundingComparison, min: w?.possibleTotalMin, clb: w?.conservativeLowerBound, w });
  const detail = String(w?.detail ?? "");
  c.add("detail: 조달 80억 대비 DEFINITE_EXCESS · 실현 가능한 최소 합계 90억 표기",
    detail.includes(`조달금액 ${fmt(80 * EOK)} 대비 DEFINITE_EXCESS`) && detail.includes(`실현 가능한 최소 합계 ${fmt(90 * EOK)}`),
    { detail });
  return c.finish();
}

async function zkH03() {
  const c = newCase("ZK-H03", "R12-A EXT-R11-01/07 — 명시 확인 저장 표지의 경고도 같은 실현 최소·비율 의미를 보존한다");
  const r = nextReceipt();
  const { id } = await seedPair(r, { ...baseShape("R12H03 최초"), fundingAmount: 80 * EOK });
  const res = await reportCorrect(id, (d) => { d.fundingAmount = 80 * EOK; d.recipientDetails = r12ConflictRows(); return d; },
    REASON_ACK, { acknowledgeFinancialConflict: true });
  const stored = await dbExtracted(r);
  const marker = stored.normal?.extracted?.financialConsistency;
  const w = Array.isArray(marker?.warnings) ? marker.warnings.find((x) => x.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP") : null;
  c.add("200 저장 · 저장 표지 경고: possibleTotalMin 90억 · possibleTotalMax 180억 · DEFINITE_EXCESS · 하한 70억",
    res.res.status === 200 && Boolean(w) && w.possibleTotalMin === 90 * EOK && w.possibleTotalMax === 180 * EOK
      && w.conservativeLowerBound === 70 * EOK && w.fundingComparison === "DEFINITE_EXCESS",
    { status: res.res.status, err: String(res.res.json?.error ?? "").slice(0, 300), w });
  const detail = String(w?.detail ?? "");
  c.add("저장 표지 detail: 실현 가능한 최소 합계 90억 · 조달 80억 기준 실현 가능한 최소 비율 112.5% · 하한 비율 추정치 87.5%",
    detail.includes(`실현 가능한 최소 합계 ${fmt(90 * EOK)}`) && detail.includes("실현 가능한 최소 비율 112.5%")
      && detail.includes("보수적 하한 비율 87.5%(하한 추정치)"),
    { detail });
  c.add("저장 표지 필드: derivedRatioPercent 87.5(하한 추정치 표지) · feasibleMinRatioPercent 112.5 · possibleMaxRatioPercent 225",
    w?.derivedRatioPercent === 87.5 && w?.derivedRatioPercentKind === "CONSERVATIVE_LOWER_BOUND_ESTIMATE"
      && w?.feasibleMinRatioPercent === 112.5 && w?.feasibleMinRatioKind === "EXACT_FEASIBLE_MIN"
      && w?.possibleMaxRatioPercent === 225,
    { dr: w?.derivedRatioPercent, drk: w?.derivedRatioPercentKind, fr: w?.feasibleMinRatioPercent, frk: w?.feasibleMinRatioKind, mr: w?.possibleMaxRatioPercent });
  return c.finish();
}

async function zkH04() {
  const c = newCase("ZK-H04", "R12-A EXT-R11-01/07 — 선택 조합 1,025(>1,024): 실현 가능한 최소 합계 미확정 표기 · feasibleMinRatioPercent null · 비율 의미 보존");
  const r = nextReceipt();
  const { id } = await seedPair(r, { ...baseShape("R12H04 최초"), fundingAmount: 2000 * EOK });
  const rows = [];
  for (let i = 1; i <= 1025; i += 1) {
    rows.push({ name: "대형 충돌 그룹", allocationRowKey: `ROW-R12Z${i}`, ownership: "GROUP_TOTAL", ownershipRef: "G-R12Z", investmentAmount: i * EOK });
  }
  const res = await reportCorrect(id, (d) => { d.fundingAmount = 2000 * EOK; d.recipientDetails = rows; return d; });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · feasibleMinStatus CONSERVATIVE_ONLY · conservativeLowerBound=possibleTotalMin 1억 · possibleTotalMax 1,025억",
    res.res.status === 400 && Boolean(w) && w.feasibleMinStatus === "CONSERVATIVE_ONLY"
      && w.conservativeLowerBound === 1 * EOK && w.possibleTotalMin === 1 * EOK && w.possibleTotalMax === 1025 * EOK,
    { status: res.res.status, code: res.res.json?.code, fm: w?.feasibleMinStatus, clb: w?.conservativeLowerBound, min: w?.possibleTotalMin, max: w?.possibleTotalMax });
  const detail = String(w?.detail ?? "");
  c.add("detail: '실현 가능한 최소 합계 미확정(보수적 하한값만 제공)' · '실현 가능한 최소 비율 미확정'",
    detail.includes("실현 가능한 최소 합계 미확정(보수적 하한값만 제공)") && detail.includes("실현 가능한 최소 비율 미확정"),
    { detail });
  c.add("필드: feasibleMinRatioPercent null · feasibleMinRatioKind UNCONFIRMED_CONSERVATIVE_ONLY · derivedRatioPercentKind 하한 추정치",
    w?.feasibleMinRatioPercent === null && w?.feasibleMinRatioKind === "UNCONFIRMED_CONSERVATIVE_ONLY"
      && w?.derivedRatioPercentKind === "CONSERVATIVE_LOWER_BOUND_ESTIMATE",
    { fr: w?.feasibleMinRatioPercent, frk: w?.feasibleMinRatioKind, drk: w?.derivedRatioPercentKind });
  return c.finish();
}

/* ══════════ B. EXT-R11-02 — 신규 정정 이력 행 id 재결박 fail-closed ══════════ */

function expectRollback(c, label, res, before, after, check) {
  c.add(`${label}: 500(성공 반환 금지) · 공시·사본·이력 전체 원복`,
    res.status === 500 && before === after,
    { status: res.status, body: String(res.text ?? "").slice(0, 300), same: before === after, before, after });
}

async function hbNormalEdit() {
  const c = newCase("HB-X06", "R12-A EXT-R11-02 정상 EDIT — 새 이력 행 id 가 v3 씰에 결박되고 200 반환");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("HBX06 최초"));
  const e = await reportCorrect(id, (d) => ({ ...d, legacyNote: "HBX06 정정" }), REASON);
  const hist = await historyRows(r);
  const row = hist[hist.length - 1];
  const dec = row ? decodeCorrectionHistoryRecord({ correctedExtracted: row.corrected_extracted, id: row.id }) : null;
  c.add("200 · 봉투 v3 direct · originCorrectionId = 이력 행 id · originDisclosureId = 공시 id",
    e.res.status === 200 && dec?.kind === "direct" && dec.envelopeVersion === 3 && dec.originCorrectionId === row.id
      && dec.originReceiptNo === r && dec.originDisclosureId === id,
    { status: e.res.status, kind: dec?.kind, ver: dec?.envelopeVersion, oc: dec?.originCorrectionId, rowId: row?.id, err: String(e.res.json?.error ?? "").slice(0, 200) });
  return c.finish();
}

async function hbNormalRestore() {
  const c = newCase("HB-X07", "R12-A EXT-R11-02 정상 RESTORE — 새 이력 행 id 와 참조 id 유지 결박 200");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("HBX07 최초"));
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "HBX07 첫 정정" }), REASON);
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "HBX07 둘째 정정" }), REASON2);
  const hist1 = await historyRows(r);
  const target = hist1[0].id;
  const restored = await reportRestore(id, target);
  const hist2 = await historyRows(r);
  const newest = hist2[hist2.length - 1];
  const dec = newest ? decodeCorrectionHistoryRecord({ correctedExtracted: newest.corrected_extracted, id: newest.id }) : null;
  c.add("200 · 새 봉투 v3 RESTORE · originCorrectionId = 새 행 id · restoreOfCorrectionId = 참조 id",
    restored.status === 200 && dec?.kind === "direct" && dec.operation === "RESTORE"
      && dec.originCorrectionId === newest.id && dec.restoreOfCorrectionId === target,
    { status: restored.status, kind: dec?.kind, op: dec?.operation, oc: dec?.originCorrectionId, newId: newest?.id, ref: dec?.restoreOfCorrectionId, target, err: String(restored.json?.error ?? "").slice(0, 200) });
  return c.finish();
}

async function hbNormalPowerMap() {
  const c = newCase("HB-X08", "R12-A EXT-R11-02 정상 power-map backfill — 새 이력 행 id 결박 200");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("HBX08 최초"), baseShape("HBX08 backfill 최초"));
  const src = await getPm(r, "backfill");
  const before = clone(src.json.extracted);
  const after = { ...before, legacyNote: "HBX08 backfill 정정" };
  const pm = await postPm(r, "backfill", { previousExtracted: before, previousVersion: clone(before), extracted: after, reason: REASON }, csrfTokenGlobal);
  const hist = await historyRows(r);
  const row = hist[hist.length - 1];
  const dec = row ? decodeCorrectionHistoryRecord({ correctedExtracted: row.corrected_extracted, id: row.id }) : null;
  c.add("200 · 봉투 v3 direct · originCorrectionId = 이력 행 id · originDisclosureId = 정본 공시 id",
    pm.status === 200 && dec?.kind === "direct" && dec.envelopeVersion === 3 && dec.originCorrectionId === row.id
      && dec.originReceiptNo === r && dec.originDisclosureId === id && dec.source === "backfill",
    { status: pm.status, kind: dec?.kind, oc: dec?.originCorrectionId, rowId: row?.id, od: dec?.originDisclosureId, expD: id, err: String(pm.json?.error ?? "").slice(0, 200) });
  return c.finish();
}

async function hbFaultEdit(fault) {
  const idMap = {
    insert_zero: "HB-X01", update_zero: "HB-X02", update_raise: "HB-X03", update_wrong_id: "HB-X04",
    update_unbind: "HB-X05", reread_gone: "HB-X05B",
  };
  const titles = {
    insert_zero: "EDIT INSERT 결과 0행(트리거 RETURN NULL)",
    update_zero: "EDIT 재결박 UPDATE 결과 0행(트리거 RETURN NULL)",
    update_raise: "EDIT 재결박 UPDATE SQL 예외",
    update_wrong_id: "EDIT 재결박 UPDATE 가 다른 행 id 반환",
    update_unbind: "EDIT 재결박 UPDATE 가 행 id 결박을 잃은 봉투 저장",
    reread_gone: "EDIT 재결박 뒤 재읽기 행 소실",
  };
  const c = newCase(idMap[fault], `R12-A EXT-R11-02 — ${titles[fault]} → fail-closed 전체 원복`);
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape(`${idMap[fault]} 최초`));
  const before = await stateDigest(r);
  await setFault(r, fault);
  let res;
  try {
    res = await reportCorrect(id, (d) => ({ ...d, legacyNote: `${idMap[fault]} 정정 시도` }), REASON);
  } finally {
    await clearFault(r);
  }
  const after = await stateDigest(r);
  const hist = await historyRows(r);
  expectRollback(c, titles[fault], res.res, before, after);
  c.add("시도 뒤 이력 0행 · 공시 legacyNote 최초값 유지", hist.length === 0 && (await dbExtracted(r)).normal?.extracted?.legacyNote === `${idMap[fault]} 최초`,
    { history: hist.length, note: (await dbExtracted(r)).normal?.extracted?.legacyNote });
  return c.finish();
}

async function hbFaultRestore(fault, caseId) {
  const c = newCase(caseId, `R12-A EXT-R11-02 — RESTORE ${fault === "update_zero" ? "재결박 UPDATE 0행" : "INSERT 결과 0행"} → fail-closed 전체 원복`);
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape(`${caseId} 최초`));
  await reportCorrect(id, (d) => ({ ...d, legacyNote: `${caseId} 첫 정정` }), REASON);
  await reportCorrect(id, (d) => ({ ...d, legacyNote: `${caseId} 둘째 정정` }), REASON2);
  const histBefore = await historyRows(r);
  const target = histBefore[0].id;
  const before = await stateDigest(r);
  await setFault(r, fault);
  let res;
  try {
    res = await reportRestore(id, target);
  } finally {
    await clearFault(r);
  }
  const after = await stateDigest(r);
  const histAfter = await historyRows(r);
  expectRollback(c, `RESTORE ${fault}`, res, before, after);
  c.add("기존 이력 2행·공시 둘째 정정 상태 유지 · 새 이력 0행", histAfter.length === 2 && (await dbExtracted(r)).normal?.extracted?.legacyNote === `${caseId} 둘째 정정`,
    { history: histAfter.length, note: (await dbExtracted(r)).normal?.extracted?.legacyNote });
  return c.finish();
}

async function hbFaultPowerMap(fault, caseId, sourceType = "backfill") {
  const c = newCase(caseId, `R12-A EXT-R11-02 — power-map(${sourceType}) ${fault === "update_zero" ? "재결박 UPDATE 0행" : "INSERT 결과 0행"} → fail-closed 전체 원복`);
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape(`${caseId} 최초`), baseShape(`${caseId} backfill 최초`));
  const before = await stateDigest(r);
  const src = await getPm(r, sourceType);
  const beforeV = clone(src.json.extracted);
  const afterV = { ...beforeV, legacyNote: `${caseId} 정정 시도` };
  await setFault(r, fault);
  let res;
  try {
    res = await postPm(r, sourceType, { previousExtracted: beforeV, previousVersion: clone(beforeV), extracted: afterV, reason: REASON }, csrfTokenGlobal);
  } finally {
    await clearFault(r);
  }
  const after = await stateDigest(r);
  const hist = await historyRows(r);
  expectRollback(c, `power-map ${sourceType} ${fault}`, res, before, after);
  c.add("시도 뒤 이력 0행 · 정본·사본 최초값 유지",
    hist.length === 0 && (await dbExtracted(r)).normal?.extracted?.legacyNote === `${caseId} 최초`
      && (await dbExtracted(r)).backfill?.extracted?.legacyNote === `${caseId} backfill 최초`,
    { history: hist.length, normal: (await dbExtracted(r)).normal?.extracted?.legacyNote, backfill: (await dbExtracted(r)).backfill?.extracted?.legacyNote });
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r12a-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  await installFaultFixtures();
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    csrfTokenGlobal = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfTokenGlobal !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    const fns = [
      zkH01, zkH02, zkH03, zkH04,
      hbNormalEdit, hbNormalRestore, hbNormalPowerMap,
      () => hbFaultEdit("insert_zero"), () => hbFaultEdit("update_zero"), () => hbFaultEdit("update_raise"),
      () => hbFaultEdit("update_wrong_id"), () => hbFaultEdit("update_unbind"), () => hbFaultEdit("reread_gone"),
      () => hbFaultRestore("update_zero", "HB-X09"), () => hbFaultRestore("insert_zero", "HB-X10"),
      () => hbFaultPowerMap("update_zero", "HB-X11"), () => hbFaultPowerMap("insert_zero", "HB-X12"),
    ];
    for (const fn of fns) {
      try { await fn(); } catch (error) {
        let c = cases[cases.length - 1];
        if (!c || c.caseId !== (fn.name || "").toUpperCase()) c = newCase((fn.name || "case").toUpperCase(), "case execution");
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
    writeFileSync(`${OUT_DIR}/r12a-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}
await main().then(() => {
  process.exit(cases.length === 17 && cases.every((c) => c.pass) ? 0 : 1);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r12a-verify.json`, JSON.stringify({ summary: { phase: "post", error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch { /* ignore */ }
  console.error(error);
  process.exit(2);
});
