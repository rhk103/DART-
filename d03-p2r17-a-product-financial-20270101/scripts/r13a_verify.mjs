// D-03 P2-R13-A — 물리 출처 대조 · 실현 가능한 최소 합계 반례실측 (격리 PG 18.7 55479).
//   · PB-X01~X08 (EXT-R12-03): 이력 행 물리 receipt_no·disclosure_id 변조/누락 → 500 전체 원복, 정상 3자 일치.
//   · FIN-H01~H05 (EXT-R12-07): 같은 금액 중복 귀속 반례(근거가 다른 단위를 지명) HTTP 실측 + 기존 70/90/180 계약.
//     격리 PG 시험용 트리거 픽스처(r13a_fault_gate·r13a_* 트리거)로 물리 출처 변조를 주입한다(제품 DDL 아님).
// env: DATABASE_URL · R2B_TREE · R2B_OUT_DIR · R2B_HTTP_LOG · R2B_TAG
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const TAG = process.env.R2B_TAG || "r13a";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;
const snap = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);
const { decodeCorrectionHistoryRecord } = snap;

const TOKEN = "r13a-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 R13A 검증 법인";
const STOCK = "654327";
const REPORT_DATE = "2099-12-31";
const REASON = "R13-A 검증용 정정 사유 — 원문 대조 확인";
const REASON2 = "R13-A 검증용 두 번째 정정 사유 — 원문 대조 확인";
const REASON_ACK = "R13-A 검증용 확인 사유 — 범위 확인 후 저장";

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
let decoyDisclosureId = null;

function newCase(caseId, title) {
  const c = { caseId, title, checks: [], pass: false };
  cases.push(c);
  c.add = (name, pass, detail) => c.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });
  c.finish = () => { c.pass = c.checks.length > 0 && c.checks.every((x) => x.pass); return c; };
  return c;
}
let receiptSeq = 0;
const nextReceipt = () => `20991231${String(9_300_000 + ++receiptSeq).padStart(7, "0")}`;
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
       FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 OR receipt_no LIKE $1 || '-%' ORDER BY id ASC`, [receiptNo]);
  return r.rows;
}
async function allHistoryForReceiptId(receiptId) {
  const r = await q(`SELECT id, disclosure_id, receipt_no FROM dart_disclosure_extraction_corrections WHERE disclosure_id = $1 ORDER BY id ASC`, [receiptId]);
  return r.rows;
}
async function stateDigest(receiptNo) {
  const ex = await dbExtracted(receiptNo);
  const hist = await historyRows(receiptNo);
  return sha({ normal: ex.normal, backfill: ex.backfill, history: hist });
}

/* ── 격리 PG 시험 픽스처(제품 DDL 아님): fault gate + 트리거 ── */
async function installFaultFixtures() {
  await q(`DROP TABLE IF EXISTS r13a_fault_gate`);
  await q(`CREATE TABLE r13a_fault_gate (receipt_no text NOT NULL, fault text NOT NULL, alt_value text, PRIMARY KEY (receipt_no, fault))`);
  await q(`CREATE OR REPLACE FUNCTION r13a_fault_active(p_receipt text, p_fault text) RETURNS boolean LANGUAGE sql STABLE AS $$
    SELECT EXISTS (SELECT 1 FROM r13a_fault_gate g WHERE g.receipt_no = p_receipt AND g.fault = p_fault) $$`);
  await q(`CREATE OR REPLACE FUNCTION r13a_fault_alt(p_receipt text, p_fault text) RETURNS text LANGUAGE sql STABLE AS $$
    SELECT alt_value FROM r13a_fault_gate g WHERE g.receipt_no = p_receipt AND g.fault = p_fault LIMIT 1 $$`);
  await q(`CREATE OR REPLACE FUNCTION r13a_trg_insert() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF r13a_fault_active(NEW.receipt_no, 'insert_wrong_receipt') THEN
        NEW.receipt_no := NEW.receipt_no || '-T';
      END IF;
      IF r13a_fault_active(NEW.receipt_no, 'insert_wrong_disclosure') THEN
        NEW.disclosure_id := r13a_fault_alt(NEW.receipt_no, 'insert_wrong_disclosure')::int;
      END IF;
      RETURN NEW;
    END $$`);
  await q(`CREATE OR REPLACE FUNCTION r13a_trg_update() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF r13a_fault_active(NEW.receipt_no, 'update_wrong_receipt') THEN
        NEW.receipt_no := NEW.receipt_no || '-T';
      END IF;
      IF r13a_fault_active(NEW.receipt_no, 'update_wrong_disclosure') THEN
        NEW.disclosure_id := r13a_fault_alt(NEW.receipt_no, 'update_wrong_disclosure')::int;
      END IF;
      RETURN NEW;
    END $$`);
  await q(`CREATE OR REPLACE FUNCTION r13a_trg_after_update() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE v_alt text;
    BEGIN
      IF r13a_fault_active(NEW.receipt_no, 'reread_wrong_receipt') THEN
        DELETE FROM r13a_fault_gate WHERE receipt_no = NEW.receipt_no AND fault = 'reread_wrong_receipt';
        UPDATE dart_disclosure_extraction_corrections SET receipt_no = receipt_no || '-R' WHERE id = NEW.id;
      END IF;
      IF r13a_fault_active(NEW.receipt_no, 'reread_wrong_disclosure') THEN
        v_alt := r13a_fault_alt(NEW.receipt_no, 'reread_wrong_disclosure');
        DELETE FROM r13a_fault_gate WHERE receipt_no = NEW.receipt_no AND fault = 'reread_wrong_disclosure';
        UPDATE dart_disclosure_extraction_corrections SET disclosure_id = v_alt::int WHERE id = NEW.id;
      END IF;
      RETURN NULL;
    END $$`);
  await q(`DROP TRIGGER IF EXISTS r13a_trg_insert ON dart_disclosure_extraction_corrections`);
  await q(`DROP TRIGGER IF EXISTS r13a_trg_update ON dart_disclosure_extraction_corrections`);
  await q(`DROP TRIGGER IF EXISTS r13a_trg_after_update ON dart_disclosure_extraction_corrections`);
  await q(`CREATE TRIGGER r13a_trg_insert BEFORE INSERT ON dart_disclosure_extraction_corrections FOR EACH ROW EXECUTE FUNCTION r13a_trg_insert()`);
  await q(`CREATE TRIGGER r13a_trg_update BEFORE UPDATE ON dart_disclosure_extraction_corrections FOR EACH ROW EXECUTE FUNCTION r13a_trg_update()`);
  await q(`CREATE TRIGGER r13a_trg_after_update AFTER UPDATE ON dart_disclosure_extraction_corrections FOR EACH ROW EXECUTE FUNCTION r13a_trg_after_update()`);
}
async function setFault(receiptNo, fault, altValue = null) {
  await q(`INSERT INTO r13a_fault_gate (receipt_no, fault, alt_value) VALUES ($1, $2, $3) ON CONFLICT (receipt_no, fault) DO UPDATE SET alt_value = EXCLUDED.alt_value`, [receiptNo, fault, altValue]);
}
async function clearFault(receiptNo) {
  await q(`DELETE FROM r13a_fault_gate WHERE receipt_no = $1`, [receiptNo]);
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

function expectRollback(c, label, res, before, after, options = {}) {
  c.add(`${label}: 500(성공 반환 금지) · 공시·사본·이력 전체 원복(전후 상태 지문 동일)`,
    res.status === 500 && before === after,
    { status: res.status, body: String(res.text ?? "").slice(0, 400), same: before === after, before, after, ...options });
}

/* ══════════ A. EXT-R12-03 — 물리 출처(receipt_no·disclosure_id) 대조 (PB-X01~X08) ══════════ */

async function pbFaultEdit(fault, caseId, title) {
  const c = newCase(caseId, `R13-A EXT-R12-03 — ${title} → fail-closed 전체 원복`);
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape(`${caseId} 최초`));
  const before = await stateDigest(r);
  await setFault(r, fault, fault.endsWith("disclosure") ? String(decoyDisclosureId) : null);
  let res;
  try {
    res = await reportCorrect(id, (d) => ({ ...d, legacyNote: `${caseId} 정정 시도` }), REASON);
  } finally {
    await clearFault(r);
  }
  const after = await stateDigest(r);
  const hist = await historyRows(r);
  const stray = await q(`SELECT count(*)::int AS n FROM dart_disclosure_extraction_corrections WHERE receipt_no LIKE $1 || '-%'`, [r]);
  expectRollback(c, title, res.res, before, after, { receipt: r });
  c.add("시도 뒤 이력 0행 · 공시 legacyNote 최초값 유지 · 변조 접수번호 이력 잔존 0",
    hist.length === 0 && stray.rows[0].n === 0 && (await dbExtracted(r)).normal?.extracted?.legacyNote === `${caseId} 최초`,
    { history: hist.length, stray: stray.rows[0].n, note: (await dbExtracted(r)).normal?.extracted?.legacyNote });
  return c.finish();
}

async function pbX06RestoreInsertReceiptTamper() {
  const c = newCase("PB-X06", "R13-A EXT-R12-03 — RESTORE INSERT 물리 receipt_no 변조 → fail-closed 전체 원복");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("PBX06 최초"));
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "PBX06 첫 정정" }), REASON);
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "PBX06 둘째 정정" }), REASON2);
  const histBefore = await historyRows(r);
  const target = histBefore[0].id;
  const before = await stateDigest(r);
  await setFault(r, "insert_wrong_receipt");
  let res;
  try {
    res = await reportRestore(id, target);
  } finally {
    await clearFault(r);
  }
  const after = await stateDigest(r);
  const histAfter = await historyRows(r);
  expectRollback(c, "RESTORE INSERT receipt_no 변조", res, before, after);
  c.add("기존 이력 2행·공시 둘째 정정 상태 유지 · 새 이력 0행",
    histAfter.length === 2 && (await dbExtracted(r)).normal?.extracted?.legacyNote === "PBX06 둘째 정정",
    { history: histAfter.length, note: (await dbExtracted(r)).normal?.extracted?.legacyNote });
  return c.finish();
}

async function pbX07PowerMapInsertDisclosureTamper() {
  const c = newCase("PB-X07", "R13-A EXT-R12-03 — power-map(backfill) INSERT 물리 disclosure_id 변조 → fail-closed 전체 원복");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("PBX07 최초"), baseShape("PBX07 backfill 최초"));
  const before = await stateDigest(r);
  const src = await getPm(r, "backfill");
  const beforeV = clone(src.json.extracted);
  const afterV = { ...beforeV, legacyNote: "PBX07 backfill 정정 시도" };
  await setFault(r, "insert_wrong_disclosure", String(decoyDisclosureId));
  let res;
  try {
    res = await postPm(r, "backfill", { previousExtracted: beforeV, previousVersion: clone(beforeV), extracted: afterV, reason: REASON }, csrfTokenGlobal);
  } finally {
    await clearFault(r);
  }
  const after = await stateDigest(r);
  const hist = await historyRows(r);
  expectRollback(c, "power-map backfill INSERT disclosure_id 변조", res, before, after);
  c.add("시도 뒤 이력 0행 · 정본·사본 최초값 유지",
    hist.length === 0 && (await dbExtracted(r)).normal?.extracted?.legacyNote === "PBX07 최초"
      && (await dbExtracted(r)).backfill?.extracted?.legacyNote === "PBX07 backfill 최초",
    { history: hist.length, normal: (await dbExtracted(r)).normal?.extracted?.legacyNote, backfill: (await dbExtracted(r)).backfill?.extracted?.legacyNote });
  return c.finish();
}

async function pbX08NormalThreeWayMatch() {
  const c = newCase("PB-X08", "R13-A EXT-R12-03 정상 EDIT — 서버 원천 = 실제 DB 이력 행 출처 컬럼 = 봉투 내부 출처 3자 일치");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("PBX08 최초"));
  const e = await reportCorrect(id, (d) => ({ ...d, legacyNote: "PBX08 정정" }), REASON);
  const hist = await historyRows(r);
  const row = hist[hist.length - 1];
  const dec = row ? decodeCorrectionHistoryRecord({ correctedExtracted: row.corrected_extracted, id: row.id }) : null;
  c.add("200 · 실제 DB 행 receipt_no = 공시 receipt_no · disclosure_id = 공시 id",
    e.res.status === 200 && row?.receipt_no === r && row?.disclosure_id === id,
    { status: e.res.status, rowReceipt: row?.receipt_no, expReceipt: r, rowDisclosure: row?.disclosure_id, expDisclosure: id, err: String(e.res.json?.error ?? "").slice(0, 200) });
  c.add("봉투 v3 direct · originReceiptNo/originDisclosureId/originCorrectionId 가 물리 행 출처·행 id 와 일치",
    dec?.kind === "direct" && dec.envelopeVersion === 3 && dec.originReceiptNo === row?.receipt_no
      && dec.originDisclosureId === row?.disclosure_id && dec.originCorrectionId === row?.id,
    { kind: dec?.kind, ver: dec?.envelopeVersion, or: dec?.originReceiptNo, od: dec?.originDisclosureId, oc: dec?.originCorrectionId, rowId: row?.id });
  return c.finish();
}

/* ══════════ B. EXT-R12-07 — 실현 가능한 최소 합계 HTTP 실측 (FIN-H01~H05) ══════════ */

const cellConflictRows = () => ([
  { name: "충돌 그룹", allocationRowKey: "ROW-R13H1", ownership: "GROUP_TOTAL", ownershipRef: "G-R13H", sourceCellId: "C-R13H1", investmentAmount: 70 * EOK },
  { name: "충돌 그룹", allocationRowKey: "ROW-R13H2", ownership: "GROUP_TOTAL", ownershipRef: "G-R13H", sourceCellId: "C-R13H2", investmentAmount: 90 * EOK },
  { name: "셀 충돌 X", allocationRowKey: "ROW-R13H3", ownership: "GROUP_TOTAL", ownershipRef: "G-R13X", sourceCellId: "C-R13H9", investmentAmount: 90 * EOK },
  { name: "셀 충돌 Y", allocationRowKey: "ROW-R13H4", ownership: "GROUP_TOTAL", ownershipRef: "G-R13Y", sourceCellId: "C-R13H9", investmentAmount: 90 * EOK },
]);
const fixedIndepRows = () => ([
  { name: "확정 그룹", allocationRowKey: "ROW-R13F1", ownership: "GROUP_TOTAL", ownershipRef: "G-R13F", sourceCellId: "C-R13F1", investmentAmount: 90 * EOK },
  { name: "셀 충돌 X", allocationRowKey: "ROW-R13F2", ownership: "GROUP_TOTAL", ownershipRef: "G-R13X", sourceCellId: "C-R13F9", investmentAmount: 90 * EOK },
  { name: "셀 충돌 Y", allocationRowKey: "ROW-R13F3", ownership: "GROUP_TOTAL", ownershipRef: "G-R13Y", sourceCellId: "C-R13F9", investmentAmount: 90 * EOK },
]);
const twoBucketRows = () => ([
  { name: "셀 충돌 A", allocationRowKey: "ROW-R13B1", ownership: "GROUP_TOTAL", ownershipRef: "G-R13A1", sourceCellId: "C-R13B1", investmentAmount: 90 * EOK },
  { name: "셀 충돌 B", allocationRowKey: "ROW-R13B2", ownership: "GROUP_TOTAL", ownershipRef: "G-R13A2", sourceCellId: "C-R13B1", investmentAmount: 90 * EOK },
  { name: "셀 충돌 C", allocationRowKey: "ROW-R13B3", ownership: "GROUP_TOTAL", ownershipRef: "G-R13A3", sourceCellId: "C-R13B2", investmentAmount: 90 * EOK },
  { name: "셀 충돌 D", allocationRowKey: "ROW-R13B4", ownership: "GROUP_TOTAL", ownershipRef: "G-R13A4", sourceCellId: "C-R13B2", investmentAmount: 90 * EOK },
]);
const baseConflictRows = () => ([
  { name: "충돌 그룹", allocationRowKey: "ROW-R13H1", ownership: "GROUP_TOTAL", ownershipRef: "G-R13H", investmentAmount: 70 * EOK },
  { name: "충돌 그룹", allocationRowKey: "ROW-R13H2", ownership: "GROUP_TOTAL", ownershipRef: "G-R13H", investmentAmount: 90 * EOK },
  { name: "미확인", allocationRowKey: "ROW-R13HU", ownership: "GROUP_TOTAL", investmentAmount: 90 * EOK },
]);

async function finH01() {
  const c = newCase("FIN-H01", "R13-A EXT-R12-07 — 같은 금액 셀에 다른 강한 그룹 충돌: G{70,90}+미확인 90 → 실현 최소 160억 · 조달 120억 DEFINITE_EXCESS");
  const r = nextReceipt();
  const { id } = await seedPair(r, { ...baseShape("R13H01 최초"), fundingAmount: 120 * EOK });
  const res = await reportCorrect(id, (d) => { d.fundingAmount = 120 * EOK; d.recipientDetails = cellConflictRows(); return d; });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · conservativeLowerBound 70억 · possibleTotalMin 160억 · possibleTotalMax 270억 · EXACT (교정 전 최소 90억)",
    res.res.status === 400 && Boolean(w) && w.conservativeLowerBound === 70 * EOK && w.possibleTotalMin === 160 * EOK
      && w.possibleTotalMax === 270 * EOK && w.feasibleMinStatus === "EXACT",
    { status: res.res.status, code: res.res.json?.code, min: w?.possibleTotalMin, max: w?.possibleTotalMax, lower: w?.conservativeLowerBound, st: w?.feasibleMinStatus });
  c.add("fundingComparison DEFINITE_EXCESS (교정 전: 90억 기준 POSSIBLE_EXCESS) · feasibleMinRatioPercent 133.3",
    w?.fundingComparison === "DEFINITE_EXCESS" && w?.feasibleMinRatioPercent === 133.3,
    { fc: w?.fundingComparison, fr: w?.feasibleMinRatioPercent });
  const detail = String(w?.detail ?? "");
  c.add("detail: 실현 가능한 최소 합계 160억 · 조달 120억 대비 DEFINITE_EXCESS · SAME_CELL_GROUP_CONFLICT 모호 사유",
    detail.includes(`실현 가능한 최소 합계 ${fmt(160 * EOK)}`) && detail.includes(`조달금액 ${fmt(120 * EOK)} 대비 DEFINITE_EXCESS`)
      && detail.includes("SAME_CELL_GROUP_CONFLICT"),
    { detail: detail.slice(0, 1200) });
  const errorText = String(res.res.json?.error ?? "");
  c.add("하류 오류 문구(error)도 실현 가능한 최소 합계 160억을 사용", errorText.includes(`실현 가능한 최소 합계 ${fmt(160 * EOK)}`), { error: errorText.slice(0, 800) });
  return c.finish();
}

async function finH02() {
  const c = newCase("FIN-H02", "R13-A EXT-R12-07 — 확정 그룹 90억 + 셀을 다른 두 그룹이 주장하는 90억 → 실현 최소 180억");
  const r = nextReceipt();
  const { id } = await seedPair(r, { ...baseShape("R13H02 최초"), fundingAmount: 120 * EOK });
  const res = await reportCorrect(id, (d) => { d.fundingAmount = 120 * EOK; d.recipientDetails = fixedIndepRows(); return d; });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · possibleTotalMin 180억 · possibleTotalMax 270억 · conservativeLowerBound 90억 · DEFINITE_EXCESS",
    res.res.status === 400 && Boolean(w) && w.possibleTotalMin === 180 * EOK && w.possibleTotalMax === 270 * EOK
      && w.conservativeLowerBound === 90 * EOK && w.fundingComparison === "DEFINITE_EXCESS",
    { status: res.res.status, min: w?.possibleTotalMin, max: w?.possibleTotalMax, lower: w?.conservativeLowerBound, fc: w?.fundingComparison });
  return c.finish();
}

async function finH03() {
  const c = newCase("FIN-H03", "R13-A EXT-R12-07 — 서로소 근거의 미확인 90억 버킷 두 곳 → 실현 최소 180억");
  const r = nextReceipt();
  const { id } = await seedPair(r, { ...baseShape("R13H03 최초"), fundingAmount: 100 * EOK });
  const res = await reportCorrect(id, (d) => { d.fundingAmount = 100 * EOK; d.recipientDetails = twoBucketRows(); return d; });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · possibleTotalMin 180억 · possibleTotalMax 360억 · conservativeLowerBound 90억 · DEFINITE_EXCESS",
    res.res.status === 400 && Boolean(w) && w.possibleTotalMin === 180 * EOK && w.possibleTotalMax === 360 * EOK
      && w.conservativeLowerBound === 90 * EOK && w.fundingComparison === "DEFINITE_EXCESS",
    { status: res.res.status, min: w?.possibleTotalMin, max: w?.possibleTotalMax, lower: w?.conservativeLowerBound, fc: w?.fundingComparison });
  return c.finish();
}

async function finH04() {
  const c = newCase("FIN-H04", "R13-A EXT-R12-07 회귀 — 근거 없는 미확인 90억(기존 R11-11H): 70/90/180억 계약 유지");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R13H04 최초"));
  const res = await reportCorrect(id, (d) => { d.recipientDetails = baseConflictRows(); return d; });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · conservativeLowerBound 70억 · possibleTotalMin 90억 · possibleTotalMax 180억 · WITHIN · EXACT",
    res.res.status === 400 && Boolean(w) && w.conservativeLowerBound === 70 * EOK && w.possibleTotalMin === 90 * EOK
      && w.possibleTotalMax === 180 * EOK && w.fundingComparison === "WITHIN" && w.feasibleMinStatus === "EXACT",
    { status: res.res.status, min: w?.possibleTotalMin, max: w?.possibleTotalMax, lower: w?.conservativeLowerBound, fc: w?.fundingComparison });
  return c.finish();
}

async function finH05() {
  const c = newCase("FIN-H05", "R13-A EXT-R12-07 — 같은 그룹·같은 금액 90억 두 행은 중복 제거해 90억(조달 80억 DEFINITE_EXCESS)");
  const r = nextReceipt();
  const { id } = await seedPair(r, { ...baseShape("R13H05 최초"), fundingAmount: 80 * EOK });
  const rows = [
    { name: "동일 그룹", allocationRowKey: "ROW-R13D1", ownership: "GROUP_TOTAL", ownershipRef: "G-R13D", sourceCellId: "C-R13D1", investmentAmount: 90 * EOK },
    { name: "동일 그룹", allocationRowKey: "ROW-R13D2", ownership: "GROUP_TOTAL", ownershipRef: "G-R13D", sourceCellId: "C-R13D2", investmentAmount: 90 * EOK },
  ];
  const res = await reportCorrect(id, (d) => { d.fundingAmount = 80 * EOK; d.recipientDetails = rows; return d; });
  const w = overlap(conflictWarnings(res.res, "정정 extracted").warnings);
  c.add("400 · possibleTotalMin 90억 · possibleTotalMax 90억 · conservativeLowerBound 90억 · DEFINITE_EXCESS",
    res.res.status === 400 && Boolean(w) && w.possibleTotalMin === 90 * EOK && w.possibleTotalMax === 90 * EOK
      && w.conservativeLowerBound === 90 * EOK && w.fundingComparison === "DEFINITE_EXCESS",
    { status: res.res.status, min: w?.possibleTotalMin, max: w?.possibleTotalMax, lower: w?.conservativeLowerBound, fc: w?.fundingComparison });
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r13a-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  await installFaultFixtures();
  const decoyReceipt = nextReceipt();
  const decoy = await seedPair(decoyReceipt, baseShape("R13A-decoy"), undefined);
  decoyDisclosureId = decoy.id;
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    csrfTokenGlobal = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfTokenGlobal !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    const fns = [
      () => pbFaultEdit("insert_wrong_receipt", "PB-X01", "EDIT INSERT 물리 receipt_no 변조"),
      () => pbFaultEdit("insert_wrong_disclosure", "PB-X02", "EDIT INSERT 물리 disclosure_id 변조(존재하는 다른 공시 id)"),
      () => pbFaultEdit("update_wrong_receipt", "PB-X03", "EDIT 재결박 UPDATE 가 물리 receipt_no 변조"),
      () => pbFaultEdit("update_wrong_disclosure", "PB-X04", "EDIT 재결박 UPDATE 가 물리 disclosure_id 변조"),
      () => pbFaultEdit("reread_wrong_receipt", "PB-X05", "EDIT 재결박 뒤 재읽기 시 물리 receipt_no 변조"),
      () => pbFaultEdit("reread_wrong_disclosure", "PB-X05B", "EDIT 재결박 뒤 재읽기 시 물리 disclosure_id 변조"),
      pbX06RestoreInsertReceiptTamper,
      pbX07PowerMapInsertDisclosureTamper,
      pbX08NormalThreeWayMatch,
      finH01, finH02, finH03, finH04, finH05,
    ];
    for (const fn of fns) {
      try { await fn(); } catch (error) {
        let c = cases[cases.length - 1];
        if (!c) c = newCase((fn.name || "case").toUpperCase(), "case execution");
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
    writeFileSync(`${OUT_DIR}/r13a-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}
await main().then(() => {
  process.exit(cases.length === 14 && cases.every((c) => c.pass) ? 0 : 1);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r13a-verify.json`, JSON.stringify({ summary: { phase: "post", error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch { /* ignore */ }
  console.error(error);
  process.exit(2);
});
