/**
 * DART-FV-02.1 — 최종 게이트 집계 + 자원 기록 (EXT-FV02-03·04·08 교정판)
 *
 *  · 하위 결과의 PASS 문자열을 복사하지 않는다. gate.evaluateFinalGate 가 각 결과 파일의 원시 수치·개별 목록·신원에서
 *    독립 재판정한다(음성 대조 실행기 run_negative_controls_fv021.mjs 도 같은 함수를 호출한다).
 *  · 자원 지표는 측정 대상을 이름에 명시한다:
 *      summaryProcessRssBytes — 이 최종 요약 생성 프로세스의 현재 RSS(전체 실행 최대 메모리가 아님)
 *      peakRssBytesByStage — 각 단계 프로세스가 스스로 보고한 process.resourceUsage().maxRSS (단계별 프로세스 피크)
 *      wholeRunElapsedMsFromRunIdentity — runRecord.startedAt 부터 이 요약 생성 시점까지
 *      labDiskBytes / packageBytes / diskFreeBytesBefore / diskFreeBytesAfter
 *      peakTemporaryDiskBytes — 연속 샘플링하지 않았으므로 null 로 두고 notMeasured 사유를 기록한다
 * 사용: node make_gate_summary_fv021.mjs --out results/gate_summary_fv021.json
 */
import { writeFileSync, mkdirSync, readFileSync, existsSync, statSync, statfsSync, readdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import os from "node:os";
import { contract, contractSha256, PKG_DIR, LAB, loadRunRecord, resultPaths, processResources } from "./lib_fv021_contract.mjs";
import * as gate from "./gate_fv021.mjs";

let outPath = null;
for (let i = 2; i < process.argv.length; i += 1) if (process.argv[i] === "--out") outPath = process.argv[++i];
const j = (p) => (existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null);
const paths = resultPaths();
const runRecord = loadRunRecord();
const bundle = {
  runRecord,
  fingerprints: j(paths.fingerprints),
  z3: j(paths.z3),
  properties: j(paths.properties),
  exhaustive: j(paths.exhaustive),
  regressions: j(paths.regressions),
  mutations: j(paths.mutations),
  negativeControls: j(paths.negativeControls),
  new01: j(paths.new01),
  safetyScan: j(paths.safetyScan),
};
const requiredFiles = gate.checkRequiredFiles([...Object.values(paths), resolve(PKG_DIR, "results/run_identity.json")]);
const result = gate.evaluateFinalGate(bundle, contract, { contractSha256 });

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
let labSize = null; try { labSize = dirSize(LAB); } catch { labSize = null; }
let diskFreeAfter = null; try { const s = statfsSync("/workspace"); diskFreeAfter = s.bavail * s.bsize; } catch { diskFreeAfter = null; }

const peakByStage = {};
for (const [name, f] of [["fingerprints", bundle.fingerprints], ["z3", bundle.z3], ["properties", bundle.properties], ["exhaustive", bundle.exhaustive], ["regressions", bundle.regressions], ["mutations", bundle.mutations], ["negativeControls", bundle.negativeControls], ["new01", bundle.new01], ["safetyScan", bundle.safetyScan]]) {
  peakByStage[name] = f?.processResources?.stageProcessPeakRssBytes ?? null;
}
const elapsed = {
  z3Sec: bundle.z3?.elapsedSec ?? null,
  propertiesMs: bundle.properties?.elapsedMs ?? null,
  exhaustiveMs: bundle.exhaustive ? (bundle.exhaustive.enumA.spaces.reduce((s, x) => s + x.elapsedMs, 0) + bundle.exhaustive.enumB.spaces.reduce((s, x) => s + x.elapsedMs, 0)) : null,
  regressionsMs: bundle.regressions?.r15gExhaustive?.spaces?.reduce((s, x) => s + x.elapsedMs, 0) ?? null,
  mutationsMs: bundle.mutations?.elapsedMs ?? null,
  negativeControlsMs: bundle.negativeControls?.elapsedMs ?? null,
  wholeRunElapsedMsFromRunIdentity: runRecord ? Date.now() - new Date(runRecord.startedAt).getTime() : null,
};

const summary = {
  generatedAt: new Date().toISOString(),
  contractSha256,
  runIdentity: bundle.negativeControls?.runIdentity ?? bundle.properties?.runIdentity ?? null,
  overallStatus: requiredFiles.status === gate.STATUS.PASS ? result.overallStatus : (result.overallStatus === gate.STATUS.BLOCKED || result.overallStatus === gate.STATUS.ERROR ? result.overallStatus : gate.STATUS.INCOMPLETE),
  parts: result.parts.map((p) => ({ name: p.name, status: p.status, problems: p.problems ?? [] })),
  aggregationProblems: result.aggregationProblems ?? [],
  failing: result.failing,
  requiredFiles,
  keyNumbers: {
    properties: bundle.properties ? { ...bundle.properties.totals, properties: bundle.properties.properties.length, runsPerProperty: bundle.properties.runsPerProperty, gate: bundle.properties.gate?.status ?? null } : null,
    exhaustive: bundle.exhaustive ? {
      enumACases: bundle.exhaustive.enumA.totalCases, enumAMismatches: bundle.exhaustive.enumA.mismatches, enumAWitnessChecks: bundle.exhaustive.enumA.witnessChecks, enumAWitnessViolations: bundle.exhaustive.enumA.witnessViolations,
      enumBCases: bundle.exhaustive.enumB.totalCases, enumBFeasibleCases: bundle.exhaustive.enumB.feasibleCases, enumBInfeasibleCases: bundle.exhaustive.enumB.infeasibleCases, enumBArithmeticUnrepresentableCases: bundle.exhaustive.enumB.arithmeticUnrepresentableCases,
      enumBBoundaryEvaluations: bundle.exhaustive.enumB.boundaryEvaluations, enumBRatioEvaluatedCases: bundle.exhaustive.enumB.ratioEvaluatedCases, enumBRatioFieldComparisons: bundle.exhaustive.enumB.ratioFieldComparisons,
      enumBVerdictMismatches: bundle.exhaustive.enumB.verdictMismatches, enumBRatioMismatches: bundle.exhaustive.enumB.ratioMismatches, enumBNoWarningWithin: bundle.exhaustive.enumB.noWarningWithin,
      rangeCollapsedFeasibleCases: bundle.exhaustive.enumB.rangeCollapsedFeasibleCases, fullSpaceComplete: bundle.exhaustive.fullSpaceComplete ?? null,
    } : null,
    z3: bundle.z3 ? { totalCases: bundle.z3.totalCases, feasibleCases: bundle.z3.feasibleCases, infeasibleCases: bundle.z3.infeasibleCases, unknownCases: bundle.z3.unknownCases, threeWayMismatchCount: bundle.z3.threeWayMismatchCount, modelDerivationMismatchCount: bundle.z3.modelDerivationMismatchCount, solvedWith: bundle.z3.solvedWith, elapsedSec: bundle.z3.elapsedSec } : null,
    regressions: bundle.regressions ? { allExpectationsMet: bundle.regressions.allExpectationsMet, rp: bundle.regressions.rpReproduction.map((r) => ({ file: r.file, gateStatus: r.gateStatus })), r15gMismatches: bundle.regressions.r15gExhaustive.totalMismatches } : null,
    mutations: bundle.mutations ? { total: bundle.mutations.total, killed: bundle.mutations.killed, survived: bundle.mutations.survived, classificationCounts: bundle.mutations.classificationCounts, corpus: bundle.mutations.corpus } : null,
    negativeControls: bundle.negativeControls ? { total: bundle.negativeControls.total, detectedCount: bundle.negativeControls.detectedCount, status: bundle.negativeControls.status, missed: bundle.negativeControls.controls.filter((c) => !c.detected).map((c) => c.id) } : null,
    new01: bundle.new01 ? { status: bundle.new01.status, reproduced: bundle.new01.reproduction?.reproducedOrderDependence, businessEqual: bundle.new01.reproduction?.businessValuesEqual, hitCount: bundle.new01.sourceScan?.hitCount, filesScanned: bundle.new01.sourceScan?.filesScanned, dbSchemaHits: bundle.new01.sourceScan?.dbSchemaHits } : null,
    safety: bundle.safetyScan ? { total_hits: bundle.safetyScan.total_hits, benign_hits: bundle.safetyScan.benign_hits, status: bundle.safetyScan.status } : null,
  },
  resources: {
    elapsed,
    node: process.version,
    platform: `${os.platform()} ${os.release()}`,
    cpus: os.cpus().length,
    totalMemBytes: os.totalmem(), freeMemBytes: os.freemem(),
    summaryProcessRssBytes: process.memoryUsage().rss,
    summaryProcessRssMeasurement: "final gate summary generator process only — not the peak memory of any verification stage",
    peakRssBytesByStage: peakByStage,
    peakRssBytesByStageMeasurement: "each stage process reported process.resourceUsage().maxRSS for itself (z3 stage reported resource.getrusage ru_maxrss); null = stage did not report",
    wholeRunElapsedMsFromRunIdentity: elapsed.wholeRunElapsedMsFromRunIdentity,
    labDiskBytes: labSize,
    packageBytes: pkgSize,
    diskFreeBytesBefore: runRecord?.diskFreeBytesBefore ?? null,
    diskFreeBytesAfter: diskFreeAfter,
    peakTemporaryDiskBytes: null,
    peakTemporaryDiskBytesNotMeasuredReason: "not continuously sampled during the run; labDiskBytes and diskFreeBytesBefore/After are recorded instead",
    gateSummaryProcessResources: processResources(),
  },
};
if (outPath) { mkdirSync(dirname(resolve(outPath)), { recursive: true }); writeFileSync(outPath, JSON.stringify(summary, null, 1)); }
console.log(JSON.stringify({ overallStatus: summary.overallStatus, parts: summary.parts.map((p) => ({ name: p.name, status: p.status, problems: (p.problems ?? []).map((x) => x.code).slice(0, 5) })), failing: summary.failing.map((f) => f.name) }, null, 1));
process.exit(summary.overallStatus === "PASS" ? 0 : 1);
