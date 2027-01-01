/**
 * DART-FV-02.1 — 추가 음성 대조군 FV-M29~FV-M56 실행기 (외부 감사 §12.2)
 *
 *  · 감사 요구대로 판정 함수만 따로 부르는 데 그치지 않고, 대부분의 대조는 "실제 최종 집계기"
 *    gate.evaluateFinalGate(= make_gate_summary_fv021.mjs 가 그대로 호출하는 함수)에 주입된 결과를 통과시켜 검증한다.
 *  · 분류기 계층(M46~M50)은 classifyMutant(감사 §7 참조 구현)를 직접 호출하고,
 *    같은 오분류 주장을 실제 mutations 결과에 주입했을 때 최종 게이트도 FAIL 로 거부하는지 함께 기록한다.
 *  · M54 는 classifyEnumBBranch(EXT-FV02-06) + 최종 게이트 카운터 주입, M56 은 aggregateGate 에 대한 검증이다.
 * 사용: node run_negative_controls_fv021.mjs --out results/negative_controls_fv021.json
 */
import { writeFileSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { contract, contractSha256, loadRunRecord, identityFor, processResources, resultPaths } from "./lib_fv021_contract.mjs";
import * as gate from "./gate_fv021.mjs";

let outPath = null;
for (let i = 2; i < process.argv.length; i += 1) if (process.argv[i] === "--out") outPath = process.argv[++i];
const START = Date.now();
const paths = resultPaths();
const load = (p) => JSON.parse(readFileSync(p, "utf8"));
const clone = (o) => JSON.parse(JSON.stringify(o));
const runRecord = loadRunRecord();

const baseBundle = {
  runRecord,
  fingerprints: load(paths.fingerprints),
  z3: load(paths.z3),
  properties: load(paths.properties),
  exhaustive: load(paths.exhaustive),
  regressions: load(paths.regressions),
  mutations: load(paths.mutations),
  negativeControls: null,
  new01: load(paths.new01),
  safetyScan: load(paths.safetyScan),
};
const evalFinal = (bundle) => gate.evaluateFinalGate(bundle, contract, { contractSha256, ignoreParts: ["negativeControls"] });
const brief = (r) => ({
  overallStatus: r.overallStatus,
  failingParts: r.failing.map((f) => f.name),
  partProblems: Object.fromEntries(r.parts.filter((p) => p.status !== gate.STATUS.PASS).map((p) => [p.name, p.problems.slice(0, 4).map((x) => x.code)])),
});

/* 기준선: 실제 결과 묶음이 음성 대조 부분을 제외하고 PASS 여야 대조가 의미 있다 */
const baseline = evalFinal(baseBundle);
console.log(`BASELINE (negativeControls ignored): ${baseline.overallStatus}${baseline.overallStatus === "PASS" ? "" : " " + JSON.stringify(brief(baseline))}`);
if (baseline.overallStatus !== gate.STATUS.PASS) {
  console.error("BASELINE_NOT_PASS: 실제 결과가 최종 게이트를 통과하지 못해 음성 대조를 신뢰할 수 없다");
  process.exit(1);
}

function recomputePropertyTotals(props) {
  // 최종 게이트와 같은 규칙으로 재계산한다: 필수 ID 당 첫 번째 행만 합산(중복 행은 합계에 넣지 않는다).
  const sums = { generated: 0, applicable: 0, asserted: 0, skipped: 0, failed: 0, cleanControls: 0 };
  for (const id of contract.propertySuite.requiredOrder) {
    const r = props.properties.find((x) => x?.property === id);
    if (!r) continue;
    for (const k of Object.keys(sums)) if (gate.isNonNegInt(r[k])) sums[k] += r[k];
  }
  props.totals = sums;
}
const propRow = (props, id) => props.properties.find((r) => r.property === id);

const controls = [];
function addControl(id, apply) {
  const spec = contract.negativeControlSuite.required.find((s) => s.id === id);
  const bundle = clone(baseBundle);
  const out = apply(bundle);
  const detected = out.actualVerdict === spec.expectedVerdict;
  controls.push({
    id, fault: spec.fault, layer: spec.layer, expectedVerdict: spec.expectedVerdict,
    actualVerdict: out.actualVerdict, detected, via: spec.layer,
    evidence: out.evidence ?? {},
    supplementaryGateStatus: out.supplementaryGateStatus,
  });
  console.log(`${id} ${spec.fault}: actual=${out.actualVerdict} expected=${spec.expectedVerdict} ${detected ? "DETECTED" : "MISSED"}`);
}
const gateLayer = (id, mutateFn) => addControl(id, (b) => { mutateFn(b); const r = evalFinal(b); return { actualVerdict: r.overallStatus, evidence: brief(r) }; });

/* ── 속성 게이트 (EXT-FV02-01·02) ── */
gateLayer("FV-M29", (b) => { b.properties.properties = b.properties.properties.filter((r) => r.property !== "FV02-P14"); recomputePropertyTotals(b.properties); });
gateLayer("FV-M30", (b) => { const p14 = b.properties.properties.findIndex((r) => r.property === "FV02-P14"); b.properties.properties[p14] = clone(propRow(b.properties, "FV02-P01")); recomputePropertyTotals(b.properties); });
gateLayer("FV-M31", (b) => {
  const extra = clone(propRow(b.properties, "FV02-P01")); extra.property = "FV02-P99"; extra.name = "미등록 속성";
  b.properties.properties.push(extra);
});
gateLayer("FV-M32", (b) => { delete propRow(b.properties, "FV02-P01").failed; recomputePropertyTotals(b.properties); });
gateLayer("FV-M33", (b) => { delete propRow(b.properties, "FV02-P01").applicable; recomputePropertyTotals(b.properties); });
gateLayer("FV-M34", (b) => { propRow(b.properties, "FV02-P01").failed = -1; recomputePropertyTotals(b.properties); });
gateLayer("FV-M35", (b) => { propRow(b.properties, "FV02-P01").failed = "0"; recomputePropertyTotals(b.properties); });
gateLayer("FV-M36", (b) => { const r = propRow(b.properties, "FV02-P01"); r.applicable = 1190; r.asserted = 1190; recomputePropertyTotals(b.properties); });
gateLayer("FV-M37", (b) => {
  const r = propRow(b.properties, "FV02-P22");
  r.subcases = r.subcases.filter((s) => s.id !== "depth.129");
  r.generated -= 1; r.applicable -= 1; r.asserted -= 1;
  if (Array.isArray(r.firstFailures)) r.firstFailures = r.firstFailures.filter((f) => f?.id !== "depth.129");
  recomputePropertyTotals(b.properties);
});
gateLayer("FV-M53", (b) => {
  b.properties.runsPerProperty = 100;
  for (const r of b.properties.properties) {
    if (contract.propertySuite.generatedKind.includes(r.property)) { r.generated = 100; r.applicable = 100; r.asserted = 100; r.skipped = 0; r.failed = 0; }
  }
  recomputePropertyTotals(b.properties);
});

/* ── Z3 게이트 (EXT-FV02-02) ── */
gateLayer("FV-M38", (b) => { delete b.z3.unknownCases; });
gateLayer("FV-M39", (b) => { b.z3.totalCases = b.z3.results.length + 1; });
gateLayer("FV-M40", (b) => { b.z3.results[0].problems = ["injected: three-way mismatch left in detail"]; });

/* ── 완전열거 게이트 (EXT-FV02-03·06) ── */
gateLayer("FV-M41", (b) => { b.exhaustive.enumA.spaces = b.exhaustive.enumA.spaces.filter((s) => s.nRows !== 4); });
gateLayer("FV-M42", (b) => { delete b.exhaustive.enumB; });
gateLayer("FV-M43", (b) => { b.exhaustive.enumA.mismatches = 1; b.exhaustive.status = "PASS"; });

/* ── 변이 게이트 (EXT-FV02-03·05) ── */
gateLayer("FV-M44", (b) => {
  const m = b.mutations.mutants.find((x) => x.id === "FV-M01");
  m.classification = "SURVIVED"; m.killed = false;
  b.mutations.killed = 27; b.mutations.survived = 1;
  b.mutations.killedIds = b.mutations.killedIds.filter((x) => x !== "FV-M01");
  b.mutations.survivedIds = ["FV-M01"];
  b.mutations.status = "PASS_ALL_MUTANTS_KILLED";
});
gateLayer("FV-M45", (b) => {
  const idx = b.mutations.mutants.findIndex((x) => x.id === "FV-M02");
  b.mutations.mutants.splice(idx, 1);
  b.mutations.mutants.push(clone(b.mutations.mutants.find((x) => x.id === "FV-M01")));
});

/* ── 실행 신원 (EXT-FV02-04) ── */
gateLayer("FV-M51", (b) => { b.properties.runIdentity.runId = "FV021-20261231T235959Z-OLD-RUN"; });
gateLayer("FV-M52", (b) => { b.properties.runIdentity.bundleSha256 = "0".repeat(64); });

/* ── 최종 게이트 필수 항목·집계 규칙 ── */
gateLayer("FV-M55", (b) => { b.new01 = null; });
addControl("FV-M56", () => {
  const fakeParts = baseline.parts.map((p) => (p.name === "z3" ? { name: "z3", status: gate.STATUS.EXPECTED_FAILURE_VERIFIED } : { name: p.name, status: p.status }));
  const agg = gate.aggregateGate(fakeParts, { allowedExpectedFailureScopes: contract.allowedExpectedFailureScopes });
  return { actualVerdict: agg.status, evidence: { aggregateStatus: agg.status, failing: agg.failing.map((f) => `${f.name}:${f.status}`), problems: agg.problems.map((p) => p.code) } };
});

/* ── 변이 분류기 (EXT-FV02-05) — 직접 호출 + 같은 오분류 주장의 최종 게이트 거부 확인 ── */
function classifierControl(id, args, rowMutator) {
  addControl(id, (b) => {
    const cls = gate.classifyMutant(args);
    const rowId = id === "FV-M46" ? "FV-M02" : "FV-M01";
    const row = b.mutations.mutants.find((x) => x.id === rowId);
    rowMutator(row);
    const r = evalFinal(b);
    return {
      actualVerdict: cls,
      evidence: { classifierResult: cls, classifierInputs: { applied: args.applied, baselinePassed: args.baselinePassed, mutationErrors: args.mutationErrors.length, verifierErrors: args.verifierErrors.length, violations: args.violations, acceptedTargets: args.acceptedTargets }, supplementaryFinalGate: brief(r) },
      supplementaryGateStatus: r.overallStatus,
    };
  });
}
classifierControl("FV-M46",
  { applied: 12, baselinePassed: true, mutationErrors: [], verifierErrors: [], violations: [{ propertyId: "FV02-P02", violationCode: "CONTRACT_VIOLATION" }], acceptedTargets: [{ propertyId: "FV02-P01" }] },
  (row) => { row.violations = [{ propertyId: "FV02-P02", violationCode: "CONTRACT_VIOLATION" }]; });
classifierControl("FV-M47",
  { applied: 12, baselinePassed: true, mutationErrors: [], verifierErrors: [{ message: "TypeError: unrelated" }], violations: [{ propertyId: "FV02-P02", violationCode: "CONTRACT_VIOLATION" }], acceptedTargets: [{ propertyId: "FV02-P02" }] },
  (row) => { row.verifierErrors = 1; });
classifierControl("FV-M48",
  { applied: 12, baselinePassed: true, mutationErrors: [{ message: "mutator exploded" }], verifierErrors: [], violations: [], acceptedTargets: [{ propertyId: "FV02-P02" }] },
  (row) => { row.mutatorErrors = 1; });
classifierControl("FV-M49",
  { applied: 0, baselinePassed: true, mutationErrors: [], verifierErrors: [], violations: [], acceptedTargets: [{ propertyId: "FV02-P02" }] },
  (row) => { row.mutationApplicationCalls = 0; });
classifierControl("FV-M50",
  { applied: 12, baselinePassed: false, mutationErrors: [], verifierErrors: [], violations: [{ propertyId: "FV02-P02", violationCode: "CONTRACT_VIOLATION" }], acceptedTargets: [{ propertyId: "FV02-P02" }] },
  (row) => { row.baselinePassed = false; });

/* ── M54: 산술 표현 불가 vs 실현 불가능 분리 (EXT-FV02-06) ── */
addControl("FV-M54", (b) => {
  const branchFeasibleUnsafe = gate.classifyEnumBBranch({ jointFeasible: true, totalsSafe: false });
  const branchInfeasible = gate.classifyEnumBBranch({ jointFeasible: false, totalsSafe: false });
  const branchExact = gate.classifyEnumBBranch({ jointFeasible: true, totalsSafe: true });
  // 최종 게이트 카운터 주입: 실현 가능·산술 불가 1건을 실현 불가능으로 오분류해 기록한 결과
  const B = b.exhaustive.enumB;
  B.infeasibleCases -= 1; B.arithmeticUnrepresentableCases = 1; B.arithmeticMisclassifiedAsInfeasible = 1;
  for (const s of B.spaces) if (s.nRows === 4) { s.infeasibleCases -= 1; s.arithmeticUnrepresentableCases = 1; s.arithmeticMisclassifiedAsInfeasible = 1; }
  const r = evalFinal(b);
  return {
    actualVerdict: branchFeasibleUnsafe,
    evidence: {
      classifyFeasibleUnsafe: branchFeasibleUnsafe, classifyInfeasible: branchInfeasible, classifyFeasibleSafe: branchExact,
      separationOk: branchFeasibleUnsafe === "ARITHMETIC_UNREPRESENTABLE" && branchInfeasible === "PROVEN_INFEASIBLE" && branchExact === "EXACT_FUNDING_COMPARISON",
      supplementaryFinalGate: brief(r),
    },
    supplementaryGateStatus: r.overallStatus,
  };
});

const detectedCount = controls.filter((c) => c.detected === true).length;
const summary = {
  generatedAt: new Date().toISOString(),
  runIdentity: identityFor(runRecord),
  processResources: processResources(),
  elapsedMs: Date.now() - START,
  baselineWithoutNegativeControls: { overallStatus: baseline.overallStatus },
  total: controls.length,
  detectedCount,
  status: controls.length === contract.negativeControlSuite.required.length && detectedCount === controls.length ? "PASS" : "FAIL",
  controls,
};
const gateResult = gate.evaluateNegativeControlsGate(summary, { contract });
summary.gate = gateResult;
if (outPath) { mkdirSync(dirname(resolve(outPath)), { recursive: true }); writeFileSync(outPath, JSON.stringify(summary, null, 1)); }
console.log(JSON.stringify({ total: summary.total, detectedCount: summary.detectedCount, status: summary.status, gate: gateResult.status, missed: controls.filter((c) => !c.detected).map((c) => c.id) }, null, 1));
process.exit(gateResult.status === gate.STATUS.PASS ? 0 : 1);
