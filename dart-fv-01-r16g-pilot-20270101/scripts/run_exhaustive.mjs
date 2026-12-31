/**
 * DART-FV-01 — 사전 정의 소규모 유한 입력 공간 100% 완전열거 (독립 오라클 vs shared.ts)
 *
 * 공간(2·3·4행 전수):
 *   각 행 옵션(행 i):
 *     strong:G0@S · strong:G1@S · strong:G0@U{i} · strong:G1@U{i}
 *     · cellonly@S · free · weak:G2 · candconflict:G0+G1@S
 *   금액 ∈ {10억, 20억, 30억}
 *  → 8 옵션 × 3 금액 = 24 상태/행 (n=2: 576 / n=3: 13,824 / n=4: 331,776)
 * 사용:
 *   node run_exhaustive.mjs --target r16g --out results/exhaustive_r16g.json [--n 2,3] [--max 2000000]
 */
import { writeFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const LAB = process.env.FV01_LAB ?? "/workspace/.tmp/dart_fv01_lab";
const BUNDLE_DIR = process.env.FV01_BUNDLE_DIR ?? `${LAB}/tree_r16g/artifacts/api-server/test`;
const { deriveOwnershipModel, oracleBruteForce, pickFinancialWarning, snapshotWarning, EOK } = await import("./lib_fv01.mjs");

function parseArgs(argv) {
  const args = { target: "r16g", out: null, ns: [2, 3], maxCases: 2_000_000 };
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === "--target") args.target = argv[++i];
    else if (argv[i] === "--out") args.out = argv[++i];
    else if (argv[i] === "--n") args.ns = argv[++i].split(",").map(Number);
    else if (argv[i] === "--max") args.maxCases = Number(argv[++i]);
  }
  return args;
}
const args = parseArgs(process.argv.slice(2));
process.env.DATABASE_URL ||= "postgres://fv01:fv01@127.0.0.1:5499/fv01";
process.env.NODE_ENV ||= "test";
const bundleName = args.target === "r15g" ? "shared_r15g.mjs" : "shared_r16g.mjs";
const shared = await import(pathToFileURL(`${BUNDLE_DIR}/${bundleName}`).href);

const AMOUNTS = [10 * EOK, 20 * EOK, 30 * EOK];
const OPTIONS = [
  "strong:G0@S", "strong:G1@S", "strong:G0@U", "strong:G1@U",
  "cellonly@S", "free", "weak:G2", "candconflict:G0+G1@S",
];

function buildRows(rowStates) {
  const recipientDetails = [];
  const amountCandidates = [];
  rowStates.forEach((state, i) => {
    const [optionIdx, amountIdx] = state;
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
    for (let i = nRows - 1; i >= 0; i -= 1) {
      idx[i] = x % statesPerRow;
      x = Math.floor(x / statesPerRow);
    }
    yield idx.map((v) => [Math.floor(v / AMOUNTS.length), v % AMOUNTS.length]);
  }
}

const summary = {
  generatedAt: new Date().toISOString(),
  target: args.target,
  sharedBundle: bundleName,
  tool: "exhaustive-enumeration",
  spaces: [],
  totalCases: 0,
  totalMismatches: 0,
  mismatchSamples: [],
};

for (const nRows of args.ns) {
  // n=2,3,4 모두 전체 8 옵션 × 3 금액 = 24 상태/행 전수(2: 576 / 3: 13,824 / 4: 331,776)
  const options = null;
  const states = OPTIONS.length * AMOUNTS.length;
  const total = Math.pow(states, nRows);
  if (total > args.maxCases) {
    summary.spaces.push({ nRows, statesPerRow: states, total, skipped: true, reason: `exceeds maxCases ${args.maxCases}` });
    continue;
  }
  const started = Date.now();
  let cases = 0;
  let feasibleCases = 0;
  let infeasibleCases = 0;
  let mismatches = 0;
  for (const statesIdx of product(states, nRows)) {
    const rowStates = statesIdx.map(([optionRaw, amountIdx]) => {
      if (options) return [options[optionRaw % options.length], amountIdx];
      return [optionRaw % OPTIONS.length, amountIdx];
    });
    const extracted = buildRows(rowStates);
    const model = deriveOwnershipModel(extracted);
    const oracle = oracleBruteForce(model);
    const warning = pickFinancialWarning(shared.assessFinancialConsistency(extracted));
    const snap = snapshotWarning(warning);
    cases += 1;
    let ok;
    const problems = [];
    if (oracle.feasible) {
      feasibleCases += 1;
      ok = snap !== null
        && snap.feasibleMinStatus === "EXACT" && snap.possibleTotalMin === oracle.min
        && snap.feasibleMaximumStatus === "EXACT" && snap.feasibleMaximum === oracle.max;
      if (!ok) problems.push(`min/max shared=${snap?.feasibleMinStatus}/${snap?.possibleTotalMin}/${snap?.feasibleMaximumStatus}/${snap?.feasibleMaximum} oracle=${oracle.min}/${oracle.max}`);
    } else {
      infeasibleCases += 1;
      ok = snap !== null && snap.feasibleMinStatus === "CONSERVATIVE_ONLY" && snap.feasibleMaximum === null
        && snap.minProof?.acceptedInterpretations === 0;
      if (!ok) problems.push(`infeasible mismatch shared=${snap?.feasibleMinStatus}/${snap?.feasibleMaximum}/${snap?.minProof?.acceptedInterpretations}`);
    }
    if (!ok) {
      mismatches += 1;
      if (summary.mismatchSamples.length < 10) {
        summary.mismatchSamples.push({ nRows, rowStates: rowStates.map(([o, a]) => `${OPTIONS[o]}@${AMOUNTS[a] / EOK}억`), extracted, oracle, shared: snap, problems });
      }
    }
  }
  const elapsedMs = Date.now() - started;
  summary.spaces.push({
    nRows, options: options ? options.map((i) => OPTIONS[i]) : OPTIONS, amounts: AMOUNTS.map((v) => `${v / EOK}억`),
    statesPerRow: states, total, cases, feasibleCases, infeasibleCases, mismatches, elapsedMs,
  });
  summary.totalCases += cases;
  summary.totalMismatches += mismatches;
  process.stderr.write(`[${args.target}] exhaustive n=${nRows}: cases=${cases} feasible=${feasibleCases} infeasible=${infeasibleCases} mismatches=${mismatches} (${elapsedMs}ms)\n`);
}

if (args.out) {
  mkdirSync(dirname(resolve(args.out)), { recursive: true });
  writeFileSync(args.out, JSON.stringify(summary, null, 1));
}
console.log(JSON.stringify({ target: args.target, totalCases: summary.totalCases, totalMismatches: summary.totalMismatches, spaces: summary.spaces }, null, 1));
