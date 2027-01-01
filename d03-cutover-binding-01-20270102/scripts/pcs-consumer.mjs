/**
 * D03 PRE-CUTOVER SAFETY GATE — candidate consumption / render child executor.
 * Loads the ACTUAL built candidate modules (dist) from D03_CANDIDATE_DIR and runs the candidate's own
 * gate, loaders, summaries, ledger attach and Telegram final render against the caller's disposable copy
 * of the actual Oracle VM backup. Output goes to argv[2] and contains internal ids (parent hashes them).
 */
import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import { readFileSync, writeFileSync } from "node:fs";

const CAND = process.env.D03_CANDIDATE_DIR;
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
const out = { schema: "d03-pregate-consumer-v1", executedAt: new Date().toISOString(), today: TODAY, mainLoader: [], loadErrors: [], ledgerSummary: [], attach: [], renders: [], gateAll: null };

const htmlToText = (html) => String(html)
  .replace(/<br\s*\/?>/gi, "\n").replace(/<\/(p|div|li|tr|h\d)>/gi, "\n")
  .replace(/<[^>]+>/g, "")
  .replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'");

try {
  // 1) JS gate over all candidate rows (actual candidate module)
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
      corpCode: r.ew_corp_code,
    }),
    trancheStatus: r.tranche_status,
    settledIssuanceEventCount: r.ew_settled_issuance_events,
    withdrawalEventCount: r.ew_withdrawal_events,
  }));
  const gate = elig.applyTrancheEligibility(inputRows, { today: TODAY });
  const eligibleIds = new Set(gate.eligible.map((r) => r.id));
  const heldById = new Map(gate.held.map((h) => [h.row.id, h.verdict]));
  const byBase = new Map();
  for (const r of inputRows) {
    const key = `${r.corpCode}|${String(r.bondKind).toUpperCase()}|${r.roundNo}`;
    (byBase.get(key) ?? byBase.set(key, []).get(key)).push(r);
  }
  const decisionById = new Map();
  for (const [, members] of byBase) {
    const instances = [...new Set(members.map((m) => Number(m.roundInstance ?? 1) || 1))];
    if (instances.length > 1 && members.length > 1 && typeof elig.classifyEconomicIdentity === "function") {
      const decisions = [];
      for (let i = 0; i < members.length; i += 1) for (let j = i + 1; j < members.length; j += 1) {
        if ((Number(members[i].roundInstance ?? 1) || 1) === (Number(members[j].roundInstance ?? 1) || 1)) continue;
        decisions.push(elig.classifyEconomicIdentity(members[i], members[j]));
      }
      const final = decisions.length > 0 && decisions.every((d) => d === "DISTINCT_OBLIGATION") ? "DISTINCT_OBLIGATION" : decisions.some((d) => d === "SAME_OBLIGATION") ? "SAME_OBLIGATION" : "UNRESOLVED";
      for (const m of members) decisionById.set(m.id, final);
    } else for (const m of members) decisionById.set(m.id, "SINGLE_INSTANCE");
  }
  out.gateAll = {
    rowCount: inputRows.length,
    eligibleCount: gate.eligible.length,
    heldCount: gate.held.length,
    rows: request.rows.map((r) => {
      const verdict = heldById.get(r.id);
      return {
        id: r.id, keyFp: fpTkey(r.corp_code, r.bond_kind, r.round_no, r.round_instance), corpFp: fpCorp(r.corp_code),
        outstandingAmount: r.outstanding_amount, potentialShares: r.potential_shares,
        eligible: eligibleIds.has(r.id), statusBucket: verdict?.statusBucket ?? "ELIGIBLE",
        reasonCodes: verdict?.reasonCodes ?? [], economicDecision: decisionById.get(r.id) ?? null,
      };
    }),
  };

  // 2) actual loaders for every candidate corp (main loader + ledger summary); overhang once
  out.overhang = (await ledger.readVerifiedOverhangByCorp(pool)).map((o) => ({
    corpCode: o.corpCode, corpFp: fpCorp(o.corpCode), balance: o.balance, tranches: o.tranches, unknownCount: o.unknownCount,
    heldCount: o.heldCount, eligibleCount: o.eligibleCount, balanceStatus: o.balanceStatus, balanceConfirmed: o.balanceConfirmed,
  }));
  for (const corp of request.corps) {
    try {
      const loaded = await svc.loadLedgerBondTranchesWithState({ corpCode: corp });
      out.mainLoader.push({ corpCode: corp, corpFp: fpCorp(corp), stateKind: loaded.state.kind, heldCount: loaded.heldCount, unknownCount: loaded.unknownBalanceCount,
        tranches: loaded.tranches.map((t) => ({ keyFp: fpTkey(corp, t.bondKind, t.roundNo, t.roundInstance ?? 1), outstandingAmount: t.outstandingAmount === null ? null : String(t.outstandingAmount), potentialShares: t.potentialShares === null || t.potentialShares === undefined ? null : String(t.potentialShares) })) });
      const summary = await ledger.readLedgerOutstandingForCorp(pool, corp);
      out.ledgerSummary.push({ corpCode: corp, corpFp: fpCorp(corp), present: summary !== null, balance: summary?.balance ?? null, bondCount: summary?.bondCount ?? null, heldCount: summary?.heldCount ?? null, unknownCount: summary?.unknownCount ?? null, balanceStatus: summary?.balanceStatus ?? null, balanceConfirmed: summary?.balanceConfirmed ?? null });
    } catch (e) { out.loadErrors.push({ corpFp: fpCorp(corp), error: String(e.message).slice(0, 300) }); }
  }

  // 3) attach + Telegram final render for requested disclosure ids
  for (const d of request.renderDisclosures ?? []) {
    try {
      const disclosure = {
        receiptNo: d.receipt_no, corpCode: d.corp_code, receiptDate: null, reportDate: d.report_date, title: d.title,
        corpName: d.corp_name, stockCode: d.stock_code, filerName: d.corp_name, reportUrl: d.dart_url,
        category: d.category || "자금조달", marketCap: d.market_cap === null ? null : Number(d.market_cap),
        extracted: d.extracted ?? {}, summary: d.summary ?? "", impactLevel: d.impact_level ?? "pending", impactReasons: d.impact_reasons ?? [],
      };
      const attached = await svc.attachLedgerBondTranches(disclosure);
      const html = await svc.renderDisclosureWithLedger(disclosure);
      const text = htmlToText(html);
      // Renderer balance format (lib/disclosure-domain formatBillionWon): e.g. 12000000000 → "120.0억"
      const fmtBillion = (value) => {
        if (value === null || value === undefined || !Number.isFinite(value)) return "확인 필요";
        if (Math.abs(value) < 5_000_000) return Math.round(value).toLocaleString("ko-KR");
        const roundedEok = Math.round(Math.abs(value) / 10_000_000) / 10;
        if (roundedEok === 0) return Math.round(value).toLocaleString("ko-KR");
        if (value >= 1_000_000_000_000) {
          const jo = Math.floor(value / 1_000_000_000_000);
          const eok = Math.round((value % 1_000_000_000_000) / 100_000_000);
          return eok > 0 ? `${jo.toLocaleString("ko-KR")}조 ${eok.toLocaleString("ko-KR")}억` : `${jo.toLocaleString("ko-KR")}조`;
        }
        return `${(value / 100_000_000).toLocaleString("ko-KR", { minimumFractionDigits: 1, maximumFractionDigits: 1 })}억`;
      };
      const hit = (amount, hay = text) => {
        const n = Number(amount); if (!Number.isFinite(n) || n <= 0) return false;
        if (hay.includes(fmtBillion(n))) return true;
        return hay.includes(Math.round(n).toLocaleString("ko-KR"));
      };
      const blockIdx = text.lastIndexOf("사채별 미상환 내역");
      const block = blockIdx >= 0 ? text.slice(blockIdx) : "";
      const heldList = request.renderHeldAmountsById?.[String(d.id)] ?? [];
      const eligibleList = (request.renderEligibleAmountsById?.[String(d.id)] ?? []).map((a) => Number(a));
      const heldAmountHits = heldList.filter((a) => hit(a));
      const extractedAmountHits = (d.checkAmounts ?? []).filter((a) => hit(a));
      out.renders.push({
        id: d.id, htmlLen: html.length, htmlSha: sha(html), textLen: text.length, blockLen: block.length,
        attachStateKind: attached.ledgerBondTranchesState?.kind ?? null, attachTrancheCount: (attached.ledgerBondTranches ?? []).length,
        attachUnavailable: attached.ledgerBondTranchesUnavailable === true,
        containsUnavailableLine: text.includes("미상환 내역 확인 불가"),
        containsOutstandingHeader: text.includes("사채별 미상환 내역"),
        heldAmountHitCount: heldAmountHits.length, heldAmountHitFps: heldAmountHits.map((a) => fp(`amt:${a}`)),
        heldAmountHitInBlockExclusiveCount: heldList.filter((a) => hit(a, block) && !eligibleList.includes(Number(a))).length,
        heldAmountHitOutsideBlockCount: heldList.filter((a) => hit(a) && !hit(a, block)).length,
        extractedAmountHitCount: extractedAmountHits.length,
        extractedAmountHitInBlockCount: (d.checkAmounts ?? []).filter((a) => hit(a, block)).length,
      });
    } catch (e) { out.loadErrors.push({ renderIdFp: fp(`disc:${d.id}`), error: `render:${String(e.message).slice(0, 300)}` }); }
  }
} catch (e) {
  out.fatal = String(e.stack ?? e).slice(0, 2000);
} finally { try { await pool.end(); } catch { /* ignore */ } }
writeFileSync(OUT, JSON.stringify(out));
console.log(JSON.stringify({ ok: !out.fatal, eligible: out.gateAll?.eligibleCount ?? null, held: out.gateAll?.heldCount ?? null, mainLoader: out.mainLoader.length, ledgerSummary: out.ledgerSummary.length, renders: out.renders.length, loadErrors: out.loadErrors.length, fatal: out.fatal ?? null }));
process.exit(out.fatal ? 1 : 0);
