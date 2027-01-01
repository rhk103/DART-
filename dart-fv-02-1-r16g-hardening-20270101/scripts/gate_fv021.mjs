/**
 * DART-FV-02.1 — 상위 게이트·판정 계층 보강 (외부 감사 DART-FV-02-EXT-AUDIT-001 EXT-FV02-01~08 교정)
 *
 * 이 파일은 FV-02 `gate_fv02.mjs` 를 대체하지 않고 별도 판본으로 보강한다(원본 무수정).
 *  · EXT-FV02-01: 필수 속성 P01~P24 목록·ID 유일성·전수성 + 결정적 세부 시험 목록을 계약에서 고정해 검증.
 *  · EXT-FV02-02: 필수 수치 필드 존재·safe integer·음수 금지·합계 관계(generated=applicable+skipped, asserted≥applicable, failed=0) 검증.
 *  · EXT-FV02-03: 하위 PASS 문자열을 신뢰하지 않고, ENUM-A/B 전체 공간·변이 ID별 상세·회귀·Z3 개별 결과에서 독립 재집계.
 *  · EXT-FV02-04: 결과 파일의 runIdentity(runId·후보 tree·실제 번들 지문·계약·입력 코퍼스)를 최종 판정까지 관통 결박.
 *  · EXT-FV02-05: 변이 검출(KILLED)과 검증기 예외·생성기 예외·미적용·기준선 실패를 분리(classifyMutant 참조 구현).
 *  · EXT-FV02-06: ENUM-B 산술 표현 불가와 실현 불가능 경로 분리(classifyEnumBBranch).
 *  · EXT-FV02-08: 자원 지표의 측정 대상 명시(aggregator 는 이 함수들을 통해 parts 를 재계산).
 *
 * 상태 우선순위: BLOCKED > ERROR > FAIL > INCOMPLETE > PASS
 */
import { existsSync } from "node:fs";

export const STATUS = {
  PASS: "PASS",
  FAIL: "FAIL",
  INCOMPLETE: "INCOMPLETE",
  ERROR: "ERROR",
  UNKNOWN: "UNKNOWN",
  EXPECTED_FAILURE_VERIFIED: "EXPECTED_FAILURE_VERIFIED",
  BLOCKED: "BLOCKED",
  BLOCKED_FINGERPRINT_MISMATCH: "BLOCKED_FINGERPRINT_MISMATCH",
};
const PRECEDENCE = ["BLOCKED", "BLOCKED_FINGERPRINT_MISMATCH", "ERROR", "FAIL", "INCOMPLETE", "UNKNOWN", "PASS"];

export class GateError extends Error {
  constructor(code, message) { super(message ?? code); this.code = code; }
}

export const isNonNegInt = (v) => typeof v === "number" && Number.isSafeInteger(v) && v >= 0;
const isNonEmptyStr = (v) => typeof v === "string" && v.length > 0;
const prob = (status, code, detail) => ({ status, code, detail: detail ?? null });

export function summarizeProblems(problems) {
  if (!problems || problems.length === 0) return STATUS.PASS;
  let best = "PASS";
  for (const p of problems) {
    const rank = PRECEDENCE.indexOf(p.status);
    const bestRank = PRECEDENCE.indexOf(best);
    if (rank !== -1 && (bestRank === -1 || rank < bestRank)) best = p.status;
  }
  return best === "BLOCKED_FINGERPRINT_MISMATCH" ? "BLOCKED" : best;
}

/* ───────────────────────── 공통 검증기 (EXT-FV02-02 참조 구현) ───────────────────────── */

export function requireNonNegativeInt(obj, key, owner) {
  if (!obj || !Object.hasOwn(obj, key)) return { ok: false, problem: prob(STATUS.INCOMPLETE, `MISSING_FIELD:${owner}.${key}`) };
  const value = obj[key];
  if (!isNonNegInt(value)) return { ok: false, problem: prob(STATUS.ERROR, `INVALID_COUNT:${owner}.${key}`, { value }) };
  return { ok: true, value };
}

function checkIntFields(obj, keys, owner, problems) {
  const valid = {};
  for (const key of keys) {
    const r = requireNonNegativeInt(obj, key, owner);
    if (!r.ok) { problems.push(r.problem); valid[key] = false; } else valid[key] = r.value;
  }
  return valid;
}

/* ───────────────────────── FV-02 호환 소형 게이트(M22/M23/M25/M26/M27/M28 회귀용) ───────────────────────── */

export function validateCompletedRun(result, requested) {
  if (!result) throw new GateError("MISSING_TEST_RESULT");
  if (result.failed !== false) throw new GateError("PROPERTY_FAILED");
  if (!Number.isSafeInteger(result.numRuns) || result.numRuns !== requested || requested <= 0) throw new GateError("INCOMPLETE_TEST_RUN");
  if (result.interrupted === true) throw new GateError("INTERRUPTED_TEST_RUN");
  return true;
}
export function classifyCompletedRun(result, requested) {
  try { validateCompletedRun(result, requested); return STATUS.PASS; } catch (error) {
    if (error instanceof GateError) return error.code === "PROPERTY_FAILED" ? STATUS.FAIL : STATUS.INCOMPLETE;
    return STATUS.ERROR;
  }
}
export function verifyFingerprints(expected, actual) {
  const mismatches = [];
  for (const [key, exp] of Object.entries(expected)) if (actual[key] !== exp) mismatches.push({ key, expected: exp, actual: actual[key] ?? null });
  return { ok: mismatches.length === 0, mismatches, status: mismatches.length === 0 ? STATUS.PASS : "BLOCKED_FINGERPRINT_MISMATCH" };
}
export function detectModelDerivationMismatch(nodeModel, pyModel) {
  const a = JSON.stringify(nodeModel); const b = JSON.stringify(pyModel);
  if (a === b) return { detected: false, equal: true };
  return { detected: true, equal: false, node: nodeModel, python: pyModel };
}
export function checkRequiredFiles(paths) {
  const missing = paths.filter((p) => !existsSync(p));
  return { ok: missing.length === 0, missing, status: missing.length === 0 ? STATUS.PASS : STATUS.INCOMPLETE };
}
export function verifyExpectedFailure(outcome, expected) {
  if (!outcome) return { status: STATUS.INCOMPLETE, reason: "missing outcome" };
  if (outcome.unexpectedException) return { status: STATUS.FAIL, reason: `unrelated exception: ${outcome.unexpectedException}` };
  if (outcome.defectKind !== expected.defectKind) return { status: STATUS.FAIL, reason: `defectKind ${outcome.defectKind} != expected ${expected.defectKind}` };
  if (outcome.detected !== true) return { status: STATUS.FAIL, reason: "expected defect not detected" };
  if (outcome.reproduced !== true) return { status: STATUS.FAIL, reason: "minimal counterexample not reproducible" };
  if (outcome.fixedCandidatePassed !== true) return { status: STATUS.FAIL, reason: "candidate did not pass on same input" };
  return { status: STATUS.EXPECTED_FAILURE_VERIFIED, reason: null };
}

/* ───────────────────────── EXT-FV02-01·02: 속성 게이트 ───────────────────────── */

export function checkPropertyInventory(rows, contract) {
  const problems = [];
  const required = contract.propertySuite.requiredOrder;
  const requiredSet = new Set(required);
  if (!Array.isArray(rows)) return [prob(STATUS.INCOMPLETE, "PROPERTY_RESULTS_MISSING")];
  const seen = new Set();
  for (const row of rows) {
    const id = row?.property;
    if (!requiredSet.has(id)) { problems.push(prob(STATUS.ERROR, `UNKNOWN_PROPERTY:${String(id)}`, { property: id ?? null })); continue; }
    if (seen.has(id)) problems.push(prob(STATUS.INCOMPLETE, `DUPLICATE_PROPERTY:${id}`));
    seen.add(id);
  }
  for (const id of required) if (!seen.has(id)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_PROPERTY:${id}`));
  return problems;
}

export function validatePropertyCounts(row, id, contract) {
  const problems = [];
  const fields = {};
  let allValid = true;
  for (const key of contract.propertySuite.requiredCountFields) {
    const r = requireNonNegativeInt(row, key, id);
    if (!r.ok) { problems.push(r.problem); allValid = false; } else fields[key] = r.value;
  }
  if (row.complete !== true) problems.push(prob(STATUS.INCOMPLETE, `INCOMPLETE_ROW:${id}`));
  if (allValid) {
    if (fields.generated === 0) problems.push(prob(STATUS.INCOMPLETE, `ZERO_GENERATED:${id}`));
    if (fields.generated !== fields.applicable + fields.skipped) problems.push(prob(STATUS.FAIL, `PROPERTY_COUNT_MISMATCH:${id}`, { generated: fields.generated, applicable: fields.applicable, skipped: fields.skipped }));
    if (fields.failed !== 0) problems.push(prob(STATUS.FAIL, `PROPERTY_FAILED:${id}`, { failed: fields.failed }));
    if (fields.applicable > 0 && fields.asserted < fields.applicable) problems.push(prob(STATUS.FAIL, `INSUFFICIENT_ASSERTIONS:${id}`, { applicable: fields.applicable, asserted: fields.asserted }));
    if (fields.applicable === 0 && fields.generated > 0) problems.push(prob(STATUS.INCOMPLETE, `VACUOUS_APPLICABLE_ZERO:${id}`));
  }
  const det = contract.propertySuite.deterministic[id];
  if (det) {
    if (!Array.isArray(row.subcases)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_SUBCASES:${id}`));
    else {
      const ids = row.subcases.map((s) => s?.id);
      const reqSet = new Set(det);
      const seen = new Set();
      for (const sid of ids) {
        if (!reqSet.has(sid)) { problems.push(prob(STATUS.ERROR, `UNKNOWN_SUBCASE:${id}:${String(sid)}`)); continue; }
        if (seen.has(sid)) problems.push(prob(STATUS.INCOMPLETE, `DUPLICATE_SUBCASE:${id}:${sid}`));
        seen.add(sid);
      }
      for (const sid of det) if (!seen.has(sid)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_SUBCASE:${id}:${sid}`));
      for (const s of row.subcases) if (s && s.ok !== true) problems.push(prob(STATUS.FAIL, `SUBCASE_FAILED:${id}:${String(s.id)}`, s.detail ?? null));
      if (allValid && fields.generated !== det.length) problems.push(prob(STATUS.INCOMPLETE, `SUBCASE_COUNT:${id}`, { generated: fields.generated, required: det.length }));
    }
  } else if (contract.propertySuite.generatedKind.includes(id)) {
    if (allValid && fields.generated !== contract.propertySuite.requestedRunsPerProperty) {
      problems.push(prob(STATUS.INCOMPLETE, `RUNS_BELOW_CONTRACT:${id}`, { generated: fields.generated, required: contract.propertySuite.requestedRunsPerProperty }));
    }
  }
  const minClean = contract.propertySuite.cleanControlsMin?.[id];
  if (minClean !== undefined && isNonNegInt(row.cleanControls) && row.cleanControls < minClean) problems.push(prob(STATUS.INCOMPLETE, `CLEAN_CONTROLS_BELOW_CONTRACT:${id}`, { cleanControls: row.cleanControls, required: minClean }));
  if (minClean !== undefined && !isNonNegInt(row.cleanControls)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_FIELD:${id}.cleanControls`));
  return problems;
}

export function evaluatePropertiesGate(props, { contract, bundleShaVerified } = {}) {
  const problems = [];
  if (!props || typeof props !== "object") return { status: STATUS.INCOMPLETE, problems: [prob(STATUS.INCOMPLETE, "MISSING_PROPERTY_RESULT_FILE")], properties: 0 };
  if (bundleShaVerified !== true) problems.push(prob(STATUS.BLOCKED, "BUNDLE_FINGERPRINT_NOT_VERIFIED_FOR_PROPERTY_RESULT"));
  const rows = props.properties;
  problems.push(...checkPropertyInventory(rows, contract));
  const byId = new Map();
  if (Array.isArray(rows)) for (const r of rows) if (r && r.property && !byId.has(r.property)) byId.set(r.property, r);
  const sums = { generated: 0, applicable: 0, asserted: 0, skipped: 0, failed: 0, cleanControls: 0 };
  for (const id of contract.propertySuite.requiredOrder) {
    const row = byId.get(id);
    if (!row) continue;
    problems.push(...validatePropertyCounts(row, id, contract));
    for (const k of Object.keys(sums)) if (isNonNegInt(row[k])) sums[k] += row[k];
  }
  if (props.totals && typeof props.totals === "object") {
    for (const k of Object.keys(sums)) {
      if (!isNonNegInt(props.totals[k])) problems.push(prob(STATUS.INCOMPLETE, `MISSING_FIELD:totals.${k}`));
      else if (props.totals[k] !== sums[k]) problems.push(prob(STATUS.FAIL, `PROPERTY_TOTALS_MISMATCH:${k}`, { declared: props.totals[k], recomputed: sums[k] }));
    }
  } else problems.push(prob(STATUS.INCOMPLETE, "MISSING_FIELD:totals"));
  return { status: summarizeProblems(problems), problems, properties: Array.isArray(rows) ? rows.length : 0, recomputed: sums };
}

/* ───────────────────────── EXT-FV02-02: Z3 게이트(개별 결과 재집계) ───────────────────────── */

export function evaluateZ3Gate(z3, { contract } = {}) {
  const problems = [];
  if (!z3 || typeof z3 !== "object") return { status: STATUS.INCOMPLETE, problems: [prob(STATUS.INCOMPLETE, "MISSING_Z3_RESULT_FILE")] };
  const intFields = ["totalCases", "feasibleCases", "infeasibleCases", "unknownCases", "threeWayMismatchCount", "modelDerivationMismatchCount", "oracleVsSharedMismatches"];
  for (const f of contract.z3Suite.requiredSummaryFields) {
    if (!Object.hasOwn(z3, f)) { if (!intFields.includes(f)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_FIELD:z3.${f}`)); }
  }
  const vals = checkIntFields(z3, intFields, "z3", problems);
  if (!isNonEmptyStr(z3.solvedWith)) problems.push(prob(STATUS.INCOMPLETE, "MISSING_FIELD:z3.solvedWith"));
  else if (z3.solvedWith !== contract.z3Suite.solvedWith) problems.push(prob(STATUS.FAIL, "Z3_SOLVED_WITH_UNEXPECTED", { solvedWith: z3.solvedWith }));

  const results = z3.results;
  if (!Array.isArray(results)) {
    problems.push(prob(STATUS.INCOMPLETE, "MISSING_FIELD:z3.results"));
    return { status: summarizeProblems(problems), problems };
  }
  const recomputed = { feasible: 0, infeasible: 0, unknown: 0, problemCases: 0, perCaseViolations: 0, malformedCases: 0 };
  for (const r of results) {
    if (!r || typeof r !== "object") { recomputed.malformedCases += 1; continue; }
    for (const f of contract.z3Suite.requiredResultFields) if (!Object.hasOwn(r, f)) { recomputed.malformedCases += 1; problems.push(prob(STATUS.INCOMPLETE, `MISSING_RESULT_FIELD:z3.results.${f}`, { id: r.id ?? null })); break; }
    const z = r.z3 ?? {}; const o = r.oracle ?? {};
    if (z.feasible === true) recomputed.feasible += 1; else if (z.feasible === false) recomputed.infeasible += 1; else recomputed.unknown += 1;
    if (Array.isArray(r.problems) && r.problems.length > 0) recomputed.problemCases += 1;
    // 독립 재판정: Z3 ↔ 오라클 정합
    if ((z.status === "sat") !== (o.feasible === true)) recomputed.perCaseViolations += 1;
    else if (o.feasible === true && (z.min !== o.min || z.max !== o.max)) recomputed.perCaseViolations += 1;
    if (z.feasible === null || z.feasible === undefined) recomputed.perCaseViolations += 1;
  }
  if (recomputed.malformedCases > 0) problems.push(prob(STATUS.INCOMPLETE, "Z3_MALFORMED_RESULT_CASES", { malformedCases: recomputed.malformedCases }));
  if (vals.totalCases !== false) {
    if (results.length !== vals.totalCases) problems.push(prob(STATUS.FAIL, "Z3_TOTAL_VS_RESULTS_MISMATCH", { totalCases: vals.totalCases, results: results.length }));
    else if (vals.totalCases < contract.z3Suite.expectedTotalCases) problems.push(prob(STATUS.INCOMPLETE, "Z3_CASE_SPACE_INCOMPLETE", { totalCases: vals.totalCases, expected: contract.z3Suite.expectedTotalCases }));
    else if (vals.totalCases > contract.z3Suite.expectedTotalCases) problems.push(prob(STATUS.FAIL, "Z3_CASE_SPACE_EXCEEDED", { totalCases: vals.totalCases, expected: contract.z3Suite.expectedTotalCases }));
  }
  if (vals.feasibleCases !== false && vals.feasibleCases !== recomputed.feasible) problems.push(prob(STATUS.FAIL, "Z3_COUNT_VS_RESULTS_MISMATCH:feasibleCases", { declared: vals.feasibleCases, recomputed: recomputed.feasible }));
  if (vals.infeasibleCases !== false && vals.infeasibleCases !== recomputed.infeasible) problems.push(prob(STATUS.FAIL, "Z3_COUNT_VS_RESULTS_MISMATCH:infeasibleCases", { declared: vals.infeasibleCases, recomputed: recomputed.infeasible }));
  if (vals.unknownCases !== false && vals.unknownCases !== recomputed.unknown) problems.push(prob(STATUS.FAIL, "Z3_COUNT_VS_RESULTS_MISMATCH:unknownCases", { declared: vals.unknownCases, recomputed: recomputed.unknown }));
  if (recomputed.unknown > 0) problems.push(prob(STATUS.FAIL, "Z3_UNKNOWN_PRESENT", { unknown: recomputed.unknown }));
  if (vals.unknownCases !== false && vals.unknownCases > 0) problems.push(prob(STATUS.FAIL, "Z3_UNKNOWN_DECLARED", { unknownCases: vals.unknownCases }));
  if (recomputed.problemCases > 0) problems.push(prob(STATUS.FAIL, "Z3_CASE_PROBLEMS_PRESENT", { problemCases: recomputed.problemCases }));
  if (vals.threeWayMismatchCount !== false && vals.threeWayMismatchCount !== 0) problems.push(prob(STATUS.FAIL, "Z3_THREE_WAY_MISMATCHES", { count: vals.threeWayMismatchCount }));
  if (vals.modelDerivationMismatchCount !== false && vals.modelDerivationMismatchCount !== 0) problems.push(prob(STATUS.FAIL, "Z3_MODEL_DERIVATION_MISMATCHES", { count: vals.modelDerivationMismatchCount }));
  if (vals.oracleVsSharedMismatches !== false && vals.oracleVsSharedMismatches !== 0) problems.push(prob(STATUS.FAIL, "Z3_ORACLE_SHARED_MISMATCHES", { count: vals.oracleVsSharedMismatches }));
  if (recomputed.perCaseViolations > 0) problems.push(prob(STATUS.FAIL, "Z3_PER_CASE_RECHECK_FAILED", { violations: recomputed.perCaseViolations }));
  if (vals.feasibleCases !== false && vals.feasibleCases !== contract.z3Suite.expectedFeasibleCases) problems.push(prob(STATUS.FAIL, "Z3_FEASIBLE_COUNT_UNEXPECTED", { declared: vals.feasibleCases, expected: contract.z3Suite.expectedFeasibleCases }));
  if (vals.infeasibleCases !== false && vals.infeasibleCases !== contract.z3Suite.expectedInfeasibleCases) problems.push(prob(STATUS.FAIL, "Z3_INFEASIBLE_COUNT_UNEXPECTED", { declared: vals.infeasibleCases, expected: contract.z3Suite.expectedInfeasibleCases }));
  const mdm = z3.modelDerivationMismatches;
  if (vals.modelDerivationMismatchCount !== false && Array.isArray(mdm) && mdm.length !== vals.modelDerivationMismatchCount) problems.push(prob(STATUS.FAIL, "Z3_MODEL_MISMATCH_LIST_LENGTH", { list: mdm.length, declared: vals.modelDerivationMismatchCount }));
  return { status: summarizeProblems(problems), problems, recomputed };
}

/* ───────────────────────── EXT-FV02-03·06: 완전열거 게이트(전체 공간 완료 재판정) ───────────────────────── */

export function classifyEnumBBranch({ jointFeasible, totalsSafe } = {}) {
  if (jointFeasible !== true) return "PROVEN_INFEASIBLE";
  if (totalsSafe !== true) return "ARITHMETIC_UNREPRESENTABLE";
  return "EXACT_FUNDING_COMPARISON";
}

export function evaluateExhaustiveGate(exh, { contract } = {}) {
  const problems = [];
  if (!exh || typeof exh !== "object") return { status: STATUS.INCOMPLETE, problems: [prob(STATUS.INCOMPLETE, "MISSING_EXHAUSTIVE_RESULT_FILE")] };
  const { statesPerRow, nRows, casesByN, enumA, enumB } = contract.exhaustiveSuite;

  function checkSpaces(section, label, countKeys) {
    const probs = [];
    if (!Array.isArray(section)) { probs.push(prob(STATUS.INCOMPLETE, `MISSING_${label}_SPACES`)); return { probs, complete: false, sum: {} }; }
    const byN = new Map();
    for (const s of section) {
      const n = s?.nRows;
      if (!nRows.includes(n)) { probs.push(prob(STATUS.ERROR, `UNKNOWN_${label}_SPACE_N`, { nRows: n ?? null })); continue; }
      if (byN.has(n)) probs.push(prob(STATUS.INCOMPLETE, `DUPLICATE_${label}_SPACE:${n}`));
      byN.set(n, s);
    }
    const sum = {}; for (const k of countKeys) sum[k] = 0;
    let complete = true;
    for (const n of nRows) {
      const s = byN.get(n);
      if (!s) { probs.push(prob(STATUS.INCOMPLETE, `MISSING_${label}_SPACE:${n}`)); complete = false; continue; }
      const expectedCases = casesByN[String(n)];
      if (!isNonNegInt(s.cases)) probs.push(prob(STATUS.ERROR, `INVALID_COUNT:${label}.n${n}.cases`));
      else if (s.cases !== expectedCases) { probs.push(prob(s.cases < expectedCases ? STATUS.INCOMPLETE : STATUS.FAIL, `${label}_SPACE_CASES_${s.cases < expectedCases ? "INCOMPLETE" : "EXCEEDED"}:${n}`, { cases: s.cases, expected: expectedCases })); complete = false; }
      for (const k of countKeys) {
        if (k === "cases") { if (isNonNegInt(s.cases)) sum[k] += s.cases; continue; }
        if (!isNonNegInt(s[k])) { probs.push(prob(STATUS.INCOMPLETE, `MISSING_FIELD:${label}.n${n}.${k}`)); continue; }
        sum[k] += s[k];
      }
    }
    return { probs, complete, sum };
  }

  /* ENUM-A */
  if (!exh.enumA || typeof exh.enumA !== "object") problems.push(prob(STATUS.INCOMPLETE, "MISSING_ENUM_BLOCK:A"));
  else {
    const A = exh.enumA;
    const keys = ["cases", "feasible", "infeasible", "mismatches", "witnessChecks", "witnessViolations", "arithmeticUnrepresentableCases"];
    const sp = checkSpaces(A.spaces, "ENUM_A", keys);
    problems.push(...sp.probs);
    const totals = checkIntFields(A, ["totalCases", "feasible", "infeasible", "mismatches", "witnessChecks", "witnessViolations", "arithmeticUnrepresentableCases"], "enumA", problems);
    if (totals.totalCases !== false && sp.sum.cases !== undefined && A.spaces?.length === nRows.length) {
      if (totals.totalCases !== sp.sum.cases) problems.push(prob(STATUS.FAIL, "ENUM_A_TOTAL_VS_SPACES", { declared: totals.totalCases, recomputed: sp.sum.cases }));
    }
    if (totals.feasible !== false && totals.infeasible !== false && totals.arithmeticUnrepresentableCases !== false && totals.totalCases !== false) {
      if (totals.feasible + totals.infeasible + totals.arithmeticUnrepresentableCases !== totals.totalCases) problems.push(prob(STATUS.FAIL, "ENUM_A_PARTITION_MISMATCH"));
    }
    if (sp.complete && totals.totalCases !== false && totals.totalCases !== enumA.expectedTotalCases) problems.push(prob(totals.totalCases < enumA.expectedTotalCases ? STATUS.INCOMPLETE : STATUS.FAIL, "ENUM_A_TOTAL_VS_CONTRACT", { totalCases: totals.totalCases, expected: enumA.expectedTotalCases }));
    if (totals.feasible !== false && totals.witnessChecks !== false && totals.witnessChecks !== totals.feasible * 2) problems.push(prob(STATUS.FAIL, "ENUM_A_WITNESS_CHECK_RELATION", { witnessChecks: totals.witnessChecks, feasible: totals.feasible }));
    if (totals.mismatches !== false && (totals.mismatches > enumA.maxMismatches || totals.mismatches !== 0)) problems.push(prob(STATUS.FAIL, "ENUM_A_MISMATCHES", { mismatches: totals.mismatches }));
    if (totals.witnessViolations !== false && (totals.witnessViolations > enumA.maxWitnessViolations || totals.witnessViolations !== 0)) problems.push(prob(STATUS.FAIL, "ENUM_A_WITNESS_VIOLATIONS", { witnessViolations: totals.witnessViolations }));
    if (totals.feasible !== false && sp.complete && totals.feasible !== enumA.expectedFeasible) problems.push(prob(STATUS.FAIL, "ENUM_A_FEASIBLE_UNEXPECTED", { feasible: totals.feasible, expected: enumA.expectedFeasible }));
    if (totals.infeasible !== false && sp.complete && totals.infeasible !== enumA.expectedInfeasible) problems.push(prob(STATUS.FAIL, "ENUM_A_INFEASIBLE_UNEXPECTED", { infeasible: totals.infeasible, expected: enumA.expectedInfeasible }));
    if (totals.arithmeticUnrepresentableCases !== false && totals.arithmeticUnrepresentableCases !== enumA.expectedArithmeticUnrepresentable) problems.push(prob(STATUS.FAIL, "ENUM_A_ARITHMETIC_UNREPRESENTABLE_PRESENT", { count: totals.arithmeticUnrepresentableCases }));
  }

  /* ENUM-B */
  if (!exh.enumB || typeof exh.enumB !== "object") problems.push(prob(STATUS.INCOMPLETE, "MISSING_ENUM_BLOCK:B"));
  else {
    const B = exh.enumB;
    const keys = ["cases", "feasibleCases", "infeasibleCases", "arithmeticUnrepresentableCases", "arithmeticMisclassifiedAsInfeasible", "rangeCollapsedFeasibleCases", "boundaryEvaluations", "verdictMismatches", "ratioEvaluatedCases", "ratioFieldComparisons", "ratioMismatches", "noWarningWithin"];
    const sp = checkSpaces(B.spaces, "ENUM_B", keys);
    problems.push(...sp.probs);
    const totals = checkIntFields(B, ["totalCases", ...keys.filter((k) => k !== "cases")], "enumB", problems);
    if (totals.totalCases !== false && sp.sum.cases !== undefined && B.spaces?.length === nRows.length) {
      if (totals.totalCases !== sp.sum.cases) problems.push(prob(STATUS.FAIL, "ENUM_B_TOTAL_VS_SPACES", { declared: totals.totalCases, recomputed: sp.sum.cases }));
    }
    const complete = sp.complete;
    if (complete) {
      for (const k of ["feasibleCases", "infeasibleCases", "arithmeticUnrepresentableCases", "boundaryEvaluations", "ratioEvaluatedCases", "ratioFieldComparisons", "noWarningWithin"]) {
        if (totals[k] !== false && totals[k] !== sp.sum[k]) problems.push(prob(STATUS.FAIL, `ENUM_B_TOTAL_VS_SPACES:${k}`, { declared: totals[k], recomputed: sp.sum[k] }));
      }
    }
    const t = totals;
    if (t.feasibleCases !== false && t.infeasibleCases !== false && t.arithmeticUnrepresentableCases !== false && t.totalCases !== false) {
      if (t.feasibleCases + t.infeasibleCases + t.arithmeticUnrepresentableCases !== t.totalCases) problems.push(prob(STATUS.FAIL, "ENUM_B_PARTITION_MISMATCH"));
    }
    if (complete && t.totalCases !== false && t.totalCases !== enumB.expectedTotalCases) problems.push(prob(t.totalCases < enumB.expectedTotalCases ? STATUS.INCOMPLETE : STATUS.FAIL, "ENUM_B_TOTAL_VS_CONTRACT", { totalCases: t.totalCases, expected: enumB.expectedTotalCases }));
    if (t.feasibleCases !== false && t.infeasibleCases !== false && t.arithmeticUnrepresentableCases !== false && t.rangeCollapsedFeasibleCases !== false && t.boundaryEvaluations !== false) {
      const expectedBoundary = t.feasibleCases * 6 + t.infeasibleCases * 1 + t.arithmeticUnrepresentableCases * 1 - 3 * t.rangeCollapsedFeasibleCases;
      if (t.boundaryEvaluations !== expectedBoundary) problems.push(prob(STATUS.FAIL, "ENUM_B_BOUNDARY_RELATION", { boundaryEvaluations: t.boundaryEvaluations, expected: expectedBoundary }));
    }
    if (t.boundaryEvaluations !== false && t.infeasibleCases !== false && t.arithmeticUnrepresentableCases !== false && t.noWarningWithin !== false && t.ratioEvaluatedCases !== false) {
      const expectedRatio = t.boundaryEvaluations - t.infeasibleCases - t.arithmeticUnrepresentableCases - t.noWarningWithin;
      if (t.ratioEvaluatedCases !== expectedRatio) problems.push(prob(STATUS.FAIL, "ENUM_B_RATIO_EVALUATED_RELATION", { ratioEvaluatedCases: t.ratioEvaluatedCases, expected: expectedRatio }));
    }
    if (t.ratioEvaluatedCases !== false && t.ratioFieldComparisons !== false && t.ratioFieldComparisons !== t.ratioEvaluatedCases * 2) problems.push(prob(STATUS.FAIL, "ENUM_B_RATIO_FIELD_RELATION", { ratioFieldComparisons: t.ratioFieldComparisons, ratioEvaluatedCases: t.ratioEvaluatedCases }));
    if (complete) {
      for (const [k, exp] of [["feasibleCases", enumB.expectedFeasibleCases], ["infeasibleCases", enumB.expectedInfeasibleCases], ["arithmeticUnrepresentableCases", enumB.expectedArithmeticUnrepresentableCases], ["rangeCollapsedFeasibleCases", enumB.expectedRangeCollapsedFeasibleCases], ["boundaryEvaluations", enumB.expectedBoundaryEvaluations], ["noWarningWithin", enumB.expectedNoWarningWithin], ["ratioEvaluatedCases", enumB.expectedRatioEvaluatedCases], ["ratioFieldComparisons", enumB.expectedRatioFieldComparisons]]) {
        if (t[k] !== false && t[k] !== exp) problems.push(prob(STATUS.FAIL, `ENUM_B_UNEXPECTED:${k}`, { actual: t[k], expected: exp }));
      }
    }
    if (t.verdictMismatches !== false && t.verdictMismatches > enumB.maxVerdictMismatches) problems.push(prob(STATUS.FAIL, "ENUM_B_VERDICT_MISMATCHES", { verdictMismatches: t.verdictMismatches }));
    if (t.ratioMismatches !== false && t.ratioMismatches > enumB.maxRatioMismatches) problems.push(prob(STATUS.FAIL, "ENUM_B_RATIO_MISMATCHES", { ratioMismatches: t.ratioMismatches }));
    if (t.arithmeticMisclassifiedAsInfeasible !== false && t.arithmeticMisclassifiedAsInfeasible > enumB.maxArithmeticMisclassifiedAsInfeasible) problems.push(prob(STATUS.FAIL, "ENUM_B_ARITHMETIC_MISCLASSIFIED_AS_INFEASIBLE", { count: t.arithmeticMisclassifiedAsInfeasible }));
  }
  return { status: summarizeProblems(problems), problems };
}

/* ───────────────────────── EXT-FV02-03: 회귀 게이트 ───────────────────────── */

export function evaluateRegressionsGate(reg, { contract } = {}) {
  const problems = [];
  if (!reg || typeof reg !== "object") return { status: STATUS.INCOMPLETE, problems: [prob(STATUS.INCOMPLETE, "MISSING_REGRESSION_RESULT_FILE")] };
  const cases = reg.regressions;
  if (!Array.isArray(cases)) problems.push(prob(STATUS.INCOMPLETE, "MISSING_REGRESSION_CASES"));
  else {
    const req = contract.regressionSuite.requiredCaseIds;
    const seen = new Set();
    for (const c of cases) {
      const id = c?.id;
      if (!req.includes(id)) { problems.push(prob(STATUS.ERROR, `UNKNOWN_REGRESSION_CASE:${String(id)}`)); continue; }
      if (seen.has(id)) problems.push(prob(STATUS.INCOMPLETE, `DUPLICATE_REGRESSION_CASE:${id}`));
      seen.add(id);
      if (c.note !== undefined && !isNonEmptyStr(c.note)) problems.push(prob(STATUS.INCOMPLETE, `MALFORMED_REGRESSION_CASE:${id}`));
      if (!Array.isArray(c.checks) || c.checks.length === 0) { problems.push(prob(STATUS.INCOMPLETE, `MISSING_REGRESSION_CHECKS:${id}`)); continue; }
      for (const ch of c.checks) {
        if (!ch || typeof ch !== "object") { problems.push(prob(STATUS.ERROR, `MALFORMED_REGRESSION_CHECK:${id}`)); continue; }
        if (ch.pass !== true) problems.push(prob(STATUS.FAIL, `REGRESSION_CHECK_FAILED:${id}`, { field: ch.field, target: ch.target, expected: ch.expected ?? null, actual: ch.actual ?? null }));
        if (Object.hasOwn(ch, "actual") && Object.hasOwn(ch, "expected") && ch.actual !== ch.expected) problems.push(prob(STATUS.FAIL, `REGRESSION_ACTUAL_EXPECTED_MISMATCH:${id}`, { field: ch.field }));
      }
    }
    for (const id of req) if (!seen.has(id)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_REGRESSION_CASE:${id}`));
    if (reg.allExpectationsMet !== true) problems.push(prob(STATUS.FAIL, "REGRESSION_ALL_EXPECTATIONS_NOT_MET"));
  }
  const repro = reg.rpReproduction;
  if (!Array.isArray(repro)) problems.push(prob(STATUS.INCOMPLETE, "MISSING_RP_REPRODUCTION"));
  else {
    const reqR = contract.regressionSuite.requiredReproductions;
    const seen = new Set();
    for (const r of repro) {
      const spec = reqR.find((x) => x.file === r?.file);
      if (!spec) { problems.push(prob(STATUS.ERROR, `UNKNOWN_RP_REPRODUCTION:${String(r?.file)}`)); continue; }
      if (seen.has(spec.file)) problems.push(prob(STATUS.INCOMPLETE, `DUPLICATE_RP_REPRODUCTION:${spec.file}`));
      seen.add(spec.file);
      if (r.gateStatus !== STATUS.EXPECTED_FAILURE_VERIFIED) problems.push(prob(STATUS.FAIL, `RP_GATE_STATUS:${spec.file}`, { gateStatus: r.gateStatus ?? null }));
      const o = r.outcome ?? {};
      if (o.defectKind !== spec.defectKind) problems.push(prob(STATUS.FAIL, `RP_DEFECT_KIND:${spec.file}`, { defectKind: o.defectKind ?? null }));
      if (o.detected !== true || o.reproduced !== true || o.fixedCandidatePassed !== true || o.unexpectedException !== false) problems.push(prob(STATUS.FAIL, `RP_OUTCOME_INVALID:${spec.file}`, { detected: o.detected, reproduced: o.reproduced, fixedCandidatePassed: o.fixedCandidatePassed, unexpectedException: o.unexpectedException }));
    }
    for (const spec of reqR) if (!seen.has(spec.file)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_RP_REPRODUCTION:${spec.file}`));
  }
  const ex = reg.r15gExhaustive;
  if (!ex || typeof ex !== "object") problems.push(prob(STATUS.INCOMPLETE, "MISSING_R15G_CONTROL"));
  else {
    if (!Array.isArray(ex.spaces)) problems.push(prob(STATUS.INCOMPLETE, "MISSING_R15G_SPACES"));
    else {
      const seen = new Set(); let sumMism = 0; let complete = true;
      for (const s of ex.spaces) {
        const n = s?.nRows;
        if (!contract.exhaustiveSuite.nRows.includes(n)) { problems.push(prob(STATUS.ERROR, "UNKNOWN_R15G_SPACE", { nRows: n ?? null })); continue; }
        if (seen.has(n)) problems.push(prob(STATUS.INCOMPLETE, `DUPLICATE_R15G_SPACE:${n}`));
        seen.add(n);
        const expCases = contract.exhaustiveSuite.casesByN[String(n)];
        if (!isNonNegInt(s.cases) || s.cases !== expCases) { problems.push(prob(STATUS.INCOMPLETE, `R15G_SPACE_CASES:${n}`, { cases: s.cases ?? null, expected: expCases })); complete = false; }
        if (!isNonNegInt(s.mismatches)) problems.push(prob(STATUS.ERROR, `INVALID_COUNT:r15g.n${n}.mismatches`)); else sumMism += s.mismatches;
      }
      for (const n of contract.regressionSuite.requiredR15gSpaces) if (!seen.has(n)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_R15G_SPACE:${n}`));
      if (isNonNegInt(ex.totalMismatches) && ex.totalMismatches !== sumMism) problems.push(prob(STATUS.FAIL, "R15G_TOTAL_MISMATCHES_VS_SPACES", { declared: ex.totalMismatches, recomputed: sumMism }));
      if (ex.detectionMaintained !== true) problems.push(prob(STATUS.FAIL, "R15G_DETECTION_NOT_MAINTAINED"));
      if (isNonNegInt(ex.totalMismatches) && ex.totalMismatches !== contract.regressionSuite.expectedR15gTotalMismatches && complete) problems.push(prob(STATUS.FAIL, "R15G_TOTAL_MISMATCHES_UNEXPECTED", { totalMismatches: ex.totalMismatches, expected: contract.regressionSuite.expectedR15gTotalMismatches }));
    }
  }
  if (reg.status !== STATUS.PASS) problems.push(prob(STATUS.FAIL, "REGRESSION_DECLARED_STATUS", { status: reg.status ?? null }));
  return { status: summarizeProblems(problems), problems };
}

/* ───────────────────────── EXT-FV02-05: 변이 검출과 검증기 예외 분리 ───────────────────────── */

/**
 * 감사 보고서 §7 EXT-FV02-05 참조 구현을 그대로 옮긴 분류기.
 *  · 정상 원본(baseline)이 실패하면 INVALID_BASELINE
 *  · 변이 생성기 예외 → MUTATOR_ERROR, 검증기 자체 예외 → VERIFIER_ERROR (KILLED 금지)
 *  · 변이 미적용 → NOT_EXERCISED
 *  · 허용된 목표 속성·위반 코드에서만 검출됐을 때 KILLED, 그 외 SURVIVED
 */
export function classifyMutant({ applied, baselinePassed, mutationErrors, verifierErrors, violations, acceptedTargets }) {
  if (baselinePassed !== true) return "INVALID_BASELINE";
  if ((mutationErrors?.length ?? 0) > 0) return "MUTATOR_ERROR";
  if ((verifierErrors?.length ?? 0) > 0) return "VERIFIER_ERROR";
  if (!(applied > 0)) return "NOT_EXERCISED";
  const detected = (violations ?? []).some((v) => (acceptedTargets ?? []).some((t) => t.propertyId === v.propertyId && (t.violationCode === undefined || t.violationCodes === undefined || t.violationCodes.includes(v.violationCode))));
  return detected ? "KILLED" : "SURVIVED";
}

export function evaluateMutationsGate(mut, { contract } = {}) {
  const problems = [];
  if (!mut || typeof mut !== "object") return { status: STATUS.INCOMPLETE, problems: [prob(STATUS.INCOMPLETE, "MISSING_MUTATION_RESULT_FILE")] };
  const rows = mut.mutants;
  if (!Array.isArray(rows)) return { status: STATUS.INCOMPLETE, problems: [prob(STATUS.INCOMPLETE, "MISSING_MUTANT_ROWS")] };
  const required = contract.mutationSuite.requiredIds;
  const allowedCls = contract.mutationSuite.classificationValues;
  const seen = new Set();
  const counts = { KILLED: 0, SURVIVED: 0, NOT_EXERCISED: 0, VERIFIER_ERROR: 0, MUTATOR_ERROR: 0, INVALID_BASELINE: 0 };
  for (const m of rows) {
    const id = m?.id;
    if (!required.includes(id)) { problems.push(prob(STATUS.ERROR, `UNKNOWN_MUTANT:${String(id)}`)); continue; }
    if (seen.has(id)) problems.push(prob(STATUS.INCOMPLETE, `DUPLICATE_MUTANT:${id}`));
    seen.add(id);
    const cls = m.classification;
    if (!allowedCls.includes(cls)) { problems.push(prob(STATUS.ERROR, `INVALID_MUTANT_CLASSIFICATION:${id}`, { classification: cls ?? null })); continue; }
    // 상세 증거에서 분류를 독립 재계산 — 선언된 classification 문자열을 신뢰하지 않는다
    const applied = m.mutationApplicationCalls;
    const verifierErrors = m.verifierErrors;
    const mutatorErrors = m.mutatorErrors;
    const baseOk = m.baselinePassed === true;
    if (!isNonNegInt(applied)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_FIELD:${id}.mutationApplicationCalls`));
    if (!isNonNegInt(verifierErrors)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_FIELD:${id}.verifierErrors`));
    if (!isNonNegInt(mutatorErrors)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_FIELD:${id}.mutatorErrors`));
    if (!Array.isArray(m.violations) || !Array.isArray(m.acceptedTargets)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_MUTANT_EVIDENCE:${id}`));
    if (isNonNegInt(applied) && isNonNegInt(verifierErrors) && isNonNegInt(mutatorErrors) && Array.isArray(m.violations) && Array.isArray(m.acceptedTargets)) {
      const recomputed = classifyMutant({
        applied,
        baselinePassed: baseOk,
        mutationErrors: Array.from({ length: mutatorErrors }),
        verifierErrors: Array.from({ length: verifierErrors }),
        violations: m.violations,
        acceptedTargets: m.acceptedTargets.map((p) => ({ propertyId: p })),
      });
      if (recomputed !== cls) problems.push(prob(STATUS.FAIL, `MUTANT_CLASSIFICATION_MISMATCH:${id}`, { declared: cls, recomputed }));
      if (cls === "KILLED" && recomputed !== "KILLED") problems.push(prob(STATUS.FAIL, `MUTANT_KILLED_NOT_SUPPORTED:${id}`));
      if (recomputed === "KILLED" && contract.mutationSuite.acceptedTargetsByMutant[id]) {
        const targetHit = m.violations.some((v) => contract.mutationSuite.acceptedTargetsByMutant[id].includes(v.propertyId));
        if (!targetHit) problems.push(prob(STATUS.FAIL, `MUTANT_TARGET_NOT_IN_CONTRACT_ACCEPTED:${id}`));
      }
      counts[cls] += 1;
    } else if (allowedCls.includes(cls)) counts[cls] += 1;
    if (contract.mutationSuite.expectedClassification === "KILLED" && cls !== "KILLED") problems.push(prob(STATUS.FAIL, `MUTANT_NOT_KILLED:${id}`, { classification: cls }));
  }
  for (const id of required) if (!seen.has(id)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_MUTANT:${id}`));
  const totalRows = rows.length;
  const recomputedKilled = counts.KILLED;
  const recomputedSurvived = counts.SURVIVED + counts.NOT_EXERCISED + counts.VERIFIER_ERROR + counts.MUTATOR_ERROR + counts.INVALID_BASELINE;
  if (mut.total !== undefined && mut.total !== totalRows) problems.push(prob(STATUS.FAIL, "MUTATION_TOTAL_MISMATCH", { declared: mut.total, rows: totalRows }));
  if (mut.killed !== undefined && mut.killed !== recomputedKilled) problems.push(prob(STATUS.FAIL, "MUTATION_KILLED_COUNT_MISMATCH", { declared: mut.killed, recomputed: recomputedKilled }));
  if (mut.survived !== undefined && mut.survived !== recomputedSurvived) problems.push(prob(STATUS.FAIL, "MUTATION_SURVIVED_COUNT_MISMATCH", { declared: mut.survived, recomputed: recomputedSurvived }));
  if (mut.total !== undefined && isNonNegInt(mut.killed) && isNonNegInt(mut.survived) && mut.total !== mut.killed + mut.survived) problems.push(prob(STATUS.FAIL, "MUTATION_PARTITION_MISMATCH", { total: mut.total, killed: mut.killed, survived: mut.survived }));
  if (mut.status !== "PASS_ALL_MUTANTS_KILLED") problems.push(prob(STATUS.FAIL, "MUTATION_DECLARED_STATUS", { status: mut.status ?? null }));
  if (totalRows !== required.length || recomputedKilled !== required.length || recomputedSurvived !== 0) {
    if (rows.every((m) => required.includes(m?.id)) && new Set(rows.map((m) => m?.id)).size === required.length) {
      problems.push(prob(STATUS.FAIL, "MUTATION_NOT_ALL_KILLED", { recomputedKilled, recomputedSurvived, rows: totalRows }));
    }
  }
  return { status: summarizeProblems(problems), problems, recomputed: { total: totalRows, killed: recomputedKilled, survived: recomputedSurvived, counts } };
}

/* ───────────────────────── 음성 대조 게이트(FV-M29~M56) ───────────────────────── */

export function evaluateNegativeControlsGate(ncg, { contract } = {}) {
  const problems = [];
  if (!ncg || typeof ncg !== "object") return { status: STATUS.INCOMPLETE, problems: [prob(STATUS.INCOMPLETE, "MISSING_NEGATIVE_CONTROL_RESULT_FILE")] };
  const rows = ncg.controls;
  if (!Array.isArray(rows)) return { status: STATUS.INCOMPLETE, problems: [prob(STATUS.INCOMPLETE, "MISSING_NEGATIVE_CONTROL_ROWS")] };
  const required = contract.negativeControlSuite.required;
  const reqById = new Map(required.map((r) => [r.id, r]));
  const seen = new Set(); let detectedCount = 0;
  for (const r of rows) {
    const spec = reqById.get(r?.id);
    if (!spec) { problems.push(prob(STATUS.ERROR, `UNKNOWN_NEGATIVE_CONTROL:${String(r?.id)}`)); continue; }
    if (seen.has(spec.id)) problems.push(prob(STATUS.INCOMPLETE, `DUPLICATE_NEGATIVE_CONTROL:${spec.id}`));
    seen.add(spec.id);
    if (r.fault !== spec.fault) problems.push(prob(STATUS.FAIL, `NEGATIVE_CONTROL_FAULT_MISMATCH:${spec.id}`));
    if (r.expectedVerdict !== spec.expectedVerdict) problems.push(prob(STATUS.FAIL, `NEGATIVE_CONTROL_CONTRACT_MISMATCH:${spec.id}`, { declared: r.expectedVerdict, contract: spec.expectedVerdict }));
    if (r.via !== spec.layer) problems.push(prob(STATUS.FAIL, `NEGATIVE_CONTROL_LAYER_MISMATCH:${spec.id}`, { via: r.via ?? null, contract: spec.layer }));
    if (r.actualVerdict !== spec.expectedVerdict) problems.push(prob(STATUS.FAIL, `NEGATIVE_CONTROL_NOT_DETECTED:${spec.id}`, { actualVerdict: r.actualVerdict ?? null, expectedVerdict: spec.expectedVerdict }));
    if (r.detected !== true) problems.push(prob(STATUS.FAIL, `NEGATIVE_CONTROL_UNDETECTED_FLAG:${spec.id}`));
    if (!r.evidence || typeof r.evidence !== "object" || Object.keys(r.evidence).length === 0) problems.push(prob(STATUS.INCOMPLETE, `NEGATIVE_CONTROL_NO_EVIDENCE:${spec.id}`));
    if (r.actualVerdict === spec.expectedVerdict && r.detected === true && r.via === spec.layer) detectedCount += 1;
    if (spec.layer === "evaluateFinalGate") {
      if (!r.evidence || r.evidence.overallStatus !== spec.expectedVerdict) problems.push(prob(STATUS.FAIL, `NEGATIVE_CONTROL_FINAL_GATE_STATUS_MISMATCH:${spec.id}`, { evidenceOverall: r.evidence?.overallStatus ?? null }));
    } else if (r.supplementaryGateStatus !== undefined && r.supplementaryGateStatus !== STATUS.FAIL) {
      problems.push(prob(STATUS.FAIL, `NEGATIVE_CONTROL_SUPPLEMENTARY_GATE_NOT_REJECTED:${spec.id}`, { supplementaryGateStatus: r.supplementaryGateStatus }));
    }
  }
  for (const spec of required) if (!seen.has(spec.id)) problems.push(prob(STATUS.INCOMPLETE, `MISSING_NEGATIVE_CONTROL:${spec.id}`));
  if (ncg.total !== undefined && ncg.total !== rows.length) problems.push(prob(STATUS.FAIL, "NEGATIVE_CONTROL_TOTAL_MISMATCH", { declared: ncg.total, rows: rows.length }));
  if (ncg.detectedCount !== undefined && ncg.detectedCount !== detectedCount) problems.push(prob(STATUS.FAIL, "NEGATIVE_CONTROL_DETECTED_COUNT_MISMATCH", { declared: ncg.detectedCount, recomputed: detectedCount }));
  if (ncg.status !== undefined && ncg.status !== "PASS") problems.push(prob(STATUS.FAIL, "NEGATIVE_CONTROL_DECLARED_STATUS", { status: ncg.status }));
  if (detectedCount !== required.length && seen.size === required.length) problems.push(prob(STATUS.FAIL, "NEGATIVE_CONTROLS_INCOMPLETE_DETECTION", { detectedCount, required: required.length }));
  return { status: summarizeProblems(problems), problems, recomputed: { total: rows.length, detectedCount } };
}

/* ───────────────────────── 기타 게이트 ───────────────────────── */

export function evaluateFingerprintsGate(fp, { contract } = {}) {
  const problems = [];
  if (!fp || typeof fp !== "object") return { status: STATUS.INCOMPLETE, problems: [prob(STATUS.INCOMPLETE, "MISSING_FINGERPRINT_RESULT_FILE")] };
  if (fp.blocked === true) problems.push(prob(STATUS.BLOCKED, "FINGERPRINT_BLOCKED"));
  if (fp.status !== STATUS.PASS) problems.push(prob(STATUS.BLOCKED, "FINGERPRINT_STATUS_NOT_PASS", { status: fp.status ?? null }));
  if (!Array.isArray(fp.mismatches)) problems.push(prob(STATUS.INCOMPLETE, "MISSING_FIELD:fingerprints.mismatches"));
  else if (fp.mismatches.length > 0) problems.push(prob(STATUS.BLOCKED, "FINGERPRINT_MISMATCHES_PRESENT", { count: fp.mismatches.length }));
  const exp = fp.expected; const act = fp.actual;
  if (!exp || typeof exp !== "object" || !act || typeof act !== "object") problems.push(prob(STATUS.INCOMPLETE, "MISSING_FINGERPRINT_EXPECTED_ACTUAL"));
  else {
    for (const [k, v] of Object.entries(exp)) {
      if (act[k] !== v) problems.push(prob(STATUS.BLOCKED, `FINGERPRINT_ACTUAL_EXPECTED_MISMATCH:${k}`, { expected: v, actual: act[k] ?? null }));
    }
    const t = contract.target;
    const checks = [
      ["productHead", t.productHead], ["sharedR16gSha256", t.sourceSha256], ["bundleR16gSha256", t.bundleSha256],
      ["bundleTreeCopyR16gSha256", t.bundleSha256], ["bundleR15gSha256", t.regressionControl.bundleSha256],
    ];
    for (const [k, v] of checks) if (act[k] !== v) problems.push(prob(STATUS.BLOCKED, `FINGERPRINT_CONTRACT_TARGET_MISMATCH:${k}`, { expected: v, actual: act[k] ?? null }));
  }
  return { status: summarizeProblems(problems), problems };
}

export function evaluateNew01Gate(n01) {
  const problems = [];
  if (!n01 || typeof n01 !== "object") return { status: STATUS.INCOMPLETE, problems: [prob(STATUS.INCOMPLETE, "MISSING_NEW01_FINDING_FILE")] };
  if (n01.status !== STATUS.PASS) problems.push(prob(STATUS.FAIL, "NEW01_DECLARED_STATUS", { status: n01.status ?? null }));
  const rep = n01.reproduction ?? {};
  if (rep.reproducedOrderDependence !== true) problems.push(prob(STATUS.FAIL, "NEW01_ORDER_DEPENDENCE_NOT_REPRODUCED"));
  if (rep.businessValuesEqual !== true) problems.push(prob(STATUS.FAIL, "NEW01_BUSINESS_VALUES_NOT_EQUAL"));
  const sc = n01.sourceScan ?? {};
  if (!isNonNegInt(sc.filesScanned) || sc.filesScanned <= 0) problems.push(prob(STATUS.INCOMPLETE, "NEW01_SOURCE_SCAN_FILES"));
  if (!isNonNegInt(sc.hitCount) || sc.hitCount <= 0) problems.push(prob(STATUS.FAIL, "NEW01_SOURCE_SCAN_HITS"));
  if (!sc.hitsByFile || typeof sc.hitsByFile !== "object") problems.push(prob(STATUS.INCOMPLETE, "NEW01_HITS_BY_FILE_MISSING"));
  else {
    const sum = Object.values(sc.hitsByFile).reduce((a, b) => a + (isNonNegInt(b) ? b : 0), 0);
    if (isNonNegInt(sc.hitCount) && sum !== sc.hitCount) problems.push(prob(STATUS.FAIL, "NEW01_HITS_BY_FILE_SUM_MISMATCH", { sum, hitCount: sc.hitCount }));
  }
  for (const k of ["dbSchemaHits", "telegramRendererHits", "adminUiHits"]) if (!isNonNegInt(sc[k])) problems.push(prob(STATUS.INCOMPLETE, `NEW01_MISSING_FIELD:${k}`));
  if (isNonNegInt(sc.dbSchemaHits) && sc.dbSchemaHits !== 0) problems.push(prob(STATUS.FAIL, "NEW01_DB_SCHEMA_HITS_PRESENT", { dbSchemaHits: sc.dbSchemaHits }));
  return { status: summarizeProblems(problems), problems };
}

export function evaluateSafetyScanGate(safety) {
  const problems = [];
  if (!safety || typeof safety !== "object") return { status: STATUS.INCOMPLETE, problems: [prob(STATUS.INCOMPLETE, "MISSING_SAFETY_SCAN_RESULT_FILE")] };
  if (!isNonNegInt(safety.scannedFiles) || safety.scannedFiles <= 0) problems.push(prob(STATUS.INCOMPLETE, "SAFETY_SCAN_FILES"));
  if (!isNonNegInt(safety.total_hits)) problems.push(prob(STATUS.INCOMPLETE, "MISSING_FIELD:safety.total_hits"));
  else if (safety.total_hits !== 0) problems.push(prob(STATUS.FAIL, "SAFETY_SCAN_HITS_PRESENT", { total_hits: safety.total_hits }));
  if (!Array.isArray(safety.hits)) problems.push(prob(STATUS.INCOMPLETE, "MISSING_FIELD:safety.hits"));
  else if (isNonNegInt(safety.total_hits) && safety.hits.length !== safety.total_hits) problems.push(prob(STATUS.FAIL, "SAFETY_SCAN_HITS_LIST_LENGTH", { list: safety.hits.length, total_hits: safety.total_hits }));
  if (safety.status !== "PASS_0_HITS") problems.push(prob(STATUS.FAIL, "SAFETY_SCAN_DECLARED_STATUS", { status: safety.status ?? null }));
  return { status: summarizeProblems(problems), problems };
}

/* ───────────────────────── EXT-FV02-04: 단일 실행 신원 결박 ───────────────────────── */

export function verifyRunIdentity(bundle, runRecord, contract, contractSha256, ignoreParts = new Set()) {
  const problems = [];
  if (!runRecord || typeof runRecord !== "object") return { status: STATUS.BLOCKED, problems: [prob(STATUS.BLOCKED, "MISSING_RUN_RECORD")] };
  const reqRecordKeys = ["runId", "startedAt", "contractSha256", "verifierRevision", "candidateTree", "sourceSha256", "bundleSha256", "inputCorpusSha256"];
  for (const k of reqRecordKeys) if (!isNonEmptyStr(runRecord[k])) problems.push(prob(STATUS.INCOMPLETE, `RUN_RECORD_MISSING_FIELD:${k}`));
  if (problems.length > 0) return { status: summarizeProblems(problems), problems };
  if (runRecord.contractSha256 !== contractSha256) problems.push(prob(STATUS.BLOCKED, "RUN_RECORD_CONTRACT_SHA_MISMATCH", { recorded: runRecord.contractSha256, current: contractSha256 }));
  if (runRecord.verifierRevision !== contract.verifierRevision) problems.push(prob(STATUS.BLOCKED, "RUN_RECORD_VERIFIER_REVISION_MISMATCH"));
  if (runRecord.candidateTree !== contract.target.candidateTree) problems.push(prob(STATUS.BLOCKED, "RUN_RECORD_CANDIDATE_TREE_MISMATCH"));
  if (runRecord.sourceSha256 !== contract.target.sourceSha256) problems.push(prob(STATUS.BLOCKED, "RUN_RECORD_SOURCE_SHA_MISMATCH"));
  if (runRecord.bundleSha256 !== contract.target.bundleSha256) problems.push(prob(STATUS.BLOCKED, "RUN_RECORD_BUNDLE_SHA_MISMATCH"));

  const fileNames = ["fingerprints", "z3", "properties", "exhaustive", "regressions", "mutations", "negativeControls", "new01", "safetyScan"];
  const expected = {
    runId: runRecord.runId, candidateTree: contract.target.candidateTree, sourceSha256: contract.target.sourceSha256,
    bundleSha256: contract.target.bundleSha256, verifierRevision: contract.verifierRevision,
    contractSha256: contractSha256, inputCorpusSha256: runRecord.inputCorpusSha256, startedAt: runRecord.startedAt,
  };
  for (const name of fileNames) {
    if (name === "negativeControls" && ignoreParts.has("negativeControls")) continue;
    const f = bundle[name];
    if (f === null || f === undefined) continue; // 파일 누락은 각 파트 게이트가 INCOMPLETE 로 처리
    const id = f.runIdentity;
    if (!id || typeof id !== "object") { problems.push(prob(STATUS.BLOCKED, `MISSING_RUN_IDENTITY:${name}`)); continue; }
    for (const [k, v] of Object.entries(expected)) {
      if (id[k] !== v) problems.push(prob(STATUS.BLOCKED, `RUN_IDENTITY_MISMATCH:${name}.${k}`, { expected: v, actual: id[k] ?? null }));
    }
    if (!isNonEmptyStr(id.finishedAt)) problems.push(prob(STATUS.INCOMPLETE, `RUN_IDENTITY_MISSING_FINISHED_AT:${name}`));
  }
  return { status: summarizeProblems(problems), problems };
}

/* ───────────────────────── 최종 집계 ───────────────────────── */

export function aggregateGate(parts, { allowedExpectedFailureScopes = [] } = {}) {
  const statuses = (parts ?? []).map((p) => ({ name: p.name, status: p.status }));
  const problems = [];
  const failing = [];
  for (const s of statuses) {
    if (s.status === STATUS.PASS) continue;
    if (s.status === STATUS.EXPECTED_FAILURE_VERIFIED) {
      const allowed = allowedExpectedFailureScopes.some((scope) => s.name === scope || s.name.startsWith(`${scope}.`));
      if (allowed) continue;
      problems.push(prob(STATUS.FAIL, `UNEXPECTED_EXPECTED_FAILURE_VERIFIED:${s.name}`));
      failing.push(s);
      continue;
    }
    failing.push(s);
  }
  if (problems.length === 0 && failing.length === 0) return { status: STATUS.PASS, parts: statuses, failing: [], problems: [] };
  const nonPassStatuses = [...problems.map((p) => p.status), ...failing.map((f) => (f.status === "BLOCKED_FINGERPRINT_MISMATCH" ? "BLOCKED" : f.status))];
  let overall = STATUS.INCOMPLETE;
  for (const st of PRECEDENCE) if (nonPassStatuses.includes(st) && st !== "PASS") { overall = st; break; }
  return { status: overall, parts: statuses, failing, problems };
}

/**
 * 실제 최종 집계기 — make_gate_summary_fv021.mjs 와 음성 대조(M29~M56)가 "같은 함수"를 호출한다.
 * opts.ignoreParts: ["negativeControls"] 는 음성 대조 자기검사에서만 사용(음성 대조 결과 파일이 아직 만들어지기 전 순환 의존 회피).
 */
export function evaluateFinalGate(bundle, contract, { contractSha256, ignoreParts = [] } = {}) {
  const ignore = new Set(ignoreParts);
  const parts = [];
  const safe = (name, fn) => {
    try { return fn(); } catch (error) { return { status: STATUS.ERROR, problems: [prob(STATUS.ERROR, `GATE_INTERNAL_EXCEPTION:${name}`, { message: String(error && error.message ? error.message : error) })] }; }
  };
  const identity = safe("identity", () => verifyRunIdentity(bundle, bundle.runRecord, contract, contractSha256, ignore));
  parts.push({ name: "identity", status: identity.status, problems: identity.problems });
  const fpGate = safe("fingerprints", () => evaluateFingerprintsGate(bundle.fingerprints, { contract }));
  parts.push({ name: "fingerprints", status: fpGate.status, problems: fpGate.problems });
  const z3Gate = safe("z3", () => evaluateZ3Gate(bundle.z3, { contract }));
  parts.push({ name: "z3", status: z3Gate.status, problems: z3Gate.problems });
  const bundleShaVerified = identity.status === STATUS.PASS
    && bundle.properties?.runIdentity?.bundleSha256 === contract.target.bundleSha256
    && bundle.properties?.runIdentity?.candidateTree === contract.target.candidateTree;
  const propsGate = safe("properties", () => evaluatePropertiesGate(bundle.properties, { contract, bundleShaVerified }));
  parts.push({ name: "properties", status: propsGate.status, problems: propsGate.problems });
  const exhGate = safe("exhaustive", () => evaluateExhaustiveGate(bundle.exhaustive, { contract }));
  parts.push({ name: "exhaustive", status: exhGate.status, problems: exhGate.problems });
  const regGate = safe("regressions", () => evaluateRegressionsGate(bundle.regressions, { contract }));
  parts.push({ name: "regressions", status: regGate.status, problems: regGate.problems });
  const mutGate = safe("mutations", () => evaluateMutationsGate(bundle.mutations, { contract }));
  parts.push({ name: "mutations", status: mutGate.status, problems: mutGate.problems });
  if (!ignore.has("negativeControls")) {
    const ncgGate = safe("negativeControls", () => evaluateNegativeControlsGate(bundle.negativeControls, { contract }));
    parts.push({ name: "negativeControls", status: ncgGate.status, problems: ncgGate.problems });
  }
  const n01Gate = safe("new01", () => evaluateNew01Gate(bundle.new01));
  parts.push({ name: "new01", status: n01Gate.status, problems: n01Gate.problems });
  const safetyGate = safe("safetyScan", () => evaluateSafetyScanGate(bundle.safetyScan));
  parts.push({ name: "safetyScan", status: safetyGate.status, problems: safetyGate.problems });

  const agg = aggregateGate(parts, { allowedExpectedFailureScopes: contract.allowedExpectedFailureScopes });
  const activeRequired = contract.requiredFinalParts.filter((p) => !ignore.has(p));
  const missingParts = activeRequired.filter((p) => !parts.some((x) => x.name === p));
  const finalStatus = missingParts.length > 0 ? (agg.status === STATUS.BLOCKED || agg.status === STATUS.ERROR ? agg.status : STATUS.INCOMPLETE) : agg.status;
  return {
    overallStatus: finalStatus,
    parts,
    failing: agg.failing,
    aggregationProblems: agg.problems,
    missingParts,
    identityOk: identity.status === STATUS.PASS,
    detail: { identity, fingerprints: fpGate, z3: z3Gate, properties: propsGate, exhaustive: exhGate, regressions: regGate, mutations: mutGate, new01: n01Gate, safetyScan: safetyGate },
  };
}
