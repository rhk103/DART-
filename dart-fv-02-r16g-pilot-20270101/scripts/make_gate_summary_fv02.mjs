/**
 * DART-FV-02 — 최종 게이트 집계 + 실행 환경(시간/메모리/디스크) 기록
 * 사용: node make_gate_summary_fv02.mjs --out results/gate_summary_fv02.json
 */
import { writeFileSync, mkdirSync, readFileSync, existsSync, statSync, statfsSync, readdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import os from "node:os";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const PKG_DIR = resolve(`${SCRIPT_DIR}/..`);
const LAB = process.env.FV02_LAB ?? "/workspace/.tmp/dart_fv02_lab";
let outPath = null;
for (let i = 2; i < process.argv.length; i += 1) if (process.argv[i] === "--out") outPath = process.argv[i + 1];
const gate = await import("./gate_fv02.mjs");
const j = (p) => (existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null);

const fp = j(`${PKG_DIR}/results/fingerprint_verification.json`);
const z3 = j(`${PKG_DIR}/results/z3_results_fv02.json`);
const props = j(`${PKG_DIR}/results/properties_fv02.json`);
const exh = j(`${PKG_DIR}/results/exhaustive_fv02.json`);
const reg = j(`${PKG_DIR}/results/regressions_fv02.json`);
const mut = j(`${PKG_DIR}/results/mutations_fv02.json`);
const new01 = j(`${PKG_DIR}/findings/FV01-NEW-01-investigation.json`);
const safety = j(`${PKG_DIR}/results/safety_scan_fv02.json`);

const z3Gate = gate.evaluateZ3Summary(z3);
const propsGate = props ? gate.evaluatePropertiesGate(props.properties, { requestedRuns: props.runsPerProperty, bundleShaVerified: true }) : { status: gate.STATUS.INCOMPLETE, problems: ["no properties result"] };
const required = gate.checkRequiredFiles([
  `${PKG_DIR}/results/properties_fv02.json`, `${PKG_DIR}/results/exhaustive_fv02.json`, `${PKG_DIR}/results/z3_results_fv02.json`,
  `${PKG_DIR}/results/regressions_fv02.json`, `${PKG_DIR}/results/mutations_fv02.json`, `${PKG_DIR}/results/fingerprint_verification.json`,
  `${PKG_DIR}/findings/FV01-NEW-01-investigation.json`, `${PKG_DIR}/results/safety_scan_fv02.json`,
]);
const parts = {
  fingerprints: fp?.status === "PASS" ? gate.STATUS.PASS : "BLOCKED_FINGERPRINT_MISMATCH",
  z3: z3Gate.status,
  properties: propsGate.status,
  exhaustive: exh?.status === "PASS" ? gate.STATUS.PASS : gate.STATUS.FAIL,
  regressions: reg?.status === "PASS" ? gate.STATUS.PASS : gate.STATUS.FAIL,
  mutations: mut?.status === "PASS_ALL_MUTANTS_KILLED" ? gate.STATUS.PASS : gate.STATUS.FAIL,
  new01: new01?.status === "PASS" ? gate.STATUS.PASS : gate.STATUS.FAIL,
  requiredFiles: required.status,
  safetyScan: safety ? (safety.total_hits === 0 ? gate.STATUS.PASS : gate.STATUS.FAIL) : gate.STATUS.INCOMPLETE,
};
const agg = gate.aggregateGate(parts);

function dirSize(dir) {
  let bytes = 0; let files = 0;
  const stack = [dir];
  while (stack.length > 0) {
    const d = stack.pop();
    let entries; try { entries = readdirSync(d, { withFileTypes: true }); } catch { continue; }
    for (const e of entries) {
      const f = `${d}/${e.name}`;
      if (e.isSymbolicLink()) continue;
      if (e.isDirectory()) stack.push(f);
      else if (e.isFile()) { files += 1; bytes += statSync(f).size; }
    }
  }
  return { files, bytes };
}
const pkgSize = dirSize(PKG_DIR);
let labSize = null;
try { labSize = dirSize(LAB); } catch { labSize = null; }
let fsStat = null;
try { const s = statfsSync("/workspace"); fsStat = { totalBytes: s.blocks * s.bsize, freeBytes: s.bavail * s.bsize }; } catch { fsStat = null; }
const elapsed = {
  z3Sec: z3?.elapsedSec ?? null,
  propertiesMs: props?.elapsedMs ?? null,
  exhaustiveMs: exh ? (exh.enumA.spaces.reduce((s, x) => s + x.elapsedMs, 0) + exh.enumB.spaces.reduce((s, x) => s + x.elapsedMs, 0)) : null,
  regressionsMs: reg?.r15gExhaustive?.spaces?.reduce((s, x) => s + x.elapsedMs, 0) ?? null,
  mutationsMs: mut?.elapsedMs ?? null,
  new01Ms: new01 ? null : null,
};

const summary = {
  generatedAt: new Date().toISOString(),
  overallStatus: agg.status,
  parts: agg.parts,
  failing: agg.failing ?? [],
  problems: { z3: z3Gate.problems, properties: propsGate.problems, required: required.missing },
  keyNumbers: {
    properties: props ? { ...props.totals, properties: props.properties.length, runsPerProperty: props.runsPerProperty, gate: props.gate?.status } : null,
    exhaustive: exh ? { enumACases: exh.enumA.totalCases, enumAMismatches: exh.enumA.mismatches, enumAWitnessChecks: exh.enumA.witnessChecks, enumAWitnessViolations: exh.enumA.witnessViolations, enumBCases: exh.enumB.totalCases, enumBBoundaryEvaluations: exh.enumB.boundaryEvaluations, enumBVerdictMismatches: exh.enumB.verdictMismatches, enumBRatioMismatches: exh.enumB.ratioMismatches } : null,
    z3: z3 ? { totalCases: z3.totalCases, feasibleCases: z3.feasibleCases, infeasibleCases: z3.infeasibleCases, unknownCases: z3.unknownCases, threeWayMismatchCount: z3.threeWayMismatchCount, modelDerivationMismatchCount: z3.modelDerivationMismatchCount, solvedWith: z3.solvedWith, elapsedSec: z3.elapsedSec } : null,
    regressions: reg ? { allExpectationsMet: reg.allExpectationsMet, rp: reg.rpReproduction.map((r) => ({ file: r.file, gateStatus: r.gateStatus })), r15gMismatches: reg.r15gExhaustive.totalMismatches } : null,
    mutations: mut ? { total: mut.total, killed: mut.killed, survived: mut.survived, survivedIds: mut.survivedIds, corpusContexts: mut.corpus?.contexts } : null,
    new01: new01 ? { reproduced: new01.reproduction?.reproducedOrderDependence, businessEqual: new01.reproduction?.businessValuesEqual, hitCount: new01.sourceScan?.hitCount, hitsByFile: new01.sourceScan?.hitsByFile, dbSchemaHits: new01.sourceScan?.dbSchemaHits } : null,
    safety: safety ? { total_hits: safety.total_hits, benign_hits: safety.benign_hits } : null,
  },
  resources: {
    elapsed,
    node: process.version,
    platform: `${os.platform()} ${os.release()}`,
    cpus: os.cpus().length,
    totalMemBytes: os.totalmem(), freeMemBytes: os.freemem(),
    rssBytes: process.memoryUsage().rss,
    packageSize: pkgSize, labSize, disk: fsStat,
  },
};
if (outPath) { mkdirSync(dirname(resolve(outPath)), { recursive: true }); writeFileSync(outPath, JSON.stringify(summary, null, 1)); }
console.log(JSON.stringify({ overallStatus: summary.overallStatus, parts: summary.parts, failing: summary.failing }, null, 1));
process.exit(summary.overallStatus === "PASS" ? 0 : 1);
