/**
 * DART-FV-01 — fast-check 속성 기반 자동 반례 탐색 (P1~P5) · 역방향 교정(R15-G) 겸용 러너
 *
 * 실행:
 *   node run_fastcheck.mjs --target r16g --out results/fastcheck_r16g.json [--runs 12000] [--seed 20270101]
 *   node run_fastcheck.mjs --target r15g --out results/reverse_r15g.json [--runs 4000] [--seed 20270101]
 */
import { writeFileSync, mkdirSync, existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const LAB = process.env.FV01_LAB ?? "/workspace/.tmp/dart_fv01_lab";
const VENDOR_FC = `${SCRIPT_DIR}/vendor/node_modules/fast-check/lib/fast-check.js`;
const FC_MODULE = process.env.FV01_FASTCHECK ?? (existsSync(VENDOR_FC) ? VENDOR_FC : `${LAB}/fc/node_modules/fast-check/lib/fast-check.js`);
const fc = (await import(pathToFileURL(FC_MODULE).href)).default ?? (await import(pathToFileURL(FC_MODULE).href));

const {
  buildInputFromSpec, deriveOwnershipModel, oracleBruteForce, pickFinancialWarning,
  snapshotWarning, permutationSnapshot, deepEqual, EOK, AMOUNT_POOL, GROUP_KEYS, CELL_KEYS, ROLES,
} = await import("./lib_fv01.mjs");

function parseArgs(argv) {
  const args = { target: "r16g", runs: 12000, seed: 20270101, out: null, quick: false };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === "--target") args.target = argv[++i];
    else if (a === "--runs") args.runs = Number(argv[++i]);
    else if (a === "--seed") args.seed = Number(argv[++i]);
    else if (a === "--out") args.out = argv[++i];
    else if (a === "--quick") args.quick = true;
  }
  if (args.quick) args.runs = Math.min(args.runs, 600);
  return args;
}
const args = parseArgs(process.argv.slice(2));
const LAB_TREE_TEST = process.env.FV01_BUNDLE_DIR ?? `${LAB}/tree_r16g/artifacts/api-server/test`;
process.env.DATABASE_URL ||= "postgres://fv01:fv01@127.0.0.1:5499/fv01";
process.env.NODE_ENV ||= "test";
const bundleName = args.target === "r15g" ? "shared_r15g.mjs" : "shared_r16g.mjs";
const shared = await import(pathToFileURL(`${LAB_TREE_TEST}/${bundleName}`).href);
const IS_R16 = args.target === "r16g";

/* ───────────────────────── 생성기 가족(arbitraries) ───────────────────────── */

const randomSpecArb = (fc) => fc.record({
  nRows: fc.integer({ min: 1, max: 6 }),
  roles: fc.array(fc.constantFrom(...ROLES), { minLength: 6, maxLength: 6 }),
  groups: fc.array(fc.integer({ min: 0, max: 3 }), { minLength: 6, maxLength: 6 }),
  cells: fc.array(fc.integer({ min: 0, max: 2 }), { minLength: 6, maxLength: 6 }),
  amounts: fc.array(fc.integer({ min: 0, max: 7 }), { minLength: 6, maxLength: 6 }),
  candGroups: fc.array(fc.integer({ min: 0, max: 2 }), { minLength: 6, maxLength: 6 }),
});
const randomInputArb = (fc) => randomSpecArb(fc).map((spec) => ({ family: "random", spec, ...buildInputFromSpec(spec) }));

const bucketSpecArb = (fc) => fc.record({
  buckets: fc.array(fc.record({
    g1: fc.integer({ min: 0, max: 3 }),
    delta: fc.integer({ min: 1, max: 3 }),
    amount: fc.integer({ min: 0, max: 7 }),
    extra: fc.integer({ min: 0, max: 1 }),
  }), { minLength: 1, maxLength: 3 }),
  freeAmounts: fc.array(fc.integer({ min: 0, max: 7 }), { maxLength: 2 }),
});
function buildBucketInput(spec) {
  const recipientDetails = [];
  let rowIndex = 0;
  const pushRow = (cell, group, amount) => {
    recipientDetails.push({
      name: `대상 ${rowIndex}`, allocationRowKey: `ROW-${String(rowIndex).padStart(2, "0")}`,
      ownership: "GROUP_TOTAL", ownershipRef: group, sourceCellId: cell,
      investmentAmount: amount,
    });
    rowIndex += 1;
  };
  for (let b = 0; b < spec.buckets.length; b += 1) {
    const bucket = spec.buckets[b];
    const cell = `B${b}`;
    const amount = AMOUNT_POOL[bucket.amount % AMOUNT_POOL.length];
    const g1 = `G${bucket.g1 % 4}`;
    const g2 = `G${(bucket.g1 + bucket.delta) % 4}`;
    pushRow(cell, g1, amount);
    pushRow(cell, g2, amount);
    if (bucket.extra === 1) {
      const g3 = `G${(bucket.g1 + bucket.delta + 1) % 4}`;
      if (g3 !== g1 && g3 !== g2) pushRow(cell, g3, amount);
    }
  }
  for (let i = 0; i < spec.freeAmounts.length; i += 1) {
    recipientDetails.push({
      name: `자유 ${i}`, allocationRowKey: `ROW-${String(rowIndex).padStart(2, "0")}`,
      ownership: "GROUP_TOTAL", investmentAmount: AMOUNT_POOL[spec.freeAmounts[i] % AMOUNT_POOL.length],
    });
    rowIndex += 1;
  }
  return { extracted: { fundingAmount: 1, recipientDetails, amountCandidates: [] } };
}
const bucketInputArb = (fc) => bucketSpecArb(fc).map((spec) => ({ family: "bucket-overlap", spec, ...buildBucketInput(spec) }));

const legacySpecArb = (fc) => fc.record({
  a: fc.integer({ min: 0, max: 7 }),
  offset: fc.integer({ min: 1, max: 7 }),
  c: fc.integer({ min: 0, max: 7 }),
  hasThird: fc.boolean(),
  freeAmounts: fc.array(fc.integer({ min: 0, max: 7 }), { maxLength: 2 }),
});
function buildLegacyInput(spec) {
  const recipientDetails = [];
  let rowIndex = 0;
  const pushRow = (row) => {
    recipientDetails.push({
      name: `대상 ${rowIndex}`, allocationRowKey: `ROW-${String(rowIndex).padStart(2, "0")}`,
      ownership: "GROUP_TOTAL", investmentAmount: row.amount,
      ...(row.ownershipRef ? { ownershipRef: row.ownershipRef, sourceCellId: "CL" } : {}),
    });
    rowIndex += 1;
  };
  const a = spec.a % 8;
  const b = (spec.a + spec.offset) % 8;
  pushRow({ ownershipRef: "G0", amount: AMOUNT_POOL[a] });
  pushRow({ ownershipRef: "G0", amount: AMOUNT_POOL[b] });
  if (spec.hasThird) pushRow({ ownershipRef: "G0", amount: AMOUNT_POOL[spec.c % 8] });
  for (let i = 0; i < spec.freeAmounts.length; i += 1) {
    pushRow({ amount: AMOUNT_POOL[spec.freeAmounts[i] % AMOUNT_POOL.length] });
  }
  return { extracted: { fundingAmount: 1, recipientDetails, amountCandidates: [] } };
}
const legacyInputArb = (fc) => legacySpecArb(fc).map((spec) => ({ family: "legacy-claim-conflict", spec, ...buildLegacyInput(spec) }));

const freeMixSpecArb = (fc) => fc.record({
  constrained: fc.array(fc.record({
    g1: fc.integer({ min: 0, max: 3 }),
    delta: fc.integer({ min: 1, max: 3 }),
    amount: fc.integer({ min: 0, max: 7 }),
  }), { maxLength: 2 }),
  freeRoles: fc.array(fc.constantFrom("free", "weak"), { minLength: 1, maxLength: 3 }),
  freeAmounts: fc.array(fc.integer({ min: 0, max: 7 }), { minLength: 3, maxLength: 3 }),
});
function buildFreeMixInput(spec) {
  const recipientDetails = [];
  const amountCandidates = [];
  let rowIndex = 0;
  for (let b = 0; b < spec.constrained.length; b += 1) {
    const c = spec.constrained[b];
    const cell = `M${b}`;
    const amount = AMOUNT_POOL[c.amount % AMOUNT_POOL.length];
    const g1 = `G${c.g1 % 4}`;
    const g2 = `G${(c.g1 + c.delta) % 4}`;
    for (const g of [g1, g2]) {
      recipientDetails.push({
        name: `대상 ${rowIndex}`, allocationRowKey: `ROW-${String(rowIndex).padStart(2, "0")}`,
        ownership: "GROUP_TOTAL", ownershipRef: g, sourceCellId: cell, investmentAmount: amount,
      });
      rowIndex += 1;
    }
  }
  for (let i = 0; i < spec.freeRoles.length; i += 1) {
    const role = spec.freeRoles[i];
    const row = {
      name: `자유 ${i}`, allocationRowKey: `ROW-${String(rowIndex).padStart(2, "0")}`,
      ownership: "GROUP_TOTAL", investmentAmount: AMOUNT_POOL[spec.freeAmounts[i] % AMOUNT_POOL.length],
    };
    if (role === "weak") row.groupName = "공동 이름";
    recipientDetails.push(row);
    rowIndex += 1;
  }
  return { extracted: { fundingAmount: 1, recipientDetails, amountCandidates } };
}
const freeMixInputArb = (fc) => freeMixSpecArb(fc).map((spec) => ({ family: "free-mix", spec, ...buildFreeMixInput(spec) }));

const freeOnlySpecArb = (fc) => fc.record({
  roles: fc.array(fc.constantFrom("free", "weak"), { minLength: 1, maxLength: 5 }),
  amounts: fc.array(fc.integer({ min: 0, max: 7 }), { minLength: 5, maxLength: 5 }),
});
function buildFreeOnlyInput(spec) {
  const recipientDetails = [];
  for (let i = 0; i < spec.roles.length; i += 1) {
    const row = {
      name: `자유 ${i}`, allocationRowKey: `ROW-${String(i).padStart(2, "0")}`,
      ownership: "GROUP_TOTAL", investmentAmount: AMOUNT_POOL[spec.amounts[i] % AMOUNT_POOL.length],
    };
    if (spec.roles[i] === "weak") row.groupName = "공동 이름";
    recipientDetails.push(row);
  }
  return { extracted: { fundingAmount: 1, recipientDetails, amountCandidates: [] } };
}
const freeOnlyInputArb = (fc) => freeOnlySpecArb(fc).map((spec) => ({ family: "free-only", spec, ...buildFreeOnlyInput(spec) }));

function anyInputArb(fc) {
  return fc.oneof(
    { weight: 4, arbitrary: randomInputArb(fc) },
    { weight: 3, arbitrary: bucketInputArb(fc) },
    { weight: 2, arbitrary: legacyInputArb(fc) },
    { weight: 2, arbitrary: freeMixInputArb(fc) },
    { weight: 1, arbitrary: freeOnlyInputArb(fc) },
  );
}

/* ───────────────────────── 공통 평가 ───────────────────────── */

function evaluate(extracted, options, funding) {
  const input = { ...extracted, fundingAmount: funding ?? extracted.fundingAmount };
  const model = deriveOwnershipModel(input);
  const oracle = oracleBruteForce(model);
  const assessment = shared.assessFinancialConsistency(input, options);
  const warning = pickFinancialWarning(assessment);
  const snap = snapshotWarning(warning);
  return { model, oracle, snap, warning, assessment };
}

function shuffleWithSeed(items, seed) {
  const arr = [...items];
  let s = (seed >>> 0) || 1;
  const next = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  for (let i = arr.length - 1; i > 0; i -= 1) {
    const j = Math.floor(next() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}
function permuteInput(extracted, seed) {
  return {
    ...extracted,
    recipientDetails: shuffleWithSeed(extracted.recipientDetails, seed),
    amountCandidates: shuffleWithSeed(extracted.amountCandidates ?? [], seed ^ 0x9e3779b9),
  };
}

/* ───────────────────────── 속성 정의 ───────────────────────── */

function propertyP1({ extracted }) {
  const { oracle, snap } = evaluate(extracted, undefined, 1);
  if (!snap) return false;
  if (oracle.feasible) {
    return snap.feasibleMinStatus === "EXACT"
      && snap.possibleTotalMin === oracle.min
      && snap.feasibleMaximumStatus === "EXACT"
      && snap.feasibleMaximum === oracle.max
      && snap.minProof?.interpretationCountsState === "COMPLETE"
      && snap.maxProof?.maximumSearchComplete === true;
  }
  return snap.feasibilityState === "PROVEN_INFEASIBLE"
    && snap.feasibleMinStatus === "CONSERVATIVE_ONLY"
    && snap.feasibleMaximum === null
    && snap.feasibleMaximumStatus === "UNCONFIRMED";
}

function propertyP2({ extracted }) {
  const { oracle, snap } = evaluate(extracted, undefined, 1);
  if (!snap) return false;
  const provenInfeasible = snap.feasibilityState === "PROVEN_INFEASIBLE";
  const oracleInfeasible = oracle.acceptedInterpretations === 0;
  if (provenInfeasible !== oracleInfeasible) return false;
  if (provenInfeasible) {
    return snap.minProof?.interpretationCountsState === "COMPLETE"
      && snap.minProof?.infeasibleInterpretations > 0
      && snap.minProof?.acceptedInterpretations === 0
      && snap.optimizationState === "NOT_RUN";
  }
  return true;
}

function propertyP3({ extracted, family }) {
  const { oracle, model, snap } = evaluate(extracted, undefined, 1);
  if (!snap || !oracle.feasible) return true;
  const freeRows = model.unresolvedRows.filter((row) => row.keys === null);
  const sumFreeAll = freeRows.reduce((sum, row) => sum + row.amount, 0);
  const distinctFree = [...new Set(freeRows.map((row) => row.amount))].reduce((sum, v) => sum + v, 0);
  if (snap.feasibleMaximumStatus === "EXACT") {
    if (!(snap.feasibleMaximum >= sumFreeAll)) return false; // 자유 행 금액 전부가 최대에 포함되어야 한다
  }
  const constrainedExists = model.unresolvedRows.some((row) => row.keys !== null)
    || model.fixedUnits.length > 0 || model.conflictUnits.length > 0;
  if (!constrainedExists) {
    // 전부 자유 행: 최소 = 서로 다른 자유 금액 1회씩, 최대 = 자유 행 금액 전부
    return snap.possibleTotalMin === distinctFree && snap.feasibleMaximum === sumFreeAll;
  }
  return true;
}

function businessSnapshotFromSnap(s) {
  const stripProof = (proof) => {
    if (!proof) return proof;
    const { assignmentByRow, ...rest } = proof;
    return rest;
  };
  return {
    code: s.code, possibleTotalMin: s.possibleTotalMin, feasibleMinStatus: s.feasibleMinStatus,
    feasibleMaximum: s.feasibleMaximum, feasibleMaximumStatus: s.feasibleMaximumStatus,
    conservativeLowerBound: s.conservativeLowerBound, possibleTotalMax: s.possibleTotalMax,
    relaxedUpperBound: s.relaxedUpperBound, fundingComparison: s.fundingComparison,
    fundingComparisonBasis: s.fundingComparisonBasis, feasibilityState: s.feasibilityState,
    optimizationState: s.optimizationState, ownershipEvidenceStatus: s.ownershipEvidenceStatus,
    minProof: stripProof(s.minProof), maxProof: stripProof(s.maxProof),
  };
}

function propertyP4({ extracted, permSeed }) {
  const permuted = permuteInput(extracted, permSeed);
  const a = snapshotWarning(pickFinancialWarning(shared.assessFinancialConsistency({ ...extracted, fundingAmount: 1 })));
  const b = snapshotWarning(pickFinancialWarning(shared.assessFinancialConsistency({ ...permuted, fundingAmount: 1 })));
  if (!a || !b) return a === b;
  return deepEqual(businessSnapshotFromSnap(a), businessSnapshotFromSnap(b));
}
/* P4b: 증거 배정까지 포함한 완전 불변성(자유 행 가상 단위 키 #index 포함) */
function propertyP4b({ extracted, permSeed }) {
  const permuted = permuteInput(extracted, permSeed);
  const a = snapshotWarning(pickFinancialWarning(shared.assessFinancialConsistency({ ...extracted, fundingAmount: 1 })));
  const b = snapshotWarning(pickFinancialWarning(shared.assessFinancialConsistency({ ...permuted, fundingAmount: 1 })));
  if (!a || !b) return a === b;
  return deepEqual(permutationSnapshotFromSnap(a), permutationSnapshotFromSnap(b))
    && deepEqual(a.minProof?.selectedUnitAmounts, b.minProof?.selectedUnitAmounts)
    && deepEqual(a.minProof?.assignmentByRow, b.minProof?.assignmentByRow)
    && deepEqual(a.maxProof?.selectedUnitAmounts, b.maxProof?.selectedUnitAmounts)
    && deepEqual(a.maxProof?.assignmentByRow, b.maxProof?.assignmentByRow);
}
function permutationSnapshotFromSnap(s) {
  return {
    code: s.code, possibleTotalMin: s.possibleTotalMin, feasibleMinStatus: s.feasibleMinStatus,
    feasibleMaximum: s.feasibleMaximum, feasibleMaximumStatus: s.feasibleMaximumStatus,
    conservativeLowerBound: s.conservativeLowerBound, possibleTotalMax: s.possibleTotalMax,
    relaxedUpperBound: s.relaxedUpperBound, fundingComparison: s.fundingComparison,
    fundingComparisonBasis: s.fundingComparisonBasis, feasibilityState: s.feasibilityState,
    optimizationState: s.optimizationState, minProof: s.minProof, maxProof: s.maxProof,
    ownershipEvidenceStatus: s.ownershipEvidenceStatus,
  };
}

/* 역방향 교정(R15-G) 전용: R15-G 에 존재하는 필드만으로 오라클 최소·최대 대조 (EXT-R15-01 탐지) */
function propertyReverseOracle({ extracted }) {
  const { oracle, snap } = evaluate(extracted, undefined, 1);
  if (!snap) return false;
  if (oracle.feasible) {
    return snap.feasibleMinStatus === "EXACT" && snap.possibleTotalMin === oracle.min
      && snap.feasibleMaximumStatus === "EXACT" && snap.feasibleMaximum === oracle.max;
  }
  return snap.feasibleMinStatus === "CONSERVATIVE_ONLY"
    && snap.minProof?.acceptedInterpretations === 0
    && snap.feasibleMaximum === null;
}

/* 역방향 교정(R15-G) 전용: 예산 중단·미입증 상태에서 확정 판정 금지 (EXT-R15-02 탐지) */
function propertyReverseVerdictRequiresFeasible({ extracted, budget, funding }) {
  const { assessment } = evaluate(extracted, { ownershipCoverSearchBudget: budget }, funding);
  const warnings = Array.isArray(assessment?.warnings) ? assessment.warnings : [];
  for (const w of warnings) {
    if (w.fundingComparison === "DEFINITE_EXCESS" || w.fundingComparison === "WITHIN") {
      const accepted = w.feasibleMinProof?.acceptedInterpretations ?? 0;
      const state = w.feasibilityState ?? (accepted > 0 ? "PROVEN_FEASIBLE" : "NOT_ESTABLISHED");
      if (state !== "PROVEN_FEASIBLE") return false;
    }
  }
  return true;
}

/* P4c: 자유 행 가상 최대 단위키의 #index 접미어만 정규화한 불변성(다른 순열 의존 결함 탐지) */
function canonicalizeProofAssignments(proof) {
  if (!proof) return proof;
  return {
    ...proof,
    assignmentByRow: (proof.assignmentByRow ?? []).map((r) => ({
      ...r,
      unitKey: typeof r.unitKey === "string" ? r.unitKey.replace(/^unconstrained-max:(\d+)#\d+$/, "unconstrained-max:$1") : r.unitKey,
    })),
  };
}
function propertyP4c({ extracted, permSeed }) {
  const permuted = permuteInput(extracted, permSeed);
  const a = snapshotWarning(pickFinancialWarning(shared.assessFinancialConsistency({ ...extracted, fundingAmount: 1 })));
  const b = snapshotWarning(pickFinancialWarning(shared.assessFinancialConsistency({ ...permuted, fundingAmount: 1 })));
  if (!a || !b) return a === b;
  const na = { ...businessSnapshotFromSnap(a), minProof: canonicalizeProofAssignments(a.minProof), maxProof: canonicalizeProofAssignments(a.maxProof) };
  const nb = { ...businessSnapshotFromSnap(b), minProof: canonicalizeProofAssignments(b.minProof), maxProof: canonicalizeProofAssignments(b.maxProof) };
  return deepEqual(na, nb);
}

/* P8: 금액 범위·비율 라벨 의미 분리(EXT-R15-03 · EXT-R16-03) */
function propertyP8({ extracted, budget, funding }) {
  const { warning } = evaluate(extracted, { ownershipCoverSearchBudget: budget }, funding);
  if (!warning) return true;
  const w = warning;
  const limit = w.fundingAmount;
  if (!(typeof limit === "number" && Number.isFinite(limit) && limit > 0)) return true;
  const round = (v) => Math.round(v * 10) / 10;
  const detail = String(w.detail ?? "");
  if (w.feasibleMinStatus === "EXACT") {
    if (w.feasibleMinRatioKind !== "EXACT_FEASIBLE_MIN") return false;
    if (w.feasibleMinRatioPercent !== round((w.possibleTotalMin / limit) * 100)) return false;
  } else {
    if (w.feasibleMinRatioKind !== "UNCONFIRMED_CONSERVATIVE_ONLY") return false;
    if (w.feasibleMinRatioPercent !== null) return false;
  }
  if (w.feasibleMaximumStatus === "EXACT") {
    if (w.possibleMaxRatioPercentKind !== "EXACT_FEASIBLE_MAXIMUM") return false;
    const expected = round((w.feasibleMaximum / limit) * 100);
    if (w.feasibleMaximumRatioPercent !== expected) return false;
    if (w.possibleMaxRatioPercent !== expected) return false;
    if (w.relaxedUpperBoundRatioPercent !== round((w.relaxedUpperBound / limit) * 100)) return false;
  } else if (w.feasibleMaximumStatus === "RELAXED_UPPER_BOUND") {
    if (w.possibleMaxRatioPercentKind !== "RELAXED_UPPER_BOUND_ESTIMATE") return false;
    if (w.feasibleMaximumRatioPercent !== null) return false;
    const expected = round((w.relaxedUpperBound / limit) * 100);
    if (w.relaxedUpperBoundRatioPercent !== expected) return false;
    if (w.possibleMaxRatioPercent !== expected) return false;
    if (!detail.includes("실현 가능한 최대 비율 미확정")) return false;
    if (!detail.includes("행 합산 상한(완화) 비율")) return false;
  } else if (w.feasibleMaximumStatus === "UNCONFIRMED") {
    if (w.possibleMaxRatioPercentKind !== null) return false;
    if (w.possibleMaxRatioPercent !== null || w.feasibleMaximumRatioPercent !== null || w.relaxedUpperBoundRatioPercent !== null) return false;
    if (!detail.includes("실현 가능한 최대 비율 미확정")) return false;
    if (detail.includes("행 합산 상한(완화) 비율")) return false;
  } else {
    return false;
  }
  const hasPossibleMaxRatioLabel = /가능한 최대 비율 [0-9]/.test(detail);
  if (hasPossibleMaxRatioLabel !== (w.feasibleMaximumStatus === "EXACT")) return false;
  return true;
}

function propertyP5({ extracted, budget, funding }) {
  const { snap, assessment } = evaluate(extracted, { ownershipCoverSearchBudget: budget }, funding);
  const warnings = Array.isArray(assessment?.warnings) ? assessment.warnings : [];
  for (const w of warnings) {
    if (w.fundingComparison === "DEFINITE_EXCESS" || w.fundingComparison === "WITHIN") {
      const state = w.feasibilityState ?? w.feasibleMinProof?.feasibilityState ?? null;
      if (state !== "PROVEN_FEASIBLE") return false;
    }
  }
  return true;
}

/* 예산·펀딩 혼합 스트레스(EXACT 승격 안전성 포함) */
function propertyBudgetSafety({ extracted, budget, funding }) {
  const { oracle, snap, assessment } = evaluate(extracted, { ownershipCoverSearchBudget: budget }, funding);
  if (!snap) {
    const warnings = Array.isArray(assessment?.warnings) ? assessment.warnings : [];
    return !warnings.some((w) => w.fundingComparison === "DEFINITE_EXCESS" || w.fundingComparison === "WITHIN");
  }
  if (snap.feasibleMinStatus === "EXACT") {
    if (snap.minProof?.interpretationCountsState !== "COMPLETE") return false;
    if (!oracle.feasible || snap.possibleTotalMin !== oracle.min) return false;
  }
  if (snap.feasibleMaximumStatus === "EXACT") {
    if (snap.feasibleMinStatus !== "EXACT") return false;
    if (!oracle.feasible || snap.feasibleMaximum !== oracle.max) return false;
    if (snap.maxProof?.maximumSearchComplete !== true) return false;
  }
  if (snap.feasibilityState === "PROVEN_INFEASIBLE") {
    if (snap.minProof?.interpretationCountsState !== "COMPLETE") return false;
    if (oracle.feasible) return false;
  }
  if (oracle.feasible && snap.feasibilityState === "PROVEN_INFEASIBLE") return false;
  if ((snap.fundingComparison === "DEFINITE_EXCESS" || snap.fundingComparison === "WITHIN")
    && snap.feasibilityState !== "PROVEN_FEASIBLE") return false;
  return true;
}

/* ───────────────────────── 실행 ───────────────────────── */

const SEED = args.seed;
const results = [];
function unpackCounterexample(ce) {
  if (Array.isArray(ce)) return ce[0] ?? null;
  return ce ?? null;
}

async function run(propertyName, arbitrary, predicate, { numRuns, seed }) {
  let captured = null;
  const capturePlugin = () => ({ onAllRunsComplete: (details) => { captured = details; } });
  const prop = fc.property(arbitrary, (value) => predicate(value));
  const started = Date.now();
  await fc.assert(prop, { numRuns, seed, noDefaultPlugins: true, plugins: [capturePlugin] });
  const elapsed = Date.now() - started;
  const res = captured ?? { failed: false, numRuns: 0, numShrinks: 0, counterexample: null, counterexamplePath: null };
  const item = {
    property: propertyName,
    target: args.target,
    seed: res.seed ?? seed,
    numRunsRequested: numRuns,
    numRunsExecuted: res.numRuns,
    numShrinks: res.numShrinks ?? 0,
    failed: res.failed,
    counterexample: res.failed ? unpackCounterexample(res.counterexample) : null,
    counterexamplePath: res.failed ? res.counterexamplePath ?? null : null,
    shrunk: res.failed ? unpackCounterexample(res.counterexample) : null,
    elapsedMs: elapsed,
  };
  if (res.failed && item.counterexample) {
    const ce = item.counterexample;
    try {
      const { extracted } = ce;
      const ceOptions = ce.budget !== undefined ? { ownershipCoverSearchBudget: ce.budget } : undefined;
      const ev = evaluate(extracted, ceOptions, ce.funding ?? 1);
      item.counterexampleDetail = {
        family: ce.family,
        spec: ce.spec,
        permSeed: ce.permSeed ?? null,
        budget: ce.budget ?? null,
        funding: ce.funding ?? null,
        extracted,
        oracle: ev.oracle,
        model: ev.model,
        shared: ev.snap,
        warnings: ev.assessment?.warnings?.map((w) => ({
          code: w.code, classification: w.classification, fundingComparison: w.fundingComparison,
          feasibilityState: w.feasibilityState ?? null, feasibleMinStatus: w.feasibleMinStatus ?? null,
          possibleTotalMin: w.possibleTotalMin ?? null, feasibleMaximum: w.feasibleMaximum ?? null,
          feasibleMaximumStatus: w.feasibleMaximumStatus ?? null,
        })) ?? [],
      };
    } catch (error) {
      item.counterexampleDetail = { error: String(error) };
    }
  }
  results.push(item);
  return item;
}

const smallRuns = args.quick ? Math.max(150, Math.floor(args.runs / 4)) : args.runs;

const inputAndPerm = fc.tuple(anyInputArb(fc), fc.integer({ min: 0, max: 2147483646 })).map(([input, permSeed]) => ({ ...input, permSeed }));
const budgetStressArb = fc.tuple(
  anyInputArb(fc),
  fc.constantFrom(1, 2, 3, 5, 8, 13, 21, 34, 55, 100, 250, 400, 1000, 400000),
  fc.constantFrom(1, 5 * EOK, 50 * EOK, 100 * EOK, 180 * EOK, 270 * EOK, 500 * EOK, 1e12),
).map(([input, budget, funding]) => ({ ...input, budget, funding }));

const plan = IS_R16
  ? [
    ["P1_EXACT_min_max_equals_bruteforce_oracle", anyInputArb(fc), propertyP1, smallRuns],
    ["P2_PROVEN_INFEASIBLE_iff_zero_accepted_interpretations", anyInputArb(fc), propertyP2, smallRuns],
    ["P3_free_unconstrained_rows_included_no_undercount", anyInputArb(fc), propertyP3, smallRuns],
    ["P4_row_and_candidate_permutation_invariance_business", inputAndPerm, propertyP4, smallRuns],
    ["P4b_permutation_invariance_full_proof_assignment", inputAndPerm, propertyP4b, smallRuns],
    ["P4c_permutation_invariance_after_synthetic_maxkey_normalization", inputAndPerm, propertyP4c, smallRuns],
    ["P5_DEFINITE_EXCESS_WITHIN_only_when_PROVEN_FEASIBLE", budgetStressArb, propertyP5, smallRuns],
    ["P6_budget_abort_never_promotes_EXACT_safety", budgetStressArb, propertyBudgetSafety, smallRuns],
    ["P8_amount_range_ratio_label_semantics", budgetStressArb, propertyP8, smallRuns],
  ]
  : [
    ["R-P1_max_min_equals_bruteforce_oracle(R15-G)", anyInputArb(fc), propertyReverseOracle, smallRuns],
    ["R-P5_DEFINITE_EXCESS_WITHIN_require_PROVEN_FEASIBLE(R15-G)", budgetStressArb, propertyReverseVerdictRequiresFeasible, smallRuns],
  ];

for (let i = 0; i < plan.length; i += 1) {
  const [name, arb, pred, runs] = plan[i];
  const r = await run(name, arb, pred, { numRuns: runs, seed: SEED + i * 7919 });
  process.stderr.write(`[${args.target}] ${name}: runs=${r.numRunsExecuted} failed=${r.failed} (${r.elapsedMs}ms)\n`);
  // 역방향(R15-G)은 두 속성 모두 실패 확인이 목표 — 첫 실패 뒤에도 계속 실행
}

const summary = {
  generatedAt: new Date().toISOString(),
  tool: "fast-check",
  fastCheckVersion: "5.0.1",
  target: args.target,
  sharedBundle: bundleName,
  sharedSourceSha256: IS_R16
    ? "035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f"
    : "df9e909a79fcb247652a2d4800da25c912d0989103553e5ea0d72df3e1007e1c",
  seed: SEED,
  runsPerProperty: smallRuns,
  properties: results,
  totalExecuted: results.reduce((sum, r) => sum + r.numRunsExecuted, 0),
  failedProperties: results.filter((r) => r.failed).map((r) => r.property),
};
if (args.out) {
  mkdirSync(dirname(resolve(args.out)), { recursive: true });
  writeFileSync(args.out, JSON.stringify(summary, null, 1));
}
console.log(JSON.stringify({
  target: args.target, seed: SEED,
  totalExecuted: summary.totalExecuted,
  properties: results.map((r) => ({ property: r.property, runs: r.numRunsExecuted, failed: r.failed, elapsedMs: r.elapsedMs })),
  failedProperties: summary.failedProperties,
}, null, 1));
