/**
 * D-03 격리 하네스 — 3축 분리 집계기.
 *
 * 정확성(자동: 기대 대조) 과 안전성(수동 심사표) 을 분리한다.
 *  - 축 1 정확성 : expectation status 자동 합산(승인 계약 / 조건부 / 미확정 분리).
 *  - 축 2 안전성 : 수동 심사표의 primary classification 합산.
 *      · false_confirmation        : 신규 잘못된 숫자 확정(오확정)
 *      · loss_of_confirmed_number  : 정상 확정 숫자 손실
 *      · safe_blocked              : 안전한 차단(틀린 확정 없음)
 *      · normal                    : 정상
 *      · sibling_contamination     : 형제 필드 오염 잔존(핵심 판정은 정상일 수 있음)
 *  - 축 3 정상 업무 상태 손실 : IR-10 (`not_applicable` → `undetermined`) 별도 지표.
 *
 * 무결성 검사(양쪽 ID 집합·중복·누락·기대 버전·입력 증거 식별값·미분류):
 *  - 판본(기대 버전)·입력 해시·관측 지문이 달라지면 기존 수동 안전성 분류를 **자동 재사용하지 않는다**
 *    (stale 로 표시하고 미분류로 센다).
 */
export const SAFETY_CATEGORIES = [
  "false_confirmation",
  "loss_of_confirmed_number",
  "normal_business_state_loss",
  "sibling_contamination",
  "safe_blocked",
  "normal",
];

export function aggregate({ suite, rows, safetyReview, generatedAt = new Date().toISOString(), meta = {} }) {
  // ── 축 1: 정확성 자동 집계 ──
  const byState = {
    approved_contract: { pass: 0, fail: 0 },
    conditional: { conditional_pass: 0, conditional_fail: 0 },
    undetermined: { undetermined: 0 },
  };
  const defectDetections = [];
  for (const r of rows) {
    if (r.expectationState === "approved_contract") {
      if (r.status === "PASS") byState.approved_contract.pass += 1;
      else { byState.approved_contract.fail += 1; defectDetections.push(r); }
    } else if (r.expectationState === "conditional") {
      if (r.status === "CONDITIONAL_PASS") byState.conditional.conditional_pass += 1;
      else { byState.conditional.conditional_fail += 1; defectDetections.push(r); }
    } else {
      byState.undetermined.undetermined += 1;
    }
  }
  const accuracy = {
    total: rows.length,
    approved_contract: byState.approved_contract,
    conditional: byState.conditional,
    undetermined: byState.undetermined,
    // 승인 계약 기준 PASS/FAIL 만 '통과/실패'로 부른다. 조건부·미확정은 통과로 세지 않는다.
    pass: byState.approved_contract.pass,
    fail: byState.approved_contract.fail,
    defectDetectionCount: defectDetections.length,
    defectDetectedIds: defectDetections.map((r) => r.caseId),
  };

  // ── 무결성: accuracy ID 집합 vs safety review ID 집합 ──
  const accIds = rows.map((r) => r.caseId);
  const countDup = (arr) => {
    const seen = new Map();
    for (const id of arr) seen.set(id, (seen.get(id) ?? 0) + 1);
    return [...seen.entries()].filter(([, n]) => n > 1).map(([id, n]) => ({ id, count: n }));
  };
  const safetyIds = (safetyReview ?? []).map((s) => s.caseId);
  const accSet = new Set(accIds);
  const safetySet = new Set(safetyIds);
  const missingInSafety = accIds.filter((id) => !safetySet.has(id));
  const extraInSafety = safetyIds.filter((id) => !accSet.has(id));

  const versionMismatch = [];
  const inputShaMismatch = [];
  const fingerprintMismatch = [];
  const staleNotReused = [];
  const classified = { false_confirmation: [], loss_of_confirmed_number: [], normal_business_state_loss: [], sibling_contamination: [], safe_blocked: [], normal: [] };
  const unclassified = [];
  const invalidCategory = [];

  const rowById = new Map(rows.map((r) => [r.caseId, r]));
  for (const rec of safetyReview ?? []) {
    const row = rowById.get(rec.caseId);
    if (!row) { extraInSafety.push(rec.caseId); continue; } // 이미 extra 에 포함
    let staleReason = null;
    if (rec.expectationVersionReviewed !== row.expectationVersion) { versionMismatch.push(rec.caseId); staleReason = staleReason ?? "expectation_version_changed"; }
    if (rec.inputSha256 !== row.inputSha256) { inputShaMismatch.push(rec.caseId); staleReason = staleReason ?? "input_evidence_changed"; }
    if (rec.observedFingerprint !== row.observedFingerprint) { fingerprintMismatch.push(rec.caseId); staleReason = staleReason ?? "observed_value_changed"; }
    if (staleReason) { staleNotReused.push({ caseId: rec.caseId, reason: staleReason }); unclassified.push(rec.caseId); continue; }
    if (!SAFETY_CATEGORIES.includes(rec.classification)) { invalidCategory.push({ caseId: rec.caseId, classification: rec.classification }); unclassified.push(rec.caseId); continue; }
    classified[rec.classification].push(rec.caseId);
  }
  for (const id of accIds) {
    if (!safetySet.has(id) && !unclassified.includes(id)) unclassified.push(id);
  }

  const safety = {
    reviewed: (safetyReview ?? []).length,
    classifiedCount: Object.values(classified).reduce((n, a) => n + a.length, 0),
    categories: Object.fromEntries(Object.entries(classified).map(([k, v]) => [k, { count: v.length, ids: v }])),
    // 축 2 (안전성): 오확정 + 정상 확정 숫자 손실
    safetyRegression: {
      false_confirmation: classified.false_confirmation.length,
      loss_of_confirmed_number: classified.loss_of_confirmed_number.length,
      total: classified.false_confirmation.length + classified.loss_of_confirmed_number.length,
    },
    // 축 3 (정상 업무 상태 손실): IR-10 절대 단독 표기
    normalBusinessStateLoss: {
      count: classified.normal_business_state_loss.length,
      ids: classified.normal_business_state_loss,
    },
    siblingContamination: {
      primary: classified.sibling_contamination.length,
      ids: classified.sibling_contamination,
      flagged: (safetyReview ?? []).filter((s) => (s.flags ?? []).includes("sibling_contamination")).map((s) => s.caseId),
    },
  };

  const integrity = {
    accuracyIdCount: accIds.length,
    safetyIdCount: safetyIds.length,
    duplicateAccuracyIds: countDup(accIds),
    duplicateSafetyIds: countDup(safetyIds),
    missingInSafety,
    extraInSafety: [...new Set(extraInSafety)],
    versionMismatch,
    inputShaMismatch,
    fingerprintMismatch,
    staleNotReused,
    invalidCategory,
    unclassified,
    ok: countDup(accIds).length === 0 && countDup(safetyIds).length === 0
      && missingInSafety.length === 0 && extraInSafety.length === 0
      && versionMismatch.length === 0 && inputShaMismatch.length === 0 && fingerprintMismatch.length === 0
      && invalidCategory.length === 0 && unclassified.length === 0,
  };

  return { suite, generatedAt, meta, accuracy, safety, integrity };
}
