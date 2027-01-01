/**
 * DART-FV-02.1 — FV02-P01~P24 속성 실행기 (게이트 계약 강화판)
 *  · FV-02 실행기와 같은 속성·같은 시드·같은 생성 분포를 그대로 실행한다(기대 완화 없음).
 *  · 추가(EXT-FV02-01): 결정적 속성 P18·P22·P23·P24 도 세부 시험 ID 를 subcases 로 고정 기록한다.
 *  · 추가(EXT-FV02-04): 결과 JSON 에 runIdentity(runId·후보 tree·번들 지문·계약·입력 코퍼스 SHA)를 결박한다.
 *  · 요청 실행량은 계약(contract_fv021.json) 값만 허용한다 — 결과 파일이 스스로 요구량을 정의하지 못한다.
 *
 * 사용(격리 env): env -i PATH=... HOME=... FV021_LAB=... DATABASE_URL=dummy NODE_ENV=test node scripts/run_properties_fv021.mjs --out results/properties_fv021.json
 */
import { writeFileSync, mkdirSync, readFileSync, existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createHash } from "node:crypto";
import { contract, loadRunRecord, identityFor, processResources } from "./lib_fv021_contract.mjs";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const LAB = process.env.FV021_LAB ?? "/workspace/.tmp/dart_fv02_lab";
const VENDOR_FC = `${SCRIPT_DIR}/vendor/node_modules/fast-check/lib/fast-check.js`;
const fcMod = await import(pathToFileURL(VENDOR_FC).href);
const fc = fcMod.default ?? fcMod;
const core = await import("./lib_fv02_core.mjs");
const gen = await import("./lib_fv02_gen.mjs");
const props = await import("./lib_fv02_props.mjs");
const gate = await import("./gate_fv021.mjs");
const witness = await import("./lib_fv02_witness.mjs");

const args = { out: null, runs: contract.propertySuite.requestedRunsPerProperty, seed: contract.propertySuite.seed, z3Cases: `${SCRIPT_DIR}/../results/z3_cases_fv021.json`, z3Results: `${SCRIPT_DIR}/../results/z3_results_fv021.json` };
for (let i = 2; i < process.argv.length; i += 1) {
  if (process.argv[i] === "--out") args.out = process.argv[++i];
  else if (process.argv[i] === "--runs") args.runs = Number(process.argv[++i]);
  else if (process.argv[i] === "--seed") args.seed = Number(process.argv[++i]);
  else if (process.argv[i] === "--z3-cases") args.z3Cases = process.argv[++i];
  else if (process.argv[i] === "--z3-results") args.z3Results = process.argv[++i];
}
if (args.runs !== contract.propertySuite.requestedRunsPerProperty) {
  console.error(`CONTRACT_MISMATCH: --runs=${args.runs} != contract ${contract.propertySuite.requestedRunsPerProperty}`);
  process.exit(2);
}
if (args.seed !== contract.propertySuite.seed) {
  console.error(`CONTRACT_MISMATCH: --seed=${args.seed} != contract ${contract.propertySuite.seed}`);
  process.exit(2);
}
const runRecord = loadRunRecord();
if (!runRecord) { console.error("RUN_RECORD_MISSING: init_run_fv021.mjs 를 먼저 실행하라"); process.exit(3); }

/* ── 실행 전 지문 결박(EXT-FV01-07 유지) + 격리 env 확인(EXT-FV01-08 유지) ── */
process.env.DATABASE_URL = "postgres://fv02:fv02@127.0.0.1:5499/fv02";
process.env.NODE_ENV = "test";
const sensitiveEnv = Object.keys(process.env).filter((k) => /SECRET|TOKEN|API_KEY|PASSWORD|POSTGRES|PGPASS|AWS_|GEMINI|OPENAI|ANTHROPIC|GH_TOKEN|GITHUB/i.test(k));
const fingerprintFile = `${LAB}/fingerprints.json`;
if (!existsSync(fingerprintFile)) { console.error("FINGERPRINT_BLOCK: fingerprints.json missing"); process.exit(3); }
const fp = JSON.parse(readFileSync(fingerprintFile, "utf8"));
const bundlePath = `${LAB}/tree_r16g/artifacts/api-server/test/shared_r16g.mjs`;
const buildCopyPath = `${LAB}/build/shared_r16g.mjs`;
const actualBundleSha = createHash("sha256").update(readFileSync(bundlePath)).digest("hex");
const buildCopySha = createHash("sha256").update(readFileSync(buildCopyPath)).digest("hex");
if (actualBundleSha !== fp.r16g.bundleSha256 || buildCopySha !== fp.r16g.bundleSha256) {
  console.error(`FINGERPRINT_BLOCK: bundle sha import=${actualBundleSha} build=${buildCopySha} != fingerprint ${fp.r16g.bundleSha256}`);
  process.exit(3);
}
if (process.env.FV02_BUNDLE_OVERRIDE || process.env.FV021_BUNDLE_OVERRIDE) { console.error("FINGERPRINT_BLOCK: bundle override not permitted"); process.exit(3); }
const shared = await import(pathToFileURL(bundlePath).href);

const envIsolation = { sensitiveEnvKeysPresent: sensitiveEnv, DATABASE_URL: process.env.DATABASE_URL, NODE_ENV: process.env.NODE_ENV, bundleSha256Verified: actualBundleSha };

const ARB = {
  P01: gen.coreSpecArb, P02: gen.coreSpecArb, P03: gen.coreSpecArb, P04: gen.coreSpecArb, P05: gen.infeasibleSpecArb,
  P06: gen.coreSpecArb, P07: gen.coreSpecArb, P08: gen.coreSpecArb, P09: gen.coreSpecArb, P10: gen.coreSpecArb,
  P11: gen.coreSpecArb, P12: gen.coreSpecArb, P13: gen.cleanSpecArb, P14: gen.heldSpecArb, P15: gen.heldSpecArb,
  P16: gen.zeroMissingSpecArb, P17: gen.mixSpecArb, P19: gen.coreSpecArb, P20: gen.freeMultiSpecArb, P21: gen.coreSpecArb,
};
function buildExtracted(spec) { return gen.buildCoreExtracted(spec); }
function chooseFunding(strategy, extracted, index) {
  const input = { ...extracted, fundingAmount: core.EOK };
  const model = core.deriveContractModel(input);
  const joint = core.oracleJoint(model);
  const totals = core.independentTotals(model, joint);
  const ev = { model, joint, totals };
  if (strategy === "forceWarn") return props.forceWarnFunding(model);
  if (strategy === "clean") return props.cleanFunding(model);
  if (strategy === "boundary") return props.boundaryPick(ev, index);
  if (strategy === "mixed") {
    const m = index % 3;
    if (m === 0) return props.boundaryPick(ev, index);
    if (m === 1) return props.forceWarnFunding(model);
    return props.cleanFunding(model);
  }
  return core.AMOUNT_POOL[0];
}

const propDefs = [props.P01, props.P02, props.P03, props.P04, props.P05, props.P06, props.P07, props.P08, props.P09, props.P10,
  props.P11, props.P12, props.P13, props.P14, props.P15, props.P16, props.P17, props.P19, props.P20, props.P21];

const results = [];
const START = Date.now();
let p4bRawEqualCount = 0; let p4bRawDiffCount = 0; const p4bDiffSamples = [];

for (const def of propDefs) {
  const arb = ARB[def.id.slice(-3)] ?? gen.coreSpecArb;
  const started = Date.now();
  const specs = await fc.sample(arb(fc), { numRuns: args.runs, seed: args.seed + Number(def.id.slice(-2)) * 7919 });
  const stat = { property: def.id, name: def.name, generated: specs.length, applicable: 0, asserted: 0, skipped: 0, failed: 0, cleanControls: 0, firstFailures: [], elapsedMs: 0 };
  for (let i = 0; i < specs.length; i += 1) {
    const extracted = buildExtracted(specs[i]);
    let funding;
    try { funding = chooseFunding(def.strategy, extracted, i); } catch (error) { stat.skipped += 1; continue; }
    const options = def.id === "FV02-P06" ? { ownershipCoverSearchBudget: [1, 2, 3, 5, 8, 13][i % 6] } : undefined;
    const ctx = { shared, extracted, funding, options, permSeed: (args.seed + i * 104729) >>> 0 };
    let r;
    try { r = def.run(ctx); } catch (error) { r = { applicable: true, assertions: 1, ok: false, detail: { exception: String(error && error.stack ? error.stack.split("\n").slice(0, 3) : error) } }; }
    if (r.applicable) {
      stat.applicable += 1; stat.asserted += r.assertions ?? 1;
      if (r.clean) stat.cleanControls += 1;
      if (!r.ok) { stat.failed += 1; if (stat.firstFailures.length < 3) stat.firstFailures.push({ index: i, funding, spec: specs[i], detail: r.detail }); }
    } else stat.skipped += 1;
    if (def.id === "FV02-P21" && typeof r.p4bRawEqual === "boolean") {
      if (r.p4bRawEqual) p4bRawEqualCount += 1; else { p4bRawDiffCount += 1; if (p4bDiffSamples.length < 3) p4bDiffSamples.push({ index: i, spec: specs[i], funding }); }
    }
  }
  stat.elapsedMs = Date.now() - started;
  stat.complete = stat.generated === args.runs && stat.generated > 0;
  results.push(stat);
  console.log(`${def.id} ${def.name}: gen=${stat.generated} app=${stat.applicable} asserted=${stat.asserted} skip=${stat.skipped} fail=${stat.failed} (${stat.elapsedMs}ms)`);
}

/* ───────────── P18 행 식별자 충돌(결정적, 세부 시험 ID 고정 기록) ───────────── */
{
  const cases = gen.collisionCases();
  const stat = { property: "FV02-P18", name: props.P18.name, generated: cases.length, applicable: 0, asserted: 0, skipped: 0, failed: 0, cleanControls: 0, firstFailures: [], elapsedMs: 0, subcases: [] };
  const t0 = Date.now();
  for (const c of cases) {
    const r = props.P18.run({ shared, extracted: c.extracted, options: undefined, collisionCase: c });
    const ok = r.applicable ? r.ok === true : false;
    stat.subcases.push({ id: c.id, ok, detail: ok ? undefined : { applicable: r.applicable, detail: r.detail ?? null } });
    if (r.applicable) { stat.applicable += 1; stat.asserted += r.assertions ?? 1; if (!r.ok) { stat.failed += 1; if (stat.firstFailures.length < 3) stat.firstFailures.push({ case: c.id, detail: r.detail }); } } else stat.skipped += 1;
  }
  stat.elapsedMs = Date.now() - t0; stat.complete = stat.generated === cases.length;
  results.push(stat);
  console.log(`FV02-P18: gen=${stat.generated} app=${stat.applicable} fail=${stat.failed} (${stat.elapsedMs}ms)`);
}

/* ───────────── P22 탐색 예산·깊이 경계(결정적, 안정 세부 ID) ───────────── */
{
  const t0 = Date.now();
  const stat = { property: "FV02-P22", name: "탐색 예산 경계(미완료 확정 금지)", generated: 0, applicable: 0, asserted: 0, skipped: 0, failed: 0, cleanControls: 0, firstFailures: [], elapsedMs: 0, subcases: [] };
  const assess = (extracted, funding, options, withOracle = false) => {
    const input = { ...extracted, fundingAmount: funding };
    const a = shared.assessFinancialConsistency(input, options);
    const snap = core.snapshotTotal(a);
    if (!withOracle) return { snap };
    const model = core.deriveContractModel(input);
    const joint = core.oracleJoint(model);
    const totals = core.independentTotals(model, joint);
    return { model, joint, totals, snap };
  };
  const record = (id, ok, detail) => { stat.generated += 1; stat.applicable += 1; stat.asserted += 1; if (!ok) { stat.failed += 1; stat.firstFailures.push({ id, detail }); } stat.subcases.push({ id, ok, detail: ok ? undefined : detail }); };
  const conflictInput = gen.buildCoreExtracted({ rows: [{ kind: "jointStrong", g: 0, cell: 0, amount: 0 }, { kind: "jointStrong", g: 0, cell: 0, amount: 1 }] });
  const funding = core.EOK;
  const base = assess(conflictInput, funding, undefined, true);
  record("budget.base.complete", base.snap && base.snap.feasibleMinStatus === "EXACT" && base.snap.minProof.interpretationCountsState === "COMPLETE", { minS: base.snap?.feasibleMinStatus });
  const S = base.snap?.minProof?.searchSteps;
  for (const [id, b] of [["budget.N-1", S - 1], ["budget.N", S], ["budget.N+1", S + 1]]) {
    const ev = assess(conflictInput, funding, { ownershipCoverSearchBudget: b }, true);
    const s = ev.snap;
    if (b < S) {
      const ok = s.feasibleMinStatus === "CONSERVATIVE_ONLY" && s.minProof.interpretationCountsState === "PARTIAL_BUDGET_ABORTED"
        && s.minProof.reason === "SEARCH_BUDGET_EXCEEDED" && s.feasibleMaximumStatus !== "EXACT" && s.optimizationState !== "EXACT"
        && s.minProof.searchBudget === b && s.minProof.searchSteps > b;
      record(id, ok, { b, S, minS: s.feasibleMinStatus, ic: s.minProof.interpretationCountsState, reason: s.minProof.reason, maxS: s.feasibleMaximumStatus, steps: s.minProof.searchSteps });
    } else {
      const ok = s.feasibleMinStatus === "EXACT" && s.possibleTotalMin === ev.totals.totalMin && s.feasibleMaximum === ev.totals.totalMax
        && s.minProof.interpretationCountsState === "COMPLETE" && s.feasibleMaximumStatus === "EXACT" && s.minProof.searchBudget === b;
      record(id, ok, { b, S, minS: s.feasibleMinStatus, min: s.possibleTotalMin, oracle: ev.totals.totalMin, max: s.feasibleMaximum });
    }
  }
  for (const [b, capped, budgetExpect] of [[399999, false, 399999], [400000, false, 400000], [400001, true, 400000], [500000, true, 400000]]) {
    const ev = assess(conflictInput, funding, { ownershipCoverSearchBudget: b });
    const p = ev.snap.minProof;
    record(`cap.${b}`, p.searchBudgetRequested === b && p.searchBudgetWasCapped === capped && p.searchBudget === budgetExpect && p.searchBudgetCap === 400000, { req: p.searchBudgetRequested, capped: p.searchBudgetWasCapped, budget: p.searchBudget, cap: p.searchBudgetCap });
  }
  for (const [n, expectReason, expectDepth] of [[127, "SEARCH_BUDGET_EXCEEDED", 127], [128, "SEARCH_BUDGET_EXCEEDED", 128], [129, "RECURSION_DEPTH_EXCEEDED", 129]]) {
    const ev = assess(gen.depthExtracted(n), funding, undefined);
    const s = ev.snap;
    const depthObs = s.minProof.maxRecursionDepthObserved;
    const ok = s.minProof.reason === expectReason && depthObs === expectDepth
      && s.minProof.recursionDepthLimit === 128 && s.feasibleMinStatus === "CONSERVATIVE_ONLY" && s.feasibleMaximumStatus !== "EXACT"
      && (expectReason === "RECURSION_DEPTH_EXCEEDED"
        ? (s.minProof.interpretationCountsState === "PARTIAL_RECURSION_DEPTH_ABORTED" && s.ownershipAmbiguityCodes.includes("OWNERSHIP_COVER_RECURSION_DEPTH_EXCEEDED"))
        : (s.minProof.interpretationCountsState === "PARTIAL_BUDGET_ABORTED" && s.ownershipAmbiguityCodes.includes("OWNERSHIP_COVER_SEARCH_BUDGET_EXCEEDED")));
    record(`depth.${n}`, ok, { reason: s.minProof.reason, ic: s.minProof.interpretationCountsState, depth: depthObs, limit: s.minProof.recursionDepthLimit, amb: s.ownershipAmbiguityCodes });
  }
  stat.elapsedMs = Date.now() - t0; stat.complete = stat.generated > 0;
  results.push(stat);
  console.log(`FV02-P22: gen=${stat.generated} fail=${stat.failed} (${stat.elapsedMs}ms)`);
}

/* ───────────── P23 대형 해석 조합 안전 강등(결정적) ───────────── */
{
  const t0 = Date.now();
  const stat = { property: "FV02-P23", name: "대형 해석 조합(안전 강등)", generated: 0, applicable: 0, asserted: 0, skipped: 0, failed: 0, cleanControls: 0, firstFailures: [], elapsedMs: 0, subcases: [] };
  const record = (id, ok, detail) => { stat.generated += 1; stat.applicable += 1; stat.asserted += 1; if (!ok) { stat.failed += 1; stat.firstFailures.push({ id, detail }); } stat.subcases.push({ id, ok, detail: ok ? undefined : detail }); };
  const run = (choiceCounts) => {
    const extracted = gen.combinationExtracted(choiceCounts);
    const input = { ...extracted, fundingAmount: core.EOK };
    const model = core.deriveContractModel(input);
    const joint = core.oracleJoint(model, { maxInterpretations: 5000 });
    const a = shared.assessFinancialConsistency(input);
    return { snap: core.snapshotTotal(a), joint, model };
  };
  const r1023 = run([3, 11, 31]);
  record("comb.1023", r1023.snap.feasibleMinStatus === "EXACT" && r1023.snap.feasibleMaximumStatus === "EXACT"
    && r1023.snap.possibleTotalMin === r1023.joint.min && r1023.snap.feasibleMaximum === r1023.joint.max
    && r1023.snap.minProof.acceptedInterpretations === 1023 && r1023.snap.minProof.interpretationCountsState === "COMPLETE", { min: r1023.snap.possibleTotalMin, max: r1023.snap.feasibleMaximum, acc: r1023.snap.minProof.acceptedInterpretations });
  const r1024 = run([2, 2, 2, 2, 2, 2, 2, 2, 2, 2]);
  record("comb.1024", r1024.snap.feasibleMinStatus === "EXACT" && r1024.snap.feasibleMaximumStatus === "EXACT"
    && r1024.snap.possibleTotalMin === r1024.joint.min && r1024.snap.feasibleMaximum === r1024.joint.max
    && r1024.snap.minProof.acceptedInterpretations === 1024 && r1024.snap.minProof.interpretationCountsState === "COMPLETE", { min: r1024.snap.possibleTotalMin, max: r1024.snap.feasibleMaximum, acc: r1024.snap.minProof.acceptedInterpretations });
  const r1025 = run([5, 5, 41]);
  record("comb.1025", r1025.snap.feasibleMinStatus === "CONSERVATIVE_ONLY" && r1025.snap.minProof.interpretationCountsState === "NOT_RUN"
    && r1025.snap.minProof.reason === "COMBINATION_LIMIT_EXCEEDED" && r1025.snap.feasibleMaximumStatus === "RELAXED_UPPER_BOUND"
    && r1025.snap.feasibleMaximum === null && r1025.snap.feasibilityState === "NOT_ESTABLISHED" && r1025.snap.optimizationState === "NOT_RUN"
    && r1025.snap.fundingComparison === "UNKNOWN" && r1025.snap.minProof.acceptedInterpretations === 0, { minS: r1025.snap.feasibleMinStatus, reason: r1025.snap.minProof.reason, ic: r1025.snap.minProof.interpretationCountsState, maxS: r1025.snap.feasibleMaximumStatus, fs: r1025.snap.feasibilityState, fc: r1025.snap.fundingComparison });
  stat.elapsedMs = Date.now() - t0; stat.complete = stat.generated === 3;
  results.push(stat);
  console.log(`FV02-P23: gen=${stat.generated} fail=${stat.failed} (${stat.elapsedMs}ms)`);
}

/* ───────────── P24 모델 재도출 독립성(불일치 시 실패, 세부 ID 고정) ───────────── */
{
  const t0 = Date.now();
  const stat = { property: "FV02-P24", name: "모델 재도출 독립성(불일치 시 실패)", generated: 0, applicable: 0, asserted: 0, skipped: 0, failed: 0, cleanControls: 0, firstFailures: [], elapsedMs: 0, subcases: [] };
  const rec = (id, ok, detail) => { stat.generated += 1; stat.applicable += 1; stat.asserted += 1; if (!ok) { stat.failed += 1; stat.firstFailures.push({ id, detail }); } stat.subcases.push({ id, ok, detail: ok ? undefined : detail }); };
  if (!existsSync(args.z3Cases) || !existsSync(args.z3Results)) {
    rec("z3.files", false, { z3Cases: existsSync(args.z3Cases), z3Results: existsSync(args.z3Results) });
  } else {
    const cases = JSON.parse(readFileSync(args.z3Cases, "utf8"));
    const res = JSON.parse(readFileSync(args.z3Results, "utf8"));
    rec("z3.count", res.totalCases === cases.cases.length && res.totalCases > 0, { results: res.totalCases, cases: cases.cases.length });
    rec("z3.unknown", res.unknownCases === 0, { unknownCases: res.unknownCases });
    rec("z3.threeWay", res.threeWayMismatchCount === 0 && res.oracleVsSharedMismatches === 0, { threeWay: res.threeWayMismatchCount, oracleVsShared: res.oracleVsSharedMismatches });
    rec("z3.modelDerivation", res.modelDerivationMismatchCount === 0, { modelDerivationMismatchCount: res.modelDerivationMismatchCount });
    rec("z3.pythonModelUsed", res.solvedWith === "PYTHON_DERIVED_MODEL", { solvedWith: res.solvedWith });
    const bad = (res.results ?? []).filter((r) => (r.z3.status === "sat") !== (r.oracle.feasible === true)
      || (r.oracle.feasible && (r.z3.min !== r.oracle.min || r.z3.max !== r.oracle.max)));
    rec("z3.perCase", bad.length === 0, { bad: bad.length, sample: bad.slice(0, 2).map((b) => b.id) });
    const probeMismatch = gate.detectModelDerivationMismatch(
      { fixedUnits: [{ unitKey: "group:G0", amount: 100 }], conflictUnits: [], unresolvedRows: [] },
      { fixedUnits: [{ unitKey: "group:G0", amount: 101 }], conflictUnits: [], unresolvedRows: [] },
    );
    rec("z3.mismatchDetector", probeMismatch.detected === true, probeMismatch);
  }
  stat.elapsedMs = Date.now() - t0; stat.complete = true;
  results.push(stat);
  console.log(`FV02-P24: gen=${stat.generated} fail=${stat.failed} (${stat.elapsedMs}ms)`);
}

const totalElapsed = Date.now() - START;
const bundleVerified = actualBundleSha === contract.target.bundleSha256 && buildCopySha === contract.target.bundleSha256 && runRecord.bundleSha256 === contract.target.bundleSha256;
const summary = {
  generatedAt: new Date().toISOString(),
  runIdentity: identityFor(runRecord),
  processResources: processResources(),
  tool: "fast-check 5.0.1 (vendored) + deterministic boundary suites",
  seed: args.seed,
  runsPerProperty: args.runs,
  lab: LAB,
  envIsolation,
  properties: results,
  totals: {
    generated: results.reduce((s, r) => s + r.generated, 0),
    applicable: results.reduce((s, r) => s + r.applicable, 0),
    asserted: results.reduce((s, r) => s + r.asserted, 0),
    skipped: results.reduce((s, r) => s + r.skipped, 0),
    failed: results.reduce((s, r) => s + r.failed, 0),
    cleanControls: results.reduce((s, r) => s + (r.cleanControls ?? 0), 0),
  },
  p4bRawObservation: { rawEqualCases: p4bRawEqualCount, rawDifferentCases: p4bRawDiffCount, samples: p4bDiffSamples, note: "FV01-NEW-01(가상 최대 키 #index 순서 의존) 보존 관찰 — 합격 기준 아님" },
  elapsedMs: totalElapsed,
};
const gateStatus = gate.evaluatePropertiesGate(summary, { contract, bundleShaVerified: bundleVerified });
summary.gate = gateStatus;
if (args.out) { mkdirSync(dirname(resolve(args.out)), { recursive: true }); writeFileSync(args.out, JSON.stringify(summary, null, 1)); }
console.log(JSON.stringify({ totals: summary.totals, gate: gateStatus, elapsedMs: totalElapsed }, null, 1));
process.exit(gateStatus.status === gate.STATUS.PASS ? 0 : 1);
