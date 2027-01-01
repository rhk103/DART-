/**
 * DART-FV-02.1 — 명시 회귀 6건(R16-G vs R15-G) · FV-01 최소 반례 2건 동일 입력 재현 · R15-G 완전열거 대조군
 * 사용: node run_regressions_fv02.mjs --out results/regressions_fv02.json
 */
import { writeFileSync, mkdirSync, readFileSync, existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { createHash } from "node:crypto";

const LAB = process.env.FV021_LAB ?? "/workspace/.tmp/dart_fv02_lab";
const FV01_PKG = "/workspace/downloads/dart-fv-01-r16g-pilot-20270101";
const core = await import("./lib_fv02_core.mjs");
const gate = await import("./gate_fv021.mjs");
const { contract, loadRunRecord, identityFor, processResources } = await import("./lib_fv021_contract.mjs");
const witness = await import("./lib_fv02_witness.mjs");
const runRecord = loadRunRecord();
if (!runRecord) { console.error("RUN_RECORD_MISSING: init_run_fv021.mjs 를 먼저 실행하라"); process.exit(3); }

let outPath = null;
for (let i = 2; i < process.argv.length; i += 1) if (process.argv[i] === "--out") outPath = process.argv[i + 1];
process.env.DATABASE_URL = "postgres://fv02:fv02@127.0.0.1:5499/fv02";
process.env.NODE_ENV = "test";
const fp = JSON.parse(readFileSync(`${LAB}/fingerprints.json`, "utf8"));
const sha = (p) => createHash("sha256").update(readFileSync(p)).digest("hex");
const b16 = `${LAB}/tree_r16g/artifacts/api-server/test/shared_r16g.mjs`;
const b15 = `${LAB}/tree_r15g/artifacts/api-server/test/shared_r15g.mjs`;
if (sha(b16) !== fp.r16g.bundleSha256 || sha(b15) !== fp.r15g.bundleSha256) { console.error("FINGERPRINT_BLOCK: bundle mismatch"); process.exit(3); }
const shared16 = await import(pathToFileURL(b16).href);
const shared15 = await import(pathToFileURL(b15).href);

const EOK = core.EOK;
const row = (key, over = {}) => ({ name: `대상 ${key}`, allocationRowKey: key, ownership: "GROUP_TOTAL", investmentAmount: 90 * EOK, ...over });
const extracted = (recipientDetails, fundingAmount = 1) => ({ fundingAmount, recipientDetails, amountCandidates: [] });

const cases = [
  { id: "FIN-X15-01", note: "자유 90억 + 제약 2행 90억 → 오라클 90/270억; R16-G 270억 EXACT POSSIBLE_EXCESS(조달 200억) vs R15-G 180억 WITHIN(EXT-R15-01)",
    input: extracted([row("ROW-1", { ownershipRef: "G1", sourceCellId: "C1" }), row("ROW-2", { ownershipRef: "G2", sourceCellId: "C1" }), row("ROW-F", {})], 200 * EOK),
    expectR16: { possibleTotalMin: 90 * EOK, feasibleMaximum: 270 * EOK, feasibleMaximumStatus: "EXACT", fundingComparison: "POSSIBLE_EXCESS" },
    expectR15: { feasibleMaximum: 180 * EOK, fundingComparison: "WITHIN" } },
  { id: "FIN-X15-02", note: "자유 40억+50억 + 제약 2행 90억 → 오라클 180/270억",
    input: extracted([row("ROW-1", { ownershipRef: "G1", sourceCellId: "C1" }), row("ROW-2", { ownershipRef: "G2", sourceCellId: "C1" }),
      row("ROW-F40", { investmentAmount: 40 * EOK }), row("ROW-F50", { investmentAmount: 50 * EOK })], 200 * EOK),
    expectR16: { possibleTotalMin: 180 * EOK, feasibleMaximum: 270 * EOK, feasibleMaximumStatus: "EXACT" } },
  { id: "EXT-R13-02", note: "쌍별 겹침 90억×3셀, 조달 120억 → 180/270억 DEFINITE_EXCESS",
    input: extracted([row("P1", { ownershipRef: "G1", sourceCellId: "C1" }), row("P2", { ownershipRef: "G2", sourceCellId: "C1" }),
      row("P3", { ownershipRef: "G2", sourceCellId: "C2" }), row("P4", { ownershipRef: "G3", sourceCellId: "C2" }),
      row("P5", { ownershipRef: "G1", sourceCellId: "C3" }), row("P6", { ownershipRef: "G3", sourceCellId: "C3" })], 120 * EOK),
    expectR16: { possibleTotalMin: 180 * EOK, feasibleMaximum: 270 * EOK, fundingComparison: "DEFINITE_EXCESS" } },
  { id: "F14-09-three-bucket-infeasible", note: "3버킷(70/90/110억)×2키 불가능 → PROVEN_INFEASIBLE·UNKNOWN",
    input: extracted([row("B1", { ownershipRef: "G1", sourceCellId: "C70", investmentAmount: 70 * EOK }), row("B2", { ownershipRef: "G2", sourceCellId: "C70", investmentAmount: 70 * EOK }),
      row("B3", { ownershipRef: "G1", sourceCellId: "C90", investmentAmount: 90 * EOK }), row("B4", { ownershipRef: "G2", sourceCellId: "C90", investmentAmount: 90 * EOK }),
      row("B5", { ownershipRef: "G1", sourceCellId: "C110", investmentAmount: 110 * EOK }), row("B6", { ownershipRef: "G2", sourceCellId: "C110", investmentAmount: 110 * EOK })], 200 * EOK),
    expectR16: { feasibleMinStatus: "CONSERVATIVE_ONLY", feasibleMaximumStatus: "UNCONFIRMED", feasibilityState: "PROVEN_INFEASIBLE", fundingComparison: "UNKNOWN" } },
  { id: "F15-12-legacy-conflict", note: "G-L {70억,90억} + 자유 90억 → 90/180억",
    input: extracted([row("ROW-L1", { ownershipRef: "G-L", sourceCellId: "CL", investmentAmount: 70 * EOK }), row("ROW-L2", { ownershipRef: "G-L", sourceCellId: "CL", investmentAmount: 90 * EOK }),
      row("ROW-LU", { investmentAmount: 90 * EOK })], 200 * EOK),
    expectR16: { possibleTotalMin: 90 * EOK, feasibleMaximum: 180 * EOK, feasibleMinStatus: "EXACT", feasibleMaximumStatus: "EXACT" } },
  { id: "F15-09-safe-integer-mixed-arithmetic", note: "혼합 산술 실패 해석 1건 → 최소 EXACT 9e15, 최대 UNCONFIRMED(UNSAFE_INTEGER_SUM)",
    input: extracted([row("ROW-H-G1", { ownershipRef: "G-HUGE", sourceCellId: "CHG1", investmentAmount: 4_500_000_000_000_000 }),
      row("ROW-H-G2", { ownershipRef: "G-HUGE", sourceCellId: "CHG2", investmentAmount: 5_000_000_000_000_000 }),
      row("ROW-H-A", { ownershipRef: "A-HUGE", sourceCellId: "CHA1", investmentAmount: 4_500_000_000_000_000 })], 1_000_000_000_000_000),
    expectR16: { code: "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT", feasibleMinStatus: "EXACT", feasibleMaximum: null, feasibleMaximumStatus: "UNCONFIRMED", fundingComparison: "UNKNOWN" } },
];

const results = [];
let allMet = true;
for (const c of cases) {
  const model = core.deriveContractModel(c.input);
  const joint = core.oracleJoint(model);
  const totals = core.independentTotals(model, joint);
  const s16 = core.snapshotTotal(shared16.assessFinancialConsistency(c.input));
  const s15 = core.snapshotTotal(shared15.assessFinancialConsistency(c.input));
  const checks = [];
  for (const [field, expected] of Object.entries(c.expectR16 ?? {})) {
    const actual = s16 ? s16[field] : undefined;
    const pass = actual === expected; if (!pass) allMet = false;
    checks.push({ target: "R16-G", field, expected, actual: actual ?? null, pass });
  }
  for (const [field, expected] of Object.entries(c.expectR15 ?? {})) {
    const actual = s15 ? s15[field] : undefined;
    const pass = actual === expected; if (!pass) allMet = false;
    checks.push({ target: "R15-G", field, expected, actual: actual ?? null, pass });
  }
  if (c.id === "F15-09-safe-integer-mixed-arithmetic") {
    for (const [field, expected, actual] of [
      ["minProof.acceptedInterpretations", 1, s16?.minProof?.acceptedInterpretations],
      ["minProof.arithmeticUnrepresentableInterpretations", 1, s16?.minProof?.arithmeticUnrepresentableInterpretations],
      ["maxProof.reason", "UNSAFE_INTEGER_SUM", s16?.maxProof?.reason],
      ["maxProof.maximumSearchComplete", false, s16?.maxProof?.maximumSearchComplete],
    ]) { const pass = actual === expected; if (!pass) allMet = false; checks.push({ target: "R16-G", field, expected, actual: actual ?? null, pass }); }
  }
  results.push({ id: c.id, note: c.note, oracle: { feasible: joint.feasible, min: joint.min, max: joint.max }, totals, R16G: { min: s16?.possibleTotalMin ?? null, max: s16?.feasibleMaximum ?? null, minS: s16?.feasibleMinStatus, maxS: s16?.feasibleMaximumStatus, fc: s16?.fundingComparison, fs: s16?.feasibilityState, code: s16?.code }, R15G: { min: s15?.possibleTotalMin ?? null, max: s15?.feasibleMaximum ?? null, fc: s15?.fundingComparison }, checks });
}

/* ── FV-01 최소 반례 2건 동일 입력 재현 (EXPECTED_FAILURE_VERIFIED) ── */
const repro = [];
for (const [file, expected] of [
  ["R15G-RP1-minimal-counterexample.json", { defectKind: "EXT-R15-01_MAX_UNDERCOUNT" }],
  ["R15G-RP5-minimal-counterexample.json", { defectKind: "EXT-R15-02_DEFINITE_VERDICT_WITHOUT_FEASIBILITY" }],
]) {
  const path = `${FV01_PKG}/counterexamples/${file}`;
  if (!existsSync(path)) { repro.push({ file, error: "missing FV-01 counterexample" }); allMet = false; continue; }
  const ce = JSON.parse(readFileSync(path, "utf8"));
  const input = ce.input; const options = ce.options ?? undefined;
  const model = core.deriveContractModel(input);
  const joint = core.oracleJoint(model);
  const totals = core.independentTotals(model, joint);
  const a16 = shared16.assessFinancialConsistency(input, options);
  const a15 = shared15.assessFinancialConsistency(input, options);
  const s16 = core.snapshotTotal(a16); const s15 = core.snapshotTotal(a15);
  let outcome; let detail;
  if (expected.defectKind === "EXT-R15-01_MAX_UNDERCOUNT") {
    const r15Under = s15 && s15.feasibleMaximumStatus === "EXACT" && s15.feasibleMaximum !== null && joint.feasible && s15.feasibleMaximum < totals.totalMax;
    const r16Fixed = s16 && s16.feasibleMaximumStatus === "EXACT" && s16.feasibleMaximum === totals.totalMax && s16.possibleTotalMin === totals.totalMin && s16.feasibilityState === "PROVEN_FEASIBLE";
    const w16 = r16Fixed ? witness.verifyFinancialWitness({ model, proof: s16.maxProof, kind: "MAX", productTotal: s16.feasibleMaximum }) : { ok: false };
    outcome = { defectKind: expected.defectKind, detected: r15Under === true, reproduced: r15Under === true && s15.feasibleMaximum === ce.R15G?.feasibleMaximum, fixedCandidatePassed: r16Fixed === true && w16.ok === true, unexpectedException: false };
    detail = { oracleMonths: { min: totals.totalMin, max: totals.totalMax }, R15G: { max: s15?.feasibleMaximum, maxS: s15?.feasibleMaximumStatus, fc: s15?.fundingComparison }, R16G: { min: s16?.possibleTotalMin, max: s16?.feasibleMaximum, maxS: s16?.feasibleMaximumStatus, fc: s16?.fundingComparison, witnessOK: w16.ok }, fv01Recorded: { R15Gmax: ce.R15G?.feasibleMaximum, R16Gmax: ce.R16G?.feasibleMaximum } };
  } else {
    const acc15 = a15.warnings?.find((w) => w.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
    const r15Bad = s15 && s15.fundingComparison === "DEFINITE_EXCESS" && (s15.minProof?.acceptedInterpretations ?? acc15?.feasibleMinProof?.acceptedInterpretations ?? 0) === 0;
    const r16Fixed = s16 && s16.fundingComparison === "UNKNOWN" && s16.feasibilityState === "NOT_ESTABLISHED" && (s16.minProof?.acceptedInterpretations ?? -1) === 0 && s16.minProof?.reason === "SEARCH_BUDGET_EXCEEDED";
    outcome = { defectKind: expected.defectKind, detected: r15Bad === true, reproduced: r15Bad === true && s15.fundingComparison === ce.R15G?.fundingComparison, fixedCandidatePassed: r16Fixed === true, unexpectedException: false };
    detail = { R15G: { fc: s15?.fundingComparison, acc: s15?.minProof?.acceptedInterpretations ?? acc15?.feasibleMinProof?.acceptedInterpretations ?? null }, R16G: { fc: s16?.fundingComparison, fs: s16?.feasibilityState, acc: s16?.minProof?.acceptedInterpretations, reason: s16?.minProof?.reason }, fv01Recorded: { R15Gfc: ce.R15G?.fundingComparison, R16Gfc: ce.R16G?.fundingComparison } };
  }
  const verdict = gate.verifyExpectedFailure(outcome, expected);
  if (verdict.status !== gate.STATUS.EXPECTED_FAILURE_VERIFIED) allMet = false;
  repro.push({ file, seed: ce.seed, numRunsExecuted: ce.numRunsExecuted, numShrinks: ce.numShrinks, counterexamplePath: ce.counterexamplePath, inputSha256: createHash("sha256").update(JSON.stringify(input)).digest("hex"), outcome, gateStatus: verdict.status, gateReason: verdict.reason, detail });
  console.log(`${file}: ${verdict.status}`, JSON.stringify(outcome));
}

/* ── R15-G 완전열거 대조군(같은 공간 n=2,3,4) — 기존 결함 검출 유지 확인 ── */
const AMOUNTS = [10 * EOK, 20 * EOK, 30 * EOK];
const OPTIONS = ["strong:G0@S", "strong:G1@S", "strong:G0@U", "strong:G1@U", "cellonly@S", "free", "weak:G2", "candconflict:G0+G1@S"];
function buildRows(rowStates) {
  const recipientDetails = []; const amountCandidates = [];
  rowStates.forEach(([optionIdx, amountIdx], i) => {
    const option = OPTIONS[optionIdx]; const amount = AMOUNTS[amountIdx];
    const key = `ROW-${String(i).padStart(2, "0")}`;
    const base = { name: `대상 ${i}`, allocationRowKey: key, ownership: "GROUP_TOTAL", investmentAmount: amount };
    if (option === "strong:G0@S") recipientDetails.push({ ...base, ownershipRef: "G0", sourceCellId: "S" });
    else if (option === "strong:G1@S") recipientDetails.push({ ...base, ownershipRef: "G1", sourceCellId: "S" });
    else if (option === "strong:G0@U") recipientDetails.push({ ...base, ownershipRef: "G0", sourceCellId: `U${i}` });
    else if (option === "strong:G1@U") recipientDetails.push({ ...base, ownershipRef: "G1", sourceCellId: `U${i}` });
    else if (option === "cellonly@S") recipientDetails.push({ ...base, sourceCellId: "S" });
    else if (option === "free") recipientDetails.push({ ...base });
    else if (option === "weak:G2") recipientDetails.push({ ...base, groupName: "공동 G2" });
    else { recipientDetails.push({ ...base, ownershipRef: "G0", sourceCellId: "S" }); amountCandidates.push({ ownership: "GROUP_TOTAL", allocationRowKey: key, ownershipRef: "G1", sourceCellId: "S", name: base.name }); }
  });
  return { fundingAmount: 1, recipientDetails, amountCandidates };
}
function* product(statesPerRow, nRows) {
  const idx = new Array(nRows).fill(0); const total = Math.pow(statesPerRow, nRows);
  for (let counter = 0; counter < total; counter += 1) { let x = counter; for (let i = nRows - 1; i >= 0; i -= 1) { idx[i] = x % statesPerRow; x = Math.floor(x / statesPerRow); } yield idx.map((v) => [Math.floor(v / AMOUNTS.length), v % AMOUNTS.length]); }
}
const r15Enum = [];
for (const nRows of [2, 3, 4]) {
  const states = OPTIONS.length * AMOUNTS.length; const total = Math.pow(states, nRows); const t0 = Date.now();
  let mismatches = 0; const samples = [];
  for (const rowStates of product(states, nRows)) {
    const extractedInput = buildRows(rowStates);
    const model = core.deriveContractModel(extractedInput);
    const joint = core.oracleJoint(model);
    const snap = core.snapshotTotal(shared15.assessFinancialConsistency(extractedInput));
    let ok;
    if (joint.feasible) ok = snap && snap.feasibleMinStatus === "EXACT" && snap.possibleTotalMin === joint.min && snap.feasibleMaximumStatus === "EXACT" && snap.feasibleMaximum === joint.max;
    else ok = snap && snap.feasibleMinStatus === "CONSERVATIVE_ONLY" && snap.feasibleMaximum === null && (snap.minProof?.acceptedInterpretations ?? 0) === 0;
    if (!ok) { mismatches += 1; if (samples.length < 3) samples.push({ rowStates: rowStates.map(([o, a]) => `${OPTIONS[o]}@${AMOUNTS[a] / EOK}억`), oracle: { min: joint.min, max: joint.max }, r15: { min: snap?.possibleTotalMin ?? null, max: snap?.feasibleMaximum ?? null } }); }
  }
  const stat = { nRows, cases: total, mismatches, elapsedMs: Date.now() - t0, samples };
  r15Enum.push(stat);
  console.log(`R15-G exhaustive n=${nRows}: cases=${total} mismatches=${mismatches} (${stat.elapsedMs}ms)`);
}
const r15Total = r15Enum.reduce((s, x) => s + x.mismatches, 0);

const summary = {
  generatedAt: new Date().toISOString(),
  runIdentity: identityFor(runRecord),
  processResources: processResources(),
  targetR16g: { bundleSha256: fp.r16g.bundleSha256 }, targetR15g: { bundleSha256: fp.r15g.bundleSha256 },
  regressions: results, allExpectationsMet: allMet,
  rpReproduction: repro,
  r15gExhaustive: { spaces: r15Enum, totalMismatches: r15Total, fv01RecordedTotal: 11764, detectionMaintained: r15Total > 0 },
  status: allMet && repro.every((r) => r.gateStatus === gate.STATUS.EXPECTED_FAILURE_VERIFIED) && r15Total > 0 ? "PASS" : "FAIL",
};
const gateResult = gate.evaluateRegressionsGate(summary, { contract });
summary.gate = gateResult;
if (outPath) { mkdirSync(dirname(resolve(outPath)), { recursive: true }); writeFileSync(outPath, JSON.stringify(summary, null, 1)); }
console.log(JSON.stringify({ allExpectationsMet: allMet, rp: repro.map((r) => ({ file: r.file, gateStatus: r.gateStatus })), r15Mismatches: r15Total, status: summary.status, gate: gateResult.status }, null, 1));
process.exit(gateResult.status === gate.STATUS.PASS ? 0 : 1);
