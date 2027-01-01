/**
 * D-03 v2.2.6 T3 RC1-A 관측 — 공개 필드 원자 스냅샷 (보강판)
 *
 * 기반: 외부 기술감사 v8.16 §13.2 `observation/snapshot.mjs` 원문.
 * 보강(U-R4b, 03 호환성 검토 B-2·B-5):
 *  - 모든 오류에 `error.code` 와 `error.gateExitCode = 2` 부여
 *  - `snapshotPublicFields` 첫머리 `STRUCTURED_ROOT_MISSING` 보호
 *  - `arrayStates` 길이 단언 헬퍼(`evaluateArrayLength`·`findArrayState`·`assertArrayLength`)
 *  - 배열 형태 오류에 상세(`error.detail`) 부착
 *
 * 원문 계약 유지: `inspectField` 의 반환 키(actualKind·actual·fieldPresent·rawKind·
 * missingAt), 0 보존, null/undefined/키 미존재 구분, 64키 중 기존 14경로 + 대상자
 * 4필드 + subscribers 원소 관측. 전체 64/66키 재귀 관측은 `full-snapshot.mjs` 담당.
 */

export const GATE_EXIT_INVALID = 2;

function observationError(code, detail) {
  const error = new Error(code);
  error.code = code;
  error.gateExitCode = GATE_EXIT_INVALID;
  if (detail !== undefined) error.detail = detail;
  return error;
}

function isPathKey(key) {
  return (
    (typeof key === "string" && key.length > 0) ||
    (Number.isSafeInteger(key) && key >= 0)
  );
}

export function inspectField(root, path) {
  if (
    !Array.isArray(path) ||
    path.length === 0 ||
    path.some((key) => !isPathKey(key))
  ) {
    throw observationError("INVALID_FIELD_PATH", path);
  }

  let value = root;

  for (let index = 0; index < path.length; index++) {
    const key = path[index];

    if (
      value === null ||
      typeof value !== "object" ||
      !Object.hasOwn(value, key)
    ) {
      return {
        actualKind: "missing",
        actual: null,
        fieldPresent: false,
        rawKind: "missing",
        missingAt: index,
      };
    }

    value = value[key];
  }

  if (value === undefined) {
    return {
      actualKind: "missing",
      actual: null,
      fieldPresent: true,
      rawKind: "undefined",
    };
  }

  if (value === null) {
    return {
      actualKind: "null",
      actual: null,
      fieldPresent: true,
      rawKind: "null",
    };
  }

  if (typeof value === "number" && !Number.isFinite(value)) {
    throw observationError("NON_FINITE_OBSERVATION", path);
  }

  if (typeof value === "object") {
    throw observationError("NON_ATOMIC_OBSERVATION", path);
  }

  if (!["string", "number", "boolean"].includes(typeof value)) {
    throw observationError("UNSUPPORTED_OBSERVATION", path);
  }

  return {
    actualKind: "value",
    actual: value,
    fieldPresent: true,
    rawKind: typeof value,
  };
}

export function snapshotPublicFields(parsed) {
  if (
    parsed === null ||
    typeof parsed !== "object" ||
    !Object.hasOwn(parsed, "structured") ||
    parsed.structured === null ||
    typeof parsed.structured !== "object" ||
    Array.isArray(parsed.structured)
  ) {
    throw observationError("STRUCTURED_ROOT_MISSING");
  }

  const fields = [];

  const add = (fieldPath, path) => {
    fields.push({
      fieldPath,
      ...inspectField(parsed, path),
    });
  };

  const scalarKeys = [
    "issueRound",
    "exactIssuanceName",
    "fundingAmount",
    "foreignAmount",
    "currency",
    "exchangeRate",
    "issuePrice",
    "conversionPrice",
    "newShares",
    "recipientTableRejected",
  ];

  for (const key of scalarKeys) {
    add(`structured.${key}`, ["structured", key]);
  }

  const treasuryKeys = [
    "treasuryBondAcquisition",
    "treasuryBondSale",
  ];

  for (const objectKey of treasuryKeys) {
    for (const key of ["issueRound", "bondName"]) {
      add(
        `structured.${objectKey}.${key}`,
        ["structured", objectKey, key]
      );
    }
  }

  const structured = parsed.structured;
  const arrayStates = [];

  for (const key of [
    "recipientDetails",
    "subscribers",
  ]) {
    const present = Object.hasOwn(structured, key);
    const value = structured[key];

    if (!present || value === undefined || value === null) {
      arrayStates.push({
        fieldPath: `structured.${key}`,
        ...inspectField(parsed, ["structured", key]),
        length: null,
      });
      continue;
    }

    if (!Array.isArray(value)) {
      throw observationError("ARRAY_EXPECTED", key);
    }

    arrayStates.push({
      fieldPath: `structured.${key}`,
      actualKind: "value",
      fieldPresent: true,
      rawKind: "array",
      length: value.length,
    });

    for (let i = 0; i < value.length; i++) {
      if (!Object.hasOwn(value, i)) {
        throw observationError("SPARSE_ARRAY", `${key}:${i}`);
      }

      if (key === "subscribers") {
        add(
          `structured.subscribers[${i}]`,
          ["structured", key, i]
        );
        continue;
      }

      const item = value[i];

      if (
        item === null ||
        typeof item !== "object" ||
        Array.isArray(item)
      ) {
        throw observationError("INVALID_RECIPIENT", i);
      }

      for (const field of [
        "name",
        "shares",
        "investmentAmount",
        "investmentRatio",
      ]) {
        add(
          `structured.recipientDetails[${i}].${field}`,
          ["structured", key, i, field]
        );
      }
    }
  }

  return {
    fields,
    arrayStates,
  };
}

/* ------------------------------------------------------------------ *
 * arrayStates 길이 단언 헬퍼 (03 검토 B-2: 빈 배열 / 누락 / null 구분)
 * ------------------------------------------------------------------ */

export function findArrayState(arrayStates, fieldPath) {
  if (!Array.isArray(arrayStates)) {
    throw observationError("ARRAY_STATES_INVALID");
  }
  if (typeof fieldPath !== "string" || fieldPath.length === 0) {
    throw observationError("INVALID_FIELD_PATH", fieldPath);
  }

  const found = arrayStates.find(
    (state) => state !== null && typeof state === "object" && state.fieldPath === fieldPath
  );

  if (!found) {
    throw observationError("ARRAY_STATE_MISSING", fieldPath);
  }

  return found;
}

/**
 * arrayStates 엔트리 하나에 대해 길이 기대값을 판정한다.
 * - `actualKind:"value" && rawKind:"array"` 일 때만 `actualLength` 가 유효하다.
 * - 누락/undefined/null/비배열은 길이 0과 동일시하지 않고 `passed:false`.
 */
export function evaluateArrayLength(arrayState, expectedLength) {
  if (
    typeof expectedLength !== "number" ||
    !Number.isSafeInteger(expectedLength) ||
    expectedLength < 0
  ) {
    throw observationError("INVALID_EXPECTED_LENGTH", expectedLength);
  }

  if (
    arrayState === null ||
    typeof arrayState !== "object" ||
    typeof arrayState.fieldPath !== "string"
  ) {
    throw observationError("ARRAY_STATE_INVALID");
  }

  const hasArray =
    arrayState.actualKind === "value" &&
    arrayState.fieldPresent === true &&
    arrayState.rawKind === "array";

  const actualLength = hasArray ? arrayState.length : null;

  return {
    fieldPath: arrayState.fieldPath,
    expectedLength,
    actualLength,
    actualKind: arrayState.actualKind,
    fieldPresent: arrayState.fieldPresent,
    rawKind: arrayState.rawKind,
    passed: hasArray && actualLength === expectedLength,
  };
}

export function assertArrayLength(arrayStates, fieldPath, expectedLength) {
  return evaluateArrayLength(
    findArrayState(arrayStates, fieldPath),
    expectedLength
  );
}
