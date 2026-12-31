/**
 * DART-FV-01 격리 실증 — 공통 라이브러리 (생성기 스펙 · 독립 완전열거 오라클 · shared.ts 호출 래퍼)
 *
 * 독립성 원칙:
 *  - 오라클(oracleBruteForce)은 shared.ts 의 내부 가지치기/희소 히팅집합 탐색을 복사하지 않는다.
 *  - 업무 계약(소유 단위 1개=금액 1개, 확정 단위 금액 선택, 근거 없는 행의 자유 금액 포함,
 *    안전 정수 합계)으로부터 행 수준 완전탐색(모든 합법 배정 열거)으로 최소·최대·가능성을 계산한다.
 *  - shared.ts 는 라우트 공용 모듈의 실제 제품 함수 assessFinancialConsistency 를 esbuild 번들로 호출한다.
 */

export const EOK = 100_000_000;
export const AMOUNT_POOL = [10, 20, 30, 40, 50, 60, 70, 90].map((v) => v * EOK);
export const GROUP_KEYS = ["G0", "G1", "G2", "G3"];
export const CELL_KEYS = ["C0", "C1", "C2"];

export const ROLES = [
  "strong", "strong", "strong",
  "free", "free",
  "cellonly",
  "weak",
  "candconflict",
];

/**
 * 생성 스펙(순수 데이터) → assessFinancialConsistency 입력 extracted.
 * spec = { nRows, roles[6], groups[6], cells[6], amounts[6], candGroups[6] }
 * 모든 행은 공동 소유(GROUP_TOTAL) 양수 금액이며 allocationRowKey 가 고유하다(행 신원 모호성 배제).
 */
export function buildInputFromSpec(spec) {
  const recipientDetails = [];
  const amountCandidates = [];
  const { nRows, roles, groups, cells, amounts, candGroups } = spec;
  for (let i = 0; i < nRows; i += 1) {
    const role = roles[i];
    const rowKey = `ROW-${String(i).padStart(2, "0")}`;
    const amount = AMOUNT_POOL[amounts[i] % AMOUNT_POOL.length];
    const group = GROUP_KEYS[groups[i] % GROUP_KEYS.length];
    const cell = CELL_KEYS[cells[i] % CELL_KEYS.length];
    const row = {
      name: `대상 ${i}`,
      allocationRowKey: rowKey,
      ownership: "GROUP_TOTAL",
      investmentAmount: amount,
    };
    if (role === "strong") {
      row.ownershipRef = group;
      row.sourceCellId = cell;
    } else if (role === "free") {
      // 근거 없음 → 자유 행
    } else if (role === "cellonly") {
      row.sourceCellId = cell;
    } else if (role === "weak") {
      row.groupName = `공동 ${group}`; // 약한 이름 근거만 → 소유 단위 미확정(자유 행과 동일 취급)
    } else if (role === "candconflict") {
      row.ownershipRef = group;
      row.sourceCellId = cell;
      const other = GROUP_KEYS[(groups[i] + 1 + (candGroups[i] % (GROUP_KEYS.length - 1))) % GROUP_KEYS.length];
      amountCandidates.push({
        ownership: "GROUP_TOTAL",
        allocationRowKey: rowKey,
        ownershipRef: other === group ? GROUP_KEYS[0] : other,
        sourceCellId: cell,
        name: row.name,
      });
    }
    recipientDetails.push(row);
  }
  const extracted = { fundingAmount: 1, recipientDetails, amountCandidates };
  return { extracted };
}

/** 강한 그룹 식별자(shared.ts 계약: ownershipRef·groupId·groupKey). */
function strongRefOf(value) {
  for (const key of ["ownershipRef", "groupId", "groupKey"]) {
    const raw = value[key];
    if (typeof raw === "string" && raw.trim().length > 0) return raw.trim();
  }
  return null;
}
function cellRefOf(value) {
  const raw = value.sourceCellId;
  return typeof raw === "string" && raw.trim().length > 0 ? raw.trim() : null;
}
function isGroupLabel(ownership) {
  return typeof ownership === "string" && /(GROUP_TOTAL|EVENT_TOTAL|JOINT|SHARED|공동)/.test(ownership.trim().toUpperCase());
}

/**
 * 업무 계약 기반 독립 소유권 모델 도출 — 원시 extracted 입력에서 직접 계산한다.
 * (shared.ts 의 구현 코드를 호출·복사하지 않고, 공표된 소유권 규칙만 사용)
 * 반환:
 *  {
 *    fixedUnits: [{ unitKey, amount }],
 *    conflictUnits: [{ unitKey, choices: number[] }],
 *    rows: [{ rowRef, amount, keys: string[]|null }]   // 미확정 공동 행(양수)
 *  }
 */
export function deriveOwnershipModel(extracted) {
  const rows = Array.isArray(extracted.recipientDetails) ? extracted.recipientDetails : [];
  const candidates = Array.isArray(extracted.amountCandidates) ? extracted.amountCandidates : [];
  const byRowKey = new Map();
  for (const entry of candidates) {
    if (!entry || typeof entry !== "object" || !isGroupLabel(entry.ownership)) continue;
    const key = typeof entry.allocationRowKey === "string" && entry.allocationRowKey.trim() ? entry.allocationRowKey.trim() : null;
    if (key === null) continue;
    const list = byRowKey.get(key) ?? [];
    list.push({ strong: strongRefOf(entry), cell: cellRefOf(entry) });
    byRowKey.set(key, list);
  }

  const rowInfo = []; // { rowRef, amount, status: 'UNIQUE'|'CONFLICT'|'FREE', unitKey, strongRef, cellRef, possibleKeys }
  rows.forEach((row, index) => {
    if (!row || typeof row !== "object") return;
    const amountRaw = row.investmentAmount;
    if (!(typeof amountRaw === "number" && Number.isFinite(amountRaw) && amountRaw > 0)) return; // 양수 공동 행만 대상
    const rowKey = typeof row.allocationRowKey === "string" && row.allocationRowKey.trim() ? row.allocationRowKey.trim() : null;
    const rowRef = rowKey ? `key:${rowKey}` : `name:${String(row.name ?? index)}`;
    const ownStrong = strongRefOf(row);
    const ownCell = cellRefOf(row);
    const cands = rowKey ? (byRowKey.get(rowKey) ?? []) : [];
    const strongSet = new Set();
    const cellSet = new Set();
    if (ownStrong !== null) strongSet.add(ownStrong);
    if (ownCell !== null) cellSet.add(ownCell);
    for (const cand of cands) {
      if (cand.strong !== null) strongSet.add(cand.strong);
      if (cand.cell !== null) cellSet.add(cand.cell);
    }
    if (strongSet.size > 1 || cellSet.size > 1) {
      const keys = [...new Set([
        ...[...strongSet].map((s) => `group:${s}`),
        ...[...cellSet].map((c) => `cell:${c}`),
      ])].sort();
      rowInfo.push({
        rowRef, amount: amountRaw, status: "CONFLICT", unitKey: null,
        strongRef: null, cellRef: cellSet.size === 1 ? [...cellSet][0] : null, possibleKeys: keys,
      });
    } else if (strongSet.size === 1) {
      const strong = [...strongSet][0];
      rowInfo.push({
        rowRef, amount: amountRaw, status: "UNIQUE", unitKey: `group:${strong}`,
        strongRef: strong, cellRef: cellSet.size === 1 ? [...cellSet][0] : null, possibleKeys: null,
      });
    } else if (cellSet.size === 1) {
      const cell = [...cellSet][0];
      rowInfo.push({
        rowRef, amount: amountRaw, status: "UNIQUE", unitKey: `cell:${cell}`,
        strongRef: null, cellRef: cell, possibleKeys: null,
      });
    } else {
      // 근거 없음(또는 약한 이름뿐) → 미확정 자유 행(가상 단위 필요)
      rowInfo.push({
        rowRef, amount: amountRaw, status: "FREE", unitKey: null,
        strongRef: null, cellRef: null, possibleKeys: null,
      });
    }
  });

  // 같은 금액 셀에 서로 다른 강한 그룹이 주장되면 그 셀의 행들은 지명된 그룹 중 하나로 충돌한다.
  const strongAtCell = new Map();
  for (const info of rowInfo) {
    if (info.status === "UNIQUE" && info.strongRef !== null && info.cellRef !== null) {
      const set = strongAtCell.get(info.cellRef) ?? new Set();
      set.add(info.strongRef);
      strongAtCell.set(info.cellRef, set);
    }
  }
  for (const info of rowInfo) {
    if (info.status !== "UNIQUE" || info.cellRef === null) continue;
    const strongs = [...(strongAtCell.get(info.cellRef) ?? new Set())].sort();
    if (strongs.length > 1) {
      info.status = "CONFLICT";
      info.unitKey = null;
      info.possibleKeys = strongs.map((s) => `group:${s}`).sort();
    } else if (info.strongRef === null && strongs.length === 1) {
      // 강한 그룹 하나뿐인 셀의 셀 전용 행은 그 그룹 단위로 확정된다.
      info.unitKey = `group:${strongs[0]}`;
      info.strongRef = strongs[0];
    }
  }

  // 확정 단위별 금액 주장 수집
  const unitClaims = new Map(); // unitKey -> Set(amount)
  for (const info of rowInfo) {
    if (info.status !== "UNIQUE" || info.unitKey === null) continue;
    const set = unitClaims.get(info.unitKey) ?? new Set();
    set.add(info.amount);
    unitClaims.set(info.unitKey, set);
  }
  const fixedUnits = [];
  const conflictUnits = [];
  for (const [unitKey, set] of [...unitClaims.entries()].sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0))) {
    const choices = [...set].sort((a, b) => a - b);
    if (choices.length === 1) fixedUnits.push({ unitKey, amount: choices[0] });
    else conflictUnits.push({ unitKey, choices });
  }

  const unresolvedRows = rowInfo
    .filter((info) => info.status !== "UNIQUE")
    .map((info) => ({ rowRef: info.rowRef, amount: info.amount, keys: info.status === "FREE" ? null : info.possibleKeys }))
    .sort((a, b) => (a.rowRef < b.rowRef ? -1 : a.rowRef > b.rowRef ? 1 : 0));

  return { fixedUnits, conflictUnits, unresolvedRows };
}

/**
 * 독립 완전열거 오라클.
 *  - 모든 충돌 단위 금액 선택 해석 × 모든 미확정 행의 합법 키 배정을 빠짐없이 열거한다.
 *  - 합법 배정: 각 미확정 행은 후보 키(자유 행은 가상) 중 하나에 배정되고,
 *    한 소유 단위 키는 금액 하나만 가지며, 선택된 단위 키는 그 선택 금액과 같은 행만 흡수한다.
 *  - 최소 합계 = 선택 단위 금액 합 + 새로 쓴 단위 키 금액 합(키당 1회)
 *      + 자유 금액 중 (선택 단위 금액 ∪ 새 단위 금액)에 없는 금액의 서로 다른 값 1회씩.
 *  - 최대 합계 = 선택 단위 금액 합 + 새로 쓴 단위 키 금액 합(키당 1회) + 자유 행 금액 전부(행당 1회).
 */
export function oracleBruteForce(model, { maxEnumerations = 5_000_000 } = {}) {
  const { fixedUnits, conflictUnits, unresolvedRows } = model;
  const constrained = unresolvedRows.filter((row) => row.keys !== null);
  const freeRows = unresolvedRows.filter((row) => row.keys === null);
  const freeAmounts = freeRows.map((row) => row.amount);
  const distinctFreeAmounts = [...new Set(freeAmounts)].sort((a, b) => a - b);
  const freeTotalAll = freeAmounts.reduce((sum, v) => sum + v, 0);

  let feasible = false;
  let bestMin = Infinity;
  let bestMax = -Infinity;
  let acceptedInterpretations = 0;
  let totalInterpretations = 0;
  let leavesEnumerated = 0;

  const evaluateInterpretation = (selectedList) => {
    totalInterpretations += 1;
    const selectedMap = new Map();
    for (const unit of selectedList) selectedMap.set(unit.unitKey, unit.amount);
    let selectedSum = 0;
    for (const unit of selectedList) selectedSum += unit.amount;

    const newKeyAmounts = new Map(); // 새 키 -> 금액
    let interpretationFeasible = false;
    let interpretationMin = Infinity;
    let interpretationMax = -Infinity;

    const finishAssignment = () => {
      leavesEnumerated += 1;
      let newSum = 0;
      const newAmountSet = new Set();
      for (const amount of newKeyAmounts.values()) { newSum += amount; newAmountSet.add(amount); }
      const selectedAmountSet = new Set(selectedMap.values());
      let freeMinExtra = 0;
      for (const amount of distinctFreeAmounts) {
        if (!selectedAmountSet.has(amount) && !newAmountSet.has(amount)) freeMinExtra += amount;
      }
      const minTotal = selectedSum + newSum + freeMinExtra;
      const maxTotal = selectedSum + newSum + freeTotalAll;
      if (minTotal < interpretationMin) interpretationMin = minTotal;
      if (maxTotal > interpretationMax) interpretationMax = maxTotal;
      interpretationFeasible = true;
    };

    const assignRow = (index) => {
      if (index === constrained.length) { finishAssignment(); return; }
      const row = constrained[index];
      for (const key of row.keys) {
        if (selectedMap.has(key)) {
          if (selectedMap.get(key) !== row.amount) continue; // 선택 단위는 한 금액만 — 다른 금액 행 배정 불가
          assignRow(index + 1);
        } else {
          const existing = newKeyAmounts.get(key);
          if (existing !== undefined && existing !== row.amount) continue; // 한 단위 키 = 한 금액
          const created = existing === undefined;
          if (created) newKeyAmounts.set(key, row.amount);
          assignRow(index + 1);
          if (created) newKeyAmounts.delete(key);
        }
      }
    };
    assignRow(0);

    if (interpretationFeasible) {
      acceptedInterpretations += 1;
      feasible = true;
      if (interpretationMin < bestMin) bestMin = interpretationMin;
      if (interpretationMax > bestMax) bestMax = interpretationMax;
    }
  };

  const chosen = [];
  const enumerateInterpretations = (index) => {
    if (index === conflictUnits.length) {
      evaluateInterpretation([...fixedUnits, ...chosen]);
      return;
    }
    const unit = conflictUnits[index];
    for (const choice of unit.choices) {
      chosen.push({ unitKey: unit.unitKey, amount: choice });
      enumerateInterpretations(index + 1);
      chosen.pop();
    }
  };
  enumerateInterpretations(0);

  return {
    feasible,
    min: feasible ? bestMin : null,
    max: feasible ? bestMax : null,
    acceptedInterpretations,
    totalInterpretations,
    leavesEnumerated,
  };
}

/** shared.ts 평가에서 대표 경고(소유권 겹침 또는 안전 정수 보류)를 찾는다. */
export function pickFinancialWarning(assessment) {
  if (!assessment || !Array.isArray(assessment.warnings)) return null;
  return assessment.warnings.find((w) => w.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP")
    ?? assessment.warnings.find((w) => w.code === "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT")
    ?? null;
}

/** shared.ts 결과에서 비교용 핵심 스냅샷 추출(수치·상태 필드). */
export function snapshotWarning(w) {
  if (!w) return null;
  const minProof = w.feasibleMinProof ?? null;
  const maxProof = w.feasibleMaximumProof ?? null;
  return {
    code: w.code,
    possibleTotalMin: w.possibleTotalMin ?? null,
    feasibleMinStatus: w.feasibleMinStatus ?? minProof?.feasibleMinStatus ?? null,
    feasibleMaximum: w.feasibleMaximum ?? maxProof?.feasibleMaximum ?? null,
    feasibleMaximumStatus: w.feasibleMaximumStatus ?? maxProof?.feasibleMaximumStatus ?? null,
    conservativeLowerBound: w.conservativeLowerBound ?? null,
    possibleTotalMax: w.possibleTotalMax ?? null,
    relaxedUpperBound: w.relaxedUpperBound ?? null,
    fundingComparison: w.fundingComparison ?? null,
    fundingComparisonBasis: w.fundingComparisonBasis ?? null,
    feasibilityState: w.feasibilityState ?? minProof?.feasibilityState ?? null,
    optimizationState: w.optimizationState ?? minProof?.optimizationState ?? null,
    minProof: minProof ? {
      feasibleMinStatus: minProof.feasibleMinStatus,
      feasibilityState: minProof.feasibilityState,
      optimizationState: minProof.optimizationState,
      interpretationCountsState: minProof.interpretationCountsState,
      acceptedInterpretations: minProof.acceptedInterpretations,
      infeasibleInterpretations: minProof.infeasibleInterpretations,
      arithmeticUnrepresentableInterpretations: minProof.arithmeticUnrepresentableInterpretations,
      searchSteps: minProof.searchSteps,
      searchBudget: minProof.searchBudget,
      selectedUnitAmounts: minProof.selectedUnitAmounts,
      assignmentByRow: minProof.assignmentByRow,
      reason: minProof.reason,
    } : null,
    maxProof: maxProof ? {
      feasibleMaximumStatus: maxProof.feasibleMaximumStatus,
      feasibleMaximum: maxProof.feasibleMaximum,
      feasibilityState: maxProof.feasibilityState,
      maximumSearchComplete: maxProof.maximumSearchComplete,
      reason: maxProof.reason,
      selectedUnitAmounts: maxProof.selectedUnitAmounts,
      assignmentByRow: maxProof.assignmentByRow,
      interpretationArithmeticUnrepresentable: maxProof.interpretationArithmeticUnrepresentable,
      arithmeticUnrepresentableInterpretations: maxProof.arithmeticUnrepresentableInterpretations,
      acceptedInterpretations: maxProof.acceptedInterpretations,
    } : null,
    ownershipEvidenceStatus: w.ownershipEvidenceStatus ?? null,
  };
}

/** P4 순열 불변성 비교용 안정 스냅샷(행 순서 의존 target 인덱스 제외). */
export function permutationSnapshot(w) {
  const s = snapshotWarning(w);
  if (!s) return null;
  return {
    code: s.code,
    possibleTotalMin: s.possibleTotalMin,
    feasibleMinStatus: s.feasibleMinStatus,
    feasibleMaximum: s.feasibleMaximum,
    feasibleMaximumStatus: s.feasibleMaximumStatus,
    conservativeLowerBound: s.conservativeLowerBound,
    possibleTotalMax: s.possibleTotalMax,
    relaxedUpperBound: s.relaxedUpperBound,
    fundingComparison: s.fundingComparison,
    fundingComparisonBasis: s.fundingComparisonBasis,
    feasibilityState: s.feasibilityState,
    optimizationState: s.optimizationState,
    minProof: s.minProof,
    maxProof: s.maxProof,
    ownershipEvidenceStatus: s.ownershipEvidenceStatus,
  };
}

export function deepEqual(a, b) {
  const ja = JSON.stringify(a);
  const jb = JSON.stringify(b);
  return ja === jb;
}
