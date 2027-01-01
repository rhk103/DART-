/**
 * DART-FV-02.1 — 검증기 변이 시험 FV-M01~M28 실행기 (분류 계약 강화판, EXT-FV02-05·07)
 *
 *  · M01~M21: 제품 출력 변이 → 목표 속성(P01~P21)이 "계약 위반"으로 검출할 때만 KILLED.
 *  · M22~M28: 게이트 입력 변이 → 보강된 최종 게이트 함수가 거부할 때만 KILLED.
 *  · classifyMutant(감사 §7 참조 구현):
 *      정상 원본 실패 → INVALID_BASELINE · 변이 생성기 예외 → MUTATOR_ERROR · 검증기 내부 예외 → VERIFIER_ERROR
 *      변이 미적용 → NOT_EXERCISED · 허용 목표 속성·위반 코드 검출 → KILLED, 그 외 → SURVIVED
 *  · 문맥 수와 호출 수를 분리 기록(EXT-FV02-07): uniqueCorpusInputs · uniqueFundingContexts · uniqueMutatedContexts ·
 *    mutationApplicationCalls · propertyEvaluations · uniqueDetectedContexts.
 * 사용: node run_mutations_fv021.mjs --out results/mutations_fv021.json [--lab ...]
 */
import { writeFileSync, mkdirSync, readFileSync, existsSync, copyFileSync, appendFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { contract, loadRunRecord, identityFor, processResources } from "./lib_fv021_contract.mjs";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const PKG_DIR = resolve(`${SCRIPT_DIR}/..`);
const LAB = process.env.FV021_LAB ?? "/workspace/.tmp/dart_fv02_lab";
const args = { out: null };
for (let i = 2; i < process.argv.length; i += 1) if (process.argv[i] === "--out") args.out = process.argv[++i];

const core = await import("./lib_fv02_core.mjs");
const gen = await import("./lib_fv02_gen.mjs");
const props = await import("./lib_fv02_props.mjs");
const gate = await import("./gate_fv021.mjs");
const mut = await import("./lib_fv02_mutants.mjs");

process.env.DATABASE_URL = "postgres://fv02:fv02@127.0.0.1:5499/fv02";
process.env.NODE_ENV = "test";
const runRecord = loadRunRecord();
if (!runRecord) { console.error("RUN_RECORD_MISSING: init_run_fv021.mjs 를 먼저 실행하라"); process.exit(3); }
const fp = JSON.parse(readFileSync(`${LAB}/fingerprints.json`, "utf8"));
const bundlePath = `${LAB}/tree_r16g/artifacts/api-server/test/shared_r16g.mjs`;
const sha = createHash("sha256").update(readFileSync(bundlePath)).digest("hex");
if (sha !== fp.r16g.bundleSha256 || sha !== contract.target.bundleSha256) { console.error(`FINGERPRINT_BLOCK: bundle ${sha} != ${fp.r16g.bundleSha256}`); process.exit(3); }
const rawShared = await import(pathToFileURL(bundlePath).href);

/* ── 변이 코퍼스 문맥 구성 ── */
const corpus = gen.mutationCorpus();
const contexts = [];
for (const item of corpus) {
  const base = core.deriveContractModel({ ...item.extracted, fundingAmount: core.EOK });
  const joint = core.oracleJoint(base);
  const totals = core.independentTotals(base, joint);
  const fundings = new Set();
  fundings.add(props.forceWarnFunding(base));
  fundings.add(props.cleanFunding(base));
  fundings.add(core.EOK);
  if (totals.safe && joint.feasible && !joint.tooLarge) for (const b of core.boundaryFundingAmounts(totals.totalMin, totals.totalMax)) fundings.add(b);
  for (const f of fundings) contexts.push({ id: item.id, extracted: item.extracted, funding: f, options: undefined });
  for (const b of [1, 2]) contexts.push({ id: item.id, extracted: item.extracted, funding: props.forceWarnFunding(base), options: { ownershipCoverSearchBudget: b } });
}
const collisionCases = gen.collisionCases();
const propDefs = [props.P01, props.P02, props.P03, props.P04, props.P05, props.P06, props.P07, props.P08, props.P09, props.P10,
  props.P11, props.P12, props.P13, props.P14, props.P15, props.P16, props.P17, props.P19, props.P20, props.P21];

function collectRules(detail) {
  const rules = new Set();
  const scan = (obj) => {
    if (obj === null || obj === undefined) return;
    if (typeof obj === "string") { for (const m of obj.matchAll(/\b(W\d{2})\b/g)) rules.add(m[1]); return; }
    if (Array.isArray(obj)) { for (const x of obj) scan(x); return; }
    if (typeof obj === "object") {
      if (typeof obj.rule === "string") rules.add(obj.rule);
      if (typeof obj.label === "string") for (const m of obj.label.matchAll(/\b(W\d{2})\b/g)) rules.add(m[1]);
      for (const v of Object.values(obj)) scan(v);
    }
  };
  scan(detail);
  return [...rules].sort();
}

/* ── 기준선(정상 원본) 확인 — 셀(문맥×속성)별로 원본 통과를 먼저 확인한다(EXT-FV02-05 합격 기준 1·7).
 *  변이 코퍼스에는 탐색예산 제한 문맥이 의도적으로 포함돼 있어, 비목표 속성 P01/P02/P10 등은 정상 원본에서도
 *  보수적 부분결과(CONSERVATIVE_ONLY)로 실패한다. 원본에서 실패한 셀은 변이 검출로 인정하지 않고 제외하며,
 *  목표 속성에 원본 통과 셀이 하나도 없으면 INVALID_BASELINE 으로 처리한다. ── */
const BASELINE_START = Date.now();
let baselineEvaluations = 0;
const baselineFailCells = new Map(); // `${ctxKey}|${propId}` -> detail
const baselineVerifierErrorCells = new Map();
const baselineFailuresByProperty = {};
const baselineSamples = [];
function baselineCell(ctxKey, def, ctx) {
  baselineEvaluations += 1;
  let r;
  try { r = def.run(ctx); }
  catch (error) {
    baselineVerifierErrorCells.set(`${ctxKey}|${def.id}`, String(error && error.message ? error.message : error));
    baselineFailuresByProperty[def.id] = (baselineFailuresByProperty[def.id] ?? 0) + 1;
    return;
  }
  if (r.applicable && !r.ok) {
    baselineFailCells.set(`${ctxKey}|${def.id}`, r.detail);
    baselineFailuresByProperty[def.id] = (baselineFailuresByProperty[def.id] ?? 0) + 1;
    if (baselineSamples.length < 5) baselineSamples.push({ context: ctxKey, property: def.id, detail: r.detail });
  }
}
contexts.forEach((ctx, idx) => { const ctxKey = `ctx:${idx}:${ctx.id}`; for (const def of propDefs) baselineCell(ctxKey, def, { shared: rawShared, extracted: ctx.extracted, funding: ctx.funding, options: ctx.options, permSeed: 424242 }); });
for (const c of collisionCases) baselineCell(`collision:${c.id}`, props.P18, { shared: rawShared, extracted: c.extracted, options: undefined, collisionCase: c });
const baseline = {
  evaluations: baselineEvaluations,
  failureCount: baselineFailCells.size + baselineVerifierErrorCells.size,
  failuresByProperty: baselineFailuresByProperty,
  samples: baselineSamples,
  cellExclusionApplied: true,
  note: "변이 코퍼스에는 탐색예산 제한 문맥이 의도적으로 포함되어 비목표 속성이 정상 원본에서도 보수적 부분결과로 실패한다. (문맥,속성) 셀별로 원본 통과를 먼저 확인하고 원본 실패 셀은 검출로 인정하지 않는다.",
  elapsedMs: Date.now() - BASELINE_START,
};
console.log(`BASELINE cells: evaluations=${baseline.evaluations} failedCells=${baseline.failureCount} byProp=${JSON.stringify(baselineFailuresByProperty)}`);

const MUT_START = Date.now();
const mutantResults = [];
for (const m of mut.OUTPUT_MUTANTS) {
  const acceptedTargets = contract.mutationSuite.acceptedTargetsByMutant[m.id] ?? [];
  let mutationApplicationCalls = 0;
  let propertyEvaluations = 0;
  let baselineFailedCellsExcluded = 0;
  let targetBaselinePassEvaluations = 0;
  const mutationErrors = [];
  const verifierErrors = [];
  const violationsByKey = new Map();
  const mutatedContexts = new Set();
  const detectedContexts = new Set();
  let currentContextKey = null;
  const mutatedShared = {
    assessFinancialConsistency(input, options) {
      const real = rawShared.assessFinancialConsistency(input, options);
      if (!real) return real;
      const cloned = mut.deepClone(real);
      let changed = false;
      try { changed = m.mutate(cloned, input, options) === true; } catch (error) { mutationErrors.push({ context: currentContextKey, message: String(error && error.message ? error.message : error) }); return real; }
      if (!changed) return real;
      mutationApplicationCalls += 1;
      mutatedContexts.add(currentContextKey);
      return cloned;
    },
  };
  const runProp = (def, runCtx, ctxKey) => {
    currentContextKey = ctxKey;
    propertyEvaluations += 1;
    const cellKey = `${ctxKey}|${def.id}`;
    const baselineFailedCell = baselineFailCells.has(cellKey) || baselineVerifierErrorCells.has(cellKey);
    if (acceptedTargets.includes(def.id) && !baselineFailedCell) targetBaselinePassEvaluations += 1;
    let r;
    try { r = def.run(runCtx); }
    catch (error) {
      if (baselineFailedCell) { baselineFailedCellsExcluded += 1; return; }
      verifierErrors.push({ context: ctxKey, property: def.id, message: String(error && error.message ? error.message : error) });
      return;
    }
    if (r.applicable && !r.ok) {
      if (baselineFailedCell) { baselineFailedCellsExcluded += 1; return; }
      detectedContexts.add(ctxKey);
      const rules = collectRules(r.detail);
      const violationCode = rules.length > 0 ? rules.join("+") : "CONTRACT_VIOLATION";
      const key = `${def.id}|${violationCode}`;
      if (!violationsByKey.has(key)) violationsByKey.set(key, { propertyId: def.id, violationCode, firstDetail: r.detail });
    }
  };
  contexts.forEach((ctx, idx) => { for (const def of propDefs) runProp(def, { shared: mutatedShared, extracted: ctx.extracted, funding: ctx.funding, options: ctx.options, permSeed: 424242 }, `ctx:${idx}:${ctx.id}`); });
  for (const c of collisionCases) runProp(props.P18, { shared: mutatedShared, extracted: c.extracted, options: undefined, collisionCase: c }, `collision:${c.id}`);
  const violations = [...violationsByKey.values()].map((v) => ({ propertyId: v.propertyId, violationCode: v.violationCode }));
  // 목표 속성에 원본 통과 셀이 하나도 없으면 기준선 불성립(INVALID_BASELINE) — 그 외에는 원본 통과 셀에서만 검출을 집계했다
  const baselinePassed = acceptedTargets.length > 0 && targetBaselinePassEvaluations > 0;
  const classification = gate.classifyMutant({
    applied: mutationApplicationCalls,
    baselinePassed,
    mutationErrors,
    verifierErrors,
    violations,
    acceptedTargets: acceptedTargets.map((p) => ({ propertyId: p })),
  });
  const detectedBy = [...new Set(violations.map((v) => v.propertyId))].sort();
  const primaryDetected = acceptedTargets.length === 0 ? null : acceptedTargets.some((p) => detectedBy.includes(p));
  const targetDetected = violations.some((v) => acceptedTargets.includes(v.propertyId));
  const witnessRules = [...new Set(violations.flatMap((v) => (v.violationCode && v.violationCode !== "CONTRACT_VIOLATION" ? v.violationCode.split("+") : [])))].sort();
  const first = violationsByKey.values().next().value ?? null;
  mutantResults.push({
    id: m.id, name: m.name, kind: "OUTPUT_MUTANT", expects: m.expects,
    classification, killed: classification === "KILLED",
    baselinePassed,
    mutationApplicationCalls, verifierErrors: verifierErrors.length, mutatorErrors: mutationErrors.length,
    violations, acceptedTargets, targetDetected, detectedBy, primaryProperty: acceptedTargets, primaryDetected, witnessRules,
    firstEvidence: first ? { property: first.propertyId, violationCode: first.violationCode, detail: first.firstDetail } : null,
    counters: {
      uniqueCorpusInputs: corpus.length, uniqueFundingContexts: contexts.length, uniqueMutatedContexts: mutatedContexts.size,
      mutationApplicationCalls, propertyEvaluations, uniqueDetectedContexts: detectedContexts.size,
      baselineFailedCellsExcluded, targetBaselinePassEvaluations,
    },
    errorSamples: { mutationErrors: mutationErrors.slice(0, 2), verifierErrors: verifierErrors.slice(0, 2) },
  });
  console.log(`${m.id} ${m.name}: ${classification} appliedCalls=${mutationApplicationCalls} mutatedCtx=${mutatedContexts.size} evals=${propertyEvaluations} verifierErr=${verifierErrors.length} mutatorErr=${mutationErrors.length} target=${targetDetected} by=${detectedBy.join(",")}`);
}

/* ── 게이트 변이 M22~M28 (보강 게이트 함수 대상) ── */
function loadZ3Result() {
  const p = `${PKG_DIR}/results/z3_results_fv021.json`;
  return existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null;
}
function gateMutant(id) {
  const ev = [];
  const rec = (ok, detail) => ev.push({ ok: ok === true, detail });
  switch (id) {
    case "FV-M22": {
      const c1 = gate.classifyCompletedRun(null, 1000);
      const c2 = gate.classifyCompletedRun({ failed: false, numRuns: 0, numShrinks: 0 }, 1000);
      rec(c1 !== gate.STATUS.PASS, { classifyNull: c1 });
      rec(c2 !== gate.STATUS.PASS, { classifyZeroRuns: c2 });
      return { id, name: "결과 수집 실패", nameKo: "결과 수집 실패", detected: ev.every((e) => e.ok) && ev.length > 0, evidence: ev };
    }
    case "FV-M23": {
      let e1 = null; let e2 = null; let e3 = null;
      try { gate.validateCompletedRun({ failed: false, numRuns: 0, numShrinks: 0 }, 1000); } catch (error) { e1 = error.code; }
      try { gate.validateCompletedRun({ failed: false, numRuns: 999, numShrinks: 0 }, 1000); } catch (error) { e2 = error.code; }
      try { gate.validateCompletedRun({ failed: true, numRuns: 1000, numShrinks: 1 }, 1000); } catch (error) { e3 = error.code; }
      rec(e1 === "INCOMPLETE_TEST_RUN", { numRuns0: e1 });
      rec(e2 === "INCOMPLETE_TEST_RUN", { short: e2 });
      rec(e3 === "PROPERTY_FAILED", { failed: e3 });
      return { id, name: "시험 실행 0건", detected: ev.every((e) => e.ok), evidence: ev };
    }
    case "FV-M24": {
      const real = loadZ3Result();
      if (!real) { rec(false, { error: "z3_results_fv021.json missing" }); break; }
      const clone = (fn) => { const c = JSON.parse(JSON.stringify(real)); fn(c); return gate.evaluateZ3Gate(c, { contract }); };
      const zUnknown = clone((c) => { c.unknownCases = 1; });
      const zNodeModel = clone((c) => { c.solvedWith = "NODE_MODEL"; });
      const zModelDiff = clone((c) => { c.modelDerivationMismatchCount = 1; });
      rec(zUnknown.status === gate.STATUS.FAIL, { unknown: zUnknown.status, problems: zUnknown.problems.slice(0, 2) });
      rec(zNodeModel.status === gate.STATUS.FAIL, { nodeModel: zNodeModel.status });
      rec(zModelDiff.status === gate.STATUS.FAIL, { modelDiff: zModelDiff.status });
      return { id, name: "Z3 UNKNOWN을 합격 처리", detected: ev.every((e) => e.ok), evidence: ev };
    }
    case "FV-M25": {
      const expected = { productHead: fp.productHead, sharedR16gSha256: fp.r16g.sharedTsSha256 };
      const bad = gate.verifyFingerprints(expected, { productHead: fp.productHead, sharedR16gSha256: "0".repeat(64) });
      rec(bad.ok === false && bad.status === "BLOCKED_FINGERPRINT_MISMATCH", { mismatch: bad.status });
      const cp = spawnSync(process.execPath, [`${SCRIPT_DIR}/verify_fingerprints_fv021.mjs`, "--lab", LAB, "--override-actual-shared", "0".repeat(64)], { encoding: "utf8" });
      rec(cp.status === 3, { exitCode: cp.status, stderrTail: cp.stderr.slice(-200) });
      return { id, name: "소스 지문 불일치", detected: ev.every((e) => e.ok), evidence: ev };
    }
    case "FV-M26": {
      const tampered = `${LAB}/_tampered_bundle_FVM26_fv021.mjs`;
      copyFileSync(`${LAB}/build/shared_r16g.mjs`, tampered);
      appendFileSync(tampered, "\n// FV-M26_FV021 tampered bundle\n");
      const tamperedSha = createHash("sha256").update(readFileSync(tampered)).digest("hex");
      const bad = gate.verifyFingerprints({ bundleR16gSha256: fp.r16g.bundleSha256 }, { bundleR16gSha256: tamperedSha });
      rec(bad.ok === false && bad.status === "BLOCKED_FINGERPRINT_MISMATCH", { tamperedSha, expected: fp.r16g.bundleSha256, status: bad.status });
      const cp = spawnSync(process.execPath, [`${SCRIPT_DIR}/verify_fingerprints_fv021.mjs`, "--lab", LAB, "--override-actual-bundle-path", tampered], { encoding: "utf8" });
      rec(cp.status === 3, { exitCode: cp.status });
      return { id, name: "평가 번들 교체", detected: ev.every((e) => e.ok), evidence: ev };
    }
    case "FV-M27": {
      const base = [`${PKG_DIR}/results/properties_fv021.json`, `${PKG_DIR}/results/z3_results_fv021.json`, `${PKG_DIR}/results/regressions_fv021.json`];
      const present = base.filter((p) => existsSync(p));
      const missing = gate.checkRequiredFiles([...present, `${PKG_DIR}/results/__missing_FVM27_fv021__.json`]);
      const okCase = gate.checkRequiredFiles(present);
      rec(missing.ok === false && missing.status === gate.STATUS.INCOMPLETE, { missing: missing.missing });
      rec(okCase.ok === true && present.length === base.length, { presentCount: present.length });
      return { id, name: "필수 시험 결과 파일 누락", detected: ev.every((e) => e.ok), evidence: ev };
    }
    case "FV-M28": {
      const expected = { defectKind: "EXT-R15-01_MAX_UNDERCOUNT" };
      const unrelated = gate.verifyExpectedFailure({ unexpectedException: "TypeError: unrelated", detected: true, reproduced: true, fixedCandidatePassed: true, defectKind: expected.defectKind }, expected);
      const wrongKind = gate.verifyExpectedFailure({ defectKind: "SOMETHING_ELSE", detected: true, reproduced: true, fixedCandidatePassed: true }, expected);
      const notReproduced = gate.verifyExpectedFailure({ defectKind: expected.defectKind, detected: true, reproduced: false, fixedCandidatePassed: true }, expected);
      const good = gate.verifyExpectedFailure({ defectKind: expected.defectKind, detected: true, reproduced: true, fixedCandidatePassed: true }, expected);
      rec(unrelated.status === gate.STATUS.FAIL, { unrelated: unrelated.status });
      rec(wrongKind.status === gate.STATUS.FAIL, { wrongKind: wrongKind.status });
      rec(notReproduced.status === gate.STATUS.FAIL, { notReproduced: notReproduced.status });
      rec(good.status === gate.STATUS.EXPECTED_FAILURE_VERIFIED, { good: good.status });
      return { id, name: "기대 실패 대신 무관한 예외 발생", detected: ev.every((e) => e.ok), evidence: ev };
    }
    default: return null;
  }
}
for (const gm of mut.GATE_MUTANTS) {
  const r = gateMutant(gm.id);
  const cls = r.detected ? "KILLED" : "SURVIVED";
  mutantResults.push({
    id: r.id, name: r.name, kind: "GATE_MUTANT", expects: gm.expects,
    classification: cls, killed: cls === "KILLED", baselinePassed: true,
    mutationApplicationCalls: 1, verifierErrors: 0, mutatorErrors: 0,
    violations: r.detected ? [{ propertyId: "GATE", violationCode: gm.id }] : [],
    acceptedTargets: ["GATE"], targetDetected: r.detected,
    detectedBy: r.detected ? ["GATE"] : [], primaryProperty: ["GATE"], primaryDetected: r.detected, witnessRules: [],
    firstEvidence: r.evidence.find((e) => !e.ok) ?? r.evidence[0] ?? null,
    counters: { uniqueCorpusInputs: 0, uniqueFundingContexts: 0, uniqueMutatedContexts: 1, mutationApplicationCalls: 1, propertyEvaluations: r.evidence.length, uniqueDetectedContexts: r.detected ? 1 : 0 },
    errorSamples: { mutationErrors: [], verifierErrors: [] },
  });
  console.log(`${r.id} ${r.name}: ${cls}`);
}

const classificationCount = (c) => mutantResults.filter((x) => x.classification === c).length;
const summary = {
  generatedAt: new Date().toISOString(),
  runIdentity: identityFor(runRecord),
  processResources: processResources(),
  elapsedMs: Date.now() - MUT_START,
  baseline,
  corpus: { items: corpus.length, contexts: contexts.length, collisionCases: collisionCases.length },
  total: mutantResults.length,
  killed: classificationCount("KILLED"),
  survived: mutantResults.length - classificationCount("KILLED"),
  classificationCounts: { KILLED: classificationCount("KILLED"), SURVIVED: classificationCount("SURVIVED"), NOT_EXERCISED: classificationCount("NOT_EXERCISED"), VERIFIER_ERROR: classificationCount("VERIFIER_ERROR"), MUTATOR_ERROR: classificationCount("MUTATOR_ERROR"), INVALID_BASELINE: classificationCount("INVALID_BASELINE") },
  killedIds: mutantResults.filter((x) => x.classification === "KILLED").map((x) => x.id),
  survivedIds: mutantResults.filter((x) => x.classification !== "KILLED").map((x) => x.id),
  status: mutantResults.length === contract.mutationSuite.requiredIds.length && mutantResults.every((x) => x.classification === "KILLED") ? "PASS_ALL_MUTANTS_KILLED" : "SURVIVORS_PRESENT",
  mutants: mutantResults,
};
const gateResult = gate.evaluateMutationsGate(summary, { contract });
summary.gate = gateResult;
if (args.out) { mkdirSync(dirname(resolve(args.out)), { recursive: true }); writeFileSync(args.out, JSON.stringify(summary, null, 1)); }
console.log(JSON.stringify({ total: summary.total, killed: summary.killed, survived: summary.survived, survivedIds: summary.survivedIds, classificationCounts: summary.classificationCounts, status: summary.status, gate: gateResult.status }, null, 1));
process.exit(gateResult.status === gate.STATUS.PASS ? 0 : 1);
