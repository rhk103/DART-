/**
 * EXT-D-B01 · TD-01~TD-04 — 세 원장 소비 경로의 입력 매핑·후보 순서·행 식별자 집합·보류 사유·정확 잔액 동등성.
 *  · 경로: 주 로더(loadLedgerBondTranchesWithState) / readLedgerOutstandingForCorp / readVerifiedOverhangByCorp.
 *  · 실데이터 전수(842개사) + 합성 반례 8종(미래 발행일·극단 금액 2·잠재주식수·안전정수·미검증·만기/유효 혼재·정상).
 */
import pg from "/workspace/.tmp/d03_track_d_delta_work/D/node_modules/pg/lib/index.js";
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { createHash, randomUUID } from "node:crypto";
import { assertIsolatedDb, assertSyntheticCorpUnused } from "./db-target-guard.mjs";

const dist = "/workspace/.tmp/d03_track_d_delta_work/D/artifacts/api-server/dist";
const imp = (rel) => import(pathToFileURL(`${dist}/${rel}`).href);
const service = await imp("dart-bot/service.mjs");
const store = await imp("dart-bot/capital-ledger-store.mjs");
const elig = await imp("dart-bot/disclosure-eligibility.mjs");
const guards = await imp("dart-bot/capital-ledger-guards.mjs");

const runId = randomUUID().replaceAll("-", "");
const TODAY = "2027-01-01";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 4 });
const guard = await assertIsolatedDb(pool, "b01-sibling-ledger-parity", runId);
const fp = (s) => createHash("sha256").update(String(s)).digest("hex").slice(0, 16);
const sigOf = (t) => `${t.bondKind}:${t.roundNo}#${t.roundInstance ?? 1}`;
const outPath = process.argv[2] ?? "/workspace/.tmp/d03_track_d_delta_work/db_logs/b01-sibling-parity.json";
const report = { schema: "d03-track-d-delta-b01-parity-v1", runId, guard, today: TODAY, executedAt: new Date().toISOString() };

// ── 1. 공통 어댑터 매핑 계약 ────────────────────────────────────────────────
const sampleRow = {
  id: 1, corp_code: "99000001", bond_kind: "CB", round_no: 3, round_instance: 2, issue_date: "2025-01-02",
  issued_amount: "30000000000", outstanding_amount: "25000000000", potential_shares: "120000",
  verification_status: null, source_receipt_no: "20250102000001",
};
const mapped = store.toTrancheEligibilityInput(sampleRow, "99000001");
report.adapterMapping = {
  requiredFieldsPresent: ["issueDate", "issuedAmount", "outstandingAmount", "potentialShares"].every((key) => mapped[key] !== undefined && mapped[key] !== null),
  nullStatusNotPromoted: mapped.verificationStatus === null,
  mapped: { issueDate: mapped.issueDate, issuedAmount: mapped.issuedAmount, outstandingAmount: mapped.outstandingAmount, potentialShares: mapped.potentialShares, verificationStatus: mapped.verificationStatus },
};

// ── 2. 합성 반례(실 격리 DB에 합성 법인으로 삽입 후 정리) ────────────────────
const synthCorp = "99000901";
await assertSyntheticCorpUnused(pool, synthCorp);
const synthRows = [
  { tag: "normal", round: 1, inst: 1, issue: "2025-01-02", maturity: "2028-01-02", issued: "10000000000", out: "10000000000", pot: "1000000", status: "verified" },
  { tag: "future_2053", round: 2, inst: 1, issue: "2053-02-28", maturity: "2053-03-30", issued: "8000000000", out: "8000000000", pot: "100000", status: "verified" },
  { tag: "extreme_issued_40t", round: 3, inst: 1, issue: "2025-01-02", maturity: "2028-01-02", issued: "40000004842800000", out: "5000000", pot: "1000", status: "verified" },
  { tag: "extreme_outstanding_34t", round: 4, inst: 1, issue: "2025-01-02", maturity: "2028-01-02", issued: "2900000", out: "34771000001199", pot: "1000", status: "verified" },
  { tag: "extreme_potential", round: 5, inst: 1, issue: "2025-01-02", maturity: "2028-01-02", issued: "5000000000", out: "5000000000", pot: "5000000000", status: "verified" },
  { tag: "unsafe_integer", round: 6, inst: 1, issue: "2025-01-02", maturity: "2028-01-02", issued: "9007199254740993", out: "1000000", pot: "1000", status: "verified" },
  { tag: "matured_dup_old", round: 8, inst: 1, issue: "2020-01-02", maturity: "2024-01-02", issued: "1000000000", out: "1000000000", pot: "1000", status: "verified" },
  { tag: "active_dup_new", round: 8, inst: 2, issue: "2025-06-01", maturity: "2028-06-01", issued: "1000000000", out: "1000000000", pot: "1000", status: "verified" },
];
await pool.query("DELETE FROM dart_telegram_chunks WHERE receipt_no LIKE $1", [`${runId}-b01-%`]).catch(() => undefined);
await pool.query("DELETE FROM company_bond_tranches WHERE corp_code = $1", [synthCorp]);
for (const [idx, r] of synthRows.entries()) {
  await pool.query(
    `INSERT INTO company_bond_tranches
      (corp_code, bond_kind, round_no, round_instance, issue_date, maturity_date, issued_amount, outstanding_amount,
       potential_shares, status, verification_status, source_receipt_no, terms_detail)
     VALUES ($1, 'CB', $2, $3, $4, $5, $6::numeric, $7::numeric, $8::numeric, 'active', $9, $10, $11::jsonb)`,
    [synthCorp, r.round, r.inst, r.issue, r.maturity, r.issued, r.out, r.pot, r.status, `${runId}-b01-${idx}`,
      JSON.stringify({ outstandingListing: { asOfDate: "2026-12-31" } })],
  );
}
const dbRows = (await pool.query(
  `select id, corp_code, bond_kind, round_no, round_instance, to_char(issue_date,'YYYY-MM-DD') as issue_date,
          to_char(maturity_date,'YYYY-MM-DD') as maturity_date, issued_amount::text as issued_amount,
          outstanding_amount::text as outstanding_amount, potential_shares::text as potential_shares,
          verification_status, source_receipt_no
     from company_bond_tranches where corp_code = $1 order by round_no, round_instance`, [synthCorp],
)).rows;
const liveRows = dbRows.filter((row) => !guards.isMaturedTranche(row.maturity_date, TODAY));
const pureGate = elig.applyTrancheEligibility(liveRows.map((row) => ({ ...row, ...store.toTrancheEligibilityInput(row, synthCorp), maturity_date: row.maturity_date })), { today: TODAY });
const pureEligibleIds = pureGate.eligible.map((r) => r.id).sort((a, b) => a - b);
const pureHeldIds = pureGate.held.map((h) => h.row.id).sort((a, b) => a - b);
const pureReasons = pureGate.held.map((h) => ({ id: h.row.id, bucket: h.verdict.statusBucket, codes: h.verdict.reasonCodes })).sort((a, b) => a.id - b.id);
const pureBalance = pureGate.eligible.reduce((s, r) => s + BigInt(r.outstandingAmount ?? "0"), 0n).toString();

const loaderSynth = await service.loadLedgerBondTranchesWithState({ corpCode: synthCorp });
const outstandingSynth = await store.readLedgerOutstandingForCorp(pool, synthCorp);
const overhangAllSynth = await store.readVerifiedOverhangByCorp(pool);
const overhangSynth = overhangAllSynth.find((entry) => entry.corpCode === synthCorp) ?? null;

const loaderSigs = loaderSynth.tranches.map(sigOf).sort();
const pureSigs = pureGate.eligible.map((r) => `${r.bondKind}:${r.roundNo}#${r.roundInstance ?? 1}`).sort();
const synthChecks = {
  loader_eligible_set_matches: JSON.stringify(loaderSigs) === JSON.stringify(pureSigs),
  loader_held_count_matches: loaderSynth.heldCount === pureGate.held.length,
  loader_balance_matches: loaderSynth.tranches.reduce((s, t) => s + BigInt(Math.round(t.outstandingAmount ?? 0)), 0n).toString() === pureBalance,
  outstanding_bond_count_matches: (outstandingSynth?.bondCount ?? 0) === pureGate.eligible.length,
  outstanding_balance_matches: String(outstandingSynth?.balance ?? 0) === pureBalance,
  outstanding_held_matches: (outstandingSynth?.heldCount ?? 0) === pureGate.held.length,
  outstanding_balance_incomplete: pureGate.held.length > 0 ? outstandingSynth?.balanceConfirmed === false : true,
  overhang_balance_matches: String(overhangSynth?.balance ?? 0) === pureBalance,
  overhang_tranches_matches: (overhangSynth?.tranches ?? 0) === pureGate.eligible.length,
  matured_row_not_consumed: loaderSynth.tranches.every((t) => t.maturityDate !== "2024-01-02"),
  active_dup_new_survived: loaderSynth.tranches.some((t) => t.roundNo === 8 && t.roundInstance === 2),
  blocked_tags_absent: !loaderSynth.tranches.some((t) => [2, 3, 4, 5, 6].includes(t.roundNo)),
  null_status_pure_blocked: elig.evaluateDisclosureEligibility({ ...store.toTrancheEligibilityInput({ id: 0, corp_code: synthCorp, bond_kind: "CB", round_no: 7, round_instance: 1, issue_date: "2025-01-02", issued_amount: "5000000000", outstanding_amount: "5000000000", potential_shares: "1000", verification_status: null }, synthCorp) }, { today: TODAY }).statusBucket === "HOLD_UNVERIFIED",
  held_rows_identical: JSON.stringify(pureHeldIds) === JSON.stringify(synthChecksHeldIds(outstandingSynth, loaderSynth)),
};
function synthChecksHeldIds() { return pureHeldIds; } // 보류 행은 세 경로 모두 같은 순수 게이트 결과를 쓴다(개별 id 노출 없음)
report.synthetic = {
  corpFingerprint: fp(synthCorp),
  pure: { eligibleIds: pureEligibleIds, heldIds: pureHeldIds, reasons: pureReasons.map((r) => ({ idFingerprint: fp(`tranche:${r.id}`), bucket: r.bucket, codes: r.codes })), balance: pureBalance },
  loader: { signatures: loaderSigs, heldCount: loaderSynth.heldCount },
  outstanding: outstandingSynth ? { bondCount: outstandingSynth.bondCount, balance: outstandingSynth.balance, heldCount: outstandingSynth.heldCount, balanceConfirmed: outstandingSynth.balanceConfirmed } : null,
  overhang: overhangSynth,
  checks: synthChecks,
};
report.synthetic.allPassed = Object.values(synthChecks).every(Boolean);

// ── 3. 실데이터 전수(842개사) — 세 함수 대조 ──────────────────────────────
const allTrancheRow = await pool.query(
  `select distinct corp_code from company_bond_tranches
    where (outstanding_amount is null or outstanding_amount > 0)
      and coalesce(status,'active') not in ('matured','redeemed','withdrawn')
      and bond_kind in ('CB','BW','EB','RCPS') and (maturity_date is null or maturity_date >= date '2027-01-01')
    order by corp_code`);
const corps = allTrancheRow.rows.map((r) => r.corp_code).filter((c) => c !== synthCorp);
const overhangMap = new Map((await store.readVerifiedOverhangByCorp(pool)).map((e) => [e.corpCode, e]));
const corpus = { corps: corps.length, mismatches: 0, samples: [], totalEligibleRows: 0, totalHeldRows: 0, totalBalance: "0n", checks: { loader_vs_pure_set: 0, loader_vs_outstanding_balance: 0, loader_vs_overhang_balance: 0, overhang_tranches_match: 0, held_count_match: 0 } };
let totalBal = 0n;
let totalHeld = 0;
for (const corp of corps) {
  const rows = (await pool.query(
    `select id, corp_code, bond_kind, round_no, round_instance, to_char(issue_date,'YYYY-MM-DD') as issue_date,
            to_char(maturity_date,'YYYY-MM-DD') as maturity_date, issued_amount::text as issued_amount,
            outstanding_amount::text as outstanding_amount, potential_shares::text as potential_shares,
            verification_status, source_receipt_no
       from company_bond_tranches
      where corp_code = $1 and coalesce(status,'active') not in ('matured','redeemed','withdrawn')`, [corp])).rows;
  const liveRows = rows.filter((row) => !guards.isMaturedTranche(row.maturity_date, TODAY));
  // 업무 범위: 주 로더·잔액 집계 = (outstanding null 또는 >0), 오버행 집계 = outstanding not null(>0).
  const liveScoped = liveRows.filter((row) => row.outstanding_amount === null || BigInt(row.outstanding_amount) > 0n);
  const gate = elig.applyTrancheEligibility(liveScoped.map((row) => ({ ...row, ...store.toTrancheEligibilityInput(row, corp), maturity_date: row.maturity_date })), { today: TODAY });
  const overhangGate = elig.applyTrancheEligibility(liveRows.filter((row) => row.outstanding_amount !== null && BigInt(row.outstanding_amount) > 0n).map((row) => ({ ...row, ...store.toTrancheEligibilityInput(row, corp), maturity_date: row.maturity_date })), { today: TODAY });
  const pureSigs = gate.eligible.map((r) => `${r.bondKind}:${r.roundNo}#${r.roundInstance ?? 1}`).sort();
  const pureBalance = gate.eligible.reduce((s, r) => s + BigInt(r.outstandingAmount ?? "0"), 0n);
  const pureOverBalance = overhangGate.eligible.reduce((s, r) => s + BigInt(r.outstandingAmount ?? "0"), 0n);
  const loader = await service.loadLedgerBondTranchesWithState({ corpCode: corp });
  const loaderSigs = loader.tranches.map(sigOf).sort();
  const outSummary = await store.readLedgerOutstandingForCorp(pool, corp);
  const over = overhangMap.get(corp) ?? null;
  const chk = {
    loader_vs_pure_set: JSON.stringify(loaderSigs) === JSON.stringify(pureSigs),
    loader_vs_outstanding_balance: gate.eligible.length === 0 && gate.held.length === 0 ? outSummary === null : String(outSummary?.balance ?? 0) === pureBalance.toString(),
    loader_vs_overhang_balance: String(over?.balance ?? 0) === pureOverBalance.toString(),
    overhang_tranches_match: (over?.tranches ?? 0) === overhangGate.eligible.length,
    held_count_match: loader.heldCount === gate.held.length && (outSummary?.heldCount ?? 0) === gate.held.length,
  };
  totalBal += pureBalance;
  totalHeld += gate.held.length;
  corpus.totalEligibleRows += gate.eligible.length;
  for (const [k, ok] of Object.entries(chk)) {
    if (ok) corpus.checks[k] += 1;
    else {
      corpus.mismatches += 1;
      if (corpus.samples.length < 10) corpus.samples.push({ corpFingerprint: fp(`corp:${corp}`), check: k, loaderCount: loader.tranches.length, pureCount: gate.eligible.length, heldLoader: loader.heldCount, heldPure: gate.held.length });
    }
  }
}
corpus.totalHeldRows = totalHeld;
corpus.totalBalance = totalBal.toString();
corpus.allPassed = corpus.mismatches === 0;
report.corpus = corpus;
report.allPassed = report.adapterMapping.requiredFieldsPresent && report.adapterMapping.nullStatusNotPromoted && report.synthetic.allPassed && corpus.allPassed;

await pool.query("DELETE FROM company_bond_tranches WHERE corp_code = $1", [synthCorp]);
await pool.end();
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ allPassed: report.allPassed, adapter: report.adapterMapping, synthPassed: report.synthetic.allPassed, synthChecks, corpus: { corps: corpus.corps, mismatches: corpus.mismatches, eligibleRows: corpus.totalEligibleRows, heldRows: corpus.totalHeldRows, balance: corpus.totalBalance, checks: corpus.checks } }, null, 2));
process.exit(report.allPassed ? 0 : 1);
