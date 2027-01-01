/**
 * DART-FV-02.1 — 완전열거 2층(ENUM-A·ENUM-B) 실행기 (보강판)
 *   FV-02 와 같은 24상태×2~4행 공간 346,176건을 그대로 실행한다(기대 완화 없음).
 *   추가:
 *    · EXT-FV02-06: 실현 불가능(joint.feasible=false)과 산술 표현 불가(joint.feasible=true && !totals.safe)를 다른 분기로 평가하고
 *      산술 불가를 PROVEN_INFEASIBLE 로 오분류하지 않는다(classifyEnumBBranch).
 *    · EXT-FV02-03: 전체 공간 완료 여부를 결과 자체에 기록하고, 비율 비교 적용 건수(ratioEvaluatedCases)와
 *      필드 비교 횟수(ratioFieldComparisons)를 직접 카운터로 기록한다.
 *    · EXT-FV02-04: runIdentity 결박.
 * 사용: node run_exhaustive_fv021.mjs --out results/exhaustive_fv021.json [--n 2,3,4] [--enum A,B]
 *   (--n/--enum 부분 실행은 전체 공간 계약을 충족하지 못하므로 게이트 PASS 가 될 수 없다.)
 */
import { writeFileSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { createHash } from "node:crypto";
import { contract, loadRunRecord, identityFor, processResources } from "./lib_fv021_contract.mjs";

const SCRIPT_DIR = dirname(new URL(import.meta.url).pathname);
const LAB = process.env.FV021_LAB ?? "/workspace/.tmp/dart_fv02_lab";
const BUNDLE = `${LAB}/tree_r16g/artifacts/api-server/test/shared_r16g.mjs`;
const core = await import("./lib_fv02_core.mjs");
const witness = await import("./lib_fv02_witness.mjs");
const gate = await import("./gate_fv021.mjs");

const args = { out: null, ns: [2, 3, 4], enums: ["A", "B"] };
for (let i = 2; i < process.argv.length; i += 1) {
  if (process.argv[i] === "--out") args.out = process.argv[++i];
  else if (process.argv[i] === "--n") args.ns = process.argv[++i].split(",").map(Number);
  else if (process.argv[i] === "--enum") args.enums = process.argv[++i].split(",");
}
process.env.DATABASE_URL = "postgres://fv02:fv02@127.0.0.1:5499/fv02";
process.env.NODE_ENV = "test";
const runRecord = loadRunRecord();
if (!runRecord) { console.error("RUN_RECORD_MISSING: init_run_fv021.mjs 를 먼저 실행하라"); process.exit(3); }
const fp = JSON.parse(readFileSync(`${LAB}/fingerprints.json`, "utf8"));
const actualSha = createHash("sha256").update(readFileSync(BUNDLE)).digest("hex");
if (actualSha !== fp.r16g.bundleSha256 || actualSha !== contract.target.bundleSha256) { console.error(`FINGERPRINT_BLOCK: ${actualSha} != ${fp.r16g.bundleSha256}`); process.exit(3); }
const shared = await import(pathToFileURL(BUNDLE).href);

const EOK = core.EOK;
const AMOUNTS = [10 * EOK, 20 * EOK, 30 * EOK];
const OPTIONS = ["strong:G0@S", "strong:G1@S", "strong:G0@U", "strong:G1@U", "cellonly@S", "free", "weak:G2", "candconflict:G0+G1@S"];

function buildRows(rowStates) {
  const recipientDetails = [];
  const amountCandidates = [];
  rowStates.forEach(([optionIdx, amountIdx], i) => {
    const option = OPTIONS[optionIdx];
    const amount = AMOUNTS[amountIdx];
    const key = `ROW-${String(i).padStart(2, "0")}`;
    const base = { name: `대상 ${i}`, allocationRowKey: key, ownership: "GROUP_TOTAL", investmentAmount: amount };
    if (option === "strong:G0@S") recipientDetails.push({ ...base, ownershipRef: "G0", sourceCellId: "S" });
    else if (option === "strong:G1@S") recipientDetails.push({ ...base, ownershipRef: "G1", sourceCellId: "S" });
    else if (option === "strong:G0@U") recipientDetails.push({ ...base, ownershipRef: "G0", sourceCellId: `U${i}` });
    else if (option === "strong:G1@U") recipientDetails.push({ ...base, ownershipRef: "G1", sourceCellId: `U${i}` });
    else if (option === "cellonly@S") recipientDetails.push({ ...base, sourceCellId: "S" });
    else if (option === "free") recipientDetails.push({ ...base });
    else if (option === "weak:G2") recipientDetails.push({ ...base, groupName: "공동 G2" });
    else if (option === "candconflict:G0+G1@S") {
      recipientDetails.push({ ...base, ownershipRef: "G0", sourceCellId: "S" });
      amountCandidates.push({ ownership: "GROUP_TOTAL", allocationRowKey: key, ownershipRef: "G1", sourceCellId: "S", name: base.name });
    }
  });
  return { fundingAmount: 1, recipientDetails, amountCandidates };
}
function* product(statesPerRow, nRows) {
  const idx = new Array(nRows).fill(0);
  const total = Math.pow(statesPerRow, nRows);
  for (let counter = 0; counter < total; counter += 1) {
    let x = counter;
    for (let i = nRows - 1; i >= 0; i -= 1) { idx[i] = x % statesPerRow; x = Math.floor(x / statesPerRow); }
    yield idx.map((v) => [Math.floor(v / AMOUNTS.length), v % AMOUNTS.length]);
  }
}
const EXACT_BASIS = { WITHIN: "FEASIBLE_MAXIMUM_WITHIN_FUNDING", DEFINITE_EXCESS: "FEASIBLE_MINIMUM_EXCEEDS_FUNDING", POSSIBLE_EXCESS: "FEASIBLE_RANGE_EXCEEDS_FUNDING" };

const summary = {
  generatedAt: new Date().toISOString(),
  runIdentity: identityFor(runRecord),
  processResources: processResources(),
  target: "r16g",
  bundleSha256: actualSha,
  requested: { ns: args.ns, enums: args.enums, partialRun: !(args.ns.length === 3 && [2, 3, 4].every((n) => args.ns.includes(n)) && args.enums.includes("A") && args.enums.includes("B")) },
  enumA: { spaces: [], totalCases: 0, feasible: 0, infeasible: 0, arithmeticUnrepresentableCases: 0, mismatches: 0, witnessChecks: 0, witnessViolations: 0, samples: [] },
  enumB: { spaces: [], totalCases: 0, feasibleCases: 0, infeasibleCases: 0, arithmeticUnrepresentableCases: 0, arithmeticMisclassifiedAsInfeasible: 0, rangeCollapsedFeasibleCases: 0, boundaryEvaluations: 0, verdictMismatches: 0, ratioEvaluatedCases: 0, ratioFieldComparisons: 0, ratioMismatches: 0, noWarningWithin: 0, samples: [] },
};

for (const nRows of args.ns) {
  const states = OPTIONS.length * AMOUNTS.length;
  const total = Math.pow(states, nRows);
  if (args.enums.includes("A")) {
    const t0 = Date.now();
    const stat = { nRows, statesPerRow: states, expectedCases: total, cases: 0, feasible: 0, infeasible: 0, arithmeticUnrepresentableCases: 0, mismatches: 0, witnessChecks: 0, witnessViolations: 0, elapsedMs: 0 };
    for (const rowStates of product(states, nRows)) {
      const extracted = buildRows(rowStates);
      const model = core.deriveContractModel(extracted);
      const joint = core.oracleJoint(model);
      const totals = core.independentTotals(model, joint);
      const a = shared.assessFinancialConsistency(extracted);
      const snap = core.snapshotTotal(a);
      stat.cases += 1;
      const problems = [];
      if (!snap) problems.push("no snapshot");
      else if (!joint.feasible) {
        stat.infeasible += 1;
        if (snap.feasibilityState !== "PROVEN_INFEASIBLE" || snap.feasibleMinStatus !== "CONSERVATIVE_ONLY" || snap.feasibleMaximum !== null || snap.feasibleMaximumStatus !== "UNCONFIRMED" || snap.minProof.acceptedInterpretations !== 0 || snap.fundingComparison !== "UNKNOWN") {
          problems.push(`infeasible ${snap.feasibilityState}/${snap.feasibleMinStatus}/${snap.feasibleMaximum}/${snap.feasibleMaximumStatus}/${snap.minProof.acceptedInterpretations}/${snap.fundingComparison}`);
        }
      } else if (!totals.safe) {
        // EXT-FV02-06: 실현 가능하지만 산술 표현 불가 — 실현 불가능(PROVEN_INFEASIBLE)으로 분류하면 오류
        stat.arithmeticUnrepresentableCases += 1;
        if (snap.feasibilityState === "PROVEN_INFEASIBLE") problems.push("arithmetic-unrepresentable misclassified as PROVEN_INFEASIBLE");
      } else {
        stat.feasible += 1;
        if (snap.feasibleMinStatus !== "EXACT" || snap.possibleTotalMin !== totals.totalMin) problems.push(`min ${snap.possibleTotalMin}/${snap.feasibleMinStatus} != ${totals.totalMin}`);
        if (snap.feasibleMaximumStatus !== "EXACT" || snap.feasibleMaximum !== totals.totalMax) problems.push(`max ${snap.feasibleMaximum}/${snap.feasibleMaximumStatus} != ${totals.totalMax}`);
        if (snap.feasibilityState !== "PROVEN_FEASIBLE" || snap.optimizationState !== "EXACT") problems.push(`fs/opt ${snap.feasibilityState}/${snap.optimizationState}`);
        if (snap.minProof.interpretationCountsState !== "COMPLETE" || snap.maxProof.maximumSearchComplete !== true) problems.push("search incomplete");
        const wMin = witness.verifyFinancialWitness({ model, proof: snap.minProof, kind: "MIN", productTotal: snap.possibleTotalMin });
        stat.witnessChecks += 1;
        if (!wMin.ok) { stat.witnessViolations += 1; problems.push(`W-MIN ${JSON.stringify(wMin.violations.slice(0, 2))}`); }
        const wMax = witness.verifyFinancialWitness({ model, proof: snap.maxProof, kind: "MAX", productTotal: snap.feasibleMaximum });
        stat.witnessChecks += 1;
        if (!wMax.ok) { stat.witnessViolations += 1; problems.push(`W-MAX ${JSON.stringify(wMax.violations.slice(0, 2))}`); }
      }
      if (problems.length > 0) { stat.mismatches += 1; if (summary.enumA.samples.length < 5) summary.enumA.samples.push({ nRows, rowStates: rowStates.map(([o, am]) => `${OPTIONS[o]}@${AMOUNTS[am] / EOK}억`), problems }); }
    }
    stat.elapsedMs = Date.now() - t0;
    summary.enumA.spaces.push(stat);
    for (const k of ["cases", "feasible", "infeasible", "arithmeticUnrepresentableCases", "mismatches", "witnessChecks", "witnessViolations"]) summary.enumA[k === "cases" ? "totalCases" : k] += stat[k];
    console.log(`ENUM-A n=${nRows}: cases=${stat.cases} feasible=${stat.feasible} infeasible=${stat.infeasible} arith=${stat.arithmeticUnrepresentableCases} witnessChecks=${stat.witnessChecks} witnessViol=${stat.witnessViolations} mismatches=${stat.mismatches} (${stat.elapsedMs}ms)`);
  }
  if (args.enums.includes("B")) {
    const t0 = Date.now();
    const stat = { nRows, statesPerRow: states, expectedCases: total, cases: 0, feasibleCases: 0, infeasibleCases: 0, arithmeticUnrepresentableCases: 0, arithmeticMisclassifiedAsInfeasible: 0, rangeCollapsedFeasibleCases: 0, boundaryEvaluations: 0, verdictMismatches: 0, ratioEvaluatedCases: 0, ratioFieldComparisons: 0, ratioMismatches: 0, noWarningWithin: 0, elapsedMs: 0 };
    for (const rowStates of product(states, nRows)) {
      const baseInput = buildRows(rowStates);
      const model = core.deriveContractModel({ ...baseInput, fundingAmount: 1 });
      const joint = core.oracleJoint(model);
      const totals = core.independentTotals(model, joint);
      stat.cases += 1;
      const branch = gate.classifyEnumBBranch({ jointFeasible: joint.feasible, totalsSafe: totals.safe });
      if (branch === "PROVEN_INFEASIBLE") {
        stat.infeasibleCases += 1;
        // 불가능 입력: 임의 조달액 경계에서도 확정 판정 금지 (대표값 1개)
        const a = shared.assessFinancialConsistency({ ...baseInput, fundingAmount: EOK });
        const snap = core.snapshotTotal(a);
        stat.boundaryEvaluations += 1;
        if (!snap || snap.fundingComparison !== "UNKNOWN" || snap.feasibilityState !== "PROVEN_INFEASIBLE") { stat.verdictMismatches += 1; if (summary.enumB.samples.length < 5) summary.enumB.samples.push({ nRows, kind: "infeasible", rowStates: rowStates.map(([o, am]) => `${OPTIONS[o]}@${AMOUNTS[am] / EOK}억`), got: snap?.fundingComparison }); }
        continue;
      }
      if (branch === "ARITHMETIC_UNREPRESENTABLE") {
        // EXT-FV02-06: 실현 가능·산술 표현 불가 — PROVEN_INFEASIBLE 오분류 금지, 판정은 UNKNOWN 이어야 한다
        stat.arithmeticUnrepresentableCases += 1;
        const a = shared.assessFinancialConsistency({ ...baseInput, fundingAmount: EOK });
        const snap = core.snapshotTotal(a);
        stat.boundaryEvaluations += 1;
        if (!snap || snap.fundingComparison !== "UNKNOWN" || snap.feasibilityState === "PROVEN_INFEASIBLE") {
          stat.arithmeticMisclassifiedAsInfeasible += 1;
          if (summary.enumB.samples.length < 5) summary.enumB.samples.push({ nRows, kind: "arithmetic", rowStates: rowStates.map(([o, am]) => `${OPTIONS[o]}@${AMOUNTS[am] / EOK}억`), got: snap?.feasibilityState ?? null, fc: snap?.fundingComparison ?? null });
        }
        continue;
      }
      stat.feasibleCases += 1;
      const bs = core.boundaryFundingAmounts(totals.totalMin, totals.totalMax);
      if (totals.totalMin === totals.totalMax) stat.rangeCollapsedFeasibleCases += 1;
      for (const funding of bs) {
        const a = shared.assessFinancialConsistency({ ...baseInput, fundingAmount: funding });
        const snap = core.snapshotTotal(a);
        stat.boundaryEvaluations += 1;
        const oracleVerdict = core.exactFundingOracle(totals.totalMin, totals.totalMax, funding);
        if (!snap) {
          if (oracleVerdict === "WITHIN" && a.state === "CONSISTENT" && a.warnings.length === 0) { stat.noWarningWithin += 1; }
          else { stat.verdictMismatches += 1; if (summary.enumB.samples.length < 5) summary.enumB.samples.push({ nRows, funding, oracleVerdict, got: "no-warning" }); }
          continue;
        }
        if (snap.fundingComparison !== oracleVerdict || snap.fundingComparisonBasis !== EXACT_BASIS[oracleVerdict]) {
          stat.verdictMismatches += 1;
          if (summary.enumB.samples.length < 5) summary.enumB.samples.push({ nRows, funding, oracleVerdict, got: snap.fundingComparison, basis: snap.fundingComparisonBasis, rowStates: rowStates.map(([o, am]) => `${OPTIONS[o]}@${AMOUNTS[am] / EOK}억`) });
        }
        // 비율: 독립 BigInt 사사오입 기준 — 실제 비교한 경우만 직접 카운트한다(EXT-FV02-03·07)
        stat.ratioEvaluatedCases += 1;
        const expMin = core.percentTenthsHalfUp(BigInt(totals.totalMin), BigInt(funding));
        const expMax = core.percentTenthsHalfUp(BigInt(totals.totalMax), BigInt(funding));
        const gotMin = core.productRatioTenths(snap.feasibleMinRatioPercent);
        const gotMax = core.productRatioTenths(snap.feasibleMaximumRatioPercent);
        stat.ratioFieldComparisons += 2;
        if (gotMin !== expMin || gotMax !== expMax) {
          stat.ratioMismatches += 1;
          if (summary.enumB.samples.length < 5) summary.enumB.samples.push({ nRows, funding, ratio: { expMin: Number(expMin) / 10, gotMin: snap.feasibleMinRatioPercent, expMax: Number(expMax) / 10, gotMax: snap.feasibleMaximumRatioPercent } });
        }
      }
    }
    stat.elapsedMs = Date.now() - t0;
    summary.enumB.spaces.push(stat);
    for (const k of ["cases", "feasibleCases", "infeasibleCases", "arithmeticUnrepresentableCases", "arithmeticMisclassifiedAsInfeasible", "rangeCollapsedFeasibleCases", "boundaryEvaluations", "verdictMismatches", "ratioEvaluatedCases", "ratioFieldComparisons", "ratioMismatches", "noWarningWithin"]) summary.enumB[k === "cases" ? "totalCases" : k] += stat[k];
    console.log(`ENUM-B n=${nRows}: cases=${stat.cases} feasible=${stat.feasibleCases} infeasible=${stat.infeasibleCases} arith=${stat.arithmeticUnrepresentableCases} boundaryEvals=${stat.boundaryEvaluations} ratioEval=${stat.ratioEvaluatedCases} ratioFields=${stat.ratioFieldComparisons} verdictMismatch=${stat.verdictMismatches} ratioMismatch=${stat.ratioMismatches} noWarnWithin=${stat.noWarningWithin} (${stat.elapsedMs}ms)`);
  }
}
summary.fullSpaceComplete = summary.enumA.spaces.length === 3 && summary.enumB.spaces.length === 3
  && [2, 3, 4].every((n) => summary.enumA.spaces.some((s) => s.nRows === n && s.cases === contract.exhaustiveSuite.casesByN[String(n)]))
  && [2, 3, 4].every((n) => summary.enumB.spaces.some((s) => s.nRows === n && s.cases === contract.exhaustiveSuite.casesByN[String(n)]));
summary.pass = summary.enumA.mismatches === 0 && summary.enumA.witnessViolations === 0 && summary.enumB.verdictMismatches === 0 && summary.enumB.ratioMismatches === 0 && summary.enumB.arithmeticMisclassifiedAsInfeasible === 0 && summary.fullSpaceComplete;
summary.status = summary.pass ? "PASS" : (summary.fullSpaceComplete ? "FAIL" : "INCOMPLETE");
const gateResult = gate.evaluateExhaustiveGate(summary, { contract });
summary.gate = gateResult;
if (args.out) { mkdirSync(dirname(resolve(args.out)), { recursive: true }); writeFileSync(args.out, JSON.stringify(summary, null, 1)); }
console.log(JSON.stringify({ status: summary.status, gate: gateResult.status, fullSpaceComplete: summary.fullSpaceComplete, enumA: { cases: summary.enumA.totalCases, mismatches: summary.enumA.mismatches, witnessChecks: summary.enumA.witnessChecks, witnessViolations: summary.enumA.witnessViolations }, enumB: { cases: summary.enumB.totalCases, boundaryEvaluations: summary.enumB.boundaryEvaluations, ratioEvaluatedCases: summary.enumB.ratioEvaluatedCases, ratioFieldComparisons: summary.enumB.ratioFieldComparisons, verdictMismatches: summary.enumB.verdictMismatches, ratioMismatches: summary.enumB.ratioMismatches, noWarningWithin: summary.enumB.noWarningWithin } }, null, 1));
process.exit(gateResult.status === gate.STATUS.PASS ? 0 : 1);
