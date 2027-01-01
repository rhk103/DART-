// D-03 R6-C — EXT-R5-11~13 HTTP/DB verification on real isolated PG18.7 (127.0.0.1:55461) + real dist/app.mjs.
// Loopback only + egress preload guard. Complements H-01~14 (r5c_h_verify.mjs).
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const TAG = process.env.R2B_TAG || "r6c";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;
const snap = await import(`file://${TREE}/artifacts/api-server/dist/lib/correction-history-snapshot.mjs`);

const TOKEN = "r6c-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 에이 검증 법인";
const STOCK = "654323";
const REPORT_DATE = "2099-12-30";
const REASON = "R6-C 검증용 정정 사유 — 원문 대조 확인";
const REASON2 = "R6-C 검증용 두 번째 정정 사유 — 원문 대조 확인";
const REASON3 = "R6-C 검증용 복원 사유 — 이전 이력 복구 확인";

const clone = (v) => JSON.parse(JSON.stringify(v));
function stable(v) {
  if (Array.isArray(v)) return v.map(stable);
  if (v && typeof v === "object") return Object.fromEntries(Object.keys(v).sort().map((k) => [k, stable(v[k])]));
  return v;
}
const canon = (v) => JSON.stringify(stable(v));
const sameJson = (a, b) => canon(a) === canon(b);
const has = (obj, key) => Boolean(obj) && typeof obj === "object" && Object.prototype.hasOwnProperty.call(obj, key);

const cases = [];
let baseUrl = "";
let client;
let csrfTokenGlobal = "";

function newCase(caseId, group, title) {
  const c = { caseId, group, title, checks: [], pass: false };
  cases.push(c);
  c.add = (name, pass, detail) => c.checks.push({ name, pass: Boolean(pass), detail: detail === undefined ? null : detail });
  c.finish = () => { c.pass = c.checks.length > 0 && c.checks.every((x) => x.pass); return c; };
  return c;
}

let receiptSeq = 0;
function nextReceipt() {
  receiptSeq += 1;
  return `20991230${String(receiptSeq).padStart(7, "0")}`;
}
async function q(sql, params = []) { return client.query(sql, params); }

const baseShape = (note) => ({
  fundingAmount: 10_000_000_000,
  conversionPrice: 5_000,
  legacyNote: note,
});

async function seedPair(receiptNo, normalV, backfillV, opts = {}) {
  const ins = await q(
    `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, market_cap, extracted, summary, dart_url, status)
     VALUES ($1, $2, '유상증자 결정', '유상증자', $3, $4, $5, $6::jsonb, 'summary', $7, 'sent') RETURNING id`,
    [receiptNo, REPORT_DATE, CORP, STOCK, opts.marketCap ?? null, JSON.stringify(normalV), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`]);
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
async function historyRows(receiptNo) {
  return (await q(
    `SELECT id, disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at
       FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY created_at ASC, id ASC`,
    [receiptNo],
  )).rows;
}
async function setStoredNormal(receiptNo, value) {
  await q("UPDATE dart_disclosures SET extracted = $2::jsonb WHERE receipt_no = $1", [receiptNo, JSON.stringify(value)]);
}
async function setStoredBackfill(receiptNo, value) {
  await q("UPDATE dart_power_map_disclosures SET extracted = $2::jsonb WHERE receipt_no = $1", [receiptNo, JSON.stringify(value)]);
}
async function insertRawRow({ disclosureId, receiptNo, prev, corr, reason }) {
  const res = await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     VALUES ($1, $2, $3::jsonb, $4::jsonb, $5, '2099-12-30T10:00:00+09:00'::timestamptz) RETURNING id`,
    [disclosureId ?? null, receiptNo, JSON.stringify(prev), JSON.stringify(corr), reason],
  );
  return res.rows[0].id;
}

async function httpCall({ method = "POST", path, body, csrf = true, csrfToken }) {
  const headers = { cookie: COOKIE };
  if (body !== undefined) headers["content-type"] = "application/json";
  if (csrf && csrfToken) headers["x-csrf-token"] = csrfToken;
  const started = Date.now();
  const res = await fetch(`${baseUrl}${path}`, {
    method, headers, body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(30000),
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
const getPmHistory = (receiptNo, sourceType) =>
  httpCall({ method: "GET", path: `/api/admin/power-map/disclosures/${encodeURIComponent(receiptNo)}/extraction-corrections?sourceType=${sourceType}`, csrf: false, });

async function readReportState(id) {
  const got = await getReport(id);
  if (got.status !== 200) throw new Error(`GET report ${id} failed: ${got.status} ${got.text.slice(0, 200)}`);
  return { display: got.json.extracted, version: got.json.extractionVersion, json: got.json };
}
async function reportCorrect(id, mutate, reason = REASON, csrf = csrfTokenGlobal) {
  const st = await readReportState(id);
  const body = { previousExtracted: clone(st.display), previousVersion: clone(st.version), extracted: mutate(clone(st.display)), reason };
  const res = await postReport(id, body, csrf);
  return { res, beforeDisplay: st.display, beforeVersion: st.version };
}
async function reportRestore(id, correctionId, opts = {}) {
  const st = opts.state ?? await readReportState(id);
  const body = {
    previousExtracted: clone(st.display),
    previousVersion: clone(opts.version ?? st.version),
    extracted: clone(opts.extracted ?? st.version),
    restoreCorrectionId: correctionId,
    reason: opts.reason ?? REASON3,
  };
  return postReport(id, body, opts.csrf ?? csrfTokenGlobal);
}
async function pmRestore(receiptNo, sourceType, correctionId, opts = {}) {
  const src = await getPmSource(receiptNo, sourceType);
  const stored = src.json.extracted;
  const body = {
    previousExtracted: clone(stored),
    previousVersion: clone(opts.version ?? stored),
    extracted: clone(stored),
    restoreCorrectionId: correctionId,
    reason: opts.reason ?? REASON3,
  };
  return postPm(receiptNo, sourceType, body, opts.csrf ?? csrfTokenGlobal);
}
function historyById(rows, id) { return Array.isArray(rows) ? rows.find((r) => r.id === id) : undefined; }

/* ── R6C-01 (EXT-R5-11): 연산-대상 ID 모순 봉투 HTTP 격리 ─────────────────── */
async function r6c01(csrf) {
  const c = newCase("R6C-01", "EXT-R5-11", "연산(EDIT/RESTORE)과 restoreOfCorrectionId 모순 봉투 — 조회 UNVERIFIED·복원 409·무변경");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R6C01 최초"));
  // 정상 정정 1건으로 씰 있는 봉투의 기준 모양을 만든다.
  const ok = await reportCorrect(id, (d) => ({ ...d, legacyNote: "R6C01 정상 정정" }), REASON, csrf);
  c.add("사전 정상 정정 200", ok.res.status === 200, { status: ok.res.status, error: ok.res.json?.error });
  const stored = (await dbExtracted(r)).normal;
  const rowsBefore = await historyRows(r);

  // (a) RESTORE 자기 참조: 행을 먼저 삽입해 id 를 확보한 뒤, 그 id 를 대상으로 하는 씰 있는 RESTORE 봉투로 UPDATE.
  const selfId = await insertRawRow({ disclosureId: id, receiptNo: r, prev: stored, corr: { dummy: true }, reason: "R6C01 자기 참조 자리" });
  const selfEnv = snap.encodeCorrectionHistoryEnvelope({
    submittedDraft: stored, afterStored: stored, source: "disclosure", operation: "RESTORE", restoreOfCorrectionId: selfId,
  });
  await q("UPDATE dart_disclosure_extraction_corrections SET corrected_extracted = $2::jsonb WHERE id = $1", [selfId, JSON.stringify(selfEnv)]);
  // (b) RESTORE 미래 참조: 행 id 보다 큰 id 를 가리킨다.
  const futureId = await insertRawRow({ disclosureId: id, receiptNo: r, prev: stored, corr: { dummy: true }, reason: "R6C01 미래 참조 자리" });
  const futureEnv = snap.encodeCorrectionHistoryEnvelope({
    submittedDraft: stored, afterStored: stored, source: "disclosure", operation: "RESTORE", restoreOfCorrectionId: futureId + 1,
  });
  await q("UPDATE dart_disclosure_extraction_corrections SET corrected_extracted = $2::jsonb WHERE id = $1", [futureId, JSON.stringify(futureEnv)]);
  // (c) EDIT + 대상 ID (씰 없음 → 링크 검사가 먼저 OPERATION_TARGET_LINK_MISMATCH 로 격리).
  const editWithIdId = await insertRawRow({
    disclosureId: id, receiptNo: r, prev: stored,
    corr: { __d03CorrectionHistory: 2, submittedDraft: stored, afterStored: stored, source: "disclosure", operation: "EDIT", restoreOfCorrectionId: 27 },
    reason: "R6C01 EDIT+대상ID",
  });
  // (d) RESTORE + 대상 없음 (restoreOfCorrectionId 누락).
  const restoreMissingId = await insertRawRow({
    disclosureId: id, receiptNo: r, prev: stored,
    corr: { __d03CorrectionHistory: 2, submittedDraft: stored, afterStored: stored, source: "disclosure", operation: "RESTORE" },
    reason: "R6C01 RESTORE 대상 누락",
  });
  // (e) 유효한 씰이지만 선행 이력을 가리키는 정상 RESTORE (대조군).
  const validTargetId = rowsBefore[0].id;
  const goodRestoreEnv = snap.encodeCorrectionHistoryEnvelope({
    submittedDraft: stored, afterStored: stored, source: "disclosure", operation: "RESTORE", restoreOfCorrectionId: validTargetId,
  });
  const goodRestoreId = await insertRawRow({ disclosureId: id, receiptNo: r, prev: stored, corr: goodRestoreEnv, reason: "R6C01 정상 선행 RESTORE" });

  const list = (await getReportHistory(id)).json;
  const rowSelf = historyById(list, selfId);
  const rowFuture = historyById(list, futureId);
  const rowEdit = historyById(list, editWithIdId);
  const rowMissing = historyById(list, restoreMissingId);
  const rowGood = historyById(list, goodRestoreId);
  c.add("자기 참조 RESTORE(씰 유효) → UNVERIFIED · afterStored=null · restorable=false · UNVERIFIED_BASIS",
    rowSelf?.afterStoredBasis === "UNVERIFIED" && rowSelf?.afterStored === null && rowSelf?.restorable === false && rowSelf?.restoreBlockedReason === "UNVERIFIED_BASIS",
    rowSelf && { basis: rowSelf.afterStoredBasis, restorable: rowSelf.restorable, reason: rowSelf.restoreBlockedReason });
  c.add("미래 참조 RESTORE(씰 유효) → UNVERIFIED · afterStored=null · restorable=false",
    rowFuture?.afterStoredBasis === "UNVERIFIED" && rowFuture?.afterStored === null && rowFuture?.restorable === false,
    rowFuture && { basis: rowFuture.afterStoredBasis });
  c.add("EDIT+restoreOfCorrectionId=27 → UNVERIFIED · afterStored=null · restorable=false",
    rowEdit?.afterStoredBasis === "UNVERIFIED" && rowEdit?.afterStored === null && rowEdit?.restorable === false,
    rowEdit && { basis: rowEdit.afterStoredBasis });
  c.add("RESTORE+대상 누락 → UNVERIFIED · afterStored=null · restorable=false",
    rowMissing?.afterStoredBasis === "UNVERIFIED" && rowMissing?.afterStored === null && rowMissing?.restorable === false,
    rowMissing && { basis: rowMissing.afterStoredBasis });
  c.add("대조군: 선행 이력을 가리키는 정상 RESTORE 봉투(씰 유효) → DIRECT_SNAPSHOT · restorationOperation=RESTORE · restoreOfCorrectionId=대상 · restorable=true",
    rowGood?.afterStoredBasis === "DIRECT_SNAPSHOT" && rowGood?.restorationOperation === "RESTORE"
      && rowGood?.restoreOfCorrectionId === validTargetId && rowGood?.restorable === true,
    rowGood && { basis: rowGood.afterStoredBasis, op: rowGood.restorationOperation, of: rowGood.restoreOfCorrectionId, restorable: rowGood.restorable });

  const stateBefore = { db: await dbExtracted(r), hist: await historyRows(r) };
  const results = [];
  for (const [label, rid] of [["자기참조", selfId], ["미래참조", futureId], ["EDIT+ID", editWithIdId], ["RESTORE누락", restoreMissingId]]) {
    const res = await reportRestore(id, rid, { csrf });
    results.push({ label, status: res.status, code: res.json?.code });
  }
  c.add("모순 봉투 4건 복원 시도 → 전부 409 RESTORE_SNAPSHOT_UNVERIFIED",
    results.every((x) => x.status === 409 && x.code === "RESTORE_SNAPSHOT_UNVERIFIED"), results);
  const stateAfter = { db: await dbExtracted(r), hist: await historyRows(r) };
  c.add("거부 후 정본 extracted·이력 완전 무변경(새 이력 없음)",
    sameJson(stateAfter.db, stateBefore.db) && sameJson(stateAfter.hist, stateBefore.hist),
    { histBefore: stateBefore.hist.length, histAfter: stateAfter.hist.length });
  return c.finish();
}

/* ── R6C-02 (EXT-R5-12): 비신뢰 봉투 격리 — 레거시 동형·변조·추가 키 ──────── */
async function r6c02(csrf) {
  const c = newCase("R6C-02", "EXT-R5-12", "비신뢰 봉투 격리 — 레거시 동형 초안·변조 봉투·추가 키·예약 키를 DIRECT 로 승격하지 않는다");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("R6C02 최초"));
  const ok = await reportCorrect(id, (d) => ({ ...d, legacyNote: "R6C02 정상 정정" }), REASON, csrf);
  c.add("사전 정상 정정 200", ok.res.status === 200, { status: ok.res.status });
  const stored = (await dbExtracted(r)).normal;
  const realRows = await historyRows(r);
  const realEnv = realRows[0].corrected_extracted;
  c.add("사전: 실제 정정 봉투는 씰 포함 v2 7키", realEnv?.__d03CorrectionHistory === 2 && typeof realEnv?.integrity === "string" && Object.keys(realEnv).length === 7, { keys: Object.keys(realEnv ?? {}) });

  // (a) 레거시 초안이 v2 봉투와 똑같은 모양(씰만 없음) — 예전 자유 형식 draft 충돌 시나리오
  const unsealedShape = {
    __d03CorrectionHistory: 2, submittedDraft: clone(stored), afterStored: clone(stored),
    source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
  };
  const unsealedId = await insertRawRow({ disclosureId: id, receiptNo: r, prev: stored, corr: unsealedShape, reason: "R6C02 레거시 동형 초안" });
  // (b) 실제 봉투의 afterStored 를 변조(씰 불일치)
  const tamperedValue = { ...clone(realEnv), afterStored: { ...clone(realEnv.afterStored), fundingAmount: 777 } };
  const tamperedId = await insertRawRow({ disclosureId: id, receiptNo: r, prev: stored, corr: tamperedValue, reason: "R6C02 변조 봉투" });
  // (c) 실제 봉투에 허용 외 키 추가
  const extraKey = { ...clone(realEnv), adminNote: "덧붙임" };
  const extraId = await insertRawRow({ disclosureId: id, receiptNo: r, prev: stored, corr: extraKey, reason: "R6C02 허용 외 키" });
  // (d) 실제 봉투의 source 를 변조(씰 불일치)
  const sourceTamper = { ...clone(realEnv), source: realEnv.source === "disclosure" ? "backfill" : "disclosure" };
  const sourceTamperId = await insertRawRow({ disclosureId: id, receiptNo: r, prev: stored, corr: sourceTamper, reason: "R6C02 원천 변조" });
  // (e) 예약 키가 들어간 자유 형식 초안(버전 값이 숫자 2 가 아님)
  const arbitrary = { __d03CorrectionHistory: "메모", fundingAmount: 123 };
  const arbitraryId = await insertRawRow({ disclosureId: id, receiptNo: r, prev: stored, corr: arbitrary, reason: "R6C02 예약 키 자유 형식" });

  const list = (await getReportHistory(id)).json;
  const checks = [
    ["레거시 동형 초안(씰 없음)", unsealedId],
    ["변조 봉투(씰 불일치)", tamperedId],
    ["허용 외 키", extraId],
    ["원천 변조(씰 불일치)", sourceTamperId],
    ["예약 키 자유 형식", arbitraryId],
  ];
  const statuses = checks.map(([label, rid]) => {
    const row = historyById(list, rid);
    return {
      label, id: rid,
      basis: row?.afterStoredBasis, after: row?.afterStored, source: row?.snapshotSource,
      restorable: row?.restorable, reason: row?.restoreBlockedReason,
    };
  });
  c.add("5건 모두 UNVERIFIED · afterStored=null · snapshotSource=null · restorable=false · restoreBlockedReason=UNVERIFIED_BASIS",
    statuses.every((x) => x.basis === "UNVERIFIED" && x.after === null && x.source === null && x.restorable === false && x.reason === "UNVERIFIED_BASIS"),
    statuses);
  const stateBefore = { db: await dbExtracted(r), hist: await historyRows(r) };
  const restoreResults = [];
  for (const [, rid] of checks) {
    const res = await reportRestore(id, rid, { csrf });
    restoreResults.push({ id: rid, status: res.status, code: res.json?.code, basis: res.json?.afterStoredBasis });
  }
  c.add("5건 복원 시도 → 전부 409 RESTORE_SNAPSHOT_UNVERIFIED · afterStoredBasis=UNVERIFIED",
    restoreResults.every((x) => x.status === 409 && x.code === "RESTORE_SNAPSHOT_UNVERIFIED" && x.basis === "UNVERIFIED"), restoreResults);
  const stateAfter = { db: await dbExtracted(r), hist: await historyRows(r) };
  c.add("격리 후 정본·이력 무변경", sameJson(stateAfter, stateBefore));
  // 대조군: 맨 처음 진짜 봉투는 여전히 restorable
  const realRow = historyById(list, realRows[0].id);
  c.add("대조군: 실제 씰 봉투 행은 DIRECT_SNAPSHOT·restorable=true 유지",
    realRow?.afterStoredBasis === "DIRECT_SNAPSHOT" && realRow?.restorable === true, { basis: realRow?.afterStoredBasis });
  return c.finish();
}

/* ── R6C-03 (EXT-R5-13): 정본 복원 — 사본 독립 보강 데이터 보존 ──────────── */
async function r6c03(csrf) {
  const c = newCase("R6C-03", "EXT-R5-13", "정본(disclosure) 직접 스냅샷 복원 — afterStored 는 정본 저장본만, 세력지도 사본의 독립 보강 데이터는 보존");
  const r = nextReceipt();
  const S0 = { ...baseShape("R6C03 최초"), normalOnlyField: "normal-keep", normalReinforcement: { seed: "normal" } };
  const B0 = { ...S0, backfillOnlyField: "backfill-keep", backfillReinforcement: { seed: "backfill", rows: 2 } };
  const { id } = await seedPair(r, S0, B0);
  const c1 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "R6C03 정정#1 정본", fundingAmount: 12_000_000_000 }), REASON, csrf);
  c.add("정본 정정 #1 200", c1.res.status === 200, { status: c1.res.status, error: c1.res.json?.error });
  const s1 = await dbExtracted(r);
  const h1 = (await historyRows(r))[0];
  const env1 = h1.corrected_extracted;
  c.add("봉투 메타: version=2 · source=disclosure · operation=EDIT · restoreOf=null · integrity=sha256:64hex",
    env1?.__d03CorrectionHistory === 2 && env1?.source === "disclosure" && env1?.operation === "EDIT"
      && env1?.restoreOfCorrectionId === null && /^sha256:[0-9a-f]{64}$/.test(env1?.integrity ?? ""),
    { source: env1?.source, op: env1?.operation, keys: Object.keys(env1 ?? {}) });
  c.add("afterStored = 정본 저장본 그대로(사본 전용 backfillOnlyField·backfillReinforcement 미포함)",
    sameJson(env1?.afterStored, s1.normal) && !has(env1?.afterStored, "backfillOnlyField") && !has(env1?.afterStored, "backfillReinforcement"),
    { afterKeys: Object.keys(env1?.afterStored ?? {}), normalKeys: Object.keys(s1.normal ?? {}) });
  c.add("정본·사본 모두 사본 전용 독립 보강 데이터 유지(정정 후)",
    s1.backfill?.backfillOnlyField === "backfill-keep" && sameJson(s1.backfill?.backfillReinforcement, { seed: "backfill", rows: 2 })
      && s1.backfill?.legacyNote === "R6C03 정정#1 정본",
    { backfill: s1.backfill });

  // 다른 경로 변경으로 현재 정본이 스냅샷과 달라지게 한다.
  await setStoredNormal(r, { ...clone(s1.normal), fundingAmount: 19_000_000_000, legacyNote: "R6C03 외부 재파싱" });
  const beforeRestore = await dbExtracted(r);
  const res = await reportRestore(id, h1.id, { csrf });
  c.add("정본 이력 #1 복원 200", res.status === 200, { status: res.status, error: res.json?.error, code: res.json?.code });
  const s2 = await dbExtracted(r);
  c.add("복원 후 정본 = 정정 #1 직후 실제 저장본 S1 일치(외부 재파싱 19억 아님)",
    sameJson(s2.normal, s1.normal) && s2.normal?.fundingAmount === 12_000_000_000 && s2.normal?.normalOnlyField === "normal-keep",
    { normal: s2.normal });
  c.add("복원 후 사본: 정본 변경 반영 + 사본 독립 보강 backfillOnlyField·backfillReinforcement 보존",
    s2.backfill?.legacyNote === "R6C03 정정#1 정본" && s2.backfill?.fundingAmount === 12_000_000_000
      && s2.backfill?.backfillOnlyField === "backfill-keep" && sameJson(s2.backfill?.backfillReinforcement, { seed: "backfill", rows: 2 }),
    { backfill: s2.backfill });
  // 복원 이력 봉투(RESTORE)의 afterStored 는 정본 저장본, 사본 전용 필드 없음
  const h2 = (await historyRows(r)).slice(-1)[0];
  c.add("복원 이력 봉투: operation=RESTORE · restoreOfCorrectionId=#1 · afterStored=복원 직후 정본(사본 전용 필드 없음)",
    h2?.corrected_extracted?.operation === "RESTORE" && h2?.corrected_extracted?.restoreOfCorrectionId === h1.id
      && sameJson(h2?.corrected_extracted?.afterStored, s2.normal) && !has(h2?.corrected_extracted?.afterStored, "backfillOnlyField"),
    { op: h2?.corrected_extracted?.operation, of: h2?.corrected_extracted?.restoreOfCorrectionId });
  // power-map GET(sourceType=disclosure)에서도 같은 원천 이력은 restorable=true
  const pmList = (await getPmHistory(r, "disclosure")).json;
  const pmRow1 = historyById(pmList, h1.id);
  c.add("power-map 이력(sourceType=disclosure): 정본 정정 #1 restorable=true · snapshotSource=disclosure",
    pmRow1?.restorable === true && pmRow1?.snapshotSource === "disclosure" && pmRow1?.afterStoredBasis === "DIRECT_SNAPSHOT",
    pmRow1 && { restorable: pmRow1.restorable, source: pmRow1.snapshotSource });
  return c.finish();
}

/* ── R6C-04 (EXT-R5-13): 보강(backfill) 복원 — 정본 독립 보강 데이터 보존 ─── */
async function r6c04(csrf) {
  const c = newCase("R6C-04", "EXT-R5-13", "세력지도 보강(backfill) 직접 스냅샷 복원 — afterStored 는 보강 저장본만, 정본의 독립 보강 데이터는 보존, 원천 불일치 거부");
  const r = nextReceipt();
  const S0 = { ...baseShape("R6C04 최초"), normalOnlyField: "normal-keep", normalReinforcement: { seed: "normal", rows: 3 } };
  // 보강 사본은 정본 전용 독립 보강 필드를 처음부터 갖지 않는다 — 병합 계층이 정본 것으로 오염시키지 않는지 확인한다.
  const B0 = { ...baseShape("R6C04 최초"), backfillOnlyField: "backfill-keep" };
  const { id } = await seedPair(r, S0, B0);
  const src0 = await getPmSource(r, "backfill");
  const b1res = await postPm(r, "backfill", {
    previousExtracted: clone(src0.json.extracted), previousVersion: clone(src0.json.extracted),
    extracted: { ...clone(src0.json.extracted), legacyNote: "R6C04 보강 정정#1", fundingAmount: 14_000_000_000 }, reason: REASON,
  }, csrf);
  c.add("보강(backfill) 정정 #1 200", b1res.status === 200, { status: b1res.status, error: b1res.json?.error });
  const s1 = await dbExtracted(r);
  const h1 = (await historyRows(r))[0];
  const env1 = h1.corrected_extracted;
  c.add("봉투 메타: source=backfill · operation=EDIT · afterStored=보강 저장본 그대로(정본 전용 normalOnlyField·normalReinforcement 미포함)",
    env1?.source === "backfill" && env1?.operation === "EDIT" && sameJson(env1?.afterStored, s1.backfill)
      && !has(env1?.afterStored, "normalOnlyField") && !has(env1?.afterStored, "normalReinforcement"),
    { source: env1?.source, afterKeys: Object.keys(env1?.afterStored ?? {}), backfillKeys: Object.keys(s1.backfill ?? {}) });
  c.add("정본·보강 모두 정본 전용 독립 보강 데이터 유지(정정 후)",
    s1.normal?.normalOnlyField === "normal-keep" && sameJson(s1.normal?.normalReinforcement, { seed: "normal", rows: 3 })
      && s1.normal?.legacyNote === "R6C04 보강 정정#1",
    { normal: s1.normal });

  // 원천 불일치 조회·복원 거부
  const reportRows = (await getReportHistory(id)).json;
  const reportRow1 = historyById(reportRows, h1.id);
  c.add("reports(정본) 이력 GET: backfill 봉투 → DIRECT_SNAPSHOT·snapshotSource=backfill·restorable=false·SOURCE_MISMATCH",
    reportRow1?.afterStoredBasis === "DIRECT_SNAPSHOT" && reportRow1?.snapshotSource === "backfill"
      && reportRow1?.restorable === false && reportRow1?.restoreBlockedReason === "SOURCE_MISMATCH",
    reportRow1 && { source: reportRow1.snapshotSource, restorable: reportRow1.restorable, reason: reportRow1.restoreBlockedReason });
  const stateBefore = { db: await dbExtracted(r), hist: await historyRows(r) };
  const ref = await reportRestore(id, h1.id, { csrf });
  c.add("reports 경로로 backfill 이력 복원 → 409 RESTORE_SOURCE_MISMATCH", ref.status === 409 && ref.json?.code === "RESTORE_SOURCE_MISMATCH",
    { status: ref.status, code: ref.json?.code });
  const pmWrong = await pmRestore(r, "disclosure", h1.id, { csrf });
  c.add("power-map(sourceType=disclosure)로 backfill 이력 복원 → 409 RESTORE_SOURCE_MISMATCH", pmWrong.status === 409 && pmWrong.json?.code === "RESTORE_SOURCE_MISMATCH",
    { status: pmWrong.status, code: pmWrong.json?.code });
  c.add("원천 불일치 거부 후 정본·보강·이력 무변경", sameJson({ db: await dbExtracted(r), hist: await historyRows(r) }, stateBefore));

  // 보강 현재값을 다른 경로 변경 후 보강 원천으로 복원
  await setStoredBackfill(r, { ...clone(s1.backfill), fundingAmount: 18_000_000_000, legacyNote: "R6C04 보강 외부 변경" });
  const ok = await pmRestore(r, "backfill", h1.id, { csrf });
  c.add("power-map(sourceType=backfill)로 보강 이력 #1 복원 200", ok.status === 200, { status: ok.status, error: ok.json?.error, code: ok.json?.code });
  const s2 = await dbExtracted(r);
  c.add("복원 후 보강 = 보강 정정 #1 직후 실제 저장본 S1 일치(외부 변경 18억 아님)",
    sameJson(s2.backfill, s1.backfill) && s2.backfill?.fundingAmount === 14_000_000_000 && s2.backfill?.backfillOnlyField === "backfill-keep",
    { backfill: s2.backfill });
  c.add("복원 후 정본: 보강 변경 반영 + 정본 독립 보강 normalOnlyField·normalReinforcement 보존",
    s2.normal?.legacyNote === "R6C04 보강 정정#1" && s2.normal?.fundingAmount === 14_000_000_000
      && s2.normal?.normalOnlyField === "normal-keep" && sameJson(s2.normal?.normalReinforcement, { seed: "normal", rows: 3 }),
    { normal: s2.normal });
  const h2 = (await historyRows(r)).slice(-1)[0];
  c.add("복원 이력 봉투: source=backfill · operation=RESTORE · restoreOfCorrectionId=#1 · afterStored=복원 직후 보강 저장본(정본 전용 필드 없음)",
    h2?.corrected_extracted?.source === "backfill" && h2?.corrected_extracted?.operation === "RESTORE"
      && h2?.corrected_extracted?.restoreOfCorrectionId === h1.id
      && sameJson(h2?.corrected_extracted?.afterStored, s2.backfill) && !has(h2?.corrected_extracted?.afterStored, "normalOnlyField"),
    { op: h2?.corrected_extracted?.operation, of: h2?.corrected_extracted?.restoreOfCorrectionId, src: h2?.corrected_extracted?.source });
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r6c-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    const csrfToken = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    csrfTokenGlobal = csrfToken;
    const fns = [r6c01, r6c02, r6c03, r6c04];
    for (const fn of fns) {
      try {
        await fn(csrfToken);
      } catch (error) {
        let c = cases[cases.length - 1];
        if (!c) c = newCase("R6C-XX", "EXEC", "case execution");
        c.add("case execution", false, String((error && error.stack) || error).slice(0, 1200));
        c.pass = false;
      }
      const c = cases[cases.length - 1];
      console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId} [${c.group}] ${c.title}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass)).slice(0, 1400)}`));
    }
    const summary = {
      phase: "post", tag: TAG, tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length,
      pass: cases.filter((c) => c.pass).length,
      fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
    };
    writeFileSync(`${OUT_DIR}/r6c-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}

await main().then(() => {
  process.exit(cases.length === 4 && cases.every((c) => c.pass) ? 0 : 1);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r6c-verify.json`, JSON.stringify({ summary: { error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
