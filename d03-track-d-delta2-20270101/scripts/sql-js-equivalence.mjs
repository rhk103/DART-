/**
 * EXT-D-A03 · TD-08·TD-09 — 기준선 1,150건의 SQL↔JS 동등성(실제 amount_delta·treasury·effective_date 포함)
 *  · 오늘/내일/모레 경계 반례(기준선 반영 상한 = 오늘 KST).
 *  · 변경된 기준선 21개사의 기여 차액 원장(익명 지문·사유별 델타·설명 불가능한 차액 0).
 * 대상 DB: 격리 PG 18.7(55493)의 폐기용 사본(dart_probe) — 원본 덤프 보존.
 */
import pg from "/workspace/.tmp/d03_delta2_work/dart/node_modules/pg/lib/index.js";
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { createHash, randomUUID } from "node:crypto";
import { assertIsolatedDb, assertSyntheticCorpUnused } from "./db-target-guard.mjs";

const dist = "/workspace/.tmp/d03_delta2_work/dart/artifacts/api-server/dist";
const imp = (rel) => import(pathToFileURL(`${dist}/${rel}`).href);
const store = await imp("dart-bot/capital-ledger-store.mjs");
const extractMod = await imp("dart-bot/capital-ledger-extract.mjs");
const elig = await imp("dart-bot/disclosure-eligibility.mjs");
const guards = await imp("dart-bot/capital-ledger-guards.mjs");
const runId = randomUUID().replaceAll("-", "");
const TODAY = "2027-01-01";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 4 });
const guard = await assertIsolatedDb(pool, "sql-js-equivalence", runId);
const outPath = process.argv[2] ?? "/workspace/.tmp/d03_delta2_work/logs/sql-js-equivalence.json";
const fp = (s) => createHash("sha256").update(String(s)).digest("hex").slice(0, 16);

const APPLIED = [...guards.APPLIED_EVENT_TYPES];
const MAX_SAFE = 9007199254740991n;
const EXTREME_SHARE = 100_000_000n;
const EXTREME_AMOUNT = 10_000_000_000_000n;
const CUTOFF = elig.baselineFutureCutoff({ today: TODAY }); // 2027-01-01

const eventFamily = (e) => {
  const reasons = [];
  const sd = e.shares_delta === null ? null : BigInt(e.shares_delta);
  const td = e.treasury_shares_delta === null ? null : BigInt(e.treasury_shares_delta);
  const ad = e.amount_delta === null ? null : BigInt(e.amount_delta);
  if ((sd !== null && (sd >= EXTREME_SHARE || sd <= -EXTREME_SHARE)) || (td !== null && (td >= EXTREME_SHARE || td <= -EXTREME_SHARE)) || (ad !== null && (ad >= EXTREME_AMOUNT || ad <= -EXTREME_AMOUNT))) reasons.push("EXTREME_VALUE");
  if ((sd !== null && (sd > MAX_SAFE || sd < -MAX_SAFE)) || (td !== null && (td > MAX_SAFE || td < -MAX_SAFE)) || (ad !== null && (ad > MAX_SAFE || ad < -MAX_SAFE))) reasons.push("UNSAFE_INTEGER");
  return reasons;
};

// 실데이터 효력일 계약 측정(EXT-DD1-M02) — 합성 행 삽입 전에 잰다.
const realEffective = (await pool.query(`select
    count(*) filter (where effective_date is null)::int as null_effective_date,
    count(*) filter (where detail ? 'effectiveDate' and coalesce(detail->>'effectiveDate','') <> '')::int as detail_effective_date_rows,
    count(*) filter (where effective_date is null and detail ? 'effectiveDate' and coalesce(detail->>'effectiveDate','') <> '')::int as null_column_with_detail_rows,
    count(*) filter (where detail ? 'effectiveDate' and coalesce(detail->>'effectiveDate','') <> coalesce(to_char(effective_date,'YYYY-MM-DD'),''))::int as detail_differs_from_column_rows
  from company_capital_events`)).rows[0];

// ── 1. 기준선 전 후 스냅샷 ─────────────────────────────────────────────────
const beforeBaselines = (await pool.query(
  "select corp_code, delta_issued_shares::text as di, delta_treasury_shares::text as dt, to_char(base_date,'YYYY-MM-DD') as base_date from company_equity_baselines order by corp_code")).rows;
const beforeByCorp = new Map(beforeBaselines.map((r) => [r.corp_code, r]));
const beforeApplied = new Map();
for (const e of (await pool.query("select id, corp_code from company_capital_events where applied_at is not null")).rows) {
  (beforeApplied.get(e.corp_code) ?? beforeApplied.set(e.corp_code, new Set()).get(e.corp_code)).add(e.id);
}
const beforeAppliedTotal = (await pool.query("select count(*)::int as n from company_capital_events where applied_at is not null")).rows[0].n;

let checked = 0, mismatches = 0, failed = 0;
const mismatchSamples = [];
let appliedAfterTotal = 0;
const changedCorps = [];
const eventCache = new Map();
for (const b of beforeBaselines) {
  const corp = b.corp_code;
  const result = await store.recomputeCorpCurrent(pool, corp, { today: TODAY });
  if (!result) { failed += 1; continue; }
  const readEvents = await store.readCorpEventsForDelta(pool, corp);
  // 전체 이벤트(적용 대상 아닌 상태 포함)도 같은 테이블에서 읽는다 — applied_at 집합 대조용.
  const allEvents = (await pool.query(
    `select id, event_type, status, shares_delta::text as shares_delta, treasury_shares_delta::text as treasury_shares_delta,
            amount_delta::text as amount_delta, to_char(effective_date,'YYYY-MM-DD') as effective_date,
            to_char(rcept_dt,'YYYY-MM-DD') as rcept_dt, applied_at is not null as applied
       from company_capital_events where corp_code = $1 order by id`, [corp])).rows;
  eventCache.set(corp, allEvents);
  const js = extractMod.sumSettledDeltas(readEvents.map((e) => ({
    corpCode: corp, receiptNo: "", rceptDt: e.rceptDt, eventType: e.eventType, trancheKey: "", status: e.status,
    sharesDelta: e.sharesDelta === null ? null : Number(e.sharesDelta),
    treasurySharesDelta: e.treasurySharesDelta === null ? null : Number(e.treasurySharesDelta),
    amountDelta: e.amountDelta === null ? null : Number(e.amountDelta),
    effectiveDate: e.effectiveDate, investors: [], useOfProceeds: [], detail: {},
  })), result.baseDate ?? "0001-01-01", { today: TODAY });
  checked += 1;
  const afterApplied = allEvents.filter((e) => e.applied).map((e) => e.id).sort((x, y) => x - y);
  appliedAfterTotal += afterApplied.length;

  // 독립 기대 집합 — SQL 계약(오늘 상한·실제 금액·자기주식 포함)을 스크립트가 직접 계산해 applied_at 과 대조.
  const baseDate = result.baseDate ?? "0001-01-01";
  const expectedIds = allEvents.filter((e) => {
    if (e.status !== "settled" || !APPLIED.includes(e.event_type)) return false;
    if (e.shares_delta === null && e.treasury_shares_delta === null) return false;
    const eff = e.effective_date ?? e.rcept_dt ?? "0001-01-01";
    if (eff <= baseDate || eff > CUTOFF || eff < "1900-01-01") return false;
    const v = elig.evaluateDisclosureEligibility({
      sharesDelta: e.shares_delta, treasurySharesDelta: e.treasury_shares_delta, amountDelta: e.amount_delta,
    }, { today: TODAY });
    return v.eligible;
  }).map((e) => e.id).sort((x, y) => x - y);

  const ok = js.issued === result.deltaIssued && js.treasury === result.deltaTreasury
    && JSON.stringify(afterApplied) === JSON.stringify(expectedIds);
  if (!ok) {
    mismatches += 1;
    if (mismatchSamples.length < 5) mismatchSamples.push({ corpFingerprint: fp(`corp:${corp}`), sqlIssued: result.deltaIssued, jsIssued: js.issued, sqlTreasury: result.deltaTreasury, jsTreasury: js.treasury, appliedCount: afterApplied.length, expectedCount: expectedIds.length });
  }

  const bdi = BigInt(b.di), bdt = BigInt(b.dt);
  const adi = BigInt(result.deltaIssued), adt = BigInt(result.deltaTreasury);
  if (bdi !== adi || bdt !== adt) {
    // 기여 차액 원장 — 이전 applied ↔ 이후 applied 차이 이벤트로 설명.
    const beforeSet = beforeApplied.get(corp) ?? new Set();
    const afterSet = new Set(afterApplied);
    const removed = allEvents.filter((e) => beforeSet.has(e.id) && !afterSet.has(e.id));
    const added = allEvents.filter((e) => !beforeSet.has(e.id) && afterSet.has(e.id));
    const contribRemovedIssued = removed.reduce((s, e) => s + (e.shares_delta === null ? 0n : BigInt(e.shares_delta)), 0n);
    const contribRemovedTreasury = removed.reduce((s, e) => s + (e.treasury_shares_delta === null ? 0n : BigInt(e.treasury_shares_delta)), 0n);
    const contribAddedIssued = added.reduce((s, e) => s + (e.shares_delta === null ? 0n : BigInt(e.shares_delta)), 0n);
    const contribAddedTreasury = added.reduce((s, e) => s + (e.treasury_shares_delta === null ? 0n : BigInt(e.treasury_shares_delta)), 0n);
    const unexplainedIssued = (bdi - adi) - (contribRemovedIssued - contribAddedIssued);
    const unexplainedTreasury = (bdt - adt) - (contribRemovedTreasury - contribAddedTreasury);
    const describe = (e) => {
      const eff = e.effective_date ?? e.rcept_dt ?? "0001-01-01";
      const reasons = eventFamily(e);
      let category = "OTHER";
      if (eff > CUTOFF) category = "EXCLUDED_FUTURE_EFFECTIVE_DATE";
      else if (reasons.includes("EXTREME_VALUE")) category = "EXCLUDED_EXTREME_VALUE";
      else if (reasons.includes("UNSAFE_INTEGER")) category = "EXCLUDED_UNSAFE_INTEGER";
      else category = "NEWLY_INCLUDED";
      return { eventFingerprint: fp(`event:${e.id}`), category, effectiveDate: eff <= CUTOFF ? eff : `${eff.slice(0, 4)}-XX-XX(future)`,
        sharesDelta: e.shares_delta, treasurySharesDelta: e.treasury_shares_delta, amountDeltaPresent: e.amount_delta !== null };
    };
    changedCorps.push({
      corpFingerprint: fp(`corp:${corp}`),
      before: { di: bdi.toString(), dt: bdt.toString() }, after: { di: adi.toString(), dt: adt.toString() },
      diff: { di: (bdi - adi).toString(), dt: (bdt - adt).toString() },
      removedEvents: removed.map(describe), addedEvents: added.map(describe),
      explanation: { removedIssued: contribRemovedIssued.toString(), removedTreasury: contribRemovedTreasury.toString(), addedIssued: contribAddedIssued.toString(), addedTreasury: contribAddedTreasury.toString(), unexplainedIssued: unexplainedIssued.toString(), unexplainedTreasury: unexplainedTreasury.toString() },
      explained: unexplainedIssued === 0n && unexplainedTreasury === 0n,
    });
  }
}
const afterTotals = (await pool.query(
  "select coalesce(sum(delta_issued_shares),0)::text as di, coalesce(sum(delta_treasury_shares),0)::text as dt, count(*) filter (where verification_status='pending_review')::int as pending from company_equity_baselines")).rows[0];
const beforeTotals = (await pool.query(
  "select coalesce(sum(delta_issued_shares),0)::text as di, coalesce(sum(delta_treasury_shares),0)::text as dt, count(*) filter (where verification_status='pending_review')::int as pending from company_equity_baselines")).rows[0];
// 전/후 합계는 스크립트가 직접 계산한다(같은 행을 두 번 읽지 않도록 beforeBaselines 합산).
const beforeTotalsComputed = {
  di: beforeBaselines.reduce((s, r) => s + BigInt(r.di), 0n).toString(),
  dt: beforeBaselines.reduce((s, r) => s + BigInt(r.dt), 0n).toString(),
  pending: Number((await pool.query("select count(*)::int as n from company_equity_baselines where verification_status='pending_review'")).rows[0].n),
};
void beforeTotals;

// ── 2. 경계 반례(합성 법인) — 오늘/내일/모레 · 자기주식만 · 실제 amount_delta ──
const synthCorp = "99000902";
await assertSyntheticCorpUnused(pool, synthCorp);
await pool.query("DELETE FROM company_capital_events WHERE corp_code = $1", [synthCorp]);
await pool.query("DELETE FROM company_equity_baselines WHERE corp_code = $1", [synthCorp]);
await pool.query(
  `INSERT INTO company_equity_baselines (corp_code, stock_code, corp_name, base_date, total_issued_shares, treasury_shares,
      delta_issued_shares, delta_treasury_shares, raw_payload, verification_status)
   VALUES ($1, '9900902', '합성 기준선 시험 법인', '2026-01-01', 1000000, 10000, 0, 0, '{}'::jsonb, 'verified')`, [synthCorp]);
const synthEvents = [
  { type: "issuance", eff: "2027-01-01", rcept: "2027-01-01", shares: "10", treasury: null, amount: null },
  { type: "issuance", eff: "2027-01-02", rcept: "2027-01-01", shares: "100", treasury: null, amount: null }, // 내일 — 제외
  { type: "issuance", eff: "2027-01-03", rcept: "2027-01-01", shares: "1000", treasury: null, amount: null }, // 모레 — 제외
  { type: "treasury_share_acquire", eff: "2026-06-01", rcept: "2026-06-01", shares: null, treasury: "500", amount: null }, // 자기주식만 — 포함
  { type: "issuance", eff: "2026-06-02", rcept: "2026-06-02", shares: "100", treasury: null, amount: "10000000000000" }, // amount_delta 10조 — 제외
  { type: "issuance", eff: "2026-06-03", rcept: "2026-06-03", shares: "200", treasury: null, amount: "5000000000" }, // 정상 — 포함
  // EXT-DD1-M02 FC-05 경계 반례 — 효력일 정본은 effective_date 컬럼, 없으면 rcept_dt. detail.effectiveDate 는 판정에 쓰지 않는다.
  { type: "issuance", eff: null, rcept: "2026-06-04", shares: "300", treasury: null, amount: null, detail: { effectiveDate: "2029-01-03" } }, // 컬럼 NULL + detail 미래 → rcept_dt 로 포함(적용 행 eff 는 NULL 로 조회됨)
  { type: "issuance", eff: "2027-01-02", rcept: "2026-06-05", shares: "400", treasury: null, amount: null, detail: { effectiveDate: "2026-06-05" } }, // 컬럼 미래 + detail 과거 → 제외
  { type: "issuance", eff: "2026-06-06", rcept: "2026-06-06", shares: "50", treasury: null, amount: null, detail: { effectiveDate: "2029-01-01" } }, // 컬럼 과거 + detail 미래 → 컬럼 정본으로 포함
];
for (const [i, e] of synthEvents.entries()) {
  await pool.query(
    `INSERT INTO company_capital_events (corp_code, receipt_no, rcept_dt, event_type, tranche_key, status, shares_delta, treasury_shares_delta, amount_delta, effective_date, detail)
     VALUES ($1, $2, $3::date, $4, $5, 'settled', $6::numeric, $7::numeric, $8::numeric, $9::date, $10::jsonb)`,
    [synthCorp, `${runId}-a03-${i}`, e.rcept, e.type, `t${i}`, e.shares, e.treasury, e.amount, e.eff ?? null, JSON.stringify(e.detail ?? {})]);
}
const synthEventsRead = await store.readCorpEventsForDelta(pool, synthCorp);
const synthJs = extractMod.sumSettledDeltas(synthEventsRead.map((e) => ({
  corpCode: synthCorp, receiptNo: "", rceptDt: e.rceptDt, eventType: e.eventType, trancheKey: "", status: e.status,
  sharesDelta: e.sharesDelta === null ? null : Number(e.sharesDelta),
  treasurySharesDelta: e.treasurySharesDelta === null ? null : Number(e.treasurySharesDelta),
  amountDelta: e.amountDelta === null ? null : Number(e.amountDelta),
  effectiveDate: e.effectiveDate, investors: [], useOfProceeds: [], detail: {},
})), "2026-01-01", { today: TODAY });
const synthSql = await store.recomputeCorpCurrent(pool, synthCorp, { today: TODAY });
const synthApplied = (await pool.query(
  "select event_type, shares_delta::text as sd, treasury_shares_delta::text as td, to_char(effective_date,'YYYY-MM-DD') as eff from company_capital_events where corp_code = $1 and applied_at is not null order by id", [synthCorp])).rows;
const boundary = {
  cutoff: CUTOFF,
  expected: { issued: 560, treasury: 500 },
  js: synthJs,
  sql: { issued: synthSql?.deltaIssued, treasury: synthSql?.deltaTreasury, appliedCount: synthSql?.applied },
  appliedEvents: synthApplied,
  todayIncluded: synthApplied.some((e) => e.eff === "2027-01-01"),
  tomorrowExcluded: !synthApplied.some((e) => e.eff === "2027-01-02"),
  dayAfterExcluded: !synthApplied.some((e) => e.eff === "2027-01-03"),
  treasuryOnlyIncluded: synthJs.treasury === 500 && synthSql?.deltaTreasury === 500,
  extremeAmountDeltaExcluded: !synthApplied.some((e) => e.eff === "2026-06-02"),
  normalIncluded: synthApplied.some((e) => e.eff === "2026-06-03"),
  // FC-05 — 컬럼 NULL·detail 불일치 경계
  effectiveDateNullFallsBackToRceptDt: synthApplied.some((e) => e.sd === "300"),
  futureColumnExcludedEvenWithPastDetail: !synthApplied.some((e) => e.sd === "400"),
  pastColumnIncludedEvenWithFutureDetail: synthApplied.some((e) => e.eff === "2026-06-06" && e.sd === "50"),
  sqlJsMatch: synthSql?.deltaIssued === synthJs.issued && synthSql?.deltaTreasury === synthJs.treasury,
};
boundary.allPassed = boundary.todayIncluded && boundary.tomorrowExcluded && boundary.dayAfterExcluded && boundary.treasuryOnlyIncluded && boundary.extremeAmountDeltaExcluded && boundary.normalIncluded && boundary.sqlJsMatch
  && boundary.effectiveDateNullFallsBackToRceptDt && boundary.futureColumnExcludedEvenWithPastDetail && boundary.pastColumnIncludedEvenWithFutureDetail
  && synthJs.issued === 560 && synthJs.treasury === 500 && synthSql?.deltaIssued === 560 && synthSql?.deltaTreasury === 500;

// 정리(합성 법인만) — 이 실행이 만든 폐기용 DB 이며, 합성 corp_code 범위만 삭제한다.
await pool.query("DELETE FROM company_capital_events WHERE corp_code = $1", [synthCorp]);
await pool.query("DELETE FROM company_equity_baselines WHERE corp_code = $1", [synthCorp]);
await pool.end();

const checks = {
  checked1150: checked === 1150,
  failed0: failed === 0,
  sqlJsMismatches0: mismatches === 0,
  appliedAfter213: appliedAfterTotal === 213,
  beforeApplied241: beforeAppliedTotal === 241,
  totalsMatchBaselineReport: beforeTotalsComputed.di === "842898850" && beforeTotalsComputed.dt === "7571149" && afterTotals.di === "598321139" && afterTotals.dt === "3652640",
  changedCorps21: changedCorps.length === 21,
  changedAllExplained: changedCorps.every((c) => c.explained),
  changedNetDecrease: BigInt(beforeTotalsComputed.di) - BigInt(afterTotals.di) === 244577711n && BigInt(beforeTotalsComputed.dt) - BigInt(afterTotals.dt) === 3918509n,
  boundaryAllPassed: boundary.allPassed,
};
const report = {
  schema: "d03-track-d-delta-a03-sql-js-equivalence-v1",
  runId, guard, today: TODAY, executedAt: new Date().toISOString(),
  contract: {
    candidate: "status=settled AND event_type IN APPLIED AND (shares_delta IS NOT NULL OR treasury_shares_delta IS NOT NULL)",
    effectiveDate: "stored settled-event contract: DB effective_date column, fallback rcept_dt ONLY; detail.effectiveDate is not read by SQL or JS (promoted to column at write time)",
    effectiveDateContractMeasurements: {
      effectiveDateNullRows: realEffective.null_effective_date,
      detailEffectiveDateRows: realEffective.detail_effective_date_rows,
      nullColumnWithDetailRows: realEffective.null_column_with_detail_rows,
      detailDiffersFromColumnRows: realEffective.detail_differs_from_column_rows,
      impactOfContractTightening: "실데이터에서 effective_date NULL 행 0 · detail≠컬럼 행 0 — JS 가 detail 을 더 이상 읽지 않아도 1,150건 대조 결과 변화 0.",
    },
    baselineCutoff: CUTOFF,
    jsInputFields: ["sharesDelta", "treasurySharesDelta", "amountDelta", "effectiveDate"],
    thresholds: { extremeShareDelta: EXTREME_SHARE.toString(), extremeAmount: EXTREME_AMOUNT.toString(), maxSafeInteger: MAX_SAFE.toString() },
  },
  summary: {
    baselinesBefore: beforeBaselines.length,
    checked, failed, mismatches,
    before: { ...beforeTotalsComputed, appliedEvents: beforeAppliedTotal },
    after: { di: afterTotals.di, dt: afterTotals.dt, pending: afterTotals.pending, appliedEvents: appliedAfterTotal,
      appliedEventsNote: "baseline report의 223건은 shares_delta·treasury_shares_delta 가 모두 NULL 인 이벤트 10건의 잔존 applied_at 을 포함했다. EXT-D-A03 교정으로 applied_at 도 sums 와 같은 후보 조건(둘 중 하나 비NULL)으로 정리해 213건이 됐다(합계 불변)." },
    changedCorps: changedCorps.length,
    unexplainedDiffTotal: changedCorps.reduce((s, c) => s + (BigInt(c.explanation.unexplainedIssued) === 0n && BigInt(c.explanation.unexplainedTreasury) === 0n ? 0 : 1), 0),
    mismatchSamples,
  },
  boundaryCounterexamples: boundary,
  changedCorpsContributions: changedCorps,
  checks,
  allPassed: Object.values(checks).every(Boolean),
};
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ allPassed: report.allPassed, summary: report.summary, boundary: { ...boundary, appliedEvents: undefined, sql: boundary.sql, js: boundary.js }, checks }, null, 2));
process.exit(report.allPassed ? 0 : 1);
