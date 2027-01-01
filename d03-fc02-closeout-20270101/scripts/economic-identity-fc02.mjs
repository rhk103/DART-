/**
 * D-03 EXT-FC-02-B/C (2027-01-02) — economic identity evidence for the 8 priority groups (prior excluded 930.1억).
 *
 * EXT-FC-02-B correction: THREE separate evidence layers are reported and NEVER conflated:
 *   (a) rawXmlEvidence          — does an original document record exist / is it complete? (existence only)
 *   (b) contractComparison      — was the original contract text actually read and compared? (NOT PERFORMED here)
 *   (c) independentDebtDetermination — positive independent-debt verdict. It can be CONFIRMED only when
 *       BOTH the contract comparison was performed AND its result is DISTINCT_OBLIGATION AND the product's
 *       verified-metadata classifier agrees. Record existence / metadata alone can NEVER produce a
 *       confirmed verdict (metadataAloneNeverConfirms = true).
 *
 * EXT-FC-02-C: `newRuleEligibleCount` / confirmed & held sums are NOT member-count proxies — they come from
 * running the ACTUAL candidate module (`applyTrancheEligibility`, `classifyEconomicIdentity`) from
 * D03_CANDIDATE_DIR on the real rows with the actual joined disclosure metadata.
 *
 * Read-only on an ephemeral per-run PostgreSQL 18.7 cluster (closeout-db-guard.mjs identity binding, disposed
 * on exit) loaded from the LOCAL preserved production dump copy. No network, no external collection, no
 * production DB access, no product-code change, no group numbers hardcoded in product code.
 * Output is anonymized: identifiers appear only as short SHA-256 fingerprints.
 */
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { createHash } from "node:crypto";
import { createEphemeralCluster, disposeEphemeralCluster, loadPg } from "./closeout-db-guard.mjs";

const OUT = process.argv[2] ?? "/workspace/.tmp/d03_fc02_stage/logs/06-FC02-ECONOMIC-IDENTITY-PRIORITY8.json";
const CAND = process.env.D03_CANDIDATE_DIR ?? "/workspace/.tmp/d03_fc02_work/dart";
const DUMP = "/workspace/downloads/d03-prod-db-readonly-dump-20270101/dart-prod-readonly-20270101.dump";
const PRIORITY = ["G05", "G06", "G08", "G09", "G13", "G14", "G15", "G21"];
const TODAY = "2027-01-01";
const pg = await loadPg();
const sha = (v) => createHash("sha256").update(String(v)).digest("hex");
const fp = (s) => sha(s).slice(0, 16);
const fpTranche = (id) => fp(`tranche:${id}`);
const fpReceipt = (r) => fp(`receipt:${r}`);
const fpChain = (k) => (k ? fp(`chain:${k}`) : null);

const elig = await import(`file://${CAND}/artifacts/api-server/dist/dart-bot/disclosure-eligibility.mjs`);

mkdirSync(OUT.replace(/\/[^/]+$/, ""), { recursive: true });
const report = {
  schema: "d03-fc02-economic-identity-priority8-v2",
  executedAt: new Date().toISOString(),
  scope: "8 priority groups (prior excluded balance 930.1억) — layered evidence (raw XML existence / contract comparison / independent-debt determination) + actual candidate gate consumption",
  today: TODAY,
  candidateModule: { dirTag: "isolated-candidate", module: "artifacts/api-server/dist/dart-bot/disclosure-eligibility.mjs" },
  sourceDump: { file: "dart-prod-readonly-20270101.dump", sha256: "01268e67e414a4f2c791703940503ed1f43879d03bd3ed4e75e6f65564e89c4a" },
  boundary: { productionDbTouched: false, externalCollection: false, productCodeChangedByThisScript: false, groupNumbersHardcodedInProduct: false, metadataAloneNeverConfirms: true },
  priorityGroups: PRIORITY,
  layers: {
    rawXmlEvidence: "existence/completeness of stored original document records ONLY — never proof of a separate debt",
    contractComparison: "requires reading and comparing the original contract text of both members — NOT performed by this local-metadata script",
    independentDebtDetermination: "CONFIRMED only if contractComparison.performed && result==DISTINCT_OBLIGATION && candidate classifier==DISTINCT_OBLIGATION; otherwise NOT_CONFIRMED",
  },
};
let cluster = null;

/**
 * Positive independent-debt verdict — three-layer gate. Existence/metadata alone can NEVER confirm.
 */
function determineIndependentDebt({ productDecision, contractComparison }) {
  if (!contractComparison || contractComparison.performed !== true) {
    return {
      confirmed: false,
      status: "NOT_CONFIRMED_CONTRACT_COMPARISON_NOT_PERFORMED",
      productDecision,
      contractVerified: false,
      reason: "원문 계약 대조가 수행되지 않았다 — 문서 존재·메타데이터만으로 독립 채무를 확정하지 않는다",
    };
  }
  if (contractComparison.result !== "DISTINCT_OBLIGATION") {
    return { confirmed: false, status: "NOT_CONFIRMED_CONTRACT_COMPARISON_NOT_DISTINCT", productDecision, contractVerified: true, reason: "원문 계약 대조 결과가 별개 발행을 입증하지 못했다" };
  }
  if (productDecision !== "DISTINCT_OBLIGATION") {
    return { confirmed: false, status: "NOT_CONFIRMED_PRODUCT_CLASSIFIER_NOT_DISTINCT", productDecision, contractVerified: true, reason: "제품 검증 메타데이터 판정이 별개 발행을 입증하지 못했다" };
  }
  return { confirmed: true, status: "CONFIRMED_INDEPENDENT_DEBT", productDecision, contractVerified: true, reason: "원문 계약 대조와 제품 판정이 모두 별개 발행을 입증했다" };
}

try {
  cluster = await createEphemeralCluster({ runId: "fc02analysis", purpose: "fc02-economic-identity" });
  const adminUrl = `postgresql://postgres:${encodeURIComponent(readFileSync(cluster.postgresPasswordFile, "utf8").trim())}@127.0.0.1:${cluster.port}/dart_closeout_${cluster.runId}`;
  const env = { ...process.env, LD_LIBRARY_PATH: "/workspace/.tmp/d03_closeout_pgsetup/sysroot/usr/lib/x86_64-linux-gnu:/usr/lib/x86_64-linux-gnu" };
  let r = spawnSync("/usr/lib/postgresql/18/bin/pg_restore", ["--schema-only", "--no-owner", "--no-privileges", "-d", adminUrl, DUMP], { encoding: "utf8", env, timeout: 200_000 });
  if (r.status !== 0) throw new Error(`schema-only restore failed: ${r.stderr.slice(0, 300)}`);
  const targets = ["company_bond_tranches", "dart_disclosures", "dart_raw_documents", "company_capital_events", "dart_disclosure_extraction_corrections"];
  r = spawnSync("/usr/lib/postgresql/18/bin/pg_restore", ["--data-only", "--no-owner", "--no-privileges", "-d", adminUrl, ...targets.flatMap((t) => ["-t", t]), DUMP], { encoding: "utf8", env, timeout: 200_000 });
  if (r.status !== 0) throw new Error(`data-only restore failed: ${r.stderr.slice(0, 300)}`);
  const c = new pg.Client({ connectionString: adminUrl });
  await c.connect();
  report.ephemeralCluster = { runId: cluster.runId, port: cluster.port, clusterSystemId: cluster.clusterSystemId, pgVersion: cluster.pgVersion };
  report.rowCounts = {
    company_bond_tranches: Number((await c.query("select count(*)::int n from company_bond_tranches")).rows[0].n),
    dart_disclosures: Number((await c.query("select count(*)::int n from dart_disclosures")).rows[0].n),
    dart_raw_documents: Number((await c.query("select count(*)::int n from dart_raw_documents")).rows[0].n),
    company_capital_events: Number((await c.query("select count(*)::int n from company_capital_events")).rows[0].n),
    dart_disclosure_extraction_corrections: Number((await c.query("select count(*)::int n from dart_disclosure_extraction_corrections")).rows[0].n),
  };

  // same candidate population & grouping as prior a01 / fc02 analysis
  const rows = (await c.query(
    `select t.id, t.corp_code, t.bond_kind, t.round_no, t.round_instance,
            to_char(t.issue_date,'YYYY-MM-DD') as issue_date, to_char(t.maturity_date,'YYYY-MM-DD') as maturity_date,
            t.issued_amount::text as issued_amount, t.outstanding_amount::text as outstanding_amount,
            t.potential_shares::text as potential_shares, t.verification_status, t.status, t.source_receipt_no,
            d.id as ew_disclosure_id, d.receipt_no as ew_receipt_no,
            to_char(d.report_date,'YYYY-MM-DD') as ew_report_date, d.title as ew_title, d.category as ew_category,
            d.confirmed_original_disclosure_id as ew_confirmed_original_id, d.chain_root_id as ew_chain_root_id,
            d.is_chain_latest as ew_is_chain_latest, d.status as ew_status,
            d.extracted->>'issueRound' as ew_issue_round, d.extracted->>'bondKind' as ew_bond_kind
       from company_bond_tranches t
       left join dart_disclosures d on d.receipt_no = t.source_receipt_no
      where (t.outstanding_amount is null or t.outstanding_amount > 0)
        and coalesce(t.status,'active') not in ('matured','redeemed','withdrawn')
        and t.bond_kind in ('CB','BW','EB','RCPS')
        and (t.maturity_date is null or t.maturity_date >= date '${TODAY}')
      order by t.corp_code, t.bond_kind, t.round_no, t.id`)).rows;
  const oldGroups = new Map();
  for (const row of rows) {
    const k = `${row.corp_code}|${row.bond_kind}|${row.round_no}`;
    (oldGroups.get(k) ?? oldGroups.set(k, []).get(k)).push(row);
  }
  const dupGroups = [...oldGroups.entries()].filter(([, members]) => members.length > 1);
  const groupById = new Map(dupGroups.map(([k, members], idx) => [`G${String(idx + 1).padStart(2, "0")}`, { key: k, members }]));
  report.population = { activeCandidateRows: rows.length, duplicateCandidateGroups: dupGroups.length };

  const groupsOut = [];
  for (const gid of PRIORITY) {
    const g = groupById.get(gid);
    if (!g) throw new Error(`group ${gid} not found in recomputed population`);
    const members = g.members;
    const [corpCode, bondKind, roundNo] = g.key.split("|");
    const memberOut = [];
    const gateInputRows = [];
    for (const m of members) {
      const receipt = String(m.source_receipt_no ?? "").trim();
      const rawDocs = receipt
        ? (await c.query("select id, source, partial, body_bytes, sha256 from dart_raw_documents where receipt_no = $1 order by id limit 5", [receipt])).rows
        : [];
      const capEvents = receipt
        ? (await c.query("select event_type, status, count(*)::int n from company_capital_events where receipt_no = $1 group by 1,2 order by 1,2", [receipt])).rows
        : [];
      const corrections = receipt ? Number((await c.query("select count(*)::int n from dart_disclosure_extraction_corrections where receipt_no = $1", [receipt])).rows[0].n) : 0;

      // (a) raw XML — existence / completeness ONLY (never used for the debt verdict)
      const rawXml = {
        present: rawDocs.length > 0,
        completeness: rawDocs.length === 0 ? "absent" : rawDocs.some((d) => d.partial === true) ? "present_partial" : "present_full_flag",
        docCount: rawDocs.length,
        bodyBytesClass: rawDocs.length === 0 ? null : (rawDocs[0].body_bytes ?? 0) >= 1_000_000 ? "ge_1mb" : "lt_1mb",
        bodyBytes: rawDocs[0]?.body_bytes ?? null,
        sha256Fingerprint: rawDocs[0]?.sha256 ? fp(rawDocs[0].sha256) : null,
      };

      // evidence from joined disclosure metadata (candidate builder = single source of truth)
      const evidence = elig.trancheEconomicIdentityEvidenceFromDisclosure({
        disclosureId: m.ew_disclosure_id, receiptNo: m.ew_receipt_no, title: m.ew_title,
        isChainLatest: m.ew_is_chain_latest, chainRootId: m.ew_chain_root_id,
        confirmedOriginalDisclosureId: m.ew_confirmed_original_id,
      });
      const titleClass = m.ew_title
        ? String(m.ew_title).split(String(corpCode)).join("[REDACTED_CORP]")
        : null;
      memberOut.push({
        fingerprint: fpTranche(m.id),
        roundInstance: Number(m.round_instance ?? 1),
        issueDate: m.issue_date,
        maturityDate: m.maturity_date,
        issuedAmount: m.issued_amount,
        outstandingAmount: m.outstanding_amount,
        verificationStatus: m.verification_status ?? null,
        status: m.status ?? null,
        sourceReceiptPresent: receipt !== "",
        sourceReceiptFingerprint: receipt ? fpReceipt(receipt) : null,
        rawXml,
        disclosure: {
          found: evidence.disclosureFound,
          reportDate: m.ew_report_date ?? null,
          category: m.ew_category ?? null,
          titleRole: evidence.documentRole,
          titleClass: titleClass ? titleClass.replace(/\(.*?\)|\[.*?\]/g, (s) => s).slice(0, 80) : null,
          correctionMarked: evidence.correctionMarked,
          chainLatest: evidence.chainLatest,
          chainKeyFingerprint: fpChain(evidence.chainKey),
          confirmedOriginalPresent: Boolean(m.ew_confirmed_original_id),
          chainRootPresent: m.ew_chain_root_id !== null && m.ew_chain_root_id !== undefined,
          disclosureStatus: m.ew_status ?? null,
          extractedIssueRoundPresent: m.ew_issue_round !== null && m.ew_issue_round !== undefined,
          extractedBondKind: m.ew_bond_kind ?? null,
        },
        capitalEventEvidence: capEvents,
        extractionCorrectionCount: corrections,
      });
      gateInputRows.push({
        kind: "bond_tranche",
        id: m.id,
        corpCode: m.corp_code,
        bondKind: m.bond_kind,
        roundNo: m.round_no,
        roundInstance: m.round_instance,
        issueDate: m.issue_date,
        evidenceDate: m.issue_date,
        sourceReceiptNo: m.source_receipt_no,
        verificationStatus: m.verification_status,
        issuedAmount: m.issued_amount,
        outstandingAmount: m.outstanding_amount,
        potentialShares: m.potential_shares,
        economicIdentityEvidence: evidence,
      });
    }

    // (c) actual candidate JS gate + classifier over this group's real rows
    const gate = elig.applyTrancheEligibility(gateInputRows, { today: TODAY });
    const eligibleIds = new Set(gate.eligible.map((x) => x.id));
    const heldById = new Map(gate.held.map((h) => [h.row.id, h.verdict]));
    for (let i = 0; i < members.length; i += 1) {
      const id = gateInputRows[i].id;
      memberOut[i].gate = {
        eligible: eligibleIds.has(id),
        statusBucket: heldById.get(id)?.statusBucket ?? "ELIGIBLE",
        reasonCodes: heldById.get(id)?.reasonCodes ?? [],
      };
    }
    const pairDecision = members.length === 2
      ? elig.classifyEconomicIdentity(gateInputRows[0], gateInputRows[1])
      : (() => {
        const decisions = [];
        for (let i = 0; i < gateInputRows.length; i += 1) for (let j = i + 1; j < gateInputRows.length; j += 1) decisions.push(elig.classifyEconomicIdentity(gateInputRows[i], gateInputRows[j]));
        return decisions.every((d) => d === "DISTINCT_OBLIGATION") ? "DISTINCT_OBLIGATION" : decisions.some((d) => d === "SAME_OBLIGATION") ? "SAME_OBLIGATION" : "UNRESOLVED";
      })();

    // (a) raw XML evidence layer — coverage only
    const bothRaw = memberOut.every((m) => m.rawXml.present);
    const anyRaw = memberOut.some((m) => m.rawXml.present);
    const rawXmlEvidence = {
      coverage: bothRaw ? "both" : anyRaw ? "partial" : "none",
      bothMembersRawPresent: bothRaw,
      membersWithRaw: memberOut.filter((m) => m.rawXml.present).length,
      note: "원문 존재·완전성 표시일 뿐 별개 채무의 증거가 아니다",
    };
    // (b) contract comparison layer — never performed by this metadata script
    const contractComparison = {
      performed: false,
      status: "NOT_PERFORMED_NO_CONTRACT_TEXT_EXTRACTION",
      result: null,
      reason: "이 스크립트는 원문 본문의 계약 내용을 읽지 않는다 — 원문 존재/메타데이터와 계약 대조를 분리한다(EXT-FC-02-B)",
      independentDebtProven: false,
    };
    // (c) independent-debt determination layer — three-layer gated
    const determination = determineIndependentDebt({ productDecision: pairDecision, contractComparison });

    // actual consumption measured by the candidate gate
    const eligibleMembers = memberOut.filter((m) => m.gate.eligible);
    const heldMembers = memberOut.filter((m) => !m.gate.eligible);
    const sumOutstanding = (list) => list.reduce((s, m) => s + BigInt(m.outstandingAmount ?? "0"), 0n);
    const rankOf = (s) => (s === "verified" || s === "accepted_manual" ? 2 : s === "partial" ? 1 : 0);
    const ranked = [...members].sort((l, rr) => {
      const a = rankOf(rr.verification_status) - rankOf(l.verification_status); if (a) return a;
      const b = Number(rr.round_instance ?? 1) - Number(l.round_instance ?? 1); if (b) return b;
      const cc = String(rr.issue_date ?? "").localeCompare(String(l.issue_date ?? "")); if (cc) return cc;
      return Number(rr.id) - Number(l.id);
    });
    const priorExcludedBalance = ranked.slice(1).reduce((s, m) => s + BigInt(m.outstanding_amount ?? "0"), 0n);

    groupsOut.push({
      group: gid,
      memberCount: members.length,
      memberFingerprints: memberOut.map((m) => m.fingerprint).sort(),
      bondKind,
      roundNo: Number(roundNo),
      members: memberOut,
      rawXmlEvidence,
      contractComparison,
      independentDebtDetermination: { ...determination, productDecisionSource: "candidate classifyEconomicIdentity on joined disclosure metadata" },
      concurrentConsumption: {
        measuredBy: "candidate applyTrancheEligibility (actual JS gate) on real rows",
        newRuleEligibleCount: eligibleMembers.length,
        newRuleHeldCount: heldMembers.length,
        confirmedOutstanding: sumOutstanding(eligibleMembers).toString(),
        heldOutstanding: sumOutstanding(heldMembers).toString(),
        positiveBalanceSum: sumOutstanding(memberOut).toString(),
        priorRuleExcludedBalance: priorExcludedBalance.toString(),
      },
    });
  }

  const sumPrior = groupsOut.reduce((s, g) => s + BigInt(g.concurrentConsumption.priorRuleExcludedBalance), 0n);
  const sumPositive = groupsOut.reduce((s, g) => s + BigInt(g.concurrentConsumption.positiveBalanceSum), 0n);
  const sumConfirmed = groupsOut.reduce((s, g) => s + BigInt(g.concurrentConsumption.confirmedOutstanding), 0n);
  const sumHeld = groupsOut.reduce((s, g) => s + BigInt(g.concurrentConsumption.heldOutstanding), 0n);
  report.groups = groupsOut;
  report.summary = {
    groupCount: groupsOut.length,
    priorExcludedBalanceSum: sumPrior.toString(),
    priorExcludedBalanceSumEok: Number(sumPrior) / 100_000_000,
    positiveBalanceSum: sumPositive.toString(),
    positiveBalanceSumEok: Number(sumPositive) / 100_000_000,
    actualGateConfirmedOutstanding: sumConfirmed.toString(),
    actualGateConfirmedOutstandingEok: Number(sumConfirmed) / 100_000_000,
    actualGateHeldOutstanding: sumHeld.toString(),
    actualGateHeldOutstandingEok: Number(sumHeld) / 100_000_000,
    newRuleEligibleCountSum: groupsOut.reduce((s, g) => s + g.concurrentConsumption.newRuleEligibleCount, 0),
    productDecisionCounts: groupsOut.reduce((m, g) => { const k = g.independentDebtDetermination.productDecision; m[k] = (m[k] ?? 0) + 1; return m; }, {}),
    determinationStatusCounts: groupsOut.reduce((m, g) => { const k = g.independentDebtDetermination.status; m[k] = (m[k] ?? 0) + 1; return m; }, {}),
    rawXmlCoverage: groupsOut.reduce((m, g) => { const k = g.rawXmlEvidence.coverage; m[k] = (m[k] ?? 0) + 1; return m; }, {}),
    contractComparisonPerformedGroups: groupsOut.filter((g) => g.contractComparison.performed === true).length,
    confirmedIndependentDebtGroups: groupsOut.filter((g) => g.independentDebtDetermination.confirmed === true).length,
    priorExcludedSumMatchesAudit9301: sumPrior.toString() === "93010000000",
    positiveSumMatches1661_64Eok: sumPositive.toString() === "166164000000",
  };
  report.checks = {
    eightGroupsPresent: groupsOut.length === 8,
    priorExcludedSumMatchesBaseline930_1: sumPrior.toString() === "93010000000",
    positiveSumMatchesBaseline1661_64: sumPositive.toString() === "166164000000",
    rawXmlPresenceAloneDoesNotConfirm: groupsOut.every((g) => !(g.rawXmlEvidence.bothMembersRawPresent === true && g.contractComparison.performed === false && g.independentDebtDetermination.confirmed === true)),
    contractComparisonNotPerformedNeverConfirms: groupsOut.every((g) => g.contractComparison.performed === true || g.independentDebtDetermination.confirmed === false),
    metadataAloneNeverConfirms: groupsOut.every((g) => g.contractComparison.performed === true || g.independentDebtDetermination.status !== "CONFIRMED_INDEPENDENT_DEBT"),
    actualGateConfirmedZero: sumConfirmed === 0n,
    actualGateHeldEqualsPositiveSum: sumHeld === sumPositive,
    newRuleEligibleCountFromActualGate: groupsOut.every((g) => g.concurrentConsumption.newRuleEligibleCount === g.members.filter((m) => m.gate.eligible).length),
    anonymizedOnlyFingerprints: /^[a-f0-9]{16}$/.test(groupsOut[0].memberFingerprints[0]),
  };
  report.allPassed = Object.values(report.checks).every(Boolean);
  await c.end();
} catch (e) {
  report.error = String(e.stack ?? e).slice(0, 1500);
  report.allPassed = false;
} finally {
  if (cluster) {
    const d = disposeEphemeralCluster(cluster);
    report.clusterDisposal = { disposed: d.disposed, reason: d.reason ?? null, clusterDirRemoved: d.record?.clusterDirRemoved ?? null };
  }
}
writeFileSync(OUT, JSON.stringify(report, null, 1));
console.log(JSON.stringify({
  allPassed: report.allPassed, checks: report.checks, summary: report.summary, error: report.error ?? null,
  groups: (report.groups ?? []).map((g) => ({
    group: g.group, decision: g.independentDebtDetermination.productDecision, det: g.independentDebtDetermination.status,
    raw: g.rawXmlEvidence.coverage, confirm: g.independentDebtDetermination.confirmed,
    eligible: g.concurrentConsumption.newRuleEligibleCount, confirmedSum: g.concurrentConsumption.confirmedOutstanding, heldSum: g.concurrentConsumption.heldOutstanding, priorExcluded: g.concurrentConsumption.priorRuleExcludedBalance,
  })),
}, null, 1));
process.exit(report.allPassed ? 0 : 1);
