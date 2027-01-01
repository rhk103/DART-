/**
 * DART-FV-02 — 검증기 자체 변이 시험 FV-M01~M28 실행기
 *  · OUTPUT_MUTANTS(M01~M21): 실제 R16-G 출력을 변이 래퍼로 오염 → 속성·증거 검증기(P01~P21)가 검출하는지.
 *  · GATE_MUTANTS(M22~M28): 게이트 입력 변이 → 게이트가 거부(FAIL/INCOMPLETE/BLOCK)하는지.
 * 사용: node run_mutations_fv02.mjs --out results/mutations_fv02.json [--lab ...]
 */
import { writeFileSync, mkdirSync, readFileSync, existsSync, copyFileSync, appendFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createHash } from "node:crypto";
import { execFileSync, spawnSync } from "node:child_process";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const PKG_DIR = resolve(`${SCRIPT_DIR}/..`);
const LAB = process.env.FV02_LAB ?? "/workspace/.tmp/dart_fv02_lab";
const args = { out: null };
for (let i = 2; i < process.argv.length; i += 1) if (process.argv[i] === "--out") args.out = process.argv[++i];

const core = await import("./lib_fv02_core.mjs");
const gen = await import("./lib_fv02_gen.mjs");
const props = await import("./lib_fv02_props.mjs");
const gate = await import("./gate_fv02.mjs");
const mut = await import("./lib_fv02_mutants.mjs");

process.env.DATABASE_URL = "postgres://fv02:fv02@127.0.0.1:5499/fv02";
process.env.NODE_ENV = "test";
const fp = JSON.parse(readFileSync(`${LAB}/fingerprints.json`, "utf8"));
const bundlePath = `${LAB}/tree_r16g/artifacts/api-server/test/shared_r16g.mjs`;
const sha = createHash("sha256").update(readFileSync(bundlePath)).digest("hex");
if (sha !== fp.r16g.bundleSha256) { console.error(`FINGERPRINT_BLOCK: bundle ${sha} != ${fp.r16g.bundleSha256}`); process.exit(3); }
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

const PRIMARY = {
  "FV-M01": ["FV02-P02"], "FV-M02": ["FV02-P01"], "FV-M03": ["FV02-P02"], "FV-M04": ["FV02-P04"], "FV-M05": ["FV02-P07"],
  "FV-M06": ["FV02-P08"], "FV-M07": ["FV02-P07", "FV02-P08", "FV02-P09"], "FV-M08": ["FV02-P12"], "FV-M09": ["FV02-P10"],
  "FV-M10": ["FV02-P10"], "FV-M11": ["FV02-P06"], "FV-M12": ["FV02-P06"], "FV-M13": ["FV02-P04"], "FV-M14": ["FV02-P03"],
  "FV-M15": ["FV02-P03"], "FV-M16": ["FV02-P04"], "FV-M17": ["FV02-P19"], "FV-M18": ["FV02-P14"], "FV-M19": ["FV02-P15"],
  "FV-M20": ["FV02-P04"], "FV-M21": ["FV02-P11"],
};
const MUT_START = Date.now();
const mutantResults = [];
for (const m of mut.OUTPUT_MUTANTS) {
  let applied = 0;
  const mutatedShared = {
    assessFinancialConsistency(input, options) {
      const real = rawShared.assessFinancialConsistency(input, options);
      if (!real) return real;
      const cloned = mut.deepClone(real);
      let changed = false;
      try { changed = m.mutate(cloned, input, options) === true; } catch (error) { changed = false; }
      if (!changed) return real;
      applied += 1;
      return cloned;
    },
  };
  const failedBy = new Map(); // propId -> {count, firstDetail}
  const runProp = (def, ctx) => {
    let r;
    try { r = def.run({ shared: mutatedShared, ...ctx }); } catch (error) { r = { applicable: true, assertions: 1, ok: false, detail: { exception: String(error && error.message ? error.message : error) } }; }
    if (r.applicable && !r.ok) {
      const prev = failedBy.get(def.id) ?? { count: 0, firstDetail: null };
      prev.count += 1; if (prev.firstDetail === null) prev.firstDetail = r.detail;
      failedBy.set(def.id, prev);
    }
  };
  for (const ctx of contexts) {
    for (const def of propDefs) runProp(def, { extracted: ctx.extracted, funding: ctx.funding, options: ctx.options, permSeed: 424242 });
  }
  for (const c of collisionCases) runProp(props.P18, { extracted: c.extracted, funding: core.EOK, options: undefined, collisionCase: c });

  const detectedBy = [...failedBy.keys()].sort();
  const rules = new Set();
  for (const [id, info] of failedBy) { for (const r of collectRules(info.firstDetail)) rules.add(r); if (id === "FV02-P03" || id === "FV02-P04") for (const r of collectRules(info.firstDetail)) rules.add(r); }
  const firstId = detectedBy[0] ?? null;
  const primary = PRIMARY[m.id] ?? [];
  mutantResults.push({
    id: m.id, name: m.name, kind: "OUTPUT_MUTANT", expects: m.expects, corpusContexts: contexts.length,
    appliedContexts: applied, killed: detectedBy.length > 0, detectedBy, primaryProperty: primary,
    primaryDetected: primary.length === 0 ? null : primary.some((p) => detectedBy.includes(p)),
    witnessRules: [...rules].sort(),
    firstEvidence: firstId ? { property: firstId, detail: failedBy.get(firstId).firstDetail } : null,
    survivedReason: detectedBy.length > 0 ? null : (applied === 0 ? "NOT_APPLIED_TO_CORPUS (변이 조건을 만족하는 문맥 없음 — 미검증으로 분류)" : "SURVIVED (동등 변이 또는 검출 공백)"),
  });
  console.log(`${m.id} ${m.name}: ${detectedBy.length > 0 ? "KILLED" : "SURVIVED"} applied=${applied} by=${detectedBy.join(",")} rules=${[...rules].join(",")}`);
}

/* ── 게이트 변이 M22~M28 ── */
function gateMutant(id) {
  const ev = [];
  const rec = (ok, detail) => ev.push({ ok: ok === true, detail });
  switch (id) {
    case "FV-M22": {
      const c1 = gate.classifyCompletedRun(null, 1000);
      const c2 = gate.classifyCompletedRun({ failed: false, numRuns: 0, numShrinks: 0 }, 1000);
      rec(c1 !== gate.STATUS.PASS, { classifyNull: c1 });
      rec(c2 !== gate.STATUS.PASS, { classifyZeroRuns: c2 });
      return { id, name: "결과 수집 실패", killed: ev.every((e) => e.ok) && ev.length > 0, detectedBy: ["GATE:validateCompletedRun/classifyCompletedRun"], evidence: ev };
    }
    case "FV-M23": {
      let e1 = null; let e2 = null; let e3 = null;
      try { gate.validateCompletedRun({ failed: false, numRuns: 0, numShrinks: 0 }, 1000); } catch (error) { e1 = error.code; }
      try { gate.validateCompletedRun({ failed: false, numRuns: 999, numShrinks: 0 }, 1000); } catch (error) { e2 = error.code; }
      try { gate.validateCompletedRun({ failed: true, numRuns: 1000, numShrinks: 1 }, 1000); } catch (error) { e3 = error.code; }
      rec(e1 === "INCOMPLETE_TEST_RUN", { numRuns0: e1 });
      rec(e2 === "INCOMPLETE_TEST_RUN", { short: e2 });
      rec(e3 === "PROPERTY_FAILED", { failed: e3 });
      return { id, name: "시험 실행 0건", killed: ev.every((e) => e.ok), detectedBy: ["GATE:validateCompletedRun"], evidence: ev };
    }
    case "FV-M24": {
      const zUnknown = gate.evaluateZ3Summary({ totalCases: 355, unknownCases: 1, threeWayMismatchCount: 0, modelDerivationMismatchCount: 0, solvedWith: "PYTHON_DERIVED_MODEL" });
      const zNodeModel = gate.evaluateZ3Summary({ totalCases: 355, unknownCases: 0, threeWayMismatchCount: 0, modelDerivationMismatchCount: 0, solvedWith: "NODE_MODEL" });
      const zModelDiff = gate.evaluateZ3Summary({ totalCases: 355, unknownCases: 0, threeWayMismatchCount: 0, modelDerivationMismatchCount: 1, solvedWith: "PYTHON_DERIVED_MODEL" });
      rec(zUnknown.status === gate.STATUS.FAIL, { unknown: zUnknown });
      rec(zNodeModel.status === gate.STATUS.FAIL, { nodeModel: zNodeModel });
      rec(zModelDiff.status === gate.STATUS.FAIL, { modelDiff: zModelDiff });
      return { id, name: "Z3 UNKNOWN을 합격 처리", killed: ev.every((e) => e.ok), detectedBy: ["GATE:evaluateZ3Summary"], evidence: ev };
    }
    case "FV-M25": {
      const expected = { productHead: fp.productHead, sharedR16gSha256: fp.r16g.sharedTsSha256 };
      const bad = gate.verifyFingerprints(expected, { productHead: fp.productHead, sharedR16gSha256: "0".repeat(64) });
      rec(bad.ok === false && bad.status === "BLOCKED_FINGERPRINT_MISMATCH", { mismatch: bad });
      const cp = spawnSync(process.execPath, [`${SCRIPT_DIR}/verify_fingerprints_fv02.mjs`, "--lab", LAB, "--override-actual-shared", "0".repeat(64)], { encoding: "utf8" });
      rec(cp.status === 3, { exitCode: cp.status, stderrTail: cp.stderr.slice(-200) });
      return { id, name: "소스 지문 불일치", killed: ev.every((e) => e.ok), detectedBy: ["GATE:verifyFingerprints", "CLI exit 3"], evidence: ev };
    }
    case "FV-M26": {
      const tampered = `${LAB}/_tampered_bundle_FVM26.mjs`;
      copyFileSync(`${LAB}/build/shared_r16g.mjs`, tampered);
      appendFileSync(tampered, "\n// FV-M26 tampered bundle\n");
      const tamperedSha = createHash("sha256").update(readFileSync(tampered)).digest("hex");
      const bad = gate.verifyFingerprints({ bundleR16gSha256: fp.r16g.bundleSha256 }, { bundleR16gSha256: tamperedSha });
      rec(bad.ok === false && bad.status === "BLOCKED_FINGERPRINT_MISMATCH", { tamperedSha, expected: fp.r16g.bundleSha256, status: bad.status });
      const cp = spawnSync(process.execPath, [`${SCRIPT_DIR}/verify_fingerprints_fv02.mjs`, "--lab", LAB, "--override-actual-bundle-path", tampered], { encoding: "utf8" });
      rec(cp.status === 3, { exitCode: cp.status });
      return { id, name: "평가 번들 교체", killed: ev.every((e) => e.ok), detectedBy: ["GATE:verifyFingerprints", "CLI exit 3"], evidence: ev };
    }
    case "FV-M27": {
      const base = [`${PKG_DIR}/results/properties_fv02.json`, `${PKG_DIR}/results/z3_results_fv02.json`, `${PKG_DIR}/results/regressions_fv02.json`];
      const present = base.filter((p) => existsSync(p));
      const missing = gate.checkRequiredFiles([...present, `${PKG_DIR}/results/__missing_FVM27__.json`]);
      const okCase = gate.checkRequiredFiles(present);
      rec(missing.ok === false && missing.status === gate.STATUS.INCOMPLETE, { missing: missing.missing });
      rec(okCase.ok === true, { presentCount: present.length });
      return { id, name: "필수 시험 결과 파일 누락", killed: ev.every((e) => e.ok), detectedBy: ["GATE:checkRequiredFiles"], evidence: ev };
    }
    case "FV-M28": {
      const expected = { defectKind: "EXT-R15-01_MAX_UNDERCOUNT" };
      const unrelated = gate.verifyExpectedFailure({ unexpectedException: "TypeError: unrelated", detected: true, reproduced: true, fixedCandidatePassed: true, defectKind: expected.defectKind }, expected);
      const wrongKind = gate.verifyExpectedFailure({ defectKind: "SOMETHING_ELSE", detected: true, reproduced: true, fixedCandidatePassed: true }, expected);
      const notReproduced = gate.verifyExpectedFailure({ defectKind: expected.defectKind, detected: true, reproduced: false, fixedCandidatePassed: true }, expected);
      const good = gate.verifyExpectedFailure({ defectKind: expected.defectKind, detected: true, reproduced: true, fixedCandidatePassed: true }, expected);
      rec(unrelated.status === gate.STATUS.FAIL, { unrelated });
      rec(wrongKind.status === gate.STATUS.FAIL, { wrongKind });
      rec(notReproduced.status === gate.STATUS.FAIL, { notReproduced });
      rec(good.status === gate.STATUS.EXPECTED_FAILURE_VERIFIED, { good });
      return { id, name: "기대 실패 대신 무관한 예외 발생", killed: ev.every((e) => e.ok), detectedBy: ["GATE:verifyExpectedFailure"], evidence: ev };
    }
    default: return null;
  }
}
for (const gm of mut.GATE_MUTANTS) {
  const r = gateMutant(gm.id);
  mutantResults.push({ ...r, kind: "GATE_MUTANT", expects: gm.expects, corpusContexts: 0, appliedContexts: 1, witnessRules: [], firstEvidence: r.evidence.find((e) => !e.ok) ?? null, survivedReason: r.killed ? null : "GATE FAILED TO REJECT MUTATED INPUT" });
  console.log(`${gm.id} ${gm.name}: ${r.killed ? "KILLED" : "SURVIVED"}`);
}

const summary = {
  generatedAt: new Date().toISOString(),
  elapsedMs: Date.now() - MUT_START,
  corpus: { items: corpus.length, contexts: contexts.length, collisionCases: collisionCases.length },
  total: mutantResults.length,
  killed: mutantResults.filter((x) => x.killed).length,
  survived: mutantResults.filter((x) => !x.killed).length,
  killedIds: mutantResults.filter((x) => x.killed).map((x) => x.id),
  survivedIds: mutantResults.filter((x) => !x.killed).map((x) => x.id),
  status: mutantResults.every((x) => x.killed) ? "PASS_ALL_MUTANTS_KILLED" : "SURVIVORS_PRESENT",
  mutants: mutantResults,
};
if (args.out) { mkdirSync(dirname(resolve(args.out)), { recursive: true }); writeFileSync(args.out, JSON.stringify(summary, null, 1)); }
console.log(JSON.stringify({ total: summary.total, killed: summary.killed, survived: summary.survived, survivedIds: summary.survivedIds, status: summary.status }, null, 1));
process.exit(summary.survived === 0 ? 0 : 1);
