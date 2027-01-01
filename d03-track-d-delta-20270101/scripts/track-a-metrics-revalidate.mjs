/**
 * D-03 Track D DELTA1 — Track A 소비 지표 실데이터 재검증 (격리 PG 18.7 55492, 폐기용 사본).
 *  · EXT-D-A01: C-07 중복 지표에서 상수 "0" 덧셈 제거 — 실제 제외 잔액/경제 신원 미확정 보류를 실측.
 *  · EXT-D-A02: 공개 노출은 이 스크립트에서 상수로 세지 않는다(실제 HTTP 측정은 public-exposure-measured.mjs).
 *  · EXT-D-A03: SQL↔JS 대조는 실제 amount_delta·treasury_shares_delta·effective_date 컬럼으로 수행.
 */
import pg from "/workspace/.tmp/d03_track_d_delta_work/D/node_modules/pg/lib/index.js";
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { randomUUID } from "node:crypto";
import { assertIsolatedDb } from "./db-target-guard.mjs";

const dist = "/workspace/.tmp/d03_track_d_delta_work/D/artifacts/api-server/dist";
const imp = (rel) => import(pathToFileURL(`${dist}/${rel}`).href);
const service = await imp("dart-bot/service.mjs");
const elig = await imp("dart-bot/disclosure-eligibility.mjs");
const extractMod = await imp("dart-bot/capital-ledger-extract.mjs");
const store = await imp("dart-bot/capital-ledger-store.mjs");
const guards = await imp("dart-bot/capital-ledger-guards.mjs");
const feed = await imp("lib/public-feed-scope.mjs");

const runId = randomUUID().replaceAll("-", "");
const TODAY = "2027-01-01";
const CUTOFF = elig.eligibilityFutureCutoff({ today: TODAY }); // 적격성 이상 탐지용 +1일
const BASELINE_CUTOFF = elig.baselineFutureCutoff({ today: TODAY }); // 기준선 반영 상한 = 오늘
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 4 });
const guard = await assertIsolatedDb(pool, "track-a-metrics-revalidate", runId);
const outPath = process.argv[2] ?? "/workspace/.tmp/d03_track_d_delta_work/db_logs/10-track-a-metrics-revalidate.json";
const report = { schema: "d03-track-d-track-a-metrics-revalidate-v2-delta1", runId, guard, today: TODAY, futureCutoff: CUTOFF, baselineCutoff: BASELINE_CUTOFF, executedAt: new Date().toISOString() };
const big = (v) => (v === null || v === undefined ? 0n : BigInt(v));

const trancheRows = (await pool.query(`
  select t.id, t.corp_code, t.bond_kind, t.round_no, t.round_instance,
         to_char(t.issue_date, 'YYYY-MM-DD') as issue_date,
         to_char(t.maturity_date, 'YYYY-MM-DD') as maturity_date,
         t.issued_amount::text as issued_amount, t.outstanding_amount::text as outstanding_amount,
         t.potential_shares::text as potential_shares,
         t.current_conversion_price::text as current_conversion_price, t.floor_price::text as floor_price,
         t.verification_status, t.status, t.source_receipt_no
    from company_bond_tranches t
   where (t.outstanding_amount is null or t.outstanding_amount > 0)
     and coalesce(t.status, 'active') not in ('matured', 'redeemed', 'withdrawn')
     and t.bond_kind in ('CB', 'BW', 'EB', 'RCPS')
     and (t.maturity_date is null or t.maturity_date >= date '${TODAY}')
   order by t.id
`)).rows;

const beforeT = {
  L_rows: trancheRows.length,
  L_balance: trancheRows.reduce((s, r) => s + big(r.outstanding_amount), 0n).toString(),
  pending_rows: trancheRows.filter((r) => r.verification_status === "pending_review").length,
  pending_balance: trancheRows.filter((r) => r.verification_status === "pending_review").reduce((s, r) => s + big(r.outstanding_amount), 0n).toString(),
  c04_floor_gt_cp_pending: trancheRows.filter((r) => r.verification_status === "pending_review" && r.floor_price !== null && r.current_conversion_price !== null && Number(r.floor_price) > Number(r.current_conversion_price)).length,
  c04_balance_pending: trancheRows.filter((r) => r.verification_status === "pending_review" && r.floor_price !== null && r.current_conversion_price !== null && Number(r.floor_price) > Number(r.current_conversion_price)).reduce((s, r) => s + big(r.outstanding_amount), 0n).toString(),
  c05b_2053_active_verified: trancheRows.filter((r) => r.issue_date && r.issue_date >= "2053-01-01").length,
  issue_date_gt_cutoff_all: trancheRows.filter((r) => r.issue_date && r.issue_date > CUTOFF).length,
  unsafe_issued_rows: trancheRows.filter((r) => r.issued_amount !== null && BigInt(r.issued_amount) > 9007199254740991n).length,
  extreme_amount_rows: trancheRows.filter((r) => (r.issued_amount !== null && (BigInt(r.issued_amount) >= 10000000000000n || BigInt(r.issued_amount) <= -10000000000000n)) || (r.outstanding_amount !== null && (BigInt(r.outstanding_amount) >= 10000000000000n || BigInt(r.outstanding_amount) <= -10000000000000n))).length,
  extreme_potential_rows: trancheRows.filter((r) => r.potential_shares !== null && (BigInt(r.potential_shares) >= 1000000000n || BigInt(r.potential_shares) <= -1000000000n)).length,
  distinct_corps: new Set(trancheRows.map((r) => r.corp_code)).size,
};
// C-07 후보 그룹(종전 키: 회사+종류+회차, 인스턴스 무시) — 가정 과대액과 실제 제외를 분리한다.
const oldGroups = new Map();
for (const r of trancheRows) {
  const k = `${r.corp_code}|${r.bond_kind}|${r.round_no}`;
  (oldGroups.get(k) ?? oldGroups.set(k, []).get(k)).push(r);
}
let oldGroupsN = 0, oldRowsN = 0, modeledExcess = 0n;
for (const [, members] of oldGroups) {
  if (members.length <= 1) continue;
  oldGroupsN += 1; oldRowsN += members.length;
  let max = 0n, sum = 0n;
  for (const m of members) { const v = big(m.outstanding_amount); sum += v; if (v > max) max = v; }
  modeledExcess += sum - max;
}
Object.assign(beforeT, {
  duplicate_candidate_groups_old_key: oldGroupsN,
  duplicate_candidate_rows_old_key: oldRowsN,
  duplicate_modeled_excess: modeledExcess.toString(),
});

// 패치 규칙으로 직접 판정(applyTrancheEligibility) — 버킷 집계.
const candidatesForGate = trancheRows
  .filter((r) => !guards.isMaturedTranche(r.maturity_date, TODAY))
  .map((r) => ({
    ...r,
    kind: "bond_tranche",
    id: r.id,
    corpCode: r.corp_code,
    bondKind: r.bond_kind,
    roundNo: r.round_no,
    roundInstance: r.round_instance ?? 1,
    issueDate: r.issue_date,
    verificationStatus: r.verification_status ?? null,
    issuedAmount: r.issued_amount,
    outstandingAmount: r.outstanding_amount,
    potentialShares: r.potential_shares,
    sourceReceiptNo: r.source_receipt_no,
  }));
const gate = elig.applyTrancheEligibility(candidatesForGate, { today: TODAY });
const heldBucketTally = {};
let duplicateExcludedRows = 0, duplicateExcludedBalance = 0n;
let unresolvedRows = 0, unresolvedBalance = 0n;
for (const h of gate.held) {
  heldBucketTally[h.verdict.statusBucket] = (heldBucketTally[h.verdict.statusBucket] ?? 0) + 1;
  if (h.verdict.reasonCodes.includes(elig.ELIGIBILITY_REASON.DUPLICATE_GROUP_NON_REPRESENTATIVE)) {
    duplicateExcludedRows += 1; duplicateExcludedBalance += big(h.row.outstandingAmount);
  }
  if (h.verdict.reasonCodes.includes(elig.ELIGIBILITY_REASON.ECONOMIC_IDENTITY_UNRESOLVED)) {
    unresolvedRows += 1; unresolvedBalance += big(h.row.outstandingAmount);
  }
}
const afterGate = {
  eligible_rows: gate.eligible.length,
  eligible_balance: gate.eligible.reduce((s, r) => s + big(r.outstandingAmount), 0n).toString(),
  held_total: gate.held.length,
  held_bucket_tally: heldBucketTally,
  pending_in_eligible: gate.eligible.filter((r) => r.verificationStatus === "pending_review").length,
  issue_gt_cutoff_in_eligible: gate.eligible.filter((r) => r.issueDate && r.issueDate > CUTOFF).length,
  re_eval_ineligible: gate.eligible.filter((r) => !elig.evaluateDisclosureEligibility(r, { today: TODAY }).eligible).length,
  duplicate_groups_after: (() => {
    const counts = new Map();
    for (const r of gate.eligible) {
      const k = `${r.corpCode}|${r.bondKind}|${r.roundNo}|${r.roundInstance ?? 1}`;
      counts.set(k, (counts.get(k) ?? 0) + 1);
    }
    return [...counts.values()].filter((c) => c > 1).length;
  })(),
  duplicate_excluded_rows_actual: duplicateExcludedRows,
  duplicate_excluded_balance_actual: duplicateExcludedBalance.toString(),
  economic_identity_unresolved_rows: unresolvedRows,
  economic_identity_unresolved_balance: unresolvedBalance.toString(),
};

// 실제 로더(loadLedgerBondTranchesWithState)로 842개사 전수 조회.
const loader = { corps_queried: 0, errors: 0, error_corps_fingerprints: [], rows: 0, balance: "0", held_total: 0, corps_with_held: 0 };
{
  const corps = [...new Set(trancheRows.map((r) => r.corp_code))].sort();
  let bal = 0n;
  for (const corp of corps) {
    loader.corps_queried += 1;
    try {
      const res = await service.loadLedgerBondTranchesWithState({ corpCode: corp });
      if (res.state.kind === "unavailable") { loader.errors += 1; loader.error_corps_fingerprints.push(`err${loader.errors}`); continue; }
      loader.rows += res.tranches.length;
      loader.held_total += res.heldCount;
      if (res.heldCount > 0) loader.corps_with_held += 1;
      for (const t of res.tranches) bal += BigInt(Math.round(t.outstandingAmount ?? 0));
    } catch { loader.errors += 1; loader.error_corps_fingerprints.push(`err${loader.errors}`); }
  }
  loader.balance = bal.toString();
}
const afterT = { loader, gate: afterGate };

// ── 2. 공시 극단 신주(C-03) — 공개 노출은 실제 HTTP 측정 파일(05)로 분리, 여기서는 게이트 분류만 ──
const disclosures = (await pool.query(`
  select id, receipt_no, to_char(report_date, 'YYYY-MM-DD') as report_date, title, category, category_code, corp_code, status, is_fixture, extracted
    from dart_disclosures order by id
`)).rows;
const c03 = { disclosures_total: disclosures.length, disclosures_with_newshares: 0, public_feed_with_newshares: 0, public_feed_held_by_gate: 0, public_feed_ge_1e9_before: 0, non_public_held_by_gate: 0 };
for (const row of disclosures) {
  const ex = row.extracted && typeof row.extracted === "object" ? row.extracted : {};
  if (ex.newShares === undefined || ex.newShares === null) continue;
  c03.disclosures_with_newshares += 1;
  const publicFeed = !row.is_fixture && (typeof feed.isPublicFeedDisclosure === "function" ? feed.isPublicFeedDisclosure({ ...row, receiptNo: row.receipt_no, reportDate: row.report_date, corpName: row.corp_name ?? "", isFixture: row.is_fixture }) : true);
  const verdict = elig.evaluateDisclosureEligibility({ ...row, receiptNo: row.receipt_no, reportDate: row.report_date }, { today: TODAY });
  const ns = Number(String(ex.newShares).replace(/,/g, ""));
  if (publicFeed) {
    c03.public_feed_with_newshares += 1;
    if (!verdict.eligible) c03.public_feed_held_by_gate += 1;
    if (Number.isFinite(ns) && ns >= 1e9) c03.public_feed_ge_1e9_before += 1;
  } else if (!verdict.eligible) c03.non_public_held_by_gate += 1;
}
c03.public_exposure_measurement = "see 05-PUBLIC-EXPOSURE-MEASURED.json (actual HTTP responses) — not counted in this script";
c03.public_feed_extreme_exposed_after = null;

const extremeAmounts = (await pool.query(`
  select id, issued_amount::text as issued_amount, outstanding_amount::text as outstanding_amount
    from company_bond_tranches
   where abs(issued_amount) >= 10000000000000 or abs(outstanding_amount) >= 10000000000000 or abs(issued_amount) > 9007199254740991
`)).rows;
let safeIntErrors = 0;
const extremeVerdicts = [];
for (const r of extremeAmounts) {
  try {
    const v = elig.evaluateDisclosureEligibility({ verificationStatus: "verified", issuedAmount: r.issued_amount, outstandingAmount: r.outstanding_amount }, { today: TODAY });
    extremeVerdicts.push({ bucket: v.statusBucket, codes: v.reasonCodes });
    if (v.statusBucket !== "HOLD_EXTREME_VALUE") safeIntErrors += 1;
  } catch { safeIntErrors += 1; }
}

// ── 3. 기준선(SQL↔JS) — 실제 필드 계약으로 대조(EXT-D-A03) ─────────────────
const baselineSnapshot = async () => (await pool.query(`
  select count(*)::int as baselines, coalesce(sum(delta_issued_shares), 0)::text as di,
         coalesce(sum(delta_treasury_shares), 0)::text as dt,
         count(*) filter (where verification_status = 'pending_review')::int as pending
    from company_equity_baselines
`)).rows[0];
const appliedReflected = async (whereExtra) => (await pool.query(`
  select count(*)::int as n, count(distinct corp_code)::int as corps,
         coalesce(sum(shares_delta), 0)::text as shares, coalesce(sum(treasury_shares_delta), 0)::text as treasury
    from company_capital_events where applied_at is not null and (${whereExtra})
`)).rows[0];
const appliedTotal = async () => (await pool.query("select count(*)::int as n from company_capital_events where applied_at is not null")).rows[0].n;
const FUTURE_WHERE = `coalesce(effective_date, rcept_dt, date '0001-01-01') > date '${CUTOFF}'`;
const EXTREME_WHERE = `(abs(shares_delta) >= 100000000 or abs(treasury_shares_delta) >= 100000000 or abs(amount_delta) >= 10000000000000 or abs(shares_delta) > 9007199254740991 or abs(treasury_shares_delta) > 9007199254740991 or abs(amount_delta) > 9007199254740991)`;
const beforeBase = {
  baselines: await baselineSnapshot(), applied_total: await appliedTotal(),
  future_reflected: await appliedReflected(FUTURE_WHERE), extreme_reflected: await appliedReflected(EXTREME_WHERE),
};
const beforeRows = (await pool.query("select corp_code, delta_issued_shares::text as di, delta_treasury_shares::text as dt from company_equity_baselines")).rows;
const beforeByCorp = new Map(beforeRows.map((r) => [r.corp_code, { di: r.di, dt: r.dt }]));
const corpCodes = beforeRows.map((r) => r.corp_code).sort();
const recompute = { recomputed: 0, failed: 0, changed: 0, issuedChanged: 0, treasuryChanged: 0, checked: 0, sql_js_mismatches: 0, mismatch_samples: [] };
for (const corp of corpCodes) {
  const result = await store.recomputeCorpCurrent(pool, corp, { today: TODAY });
  if (!result) { recompute.failed += 1; continue; }
  recompute.recomputed += 1;
  const before = beforeByCorp.get(corp);
  const di = BigInt(before?.di ?? "0"), dt = BigInt(before?.dt ?? "0");
  const ndi = BigInt(result.deltaIssued), ndt = BigInt(result.deltaTreasury);
  if (ndi !== di || ndt !== dt) recompute.changed += 1;
  if (ndi !== di) recompute.issuedChanged += 1;
  if (ndt !== dt) recompute.treasuryChanged += 1;
  const events = await store.readCorpEventsForDelta(pool, corp);
  const baseRes = await pool.query("select to_char(base_date, 'YYYY-MM-DD') as base_date from company_equity_baselines where corp_code = $1", [corp]);
  const baseDate = baseRes.rows[0]?.base_date ?? "0001-01-01";
  const js = extractMod.sumSettledDeltas(events.map((event) => ({
    corpCode: corp, receiptNo: "", rceptDt: event.rceptDt, eventType: event.eventType, trancheKey: "", status: event.status,
    sharesDelta: event.sharesDelta === null ? null : Number(event.sharesDelta),
    treasurySharesDelta: event.treasurySharesDelta === null ? null : Number(event.treasurySharesDelta),
    amountDelta: event.amountDelta === null ? null : Number(event.amountDelta),
    effectiveDate: event.effectiveDate, investors: [], useOfProceeds: [], detail: {},
  })), baseDate, { today: TODAY });
  recompute.checked += 1;
  if (js.issued !== result.deltaIssued || js.treasury !== result.deltaTreasury) {
    recompute.sql_js_mismatches += 1;
    if (recompute.mismatch_samples.length < 5) recompute.mismatch_samples.push({ sqlIssued: result.deltaIssued, jsIssued: js.issued, sqlTreasury: result.deltaTreasury, jsTreasury: js.treasury });
  }
}
const afterBaselineStats = await baselineSnapshot();
const afterBase = { baselines: afterBaselineStats, applied_total: await appliedTotal(), future_reflected: await appliedReflected(FUTURE_WHERE), extreme_reflected: await appliedReflected(EXTREME_WHERE), recompute };

report.tranches = { before: beforeT, after: afterT };
report.c03_disclosures = c03;
report.safe_integer_40t = { extreme_amount_tranches: extremeAmounts.length, errors: safeIntErrors, verdicts: extremeVerdicts };
report.baseline = { before: beforeBase, after: afterBase };
report.checks = {
  pending_181_to_0: beforeT.pending_rows === 181 && afterGate.pending_in_eligible === 0 && loader.rows === afterGate.eligible_rows,
  c04_103_to_0: beforeT.c04_floor_gt_cp_pending === 103 && afterGate.pending_in_eligible === 0,
  c05b_36_to_0: beforeT.issue_date_gt_cutoff_all === 36 && afterGate.issue_gt_cutoff_in_eligible === 0,
  c02_19_to_0: Number(beforeBase.future_reflected.n) === 19 && Number(afterBase.future_reflected.n) === 0,
  c03_extreme_2_to_0: Number(beforeBase.extreme_reflected.n) === 2 && Number(afterBase.extreme_reflected.n) === 0,
  c07_no_duplicate_removal_actual: afterGate.duplicate_groups_after === 0 && afterGate.duplicate_excluded_rows_actual === 0 && afterGate.duplicate_excluded_balance_actual === "0",
  c07_modeled_excess_separated: beforeT.duplicate_modeled_excess === "421452120125",
  economic_identity_unresolved_withheld: afterGate.economic_identity_unresolved_rows > 0 && heldBucketTally.HOLD_ECONOMIC_IDENTITY === afterGate.economic_identity_unresolved_rows,
  safe_integer_errors_0: safeIntErrors === 0 && extremeAmounts.length === 2,
  sql_js_parity_1150: recompute.checked === 1150 && recompute.sql_js_mismatches === 0,
  loader_matches_gate: loader.rows === afterGate.eligible_rows && loader.balance === afterGate.eligible_balance,
};
report.allPassed = Object.values(report.checks).every(Boolean);
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ checks: report.checks, allPassed: report.allPassed, beforeT, afterGate, loader, c03, safeIntErrors, baselineBefore: beforeBase, baselineAfter: afterBase }, null, 2));
await pool.end();
process.exit(report.allPassed ? 0 : 1);
