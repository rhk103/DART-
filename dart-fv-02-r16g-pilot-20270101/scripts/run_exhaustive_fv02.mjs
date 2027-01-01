/**
 * DART-FV-02 — 완전열거 2층(EXT-FV01-02 교정)
 *   ENUM-A: 기존 24상태×2~4행 공간 346,176건 전수 — 최소·최대·실현 가능성·증거(W01~W12) 검증
 *   ENUM-B: 같은 소유권 입력 공간 + 조달금액 경계 변환(min-1,min,min+1,max-1,max,max+1) → 업무 판정·비율 검증
 * 사용: node run_exhaustive_fv02.mjs --out results/exhaustive_fv02.json [--n 2,3,4] [--enum A,B]
 */
import { writeFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";

const SCRIPT_DIR = dirname(
  new URL(import.meta.url).pathname,
);
const LAB = process.env.FV02_LAB ?? "/workspace/.tmp/dart_fv02_lab";
const BUNDLE = `${LAB}/tree_r16g/artifacts/api-server/test/shared_r16g.mjs`;
const core = await import("./lib_fv02_core.mjs");
const witness = await import("./lib_fv02_witness.mjs");

const args = { out: null, ns: [2, 3, 4], enums: ["A", "B"] };
for (let i = 2; i < process.argv.length; i += 1) {
  if (process.argv[i] === "--out") args.out = process.argv[++i];
  else if (process.argv[i] === "--n") args.ns = process.argv[++i].split(",").map(Number);
  else if (process.argv[i] === "--enum") args.enums = process.argv[++i].split(",");
}
process.env.DATABASE_URL = "postgres://fv02:fv02@127.0.0.1:5499/fv02";
process.env.NODE_ENV = "test";
const fp = JSON.parse(readFileSync(`${LAB}/fingerprints.json`, "utf8"));
const actualSha = createHash("sha256").update(readFileSync(BUNDLE)).digest("hex");
if (actualSha !== fp.r16g.bundleSha256) { console.error(`FINGERPRINT_BLOCK: ${actualSha} != ${fp.r16g.bundleSha256}`); process.exit(3); }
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
  generatedAt: new Date().toISOString(), target: "r16g", bundleSha256: actualSha,
  enumA: { spaces: [], totalCases: 0, feasible: 0, infeasible: 0, mismatches: 0, witnessChecks: 0, witnessViolations: 0, samples: [] },
  enumB: { spaces: [], totalCases: 0, boundaryEvaluations: 0, verdictMismatches: 0, ratioMismatches: 0, noWarningWithin: 0, samples: [] },
};

for (const nRows of args.ns) {
  const states = OPTIONS.length * AMOUNTS.length;
  const total = Math.pow(states, nRows);
  if (args.enums.includes("A")) {
    const t0 = Date.now();
    const stat = { nRows, statesPerRow: states, total, cases: 0, feasible: 0, infeasible: 0, mismatches: 0, witnessChecks: 0, witnessViolations: 0, elapsedMs: 0 };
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
      else if (joint.feasible) {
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
      } else {
        stat.infeasible += 1;
        if (snap.feasibilityState !== "PROVEN_INFEASIBLE" || snap.feasibleMinStatus !== "CONSERVATIVE_ONLY" || snap.feasibleMaximum !== null || snap.feasibleMaximumStatus !== "UNCONFIRMED" || snap.minProof.acceptedInterpretations !== 0 || snap.fundingComparison !== "UNKNOWN") {
          problems.push(`infeasible ${snap.feasibilityState}/${snap.feasibleMinStatus}/${snap.feasibleMaximum}/${snap.feasibleMaximumStatus}/${snap.minProof.acceptedInterpretations}/${snap.fundingComparison}`);
        }
      }
      if (problems.length > 0) { stat.mismatches += 1; if (summary.enumA.samples.length < 5) summary.enumA.samples.push({ nRows, rowStates: rowStates.map(([o, am]) => `${OPTIONS[o]}@${AMOUNTS[am] / EOK}억`), problems }); }
    }
    stat.elapsedMs = Date.now() - t0;
    summary.enumA.spaces.push(stat);
    summary.enumA.totalCases += stat.cases; summary.enumA.feasible += stat.feasible; summary.enumA.infeasible += stat.infeasible;
    summary.enumA.mismatches += stat.mismatches; summary.enumA.witnessChecks += stat.witnessChecks; summary.enumA.witnessViolations += stat.witnessViolations;
    console.log(`ENUM-A n=${nRows}: cases=${stat.cases} feasible=${stat.feasible} infeasible=${stat.infeasible} witnessChecks=${stat.witnessChecks} witnessViol=${stat.witnessViolations} mismatches=${stat.mismatches} (${stat.elapsedMs}ms)`);
  }
  if (args.enums.includes("B")) {
    const t0 = Date.now();
    const stat = { nRows, statesPerRow: states, total, cases: 0, boundaryEvaluations: 0, verdictMismatches: 0, ratioMismatches: 0, noWarningWithin: 0, elapsedMs: 0 };
    for (const rowStates of product(states, nRows)) {
      const baseInput = buildRows(rowStates);
      const model = core.deriveContractModel({ ...baseInput, fundingAmount: 1 });
      const joint = core.oracleJoint(model);
      const totals = core.independentTotals(model, joint);
      stat.cases += 1;
      if (!joint.feasible || !totals.safe) {
        // 불가능 입력: 임의 조달액 경계에서도 확정 판정 금지 (대표값 1개)
        const a = shared.assessFinancialConsistency({ ...baseInput, fundingAmount: EOK });
        const snap = core.snapshotTotal(a);
        stat.boundaryEvaluations += 1;
        if (!snap || snap.fundingComparison !== "UNKNOWN" || snap.feasibilityState !== "PROVEN_INFEASIBLE") { stat.verdictMismatches += 1; if (summary.enumB.samples.length < 5) summary.enumB.samples.push({ nRows, kind: "infeasible", rowStates: rowStates.map(([o, am]) => `${OPTIONS[o]}@${AMOUNTS[am] / EOK}억`), got: snap?.fundingComparison }); }
        continue;
      }
      const bs = core.boundaryFundingAmounts(totals.totalMin, totals.totalMax);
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
        // 비율: 독립 BigInt 사사오입 기준
        const expMin = core.percentTenthsHalfUp(BigInt(totals.totalMin), BigInt(funding));
        const expMax = core.percentTenthsHalfUp(BigInt(totals.totalMax), BigInt(funding));
        const gotMin = core.productRatioTenths(snap.feasibleMinRatioPercent);
        const gotMax = core.productRatioTenths(snap.feasibleMaximumRatioPercent);
        if (gotMin !== expMin || gotMax !== expMax) {
          stat.ratioMismatches += 1;
          if (summary.enumB.samples.length < 5) summary.enumB.samples.push({ nRows, funding, ratio: { expMin: Number(expMin) / 10, gotMin: snap.feasibleMinRatioPercent, expMax: Number(expMax) / 10, gotMax: snap.feasibleMaximumRatioPercent } });
        }
      }
    }
    stat.elapsedMs = Date.now() - t0;
    summary.enumB.spaces.push(stat);
    summary.enumB.totalCases += stat.cases; summary.enumB.boundaryEvaluations += stat.boundaryEvaluations;
    summary.enumB.verdictMismatches += stat.verdictMismatches; summary.enumB.ratioMismatches += stat.ratioMismatches; summary.enumB.noWarningWithin += stat.noWarningWithin;
    console.log(`ENUM-B n=${nRows}: cases=${stat.cases} boundaryEvals=${stat.boundaryEvaluations} verdictMismatch=${stat.verdictMismatches} ratioMismatch=${stat.ratioMismatches} noWarnWithin=${stat.noWarningWithin} (${stat.elapsedMs}ms)`);
  }
}
summary.pass = summary.enumA.mismatches === 0 && summary.enumA.witnessViolations === 0 && summary.enumB.verdictMismatches === 0 && summary.enumB.ratioMismatches === 0;
summary.status = summary.pass ? "PASS" : "FAIL";
if (args.out) { mkdirSync(dirname(resolve(args.out)), { recursive: true }); writeFileSync(args.out, JSON.stringify(summary, null, 1)); }
console.log(JSON.stringify({ status: summary.status, enumA: { cases: summary.enumA.totalCases, mismatches: summary.enumA.mismatches, witnessChecks: summary.enumA.witnessChecks, witnessViolations: summary.enumA.witnessViolations }, enumB: { cases: summary.enumB.totalCases, boundaryEvaluations: summary.enumB.boundaryEvaluations, verdictMismatches: summary.enumB.verdictMismatches, ratioMismatches: summary.enumB.ratioMismatches, noWarningWithin: summary.enumB.noWarningWithin } }, null, 1));
process.exit(summary.pass ? 0 : 1);
