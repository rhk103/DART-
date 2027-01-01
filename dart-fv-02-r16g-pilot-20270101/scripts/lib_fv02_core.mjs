/**
 * DART-FV-02 — 독립 업무 계약 모델 · 완전열거 오라클 · 업무 판정기 · 비율 산술 기준 (EXT-FV01-01·02·03·09)
 *
 * 독립성 원칙(FV-01 계승):
 *  · 여기의 모델 도출·완전탐색 오라클은 shared.ts 내부 가지치기/희소 히팅집합 탐색을 복사하지 않는다.
 *    공표된 계약 규칙(소유 단위 = 금액 하나, 확정 단위 금액 고정, 충돌 단위 금액 선택, 근거 없는 행은 자유 금액,
 *    안전 정수 합계, 0원=명시 주장·미기재=금액 근거 없음·HELD=보류(합계 미포함))만 구현한다.
 *  · 업무 판정 정답은 최소·최대와 별도로 exactFundingOracle 로 독립 산출한다(EXT-FV01-01).
 *  · 비율 정답은 BigInt 정수 산술(사사오입)로 독립 산출한다(EXT-FV01-09).
 */
export const EOK = 100_000_000;
export const AMOUNT_POOL = [10, 20, 30, 40, 50, 60, 70, 90].map((v) => v * EOK);
export const GROUP_KEYS = ["G0", "G1", "G2", "G3"];
export const CELL_KEYS = ["C0", "C1", "C2"];
export const MAX_SAFE = Number.MAX_SAFE_INTEGER;

/* ───────────────────────── EXT-FV01-01: 독립 업무 판정기 ───────────────────────── */

export const VERDICTS = ["DEFINITE_EXCESS", "POSSIBLE_EXCESS", "WITHIN", "UNKNOWN"];

/**
 * 감사 참조안 그대로의 독립 업무 판정기 — 정확한 최소·최대가 성립한 실현 가능 입력 전용.
 *   minimum > funding            → DEFINITE_EXCESS
 *   maximum <= funding           → WITHIN
 *   그 외(min <= funding < max)  → POSSIBLE_EXCESS
 */
export function exactFundingOracle(minimum, maximum, funding) {
  if (
    typeof minimum !== "number" || typeof maximum !== "number" || typeof funding !== "number"
    || !Number.isFinite(minimum) || !Number.isFinite(maximum) || !Number.isFinite(funding)
  ) return "UNKNOWN";
  if (funding <= 0 || minimum < 0 || maximum < minimum) return "UNKNOWN";
  if (minimum > funding) return "DEFINITE_EXCESS";
  if (maximum <= funding) return "WITHIN";
  return "POSSIBLE_EXCESS";
}

/** ±1원 경계 조달액 집합 — 양수만(업무 계약상 허용되는 양수 범위만 사용). */
export function boundaryFundingAmounts(minimum, maximum) {
  const set = new Set();
  for (const base of [minimum, maximum]) {
    for (const delta of [-1, 0, 1]) {
      const v = base + delta;
      if (Number.isSafeInteger(v) && v > 0) set.add(v);
    }
  }
  return [...set].sort((a, b) => a - b);
}

/* ───────────────────────── EXT-FV01-09: 독립 정수·유리수 비율 기준 ───────────────────────── */

/** 양수 금액의 백분율을 소수점 첫째 자리까지 사사오입(half-up) → 0.1% 단위 BigInt 정수. */
export function percentTenthsHalfUp(amount, funding) {
  const a = typeof amount === "bigint" ? amount : BigInt(amount);
  const f = typeof funding === "bigint" ? funding : BigInt(funding);
  if (a < 0n || f <= 0n) throw new Error("INVALID_RATIO_INPUT");
  const numerator = a * 1000n;
  const quotient = numerator / f;
  const remainder = numerator % f;
  return quotient + (remainder * 2n >= f ? 1n : 0n);
}

/** 제품 비율 필드(소수 첫째 자리 숫자) → 0.1% 단위 정수로 변환해 기준값과 대조. */
export function productRatioTenths(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return null;
  return BigInt(Math.round(value * 10));
}
export function tenthsToNumber(tenths) {
  return Number(tenths) / 10;
}

/* ───────────────────────── 입력 모델 도출(계약 규칙) ───────────────────────── */

function finiteNumber(value) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}
function str(value) {
  return typeof value === "string" && value.trim().length > 0 ? value.trim() : null;
}
function strongRefOf(row) {
  for (const key of ["ownershipRef", "groupId", "groupKey"]) {
    const v = str(row[key]);
    if (v !== null) return v;
  }
  return null;
}
function cellRefOf(row) {
  return str(row.sourceCellId);
}
function weakNameOf(row) {
  return str(row.groupName);
}
export function isGroupLabel(ownership) {
  return typeof ownership === "string" && /(GROUP_TOTAL|EVENT_TOTAL|JOINT|SHARED|공동)/.test(ownership.trim().toUpperCase());
}
function ownershipMarkerOf(row) {
  for (const key of ["ownership", "amountOwnership", "amountOwnershipScope", "ownershipScope"]) {
    const v = str(row[key]);
    if (v !== null) return v.toUpperCase();
  }
  return null;
}
/** 계약: 공동 클래스(GROUP_TOTAL·EVENT_TOTAL·JOINT)만 공동 소유 단위로 다룬다. INDIVIDUAL·UNSPECIFIED 는 개별 행. */
export function classifyRowOwnership(row, fromGroupCandidate) {
  const marker = ownershipMarkerOf(row);
  if (marker !== null) {
    if (/GROUP_TOTAL/.test(marker)) return "GROUP_TOTAL";
    if (/EVENT_TOTAL/.test(marker)) return "EVENT_TOTAL";
    if (/(JOINT|SHARED|공동)/.test(marker)) return "JOINT";
    if (/(INDIVIDUAL|개별)/.test(marker)) return "INDIVIDUAL";
  }
  const status = str(row.amountStatus);
  if (status !== null) {
    const s = status.toUpperCase();
    if (s === "GROUP_TOTAL") return "GROUP_TOTAL";
    if (s === "EVENT_TOTAL") return "EVENT_TOTAL";
  }
  if (fromGroupCandidate) return "JOINT";
  return "UNSPECIFIED";
}
export function isJointClass(cls) {
  return cls === "GROUP_TOTAL" || cls === "EVENT_TOTAL" || cls === "JOINT";
}
function compactName(raw) {
  return typeof raw === "string" ? raw.replace(/\s+/g, "").trim() : "";
}

/**
 * 계약 모델 도출 — 원시 extracted 만으로 계산한다(제품 코드 호출 없음).
 * 반환:
 *  {
 *    jointRows: [{ index, rowRef, nameFallback, ownershipClass, explicit (number|null, 0 포함), positive, zero, missing, held,
 *                  status: 'PROVEN'|'CONFLICT'|'UNVERIFIED'|'FREE', unitKey, possibleKeys, strongRef, cellRef }],
 *    individualRows: [{ index, rowRef, explicit, positive, zero, missing, held, ownershipClass }],
 *    units: [{ unitKey, explicitAmounts[], positiveAmounts[], zeroCount, missingCount, heldCount, rows:[index] }],
 *    fixedUnits: [{ unitKey, amount }], conflictUnits: [{ unitKey, choices:number[] }],
 *    unresolvedRows: [{ index, rowRef, amount(>0), keys: string[]|null }],
 *    unresolvedZeroCount, unresolvedMissingOrHeldCount,
 *    jointPositiveRowCount, jointConflictRowCount, jointConflictRowIndexes: Set,
 *    individualPositiveSum, ownershipEvidenceStatus, heldUnitCount, unitAmountConflict,
 *    ambiguousRowIdentity: boolean (계약: 물리 행 키 없는 중복 이름 등 배정 신원 불명확)
 *  }
 */
export function deriveContractModel(extracted) {
  const record = extracted && typeof extracted === "object" ? extracted : {};
  const rows = Array.isArray(record.recipientDetails) ? record.recipientDetails : [];
  const candidates = Array.isArray(record.amountCandidates) ? record.amountCandidates : [];

  // 후보 근거: allocationRowKey 로만 연결(강한 신원). 키 없는 후보는 이름 호환(단일 키 없는 행)만.
  const keyedCandidates = new Map();
  const unkeyedByName = new Map();
  const keyedRowNames = new Set();
  const keylessNameCounts = new Map();
  for (const row of rows) {
    if (!row || typeof row !== "object") continue;
    const key = str(row.allocationRowKey);
    const name = compactName(row.name);
    if (key !== null && name.length > 0) keyedRowNames.add(name);
    if (key === null && name.length > 0) keylessNameCounts.set(name, (keylessNameCounts.get(name) ?? 0) + 1);
  }
  for (const entry of candidates) {
    if (!entry || typeof entry !== "object" || !isGroupLabel(entry.ownership)) continue;
    const ev = { strong: strongRefOf(entry), cell: cellRefOf(entry) };
    const key = str(entry.allocationRowKey);
    if (key !== null) {
      const list = keyedCandidates.get(key) ?? [];
      list.push(ev);
      keyedCandidates.set(key, list);
    } else {
      const name = compactName(entry.name);
      if (name.length === 0) continue;
      const list = unkeyedByName.get(name) ?? [];
      list.push(ev);
      unkeyedByName.set(name, list);
    }
  }

  const jointRows = [];
  const individualRows = [];
  rows.forEach((row, index) => {
    if (!row || typeof row !== "object") return;
    const key = str(row.allocationRowKey);
    const name = compactName(row.name);
    let rowCandidates = [];
    let candidateAmbiguity = null;
    if (key !== null) rowCandidates = keyedCandidates.get(key) ?? [];
    else if (name.length > 0 && !keyedRowNames.has(name)) {
      const named = unkeyedByName.get(name) ?? [];
      if (named.length > 0) {
        if ((keylessNameCounts.get(name) ?? 0) > 1) candidateAmbiguity = "NAME_CONNECTION_AMBIGUOUS";
        else rowCandidates = named;
      }
    }
    const fromGroupCandidate = rowCandidates.length > 0 || candidateAmbiguity !== null;
    const ownershipClass = classifyRowOwnership(row, fromGroupCandidate);
    const rowRef = key !== null ? `key:${key}` : (name.length > 0 ? `name:${row.name.trim()}` : null);
    const rawExplicit = finiteNumber(row.investmentAmount);
    const statusText = str(row.amountStatus)?.toUpperCase() ?? "";
    const held = statusText === "HELD" || statusText === "CONFLICT";
    // 계약(§amountStatus 불변식 ②): 보류 상태 행의 investmentAmount 는 null 이어야 한다.
    //   HELD 행에 숫자 금액이 함께 오는 것은 계약 밖 입력이므로 모델에서는 explicit=null 로 두고(합계 미포함)
    //   contractHeldWithNumericAmount 로 별도 표시한다(보고서의 계약 밖 관찰 항목).
    const explicit = held ? null : (rawExplicit !== null && rawExplicit >= 0 ? rawExplicit : null);
    const base = {
      index, rowRef, name: str(row.name), nameFallback: key === null, ownershipClass,
      explicit, held, contractHeldWithNumericAmount: held && rawExplicit !== null,
      positive: !held && rawExplicit !== null && rawExplicit > 0,
      zero: !held && rawExplicit !== null && rawExplicit === 0,
      missing: explicit === null && !held,
    };
    if (!isJointClass(ownershipClass)) {
      individualRows.push({ ...base, strongRef: strongRefOf(row), cellRef: cellRefOf(row) });
      return;
    }
    // 공동 행 소유 단위 근거 판정
    const strongSet = new Set();
    const cellSet = new Set();
    const weakSet = new Set();
    const ownStrong = strongRefOf(row);
    const ownCell = cellRefOf(row);
    const ownWeak = weakNameOf(row);
    if (ownStrong !== null) strongSet.add(ownStrong);
    if (ownCell !== null) cellSet.add(ownCell);
    if (ownWeak !== null) weakSet.add(ownWeak);
    for (const cand of rowCandidates) {
      if (cand.strong !== null) strongSet.add(cand.strong);
      if (cand.cell !== null) cellSet.add(cand.cell);
    }
    let status; let unitKey = null; let possibleKeys = null; let strongRef = null; let cellRef = null;
    if (candidateAmbiguity !== null) {
      status = "UNVERIFIED"; cellRef = ownCell;
    } else if (strongSet.size > 1 || cellSet.size > 1) {
      status = "CONFLICT";
      possibleKeys = [...new Set([
        ...[...strongSet].map((s) => `group:${s}`),
        ...[...cellSet].map((c) => `cell:${c}`),
      ])].sort();
      cellRef = cellSet.size === 1 ? [...cellSet][0] : null;
    } else if (strongSet.size === 1) {
      status = "PROVEN"; strongRef = [...strongSet][0]; unitKey = `group:${strongRef}`;
      cellRef = cellSet.size === 1 ? [...cellSet][0] : null;
    } else if (cellSet.size === 1) {
      status = "PROVEN"; cellRef = [...cellSet][0]; unitKey = `cell:${cellRef}`;
    } else {
      status = "FREE"; // 근거 없음 또는 약한 그룹 이름뿐
      possibleKeys = null;
    }
    jointRows.push({ ...base, strongRef, cellRef, status, unitKey, possibleKeys, weakOnly: weakSet.size > 0 });
  });

  // 같은 셀에 서로 다른 강한 그룹이 주장하면 그 셀의 행은 지명된 그룹 중 하나로 충돌
  const strongAtCell = new Map();
  for (const r of jointRows) {
    if (r.status === "PROVEN" && r.strongRef !== null && r.cellRef !== null) {
      const set = strongAtCell.get(r.cellRef) ?? new Set();
      set.add(r.strongRef);
      strongAtCell.set(r.cellRef, set);
    }
  }
  for (const r of jointRows) {
    if (r.cellRef === null) continue;
    const strongs = [...(strongAtCell.get(r.cellRef) ?? new Set())].sort();
    if (r.status === "PROVEN" && strongs.length > 1) {
      r.status = "CONFLICT"; r.unitKey = null; r.strongRef = null;
      r.possibleKeys = strongs.map((s) => `group:${s}`).sort();
    } else if (r.status === "PROVEN" && r.strongRef === null && strongs.length === 1) {
      r.unitKey = `group:${strongs[0]}`; r.strongRef = strongs[0];
    }
  }

  // 확정 단위 금액 주장 수집 (0원 포함 — 명시 금액 근거)
  const unitMap = new Map();
  for (const r of jointRows) {
    if (r.status !== "PROVEN" || r.unitKey === null) continue;
    const u = unitMap.get(r.unitKey) ?? {
      unitKey: r.unitKey, explicitAmounts: [], positiveAmounts: [], zeroCount: 0, missingCount: 0, heldCount: 0, rows: [],
    };
    u.rows.push(r.index);
    if (r.explicit !== null && !r.held) {
      if (!u.explicitAmounts.includes(r.explicit)) u.explicitAmounts.push(r.explicit);
      if (r.explicit > 0 && !u.positiveAmounts.includes(r.explicit)) u.positiveAmounts.push(r.explicit);
      if (r.explicit === 0) u.zeroCount += 1;
    } else if (r.missing) {
      u.missingCount += 1;
    }
    if (r.held) u.heldCount += 1;    unitMap.set(r.unitKey, u);
  }
  const units = [...unitMap.values()].map((u) => ({
    ...u,
    explicitAmounts: [...u.explicitAmounts].sort((a, b) => a - b),
    positiveAmounts: [...u.positiveAmounts].sort((a, b) => a - b),
  })).sort((a, b) => (a.unitKey < b.unitKey ? -1 : a.unitKey > b.unitKey ? 1 : 0));

  const fixedUnits = [];
  const conflictUnits = [];
  for (const u of units) {
    if (u.explicitAmounts.length === 1) fixedUnits.push({ unitKey: u.unitKey, amount: u.explicitAmounts[0] });
    else if (u.explicitAmounts.length > 1) conflictUnits.push({ unitKey: u.unitKey, choices: [...u.explicitAmounts] });
  }

  const unresolvedRows = [];
  let unresolvedZeroCount = 0;
  let unresolvedMissingOrHeldCount = 0;
  const jointConflictRowIndexes = new Set();
  const unresolvedRefCounts = new Map();
  for (const r of jointRows) {
    if (r.status === "CONFLICT") jointConflictRowIndexes.add(r.index);
    if (r.status === "PROVEN") continue;
    if (r.explicit !== null && !r.held && r.explicit > 0) {
      unresolvedRows.push({ index: r.index, rowRef: r.rowRef, amount: r.explicit, keys: r.status === "FREE" || r.status === "UNVERIFIED" ? null : r.possibleKeys });
    } else if (r.explicit === 0 && !r.held) {
      unresolvedZeroCount += 1;
    } else {
      unresolvedMissingOrHeldCount += 1;
    }
  }
  unresolvedRows.sort((a, b) => (String(a.rowRef) < String(b.rowRef) ? -1 : String(a.rowRef) > String(b.rowRef) ? 1 : a.index - b.index));

  // 배정 행 신원 불명확(계약: 물리 키 없는 중복 이름·중복 참조) — 확정 배정 증거를 만들지 않는다
  const jointPositive = jointRows.filter((r) => r.positive);
  const jointNameFallbackCounts = new Map();
  for (const r of jointPositive) {
    if (!r.nameFallback || r.rowRef === null) continue;
    jointNameFallbackCounts.set(r.rowRef, (jointNameFallbackCounts.get(r.rowRef) ?? 0) + 1);
  }
  const unresolvedRefCounts2 = new Map();
  for (const u of unresolvedRows) {
    const ref = u.rowRef ?? `idx:${u.index}`;
    unresolvedRefCounts2.set(ref, (unresolvedRefCounts2.get(ref) ?? 0) + 1);
  }
  const ambiguousRowIdentity = unresolvedRows.some((u) => {
    if (u.rowRef === null) return true;
    if (u.rowRef.startsWith("name:") && (jointNameFallbackCounts.get(u.rowRef) ?? 0) > 1) return true;
    return (unresolvedRefCounts2.get(u.rowRef) ?? 0) > 1;
  });

  // 개별 행(비공동) — 양수 합계. 0원·미기재·HELD 는 합계 기여 없음.
  const individualPositiveRows = individualRows.filter((r) => r.positive);
  let individualPositiveSum = 0;
  for (const r of individualPositiveRows) {
    individualPositiveSum += r.explicit;
    if (!Number.isSafeInteger(individualPositiveSum)) { individualPositiveSum = null; break; }
  }

  const unitAmountConflict = units.some((u) => u.explicitAmounts.length > 1);
  const heldUnitCount = units.filter((u) => u.heldCount > 0).length;
  const jointConflictRowCount = jointConflictRowIndexes.size;
  const unresolvedPositiveJointCount = unresolvedRows.length;
  const ownershipEvidenceStatus = (unitAmountConflict || jointConflictRowCount > 0)
    ? "CONFLICT"
    : ((unresolvedPositiveJointCount > 0 || heldUnitCount > 0) ? "UNVERIFIED" : "PROVEN");
  const jointPositiveRowCount = jointPositive.length;
  const jointPositiveRows = jointPositive;

  return {
    jointRows, individualRows, units, fixedUnits, conflictUnits, unresolvedRows,
    unresolvedZeroCount, unresolvedMissingOrHeldCount,
    jointPositiveRowCount, jointPositiveRows, jointConflictRowCount, jointConflictRowIndexes,
    jointRowsWithExplicitZero: jointRows.filter((r) => r.zero && !r.held),
    jointRowsHeld: jointRows.filter((r) => r.held),
    jointRowsMissing: jointRows.filter((r) => r.missing),
    individualPositiveRows, individualPositiveSum, individualZeroRows: individualRows.filter((r) => r.zero && !r.held),
    individualMissingRows: individualRows.filter((r) => r.missing), individualHeldRows: individualRows.filter((r) => r.held),
    unitAmountConflict, heldUnitCount, ownershipEvidenceStatus, ambiguousRowIdentity,
  };
}

/* ───────────────────────── 독립 완전열거 오라클(공동 소유 단위) ───────────────────────── */

/**
 * 모든 충돌 단위 금액 선택 해석 × 모든 미확정 행의 합법 배정을 빠짐없이 열거한다(FV-01 oracleBruteForce 계승·확장:
 * 0원 선택 단위·0원 확정 단위 허용, 그 외 계산 규칙 동일).
 */
export function oracleJoint(model, { maxInterpretations = 200_000 } = {}) {
  const { fixedUnits, conflictUnits, unresolvedRows } = model;
  const constrained = unresolvedRows.filter((row) => row.keys !== null);
  const freeRows = unresolvedRows.filter((row) => row.keys === null);
  const freeAmounts = freeRows.map((row) => row.amount);
  const distinctFreeAmounts = [...new Set(freeAmounts)].sort((a, b) => a - b);
  const freeTotalAll = freeAmounts.reduce((sum, v) => sum + v, 0);

  let totalInterpretations = 0;
  for (const u of conflictUnits) totalInterpretations = totalInterpretations * 1 + 0; // placeholder
  totalInterpretations = conflictUnits.reduce((count, u) => count * u.choices.length, 1);
  if (totalInterpretations > maxInterpretations) {
    return { tooLarge: true, totalInterpretations, feasible: null, min: null, max: null, acceptedInterpretations: null };
  }

  let feasible = false;
  let bestMin = Infinity;
  let bestMax = -Infinity;
  let acceptedInterpretations = 0;
  let infeasibleInterpretations = 0;
  let leavesEnumerated = 0;
  let work = 0;
  let workAborted = false;
  const WORK_CAP = 2_000_000;

  const evaluateInterpretation = (selectedList) => {
    const selectedMap = new Map();
    for (const unit of selectedList) selectedMap.set(unit.unitKey, unit.amount);
    let selectedSum = 0;
    for (const unit of selectedList) selectedSum += unit.amount;

    const newKeyAmounts = new Map();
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
      work += 1;
      if (work > WORK_CAP) { workAborted = true; return; }
      if (index === constrained.length) { finishAssignment(); return; }
      const row = constrained[index];
      for (const key of row.keys) {
        if (selectedMap.has(key)) {
          if (selectedMap.get(key) !== row.amount) continue;
          assignRow(index + 1);
        } else {
          const existing = newKeyAmounts.get(key);
          if (existing !== undefined && existing !== row.amount) continue;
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
    } else {
      infeasibleInterpretations += 1;
    }
  };

  const chosen = [];
  const enumerateInterpretations = (index) => {
    if (workAborted) return;
    if (index === conflictUnits.length) {
      evaluateInterpretation([...fixedUnits, ...chosen]);
      return;
    }
    const unit = conflictUnits[index];
    for (const choice of unit.choices) {
      chosen.push({ unitKey: unit.unitKey, amount: choice });
      enumerateInterpretations(index + 1);
      chosen.pop();
      if (workAborted) return;
    }
  };
  enumerateInterpretations(0);

  if (workAborted) {
    return { tooLarge: true, totalInterpretations, feasible: null, min: null, max: null, acceptedInterpretations: null, reason: "ORACLE_WORK_CAP" };
  }

  return {
    tooLarge: false,
    totalInterpretations,
    feasible,
    min: feasible ? bestMin : null,
    max: feasible ? bestMax : null,
    acceptedInterpretations,
    infeasibleInterpretations,
    leavesEnumerated,
  };
}

/** 공동 합계 + 개별 합계 = 전체 독립 기준값. 안전 정수 범위를 벗어나면 null(확정 금지). */
export function independentTotals(model, joint) {
  const ind = model.individualPositiveSum;
  if (ind === null || joint.tooLarge) return { totalMin: null, totalMax: null, safe: false };
  if (!joint.feasible) return { totalMin: null, totalMax: null, safe: true, feasible: false };
  const min = ind + joint.min;
  const max = ind + joint.max;
  const safe = Number.isSafeInteger(min) && Number.isSafeInteger(max);
  return { totalMin: safe ? min : null, totalMax: safe ? max : null, safe, feasible: true, rawMin: min, rawMax: max };
}

/* ───────────────────────── 계약 기대치(경고·판정·상태) ───────────────────────── */

/** 제품의 보수적 공동 하한(comparedMin 계열) — 충돌 단위별 최소 주장 + 미확정 금액 버킷 1회. */
export function conservativeJointBounds(model) {
  const attested = new Set();
  let minSum = 0;
  let maxSum = 0;
  for (const u of model.units) {
    for (const a of u.explicitAmounts) attested.add(a);
    if (u.explicitAmounts.length > 0) {
      minSum += u.explicitAmounts[0];
      maxSum += u.explicitAmounts[u.explicitAmounts.length - 1];
    }
  }
  const byAmount = new Map();
  for (const u of model.unresolvedRows) byAmount.set(u.amount, (byAmount.get(u.amount) ?? 0) + 1);
  for (const [amount, count] of byAmount) {
    if (!attested.has(amount)) minSum += amount;
    maxSum += amount * count;
  }
  return { jointConservativeMin: minSum, jointRelaxedMax: maxSum };
}

/**
 * 독립 경고 기대치 — 각 경고 코드가 REQUIRED 인지 산출한다(EXT-FV01-05).
 * 반환: { codes: string[] (기대 경고 코드 목록, 중복 포함 — 개별 초과 경고는 건별), primary: 'OVERLAP'|'TOTAL'|null,
 *         comparedMin, comparedMax, conflictEvidence, heldEvidenceExists }
 */
function safeFold(values) {
  let sum = 0;
  for (const v of values) {
    if (!Number.isSafeInteger(v)) return null;
    const next = sum + v;
    if (!Number.isSafeInteger(next)) return null;
    sum = next;
  }
  return sum;
}

/** 계약: 안전 정수 합계가 아니면(금액·합계가 2^53-1 초과) 숫자 덧셈으로 초과를 확정하지 않고 UNSAFE 보류 경고만 낸다. */
export function expectedWarningsAreUnsafe(model) {
  const individualAmounts = model.individualPositiveRows.map((r) => r.explicit);
  const unitMins = model.units.map((u) => (u.explicitAmounts.length > 0 ? u.explicitAmounts[0] : 0));
  const unitMaxs = model.units.map((u) => (u.explicitAmounts.length > 0 ? u.explicitAmounts[u.explicitAmounts.length - 1] : 0));
  const attested = new Set();
  for (const u of model.units) for (const a of u.explicitAmounts) attested.add(a);
  const byAmount = new Map();
  for (const u of model.unresolvedRows) byAmount.set(u.amount, (byAmount.get(u.amount) ?? 0) + 1);
  const unresolvedMins = []; const unresolvedMaxs = [];
  for (const [amount, count] of byAmount) {
    if (!attested.has(amount)) unresolvedMins.push(amount);
    for (let i = 0; i < count; i += 1) unresolvedMaxs.push(amount);
  }
  const indSum = safeFold(individualAmounts);
  const jMin = safeFold([...unitMins, ...unresolvedMins]);
  const jMax = safeFold([...unitMaxs, ...unresolvedMaxs]);
  if (indSum === null || jMin === null || jMax === null) return true;
  const totalMin = safeFold([indSum, jMin]);
  const totalMax = safeFold([indSum, jMax]);
  const feasibleMin = safeFold([indSum, jMin]);
  return totalMin === null || totalMax === null || feasibleMin === null;
}

export function expectedWarnings(model, funding) {
  const limit = funding;
  const positiveRowsCount = model.individualPositiveRows.length + model.jointPositiveRowCount;
  const codes = [];
  if (positiveRowsCount === 0) {
    if (model.jointConflictRowCount > 0) codes.push("UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
    return { codes, primary: codes.length > 0 ? "OVERLAP" : null, zeroPositive: true };
  }
  if (expectedWarningsAreUnsafe(model)) {
    return { codes: ["UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT"], primary: "UNSAFE", unsafe: true };
  }
  const { jointConservativeMin, jointRelaxedMax } = conservativeJointBounds(model);
  const individualSum = model.individualPositiveSum ?? 0;
  const comparedMin = individualSum + jointConservativeMin;
  const comparedMax = individualSum + jointRelaxedMax;
  const individualExceeds = model.individualPositiveRows.filter((r) => r.explicit > limit).length;
  for (let i = 0; i < individualExceeds; i += 1) codes.push("INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING");
  const conflictEvidence = model.ownershipEvidenceStatus === "CONFLICT";
  const heldEvidenceExists = model.heldUnitCount > 0;
  const overlapRowsExist = model.jointPositiveRowCount > 0 || model.jointConflictRowCount > 0;
  const needTotal = comparedMax > limit || conflictEvidence || heldEvidenceExists;
  let primary = null;
  if (needTotal) {
    primary = overlapRowsExist ? "OVERLAP" : "TOTAL";
    codes.push(overlapRowsExist ? "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP" : "TOTAL_INVESTMENT_EXCEEDS_FUNDING");
  }
  return { codes, primary, comparedMin, comparedMax, individualExceeds, conflictEvidence, heldEvidenceExists, overlapRowsExist };
}

/** 제품 스냅샷 추출 — 총액 경고(OVERLAP/TOTAL/UNSAFE)에서 수치·상태 필드를 읽는다. */
export function pickTotalWarning(assessment) {
  const warnings = Array.isArray(assessment?.warnings) ? assessment.warnings : [];
  return warnings.find((w) => w.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP")
    ?? warnings.find((w) => w.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING")
    ?? warnings.find((w) => w.code === "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT")
    ?? warnings.find((w) => w.code === "UNVERIFIED_SCOPE_CURRENCY_MISMATCH")
    ?? warnings.find((w) => w.code === "UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH")
    ?? null;
}

export function snapProofMin(p) {
  if (!p) return null;
  return {
    feasibleMinStatus: p.feasibleMinStatus, exactnessProven: p.exactnessProven, feasibilityVerified: p.feasibilityVerified,
    searchComplete: p.searchComplete, reason: p.reason, selectedUnitKeys: p.selectedUnitKeys,
    selectedUnitAmounts: p.selectedUnitAmounts, unitAmountClaims: p.unitAmountClaims,
    assignmentByRow: p.assignmentByRow, unassignedRows: p.unassignedRows,
    acceptedInterpretations: p.acceptedInterpretations, infeasibleInterpretations: p.infeasibleInterpretations,
    arithmeticUnrepresentableInterpretations: p.arithmeticUnrepresentableInterpretations,
    interpretationCountsState: p.interpretationCountsState, feasibilityState: p.feasibilityState,
    optimizationState: p.optimizationState, searchSteps: p.searchSteps, searchBudget: p.searchBudget,
    searchBudgetCap: p.searchBudgetCap, searchBudgetRequested: p.searchBudgetRequested,
    searchBudgetWasCapped: p.searchBudgetWasCapped, maxRecursionDepthObserved: p.maxRecursionDepthObserved,
    recursionDepthLimit: p.recursionDepthLimit,
  };
}
export function snapProofMax(p) {
  if (!p) return null;
  return {
    feasibleMaximumStatus: p.feasibleMaximumStatus, feasibleMaximum: p.feasibleMaximum,
    relaxedUpperBound: p.relaxedUpperBound, reason: p.reason, feasibilityState: p.feasibilityState,
    maximumSearchComplete: p.maximumSearchComplete,
    interpretationArithmeticUnrepresentable: p.interpretationArithmeticUnrepresentable,
    selectedUnitAmounts: p.selectedUnitAmounts, assignmentByRow: p.assignmentByRow,
    acceptedInterpretations: p.acceptedInterpretations,
    arithmeticUnrepresentableInterpretations: p.arithmeticUnrepresentableInterpretations,
    maxRecursionDepthObserved: p.maxRecursionDepthObserved, recursionDepthLimit: p.recursionDepthLimit,
  };
}

export function snapshotTotal(assessment) {
  const w = pickTotalWarning(assessment);
  if (!w) return null;
  return {
    code: w.code, classification: w.classification ?? null, scopeReason: w.scopeReason ?? null,
    fundingAmount: w.fundingAmount ?? null,
    possibleTotalMin: w.possibleTotalMin ?? null, feasibleMinStatus: w.feasibleMinStatus ?? w.feasibleMinProof?.feasibleMinStatus ?? null,
    feasibleMaximum: w.feasibleMaximum ?? null, feasibleMaximumStatus: w.feasibleMaximumStatus ?? w.feasibleMaximumProof?.feasibleMaximumStatus ?? null,
    conservativeLowerBound: w.conservativeLowerBound ?? null, totalInvestmentAmount: w.totalInvestmentAmount ?? null,
    possibleTotalMax: w.possibleTotalMax ?? null, relaxedUpperBound: w.relaxedUpperBound ?? null,
    fundingComparison: w.fundingComparison ?? null, fundingComparisonBasis: w.fundingComparisonBasis ?? null,
    feasibilityState: w.feasibilityState ?? w.feasibleMinProof?.feasibilityState ?? w.feasibleMaximumProof?.feasibilityState ?? null,
    optimizationState: w.optimizationState ?? w.feasibleMinProof?.optimizationState ?? null,
    ownershipEvidenceStatus: w.ownershipEvidenceStatus ?? null,
    ownershipAmbiguityCodes: w.ownershipAmbiguityCodes ?? [],
    derivedRatioPercent: w.derivedRatioPercent ?? null, derivedRatioPercentKind: w.derivedRatioPercentKind ?? null,
    feasibleMinRatioPercent: w.feasibleMinRatioPercent ?? null, feasibleMinRatioKind: w.feasibleMinRatioKind ?? null,
    possibleMaxRatioPercent: w.possibleMaxRatioPercent ?? null, possibleMaxRatioPercentKind: w.possibleMaxRatioPercentKind ?? null,
    feasibleMaximumRatioPercent: w.feasibleMaximumRatioPercent ?? null,
    relaxedUpperBoundRatioPercent: w.relaxedUpperBoundRatioPercent ?? null,
    minProof: snapProofMin(w.feasibleMinProof), maxProof: snapProofMax(w.feasibleMaximumProof),
    detail: w.detail ?? "",
    warningCodes: (assessment.warnings ?? []).map((x) => x.code),
    state: assessment.state,
  };
}

/** 배정 행을 시각화 없이 비교하기 위한 정렬 키. */
export function sortedAssignment(rows) {
  return [...(rows ?? [])].map((r) => JSON.stringify(r)).sort();
}

export function deepEqual(a, b) {
  return JSON.stringify(a) === JSON.stringify(b);
}
