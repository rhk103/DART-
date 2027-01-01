/**
 * D-03 EXT-FC-02-C — actual candidate consumption executor (child process of fc02-actual-consumption-verify.mjs).
 *
 * Loads the ACTUAL built candidate modules (dist) with DATABASE_URL pointed at the caller's disposable
 * read-only copy of the local preserved production dump. It only calls the candidate's own loaders and gate:
 *   · service.loadLedgerBondTranchesWithState  (public/admin detail + telegram attach path)
 *   · service.attachLedgerBondTranches          (telegram block path)
 *   · capital-ledger-store.readLedgerOutstandingForCorp (admin company summary path)
 *   · capital-ledger-store.readVerifiedOverhangByCorp   (overhang summary path)
 *   · disclosure-eligibility.applyTrancheEligibility / classifyEconomicIdentity (JS gate)
 * Output contains only fingerprints (never real corp codes / receipt numbers / company names).
 *
 * Request JSON arrives on stdin; response is written to argv[2].
 */
import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import { readFileSync, writeFileSync } from "node:fs";

const CAND = process.env.D03_CANDIDATE_DIR ?? "/workspace/.tmp/d03_fc02_work/dart";
const OUT = process.argv[2];
const request = JSON.parse(readFileSync(0, "utf8"));
const sha = (v) => createHash("sha256").update(String(v)).digest("hex");
const fp = (v) => sha(v).slice(0, 16);
const fpCorp = (corp) => fp(`corp:${corp}`);
const fpTkey = (corp, kind, roundNo, instance) => fp(`tkey:${corp}|${kind}|${roundNo}|${instance}`);

const require = createRequire(`${CAND}/artifacts/api-server/package.json`);
const pg = require("pg");
const svc = await import(`${CAND}/artifacts/api-server/dist/dart-bot/service.mjs`);
const ledger = await import(`${CAND}/artifacts/api-server/dist/dart-bot/capital-ledger-store.mjs`);
const elig = await import(`${CAND}/artifacts/api-server/dist/dart-bot/disclosure-eligibility.mjs`);

const TODAY = request.today ?? "2027-01-01";
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 4 });

const out = {
  schema: "fc02-candidate-consumption-v1",
  executedAt: new Date().toISOString(),
  candidateDir: "workspace-isolated-candidate",
  today: TODAY,
  mainLoader: [],
  loadErrors: [],
  attach: [],
  ledgerSummary: [],
  gateAll: null,
};

try {
  // ── 1) JS gate over the full candidate row set (actual candidate module) ──
  const inputRows = request.rows.map((r) => ({
    kind: "bond_tranche",
    id: r.id,
    corpCode: r.corp_code,
    bondKind: r.bond_kind,
    roundNo: r.round_no,
    roundInstance: r.round_instance,
    issueDate: r.issue_date,
    evidenceDate: r.issue_date,
    sourceReceiptNo: r.source_receipt_no,
    verificationStatus: r.verification_status,
    issuedAmount: r.issued_amount,
    outstandingAmount: r.outstanding_amount,
    potentialShares: r.potential_shares,
    economicIdentityEvidence: elig.trancheEconomicIdentityEvidenceFromDisclosure({
      disclosureId: r.ew_disclosure_id,
      receiptNo: r.ew_receipt_no,
      title: r.ew_title,
      isChainLatest: r.ew_is_chain_latest,
      chainRootId: r.ew_chain_root_id,
      confirmedOriginalDisclosureId: r.ew_confirmed_original_id,
    }),
  }));
  const gate = elig.applyTrancheEligibility(inputRows, { today: TODAY });
  const eligibleIds = new Set(gate.eligible.map((r) => r.id));
  const heldById = new Map(gate.held.map((h) => [h.row.id, h.verdict]));

  // economic identity decision per row (cross-instance pairs, actual classifier)
  const byBase = new Map();
  for (const r of inputRows) {
    const key = `${r.corpCode}|${String(r.bondKind).toUpperCase()}|${r.roundNo}`;
    (byBase.get(key) ?? byBase.set(key, []).get(key)).push(r);
  }
  const decisionById = new Map();
  const groupDecisions = [];
  for (const [baseKey, members] of byBase) {
    const instances = [...new Set(members.map((m) => Number(m.roundInstance ?? 1) || 1))];
    if (instances.length > 1 && members.length > 1) {
      const decisions = [];
      for (let i = 0; i < members.length; i += 1) {
        for (let j = i + 1; j < members.length; j += 1) {
          const a = members[i]; const b = members[j];
          if ((Number(a.roundInstance ?? 1) || 1) === (Number(b.roundInstance ?? 1) || 1)) continue;
          decisions.push({ a: a.id, b: b.id, decision: elig.classifyEconomicIdentity(a, b) });
        }
      }
      const allDistinct = decisions.length > 0 && decisions.every((d) => d.decision === "DISTINCT_OBLIGATION");
      const anySame = decisions.some((d) => d.decision === "SAME_OBLIGATION");
      const final = allDistinct ? "DISTINCT_OBLIGATION" : anySame ? "SAME_OBLIGATION" : "UNRESOLVED";
      for (const m of members) decisionById.set(m.id, final);
      groupDecisions.push({ groupKeyFp: fp(`base:${baseKey}`), memberCount: members.length, instances: instances.length, pairCount: decisions.length, finalDecision: final });
    } else {
      for (const m of members) decisionById.set(m.id, "SINGLE_INSTANCE");
    }
  }

  out.gateAll = {
    rowCount: inputRows.length,
    eligibleCount: gate.eligible.length,
    heldCount: gate.held.length,
    rows: request.rows.map((r) => {
      const verdict = heldById.get(r.id);
      const keyFp = fpTkey(r.corp_code, r.bond_kind, r.round_no, r.round_instance);
      return {
        id: r.id,
        keyFp,
        memberFp: fp(`tranche:${r.id}`),
        corpFp: fpCorp(r.corp_code),
        outstandingAmount: r.outstanding_amount,
        issuedAmount: r.issued_amount,
        issueDate: r.issue_date,
        roundInstance: r.round_instance,
        eligible: eligibleIds.has(r.id),
        statusBucket: verdict?.statusBucket ?? "ELIGIBLE",
        reasonCodes: verdict?.reasonCodes ?? [],
        economicDecision: decisionById.get(r.id) ?? null,
        ev: (() => {
          const e = inputRows.find((x) => x.id === r.id)?.economicIdentityEvidence;
          return {
            disclosureFound: e?.disclosureFound ?? null, documentRole: e?.documentRole ?? null,
            correctionMarked: e?.correctionMarked ?? null, chainLatest: e?.chainLatest ?? null,
            hasChainKey: Boolean(e?.chainKey), hasCorrectionOfKey: Boolean(e?.correctionOfKey),
            chainKeyFp: e?.chainKey ? fp(`chain:${e.chainKey}`) : null,
            correctionOfKeyFp: e?.correctionOfKey ? fp(`chain:${e.correctionOfKey}`) : null,
            receiptFp: r.source_receipt_no ? fp(`receipt:${String(r.source_receipt_no).trim()}`) : null,
          };
        })(),
      };
    }),
    groupDecisions,
  };

  // ── 2) actual candidate loaders per corp ──
  for (const corp of request.corps) {
    try {
      const loaded = await svc.loadLedgerBondTranchesWithState({ corpCode: corp });
      const eligible = loaded.tranches.map((t) => ({
        keyFp: fpTkey(corp, t.bondKind, t.roundNo, t.roundInstance ?? 1),
        outstandingAmount: t.outstandingAmount === null ? null : String(t.outstandingAmount),
      }));
      out.mainLoader.push({
        corpFp: fpCorp(corp),
        stateKind: loaded.state.kind,
        heldCount: loaded.heldCount,
        unknownCount: loaded.unknownBalanceCount,
        eligible,
      });
      const summary = await ledger.readLedgerOutstandingForCorp(pool, corp);
      out.ledgerSummary.push({
        corpFp: fpCorp(corp),
        present: summary !== null,
        balance: summary?.balance ?? null,
        bondCount: summary?.bondCount ?? null,
        heldCount: summary?.heldCount ?? null,
        unknownCount: summary?.unknownCount ?? null,
        balanceStatus: summary?.balanceStatus ?? null,
        balanceConfirmed: summary?.balanceConfirmed ?? null,
      });
    } catch (e) {
      out.loadErrors.push({ corpFp: fpCorp(corp), error: String(e.message).slice(0, 300) });
    }
  }

  // ── 3) telegram attach path for the priority corps (same loader, state contract) ──
  for (const corp of request.priorityCorps) {
    try {
      const attached = await svc.attachLedgerBondTranches({ corpCode: corp });
      out.attach.push({
        corpFp: fpCorp(corp),
        stateKind: attached.ledgerBondTranchesState?.kind ?? null,
        unavailable: attached.ledgerBondTranchesUnavailable === true,
        tranches: (attached.ledgerBondTranches ?? []).map((t) => ({
          keyFp: fpTkey(corp, t.bondKind, t.roundNo, t.roundInstance ?? 1),
          outstandingAmount: t.outstandingAmount === null ? null : String(t.outstandingAmount),
        })),
      });
    } catch (e) {
      out.loadErrors.push({ corpFp: fpCorp(corp), error: `attach:${String(e.message).slice(0, 300)}` });
    }
  }

  // ── 4) overhang summary (all corps at once) ──
  const overhang = await ledger.readVerifiedOverhangByCorp(pool);
  out.overhang = overhang.map((o) => ({
    corpFp: fpCorp(o.corpCode),
    balance: o.balance,
    tranches: o.tranches,
    unknownCount: o.unknownCount,
    heldCount: o.heldCount,
    eligibleCount: o.eligibleCount,
    balanceStatus: o.balanceStatus,
    balanceConfirmed: o.balanceConfirmed,
  }));
} catch (e) {
  out.fatal = String(e.stack ?? e).slice(0, 2000);
} finally {
  try { await pool.end(); } catch { /* ignore */ }
}
writeFileSync(OUT, JSON.stringify(out));
console.log(JSON.stringify({ ok: !out.fatal, mainLoader: out.mainLoader?.length, ledgerSummary: out.ledgerSummary?.length, attach: out.attach?.length, overhang: out.overhang?.length, loadErrors: out.loadErrors?.length, eligible: out.gateAll?.eligibleCount ?? null, held: out.gateAll?.heldCount ?? null, fatal: out.fatal ?? null }));
process.exit(out.fatal ? 1 : 0);
