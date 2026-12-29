// D-03 R3-B — EXT-R2-07 (V-01~08) + EXT-R2-08 (E-01~12) verification.
// Real isolated PG18.7 (127.0.0.1:55446) + real HTTP (dist/app.mjs), loopback only, egress preload guard.
// Run with R2B_TREE / R2B_OUT_DIR / R2B_HTTP_LOG / R2B_EGRESS_LOG / R3B_PHASE=pre|post.
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { appendFileSync, writeFileSync } from "node:fs";

const TREE = process.env.R2B_TREE;
const OUT_DIR = process.env.R2B_OUT_DIR;
const HTTP_LOG = process.env.R2B_HTTP_LOG;
const PHASE = process.env.R3B_PHASE || "post";
const requireFromTree = createRequire(`${TREE}/artifacts/api-server/package.json`);
const pg = requireFromTree("pg");
const app = (await import(`file://${TREE}/artifacts/api-server/dist/app.mjs`)).default;

const TOKEN = "r3b-session-token";
const HASH = createHash("sha256").update(TOKEN).digest("hex");
const COOKIE = `dart_admin_session=${encodeURIComponent(TOKEN)}`;
const CORP = "알투비 삼 검증 법인";
const STOCK = "654321";
const REPORT_DATE = "2099-12-28";
const REASON = "R3-B 검증용 정정 사유 — 원문 대조 확인";
const REASON2 = "R3-B 검증용 두 번째 정정 사유 — 원문 대조 확인";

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
  return `20991228${String(receiptSeq).padStart(7, "0")}`;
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
  const n = await q("SELECT extracted FROM dart_disclosures WHERE receipt_no = $1", [receiptNo]);
  const b = await q("SELECT extracted FROM dart_power_map_disclosures WHERE receipt_no = $1", [receiptNo]);
  return { normal: n.rows[0]?.extracted ?? null, backfill: b.rows[0]?.extracted ?? null };
}
async function historyRows(receiptNo) {
  return (await q("SELECT previous_extracted, corrected_extracted, reason FROM dart_disclosure_extraction_corrections WHERE receipt_no = $1 ORDER BY id", [receiptNo])).rows;
}
async function setStoredNormal(receiptNo, value) {
  await q("UPDATE dart_disclosures SET extracted = $2::jsonb WHERE receipt_no = $1", [receiptNo, JSON.stringify(value)]);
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

/* ── fixtures (all plain confirmed numeric rows: amount-status validator passes) ── */
const legacy = () => ({
  fundingAmount: 2_000_000_000,
  legacyNote: "과거 노트",
  recipientDetails: [{ name: "레거시투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100, relationship: "계열회사" }],
});
const numeric = () => ({
  fundingAmount: 2_000_000_000,
  conversionPrice: 5_000,
  lowestAdjustmentPrice: 3_000,
  legacyNote: "숫자 노트",
  recipientDetails: [{ name: "숫자투자조합", investmentAmount: 2_000_000_000, investmentRatio: 100, relationship: "계열회사" }],
});

/* ── EXT-R2-07: V-01~08 ───────────────────────────────────────────────── */

// V-01: 원본 키 누락 → 명시적 null 변경(타 경로) 이후 신규 원본 버전 정정 → 동시 수정 차단(409)
async function v01(csrf) {
  const c = newCase("V-01", "EXT-R2-07", "원본 키 누락→명시적 null 변경(타 경로) 후 신규 원본 버전 정정 → 409");
  const r = nextReceipt(); const S0 = legacy();
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  c.add("GET extractionVersion: lowestAdjustmentPrice 키 누락(원본 그대로)", sameJson(got.json.extractionVersion, S0) && !has(got.json.extractionVersion, "lowestAdjustmentPrice"), { keys: Object.keys(got.json.extractionVersion || {}) });
  c.add("GET 표시 extracted: lowestAdjustmentPrice: null 추가(정규화)", got.json.extracted?.lowestAdjustmentPrice === null && has(got.json.extracted, "lowestAdjustmentPrice"));
  // 타 경로: 저장 원본을 명시적 null 상태로 변경 (원본 키 누락 → explicit null, 금융 값 변경)
  const S1 = { ...S0, lowestAdjustmentPrice: null };
  await setStoredNormal(r, S1);
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "V01 내 수정" })), csrf);
  c.add("stale 신규 원본 버전 정정 → 409 (표시·정규화 동등성으로 통과 금지)", res.status === 409, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("DB 타 경로 값 유지(legacyNote 원본·명시적 null 유지)", db.normal.legacyNote === S0.legacyNote && db.normal.lowestAdjustmentPrice === null, db.normal);
  c.add("이력 0건", (await historyRows(r)).length === 0);
  return c.finish();
}

// V-02: 정규화로 제거되는 조정 이력 꼬리 변경(타 경로) 이후 신규 원본 버전 정정 → 409
async function v02(csrf) {
  const c = newCase("V-02", "EXT-R2-07", "정규화로 제거되는 조정 이력 꼬리 변경 후 신규 원본 버전 정정 → 409");
  const r = nextReceipt();
  const S0 = { fundingAmount: 2_000_000_000, conversionPrice: 2_761, conversionPriceHistory: [3629, 3044, 2761, 3044, 2761], recipientDetails: legacy().recipientDetails };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  c.add("GET extractionVersion 이력 5구간 그대로", sameJson(got.json.extractionVersion.conversionPriceHistory, [3629, 3044, 2761, 3044, 2761]), got.json.extractionVersion.conversionPriceHistory);
  c.add("GET 표시 이력은 꼬리 중복 제거 3구간", sameJson(got.json.extracted.conversionPriceHistory, [3629, 3044, 2761]), got.json.extracted.conversionPriceHistory);
  const S1 = { ...S0, conversionPriceHistory: [3629, 3044, 2761] }; // 타 경로: 꼬리 블록 실제 제거(저장 원본 변경)
  await setStoredNormal(r, S1);
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "V02 내 수정" })), csrf);
  c.add("stale 신규 원본 버전 정정 → 409", res.status === 409, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("DB 타 경로 이력(3구간) 유지·내 수정 미반영", sameJson(db.normal.conversionPriceHistory, [3629, 3044, 2761]) && !has(db.normal, "legacyNote"), db.normal);
  c.add("이력 0건", (await historyRows(r)).length === 0);
  return c.finish();
}

// V-03: 전환가능주식수 변경(타 경로) 후 표시 객체 동일 여부 + 신규 원본 버전 정정 → 409
async function v03(csrf) {
  const c = newCase("V-03", "EXT-R2-07", "전환가능주식수 0→계산값 변경 후 표시 객체 동일해 보여도 신규 원본 버전 정정 → 409");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    outstandingBonds: [{ round: "1회차", balance: 1_000_000_000, conversionPrice: 5_000, convertibleShares: 0 }],
    recipientDetails: legacy().recipientDetails,
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  c.add("GET extractionVersion bond.convertibleShares 0 그대로", got.json.extractionVersion.outstandingBonds[0].convertibleShares === 0);
  c.add("GET 표시 bond.convertibleShares 계산값 200000", got.json.extracted.outstandingBonds[0].convertibleShares === 200000, got.json.extracted.outstandingBonds[0]);
  // 타 경로: 저장 원본의 convertibleShares를 계산값 200000으로 실제 변경
  const S1 = clone(S0); S1.outstandingBonds[0].convertibleShares = 200000;
  await setStoredNormal(r, S1);
  const got2 = await getReport(id);
  c.add("타 경로 변경 후에도 표시 객체(outstandingBonds)는 이전과 동일", sameJson(got2.json.extracted.outstandingBonds, got.json.extracted.outstandingBonds), { before: got.json.extracted.outstandingBonds, after: got2.json.extracted.outstandingBonds });
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "V03 내 수정" })), csrf);
  c.add("stale 신규 원본 버전 정정 → 409", res.status === 409, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("DB 타 경로 값(convertibleShares 200000) 유지", db.normal.outstandingBonds[0].convertibleShares === 200000, db.normal.outstandingBonds[0]);
  c.add("이력 0건", (await historyRows(r)).length === 0);
  return c.finish();
}

// V-04: 사채 레코드 일부 변경(타 경로: bond.lowestAdjustmentPrice 키 명시 null 추가) → 신규 원본 버전 정정 409
async function v04(csrf) {
  const c = newCase("V-04", "EXT-R2-07", "사채 레코드 일부 변경(키 추가) 후 신규 원본 버전 정정 → 409");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    outstandingBonds: [{ round: "1회차", balance: 500_000_000, conversionPrice: 5_000, convertibleShares: 100000 }],
    recipientDetails: legacy().recipientDetails,
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  c.add("GET extractionVersion bond에 lowestAdjustmentPrice 키 없음", !has(got.json.extractionVersion.outstandingBonds[0], "lowestAdjustmentPrice"));
  c.add("GET 표시 bond.lowestAdjustmentPrice: null 정규화", got.json.extracted.outstandingBonds[0].lowestAdjustmentPrice === null);
  const S1 = clone(S0); S1.outstandingBonds[0].lowestAdjustmentPrice = null; // 타 경로: 사채 레코드 일부 변경
  await setStoredNormal(r, S1);
  const got2 = await getReport(id);
  c.add("타 경로 변경 후 표시 객체(outstandingBonds)는 이전과 동일", sameJson(got2.json.extracted.outstandingBonds, got.json.extracted.outstandingBonds));
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "V04 내 수정" })), csrf);
  c.add("stale 신규 원본 버전 정정 → 409", res.status === 409, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("DB 타 경로 사채 레코드(명시 null) 유지", has(db.normal.outstandingBonds[0], "lowestAdjustmentPrice") && db.normal.outstandingBonds[0].lowestAdjustmentPrice === null, db.normal.outstandingBonds[0]);
  c.add("이력 0건", (await historyRows(r)).length === 0);
  return c.finish();
}

// V-05: 시가총액 변경으로 표시 비율만 변화 — 신규 원본 버전(저장 원본 불변)은 통과, 파생 비율은 저장되지 않음
async function v05(csrf) {
  const c = newCase("V-05", "EXT-R2-07", "시가총액 변경으로 표시 비율만 변화 — 원본 버전 정확 일치 우선(200)·파생 비율 비저장");
  const r = nextReceipt();
  const S0 = { fundingAmount: 100_000_000_000, legacyNote: "시총 노트", recipientDetails: [{ name: "비율투자조합", investmentAmount: 100_000_000_000, investmentRatio: 100, relationship: "계열회사" }] };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" }, { marketCap: 1_000_000_000_000 });
  const got = await getReport(id);
  c.add("GET 표시 marketCapRatio 10(파생)", got.json.extracted.marketCapRatio === 10, got.json.extracted.marketCapRatio);
  c.add("GET extractionVersion에 marketCapRatio 키 없음", !has(got.json.extractionVersion, "marketCapRatio"));
  // 타 경로: 시가총액만 변경(저장 extracted 무변경)
  await q("UPDATE dart_disclosures SET market_cap = $2 WHERE receipt_no = $1", [r, 2_000_000_000_000]);
  const gotAfter = await getReport(id);
  c.add("시총 변경 후 GET 표시 marketCapRatio 5(표시 비율만 변화: 1000억/2조)", gotAfter.json.extracted.marketCapRatio === 5, gotAfter.json.extracted.marketCapRatio);
  // 신규 클라이언트: 직전 화면 표시 초안(ratio 10) 기준, 원본 버전은 S0 → 저는 legacyNote만 수정
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "V05 수정" })), csrf);
  c.add("신규 원본 버전 정확 일치 → 200 (표시 비율 변화는 저장 원본 동시성과 분리)", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("저장본에 marketCapRatio 없음(파생 비율 고정 금지)·legacyNote만 반영", !has(db.normal, "marketCapRatio") && db.normal.legacyNote === "V05 수정" && db.normal.fundingAmount === 100_000_000_000, db.normal);
  return c.finish();
}

// V-06: 다른 관리자 경로(power-map)에서 동일 공시 금융정보 정정 후 stale reports 정정 → 409 (회귀)
async function v06(csrf) {
  const c = newCase("V-06", "EXT-R2-07", "다른 관리자 경로(power-map)에서 금융정보 정정 후 stale reports 정정 → 409");
  const r = nextReceipt(); const S0 = numeric();
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  const pmBody = { previousExtracted: clone(S0), previousVersion: clone(S0), extracted: { ...clone(S0), fundingAmount: 2_500_000_000 }, reason: "다른 경로(power-map) 금융정보 정정" };
  const pm = await postPm(r, "disclosure", pmBody, csrf);
  c.add("타 경로 power-map 정정 200", pm.status === 200, { status: pm.status, error: pm.json?.error });
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "V06 내 수정" })), csrf);
  c.add("stale reports 신규 원본 버전 정정 → 409", res.status === 409, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("DB power-map 금융정보(fundingAmount 2.5B) 유지", db.normal.fundingAmount === 2_500_000_000, db.normal.fundingAmount);
  return c.finish();
}

// V-07: 신규 원본 버전이 있는데 호환 비교(표시 투영)만 일치 → 409 (원본 버전 우선, 호환 폴백 금지)
async function v07(csrf) {
  const c = newCase("V-07", "EXT-R2-07", "신규 원본 버전이 있는데 호환 비교만 일치(표시 동등) → 409");
  const r = nextReceipt(); const S0 = legacy();
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  const S1 = { ...S0, lowestAdjustmentPrice: null }; // 타 경로: 저장 원본 변경
  await setStoredNormal(r, S1);
  const gotAfter = await getReport(id);
  c.add("타 경로 변경 후 표시 투영이 직전 표시 객체와 동일(호환 비교는 일치)", sameJson(gotAfter.json.extracted, got.json.extracted), { before: got.json.extracted, after: gotAfter.json.extracted });
  // 두 버전 모두 제공: previousVersion=저장 당시 원본(S0, 키 누락) + previousExtracted=직전 표시 초안(D0)
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "V07 내 수정" })), csrf);
  c.add("previousVersion(원본) 불일치 → 409 (두 버전 모두 제공 시 원본 버전 우선)", res.status === 409, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("DB 타 경로 값 유지·내 수정 미반영", db.normal.legacyNote === S0.legacyNote && db.normal.lowestAdjustmentPrice === null, db.normal);
  c.add("이력 0건", (await historyRows(r)).length === 0);
  return c.finish();
}

// V-08: 구 클라이언트가 표시 객체만 전달(previousVersion 없음) → 제한된 호환 경로로 200, 저장본에 정규화 키 역유입 없음
async function v08(csrf) {
  const c = newCase("V-08", "EXT-R2-07", "구 클라이언트가 표시 객체만 전달 → 호환 경로 200, 저장본 정규화 키 역유입 없음");
  const r = nextReceipt(); const S0 = legacy();
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  const draft = { ...clone(got.json.extracted), legacyNote: "V08 구클라이언트" };
  const res = await postReport(id, { previousExtracted: clone(got.json.extracted), extracted: draft, reason: REASON }, csrf);
  c.add("구 클라이언트(표시 객체 previous) 호환 경로 → 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("저장본: legacyNote 갱신·lowestAdjustmentPrice 키 역유입 없음", db.normal.legacyNote === "V08 구클라이언트" && !has(db.normal, "lowestAdjustmentPrice"), db.normal);
  c.add("사본: legacyNote 갱신·siblingOnlyField 보존·키 역유입 없음", db.backfill.legacyNote === "V08 구클라이언트" && db.backfill.siblingOnlyField === "keep" && !has(db.backfill, "lowestAdjustmentPrice"), db.backfill);
  c.add("이력 1건", (await historyRows(r)).length === 1);
  return c.finish();
}

/* ── EXT-R2-08: 표시 파생·정규화 값 저장본 역유입 차단 + 왕복 보존 ─────────── */

// E-01: 키 누락 레거시 행 비금액 정정(신규 편집기) → 저장본·사본에 lowestAdjustmentPrice 키 없음
async function e01(csrf) {
  const c = newCase("E-01", "EXT-R2-08", "키 누락 레거시 행 비금액 정정 → 저장본에 lowestAdjustmentPrice: null 역유입 없음");
  const r = nextReceipt(); const S0 = legacy();
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  const body = newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "E01 정정" }));
  c.add("요청 초안에는 lowestAdjustmentPrice: null 포함(표시 정규화 초안)", has(body.extracted, "lowestAdjustmentPrice") && body.extracted.lowestAdjustmentPrice === null);
  const res = await postReport(id, body, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("저장 정본: legacyNote 갱신·fundingAmount 유지·lowestAdjustmentPrice 키 없음", db.normal.legacyNote === "E01 정정" && db.normal.fundingAmount === 2_000_000_000 && !has(db.normal, "lowestAdjustmentPrice"), db.normal);
  c.add("세력지도 사본: legacyNote 갱신·siblingOnlyField 보존·lowestAdjustmentPrice 키 없음", db.backfill.legacyNote === "E01 정정" && db.backfill.siblingOnlyField === "keep" && !has(db.backfill, "lowestAdjustmentPrice"), db.backfill);
  const hist = await historyRows(r);
  const env0 = hist[0]?.corrected_extracted;
  const env0Ok = Boolean(env0) && env0.__d03CorrectionHistory === 2 && env0.operation === "EDIT" && env0.source === "disclosure"
    && env0.restoreOfCorrectionId === null && sameJson(env0.submittedDraft, body.extracted) && sameJson(env0.afterStored, db.normal);
  c.add("이력 1건: previous=저장 원본(키 누락)·DB 봉투 v2(submittedDraft=요청 초안·afterStored=저장 직후 정본) [R5-G 계약 갱신]", hist.length === 1 && sameJson(hist[0].previous_extracted, S0) && env0Ok, { count: hist.length, env0Ok, envKeys: env0 ? Object.keys(env0) : null });
  const gotAfter = await getReport(id);
  c.add("저장 후 GET 표시 extracted에는 lowestAdjustmentPrice: null(표시 정규화는 유지)", gotAfter.json.extracted?.lowestAdjustmentPrice === null && !has(gotAfter.json.extractionVersion, "lowestAdjustmentPrice"));
  return c.finish();
}

// E-02: 표시 파생값(marketCapRatio·useOfFunds) 비금액 정정 시 저장본·사본 역유입 없음
async function e02(csrf) {
  const c = newCase("E-02", "EXT-R2-08", "표시 파생값(marketCapRatio·useOfFunds) — 비금액 정정 시 저장본·사본 역유입 없음");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 100_000_000_000,
    legacyNote: "파생 노트",
    useOfFundsItems: [
      { purpose: "시설자금", amount: 50_000_000_000 },
      { purpose: "운전자금", amount: 30_000_000_000 },
    ],
    recipientDetails: [{ name: "파생투자조합", investmentAmount: 100_000_000_000, investmentRatio: 100, relationship: "계열회사" }],
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" }, { marketCap: 1_000_000_000_000 });
  const got = await getReport(id);
  c.add("GET 표시 파생: marketCapRatio 10", got.json.extracted.marketCapRatio === 10, got.json.extracted.marketCapRatio);
  c.add("GET 표시 파생: useOfFunds 문자열('시설자금'·'운전자금' 포함)", typeof got.json.extracted.useOfFunds === "string" && got.json.extracted.useOfFunds.includes("시설자금") && got.json.extracted.useOfFunds.includes("운전자금"), got.json.extracted.useOfFunds);
  c.add("GET extractionVersion에는 marketCapRatio·useOfFunds 키 없음", !has(got.json.extractionVersion, "marketCapRatio") && !has(got.json.extractionVersion, "useOfFunds"));
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "E02 정정" })), csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("저장 정본: 파생 marketCapRatio·useOfFunds 키 없음", !has(db.normal, "marketCapRatio") && !has(db.normal, "useOfFunds"), { keys: Object.keys(db.normal) });
  c.add("저장 정본: useOfFundsItems·fundingAmount 유지, legacyNote 갱신", Array.isArray(db.normal.useOfFundsItems) && db.normal.useOfFundsItems.length === 2 && db.normal.fundingAmount === 100_000_000_000 && db.normal.legacyNote === "E02 정정", db.normal);
  c.add("세력지도 사본: 파생 키 없음·siblingOnlyField 보존", !has(db.backfill, "marketCapRatio") && !has(db.backfill, "useOfFunds") && db.backfill.siblingOnlyField === "keep" && db.backfill.legacyNote === "E02 정정", db.backfill);
  return c.finish();
}

// E-03: 표시 정규화가 null로 지우는 원본 금융값(불가능한 리픽싱 하한 9000 > 전환가액 5000)을 비금액 정정이 훼손하지 않음
async function e03(csrf) {
  const c = newCase("E-03", "EXT-R2-08", "표시 정규화가 null로 숨기는 원본 lowestAdjustmentPrice 9000 — 비금액 정정 시 실제 손실 없음");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    conversionPrice: 5_000,
    lowestAdjustmentPrice: 9_000,
    legacyNote: "하한 노트",
    recipientDetails: legacy().recipientDetails,
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  c.add("GET 표시 extracted.lowestAdjustmentPrice === null (9000>5000 불가능 조합을 표시에서 제외)", got.json.extracted.lowestAdjustmentPrice === null, got.json.extracted.lowestAdjustmentPrice);
  c.add("GET extractionVersion.lowestAdjustmentPrice === 9000 (저장 원본)", got.json.extractionVersion.lowestAdjustmentPrice === 9000);
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "E03 정정" })), csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("저장 정본: lowestAdjustmentPrice 9000 보존(실손실 없음)·legacyNote 갱신", db.normal.lowestAdjustmentPrice === 9000 && db.normal.conversionPrice === 5000 && db.normal.legacyNote === "E03 정정", db.normal);
  c.add("세력지도 사본: lowestAdjustmentPrice 9000 보존", db.backfill.lowestAdjustmentPrice === 9000 && db.backfill.siblingOnlyField === "keep", db.backfill);
  return c.finish();
}

// E-04: 사채 레코드 convertibleShares 0 → 표시 계산값(200000) — 비금액 정정이 원본 0을 덮어쓰지 않음
async function e04(csrf) {
  const c = newCase("E-04", "EXT-R2-08", "사채 레코드 convertibleShares 0→표시 계산값 — 비금액 정정이 원본 0을 덮어쓰지 않음");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 2_000_000_000,
    outstandingBonds: [{ round: "1회차", balance: 1_000_000_000, conversionPrice: 5_000, convertibleShares: 0 }],
    recipientDetails: legacy().recipientDetails,
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  c.add("GET 표시 bond.convertibleShares 계산값 200000", got.json.extracted.outstandingBonds[0].convertibleShares === 200000);
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "E04 정정" })), csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("저장 정본: bond.convertibleShares 표시 계산값 200000 미기입 — 값 도메인 계약(0→null)·balance/conversionPrice 유지", db.normal.outstandingBonds[0].convertibleShares === null && db.normal.outstandingBonds[0].convertibleShares !== 200000 && db.normal.outstandingBonds[0].balance === 1_000_000_000 && db.normal.outstandingBonds[0].conversionPrice === 5000, { bond0: db.normal.outstandingBonds[0], gateIssues: (db.normal.gateIssues ?? []).filter((g) => String(g.code).startsWith("value_domain")) });
  c.add("세력지도 사본: bond.convertibleShares 0 보존(사본은 값 도메인 게이트를 지나지 않음)", db.backfill.outstandingBonds[0].convertibleShares === 0 && db.backfill.siblingOnlyField === "keep", db.backfill.outstandingBonds[0]);
  return c.finish();
}

// E-05: conversionPriceHistory 꼬리 중복 블록 — 표시 정규화가 지우는 원본 이력이 훼손되지 않음
async function e05(csrf) {
  const c = newCase("E-05", "EXT-R2-08", "conversionPriceHistory 꼬리 중복 — 표시 정규화가 지우는 원본 이력 보존");
  const r = nextReceipt();
  const S0 = { fundingAmount: 2_000_000_000, conversionPrice: 2_761, conversionPriceHistory: [3629, 3044, 2761, 3044, 2761], recipientDetails: legacy().recipientDetails };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  c.add("GET 표시 이력은 3구간(꼬리 중복 제거)", sameJson(got.json.extracted.conversionPriceHistory, [3629, 3044, 2761]), got.json.extracted.conversionPriceHistory);
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "E05 정정" })), csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("저장 정본: 원본 이력 5구간 보존·legacyNote 갱신", sameJson(db.normal.conversionPriceHistory, [3629, 3044, 2761, 3044, 2761]) && db.normal.legacyNote === "E05 정정", db.normal.conversionPriceHistory);
  c.add("세력지도 사본: 원본 이력 5구간 보존", sameJson(db.backfill.conversionPriceHistory, [3629, 3044, 2761, 3044, 2761]) && db.backfill.siblingOnlyField === "keep", db.backfill.conversionPriceHistory);
  return c.finish();
}

// E-06: outstandingBonds 배열 원소별 정규화 값 — 비금액 정정이 배열 형상을 바꾸지 않음
async function e06(csrf) {
  const c = newCase("E-06", "EXT-R2-08", "outstandingBonds 레코드별 정규화 값 — 비금액 정정이 원본 배열 형상을 바꾸지 않음");
  const r = nextReceipt();
  const bonds = [
    { round: "1회차", balance: 500_000_000, conversionPrice: 5_000, convertibleShares: 0 },
    { round: "2회차", balance: 200_000_000, conversionPrice: 4_000, lowestAdjustmentPrice: 3_000, convertibleShares: 50_000 },
  ];
  const S0 = { fundingAmount: 700_000_000, outstandingBonds: bonds, recipientDetails: legacy().recipientDetails };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  c.add("GET 표시 bond0는 키 2개 추가(정규화: lowestAdjustmentPrice null·convertibleShares 100000)", got.json.extracted.outstandingBonds[0].lowestAdjustmentPrice === null && got.json.extracted.outstandingBonds[0].convertibleShares === 100000);
  c.add("GET extractionVersion bond0는 원본 형상 그대로", !has(got.json.extractionVersion.outstandingBonds[0], "lowestAdjustmentPrice") && got.json.extractionVersion.outstandingBonds[0].convertibleShares === 0);
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, legacyNote: "E06 정정" })), csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const savedBonds = db.normal.outstandingBonds ?? [];
  c.add("저장 정본: bond0에 lowestAdjustmentPrice 키 역유입 없음·표시 계산값 100000 미기입(값 도메인 0→null)·bond1 원본 그대로",
    savedBonds[0] && !has(savedBonds[0], "lowestAdjustmentPrice") && savedBonds[0].convertibleShares === null && savedBonds[0].balance === 500_000_000 && sameJson(savedBonds[1], bonds[1]) && db.normal.legacyNote === "E06 정정", savedBonds);
  c.add("세력지도 사본: outstandingBonds 원본과 깊은 일치(형상 변화 0)", sameJson(db.backfill.outstandingBonds, bonds) && db.backfill.siblingOnlyField === "keep", db.backfill.outstandingBonds);
  return c.finish();
}

// E-07: 중첩 의도 변경(사채 레코드 balance만 수정) → 변경분만 원본에 반영, 손대지 않은 파생 필드는 유지
async function e07(csrf) {
  const c = newCase("E-07", "EXT-R2-08", "중첩 의도 변경(outstandingBonds[0].balance만) → 변경분만 반영, 손대지 않은 파생 필드는 유지");
  const r = nextReceipt();
  const bonds = [
    { round: "1회차", balance: 500_000_000, conversionPrice: 5_000, convertibleShares: 0 },
    { round: "2회차", balance: 200_000_000, conversionPrice: 4_000, lowestAdjustmentPrice: 3_000, convertibleShares: 50_000 },
  ];
  const S0 = { fundingAmount: 700_000_000, outstandingBonds: bonds, recipientDetails: legacy().recipientDetails };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => {
    d.outstandingBonds[0].balance = 600_000_000;
    return d;
  }), csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  const b0 = db.normal.outstandingBonds?.[0];
  c.add("저장 정본 bond0: balance 600000000 반영, 표시 재계산값 120000 미기입(값 도메인 0→null)", b0?.balance === 600_000_000 && b0?.convertibleShares === null && b0?.convertibleShares !== 120_000, b0);
  c.add("저장 정본 bond0: 손대지 않은 lowestAdjustmentPrice 키 없음 유지", b0 && !has(b0, "lowestAdjustmentPrice"), b0);
  c.add("저장 정본 bond1: 원본 그대로", sameJson(db.normal.outstandingBonds?.[1], bonds[1]), db.normal.outstandingBonds?.[1]);
  const wantSiblingBonds = [{ ...bonds[0], balance: 600_000_000 }, bonds[1]];
  c.add("세력지도 사본: bond0 balance만 반영·convertibleShares 0 유지·lowestAdjustmentPrice 키 없음·siblingOnlyField 보존", sameJson(db.backfill.outstandingBonds, wantSiblingBonds) && db.backfill.siblingOnlyField === "keep", db.backfill.outstandingBonds);
  return c.finish();
}

// E-08: 사용자가 파생 필드를 명시적으로 바꾸면 저장된다(의도 변경은 차단하지 않음)
async function e08(csrf) {
  const c = newCase("E-08", "EXT-R2-08", "파생 필드(marketCapRatio·useOfFunds) 명시적 변경은 저장(의도 변경 보존)");
  const r = nextReceipt();
  const S0 = {
    fundingAmount: 100_000_000_000,
    legacyNote: "의도 노트",
    useOfFundsItems: [{ purpose: "시설자금", amount: 50_000_000_000 }],
    recipientDetails: [{ name: "의도투자조합", investmentAmount: 100_000_000_000, investmentRatio: 100, relationship: "계열회사" }],
  };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" }, { marketCap: 1_000_000_000_000 });
  const got = await getReport(id);
  c.add("GET 표시 파생값: marketCapRatio 10·useOfFunds 문자열", got.json.extracted.marketCapRatio === 10 && typeof got.json.extracted.useOfFunds === "string");
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => {
    d.marketCapRatio = 12.5;
    d.useOfFunds = "사용자 직접 입력 자금 용도";
    return d;
  }), csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("저장 정본: 명시 변경 marketCapRatio 12.5·useOfFunds 문자열 반영", db.normal.marketCapRatio === 12.5 && db.normal.useOfFunds === "사용자 직접 입력 자금 용도", { ratio: db.normal.marketCapRatio, useOfFunds: db.normal.useOfFunds });
  c.add("세력지도 사본: 명시 변경 반영·siblingOnlyField 보존", db.backfill.marketCapRatio === 12.5 && db.backfill.useOfFunds === "사용자 직접 입력 자금 용도" && db.backfill.siblingOnlyField === "keep");
  const gotAfter = await getReport(id);
  c.add("저장 후 GET 표시: 명시 변경값 유지(12.5)", gotAfter.json.extracted?.marketCapRatio === 12.5, gotAfter.json.extracted?.marketCapRatio);
  return c.finish();
}

// E-09: 금액 정정 왕복 보존(신규 편집기 2회 연속) — 비금액 정정 후에도 금액 정정 정상
async function e09(csrf) {
  const c = newCase("E-09", "EXT-R2-08", "금액 정정 왕복 보존(신규 편집기 2회 연속) — 숫자 행 필드·사본 보존");
  const r = nextReceipt(); const S0 = numeric();
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  const res1 = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, fundingAmount: 2_500_000_000 })), csrf);
  c.add("1차 금액 정정 POST 200", res1.status === 200, { status: res1.status, error: res1.json?.error });
  const got2 = await getReport(id);
  const res2 = await postReport(id, newClientBody(got2.json.extracted, got2.json.extractionVersion, (d) => ({ ...d, fundingAmount: 2_700_000_000 }), REASON2), csrf);
  c.add("2차 금액 정정 POST 200", res2.status === 200, { status: res2.status, error: res2.json?.error });
  const db = await dbExtracted(r);
  c.add("저장 정본: fundingAmount 2700000000·lowestAdjustmentPrice 3000·conversionPrice 5000 유지", db.normal.fundingAmount === 2_700_000_000 && db.normal.lowestAdjustmentPrice === 3000 && db.normal.conversionPrice === 5000, db.normal);
  c.add("세력지도 사본: fundingAmount 2700000000·siblingOnlyField 보존", db.backfill.fundingAmount === 2_700_000_000 && db.backfill.siblingOnlyField === "keep", db.backfill);
  c.add("이력 2건", (await historyRows(r)).length === 2);
  return c.finish();
}

// E-09b: 금액 정정 — 키 누락 레거시 행에서 금액 정정 → 저장본에 키 역유입 없음
async function e09b(csrf) {
  const c = newCase("E-09b", "EXT-R2-08", "금액 정정(키 누락 레거시 행) → 금액 반영·lowestAdjustmentPrice 키 역유입 없음");
  const r = nextReceipt(); const S0 = legacy();
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, fundingAmount: 2_200_000_000 })), csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("저장 정본: fundingAmount 2200000000 반영·lowestAdjustmentPrice 키 없음", db.normal.fundingAmount === 2_200_000_000 && !has(db.normal, "lowestAdjustmentPrice"), db.normal);
  c.add("세력지도 사본: fundingAmount 반영·키 없음·siblingOnlyField 보존", db.backfill.fundingAmount === 2_200_000_000 && !has(db.backfill, "lowestAdjustmentPrice") && db.backfill.siblingOnlyField === "keep", db.backfill);
  return c.finish();
}

// E-10: 금액(fundingAmount) 정정 시 표시 비율(marketCapRatio) 파생값은 저장되지 않음(파생값은 새 금액 기준으로 재계산 표시)
async function e10(csrf) {
  const c = newCase("E-10", "EXT-R2-08", "금액 정정 시 표시 비율(marketCapRatio) 파생값 비저장 — 표시는 새 금액 기준 재계산");
  const r = nextReceipt();
  const S0 = { fundingAmount: 100_000_000_000, legacyNote: "비율 노트", recipientDetails: [{ name: "재계산조합", investmentAmount: 100_000_000_000, investmentRatio: 100 }] };
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" }, { marketCap: 1_000_000_000_000 });
  const got = await getReport(id);
  c.add("GET 표시 marketCapRatio 10", got.json.extracted.marketCapRatio === 10);
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => ({ ...d, fundingAmount: 120_000_000_000 })), csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("저장 정본: fundingAmount 120000000000·marketCapRatio 키 없음", db.normal.fundingAmount === 120_000_000_000 && !has(db.normal, "marketCapRatio"), db.normal);
  const gotAfter = await getReport(id);
  c.add("저장 후 GET 표시 marketCapRatio 12(저장 비율 고정이 아닌 새 금액 파생)", gotAfter.json.extracted.marketCapRatio === 12, gotAfter.json.extracted.marketCapRatio);
  return c.finish();
}

// E-11: 의도적 키 삭제 — 초안에서 사용자가 키를 지우면 저장 원본에서도 삭제된다(변경 의도 반영)
async function e11(csrf) {
  const c = newCase("E-11", "EXT-R2-08", "초안에서 사용자가 지운 키(legacyNote)는 원본에서도 삭제(변경 의도 반영)");
  const r = nextReceipt(); const S0 = legacy();
  const { id } = await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const got = await getReport(id);
  const res = await postReport(id, newClientBody(got.json.extracted, got.json.extractionVersion, (d) => {
    delete d.legacyNote;
    d.fundingAmount = 2_100_000_000;
    return d;
  }), csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("저장 정본: legacyNote 삭제·fundingAmount 갱신·lowestAdjustmentPrice 키 없음", !has(db.normal, "legacyNote") && db.normal.fundingAmount === 2_100_000_000 && !has(db.normal, "lowestAdjustmentPrice"), db.normal);
  c.add("세력지도 사본: legacyNote 삭제·siblingOnlyField 보존", !has(db.backfill, "legacyNote") && db.backfill.siblingOnlyField === "keep", db.backfill);
  return c.finish();
}

// E-12: power-map(disclosure) 경로 — 비금액 정정 시 저장본·정본 사본에 정규화 키 역유입 없음
async function e12(csrf) {
  const c = newCase("E-12", "EXT-R2-08", "power-map(disclosure) 경로 비금액 정정 → 정규화 키 역유입 없음");
  const r = nextReceipt(); const S0 = legacy();
  await seedPair(r, S0, { ...S0, siblingOnlyField: "keep" });
  const source = await getPmSource(r, "disclosure");
  c.add("power-map 원천 GET은 저장 원본 그대로(키 누락)", sameJson(source.json.extracted, S0) && !has(source.json.extracted, "lowestAdjustmentPrice"), source.json.extracted);
  const draft = { ...clone(S0), legacyNote: "E12 피엠정정" };
  // power-map UI 모양: previousExtracted=GET 원천(저장 원본), previousVersion=같은 원본 버전
  const res = await postPm(r, "disclosure", { previousExtracted: clone(S0), previousVersion: clone(S0), extracted: draft, reason: REASON }, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("저장 정본: legacyNote 갱신·lowestAdjustmentPrice 키 없음·금액 유지", db.normal.legacyNote === "E12 피엠정정" && !has(db.normal, "lowestAdjustmentPrice") && db.normal.fundingAmount === 2_000_000_000, db.normal);
  c.add("세력지도 사본: legacyNote 갱신·키 없음·siblingOnlyField 보존", db.backfill.legacyNote === "E12 피엠정정" && !has(db.backfill, "lowestAdjustmentPrice") && db.backfill.siblingOnlyField === "keep", db.backfill);
  // power-map legacy 호환 경로(previousVersion 없음, 표시 투영 previous)도 200
  const draft2 = { ...clone(db.normal), legacyNote: "E12 피엠호환" };
  // 표시 투영 = buildDisplayExtracted 결과(정규화 키 null 포함)
  const display = { ...clone(db.normal), lowestAdjustmentPrice: null };
  const res2 = await postPm(r, "disclosure", { previousExtracted: display, extracted: { ...display, legacyNote: "E12 피엠호환" }, reason: REASON2 }, csrf);
  c.add("구 클라이언트 호환 경로(표시 투영 previous) → 200", res2.status === 200, { status: res2.status, error: res2.json?.error });
  const db2 = await dbExtracted(r);
  c.add("호환 경로 저장 후에도 lowestAdjustmentPrice 키 없음", db2.normal.legacyNote === "E12 피엠호환" && !has(db2.normal, "lowestAdjustmentPrice") && !has(db2.backfill, "lowestAdjustmentPrice"), { normal: db2.normal, backfill: db2.backfill });
  return c.finish();
}

// E-13: power-map(backfill) 경로 — 정규화 키 역유입 없음 + sibling(정본) 보존
async function e13(csrf) {
  const c = newCase("E-13", "EXT-R2-08", "power-map(backfill) 경로 비금액 정정 → 정규화 키 역유입 없음·정본 사본 보존");
  const r = nextReceipt();
  const S0 = { fundingAmount: 150_000_000, legacyNote: "백필 노트", recipientDetails: [{ name: "백필투자자", investmentAmount: 150_000_000, investmentRatio: 100, relationship: "계열회사" }] };
  await seedPair(r, { ...S0, normalOnlyField: "keep-normal" }, S0);
  const source = await getPmSource(r, "backfill");
  c.add("backfill 원천 GET은 저장 원본 그대로(키 누락)", sameJson(source.json.extracted, S0) && !has(source.json.extracted, "lowestAdjustmentPrice"));
  const draft = { ...clone(S0), legacyNote: "E13 백필정정" };
  const res = await postPm(r, "backfill", { previousExtracted: clone(S0), previousVersion: clone(S0), extracted: draft, reason: REASON }, csrf);
  c.add("POST 200", res.status === 200, { status: res.status, error: res.json?.error });
  const db = await dbExtracted(r);
  c.add("backfill 원본: legacyNote 갱신·lowestAdjustmentPrice 키 없음", db.backfill.legacyNote === "E13 백필정정" && !has(db.backfill, "lowestAdjustmentPrice"), db.backfill);
  c.add("정본 사본: legacyNote 갱신·normalOnlyField 보존·키 없음", db.normal.legacyNote === "E13 백필정정" && db.normal.normalOnlyField === "keep-normal" && !has(db.normal, "lowestAdjustmentPrice"), db.normal);
  return c.finish();
}

async function main() {
  client = new pg.Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();
  await q("INSERT INTO dart_admin_sessions (token_hash, csrf_hash, expires_at) VALUES ($1, 'r3b-csrf', $2)",
    [HASH, new Date("2199-01-01T00:00:00.000Z")]);
  const server = createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
  const startedAt = new Date().toISOString();
  try {
    const s = await httpCall({ method: "GET", path: "/api/admin/auth/session", csrf: false });
    const csrfToken = s.json?.csrfToken;
    if (s.status !== 200 || typeof csrfToken !== "string") throw new Error(`session bootstrap failed: ${s.status}`);
    const fns = [v01, v02, v03, v04, v05, v06, v07, v08, e01, e02, e03, e04, e05, e06, e07, e08, e09, e09b, e10, e11, e12, e13];
    for (const fn of fns) {
      const c = await fn(csrfToken);
      console.log(`${c.pass ? "PASS" : "FAIL"} ${c.caseId} [${c.group}] ${c.title}` + (c.pass ? "" : ` ${JSON.stringify(c.checks.filter((x) => !x.pass)).slice(0, 600)}`));
    }
    const summary = {
      phase: PHASE, tree: TREE, startedAt, finishedAt: new Date().toISOString(),
      total: cases.length,
      pass: cases.filter((c) => c.pass).length,
      fail: cases.filter((c) => !c.pass).length,
      checks: cases.reduce((n, c) => n + c.checks.length, 0),
      checksPass: cases.reduce((n, c) => n + c.checks.filter((x) => x.pass).length, 0),
      failedCases: cases.filter((c) => !c.pass).map((c) => c.caseId),
    };
    writeFileSync(`${OUT_DIR}/r3b-verify.json`, JSON.stringify({ summary, cases }, null, 2) + "\n");
    console.log("SUMMARY", JSON.stringify(summary));
  } finally {
    if (typeof server.closeAllConnections === "function") server.closeAllConnections();
    await new Promise((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
    await client.end();
  }
}

await main().then(() => {
  process.exit(cases.some((c) => !c.pass) ? 1 : 0);
}).catch((error) => {
  try { writeFileSync(`${OUT_DIR}/r3b-verify.json`, JSON.stringify({ error: String(error && error.stack || error), cases }, null, 2) + "\n"); } catch {}
  console.error(error);
  process.exit(2);
});
