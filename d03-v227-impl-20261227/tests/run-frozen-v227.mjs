#!/usr/bin/env node
/**
 * D-03 v2.2.7 — 선동결 구조 시험 실행기.
 *
 * 사용: node run-frozen-v227.mjs <probe-bundle.mjs> <frozen-spec.json> <out.json> <label>
 *
 * 시험 정의(ID·입력·기대·근거·판정 유형·필수 여부)는 `frozen-spec.json` 에 **구현 전에** 고정된다.
 * 이 실행기는 정의를 읽어 관측값을 만들고 기대와 비교해 결과 JSON 만 낸다 — 기대를 바꾸지 않는다.
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { isDeepStrictEqual } from "node:util";

const [bundlePath, specPath, outPath, label = "run"] = process.argv.slice(2);
if (!bundlePath || !specPath || !outPath) {
  console.error("usage: node run-frozen-v227.mjs <bundle.mjs> <spec.json> <out.json> [label]");
  process.exit(2);
}
const lib = await import(pathToFileURL(path.resolve(bundlePath)).href);
const spec = JSON.parse(fs.readFileSync(specPath, "utf8"));

function api(name) {
  if (typeof lib[name] !== "function") {
    const error = new Error(`API_UNAVAILABLE:${name}`);
    error.apiUnavailable = true;
    throw error;
  }
  return lib[name];
}

function observeRecipientDoc(input) {
  const fn = api("extractTargetRecipients");
  const r = fn(input.html, input.defaultAmount ?? null, input.issuePrice ?? null, { prospectus: Boolean(input.prospectus) });
  return {
    count: r.recipientDetails.length,
    names: r.recipientDetails.map((x) => x.name),
    amounts: r.recipientDetails.map((x) => x.investmentAmount),
    shares: r.recipientDetails.map((x) => x.shares ?? null),
    fundLabels: r.recipientDetails.map((x) => x.fundLabel ?? null),
    subscribers: r.subscribers,
    amount: r.recipientDetails[0]?.investmentAmount ?? null,
    sharesFirst: r.recipientDetails[0]?.shares ?? null,
  };
}

function observePipelineDoc(input, libImpl) {
  const doc = libImpl.parseReportDocumentHtml(input.html, input.receiptNo ?? null);
  const s = doc.structured;
  const alloc = libImpl.internalDecisionsOf(s)?.recipientAllocation ?? null;
  return {
    count: s.recipientDetails.length,
    names: s.recipientDetails.map((x) => x.name),
    amounts: s.recipientDetails.map((x) => x.investmentAmount),
    amount: s.recipientDetails[0]?.investmentAmount ?? null,
    subscribers: s.subscribers,
    alloc: alloc
      ? {
        status: alloc.status,
        keptIndexes: alloc.keptIndexes ?? null,
        excludedIndexes: alloc.excludedIndexes ?? null,
        reconciliation: alloc.reconciliation ?? null,
        conflictKind: alloc.conflictKind,
        rowDispositions: (alloc.rowDecisions ?? []).map((d) => d.disposition),
        rowAmountStatuses: (alloc.rowDecisions ?? []).map((d) => d.amountStatus ?? null),
        rowIdentities: (alloc.rowDecisions ?? []).map((d) => d.identity ?? null),
      }
      : null,
  };
}

async function observeZipDoc(input) {
  const text = lib.parseDocumentZip(fs.readFileSync(input.zipPath), input.receiptNo);
  return observePipelineDoc({ html: text, receiptNo: input.receiptNo }, lib);
}

function observeJudgeUnit(input) {
  const fn = api("resolveTargetAllocation");
  const d = fn(input);
  return {
    status: d.status,
    keptIndexes: [...d.keptIndexes],
    excludedIndexes: [...d.excludedIndexes],
    conflictKind: d.conflictKind,
    reconciliation: d.reconciliation ?? null,
    tableNormalized: d.tableNormalized,
    rejected: d.rejected,
    dispositions: d.rowDecisions.map((row) => row.disposition),
    firstDisposition: d.rowDecisions[0]?.disposition ?? null,
    amountStatuses: d.rowDecisions.map((row) => row.amountStatus ?? null),
    identities: d.rowDecisions.map((row) => row.identity ?? null),
    duplicateClassifications: d.duplicateGroups.map((g) => g.classification),
  };
}

function observeBoundaryTable(input) {
  const fn = api("decideBoundary");
  return { decisions: input.cases.map((c) => fn(c.previous, c.next)) };
}

function observeScopeIdentity(input) {
  const fn = api("deriveScopeIdentity");
  const pick = (s) => ({
    eventId: s.eventId,
    securityId: s.securityId,
    eventProven: s.eventProven,
    securityProven: s.securityProven,
    documentProven: s.documentProven ?? null,
    documentId: s.documentId ?? null,
    instrument: s.instrument ?? null,
    instrumentComponent: s.instrumentComponent ?? null,
    roundState: s.roundState ?? null,
    temporalRole: s.temporalRole ?? null,
    allocationId: s.allocationId ?? null,
    roundKey: s.roundKey,
  });
  const out = {};
  if (input.a) out.a = pick(fn(input.a));
  if (input.b) out.b = pick(fn(input.b));
  if (input.c) out.c = pick(fn(input.c));
  return out;
}

function observeMakeDecision(input) {
  const ctxOf = (params) => lib.decisionContext(lib.deriveScopeIdentity(params), input.scopeKind ?? "security");
  const ctx = ctxOf(input.decisionScope);
  const traces = (input.traces ?? []).map((t) => {
    const tctx = t.scope ? ctxOf(t.scope) : ctx;
    return lib.decisionTrace({
      source: t.source ?? "probe",
      role: t.role ?? "conversion-price",
      value: t.value ?? input.value ?? null,
      eligibility: t.eligibility ?? "eligible",
      evidenceId: t.evidenceId ?? "probe:evidence",
      ctx: tctx,
      reason: t.reason ?? "probe",
      ...(t.precedence !== undefined ? { precedence: t.precedence } : {}),
      ...(t.lineage !== undefined ? { lineage: t.lineage } : {}),
    });
  });
  const decision = lib.makeDecision(input.status ?? "resolved", input.value ?? null, input.reason ?? "probe", "probe", ctx, traces, input.policy);
  return { status: decision.status, reason: decision.reason, value: decision.value ?? null };
}

function observeCopy(input) {
  const doc = lib.parseReportDocumentHtml(input.html, null);
  const s = doc.structured;
  let copy;
  switch (input.mode) {
    case "shallow": copy = { ...s }; break;
    case "map": copy = { ...s, recipientDetails: (s.recipientDetails ?? []).map((r) => ({ ...r })) }; break;
    case "assign": copy = Object.assign({}, s); break;
    case "reconstruct": copy = Object.fromEntries(Object.entries(s).map(([k, v]) => [k, v])); break;
    case "json": copy = JSON.parse(JSON.stringify(s)); break;
    default: throw new Error(`unknown mode ${input.mode}`);
  }
  const decisions = lib.internalDecisionsOf(copy);
  return {
    decisionPresent: decisions !== null && decisions !== undefined,
    conversionPriceDecisionStatus: decisions?.conversionPrice?.status ?? null,
    keyCount: Object.keys(copy).length,
    jsonSame: JSON.stringify(copy) === JSON.stringify(s),
    conversionPrice: copy.conversionPrice,
  };
}

function observeAmountCell(input) {
  const fn = api("parseAmountCell");
  const e = fn(input.raw, input.context ?? {});
  return {
    unit: e.unit,
    unitSource: e.unitSource,
    safeNumber: e.safeNumber,
    normalized: e.normalizedKRW === null ? null : e.normalizedKRW.toString(),
    origin: e.origin,
    conflicting: e.conflicting,
    precisionLoss: e.precisionLoss,
    reason: e.reason,
  };
}

function subset(obj, keys) {
  const out = {};
  for (const key of keys) out[key] = obj === null || obj === undefined ? null : obj[key] ?? null;
  return out;
}

function checkObserved(test, observed) {
  const reasons = [];
  const expect = test.expect ?? {};
  const eq = (name, actual, expected) => {
    if (!isDeepStrictEqual(actual, expected)) reasons.push(`${name}: expected ${JSON.stringify(expected)} got ${JSON.stringify(actual)}`);
  };
  // 직접 키 지정
  for (const key of Object.keys(expect)) {
    if (key.startsWith("$")) continue;
    const expected = expect[key];
    if (key === "notIncludesNames") {
      const bad = (observed.names ?? []).filter((n) => expected.includes(n));
      if (bad.length > 0) reasons.push(`notIncludesNames: found ${JSON.stringify(bad)}`);
      continue;
    }
    if (key === "allocationFields") {
      for (const [k, v] of Object.entries(expected)) eq(`alloc.${k}`, observed.alloc?.[k] ?? null, v);
      continue;
    }
    eq(key, observed[key] ?? null, expected);
  }
  if (expect.$scalar) {
    for (const [name, expected] of Object.entries(expect.$scalar)) eq(name, observed[name] ?? null, expected);
  }
  return reasons;
}

const results = [];
for (const test of spec.tests) {
  const entry = { id: test.id, unit: test.unit, verdictType: test.verdictType, required: test.required, status: "FAIL", reasons: [], observed: null };
  try {
    if (test.kind === "recipientDoc") {
      const observed = observeRecipientDoc(test.input);
      entry.observed = subset(observed, ["count", "names", "amounts", "subscribers", "amount", "fundLabels"]);
      entry.reasons = checkObserved(test, observed);
    } else if (test.kind === "recipientDocVariants") {
      const runs = test.input.variants.map((v) => observeRecipientDoc({ ...test.input.base, ...v }));
      entry.observed = runs.map((r) => subset(r, ["count", "names", "amounts"]));
      const keys = Object.keys(test.expect);
      if (keys.includes("variantInvariant")) {
        for (const field of test.expect.variantInvariant) {
          const first = runs[0][field];
          if (!runs.every((r) => isDeepStrictEqual(r[field], first))) entry.reasons.push(`variantInvariant ${field}: ${JSON.stringify(runs.map((r) => r[field]))}`);
        }
      }
      if (test.expect.each) {
        for (let i = 0; i < runs.length; i += 1) {
          const r = checkObserved({ expect: test.expect.each }, runs[i]);
          if (r.length) entry.reasons.push(`variant[${i}] ${r.join("; ")}`);
        }
      }
    } else if (test.kind === "pipelineDoc") {
      const observed = observePipelineDoc(test.input, lib);
      entry.observed = {
        count: observed.count, names: observed.names, amounts: observed.amounts, amount: observed.amount, subscribers: observed.subscribers,
        alloc: observed.alloc && subset(observed.alloc, ["status", "keptIndexes", "reconciliation", "conflictKind", "rowDispositions", "rowAmountStatuses"]),
      };
      entry.reasons = checkObserved(test, observed);
    } else if (test.kind === "pipelineVariants") {
      const runs = test.input.variants.map((v) => observePipelineDoc(v, lib));
      entry.observed = runs.map((r) => ({ count: r.count, names: r.names, amounts: r.amounts, keptIndexes: r.alloc?.keptIndexes ?? null }));
      for (let i = 0; i < runs.length; i += 1) {
        const r = checkObserved({ expect: test.expect.each }, runs[i]);
        if (r.length) entry.reasons.push(`variant[${i}] ${r.join("; ")}`);
      }
      for (const field of test.expect.variantInvariant ?? []) {
        const first = runs[0][field];
        if (!runs.every((r) => isDeepStrictEqual(r[field], first))) entry.reasons.push(`variantInvariant ${field}: ${JSON.stringify(runs.map((r) => r[field]))}`);
      }
    } else if (test.kind === "zipDoc") {
      const observed = await observeZipDoc(test.input);
      entry.observed = { count: observed.count, names: observed.names, amounts: observed.amounts, subscribers: observed.subscribers };
      entry.reasons = checkObserved(test, observed);
    } else if (test.kind === "judgeUnit") {
      const observed = observeJudgeUnit(test.input);
      entry.observed = observed;
      entry.reasons = checkObserved(test, observed);
    } else if (test.kind === "judgeVariants") {
      const runs = test.input.variants.map((v) => observeJudgeUnit({ ...test.input.base, ...v }));
      entry.observed = runs;
      for (let i = 0; i < runs.length; i += 1) {
        const r = checkObserved({ expect: test.expect.each }, runs[i]);
        if (r.length) entry.reasons.push(`variant[${i}] ${r.join("; ")}`);
      }
      for (const field of test.expect.variantInvariant ?? []) {
        const first = runs[0][field];
        if (!runs.every((r) => isDeepStrictEqual(r[field], first))) entry.reasons.push(`variantInvariant ${field}: ${JSON.stringify(runs.map((r) => r[field]))}`);
      }
    } else if (test.kind === "boundaryTable") {
      const observed = observeBoundaryTable(test.input);
      entry.observed = observed;
      entry.reasons = checkObserved(test, observed);
    } else if (test.kind === "scopeIdentity") {
      const observed = observeScopeIdentity(test.input);
      entry.observed = observed;
      const expect = test.expect ?? {};
      if (expect.fields) {
        for (const [side, fields] of Object.entries(expect.fields)) {
          for (const [k, v] of Object.entries(fields)) {
            if (!isDeepStrictEqual(observed[side][k], v)) entry.reasons.push(`${side}.${k}: expected ${JSON.stringify(v)} got ${JSON.stringify(observed[side][k])}`);
          }
        }
      }
      for (const field of expect.distinct ?? []) {
        const vals = Object.values(observed).map((o) => o[field]);
        if (new Set(vals).size !== vals.length) entry.reasons.push(`distinct ${field}: ${JSON.stringify(vals)}`);
      }
      for (const field of expect.same ?? []) {
        const vals = Object.values(observed).map((o) => o[field]);
        if (new Set(vals).size !== 1) entry.reasons.push(`same ${field}: ${JSON.stringify(vals)}`);
      }
    } else if (test.kind === "makeDecisionProbe" || test.kind === "makeDecisionVariants") {
      if (test.kind === "makeDecisionProbe") {
        const observed = observeMakeDecision(test.input);
        entry.observed = observed;
        entry.reasons = checkObserved(test, observed);
      } else {
        const runs = test.input.variants.map((v) => observeMakeDecision({ ...test.input.base, ...v }));
        entry.observed = runs;
        for (let i = 0; i < runs.length; i += 1) {
          if (test.expect.each) {
            const r = checkObserved({ expect: test.expect.each }, runs[i]);
            if (r.length) entry.reasons.push(`variant[${i}] ${r.join("; ")}`);
          }
          if (test.expect.statuses && runs[i].status !== test.expect.statuses[i]) {
            entry.reasons.push(`variant[${i}] status: expected ${test.expect.statuses[i]} got ${runs[i].status}`);
          }
          if (test.expect.reasons && runs[i].reason !== test.expect.reasons[i]) {
            entry.reasons.push(`variant[${i}] reason: expected ${test.expect.reasons[i]} got ${runs[i].reason}`);
          }
        }
      }
    } else if (test.kind === "copyPreservation") {
      const observed = observeCopy(test.input);
      entry.observed = observed;
      entry.reasons = checkObserved(test, observed);
    } else if (test.kind === "amountCell") {
      const observed = observeAmountCell(test.input);
      entry.observed = observed;
      entry.reasons = checkObserved(test, observed);
    } else {
      entry.reasons.push(`unknown kind ${test.kind}`);
    }
  } catch (error) {
    entry.status = error?.apiUnavailable ? "API_UNAVAILABLE" : "ERROR";
    entry.reasons.push(String(error?.message ?? error).slice(0, 300));
  }
  if (entry.status !== "API_UNAVAILABLE" && entry.status !== "ERROR") {
    entry.status = entry.reasons.length === 0 ? "PASS" : "FAIL";
  }
  results.push(entry);
}

const byUnit = {};
for (const r of results) {
  byUnit[r.unit] ??= { total: 0, pass: 0, fail: 0, error: 0, apiUnavailable: 0 };
  byUnit[r.unit].total += 1;
  if (r.status === "PASS") byUnit[r.unit].pass += 1;
  else if (r.status === "FAIL") byUnit[r.unit].fail += 1;
  else if (r.status === "API_UNAVAILABLE") byUnit[r.unit].apiUnavailable += 1;
  else byUnit[r.unit].error += 1;
}
const summary = {
  label,
  bundlePath,
  ranAt: new Date().toISOString(),
  total: results.length,
  pass: results.filter((r) => r.status === "PASS").length,
  fail: results.filter((r) => r.status === "FAIL").length,
  apiUnavailable: results.filter((r) => r.status === "API_UNAVAILABLE").length,
  error: results.filter((r) => r.status === "ERROR").length,
  byUnit,
  results,
};
fs.writeFileSync(outPath, JSON.stringify(summary, null, 1));
console.log(JSON.stringify({ label, total: summary.total, pass: summary.pass, fail: summary.fail, apiUnavailable: summary.apiUnavailable, error: summary.error, byUnit }));
