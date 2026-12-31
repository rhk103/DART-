/**
 * DART-FV-01 — 명시 회귀 반례 대조(R16-G vs R15-G) 및 신규 관찰 재현
 * 사용: node run_regressions.mjs --out results/regressions.json
 */
import { writeFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const LAB = process.env.FV01_LAB ?? "/workspace/.tmp/dart_fv01_lab";
const BUNDLE_DIR = process.env.FV01_BUNDLE_DIR ?? `${LAB}/tree_r16g/artifacts/api-server/test`;
const { pickFinancialWarning, snapshotWarning, deriveOwnershipModel, oracleBruteForce, EOK } = await import("./lib_fv01.mjs");
process.env.DATABASE_URL ||= "postgres://fv01:fv01@127.0.0.1:5499/fv01";
process.env.NODE_ENV ||= "test";
const shared16 = await import(pathToFileURL(`${BUNDLE_DIR}/shared_r16g.mjs`).href);
const shared15 = await import(pathToFileURL(`${BUNDLE_DIR}/shared_r15g.mjs`).href);

let outPath = null;
for (let i = 2; i < process.argv.length; i += 1) if (process.argv[i] === "--out") outPath = process.argv[i + 1];

const row = (key, over = {}) => ({ name: `대상 ${key}`, allocationRowKey: key, ownership: "GROUP_TOTAL", investmentAmount: 90 * EOK, ...over });
const extracted = (recipientDetails, fundingAmount = 1) => ({ fundingAmount, recipientDetails, amountCandidates: [] });

const cases = [
  {
    id: "FIN-X15-01", note: "자유 90억 + 제약 2행 90억 → 최소 90억/최대 270억(R16-G) vs 180억(R15-G, EXT-R15-01)",
    input: extracted([
      row("ROW-1", { ownershipRef: "G1", sourceCellId: "C1" }),
      row("ROW-2", { ownershipRef: "G2", sourceCellId: "C1" }),
      row("ROW-F", {}),
    ], 200 * EOK),
    expectR16: { possibleTotalMin: 90 * EOK, feasibleMaximum: 270 * EOK, feasibleMaximumStatus: "EXACT", fundingComparison: "POSSIBLE_EXCESS" },
    expectR15: { feasibleMaximum: 180 * EOK, fundingComparison: "WITHIN" },
  },
  {
    id: "FIN-X15-02", note: "자유 40억+50억 + 제약 2행 90억 → 최소 180억/최대 270억",
    input: extracted([
      row("ROW-1", { ownershipRef: "G1", sourceCellId: "C1" }),
      row("ROW-2", { ownershipRef: "G2", sourceCellId: "C1" }),
      row("ROW-F40", { investmentAmount: 40 * EOK }),
      row("ROW-F50", { investmentAmount: 50 * EOK }),
    ], 200 * EOK),
    expectR16: { possibleTotalMin: 180 * EOK, feasibleMaximum: 270 * EOK, feasibleMaximumStatus: "EXACT" },
  },
  {
    id: "EXT-R13-02", note: "쌍별 겹침(G1G2/G2G3/G1G3, 90억) → 최소 180억",
    input: extracted([
      row("P1", { ownershipRef: "G1", sourceCellId: "C1" }), row("P2", { ownershipRef: "G2", sourceCellId: "C1" }),
      row("P3", { ownershipRef: "G2", sourceCellId: "C2" }), row("P4", { ownershipRef: "G3", sourceCellId: "C2" }),
      row("P5", { ownershipRef: "G1", sourceCellId: "C3" }), row("P6", { ownershipRef: "G3", sourceCellId: "C3" }),
    ], 120 * EOK),
    expectR16: { possibleTotalMin: 180 * EOK, feasibleMaximum: 270 * EOK, fundingComparison: "DEFINITE_EXCESS" },
  },
  {
    id: "F14-09-three-bucket-infeasible", note: "3버킷(70/90/110억)×2키 불가능 → PROVEN_INFEASIBLE·UNKNOWN",
    input: extracted([
      row("B1", { ownershipRef: "G1", sourceCellId: "C70", investmentAmount: 70 * EOK }),
      row("B2", { ownershipRef: "G2", sourceCellId: "C70", investmentAmount: 70 * EOK }),
      row("B3", { ownershipRef: "G1", sourceCellId: "C90", investmentAmount: 90 * EOK }),
      row("B4", { ownershipRef: "G2", sourceCellId: "C90", investmentAmount: 90 * EOK }),
      row("B5", { ownershipRef: "G1", sourceCellId: "C110", investmentAmount: 110 * EOK }),
      row("B6", { ownershipRef: "G2", sourceCellId: "C110", investmentAmount: 110 * EOK }),
    ], 200 * EOK),
    expectR16: { feasibleMinStatus: "CONSERVATIVE_ONLY", feasibleMaximumStatus: "UNCONFIRMED", feasibilityState: "PROVEN_INFEASIBLE", fundingComparison: "UNKNOWN" },
  },
  {
    id: "F15-12-legacy-conflict", note: "G-L {70억,90억} + 자유 90억 → 최소 90억/최대 180억",
    input: extracted([
      row("ROW-L1", { ownershipRef: "G-L", sourceCellId: "CL", investmentAmount: 70 * EOK }),
      row("ROW-L2", { ownershipRef: "G-L", sourceCellId: "CL", investmentAmount: 90 * EOK }),
      row("ROW-LU", { investmentAmount: 90 * EOK }),
    ], 200 * EOK),
    expectR16: { possibleTotalMin: 90 * EOK, feasibleMaximum: 180 * EOK, feasibleMinStatus: "EXACT", feasibleMaximumStatus: "EXACT" },
  },
  {
    id: "F15-09-safe-integer-mixed-arithmetic", note: "혼합 산술 실패 해석 1건 → 최소 EXACT 9e15, 최대 UNCONFIRMED(UNSAFE_INTEGER_SUM)",
    input: extracted([
      row("ROW-H-G1", { ownershipRef: "G-HUGE", sourceCellId: "CHG1", investmentAmount: 4_500_000_000_000_000 }),
      row("ROW-H-G2", { ownershipRef: "G-HUGE", sourceCellId: "CHG2", investmentAmount: 5_000_000_000_000_000 }),
      row("ROW-H-A", { ownershipRef: "A-HUGE", sourceCellId: "CHA1", investmentAmount: 4_500_000_000_000_000 }),
    ], 1_000_000_000_000_000),
    expectR16: { code: "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT", feasibleMinStatus: "EXACT", feasibleMaximum: null, feasibleMaximumStatus: "UNCONFIRMED", fundingComparison: "UNKNOWN" },
  },
];

// F15-09 추가 단언: minProof.acceptedInterpretations=1 · arithmeticUnrepresentableInterpretations=1 · maxProof.reason=UNSAFE_INTEGER_SUM

const results = [];
let allExpectationsMet = true;
for (const c of cases) {
  const model = deriveOwnershipModel(c.input);
  const oracle = oracleBruteForce(model);
  const w16 = pickFinancialWarning(shared16.assessFinancialConsistency(c.input));
  const s16 = snapshotWarning(w16);
  const w15 = pickFinancialWarning(shared15.assessFinancialConsistency(c.input));
  const s15 = snapshotWarning(w15);
  const checks = [];
  for (const [field, expected] of Object.entries(c.expectR16 ?? {})) {
    const actual = field === "feasibilityState" ? s16?.feasibilityState : s16?.[field];
    const pass = actual === expected;
    if (!pass) allExpectationsMet = false;
    checks.push({ target: "R16-G", field, expected, actual, pass });
  }
  for (const [field, expected] of Object.entries(c.expectR15 ?? {})) {
    const actual = s15?.[field];
    const pass = actual === expected;
    if (!pass) allExpectationsMet = false;
    checks.push({ target: "R15-G", field, expected, actual, pass });
  }
  if (c.id === "F15-09-safe-integer-mixed-arithmetic") {
    const extra = [
      ["minProof.acceptedInterpretations", 1, s16?.minProof?.acceptedInterpretations],
      ["minProof.arithmeticUnrepresentableInterpretations", 1, s16?.minProof?.arithmeticUnrepresentableInterpretations],
      ["maxProof.reason", "UNSAFE_INTEGER_SUM", s16?.maxProof?.reason],
      ["maxProof.maximumSearchComplete", false, s16?.maxProof?.maximumSearchComplete],
    ];
    for (const [field, expected, actual] of extra) {
      const pass = actual === expected;
      if (!pass) allExpectationsMet = false;
      checks.push({ target: "R16-G", field, expected, actual, pass });
    }
  }
  results.push({ id: c.id, note: c.note, oracle, R16G: s16, R15G: s15, checks });
}

// 신규 관찰 FV01-NEW-01: 자유 행 2건 동일 금액 최대 증거 가상 단위키 #index 가 행 순서 의존
const p4bRows = [
  { name: "대상 0", allocationRowKey: "ROW-00", ownership: "GROUP_TOTAL", ownershipRef: "G0", sourceCellId: "CL", investmentAmount: 10 * EOK },
  { name: "대상 1", allocationRowKey: "ROW-01", ownership: "GROUP_TOTAL", ownershipRef: "G0", sourceCellId: "CL", investmentAmount: 20 * EOK },
  { name: "자유 0", allocationRowKey: "ROW-02", ownership: "GROUP_TOTAL", investmentAmount: 10 * EOK },
  { name: "자유 1", allocationRowKey: "ROW-03", ownership: "GROUP_TOTAL", investmentAmount: 10 * EOK },
];
const orderA = extracted(p4bRows);
const orderB = extracted([...p4bRows].reverse());
const wA = pickFinancialWarning(shared16.assessFinancialConsistency(orderA));
const wB = pickFinancialWarning(shared16.assessFinancialConsistency(orderB));
const diffTopFields = Object.keys(wA).filter((k) => JSON.stringify(wA[k]) !== JSON.stringify(wB[k]));
const assignA = wA.feasibleMaximumProof.assignmentByRow.map((r) => ({ rowRef: r.rowRef, unitKey: r.unitKey, amount: r.bucketAmount }));
const assignB = wB.feasibleMaximumProof.assignmentByRow.map((r) => ({ rowRef: r.rowRef, unitKey: r.unitKey, amount: r.bucketAmount }));
const businessValuesEqual = wA.possibleTotalMin === wB.possibleTotalMin
  && wA.feasibleMaximum === wB.feasibleMaximum
  && wA.feasibleMinStatus === wB.feasibleMinStatus
  && wA.feasibleMaximumStatus === wB.feasibleMaximumStatus
  && wA.fundingComparison === wB.fundingComparison;
const findingNew01 = {
  id: "FV01-NEW-01",
  title: "행 순서 셔플 시 최대 증거의 자유 행 가상 단위키 #index 배정이 뒤바뀐다 (수치·판정 영향 없음)",
  severityCandidate: "MINOR/INFO (증거 라벨 순서 의존; 금액·상태·판정 불변)",
  property: "P4b_permutation_invariance_full_proof_assignment",
  howFound: "fast-check 5.0.1 shrink 결과 (legacy-claim-conflict 가족: G0 {10억,20억} + 자유 행 10억×2)",
  inputOrderA: orderA,
  inputOrderB: orderB,
  oracle: oracleBruteForce(deriveOwnershipModel(orderA)),
  sharedA: { possibleTotalMin: wA.possibleTotalMin, feasibleMaximum: wA.feasibleMaximum, feasibleMinStatus: wA.feasibleMinStatus, feasibleMaximumStatus: wA.feasibleMaximumStatus, fundingComparison: wA.fundingComparison, maxProofAssignmentByRow: assignA },
  sharedB: { possibleTotalMin: wB.possibleTotalMin, feasibleMaximum: wB.feasibleMaximum, feasibleMinStatus: wB.feasibleMinStatus, feasibleMaximumStatus: wB.feasibleMaximumStatus, fundingComparison: wB.fundingComparison, maxProofAssignmentByRow: assignB },
  diffTopLevelFields: diffTopFields,
  businessValuesEqual,
  classification: businessValuesEqual ? "PROOF_LABEL_ORDER_DEPENDENCE_ONLY" : "BUSINESS_VALUE_DIFFERENCE",
  reproCommand: "DATABASE_URL=postgres://fv01:fv01@127.0.0.1:5499/fv01 node scripts/run_findings.mjs",
};
if (outPath) {
  mkdirSync(dirname(resolve(outPath)), { recursive: true });
  writeFileSync(outPath, JSON.stringify({ generatedAt: new Date().toISOString(), allExpectationsMet, cases: results, findingNew01 }, null, 1));
}
console.log(JSON.stringify({
  allExpectationsMet,
  cases: results.map((r) => ({ id: r.id, pass: r.checks.every((c) => c.pass), oracle: r.oracle, R16G: { min: r.R16G?.possibleTotalMin, max: r.R16G?.feasibleMaximum, minS: r.R16G?.feasibleMinStatus, maxS: r.R16G?.feasibleMaximumStatus, fc: r.R16G?.fundingComparison, fs: r.R16G?.feasibilityState }, R15G: { min: r.R15G?.possibleTotalMin, max: r.R15G?.feasibleMaximum, fc: r.R15G?.fundingComparison } })),
  findingNew01: { id: findingNew01.id, classification: findingNew01.classification, businessValuesEqual, diffTopLevelFields: diffTopFields },
}, null, 1));
