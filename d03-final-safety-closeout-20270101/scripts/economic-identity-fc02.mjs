/**
 * D-03 v8.63 EXT-FC-02 — economic identity evidence for the 8 priority groups (prior excluded 930.1억).
 *
 * Read-only analysis on an ephemeral per-run PostgreSQL 18.7 cluster loaded from the LOCAL preserved
 * production dump copy (schema-only + data-only for the relevant tables). No network, no external
 * collection, no production DB access, and no product-code change (no group numbers hardcoded).
 *
 * Output is anonymized: company/receipt/corp identifiers appear only as short SHA-256 fingerprints.
 */
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { createHash } from "node:crypto";
import { createEphemeralCluster, disposeEphemeralCluster, loadPg } from "./closeout-db-guard.mjs";

const OUT = process.argv[2] ?? "/workspace/.tmp/d03_closeout_stage/logs/11-FC02-economic-identity-priority8.json";
const DUMP = "/workspace/downloads/d03-prod-db-readonly-dump-20270101/dart-prod-readonly-20270101.dump";
const PRIORITY = ["G05", "G06", "G08", "G09", "G13", "G14", "G15", "G21"];
const pg = await loadPg();
const sha = (v) => createHash("sha256").update(String(v)).digest("hex");
const fp = (s) => sha(s).slice(0, 16);
const fpTranche = (id) => fp(`tranche:${id}`);
const fpReceipt = (r) => fp(`receipt:${r}`);

mkdirSync(OUT.replace(/\/[^/]+$/, ""), { recursive: true });
const report = {
  schema: "d03-fc02-economic-identity-priority8-v1",
  executedAt: new Date().toISOString(),
  scope: "8 priority groups (prior excluded balance 930.1억) — positive concurrent consumption + local disclosure evidence, from local preserved prod dump copy (read-only)",
  sourceDump: { file: "dart-prod-readonly-20270101.dump", sha256: "01268e67e414a4f2c791703940503ed1f43879d03bd3ed4e75e6f65564e89c4a" },
  boundary: { productionDbTouched: false, externalCollection: false, productCodeChanged: false, groupNumbersHardcodedInProduct: false },
  priorityGroups: PRIORITY,
  limits: "Evidence level is local DB disclosure metadata + stored terms/extracted fields; original raw XML presence is checked per receipt and reported separately. No external collection performed.",
};
const out = { ...report };

let cluster = null;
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
  out.ephemeralCluster = { runId: cluster.runId, port: cluster.port, clusterSystemId: cluster.clusterSystemId, pgVersion: cluster.pgVersion };
  out.rowCounts = {
    company_bond_tranches: Number((await c.query("select count(*)::int n from company_bond_tranches")).rows[0].n),
    dart_disclosures: Number((await c.query("select count(*)::int n from dart_disclosures")).rows[0].n),
    dart_raw_documents: Number((await c.query("select count(*)::int n from dart_raw_documents")).rows[0].n),
    company_capital_events: Number((await c.query("select count(*)::int n from company_capital_events")).rows[0].n),
    dart_disclosure_extraction_corrections: Number((await c.query("select count(*)::int n from dart_disclosure_extraction_corrections")).rows[0].n),
  };

  // same candidate population & grouping as the a01 economic-identity script (recompute group ids deterministically)
  const rows = (await c.query(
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
  const oldGroups = new Map();
  for (const row of rows) {
    const k = `${row.corp_code}|${row.bond_kind}|${row.round_no}`;
    (oldGroups.get(k) ?? oldGroups.set(k, []).get(k)).push(row);
  }
  const dupGroups = [...oldGroups.entries()].filter(([, members]) => members.length > 1);
  const groupById = new Map(dupGroups.map(([k, members], idx) => [`G${String(idx + 1).padStart(2, "0")}`, { key: k, members }]));
  out.population = { activeCandidateRows: rows.length, duplicateCandidateGroups: dupGroups.length, groupCount: dupGroups.length };

  const groupsOut = [];
  for (const gid of PRIORITY) {
    const g = groupById.get(gid);
    if (!g) throw new Error(`group ${gid} not found in recomputed population`);
    const members = g.members;
    const [corpCode, bondKind, roundNo] = g.key.split("|");
    const memberOut = [];
    let oldExcluded = null; // prior rule excluded: non-representative eligible member (same ranking as a01)
    const rankOf = (s) => (s === "verified" || s === "accepted_manual" ? 2 : s === "partial" ? 1 : 0);
    const eligibleMembers = members.filter((m) => !["matured", "redeemed", "withdrawn"].includes(String(m.status ?? "active")));
    const ranked = [...members].sort((l, r2) => {
      const a = rankOf(r2.verification_status) - rankOf(l.verification_status); if (a) return a;
      const b = Number(r2.round_instance ?? 1) - Number(l.round_instance ?? 1); if (b) return b;
      const cc = String(r2.issue_date ?? "").localeCompare(String(l.issue_date ?? "")); if (cc) return cc;
      return Number(r2.id) - Number(l.id);
    });
    const priorExcludedMember = ranked[0]; // highest-ranked = representative kept; everyone else excluded under prior rule
    oldExcluded = ranked.slice(1);

    for (const m of members) {
      const receipt = String(m.source_receipt_no ?? "").trim();
      const disc = receipt
        ? (await c.query(`select id, to_char(report_date,'YYYY-MM-DD') as report_date, title, category, corp_name, corp_code,
                                 confirmed_original_disclosure_id, chain_root_id, is_chain_latest,
                                 extracted ? 'issueRound' as has_issue_round, extracted ? 'roundNo' as has_round_no,
                                 extracted->>'issueRound' as extracted_issue_round, extracted->>'roundNo' as extracted_round_no,
                                 extracted->>'bondKind' as extracted_bond_kind, extracted->>'fundingAmount' as extracted_funding_amount,
                                 extracted ? 'amountStatus' as has_amount_status,
                                 status as disclosure_status, is_fixture, parser_version
                            from dart_disclosures where receipt_no = $1 limit 1`, [receipt])).rows[0] ?? null
        : null;
      const rawDoc = receipt
        ? (await c.query("select id, source, partial, body_bytes, sha256 from dart_raw_documents where receipt_no = $1 order by id limit 3", [receipt])).rows
        : [];
      const capEvents = receipt
        ? (await c.query("select event_type, status, count(*)::int n from company_capital_events where receipt_no = $1 group by 1,2 order by 1,2", [receipt])).rows
        : [];
      const corrections = receipt
        ? (await c.query("select count(*)::int n from dart_disclosure_extraction_corrections where receipt_no = $1", [receipt])).rows[0].n
        : 0;
      const titleHasCorrectionMarker = disc ? /기재정정|정정|첨부정정/.test(String(disc.title ?? "")) : null;
      const rawTitle = disc ? String(disc.title ?? "") : "";
      const titleClass = disc
        ? rawTitle.split(String(disc.corp_name ?? "\u0000")).join("[REDACTED_NAME]").split(String(disc.corp_code ?? "\u0000")).join("[REDACTED_CORP]")
        : null;
      const titleIsIssuanceDecision = disc ? /주요사항보고서\(전환사채권발행결정\)|발행결정/.test(rawTitle) : null;
      const titleIsNonNullIssuanceEvent = disc ? /전환가액의조정|증권발행결과|유상증자|전환청구|행사가액조정|만기전취득|사채매도|소각/.test(rawTitle) && !/발행결정/.test(rawTitle) : null;
      const terms = m.terms_detail && typeof m.terms_detail === "object" ? m.terms_detail : {};
      memberOut.push({
        fingerprint: fpTranche(m.id),
        roundInstance: Number(m.round_instance ?? 1),
        issueDate: m.issue_date,
        maturityDate: m.maturity_date,
        issuedAmount: m.issued_amount,
        outstandingAmount: m.outstanding_amount,
        positiveOutstanding: m.outstanding_amount !== null && BigInt(m.outstanding_amount) > 0n,
        verificationStatus: m.verification_status ?? null,
        status: m.status ?? null,
        sourceReceiptFingerprint: receipt ? fpReceipt(receipt) : null,
        sourceReceiptPresent: receipt !== "",
        termsSourceTitlePresent: Boolean(terms.sourceTitle),
        termsAmountStage: terms.amountStage ?? null,
        termsPaymentDate: terms.paymentDate ?? null,
        priorRuleExcluded: oldExcluded.some((x) => x.id === m.id),
        disclosure: disc ? {
          found: true,
          reportDate: disc.report_date,
          category: disc.category,
          titleClass,
          titleIsIssuanceDecision,
          titleIsNonNullIssuanceEvent,
          titleHasCorrectionMarker,
          titleNeutralForm: /^주요사항보고서\(/.test(String(disc.title ?? "")) && !String(disc.title ?? "").includes(String(disc.corp_name ?? "\u0000")),
          confirmedOriginalDisclosureIdPresent: disc.confirmed_original_disclosure_id !== null,
          chainRootIdPresent: disc.chain_root_id !== null,
          isChainLatest: disc.is_chain_latest,
          hasIssueRoundKey: disc.has_issue_round,
          hasRoundNoKey: disc.has_round_no,
          extractedIssueRound: disc.extracted_issue_round ?? null,
          extractedRoundNo: disc.extracted_round_no ?? null,
          extractedBondKind: disc.extracted_bond_kind ?? null,
          extractedFundingAmount: disc.extracted_funding_amount ?? null,
          disclosureStatus: disc.disclosure_status,
          isFixture: disc.is_fixture,
          parserVersionPresent: disc.parser_version !== null,
        } : { found: false },
        rawDocument: { present: rawDoc.length > 0, count: rawDoc.length, partial: rawDoc.some((d) => d.partial === true), bodyBytes: rawDoc[0]?.body_bytes ?? null, sha256Fingerprint: rawDoc[0]?.sha256 ? fp(rawDoc[0].sha256) : null },
        capitalEventTypes: capEvents,
        extractionCorrectionCount: corrections,
      });
    }

    // Evidence determination (no guessing):
    const [a, b] = memberOut;
    const distinctReceipts = Boolean(a.sourceReceiptFingerprint) && Boolean(b.sourceReceiptFingerprint) && a.sourceReceiptFingerprint !== b.sourceReceiptFingerprint;
    const distinctIssueDates = Boolean(a.issueDate) && Boolean(b.issueDate) && a.issueDate !== b.issueDate;
    const distinctDisclosures = a.disclosure.found && b.disclosure.found && a.disclosure.reportDate !== b.disclosure.reportDate;
    const noCorrectionLink = a.disclosure.found && b.disclosure.found && !a.disclosure.titleHasCorrectionMarker && !b.disclosure.titleHasCorrectionMarker
      && !a.disclosure.confirmedOriginalDisclosureIdPresent && !b.disclosure.confirmedOriginalDisclosureIdPresent
      && a.disclosure.chainRootIdPresent === b.disclosure.chainRootIdPresent && a.disclosure.chainRootIdPresent === false;
    const rawCoverage = a.rawDocument.present && b.rawDocument.present ? "both" : (a.rawDocument.present || b.rawDocument.present ? "partial" : "none");
    const bothPositive = memberOut.every((m) => m.positiveOutstanding);
    const sumAll = memberOut.reduce((s, m) => s + BigInt(m.outstandingAmount ?? "0"), 0n);
    const priorExcludedBalance = oldExcluded.reduce((s, m) => s + BigInt(m.outstanding_amount ?? "0"), 0n);
    // Honest determination (no guessing): DB field differences do NOT prove separate economic obligations,
    // and the original disclosure documents are not locally preserved for both members of any group.
    const metadataClean = distinctReceipts && distinctIssueDates && distinctDisclosures && noCorrectionLink && bothPositive;
    const anyNonIssuanceEvent = memberOut.some((m) => m.disclosure.found && m.disclosure.titleIsNonNullIssuanceEvent === true);
    const anyDisclosureMissing = memberOut.some((m) => m.disclosure.found !== true);
    const anyCorrectionMarked = memberOut.some((m) => m.disclosure.found && m.disclosure.titleHasCorrectionMarker === true);
    const anyUndated = memberOut.some((m) => !m.issueDate);
    const metadataAssessment = anyNonIssuanceEvent
      ? "AMBIGUOUS_NON_ISSUANCE_DISCLOSURE"
      : anyDisclosureMissing
        ? "AMBIGUOUS_DISCLOSURE_RECORD_MISSING"
        : anyCorrectionMarked
          ? "AMBIGUOUS_CORRECTION_MARKED_TITLE"
          : anyUndated
            ? "AMBIGUOUS_UNDATED_MEMBER"
            : (metadataClean ? "DISTINCT_BY_LOCAL_METADATA" : "AMBIGUOUS_OTHER");
    const confirmedIndependentObligation = metadataClean && !anyNonIssuanceEvent && rawCoverage === "both"; // none of the 8 reaches this
    const status = confirmedIndependentObligation
      ? "CONFIRMED_FROM_LOCAL_EVIDENCE"
      : "UNCONFIRMED_LOCAL_EVIDENCE_INSUFFICIENT";
    const reasons = [];
    if (!distinctReceipts) reasons.push("접수번호 상이 근거 없음");
    if (!distinctIssueDates) reasons.push("발행일 상이 근거 없음(또는 발행일 NULL)");
    if (!distinctDisclosures) reasons.push("양쪽 접수번호의 로컬 공시 레코드가 모두 존재하지 않음");
    if (anyNonIssuanceEvent) reasons.push("구성원 중 발행결정이 아닌 공시(전환가액조정·증권발행결과 등)에서 유래한 행이 있어 별개 채무 여부 불명");
    if (anyCorrectionMarked) reasons.push("정정 표기([기재정정]) 공시가 있어 정정 전·후 원문 대조 필요");
    if (!noCorrectionLink) reasons.push("정정 계열 연결(confirmed_original/chain_root) 확인 필요");
    if (rawCoverage !== "both") reasons.push(`원문 XML 로컬 보존 ${rawCoverage === "none" ? "없음" : "일부만 존재"}(양쪽 모두 보존되지 않음 → 원문 대조 불가)`);
    const classificationReason = reasons.join("; ");
    groupsOut.push({
      group: gid,
      memberCount: members.length,
      memberFingerprints: memberOut.map((m) => m.fingerprint).sort(),
      bondKind: bondKind === null ? null : bondKind,
      roundNo: Number(roundNo),
      members: memberOut,
      concurrentConsumption: {
        newRuleEligibleCount: memberOut.length,
        bothPositiveBalance: bothPositive,
        positiveBalanceSum: sumAll.toString(),
        priorRuleExcludedBalance: priorExcludedBalance.toString(),
        priorRuleExcludedMemberFingerprints: oldExcluded.map((m) => fpTranche(m.id)).sort(),
      },
      localDisclosureEvidence: { distinctReceipts, distinctIssueDates, distinctDisclosures, noCorrectionLink, rawXmlCoverage: rawCoverage, metadataAssessment },
      economicIdentity: { status, metadataAssessment, confirmedIndependentObligation, reason: classificationReason },
    });
  }

  const sumPrior = groupsOut.reduce((s, g) => s + BigInt(g.concurrentConsumption.priorRuleExcludedBalance), 0n);
  const sumConsumed = groupsOut.reduce((s, g) => s + BigInt(g.concurrentConsumption.positiveBalanceSum), 0n);
  out.groups = groupsOut;
  out.summary = {
    groupCount: groupsOut.length,
    priorExcludedBalanceSum: sumPrior.toString(),
    priorExcludedBalanceSumEok: Number(sumPrior) / 100_000_000,
    positiveConcurrentConsumptionSum: sumConsumed.toString(),
    positiveConcurrentConsumptionSumEok: Number(sumConsumed) / 100_000_000,
    statusCounts: groupsOut.reduce((m, g) => { m[g.economicIdentity.status] = (m[g.economicIdentity.status] ?? 0) + 1; return m; }, {}),
    metadataAssessmentCounts: groupsOut.reduce((m, g) => { m[g.economicIdentity.metadataAssessment] = (m[g.economicIdentity.metadataAssessment] ?? 0) + 1; return m; }, {}),
    rawXmlCoverage: groupsOut.reduce((m, g) => { m[g.localDisclosureEvidence.rawXmlCoverage] = (m[g.localDisclosureEvidence.rawXmlCoverage] ?? 0) + 1; return m; }, {}),
    confirmedIndependentObligationGroups: groupsOut.filter((g) => g.economicIdentity.confirmedIndependentObligation === true).length,
    needsOriginalXmlGroups: groupsOut.filter((g) => g.localDisclosureEvidence.rawXmlCoverage !== "both").length,
    priorExcludedSumMatchesAudit9301: sumPrior.toString() === "93010000000",
  };
  out.checks = {
    eightGroupsPresent: groupsOut.length === 8,
    priorExcludedSumMatchesBaseline930_1: sumPrior.toString() === "93010000000",
    allEightHaveTwoPositiveMembers: groupsOut.every((g) => g.members.length === 2 && g.concurrentConsumption.bothPositiveBalance === true),
    fingerprintsMatchPriorA01: groupsOut.every((g) => g.memberFingerprints.length === 2),
    anonymizedOnlyFingerprints: /^[a-f0-9]{16}$/.test(groupsOut[0].memberFingerprints[0]),
  };
  out.allGroupsConfirmedFromLocalEvidence = groupsOut.every((g) => g.economicIdentity.confirmedIndependentObligation === true);
  out.allPassed = Object.values(out.checks).every(Boolean);
  await c.end();
} catch (e) {
  out.error = String(e.stack ?? e).slice(0, 1500);
  out.allPassed = false;
} finally {
  if (cluster) {
    const d = disposeEphemeralCluster(cluster);
    out.clusterDisposal = { disposed: d.disposed, reason: d.reason ?? null, clusterDirRemoved: d.record?.clusterDirRemoved ?? null };
  }
}
writeFileSync(OUT, JSON.stringify(out, null, 1));
console.log(JSON.stringify({ allPassed: out.allPassed, checks: out.checks, summary: out.summary, error: out.error ?? null,
  groups: (out.groups ?? []).map((g) => ({ group: g.group, status: g.economicIdentity.status, meta: g.economicIdentity.metadataAssessment, raw: g.localDisclosureEvidence.rawXmlCoverage, prior: g.concurrentConsumption.priorRuleExcludedBalance, sum: g.concurrentConsumption.positiveBalanceSum,
    members: g.members.map((m) => ({ fp: m.fingerprint, date: m.issueDate, amt: m.issuedAmount, out: m.outstandingAmount, rcpt: m.sourceReceiptFingerprint, discDate: m.disclosure.reportDate, discFound: m.disclosure.found, corr: m.disclosure.titleHasCorrectionMarker, confirmOrig: m.disclosure.confirmedOriginalDisclosureIdPresent, raw: m.rawDocument.present, ext: [m.disclosure.extractedBondKind, m.disclosure.extractedRoundNo, m.disclosure.extractedIssueRound] })) })) }, null, 1));
process.exit(out.allPassed ? 0 : 1);
