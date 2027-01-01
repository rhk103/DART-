/**
 * DART-FV-02 — 입력 생성기(계약 범주: 개별/공동 혼합 · 0원/미기재/HELD · 후보 충돌 · 대형 조합 · 예산/깊이 경계)
 */
import { EOK, AMOUNT_POOL, GROUP_KEYS, CELL_KEYS } from "./lib_fv02_core.mjs";

export const ROW_KINDS = [
  "jointStrong", "jointStrong", "jointStrong", "jointCell", "jointFree", "jointFree",
  "jointWeak", "jointConflict", "jointZero", "jointMissing", "jointHeld",
  "individual", "individual", "individualZero", "individualMissing", "individualHeld",
];

export function rowKey(i) { return `ROW-${String(i).padStart(2, "0")}`; }

/** spec → extracted. spec = { rows: [{kind, g, g2, cell, amount}], family? } (모든 행 allocationRowKey 고유) */
export function buildCoreExtracted(spec) {
  const recipientDetails = [];
  const amountCandidates = [];
  const rows = Array.isArray(spec.rows) ? spec.rows : [];
  rows.forEach((rs, i) => {
    const key = rowKey(i);
    const name = `대상 ${i}`;
    const amount = AMOUNT_POOL[((rs.amount ?? 0) % AMOUNT_POOL.length + AMOUNT_POOL.length) % AMOUNT_POOL.length];
    const g = GROUP_KEYS[(rs.g ?? 0) % GROUP_KEYS.length];
    const g2 = GROUP_KEYS[((rs.g ?? 0) + 1 + ((rs.g2 ?? 0) % (GROUP_KEYS.length - 1))) % GROUP_KEYS.length];
    const cell = CELL_KEYS[(rs.cell ?? 0) % CELL_KEYS.length];
    const kind = rs.kind ?? "individual";
    switch (kind) {
      case "jointStrong":
        recipientDetails.push({ name, allocationRowKey: key, ownership: "GROUP_TOTAL", ownershipRef: g, sourceCellId: cell, investmentAmount: amount });
        break;
      case "jointCell":
        recipientDetails.push({ name, allocationRowKey: key, ownership: "GROUP_TOTAL", sourceCellId: cell, investmentAmount: amount });
        break;
      case "jointFree":
        recipientDetails.push({ name, allocationRowKey: key, ownership: "GROUP_TOTAL", investmentAmount: amount });
        break;
      case "jointWeak":
        recipientDetails.push({ name, allocationRowKey: key, ownership: "GROUP_TOTAL", groupName: "공동 이름", investmentAmount: amount });
        break;
      case "jointConflict":
        recipientDetails.push({ name, allocationRowKey: key, ownership: "GROUP_TOTAL", ownershipRef: g, sourceCellId: cell, investmentAmount: amount });
        amountCandidates.push({ ownership: "GROUP_TOTAL", allocationRowKey: key, ownershipRef: g2, sourceCellId: cell, name });
        break;
      case "jointZero":
        recipientDetails.push({ name, allocationRowKey: key, ownership: "GROUP_TOTAL", ownershipRef: g, sourceCellId: cell, investmentAmount: 0 });
        break;
      case "jointMissing":
        recipientDetails.push({ name, allocationRowKey: key, ownership: "GROUP_TOTAL", ownershipRef: g, sourceCellId: cell, investmentAmount: null });
        break;
      case "jointHeld":
        recipientDetails.push({ name, allocationRowKey: key, ownership: "GROUP_TOTAL", ownershipRef: g, sourceCellId: cell, amountStatus: "HELD", investmentAmount: null });
        amountCandidates.push({ ownership: "GROUP_TOTAL", allocationRowKey: key, ownershipRef: g, sourceCellId: cell, name, candidateAmount: amount, amountStatus: "HELD" });
        break;
      case "individual":
        recipientDetails.push({ name, allocationRowKey: key, ownership: "INDIVIDUAL", investmentAmount: amount });
        break;
      case "individualZero":
        recipientDetails.push({ name, allocationRowKey: key, ownership: "INDIVIDUAL", investmentAmount: 0 });
        break;
      case "individualMissing":
        recipientDetails.push({ name, allocationRowKey: key, ownership: "INDIVIDUAL", investmentAmount: null });
        break;
      case "individualHeld":
        recipientDetails.push({ name, allocationRowKey: key, ownership: "INDIVIDUAL", amountStatus: "HELD", investmentAmount: null });
        amountCandidates.push({ ownership: "INDIVIDUAL", allocationRowKey: key, name, candidateAmount: amount, amountStatus: "HELD" });
        break;
      default:
        throw new Error(`unknown row kind ${kind}`);
    }
  });
  return { fundingAmount: 1, recipientDetails, amountCandidates };
}

/* ── fast-check arbitraries ── */

export function coreSpecArb(fc) {
  const rowArb = fc.record({
    kind: fc.constantFrom(...ROW_KINDS),
    g: fc.integer({ min: 0, max: 3 }),
    g2: fc.integer({ min: 0, max: 2 }),
    cell: fc.integer({ min: 0, max: 2 }),
    amount: fc.integer({ min: 0, max: 7 }),
  });
  return fc.record({
    first: fc.constantFrom("jointStrong", "jointStrong", "individual", "jointConflict", "jointCell", "jointFree"),
    g0: fc.integer({ min: 0, max: 3 }),
    c0: fc.integer({ min: 0, max: 2 }),
    a0: fc.integer({ min: 0, max: 7 }),
    rest: fc.array(rowArb, { minLength: 0, maxLength: 5 }),
  }).map(({ first, g0, c0, a0, rest }) => ({
    family: "core-mix",
    rows: [{ kind: first, g: g0, g2: 1, cell: c0, amount: a0 }, ...rest],
  }));
}

/** HELD 중심 스펙: 확정 행 1개 이상 + HELD 행 1~2개 (보류 후보 금액은 큰 값) */
export function heldSpecArb(fc) {
  return fc.record({
    confirmed: fc.array(fc.record({
      kind: fc.constantFrom("jointStrong", "jointCell", "individual", "jointConflict", "jointZero"),
      g: fc.integer({ min: 0, max: 3 }), g2: fc.integer({ min: 0, max: 2 }),
      cell: fc.integer({ min: 0, max: 2 }), amount: fc.integer({ min: 0, max: 7 }),
    }), { minLength: 1, maxLength: 3 }),
    held: fc.array(fc.record({
      joint: fc.boolean(), g: fc.integer({ min: 0, max: 3 }), cell: fc.integer({ min: 0, max: 2 }),
      amount: fc.integer({ min: 4, max: 7 }),
    }), { minLength: 1, maxLength: 2 }),
  }).map(({ confirmed, held }) => ({
    family: "held-mix",
    rows: [
      ...confirmed,
      ...held.map((h) => ({ kind: h.joint ? "jointHeld" : "individualHeld", g: h.g, g2: 1, cell: h.cell, amount: h.amount })),
    ],
  }));
}

/** 0원·미기재·HELD 혼합 */
export function zeroMissingSpecArb(fc) {
  return fc.record({
    positive: fc.record({
      kind: fc.constantFrom("jointStrong", "jointCell", "individual", "jointConflict"),
      g: fc.integer({ min: 0, max: 3 }), g2: fc.integer({ min: 0, max: 2 }),
      cell: fc.integer({ min: 0, max: 2 }), amount: fc.integer({ min: 0, max: 7 }),
    }),
    extras: fc.array(fc.record({
      kind: fc.constantFrom("jointZero", "jointMissing", "jointHeld", "individualZero", "individualMissing", "individualHeld"),
      g: fc.integer({ min: 0, max: 3 }), cell: fc.integer({ min: 0, max: 2 }),
    }), { minLength: 1, maxLength: 4 }),
  }).map(({ positive, extras }) => ({
    family: "zero-missing-mix",
    rows: [
      { ...positive },
      ...extras.map((e) => ({ kind: e.kind, g: e.g, g2: 1, cell: e.cell, amount: 5 })),
    ],
  }));
}

/** 개별 + 공동 혼합 (둘 다 양수) */
export function mixSpecArb(fc) {
  const rowArb = fc.record({
    kind: fc.constantFrom("jointStrong", "jointCell", "jointFree", "jointConflict", "jointStrong", "jointCell", "jointConflict"),
    g: fc.integer({ min: 0, max: 3 }), g2: fc.integer({ min: 0, max: 2 }),
    cell: fc.integer({ min: 0, max: 2 }), amount: fc.integer({ min: 0, max: 7 }),
  });
  return fc.record({
    jointRows: fc.array(rowArb, { minLength: 1, maxLength: 3 }),
    individualRows: fc.array(fc.record({ amount: fc.integer({ min: 0, max: 7 }) }), { minLength: 1, maxLength: 3 }),
  }).map(({ jointRows, individualRows }) => ({
    family: "individual-joint-mix",
    rows: [
      ...jointRows,
      ...individualRows.map((r) => ({ kind: "individual", g: 0, g2: 1, cell: 0, amount: r.amount })),
    ],
  }));
}

/** 자유 행 다중성(동일 금액 포함) */
export function freeMultiSpecArb(fc) {
  return fc.record({
    amounts: fc.array(fc.integer({ min: 0, max: 7 }), { minLength: 2, maxLength: 5 }),
    kinds: fc.array(fc.constantFrom("jointFree", "jointFree", "jointWeak"), { minLength: 2, maxLength: 5 }),
  }).map(({ amounts, kinds }) => ({
    family: "free-multi",
    rows: amounts.map((amount, i) => ({ kind: kinds[i % kinds.length], g: 0, g2: 1, cell: 0, amount })),
  }));
}


/** 정상 대조군(경고 없음 기대): 서로 다른 그룹·셀의 확정 공동 행 + 개별 행(+선택적 자유 행) */
export function cleanSpecArb(fc) {
  return fc.record({
    jointAmounts: fc.array(fc.integer({ min: 0, max: 7 }), { minLength: 1, maxLength: 3 }),
    individualAmounts: fc.array(fc.integer({ min: 0, max: 7 }), { maxLength: 2 }),
    freeAmounts: fc.array(fc.integer({ min: 0, max: 7 }), { maxLength: 1 }),
  }).map(({ jointAmounts, individualAmounts, freeAmounts }) => {
    const rows = [];
    jointAmounts.forEach((a, i) => rows.push({ kind: "jointStrong", g: i % 4, g2: 1, cell: i % 3, amount: a }));
    individualAmounts.forEach((a) => rows.push({ kind: "individual", g: 0, g2: 1, cell: 0, amount: a }));
    freeAmounts.forEach((a) => rows.push({ kind: "jointFree", g: 0, g2: 1, cell: 0, amount: a }));
    return { family: "clean-control", rows };
  });
}

/** F14-09 급 불가능 입력 생성기: 서로 다른 금액 버킷 3~4개 × 키 G0/G1 (키당 금액 하나 — 배정 불가) */
export function infeasibleSpecArb(fc) {
  return fc.record({
    bucketCount: fc.integer({ min: 3, max: 4 }),
    amounts: fc.array(fc.integer({ min: 0, max: 7 }), { minLength: 4, maxLength: 4 }),
    extras: fc.array(fc.constantFrom("individual", "jointZero", "jointHeld", "jointMissing"), { maxLength: 2 }),
  }).map(({ bucketCount, amounts, extras }) => {
    const distinct = [...new Set(amounts)];
    for (let i = 0; distinct.length < bucketCount; i += 1) if (!distinct.includes(i % 8)) distinct.push(i % 8);
    const picked = distinct.slice(0, bucketCount);
    const rows = [];
    picked.forEach((a, b) => {
      rows.push({ kind: "jointStrong", g: 0, g2: 1, cell: b % 3, amount: a });
      rows.push({ kind: "jointStrong", g: 1, g2: 1, cell: b % 3, amount: a });
    });
    extras.forEach((e) => {
      if (e === "individual") rows.push({ kind: "individual", g: 0, g2: 1, cell: 0, amount: 1 });
      else if (e === "jointZero") rows.push({ kind: "jointZero", g: 2, g2: 1, cell: 2, amount: 0 });
      else if (e === "jointHeld") rows.push({ kind: "jointHeld", g: 2, g2: 1, cell: 1, amount: 6 });
      else rows.push({ kind: "jointMissing", g: 2, g2: 1, cell: 0, amount: 0 });
    });
    return { family: "infeasible-buckets", rows };
  });
}

/* ── 경계 입력(결정적) ── */

/** F14-09 급 불가능 입력: 3버킷 × 키 2개 (키 하나는 금액 하나 — 3개 서로 다른 금액을 2키에 배정 불가) */
export function infeasibleExtracted(amountIdxs = [3, 5, 7]) {
  const rows = [];
  amountIdxs.forEach((a, b) => {
    for (const g of ["G0", "G1"]) {
      rows.push({ name: `대상 ${rows.length}`, allocationRowKey: rowKey(rows.length), ownership: "GROUP_TOTAL", ownershipRef: g, sourceCellId: `C${b}`, investmentAmount: AMOUNT_POOL[a] });
    }
  });
  return { fundingAmount: 1, recipientDetails: rows, amountCandidates: [] };
}

/** 조합 수 경계: 충돌 단위 choiceCounts 배열의 곱 = combinationCount */
export function combinationExtracted(choiceCounts) {
  const rows = [];
  choiceCounts.forEach((count, u) => {
    for (let i = 0; i < count; i += 1) {
      const amount = (10 + i) * EOK;
      rows.push({ name: `대상 ${rows.length}`, allocationRowKey: rowKey(rows.length), ownership: "GROUP_TOTAL", ownershipRef: `U${u}`, sourceCellId: `CU${u}`, investmentAmount: amount });
    }
  });
  return { fundingAmount: 1, recipientDetails: rows, amountCandidates: [] };
}

/** 깊이 경계: 같은 셀에 G0·G1 이 번갈아 주장하는 동일 금액 행 n개 → 전부 CONFLICT(후보 키 2개) 미확정 버킷 */
export function depthExtracted(n, amount = 10 * EOK) {
  const rows = [];
  for (let i = 0; i < n; i += 1) {
    rows.push({ name: `대상 ${i}`, allocationRowKey: rowKey(i), ownership: "GROUP_TOTAL", ownershipRef: i % 2 === 0 ? "G0" : "G1", sourceCellId: "S", investmentAmount: amount });
  }
  return { fundingAmount: 1, recipientDetails: rows, amountCandidates: [] };
}

/** 행 신원 충돌 입력(중복 물리 키 / 중복 키 없는 이름) */
export function collisionCases() {
  const cases = [];
  const jrow = (key, g, amount, extra = {}) => ({ name: extra.name ?? `대상 ${key}`, allocationRowKey: key, ownership: "GROUP_TOTAL", ownershipRef: g, sourceCellId: "C", investmentAmount: amount, ...extra });
  // 1) 미확정(CONFLICT) 공동 행 2개가 같은 물리 키 — 배정 신원 불명확
  cases.push({ id: "dupkey-conflict-rows", extracted: { fundingAmount: 1, recipientDetails: [
    jrow("K1", "G0", 10 * EOK, { sourceCellId: "S1" }), jrow("K1", "G1", 10 * EOK, { sourceCellId: "S1" }),
  ], amountCandidates: [] }, expectAmbiguous: true });
  // 2) 미확정 공동 행 2개가 키 없이 같은 이름
  cases.push({ id: "dupname-conflict-rows", extracted: { fundingAmount: 1, recipientDetails: [
    { name: "동일조합", ownership: "GROUP_TOTAL", ownershipRef: "G0", sourceCellId: "S1", investmentAmount: 10 * EOK },
    { name: "동일조합", ownership: "GROUP_TOTAL", ownershipRef: "G1", sourceCellId: "S1", investmentAmount: 10 * EOK },
  ], amountCandidates: [] }, expectAmbiguous: true });
  // 3) 중복 물리 키 확정 단위 행(같은 단위·같은 금액) — 행을 버리지 않고 한 단위로 집계
  cases.push({ id: "dupkey-proven-same-amount", extracted: { fundingAmount: 1, recipientDetails: [
    jrow("K1", "G0", 10 * EOK), jrow("K1", "G0", 10 * EOK),
  ], amountCandidates: [] }, expectAmbiguous: false });
  // 4) 중복 물리 키 확정 단위 행(다른 금액) — 금액 충돌 보존
  cases.push({ id: "dupkey-proven-diff-amount", extracted: { fundingAmount: 1, recipientDetails: [
    jrow("K1", "G0", 10 * EOK), jrow("K1", "G0", 20 * EOK),
  ], amountCandidates: [] }, expectAmbiguous: false });
  // 5) 중복 물리 키 개별 행 — 두 행 모두 합산(임의 병합 금지)
  cases.push({ id: "dupkey-individual", extracted: { fundingAmount: 1, recipientDetails: [
    { name: "A", allocationRowKey: "K1", ownership: "INDIVIDUAL", investmentAmount: 10 * EOK },
    { name: "A", allocationRowKey: "K1", ownership: "INDIVIDUAL", investmentAmount: 20 * EOK },
  ], amountCandidates: [] }, expectAmbiguous: false });
  // 6) 키 없는 같은 이름 미확정 공동 행 3개(같은 금액) → 이름 대체 신원 중복
  cases.push({ id: "dupname-conflict-rows-3", extracted: { fundingAmount: 1, recipientDetails: [
    { name: "삼중조합", ownership: "GROUP_TOTAL", ownershipRef: "G0", sourceCellId: "S1", investmentAmount: 10 * EOK },
    { name: "삼중조합", ownership: "GROUP_TOTAL", ownershipRef: "G1", sourceCellId: "S1", investmentAmount: 10 * EOK },
    { name: "삼중조합", ownership: "GROUP_TOTAL", ownershipRef: "G0", sourceCellId: "S2", investmentAmount: 20 * EOK },
  ], amountCandidates: [] }, expectAmbiguous: true });
  return cases;
}

/** 안전 정수 경계 입력 (F15-09 계열) */
export function unsafeIntegerExtracted() {
  return { fundingAmount: 1_000_000_000_000_000, recipientDetails: [
    { name: "H-G1", allocationRowKey: "ROW-H-G1", ownership: "GROUP_TOTAL", ownershipRef: "G-HUGE", sourceCellId: "CHG1", investmentAmount: 4_500_000_000_000_000 },
    { name: "H-G2", allocationRowKey: "ROW-H-G2", ownership: "GROUP_TOTAL", ownershipRef: "G-HUGE", sourceCellId: "CHG2", investmentAmount: 5_000_000_000_000_000 },
    { name: "H-A", allocationRowKey: "ROW-H-A", ownership: "GROUP_TOTAL", ownershipRef: "A-HUGE", sourceCellId: "CHA1", investmentAmount: 4_500_000_000_000_000 },
  ], amountCandidates: [] };
}

/** 변이 시험용 결정적 코퍼스 — 계약 범주를 고루 포함 */
export function mutationCorpus() {
  const corpus = [];
  const push = (id, family, spec) => corpus.push({ id, family, extracted: buildCoreExtracted(spec) });
  const S = (rows, family = "core-mix") => ({ rows, family });
  // 정확 최소/최대·판정 3종 (자유 행 포함)
  push("c01-free-plus-units", "core", S([
    { kind: "jointStrong", g: 0, cell: 0, amount: 0 }, { kind: "jointStrong", g: 1, cell: 0, amount: 0 }, { kind: "jointFree", amount: 0 },
  ]));
  push("c02-legacy-conflict", "core", S([
    { kind: "jointStrong", g: 0, cell: 0, amount: 3 }, { kind: "jointStrong", g: 0, cell: 0, amount: 5 }, { kind: "jointFree", amount: 5 },
  ]));
  push("c03-bucket-conflict", "core", S([
    { kind: "jointStrong", g: 0, cell: 1, amount: 4 }, { kind: "jointStrong", g: 1, cell: 1, amount: 4 },
    { kind: "jointStrong", g: 2, cell: 2, amount: 6 }, { kind: "jointStrong", g: 3, cell: 2, amount: 6 },
  ]));
  push("c04-individual-only", "core", S([{ kind: "individual", amount: 3 }, { kind: "individual", amount: 5 }]));
  push("c05-individual-joint-mix", "core", S([
    { kind: "individual", amount: 2 }, { kind: "jointStrong", g: 0, cell: 0, amount: 4 }, { kind: "jointStrong", g: 1, cell: 0, amount: 4 },
  ]));
  push("c06-free-only-same-amount", "core", S([
    { kind: "jointFree", amount: 2 }, { kind: "jointFree", amount: 2 }, { kind: "jointFree", amount: 2 },
  ]));
  push("c07-free-multi-mixed", "core", S([
    { kind: "jointFree", amount: 1 }, { kind: "jointFree", amount: 1 }, { kind: "jointFree", amount: 5 },
  ]));
  push("c08-held-mix", "core", S([
    { kind: "jointStrong", g: 0, cell: 0, amount: 5 }, { kind: "jointHeld", g: 1, cell: 1, amount: 7 }, { kind: "individual", amount: 2 },
  ]));
  push("c09-held-only-joint", "core", S([
    { kind: "jointHeld", g: 0, cell: 0, amount: 6 },
  ]));
  push("c10-zero-vs-positive", "core", S([
    { kind: "jointZero", g: 0, cell: 0, amount: 0 }, { kind: "jointStrong", g: 0, cell: 0, amount: 3 },
  ]));
  push("c11-zero-missing-held-mix", "core", S([
    { kind: "jointZero", g: 0, cell: 0, amount: 0 }, { kind: "jointMissing", g: 1, cell: 1, amount: 0 },
    { kind: "jointHeld", g: 2, cell: 2, amount: 6 }, { kind: "individualZero", amount: 0 }, { kind: "individualMissing", amount: 0 },
  ]));
  push("c12-conflict-candidate", "core", S([
    { kind: "jointConflict", g: 0, g2: 0, cell: 0, amount: 4 }, { kind: "jointConflict", g: 1, g2: 1, cell: 1, amount: 6 },
  ]));
  push("c13-weak-name-only", "core", S([{ kind: "jointWeak", amount: 3 }, { kind: "jointWeak", amount: 3 }]));
  push("c14-mixed-all", "core", S([
    { kind: "jointStrong", g: 0, cell: 0, amount: 2 }, { kind: "jointConflict", g: 2, g2: 0, cell: 1, amount: 4 },
    { kind: "jointFree", amount: 4 }, { kind: "individual", amount: 1 }, { kind: "jointZero", g: 3, cell: 2, amount: 0 },
  ]));
  push("c15-unsafe-integer", "unsafe", { rows: [] });
  corpus[corpus.length - 1].extracted = unsafeIntegerExtracted();
  corpus.push({ id: "c16-infeasible", family: "infeasible", extracted: infeasibleExtracted() });
  corpus.push({ id: "c17-collision-dupkey-conflict", family: "collision", extracted: collisionCases()[0].extracted });
  corpus.push({ id: "c18-collision-dupname", family: "collision", extracted: collisionCases()[1].extracted });
  push("c19-single-unit-zero", "core", S([{ kind: "jointZero", g: 0, cell: 0, amount: 0 }]));
  push("c20-one-free-row", "core", S([{ kind: "jointFree", amount: 2 }]));
  return corpus;
}
