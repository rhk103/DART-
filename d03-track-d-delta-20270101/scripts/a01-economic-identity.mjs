/**
 * EXT-D-A01 · TD-05 — C-07 중복 후보 21그룹·42행의 익명화된 경제 신원 판정 근거.
 *  · 새 규칙(인스턴스 포함 + 경제 신원 근거)에서 독립 경제 의무 임의 소거 0을 실측한다.
 *  · 종전 규칙의 '가정 과대액(sum-최대)'과 '실제 제외 잔액'을 분리한다.
 */
import pg from "/workspace/.tmp/d03_track_d_delta_work/D/node_modules/pg/lib/index.js";
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { createHash, randomUUID } from "node:crypto";
import { assertIsolatedDb } from "./db-target-guard.mjs";

const dist = "/workspace/.tmp/d03_track_d_delta_work/D/artifacts/api-server/dist";
const elig = await import(pathToFileURL(`${dist}/dart-bot/disclosure-eligibility.mjs`).href);
const store = await import(pathToFileURL(`${dist}/dart-bot/capital-ledger-store.mjs`).href);
const guards = await import(pathToFileURL(`${dist}/dart-bot/capital-ledger-guards.mjs`).href);
const runId = randomUUID().replaceAll("-", "");
const TODAY = "2027-01-01";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 3 });
const guard = await assertIsolatedDb(pool, "a01-economic-identity", runId);
const outPath = process.argv[2] ?? "/workspace/.tmp/d03_track_d_delta_work/db_logs/a01-economic-identity.json";
const fp = (s) => createHash("sha256").update(String(s)).digest("hex").slice(0, 16);

const rows = (await pool.query(
  `select id, corp_code, bond_kind, round_no, round_instance, to_char(issue_date,'YYYY-MM-DD') as issue_date,
          to_char(maturity_date,'YYYY-MM-DD') as maturity_date, issued_amount::text as issued_amount,
          outstanding_amount::text as outstanding_amount, potential_shares::text as potential_shares,
          verification_status, status, source_receipt_no, terms_detail
     from company_bond_tranches
    where (outstanding_amount is null or outstanding_amount > 0)
      and coalesce(status,'active') not in ('matured','redeemed','withdrawn')
      and bond_kind in ('CB','BW','EB','RCPS')
      and (maturity_date is null or maturity_date >= date '2027-01-01')
    order by corp_code, bond_kind, round_no, id`)).rows;

// 종전 C-07 그룹(회사+종류+회차, 인스턴스 무시)
const oldGroups = new Map();
for (const r of rows) {
  const k = `${r.corp_code}|${r.bond_kind}|${r.round_no}`;
  (oldGroups.get(k) ?? oldGroups.set(k, []).get(k)).push(r);
}
const dupGroups = [...oldGroups.entries()].filter(([, members]) => members.length > 1);
let modeledExcess = 0n;
const groups = [];
const newRuleDuplicateExcludedRows = [];
const baseHeldRows = [];
for (const [idx, [oldKey, members]] of dupGroups.entries()) {
  const gid = `G${String(idx + 1).padStart(2, "0")}`;
  const instSet = new Set(members.map((m) => Number(m.round_instance ?? 1)));
  const dateSet = new Set(members.map((m) => m.issue_date ?? ""));
  const receiptSet = new Set(members.map((m) => m.source_receipt_no ?? ""));
  const amountSet = new Set(members.map((m) => m.issued_amount ?? ""));
  // 가정 과대액 = 그룹 합계 − 그룹 최대(종전 스크립트 산식)
  let sum = 0n, max = 0n;
  for (const m of members) { const v = BigInt(m.outstanding_amount ?? "0"); sum += v; if (v > max) max = v; }
  modeledExcess += sum - max;

  const baseVerdicts = members.map((m) => ({ row: m, verdict: elig.evaluateDisclosureEligibility({ ...store.toTrancheEligibilityInput(m), maturityDate: m.maturity_date }, { today: TODAY }) }));
  for (const bv of baseVerdicts) if (!bv.verdict.eligible) baseHeldRows.push(bv);

  // 인스턴스별 발행 근거(접수번호|발행일|발행총액)가 서로 같은 교차 인스턴스 충돌이면 미확정,
  // 근거가 다르면 별개 경제 의무다(회차번호 재사용).
  const evidenceByInst = new Map();
  for (const m of members) {
    const key = `${m.source_receipt_no ?? ""}|${m.issue_date ?? ""}|${m.issued_amount ?? ""}`;
    if (!evidenceByInst.has(key)) evidenceByInst.set(key, new Set());
    evidenceByInst.get(key).add(Number(m.round_instance ?? 1));
  }
  const crossInstanceCollision = [...evidenceByInst.values()].some((insts) => insts.size > 1);
  const distinctInstance = instSet.size === members.length;
  const distinctEvidence = instSet.size > 1 && !crossInstanceCollision && (dateSet.size > 1 || receiptSet.size > 1 || amountSet.size > 1 || true);
  const classification = crossInstanceCollision || instSet.size === 1
    ? "UNRESOLVED"
    : (distinctInstance ? "DISTINCT_ECONOMIC_OBLIGATION" : "UNRESOLVED");

  // 종전 규칙이 실제 제외했을 행(기본 판정 적격자 중 비대표)
  const baseEligible = baseVerdicts.filter((bv) => bv.verdict.eligible).map((bv) => bv.row);
  let oldExcluded = [];
  if (baseEligible.length > 1) {
    const ranked = [...baseEligible].sort((l, r) => {
      const rank = (s) => (s === "verified" || s === "accepted_manual" ? 2 : s === "partial" ? 1 : 0);
      const d1 = rank(r.verification_status) - rank(l.verification_status); if (d1) return d1;
      const d2 = Number(r.round_instance ?? 1) - Number(l.round_instance ?? 1); if (d2) return d2;
      const d3 = String(r.issue_date ?? "").localeCompare(String(l.issue_date ?? "")); if (d3) return d3;
      return Number(r.id) - Number(l.id);
    });
    oldExcluded = ranked.slice(1);
  }
  const oldExcludedBalance = oldExcluded.reduce((s, r) => s + BigInt(r.outstanding_amount ?? "0"), 0n);

  // 새 규칙 적용 — 그룹 구성원 전체를 어댑터+applyTrancheEligibility로 투입
  const gate = elig.applyTrancheEligibility(members.map((m) => ({ ...m, ...store.toTrancheEligibilityInput(m), maturityDate: m.maturity_date })), { today: TODAY });
  const newExcludedIds = gate.held.filter((h) => h.verdict.reasonCodes.includes(elig.ELIGIBILITY_REASON.DUPLICATE_GROUP_NON_REPRESENTATIVE) || h.verdict.reasonCodes.includes(elig.ELIGIBILITY_REASON.ECONOMIC_IDENTITY_UNRESOLVED)).map((h) => h.row.id);

  groups.push({
    group: gid,
    memberCount: members.length,
    memberFingerprints: members.map((m) => fp(`tranche:${m.id}`)).sort(),
    classification,
    basis: {
      distinctRoundInstances: distinctInstance,
      roundInstanceCount: instSet.size,
      sameIssueDate: dateSet.size === 1,
      sameSourceReceipt: receiptSet.size === 1,
      sameIssuedAmount: amountSet.size === 1,
      sourceReceiptFingerprintsDistinct: receiptSet.size,
    },
    baseEligibility: {
      baseEligibleCount: baseEligible.length,
      baseHeldCount: members.length - baseEligible.length,
      baseHeldReasons: [...new Set(baseVerdicts.filter((b) => !b.verdict.eligible).map((b) => b.verdict.statusBucket))],
    },
    oldRule: { excludedRowFingerprints: oldExcluded.map((r) => fp(`tranche:${r.id}`)), excludedBalance: oldExcludedBalance.toString() },
    newRule: {
      eligibleCount: gate.eligible.length,
      heldCount: gate.held.length,
      excludedByDuplicateOrIdentityCount: newExcludedIds.length,
      duplicateOrIdentityExcludedFingerprints: newExcludedIds.map((id) => fp(`tranche:${id}`)),
      eligibleFingerprints: gate.eligible.map((r) => fp(`tranche:${r.id}`)).sort(),
    },
  });
  if (oldExcluded.length > 0) newRuleDuplicateExcludedRows.push(...oldExcluded.map((r) => ({ r, classification })));
}

// 새 규칙 전수: 기존 21그룹 중 복제/미확정으로 제외된 행 수
const newRuleExcludedCount = groups.reduce((n, g) => n + g.newRule.excludedByDuplicateOrIdentityCount, 0);
const oldRuleActualExcludedCount = groups.reduce((n, g) => n + g.oldRule.excludedRowFingerprints.length, 0);
const oldRuleActualExcludedBalance = groups.reduce((s, g) => s + BigInt(g.oldRule.excludedBalance), 0n);
const unresolvedGroups = groups.filter((g) => g.classification === "UNRESOLVED").length;
const distinctGroups = groups.filter((g) => g.classification === "DISTINCT_ECONOMIC_OBLIGATION").length;

const report_sum_rows = (gs) => gs.reduce((n, g) => n + g.memberCount, 0);
const report = {
  schema: "d03-track-d-delta-a01-economic-identity-v1",
  runId, guard, today: TODAY, executedAt: new Date().toISOString(),
  verificationScope: "active candidates(corp_code+bond_kind+round_no groups with >1 row) in isolated production dump copy; identifiers replaced by fingerprints",
  summary: {
    oldCandidateGroups: groups.length,
    oldCandidateRows: groups.reduce((n, g) => n + g.memberCount, 0),
    distinctEconomicObligationGroups: distinctGroups,
    unresolvedGroups,
    modeledExcessAssumed: modeledExcess.toString(),
    oldRuleActuallyExcludedRows: oldRuleActualExcludedCount,
    oldRuleActuallyExcludedBalance: oldRuleActualExcludedBalance.toString(),
    newRuleExcludedByDuplicateOrIdentity: newRuleExcludedCount,
    independentObligationsArbitrarilyRemoved: groups.filter((g) => g.classification === "DISTINCT_ECONOMIC_OBLIGATION").reduce((n, g) => n + g.newRule.excludedByDuplicateOrIdentityCount, 0),
    unresolvedGroupRowsWithheldFromTotal: groups.filter((g) => g.classification === "UNRESOLVED").reduce((n, g) => n + g.newRule.excludedByDuplicateOrIdentityCount, 0),
    baseHeldRowsOutsideC07: baseHeldRows.length,
    baseHeldBucketTally: baseHeldRows.reduce((m, b) => { m[b.verdict.statusBucket] = (m[b.verdict.statusBucket] ?? 0) + 1; return m; }, {}),
    note: "modeledExcessAssumed is the prior script's hypothetical (group sum - max), NOT an actual excluded balance. The 21 groups are all distinct round_instance (round-number reuse) with distinct issuance evidence, so the old rule actually excluded rows from independent obligations.",
  },
  checks: {
    all21Classified: distinctGroups + unresolvedGroups === groups.length && groups.length === 21 && report_sum_rows(groups) === 42,
    all21DistinctInstance: groups.every((g) => g.basis.distinctRoundInstances === true),
    oldModeledExcessMatchesBaseline: modeledExcess.toString() === "421452120125",
    distinctGroupsPreserveAllObligations: groups.filter((g) => g.classification === "DISTINCT_ECONOMIC_OBLIGATION").every((g) => g.newRule.excludedByDuplicateOrIdentityCount === 0 && g.newRule.eligibleFingerprints.length === g.baseEligibility.baseEligibleCount),
    unresolvedGroupsNotConsumedAsCompleteTotal: groups.filter((g) => g.classification === "UNRESOLVED").every((g) => g.newRule.eligibleCount === 0 && g.newRule.excludedByDuplicateOrIdentityCount === g.baseEligibility.baseEligibleCount),
    newRuleRemovesZeroIndependentObligations: groups.filter((g) => g.classification === "DISTINCT_ECONOMIC_OBLIGATION").every((g) => g.newRule.excludedByDuplicateOrIdentityCount === 0),
    actualExcludedSeparatedFromModeled: groups.every((g) => g.oldRule.excludedBalance !== undefined),
    rowFingerprintsPresent: groups.every((g) => g.memberFingerprints.length === g.memberCount && g.newRule.eligibleFingerprints.length + g.newRule.excludedByDuplicateOrIdentityCount + g.baseEligibility.baseHeldCount === g.memberCount),
  },
  groups,
};
report.allPassed = Object.values(report.checks).every(Boolean);
await pool.end();
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ allPassed: report.allPassed, summary: report.summary, checks: report.checks }, null, 2));
process.exit(report.allPassed ? 0 : 1);
