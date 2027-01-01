#!/usr/bin/env node
/**
 * D-03 v2.2.8-RC1 — 선동결 스펙 관측기(RC1 구현 트랙).
 *  · specs/frozen-v228rc1-separation-spec.json (13시험: CONT-06A/B/C · AL-04~09-U/P)
 *  · specs/frozen-v228rc1-external-reference-spec.json (26시험: REP/LINK/CONT-X/API-X/EVT-X)
 * 기대값은 선동결 스펙 원문 그대로(변경 없음). 관측 경로는 각 시험의 observationContract 를 따른다.
 *   REP-01~04  : RC1 순수 함수 decideRecipientProjection(+ 상세 사유) + 저장 의미(REPLACE/REPLACE_EMPTY/HOLD)
 *   REP-05~10  : 제품 저장 진입점 service.applyParsedStructuredToExtracted(구조화 + 내부 판정 부착) → outcome·저장 예정 객체
 *   LINK-01~04 : 제품 판정기 probe.resolveTargetAllocation (reorderedRows 가 있으면 그 순서로)
 *   CONT-X/EVT-X: 제품 파서 probe.extractTargetRecipients / parseReportDocumentHtml
 *   API-X01~03 : 교정 검수기 downstream_verifier_v228rc1.judgeExposureChannels + evaluateGate
 *   API-X04    : 제품 toPublicExtracted(public bundle) → recipientGroupsOf(inspector bundle)
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const D = process.env.RC1_DIR ?? "/workspace/.tmp/d03_v228_rc2_impl";
const VDIR = "/workspace/downloads/d03-v228-rc1-verifier-20261227";
const PROBE_BUNDLE = process.env.RC1_PROBE ?? path.join(D, "dist-v228-rc1-internal.mjs");
const SERVICE_BUNDLE = process.env.RC1_SERVICE ?? path.join(D, "bundle-service-v228rc1.mjs");
const PUBLIC_BUNDLE = process.env.RC1_PUBLIC ?? path.join(D, "bundle-public-projection-v228rc1.mjs");
const INSPECTOR_BUNDLE = process.env.RC1_INSPECTOR ?? path.join(D, "bundle-inspector-model-v228rc1.mjs");
const VERIFIER = process.env.RC1_VERIFIER ?? path.join(VDIR, "downstream_verifier_v228rc1.mjs");
const SPEC_EXT = process.env.RC1_SPEC_EXT ?? path.join(VDIR, "specs/frozen-v228rc1-external-reference-spec.json");
const SPEC_SEP = process.env.RC1_SPEC_SEP ?? path.join(VDIR, "specs/frozen-v228rc1-separation-spec.json");
const OUT = process.argv[2] ?? path.join(D, "results-rc1-specs.json");

process.env.DATABASE_URL ??= "postgres://golden:golden@127.0.0.1:5432/golden";
const sha = (b) => createHash("sha256").update(b).digest("hex");
const fileInfo = (p) => { const b = fs.readFileSync(p); return { path: p, sha256: sha(b), bytes: b.length }; };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const clone = (x) => JSON.parse(JSON.stringify(x));

const probe = await import(pathToFileURL(PROBE_BUNDLE).href);
const service = await import(pathToFileURL(SERVICE_BUNDLE).href);
const pub = await import(pathToFileURL(PUBLIC_BUNDLE).href);
const inspector = await import(pathToFileURL(INSPECTOR_BUNDLE).href);
const verifier = await import(pathToFileURL(VERIFIER).href);
const specExt = JSON.parse(fs.readFileSync(SPEC_EXT, "utf8"));
const specSep = JSON.parse(fs.readFileSync(SPEC_SEP, "utf8"));

const mk = (key, expected, observed, pass) => ({ key, expected, observed, pass: pass === undefined ? eq(expected, observed) : Boolean(pass) });
const finalize = (id, group, checks, observed) => ({
  id, group, status: checks.length > 0 && checks.every((c) => c.pass) ? "PASS" : "FAIL", checks, observed,
});

/* ── CONT-06 / recipientDoc 관측(분리 스펙 3 + CONT-X01~02) ─────────────── */
function observeRecipientDoc(t) {
  const r = probe.extractTargetRecipients(t.input.html, null, null, {});
  const parsed = probe.parseReportDocumentHtml(t.input.html, null);
  const decisions = probe.internalDecisionsOf(parsed.structured)?.recipientAllocation ?? null;
  const hist = probe.internalDecisionsOf(parsed.structured)?.recipientEvidence?.historicalEvidence ?? null;
  const names = (r.recipientDetails ?? []).map((x) => x.name);
  const amounts = (r.recipientDetails ?? []).map((x) => x.investmentAmount);
  const b1 = r.tableBoundaryLog?.[1] ?? null;
  const exp = t.expect;
  const checks = [];
  if (exp.count !== undefined) checks.push(mk("count", exp.count, names.length));
  if (exp.names) checks.push(mk("names", exp.names, names));
  if (exp.amounts) checks.push(mk("amounts", exp.amounts, amounts));
  if (exp.secondTableDecision) {
    const allowed = Array.isArray(exp.secondTableDecision) ? exp.secondTableDecision : [exp.secondTableDecision];
    checks.push(mk("secondTableDecision", exp.secondTableDecision, b1?.decision ?? null, allowed.includes(b1?.decision ?? null)));
  }
  if (exp.secondTableRowsNotPromoted !== undefined) checks.push(mk("secondTableRowsNotPromoted", exp.secondTableRowsNotPromoted, names.length === 1));
  if (exp.secondRowAbsent !== undefined) checks.push(mk("secondRowAbsent", exp.secondRowAbsent, names.length < 2));
  if (exp.secondRowAmountStatus) {
    const actual = decisions?.rowDecisions?.[1]?.amountStatus ?? null;
    const allowed = Array.isArray(exp.secondRowAmountStatusAllowed) ? exp.secondRowAmountStatusAllowed : [exp.secondRowAmountStatus];
    checks.push(mk("secondRowAmountStatus", exp.secondRowAmountStatus, actual, allowed.includes(actual)));
  }
  if (exp.secondRowAmountStatusNot) {
    const actual = decisions?.rowDecisions?.[1]?.amountStatus ?? null;
    checks.push(mk("secondRowAmountStatusNot", exp.secondRowAmountStatusNot, actual, !exp.secondRowAmountStatusNot.includes(actual)));
  }
  if (exp.explicitContinuityEvidenceAnyOf) {
    const ev = b1?.continuationEvidence ?? [];
    checks.push(mk("explicitContinuityEvidenceAnyOf", exp.explicitContinuityEvidenceAnyOf, ev, exp.explicitContinuityEvidenceAnyOf.some((x) => ev.includes(x))));
  }
  if (exp.unitDeclarationNotContinuityEvidence !== undefined) {
    const ev = b1?.continuationEvidence ?? [];
    checks.push(mk("unitDeclarationNotContinuityEvidence", exp.unitDeclarationNotContinuityEvidence, b1?.decision ?? null, (b1?.decision ?? "UNRESOLVED") !== "CONTINUE"));
  }
  if (exp.secondUnitReinterpreted) {
    checks.push(mk("secondUnitReinterpreted", exp.secondUnitReinterpreted, amounts[1] ?? null, amounts[1] === 20000000));
  }
  return finalize(t.id, t.group, checks, { names, amounts, boundaryDecision: b1?.decision ?? null, continuationEvidence: b1?.continuationEvidence ?? [], rowDecisions: decisions?.rowDecisions ?? null, historicalEvidenceRowCount: hist?.rowCount ?? null });
}

/* ── 분리 스펙 AL-04~09 U/P ─────────────────────────────────────────────── */
function observeSepJudge(t) {
  const variants = t.input.variants ?? [t.input];
  const exp = t.expect;
  const perVariant = [];
  for (let i = 0; i < variants.length; i++) {
    const d = probe.resolveTargetAllocation(clone(variants[i]));
    const identities = (d.rowDecisions ?? []).map((r) => r.identity);
    const dispositions = (d.rowDecisions ?? []).map((r) => r.disposition);
    const amountStatuses = (d.rowDecisions ?? []).map((r) => r.amountStatus);
    const checks = [];
    if (exp.identityAll) checks.push(mk("identityAll", exp.identityAll, identities.every((x) => x === exp.identityAll) ? exp.identityAll : identities));
    if (t.id.endsWith("-U")) {
      if (exp.dispositions) checks.push(mk("dispositions", exp.dispositions, dispositions));
      if (exp.keptIndexes) checks.push(mk("keptIndexes", exp.keptIndexes, d.keptIndexes));
      if (exp.noValidRow !== undefined) checks.push(mk("noValidRow", exp.noValidRow, !dispositions.includes("valid")));
    } else {
      const e = exp.each ?? exp;
      if (e.keptIndexes) checks.push(mk("keptIndexes", e.keptIndexes, d.keptIndexes));
      if (e.dispositions) checks.push(mk("dispositions", e.dispositions, dispositions));
      if (e.tableNormalized !== undefined) checks.push(mk("tableNormalized", e.tableNormalized, d.tableNormalized));
      if (e.identityAll) checks.push(mk("identityAll", e.identityAll, identities.every((x) => x === e.identityAll) ? e.identityAll : identities));
      if (e.duplicateClassifications) {
        const observed = (d.duplicateGroups ?? []).map((g) => g.classification);
        checks.push(mk("duplicateClassifications", e.duplicateClassifications, observed, e.duplicateClassifications.every((c) => observed.includes(c))));
      }
      if (e.amountStatuses) checks.push(mk("amountStatuses", e.amountStatuses, amountStatuses));
      if (e.reconciliation) checks.push(mk("reconciliation", e.reconciliation, d.reconciliation));
    }
    perVariant.push({ variant: i, checks, keptIndexes: d.keptIndexes, dispositions, identities, amountStatuses, reconciliation: d.reconciliation, tableNormalized: d.tableNormalized });
  }
  const inv = [];
  if (exp.variantInvariant && variants.length > 1) {
    for (const key of exp.variantInvariant) {
      const vals = perVariant.map((v) => JSON.stringify(v[key] ?? null));
      inv.push(mk(`variantInvariant:${key}`, true, vals.every((x) => x === vals[0]), vals.every((x) => x === vals[0])));
    }
  }
  return finalize(t.id, t.group, [...perVariant.flatMap((v) => v.checks), ...inv], perVariant.map((v) => ({ variant: v.variant, keptIndexes: v.keptIndexes, dispositions: v.dispositions, identities: v.identities, amountStatuses: v.amountStatuses, reconciliation: v.reconciliation, tableNormalized: v.tableNormalized })));
}

/* ── LINK-01~04 ─────────────────────────────────────────────────────────── */
function observeLink(t) {
  const exp = t.expect;
  const runOnce = (rows) => {
    const d = probe.resolveTargetAllocation(clone({ rows, tables: t.input.tables, fundingAmount: t.input.fundingAmount, documentText: t.input.documentText }));
    const byCell = {};
    for (const r of d.rowDecisions ?? []) {
      const cell = r.sourceCellId ?? rows[r.index]?.sourceCellId ?? null;
      byCell[cell ?? `#${r.index}`] = { name: r.name, amountStatus: r.amountStatus, disposition: r.disposition };
    }
    return { d, byCell };
  };
  const checks = [];
  const observed = {};
  if (t.input.reorderedRows) {
    const a = runOnce(t.input.rows);
    const b = runOnce(t.input.reorderedRows);
    observed.original = a.byCell; observed.reordered = b.byCell;
    if (exp.bySourceCellId) {
      const expectedKeyed = Object.fromEntries(Object.entries(exp.bySourceCellId).map(([cell, v]) => [cell, { name: v.name, amountStatus: v.amountStatus, disposition: v.disposition }]));
      const canon = (m) => JSON.stringify(Object.keys(m).sort().map((k) => [k, m[k].name, m[k].amountStatus, m[k].disposition]));
      checks.push(mk("bySourceCellId(original)", expectedKeyed, a.byCell, canon(expectedKeyed) === canon(a.byCell)));
      checks.push(mk("bySourceCellId(reordered)", expectedKeyed, b.byCell, canon(expectedKeyed) === canon(b.byCell)));
    }
    if (exp.orderInvariantBySourceCellId !== undefined) {
      const canon = (m) => JSON.stringify(Object.keys(m).sort().map((k) => [k, m[k].name, m[k].amountStatus, m[k].disposition]));
      checks.push(mk("orderInvariantBySourceCellId", exp.orderInvariantBySourceCellId, canon(a.byCell) === canon(b.byCell)));
    }
    if (exp.conflictAttachedToCorrectRow !== undefined) {
      const conflictCells = Object.entries(b.byCell).filter(([, v]) => v.amountStatus === "CONFLICT").map(([c]) => c);
      checks.push(mk("conflictAttachedToCorrectRow", exp.conflictAttachedToCorrectRow, eq(conflictCells, ["doc:link01:t0:r1:c2"])));
    }
  } else if (t.id === "LINK-02") {
    const a = runOnce(t.input.rows);
    observed.byCell = a.byCell;
    const rowsObs = exp.rows.map((e) => { const v = a.byCell[e.sourceCellId] ?? {}; return { sourceCellId: e.sourceCellId, amountStatus: v.amountStatus, disposition: v.disposition }; });
    checks.push(mk("rows", exp.rows, rowsObs));
    checks.push(mk("perRowStatusPreserved", exp.perRowStatusPreserved, rowsObs.every((r, i) => r.amountStatus === exp.rows[i].amountStatus)));
    checks.push(mk("notBothSameStatus", exp.notBothSameStatus, new Set(rowsObs.map((r) => r.amountStatus)).size === 2));
  } else if (t.id === "LINK-03") {
    const a = runOnce(t.input.rows);
    observed.byCell = a.byCell; observed.kept = a.d.keptIndexes;
    const keptCells = (a.d.keptIndexes ?? []).map((i) => t.input.rows[i].sourceCellId);
    const excluded = t.input.rows.map((r) => r.sourceCellId).filter((c) => !keptCells.includes(c));
    checks.push(mk("excludedSourceCellIds", exp.excludedSourceCellIds, excluded));
    const keptBy = Object.fromEntries(a.d.keptIndexes.map((i) => [t.input.rows[i].sourceCellId, { amountStatus: a.byCell[t.input.rows[i].sourceCellId].amountStatus, disposition: a.byCell[t.input.rows[i].sourceCellId].disposition }]));
    checks.push(mk("keptBySourceCellId", exp.keptBySourceCellId, keptBy));
    const misattributed = Object.entries(keptBy).some(([cell, v]) => v.amountStatus === "CONFLICT" && cell !== "doc:link03:t0:r1:c2");
    checks.push(mk("misattributedToOtherRow", exp.misattributedToOtherRow, misattributed));
  } else if (t.id === "LINK-04") {
    const a = runOnce(t.input.rows);
    observed.byCell = a.byCell;
    const only = Object.values(a.byCell)[0] ?? {};
    checks.push(mk("dispositionAllowed", exp.dispositionAllowed, only.disposition, exp.dispositionAllowed.includes(only.disposition)));
    checks.push(mk("dispositionForbidden", exp.dispositionForbidden, only.disposition, !exp.dispositionForbidden.includes(only.disposition)));
    checks.push(mk("amountStatusAllowed", exp.amountStatusAllowed, only.amountStatus, exp.amountStatusAllowed.includes(only.amountStatus)));
    checks.push(mk("amountStatusForbidden", exp.amountStatusForbidden, only.amountStatus, !exp.amountStatusForbidden.includes(only.amountStatus)));
    const promoted = only.disposition === "valid" || only.amountStatus === "CONFIRMED";
    checks.push(mk("unlinkedConfirmPromoted", exp.unlinkedConfirmPromoted, promoted));
  }
  return finalize(t.id, t.group, checks, observed);
}

/* ── API-X01~04 ─────────────────────────────────────────────────────────── */
function observeApi(t) {
  const exp = t.expect;
  const inp = t.input;
  const checks = [];
  if (t.id === "API-X04") {
    const api = pub.toPublicExtracted({ recipientDetails: clone(inp.rows) });
    const web = inspector.recipientGroupsOf(api);
    const byName = Object.fromEntries(web.recipients.map((r) => [r.name, r.amount]));
    const observed = { apiRows: api.recipientDetails, web: { recipients: web.recipients.map((r) => ({ name: r.name, amount: r.amount })), total: web.total, missing: web.missing } };
    const zeroAmount = byName["정상0원투자조합"];
    const heldAmount = byName["보류투자조합"];
    const absentAmount = byName["미기재투자조합"];
    checks.push(mk("webZeroAmount", exp.webZeroAmount, zeroAmount));
    checks.push(mk("webHeldAmount", exp.webHeldAmount, heldAmount));
    checks.push(mk("webAbsentAmount", exp.webAbsentAmount, absentAmount));
    checks.push(mk("zeroPreservedAsZero", exp.zeroPreservedAsZero, zeroAmount === 0));
    checks.push(mk("nullDistinctFromZero", exp.nullDistinctFromZero, heldAmount === null && zeroAmount === 0));
    checks.push(mk("absentKeyDistinctFromNull", exp.absentKeyDistinctFromNull, absentAmount === null && !Object.prototype.hasOwnProperty.call(api.recipientDetails[2], "investmentAmount")));
    checks.push(mk("webProjection", inp.webProjection, { recipients: web.recipients.map((r) => ({ name: r.name, amount: r.amount })), total: web.total, missing: web.missing }));
    return finalize(t.id, t.group, checks, observed);
  }
  const target = {
    investorName: "가상투자조합",
    candidateAmount: 500000000,
    autoRecomputedAmount: 1000000000,
    shares: inp.shares ?? 1000000,
    issuePrice: inp.issuePrice ?? 1000,
  };
  const apiExtracted = { recipientDetails: [{ name: "가상투자조합", investmentAmount: inp.apiRecipientAmount ?? null }] };
  const web = inp.webRecipientAmount === null && inp.webTotal === null
    ? { recipients: [], total: null, missing: 1 }
    : { recipients: [{ name: "가상투자조합", amount: inp.webRecipientAmount }], total: inp.webTotal, missing: 0 };
  const j = verifier.judgeExposureChannels({ apiExtracted, apiProjected: apiExtracted, web, summary: inp.summary, outbound: inp.outbound, target });
  const gate = verifier.evaluateGate({ executionComplete: true, businessChecks: { noExposureChannel: !j.anyExposure }, mode: "gate" });
  const observed = { channels: j.channels, anyExposure: j.anyExposure, reExposedAsConfirmed: j.reExposedAsConfirmed, businessPass: gate.businessPass, gateExitCode: gate.gateExitCode, derivedAmountChecked: j.details.derivedAmountChecked };
  if (exp.apiConfirmed !== undefined) checks.push(mk("apiConfirmed", exp.apiConfirmed, j.channels.apiConfirmed));
  if (exp.webConfirmed !== undefined) checks.push(mk("webConfirmed", exp.webConfirmed, j.channels.webConfirmed));
  if (exp.webRecomputed !== undefined) checks.push(mk("webRecomputed", exp.webRecomputed, j.channels.webRecomputed));
  if (exp.summaryConfirmed !== undefined) checks.push(mk("summaryConfirmed", exp.summaryConfirmed, j.channels.summaryConfirmed));
  if (exp.outboundConfirmed !== undefined) checks.push(mk("outboundConfirmed", exp.outboundConfirmed, j.channels.outboundConfirmed));
  if (exp.anyExposure !== undefined) checks.push(mk("anyExposure", exp.anyExposure, j.anyExposure));
  if (exp.reExposedAsConfirmed !== undefined) checks.push(mk("reExposedAsConfirmed", exp.reExposedAsConfirmed, j.reExposedAsConfirmed));
  if (exp.businessPass !== undefined) checks.push(mk("businessPass", exp.businessPass, gate.businessPass));
  if (exp.gateExitCode !== undefined) checks.push(mk("gateExitCode", exp.gateExitCode, gate.gateExitCode));
  if (t.id === "API-X03") {
    const webExcludesDisputed = !(web.recipients.some((r) => r.amount === 500000000 || r.amount === 1000000000) || web.total === 500000000 || web.total === 1000000000);
    if (exp.webExcludesDisputedAmount !== undefined) checks.push(mk("webExcludesDisputedAmount", exp.webExcludesDisputedAmount, webExcludesDisputed));
    if (exp.consumedAndExcluded !== undefined) checks.push(mk("consumedAndExcluded", exp.consumedAndExcluded, j.channels.apiConfirmed && webExcludesDisputed));
  }
  return finalize(t.id, t.group, checks, observed);
}

/* ── EVT-X01~06 ─────────────────────────────────────────────────────────── */
function observeEvt(t) {
  const exp = t.expect;
  const checks = [];
  const parseOne = (html) => {
    const p = probe.parseReportDocumentHtml(html, null);
    const d = probe.internalDecisionsOf(p.structured);
    return {
      count: p.structured.recipientDetails.length,
      names: p.structured.recipientDetails.map((x) => x.name),
      amounts: p.structured.recipientDetails.map((x) => x.investmentAmount),
      fundingAmount: p.structured.fundingAmount,
      issueRound: p.structured.issueRound,
      conversionPrice: p.structured.conversionPrice,
      histCount: d?.recipientEvidence?.historicalEvidence?.rowCount ?? 0,
    };
  };
  if (t.id === "EVT-X01") {
    const outs = t.input.variants.map((v) => ({ heading: v.heading, ...parseOne(v.html) }));
    const observed = { variants: outs };
    for (const o of outs) {
      if (exp.each) {
        checks.push(mk(`count:${o.heading}`, exp.each.count, o.count));
        checks.push(mk(`names:${o.heading}`, exp.each.names, o.names));
        checks.push(mk(`amounts:${o.heading}`, exp.each.amounts, o.amounts));
        if (exp.each.fundingAmount !== undefined) checks.push(mk(`fundingAmount:${o.heading}`, exp.each.fundingAmount, o.fundingAmount));
      }
    }
    checks.push(mk("attributionInvariantAcrossWording", true, new Set(outs.map((o) => JSON.stringify({ c: o.count, n: o.names, a: o.amounts }))).size === 1));
    return finalize(t.id, t.group, checks, observed);
  }
  const o = parseOne(t.input.html);
  if (exp.currentRecipientCount !== undefined) checks.push(mk("currentRecipientCount", exp.currentRecipientCount, o.count));
  if (exp.currentRecipients) checks.push(mk("currentRecipients", exp.currentRecipients, o.names));
  if (exp.currentFundingAmount !== undefined || exp.fundingAmount !== undefined) {
    const want = exp.currentFundingAmount ?? exp.fundingAmount;
    checks.push(mk("fundingAmount", want, o.fundingAmount));
  }
  if (exp.historicalEvidenceCountAtLeast !== undefined) checks.push(mk("historicalEvidenceCountAtLeast", exp.historicalEvidenceCountAtLeast, o.histCount, o.histCount >= exp.historicalEvidenceCountAtLeast));
  if (exp.historicalEvidenceCount !== undefined) checks.push(mk("historicalEvidenceCount", exp.historicalEvidenceCount, o.histCount));
  if (exp.issueRound !== undefined) checks.push(mk("issueRound", exp.issueRound, o.issueRound));
  if (exp.issueRoundIsNot) checks.push(mk("issueRoundIsNot", exp.issueRoundIsNot, o.issueRound, !exp.issueRoundIsNot.includes(o.issueRound)));
  if (exp.conversionPrice !== undefined) checks.push(mk("conversionPrice", exp.conversionPrice, o.conversionPrice));
  return finalize(t.id, t.group, checks, o);
}

/* ── REP-01~10 ──────────────────────────────────────────────────────────── */
const TINY_DOC = "<DOCUMENT><P>요약</P></DOCUMENT>";
function authorityFromDecision(d, incoming) {
  return {
    sourceReadComplete: d.sourceReadComplete === true ? true : null,
    recipientCoverage: d.recipientCoverage ?? "UNRESOLVED",
    sameEventProven: d.sameEvent === true || d.sameDocument === true,
    sourceIdentityProven: true,
    recipientCount: typeof d.recipientCount === "number" ? d.recipientCount : (incoming.recipientDetails?.length ?? 0),
    parseFailure: typeof d.parseFailure === "string" ? d.parseFailure : null,
    unresolvedRelevantTables: d.unresolvedRelevantTables ?? 0,
  };
}
function buildStructured(incoming, d) {
  const base = probe.parseReportDocumentHtml(TINY_DOC, null).structured;
  const structured = clone(base);
  structured.recipientDetails = clone(incoming.recipientDetails ?? []);
  structured.subscribers = clone(incoming.subscribers ?? []);
  structured.fundingAmount = typeof incoming.fundingAmount === "number" ? incoming.fundingAmount : null;
  structured.receiptNo = incoming.receiptNo ?? undefined;
  // v2.2.8-RC2 관측기 배선: 스펙 입력의 명시 정정 근거(incoming.decision.correction / temporalRole)를
  // internalDecisions 에 전달한다(RC2 제품이 정정 근거를 실제로 소비한다). 스펙 입력·기대값은 원문 그대로다.
  const decisions = {
    documentId: incoming.extractedDocumentId ?? incoming.receiptNo ?? null,
    eventId: incoming.extractedEventId ?? null,
    temporalRole: d.temporalRole ?? (d.correction === true ? "AFTER" : "CURRENT"),
    correction: d.correction === true,
    sourceReadComplete: d.sourceReadComplete === true,
    parseFailure: typeof d.parseFailure === "string" ? d.parseFailure : null,
    recipientCoverage: d.recipientCoverage ?? "UNRESOLVED",
    recipientCoverageBasis: {
      recipientCount: typeof d.recipientCount === "number" ? d.recipientCount : (incoming.recipientDetails?.length ?? 0),
      headerFound: true,
      unresolvedRelevantTables: d.unresolvedRelevantTables ?? 0,
      partialListDeclared: false,
      confirmedEmptyReason: null,
      applicable: true,
    },
    recipientAllocation: {
      status: "ok",
      rowDecisions: [],
      keptIndexes: (incoming.recipientDetails ?? []).map((_, i) => i),
      rejected: false,
      duplicateGroups: [],
    },
  };
  probe.attachInternalDecisions(structured, decisions);
  return structured;
}
function applyIncoming(existingStore, incoming, d) {
  const stored = clone(service.emptyExtracted);
  Object.assign(stored, clone(existingStore));
  const structured = buildStructured(incoming, d);
  const outcome = service.applyParsedStructuredToExtracted(stored, structured, "dart_zip");
  return { stored, outcome };
}
const businessDigest = (s) => JSON.stringify({
  recipientDetails: s.recipientDetails, subscribers: s.subscribers, fundingAmount: s.fundingAmount,
  issuePrice: s.issuePrice ?? null, conversionPrice: s.conversionPrice ?? null, newShares: s.newShares ?? null,
});

function observeRep(t) {
  const exp = t.expect;
  const { existingStore, incoming } = t.input;
  const d = incoming.decision ?? {};
  const checks = [];
  const oldNames = (existingStore.recipientDetails ?? []).map((r) => r.name);
  const newNames = (incoming.recipientDetails ?? []).map((r) => r.name);

  if (Array.isArray(exp.projectionDecisionAllowed)) {
    // REP-01~04 — RC1 순수 판정 함수(decideRecipientProjection) + 저장 의미
    const auth = authorityFromDecision(d, incoming);
    const det = probe.decideRecipientProjectionDetailed(auth);
    const decision = det.decision;
    let names = [...oldNames];
    if (decision === "REPLACE_EMPTY") names = [];
    else if (decision === "REPLACE") names = [...newNames];
    const observed = { authority: auth, projectionDecision: decision, decisionReason: det.reason, finalRecipientNames: names };
    checks.push(mk("projectionDecisionAllowed", exp.projectionDecisionAllowed, decision, exp.projectionDecisionAllowed.includes(decision)));
    if (exp.replaced !== undefined) checks.push(mk("replaced", exp.replaced, decision === "REPLACE" || decision === "REPLACE_EMPTY"));
    if (exp.replacedWithEmpty !== undefined) checks.push(mk("replacedWithEmpty", exp.replacedWithEmpty, decision === "REPLACE_EMPTY"));
    if (exp.wholesaleReplace !== undefined) checks.push(mk("wholesaleReplace", exp.wholesaleReplace, decision === "REPLACE"));
    if (exp.replacedEmpty !== undefined) checks.push(mk("replacedEmpty", exp.replacedEmpty, decision === "REPLACE_EMPTY"));
    if (exp.existingRecipientsPreserved !== undefined) checks.push(mk("existingRecipientsPreserved", exp.existingRecipientsPreserved, eq(names, oldNames)));
    if (exp.finalRecipientNames) checks.push(mk("finalRecipientNames", exp.finalRecipientNames, names));
    if (exp.finalRecipientCount !== undefined) checks.push(mk("finalRecipientCount", exp.finalRecipientCount, names.length));
    if (exp.staleRecipientsPreserved !== undefined) checks.push(mk("staleRecipientsPreserved", exp.staleRecipientsPreserved, names.length > 0));
    return finalize(t.id, t.group, checks, observed);
  }

  // REP-05~10 — 제품 저장 진입점(applyParsedStructuredToExtracted) 경유
  const { stored, outcome } = applyIncoming(existingStore, incoming, d);
  const names = (stored.recipientDetails ?? []).map((r) => r.name);
  const rec = outcome.separateRecord ?? null;
  const observed = {
    outcome, storedRecipientNames: names, storedEventId: stored.extractedEventId ?? null, storedDocumentId: stored.extractedDocumentId ?? null,
    storedReceiptNo: stored.receiptNo ?? null, separateRecord: rec,
  };
  if (t.id === "REP-05") {
    const mixed = names.some((n) => oldNames.includes(n)) && names.some((n) => newNames.includes(n));
    checks.push(mk("mixedEventRows", exp.mixedEventRows, mixed ? names.filter((n) => oldNames.includes(n)).length : 0));
    checks.push(mk("existingEventRowsInIncomingEvent", exp.existingEventRowsInIncomingEvent, names.filter((n) => oldNames.includes(n))));
    if (outcome.replaced) checks.push(mk("finalRecipientNamesIfReplace", exp.finalRecipientNamesIfReplace, names));
    checks.push(mk("finalEventId", exp.finalEventId, stored.extractedEventId ?? null));
    checks.push(mk("eventIsolationRequired", exp.eventIsolationRequired, !mixed && eq(names, newNames)));
    checks.push(mk("relation", "SAME_DOCUMENT_OTHER_EVENT", outcome.relation));
  } else if (t.id === "REP-06") {
    const separate = outcome.separateRecord != null || outcome.decision === "SEPARATE_RECORD";
    const heldExplicitly = outcome.decision === "REVISION_HOLD" && outcome.relation === "SAME_EVENT_OTHER_DOCUMENT";
    const applied = outcome.decision === "REPLACE" && eq(names, exp.finalRecipientNamesIfApplied ?? []);
    checks.push(mk("createdSeparateTransaction", exp.createdSeparateTransaction, separate));
    checks.push(mk("eventIdUnchanged", exp.eventIdUnchanged, stored.extractedEventId ?? null));
    checks.push(mk("correctionAppliedOrHeldExplicitly", exp.correctionAppliedOrHeldExplicitly, applied || heldExplicitly));
    checks.push(mk("relationSurface", exp.relationSurface, { relation: outcome.relation, reason: outcome.relationReason, decision: outcome.decision },
      outcome.relation === "SAME_EVENT_OTHER_DOCUMENT" && /same-event/.test(outcome.relationReason) && (applied || heldExplicitly)));
    if (applied) checks.push(mk("finalRecipientNamesIfApplied", exp.finalRecipientNamesIfApplied, names));
  } else if (t.id === "REP-07") {
    checks.push(mk("existingRecordPreserved", exp.existingRecordPreserved, eq(names, oldNames)));
    checks.push(mk("existingRecipientsIntact", exp.existingRecipientsIntact, names));
    checks.push(mk("overwroteExisting", exp.overwroteExisting, !eq(names, oldNames) || stored.extractedDocumentId === "doc-2"));
    checks.push(mk("separateRecordOrBlocked", exp.separateRecordOrBlocked, outcome.decision === "SEPARATE_RECORD" ? rec != null : outcome.decision === "BLOCKED_RELATION"));
  } else if (t.id === "REP-08") {
    const target = rec ?? stored;
    const tkeys = Object.keys(target);
    const staleKeysAbsent = !tkeys.includes("amountCandidates") && !tkeys.includes("recipientLegacyEvidence")
      && target.recipientProjectionMarker?.mode !== "legacy-merge";
    checks.push(mk("staleInternalKeysAbsent", exp.staleInternalKeysAbsent, staleKeysAbsent));
    checks.push(mk("amountCandidatesFromOldEventResidual", exp.amountCandidatesFromOldEventResidual, Array.isArray(target.amountCandidates) ? target.amountCandidates.length : 0));
    checks.push(mk("extractedDocumentId", exp.extractedDocumentId, target.extractedDocumentId ?? null));
    const marker = target.recipientProjectionMarker;
    checks.push(mk("recipientProjectionMarkerConsistent", exp.recipientProjectionMarkerConsistent,
      marker?.mode === "separate-record" && marker?.relation === "DIFFERENT_DOCUMENT_DIFFERENT_EVENT"));
    checks.push(mk("legacyKeyResidual", exp.legacyKeyResidual, Object.prototype.hasOwnProperty.call(target, "recipientLegacyEvidence")));
  } else if (t.id === "REP-09") {
    const target = rec ?? stored;
    const oldReceipt = existingStore.receiptNo;
    const newReceipt = incoming.receiptNo;
    checks.push(mk("receiptNo", exp.receiptNo, target.receiptNo ?? null));
    checks.push(mk("receiptMismatchPromoted", exp.receiptMismatchPromoted, stored.receiptNo === oldReceipt && typeof stored.fundingAmount === "number" && stored.fundingAmount === incoming.fundingAmount && !outcome.replaced));
    checks.push(mk("oldReceiptWithNewFinancials", exp.oldReceiptWithNewFinancials, target.receiptNo === oldReceipt && target.fundingAmount === incoming.fundingAmount));
    checks.push(mk("identityPairsWithDocument", true, target.extractedDocumentId === incoming.extractedDocumentId && target.receiptNo === newReceipt));
  } else if (t.id === "REP-10") {
    const times = t.input.applyTimes ?? 2;
    let cur = clone(existingStore);
    const digests = [];
    for (let i = 0; i < times; i++) {
      const r = applyIncoming(cur, incoming, d);
      cur = r.stored;
      digests.push(businessDigest(cur));
    }
    checks.push(mk("businessFieldsIdempotent", exp.businessFieldsIdempotent, new Set(digests).size === 1));
    checks.push(mk("businessFieldDigestEqual", exp.businessFieldDigestEqual, digests.every((x) => x === digests[0])));
    checks.push(mk("apply1EqualsApply2", exp.apply1EqualsApply2, eq(clone(cur), clone(cur)) && new Set(digests).size === 1));
    observed.digests = digests.map((x) => sha(x));
    observed.finalRecipientNames = cur.recipientDetails.map((r) => r.name);
    observed.firstOutcome = outcome;
  }
  return finalize(t.id, t.group, checks, observed);
}

/* ── 실행 ───────────────────────────────────────────────────────────────── */
const all = [
  ...specSep.tests.map((t) => ({ ...t, group: t.group ?? "SEPARATION" })),
  ...specExt.tests.map((t) => ({ ...t, group: t.group ?? "EXTERNAL" })),
];
const results = [];
for (const t of all) {
  let res;
  try {
    if (t.id.startsWith("REP-")) res = observeRep(t);
    else if (t.id.startsWith("LINK-")) res = observeLink(t);
    else if (t.id.startsWith("API-X")) res = observeApi(t);
    else if (t.id.startsWith("EVT-X")) res = observeEvt(t);
    else if (t.kind === "recipientDoc") res = observeRecipientDoc(t);
    else res = observeSepJudge(t);
  } catch (e) {
    res = { id: t.id, group: t.group, status: "ERROR", error: String(e?.stack ?? e), checks: [], observed: null };
  }
  results.push(res);
}
const byGroup = {};
for (const r of results) {
  const g = byGroup[r.group] ??= { total: 0, pass: 0, fail: 0, error: 0, failedIds: [] };
  g.total += 1;
  if (r.status === "PASS") g.pass += 1;
  else if (r.status === "FAIL") { g.fail += 1; g.failedIds.push(r.id); }
  else { g.error += 1; g.failedIds.push(r.id); }
}
const out = {
  schema: "d03-v228rc1-spec-observation-v1",
  ranAt: new Date().toISOString(),
  bundles: {
    probe: fileInfo(PROBE_BUNDLE), service: fileInfo(SERVICE_BUNDLE), publicProjection: fileInfo(PUBLIC_BUNDLE),
    inspector: fileInfo(INSPECTOR_BUNDLE), verifier: fileInfo(VERIFIER),
  },
  specs: { externalReference: fileInfo(SPEC_EXT), separation: fileInfo(SPEC_SEP) },
  total: results.length,
  pass: results.filter((r) => r.status === "PASS").length,
  fail: results.filter((r) => r.status !== "PASS").length,
  byGroup,
  results,
};
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(out, null, 1) + "\n");
console.log(JSON.stringify({ out: OUT, total: out.total, pass: out.pass, fail: out.fail, byGroup, failed: results.filter((r) => r.status !== "PASS").map((r) => ({ id: r.id, failedChecks: (r.checks ?? []).filter((c) => !c.pass).map((c) => c.key), error: r.error?.slice(0, 200) })) }, null, 1));
if (out.fail > 0) process.exit(1);
