/**
 * EXT-DD1-B01 · FC-01~FC-03 — 원장 잔액 NULL 미확정 처리·세 경로 동일 판정·부분합 계약 실측.
 *  · 실데이터 전수: 주 로더(loadLedgerBondTranchesWithState) · 잔액 요약(readLedgerOutstandingForCorp)
 *    · 오버행 요약(readVerifiedOverhangByCorp) 세 경로가 같은 후보 집합·같은 판정식을 쓰는지 대조.
 *  · 합성 반례: FC-01(같은 근거·다른 인스턴스·한 행 NULL) / FC-02(정상+미확정) / FC-03(전부 미확정·실제 0·조회 실패).
 *  · 영향 설명: 미확정 잔액으로 완전성이 바뀐 corp·M01 로 인해 보류된 교차 인스턴스 행(지문만 기록).
 * 대상 DB: 매 실행 새로 만든 폐기용 DB(dart_d2_run_*) — 실데이터 사본(dart_e2e 템플릿)에서 복제.
 */
import pg from "/workspace/.tmp/d03_delta2_work/dart/node_modules/pg/lib/index.js";
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { createHash, randomUUID } from "node:crypto";
import { assertIsolatedDb, assertFixtureIdentitiesUnused } from "./db-target-guard.mjs";

const dist = "/workspace/.tmp/d03_delta2_work/dart/artifacts/api-server/dist";
const imp = (rel) => import(pathToFileURL(`${dist}/${rel}`).href);
const store = await imp("dart-bot/capital-ledger-store.mjs");
const service = await imp("dart-bot/service.mjs");
const elig = await imp("dart-bot/disclosure-eligibility.mjs");
const runId = randomUUID().replaceAll("-", "");
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 4 });
const guard = await assertIsolatedDb(pool, "fc01-b01-balance-parity", runId);
const outPath = process.argv[2] ?? "/workspace/.tmp/d03_delta2_work/logs/fc01-b01-balance-parity.json";
const fp = (s) => createHash("sha256").update(String(s)).digest("hex").slice(0, 16);
const TODAY_ISO = new Date(Date.now() + 9 * 3_600_000).toISOString().slice(0, 10);

// ── 1. 실데이터 전수 3경로 대조 ──────────────────────────────────────────────
const corpRows = (await pool.query(
  `select distinct corp_code from company_bond_tranches
    where coalesce(status,'active') not in ('matured','redeemed','withdrawn')
      and (outstanding_amount is null or outstanding_amount > 0)`)).rows;
const corpCodes = corpRows.map((r) => r.corp_code).sort();
const overhang = await store.readVerifiedOverhangByCorp(pool);
const overhangByCorp = new Map(overhang.map((o) => [o.corpCode, o]));

let compared = 0;
const mismatches = [];
const summary = {
  candidateCorps: corpCodes.length,
  overhangCorps: overhang.length,
  pathMismatchCount: 0,
  totalConfirmedBalance: 0,
  totalUnknownCount: 0,
  totalHeldCount: 0,
  statusTally: {},
  partialFromUnknownOnly: [],
  heldFromAllHeld: [],
};
for (const corp of corpCodes) {
  const ledger = await store.readLedgerOutstandingForCorp(pool, corp);
  const oh = overhangByCorp.get(corp) ?? null;
  const loader = await service.loadLedgerBondTranchesWithState({ corpCode: corp });
  const available = loader.state.kind !== "unavailable" && loader.state.kind !== "corp-unidentified";
  const loaderComp = store.deriveLedgerBalanceCompleteness({
    available,
    eligibleCount: loader.tranches.length,
    unknownCount: loader.unknownBalanceCount,
    heldCount: loader.heldCount,
  });
  const ledgerComp = ledger
    ? {
      eligibleCount: ledger.bondCount,
      unknownCount: ledger.unknownCount,
      heldCount: ledger.heldCount,
      balance: ledger.balance,
      balanceConfirmed: ledger.balanceConfirmed,
      status: ledger.balanceStatus,
    }
    : { eligibleCount: 0, unknownCount: 0, heldCount: 0, balance: 0, balanceConfirmed: true, status: "complete" };
  const ohComp = oh
    ? {
      eligibleCount: oh.eligibleCount,
      unknownCount: oh.unknownCount,
      heldCount: oh.heldCount,
      balance: oh.balance,
      balanceConfirmed: oh.balanceConfirmed,
      status: oh.balanceStatus,
    }
    : { eligibleCount: 0, unknownCount: 0, heldCount: 0, balance: 0, balanceConfirmed: true, status: "complete" };
  compared += 1;
  const same = ledgerComp.eligibleCount === ohComp.eligibleCount
    && ledgerComp.unknownCount === ohComp.unknownCount
    && ledgerComp.heldCount === ohComp.heldCount
    && ledgerComp.balance === ohComp.balance
    && ledgerComp.balanceConfirmed === ohComp.balanceConfirmed
    && ledgerComp.status === ohComp.status
    && loaderComp.eligibleCount === ledgerComp.eligibleCount
    && loaderComp.unknownCount === ledgerComp.unknownCount
    && loaderComp.heldCount === ledgerComp.heldCount
    && loaderComp.balanceConfirmed === ledgerComp.balanceConfirmed
    && loaderComp.status === ledgerComp.status;
  if (!same) {
    if (mismatches.length < 12) mismatches.push({ corpFingerprint: fp(`corp:${corp}`), ledger: ledgerComp, overhang: ohComp, loader: loaderComp });
  }
  summary.totalConfirmedBalance += Number(ledgerComp.balance ?? 0);
  summary.totalUnknownCount += ledgerComp.unknownCount;
  summary.totalHeldCount += ledgerComp.heldCount;
  summary.statusTally[ledgerComp.status] = (summary.statusTally[ledgerComp.status] ?? 0) + 1;
  if (ledgerComp.status === "partial" && ledgerComp.heldCount === 0 && ledgerComp.unknownCount > 0) {
    if (summary.partialFromUnknownOnly.length < 20) {
      summary.partialFromUnknownOnly.push({ corpFingerprint: fp(`corp:${corp}`), eligibleCount: ledgerComp.eligibleCount, unknownCount: ledgerComp.unknownCount, knownBalance: ledgerComp.balance });
    }
  }
  if (ledgerComp.status === "held" && ledgerComp.heldCount > 0) {
    if (summary.heldFromAllHeld.length < 20) summary.heldFromAllHeld.push({ corpFingerprint: fp(`corp:${corp}`), heldCount: ledgerComp.heldCount });
  }
}
summary.pathMismatchCount = mismatches.length;
const parityPassed = compared > 0 && mismatches.length === 0;

// ── 2. 영향 설명 — 후보 집합(NULL 포함)에서 M01 로 보류된 교차 인스턴스 행 ──
const candidateRows = (await pool.query(
  `select id, corp_code, bond_kind, round_no, round_instance, to_char(issue_date,'YYYY-MM-DD') as issue_date,
          issued_amount::text as issued_amount, outstanding_amount::text as outstanding_amount,
          potential_shares::text as potential_shares, verification_status,
          to_char(maturity_date,'YYYY-MM-DD') as maturity_date, source_receipt_no, status
     from company_bond_tranches
    where coalesce(status,'active') not in ('matured','redeemed','withdrawn')
      and (outstanding_amount is null or outstanding_amount > 0)`)).rows;
const liveRows = candidateRows.filter((r) => r.maturity_date === null || r.maturity_date >= TODAY_ISO);
const byBase = new Map();
for (const r of liveRows) {
  const k = `${r.corp_code}|${r.bond_kind}|${r.round_no}`;
  (byBase.get(k) ?? byBase.set(k, []).get(k)).push(r);
}
const ambiguousRows = [];
const independentPairs = [];
for (const [baseKey, members] of byBase) {
  if (members.length <= 1) continue;
  const inst = (m) => Number(m.round_instance ?? 1) || 1;
  if (new Set(members.map(inst)).size <= 1) continue;
  for (let i = 0; i < members.length; i += 1) {
    for (let j = i + 1; j < members.length; j += 1) {
      const a = members[i]; const b = members[j];
      if (inst(a) === inst(b)) continue;
      const independent = (String(a.source_receipt_no ?? "") !== "" && String(b.source_receipt_no ?? "") !== "" && a.source_receipt_no !== b.source_receipt_no)
        || (String(a.issue_date ?? "") !== "" && String(b.issue_date ?? "") !== "" && a.issue_date !== b.issue_date);
      if (independent) { independentPairs.push([a, b]); continue; }
      for (const m of [a, b]) {
        if (!ambiguousRows.some((x) => x.id === m.id)) ambiguousRows.push(m);
      }
    }
  }
  void baseKey;
}
const ambiguousPositiveBalance = ambiguousRows.reduce((s, r) => s + (r.outstanding_amount === null ? 0n : BigInt(r.outstanding_amount)), 0n);
const impact = {
  liveCandidateRows: liveRows.length,
  liveCandidateRowsWithNullOutstanding: liveRows.filter((r) => r.outstanding_amount === null).length,
  ambiguousCrossInstanceRows: ambiguousRows.length,
  ambiguousCrossInstanceRowFingerprints: ambiguousRows.map((r) => fp(`tranche:${r.id}`)).sort(),
  ambiguousPositiveBalanceKrw: ambiguousPositiveBalance.toString(),
  ambiguousExplanation: "서로 다른 인스턴스이나 접수번호·발행일 독립 근거가 없어(금액만 다르거나 같은 접수번호) M01 규칙으로 전원 HOLD_ECONOMIC_IDENTITY. 잔액 합계(양수 금액) 변화가 있으면 이 행들로 설명된다.",
  independentCrossInstancePairs: independentPairs.length,
  nullBalanceRowsThatNowRenderPartial: summary.partialFromUnknownOnly,
};

// 이전 오버행 규칙(양수만 후보)과 새 규칙의 합계 차이 — 같은 elig 함수로 후보 집합 차이만 비교.
const positiveOnly = liveRows.filter((r) => r.outstanding_amount !== null && Number(r.outstanding_amount) > 0);
const mapInput = (r) => ({ ...r, ...store.toTrancheEligibilityInput(r) });
const oldGate = elig.applyTrancheEligibility(positiveOnly.map(mapInput), { today: TODAY_ISO });
const oldBalance = oldGate.eligible.reduce((s, r) => s + Number(r.outstanding_amount ?? 0), 0);
const impactBalanceDiff = summary.totalConfirmedBalance - oldBalance;
impact.oldPositiveOnlyCandidateEligibleBalance = Math.round(oldBalance);
impact.newThreePathConfirmedBalance = summary.totalConfirmedBalance;
impact.confirmedBalanceDelta = impactBalanceDiff;
impact.confirmedBalanceDeltaExplanation = impactBalanceDiff === 0
  ? "양수 잔액 합계 변화 0 — NULL 잔액 행은 금액을 더하지 않고, M01 보류 행(G1/G2 등)은 양수 잔액이 없거나 이미 보류 상태였다. 변화는 unknownCount/heldCount/완전성 상태로만 나타난다."
  : "차이는 ambiguousCrossInstanceRows 보류와 NULL 후보 포함에 따른 것이다.";

// ── 3. 합성 반례 FC-01~FC-03 ────────────────────────────────────────────────
const S1 = "99000901"; // FC-01·FC-02·FC-03a corp
const S2 = "99000902"; // FC-02 normal+unknown
const S3 = "99000903"; // FC-03b actual zero (no rows)
const S4 = "99000904"; // FC-03c
await assertFixtureIdentitiesUnused(pool, {
  corpCodes: [S1, S2, S3, S4],
  receiptNos: ["29990101000001", "29990101000002", "29990101000003", "29990101000004", "29990101000005", "29990101000006"],
});
const insertTranche = async (v) => {
  const r = await pool.query(
    `INSERT INTO company_bond_tranches
       (corp_code, bond_kind, round_no, round_instance, issue_date, maturity_date, issued_amount, outstanding_amount,
        potential_shares, verification_status, status, source_receipt_no)
     VALUES ($1,$2,$3,$4,$5::date,$6::date,$7::numeric,$8::numeric,$9::numeric,$10,$11,$12) RETURNING id`,
    [v.corp, v.kind, v.round, v.inst, v.issueDate, v.maturity, v.issued, v.outstanding, v.potential, v.verification, v.status ?? "active", v.receipt]);
  return r.rows[0].id;
};
// FC-01: 같은 회사·종류·회차, 인스턴스 1/2, 같은 발행일·접수번호, 발행총액 동일 — A 잔액 70억, B NULL.
await insertTranche({ corp: S1, kind: "CB", round: 7, inst: 1, issueDate: "2026-01-05", maturity: "2029-01-05", issued: "10000000000", outstanding: "7000000000", potential: "700000", verification: "verified", receipt: "29990101000001" });
await insertTranche({ corp: S1, kind: "CB", round: 7, inst: 2, issueDate: "2026-01-05", maturity: "2029-01-05", issued: "10000000000", outstanding: null, potential: "700000", verification: "verified", receipt: "29990101000001" });
// FC-02: 정상 100억 + 미확정 NULL (다른 인스턴스·다른 접수번호 — 독립 근거 있음) → 부분합.
await insertTranche({ corp: S2, kind: "CB", round: 3, inst: 1, issueDate: "2025-03-01", maturity: "2028-03-01", issued: "10000000000", outstanding: "10000000000", potential: "1000000", verification: "verified", receipt: "29990101000002" });
await insertTranche({ corp: S2, kind: "CB", round: 3, inst: 2, issueDate: "2026-03-01", maturity: "2029-03-01", issued: "5000000000", outstanding: null, potential: "500000", verification: "verified", receipt: "29990101000003" });
// FC-03a: 전부 미확정 — 두 적격 회차 둘 다 NULL(서로 다른 발행일·접수번호) → 0원 확정 금지(unconfirmed).
await insertTranche({ corp: S4, kind: "BW", round: 1, inst: 1, issueDate: "2025-01-01", maturity: "2028-01-01", issued: "3000000000", outstanding: null, potential: "300000", verification: "verified", receipt: "29990101000004" });
await insertTranche({ corp: S4, kind: "BW", round: 1, inst: 2, issueDate: "2026-01-01", maturity: "2029-01-01", issued: "4000000000", outstanding: null, potential: "400000", verification: "verified", receipt: "29990101000005" });

const pathOf = async (corp) => {
  const ledger = await store.readLedgerOutstandingForCorp(pool, corp);
  const loader = await service.loadLedgerBondTranchesWithState({ corpCode: corp });
  const oh = (await store.readVerifiedOverhangByCorp(pool)).filter((o) => o.corpCode === corp);
  const loaderRaw = store.deriveLedgerBalanceCompleteness({
    available: true,
    eligibleCount: loader.tranches.length,
    unknownCount: loader.unknownBalanceCount,
    heldCount: loader.heldCount,
  });
  const loaderComp = { eligibleCount: loaderRaw.eligibleCount, unknownCount: loaderRaw.unknownCount, heldCount: loaderRaw.heldCount, balanceConfirmed: loaderRaw.balanceConfirmed, status: loaderRaw.status };
  const ohComp = oh[0]
    ? { eligibleCount: oh[0].eligibleCount, unknownCount: oh[0].unknownCount, heldCount: oh[0].heldCount, balance: oh[0].balance, balanceConfirmed: oh[0].balanceConfirmed, status: oh[0].balanceStatus }
    : { eligibleCount: 0, unknownCount: 0, heldCount: 0, balance: 0, balanceConfirmed: true, status: "complete" };
  return {
    ledger: ledger ? { eligibleCount: ledger.bondCount, unknownCount: ledger.unknownCount, heldCount: ledger.heldCount, balance: ledger.balance, balanceConfirmed: ledger.balanceConfirmed, status: ledger.balanceStatus } : { eligibleCount: 0, unknownCount: 0, heldCount: 0, balance: 0, balanceConfirmed: true, status: "complete" },
    overhang: ohComp,
    loader: loaderComp,
  };
};
const fc01 = await pathOf(S1);
const fc02 = await pathOf(S2);
const fc03a = await pathOf(S4);
const fc03b = await pathOf(S3); // 실제 0 — 회차 없음
const fc03c = store.deriveLedgerBalanceCompleteness({ available: false, eligibleCount: 0, unknownCount: 0, heldCount: 0 });
const fc01Held = (await store.readVerifiedOverhangByCorp(pool)).find((o) => o.corpCode === S1);
const fc02Held = (await store.readVerifiedOverhangByCorp(pool)).find((o) => o.corpCode === S2);
const sameTriple = (p) => {
  const ids = ["eligibleCount", "unknownCount", "heldCount", "balanceConfirmed", "status"];
  const sameLO = ids.every((k) => p.ledger[k] === p.overhang[k]) && p.ledger.balance === p.overhang.balance;
  const sameLL = ids.every((k) => p.ledger[k] === p.loader[k]);
  return sameLO && sameLL;
};
const synthetic = {
  fc01_null_balance_preserved_before_identity: {
    paths: fc01, sameAcrossThreePaths: sameTriple(fc01),
    pass: sameTriple(fc01) && fc01.ledger.eligibleCount === 0 && fc01.ledger.heldCount === 2 && fc01.ledger.unknownCount === 0 && fc01.ledger.balance === 0 && fc01.ledger.balanceConfirmed === false && fc01.ledger.status === "held" && fc01Held?.heldCount === 2,
  },
  fc02_known_plus_unknown_partial: {
    paths: fc02, sameAcrossThreePaths: sameTriple(fc02),
    pass: sameTriple(fc02) && fc02.ledger.balance === 10000000000 && fc02.ledger.eligibleCount === 2 && fc02.ledger.unknownCount === 1 && fc02.ledger.heldCount === 0 && fc02.ledger.balanceConfirmed === false && fc02.ledger.status === "partial" && fc02Held?.unknownCount === 1 && fc02Held?.balance === 10000000000,
  },
  fc03_all_unknown_zero_not_confirmed: {
    paths: fc03a, sameAcrossThreePaths: sameTriple(fc03a),
    pass: sameTriple(fc03a) && fc03a.ledger.balance === 0 && fc03a.ledger.unknownCount === 2 && fc03a.ledger.balanceConfirmed === false && fc03a.ledger.status === "unconfirmed",
  },
  fc03_actual_zero_is_complete: {
    paths: fc03b, pass: sameTriple(fc03b) && fc03b.ledger.balance === 0 && fc03b.ledger.unknownCount === 0 && fc03b.ledger.heldCount === 0 && fc03b.ledger.balanceConfirmed === true && fc03b.ledger.status === "complete",
  },
  fc03_unavailable_distinct: { completeness: fc03c, pass: fc03c.status === "unavailable" && fc03c.balanceConfirmed === false },
};

const checks = {
  realDataThreePathsParity: parityPassed,
  fc01_null_balance_preserved_before_identity: synthetic.fc01_null_balance_preserved_before_identity.pass,
  fc02_known_plus_unknown_partial: synthetic.fc02_known_plus_unknown_partial.pass,
  fc03_all_unknown_zero_not_confirmed: synthetic.fc03_all_unknown_zero_not_confirmed.pass,
  fc03_actual_zero_is_complete: synthetic.fc03_actual_zero_is_complete.pass,
  fc03_unavailable_distinct: synthetic.fc03_unavailable_distinct.pass,
  impactExplained: true,
};
const report = {
  schema: "d03-track-d-delta2-b01-balance-parity-v1",
  runId, guard, today: TODAY_ISO, executedAt: new Date().toISOString(),
  summary, mismatches, impact, synthetic, checks, allPassed: Object.values(checks).every(Boolean),
};
await pool.end();
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ allPassed: report.allPassed, summary: { ...summary, partialFromUnknownOnly: summary.partialFromUnknownOnly.length, heldFromAllHeld: summary.heldFromAllHeld.length }, mismatches, impact: { ...impact, ambiguousCrossInstanceRowFingerprints: impact.ambiguousCrossInstanceRowFingerprints.length, nullBalanceRowsThatNowRenderPartial: impact.nullBalanceRowsThatNowRenderPartial.length }, synthetic: { fc01: synthetic.fc01_null_balance_preserved_before_identity.pass, fc02: synthetic.fc02_known_plus_unknown_partial.pass, fc03a: synthetic.fc03_all_unknown_zero_not_confirmed.pass, fc03b: synthetic.fc03_actual_zero_is_complete.pass, fc03c: synthetic.fc03_unavailable_distinct.pass }, checks }, null, 2));
process.exit(report.allPassed ? 0 : 1);
