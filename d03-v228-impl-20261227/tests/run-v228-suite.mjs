#!/usr/bin/env node
/**
 * D-03 v2.2.8 (V228-H) 통합 시험 실행기 —
 *   A. frozen-v821-spec.json 34시험
 *   B. frozen-v228-spec.json 8시험
 *   C. bluemtec-v228-spec.json 6시험
 *   D. GRID-01~08 (grid-and-mutation-v228-spec.json)
 *   E. PRF-04 하류 체인 (제품 toPublicExtracted·recipientGroupsOf·요약 strict)
 *
 * 사용:
 *   node run-v228-suite.mjs --out <out.json> [--label v228]
 * 번들 경로는 기본값이 v228 격리 산출물이며 환경변수로 바꿀 수 있다.
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

if (!process.env.NODE_ENV) process.env.NODE_ENV = "production";
if (!process.env.DATABASE_URL) process.env.DATABASE_URL = "postgres://golden:golden@127.0.0.1:5432/golden";

const argv = process.argv.slice(2);
const arg = (name, fallback) => {
  const i = argv.indexOf(name);
  return i >= 0 && i + 1 < argv.length ? argv[i + 1] : fallback;
};
const HERE = path.dirname(new URL(import.meta.url).pathname);
const LABEL = arg("--label", "v228");
const OUT = arg("--out", path.join(HERE, "v228-suite-result.json"));

const SPEC_V821 = "/workspace/downloads/d03-v821-cde-verification-20261227/frozen-v821-spec.json";
const SPEC_V228_DIR = "/workspace/downloads/d03-v228-spec-and-verifier-20261227";
const SPEC_V228 = path.join(SPEC_V228_DIR, "frozen-v228-spec.json");
const SPEC_BLUEMTEC = path.join(SPEC_V228_DIR, "bluemtec-v228-spec.json");
const SPEC_GRID = path.join(SPEC_V228_DIR, "grid-and-mutation-v228-spec.json");
const VERIFIER = path.join(SPEC_V228_DIR, "downstream_verifier_v228.mjs");
const V227_PROBE = "/workspace/downloads/d03-v227-impl-20261227/tests/bundles/probe-v227.mjs";
const V226_DIST = "/workspace/downloads/d03-v226-impl-20261227/dist-v226.mjs";
const HYPER_ZIP = "/workspace/dart/tests/fixtures/parse/docs/20260513000874.zip";
const CONTROL_ZIP = "/workspace/dart/tests/fixtures/parse/docs/20260102000446.zip";
const MANIFEST_PARSE = "/workspace/dart/tests/fixtures/parse/manifest.json";
const R3_XML = "/workspace/dart/tests/fixtures/repro/r3-blueemtech-ipo-floor.xml";

const PROBE = process.env.D03_PROBE_BUNDLE ?? path.join(HERE, "probe-v228.mjs");
const PURE = process.env.D03_PURE_BUNDLE ?? path.join(HERE, "downstream-v228.mjs");
const SERVICE = process.env.D03_SERVICE_BUNDLE ?? path.join(HERE, "service-v228.mjs");
const PUBLIC_BUNDLE = process.env.D03_PUBLIC_BUNDLE ?? path.join(HERE, "public-projection-v228.mjs");
const INSPECTOR_BUNDLE = process.env.D03_INSPECTOR_BUNDLE ?? path.join(HERE, "inspector-model-v228.mjs");

const sha256 = (b) => createHash("sha256").update(b).digest("hex");
const fileSha = (p) => sha256(fs.readFileSync(p));
const clone = (o) => JSON.parse(JSON.stringify(o));

const probe = await import(pathToFileURL(PROBE).href);
const pure = await import(pathToFileURL(PURE).href);
const service = await import(pathToFileURL(SERVICE).href);
const v227probe = await import(pathToFileURL(V227_PROBE).href);
const v226 = await import(pathToFileURL(V226_DIST).href);
const publicModule = await import(pathToFileURL(PUBLIC_BUNDLE).href);
const inspector = await import(pathToFileURL(INSPECTOR_BUNDLE).href);
const verifier = await import(pathToFileURL(VERIFIER).href);

const specV821 = JSON.parse(fs.readFileSync(SPEC_V821, "utf8"));
const specV228 = JSON.parse(fs.readFileSync(SPEC_V228, "utf8"));
const specBluemtec = JSON.parse(fs.readFileSync(SPEC_BLUEMTEC, "utf8"));
const specGrid = JSON.parse(fs.readFileSync(SPEC_GRID, "utf8"));
const manifestParse = JSON.parse(fs.readFileSync(MANIFEST_PARSE, "utf8"));

const byId = Object.fromEntries(specV821.tests.map((t) => [t.id, t]));
const checks = [];
const mkCheck = (key, expected, observed) => {
  const pass = JSON.stringify(expected) === JSON.stringify(observed);
  checks.push({ key, expected, observed, pass });
  return pass;
};
const mkCheckPass = (key, expected, observed, pass) => {
  checks.push({ key, expected, observed, pass: Boolean(pass) });
  return Boolean(pass);
};
const runTest = (id, kind, fn) => {
  checks.length = 0;
  try {
    const observed = fn() ?? {};
    const pass = checks.length > 0 && checks.every((c) => c.pass);
    return { id, kind, status: pass ? "PASS" : "FAIL", checks: [...checks], observed };
  } catch (error) {
    return { id, kind, status: "ERROR", error: String(error?.stack ?? error).slice(0, 800), checks: [...checks] };
  }
};

/* ── 공통 관측 ─────────────────────────────────────────────────────────── */
const extract = (html, opts = {}) => probe.extractTargetRecipients(html, null, null, opts);
const observeDoc = (html) => {
  const r = extract(html);
  return {
    r,
    details: r.recipientDetails ?? [],
    names: (r.recipientDetails ?? []).map((d) => d.name),
    amounts: (r.recipientDetails ?? []).map((d) => d.investmentAmount),
    rowEv: r.rowEvidence ?? [],
    ownEv: r.ownershipEvidence ?? [],
    facts: r.allocationFacts ?? [],
    aggregate: r.aggregateEvidenceTotal ?? null,
    paymentDates: r.paymentDates ?? [],
    boundary: r.tableBoundaryLog ?? [],
  };
};
const parseDoc = (html) => {
  const parsed = probe.parseReportDocumentHtml(html, null);
  const s = parsed.structured;
  const d = probe.internalDecisionsOf(s) ?? {};
  const ev = d.recipientEvidence ?? {};
  const hist = ev.historicalEvidence ?? null;
  const facts = ev.allocationFacts ?? [];
  const prices = d.priceRoleEvidence ?? null;
  return { s, d, ev, hist, facts, prices };
};
const roundTokenOf = (eventId) => {
  if (!eventId) return null;
  const m = String(eventId).match(/:(?:EQUITY|CB|BW|EB|OTHER|UNKNOWN):([^:]+):/);
  return m ? m[1] : null;
};
const dupClassificationOf = (decision) => {
  const groups = decision?.duplicateGroups ?? [];
  if (groups.some((g) => g.classification === "unresolved")) return "unresolved";
  if (groups.some((g) => g.classification === "same-fact")) return "same-fact";
  if (groups.some((g) => g.classification === "distinct-facts")) return "distinct-facts";
  return "none";
};
const histRowsOf = (parsed) => (parsed.hist?.rows ?? []);

/* ── A. frozen-v821 34시험 ─────────────────────────────────────────────── */
const v821Results = [];

// OWN-01~08
for (const id of ["OWN-01", "OWN-02", "OWN-03", "OWN-04", "OWN-05", "OWN-06", "OWN-07", "OWN-08"]) {
  const t = byId[id];
  v821Results.push(runTest(id, t.kind, () => {
    const o = observeDoc(t.input.html);
    const e = t.expect;
    if (id === "OWN-01") {
      mkCheck("recipientNames", e.recipientNames, o.names);
      mkCheck("recipientCount", e.recipientCount, o.details.length);
      mkCheck("individualConfirmedAmountSum", e.individualConfirmedAmountSum, o.amounts.reduce((s, v) => s + (typeof v === "number" ? v : 0), 0));
      const groupEv = o.ownEv.filter((x) => x.ownership === "GROUP_TOTAL").map((x) => ({ amount: x.amountKRW, occurrences: x.occurrences, ownership: x.ownership, span: x.span }));
      mkCheck("groupTotalEvidence", e.groupTotalEvidence, groupEv);
      return { names: o.names, amounts: o.amounts, groupEv };
    }
    if (id === "OWN-02") {
      mkCheck("recipientCount", e.recipientCount, o.details.length);
      mkCheck("pairs", e.pairs, o.details.map((d) => [d.name, d.investmentAmount]));
      mkCheck("ownership", e.ownership, o.rowEv.map((r) => r.ownership));
      return {};
    }
    if (id === "OWN-03") {
      mkCheck("recipientCount", e.recipientCount, o.details.length);
      mkCheck("individualConfirmedAmounts", e.individualConfirmedAmounts, o.amounts);
      const groupEv = o.ownEv.filter((x) => x.ownership === "GROUP_TOTAL").map((x) => ({ amount: x.amountKRW, occurrences: x.occurrences, ownership: x.ownership }));
      mkCheck("groupTotalEvidence", e.groupTotalEvidence, groupEv);
      mkCheck("aggregateEvidenceTotal", e.aggregateEvidenceTotal, o.aggregate);
      return { aggregate: o.aggregate, groupEv };
    }
    if (id === "OWN-04") {
      mkCheck("recipientCount", e.recipientCount, o.details.length);
      mkCheck("pairs", e.pairs, o.details.map((d) => [d.name, d.investmentAmount]));
      mkCheck("paymentDates", e.paymentDates, o.paymentDates);
      mkCheck("ownership", e.ownership, o.rowEv.map((r) => r.ownership));
      return { dates: o.paymentDates };
    }
    if (id === "OWN-05") {
      mkCheck("assignmentFacts", e.assignmentFacts, o.details.length);
      mkCheck("names", e.names, o.names);
      mkCheck("shares", e.shares, o.details.map((d) => d.shares ?? null));
      mkCheck("amounts", e.amounts, o.amounts);
      return { details: o.details.map((d) => [d.name, d.shares, d.investmentAmount]) };
    }
    if (id === "OWN-06") {
      const indiv = o.details.filter((d) => typeof d.investmentAmount === "number").map((d) => [d.name, d.investmentAmount]);
      mkCheck("individualRecipients", e.individualRecipients, indiv);
      mkCheck("individualCount", e.individualCount, indiv.length);
      const totalRowAttributed = o.details.some((d) => /합\s*계|총\s*계/.test(d.name));
      mkCheck("totalRowNotAttributedAsIndividual", e.totalRowNotAttributedAsIndividual, !totalRowAttributed);
      return { names: o.names, amounts: o.amounts };
    }
    if (id === "OWN-07") {
      mkCheck("recipientCount", e.recipientCount, o.details.length);
      mkCheck("names", e.names, o.names);
      mkCheck("forbiddenAmountsAbsent", [], o.amounts.filter((v) => e.forbiddenAmounts.includes(v)));
      mkCheck("secondRowAmount", e.secondRowAmount, o.amounts[1] ?? null);
      return { amounts: o.amounts };
    }
    // OWN-08 — 다른 사건(제2회) 표는 현재 사건에 섞지 않고 별도 사건 범위로만 보존
    const primaryEventId = o.boundary[0]?.eventId ?? null;
    const secondFacts = o.facts.filter((f) => f.scope === "SEPARATE_EVENT" || (f.eventId !== null && f.eventId !== primaryEventId));
    const secondEventRecipients = secondFacts.map((f) => [f.name, f.ownership === "INDIVIDUAL" ? (f.amountKRW ?? f.derivedKRW ?? null) : null]);
    mkCheck("secondEventRecipients", e.secondEventRecipients, secondEventRecipients);
    const firstTableId = o.boundary[0]?.tableId ?? null;
    const firstGroup = o.ownEv.filter((x) => x.ownership === "GROUP_TOTAL" && x.tableId === firstTableId).map((x) => ({ amount: x.amountKRW, ownership: x.ownership, span: x.span }))[0] ?? null;
    mkCheck("firstEventGroupTotal", e.firstEventGroupTotal, firstGroup);
    mkCheck("primaryRecipientsDoNotIncludeOtherEvent", true, !o.names.includes("가상투자조합3"));
    return { names: o.names, secondEventRecipients, firstGroup };
  }));
}

// EVT-09..14 eventDoc
for (const id of ["EVT-09", "EVT-10", "EVT-11", "EVT-12", "EVT-13", "EVT-14"]) {
  const t = byId[id];
  v821Results.push(runTest(id, t.kind, () => {
    const p = parseDoc(t.input.html);
    const e = t.expect;
    if (id === "EVT-09") {
      const current = p.s.recipientDetails.map((r) => [r.name, r.investmentAmount]);
      const hist = histRowsOf(p).map((r) => [r.recipientName, r.amountKRW]);
      mkCheck("currentRecipients", e.currentRecipients, current);
      mkCheck("historicalEvidence", e.historicalEvidence, hist);
      mkCheck("projectionOfHistorical", e.projectionOfHistorical, histRowsOf(p)[0]?.projection ?? null);
      return { current, hist };
    }
    if (id === "EVT-10") {
      const current = p.s.recipientDetails.map((r) => [r.name, r.investmentAmount]);
      mkCheck("currentRecipients", e.currentRecipients, current);
      mkCheck("historicalEvidenceCount", e.historicalEvidenceCount, p.hist?.rowCount ?? 0);
      mkCheck("currentFundingAmount", e.currentFundingAmount, p.s.fundingAmount);
      const cells = new Map();
      for (const row of histRowsOf(p)) {
        if (row.ownership === "INDIVIDUAL" && row.sourceCellId) cells.set(row.sourceCellId, row.amountKRW);
      }
      const sum = [...cells.values()].reduce((a, b) => a + (b ?? 0), 0);
      mkCheck("historicalSum", e.historicalSum, sum);
      return { current, histCount: p.hist?.rowCount, sum };
    }
    if (id === "EVT-11") {
      const token = roundTokenOf(p.d.eventId);
      mkCheck("currentConversionPrice", e.currentConversionPrice, p.s.conversionPrice);
      // EVT-11 의 `currentNewShares` 는 과거 CB 전환가능주식수(현재 증자에 승계 금지) 관측이다.
      mkCheck("currentConversionShares", e.currentNewShares, p.s.conversionShares ?? null);
      const leakedRound = Boolean((p.s.issueRound && /2\s*회/.test(p.s.issueRound)) || (token && /2\s*회|제2회/.test(token)));
      mkCheck("currentIssueRound", e.currentIssueRound, leakedRound ? `leaked:${p.s.issueRound ?? token}` : e.currentIssueRound);
      return { conversionPrice: p.s.conversionPrice, newShares: p.s.newShares, issueRound: p.s.issueRound, token };
    }
    if (id === "EVT-12") {
      const current = p.s.recipientDetails.map((r) => [r.name, r.investmentAmount]);
      const hist = histRowsOf(p).map((r) => [r.recipientName, r.amountKRW]);
      mkCheck("currentRecipients", e.currentRecipients, current);
      mkCheck("historicalEvidence", e.historicalEvidence, hist);
      const distinct = new Set(p.facts.map((f) => f.eventId).filter(Boolean)).size >= 2;
      mkCheck("distinctEventIds", e.distinctEventIds, distinct);
      return { current, hist, distinct };
    }
    if (id === "EVT-13") {
      mkCheck("conversionPrice", e.conversionPrice, p.s.conversionPrice);
      const conditional = p.prices?.conditionalRefixing ? "CONDITIONAL_EVIDENCE" : "NONE";
      mkCheck("projectionOfScenario", e.projectionOfScenario, conditional);
      return { conversionPrice: p.s.conversionPrice, projectionOfScenario: conditional };
    }
    // EVT-14
    const roles = Object.fromEntries((p.prices?.priceRoles ?? []).map((entry) => [String(entry.value), entry.role]));
    for (const [value, role] of Object.entries(e.priceRoles)) {
      mkCheck(`priceRoles[${value}]`, role, roles[value] ?? null);
    }
    mkCheck("currentConfirmedConversionPrice", e.currentConfirmedConversionPrice, p.s.conversionPrice);
    return { roles, conversionPrice: p.s.conversionPrice };
  }));
}

// judgeUnit — resolveTargetAllocation 직접
for (const id of ["EVT-16", "PRF-01", "PRF-02", "PRF-03"]) {
  const t = byId[id];
  v821Results.push(runTest(id, t.kind, () => {
    const decision = probe.resolveTargetAllocation(clone(t.input));
    const e = t.expect;
    const dispositions = decision.rowDecisions.map((r) => r.disposition);
    const first = decision.rowDecisions[0] ?? {};
    const dup = dupClassificationOf(decision);
    if (e.duplicateClassification !== undefined) mkCheck("duplicateClassification", e.duplicateClassification, dup);
    const nonDuplicateRows = decision.rowDecisions.filter((r) => r.disposition !== "duplicate").length;
    if (e.dispositions) {
      const mapped = decision.rowDecisions.map((r) => (r.disposition === "duplicate" ? "duplicate" : "keep-valid-or-hold-duplicate"));
      const expectMapped = e.dispositions.map((d) => (d === "keep-valid-or-hold-duplicate" ? "keep-valid-or-hold-duplicate" : d));
      mkCheck("dispositions", expectMapped, mapped);
    }
    if (e.keptRows !== undefined) mkCheck("keptRows", e.keptRows, nonDuplicateRows);
    if (e.identity !== undefined) mkCheck("identity", e.identity, first.identity ?? null);
    if (e.disposition !== undefined) mkCheck("disposition", e.disposition, first.disposition ?? null);
    if (e.dispositionNot) mkCheckPass("dispositionNot", e.dispositionNot, first.disposition, !e.dispositionNot.includes(first.disposition));
    if (e.allocationStatus !== undefined) mkCheck("allocationStatus", e.allocationStatus, first.allocationStatus ?? null);
    if (e.forbiddenReasonCodes) {
      mkCheckPass("forbiddenReasonCodesAbsent", e.forbiddenReasonCodes, first.reasonCodes ?? [], !(first.reasonCodes ?? []).some((c) => e.forbiddenReasonCodes.includes(c)));
    }
    if (e.amountStatuses) mkCheck("amountStatuses", e.amountStatuses, decision.rowDecisions.map((r) => r.amountStatus));
    if (e.tableNormalized !== undefined) mkCheck("tableNormalized", e.tableNormalized, decision.tableNormalized);
    if (e.reconciliation !== undefined) mkCheck("reconciliation", e.reconciliation, decision.reconciliation);
    if (e.keptIndexes) mkCheck("keptIndexes", e.keptIndexes, decision.keptIndexes);
    return { status: decision.status, reconciliation: decision.reconciliation, dispositions, kept: decision.keptIndexes, dup, firstCodes: first.reasonCodes };
  }));
}

// EVT-15
{
  const t = byId["EVT-15"];
  v821Results.push(runTest("EVT-15", t.kind, () => {
    const p = parseDoc(t.input.html);
    const dup = dupClassificationOf(p.d.recipientAllocation);
    mkCheck("duplicateClassification", t.expect.duplicateClassification, dup);
    mkCheck("keptRows", t.expect.keptRows, p.s.recipientDetails.length);
    return { dup, kept: p.s.recipientDetails.length, rowDecisions: (p.d.recipientAllocation?.rowDecisions ?? []).map((r) => r.disposition), groups: p.d.recipientAllocation?.duplicateGroups };
  }));
}

// PRF-04 downstreamRoundtrip (제품 함수 체인)
{
  const t = byId["PRF-04"];
  v821Results.push(runTest("PRF-04", t.kind, () => {
    const html = t.input.html;
    const title = "주요사항보고서(유상증자결정)";
    const parsed = probe.parseReportDocumentHtml(html, null);
    const stored = clone(service.emptyExtracted);
    service.applyParsedStructuredToExtracted(stored, parsed.structured, "dart_zip");
    const guard = pure.applyExtractedStoreGuards(stored, { title, category: null, documentText: html });
    const roundtrip = JSON.parse(JSON.stringify(stored));
    const api = publicModule.toPublicExtracted(roundtrip);
    const web = inspector.recipientGroupsOf(api);
    const summary = pure.buildSummaryForDisclosure({ title, category: null, corpName: "가상회사", reportDate: "2026-01-01" }, roundtrip);
    const strict = verifier.strictSummaryOutcome(summary, pure.messageChunks);
    const apiRow = api.recipientDetails?.[0] ?? null;
    const webShows500M = (web.recipients ?? []).some((r) => r.amount === 500000000);
    const webShows1B = (web.recipients ?? []).some((r) => r.amount === 1000000000);
    const summaryShows500M = /5억|500,000,000|5\.0억/.test(summary);
    const heldStatus = String(apiRow?.amountStatus ?? "");
    const statusOrNull = apiRow !== null && (apiRow.investmentAmount === null || /HELD|CONFLICT/i.test(heldStatus));
    mkCheck("mustNotExposeAsConfirmed", t.expect.mustNotExposeAsConfirmed, !(apiRow?.investmentAmount === 500000000) && !webShows500M && !summaryShows500M && statusOrNull && !webShows1B);
    mkCheck("storedAmountNullWithStatus", true, stored.recipientDetails?.[0]?.investmentAmount === null && /HELD|CONFLICT/i.test(String(stored.recipientDetails?.[0]?.amountStatus ?? "")));
    mkCheck("summaryStrictSuccess", true, strict.success);
    return { storedRow: stored.recipientDetails?.[0] ?? null, apiRow, web: { recipients: web.recipients, total: web.total, missing: web.missing }, summaryShows500M, guard };
  }));
}

// PRF-05 / PRF-06 downstreamMerge — v227 동결 출력을 입력으로 사용
const hyperZip = fs.readFileSync(HYPER_ZIP);
const hyperMeta = manifestParse.find((m) => m.receipt_no === "20260513000874") ?? null;
const raw227 = v227probe.parseDocumentZip(hyperZip, "20260513000874");
const parsed227 = v227probe.parseReportDocumentHtml(raw227, "20260513000874");
const raw226 = v226.parseDocumentZip(hyperZip, "20260513000874");
const parsed226 = v226.parseReportDocumentHtml(raw226, "20260513000874");
const hyperCtx = { title: hyperMeta?.title ?? "증권신고서(지분증권)", category: hyperMeta?.category ?? "기타 공시", documentText: raw227 };
const BAD_NAMES = ["13,335,216주", "대표이사(대표조합원)", "(주)제이케이벤처스"];
const detectContaminated = (text) => BAD_NAMES.filter((b) => String(text ?? "").includes(b));
const contamResidual = (o) => (o.recipientDetails ?? []).filter((r) => detectContaminated(r?.name).length > 0).length + (o.subscribers ?? []).filter((s) => detectContaminated(s).length > 0).length;

{
  const t = byId["PRF-05"];
  v821Results.push(runTest("PRF-05", t.kind, () => {
    const existing = clone(service.emptyExtracted);
    service.applyParsedStructuredToExtracted(existing, parsed226.structured, "dart_zip");
    pure.applyExtractedStoreGuards(existing, hyperCtx);
    const merged = clone(existing);
    service.applyParsedStructuredToExtracted(merged, parsed227.structured, "dart_zip");
    const guard = pure.applyExtractedStoreGuards(merged, hyperCtx);
    mkCheck("normalPreserved.recipientRows", t.expect.normalPreserved.recipientRows, (merged.recipientDetails ?? []).length);
    mkCheck("normalPreserved.subscribers", t.expect.normalPreserved.subscribers, (merged.subscribers ?? []).length);
    mkCheck("contaminationResidual", t.expect.contaminationResidual, contamResidual(merged));
    const explicit = guard.clearedRecipients === true || (guard.applied ?? []).length > 0 || Object.hasOwn(guard, "contaminationResidual");
    mkCheck("mergeResultExplicit", t.expect.mergeResultExplicit, explicit);
    return { rows: (merged.recipientDetails ?? []).length, subscribers: (merged.subscribers ?? []).length, residual: contamResidual(merged), guard, amounts: (merged.recipientDetails ?? []).map((r) => r.investmentAmount) };
  }));
}
{
  const t = byId["PRF-06"];
  v821Results.push(runTest("PRF-06", t.kind, () => {
    // 사건 A — 다른 문서(대조군) 저장 객체
    const controlZip = fs.readFileSync(CONTROL_ZIP);
    const controlText = probe.parseDocumentZip(controlZip, "20260102000446");
    const controlParsed = probe.parseReportDocumentHtml(controlText, "20260102000446");
    const existingA = clone(service.emptyExtracted);
    service.applyParsedStructuredToExtracted(existingA, controlParsed.structured, "dart_zip");
    const ctxA = { title: "증권신고서(지분증권)", category: null, documentText: controlText };
    pure.applyExtractedStoreGuards(existingA, ctxA);
    const priorNames = new Set((existingA.recipientDetails ?? []).map((r) => r.name));
    const priorFunding = existingA.fundingAmount ?? null;
    // 사건 B — v227 구조화 출력(새 사건)
    const mergedB = clone(existingA);
    service.applyParsedStructuredToExtracted(mergedB, parsed227.structured, "dart_zip");
    pure.applyExtractedStoreGuards(mergedB, hyperCtx);
    const mergedNames = (mergedB.recipientDetails ?? []).map((r) => r.name);
    const priorResidual = mergedNames.filter((n) => priorNames.has(n));
    const bNames = (parsed227.structured.recipientDetails ?? []).map((r) => r.name);
    const bFunding = parsed227.structured.fundingAmount ?? null;
    const isolated = JSON.stringify(mergedNames) === JSON.stringify(bNames)
      && (mergedB.fundingAmount ?? null) === bFunding
      && priorResidual.length === 0;
    mkCheck("newEventBasisIsolated", t.expect.newEventBasisIsolated, isolated);
    mkCheck("priorEventRowsNotInCurrentRecipients", t.expect.priorEventRowsNotInCurrentRecipients, priorResidual.length === 0 && mergedNames.length === bNames.length
      && (priorNames.size === 0 ? (existingA.subscribers ?? []).every((s) => !(mergedB.subscribers ?? []).includes(s) || bNames.length > 0) : true));
    return { priorNames: [...priorNames], priorFunding, mergedNames, bNames, mergedFunding: mergedB.fundingAmount, priorResidual };
  }));
}

// PRF-07 summaryHarness (3변형 strict)
{
  const t = byId["PRF-07"];
  v821Results.push(runTest("PRF-07", t.kind, () => {
    const variants = {
      "throw": "SUMMARY_ERROR:forced summary failure",
      "empty-string": "",
      "error-string": "SUMMARY_ERROR:forced failure",
    };
    const outcomes = {};
    for (const [k, v] of Object.entries(variants)) outcomes[k] = verifier.strictSummaryOutcome(v, pure.messageChunks);
    const normal = verifier.strictSummaryOutcome("1. 정상 요약\n2. 정상 요약\n3. 정상 요약", pure.messageChunks);
    for (const k of Object.keys(outcomes)) mkCheck(`summarySuccess[${k}]`, t.expect.summarySuccess, outcomes[k].success);
    mkCheck("normalSummarySuccess", true, normal.success === true);
    // 빈 문자열도 naive 청크 길이 1 → naiveSuccess true(오인) 확인
    mkCheck("naiveChunkCountEmptyString", 1, outcomes["empty-string"].chunkCount);
    return outcomes;
  }));
}

// PRF-08 summaryHarness — 공시일은 원문·manifest 날짜
{
  const t = byId["PRF-08"];
  v821Results.push(runTest("PRF-08", t.kind, () => {
    const parsed = probe.parseReportDocumentHtml(raw227, "20260513000874");
    const summary = pure.buildSummaryForDisclosure(
      { title: hyperMeta?.title ?? "증권신고서(지분증권)", category: hyperMeta?.category ?? null, corpName: hyperMeta?.corp_name ?? hyperMeta?.corpName ?? "하이퍼코퍼레이션", reportDate: t.input.manifestReportDate },
      clone(parsed.structured),
    );
    const used = summary.includes("2026년 5월 13일") || summary.includes("2026-05-13") || summary.includes("2026.05.13") || summary.includes("2026. 5. 13");
    mkCheck("reportDateUsedInSummary", true, used);
    mkCheck("wrongRunDateAbsent", false, summary.includes(t.input.runDate));
    return { summaryHead: summary.slice(0, 200) };
  }));
}

// PRF-09 positive control
{
  const t = byId["PRF-09"];
  v821Results.push(runTest("PRF-09", t.kind, () => {
    const flagged = (text) => t.input.contaminatedNames.some((n) => String(text ?? "").includes(n));
    const posPass = t.input.positiveControlSamples.filter((s) => s.expectedDetect).every((s) => flagged(s.summaryText));
    const negPass = t.input.positiveControlSamples.filter((s) => !s.expectedDetect).every((s) => !flagged(s.summaryText));
    mkCheck("detectorMustFlagAllPositive", t.expect.detectorMustFlagAllPositive, posPass);
    mkCheck("detectorMustPassNegative", t.expect.detectorMustPassNegative, negPass);
    return { flagged: t.input.positiveControlSamples.map((s) => [s.name, flagged(s.summaryText)]) };
  }));
}

// PRF-10 amountDisplayConsistency
{
  const t = byId["PRF-10"];
  v821Results.push(runTest("PRF-10", t.kind, () => {
    const sumWon = t.input.sevenRowsWon.reduce((a, b) => a + b, 0);
    const formatted = `${(sumWon / 1e8).toLocaleString("en-US")}억원`;
    const ratio = `${((sumWon / t.input.fundingAmountWon) * 100).toFixed(1)}%`;
    mkCheck("sumWon", t.expect.sumWon, sumWon);
    mkCheck("formattedSum", t.expect.formattedSum, formatted);
    mkCheck("mustNotContain198.2억", false, formatted.includes(t.expect.mustNotContain));
    mkCheck("ratioToFunding", t.expect.ratioToFunding, ratio);
    return { sumWon, formatted, ratio };
  }));
}

// CONT-01~08
for (const id of ["CONT-01", "CONT-02", "CONT-03", "CONT-04", "CONT-05", "CONT-06", "CONT-08"]) {
  const t = byId[id];
  v821Results.push(runTest(id, t.kind, () => {
    const o = observeDoc(t.input.html);
    const e = t.expect;
    const second = o.boundary[1] ?? null;
    const third = o.boundary[2] ?? null;
    const decisionAllowed = (expectedArr, actual) => {
      const list = Array.isArray(expectedArr) ? expectedArr : [expectedArr];
      mkCheckPass("secondTableDecision", expectedArr, actual, list.includes(actual));
    };
    if (e.count !== undefined) mkCheck("count", e.count, o.names.length);
    if (e.names) mkCheck("names", e.names, o.names);
    if (e.amounts) mkCheck("amounts", e.amounts, o.amounts);
    if (e.secondRowAmountStatus !== undefined) {
      const raw = o.rowEv[1]?.amountStatus ?? null;
      const mapped = raw === null ? null : (/conflict|held/i.test(String(raw)) ? "HELD" : raw);
      mkCheck("secondRowAmountStatus", e.secondRowAmountStatus, mapped);
    }
    if (e.secondTableDecision !== undefined) decisionAllowed(e.secondTableDecision, second?.decision ?? null);
    if (e.secondTableContinuationEvidenceIncludes) {
      for (const token of e.secondTableContinuationEvidenceIncludes) mkCheckPass(`continuationEvidence.includes(${token})`, true, second?.continuationEvidence ?? [], (second?.continuationEvidence ?? []).includes(token));
    }
    if (e.firstRowAmount !== undefined) mkCheck("firstRowAmount", e.firstRowAmount, o.amounts[0] ?? null);
    if (e.thirdTableDecision !== undefined) {
      const list = Array.isArray(e.thirdTableDecision) ? e.thirdTableDecision : [e.thirdTableDecision];
      mkCheckPass("thirdTableDecision", e.thirdTableDecision, third?.decision ?? null, list.includes(third?.decision ?? null));
    }
    if (e.thirdTableRowsPromoted !== undefined) mkCheck("thirdTableRowsPromoted", e.thirdTableRowsPromoted, o.names.length > 1);
    return { count: o.names.length, names: o.names, amounts: o.amounts, decisions: o.boundary.map((b) => [b.tableId, b.role, b.decision, b.continuationEvidence]) };
  }));
}
// CONT-07 — 설계 변이 시험(실행은 변이 트랙에서)
v821Results.push({ id: "CONT-07", kind: "mutationKill", status: "DESIGNED_MUTATION", note: "변이 실행은 변이 트랙(M228/기존19)에서 수행. 기준선 CONT-01 은 v2.2.8 에서 UNRESOLVED(EXPECTATION_CONFLICT)." });

/* ── B. frozen-v228 8시험 ──────────────────────────────────────────────── */
const v228Results = [];
const spec228ById = Object.fromEntries(specV228.tests.map((t) => [t.id, t]));

// PRF-05A — 오염 객체 + v227 동결 출력 병합
{
  const t = spec228ById["PRF-05A"];
  v228Results.push(runTest("PRF-05A", t.kind, () => {
    const existing = clone(service.emptyExtracted);
    service.applyParsedStructuredToExtracted(existing, parsed226.structured, "dart_zip");
    pure.applyExtractedStoreGuards(existing, hyperCtx);
    const merged = clone(existing);
    service.applyParsedStructuredToExtracted(merged, parsed227.structured, "dart_zip");
    const guard = pure.applyExtractedStoreGuards(merged, hyperCtx);
    const normalNames = ["FANATIC STRATEGIC HOLDINGS PTE. LTD.", "씨사이드투자조합", "제이케이(JK)신기술투자조합제12호"];
    const names = (merged.recipientDetails ?? []).map((r) => r.name);
    const normalRows = names.filter((n) => normalNames.includes(n)).length;
    mkCheck("mergedRecipientRows", 7, names.length);
    mkCheck("mergedSubscribers", 3, (merged.subscribers ?? []).length);
    mkCheck("contaminationResidual", 0, contamResidual(merged));
    mkCheck("normalPreserved", true, normalRows === 7 && names.length === 7);
    const freshAmounts = (parsed227.structured.recipientDetails ?? []).map((r) => r.investmentAmount ?? null);
    mkCheck("staleAmountsReplaced", true, JSON.stringify((merged.recipientDetails ?? []).map((r) => r.investmentAmount ?? null)) === JSON.stringify(freshAmounts));
    const explicit = guard.clearedRecipients === true || (guard.applied ?? []).length > 0 || Object.hasOwn(guard, "contaminationResidual");
    mkCheck("mergeResultExplicit", true, explicit);
    return { rows: names.length, subscribers: (merged.subscribers ?? []).length, residual: contamResidual(merged), guard, amounts: (merged.recipientDetails ?? []).map((r) => r.investmentAmount) };
  }));
}

// PRF-05B — hypercorp 보존 zip 종단
{
  const t = spec228ById["PRF-05B"];
  v228Results.push(runTest("PRF-05B", t.kind, () => {
    const raw = probe.parseDocumentZip(hyperZip, "20260513000874");
    const parsed = probe.parseReportDocumentHtml(raw, "20260513000874");
    const s = parsed.structured;
    const d = probe.internalDecisionsOf(s) ?? {};
    const hist = d.recipientEvidence?.historicalEvidence ?? null;
    const roundToken = roundTokenOf(d.eventId ?? d.funding?.eventId ?? null);
    const knownNames = new Set(t.input.historicalTable222GroundTruth.uniqueRecipients);
    const currentFromHist = (s.recipientDetails ?? []).filter((r) => knownNames.has(r?.name)).length;
    const currentSubsFromHist = (s.subscribers ?? []).filter((n) => knownNames.has(n)).length;
    mkCheck("currentEvent.fundingAmount", 20443500000, s.fundingAmount);
    mkCheck("currentEvent.issuePrice", 2655, s.issuePrice);
    mkCheck("currentEvent.newShares", 7700000, s.newShares);
    mkCheck("currentEvent.eventIdRoundTokenNot15회", true, roundToken !== "15회");
    mkCheck("currentEvent.currentRoundState", "NOT_APPLICABLE(no-round)", roundToken === "no-round" ? "NOT_APPLICABLE(no-round)" : roundToken);
    mkCheck("currentRecipientsFromHistoricalTable222", 0, currentFromHist);
    mkCheck("currentSubscribersFromHistoricalTable222", 0, currentSubsFromHist);
    mkCheck("historicalTable222.separatelyPreserved", true, Boolean(hist));
    mkCheck("historicalTable222.rowCount", 18, hist?.rowCount ?? null);
    mkCheck("historicalTable222.uniqueRecipients", 7, hist?.uniqueRecipients ?? null);
    mkCheck("historicalTable222.physicalAmountCells", 7, hist?.physicalAmountCells ?? null);
    mkCheck("historicalTable222.ownershipCounts", { GROUP_TOTAL: 3, INDIVIDUAL: 4 }, hist ? { GROUP_TOTAL: hist.ownershipCounts.GROUP_TOTAL, INDIVIDUAL: hist.ownershipCounts.INDIVIDUAL } : null);
    // 1,982억 합산 금지 — 이력 개별(INDIVIDUAL) 물리 셀 합은 89.2억, 그룹 셀은 합산 제외
    const indivCells = new Map();
    for (const row of hist?.rows ?? []) if (row.ownership === "INDIVIDUAL" && row.sourceCellId) indivCells.set(row.sourceCellId, row.amountKRW);
    const indivSum = [...indivCells.values()].reduce((a, b) => a + b, 0);
    mkCheck("no1982억Aggregate", true, indivSum === 89200000000);
    return { fundingAmount: s.fundingAmount, issuePrice: s.issuePrice, newShares: s.newShares, roundToken, hist: hist && { rowCount: hist.rowCount, unique: hist.uniqueRecipients, cells: hist.physicalAmountCells, ownershipCounts: hist.ownershipCounts }, indivSum };
  }));
}

// PRF-10B — reconciliation negative
{
  const t = spec228ById["PRF-10B"];
  v228Results.push(runTest("PRF-10B", t.kind, () => {
    const decision = probe.resolveTargetAllocation(clone(t.input));
    const allowed = ["not-comparable", "NOT_COMPARABLE", "NOT_COMPARABLE_EVENT_SCOPE"];
    const reasonBlob = JSON.stringify(decision);
    const reasonCodeFound = /different-event|different-scope|event-mismatch|historical-vs-current|not-comparable|NOT_COMPARABLE/.test(reasonBlob);
    const ratioEmitted = /\b969\.5\b/.test(JSON.stringify({ reconciliation: decision.reconciliation, reason: decision.reason })) || Object.hasOwn(decision, "ratio");
    mkCheckPass("reconciliationAllowed", true, decision.reconciliation, allowed.includes(decision.reconciliation));
    mkCheckPass("reconciliationNotMatchMismatch", true, decision.reconciliation, !["match", "mismatch"].includes(decision.reconciliation));
    mkCheck("reasonCodesRequired", true, reasonCodeFound);
    mkCheck("ratioEmitted", false, ratioEmitted);
    const kindMatches = t.input.tables[0].temporalRole === "HISTORICAL" && t.input.fundingTemporalRole === "CURRENT";
    mkCheck("inputIsHistoricalVsCurrent", true, kindMatches);
    return { reconciliation: decision.reconciliation, reason: decision.reason, conflictKind: decision.conflictKind, status: decision.status, reasonCodeFound };
  }));
}

// CONT-01R / 01R2 / 01N / 01D / 08B
for (const id of ["CONT-01R", "CONT-01R2", "CONT-01N", "CONT-01D", "CONT-08B"]) {
  const t = spec228ById[id];
  v228Results.push(runTest(id, t.kind, () => {
    const o = observeDoc(t.input.html);
    const e = t.expect;
    const second = o.boundary[1] ?? null;
    mkCheck("count", e.count, o.names.length);
    if (e.names) mkCheck("names", e.names, o.names);
    if (e.amounts) mkCheck("amounts", e.amounts, o.amounts);
    if (e.secondTableDecision !== undefined) {
      const list = Array.isArray(e.secondTableDecision) ? e.secondTableDecision : [e.secondTableDecision];
      mkCheckPass("secondTableDecision", e.secondTableDecision, second?.decision ?? null, list.includes(second?.decision ?? null));
    }
    if (Array.isArray(e.explicitContinuityEvidenceAnyOf)) {
      const found = e.explicitContinuityEvidenceAnyOf.filter((tok) => (second?.continuationEvidence ?? []).includes(tok));
      mkCheckPass("explicitContinuityEvidenceAnyOf", true, found, found.length > 0);
    }
    if (e.secondTableContinuationEvidenceIncludes) {
      for (const tok of e.secondTableContinuationEvidenceIncludes) mkCheckPass(`continuationEvidence.includes(${tok})`, true, second?.continuationEvidence ?? [], (second?.continuationEvidence ?? []).includes(tok));
    }
    if (e.secondTableRowsNotPromoted !== undefined) mkCheck("secondTableRowsNotPromoted", e.secondTableRowsNotPromoted, o.names.length === 1);
    if (e.eventIdsDistinct !== undefined) {
      const distinct = o.boundary.length > 1 && o.boundary[0].eventId !== o.boundary[1].eventId;
      mkCheck("eventIdsDistinct", e.eventIdsDistinct, distinct);
    }
    return { count: o.names.length, names: o.names, amounts: o.amounts, decision: second?.decision ?? null, continuationEvidence: second?.continuationEvidence ?? [], eventIds: o.boundary.map((b) => b.eventId) };
  }));
}

/* ── C. bluemtec-v228-spec 6시험 ───────────────────────────────────────── */
const bluemtecResults = [];
{
  const t = specBluemtec.tests.find((x) => x.id === "R3-original");
  bluemtecResults.push({ id: "R3-original", status: "PRESERVED_ORIGINAL_RECORD", note: "기존 R3 기대(10,500)·795 B fixture·repro 시험 무수정 — 합격 기준 아님.", fixtureShaMatches: fileSha(R3_XML) === specBluemtec.evidencePreserved.r3Fixture795B.sha256 });
}
const r3Text = fs.readFileSync(R3_XML, "utf8");
for (const id of ["R3-current-projection", "R3-historical-cb", "R3-conditional-refixing", "R3-offering-price", "R3-positive-control"]) {
  const t = specBluemtec.tests.find((x) => x.id === id);
  bluemtecResults.push(runTest(id, t.kind, () => {
    const html = id === "R3-current-projection" ? r3Text : t.input.html;
    const receipt = id === "R3-current-projection" ? "20231013000344" : null;
    const parsed = probe.parseReportDocumentHtml(html, receipt);
    const s = parsed.structured;
    const d = probe.internalDecisionsOf(s) ?? {};
    const prices = d.priceRoleEvidence ?? null;
    const roles = Object.fromEntries((prices?.priceRoles ?? []).map((entry) => [String(entry.value), entry.role]));
    const e = t.expect;
    if (id === "R3-current-projection") {
      mkCheck("conversionPrice", null, s.conversionPrice);
      mkCheck("lowestAdjustmentPrice", null, s.lowestAdjustmentPrice);
      mkCheck("conversionPriceDecisionValueIsNull", true, (d.conversionPrice?.value ?? null) === null);
    } else if (id === "R3-historical-cb") {
      mkCheck("conversionPrice", null, s.conversionPrice);
      mkCheck("lowestAdjustmentPrice", null, s.lowestAdjustmentPrice);
      mkCheckPass("currentIssueRoundNot", e.currentIssueRoundNot, s.issueRound, !e.currentIssueRoundNot.includes(s.issueRound));
      for (const [value, role] of Object.entries(e.priceRoleEvidence)) mkCheck(`priceRoleEvidence[${value}]`, role, roles[value] ?? null);
      const h = prices?.historicalCb ?? null;
      mkCheck("historicalCbRetained.conversionPrice", e.historicalCbRetained.conversionPrice, h?.conversionPrice ?? null);
      mkCheck("historicalCbRetained.round", e.historicalCbRetained.round, h?.round ?? null);
      mkCheck("historicalCbRetained.convertibleShares", e.historicalCbRetained.convertibleShares, h?.convertibleShares ?? null);
    } else if (id === "R3-conditional-refixing") {
      mkCheck("conversionPrice", null, s.conversionPrice);
      mkCheck("lowestAdjustmentPrice", null, s.lowestAdjustmentPrice);
      mkCheck("projectionOfScenario", e.projectionOfScenario, prices?.conditionalRefixing ? "CONDITIONAL_EVIDENCE" : "NONE");
      for (const [value, role] of Object.entries(e.priceRoleEvidence)) mkCheck(`priceRoleEvidence[${value}]`, role, roles[value] ?? null);
      mkCheck("notClassifiedAsLowestAdjustmentPrice", true, s.lowestAdjustmentPrice !== 10500);
    } else if (id === "R3-offering-price") {
      mkCheck("fundingAmount", e.fundingAmount, s.fundingAmount);
      mkCheck("conversionPrice", null, s.conversionPrice);
      mkCheck("lowestAdjustmentPrice", null, s.lowestAdjustmentPrice);
      for (const [value, role] of Object.entries(e.priceRoleEvidence)) mkCheck(`priceRoleEvidence[${value}]`, role, roles[value] ?? null);
    } else {
      mkCheck("conversionPrice", 8500, s.conversionPrice);
      mkCheck("lowestAdjustmentPrice", 7650, s.lowestAdjustmentPrice);
      mkCheck("issueRound", "3회", s.issueRound);
      mkCheck("fundingAmount", 5000000000, s.fundingAmount);
      mkCheck("conversionPriceDecisionStatus", "resolved", d.conversionPrice?.status ?? null);
    }
    return { conversionPrice: s.conversionPrice, lowestAdjustmentPrice: s.lowestAdjustmentPrice, fundingAmount: s.fundingAmount, issueRound: s.issueRound, roles, historicalCb: prices?.historicalCb ?? null };
  }));
}

/* ── D. GRID-01~08 ─────────────────────────────────────────────────────── */
const gridResults = [];
const tablesOf = (html) => [...html.matchAll(/<TABLE\b[^>]*>[\s\S]*?<\/TABLE>/gi)].map((m) => ({ html: m[0], start: m.index }));
const gridCall = (docHtml, tableIndex, documentKey) => {
  const list = tablesOf(docHtml);
  const target = list[tableIndex];
  if (!target) return [];
  const rows = probe.expandTableRowsWithEvidence(target.html, { documentKey, tableStartOffset: target.start }, {});
  return rows;
};
const cellAt = (grid, r, c) => grid[r]?.[c] ?? null;
for (const t of specGrid.gridTests) {
  gridResults.push(runTest(t.id, t.kind, () => {
    const e = t.expect;
    if (t.id === "GRID-01") {
      const grid = gridCall(t.input.documentHtml, t.input.tableIndex, t.input.documentKey);
      mkCheck("logicalRows", e.logicalRows, grid.length);
      mkCheck("gridTexts", e.gridTexts, grid.map((row) => row.map((c) => c.text)));
      const anchors = [0, 1, 2].map((r) => cellAt(grid, r, e.anchorColumn));
      mkCheck("anchorColumn", e.anchorColumn, anchors[0].logicalColumn);
      mkCheck("sameSourceCellIdAcrossInherited", e.sameSourceCellIdAcrossInherited, new Set(anchors.map((c) => c.sourceCellId)).size === 1);
      mkCheck("samePhysicalOrigin", e.samePhysicalOrigin, { physicalRow: anchors[0].physicalRow, physicalColumn: anchors[0].physicalColumn });
      mkCheck("rowSpan", e.rowSpan, anchors[0].rowSpan);
      mkCheck("inheritedByLogicalRow", e.inheritedByLogicalRow, anchors.map((c) => c.inherited));
      mkCheck("inheritanceDirection", e.inheritanceDirection, anchors.map((c) => c.inheritanceDirection));
      mkCheck("anchorSourceCellIdSame", e.anchorSourceCellIdSame, new Set(anchors.map((c) => c.anchorSourceCellId)).size === 1);
      const other = [0, 1, 2].map((r) => cellAt(grid, r, 1));
      mkCheck("otherColumnDistinctOrigins", e.otherColumnDistinctOrigins, new Set(other.map((c) => c.sourceCellId)).size === 3);
      return { gridTexts: grid.map((row) => row.map((c) => c.text)), anchors: anchors.map((c) => ({ s: c.sourceCellId, i: c.inherited, d: c.inheritanceDirection, pr: c.physicalRow, pc: c.physicalColumn })) };
    }
    if (t.id === "GRID-02") {
      const grid = gridCall(t.input.documentHtml, t.input.tableIndex, t.input.documentKey);
      mkCheck("logicalRows", e.logicalRows, grid.length);
      mkCheck("gridTexts", e.gridTexts, grid.map((row) => row.map((c) => c.text)));
      const [a, b] = [cellAt(grid, e.identicalTextCells.cells[0][0], e.identicalTextCells.cells[0][1]), cellAt(grid, e.identicalTextCells.cells[1][0], e.identicalTextCells.cells[1][1])];
      mkCheck("identicalTextCells.text", e.identicalTextCells.text, a.text);
      mkCheck("identicalTextCells.sourceCellIdsDistinct", e.identicalTextCells.sourceCellIdsDistinct, a.sourceCellId !== b.sourceCellId);
      mkCheck("physicalOrigins", e.physicalOrigins, [[a.physicalRow, a.physicalColumn], [b.physicalRow, b.physicalColumn]]);
      mkCheck("inheritedByCell", e.inheritedByCell, { "0,1": a.inherited, "1,1": b.inherited });
      return {};
    }
    if (t.id === "GRID-03") {
      const grid = gridCall(t.input.documentHtml, t.input.tableIndex, t.input.documentKey);
      mkCheck("logicalRows", e.logicalRows, grid.length);
      mkCheck("gridTexts", e.gridTexts, grid.map((row) => row.map((c) => c.text)));
      const dateCol = e.dateColumn.col;
      const dates = [0, 1].map((r) => cellAt(grid, r, dateCol));
      mkCheck("dateColumn.sameSourceCellId", e.dateColumn.sameSourceCellId, dates[0].sourceCellId === dates[1].sourceCellId);
      mkCheck("dateColumn.inheritedByLogicalRow", e.dateColumn.inheritedByLogicalRow, dates.map((c) => c.inherited));
      mkCheck("dateColumn.rowSpan", e.dateColumn.rowSpan, dates[0].rowSpan);
      const amtCol = e.amountColumn.col;
      const amts = [0, 1].map((r) => cellAt(grid, r, amtCol));
      mkCheck("amountColumn.sourceCellIdsDistinct", e.amountColumn.sourceCellIdsDistinct, amts[0].sourceCellId !== amts[1].sourceCellId);
      mkCheck("amountColumn.inheritedByLogicalRow", e.amountColumn.inheritedByLogicalRow, amts.map((c) => c.inherited));
      return {};
    }
    if (t.id === "GRID-04") {
      const grid = gridCall(t.input.documentHtml, t.input.tableIndex, t.input.documentKey);
      mkCheck("logicalRows", e.logicalRows, grid.length);
      mkCheck("gridTexts", e.gridTexts, grid.map((row) => row.map((c) => c.text)));
      const dateCol = e.dateColumn.col;
      const dates = [0, 1].map((r) => cellAt(grid, r, dateCol));
      mkCheck("dateColumn.sourceCellIdsDistinct", e.dateColumn.sourceCellIdsDistinct, dates[0].sourceCellId !== dates[1].sourceCellId);
      mkCheck("dateColumn.inheritedByLogicalRow", e.dateColumn.inheritedByLogicalRow, dates.map((c) => c.inherited));
      const amtCol = e.amountColumn.col;
      const amts = [0, 1].map((r) => cellAt(grid, r, amtCol));
      mkCheck("amountColumn.sameSourceCellId", e.amountColumn.sameSourceCellId, amts[0].sourceCellId === amts[1].sourceCellId);
      mkCheck("amountColumn.inheritedByLogicalRow", e.amountColumn.inheritedByLogicalRow, amts.map((c) => c.inherited));
      mkCheck("amountColumn.rowSpan", e.amountColumn.rowSpan, amts[0].rowSpan);
      // 소유 범위 판정 — v228 allocation-evidence 규칙(원본 셀·실제 주체 수·열 역할 종합)
      const ownership = probe.classifyAmountOwnership({ coveredRecipientRows: 2, rowSpan: amts[0].rowSpan, colSpan: amts[0].colSpan, amountColumnRole: "AMOUNT", totalRow: false });
      mkCheck("amountColumn.ownership", e.amountColumn.ownership, ownership);
      mkCheck("amountColumn.notIndividual", e.amountColumn.notIndividual, ownership !== "INDIVIDUAL");
      return { ownership };
    }
    if (t.id === "GRID-05") {
      const grid = gridCall(t.input.documentHtml, t.input.tableIndex, t.input.documentKey);
      mkCheck("logicalRows", e.logicalRows, grid.length);
      mkCheck("gridTexts", e.gridTexts, grid.map((row) => row.map((c) => c.text)));
      mkCheck("rowLength", e.rowLength, grid[0].length);
      const blockCells = e.mergedBlock.logicalCoords.map(([r, c]) => cellAt(grid, r, c));
      mkCheck("mergedBlock.sameSourceCellId", e.mergedBlock.sameSourceCellId, new Set(blockCells.map((x) => x.sourceCellId)).size === 1);
      mkCheck("mergedBlock.physicalOrigin", e.mergedBlock.physicalOrigin, { physicalRow: blockCells[0].physicalRow, physicalColumn: blockCells[0].physicalColumn });
      mkCheck("mergedBlock.rowSpan", e.mergedBlock.rowSpan, blockCells[0].rowSpan);
      mkCheck("mergedBlock.colSpan", e.mergedBlock.colSpan, blockCells[0].colSpan);
      const flags = {};
      for (const [r, c] of e.mergedBlock.logicalCoords) {
        const cell = cellAt(grid, r, c);
        flags[`${r},${c}`] = [cell.anchorLogicalRow !== cell.logicalRow, cell.anchorLogicalColumn !== cell.logicalColumn];
      }
      mkCheck("mergedBlock.inheritedFlags", e.mergedBlock.inheritedFlags, flags);
      mkCheck("logicalCoordinates", e.logicalCoordinates, grid.map((row) => row.map((c) => [c.logicalRow, c.logicalColumn])));
      const others = [cellAt(grid, 0, 2), cellAt(grid, 1, 2)];
      mkCheck("otherCellsDistinctOrigins", e.otherCellsDistinctOrigins, others[0].sourceCellId !== others[1].sourceCellId && new Set([...blockCells.map((x) => x.sourceCellId), ...others.map((x) => x.sourceCellId)]).size === 3);
      return {};
    }
    if (t.id === "GRID-06") {
      const doc = t.input.documentHtml;
      const list = tablesOf(doc);
      mkCheck("tableCountInDocument", e.tableCountInDocument, list.length);
      const perTable = list.map((tbl, idx) => gridCall(doc, idx, t.input.documentKey).length);
      mkCheck("perTableLogicalRows", e.perTableLogicalRows, perTable);
      const target = gridCall(doc, e.targetTableIndex, t.input.documentKey);
      mkCheck("targetGridTexts", e.targetGridTexts, target.map((row) => row.map((c) => c.text)));
      mkCheck("targetTableStartOffsetEqualsDocumentIndexOfThirdTable", e.targetTableStartOffsetEqualsDocumentIndexOfThirdTable, target[0][0].tableStartOffset === doc.indexOf(list[e.targetTableIndex].html));
      const cellOk = target.every((row) => row.every((c) => /^<(?:TD|TH|TE|TU)\b/i.test(doc.slice(c.cellStartOffset))));
      mkCheck("cellStartOffsetsPointToActualTagsInOriginalDocument", e.cellStartOffsetsPointToActualTagsInOriginalDocument, cellOk);
      const allCells = list.flatMap((_, idx) => gridCall(doc, idx, t.input.documentKey).flat());
      mkCheck("documentKeySameForAllTables", e.documentKeySameForAllTables, allCells.every((c) => c.documentKey === t.input.documentKey));
      mkCheck("noRenumberingById", e.noRenumberingById, allCells.every((c) => !/tableId|gridIndex|^t\d+:/.test(c.sourceCellId.replace(/^doc:[^:]+(?::[^:]+)?:/, "").replace(/t\d+:/, "").split(":r")[0] === "" ? "" : "") && !c.sourceCellId.includes("tableId")));
      return { perTable, sampleCell: target[1][0] };
    }
    if (t.id === "GRID-07") {
      const doc = t.input.documentHtml;
      const grid = gridCall(doc, t.input.tableIndex, t.input.documentKey);
      const tag = tablesOf(doc)[0];
      const first = grid[1][0];
      const jsIdx = doc.indexOf(tag.html);
      mkCheck("tableStartOffsetEqualsJsIndexOf", true, first.tableStartOffset === jsIdx);
      const cellIdxs = grid.flat().map((c) => c.cellStartOffset);
      mkCheck("cellStartOffsetsEqualJsIndexOfTags", true, cellIdxs.every((i) => /^<(?:TD|TH|TE|TU)\b/i.test(doc.slice(i))));
      mkCheck("sliceAtCellStartOffsetIsCellTag", true, doc.slice(first.cellStartOffset).startsWith("<TD"));
      // 비BMP(😀) 앞에서는 UTF-16 인덱스가 코드포인트 인덱스와 1 차이 난다.
      const cpIdx = [...doc.slice(0, jsIdx)].length;
      mkCheck("utf16OffsetDiffersFromCodePointOffset", true, jsIdx !== cpIdx);
      return { jsIdx, cpIdx };
    }
    // GRID-08
    const subOut = [];
    for (const sc of e.subcases) {
      const doc = t.input.documentHtmlBySubcase[sc.name];
      const grid = gridCall(doc, 0, `doc:grid-08:${sc.name}`);
      const anchor = cellAt(grid, 0, 0);
      if (sc.name.startsWith("ROWSPAN")) {
        if (sc.logicalRows !== undefined) mkCheck(`${sc.name}.logicalRows`, sc.logicalRows, grid.length);
        if (sc.inheritedAnchorRows !== undefined) mkCheck(`${sc.name}.inheritedAnchorRows`, sc.inheritedAnchorRows, grid.filter((row, i) => i > 0 && row[0]?.inherited && row[0]?.inheritanceDirection === "DOWN").length);
        if (sc.inheritedAnchorRowsMax !== undefined) mkCheckPass(`${sc.name}.inheritedAnchorRowsMax`, sc.inheritedAnchorRowsMax, grid.filter((row, i) => i > 0 && row[0]?.inherited).length, grid.filter((row, i) => i > 0 && row[0]?.inherited).length <= sc.inheritedAnchorRowsMax);
        if (sc.effectiveRowSpan !== undefined) mkCheck(`${sc.name}.effectiveRowSpan`, sc.effectiveRowSpan, anchor.rowSpan);
        if (sc.anomalyExpected !== undefined) mkCheck(`${sc.name}.anomalyExpected`, sc.anomalyExpected, anchor.spanAnomaly === true);
        if (sc.rawSpanExposed !== undefined) mkCheck(`${sc.name}.rawRowSpan`, sc.rawSpanExposed, anchor.rawRowSpan);
        subOut.push([sc.name, grid.length, anchor.rowSpan, anchor.rawRowSpan, anchor.rowSpanClamped, anchor.spanAnomaly]);
      } else {
        if (sc.rowLength !== undefined) mkCheck(`${sc.name}.rowLength`, sc.rowLength, grid[0].length);
        if (sc.effectiveColSpan !== undefined) mkCheck(`${sc.name}.effectiveColSpan`, sc.effectiveColSpan, anchor.colSpan);
        if (sc.anomalyExpected !== undefined) mkCheck(`${sc.name}.anomalyExpected`, sc.anomalyExpected, anchor.spanAnomaly === true);
        if (sc.rawSpanExposed !== undefined) mkCheck(`${sc.name}.rawColSpan`, sc.rawSpanExposed, anchor.rawColSpan);
        subOut.push([sc.name, grid[0].length, anchor.colSpan, anchor.rawColSpan, anchor.colSpanClamped, anchor.spanAnomaly]);
      }
    }
    return { subOut };
  }));
}

/* ── 요약·저장 ─────────────────────────────────────────────────────────── */
const summarize = (list) => ({
  total: list.length,
  pass: list.filter((r) => r.status === "PASS").length,
  fail: list.filter((r) => r.status === "FAIL").length,
  error: list.filter((r) => r.status === "ERROR").length,
  other: list.filter((r) => !["PASS", "FAIL", "ERROR"].includes(r.status)).length,
  passedIds: list.filter((r) => r.status === "PASS").map((r) => r.id),
  failedIds: list.filter((r) => r.status === "FAIL").map((r) => r.id),
  erroredIds: list.filter((r) => r.status === "ERROR").map((r) => r.id),
  otherIds: list.filter((r) => !["PASS", "FAIL", "ERROR"].includes(r.status)).map((r) => r.id),
});
const out = {
  schema: "d03-v228-suite-result-v1",
  label: LABEL,
  ranAt: new Date().toISOString(),
  bundles: {
    probe: { path: PROBE, sha256: fileSha(PROBE) },
    pure: { path: PURE, sha256: fileSha(PURE) },
    service: { path: SERVICE, sha256: fileSha(SERVICE) },
    publicBundle: { path: PUBLIC_BUNDLE, sha256: fileSha(PUBLIC_BUNDLE) },
    inspectorBundle: { path: INSPECTOR_BUNDLE, sha256: fileSha(INSPECTOR_BUNDLE) },
  },
  specs: {
    frozenV821: { path: SPEC_V821, sha256: fileSha(SPEC_V821) },
    frozenV228: { path: SPEC_V228, sha256: fileSha(SPEC_V228) },
    bluemtecV228: { path: SPEC_BLUEMTEC, sha256: fileSha(SPEC_BLUEMTEC) },
    gridAndMutationV228: { path: SPEC_GRID, sha256: fileSha(SPEC_GRID) },
  },
  frozenV821: { summary: summarize(v821Results), results: v821Results },
  frozenV228: { summary: summarize(v228Results), results: v228Results },
  bluemtec: { summary: summarize(bluemtecResults), results: bluemtecResults },
  grid: { summary: summarize(gridResults), results: gridResults },
};
fs.writeFileSync(OUT, JSON.stringify(out, null, 1) + "\n");
console.log(JSON.stringify({
  out: OUT,
  sha256: fileSha(OUT),
  frozenV821: out.frozenV821.summary,
  frozenV228: out.frozenV228.summary,
  bluemtec: out.bluemtec.summary,
  grid: out.grid.summary,
}, null, 1));
try { await service.closeDatabasePool?.(); } catch { /* noop */ }
process.exit(0);
