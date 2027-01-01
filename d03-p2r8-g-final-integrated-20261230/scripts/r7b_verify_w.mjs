// D-03 R4-B — W-01~14 (EXT-R3-06~09) verification.
// Real isolated PG18.7 (127.0.0.1:55447) + real HTTP (dist/app.mjs), loopback only, egress preload guard.
// Same script is run against the R3-G baseline build (phase=pre) and the R4-B build (phase=post).
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const PHASE = process.env.R4B_PHASE || process.env.R3B_PHASE || "post";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;

const TOKEN = "r4b-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 사 검증 법인";
const STOCK = "654322";
const REPORT_DATE = "2099-12-29";
const REASON = "R4-B 검증용 정정 사유 — 원문 대조 확인";
const REASON2 = "R4-B 검증용 두 번째 정정 사유 — 원문 대조 확인";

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
    "SELECT id, previous_extracted, corrected_extracted, reason FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY id",
    [receiptNo],
  )).rows.map((r) => ({ id: r.id, previousExtracted: r.previous_extracted, correctedExtracted: r.corrected_extracted, reason: r.reason }));
}
async function setStoredNormal(receiptNo, value) {
  await q("UPDATE dart_disclosures SET extracted = $2::jsonb WHERE receipt_no = $1", [receiptNo, JSON.stringify(value)]);
}
async function setMarketCap(receiptNo, value) {
  await q("UPDATE dart_disclosures SET market_cap = $2 WHERE receipt_no = $1", [receiptNo, value]);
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

/** 신규 편집기 요청 모양: previousExtracted = 화면이 본 표시 초안, previousVersion = 저장 원본 버전(extractionVersion). */
function newClientBody(displayJson, extractionVersion, mutate, reason = REASON) {
  const base = clone(displayJson);
  const draft = mutate(clone(base));
  return { previousExtracted: base, previousVersion: clone(extractionVersion), extracted: draft, reason };
}

/** 상세 GET 응답에서 표시 초안·저장 원본 버전을 꺼낸다. */
async function readReportState(id) {
  const got = await getReport(id);
  if (got.status !== 200) throw new Error(`GET report ${id} failed: ${got.status} ${got.text.slice(0, 200)}`);
  return { display: got.json.extracted, version: got.json.extractionVersion, json: got.json };
}

const legacyBase = () => ({
  fundingAmount: 2_000_000_000,
  legacyNote: "과거 노트",
  recipientDetails: [{ name: "레거시투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100, relationship: "계열회사" }],
});

/* ── W-01: 객체 배열 A/B 순서 교환 — 각 객체 원본 금융정보 보존 ─────────────── */
async function w01(csrf) {
  const c = newCase("W-01", "EXT-R3-06", "객체 배열 순서 교환 — 각 객체의 원본 금융정보(표시에서 숨겨진 값 포함) 소유자 보존");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    outstandingBonds: [
      { round: "1회차", balance: 9_000_000, conversionPrice: 1_000, convertibleShares: 9_000, lowestAdjustmentPrice: 9_000_000 },
      { round: "2회차", balance: 8_000_000, conversionPrice: 500, convertibleShares: 16_000, lowestAdjustmentPrice: 1_000_000 },
    ],
    recipientDetails: [{ name: "순서투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100 }],
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const { display, version } = await readReportState(id);
  c.add("사전: 표시 정규화가 각 사채의 lowestAdjustmentPrice(불가능 하한)를 null로 숨김",
    display.outstandingBonds[0].lowestAdjustmentPrice === null && display.outstandingBonds[1].lowestAdjustmentPrice === null
    && version.outstandingBonds[0].lowestAdjustmentPrice === 9_000_000 && version.outstandingBonds[1].lowestAdjustmentPrice === 1_000_000,
    { display: display.outstandingBonds, version: version.outstandingBonds });
  const body = newClientBody(display, version, (d) => {
    d.outstandingBonds = [d.outstandingBonds[1], d.outstandingBonds[0]]; // 순서만 교환
    return d;
  });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const byRound = (arr) => Object.fromEntries((arr || []).map((row) => [row.round, row]));
  const n = byRound(db.normal.outstandingBonds);
  c.add("정본: 순서 교환 후에도 1회차=원본 9,000,000 · 2회차=원본 1,000,000 (소유자 교환 0건)",
    n["1회차"]?.lowestAdjustmentPrice === 9_000_000 && n["1회차"]?.balance === 9_000_000
    && n["2회차"]?.lowestAdjustmentPrice === 1_000_000 && n["2회차"]?.balance === 8_000_000, db.normal.outstandingBonds);
  const s = byRound(db.backfill.outstandingBonds);
  c.add("사본: 순서 교환 후에도 각 회차 원본 보존·siblingOnlyField 유지",
    s["1회차"]?.lowestAdjustmentPrice === 9_000_000 && s["2회차"]?.lowestAdjustmentPrice === 1_000_000 && db.backfill.siblingOnlyField === "keep",
    db.backfill);
  return c.finish();
}

/* ── W-02: A 삭제·C 추가·길이 동일 — 신규 C에 A 원본 정보 상속 금지 ────────── */
async function w02(csrf) {
  const c = newCase("W-02", "EXT-R3-06", "A 삭제·C 신규 추가(길이 동일) — 신규 C에 기존 A의 숨겨진 원본값 상속 금지");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    outstandingBonds: [
      { round: "A회차", balance: 9_000_000, conversionPrice: 1_000, convertibleShares: 9_000, lowestAdjustmentPrice: 9_000_000 },
      { round: "B회차", balance: 8_000_000, conversionPrice: 800, convertibleShares: 10_000, lowestAdjustmentPrice: 800_000 },
    ],
    recipientDetails: [{ name: "삭제추가투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100 }],
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const { display, version } = await readReportState(id);
  // 사용자: A회차 행 삭제, 같은 자리(맨 앞)에 C회차 신규 입력(표시 정규화 필드 null 포함)
  const body = newClientBody(display, version, (d) => {
    d.outstandingBonds = [
      { round: "C회차", balance: 7_000_000, conversionPrice: 700, convertibleShares: 10_000, lowestAdjustmentPrice: null },
      d.outstandingBonds[1],
    ];
    return d;
  });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const cRow = (db.normal.outstandingBonds || []).find((row) => row.round === "C회차");
  const bRow = (db.normal.outstandingBonds || []).find((row) => row.round === "B회차");
  c.add("정본: 신규 C회차에 A회차 원본(9,000,000 하한·9,000,000 잔액) 미상속 — C 입력값 그대로(lowest null)",
    cRow && cRow.balance === 7_000_000 && cRow.lowestAdjustmentPrice === null && cRow.lowestAdjustmentPrice !== 9_000_000,
    db.normal.outstandingBonds);
  c.add("정본: B회차 원본 보존(하한 800,000·잔액 8,000,000)", bRow?.lowestAdjustmentPrice === 800_000 && bRow?.balance === 8_000_000, bRow);
  const sC = (db.backfill.outstandingBonds || []).find((row) => row.round === "C회차");
  const sB = (db.backfill.outstandingBonds || []).find((row) => row.round === "B회차");
  c.add("사본: 신규 C회차 상속 0건·B회차 보존·siblingOnlyField 유지",
    sC && sC.lowestAdjustmentPrice === null && sC.balance === 7_000_000 && sB?.lowestAdjustmentPrice === 800_000 && db.backfill.siblingOnlyField === "keep",
    db.backfill);
  return c.finish();
}

/* ── W-03: 배열 마지막에 신규 행 추가 — 기존 정규화 원본 보존 ───────────────── */
async function w03(csrf) {
  const c = newCase("W-03", "EXT-R3-06", "배열 마지막에 신규 행 추가(길이 1→2) — 기존 행의 정규화 원본 보존");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    outstandingBonds: [
      { round: "1회차", balance: 9_000_000, conversionPrice: 1_000, convertibleShares: 9_000, lowestAdjustmentPrice: 9_000_000 },
    ],
    recipientDetails: [{ name: "추가투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100 }],
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => {
    d.outstandingBonds = [
      d.outstandingBonds[0],
      { round: "C회차", balance: 5_000_000, conversionPrice: 1_000, convertibleShares: 5_000, lowestAdjustmentPrice: null },
    ];
    return d;
  });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const n = db.normal.outstandingBonds || [];
  c.add("정본: 기존 1회차 원본(하한 9,000,000) 보존 + 신규 C회차 추가(하한 null)",
    n.length === 2 && n[0]?.round === "1회차" && n[0]?.lowestAdjustmentPrice === 9_000_000
    && n[1]?.round === "C회차" && n[1]?.lowestAdjustmentPrice === null, n);
  const s = db.backfill.outstandingBonds || [];
  c.add("사본: 기존 1회차 원본 보존 + C회차 추가 + siblingOnlyField 유지",
    s.length === 2 && s.find((row) => row.round === "1회차")?.lowestAdjustmentPrice === 9_000_000
    && s.find((row) => row.round === "C회차")?.lowestAdjustmentPrice === null && db.backfill.siblingOnlyField === "keep", db.backfill);
  return c.finish();
}

/* ── W-04: 배열 중간 행 삭제 — 다른 원소 원본 유지 ─────────────────────────── */
async function w04(csrf) {
  const c = newCase("W-04", "EXT-R3-06", "배열 중간 행 삭제(길이 3→2) — 남은 원소의 원본 유지");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    outstandingBonds: [
      { round: "1회차", balance: 9_000_000, conversionPrice: 1_000, convertibleShares: 9_000, lowestAdjustmentPrice: 9_000_000 },
      { round: "2회차", balance: 8_000_000, conversionPrice: 800, convertibleShares: 10_000, lowestAdjustmentPrice: 800_000 },
      { round: "3회차", balance: 7_000_000, conversionPrice: 700, convertibleShares: 10_000, lowestAdjustmentPrice: 700_000 },
    ],
    recipientDetails: [{ name: "중간삭제투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100 }],
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => {
    d.outstandingBonds = [d.outstandingBonds[0], d.outstandingBonds[2]]; // 중간 2회차 삭제
    return d;
  });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const n = db.normal.outstandingBonds || [];
  c.add("정본: 삭제 후 2행 — 1회차 원본 9,000,000 · 3회차 원본 700,000 보존 · 2회차 없음",
    n.length === 2 && n.every((row) => row.round !== "2회차")
    && n.find((row) => row.round === "1회차")?.lowestAdjustmentPrice === 9_000_000
    && n.find((row) => row.round === "3회차")?.lowestAdjustmentPrice === 700_000, n);
  const s = db.backfill.outstandingBonds || [];
  c.add("사본: 남은 행 원본 유지·2회차 없음·siblingOnlyField 유지",
    s.length === 2 && s.every((row) => row.round !== "2회차")
    && s.find((row) => row.round === "1회차")?.lowestAdjustmentPrice === 9_000_000
    && s.find((row) => row.round === "3회차")?.lowestAdjustmentPrice === 700_000
    && db.backfill.siblingOnlyField === "keep", db.backfill);
  return c.finish();
}

/* ── W-05: 같은 이름·다른 물리 키 — 별도 대상자 유지 ───────────────────────── */
async function w05(csrf) {
  const c = newCase("W-05", "EXT-R3-08", "같은 이름·다른 물리 키(allocationRowKey) — 별도 대상자 유지·사본 출처 혼합 0건");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    recipientDetails: [
      { name: "동명투자조합", allocationRowKey: "ROW-1", investmentAmount: 100_000_000, investmentRatio: 5 },
      { name: "동명투자조합", allocationRowKey: "ROW-2", investmentAmount: 200_000_000, investmentRatio: 10 },
    ],
  };
  const sibling = {
    ...clone(S0),
    siblingOnlyField: "keep",
    recipientDetails: [
      { ...S0.recipientDetails[0], identityEvidence: { source: "ROW-1 근거" } },
      { ...S0.recipientDetails[1], identityEvidence: { source: "ROW-2 근거" } },
    ],
  };
  const { id } = await seedPair(r, S0, sibling);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => {
    d.recipientDetails[0].investmentAmount = 150_000_000; // ROW-1만 변경
    return d;
  });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const n = db.normal.recipientDetails || [];
  const n1 = n.find((row) => row.allocationRowKey === "ROW-1");
  const n2 = n.find((row) => row.allocationRowKey === "ROW-2");
  c.add("정본: 같은 이름이어도 물리 키별 별도 행 — ROW-1 150,000,000 · ROW-2 200,000,000 유지",
    n.length === 2 && n1?.investmentAmount === 150_000_000 && n2?.investmentAmount === 200_000_000
    && n1?.name === "동명투자조합" && n2?.name === "동명투자조합", n);
  const s = db.backfill.recipientDetails || [];
  const s1 = s.find((row) => row.allocationRowKey === "ROW-1");
  const s2 = s.find((row) => row.allocationRowKey === "ROW-2");
  c.add("사본: ROW-1은 ROW-1 출처(ROW-1 근거)만, ROW-2는 ROW-2 출처만 보존 — 이름 사전 혼합 0건",
    s.length === 2 && s1?.identityEvidence?.source === "ROW-1 근거" && s2?.identityEvidence?.source === "ROW-2 근거"
    && s1?.investmentAmount === 150_000_000 && s2?.investmentAmount === 200_000_000, s);
  c.add("사본: siblingOnlyField 유지", db.backfill.siblingOnlyField === "keep", db.backfill.siblingOnlyField);
  return c.finish();
}

/* ── W-06: 정본과 사본의 배열 순서 불일치 — 동일 신원별 변경 적용 ─────────── */
async function w06(csrf) {
  const c = newCase("W-06", "EXT-R3-08", "정본·사본 배열 순서 불일치 — 동일 신원별 변경 적용(교차 상속 0건)");
  const r = nextReceipt();
  const bondA = { round: "1회차", balance: 9_000_000, conversionPrice: 1_000, convertibleShares: 9_000, lowestAdjustmentPrice: 9_000_000 };
  const bondB = { round: "2회차", balance: 8_000_000, conversionPrice: 800, convertibleShares: 10_000, lowestAdjustmentPrice: 800_000 };
  const rec1 = { name: "가투자조합", allocationRowKey: "ROW-1", investmentAmount: 100_000_000, investmentRatio: 5 };
  const rec2 = { name: "나투자조합", allocationRowKey: "ROW-2", investmentAmount: 200_000_000, investmentRatio: 10 };
  const S0 = { fundingAmount: 2_000_000_000, outstandingBonds: [bondA, bondB], recipientDetails: [rec1, rec2] };
  const sibling = {
    fundingAmount: 2_000_000_000,
    siblingOnlyField: "keep",
    outstandingBonds: [clone(bondB), clone(bondA)], // 사본은 역순
    recipientDetails: [clone(rec2), clone(rec1)], // 사본은 역순
  };
  const { id } = await seedPair(r, S0, sibling);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => {
    d.outstandingBonds[0].balance = 9_500_000; // 1회차 잔액 변경
    d.recipientDetails[0].investmentAmount = 120_000_000; // ROW-1 금액 변경
    return d;
  });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const by = (arr, key) => Object.fromEntries((arr || []).map((row) => [row[key], row]));
  const nB = by(db.normal.outstandingBonds, "round");
  const nR = by(db.normal.recipientDetails, "allocationRowKey");
  c.add("정본: 1회차 잔액 9,500,000·하한 9,000,000 / 2회차 잔액 8,000,000·하한 800,000 / ROW-1 120,000,000·ROW-2 200,000,000",
    nB["1회차"]?.balance === 9_500_000 && nB["1회차"]?.lowestAdjustmentPrice === 9_000_000
    && nB["2회차"]?.balance === 8_000_000 && nB["2회차"]?.lowestAdjustmentPrice === 800_000
    && nR["ROW-1"]?.investmentAmount === 120_000_000 && nR["ROW-2"]?.investmentAmount === 200_000_000,
    { bonds: db.normal.outstandingBonds, recipients: db.normal.recipientDetails });
  const sB = by(db.backfill.outstandingBonds, "round");
  const sR = by(db.backfill.recipientDetails, "allocationRowKey");
  c.add("사본(역순 저장): 신원별로 같은 변경만 적용 — 1회차 9,500,000/9,000,000 · 2회차 8,000,000/800,000",
    sB["1회차"]?.balance === 9_500_000 && sB["1회차"]?.lowestAdjustmentPrice === 9_000_000
    && sB["2회차"]?.balance === 8_000_000 && sB["2회차"]?.lowestAdjustmentPrice === 800_000,
    db.backfill.outstandingBonds);
  c.add("사본(역순 저장): ROW-1 120,000,000 · ROW-2 200,000,000 · siblingOnlyField 유지",
    sR["ROW-1"]?.investmentAmount === 120_000_000 && sR["ROW-2"]?.investmentAmount === 200_000_000 && db.backfill.siblingOnlyField === "keep",
    db.backfill.recipientDetails);
  return c.finish();
}

/* ── W-07: 정규화로 이력 꼬리가 제거된 표시 배열 편집 — 숨겨진 원본 소실 방지 ── */
async function w07(csrf) {
  const c = newCase("W-07", "EXT-R3-06", "conversionPriceHistory 표시 정규화(꼬리 제거) 후 표시 배열 편집 — 숨겨진 저장 꼬리 보존");
  // (1) 표시 마지막 값 수정
  const r1 = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    conversionPrice: 2_761,
    conversionPriceHistory: [3629, 3044, 2761, 3044, 2761],
    recipientDetails: [{ name: "이력투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100 }],
  };
  const { id: id1 } = await seedPair(r1, S0, { ...S0, siblingOnlyField: "keep" });
  const st1 = await readReportState(id1);
  c.add("사전: 표시 이력은 꼬리 중복 제거로 3구간([3629,3044,2761])·저장 원본은 5구간",
    sameJson(st1.display.conversionPriceHistory, [3629, 3044, 2761])
    && sameJson(st1.version.conversionPriceHistory, [3629, 3044, 2761, 3044, 2761]), st1.display.conversionPriceHistory);
  const body1 = newClientBody(st1.display, st1.version, (d) => {
    d.conversionPriceHistory = [3629, 3044, 2500]; // 표시 3구간의 마지막 값 수정
    return d;
  });
  const res1 = await postReport(id1, body1, csrf);
  c.add("POST 200 (마지막 값 수정)", res1.status === 200, { status: res1.status, error: res1.json?.error });
  const db1 = await dbExtracted(r1);
  c.add("정본: 보이는 값 수정(2500) 반영 + 숨겨진 저장 꼬리 [3044,2761] 보존 → [3629,3044,2500,3044,2761]",
    sameJson(db1.normal.conversionPriceHistory, [3629, 3044, 2500, 3044, 2761]), db1.normal.conversionPriceHistory);
  c.add("사본: 동일 이력 병합 + siblingOnlyField 유지",
    sameJson(db1.backfill.conversionPriceHistory, [3629, 3044, 2500, 3044, 2761]) && db1.backfill.siblingOnlyField === "keep",
    db1.backfill.conversionPriceHistory);

  // (2) 표시 배열에 값 추가
  const r2 = nextReceipt();
  const { id: id2 } = await seedPair(r2, S0, { ...S0, siblingOnlyField: "keep" });
  const st2 = await readReportState(id2);
  const body2 = newClientBody(st2.display, st2.version, (d) => {
    d.conversionPriceHistory = [...d.conversionPriceHistory, 2400]; // 표시 3구간 뒤에 2400 추가
    return d;
  });
  const res2 = await postReport(id2, body2, csrf);
  c.add("POST 200 (값 추가)", res2.status === 200, { status: res2.status, error: res2.json?.error });
  const db2 = await dbExtracted(r2);
  c.add("정본: 보이는 앞부분 유지 + 추가값 2400 + 숨겨진 꼬리 [3044,2761] 보존",
    sameJson(db2.normal.conversionPriceHistory, [3629, 3044, 2761, 2400, 3044, 2761]), db2.normal.conversionPriceHistory);
  return c.finish();
}

/* ── W-08: 신규 표시 기준선과 저장 버전 불일치 — 무의도 변경 방지 ──────────── */
async function w08(csrf) {
  const c = newCase("W-08", "EXT-R3-08", "표시 기준선(옛 화면)과 저장 버전(타 경로 변경 후) 불일치 — 무의도 덮어쓰기 차단");
  const r = nextReceipt();
  const S0 = legacyBase();
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const old = await readReportState(id); // 편집 시작: 옛 표시 기준선 D0 · 옛 저장 버전 S0
  // 타 경로(다른 관리자)가 저장 원본을 2.5B로 변경
  const S1 = { ...clone(S0), fundingAmount: 2_500_000_000 };
  await setStoredNormal(r, S1);
  // 백그라운드 재조회로 previousVersion만 S1로 갱신됐는데 기준선·초안은 옛 화면(D0, 2.0B)인 혼합 요청
  const mixedBody = {
    previousExtracted: clone(old.display),
    previousVersion: clone(S1),
    extracted: { ...clone(old.display), fundingAmount: 2_200_000_000, legacyNote: "W08 무의도 덮어쓰기" },
    reason: REASON,
  };
  const res = await postReport(id, mixedBody, csrf);
  c.add("혼합 기준선 요청 → 409 (표시 기준선이 저장 버전의 편집 시작점이 아님)", res.status === 409,
    { status: res.status, error: res.json?.error });
  c.add("409 안내 문구에 기준선 불일치 명시", typeof res.json?.error === "string" && res.json.error.includes("편집 기준선"), res.json?.error);
  const db = await dbExtracted(r);
  c.add("정본: 타 경로 값(fundingAmount 2,500,000,000) 유지·내 수정 미반영",
    db.normal.fundingAmount === 2_500_000_000 && db.normal.legacyNote === S0.legacyNote, db.normal);
  c.add("이력 0건", (await historyRows(r)).length === 0);
  // 정상 재개: 새로고침 후 새 기준선(D1)·새 버전(S1)으로는 정상 저장
  const fresh = await readReportState(id);
  const okRes = await postReport(id, newClientBody(fresh.display, fresh.version, (d) => ({ ...d, legacyNote: "W08 새로고침 후 정정" })), csrf);
  c.add("새로고침 후 새 기준선·버전 정정 → 200", okRes.status === 200, { status: okRes.status, error: okRes.json?.error });
  const db2 = await dbExtracted(r);
  c.add("재개 저장: fundingAmount 2,500,000,000 유지·legacyNote만 반영",
    db2.normal.fundingAmount === 2_500_000_000 && db2.normal.legacyNote === "W08 새로고침 후 정정", db2.normal);
  return c.finish();
}

/* ── W-09: 두 탭에서 같은 보고서 편집 — stale 계약 유지 ─────────────────────── */
async function w09(csrf) {
  const c = newCase("W-09", "EXT-R3-08", "두 탭 동시 편집 — 먼저 저장한 탭 이후 두 번째 탭은 409(stale 계약 유지)");
  const r = nextReceipt();
  const S0 = legacyBase();
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const tab1 = await readReportState(id);
  const tab2 = await readReportState(id);
  const res1 = await postReport(id, newClientBody(tab1.display, tab1.version, (d) => ({ ...d, legacyNote: "탭1 저장" })), csrf);
  c.add("탭1 저장 200", res1.status === 200, { status: res1.status, error: res1.json?.error });
  const res2 = await postReport(id, newClientBody(tab2.display, tab2.version, (d) => ({ ...d, legacyNote: "탭2 저장" })), csrf);
  c.add("탭2 stale 저장 → 409", res2.status === 409, { status: res2.status, error: res2.json?.error });
  const db = await dbExtracted(r);
  c.add("정본: 탭1 값 유지·탭2 미반영·이력 1건",
    db.normal.legacyNote === "탭1 저장" && db.backfill.legacyNote === "탭1 저장" && (await historyRows(r)).length === 1, db.normal);
  return c.finish();
}

/* ── W-10: 백그라운드 재조회와 편집 초안 충돌 — 시작 버전·표시 기준선 고정 ──── */
async function w10(csrf) {
  const c = newCase("W-10", "EXT-R3-08", "편집 중 백그라운드 재조회(타 경로 변경) — 시작 버전·기준선 고정으로 409·초안 유지");
  const r = nextReceipt();
  const S0 = legacyBase();
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const start = await readReportState(id); // 편집 시작 시점: D0 · V0
  // 타 경로가 저장 원본 변경 → 백그라운드 재조회는 새 D1·V1을 본다
  await setStoredNormal(r, { ...clone(S0), fundingAmount: 2_600_000_000 });
  const refreshed = await readReportState(id);
  c.add("사전: 재조회는 새 저장 버전·새 표시값(2.6B)을 본다",
    refreshed.version.fundingAmount === 2_600_000_000 && refreshed.display.fundingAmount === 2_600_000_000);
  // 편집기는 시작 버전·시작 기준선을 그대로 고정해 저장한다
  const saveFromStart = {
    previousExtracted: clone(start.display),
    previousVersion: clone(start.version),
    extracted: { ...clone(start.display), legacyNote: "W10 초안 저장 시도" },
    reason: REASON,
  };
  const res = await postReport(id, saveFromStart, csrf);
  c.add("시작 버전 고정 저장 → 409 (stale)", res.status === 409, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("정본: 타 경로 값(2.6B) 유지·초안 미반영·이력 0건",
    db.normal.fundingAmount === 2_600_000_000 && db.normal.legacyNote === S0.legacyNote && (await historyRows(r)).length === 0, db.normal);
  // 새로고침(새 시작점) 후에는 정상 저장
  const res2 = await postReport(id, newClientBody(refreshed.display, refreshed.version, (d) => ({ ...d, legacyNote: "W10 재개" })), csrf);
  c.add("새 시작점(D1·V1)으로 재개 → 200", res2.status === 200, { status: res2.status, error: res2.json?.error });
  return c.finish();
}

/* ── W-11: 비금액 정정 후 과거 이력 복원 — 실제 저장 스냅샷 의미 유지 ───────── */
async function w11(csrf) {
  const c = newCase("W-11", "EXT-R3-07", "비금액 정정 후 과거 이력 복원 — 요청 초안이 아닌 실제 저장 스냅샷 복원(파생 비율 역유입 0)");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 100_000_000_000,
    conversionPrice: 5_000,
    lowestAdjustmentPrice: 9_000,
    legacyNote: "최초",
    recipientDetails: [{ name: "복구투자조합", investmentAmount: 100_000_000_000, investmentRatio: 100 }],
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" }, { marketCap: 1_000_000_000_000 });
  const st0 = await readReportState(id);
  c.add("사전: 시총 1조 → 표시 marketCapRatio 10·lowestAdjustmentPrice null(9000>5000)",
    st0.display.marketCapRatio === 10 && st0.display.lowestAdjustmentPrice === null, { ratio: st0.display.marketCapRatio });
  // 정정 #1: 비금액(legacyNote만)
  const res1 = await postReport(id, newClientBody(st0.display, st0.version, (d) => ({ ...d, legacyNote: "1차 비금액 정정" })), csrf);
  c.add("정정 #1(비금액) 200", res1.status === 200, { status: res1.status, error: res1.json?.error });
  const S1 = {
    fundingAmount: 100_000_000_000,
    conversionPrice: 5_000,
    lowestAdjustmentPrice: 9_000,
    legacyNote: "1차 비금액 정정",
    recipientDetails: clone(S0.recipientDetails),
  };
  const dbAfter1 = await dbExtracted(r);
  c.add("정정 #1 저장 결과 = S1(원본 9000·파생 marketCapRatio 미저장)", sameJson(dbAfter1.normal, S1), dbAfter1.normal);
  // 시총 변경(표시 비율 10→5) 후 정정 #2: 금액 변경
  await setMarketCap(r, 2_000_000_000_000);
  const st1 = await readReportState(id);
  c.add("시총 2조 → 표시 marketCapRatio 5(저장 원본 불변)", st1.display.marketCapRatio === 5 && sameJson(st1.version, S1), st1.display.marketCapRatio);
  const res2 = await postReport(id, newClientBody(st1.display, st1.version, (d) => ({ ...d, fundingAmount: 120_000_000_000 }), REASON2), csrf);
  c.add("정정 #2(금액) 200", res2.status === 200, { status: res2.status, error: res2.json?.error });
  const S2 = { ...clone(S1), fundingAmount: 120_000_000_000 };
  const dbAfter2 = await dbExtracted(r);
  c.add("정정 #2 저장 결과 = S2", sameJson(dbAfter2.normal, S2), dbAfter2.normal);

  const hist = await getReportHistory(id);
  const rows = Array.isArray(hist.json) ? hist.json : [];
  const sqlish11 = await historyRows(r);
  const row1 = rows.find((row) => row.id === sqlish11[0].id);
  c.add("이력 GET: 2건·첫 정정에 afterStored 스냅샷(실제 저장 결과 S1) 노출 [R5-G 계약: DIRECT_SNAPSHOT]",
    rows.length === 2 && row1 && sameJson(row1.afterStored, S1) && row1.afterStoredBasis === "DIRECT_SNAPSHOT",
    row1 ? { afterStored: row1.afterStored, basis: row1.afterStoredBasis, draft: row1.correctedExtracted } : null);
  c.add("이력 의미 분리 필드: beforeStored=S0 · submittedDraft=요청 초안(파생 비율 10 포함)·correctedExtracted 보존",
    row1 && sameJson(row1.beforeStored, S0) && sameJson(row1.submittedDraft, row1.correctedExtracted)
    && row1.submittedDraft?.marketCapRatio === 10, row1 ? { keys: Object.keys(row1) } : null);

  // 복원: 첫 정정 직후 스냅샷으로 복원
  const targetSnapshot = row1?.afterStored ?? row1?.correctedExtracted;
  const cur = await readReportState(id);
  const restoreBody = {
    previousExtracted: clone(cur.display),
    previousVersion: clone(cur.version),
    extracted: clone(targetSnapshot),
    restoreCorrectionId: row1.id,
    reason: `W-11 복원: 이전 정정 이력 #${row1.id}에서 복구`,
  };
  const res3 = await postReport(id, restoreBody, csrf);
  c.add("복원 POST 200", res3.status === 200, { status: res3.status, error: res3.json?.error });
  const db3 = await dbExtracted(r);
  c.add("정본: 복원 후 실제 저장 스냅샷 S1과 일치(fundingAmount 100B·legacyNote 1차·lowest 9000·marketCapRatio 키 없음)",
    sameJson(db3.normal, S1) && !has(db3.normal, "marketCapRatio"), db3.normal);
  c.add("사본: 스냅샷 S1 반영·siblingOnlyField 유지·marketCapRatio 없음",
    db3.backfill.fundingAmount === 100_000_000_000 && db3.backfill.legacyNote === "1차 비금액 정정"
    && db3.backfill.lowestAdjustmentPrice === 9_000 && !has(db3.backfill, "marketCapRatio") && db3.backfill.siblingOnlyField === "keep",
    db3.backfill);
  const hist3 = await historyRows(r);
  const histApi11 = await getReportHistory(id);
  const apiRow3 = (Array.isArray(histApi11.json) ? histApi11.json : []).find((row) => row.id === hist3[2]?.id);
  const env11 = hist3[2]?.correctedExtracted;
  const env11Ok = Boolean(env11) && env11.__d03CorrectionHistory === 2 && env11.operation === "RESTORE"
    && env11.restoreOfCorrectionId === row1.id && env11.source === "disclosure"
    && sameJson(env11.submittedDraft, S1) && sameJson(env11.afterStored, S1);
  const api11Ok = Boolean(apiRow3) && sameJson(apiRow3.correctedExtracted, S1) && sameJson(apiRow3.submittedDraft, S1)
    && apiRow3.restorationOperation === "RESTORE" && apiRow3.restoreOfCorrectionId === row1.id
    && apiRow3.afterStoredBasis === "DIRECT_SNAPSHOT";
  c.add("복원 이력: 3건째 previous=S2(복원 전 저장본)·DB 봉투(submittedDraft/afterStored=S1·RESTORE·restoreOf=#첫정정)·API correctedExtracted/submittedDraft=S1 [R5-G 계약]",
    hist3.length === 3 && sameJson(hist3[2].previousExtracted, S2) && env11Ok && api11Ok,
    { prev: hist3[2]?.previousExtracted, envKeys: env11 ? Object.keys(env11) : null, env11Ok, api11Ok });
  const afterRestore = await readReportState(id);
  c.add("복원 후 GET: 저장 버전 = S1·표시 비율은 새 금액 기준 파생 5(비저장)",
    sameJson(afterRestore.version, S1) && afterRestore.display.marketCapRatio === 5, { ratio: afterRestore.display.marketCapRatio });
  return c.finish();
}

/* ── W-12: 실제 값 변경 후 이전 이력 복원 — 표시 null의 확정값 오인 금지 ────── */
async function w12(csrf) {
  const c = newCase("W-12", "EXT-R3-07", "실제 값 변경 후 이전 이력 복원 — 표시 null을 확정 null로 승격하지 않고 실제 저장값(9000) 복원");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    conversionPrice: 5_000,
    lowestAdjustmentPrice: 9_000,
    legacyNote: "최초",
    recipientDetails: [{ name: "표시널투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100 }],
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const st0 = await readReportState(id);
  c.add("사전: 표시 lowestAdjustmentPrice null(9000>5000)·저장 원본 9000",
    st0.display.lowestAdjustmentPrice === null && st0.version.lowestAdjustmentPrice === 9_000);
  // 정정 #1: 비금액(legacyNote만) → 저장 실제값 9000 유지
  const res1 = await postReport(id, newClientBody(st0.display, st0.version, (d) => ({ ...d, legacyNote: "1차" })), csrf);
  c.add("정정 #1 200", res1.status === 200, { status: res1.status, error: res1.json?.error });
  const S1 = { ...clone(S0), legacyNote: "1차" };
  const db1 = await dbExtracted(r);
  c.add("정정 #1 저장: lowestAdjustmentPrice 9,000 유지(표시 null 미저장)", db1.normal.lowestAdjustmentPrice === 9_000 && sameJson(db1.normal, S1), db1.normal);
  // 정정 #2: 사용자가 실제로 하한을 3000으로 변경
  const st1 = await readReportState(id);
  const res2 = await postReport(id, newClientBody(st1.display, st1.version, (d) => ({ ...d, lowestAdjustmentPrice: 3_000 }), REASON2), csrf);
  c.add("정정 #2(하한 3000 실제 변경) 200", res2.status === 200, { status: res2.status, error: res2.json?.error });
  const S2 = { ...clone(S1), lowestAdjustmentPrice: 3_000 };
  const db2 = await dbExtracted(r);
  c.add("정정 #2 저장: lowestAdjustmentPrice 3,000", db2.normal.lowestAdjustmentPrice === 3_000 && sameJson(db2.normal, S2), db2.normal);
  c.add("정정 #2 후 표시: lowestAdjustmentPrice 3,000(유효 하한 노출)", (await readReportState(id)).display.lowestAdjustmentPrice === 3_000);

  const hist = await getReportHistory(id);
  const rows = Array.isArray(hist.json) ? hist.json : [];
  const sqlish = await historyRows(r);
  const row1 = rows.find((row) => row.id === sqlish[0].id);
  c.add("이력 GET: 첫 정정 afterStored = 실제 저장 스냅샷 S1(하한 9000)", row1 && sameJson(row1.afterStored, S1), row1?.afterStored);

  const targetSnapshot = row1?.afterStored ?? row1?.correctedExtracted;
  const cur = await readReportState(id);
  const restoreBody = {
    previousExtracted: clone(cur.display),
    previousVersion: clone(cur.version),
    extracted: clone(targetSnapshot),
    restoreCorrectionId: row1.id,
    reason: `W-12 복원: 이전 정정 이력 #${row1.id}에서 복구`,
  };
  const res3 = await postReport(id, restoreBody, csrf);
  c.add("복원 POST 200", res3.status === 200, { status: res3.status, error: res3.json?.error });
  const db3 = await dbExtracted(r);
  c.add("정본: 복원 후 lowestAdjustmentPrice 9,000(표시 null을 확정 null로 승격하지 않음)·legacyNote 1차",
    db3.normal.lowestAdjustmentPrice === 9_000 && db3.normal.lowestAdjustmentPrice !== null
    && db3.normal.legacyNote === "1차" && sameJson(db3.normal, S1), db3.normal);
  c.add("사본: lowestAdjustmentPrice 9,000·legacyNote 1차·siblingOnlyField 유지",
    db3.backfill.lowestAdjustmentPrice === 9_000 && db3.backfill.legacyNote === "1차" && db3.backfill.siblingOnlyField === "keep", db3.backfill);
  const hist3 = await historyRows(r);
  const histApi12 = await getReportHistory(id);
  const apiRow12 = (Array.isArray(histApi12.json) ? histApi12.json : []).find((row) => row.id === hist3[2]?.id);
  const env12 = hist3[2]?.correctedExtracted;
  const env12Ok = Boolean(env12) && env12.__d03CorrectionHistory === 2 && env12.operation === "RESTORE"
    && env12.restoreOfCorrectionId === row1.id && env12.source === "disclosure"
    && sameJson(env12.submittedDraft, S1) && sameJson(env12.afterStored, S1);
  const api12Ok = Boolean(apiRow12) && sameJson(apiRow12.correctedExtracted, S1) && sameJson(apiRow12.submittedDraft, S1)
    && apiRow12.restorationOperation === "RESTORE" && apiRow12.restoreOfCorrectionId === row1.id
    && apiRow12.afterStoredBasis === "DIRECT_SNAPSHOT";
  c.add("복원 이력: 3건째 previous=S2·DB 봉투(submittedDraft/afterStored=S1·RESTORE·restoreOf=#첫정정)·API correctedExtracted/submittedDraft=S1 [R5-G 계약]",
    hist3.length === 3 && sameJson(hist3[2].previousExtracted, S2) && env12Ok && api12Ok,
    { prev: hist3[2]?.previousExtracted, envKeys: env12 ? Object.keys(env12) : null, env12Ok, api12Ok });
  const after = await readReportState(id);
  c.add("복원 후 표시: lowestAdjustmentPrice null(9000>5000 숨김)·저장 원본은 9000",
    after.display.lowestAdjustmentPrice === null && after.version.lowestAdjustmentPrice === 9_000, { display: after.display.lowestAdjustmentPrice });
  return c.finish();
}

/* ── W-13: 조달금 변경·대상자 금액 유지 — 비율 업무 계약에 따른 결과 ────────── */
async function w13(csrf) {
  const c = newCase("W-13", "EXT-R3-09", "조달금 변경·대상자 금액 유지 — 저장 비율 자동 재산출/삭제 금지, 표시 비율은 전체 조달규모 대비 재계산");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    legacyNote: "비율 계약",
    recipientDetails: [{ name: "비율투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100 }],
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const st = await readReportState(id);
  const res = await postReport(id, newClientBody(st.display, st.version, (d) => ({ ...d, fundingAmount: 2_300_000_000 })), csrf);
  c.add("POST 200 (조달금 2.0B→2.3B·대상자 금액/비율 유지)", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const row = db.normal.recipientDetails?.[0];
  c.add("정본: fundingAmount 2,300,000,000 · 대상자 investmentAmount 2,000,000,000 유지 · 저장 investmentRatio 100 보존(자동 재산출/삭제 금지)",
    db.normal.fundingAmount === 2_300_000_000 && row?.investmentAmount === 2_000_000_000 && row?.investmentRatio === 100
    && !has(db.normal, "marketCapRatio"), { funding: db.normal.fundingAmount, row });
  c.add("사본: 동일 반영·siblingOnlyField 유지",
    db.backfill.fundingAmount === 2_300_000_000 && db.backfill.recipientDetails?.[0]?.investmentAmount === 2_000_000_000
    && db.backfill.recipientDetails?.[0]?.investmentRatio === 100 && db.backfill.siblingOnlyField === "keep", db.backfill);
  // 실제 렌더러(텔레그램 메시지)가 전체 조달규모 대비 비율을 재계산하는지 실측 — 2.0B/2.3B = 86.9565% → 87.0%
  let rendered = "";
  try {
    const svc = await import(`file://${TREE}/artifacts/api-server/dist/dart-bot/service.mjs`);
    const rowDb = (await q("SELECT * FROM dart_disclosures WHERE id = $1", [id])).rows[0];
    rendered = svc.renderDisclosure({
      receiptNo: rowDb.receipt_no,
      corpCode: rowDb.corp_code ?? null,
      receiptDate: null,
      receiptTime: null,
      reportDate: REPORT_DATE,
      disclosureDate: null,
      title: rowDb.title,
      corpName: rowDb.corp_name,
      stockCode: rowDb.stock_code,
      filerName: rowDb.corp_name,
      reportUrl: rowDb.dart_url,
      dartUrl: rowDb.dart_url,
      category: rowDb.category,
      detailType: null,
      extracted: db.normal,
      summary: "summary",
      impactLevel: "normal",
      impactReasons: [],
      marketCap: null,
    });
  } catch (error) {
    rendered = `RENDER_ERROR:${String(error && error.stack || error)}`;
  }
  c.add("렌더러 표시 비율: 전체 조달규모(2.3B) 대비 대상자 금액(2.0B) 재계산 = 87.0% (저장 ratio 100을 표시에 고정하지 않음)",
    typeof rendered === "string" && rendered.includes("전체 조달규모의 87.0%") && rendered.includes("비율투자조합"),
    rendered.slice(0, 800));
  c.add("업무 계약 기록: investmentRatio 저장값은 기재 비율 유지·표시 비율은 investmentAmount ÷ fundingAmount × 100 (renderers/index.ts)",
    true, "stored disclosed ratio preserved; derived display ratio recalculated by renderer");
  return c.finish();
}

/* ── W-14: 검증 실패 — 정본·사본·이력·파생 변경 없음 ───────────────────────── */
async function snapshotAll(receiptNo) {
  const normalT = (await q("SELECT extracted::text AS t FROM dart_disclosures WHERE receipt_no = $1", [receiptNo])).rows[0]?.t ?? null;
  const backfillT = (await q("SELECT extracted::text AS t FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo])).rows[0]?.t ?? null;
  const corr = (await q("SELECT count(*)::int AS c FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1", [receiptNo])).rows[0].c;
  const events = (await q("SELECT count(*)::int AS c FROM dart_events WHERE receipt_no = $1", [receiptNo])).rows[0].c;
  const edges = (await q("SELECT count(*)::int AS c FROM dart_power_map_edges WHERE receipt_no = $1", [receiptNo])).rows[0].c;
  return { normalT, backfillT, corr, events, edges };
}
async function w14(csrf) {
  const c = newCase("W-14", "EXT-R3-06", "검증 실패(400) — 정본·사본·이력·파생 변경 없음(원자적 거부)");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    legacyNote: "실패 원자성",
    recipientDetails: [
      { name: "정상투자조합", allocationRowKey: "ROW-OK", investmentAmount: 2_000_000_000, investmentRatio: 100 },
    ],
    amountCandidates: [],
  };
  delete S0.amountCandidates;
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const st = await readReportState(id);
  // 실패 유발: HELD 상태 행에 확정 금액 숫자를 동시에 넣은 정정 초안(금액 상태 일관성 위반)
  const badBody = newClientBody(st.display, st.version, (d) => {
    d.recipientDetails = [
      { name: "정상투자조합", allocationRowKey: "ROW-OK", investmentAmount: 2_000_000_000, investmentRatio: 100 },
      { name: "보류투자조합", allocationRowKey: "ROW-HELD", investmentAmount: 500_000_000, amountStatus: "HELD" },
    ];
    d.amountCandidates = [
      { index: 1, name: "보류투자조합", candidateAmount: 500_000_000, amountStatus: "HELD", allocationRowKey: "ROW-HELD" },
    ];
    return d;
  });
  const before = await snapshotAll(r);
  const res = await postReport(id, badBody, csrf);
  c.add("검증 실패 → HTTP 400", res.status === 400, { status: res.status, error: res.json?.error, issues: res.json?.amountStatusIssues });
  const after = await snapshotAll(r);
  c.add("정본·사본 extracted 원문 바이트 동일", before.normalT === after.normalT && before.backfillT === after.backfillT);
  c.add("이력 0건·이벤트/세력지도 엣지 수 동일",
    before.corr === 0 && after.corr === 0 && before.events === after.events && before.edges === after.edges,
    { before: { corr: before.corr, events: before.events, edges: before.edges }, after: { corr: after.corr, events: after.events, edges: after.edges } });
  return c.finish();
}

/* ── W-15(추가): 신원 미해결 객체 배열 — 모호한 상속 대신 명시적 400 ─────────── */
async function w15(csrf) {
  const c = newCase("W-15", "EXT-R3-06", "신원 규칙이 없는 객체 배열 편집 — 위치 상속 대신 명시적 400(UNRESOLVED_ARRAY_IDENTITY)");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    legacyNote: "미해결 신원",
    customEntries: [{ kind: "alpha", hiddenOriginal: "A-ORIG" }, { kind: "beta", hiddenOriginal: "B-ORIG" }],
    recipientDetails: [{ name: "미해결투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100 }],
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const st = await readReportState(id);
  const body = newClientBody(st.display, st.version, (d) => {
    d.customEntries[0].kind = "alpha-edited";
    return d;
  });
  const res = await postReport(id, body, csrf);
  c.add("신원 미해결 객체 배열 정정 → 400 (조용한 위치 병합 금지)", res.status === 400, { status: res.status, error: res.json?.error });
  c.add("오류에 신원 미확정 코드/문구 명시",
    typeof res.json?.error === "string" && (res.json.error.includes("UNRESOLVED_ARRAY_IDENTITY") || res.json.error.includes("신원")), res.json?.error);
  const db = await dbExtracted(r);
  c.add("정본·사본 무변경·이력 0건",
    sameJson(db.normal, S0) && sameJson(db.backfill, { ...S0, siblingOnlyField: "keep" }) && (await historyRows(r)).length === 0);
  return c.finish();
}

/* ── W-16(추가): power-map(disclosure) 경로도 신원 기반 병합(순서 교환) ─────── */
async function w16(csrf) {
  const c = newCase("W-16", "EXT-R3-06", "power-map(disclosure) 경로 — 키 있는 대상자 행 순서 교환도 신원별 원본 보존");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    recipientDetails: [
      { name: "가투자조합", allocationRowKey: "PM-ROW-1", investmentAmount: 900_000_000, investmentRatio: 45 },
      { name: "나투자조합", allocationRowKey: "PM-ROW-2", investmentAmount: 800_000_000, investmentRatio: 40 },
    ],
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const src = await getPmSource(r, "disclosure");
  c.add("power-map 원천 GET = 저장 원본", src.status === 200 && sameJson(src.json.extracted, S0));
  // power-map UI 모양: baseline = 원천 GET(저장 원본), draft = 순서 교환 + ROW-1 금액 변경
  const draft = clone(S0);
  draft.recipientDetails = [
    { ...draft.recipientDetails[1] },
    { ...draft.recipientDetails[0], investmentAmount: 950_000_000 },
  ];
  const res = await postPm(r, "disclosure", {
    previousExtracted: clone(S0),
    previousVersion: clone(S0),
    extracted: draft,
    reason: REASON,
  }, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const n = Object.fromEntries((db.normal.recipientDetails || []).map((row) => [row.allocationRowKey, row]));
  const s = Object.fromEntries((db.backfill.recipientDetails || []).map((row) => [row.allocationRowKey, row]));
  c.add("정본: PM-ROW-1 950,000,000 · PM-ROW-2 800,000,000(키별 원본 보존)",
    n["PM-ROW-1"]?.investmentAmount === 950_000_000 && n["PM-ROW-2"]?.investmentAmount === 800_000_000, n);
  c.add("사본: PM-ROW-1 950,000,000 · PM-ROW-2 800,000,000 · siblingOnlyField 유지",
    s["PM-ROW-1"]?.investmentAmount === 950_000_000 && s["PM-ROW-2"]?.investmentAmount === 800_000_000 && db.backfill.siblingOnlyField === "keep", s);
  return c.finish();
}

/* ══════════════════════════════════════════════════════════════════════════
 * D-03 P2-R5-B (EXT-R4-07~09) — W2-01~12 + 혼합 배열(W2-13)·신규 키(W2-14)
 * ══════════════════════════════════════════════════════════════════════════ */
const recips = (v) => (Array.isArray(v?.recipientDetails) ? v.recipientDetails : []);

/* ── W2-01: 키 없는 기준선·키 있는 사본·금액 변경 — 소비 사본 중복 추가 금지 ─── */
async function w2_01(csrf) {
  const c = newCase("W2-01", "EXT-R4-07", "키 없는 기준선·키 있는 사본·금액 변경 — 이름 fallback 소비 사본의 재추가 0, 대상자 정확히 1명");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "기준선 키 없음", recipientDetails: [{ name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 5 }] };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep", recipientDetails: [{ allocationRowKey: "ROW-001", name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 5, identityEvidence: { source: "source-A" } }] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => { d.recipientDetails[0].investmentAmount = 120_000_000; return d; });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const nr = recips(db.normal); const sr = recips(db.backfill);
  c.add("정본: 대상자 1명·금액 120,000,000", nr.length === 1 && nr[0]?.name === "투자조합A" && nr[0]?.investmentAmount === 120_000_000, nr);
  c.add("사본: 대상자 정확히 1명·ROW-001 120,000,000·근거 보존·siblingOnlyField 유지(원본 1억 행 중복 잔존 0)",
    sr.length === 1 && sr[0]?.allocationRowKey === "ROW-001" && sr[0]?.investmentAmount === 120_000_000 && sr[0]?.identityEvidence?.source === "source-A" && db.backfill.siblingOnlyField === "keep", sr);
  return c.finish();
}

/* ── W2-02: 동일 조건·대상자 삭제 — 사본에서도 제거(잔존 0) ─────────────────── */
async function w2_02(csrf) {
  const c = newCase("W2-02", "EXT-R4-07", "키 없는 기준선·키 있는 사본·대상자 삭제 — 사본에서도 해당 대상자 제거(숨김 행 잔존 0)");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 5 }] };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep", recipientDetails: [{ allocationRowKey: "ROW-001", name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 5, identityEvidence: { source: "source-A" } }] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => { d.recipientDetails = []; return d; });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("정본: 대상자 0명", recips(db.normal).length === 0, db.normal);
  c.add("사본: 삭제한 대상자(ROW-001) 잔존 0 — 숨김 행으로 되살아나지 않음",
    recips(db.backfill).length === 0 && !recips(db.backfill).some((x) => x?.allocationRowKey === "ROW-001"), db.backfill);
  return c.finish();
}

/* ── W2-03: 동일 조건·관계만 변경 — 기존 키·근거·확장 필드 보존 ─────────────── */
async function w2_03(csrf) {
  const c = newCase("W2-03", "EXT-R4-07", "키 없는 기준선·키 있는 사본·관계만 변경 — 기존 물리 키·근거·확장 필드 보존, 대상자 1명");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 5, relationship: "계열회사" }] };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep", recipientDetails: [{ allocationRowKey: "ROW-001", name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 5, relationship: "계열회사", identityEvidence: { source: "source-A" }, _identityMetadataSources: { name: "DART 프로필" } }] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => { d.recipientDetails[0].relationship = "제3자"; return d; });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const nr = recips(db.normal); const sr = recips(db.backfill);
  c.add("정본: 대상자 1명·관계 제3자·금액 100,000,000 유지", nr.length === 1 && nr[0]?.relationship === "제3자" && nr[0]?.investmentAmount === 100_000_000, nr);
  c.add("사본: 대상자 정확히 1명·ROW-001·관계 제3자·identityEvidence·_identityMetadataSources 보존",
    sr.length === 1 && sr[0]?.allocationRowKey === "ROW-001" && sr[0]?.relationship === "제3자" && sr[0]?.investmentAmount === 100_000_000
    && sr[0]?.identityEvidence?.source === "source-A" && sr[0]?._identityMetadataSources?.name === "DART 프로필" && db.backfill.siblingOnlyField === "keep", sr);
  return c.finish();
}

/* ── W2-04: 키 있는 두 사본이 동일 이름 — 임의 선택 금지 ───────────────────── */
async function w2_04(csrf) {
  const c = newCase("W2-04", "EXT-R4-07", "키 있는 두 사본이 동일 이름 — 이름 fallback 임의 선택 금지, 모호성 명시적 400");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "동명투자조합", investmentAmount: 100_000_000, investmentRatio: 5 }] };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep", recipientDetails: [
    { allocationRowKey: "ROW-001", name: "동명투자조합", investmentAmount: 100_000_000, investmentRatio: 5, identityEvidence: { source: "1" } },
    { allocationRowKey: "ROW-002", name: "동명투자조합", investmentAmount: 200_000_000, investmentRatio: 10, identityEvidence: { source: "2" } },
  ] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => { d.recipientDetails[0].investmentAmount = 120_000_000; return d; });
  const res = await postReport(id, body, csrf);
  c.add("모호한 이름 fallback → HTTP 400", res.status === 400, { status: res.status, error: res.json?.error });
  c.add("오류에 모호성 코드(AMBIGUOUS_LEGACY_NAME)와 후보 키 2개(ROW-001·ROW-002) 명시",
    typeof res.json?.error === "string" && res.json.error.includes("AMBIGUOUS_LEGACY_NAME") && res.json.error.includes("ROW-001") && res.json.error.includes("ROW-002"), res.json?.error);
  const db = await dbExtracted(r);
  c.add("정본·사본 무변경·이력 0건(원자적 거부)",
    sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0, { normal: db.normal, backfill: db.backfill });
  return c.finish();
}

/* ── W2-05: 사본에 실제 숨김 대상자 존재 — 정확히 한 번 보존 ────────────────── */
async function w2_05(csrf) {
  const c = newCase("W2-05", "EXT-R4-07", "사본에 실제 숨김 대상자 존재 — 수정 대상 1명·숨김 대상자 정확히 한 번 보존");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 5 }] };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep", recipientDetails: [
    { allocationRowKey: "ROW-001", name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 5, identityEvidence: { source: "source-A" } },
    { allocationRowKey: "ROW-002", name: "숨김투자조합", investmentAmount: 500_000_000, investmentRatio: 25, identityEvidence: { source: "source-hidden" } },
  ] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => { d.recipientDetails[0].investmentAmount = 120_000_000; return d; });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const sr = recips(db.backfill);
  const r1 = sr.filter((x) => x?.allocationRowKey === "ROW-001");
  const r2 = sr.filter((x) => x?.allocationRowKey === "ROW-002");
  c.add("사본: 총 2명(ROW-001 1회·숨김 ROW-002 1회)",
    sr.length === 2 && r1.length === 1 && r2.length === 1, { length: sr.length, rows: sr });
  c.add("ROW-001 120,000,000(근거 보존)·숨김 ROW-002 500,000,000 원형 보존·siblingOnlyField 유지",
    r1[0]?.investmentAmount === 120_000_000 && r1[0]?.identityEvidence?.source === "source-A"
    && r2[0]?.investmentAmount === 500_000_000 && r2[0]?.identityEvidence?.source === "source-hidden" && db.backfill.siblingOnlyField === "keep", sr);
  return c.finish();
}

/* ── W2-06: 이름 fallback 후 순서 교환 — 중복·소유자 교환 0 ─────────────────── */
async function w2_06(csrf) {
  const c = newCase("W2-06", "EXT-R4-07", "이름 fallback 후 순서 교환 — 중복 0·소유자 교환 0(각 사본 원본 근거 유지)");
  const r = nextReceipt();
  const reportV = { fundingAmount: 4_000_000_000, recipientDetails: [
    { name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 2.5 },
    { name: "투자조합B", investmentAmount: 200_000_000, investmentRatio: 5 },
  ] };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep", recipientDetails: [
    { allocationRowKey: "ROW-A", name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 2.5, identityEvidence: { source: "A" } },
    { allocationRowKey: "ROW-B", name: "투자조합B", investmentAmount: 200_000_000, investmentRatio: 5, identityEvidence: { source: "B" } },
  ] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => {
    d.recipientDetails = [
      { name: "투자조합B", investmentAmount: 250_000_000, investmentRatio: 6.25 },
      { name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 2.5 },
    ];
    return d;
  });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const nr = recips(db.normal); const sr = recips(db.backfill);
  c.add("정본: 초안 순서 [B 250,000,000 · A 100,000,000]",
    nr.length === 2 && nr[0]?.name === "투자조합B" && nr[0]?.investmentAmount === 250_000_000 && nr[1]?.name === "투자조합A" && nr[1]?.investmentAmount === 100_000_000, nr);
  const sb = sr.find((x) => x?.allocationRowKey === "ROW-B"); const sa = sr.find((x) => x?.allocationRowKey === "ROW-A");
  c.add("사본: 정확히 2명 — ROW-B 250,000,000(근거 B)·ROW-A 100,000,000(근거 A), 중복·교환 0",
    sr.length === 2 && sb?.investmentAmount === 250_000_000 && sb?.identityEvidence?.source === "B"
    && sa?.investmentAmount === 100_000_000 && sa?.identityEvidence?.source === "A" && db.backfill.siblingOnlyField === "keep", sr);
  return c.finish();
}

/* ── W2-07: 이름 fallback과 신규 대상자 추가 — 기존 금액 상속 0 ──────────────── */
async function w2_07(csrf) {
  const c = newCase("W2-07", "EXT-R4-07", "이름 fallback과 신규 대상자 추가 — 신규 행 기존 금액·확장 필드 상속 0, 기존 사본 중복 0");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_300_000_000, recipientDetails: [{ name: "기존투자조합", investmentAmount: 100_000_000, investmentRatio: 4.35 }] };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep", recipientDetails: [{ allocationRowKey: "ROW-001", name: "기존투자조합", investmentAmount: 100_000_000, investmentRatio: 4.35, identityEvidence: { source: "기존출처" }, hiddenLegacyField: "EXISTING-ONLY" }] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => {
    d.recipientDetails = [
      { name: "기존투자조합", investmentAmount: 120_000_000, investmentRatio: 5.22 },
      { name: "신규투자조합", investmentAmount: 300_000_000, investmentRatio: 13.04 },
    ];
    return d;
  });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const nr = recips(db.normal); const sr = recips(db.backfill);
  c.add("정본: 2명 — 기존 120,000,000 · 신규 300,000,000", nr.length === 2 && nr[0]?.investmentAmount === 120_000_000 && nr[1]?.name === "신규투자조합" && nr[1]?.investmentAmount === 300_000_000, nr);
  const existing = sr.filter((x) => x?.allocationRowKey === "ROW-001");
  const fresh = sr.find((x) => x?.name === "신규투자조합");
  c.add("사본: 2명 — 기존 ROW-001 1명(120,000,000·근거·hiddenLegacyField 보존)",
    sr.length === 2 && existing.length === 1 && existing[0]?.investmentAmount === 120_000_000 && existing[0]?.identityEvidence?.source === "기존출처" && existing[0]?.hiddenLegacyField === "EXISTING-ONLY", sr);
  c.add("사본 신규 행: 300,000,000(기존 1억 상속 0)·allocationRowKey/identityEvidence/hiddenLegacyField 미상속",
    fresh && fresh.investmentAmount === 300_000_000 && fresh.allocationRowKey === undefined && fresh.identityEvidence === undefined && fresh.hiddenLegacyField === undefined, fresh);
  return c.finish();
}

/* ── W2-08: 같은 이름의 키 없는 행과 키 있는 행 공존 — 일대일 연결 입증 ─────── */
async function w2_08(csrf) {
  const c = newCase("W2-08", "EXT-R4-07", "같은 이름의 키 없는 행과 키 있는 행 공존 — 기준선 키 없는 행이 저장 키 없는 행과 정확히 1:1 연결(키 있는 행 무변경)");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "공존투자조합", investmentAmount: 100_000_000, investmentRatio: 5 }] };
  const copyV = { fundingAmount: 2_000_000_000, siblingOnlyField: "keep", recipientDetails: [
    { name: "공존투자조합", investmentAmount: 100_000_000, investmentRatio: 5, legacyNote: "keyless-original" },
    { allocationRowKey: "ROW-001", name: "공존투자조합", investmentAmount: 500_000_000, investmentRatio: 25, identityEvidence: { source: "keyed-copy" } },
  ] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => { d.recipientDetails[0].investmentAmount = 120_000_000; return d; });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const nr = recips(db.normal); const sr = recips(db.backfill);
  c.add("정본: 키 없는 행 1명 120,000,000", nr.length === 1 && nr[0]?.allocationRowKey === undefined && nr[0]?.investmentAmount === 120_000_000, nr);
  const keyless = sr.filter((x) => x?.allocationRowKey === undefined);
  const keyed = sr.filter((x) => x?.allocationRowKey === "ROW-001");
  c.add("사본: 키 없는 행 1회(120,000,000·legacyNote 보존)·키 있는 ROW-001 1회(500,000,000·근거 keyed-copy 무변경)",
    sr.length === 2 && keyless.length === 1 && keyed.length === 1
    && keyless[0]?.investmentAmount === 120_000_000 && keyless[0]?.legacyNote === "keyless-original"
    && keyed[0]?.investmentAmount === 500_000_000 && keyed[0]?.identityEvidence?.source === "keyed-copy", sr);
  return c.finish();
}

/* ── W2-09: 둘 이상의 기준선 행이 같은 사본을 참조 — 모호성 명시적 처리 ──────── */
async function w2_09(csrf) {
  const c = newCase("W2-09", "EXT-R4-07", "둘 이상의 기준선 행이 같은 사본을 참조 — 모호성 명시적 400(임의 매칭·중복 키 생성 금지)");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, recipientDetails: [
    { allocationRowKey: "ROW-001", name: "모호투자조합", investmentAmount: 100_000_000, investmentRatio: 5 },
    { name: "모호투자조합", investmentAmount: 100_000_000, investmentRatio: 5 },
  ] };
  const copyV = { fundingAmount: 2_000_000_000, siblingOnlyField: "keep", recipientDetails: [
    { allocationRowKey: "ROW-001", name: "모호투자조합", investmentAmount: 100_000_000, investmentRatio: 5, identityEvidence: { source: "copy-single" } },
  ] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => { d.recipientDetails[0].investmentAmount = 110_000_000; return d; });
  const res = await postReport(id, body, csrf);
  c.add("기준선 2행→사본 1행 모호 참조 → HTTP 400", res.status === 400, { status: res.status, error: res.json?.error });
  c.add("오류에 모호성 코드(MULTIPLE_BASELINES_FOR_STORED_ITEM) 명시",
    typeof res.json?.error === "string" && res.json.error.includes("MULTIPLE_BASELINES_FOR_STORED_ITEM"), res.json?.error);
  const db = await dbExtracted(r);
  c.add("정본·사본 무변경·이력 0건(중복 물리 키 생성 0)",
    sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0, { normal: db.normal, backfill: db.backfill });
  return c.finish();
}

/* ── W2-10: HELD 후보와 키 없는 레거시 행 연결 — 후보 근거·행 신원 유지 ─────── */
async function w2_10(csrf) {
  const c = newCase("W2-10", "EXT-R4-07", "HELD 후보와 키 없는 레거시 행 연결 — 후보 근거(금액·상태)와 사본 실제 행 신원(ROW-HELD-1·근거) 유지");
  const r = nextReceipt();
  const reportV = {
    fundingAmount: 2_000_000_000,
    recipientDetails: [{ name: "보류투자조합", investmentAmount: null, amountStatus: "HELD", relationship: "계열회사" }],
    amountCandidates: [{ index: 0, name: "보류투자조합", candidateAmount: 500_000_000, amountStatus: "HELD", allocationRowKey: "ROW-HELD-1" }],
  };
  const copyV = {
    fundingAmount: 2_000_000_000,
    siblingOnlyField: "keep",
    recipientDetails: [{ allocationRowKey: "ROW-HELD-1", name: "보류투자조합", investmentAmount: null, amountStatus: "HELD", relationship: "계열회사", identityEvidence: { source: "원문 보류 근거" } }],
    amountCandidates: [{ index: 0, name: "보류투자조합", candidateAmount: 500_000_000, amountStatus: "HELD", allocationRowKey: "ROW-HELD-1" }],
  };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => {
    d.recipientDetails[0].relationship = "제3자";
    d.amountCandidates[0].candidateAmount = 550_000_000;
    return d;
  });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const nr = recips(db.normal); const sr = recips(db.backfill);
  const nc = Array.isArray(db.normal.amountCandidates) ? db.normal.amountCandidates : [];
  const sc = Array.isArray(db.backfill.amountCandidates) ? db.backfill.amountCandidates : [];
  c.add("정본: 키 없는 HELD 행 1명(관계 제3자·금액 null·상태 HELD)·후보 1건 550,000,000",
    nr.length === 1 && nr[0]?.allocationRowKey === undefined && nr[0]?.relationship === "제3자" && nr[0]?.investmentAmount === null && nr[0]?.amountStatus === "HELD"
    && nc.length === 1 && nc[0]?.candidateAmount === 550_000_000 && nc[0]?.amountStatus === "HELD" && nc[0]?.allocationRowKey === "ROW-HELD-1", { nr, nc });
  c.add("사본: HELD 행 정확히 1명·ROW-HELD-1·근거(원문 보류 근거) 유지·후보 550,000,000(ROW-HELD-1) 유지",
    sr.length === 1 && sr[0]?.allocationRowKey === "ROW-HELD-1" && sr[0]?.relationship === "제3자" && sr[0]?.investmentAmount === null && sr[0]?.amountStatus === "HELD"
    && sr[0]?.identityEvidence?.source === "원문 보류 근거" && sc.length === 1 && sc[0]?.candidateAmount === 550_000_000 && sc[0]?.allocationRowKey === "ROW-HELD-1"
    && db.backfill.siblingOnlyField === "keep", { sr, sc });
  return c.finish();
}

/* ── W2-11: 정본→사본 변경 후 재조회 및 재저장 — 중복 생성 0 ────────────────── */
async function w2_11(csrf) {
  const c = newCase("W2-11", "EXT-R4-07", "정본→사본 변경 후 재조회·재저장 — 반복 저장에도 중복 생성 0(사본 1명 유지)");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "재저장투자조합", investmentAmount: 100_000_000, investmentRatio: 5 }] };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep", recipientDetails: [{ allocationRowKey: "ROW-001", name: "재저장투자조합", investmentAmount: 100_000_000, investmentRatio: 5, identityEvidence: { source: "source-R" } }] };
  const { id } = await seedPair(r, reportV, copyV);
  const st1 = await readReportState(id);
  const res1 = await postReport(id, newClientBody(st1.display, st1.version, (d) => { d.recipientDetails[0].investmentAmount = 120_000_000; return d; }), csrf);
  c.add("1차 저장 200", res1.status === 200, { status: res1.status, error: res1.json?.error });
  const db1 = await dbExtracted(r);
  c.add("1차 후 정본 1명·사본 1명(ROW-001 120,000,000)", recips(db1.normal).length === 1 && recips(db1.backfill).length === 1 && recips(db1.backfill)[0]?.investmentAmount === 120_000_000, db1.backfill?.recipientDetails);
  const st2 = await readReportState(id);
  const res2 = await postReport(id, newClientBody(st2.display, st2.version, (d) => { d.recipientDetails[0].investmentAmount = 150_000_000; return d; }), csrf);
  c.add("재조회 후 2차 저장 200", res2.status === 200, { status: res2.status, error: res2.json?.error });
  const db2 = await dbExtracted(r);
  const sr = recips(db2.backfill); const nr = recips(db2.normal);
  c.add("2차 후 정본 1명 150,000,000·사본 1명 ROW-001 150,000,000(근거 보존)·이력 2건",
    nr.length === 1 && nr[0]?.investmentAmount === 150_000_000 && sr.length === 1 && sr[0]?.allocationRowKey === "ROW-001" && sr[0]?.investmentAmount === 150_000_000
    && sr[0]?.identityEvidence?.source === "source-R" && (await historyRows(r)).length === 2, { nr, sr });
  return c.finish();
}

/* ── W2-12: reports·power-map disclosure·backfill 3경로 동등(legacy 400 + 복구) ─ */
async function w2_12(csrf) {
  const c = newCase("W2-12", "EXT-R4-09", "reports·power-map disclosure·backfill 3개 HTTP 진입점 — legacy 이름 병합 400 거부·명시적 물리 키 정상 복구 의미 일치");
  const channels = ["reports", "disclosure", "backfill"];
  // D-03 P2-R6-B(EXT-R5-09) 계약 변경: R5-B 원안은 조달 2,000,000,000원에 기존 이름 행 2,000,000,000원(100%) +
  //   신규 ROW-NEW-1 3,000,000,000원(100%)을 보냈다. 이제 (a) 신규 3e9 > 조달 2e9(개별 초과), (b) 사본 합산 5e9 > 조달 2e9 가
  //   모두 금융 모순이라 HTTP 400 FINANCIAL_CONSISTENCY_CONFLICT 로 거절된다. 신원 복구(레거시 400 → 명시 키 200) 의미는 유지하고
  //   금액만 정합 숫자로 갱신한다 — 기존 이름 행 1,000,000,000원(50%) + 신규 ROW-NEW-1 1,000,000,000원(50%) = 합산 2,000,000,000원(조달과 같음).
  const existingRow = () => ({ name: "테스트 인수인", investmentAmount: 1_000_000_000, investmentRatio: 50, identityEvidence: { source: "원문 관계 확인" } });
  const extra = "보강 메타데이터 보존";
  const rejectionCodes = [];
  const recoveryStatuses = [];

  for (const channel of channels) {
    // 3경로 공통 논리 상태: 원천(source)에는 대상자 행이 없고, 반대쪽 사본에는 같은 이름의 기존 행이 있다.
    //   reports·disclosure 의 source=dart_disclosures(정본), backfill 의 source=dart_power_map_disclosures(사본).
    const sourceLacksRow = channel !== "backfill";
    const baseFields = () => ({ fundingAmount: 2_000_000_000, legacyNote: "보고서에 대상자 없음" });
    const reportHasRow = !sourceLacksRow;
    const reportV = reportHasRow
      ? { ...baseFields(), recipientDetails: [existingRow()], historicalOnlyField: extra }
      : { ...baseFields() };
    const copyV = reportHasRow
      ? { ...baseFields() }
      : { ...baseFields(), recipientDetails: [existingRow()], historicalOnlyField: extra };

    const submitScenario = async (recipient, tag) => {
      const r = nextReceipt();
      const { id } = await seedPair(r, reportV, copyV);
      let baseline; let version;
      if (channel === "reports") {
        const st = await readReportState(id);
        baseline = st.display; version = st.version;
      } else {
        const src = await getPmSource(r, channel);
        if (src.status !== 200) throw new Error(`power-map source GET failed: ${channel} ${src.status}`);
        baseline = src.json.extracted; version = src.json.extracted;
      }
      const body = { previousExtracted: clone(baseline), previousVersion: clone(version), extracted: { ...clone(baseline), recipientDetails: [recipient] }, reason: REASON };
      const res = channel === "reports" ? await postReport(id, body, csrf) : await postPm(r, channel, body, csrf);
      const db = await dbExtracted(r);
      const hist = await historyRows(r);
      return { r, id, res, db, hist };
    };

    // ⑴ 잘못된 이름 병합 차단: 물리 근거 없는 같은 이름 신규 대상자 → 400 AMBIGUOUS_EXISTING_ITEM + 해결 안내
    const rej = await submitScenario({ name: "테스트 인수인", investmentAmount: 3_000_000_000, investmentRatio: 100 }, "reject");
    c.add(`[${channel}] 물리 근거 없는 같은 이름 신규 대상자 → 400 AMBIGUOUS_EXISTING_ITEM`,
      rej.res.status === 400 && typeof rej.res.json?.error === "string" && rej.res.json.error.includes("AMBIGUOUS_EXISTING_ITEM"),
      { status: rej.res.status, error: rej.res.json?.error });
    c.add(`[${channel}] 400 안내에 해결 경로(allocationRowKey 지정) 명시`,
      typeof rej.res.json?.error === "string" && rej.res.json.error.includes("allocationRowKey"), rej.res.json?.error);
    c.add(`[${channel}] 400 거부 시 정본·사본 무변경·이력 0건`,
      sameJson(rej.db.normal, reportV) && sameJson(rej.db.backfill, copyV) && rej.hist.length === 0,
      { normal: rej.db.normal, backfill: rej.db.backfill, hist: rej.hist.length });
    rejectionCodes.push(rej.res.status === 400 && String(rej.res.json?.error ?? "").includes("AMBIGUOUS_EXISTING_ITEM"));

    // ⑵ 정상 복구 경로: 기존 행과 다른 명시적 물리 키(allocationRowKey=ROW-NEW-1)로 신규 대상자 지정 → 200
    const rec = await submitScenario({ name: "테스트 인수인", allocationRowKey: "ROW-NEW-1", investmentAmount: 1_000_000_000, investmentRatio: 50 }, "recover");
    c.add(`[${channel}] 명시적 신규 물리 키(ROW-NEW-1) 복구 → POST 200`, rec.res.status === 200, { status: rec.res.status, error: rec.res.json?.error });
    recoveryStatuses.push(rec.res.status);
    const existingStore = reportHasRow ? rec.db.normal : rec.db.backfill;  // 기존 행을 갖던 쪽
    const freshStore = reportHasRow ? rec.db.backfill : rec.db.normal;     // 대상자 없던 원천 쪽
    const exRows = recips(existingStore);
    const freshRows = recips(freshStore);
    const exOld = exRows.filter((x) => x?.allocationRowKey === undefined && x?.name === "테스트 인수인");
    const exNew = exRows.filter((x) => x?.allocationRowKey === "ROW-NEW-1");
    c.add(`[${channel}] 복구 후 원천 쪽: 신규 ROW-NEW-1 1명 1,000,000,000`,
      freshRows.length === 1 && freshRows[0]?.allocationRowKey === "ROW-NEW-1" && freshRows[0]?.investmentAmount === 1_000_000_000 && freshRows[0]?.identityEvidence === undefined, freshRows);
    c.add(`[${channel}] 복구 후 기존 행 쪽: 기존 이름 행 1회 보존(1,000,000,000·identityEvidence·historicalOnlyField)·신규 ROW-NEW-1 1회(총 2명)`,
      exRows.length === 2 && exOld.length === 1 && exNew.length === 1
      && exOld[0]?.investmentAmount === 1_000_000_000 && exOld[0]?.identityEvidence?.source === "원문 관계 확인"
      && existingStore?.historicalOnlyField === extra, exRows);
    c.add(`[${channel}] 복구 신규 행에 기존 identityEvidence 자동 상속 0`,
      exNew[0]?.identityEvidence === undefined && freshRows[0]?.identityEvidence === undefined, { exNew: exNew[0], fresh: freshRows[0] });
  }
  c.add("3경로 모두 legacy 400 AMBIGUOUS_EXISTING_ITEM 동일 코드로 거부", rejectionCodes.every(Boolean), rejectionCodes);
  c.add("3경로 모두 정상 복구(명시적 물리 키) 200 동일 의미", recoveryStatuses.every((s) => s === 200), recoveryStatuses);
  return c.finish();
}

/* ── W2-13(EXT-R4-08): 혼합형 객체 배열 — 비객체 원소가 섞이면 초안 대체 우회 금지 ─ */
async function w2_13(csrf) {
  const c = newCase("W2-13", "EXT-R4-08", "혼합형 객체 배열(비객체 원소 null) — 초안 통째 대체 우회 차단, 명시적 400");
  // ⑴ 저장 사본 배열에 비객체 원소(null)가 섞인 경우 — 정상 초안 편집이 사본 배열을 통째 대체하면 안 된다.
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 5 }] };
    const copyV = { ...clone(reportV), siblingOnlyField: "keep", recipientDetails: [
      { allocationRowKey: "ROW-001", name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 5, identityEvidence: { source: "source-A" } },
      null,
    ] };
    const { id } = await seedPair(r, reportV, copyV);
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => { d.recipientDetails[0].investmentAmount = 120_000_000; return d; }), csrf);
    c.add("[stored 혼합] 비객체 원소 저장 사본 편집 → 400(초안 대체 우회 0)", res.status === 400, { status: res.status, error: res.json?.error });
    c.add("[stored 혼합] 오류에 객체 배열 계약 위반(MIXED_ARRAY_ELEMENT) 명시",
      typeof res.json?.error === "string" && (res.json.error.includes("MIXED_ARRAY_ELEMENT") || res.json.error.includes("객체가 아니")), res.json?.error);
    const db = await dbExtracted(r);
    c.add("[stored 혼합] 정본·사본 무변경·이력 0건", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0, { normal: db.normal, backfill: db.backfill });
  }
  // ⑵ 초안 배열에 비객체 원소(null)가 섞인 경우 — 위치 병합·그대로 저장 금지.
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 5 }] };
    const copyV = { ...clone(reportV), siblingOnlyField: "keep", recipientDetails: [{ allocationRowKey: "ROW-001", name: "투자조합A", investmentAmount: 100_000_000, investmentRatio: 5, identityEvidence: { source: "source-A" } }] };
    const { id } = await seedPair(r, reportV, copyV);
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ name: "투자조합A", investmentAmount: 120_000_000, investmentRatio: 5 }, null];
      return d;
    }), csrf);
    c.add("[draft 혼합] 초안 배열에 비객체 원소(null) → 400", res.status === 400, { status: res.status, error: res.json?.error });
    c.add("[draft 혼합] 오류에 객체 배열 계약 위반(MIXED_ARRAY_ELEMENT) 명시",
      typeof res.json?.error === "string" && (res.json.error.includes("MIXED_ARRAY_ELEMENT") || res.json.error.includes("객체가 아니")), res.json?.error);
    const db = await dbExtracted(r);
    c.add("[draft 혼합] 정본·사본 무변경·이력 0건", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0, { normal: db.normal, backfill: db.backfill });
  }
  return c.finish();
}

/* ── W2-14(EXT-R4-08): 저장본에 없던 객체 배열 키 신규 추가에도 동일 신원 검사 ── */
async function w2_14(csrf) {
  const c = newCase("W2-14", "EXT-R4-08", "저장본에 없던 recipientDetails 키 신규 추가 — 중복·미해결 신원 검사 동일 적용(명시적 400)");
  // ⑴ 신규 키의 초안 배열에 중복 물리 신원(ROW-9 ×2) → 400 DUPLICATE_ARRAY_IDENTITY
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 배열 없음" };
    const copyV = { ...clone(reportV), siblingOnlyField: "keep" };
    const { id } = await seedPair(r, reportV, copyV);
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [
        { name: "신규투자조합A", allocationRowKey: "ROW-9", investmentAmount: 100_000_000, investmentRatio: 5 },
        { name: "신규투자조합B", allocationRowKey: "ROW-9", investmentAmount: 200_000_000, investmentRatio: 10 },
      ];
      return d;
    }), csrf);
    c.add("[신규 키 중복 신원] → 400 DUPLICATE_ARRAY_IDENTITY",
      res.status === 400 && typeof res.json?.error === "string" && res.json.error.includes("DUPLICATE_ARRAY_IDENTITY"), { status: res.status, error: res.json?.error });
    const db = await dbExtracted(r);
    c.add("[신규 키 중복 신원] 정본·사본 무변경·이력 0건", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0, { normal: db.normal, backfill: db.backfill });
  }
  // ⑵ 신규 키의 초안 배열에 이름·키 없는 미해결 신원 → 400 UNRESOLVED_ARRAY_IDENTITY
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 배열 없음" };
    const copyV = { ...clone(reportV), siblingOnlyField: "keep" };
    const { id } = await seedPair(r, reportV, copyV);
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ investmentAmount: 100_000_000 }];
      return d;
    }), csrf);
    c.add("[신규 키 미해결 신원] → 400 UNRESOLVED_ARRAY_IDENTITY",
      res.status === 400 && typeof res.json?.error === "string" && res.json.error.includes("UNRESOLVED_ARRAY_IDENTITY"), { status: res.status, error: res.json?.error });
    const db = await dbExtracted(r);
    c.add("[신규 키 미해결 신원] 정본·사본 무변경·이력 0건", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0, { normal: db.normal, backfill: db.backfill });
  }
  // ⑶ 신규 키의 정상 신규 대상자(명시적 물리 키 1개)는 기존 계약대로 200 추가
  {
    const r = nextReceipt();
    const reportV = { fundingAmount: 2_000_000_000, legacyNote: "대상자 배열 없음" };
    const copyV = { ...clone(reportV), siblingOnlyField: "keep" };
    const { id } = await seedPair(r, reportV, copyV);
    const { display, version } = await readReportState(id);
    const res = await postReport(id, newClientBody(display, version, (d) => {
      d.recipientDetails = [{ name: "신규투자조합A", allocationRowKey: "ROW-9", investmentAmount: 100_000_000, investmentRatio: 5 }];
      return d;
    }), csrf);
    c.add("[신규 키 정상 신규 대상자] → 200", res.status === 200, { status: res.status, error: res.json?.error });
    const db = await dbExtracted(r);
    const nr = recips(db.normal); const sr = recips(db.backfill);
    c.add("[신규 키 정상 신규 대상자] 정본·사본 각 1명 ROW-9 유지",
      nr.length === 1 && nr[0]?.allocationRowKey === "ROW-9" && sr.length === 1 && sr[0]?.allocationRowKey === "ROW-9", { nr, sr });
  }
  return c.finish();
}

/* ── W2-15(추가): LEGACY 대응 기준선 행이 초안에서 물리 키를 채택 — 같은 사본에 1회 병합 ── */
async function w2_15(csrf) {
  const c = newCase("W2-15", "EXT-R4-07", "LEGACY_UNIQUE_NAME 기준선 행이 초안에서 물리 키(allocationRowKey)를 채택 — 같은 사본 1회 병합(중복·모호 오류 0)");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, recipientDetails: [{ name: "키채택투자조합", investmentAmount: 100_000_000, investmentRatio: 5 }] };
  const copyV = { ...clone(reportV), siblingOnlyField: "keep", recipientDetails: [{ allocationRowKey: "ROW-001", name: "키채택투자조합", investmentAmount: 100_000_000, investmentRatio: 5, identityEvidence: { source: "source-K" } }] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => {
    d.recipientDetails = [{ name: "키채택투자조합", allocationRowKey: "ROW-001", investmentAmount: 120_000_000, investmentRatio: 5 }];
    return d;
  });
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const nr = recips(db.normal); const sr = recips(db.backfill);
  c.add("정본: 1명 ROW-001 120,000,000", nr.length === 1 && nr[0]?.allocationRowKey === "ROW-001" && nr[0]?.investmentAmount === 120_000_000, nr);
  c.add("사본: 1명 ROW-001 120,000,000·근거 보존(키 채택이 새 행 추가로 갈라지지 않음)",
    sr.length === 1 && sr[0]?.allocationRowKey === "ROW-001" && sr[0]?.investmentAmount === 120_000_000 && sr[0]?.identityEvidence?.source === "source-K" && db.backfill.siblingOnlyField === "keep", sr);
  return c.finish();
}

/* ── W2-16(추가): 키 있는 저장 사본과 같은 이름의 물리 근거 없는 신규 행 → 모호성 400 ── */
async function w2_16(csrf) {
  const c = newCase("W2-16", "EXT-R4-07", "키 있는 저장 사본과 같은 이름의 물리 근거 없는 신규 대상자 — 이름 자동 추가 금지, 명시적 400");
  const r = nextReceipt();
  const reportV = { fundingAmount: 2_000_000_000, legacyNote: "보고서에 대상자 없음" };
  const copyV = { fundingAmount: 2_000_000_000, legacyNote: "보고서에 대상자 없음", siblingOnlyField: "keep", recipientDetails: [{ allocationRowKey: "ROW-001", name: "키있는투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100, identityEvidence: { source: "source-keyed" } }] };
  const { id } = await seedPair(r, reportV, copyV);
  const { display, version } = await readReportState(id);
  const body = newClientBody(display, version, (d) => {
    d.recipientDetails = [{ name: "키있는투자조합", investmentAmount: 3_000_000_000, investmentRatio: 100 }];
    return d;
  });
  const res = await postReport(id, body, csrf);
  c.add("이름만 같은 신규 행 → 400 AMBIGUOUS_EXISTING_ITEM", res.status === 400 && typeof res.json?.error === "string" && res.json.error.includes("AMBIGUOUS_EXISTING_ITEM"), { status: res.status, error: res.json?.error });
  c.add("오류에 기존 키 있는 행(ROW-001)과 해결 경로(allocationRowKey) 명시",
    typeof res.json?.error === "string" && res.json.error.includes("ROW-001") && res.json.error.includes("allocationRowKey"), res.json?.error);
  const db = await dbExtracted(r);
  c.add("정본·사본 무변경·이력 0건", sameJson(db.normal, reportV) && sameJson(db.backfill, copyV) && (await historyRows(r)).length === 0, { normal: db.normal, backfill: db.backfill });
  return c.finish();
}

/* ── W2-17(EXT-R6-M01): W2-12 비대칭 금액 정상 대조군 — 기존 8억(40%) + 신규 12억(60%) = 조달 20억 ──
 * 동일 금액(10억+10억) fixture만으로는 대상자 금액이 서로 바뀌는 오류를 검출하기 어려우므로, 비대칭 금액으로
 * 3개 HTTP 진입점(reports·power-map disclosure·backfill)의 명시 키 복구 후 각 물리 행이 자기 금액·비율을 유지하는지,
 * 배열 순서를 반대로 제출해도 같은지 확인한다. */
async function w2_17(csrf) {
  const c = newCase("W2-17", "EXT-R6-M01", "비대칭 금액 정상 대조군(기존 8억 40% + 신규 12억 60% = 조달 20억) — 3경로·정순/역순 모두 물리 행별 금액·비율 유지");
  const channels = ["reports", "disclosure", "backfill"];
  for (const channel of channels) {
    const submit = async (reportHasRow, draftRows) => {
      const r = nextReceipt();
      const baseFields = () => ({ fundingAmount: 2_000_000_000, legacyNote: "보고서에 대상자 없음" });
      const existingRow = () => ({ name: "비대칭인수인", investmentAmount: 800_000_000, investmentRatio: 40, identityEvidence: { source: "원문 관계 확인" } });
      const reportV = reportHasRow ? { ...baseFields(), recipientDetails: [existingRow()], historicalOnlyField: "보존" } : { ...baseFields() };
      const copyV = reportHasRow ? { ...baseFields() } : { ...baseFields(), recipientDetails: [existingRow()], historicalOnlyField: "보존" };
      const { id } = await seedPair(r, reportV, copyV);
      let baseline; let version;
      if (channel === "reports") {
        const st = await readReportState(id);
        baseline = st.display; version = st.version;
      } else {
        const src = await getPmSource(r, channel);
        if (src.status !== 200) throw new Error(`power-map source GET failed: ${channel} ${src.status}`);
        baseline = src.json.extracted; version = src.json.extracted;
      }
      const body = { previousExtracted: clone(baseline), previousVersion: clone(version), extracted: { ...clone(baseline), recipientDetails: draftRows() }, reason: REASON };
      const res = channel === "reports" ? await postReport(id, body, csrf) : await postPm(r, channel, body, csrf);
      const db = await dbExtracted(r);
      return { res, db, reportHasRow };
    };

    // ⑴ 기존 8억(40%) 행이 반대 사본에 있는 상태에서 신규 ROW-ASYM-1 12억(60%) 추가 → 정순(기존 뒤 신규)
    {
      const reportHasRow = channel === "backfill"; // W2-12 와 같은 방향: reports·disclosure 는 정본에 기존 행이 없고 사본에 있음, backfill 은 반대
      const { res, db, reportHasRow: had } = await submit(reportHasRow, () => ([
        { name: "비대칭인수인", allocationRowKey: "ROW-ASYM-1", investmentAmount: 1_200_000_000, investmentRatio: 60 },
      ]));
      const existingStore = had ? db.normal : db.backfill;
      const freshStore = had ? db.backfill : db.normal;
      const exRows = recips(existingStore);
      const freshRows = recips(freshStore);
      const legacy = exRows.find((x) => x?.allocationRowKey === undefined && x?.name === "비대칭인수인");
      const fresh = exRows.find((x) => x?.allocationRowKey === "ROW-ASYM-1");
      c.add(`[${channel} 정순] POST 200(비대칭 정합 8억+12억=20억)`,
        res.status === 200, { status: res.status, error: String(res.json?.error ?? "").slice(0, 300) });
      c.add(`[${channel} 정순] 기존 행 8억·40% 유지(키 없음·identityEvidence 보존) · 신규 ROW-ASYM-1 12억·60% (금액 교차 0)`,
        Boolean(legacy) && legacy.investmentAmount === 800_000_000 && legacy.investmentRatio === 40 && legacy.identityEvidence?.source === "원문 관계 확인"
        && Boolean(fresh) && fresh.investmentAmount === 1_200_000_000 && fresh.investmentRatio === 60 && fresh.identityEvidence === undefined
        && exRows.length === 2 && existingStore.historicalOnlyField === "보존", exRows);
      c.add(`[${channel} 정순] 새 원천 행 1명 ROW-ASYM-1 12억·60% · 합산 2,000,000,000 = 조달액`,
        freshRows.length === 1 && freshRows[0]?.allocationRowKey === "ROW-ASYM-1" && freshRows[0]?.investmentAmount === 1_200_000_000
        && freshRows[0]?.investmentRatio === 60 && recips(freshStore).reduce((n, x) => n + (x?.investmentAmount ?? 0), 0) <= 2_000_000_000, freshRows);
    }
    // ⑵ 역순: 기존 키 행 ROW-ASYM-EX 8억(40%) 을 두고 초안이 [신규 ROW-ASYM-2 12억(60%), 기존 ROW-ASYM-EX 8억(40%)] 역순으로 제출
    {
      const r = nextReceipt();
      const baseFields = () => ({ fundingAmount: 2_000_000_000, legacyNote: "역순 대조군" });
      const existingKeyed = () => ({ name: "비대칭기존", allocationRowKey: "ROW-ASYM-EX", investmentAmount: 800_000_000, investmentRatio: 40, identityEvidence: { source: "기존 키 근거" } });
      const reportV = { ...baseFields(), recipientDetails: [existingKeyed()], historicalOnlyField: "정본 보존" };
      const copyV = { ...baseFields(), recipientDetails: [existingKeyed()], siblingOnlyField: "사본 보존" };
      const { id } = await seedPair(r, reportV, copyV);
      let baseline; let version;
      if (channel === "reports") {
        const st = await readReportState(id);
        baseline = st.display; version = st.version;
      } else {
        const src = await getPmSource(r, channel);
        if (src.status !== 200) throw new Error(`power-map source GET failed: ${channel} ${src.status}`);
        baseline = src.json.extracted; version = src.json.extracted;
      }
      // 역순 제출: 신규 행을 먼저, 기존 행을 뒤에 둔다(같은 물리 행·같은 값이어야 함).
      const draft = {
        ...clone(baseline),
        recipientDetails: [
          { name: "비대칭신규", allocationRowKey: "ROW-ASYM-2", investmentAmount: 1_200_000_000, investmentRatio: 60 },
          { ...existingKeyed() },
        ],
      };
      const body = { previousExtracted: clone(baseline), previousVersion: clone(version), extracted: draft, reason: REASON };
      const res = channel === "reports" ? await postReport(id, body, csrf) : await postPm(r, channel, body, csrf);
      const db = await dbExtracted(r);
      for (const [sideName, store] of [["정본", db.normal], ["사본", db.backfill]]) {
        const rows = recips(store);
        const ex = rows.find((x) => x?.allocationRowKey === "ROW-ASYM-EX");
        const nw = rows.find((x) => x?.allocationRowKey === "ROW-ASYM-2");
        c.add(`[${channel} 역순 · ${sideName}] POST 200 · ROW-ASYM-EX 8억·40% 유지(identityEvidence 보존) · ROW-ASYM-2 12억·60% · 합산 20억`,
          res.status === 200 && rows.length === 2 && Boolean(ex) && ex.investmentAmount === 800_000_000 && ex.investmentRatio === 40
          && ex.identityEvidence?.source === "기존 키 근거" && Boolean(nw) && nw.investmentAmount === 1_200_000_000 && nw.investmentRatio === 60
          && rows.reduce((n, x) => n + (x?.investmentAmount ?? 0), 0) === 2_000_000_000,
          { status: res.status, error: String(res.json?.error ?? "").slice(0, 200), rows });
      }
    }
  }
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r4b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    const csrfToken = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    const fns = [w01, w02, w03, w04, w05, w06, w07, w08, w09, w10, w11, w12, w13, w14, w15, w16, w2_01, w2_02, w2_03, w2_04, w2_05, w2_06, w2_07, w2_08, w2_09, w2_10, w2_11, w2_12, w2_13, w2_14, w2_15, w2_16, w2_17];
    for (const fn of fns) {
      try {
        await fn(csrfToken);
      } catch (error) {
        const c = cases[cases.length - 1];
        if (!c.finish || c.pass !== false) { /* noop */ }
        c.add("case execution", false, String(error && error.stack || error).slice(0, 800));
        c.pass = false;
      }
      const c = cases[cases.length - 1];
      console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId} [${c.group}] ${c.title}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass)).slice(0, 900)}`));
    }
    const summary = {
      phase: PHASE, tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length,
      pass: cases.filter((c) => c.pass).length,
      fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
      requiredCasesW01toW14: cases.filter((c) => /^W-(0[1-9]|1[0-4])$/.test(c.caseId)),
      requiredPassW01toW14: cases.filter((c) => /^W-(0[1-9]|1[0-4])$/.test(c.caseId) && c.pass).length,
      requiredCasesW2: cases.filter((c) => /^W2-(0[1-9]|1[0-2])$/.test(c.caseId)),
      requiredPassW2: cases.filter((c) => /^W2-(0[1-9]|1[0-2])$/.test(c.caseId) && c.pass).length,
      extraCasesW2: cases.filter((c) => /^W2-(1[3-9])$/.test(c.caseId)),
    };
    writeFileSync(`${OUT_DIR}/r5b-w.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    writeFileSync(`${OUT_DIR}/r4b-w.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify({ ...summary, requiredCasesW01toW14: summary.requiredCasesW01toW14.length, requiredCasesW2: summary.requiredCasesW2.length, extraCasesW2: summary.extraCasesW2.length }));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}

await main().then(() => {
  const required = cases.filter((c) => /^W-(0[1-9]|1[0-4])$/.test(c.caseId) || /^W2-(0[1-9]|1[0-2])$/.test(c.caseId));
  process.exit(required.every((c) => c.pass) ? 0 : 1);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r5b-w.json`, JSON.stringify({ error: String(error && error.stack || error), cases }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
