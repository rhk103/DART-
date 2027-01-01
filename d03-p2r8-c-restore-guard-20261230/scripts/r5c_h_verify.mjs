// D-03 R5-C — H-01~14 (EXT-R4-10~12, EXT-R4-M04) verification.
// Real isolated PG18.7 (127.0.0.1:55448) + real HTTP (dist/app.mjs), loopback only, egress preload guard.
// Same script is run against the R4-G baseline build (phase=pre) and the R5-C build (phase=post).
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const PHASE = process.env.R5C_PHASE || "post";
const TAG = process.env.R2B_TAG || "h";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;

const TOKEN = "r5c-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 검증 법인";
const STOCK = "654322";
const REPORT_DATE = "2099-12-29";
const REASON = "R5-C 검증용 정정 사유 — 원문 대조 확인";
const REASON2 = "R5-C 검증용 두 번째 정정 사유 — 원문 대조 확인";
const REASON3 = "R5-C 검증용 복원 사유 — 이전 이력 복구 확인";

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
  return `20991229${String(receiptSeq).padStart(7, "0")}`;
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
    normalText: n.rows[0]?.t ?? null,
    backfillText: b.rows[0]?.t ?? null,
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
async function normalizeCreatedAt(receiptNo) {
  await q(
    `WITH ordered AS (
       SELECT id, row_number() OVER (ORDER BY id) AS rn
       FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1
     )
     UPDATE dart_disclosure_extraction_corrections c
        SET created_at = '2099-12-29T10:00:00+09:00'::timestamptz + (ordered.rn * interval '1 second')
       FROM ordered WHERE c.id = ordered.id`,
    [receiptNo],
  );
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

function newClientBody(displayJson, extractionVersion, mutate, reason = REASON) {
  const base = clone(displayJson);
  const draft = mutate(clone(base));
  return { previousExtracted: base, previousVersion: clone(extractionVersion), extracted: draft, reason };
}
async function readReportState(id) {
  const got = await getReport(id);
  if (got.status !== 200) throw new Error(`GET report ${id} failed: ${got.status} ${got.text.slice(0, 200)}`);
  return { display: got.json.extracted, version: got.json.extractionVersion, json: got.json };
}
async function reportCorrect(id, mutate, reason = REASON, csrf = csrfTokenGlobal) {
  const st = await readReportState(id);
  const body = newClientBody(st.display, st.version, mutate, reason);
  const res = await postReport(id, body, csrf);
  return { res, beforeDisplay: st.display, beforeVersion: st.version };
}
async function pmCorrect(receiptNo, sourceType, mutate, reason = REASON, csrf = csrfTokenGlobal) {
  const src = await getPmSource(receiptNo, sourceType);
  if (src.status !== 200) throw new Error(`GET pm source ${receiptNo}/${sourceType} failed: ${src.status}`);
  const stored = src.json.extracted;
  const draft = mutate(clone(stored));
  const res = await postPm(receiptNo, sourceType, {
    previousExtracted: clone(stored), previousVersion: clone(stored), extracted: draft, reason,
  }, csrf);
  return res;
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
async function insertLegacyRow({ disclosureId, receiptNo, prev, corr, reason, createdAt }) {
  const res = await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     VALUES ($1, $2, $3::jsonb, $4::jsonb, $5, COALESCE($6::timestamptz, now())) RETURNING id`,
    [disclosureId ?? null, receiptNo, JSON.stringify(prev), JSON.stringify(corr), reason, createdAt ?? null],
  );
  return res.rows[0].id;
}
async function insertLegacyChain({ disclosureId, receiptNo, startValue, count, prefix, baseTime }) {
  // id 순서 = 시간 순서가 되게 created_at 을 고정 간격으로 넣는다.
  const t0 = new Date(baseTime).toISOString();
  await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     SELECT $1, $2,
            jsonb_build_object('fundingAmount', 1000000000 + (i - 1) * 1000, 'legacyNote', $5 || '-' || (i - 1)),
            jsonb_build_object('fundingAmount', 1000000000 + i * 1000, 'legacyNote', $5 || '-' || i),
            $5 || ' 이력 ' || i,
            $4::timestamptz + (i * interval '1 second')
       FROM generate_series(1, $3) AS s(i)`,
    [disclosureId, receiptNo, count, t0, prefix],
  );
  const last = { fundingAmount: 1_000_000_000 + count * 1000, legacyNote: `${prefix}-${count}` };
  return last;
}

/* ── H-01: 관리자 정정 사이에 자동 재파싱 ─────────────────────────────────── */
async function h01(csrf) {
  const c = newCase("H-01", "EXT-R4-10", "관리자 정정 사이 자동 재파싱 — 정정 #1 복원은 직후 실제값(S1)이어야 하고 재파싱값(150억)으로 추정 복원 금지");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("H01 최초"));
  const c1 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "H01 정정#1 직후" }), REASON, csrf);
  c.add("정정 #1 200", c1.res.status === 200, { status: c1.res.status, error: c1.res.json?.error });
  const after1 = (await dbExtracted(r)).normal;
  c.add("정정 #1 직후 저장 = S1(100억·정정#1 직후)", after1?.fundingAmount === 10_000_000_000 && after1?.legacyNote === "H01 정정#1 직후", after1);
  const reparse = { ...clone(after1), fundingAmount: 15_000_000_000, legacyNote: "H01 자동 재파싱" };
  await setStoredNormal(r, reparse);
  const c2 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "H01 정정#2 재파싱 후" }), REASON2, csrf);
  c.add("정정 #2 200(자동 재파싱 값 기준)", c2.res.status === 200, { status: c2.res.status, error: c2.res.json?.error });
  const after2 = (await dbExtracted(r)).normal;
  const histRows = await historyRows(r);
  const id1 = histRows[0].id;
  const rows = (await getReportHistory(id)).json;
  const row1 = historyById(rows, id1);
  c.add("H-01 이력 GET: 정정#1 afterStoredBasis=DIRECT_SNAPSHOT · afterStored=S1(100억) · 재파싱값 150억 아님 · restorable=true",
    row1 && row1.afterStoredBasis === "DIRECT_SNAPSHOT" && sameJson(row1.afterStored, after1)
      && row1.afterStored?.fundingAmount === 10_000_000_000 && row1.restorable === true,
    row1 ? { basis: row1.afterStoredBasis, afterFunding: row1.afterStored?.fundingAmount, afterNote: row1.afterStored?.legacyNote, restorable: row1.restorable } : null);
  c.add("정정#2 직전 저장 = 재파싱값 150억(다음 이력 previous ≠ 정정#1 직후 값임을 확인)",
    after2 !== null && c2.beforeVersion?.fundingAmount === 15_000_000_000, { before2: c2.beforeVersion?.fundingAmount });
  const res = await reportRestore(id, id1, { csrf });
  c.add("H-01 정정#1 복원 200", res.status === 200, { status: res.status, error: res.json?.error, code: res.json?.code });
  const restored = (await dbExtracted(r)).normal;
  c.add("H-01 복원 결과 = 정정#1 직후 실제 저장본 S1(100억) — 재파싱값 150억으로 추정 복원되지 않음",
    sameJson(restored, after1), { restoredFunding: restored?.fundingAmount, restoredNote: restored?.legacyNote, expected: after1 });
  return c.finish();
}

/* ── H-02: 마지막 정정 후 viewer 보강 ─────────────────────────────────────── */
async function h02(csrf) {
  const c = newCase("H-02", "EXT-R4-10", "마지막 정정 후 viewer 보강 — 최신 정정도 직후 실제값(S1)을 스냅샷으로 보존하고, 현재값으로 덮지 않는다");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("H02 최초"));
  const c1 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "H02 정정#1" }), REASON, csrf);
  c.add("정정 #1 200", c1.res.status === 200, { status: c1.res.status, error: c1.res.json?.error });
  const after1 = (await dbExtracted(r)).normal;
  const enriched = { ...clone(after1), fundingAmount: 15_000_000_000, viewerEnrichedField: "보강 메타데이터" };
  await setStoredNormal(r, enriched); // viewer 보강(다른 경로 변경)
  const histRows = await historyRows(r);
  const id1 = histRows[0].id;
  const rows = (await getReportHistory(id)).json;
  const row1 = historyById(rows, id1);
  c.add("H-02 이력 GET(최신 1건): basis=DIRECT_SNAPSHOT · afterStored=S1 · 현재 보강값(15억·viewerEnrichedField) 아님 · restorable=true",
    row1 && row1.afterStoredBasis === "DIRECT_SNAPSHOT" && sameJson(row1.afterStored, after1)
      && row1.afterStored?.fundingAmount === 10_000_000_000 && !has(row1.afterStored, "viewerEnrichedField") && row1.restorable === true,
    row1 ? { basis: row1.afterStoredBasis, after: row1.afterStored, restorable: row1.restorable } : null);
  const res = await reportRestore(id, id1, { csrf });
  c.add("H-02 최신 이력 복원 200 — '현재 저장본과 같아 변경 없음' 오류 아님", res.status === 200, { status: res.status, error: res.json?.error, code: res.json?.code });
  const restored = (await dbExtracted(r)).normal;
  c.add("H-02 복원 후 = 직후 실제값 S1(100억) · viewer 보강 필드 제거",
    sameJson(restored, after1) && !has(restored, "viewerEnrichedField"), restored);
  return c.finish();
}

/* ── H-03: 정본·backfill 교차 정정 ─────────────────────────────────────────── */
async function h03(csrf) {
  const c = newCase("H-03", "EXT-R4-10/11", "정본·backfill 교차 정정 — 이력 원천을 표기하고 다른 원천의 이력 복원은 명시적 거부(SOURCE_MISMATCH)");
  const r = nextReceipt();
  const S0 = baseShape("H03 최초");
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const c1 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "H03 정정#1 정본" }), REASON, csrf);
  c.add("정정 #1(reports 정본) 200", c1.res.status === 200, { status: c1.res.status, error: c1.res.json?.error });
  const s1 = await dbExtracted(r);
  const r1Id = (await historyRows(r))[0].id;
  const c2 = await pmCorrect(r, "backfill", (d) => ({ ...d, legacyNote: "H03 정정#2 보강" }), REASON2, csrf);
  c.add("정정 #2(power-map backfill) 200", c2.status === 200, { status: c2.status, error: c2.json?.error });
  const s2 = await dbExtracted(r);
  const r2Id = (await historyRows(r)).slice(-1)[0].id;
  const c3 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "H03 정정#3 정본" }), REASON2, csrf);
  c.add("정정 #3(reports 정본) 200", c3.res.status === 200, { status: c3.res.status, error: c3.res.json?.error });
  const s3 = await dbExtracted(r);
  const r3Id = (await historyRows(r)).slice(-1)[0].id;
  c.add("교차 저장: 정정#2는 backfill 저장값을 바꿨고(#2 after ≠ #1 after) 정정#3는 정본을 바꿈",
    !sameJson(s2.backfill, s1.backfill) && sameJson(s2.backfill, { ...s2.backfill }) && s2.backfill?.legacyNote === "H03 정정#2 보강",
    { b1: s1.backfill?.legacyNote, b2: s2.backfill?.legacyNote, n3: s3.normal?.legacyNote });

  const rows = (await getReportHistory(id)).json;
  const row1 = historyById(rows, r1Id);
  const row2 = historyById(rows, r2Id);
  const row3 = historyById(rows, r3Id);
  c.add("H-03 reports 이력 GET: 정정#2는 snapshotSource=backfill · afterStored=당시 backfill 저장본 B2 · restorable=false · restoreBlockedReason=SOURCE_MISMATCH",
    row2 && row2.afterStoredBasis === "DIRECT_SNAPSHOT" && row2.snapshotSource === "backfill"
      && sameJson(row2.afterStored, s2.backfill) && row2.restorable === false && row2.restoreBlockedReason === "SOURCE_MISMATCH",
    row2 ? { source: row2.snapshotSource, basis: row2.afterStoredBasis, restorable: row2.restorable, reason: row2.restoreBlockedReason, after: row2.afterStored?.legacyNote } : null);
  c.add("H-03 reports 이력 GET: 정본 정정 #1·#3는 snapshotSource=disclosure · restorable=true",
    row1?.snapshotSource === "disclosure" && row1?.restorable === true && row3?.snapshotSource === "disclosure" && row3?.restorable === true,
    { r1: row1?.snapshotSource, r3: row3?.snapshotSource });

  // 다른 원천(backfill) 정정을 reports(정본) 경로로 복원 시도 → 명시적 거부·무변경
  const ref1 = await reportRestore(id, r2Id, { csrf });
  c.add("H-03 reports 경로로 backfill 이력 복원 → 409 RESTORE_SOURCE_MISMATCH",
    ref1.status === 409 && ref1.json?.code === "RESTORE_SOURCE_MISMATCH",
    { status: ref1.status, code: ref1.json?.code, error: ref1.json?.error });
  const afterRef = await dbExtracted(r);
  c.add("거부 후 정본·사본 무변경", sameJson(afterRef.normal, s3.normal) && sameJson(afterRef.backfill, s3.backfill));
  // power-map disclosure 경로로도 거부
  const ref2 = await pmRestore(r, "disclosure", r2Id, { csrf });
  c.add("H-03 power-map(sourceType=disclosure)로 backfill 이력 복원 → 409 RESTORE_SOURCE_MISMATCH",
    ref2.status === 409 && ref2.json?.code === "RESTORE_SOURCE_MISMATCH", { status: ref2.status, code: ref2.json?.code });
  // 원천이 일치하는 backfill 경로로는 정상 복원
  const ok = await pmRestore(r, "backfill", r2Id, { csrf });
  c.add("H-03 power-map(sourceType=backfill)로 같은 이력 복원 200", ok.status === 200, { status: ok.status, error: ok.json?.error, code: ok.json?.code });
  const afterOk = await dbExtracted(r);
  c.add("H-03 backfill 복원 결과 = 정정#2 직후 backfill 저장본 B2(정확 일치)",
    sameJson(afterOk.backfill, s2.backfill), { backfill: afterOk.backfill, expected: s2.backfill });
  return c.finish();
}

/* ── H-04~07: 이력 199/200/201/250건 경계 ─────────────────────────────────── */
async function boundaryCase(caseId, N, beforeCount, afterCount, csrf) {
  const c = newCase(caseId, "EXT-R4-11", `이력 ${N}건 경계 — 표시 목록·복원 대상 선택이 같은 범위/순서(최초 200건 잘림·id ASC 오해 없음)`);
  const r = nextReceipt();
  const { id } = await seedPair(r, { fundingAmount: 1_000_000_000, legacyNote: "boundary-0" });
  // 정정 대상(target) 앞의 과거 이력(afterCount>0 이면 새 코드 이전의 레거시 초안 이력으로 간주)
  const baseTime = "2099-12-29T09:00:00+09:00";
  if (beforeCount > 0) {
    const last = await insertLegacyChain({ disclosureId: id, receiptNo: r, startValue: null, count: beforeCount, prefix: "boundary", baseTime });
    await setStoredNormal(r, last);
  }
  // 정정 대상: 실제 API 정정(신규 코드면 DIRECT 스냅샷 보존)
  const tgt = await reportCorrect(id, (d) => ({ ...d, legacyNote: "boundary-target-direct" }), REASON, csrf);
  c.add(`정정 대상(target) 200 (선행 이력 ${beforeCount}건)`, tgt.res.status === 200, { status: tgt.res.status, error: tgt.res.json?.error });
  const afterTarget = (await dbExtracted(r)).normal;
  const targetId = Number((await q("SELECT max(id) AS id FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [r])).rows[0].id);
  // target 이후 이력(afterCount건): 레거시 초안 이력(옛 코드가 남긴 것과 같은 모양)을 이어 붙인다
  let lastVal = afterTarget;
  for (let j = 1; j <= afterCount; j += 1) {
    const nextVal = { fundingAmount: 1_000_000_000 + (beforeCount + j + 50) * 1000, legacyNote: `boundary-after-${j}` };
    await insertLegacyRow({
      disclosureId: id, receiptNo: r, prev: lastVal, corr: nextVal,
      reason: `boundary 이후 레거시 이력 ${j}`,
      createdAt: new Date(new Date(baseTime).getTime() + (beforeCount + 10 + j) * 1000).toISOString(),
    });
    lastVal = nextVal;
  }
  await normalizeCreatedAt(r);
  // 경계 이후 다른 경로 변경(현재 저장값 ≠ target 직후 스냅샷)
  const finalStored = { ...clone(lastVal), legacyNote: "boundary-post-change" };
  await setStoredNormal(r, finalStored);
  c.add("사전: target 직후 스냅샷 ≠ 현재 저장값", !sameJson(afterTarget, finalStored), { afterTarget: afterTarget?.legacyNote, final: finalStored?.legacyNote });

  const rows = (await getReportHistory(id)).json;
  const dbRows = await historyRows(r);
  const maxId = dbRows[dbRows.length - 1].id;
  c.add(`H-${caseId.slice(2)} 이력 GET: 최근 ${Math.min(N, 50)}건(전체 ${N}건) · 최신 id=${maxId}가 첫 행`,
    Array.isArray(rows) && rows.length === Math.min(N, 50) && rows[0]?.id === maxId && rows[0]?.afterStoredBasis !== undefined,
    { len: rows?.length, firstId: rows?.[0]?.id, maxId });
  const rowT = historyById(rows, targetId);
  c.add("target 행: basis=DIRECT_SNAPSHOT · afterStored=target 직후 실제값 · restorable=true",
    rowT && rowT.afterStoredBasis === "DIRECT_SNAPSHOT" && sameJson(rowT.afterStored, afterTarget) && rowT.restorable === true,
    rowT ? { basis: rowT.afterStoredBasis, restorable: rowT.restorable, note: rowT.afterStored?.legacyNote } : null);
  // 표시 목록 안의 레거시 이력은 추정 근거로 표시되고 복원 불가
  const legacyDisplayRow = rows.find((x) => x.afterStoredBasis === "NEXT_BEFORE_INFERRED" || x.afterStoredBasis === "CURRENT_INFERRED");
  c.add("표시 목록의 레거시 이력: afterStored=null · 추정 근거(NEXT_BEFORE_INFERRED/CURRENT_INFERRED) · restorable=false",
    Boolean(legacyDisplayRow) && legacyDisplayRow.afterStored === null && legacyDisplayRow.restorable === false
      && legacyDisplayRow.restoreBlockedReason === "INFERRED_BASIS",
    legacyDisplayRow ? { id: legacyDisplayRow.id, basis: legacyDisplayRow.afterStoredBasis, afterStored: legacyDisplayRow.afterStored, restorable: legacyDisplayRow.restorable } : null);
  if (afterCount > 0) {
    const newest = dbRows[dbRows.length - 1];
    const rowNew = historyById(rows, newest.id);
    c.add("최신 행(레거시): basis=CURRENT_INFERRED(뒤 행 없음) · restorable=false",
      rowNew?.afterStoredBasis === "CURRENT_INFERRED" && rowNew?.afterStored === null && rowNew?.restorable === false,
      rowNew ? { id: rowNew.id, basis: rowNew.afterStoredBasis, restorable: rowNew.restorable } : null);
  }
  // target 복원 → target 직후 스냅샷 정확 복원 (최초 200건 제한에 잘리지 않음)
  const res = await reportRestore(id, targetId, { csrf });
  c.add(`target(id=${targetId}) 복원 200 — 최초 200건 제한 밖이어도 찾음`, res.status === 200, { status: res.status, error: res.json?.error, code: res.json?.code });
  const restored = (await dbExtracted(r)).normal;
  c.add("복원 결과 = target 직후 실제값(현재값 boundary-post-change 아님)", sameJson(restored, afterTarget),
    { restored: restored?.legacyNote, expected: afterTarget?.legacyNote });
  // 표시된 레거시 이력 복원은 404(범위 밖)가 아니라 추정 근거 거부
  if (legacyDisplayRow) {
    const legacyRes = await reportRestore(id, legacyDisplayRow.id, { csrf });
    c.add("표시된 레거시 이력 복원 → 409 RESTORE_SNAPSHOT_UNVERIFIED(404 아님)", legacyRes.status === 409 && legacyRes.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED",
      { status: legacyRes.status, code: legacyRes.json?.code });
  }
  return c.finish();
}

/* ── H-08: 동일 createdAt·다른 ID ──────────────────────────────────────────── */
async function h08(csrf) {
  const c = newCase("H-08", "EXT-R4-11", "동일 createdAt·다른 ID — 조회(createdAt DESC, id DESC)와 복원 판정 순서 일치, 동률에서도 스냅샷 정확");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("H08 최초"));
  const outs = [];
  for (let i = 1; i <= 3; i += 1) {
    const res = await reportCorrect(id, (d) => ({ ...d, legacyNote: `H08 정정#${i}` }), i === 1 ? REASON : REASON2, csrf);
    outs.push({ status: res.res.status, stored: (await dbExtracted(r)).normal });
  }
  c.add("정정 #1~3 200", outs.every((o) => o.status === 200), outs.map((o) => o.status));
  const histRows = await historyRows(r);
  const [id1, id2, id3] = histRows.map((x) => x.id);
  // 세 이력 createdAt 동일하게
  await q("UPDATE dart_disclosure_extraction_corrections SET created_at = '2099-12-29T11:00:00+09:00'::timestamptz WHERE receipt_no = $1", [r]);
  const rows = (await getReportHistory(id)).json;
  c.add("GET: 동일 createdAt에서 id DESC 정렬 [id3, id2, id1]",
    rows.length === 3 && rows[0].id === id3 && rows[1].id === id2 && rows[2].id === id1, rows.map((x) => x.id));
  const row1 = historyById(rows, id1);
  c.add("동률 최고령 id1: basis=DIRECT_SNAPSHOT · afterStored=정정#1 직후 실제값 · restorable=true",
    row1?.afterStoredBasis === "DIRECT_SNAPSHOT" && sameJson(row1?.afterStored, outs[0].stored) && row1?.restorable === true,
    row1 ? { basis: row1.afterStoredBasis, note: row1.afterStored?.legacyNote } : null);
  const res = await reportRestore(id, id1, { csrf });
  c.add("동일 createdAt에서 id1 복원 200", res.status === 200, { status: res.status, error: res.json?.error, code: res.json?.code });
  c.add("복원 결과 = 정정#1 직후 스냅샷(정정#3 값 아님)", sameJson((await dbExtracted(r)).normal, outs[0].stored), (await dbExtracted(r)).normal);

  // 같은 created_at의 레거시 이력 2건: id 높은 쪽이 최신(CURRENT_INFERRED), 낮은 쪽은 NEXT_BEFORE_INFERRED(id 높은 쪽 참조)
  const lA = { fundingAmount: 2_000_000_000, legacyNote: "leg-day-0" };
  const lB = { fundingAmount: 2_000_000_000, legacyNote: "leg-day-1" };
  const legLow = await insertLegacyRow({ disclosureId: id, receiptNo: r, prev: lA, corr: lB, reason: "H08 동률 레거시 낮은 id", createdAt: "2099-12-29T12:00:00+09:00" });
  const legHigh = await insertLegacyRow({ disclosureId: id, receiptNo: r, prev: lB, corr: { ...lB, legacyNote: "leg-day-2" }, reason: "H08 동률 레거시 높은 id", createdAt: "2099-12-29T12:00:00+09:00" });
  const rows2 = (await getReportHistory(id)).json;
  const rLow = historyById(rows2, legLow);
  const rHigh = historyById(rows2, legHigh);
  c.add("동률 레거시: 높은 id=최신(CURRENT_INFERRED) · 낮은 id=NEXT_BEFORE_INFERRED(참조=높은 id) — 표시 순서와 동일",
    rows2[0].id === legHigh && rHigh?.afterStoredBasis === "CURRENT_INFERRED" && rLow?.afterStoredBasis === "NEXT_BEFORE_INFERRED"
      && rLow?.inferredReferenceCorrectionId === legHigh && rLow?.afterStored === null && rLow?.restorable === false,
    { first: rows2[0]?.id, high: rHigh?.afterStoredBasis, low: rLow?.afterStoredBasis, ref: rLow?.inferredReferenceCorrectionId });

  // createdAt 순서와 id 순서가 반대인 레거시 2건: 표시 순서(createdAt DESC)를 기준으로 추정 근거를 판정해야 한다
  const invNewByTime = await insertLegacyRow({ disclosureId: id, receiptNo: r, prev: lA, corr: lB, reason: "H08 시각상 최신(id 작음)", createdAt: "2099-12-29T13:00:00+09:00" });
  const invOldByTime = await insertLegacyRow({ disclosureId: id, receiptNo: r, prev: lB, corr: { ...lB, legacyNote: "inv-2" }, reason: "H08 시각상 과거(id 큼)", createdAt: "2099-12-29T12:30:00+09:00" });
  const rows3 = (await getReportHistory(id)).json;
  const rTimeNew = historyById(rows3, invNewByTime);
  const rTimeOld = historyById(rows3, invOldByTime);
  c.add("createdAt↔id 역전 레거시: 시각상 최신(id 작음)=CURRENT_INFERRED · 시각상 과거(id 큼)=NEXT_BEFORE_INFERRED(참조=시각상 최신)",
    rTimeNew?.afterStoredBasis === "CURRENT_INFERRED" && rTimeOld?.afterStoredBasis === "NEXT_BEFORE_INFERRED"
      && rTimeOld?.inferredReferenceCorrectionId === invNewByTime,
    { timeNew: rTimeNew?.afterStoredBasis, timeOld: rTimeOld?.afterStoredBasis, ref: rTimeOld?.inferredReferenceCorrectionId });
  return c.finish();
}

/* ── H-09: 조회 후 다른 관리자 정정 ─────────────────────────────────────────── */
async function h09(csrf) {
  const c = newCase("H-09", "EXT-R4-10/11", "조회 후 다른 관리자 정정 — 스냅샷은 조회 시점·이후 동일하게 직후 실제값으로 고정, 동시 변경은 409로 차단");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("H09 최초"));
  const c1 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "H09 정정#1" }), REASON, csrf);
  c.add("정정 #1 200", c1.res.status === 200);
  const after1 = (await dbExtracted(r)).normal;
  const id1 = (await historyRows(r))[0].id;
  // 조회 시점 스냅샷
  const view1 = await readReportState(id);
  const list1 = (await getReportHistory(id)).json;
  const preview1 = historyById(list1, id1);
  c.add("조회 시점: 정정#1 afterStored=직후 실제값 S1 · basis=DIRECT_SNAPSHOT · restorable=true",
    preview1?.afterStoredBasis === "DIRECT_SNAPSHOT" && sameJson(preview1?.afterStored, after1) && preview1?.restorable === true,
    preview1 ? { basis: preview1.afterStoredBasis, note: preview1.afterStored?.legacyNote } : null);
  // 다른 경로 변경 후 다른 관리자 정정 #2
  const mid = { ...clone(after1), fundingAmount: 12_000_000_000, legacyNote: "H09 중간 재파싱" };
  await setStoredNormal(r, mid);
  const c2 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "H09 정정#2 (다른 관리자)" }), REASON2, csrf);
  c.add("다른 관리자 정정 #2 200", c2.res.status === 200, { status: c2.res.status, error: c2.res.json?.error });
  const after2 = (await dbExtracted(r)).normal;
  const list2 = (await getReportHistory(id)).json;
  const preview2 = historyById(list2, id1);
  c.add("정정 #2 이후 재조회: 정정#1 afterStored 그대로 S1(스냅샷 불변)",
    preview2?.afterStoredBasis === "DIRECT_SNAPSHOT" && sameJson(preview2?.afterStored, after1),
    preview2 ? { note: preview2.afterStored?.legacyNote, funding: preview2.afterStored?.fundingAmount } : null);
  // 조회 시점 버전으로 복원 시도 → 409 conflict, 무변경
  const stale = await reportRestore(id, id1, { state: view1, csrf });
  c.add("조회 시점 초안(이전 버전)으로 복원 시도 → 409 conflict", stale.status === 409 && !stale.json?.code,
    { status: stale.status, error: stale.json?.error });
  c.add("409 후 저장값 무변경(정정#2 결과 유지)", sameJson((await dbExtracted(r)).normal, after2));
  // 최신 버전으로 복원 → 정정#1 직후 스냅샷 S1 정확 복원(정정#2 사이 값 12억으로 해석되지 않음)
  const fresh = await reportRestore(id, id1, { csrf });
  c.add("최신 버전으로 정정#1 복원 200", fresh.status === 200, { status: fresh.status, error: fresh.json?.error, code: fresh.json?.code });
  const restored = (await dbExtracted(r)).normal;
  c.add("복원 결과 = 정정#1 직후 실제값 S1(100억) — 중간 재파싱값 12억 아님", sameJson(restored, after1), restored);
  return c.finish();
}

/* ── H-10: 존재하지 않는 이력 ID ──────────────────────────────────────────── */
async function h10(csrf) {
  const c = newCase("H-10", "EXT-R4-12", "존재하지 않거나 다른 보고서의 이력 ID — 404 명시적 거부·일반 정정 해석 금지·무변경");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("H10 최초"));
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "H10 정정#1" }), REASON, csrf);
  // 다른 보고서의 이력 1건 준비
  const rOther = nextReceipt();
  const other = await seedPair(rOther, baseShape("H10 다른 보고서"));
  await reportCorrect(other.id, (d) => ({ ...d, legacyNote: "H10 다른 보고서 정정" }), REASON, csrf);
  const otherHist = await historyRows(rOther);
  const otherId = otherHist[0].id;

  const snapBefore = await dbExtracted(r);
  const histBefore = await historyRows(r);
  const st = await readReportState(id);
  const baseBody = (rid) => ({
    previousExtracted: clone(st.display), previousVersion: clone(st.version),
    extracted: { ...clone(st.display), legacyNote: "H10 일반 정정으로 새면 안 됨" },
    restoreCorrectionId: rid, reason: REASON3,
  });
  const res1 = await postReport(id, baseBody(999999999), csrf);
  c.add("없는 이력 ID 999999999 → 404 RESTORE_CORRECTION_NOT_FOUND",
    res1.status === 404 && res1.json?.code === "RESTORE_CORRECTION_NOT_FOUND", { status: res1.status, code: res1.json?.code, error: res1.json?.error });
  const res2 = await postReport(id, baseBody(otherId), csrf);
  c.add("다른 보고서의 이력 ID → 404 RESTORE_CORRECTION_NOT_FOUND(교차 적용 금지)",
    res2.status === 404 && res2.json?.code === "RESTORE_CORRECTION_NOT_FOUND", { status: res2.status, code: res2.json?.code });
  const res3 = await postReport(id, baseBody(-7), csrf);
  c.add("음수 ID -7 → 400 INVALID_RESTORE_CORRECTION_ID",
    res3.status === 400 && res3.json?.code === "INVALID_RESTORE_CORRECTION_ID", { status: res3.status, code: res3.json?.code });
  const snapAfter = await dbExtracted(r);
  const histAfter = await historyRows(r);
  c.add("거부 후 정본 extracted·이력 행 수/내용 완전 무변경(일반 정정 미적용)",
    sameJson(snapAfter.normal, snapBefore.normal) && sameJson(histAfter, histBefore),
    { histBefore: histBefore.length, histAfter: histAfter.length });
  const otherAfter = await dbExtracted(rOther);
  c.add("다른 보고서도 무변경", otherAfter.normal?.legacyNote === "H10 다른 보고서 정정", otherAfter.normal);
  return c.finish();
}

/* ── H-11: 복원 ID 타입 오류 ──────────────────────────────────────────────── */
async function h11(csrf) {
  const c = newCase("H-11", "EXT-R4-12", "복원 ID 타입 오류 — 일반 정정으로 해석되지 않고 400 명시적 거부·무변경(미제공만 일반 정정)");
  const r = nextReceipt();
  const { id } = await seedPair(r, baseShape("H11 최초"));
  await reportCorrect(id, (d) => ({ ...d, legacyNote: "H11 정정#1" }), REASON, csrf);
  const snap0 = await dbExtracted(r);
  const hist0 = await historyRows(r);
  const st = await readReportState(id);
  const badValues = [
    ["string '1'", "1"],
    ["string '#1'", "#1"],
    ["float 1.5", 1.5],
    ["null", null],
    ["true", true],
    ["object {}", {}],
    ["array [1]", [1]],
    ["zero", 0],
    ["negative", -5],
    ["unsafe 9007199254740993", 9007199254740993],
    ["string 'null'", "null"],
  ];
  const results = [];
  for (const [label, value] of badValues) {
    const body = {
      previousExtracted: clone(st.display), previousVersion: clone(st.version),
      extracted: { ...clone(st.display), legacyNote: `H11 타입오류 ${label} — 적용되면 안 됨` },
      restoreCorrectionId: value, reason: REASON3,
    };
    const res = await postReport(id, body, csrf);
    results.push({ label, status: res.status, code: res.json?.code, error: (res.json?.error ?? "").slice(0, 60) });
  }
  const allRejected = results.every((x) => x.status === 400 && x.code === "INVALID_RESTORE_CORRECTION_ID");
  c.add("타입 오류 11종 전부 400 INVALID_RESTORE_CORRECTION_ID", allRejected, results);
  const snap1 = await dbExtracted(r);
  const hist1 = await historyRows(r);
  c.add("타입 오류 거부 후 정본·이력 무변경(일반 정정으로 떨어지지 않음)",
    sameJson(snap1.normal, snap0.normal) && sameJson(hist1, hist0), { history: hist1.length });

  // power-map 경로도 동일 계약
  const r2 = nextReceipt();
  const S0 = baseShape("H11 pm 최초");
  await seedPair(r2, S0, { ...S0, siblingOnlyField: "keep" });
  const pmSnap0 = await dbExtracted(r2);
  const srcBack = await getPmSource(r2, "backfill");
  const pmBad = await postPm(r2, "backfill", {
    previousExtracted: clone(srcBack.json.extracted), previousVersion: clone(srcBack.json.extracted),
    extracted: { ...clone(srcBack.json.extracted), legacyNote: "H11 pm 타입오류 — 적용되면 안 됨" },
    restoreCorrectionId: "5", reason: REASON3,
  }, csrf);
  c.add("power-map(backfill) restoreCorrectionId 문자열 → 400 INVALID_RESTORE_CORRECTION_ID",
    pmBad.status === 400 && pmBad.json?.code === "INVALID_RESTORE_CORRECTION_ID", { status: pmBad.status, code: pmBad.json?.code });
  const pmSnap1 = await dbExtracted(r2);
  c.add("power-map 타입 오류 후 정본·사본·이력 무변경",
    sameJson(pmSnap1.normal, pmSnap0.normal) && sameJson(pmSnap1.backfill, pmSnap0.backfill) && (await historyRows(r2)).length === 0);

  // restoreCorrectionId 미제공 → 기존 일반 정정 경로는 그대로 동작
  const normalRes = await reportCorrect(id, (d) => ({ ...d, legacyNote: "H11 일반 정정(미제공)" }), REASON2, csrf);
  c.add("restoreCorrectionId 미제공 → 일반 정정 200(기존 계약 유지)", normalRes.res.status === 200,
    { status: normalRes.res.status, error: normalRes.res.json?.error });
  c.add("일반 정정 후 저장값 반영·이력 2건", (await dbExtracted(r)).normal?.legacyNote === "H11 일반 정정(미제공)" && (await historyRows(r)).length === 2);
  return c.finish();
}

/* ── H-12: 추정 근거만 있는 이력의 복원 거부 ──────────────────────────────── */
async function h12(csrf) {
  const c = newCase("H-12", "EXT-R4-10", "추정 근거만 있는 이력(레거시) — afterStored=null·basis=추정 표기, 복원은 409 명시적 거부·무변경");
  const r = nextReceipt();
  const { id } = await seedPair(r, { fundingAmount: 1_000_000_000, legacyNote: "legacy-v0" });
  const v1 = { fundingAmount: 1_100_000_000, legacyNote: "legacy-v1" };
  const v2 = { fundingAmount: 1_200_000_000, legacyNote: "legacy-v2" };
  const draft2 = { fundingAmount: 1_250_000_000, legacyNote: "legacy-draft2" };
  const cur = { fundingAmount: 1_300_000_000, legacyNote: "legacy-current" };
  const id1 = await insertLegacyRow({ disclosureId: id, receiptNo: r, prev: { fundingAmount: 1_000_000_000, legacyNote: "legacy-v0" }, corr: v1, reason: "H12 레거시 정정#1" });
  const id2 = await insertLegacyRow({ disclosureId: id, receiptNo: r, prev: v1, corr: v2, reason: "H12 레거시 정정#2" });
  const id3 = await insertLegacyRow({ disclosureId: id, receiptNo: r, prev: v2, corr: draft2, reason: "H12 레거시 정정#3(최신)" });
  await normalizeCreatedAt(r);
  await setStoredNormal(r, cur);

  const rows = (await getReportHistory(id)).json;
  const r1 = historyById(rows, id1);
  const r2 = historyById(rows, id2);
  const r3 = historyById(rows, id3);
  c.add("H-12 이력 GET: 레거시 3건 모두 afterStored=null · restorable=false · restoreBlockedReason=INFERRED_BASIS",
    [r1, r2, r3].every((x) => x && x.afterStored === null && x.restorable === false && x.restoreBlockedReason === "INFERRED_BASIS"),
    [r1, r2, r3].map((x) => x && ({ id: x.id, basis: x.afterStoredBasis, after: x.afterStored, restorable: x.restorable })));
  c.add("H-12 근거 구분: 최신=#3 CURRENT_INFERRED · #1·#2 NEXT_BEFORE_INFERRED(참조 다음 행 id)",
    r3?.afterStoredBasis === "CURRENT_INFERRED" && r1?.afterStoredBasis === "NEXT_BEFORE_INFERRED" && r2?.afterStoredBasis === "NEXT_BEFORE_INFERRED"
      && r1?.inferredReferenceCorrectionId === id2 && r2?.inferredReferenceCorrectionId === id3,
    { r1: r1?.afterStoredBasis, r2: r2?.afterStoredBasis, r3: r3?.afterStoredBasis });
  c.add("H-12 추정값을 afterStored로 가장하지 않음(레거시 correctedExtracted=submittedDraft 유지)",
    sameJson(r1?.submittedDraft, v1) && sameJson(r3?.submittedDraft, draft2) && r3?.afterStored === null);

  const snapBefore = await dbExtracted(r);
  const histBefore = await historyRows(r);
  const res1 = await reportRestore(id, id1, { csrf });
  c.add("H-12 레거시 #1 복원 → 409 RESTORE_SNAPSHOT_UNVERIFIED(추정 근거: 다음 정정 직전 값)",
    res1.status === 409 && res1.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && res1.json?.afterStoredBasis === "NEXT_BEFORE_INFERRED",
    { status: res1.status, code: res1.json?.code, basis: res1.json?.afterStoredBasis, error: res1.json?.error });
  const res3 = await reportRestore(id, id3, { csrf });
  c.add("H-12 레거시 최신 #3 복원 → 409 RESTORE_SNAPSHOT_UNVERIFIED(추정 근거: 현재 저장값)",
    res3.status === 409 && res3.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && res3.json?.afterStoredBasis === "CURRENT_INFERRED",
    { status: res3.status, code: res3.json?.code, basis: res3.json?.afterStoredBasis });
  c.add("H-12 거부 후 정본·이력 무변경", sameJson((await dbExtracted(r)).normal, snapBefore.normal) && sameJson(await historyRows(r), histBefore));

  // 깨진 봉투(버전 2 표식이 있으나 afterStored 비객체) → UNVERIFIED로 표시·복원 거부
  const malformed = {
    __d03CorrectionHistory: 2, submittedDraft: { legacyNote: "broken-draft" }, afterStored: "not-an-object",
    source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
  };
  await q(
    `INSERT INTO dart_disclosure_extraction_corrections (disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at)
     VALUES ($1, $2, $3::jsonb, $4::jsonb, 'H12 깨진 봉투', '2099-12-29T10:30:00+09:00') RETURNING id`,
    [id, r, JSON.stringify(cur), JSON.stringify(malformed)],
  );
  const hist4 = await historyRows(r);
  const badId = hist4[hist4.length - 1].id;
  const rows4 = (await getReportHistory(id)).json;
  const rBad = historyById(rows4, badId);
  c.add("H-12 깨진 봉투: basis=UNVERIFIED · afterStored=null · restorable=false · restoreBlockedReason=UNVERIFIED_BASIS",
    rBad?.afterStoredBasis === "UNVERIFIED" && rBad?.afterStored === null && rBad?.restorable === false && rBad?.restoreBlockedReason === "UNVERIFIED_BASIS",
    rBad ? { basis: rBad.afterStoredBasis, restorable: rBad.restorable, reason: rBad.restoreBlockedReason } : null);
  const resBad = await reportRestore(id, badId, { csrf });
  c.add("H-12 깨진 봉투 복원 → 409 RESTORE_SNAPSHOT_UNVERIFIED", resBad.status === 409 && resBad.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED",
    { status: resBad.status, code: resBad.json?.code });
  return c.finish();
}

/* ── H-13: 정상 직접 스냅샷의 완전 복원 ──────────────────────────────────── */
async function h13(csrf) {
  const c = newCase("H-13", "EXT-R4-10", "정상 직접 스냅샷의 완전 복원 — 표시에서 숨겨진 저장값(하한 9000)까지 직후 저장본 그대로 복원");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 100_000_000_000,
    conversionPrice: 5_000,
    lowestAdjustmentPrice: 9_000,
    legacyNote: "H13 최초",
    recipientDetails: [{ name: "복구투자조합", investmentAmount: 100_000_000_000, investmentRatio: 100 }],
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" }, { marketCap: 1_000_000_000_000 });
  const st0 = await readReportState(id);
  c.add("사전: 시총 1조 → 표시 marketCapRatio 10·lowestAdjustmentPrice null(9000>5000)", st0.display.marketCapRatio === 10 && st0.display.lowestAdjustmentPrice === null);
  const c1 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "H13 1차 비금액 정정" }), REASON, csrf);
  c.add("정정 #1(비금액) 200", c1.res.status === 200, { status: c1.res.status, error: c1.res.json?.error });
  const S1 = clone((await dbExtracted(r)).normal);
  c.add("정정 #1 직후 저장 S1: 하한 9000 보존·파생 marketCapRatio 미저장", S1?.lowestAdjustmentPrice === 9_000 && !has(S1, "marketCapRatio") && S1?.legacyNote === "H13 1차 비금액 정정", S1);
  const id1 = (await historyRows(r))[0].id;
  const rows1 = (await getReportHistory(id)).json;
  const row1 = historyById(rows1, id1);
  c.add("H-13 이력 GET: basis=DIRECT_SNAPSHOT · afterStored=S1(하한 9000·초안 아님) · restorable=true",
    row1?.afterStoredBasis === "DIRECT_SNAPSHOT" && sameJson(row1?.afterStored, S1) && row1?.restorable === true && row1?.submittedDraft?.lowestAdjustmentPrice === null,
    row1 ? { basis: row1.afterStoredBasis, afterLowest: row1.afterStored?.lowestAdjustmentPrice, draftLowest: row1.submittedDraft?.lowestAdjustmentPrice } : null);

  const c2 = await reportCorrect(id, (d) => ({ ...d, lowestAdjustmentPrice: 3_000 }), REASON2, csrf);
  c.add("정정 #2(하한 3000 실제 변경) 200", c2.res.status === 200, { status: c2.res.status, error: c2.res.json?.error });
  const S2 = clone((await dbExtracted(r)).normal);
  c.add("정정 #2 저장 S2: 하한 3000", S2?.lowestAdjustmentPrice === 3_000 && S2?.legacyNote === "H13 1차 비금액 정정", S2);

  const res = await reportRestore(id, id1, { csrf });
  c.add("H-13 정정 #1 복원 200", res.status === 200, { status: res.status, error: res.json?.error, code: res.json?.code });
  const db3 = await dbExtracted(r);
  c.add("H-13 정본 = S1과 정확 일치(하한 9000·marketCapRatio 키 없음·legacyNote 1차) — 완전 복원",
    sameJson(db3.normal, S1) && db3.normal?.lowestAdjustmentPrice === 9_000 && !has(db3.normal, "marketCapRatio"), db3.normal);
  c.add("H-13 사본: 하한 9000·legacyNote 1차·siblingOnlyField 유지·marketCapRatio 없음",
    db3.backfill?.lowestAdjustmentPrice === 9_000 && db3.backfill?.legacyNote === "H13 1차 비금액 정정" && db3.backfill?.siblingOnlyField === "keep" && !has(db3.backfill, "marketCapRatio"), db3.backfill);
  const hist3 = await historyRows(r);
  const row3Raw = hist3[hist3.length - 1];
  const rows3 = (await getReportHistory(id)).json;
  const row3 = historyById(rows3, row3Raw.id);
  c.add("복원 이력 3건째: previous=복원 전 저장본 S2 · 봉투 operation=RESTORE · restoreOfCorrectionId=정정#1 · afterStored=복원 직후 실제 저장본",
    sameJson(row3Raw.previous_extracted, S2) && row3?.afterStoredBasis === "DIRECT_SNAPSHOT" && row3?.restorationOperation === "RESTORE"
      && row3?.restoreOfCorrectionId === id1 && sameJson(row3?.afterStored, db3.normal),
    row3 ? { op: row3.restorationOperation, of: row3.restoreOfCorrectionId, basis: row3.afterStoredBasis } : null);
  addRowEnvelopeCheck(c, row3Raw);
  const after = await readReportState(id);
  c.add("복원 후 GET: 저장 버전=S1 · 표시 비율은 새 기준 파생·하한 표시 null(9000>5000)", sameJson(after.version, S1) && after.display.lowestAdjustmentPrice === null);
  return c.finish();
}

function addRowEnvelopeCheck(c, rawRow) {
  const env = rawRow?.corrected_extracted;
  c.add("H-13 DB corrected_extracted = 버전 봉투(제출 초안·직후 스냅샷·원천 분리 보존)",
    Boolean(env) && env.__d03CorrectionHistory === 2 && typeof env.afterStored === "object" && env.afterStored !== null
      && typeof env.submittedDraft === "object" && env.source === "disclosure" && env.operation === "RESTORE",
    env ? { keys: Object.keys(env), source: env.source, op: env.operation } : null);
}

/* ── H-14: 복원 실패 후 정본·사본·이력 무변경 ─────────────────────────────── */
async function h14(csrf) {
  const c = newCase("H-14", "EXT-R4-10~12", "복원 실패 후 정본·사본·이력 무변경 — 여러 실패 경로 전후 상태 완전 일치");
  const r = nextReceipt();
  const S0 = baseShape("H14 최초");
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const c1 = await reportCorrect(id, (d) => ({ ...d, legacyNote: "H14 정정#1" }), REASON, csrf);
  c.add("정정 #1 200", c1.res.status === 200, { status: c1.res.status, error: c1.res.json?.error });
  const after1 = await dbExtracted(r);
  const id1 = (await historyRows(r))[0].id;

  const stateSnapshot = async () => ({
    normal: (await dbExtracted(r)).normal,
    backfill: (await dbExtracted(r)).backfill,
    history: await historyRows(r),
  });
  const sameState = (a, b) => sameJson(a.normal, b.normal) && sameJson(a.backfill, b.backfill) && sameJson(a.history, b.history);

  // (a) 타입 오류
  let state = await stateSnapshot();
  const st = await readReportState(id);
  const badType = await postReport(id, {
    previousExtracted: clone(st.display), previousVersion: clone(st.version),
    extracted: { ...clone(st.display), legacyNote: "H14 타입오류" }, restoreCorrectionId: "abc", reason: REASON3,
  }, csrf);
  c.add("(a) 타입 오류 → 400 INVALID_RESTORE_CORRECTION_ID · 무변경",
    badType.status === 400 && badType.json?.code === "INVALID_RESTORE_CORRECTION_ID" && sameState(state, await stateSnapshot()),
    { status: badType.status, code: badType.json?.code });
  // (b) 존재하지 않는 ID
  const notFound = await reportRestore(id, 987654321, { csrf });
  c.add("(b) 없는 이력 ID → 404 RESTORE_CORRECTION_NOT_FOUND · 무변경",
    notFound.status === 404 && notFound.json?.code === "RESTORE_CORRECTION_NOT_FOUND" && sameState(state, await stateSnapshot()));
  // (c) 추정 근거(레거시) 거부
  const legId = await insertLegacyRow({ disclosureId: id, receiptNo: r, prev: after1.normal, corr: { ...after1.normal, legacyNote: "H14 legacy draft" }, reason: "H14 레거시 이력" });
  state = await stateSnapshot();
  const unver = await reportRestore(id, legId, { csrf });
  c.add("(c) 레거시(추정 근거) → 409 RESTORE_SNAPSHOT_UNVERIFIED · 무변경",
    unver.status === 409 && unver.json?.code === "RESTORE_SNAPSHOT_UNVERIFIED" && sameState(state, await stateSnapshot()));
  // (d) 원천 불일치 (backfill 이력 → reports 정본 경로)
  const pb = await pmCorrect(r, "backfill", (d) => ({ ...d, legacyNote: "H14 backfill 정정#2" }), REASON2, csrf);
  c.add("(d) 사전: backfill 정정 200", pb.status === 200, { status: pb.status, error: pb.json?.error });
  state = await stateSnapshot();
  const pbId = state.history[state.history.length - 1].id;
  const mism = await reportRestore(id, pbId, { csrf });
  c.add("(d) 원천 불일치 → 409 RESTORE_SOURCE_MISMATCH · 무변경",
    mism.status === 409 && mism.json?.code === "RESTORE_SOURCE_MISMATCH" && sameState(state, await stateSnapshot()));
  // (e) 오래된 버전(동시 변경)
  const staleState = await readReportState(id);
  await setStoredNormal(r, { ...clone((await dbExtracted(r)).normal), legacyNote: "H14 동시 변경" });
  state = await stateSnapshot();
  const stale = await reportRestore(id, id1, { state: staleState, csrf });
  c.add("(e) 버전 불일치 → 409 conflict · 무변경", stale.status === 409 && !stale.json?.code && sameState(state, await stateSnapshot()),
    { status: stale.status, error: stale.json?.error });
  // (f) 현재 저장본과 같은 스냅샷 → 400 RESTORE_NO_CHANGE · 무변경
  //     현재 backfill 이력을 power-map(backfill)으로 다시 복원(현재 backfill == 그 직후 스냅샷)
  const pmState = await getPmSource(r, "backfill");
  const pmBody = {
    previousExtracted: clone(pmState.json.extracted), previousVersion: clone(pmState.json.extracted),
    extracted: clone(pmState.json.extracted), restoreCorrectionId: pbId, reason: REASON3,
  };
  const noChange = await postPm(r, "backfill", pmBody, csrf);
  c.add("(f) 현재 저장본과 같음 → 400 RESTORE_NO_CHANGE · 무변경",
    noChange.status === 400 && noChange.json?.code === "RESTORE_NO_CHANGE" && sameState(state, await stateSnapshot()),
    { status: noChange.status, code: noChange.json?.code, error: noChange.json?.error });
  // (g) power-map 원천 불일치(disclosure 경로로 backfill 이력) → 409 · 무변경
  const pmMism = await pmRestore(r, "disclosure", pbId, { csrf });
  c.add("(g) power-map disclosure 경로로 backfill 이력 → 409 RESTORE_SOURCE_MISMATCH · 무변경",
    pmMism.status === 409 && pmMism.json?.code === "RESTORE_SOURCE_MISMATCH" && sameState(state, await stateSnapshot()));

  // 정상 복원이 여전히 가능(실패들이 상태를 망가뜨리지 않음)
  const ok = await reportRestore(id, id1, { csrf });
  c.add("(h) 실패 경로 후 정상 복원 #1 200 · 정본=정정#1 직후 스냅샷", ok.status === 200 && sameJson((await dbExtracted(r)).normal, after1.normal),
    { status: ok.status, error: ok.json?.error });
  // (i) 성공한 복원을 같은 스냅샷으로 다시 복원 → 현재 저장본과 같아 400 RESTORE_NO_CHANGE · 무변경
  state = await stateSnapshot();
  const again = await reportRestore(id, id1, { csrf });
  c.add("(i) 동일 스냅샷 재복원 → 400 RESTORE_NO_CHANGE · 무변경",
    again.status === 400 && again.json?.code === "RESTORE_NO_CHANGE" && sameState(state, await stateSnapshot()),
    { status: again.status, code: again.json?.code });
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r5c-csrf', $2)",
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
    const fns = [
      h01, h02, h03,
      (tok) => boundaryCase("H-04", 199, 198, 0, tok),
      (tok) => boundaryCase("H-05", 200, 199, 0, tok),
      (tok) => boundaryCase("H-06", 201, 199, 1, tok),
      (tok) => boundaryCase("H-07", 250, 200, 49, tok),
      h08, h09, h10, h11, h12, h13, h14,
    ];
    for (const fn of fns) {
      try {
        await fn(csrfToken);
      } catch (error) {
        let c = cases[cases.length - 1];
        if (!c) { c = newCase("H-XX", "EXEC", "case execution"); }
        c.add("case execution", false, String((error && error.stack) || error).slice(0, 1200));
        c.pass = false;
      }
      const c = cases[cases.length - 1];
      console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId} [${c.group}] ${c.title}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass)).slice(0, 1400)}`));
    }
    const summary = {
      phase: PHASE, tag: TAG, tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length,
      pass: cases.filter((c) => c.pass).length,
      fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
    };
    writeFileSync(`${OUT_DIR}/r5c-h.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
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
  try { writeFileSync(`${OUT_DIR}/r5c-h.json`, JSON.stringify({ summary: { phase: PHASE, error: String((error && error.stack) || error) }, cases }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
