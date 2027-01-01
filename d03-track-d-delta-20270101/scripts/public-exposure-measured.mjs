/**
 * EXT-D-A02 · TD-06·TD-07 — 실제 공개 HTTP(목록·상세) 응답 전수 측정.
 *  · 보류 후보의 공개 상세·목록에서 금융 숫자 무단 노출 0을 **실제 응답**으로 센다(상수 덧셈 아님).
 *  · 정상 형제 필드 보존, 부분합≠전체합(ledgerBalanceStatus), 전부 보류·조회 실패 표현을 확인한다.
 */
import pg from "/workspace/.tmp/d03_track_d_delta_work/D/node_modules/pg/lib/index.js";
import { createServer } from "node:http";
import { createHash } from "node:crypto";
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { randomUUID } from "node:crypto";
import { assertIsolatedDb } from "./db-target-guard.mjs";

const dist = "/workspace/.tmp/d03_track_d_delta_work/D/artifacts/api-server/dist";
const imp = (rel) => import(pathToFileURL(`${dist}/${rel}`).href);
const elig = await imp("dart-bot/disclosure-eligibility.mjs");
const store = await imp("dart-bot/capital-ledger-store.mjs");
const guards = await imp("dart-bot/capital-ledger-guards.mjs");
const app = (await imp("app.mjs")).default;
const runId = randomUUID().replaceAll("-", "");
const TODAY = "2027-01-01";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 3 });
const guard = await assertIsolatedDb(pool, "public-exposure-measured", runId);
const outPath = process.argv[2] ?? "/workspace/.tmp/d03_track_d_delta_work/db_logs/public-exposure-measured.json";

// 공개 범위 판정은 routes/public.ts 와 같은 조건을 DB에서 읽어 재현한다(is_fixture 제외 + 공개 범위 술어는 앱 라우트가 최종).
const rows = (await pool.query(
  `select id, receipt_no, to_char(report_date,'YYYY-MM-DD') as report_date, title, category, category_code,
          corp_code, corp_name, stock_code, status, is_fixture, extracted, summary, market_cap, chain_root_id, is_chain_latest,
          dispatch_started_at, parser_version, source_gone_at
     from dart_disclosures order by id`)).rows;

const SHARE_KEYS = ["newShares", "dilutionRate", "dilutionRatePostIssuance", "disclosedDilutionRate", "disclosedDilutionRatePostIssuance", "marketCapRatio", "conversionMarketCapRatio"];
const AMOUNT_KEYS = ["fundingAmount", "fundingAmountText"];
const shareReasons = new Set(["EXTREME_SHARES", "C01_SHARE_CANCELLATION_OVERPARSE", "UNSAFE_INTEGER", "AMOUNT_SAFE_INTEGER_OVERFLOW", "VALUE_PARSE_FAILED", "NUMERIC_OVERFLOW_FLAG", "PENDING_REVIEW", "UNVERIFIED_STATUS", "UNVERIFIED_FLAG", "FUTURE_DATE_ANOMALY", "FUTURE_EVENT_DATE", "PAST_DATE_ANOMALY", "INVALID_DATE", "DUPLICATE_EVENT", "DUPLICATE_GROUP_NON_REPRESENTATIVE", "ECONOMIC_IDENTITY_UNRESOLVED", "STATUS_BUCKET_NOT_ELIGIBLE"]);
const amountReasons = new Set(["EXTREME_AMOUNT", "UNSAFE_INTEGER", "AMOUNT_SAFE_INTEGER_OVERFLOW", "VALUE_PARSE_FAILED", "NUMERIC_OVERFLOW_FLAG", "PENDING_REVIEW", "UNVERIFIED_STATUS", "UNVERIFIED_FLAG", "FUTURE_DATE_ANOMALY", "FUTURE_EVENT_DATE", "PAST_DATE_ANOMALY", "INVALID_DATE", "DUPLICATE_EVENT", "DUPLICATE_GROUP_NON_REPRESENTATIVE", "ECONOMIC_IDENTITY_UNRESOLVED", "STATUS_BUCKET_NOT_ELIGIBLE"]);
const isShareHeld = (v) => !v.eligible && v.reasonCodes.some((c) => shareReasons.has(c));
const isAmountHeld = (v) => !v.eligible && v.reasonCodes.some((c) => amountReasons.has(c));

// 공개 범위(라우트와 동일한 술어를 dist 에서 재현) — 공개 행만 HTTP 측정 대상.
const feedMod = await imp("lib/public-feed-scope.mjs");
const publicRows = [];
for (const row of rows) {
  if (row.is_fixture) continue;
  const verdict = elig.evaluateDisclosureEligibility({
    id: row.id, receiptNo: row.receipt_no, title: row.title, category: row.category, categoryCode: row.category_code,
    corpCode: row.corp_code, reportDate: row.report_date, status: row.status, extracted: row.extracted ?? {},
  }, { today: TODAY });
  const okScope = typeof feedMod.isPublicFeedDisclosure === "function" ? feedMod.isPublicFeedDisclosure({
    ...row, receiptNo: row.receipt_no, reportDate: row.report_date, corpName: row.corp_name, isFixture: row.is_fixture,
  }) : true;
  if (!okScope) continue;
  const oldVerdict = elig.evaluateDisclosureRowEligibility(row.extracted ?? {}, { today: TODAY });
  publicRows.push({ row, verdict, oldVerdict });
}

const server = createServer(app);
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const base = `http://127.0.0.1:${server.address().port}`;
let httpCalls = 0;
async function getJson(path) {
  httpCalls += 1;
  const res = await fetch(`${base}${path}`);
  const text = await res.text();
  let json = null; try { json = text ? JSON.parse(text) : null; } catch { json = { parseError: true, text: text.slice(0, 200) }; }
  return { status: res.status, json };
}

// 보류 행(새 판정) + 종전 극단 신주 보류(109) ∪ 정상 표본
const heldRows = publicRows.filter((p) => !p.verdict.eligible);
const oldExtremeHeld = publicRows.filter((p) => !p.oldVerdict.eligible && p.oldVerdict.statusBucket === "HOLD_EXTREME_VALUE");
const heldSet = new Map();
for (const p of [...heldRows, ...oldExtremeHeld]) heldSet.set(p.row.id, p);
const normalSamples = publicRows.filter((p) => p.verdict.eligible && (p.row.extracted?.newShares !== undefined || p.row.extracted?.fundingAmount !== undefined)).slice(0, 40);

const fpId = (id) => createHash("sha256").update(`row:${id}`).digest("hex").slice(0, 16);
const toDigits = (v) => { if (v === null || v === undefined) return null; const s = String(v).replace(/[^\d-]/g, ""); return s === "" ? null : s; };
const numberVariants = (digits) => {
  if (!digits) return [];
  const variants = new Set([digits]);
  try { variants.add(BigInt(digits).toLocaleString("en-US")); } catch { /* ignore */ }
  return [...variants].filter((v) => v.length >= 4);
};
function findKeyPaths(value, target, path = "$", out = [], depth = 0) {
  if (depth > 14 || value === null || typeof value !== "object") return out;
  if (Array.isArray(value)) { value.forEach((v, i) => findKeyPaths(v, target, `${path}[${i}]`, out, depth + 1)); return out; }
  for (const [k, v] of Object.entries(value)) {
    if (k === target) out.push(`${path}.${k}`);
    findKeyPaths(v, target, `${path}.${k}`, out, depth + 1);
  }
  return out;
}
function findNonNullKeyPaths(value, target, path = "$", out = [], depth = 0) {
  if (depth > 14 || value === null || typeof value !== "object") return out;
  if (Array.isArray(value)) { value.forEach((v, i) => findNonNullKeyPaths(v, target, `${path}[${i}]`, out, depth + 1)); return out; }
  for (const [k, v] of Object.entries(value)) {
    if (k === target && v !== null && v !== undefined) out.push(`${path}.${k}`);
    findNonNullKeyPaths(v, target, `${path}.${k}`, out, depth + 1);
  }
  return out;
}
function collectLargeShareKeyLeaks(value, path = "$", out = [], depth = 0) {
  if (depth > 14 || value === null || typeof value !== "object") return out;
  if (Array.isArray(value)) { value.forEach((v, i) => collectLargeShareKeyLeaks(v, `${path}[${i}]`, out, depth + 1)); return out; }
  for (const [k, v] of Object.entries(value)) {
    if (/shares$/i.test(k) && (typeof v === "number" || typeof v === "string")) {
      const d = String(v).replace(/[^0-9-]/g, "");
      try { if (d && BigInt(d) >= 100000000n) out.push(`${path}.${k}`); } catch { /* ignore */ }
    }
    collectLargeShareKeyLeaks(v, `${path}.${k}`, out, depth + 1);
  }
  return out;
}
const NUMERIC_KEY_RE = /(amount|shares|price|balance|valuation|value|funding|issue|principal|face|limit|marketcap|cancel|acquired|disposed|holding|count)/i;
function collectUnsafeNumbers(value, key = "", path = "$", out = [], depth = 0) {
  if (depth > 14 || value === null || value === undefined) return out;
  if (typeof value === "number") { if (Number.isFinite(value) && Math.abs(value) > Number.MAX_SAFE_INTEGER) out.push(path); return out; }
  if (typeof value === "string") {
    if (!NUMERIC_KEY_RE.test(key)) return out;
    const digits = value.replace(/[^0-9-]/g, "");
    if (digits === "" || digits === "-") return out;
    try { const b = BigInt(digits); const abs = b < 0n ? -b : b; if (abs > 9007199254740991n) out.push(`${path}:${digits.slice(0, 6)}…`); } catch { /* ignore */ }
    return out;
  }
  if (Array.isArray(value)) { value.forEach((v, i) => collectUnsafeNumbers(v, key, `${path}[${i}]`, out, depth + 1)); return out; }
  if (typeof value === "object") { for (const [k, v] of Object.entries(value)) collectUnsafeNumbers(v, k, `${path}.${k}`, out, depth + 1); }
  return out;
}
function collectStrings(value, out = [], depth = 0) {
  if (depth > 10 || value === null || value === undefined) return out;
  if (typeof value === "string") { out.push(value); return out; }
  if (typeof value === "number") { out.push(String(value)); return out; }
  if (Array.isArray(value)) { for (const v of value) collectStrings(v, out, depth + 1); return out; }
  if (typeof value === "object") { for (const [k, v] of Object.entries(value)) { if (["id", "receiptNo", "corpCode", "stockCode", "dartUrl", "reportDate"].includes(k)) continue; collectStrings(v, out, depth + 1); } }
  return out;
}

const exposureHits = [];
const measured = { heldDetailChecked: 0, heldListChecked: 0, oldExtremeCount: oldExtremeHeld.length, heldCountyByBucket: {}, exposedValueHits: [], forbiddenKeyHits: [], summaryLeakHits: [], listItemsChecked: 0 };
for (const p of heldSet.values()) {
  const { row, verdict } = p;
  const heldShares = isShareHeld(verdict);
  const heldAmount = isAmountHeld(verdict);
  measured.heldCountyByBucket[verdict.statusBucket] = (measured.heldCountyByBucket[verdict.statusBucket] ?? 0) + 1;
  const detail = await getJson(`/api/public/disclosures/${row.id}`);
  measured.heldDetailChecked += 1;
  if (detail.status !== 200) { exposureHits.push({ kind: "detail_status", idFingerprint: fpId(row.id), status: detail.status }); continue; }
  const body = detail.json;
  if (body.eligibilityHold !== verdict.statusBucket) exposureHits.push({ kind: "hold_marker_missing", idFingerprint: fpId(row.id), expected: verdict.statusBucket, got: body.eligibilityHold });
  if (heldShares) {
    for (const key of SHARE_KEYS) {
      const paths = findKeyPaths(body, key);
      if (paths.length > 0) measured.forbiddenKeyHits.push({ idFingerprint: fpId(row.id), key, paths });
    }
    if (body.dilutionRateDisplay !== null && body.dilutionRateDisplay !== undefined) exposureHits.push({ kind: "dilutionRateDisplay_exposed", idFingerprint: fpId(row.id) });
    const bigShareKeys = collectLargeShareKeyLeaks(body.extracted ?? {});
    if (bigShareKeys.length > 0) measured.forbiddenKeyHits.push({ idFingerprint: fpId(row.id), key: "nested_extreme_shares", paths: bigShareKeys });
    if (verdict.reasonCodes.includes("EXTREME_SHARES")) {
      const nsDigits = toDigits(row.extracted?.newShares);
      const strings = collectStrings({ summary: body.summary });
      for (const variant of numberVariants(nsDigits)) {
        const re = new RegExp(`(^|[^0-9])${String(variant).replace(/,/g, "")}([^0-9]|$)`);
        if (strings.some((s) => re.test(s.replace(/,/g, "")))) measured.summaryLeakHits.push({ idFingerprint: fpId(row.id), field: "newShares_value", variant });
      }
    }
  }
  if (heldAmount) {
    const topHits = findNonNullKeyPaths({ fundingAmount: body.fundingAmount }, "fundingAmount");
    if (topHits.length > 0) measured.forbiddenKeyHits.push({ idFingerprint: fpId(row.id), key: "fundingAmount_top", paths: topHits });
    for (const key of AMOUNT_KEYS) {
      const paths = findKeyPaths(body.extracted ?? {}, key);
      if (paths.length > 0) measured.forbiddenKeyHits.push({ idFingerprint: fpId(row.id), key, paths });
    }
    if (verdict.reasonCodes.includes("EXTREME_AMOUNT")) {
      const faDigits = toDigits(row.extracted?.fundingAmount);
      const strings = collectStrings({ summary: body.summary });
      for (const variant of numberVariants(faDigits)) {
        const re = new RegExp(`(^|[^0-9])${String(variant).replace(/,/g, "")}([^0-9]|$)`);
        if (strings.some((s) => re.test(s.replace(/,/g, "")))) measured.summaryLeakHits.push({ idFingerprint: fpId(row.id), field: "fundingAmount_value", variant });
      }
    }
  }
  if (verdict.reasonCodes.includes("UNSAFE_INTEGER") || verdict.reasonCodes.includes("AMOUNT_SAFE_INTEGER_OVERFLOW")) {
    const unsafe = [...collectUnsafeNumbers(body.summary, "", "$.summary"), ...collectUnsafeNumbers(body.extracted, "", "$.extracted")];
    if (unsafe.length > 0) measured.forbiddenKeyHits.push({ idFingerprint: fpId(row.id), key: "unsafe_numeric_value", reasons: verdict.reasonCodes, paths: unsafe });
  }
}

// 목록 응답 — 보류 행의 카드 필드(폭넓게 표본: 각 statusBucket 별 최대 25건, 극단 신주 109 전수 포함)
const listTargets = new Map();
for (const p of oldExtremeHeld) listTargets.set(p.row.id, p);
let bucketCounts = {};
for (const p of heldSet.values()) {
  bucketCounts[p.verdict.statusBucket] = bucketCounts[p.verdict.statusBucket] ?? 0;
  if (bucketCounts[p.verdict.statusBucket] <= 30) listTargets.set(p.row.id, p);
}
const distinctSearches = new Map();
for (const p of listTargets.values()) distinctSearches.set(p.row.corp_name, p.row.stock_code || p.row.corp_name);
const checkedListItemIds = new Set();
for (const [corpName, stock] of distinctSearches) {
  for (let page = 1; page <= 6; page += 1) {
    const res = await getJson(`/api/public/disclosures?search=${encodeURIComponent(stock || corpName)}&pageSize=50&page=${page}`);
    if (res.status !== 200 || !Array.isArray(res.json?.items)) break;
    for (const item of res.json.items) {
      const p = listTargets.get(item.id);
      if (!p || checkedListItemIds.has(item.id)) continue;
      checkedListItemIds.add(item.id);
      measured.listItemsChecked += 1;
      measured.heldListChecked += 1;
      const heldShares = isShareHeld(p.verdict);
      const heldAmount = isAmountHeld(p.verdict);
      if (item.eligibilityHold !== p.verdict.statusBucket) exposureHits.push({ kind: "list_hold_marker_missing", idFingerprint: fpId(item.id), expected: p.verdict.statusBucket, got: item.eligibilityHold });
      if (heldShares) {
        for (const field of ["dilutionRate", "dilutionRateDisplay", "marketCapRatio"]) if (item[field] !== null && item[field] !== undefined) exposureHits.push({ kind: `list_${field}_exposed`, idFingerprint: fpId(item.id) });
      }
      if (heldAmount && item.fundingAmount !== null && item.fundingAmount !== undefined) exposureHits.push({ kind: "list_fundingAmount_exposed", idFingerprint: fpId(item.id) });
    }
    if (res.json.items.length < 50) break;
  }
}

// 정상 형제 필드 보존 표본
const normalPreserved = { checked: 0, preserved: 0, failures: [] };
for (const p of normalSamples) {
  const detail = await getJson(`/api/public/disclosures/${p.row.id}`);
  if (detail.status !== 200) continue;
  normalPreserved.checked += 1;
  const ex = p.row.extracted ?? {};
  let ok = true;
  if (ex.newShares !== undefined && detail.json.extracted?.newShares !== ex.newShares) ok = false;
  if (ex.fundingAmount !== undefined && detail.json.extracted?.fundingAmount === undefined) ok = false;
  if (ok) normalPreserved.preserved += 1; else if (normalPreserved.failures.length < 5) normalPreserved.failures.push(fpId(p.row.id));
}

// 부분합·전부 보류·완전(회사 원장) 대표 표본
const trancheRows = (await pool.query(
  `select id, corp_code, bond_kind, round_no, round_instance, to_char(issue_date,'YYYY-MM-DD') as issue_date,
          to_char(maturity_date,'YYYY-MM-DD') as maturity_date, issued_amount::text as issued_amount,
          outstanding_amount::text as outstanding_amount, potential_shares::text as potential_shares,
          verification_status, source_receipt_no, status, terms_detail
     from company_bond_tranches
    where coalesce(status,'active') not in ('matured','redeemed','withdrawn')`)).rows;
const byCorp = new Map();
for (const t of trancheRows) (byCorp.get(t.corp_code) ?? byCorp.set(t.corp_code, []).get(t.corp_code)).push(t);
const corpState = new Map();
for (const [corp, rs] of byCorp) {
  const live = rs.filter((r) => !guards.isMaturedTranche(r.maturity_date, TODAY) && (r.outstanding_amount === null || BigInt(r.outstanding_amount) > 0n));
  const gate = elig.applyTrancheEligibility(live.map((r) => ({ ...r, ...store.toTrancheEligibilityInput(r, corp), maturityDate: r.maturity_date })), { today: TODAY });
  const eligibleOut = gate.eligible.length;
  const held = gate.held.length;
  if (eligibleOut === 0 && held > 0) corpState.set(corp, { kind: "held", eligibleOut, held });
  else if (eligibleOut > 0 && held > 0) corpState.set(corp, { kind: "partial", eligibleOut, held });
  else if (eligibleOut > 0 && held === 0) corpState.set(corp, { kind: "complete", eligibleOut, held });
}
const ledgerCases = { partial: [], held: [], complete: [] };
const disclosureByCorp = new Map();
for (const p of publicRows) {
  if (!p.verdict.eligible) continue;
  const s = corpState.get(p.row.corp_code);
  if (!s) continue;
  const list = (disclosureByCorp.get(`${p.row.corp_code}:${s.kind}`) ?? []);
  if (list.length < 1) { list.push(p.row.id); disclosureByCorp.set(`${p.row.corp_code}:${s.kind}`, list); }
}
for (const kind of ["partial", "held", "complete"]) {
  for (const [key, ids] of disclosureByCorp) {
    if (!key.endsWith(`:${kind}`)) continue;
    if (ledgerCases[kind].length >= 3) break;
    const id = ids[0];
    const detail = await getJson(`/api/public/disclosures/${id}`);
    if (detail.status !== 200) continue;
    const b = detail.json;
    const expectedStatus = kind === "partial" ? "partial" : kind === "held" ? "held" : "complete";
    const pass = b.ledgerBalanceStatus === expectedStatus
      && b.ledgerBalanceConfirmed === (kind === "complete")
      && b.ledgerBondsHeld === (kind !== "complete")
      && (kind === "held" ? b.ledgerBonds.length === 0 : b.ledgerBonds.length > 0);
    ledgerCases[kind].push({ idFingerprint: fpId(id), status: b.ledgerBalanceStatus, confirmed: b.ledgerBalanceConfirmed, held: b.ledgerBondsHeld, bondCount: b.ledgerBonds.length, pass });
  }
}

server.close();
await pool.end();

const checks = {
  oldExtremeHeldCount109: measured.oldExtremeCount === 109,
  heldDetailAllChecked: measured.heldDetailChecked === heldSet.size,
  forbiddenKeyHits0: measured.forbiddenKeyHits.length === 0,
  exposedValueHits0: exposureHits.filter((h) => h.kind !== "list_item_not_found").length === 0,
  summaryLeakHits0: measured.summaryLeakHits.length === 0,
  normalFieldsPreserved: normalPreserved.checked > 0 && normalPreserved.failures.length === 0,
  ledgerPartialIsPartial: ledgerCases.partial.length > 0 && ledgerCases.partial.every((c) => c.pass),
  ledgerHeldIsNotZero: ledgerCases.held.length > 0 && ledgerCases.held.every((c) => c.pass),
  ledgerCompleteConfirmed: ledgerCases.complete.length > 0 && ledgerCases.complete.every((c) => c.pass),
};
const report = {
  schema: "d03-track-d-delta-a02-public-exposure-measured-v1",
  runId, guard, today: TODAY, executedAt: new Date().toISOString(),
  method: "real HTTP responses from built api-server (dist/app.mjs) on isolated PG 18.7 copy; counted every forbidden key/value in actual JSON",
  publicRowsTotal: publicRows.length,
  heldRowsTotal: heldSet.size,
  measured: { ...measured, checkedListItemIds: undefined },
  normalPreserved,
  ledgerCases,
  exposureHits,
  httpCalls,
  checks,
  allPassed: Object.values(checks).every(Boolean),
};
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ allPassed: report.allPassed, publicRowsTotal: report.publicRowsTotal, heldRowsTotal: report.heldRowsTotal, oldExtreme: measured.oldExtremeCount, heldDetailChecked: measured.heldDetailChecked, listItemsChecked: measured.listItemsChecked, forbiddenKeyHits: measured.forbiddenKeyHits.length, summaryLeakHits: measured.summaryLeakHits.length, exposureHits: exposureHits.length, normalPreserved, ledgerCases, checks, httpCalls }, null, 2));
process.exit(report.allPassed ? 0 : 1);
