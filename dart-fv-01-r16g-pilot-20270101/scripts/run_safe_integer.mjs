/**
 * DART-FV-01 — 안전 정수(2^53-1) 경계 속성 검증 (BigInt 완전열거 오라클 + fast-check)
 * 사용: node run_safe_integer.mjs --out results/safe_integer_r16g.json [--runs 3000]
 */
import { writeFileSync, mkdirSync, existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const LAB = process.env.FV01_LAB ?? "/workspace/.tmp/dart_fv01_lab";
const BUNDLE_DIR = process.env.FV01_BUNDLE_DIR ?? `${LAB}/tree_r16g/artifacts/api-server/test`;
const VENDOR_FC = `${SCRIPT_DIR}/vendor/node_modules/fast-check/lib/fast-check.js`;
const FC_MODULE = process.env.FV01_FASTCHECK ?? (existsSync(VENDOR_FC) ? VENDOR_FC : `${LAB}/fc/node_modules/fast-check/lib/fast-check.js`);
const fcMod = await import(pathToFileURL(FC_MODULE).href);
const fc = fcMod.default ?? fcMod;
const { deriveOwnershipModel, pickFinancialWarning, snapshotWarning } = await import("./lib_fv01.mjs");

process.env.DATABASE_URL ||= "postgres://fv01:fv01@127.0.0.1:5499/fv01";
process.env.NODE_ENV ||= "test";
const shared = await import(pathToFileURL(`${BUNDLE_DIR}/shared_r16g.mjs`).href);

let outPath = null; let numRuns = 3000; let seed = 20270102;
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i += 1) {
  if (argv[i] === "--out") outPath = argv[++i];
  else if (argv[i] === "--runs") numRuns = Number(argv[++i]);
  else if (argv[i] === "--seed") seed = Number(argv[++i]);
}

const MAX_SAFE = Number.MAX_SAFE_INTEGER; // 9007199254740991
const BIG_POOL = [MAX_SAFE, MAX_SAFE - 1, 4_500_000_000_000_000, 5_000_000_000_000_000, 4_000_000_000_000_000, 3_000_000_000_000_000, 2_000_000_000_000_000, 1_000_000_000];

function buildBoundaryInput(spec) {
  const { mode, a, b, c, d, e, f, freeCount, extra } = spec;
  const amounts = [a, b, c, d, e, f].map((v) => BIG_POOL[v % BIG_POOL.length]);
  const recipientDetails = [];
  let idx = 0;
  const add = (over) => {
    recipientDetails.push({ name: `대상 ${idx}`, allocationRowKey: `ROW-${idx}`, ownership: "GROUP_TOTAL", ...over });
    idx += 1;
  };
  if (mode === 0) {
    // 충돌 단위(같은 그룹 다른 금액) + 확정 단위 + 자유 행
    add({ ownershipRef: "G0", sourceCellId: "CL", investmentAmount: amounts[0] });
    add({ ownershipRef: "G0", sourceCellId: "CL", investmentAmount: amounts[1] });
    if (extra % 2 === 0) add({ ownershipRef: "A1", sourceCellId: "CA", investmentAmount: amounts[2] });
  } else if (mode === 1) {
    // 자유 행 합계 오버플로 후보
    for (let i = 0; i < 2 + (extra % 2); i += 1) add({ investmentAmount: amounts[i] });
  } else if (mode === 2) {
    // 셀 충돌(서로 다른 그룹 같은 셀) + 자유 행
    add({ ownershipRef: "G1", sourceCellId: "CS", investmentAmount: amounts[0] });
    add({ ownershipRef: "G2", sourceCellId: "CS", investmentAmount: amounts[1] });
    if (extra % 2 === 0) add({ ownershipRef: "G3", sourceCellId: "CS", investmentAmount: amounts[2] });
  } else {
    // 경계 근처 확정 단위 + 자유 행
    add({ ownershipRef: "G0", sourceCellId: "CL", investmentAmount: amounts[0] });
    add({ ownershipRef: "A1", sourceCellId: "CA", investmentAmount: amounts[1] });
  }
  for (let i = 0; i < freeCount; i += 1) add({ investmentAmount: amounts[3 + i] ?? amounts[0] });
  return { fundingAmount: 1, recipientDetails, amountCandidates: [] };
}

/** BigInt 완전열거 오라클 — 같은 업무 계약을 임의정밀도 정수로 계산. */
function oracleBigInt(model) {
  const { fixedUnits, conflictUnits, unresolvedRows } = model;
  const constrained = unresolvedRows.filter((r) => r.keys !== null);
  const freeAmounts = unresolvedRows.filter((r) => r.keys === null).map((r) => BigInt(r.amount));
  const distinctFree = [...new Set(freeAmounts.map((v) => v.toString()))].map(BigInt).sort((x, y) => (x < y ? -1 : x > y ? 1 : 0));
  let feasible = false; let bestMin = null; let bestMax = null;
  const evaluate = (selectedList) => {
    const selectedMap = new Map(); let selectedSum = 0n;
    for (const u of selectedList) { selectedMap.set(u.unitKey, BigInt(u.amount)); selectedSum += BigInt(u.amount); }
    const newKeys = new Map(); let ok = false; let imin = null; let imax = null;
    const finish = () => {
      let newSum = 0n; const newAmts = new Set();
      for (const v of newKeys.values()) { newSum += v; newAmts.add(v.toString()); }
      const selAmts = new Set([...selectedMap.values()].map((v) => v.toString()));
      let freeMin = 0n;
      for (const a of distinctFree) { const s = a.toString(); if (!selAmts.has(s) && !newAmts.has(s)) freeMin += a; }
      const freeAll = freeAmounts.reduce((acc, v) => acc + v, 0n);
      const tmin = selectedSum + newSum + freeMin;
      const tmax = selectedSum + newSum + freeAll;
      if (imin === null || tmin < imin) imin = tmin;
      if (imax === null || tmax > imax) imax = tmax;
      ok = true;
    };
    const assign = (i) => {
      if (i === constrained.length) { finish(); return; }
      const row = constrained[i]; const amount = BigInt(row.amount);
      for (const k of row.keys) {
        if (selectedMap.has(k)) {
          if (selectedMap.get(k) !== amount) continue;
          assign(i + 1);
        } else {
          const ex = newKeys.get(k);
          if (ex !== undefined && ex !== amount) continue;
          const created = ex === undefined;
          if (created) newKeys.set(k, amount);
          assign(i + 1);
          if (created) newKeys.delete(k);
        }
      }
    };
    assign(0);
    if (ok) { feasible = true; if (bestMin === null || imin < bestMin) bestMin = imin; if (bestMax === null || imax > bestMax) bestMax = imax; }
  };
  const chosen = [];
  const enumI = (i) => {
    if (i === conflictUnits.length) { evaluate([...fixedUnits, ...chosen]); return; }
    for (const c of conflictUnits[i].choices) { chosen.push({ unitKey: conflictUnits[i].unitKey, amount: c }); enumI(i + 1); chosen.pop(); }
  };
  enumI(0);
  return { feasible, min: bestMin, max: bestMax };
}

const SAFE_BIG = BigInt(MAX_SAFE);

function propertySafe(spec) {
  const extracted = buildBoundaryInput(spec);
  const model = deriveOwnershipModel(extracted);
  const big = oracleBigInt(model);
  const assessment = shared.assessFinancialConsistency({ ...extracted, fundingAmount: 1 });
  const warning = pickFinancialWarning(assessment);
  const snap = snapshotWarning(warning);
  if (!snap) return true; // 경고 미발행 = 비교 대상 없음(금액 초과 아님) — 이 도메인은 funding=1 이라 실제로는 대부분 발행
  if (!big.feasible) {
    if (snap.feasibilityState !== "PROVEN_INFEASIBLE") return false;
    if (snap.feasibleMinStatus !== "CONSERVATIVE_ONLY") return false;
    return true;
  }
  const isUnsafeWarning = warning.code === "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT";
  // EXACT 로 표기한 값은 BigInt 오라클과 원 단위까지 일치해야 한다
  if (snap.feasibleMinStatus === "EXACT") {
    if (isUnsafeWarning) {
      // 안전 정수 보류 경고에서는 상위 숫자 필드를 의도적으로 비우고 proof 로만 최소를 보존한다
      const selected = warning.feasibleMinProof?.selectedUnitAmounts ?? [];
      const selectedSum = selected.reduce((acc, u) => acc + BigInt(u.amount), 0n);
      if (selectedSum !== big.min) return false;
      if (big.min > SAFE_BIG) return false;
    } else if (snap.possibleTotalMin === null || BigInt(snap.possibleTotalMin) !== big.min) {
      return false;
    }
  }
  if (snap.feasibleMaximumStatus === "EXACT") {
    if (isUnsafeWarning) return false;
    if (snap.feasibleMaximum === null || BigInt(snap.feasibleMaximum) !== big.max) return false;
    if (snap.maxProof?.maximumSearchComplete !== true) return false;
  }
  // 안전 정수 범위를 벗어나는 최소 합계를 EXACT/CONSERVATIVE 숫자로 확정하지 않는다
  if (big.min > SAFE_BIG) {
    if (snap.feasibleMinStatus === "EXACT") return false;
    if (snap.feasibleMaximumStatus === "EXACT") return false;
    if (snap.fundingComparison !== "UNKNOWN") return false;
  }
  if (big.max > SAFE_BIG) {
    if (snap.feasibleMaximumStatus === "EXACT") return false;
  }
  // 숫자로 제시된 보수 하한은 실제 최소를 넘지 않는다
  if (snap.possibleTotalMin !== null && snap.possibleTotalMin !== undefined && BigInt(snap.possibleTotalMin) > big.min) return false;
  // 확정 판정은 실행 가능성 입증 시에만
  if ((snap.fundingComparison === "DEFINITE_EXCESS" || snap.fundingComparison === "WITHIN") && snap.feasibilityState !== "PROVEN_FEASIBLE") return false;
  if (snap.feasibilityState === "PROVEN_INFEASIBLE") return false;
  return true;
}

const specArb = fc.record({
  mode: fc.integer({ min: 0, max: 3 }),
  a: fc.integer({ min: 0, max: 7 }),
  b: fc.integer({ min: 0, max: 7 }),
  c: fc.integer({ min: 0, max: 7 }),
  d: fc.integer({ min: 0, max: 7 }),
  e: fc.integer({ min: 0, max: 7 }),
  f: fc.integer({ min: 0, max: 7 }),
  freeCount: fc.integer({ min: 0, max: 2 }),
  extra: fc.integer({ min: 0, max: 3 }),
});

let captured = null;
const prop = fc.property(specArb, (spec) => propertySafe(spec));
const started = Date.now();
await fc.assert(prop, { numRuns, seed, noDefaultPlugins: true, plugins: [() => ({ onAllRunsComplete: (d) => { captured = d; } })] });
const elapsedMs = Date.now() - started;
const res = captured;
let detail = null;
if (res?.failed && res.counterexample) {
  const ce = Array.isArray(res.counterexample) ? res.counterexample[0] : res.counterexample;
  const extracted = buildBoundaryInput(ce);
  const model = deriveOwnershipModel(extracted);
  const big = oracleBigInt(model);
  const assessment = shared.assessFinancialConsistency({ ...extracted, fundingAmount: 1 });
  const warning = pickFinancialWarning(assessment);
  detail = { spec: ce, extracted, model, oracleBigInt: { feasible: big.feasible, min: big.min?.toString() ?? null, max: big.max?.toString() ?? null }, shared: snapshotWarning(warning), warningCode: warning?.code };
}
const summary = {
  generatedAt: new Date().toISOString(),
  tool: "fast-check",
  property: "P7_safe_integer_boundary_contract",
  seed: res?.seed ?? seed,
  numRunsRequested: numRuns,
  numRunsExecuted: res?.numRuns ?? 0,
  numShrinks: res?.numShrinks ?? 0,
  failed: res?.failed ?? false,
  counterexamplePath: res?.counterexamplePath ?? null,
  elapsedMs,
  counterexampleDetail: detail,
};
if (outPath) { mkdirSync(dirname(resolve(outPath)), { recursive: true }); writeFileSync(outPath, JSON.stringify(summary, null, 1)); }
console.log(JSON.stringify({ ...summary, counterexampleDetail: detail ? { spec: detail.spec, oracleBigInt: detail.oracleBigInt, shared: detail.shared && { min: detail.shared.possibleTotalMin, max: detail.shared.feasibleMaximum, minS: detail.shared.feasibleMinStatus, maxS: detail.shared.feasibleMaximumStatus, fc: detail.shared.fundingComparison, code: detail.warningCode } } : null }, null, 1));
