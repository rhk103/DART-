/**
 * D-03 v2.2.7 T3 RC1-B 평가 — 실행 게이트 vs 정확성 판정 요약 (교정판)
 *
 * 기반:
 *  - 설계 패키지 03-t3-rc1a-compatibility-review.md §4 (`EXT-AUDIT-004`
 *    ReviewGateSummary · 결정 규칙 우선순위 1~9)
 *  - 외부 기술감사 v8.18 §8 — 필수 목표 단언 ID 집합 완전성
 *  - 외부 독립 기술감사 v8.20 §9~10 — EXT-V226-10·11·12·13 및 TG-01~15
 *    (V227-E 교정)
 *
 * 교정 원칙(v2.2.7, 승인 #172659):
 *  - 정식 수락의 권위는 **사전 동결 맵(assertionMap)** 에만 둔다.
 *    실행 레코드는 관측·판정값(observed/passed/evidence)만 제출한다.
 *  - `expectationType`·`scored`·`isTarget`·`groupId` 의 권위는 동결 맵이며,
 *    실행 레코드가 같은 필드를 제출하면 **일치 여부만 검사**한다. 불일치는 INVALID.
 *  - 미등록 expectationType 은 맵에서 거부(ASSERTION_MAP_INVALID), 실행 레코드에서는
 *    동결 맵 값과의 불일치(INVALID)로 처리한다. 채점 가능 유형으로 자동 변환하지 않는다.
 *  - `baselineMatch` 는 `typeof === "boolean"` 이고 `true` 일 때만 정식 수락 근거다.
 *    비불리언/누락 → INCOMPLETE(BASELINE_EVIDENCE_MISSING, 게이트 3),
 *    명시적 false → INCOMPLETE(NOT_EXECUTED + <baselineReason>).
 *  - `requiredTargetAssertionIds` 는 중복 금지, 대상 집합의 무단 축소 금지
 *    (축소는 `targetSubsetDeclaration:{declared:true, rationale}` 가 있을 때만 허용).
 *  - `invalidCount` 는 음수·소수·비수치 타입을 엄격 거부(GATE_INPUT_INVALID, 게이트 2).
 *  - collection-only(`collectionOnly`·`noGate`·`mode`) 명시 플래그가 서로 충돌하면
 *    GATE_INPUT_INVALID 로 거부한다.
 *  - 실행 게이트(executionGate 0..3)와 업무 정확도(accuracyVerdict)는 분리 유지.
 *  - HELD(POLICY_PENDING/INSUFFICIENT_EVIDENCE) 100% 는 INCOMPLETE.
 *  - `--no-gate`(collectionOnly)는 실행 게이트가 0이어도 PASS 불가.
 *  - 프로세스 종료 성공만으로 PASS 를 만들지 않는다.
 *
 * 입력 계약(입력 객체):
 * {
 *   assertions: Array<AssertionRecord>,   // 236 §3.5 AtomicAssertionEvidence 형태
 *   assertionMap: AssertionMap,           // 236 §6 + 03 부록 requiredGroups (필수)
 *   invalidCount?: number,                // 또는 invalid: string[] (배열이면 길이)
 *   baselineMatch: boolean,               // 정식 수락에는 true 필수
 *   baselineReason?: string,              // false 일 때 사유(기본 "BASELINE_MISMATCH")
 *   collectionOnly?: boolean,             // --no-gate 로 실행됨
 *   noGate?: boolean,                     // 동의어(충돌 검사 대상)
 *   mode?: "gate" | "collection-only",    // 동의어(충돌 검사 대상)
 *   gateExitCode?: number,                // 236 summary.gateExitCode (교차 확인용)
 * }
 *
 * AssertionRecord 는 `assertionId` 필수, 선택 `groupId`·`isTargetAssertion`(또는
 * `isTarget`)·`expectationType`·`scored`·`passed`. 선택 필드를 제출하면 동결 맵의
 * 권위 값과 같아야 한다. 제출하지 않으면 동결 맵 값을 그대로 쓴다.
 */

export const HELD_EXPECTATION_TYPES = [
  "POLICY_PENDING",
  "INSUFFICIENT_EVIDENCE",
];

export const SCORED_EXPECTATION_TYPES = [
  "PRECOMMITTED",
  "INDEPENDENT_RECONCILIATION",
];

/** 동결 맵에서 허용하는 기대 유형 → 채점 지위(HELD/SCORED) 동결 레지스트리 */
export const EXPECTATION_TYPE_REGISTRY = Object.freeze({
  POLICY_PENDING: "HELD",
  INSUFFICIENT_EVIDENCE: "HELD",
  PRECOMMITTED: "SCORED",
  INDEPENDENT_RECONCILIATION: "SCORED",
});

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

function isRegisteredExpectationType(value) {
  return (
    typeof value === "string" &&
    Object.prototype.hasOwnProperty.call(EXPECTATION_TYPE_REGISTRY, value)
  );
}

function scoredForExpectationType(expectationType) {
  return EXPECTATION_TYPE_REGISTRY[expectationType] === "SCORED";
}

/* ------------------------------------------------------------------ *
 * 동결 맵 정규화 — 단언 계약의 권위
 * ------------------------------------------------------------------ */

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

    if (!isRegisteredExpectationType(entry.expectationType)) {
      throw gateInputError(
        "ASSERTION_MAP_INVALID",
        `expectationType:${entry.assertionId}`
      );
    }

    if (
      entry.isTarget !== undefined &&
      typeof entry.isTarget !== "boolean"
    ) {
      throw gateInputError("ASSERTION_MAP_INVALID", `isTarget:${entry.assertionId}`);
    }
    if (
      entry.isTargetAssertion !== undefined &&
      typeof entry.isTargetAssertion !== "boolean"
    ) {
      throw gateInputError(
        "ASSERTION_MAP_INVALID",
        `isTargetAssertion:${entry.assertionId}`
      );
    }
    if (
      entry.isTarget !== undefined &&
      entry.isTargetAssertion !== undefined &&
      entry.isTarget !== entry.isTargetAssertion
    ) {
      throw gateInputError("ASSERTION_MAP_INVALID", `isTargetConflict:${entry.assertionId}`);
    }

    if (
      entry.groupId !== undefined &&
      (typeof entry.groupId !== "string" || entry.groupId.length === 0)
    ) {
      throw gateInputError("ASSERTION_MAP_INVALID", `groupId:${entry.assertionId}`);
    }

    const expectationType = entry.expectationType;
    const scored = scoredForExpectationType(expectationType);

    if (entry.scored !== undefined) {
      if (typeof entry.scored !== "boolean" || entry.scored !== scored) {
        throw gateInputError("ASSERTION_MAP_INVALID", `scored:${entry.assertionId}`);
      }
    }

    const isTarget =
      entry.isTarget === true || entry.isTargetAssertion === true;
    const groupId =
      typeof entry.groupId === "string" && entry.groupId.length > 0
        ? entry.groupId
        : null;

    mapById.set(entry.assertionId, {
      ...entry,
      isTarget,
      groupId,
      expectationType,
      scored,
    });
    if (isTarget) derivedTargetIds.push(entry.assertionId);
  }

  let expectedTargetIds = derivedTargetIds;
  if (assertionMap.requiredTargetAssertionIds !== undefined) {
    if (!Array.isArray(assertionMap.requiredTargetAssertionIds)) {
      throw gateInputError("ASSERTION_MAP_INVALID", "requiredTargetAssertionIds");
    }
    const unique = [];
    const seen = new Set();
    for (const id of assertionMap.requiredTargetAssertionIds) {
      if (typeof id !== "string" || id.length === 0) {
        throw gateInputError("ASSERTION_MAP_INVALID", "requiredTargetAssertionIds");
      }
      if (seen.has(id)) {
        throw gateInputError(
          "ASSERTION_MAP_INVALID",
          `requiredTargetAssertionIds_duplicate:${id}`
        );
      }
      const entry = mapById.get(id);
      if (!entry || !entry.isTarget) {
        throw gateInputError("ASSERTION_MAP_INVALID", `requiredTargetAssertionIds:${id}`);
      }
      seen.add(id);
      unique.push(id);
    }

    const omittedTargetIds = derivedTargetIds.filter((id) => !seen.has(id));
    if (omittedTargetIds.length > 0) {
      const declaration = assertionMap.targetSubsetDeclaration;
      const declaredSubset =
        isObject(declaration) &&
        declaration.declared === true &&
        typeof declaration.rationale === "string" &&
        declaration.rationale.trim().length > 0;
      if (!declaredSubset) {
        throw gateInputError(
          "ASSERTION_MAP_INVALID",
          `requiredTargetAssertionIds_shrink:${omittedTargetIds.join(",")}`
        );
      }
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

/* ------------------------------------------------------------------ *
 * 실행 레코드 정규화 — 권위 충돌 검사
 * ------------------------------------------------------------------ */

function normalizeExecutedAssertions(assertions, mapById) {
  if (!Array.isArray(assertions)) {
    throw gateInputError("ASSERTIONS_NOT_ARRAY");
  }

  const records = [];
  const idCounts = new Map();
  const recordConflicts = [];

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

    if (mapEntry !== null) {
      const conflicts = [];

      if (raw.expectationType !== undefined) {
        if (raw.expectationType !== mapEntry.expectationType) {
          conflicts.push({
            field: "expectationType",
            mapValue: mapEntry.expectationType,
            recordValue: raw.expectationType,
          });
        }
      }

      if (raw.isTargetAssertion !== undefined) {
        if (
          typeof raw.isTargetAssertion !== "boolean" ||
          raw.isTargetAssertion !== mapEntry.isTarget
        ) {
          conflicts.push({
            field: "isTargetAssertion",
            mapValue: mapEntry.isTarget,
            recordValue: raw.isTargetAssertion,
          });
        }
      }

      if (raw.isTarget !== undefined) {
        if (typeof raw.isTarget !== "boolean" || raw.isTarget !== mapEntry.isTarget) {
          conflicts.push({
            field: "isTarget",
            mapValue: mapEntry.isTarget,
            recordValue: raw.isTarget,
          });
        }
      }

      if (raw.groupId !== undefined) {
        const recordGroupId = typeof raw.groupId === "string" ? raw.groupId : null;
        if (recordGroupId !== mapEntry.groupId) {
          conflicts.push({
            field: "groupId",
            mapValue: mapEntry.groupId,
            recordValue: raw.groupId,
          });
        }
      }

      if (raw.scored !== undefined) {
        if (typeof raw.scored !== "boolean" || raw.scored !== mapEntry.scored) {
          conflicts.push({
            field: "scored",
            mapValue: mapEntry.scored,
            recordValue: raw.scored,
          });
        }
      }

      if (conflicts.length > 0) {
        recordConflicts.push({ assertionId: raw.assertionId, conflicts });
      }

      const isTarget = mapEntry.isTarget;
      const groupId = mapEntry.groupId;
      const expectationType = mapEntry.expectationType;
      const scored = mapEntry.scored;
      const held = !scored;
      const passed = scored ? raw.passed === true : null;

      records.push({
        assertionId: raw.assertionId,
        groupId,
        isTarget,
        inMap: true,
        mapIsTarget: mapEntry.isTarget,
        expectationType,
        scored,
        held,
        passed,
      });
      continue;
    }

    // 미등록(unknown) assertionId — 커버리지 위반으로 이미 검출된다.
    // 동결 맵이 없는 레코드는 맵 권위 비교 대상이 없으므로 기존 파생을 유지한다.
    const isTarget =
      typeof raw.isTargetAssertion === "boolean"
        ? raw.isTargetAssertion
        : typeof raw.isTarget === "boolean"
          ? raw.isTarget
          : false;

    const expectationType =
      typeof raw.expectationType === "string" ? raw.expectationType : null;

    const heldByType =
      expectationType !== null && HELD_EXPECTATION_TYPES.includes(expectationType);

    const scored = heldByType
      ? false
      : typeof raw.scored === "boolean"
        ? raw.scored
        : true;

    const held = heldByType || scored === false;
    const passed = scored ? raw.passed === true : null;

    const groupId = typeof raw.groupId === "string" ? raw.groupId : null;

    records.push({
      assertionId: raw.assertionId,
      groupId,
      isTarget,
      inMap: false,
      mapIsTarget: false,
      expectationType,
      scored,
      held,
      passed,
    });
  }

  return { records, idCounts, recordConflicts };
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

/* ------------------------------------------------------------------ *
 * 입력 검증 — strict
 * ------------------------------------------------------------------ */

function normalizeInvalidCount(input) {
  let raw;
  if (input.invalidCount !== undefined) raw = input.invalidCount;
  else if (input.invalid !== undefined) raw = input.invalid;
  else if (input.summary !== undefined && input.summary !== null) {
    if (!isObject(input.summary)) {
      throw gateInputError("GATE_INPUT_INVALID", "summary");
    }
    raw = input.summary.invalid;
  } else {
    raw = undefined;
  }

  if (raw === undefined) return 0;

  if (Array.isArray(raw)) {
    return raw.length;
  }

  if (
    typeof raw !== "number" ||
    !Number.isFinite(raw) ||
    !Number.isInteger(raw) ||
    raw < 0 ||
    Object.is(raw, -0)
  ) {
    throw gateInputError("GATE_INPUT_INVALID", "invalidCount");
  }

  return raw;
}

function normalizeCollectionOnly(input) {
  const explicit = [];

  if (input.collectionOnly !== undefined) {
    if (typeof input.collectionOnly !== "boolean") {
      throw gateInputError("GATE_INPUT_INVALID", "collectionOnly");
    }
    explicit.push(["collectionOnly", input.collectionOnly]);
  }

  if (input.noGate !== undefined) {
    if (typeof input.noGate !== "boolean") {
      throw gateInputError("GATE_INPUT_INVALID", "noGate");
    }
    explicit.push(["noGate", input.noGate]);
  }

  if (input.mode !== undefined) {
    if (input.mode !== "gate" && input.mode !== "collection-only") {
      throw gateInputError("GATE_INPUT_INVALID", "mode");
    }
    explicit.push(["mode", input.mode === "collection-only"]);
  }

  if (explicit.length === 0) return false;

  const first = explicit[0][1];
  for (let i = 1; i < explicit.length; i++) {
    if (explicit[i][1] !== first) {
      throw gateInputError(
        "GATE_INPUT_INVALID",
        `collectionOnlyConflict:${explicit.map(([k, v]) => `${k}=${v}`).join(",")}`
      );
    }
  }

  return first;
}

/* ------------------------------------------------------------------ *
 * 요약
 * ------------------------------------------------------------------ */

export function summarizeReviewGate(input) {
  if (!isObject(input)) {
    throw gateInputError("GATE_INPUT_INVALID");
  }

  const { mapById, expectedTargetIds, requiredGroups } =
    normalizeAssertionMap(input.assertionMap);
  const { records, idCounts, recordConflicts } = normalizeExecutedAssertions(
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

  const invalidCount = normalizeInvalidCount(input);
  const collectionOnly = normalizeCollectionOnly(input);

  const providedGateExitCode =
    typeof input.gateExitCode === "number"
      ? input.gateExitCode
      : typeof input.summary?.gateExitCode === "number"
        ? input.summary.gateExitCode
        : null;

  const baselineMissing = typeof input.baselineMatch !== "boolean";
  const baselineFalse = input.baselineMatch === false;
  const baselineMatch = !baselineMissing && !baselineFalse;
  const baselineReason =
    typeof input.baselineReason === "string" && input.baselineReason.length > 0
      ? input.baselineReason
      : "BASELINE_MISMATCH";

  const conflictCount = recordConflicts.length;
  const conflictHasExpectationType = recordConflicts.some((entry) =>
    entry.conflicts.some((c) => c.field === "expectationType")
  );

  const provisionalGate = !baselineMatch
    ? 3
    : invalidCount > 0 || conflictCount > 0
      ? 2
      : failedTargetCount > 0
        ? 1
        : ancillaryFailCount > 0
          ? 1
          : 0;

  const gateExitCodeMismatch =
    providedGateExitCode !== null && providedGateExitCode !== provisionalGate;
  const effectiveInvalidCount =
    invalidCount + conflictCount + (gateExitCodeMismatch ? 1 : 0);

  const reasons = [];
  let executionGate;
  let accuracyVerdict;

  if (baselineMissing) {
    executionGate = 3;
    accuracyVerdict = "INCOMPLETE";
    reasons.push("BASELINE_EVIDENCE_MISSING");
    if (gateExitCodeMismatch) reasons.push("GATE_EXIT_CODE_MISMATCH");
  } else if (baselineFalse) {
    executionGate = 3;
    accuracyVerdict = "INCOMPLETE";
    reasons.push("NOT_EXECUTED", baselineReason);
    if (gateExitCodeMismatch) reasons.push("GATE_EXIT_CODE_MISMATCH");
  } else if (effectiveInvalidCount > 0) {
    executionGate = 2;
    accuracyVerdict = "BLOCK";
    reasons.push("INVALID_PRESENT");
    if (conflictCount > 0) {
      if (conflictHasExpectationType) reasons.push("EXPECTATION_TYPE_CONFLICT");
      reasons.push("RECORD_AUTHORITY_CONFLICT");
    }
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
    conflictCount === 0 &&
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
    invalidCountInput: invalidCount,
    recordConflictCount: conflictCount,
    recordConflicts,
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
    baselineEvidenceMissing: baselineMissing,
    gateExitCodeProvided: providedGateExitCode,
    gateExitCodeMismatch,
  };
}

/**
 * 236 R2 §3.4 러너 결과 JSON(`{ assertions, summary, baselineMatch, mode, … }`)을
 * 그대로 넘겨 요약하는 편의 래퍼. 결과 JSON 키와 입력 옵션을 오해 없이 1:1 매핑한다.
 *
 * 유의: `collectionOnly`·`noGate`·`mode` 는 결과 JSON 에 있으면 그대로 넘겨
 * 서로 충돌할 때 summarizeReviewGate 가 GATE_INPUT_INVALID 로 거부하게 한다.
 * `baselineMatch` 는 결과 JSON 에 없으면 options 로 넘어가며, 옵션에도 없으면
 * undefined(=증거 없음 → BASELINE_EVIDENCE_MISSING)이다.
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
        : options.collectionOnly,
    noGate:
      runResult.noGate !== undefined ? runResult.noGate : options.noGate,
    mode: runResult.mode !== undefined ? runResult.mode : options.mode,
    gateExitCode:
      runResult.gateExitCode !== undefined
        ? runResult.gateExitCode
        : runResult.summary?.gateExitCode,
  });
}
