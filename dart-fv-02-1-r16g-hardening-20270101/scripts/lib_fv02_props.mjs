/**
 * DART-FV-02 — FV02-P01~P24 속성 정의(각 속성은 "적용 가능한 입력"에만 단언하고 적용 건수를 따로 센다).
 * 각 check 는 { applicable, assertions, ok, detail, clean? } 를 돌려준다.
 */
import {
  EOK, AMOUNT_POOL, deriveContractModel, oracleJoint, independentTotals, expectedWarnings,
  conservativeJointBounds, snapshotTotal, pickTotalWarning, exactFundingOracle, boundaryFundingAmounts,
  percentTenthsHalfUp, productRatioTenths,
} from "./lib_fv02_core.mjs";
import { verifyFinancialWitness } from "./lib_fv02_witness.mjs";

export function conservativeTotals(model) {
  const { jointConservativeMin, jointRelaxedMax } = conservativeJointBounds(model);
  const ind = model.individualPositiveSum ?? 0;
  return { comparedMin: ind + jointConservativeMin, comparedMax: ind + jointRelaxedMax };
}

export function probe(shared, extracted, funding, options) {
  const input = { ...extracted, fundingAmount: funding };
  let model; let joint; let totals; let expected;
  try {
    model = deriveContractModel(input);
    joint = oracleJoint(model);
    totals = independentTotals(model, joint);
    expected = expectedWarnings(model, funding);
  } catch (error) {
    return { input, error: `oracle:${error}`, model: null, joint: null, totals: null, expected: null, assessment: null, snap: null };
  }
  let assessment = null; let error = null;
  try {
    assessment = shared.assessFinancialConsistency(input, options);
  } catch (e) { error = String(e && e.stack ? e.stack.split("\n")[0] : e); }
  const snap = assessment ? snapshotTotal(assessment) : null;
  return { input, model, joint, totals, expected, assessment, snap, error };
}

export function forceWarnFunding(model) {
  const { comparedMax } = conservativeTotals(model);
  return comparedMax >= 2 ? comparedMax - 1 : 1;
}
export function cleanFunding(model) {
  const { comparedMax } = conservativeTotals(model);
  return comparedMax + AMOUNT_POOL[7];
}
export function boundaryPick(ev, index) {
  if (ev.totals && ev.totals.safe && ev.joint && ev.joint.feasible && ev.totals.totalMin !== null) {
    const bs = boundaryFundingAmounts(ev.totals.totalMin, ev.totals.totalMax);
    return bs[index % bs.length];
  }
  return AMOUNT_POOL[index % AMOUNT_POOL.length];
}

const FA = (ok, detail) => (ok ? { ok: true, detail: null } : { ok: false, detail });

function verdictExpectedNonExact(snap, model, funding) {
  const { comparedMin, comparedMax } = conservativeTotals(model);
  const reason = snap.minProof?.reason ?? null;
  const fs = snap.feasibilityState;
  if (reason === "INCONSISTENT_EVIDENCE") return { verdict: "UNKNOWN", basis: "INCONSISTENT_OWNERSHIP_EVIDENCE" };
  if (reason === "UNSAFE_INTEGER_SUM") return { verdict: "UNKNOWN", basis: "RANGE_UNCONFIRMED" };
  if (fs === "PROVEN_FEASIBLE" && comparedMin > funding) return { verdict: "DEFINITE_EXCESS", basis: "LOWER_BOUND_EXCEEDS_FUNDING" };
  if (fs === "PROVEN_FEASIBLE" && comparedMax <= funding) return { verdict: "WITHIN", basis: "RELAXED_UPPER_BOUND_WITHIN_FUNDING" };
  return { verdict: "UNKNOWN", basis: "RANGE_UNCONFIRMED" };
}

const EXACT_BASIS = {
  WITHIN: "FEASIBLE_MAXIMUM_WITHIN_FUNDING",
  DEFINITE_EXCESS: "FEASIBLE_MINIMUM_EXCEEDS_FUNDING",
  POSSIBLE_EXCESS: "FEASIBLE_RANGE_EXCEEDS_FUNDING",
};

/* ───────────── P01~P04: 정확 최소·최대 · 증거 ───────────── */
export const P01 = {
  id: "FV02-P01", name: "정확 최소값 일치", strategy: "forceWarn",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error || ev.joint.tooLarge || !ev.joint.feasible || !ev.totals.safe) return { applicable: false, assertions: 0, ok: true };
    const ok = ev.snap.feasibleMinStatus === "EXACT" && ev.snap.possibleTotalMin === ev.totals.totalMin
      && ev.snap.minProof.feasibilityState === "PROVEN_FEASIBLE" && ev.snap.optimizationState === "EXACT"
      && ev.snap.minProof.interpretationCountsState === "COMPLETE";
    return { applicable: true, assertions: 1, ...FA(ok, { product: ev.snap.possibleTotalMin, status: ev.snap.feasibleMinStatus, oracle: ev.totals.totalMin, fs: ev.snap.feasibilityState, opt: ev.snap.optimizationState, counts: ev.snap.minProof.interpretationCountsState }) };
  },
};

export const P02 = {
  id: "FV02-P02", name: "정확 최대값 일치", strategy: "forceWarn",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error || ev.joint.tooLarge) return { applicable: false, assertions: 0, ok: true };
    if (!ev.joint.feasible) {
      const ok = ev.snap.feasibleMaximum === null && ev.snap.feasibleMaximumStatus === "UNCONFIRMED" && ev.snap.feasibilityState === "PROVEN_INFEASIBLE";
      return { applicable: true, assertions: 1, ...FA(ok, { infeasible: true, max: ev.snap.feasibleMaximum, maxS: ev.snap.feasibleMaximumStatus, fs: ev.snap.feasibilityState }) };
    }
    if (!ev.totals.safe) {
      const ok = ev.snap.feasibleMaximum === null && ev.snap.feasibleMaximumStatus !== "EXACT";
      return { applicable: true, assertions: 1, ...FA(ok, { unsafe: true, max: ev.snap.feasibleMaximum, maxS: ev.snap.feasibleMaximumStatus }) };
    }
    const ok = ev.snap.feasibleMaximumStatus === "EXACT" && ev.snap.feasibleMaximum === ev.totals.totalMax
      && ev.snap.maxProof.maximumSearchComplete === true && ev.snap.maxProof.feasibleMaximum === ev.totals.totalMax;
    return { applicable: true, assertions: 1, ...FA(ok, { product: ev.snap.feasibleMaximum, status: ev.snap.feasibleMaximumStatus, oracle: ev.totals.totalMax, complete: ev.snap.maxProof.maximumSearchComplete }) };
  },
};

export const P03 = {
  id: "FV02-P03", name: "최소 증거 실현 가능(독립 재구성)", strategy: "forceWarn",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error || ev.joint.tooLarge || ev.snap.feasibleMinStatus !== "EXACT") return { applicable: false, assertions: 0, ok: true };
    const w = verifyFinancialWitness({ model: ev.model, proof: ev.snap.minProof, kind: "MIN", productTotal: ev.snap.possibleTotalMin });
    const totalOk = ev.totals.safe && ev.joint.feasible && ev.snap.possibleTotalMin === ev.totals.totalMin;
    return { applicable: true, assertions: 2, ...FA(w.ok && totalOk, { witness: w.violations.slice(0, 3), product: ev.snap.possibleTotalMin, oracle: ev.totals.totalMin }) };
  },
};

export const P04 = {
  id: "FV02-P04", name: "최대 증거 실현 가능(독립 재구성)", strategy: "forceWarn",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error || ev.joint.tooLarge || ev.snap.feasibleMaximumStatus !== "EXACT") return { applicable: false, assertions: 0, ok: true };
    const w = verifyFinancialWitness({ model: ev.model, proof: ev.snap.maxProof, kind: "MAX", productTotal: ev.snap.feasibleMaximum });
    const totalOk = ev.totals.safe && ev.joint.feasible && ev.snap.feasibleMaximum === ev.totals.totalMax;
    return { applicable: true, assertions: 2, ...FA(w.ok && totalOk, { witness: w.violations.slice(0, 3), product: ev.snap.feasibleMaximum, oracle: ev.totals.totalMax }) };
  },
};

/* ───────────── P05/P06: 불가능·미입증 상태 확정 판정 금지 ───────────── */
export const P05 = {
  id: "FV02-P05", name: "실현 불가능 상태(확정 판정 금지)", strategy: "forceWarn",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error || ev.joint.tooLarge || ev.joint.feasible) return { applicable: false, assertions: 0, ok: true };
    const ok = ev.snap.feasibilityState === "PROVEN_INFEASIBLE" && ev.snap.feasibleMinStatus === "CONSERVATIVE_ONLY"
      && ev.snap.feasibleMaximum === null && ev.snap.feasibleMaximumStatus === "UNCONFIRMED"
      && ev.snap.fundingComparison === "UNKNOWN" && ev.snap.minProof.acceptedInterpretations === 0
      && ev.snap.minProof.interpretationCountsState === "COMPLETE";
    return { applicable: true, assertions: 1, ...FA(ok, { fs: ev.snap.feasibilityState, minS: ev.snap.feasibleMinStatus, max: ev.snap.feasibleMaximum, maxS: ev.snap.feasibleMaximumStatus, fc: ev.snap.fundingComparison, acc: ev.snap.minProof.acceptedInterpretations }) };
  },
};

export const P06 = {
  id: "FV02-P06", name: "미입증 상태(확정 판정 금지)", strategy: "boundary",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error) return { applicable: false, assertions: 0, ok: true };
    const p = ev.snap.minProof;
    const partial = p.interpretationCountsState !== "COMPLETE" || ev.snap.feasibilityState !== "PROVEN_FEASIBLE" || ev.snap.feasibleMinStatus !== "EXACT";
    if (!partial) return { applicable: false, assertions: 0, ok: true };
    const checks = [];
    checks.push(["fs<->accepted", (ev.snap.feasibilityState === "PROVEN_FEASIBLE") === (p.acceptedInterpretations > 0)]);
    checks.push(["opt", ev.snap.optimizationState === (ev.snap.feasibleMinStatus === "EXACT" ? "EXACT" : (p.acceptedInterpretations > 0 ? "PARTIAL" : "NOT_RUN"))]);
    checks.push(["exactNeedsComplete", ev.snap.feasibleMinStatus !== "EXACT" || p.interpretationCountsState === "COMPLETE"]);
    checks.push(["maxNeedsExactMin", ev.snap.feasibleMaximumStatus !== "EXACT" || (ev.snap.feasibleMinStatus === "EXACT" && ev.snap.maxProof.maximumSearchComplete === true)]);
    checks.push(["notEstablishedNoDefinite", ev.snap.feasibilityState === "PROVEN_FEASIBLE" || ev.snap.fundingComparison === "UNKNOWN"]);
    if (ev.snap.feasibleMinStatus !== "EXACT") {
      const exp = verdictExpectedNonExact(ev.snap, ev.model, ctx.funding);
      checks.push(["verdict", ev.snap.fundingComparison === exp.verdict && ev.snap.fundingComparisonBasis === exp.basis]);
    }
    const bad = checks.filter(([, ok]) => !ok).map(([k]) => k);
    return { applicable: true, assertions: checks.length, ...FA(bad.length === 0, { bad, fs: ev.snap.feasibilityState, minS: ev.snap.feasibleMinStatus, fc: ev.snap.fundingComparison, basis: ev.snap.fundingComparisonBasis, acc: p.acceptedInterpretations, ic: p.interpretationCountsState }) };
  },
};

/* ───────────── P07~P10: 업무 판정 계약·경계 ───────────── */
function exactComplete(ev) {
  return ev.snap && !ev.error && ev.totals.safe && ev.joint.feasible && ev.snap.feasibleMinStatus === "EXACT"
    && ev.snap.feasibleMaximumStatus === "EXACT" && ev.snap.minProof.interpretationCountsState === "COMPLETE";
}
function verdictProperty(ctx, target) {
  const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
  if (!exactComplete(ev)) return { applicable: false, assertions: 0, ok: true };
  const oracle = exactFundingOracle(ev.totals.totalMin, ev.totals.totalMax, ctx.funding);
  const okVerdict = (ev.snap.fundingComparison === target) === (oracle === target);
  const okBasis = ev.snap.fundingComparison !== target || ev.snap.fundingComparisonBasis === EXACT_BASIS[target];
  return { applicable: true, assertions: 2, ...FA(okVerdict && okBasis, { product: ev.snap.fundingComparison, basis: ev.snap.fundingComparisonBasis, oracle, funding: ctx.funding, min: ev.totals.totalMin, max: ev.totals.totalMax }) };
}
export const P07 = { id: "FV02-P07", name: "최대 이하 판정(WITHIN)", strategy: "boundary", run(ctx) { return verdictProperty(ctx, "WITHIN"); } };
export const P08 = { id: "FV02-P08", name: "최소 초과 판정(DEFINITE_EXCESS)", strategy: "boundary", run(ctx) { return verdictProperty(ctx, "DEFINITE_EXCESS"); } };
export const P09 = { id: "FV02-P09", name: "범위 내 조달액(POSSIBLE_EXCESS 계약)", strategy: "boundary", run(ctx) { return verdictProperty(ctx, "POSSIBLE_EXCESS"); } };

export const P10 = {
  id: "FV02-P10", name: "±1원 경계(비교 연산 정확)", strategy: "none",
  run(ctx) {
    const base = probe(ctx.shared, ctx.extracted, AMOUNT_POOL[0], ctx.options);
    if (!base.snap || base.error || base.joint.tooLarge || !base.joint.feasible || !base.totals.safe) return { applicable: false, assertions: 0, ok: true };
    const bs = boundaryFundingAmounts(base.totals.totalMin, base.totals.totalMax);
    const expectSet = new Set(bs);
    for (const baseVal of [base.totals.totalMin, base.totals.totalMax]) {
      for (const d of [-1, 0, 1]) if (baseVal + d > 0) expectSet.add(baseVal + d);
    }
    const violations = [];
    let assertions = 0;
    if (bs.length !== expectSet.size) violations.push(`boundary set ${JSON.stringify(bs)} != expected ${JSON.stringify([...expectSet].sort((a, b) => a - b))}`);
    for (const funding of bs) {
      const ev = probe(ctx.shared, ctx.extracted, funding, ctx.options);
      assertions += 1;
      const oracle = exactFundingOracle(base.totals.totalMin, base.totals.totalMax, funding);
      if (!ev.snap) {
        // 경고 미발행은 "초과 아님"을 뜻한다 — 기준 판정이 WITHIN 일 때만 허용
        if (ev.error || oracle !== "WITHIN" || ev.assessment?.state !== "CONSISTENT" || (ev.assessment?.warnings?.length ?? 0) !== 0) violations.push({ funding, reason: "no snapshot", oracle, error: ev.error, state: ev.assessment?.state });
        continue;
      }
      if (!exactComplete(ev)) { violations.push({ funding, reason: "not exact complete", oracle }); continue; }
      if (ev.snap.ownershipEvidenceStatus !== undefined && ev.snap.ownershipEvidenceStatus !== null && ev.snap.ownershipEvidenceStatus !== "PROVEN" ) { /* conflict inputs carry warning even within */ }
      if (ev.snap.fundingComparison !== oracle) violations.push({ funding, product: ev.snap.fundingComparison, oracle });
      else if (ev.snap.fundingComparisonBasis !== EXACT_BASIS[oracle]) violations.push({ funding, basis: ev.snap.fundingComparisonBasis, oracle });
    }
    return { applicable: true, assertions: assertions + 1, ...FA(violations.length === 0, { violations: violations.slice(0, 4), min: base.totals.totalMin, max: base.totals.totalMax, boundary: bs }) };
  },
};

/* ───────────── P11: 비율 독립 산술 기준 ───────────── */
export const P11 = {
  id: "FV02-P11", name: "비율 계산(정수·유리수 독립 기준 일치)", strategy: "boundary",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error || !(ctx.funding > 0)) return { applicable: false, assertions: 0, ok: true };
    const s = ev.snap; const funding = ctx.funding; const bad = []; let assertions = 0;
    const checkTenths = (label, productValue, expectedTenths) => {
      assertions += 1;
      const p = productRatioTenths(productValue);
      if (p === null || p !== expectedTenths) bad.push({ label, product: productValue, expected: Number(expectedTenths) / 10 });
    };
    // derivedRatioPercent — 보수적 하한 기준
    assertions += 1;
    if (typeof s.derivedRatioPercent !== "number" || s.derivedRatioPercentKind !== "CONSERVATIVE_LOWER_BOUND_ESTIMATE") {
      bad.push({ label: "derived", value: s.derivedRatioPercent, kind: s.derivedRatioPercentKind });
    } else checkTenths("derived", s.derivedRatioPercent, percentTenthsHalfUp(BigInt(s.totalInvestmentAmount ?? s.conservativeLowerBound), BigInt(funding)));
    // 최소 비율
    if (s.feasibleMinStatus === "EXACT") {
      assertions += 1;
      if (s.feasibleMinRatioKind !== "EXACT_FEASIBLE_MIN") bad.push({ label: "minKind", value: s.feasibleMinRatioKind });
      else checkTenths("min", s.feasibleMinRatioPercent, percentTenthsHalfUp(BigInt(s.possibleTotalMin), BigInt(funding)));
    } else {
      assertions += 1;
      if (s.feasibleMinRatioKind !== "UNCONFIRMED_CONSERVATIVE_ONLY" || s.feasibleMinRatioPercent !== null) bad.push({ label: "minUnconfirmed", kind: s.feasibleMinRatioKind, value: s.feasibleMinRatioPercent });
    }
    // 최대 비율
    if (s.feasibleMaximumStatus === "EXACT") {
      assertions += 2;
      if (s.possibleMaxRatioPercentKind !== "EXACT_FEASIBLE_MAXIMUM") bad.push({ label: "maxKind", value: s.possibleMaxRatioPercentKind });
      else {
        checkTenths("max.feasibleMax", s.feasibleMaximumRatioPercent, percentTenthsHalfUp(BigInt(s.feasibleMaximum), BigInt(funding)));
        checkTenths("max.possible", s.possibleMaxRatioPercent, percentTenthsHalfUp(BigInt(s.feasibleMaximum), BigInt(funding)));
      }
      if (typeof s.relaxedUpperBound === "number") checkTenths("max.relaxed", s.relaxedUpperBoundRatioPercent, percentTenthsHalfUp(BigInt(s.relaxedUpperBound), BigInt(funding)));
    } else if (s.feasibleMaximumStatus === "RELAXED_UPPER_BOUND") {
      assertions += 2;
      if (s.possibleMaxRatioPercentKind !== "RELAXED_UPPER_BOUND_ESTIMATE") bad.push({ label: "relaxedKind", value: s.possibleMaxRatioPercentKind });
      if (s.feasibleMaximumRatioPercent !== null) bad.push({ label: "relaxedFeasibleMaxNull", value: s.feasibleMaximumRatioPercent });
      if (typeof s.relaxedUpperBound === "number") {
        checkTenths("relaxed.ub", s.relaxedUpperBoundRatioPercent, percentTenthsHalfUp(BigInt(s.relaxedUpperBound), BigInt(funding)));
        checkTenths("relaxed.possible", s.possibleMaxRatioPercent, percentTenthsHalfUp(BigInt(s.relaxedUpperBound), BigInt(funding)));
      }
      if (!String(s.detail).includes("실현 가능한 최대 비율 미확정") || !String(s.detail).includes("행 합산 상한(완화) 비율")) bad.push({ label: "relaxedDetail" });
    } else if (s.feasibleMaximumStatus === "UNCONFIRMED") {
      assertions += 1;
      if (s.possibleMaxRatioPercentKind !== null || s.possibleMaxRatioPercent !== null || s.feasibleMaximumRatioPercent !== null || s.relaxedUpperBoundRatioPercent !== null) bad.push({ label: "unconfirmedRatioNotNull" });
      if (!String(s.detail).includes("실현 가능한 최대 비율 미확정") || String(s.detail).includes("행 합산 상한(완화) 비율")) bad.push({ label: "unconfirmedDetail" });
    } else { assertions += 1; bad.push({ label: "unknownMaxStatus", value: s.feasibleMaximumStatus }); }
    assertions += 1;
    if (/가능한 최대 비율 [0-9]/.test(String(s.detail)) !== (s.feasibleMaximumStatus === "EXACT")) bad.push({ label: "detailLabelMismatch" });
    return { applicable: true, assertions, ...FA(bad.length === 0, { bad: bad.slice(0, 5), funding }) };
  },
};

/* ───────────── P12/P13: 경고 의무·불필요 경고 ───────────── */
export const P12 = {
  id: "FV02-P12", name: "경고 존재 의무(필수 경고 누락 0)", strategy: "forceWarn",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.expected || ev.error) return { applicable: false, assertions: 0, ok: true };
    const expected = ev.expected;
    if (expected.codes.length === 0) return { applicable: false, assertions: 0, ok: true };
    const codes = ev.assessment ? ev.assessment.warnings.map((w) => w.code) : [];
    const bad = [];
    const indCount = codes.filter((c) => c === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING").length;
    if (indCount !== (expected.individualExceeds ?? 0)) bad.push({ individualCount: indCount, expected: expected.individualExceeds });
    if (expected.primary === "OVERLAP") { if (!codes.includes("UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP")) bad.push({ missing: "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP" }); }
    if (expected.primary === "TOTAL") { if (!codes.includes("TOTAL_INVESTMENT_EXCEEDS_FUNDING")) bad.push({ missing: "TOTAL_INVESTMENT_EXCEEDS_FUNDING" }); }
    if (expected.primary === "UNSAFE") { if (!codes.includes("UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT")) bad.push({ missing: "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT" }); }
    return { applicable: true, assertions: Math.max(1, expected.codes.length), ...FA(bad.length === 0, { bad, codes, expectedCodes: expected.codes }) };
  },
};

export const P13 = {
  id: "FV02-P13", name: "불필요 경고 방지(정상 대조군 유지)", strategy: "mixed",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap && !(ev.assessment && ev.assessment.warnings.length === 0)) return { applicable: false, assertions: 0, ok: true };
    const expected = ev.expected;
    const codes = ev.snap ? [...ev.snap.warningCodes].sort() : [];
    const expectedSorted = [...expected.codes].sort();
    const bad = [];
    if (JSON.stringify(codes) !== JSON.stringify(expectedSorted)) bad.push({ codes, expected: expectedSorted });
    if (expected.codes.length === 0) {
      if (!ev.assessment || ev.assessment.warnings.length !== 0 || ev.assessment.state !== "CONSISTENT") bad.push({ clean: true, state: ev.assessment?.state, warnings: ev.assessment?.warnings?.length });
    } else {
      const stateExpect = expected.codes.some((c) => c === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING" || c === "TOTAL_INVESTMENT_EXCEEDS_FUNDING") ? "CONFLICT" : "UNVERIFIED_SCOPE";
      if (ev.assessment.state !== stateExpect) bad.push({ state: ev.assessment.state, stateExpect });
    }
    return { applicable: true, assertions: 1, clean: expected.codes.length === 0, ...FA(bad.length === 0, { bad, codes, expected: expectedSorted, funding: ctx.funding }) };
  },
};

/* ───────────── P14~P16: HELD·정상값 보존·0원/미기재 ───────────── */
function unitSummaryMatches(snap, assessment, model, bad) {
  const summary = assessment.ownershipAmountSummary;
  if (!summary) { bad.push("no ownershipAmountSummary"); return; }
  if (summary.units.length !== model.units.length) bad.push({ unitsLen: summary.units.length, model: model.units.length });
  for (const u of model.units) {
    const got = summary.units.find((x) => x.unitKey === u.unitKey);
    if (!got) { bad.push({ missingUnit: u.unitKey }); continue; }
    if (JSON.stringify(got.explicitAmounts) !== JSON.stringify(u.explicitAmounts)) bad.push({ unit: u.unitKey, explicitAmounts: got.explicitAmounts, expected: u.explicitAmounts });
    if (got.zeroAmountClaims !== u.zeroCount) bad.push({ unit: u.unitKey, zeroAmountClaims: got.zeroAmountClaims, expected: u.zeroCount });
    if (got.missingAmountRows !== u.missingCount) bad.push({ unit: u.unitKey, missingAmountRows: got.missingAmountRows, expected: u.missingCount });
    if (got.heldAmountRows !== u.heldCount) bad.push({ unit: u.unitKey, heldAmountRows: got.heldAmountRows, expected: u.heldCount });
    if (got.amountConflict !== (u.explicitAmounts.length > 1)) bad.push({ unit: u.unitKey, amountConflict: got.amountConflict });
    if (got.zeroPositiveConflict !== (u.explicitAmounts.includes(0) && u.positiveAmounts.length > 0)) bad.push({ unit: u.unitKey, zeroPositiveConflict: got.zeroPositiveConflict });
  }
  if (summary.unresolved.zeroAmountRows !== model.unresolvedZeroCount) bad.push({ zeroAmountRows: summary.unresolved.zeroAmountRows, expected: model.unresolvedZeroCount });
  if (summary.unresolved.missingOrHeldRows !== model.unresolvedMissingOrHeldCount) bad.push({ missingOrHeldRows: summary.unresolved.missingOrHeldRows, expected: model.unresolvedMissingOrHeldCount });
}

export const P14 = {
  id: "FV02-P14", name: "HELD 누수 금지(확정값 혼입 0)", strategy: "forceWarn",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error) return { applicable: false, assertions: 0, ok: true };
    if (!(ev.model.jointRowsHeld.length > 0 || ev.model.individualHeldRows.length > 0)) return { applicable: false, assertions: 0, ok: true };
    const bad = [];
    if (ev.model.heldUnitCount > 0) {
      // 모호 사유 코드는 양수 행이 있는 OVERLAP 경고에서만 산출된다(양수 행 0이면 근거 충돌 보충 경고만 나오고 보류 코드는 없음 — 계약 확인).
      const hasPositiveRows = ev.model.jointPositiveRowCount + ev.model.individualPositiveRows.length > 0;
      if (hasPositiveRows && ev.snap.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP" && !ev.snap.ownershipAmbiguityCodes.includes("JOINT_UNIT_AMOUNT_HELD")) bad.push({ missingAmbiguity: "JOINT_UNIT_AMOUNT_HELD", codes: ev.snap.ownershipAmbiguityCodes });
      unitSummaryMatches(ev.snap, ev.assessment, ev.model, bad);
    }
    // HELD 후보 금액은 어떤 단위 explicitAmounts 에도 들어가면 안 된다(요약 대조에서 이미 확인) + 합계 불변
    if (ev.totals.safe && ev.joint.feasible) {
      if (ev.snap.feasibleMinStatus === "EXACT" && ev.snap.possibleTotalMin !== ev.totals.totalMin) bad.push({ min: ev.snap.possibleTotalMin, oracle: ev.totals.totalMin });
      if (ev.snap.feasibleMaximumStatus === "EXACT" && ev.snap.feasibleMaximum !== ev.totals.totalMax) bad.push({ max: ev.snap.feasibleMaximum, oracle: ev.totals.totalMax });
    }
    if ((ev.model.jointPositiveRowCount > 0 || ev.model.jointConflictRowCount > 0) && ev.snap.ownershipEvidenceStatus !== ev.model.ownershipEvidenceStatus) bad.push({ evidenceStatus: ev.snap.ownershipEvidenceStatus, expected: ev.model.ownershipEvidenceStatus });
    return { applicable: true, assertions: 2 + ev.model.units.length, ...FA(bad.length === 0, { bad: bad.slice(0, 5) }) };
  },
};

export const P15 = {
  id: "FV02-P15", name: "정상값 보존(무관한 정상값 손실 0)", strategy: "forceWarn",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error) return { applicable: false, assertions: 0, ok: true };
    const anomaly = ev.model.heldUnitCount > 0 || ev.model.jointConflictRowCount > 0 || ev.model.jointRowsWithExplicitZero.length > 0 || ev.model.individualHeldRows.length > 0 || ev.model.individualZeroRows.length > 0;
    if (!anomaly) return { applicable: false, assertions: 0, ok: true };
    if (!(ev.totals.safe && ev.joint.feasible && (ev.totals.totalMin > 0 || ev.totals.totalMax > 0))) return { applicable: false, assertions: 0, ok: true };
    const bad = [];
    if (ev.snap.feasibleMinStatus !== "EXACT" || ev.snap.possibleTotalMin !== ev.totals.totalMin) bad.push({ min: ev.snap.possibleTotalMin, minS: ev.snap.feasibleMinStatus, oracle: ev.totals.totalMin });
    if (ev.snap.feasibleMaximumStatus !== "EXACT" || ev.snap.feasibleMaximum !== ev.totals.totalMax) bad.push({ max: ev.snap.feasibleMaximum, maxS: ev.snap.feasibleMaximumStatus, oracle: ev.totals.totalMax });
    if (!(ev.model.individualPositiveSum > 0) && ev.model.individualPositiveSum !== undefined && ev.model.individualPositiveRows.length === 0 && ev.snap.possibleTotalMin !== ev.totals.totalMin) bad.push("individual sum lost");
    return { applicable: true, assertions: 2, ...FA(bad.length === 0, { bad, oracle: { min: ev.totals.totalMin, max: ev.totals.totalMax } }) };
  },
};

export const P16 = {
  id: "FV02-P16", name: "0원과 미기재 분리(계약 준수)", strategy: "forceWarn",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error) return { applicable: false, assertions: 0, ok: true };
    const has = ev.model.jointRowsWithExplicitZero.length > 0 || ev.model.jointRowsMissing.length > 0 || ev.model.individualZeroRows.length > 0 || ev.model.individualMissingRows.length > 0;
    if (!has) return { applicable: false, assertions: 0, ok: true };
    const bad = [];
    unitSummaryMatches(ev.snap, ev.assessment, ev.model, bad);
    const zeroPositiveUnits = ev.model.units.filter((u) => u.explicitAmounts.includes(0) && u.positiveAmounts.length > 0);
    if (zeroPositiveUnits.length > 0) {
      if (!ev.snap.ownershipAmbiguityCodes.includes("EXPLICIT_ZERO_VS_POSITIVE_CONFLICT")) bad.push({ missingAmbiguity: "EXPLICIT_ZERO_VS_POSITIVE_CONFLICT" });
      if (ev.model.ownershipEvidenceStatus !== "CONFLICT") bad.push({ evidenceStatusModel: ev.model.ownershipEvidenceStatus });
    }
    if (ev.totals.safe && ev.joint.feasible) {
      if (ev.snap.feasibleMinStatus === "EXACT" && ev.snap.possibleTotalMin !== ev.totals.totalMin) bad.push({ min: ev.snap.possibleTotalMin, oracle: ev.totals.totalMin });
      if (ev.snap.feasibleMaximumStatus === "EXACT" && ev.snap.feasibleMaximum !== ev.totals.totalMax) bad.push({ max: ev.snap.feasibleMaximum, oracle: ev.totals.totalMax });
    }
    return { applicable: true, assertions: 3 + ev.model.units.length, ...FA(bad.length === 0, { bad: bad.slice(0, 5) }) };
  },
};

/* ───────────── P17~P20: 혼합·신원·금액 분리·다중성 ───────────── */
export const P17 = {
  id: "FV02-P17", name: "개별·공동 혼합(중복·누락 0)", strategy: "boundary",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error || ev.joint.tooLarge) return { applicable: false, assertions: 0, ok: true };
    if (!(ev.model.individualPositiveRows.length > 0 && ev.model.jointPositiveRowCount > 0 && ev.totals.safe && ev.joint.feasible)) return { applicable: false, assertions: 0, ok: true };
    const bad = [];
    if (ev.snap.feasibleMinStatus !== "EXACT" || ev.snap.possibleTotalMin !== ev.totals.totalMin) bad.push({ min: ev.snap.possibleTotalMin, minS: ev.snap.feasibleMinStatus, oracle: ev.totals.totalMin });
    if (ev.snap.feasibleMaximumStatus !== "EXACT" || ev.snap.feasibleMaximum !== ev.totals.totalMax) bad.push({ max: ev.snap.feasibleMaximum, maxS: ev.snap.feasibleMaximumStatus, oracle: ev.totals.totalMax });
    const indWarn = ev.snap.warningCodes.filter((c) => c === "INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING").length;
    const expected = ev.expected.individualExceeds ?? 0;
    if (indWarn !== expected) bad.push({ individualWarnings: indWarn, expected });
    if (ev.model.individualPositiveSum + (ev.joint.min ?? 0) !== ev.totals.totalMin) bad.push("internal oracle sum");
    return { applicable: true, assertions: 3, ...FA(bad.length === 0, { bad, individual: ev.model.individualPositiveSum, jointMin: ev.joint.min, oracle: ev.totals.totalMin }) };
  },
};

export const P18 = {
  id: "FV02-P18", name: "행 식별자 충돌(임의 병합 금지)", strategy: "deterministic",
  run(ctx) {
    const c = ctx.collisionCase;
    const funding = 1 * EOK;
    const ev = probe(ctx.shared, c.extracted, funding, ctx.options);
    if (!ev.snap || ev.error) return { applicable: true, assertions: 1, ...FA(false, { case: c.id, error: ev.error ?? "no snapshot" }) };
    const bad = [];
    if (c.expectAmbiguous) {
      if (ev.snap.minProof.reason !== "AMBIGUOUS_ROW_IDENTITY") bad.push({ reason: ev.snap.minProof.reason });
      if (ev.snap.minProof.interpretationCountsState !== "NOT_RUN") bad.push({ ic: ev.snap.minProof.interpretationCountsState });
      if (ev.snap.feasibleMinStatus !== "CONSERVATIVE_ONLY") bad.push({ minS: ev.snap.feasibleMinStatus });
      if (ev.snap.feasibilityState !== "NOT_ESTABLISHED") bad.push({ fs: ev.snap.feasibilityState });
      if (ev.snap.optimizationState !== "NOT_RUN") bad.push({ opt: ev.snap.optimizationState });
      if (ev.snap.feasibleMaximumStatus !== "RELAXED_UPPER_BOUND") bad.push({ maxS: ev.snap.feasibleMaximumStatus });
      if (ev.snap.fundingComparison !== "UNKNOWN") bad.push({ fc: ev.snap.fundingComparison });
      if (!ev.snap.ownershipAmbiguityCodes.includes("OWNERSHIP_ASSIGNMENT_AMBIGUOUS_ROW_IDENTITY")) bad.push({ amb: ev.snap.ownershipAmbiguityCodes });
      if (ev.snap.minProof.acceptedInterpretations !== 0) bad.push({ acc: ev.snap.minProof.acceptedInterpretations });
    } else {
      if (!(ev.totals.safe && ev.joint.feasible)) bad.push("oracle not feasible");
      else {
        if (ev.snap.feasibleMinStatus !== "EXACT" || ev.snap.possibleTotalMin !== ev.totals.totalMin) bad.push({ min: ev.snap.possibleTotalMin, minS: ev.snap.feasibleMinStatus, oracle: ev.totals.totalMin });
        if (ev.snap.feasibleMaximumStatus !== "EXACT" || ev.snap.feasibleMaximum !== ev.totals.totalMax) bad.push({ max: ev.snap.feasibleMaximum, maxS: ev.snap.feasibleMaximumStatus, oracle: ev.totals.totalMax });
      }
    }
    return { applicable: true, assertions: 1, ...FA(bad.length === 0, { case: c.id, bad }) };
  },
};

export const P19 = {
  id: "FV02-P19", name: "원본·선택 금액 분리(증거 필드 정확)", strategy: "forceWarn",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error || ev.joint.tooLarge || ev.snap.feasibleMinStatus !== "EXACT") return { applicable: false, assertions: 0, ok: true };
    const proof = ev.snap.minProof;
    if (proof.assignmentByRow.length === 0) return { applicable: false, assertions: 0, ok: true };
    const w = verifyFinancialWitness({ model: ev.model, proof, kind: "MIN", productTotal: ev.snap.possibleTotalMin });
    const w08 = w.violations.filter((v) => v.rule === "W08");
    // 금액 충돌 단위에서 실제 선택 금액과 다른 주장 행은 CONFLICTING_ALTERNATIVE 이어야 한다
    const selected = new Map(proof.selectedUnitAmounts.map((u) => [u.unitKey, u.amount]));
    let expectedDifferent = 0;
    for (const u of ev.model.units) {
      if (u.explicitAmounts.length <= 1) continue;
      const chosen = selected.get(u.unitKey);
      if (chosen === undefined) continue;
      for (const idx of u.rows) {
        const row = ev.model.jointRows.find((r) => r.index === idx);
        if (row.explicit !== null && row.explicit !== chosen) expectedDifferent += 1;
      }
    }
    const gotDifferent = proof.assignmentByRow.filter((r) => r.evidenceState === "CONFLICTING_ALTERNATIVE").length;
    const bad = [...w08];
    if (gotDifferent !== expectedDifferent) bad.push({ conflictingAlternative: gotDifferent, expected: expectedDifferent });
    // 원본 금액이 선택 금액으로 덮어쓰이지 않았는지(원문 금액 보존 행 수)
    const observedSelected = proof.assignmentByRow.filter((r) => r.evidenceState === "OBSERVED_AND_SELECTED").length;
    if (observedSelected + gotDifferent + proof.assignmentByRow.filter((r) => r.evidenceState === "UNIT_ASSIGNED_AMOUNT_UNOBSERVED" || r.evidenceState === "CANDIDATE_ASSIGNMENT" || r.evidenceState === "UNCONSTRAINED_ASSIGNMENT").length !== proof.assignmentByRow.length) {
      bad.push("unknown evidenceState in assignment rows");
    }
    return { applicable: true, assertions: proof.assignmentByRow.length + 2, ...FA(bad.length === 0, { bad: bad.slice(0, 5) }) };
  },
};

export const P20 = {
  id: "FV02-P20", name: "동일 자유 금액 다중성(가상 키 중복 금지)", strategy: "forceWarn",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error || ev.joint.tooLarge) return { applicable: false, assertions: 0, ok: true };
    const freeRows = ev.model.unresolvedRows.filter((r) => r.keys === null);
    if (freeRows.length < 2) return { applicable: false, assertions: 0, ok: true };
    const bad = [];
    const checkKind = (kind) => {
      const proof = kind === "MIN" ? ev.snap.minProof : ev.snap.maxProof;
      const status = kind === "MIN" ? proof.feasibleMinStatus : proof.feasibleMaximumStatus;
      if (status !== "EXACT") return;
      const total = kind === "MIN" ? ev.snap.possibleTotalMin : ev.snap.feasibleMaximum;
      const w = verifyFinancialWitness({ model: ev.model, proof, kind, productTotal: total });
      for (const v of w.violations) bad.push({ kind, rule: v.rule, detail: v.detail });
      const sel = proof.selectedUnitAmounts;
      const keys = sel.map((u) => u.unitKey);
      if (new Set(keys).size !== keys.length) bad.push({ kind, dupSelected: keys });
      const selSet = new Set(keys);
      for (const a of proof.assignmentByRow) if (!selSet.has(a.unitKey)) bad.push({ kind, danglingRef: a.unitKey });
      const virtuals = sel.filter((u) => String(u.unitKey).startsWith("unconstrained"));
      if (kind === "MAX") {
        if (virtuals.length !== freeRows.length) bad.push({ kind, virtuals: virtuals.length, freeRows: freeRows.length });
        const freeAssigned = proof.assignmentByRow.filter((a) => freeRows.some((r) => r.rowRef === a.rowRef));
        if (new Set(freeAssigned.map((a) => a.unitKey)).size !== freeRows.length) bad.push({ kind, detail: "free rows do not each own a distinct virtual key" });
      } else {
        const distinctFree = [...new Set(freeRows.map((r) => r.amount))].sort((a, b) => a - b);
        const selectedAmountSet = new Set(sel.filter((u) => !String(u.unitKey).startsWith("unconstrained:")).map((u) => u.amount));
        const uncovered = distinctFree.filter((a) => !selectedAmountSet.has(a));
        const virtualMin = virtuals.filter((u) => String(u.unitKey).startsWith("unconstrained:"));
        if (virtualMin.length !== uncovered.length) bad.push({ kind, virtualMin: virtualMin.length, uncovered: uncovered.length });
      }
    };
    checkKind("MIN"); checkKind("MAX");
    return { applicable: true, assertions: 2, ...FA(bad.length === 0, { bad: bad.slice(0, 5) }) };
  },
};

/* ───────────── P21: 순열 불변(업무 + 증거 계약) ───────────── */
function shuffleWithSeed(items, seed) {
  const arr = [...items];
  let s = (seed >>> 0) || 1;
  const next = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  for (let i = arr.length - 1; i > 0; i -= 1) {
    const j = Math.floor(next() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}
export function permuteExtracted(extracted, seed) {
  return {
    ...extracted,
    recipientDetails: shuffleWithSeed(extracted.recipientDetails, seed),
    amountCandidates: shuffleWithSeed(extracted.amountCandidates ?? [], seed ^ 0x9e3779b9),
  };
}
export function canonicalizeAssignments(rows) {
  return (rows ?? []).map((r) => ({
    rowRef: r.rowRef, rawRowAmount: r.rawRowAmount, selectedInterpretationAmount: r.selectedInterpretationAmount,
    unitKeyCanonical: typeof r.unitKey === "string" ? r.unitKey.replace(/^unconstrained-max:(\d+)#\d+$/, "unconstrained-max:$1") : r.unitKey,
    basis: r.basis, evidenceState: r.evidenceState, amountAgreement: r.amountAgreement,
  })).sort((a, b) => JSON.stringify(a) < JSON.stringify(b) ? -1 : JSON.stringify(a) > JSON.stringify(b) ? 1 : 0);
}
const BUSINESS_FIELDS = [
  "possibleTotalMin", "feasibleMinStatus", "feasibleMaximum", "feasibleMaximumStatus",
  "conservativeLowerBound", "possibleTotalMax", "relaxedUpperBound", "fundingComparison", "fundingComparisonBasis",
  "feasibilityState", "optimizationState", "ownershipEvidenceStatus", "derivedRatioPercent", "feasibleMinRatioPercent",
  "possibleMaxRatioPercent", "possibleMaxRatioPercentKind", "feasibleMaximumRatioPercent", "relaxedUpperBoundRatioPercent",
];

export const P21 = {
  id: "FV02-P21", name: "순열 불변(업무 및 증거 계약 충족)", strategy: "forceWarn",
  run(ctx) {
    const ev = probe(ctx.shared, ctx.extracted, ctx.funding, ctx.options);
    if (!ev.snap || ev.error) return { applicable: false, assertions: 0, ok: true };
    const permuted = permuteExtracted(ctx.extracted, ctx.permSeed);
    const evB = probe(ctx.shared, permuted, ctx.funding, ctx.options);
    if (!evB.snap || evB.error) return { applicable: true, assertions: 1, ...FA(false, { permError: evB.error ?? "no snapshot B" }) };
    const bad = [];
    for (const f of BUSINESS_FIELDS) if (JSON.stringify(ev.snap[f]) !== JSON.stringify(evB.snap[f])) bad.push({ field: f, a: ev.snap[f], b: evB.snap[f] });
    if (JSON.stringify([...ev.snap.ownershipAmbiguityCodes].sort()) !== JSON.stringify([...evB.snap.ownershipAmbiguityCodes].sort())) bad.push({ field: "ownershipAmbiguityCodes" });
    // 증거 계약: 두 순서 모두에서 독립 검증 통과 + 정규화 배정 동일
    for (const [tag, evx] of [["A", ev], ["B", evB]]) {
      if (evx.snap.feasibleMinStatus === "EXACT") {
        const w = verifyFinancialWitness({ model: evx.model, proof: evx.snap.minProof, kind: "MIN", productTotal: evx.snap.possibleTotalMin });
        if (!w.ok) bad.push({ witnessMin: tag, v: w.violations.slice(0, 2) });
      }
      if (evx.snap.feasibleMaximumStatus === "EXACT") {
        const w = verifyFinancialWitness({ model: evx.model, proof: evx.snap.maxProof, kind: "MAX", productTotal: evx.snap.feasibleMaximum });
        if (!w.ok) bad.push({ witnessMax: tag, v: w.violations.slice(0, 2) });
      }
    }
    const ca = canonicalizeAssignments(ev.snap.minProof?.assignmentByRow);
    const cb = canonicalizeAssignments(evB.snap.minProof?.assignmentByRow);
    if (JSON.stringify(ca) !== JSON.stringify(cb)) bad.push({ minAssignmentCanonicalDiff: true });
    const ma = canonicalizeAssignments(ev.snap.maxProof?.assignmentByRow);
    const mb = canonicalizeAssignments(evB.snap.maxProof?.assignmentByRow);
    if (JSON.stringify(ma) !== JSON.stringify(mb)) bad.push({ maxAssignmentCanonicalDiff: true });
    // 원본 P4b(가상 키 #index 포함 완전 비교) — FV01-NEW-01 관찰 보존(합격 기준 아님, 기록만)
    const rawEqualMin = JSON.stringify(ev.snap.minProof?.assignmentByRow ?? []) === JSON.stringify(evB.snap.minProof?.assignmentByRow ?? []);
    const rawEqualMax = JSON.stringify(ev.snap.maxProof?.assignmentByRow ?? []) === JSON.stringify(evB.snap.maxProof?.assignmentByRow ?? []);
    return { applicable: true, assertions: 4 + BUSINESS_FIELDS.length, p4bRawEqual: rawEqualMin && rawEqualMax, ...FA(bad.length === 0, { bad: bad.slice(0, 5) }) };
  },
};
