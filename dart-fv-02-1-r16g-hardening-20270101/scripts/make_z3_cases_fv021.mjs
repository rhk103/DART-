/**
 * DART-FV-02 — Z3 대조용 케이스 생성기 (FV-01 355건과 동일한 결정적 입력 + FV-02 독립 오라클 lib_fv02_core)
 * 사용: node make_z3_cases_fv021.mjs --out results/z3_cases_fv021.json
 */
import { writeFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const LAB = process.env.FV021_LAB ?? "/workspace/.tmp/dart_fv02_lab";
const BUNDLE_DIR = process.env.FV02_BUNDLE_DIR ?? `${LAB}/tree_r16g/artifacts/api-server/test`;
const {
  deriveContractModel, oracleJoint, independentTotals, expectedWarnings, conservativeJointBounds,
  snapshotTotal, EOK, AMOUNT_POOL,
} = await import("./lib_fv02_core.mjs");
const ROLES = ["strong","strong","strong","free","free","cellonly","weak","candconflict"];
const GROUP_KEYS = ["G0","G1","G2","G3"]; const CELL_KEYS = ["C0","C1","C2"];
function buildInputFromSpec(spec) {
  const recipientDetails = []; const amountCandidates = [];
  const { nRows, roles, groups, cells, amounts, candGroups } = spec;
  for (let i = 0; i < nRows; i += 1) {
    const role = roles[i];
    const rowKey = `ROW-${String(i).padStart(2, "0")}`;
    const amount = AMOUNT_POOL[amounts[i] % AMOUNT_POOL.length];
    const group = GROUP_KEYS[groups[i] % GROUP_KEYS.length];
    const cell = CELL_KEYS[cells[i] % CELL_KEYS.length];
    const row = { name: `대상 ${i}`, allocationRowKey: rowKey, ownership: "GROUP_TOTAL", investmentAmount: amount };
    if (role === "strong") { row.ownershipRef = group; row.sourceCellId = cell; }
    else if (role === "cellonly") { row.sourceCellId = cell; }
    else if (role === "weak") { row.groupName = `공동 ${group}`; }
    else if (role === "candconflict") {
      row.ownershipRef = group; row.sourceCellId = cell;
      const other = GROUP_KEYS[(groups[i] + 1 + (candGroups[i] % (GROUP_KEYS.length - 1))) % GROUP_KEYS.length];
      amountCandidates.push({ ownership: "GROUP_TOTAL", allocationRowKey: rowKey, ownershipRef: other === group ? GROUP_KEYS[0] : other, sourceCellId: cell, name: row.name });
    }
    recipientDetails.push(row);
  }
  return { extracted: { fundingAmount: 1, recipientDetails, amountCandidates } };
}

process.env.DATABASE_URL ||= "postgres://fv02:fv02@127.0.0.1:5499/fv02";
process.env.NODE_ENV ||= "test";
const shared = await import(pathToFileURL(`${BUNDLE_DIR}/shared_r16g.mjs`).href);

let outPath = null;
for (let i = 2; i < process.argv.length; i += 1) if (process.argv[i] === "--out") outPath = process.argv[i + 1];

const row = (key, over = {}) => ({ name: `대상 ${key}`, allocationRowKey: key, ownership: "GROUP_TOTAL", investmentAmount: 90 * EOK, ...over });
const cases = [];

function addCase(id, family, extracted) {
  const input = { ...extracted, fundingAmount: 1 };
  const model = deriveContractModel(input);
  const joint = oracleJoint(model);
  const totals = independentTotals(model, joint);
  const exp = expectedWarnings(model, 1);
  const snap = snapshotTotal(shared.assessFinancialConsistency(input));
  cases.push({ id, family, extracted: input, model, oracle: joint, totals, expectedWarnings: exp.codes, shared: snap });
}

// ── 명시 회귀 반례 ──
addCase("FIN-X15-01", "regression", {
  fundingAmount: 1,
  recipientDetails: [
    row("ROW-1", { ownershipRef: "G1", sourceCellId: "C1" }),
    row("ROW-2", { ownershipRef: "G2", sourceCellId: "C1" }),
    row("ROW-F", { investmentAmount: 90 * EOK }),
  ],
});
addCase("FIN-X15-02", "regression", {
  fundingAmount: 1,
  recipientDetails: [
    row("ROW-1", { ownershipRef: "G1", sourceCellId: "C1", investmentAmount: 90 * EOK }),
    row("ROW-2", { ownershipRef: "G2", sourceCellId: "C1", investmentAmount: 90 * EOK }),
    row("ROW-F40", { investmentAmount: 40 * EOK }),
    row("ROW-F50", { investmentAmount: 50 * EOK }),
  ],
});
addCase("EXT-R13-02-pairwise", "regression", {
  fundingAmount: 1,
  recipientDetails: [
    row("P1", { ownershipRef: "G1", sourceCellId: "C1" }), row("P2", { ownershipRef: "G2", sourceCellId: "C1" }),
    row("P3", { ownershipRef: "G2", sourceCellId: "C2" }), row("P4", { ownershipRef: "G3", sourceCellId: "C2" }),
    row("P5", { ownershipRef: "G1", sourceCellId: "C3" }), row("P6", { ownershipRef: "G3", sourceCellId: "C3" }),
  ],
});
addCase("F14-09-three-bucket-infeasible", "regression", {
  fundingAmount: 1,
  recipientDetails: [
    row("B1", { ownershipRef: "G1", sourceCellId: "C70", investmentAmount: 70 * EOK }),
    row("B2", { ownershipRef: "G2", sourceCellId: "C70", investmentAmount: 70 * EOK }),
    row("B3", { ownershipRef: "G1", sourceCellId: "C90", investmentAmount: 90 * EOK }),
    row("B4", { ownershipRef: "G2", sourceCellId: "C90", investmentAmount: 90 * EOK }),
    row("B5", { ownershipRef: "G1", sourceCellId: "C110", investmentAmount: 110 * EOK }),
    row("B6", { ownershipRef: "G2", sourceCellId: "C110", investmentAmount: 110 * EOK }),
  ],
});
addCase("F15-12-legacy-conflict", "regression", {
  fundingAmount: 1,
  recipientDetails: [
    row("ROW-L1", { ownershipRef: "G-L", sourceCellId: "CL", investmentAmount: 70 * EOK }),
    row("ROW-L2", { ownershipRef: "G-L", sourceCellId: "CL", investmentAmount: 90 * EOK }),
    row("ROW-LU", { investmentAmount: 90 * EOK }),
  ],
});

// ── 결정적 랜덤 샘플 ──
let s = 20270101 >>> 0;
const rand = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
const pick = (arr) => arr[Math.floor(rand() * arr.length)];

function randomGraph() {
  const nRows = 1 + Math.floor(rand() * 6);
  const spec = {
    nRows, roles: Array.from({ length: 6 }, () => pick(ROLES)),
    groups: Array.from({ length: 6 }, () => Math.floor(rand() * 4)),
    cells: Array.from({ length: 6 }, () => Math.floor(rand() * 3)),
    amounts: Array.from({ length: 6 }, () => Math.floor(rand() * 8)),
    candGroups: Array.from({ length: 6 }, () => Math.floor(rand() * 3)),
  };
  return buildInputFromSpec(spec).extracted;
}
function bucketGraph() {
  const nBuckets = 1 + Math.floor(rand() * 3);
  const rowsOut = [];
  let idx = 0;
  for (let b = 0; b < nBuckets; b += 1) {
    const g1 = Math.floor(rand() * 4);
    const delta = 1 + Math.floor(rand() * 3);
    const amount = AMOUNT_POOL[Math.floor(rand() * AMOUNT_POOL.length)];
    for (const g of [g1, (g1 + delta) % 4]) {
      rowsOut.push({ name: `대상 ${idx}`, allocationRowKey: `ROW-${idx}`, ownership: "GROUP_TOTAL", ownershipRef: `G${g}`, sourceCellId: `B${b}`, investmentAmount: amount });
      idx += 1;
    }
  }
  const nFree = Math.floor(rand() * 3);
  for (let f = 0; f < nFree; f += 1) {
    rowsOut.push({ name: `자유 ${f}`, allocationRowKey: `ROW-${idx}`, ownership: "GROUP_TOTAL", investmentAmount: AMOUNT_POOL[Math.floor(rand() * AMOUNT_POOL.length)] });
    idx += 1;
  }
  return { fundingAmount: 1, recipientDetails: rowsOut, amountCandidates: [] };
}
function legacyGraph() {
  const a = Math.floor(rand() * 8);
  const b = (a + 1 + Math.floor(rand() * 7)) % 8;
  const rowsOut = [
    { name: "대상 0", allocationRowKey: "ROW-0", ownership: "GROUP_TOTAL", ownershipRef: "G0", sourceCellId: "CL", investmentAmount: AMOUNT_POOL[a] },
    { name: "대상 1", allocationRowKey: "ROW-1", ownership: "GROUP_TOTAL", ownershipRef: "G0", sourceCellId: "CL", investmentAmount: AMOUNT_POOL[b] },
  ];
  const nFree = Math.floor(rand() * 3);
  for (let f = 0; f < nFree; f += 1) {
    rowsOut.push({ name: `자유 ${f}`, allocationRowKey: `ROW-${2 + f}`, ownership: "GROUP_TOTAL", investmentAmount: AMOUNT_POOL[Math.floor(rand() * AMOUNT_POOL.length)] });
  }
  return { fundingAmount: 1, recipientDetails: rowsOut, amountCandidates: [] };
}
function freeGraph() {
  const n = 1 + Math.floor(rand() * 5);
  const rowsOut = [];
  for (let i = 0; i < n; i += 1) {
    const r = { name: `자유 ${i}`, allocationRowKey: `ROW-${i}`, ownership: "GROUP_TOTAL", investmentAmount: AMOUNT_POOL[Math.floor(rand() * AMOUNT_POOL.length)] };
    if (rand() < 0.3) r.groupName = "공동 이름";
    rowsOut.push(r);
  }
  return { fundingAmount: 1, recipientDetails: rowsOut, amountCandidates: [] };
}

for (let i = 0; i < 150; i += 1) addCase(`rand-${i}`, "randomGraph", randomGraph());
for (let i = 0; i < 100; i += 1) addCase(`bucket-${i}`, "bucketOverlap", bucketGraph());
for (let i = 0; i < 60; i += 1) addCase(`legacy-${i}`, "legacyConflict", legacyGraph());
for (let i = 0; i < 40; i += 1) addCase(`free-${i}`, "freeOnly", freeGraph());

const payload = {
  generatedAt: new Date().toISOString(),
  seed: 20270101,
  totalCases: cases.length,
  feasibleCases: cases.filter((c) => c.oracle.feasible).length,
  infeasibleCases: cases.filter((c) => !c.oracle.feasible).length,
  cases,
};
if (outPath) {
  mkdirSync(dirname(resolve(outPath)), { recursive: true });
  writeFileSync(outPath, JSON.stringify(payload, null, 1));
}
console.log(JSON.stringify({ totalCases: payload.totalCases, feasibleCases: payload.feasibleCases, infeasibleCases: payload.infeasibleCases }));
