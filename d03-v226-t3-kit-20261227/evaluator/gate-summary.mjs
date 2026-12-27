/**
 * D-03 v2.2.6 T3 RC1-B 평가 — 실행 게이트 vs 정확성 판정 요약
 *
 * 기반:
 *  - 설계 패키지 03-t3-rc1a-compatibility-review.md §4 (`EXT-AUDIT-004`
 *    ReviewGateSummary · 결정 규칙 우선순위 1~9)
 *  - 외부 기술감사 v8.18 §8 — 필수 그룹 완전성에 더해 **필수 목표 단언 ID 집합
 *    완전성**: missingRequiredAssertionIds · duplicateAssertionIds ·
 *    unknownAssertionIds · executedTargetCount === expectedTargetCount
 *
 * 핵심 원칙: 프로세스 종료 성공만으로 PASS 를 만들지 않는다.
 *  - 실행 게이트(executionGate 0..3)와 업무 정확도(accuracyVerdict)를 분리
 *  - HELD(POLICY_PENDING/INSUFFICIENT_EVIDENCE) 100% 는 INCOMPLETE
 *  - `--no-gate`(collectionOnly)는 실행 게이트가 0이어도 PASS 불가
 *  - 사전 동결 `assertion-map.json` 을 기준으로 필수 목표 단언 ID 누락·중복·
 *    미등록(unknown)을 검사한다.
 *
 * 입력 계약(입력 객체):
 * {
 *   assertions: Array<AssertionRecord>,   // 236 §3.5 AtomicAssertionEvidence 형태
 *   assertionMap: AssertionMap,           // 236 §6 + 03 부록 requiredGroups
 *   invalidCount?: number,                // 또는 invalid: Array
 *   baselineMatch?: boolean,              // false 면 기준선 불일치·미실행(게이트 3)
 *   baselineReason?: string,              // 기본 "BASELINE_SHA_MISMATCH"
 *   collectionOnly?: boolean,             // --no-gate 로 실행됨
 *   gateExitCode?: number,                // 236 summary.gateExitCode (교차 확인용)
 * }
 *
 * AssertionRecord 는 `assertionId`, 선택 `groupId`·`isTargetAssertion`(또는
 * `isTarget`)·`expectationType`·`scored`·`passed` 를 쓴다. `scored` 가 없으면
 * expectationType 이 POLICY_PENDING/INSUFFICIENT_EVIDENCE 일 때 false,
 * 그 외 true 로 본다.
 */

export const HELD_EXPECTATION_TYPES = [
  "POLICY_PENDING",
  "INSUFFICIENT_EVIDENCE",
];

export const SCORED_EXPECTATION_TYPES = [
  "PRECOMMITTED",
  "INDEPENDENT_RECONCILIATION",
];

const GATE_EXIT_INVALID = 2;

function gateInputError(code, detail) {
  const error = new Error(detail === undefined ? code : `${code}:${detail}`);
  error.code = code;
  error.gateExitCode = GATE_EXIT_INVALID;
  if (detail !== undefined) error.detail = detail;
  return error;
}

function isObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function normalizeAssertionMap(assertionMap) {
  if (!isObject(assertionMap) || !Array.isArray(assertionMap.assertions)) {
    throw gateInputError("ASSERTION_MAP_MISSING");
  }

  const mapById = new Map();
  const derivedTargetIds = [];

  for (let i = 0; i < assertionMap.assertions.length; i++) {
    const entry = assertionMap.assertions[i];
    if (
      !isObject(entry) ||
      typeof entry.assertionId !== "string" ||
      entry.assertionId.length === 0
    ) {
      throw gateInputError("ASSERTION_MAP_INVALID", `assertions[${i}]`);
    }
    if (mapById.has(entry.assertionId)) {
      throw gateInputError("ASSERTION_MAP_INVALID", `duplicate:${entry.assertionId}`);
    }

    const isTarget =
      entry.isTarget === true || entry.isTargetAssertion === true;
    mapById.set(entry.assertionId, { ...entry, isTarget });
    if (isTarget) derivedTargetIds.push(entry.assertionId);
  }

  let expectedTargetIds = derivedTargetIds;
  if (Array.isArray(assertionMap.requiredTargetAssertionIds)) {
    const unique = [];
    const seen = new Set();
    for (const id of assertionMap.requiredTargetAssertionIds) {
      if (typeof id !== "string" || id.length === 0) {
        throw gateInputError("ASSERTION_MAP_INVALID", "requiredTargetAssertionIds");
      }
      if (seen.has(id)) continue;
      const entry = mapById.get(id);
      if (!entry || !entry.isTarget) {
        throw gateInputError("ASSERTION_MAP_INVALID", `requiredTargetAssertionIds:${id}`);
      }
      seen.add(id);
      unique.push(id);
    }
    expectedTargetIds = unique;
  }

  const requiredGroups = [];
  const pushGroup = (groupId) => {
    if (typeof groupId !== "string" || groupId.length === 0) {
      throw gateInputError("ASSERTION_MAP_INVALID", "requiredGroups");
    }
    if (!requiredGroups.includes(groupId)) requiredGroups.push(groupId);
  };

  if (Array.isArray(assertionMap.requiredGroups)) {
    for (const group of assertionMap.requiredGroups) {
      if (typeof group === "string") pushGroup(group);
      else if (isObject(group) && typeof group.groupId === "string") pushGroup(group.groupId);
      else throw gateInputError("ASSERTION_MAP_INVALID", "requiredGroups");
    }
  } else if (Array.isArray(assertionMap.groups)) {
    for (const group of assertionMap.groups) {
      if (!isObject(group) || typeof group.groupId !== "string") {
        throw gateInputError("ASSERTION_MAP_INVALID", "groups");
      }
      if (group.required === false) continue;
      pushGroup(group.groupId);
    }
  } else {
    for (const id of expectedTargetIds) {
      const groupId = mapById.get(id).groupId;
      if (typeof groupId === "string" && groupId.length > 0) pushGroup(groupId);
    }
  }

  return { mapById, expectedTargetIds, requiredGroups };
}

function normalizeExecutedAssertions(assertions, mapById) {
  if (!Array.isArray(assertions)) {
    throw gateInputError("ASSERTIONS_NOT_ARRAY");
  }

  const records = [];
  const idCounts = new Map();

  for (let i = 0; i < assertions.length; i++) {
    const raw = assertions[i];
    if (
      !isObject(raw) ||
      typeof raw.assertionId !== "string" ||
      raw.assertionId.length === 0
    ) {
      throw gateInputError("ASSERTION_RECORD_INVALID", `assertions[${i}]`);
    }

    idCounts.set(raw.assertionId, (idCounts.get(raw.assertionId) ?? 0) + 1);

    const mapEntry = mapById.get(raw.assertionId) ?? null;

    const isTarget =
      typeof raw.isTargetAssertion === "boolean"
        ? raw.isTargetAssertion
        : typeof raw.isTarget === "boolean"
          ? raw.isTarget
          : mapEntry !== null
            ? mapEntry.isTarget
            : false;

    const expectationType =
      typeof raw.expectationType === "string"
        ? raw.expectationType
        : typeof mapEntry?.expectationType === "string"
          ? mapEntry.expectationType
          : null;

    const heldByType =
      expectationType !== null &&
      HELD_EXPECTATION_TYPES.includes(expectationType);

    const scored = heldByType
      ? false
      : typeof raw.scored === "boolean"
        ? raw.scored
        : true;

    const held = heldByType || scored === false;
    const passed = scored ? raw.passed === true : null;

    const groupId =
      typeof raw.groupId === "string"
        ? raw.groupId
        : typeof mapEntry?.groupId === "string"
          ? mapEntry.groupId
          : null;

    records.push({
      assertionId: raw.assertionId,
      groupId,
      isTarget,
      inMap: mapEntry !== null,
      mapIsTarget: mapEntry !== null ? mapEntry.isTarget : false,
      expectationType,
      scored,
      held,
      passed,
    });
  }

  return { records, idCounts };
}

export function checkTargetCoverage(assertions, assertionMap) {
  const { mapById, expectedTargetIds, requiredGroups } =
    normalizeAssertionMap(assertionMap);
  const { records, idCounts } = normalizeExecutedAssertions(assertions, mapById);

  const duplicateAssertionIds = [...idCounts.entries()]
    .filter(([, count]) => count > 1)
    .map(([id]) => id)
    .sort();

  const unknownAssertionIds = [
    ...new Set(
      records
        .filter((record) => !record.inMap)
        .map((record) => record.assertionId)
    ),
  ].sort();

  const targetIdSet = new Set(
    records.filter((record) => record.isTarget).map((record) => record.assertionId)
  );

  const executedRequiredTargetIds = expectedTargetIds.filter(
    (id) => targetIdSet.has(id) && mapById.get(id).isTarget === true
  );

  const requiredTargetSet = new Set(expectedTargetIds);
  const missingRequiredAssertionIds = expectedTargetIds
    .filter((id) => !targetIdSet.has(id))
    .sort();

  const executedGroups = new Set();
  for (const record of records) {
    if (!record.isTarget) continue;
    if (record.groupId !== null) executedGroups.add(record.groupId);
    else if (record.inMap && typeof mapById.get(record.assertionId).groupId === "string") {
      executedGroups.add(mapById.get(record.assertionId).groupId);
    }
  }

  const missingRequiredGroups = requiredGroups.filter(
    (groupId) => !executedGroups.has(groupId)
  );

  const expectedTargetCount = requiredTargetSet.size;
  const executedTargetCount = executedRequiredTargetIds.length;

  const completeTargetCoverage =
    missingRequiredAssertionIds.length === 0 &&
    duplicateAssertionIds.length === 0 &&
    unknownAssertionIds.length === 0 &&
    executedTargetCount === expectedTargetCount;

  return {
    expectedTargetCount,
    executedTargetCount,
    missingRequiredAssertionIds,
    duplicateAssertionIds,
    unknownAssertionIds,
    completeTargetCoverage,
    requiredGroups,
    executedGroups: [...executedGroups].sort(),
    missingRequiredGroups,
  };
}

function normalizeInputCount(value, fallback = 0) {
  if (typeof value === "number" && Number.isFinite(value) && value >= 0) {
    return Math.trunc(value);
  }
  if (Array.isArray(value)) return value.length;
  return fallback;
}

export function summarizeReviewGate(input) {
  if (!isObject(input)) {
    throw gateInputError("GATE_INPUT_INVALID");
  }

  const { mapById, expectedTargetIds, requiredGroups } =
    normalizeAssertionMap(input.assertionMap);
  const { records, idCounts } = normalizeExecutedAssertions(
    input.assertions ?? [],
    mapById
  );

  const duplicateAssertionIds = [...idCounts.entries()]
    .filter(([, count]) => count > 1)
    .map(([id]) => id)
    .sort();

  const unknownAssertionIds = [
    ...new Set(
      records
        .filter((record) => !record.inMap)
        .map((record) => record.assertionId)
    ),
  ].sort();

  const targetRecords = records.filter((record) => record.isTarget);

  const totalTargetCount = new Set(
    targetRecords.map((record) => record.assertionId)
  ).size;

  const scoredTargetRecords = targetRecords.filter((record) => record.scored);
  const scoredTargetCount = scoredTargetRecords.length;
  const failedTargetCount = scoredTargetRecords.filter(
    (record) => record.passed === false
  ).length;
  const heldTargetCount = targetRecords.filter((record) => record.held).length;

  const ancillaryFailCount = records.filter(
    (record) => !record.isTarget && record.scored && record.passed === false
  ).length;

  const targetIdSet = new Set(targetRecords.map((record) => record.assertionId));
  const executedRequiredTargetIds = expectedTargetIds.filter(
    (id) => targetIdSet.has(id) && mapById.get(id).isTarget === true
  );
  const missingRequiredAssertionIds = expectedTargetIds
    .filter((id) => !targetIdSet.has(id))
    .sort();

  const executedGroups = new Set();
  for (const record of targetRecords) {
    if (record.groupId !== null) executedGroups.add(record.groupId);
    else if (record.inMap) {
      const mappedGroupId = mapById.get(record.assertionId).groupId;
      if (typeof mappedGroupId === "string") executedGroups.add(mappedGroupId);
    }
  }
  const missingRequiredGroups = requiredGroups.filter(
    (groupId) => !executedGroups.has(groupId)
  );

  const expectedTargetCount = expectedTargetIds.length;
  const executedTargetCount = executedRequiredTargetIds.length;
  const completeTargetCoverage =
    missingRequiredAssertionIds.length === 0 &&
    duplicateAssertionIds.length === 0 &&
    unknownAssertionIds.length === 0 &&
    executedTargetCount === expectedTargetCount;

  const invalidCount = normalizeInputCount(
    input.invalidCount !== undefined ? input.invalidCount : input.invalid,
    normalizeInputCount(input.summary?.invalid, 0)
  );

  const providedGateExitCode =
    typeof input.gateExitCode === "number"
      ? input.gateExitCode
      : typeof input.summary?.gateExitCode === "number"
        ? input.summary.gateExitCode
        : null;

  const baselineMatch = input.baselineMatch !== false;
  const baselineReason =
    typeof input.baselineReason === "string" && input.baselineReason.length > 0
      ? input.baselineReason
      : "BASELINE_SHA_MISMATCH";

  const collectionOnly =
    input.collectionOnly === true ||
    input.noGate === true ||
    input.mode === "collection-only";

  const provisionalGate = !baselineMatch
    ? 3
    : invalidCount > 0
      ? 2
      : failedTargetCount > 0
        ? 1
        : ancillaryFailCount > 0
          ? 1
          : 0;

  const gateExitCodeMismatch =
    providedGateExitCode !== null && providedGateExitCode !== provisionalGate;
  const effectiveInvalidCount = invalidCount + (gateExitCodeMismatch ? 1 : 0);

  const reasons = [];
  let executionGate;
  let accuracyVerdict;

  if (!baselineMatch) {
    executionGate = 3;
    accuracyVerdict = "INCOMPLETE";
    reasons.push("NOT_EXECUTED", baselineReason);
    if (gateExitCodeMismatch) reasons.push("GATE_EXIT_CODE_MISMATCH");
  } else if (effectiveInvalidCount > 0) {
    executionGate = 2;
    accuracyVerdict = "BLOCK";
    reasons.push("INVALID_PRESENT");
    if (gateExitCodeMismatch) reasons.push("GATE_EXIT_CODE_MISMATCH");
  } else if (failedTargetCount > 0) {
    executionGate = 1;
    accuracyVerdict = "BLOCK";
    reasons.push("TARGET_FAILED");
  } else {
    executionGate = ancillaryFailCount > 0 ? 1 : 0;

    if (collectionOnly) {
      accuracyVerdict = "INCOMPLETE";
      reasons.push("COLLECTION_ONLY");
    } else if (totalTargetCount === 0 || scoredTargetCount === 0) {
      accuracyVerdict = "INCOMPLETE";
      reasons.push("NO_SCORED_TARGETS");
      if (heldTargetCount > 0) reasons.push("HELD_TARGETS_PENDING");
    } else if (missingRequiredGroups.length > 0) {
      accuracyVerdict = "INCOMPLETE";
      reasons.push("MISSING_REQUIRED_GROUPS");
    } else if (!completeTargetCoverage) {
      accuracyVerdict = "INCOMPLETE";
      if (missingRequiredAssertionIds.length > 0) {
        reasons.push("MISSING_REQUIRED_ASSERTION_IDS");
      }
      if (duplicateAssertionIds.length > 0) {
        reasons.push("DUPLICATE_ASSERTION_IDS");
      }
      if (unknownAssertionIds.length > 0) {
        reasons.push("UNKNOWN_ASSERTION_IDS");
      }
      if (executedTargetCount !== expectedTargetCount) {
        reasons.push("EXECUTED_TARGET_COUNT_MISMATCH");
      }
      if (reasons.length === 0) reasons.push("INCOMPLETE_TARGET_COVERAGE");
    } else if (heldTargetCount > 0) {
      accuracyVerdict = "INCOMPLETE";
      reasons.push("HELD_TARGETS_PENDING");
    } else if (ancillaryFailCount > 0) {
      accuracyVerdict = "INCOMPLETE";
      reasons.push("ANCILLARY_FAILED_ONLY");
    } else {
      accuracyVerdict = "PASS";
    }
  }

  const formalAcceptance =
    executionGate === 0 &&
    accuracyVerdict === "PASS" &&
    collectionOnly === false &&
    invalidCount === 0 &&
    failedTargetCount === 0 &&
    ancillaryFailCount === 0 &&
    heldTargetCount === 0 &&
    scoredTargetCount > 0 &&
    missingRequiredGroups.length === 0 &&
    completeTargetCoverage === true &&
    baselineMatch === true;

  return {
    executionGate,
    accuracyVerdict,

    scoredTargetCount,
    failedTargetCount,
    heldTargetCount,
    missingRequiredGroups: [...missingRequiredGroups],
    collectionOnly,

    totalTargetCount,
    invalidCount: effectiveInvalidCount,
    ancillaryFailCount,
    reasons,
    formalAcceptance,

    // v8.18 §8 — 원자 목표 단언 ID 집합 완전성
    expectedTargetCount,
    executedTargetCount,
    missingRequiredAssertionIds,
    duplicateAssertionIds,
    unknownAssertionIds,
    completeTargetCoverage,

    // 추적 보조
    requiredGroups: [...requiredGroups],
    executedGroups: [...executedGroups].sort(),
    baselineMatch,
    gateExitCodeProvided: providedGateExitCode,
    gateExitCodeMismatch,
  };
}

/**
 * 236 R2 §3.4 러너 결과 JSON(`{ assertions, summary, baselineMatch, mode, … }`)을
 * 그대로 넘겨 요약하는 편의 래퍼. 결과 JSON 키와 입력 옵션을 오해 없이 1:1 매핑한다.
 */
export function summarizeRunResult(runResult, assertionMap, options = {}) {
  if (!isObject(runResult)) {
    throw gateInputError("RUN_RESULT_INVALID");
  }
  return summarizeReviewGate({
    assertions: runResult.assertions ?? [],
    assertionMap,
    invalidCount:
      runResult.invalidCount !== undefined
        ? runResult.invalidCount
        : runResult.summary?.invalid,
    baselineMatch:
      runResult.baselineMatch !== undefined
        ? runResult.baselineMatch
        : options.baselineMatch,
    baselineReason:
      runResult.baselineReason !== undefined
        ? runResult.baselineReason
        : options.baselineReason,
    collectionOnly:
      runResult.collectionOnly !== undefined
        ? runResult.collectionOnly
        : runResult.mode === "collection-only"
          ? true
          : options.collectionOnly,
    gateExitCode:
      runResult.gateExitCode !== undefined
        ? runResult.gateExitCode
        : runResult.summary?.gateExitCode,
  });
}
