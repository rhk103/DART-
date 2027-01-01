/**
 * D-03 v2.2.7 T3 RC1-B — 전체 경로 변화 비교기 (교정판)
 *
 * 기반: 외부 기술감사 v8.18 §7.2 `observation/diff-snapshot.mjs` 원문(참조 구현).
 * 원문 동작(경로 JSON 키 정렬, added/removed/modified, isDeepStrictEqual,
 * DUPLICATE_PATH 거부)을 그대로 따르며, U-R4b 보강으로 오류에 `error.code` 와
 * `error.gateExitCode = 2`, 그리고 입력 스냅샷 형태 검증만 추가했다.
 *
 * v2.2.7(V227-E, 승인 #172659) 교정 — EXT-V226-08 / TG-11·12:
 *  - `serializeChange(c)` / `serializeChanges(changes)` 추가: 생산자가 내는
 *    `{path, changeKind, before, after}` 를 저장 계약 `{path, kind, before, after}` 로
 *    **명시적 변환**한다. `changeKind` 누락·미등록, 잘못된 `path`, `before`/`after` 누락은
 *    silent null 로 저장하지 않고 즉시 예외(gateExitCode 2)로 실패시킨다.
 *  - 오류 코드: INVALID_CHANGE_ENTRY · INVALID_CHANGE_PATH · INVALID_CHANGE_KIND ·
 *    INCOMPLETE_CHANGE_EVIDENCE.
 *
 * 주의: 객체·배열 컨테이너의 변화 항목도 함께 기록되므로, 이 변화 개수를
 * 업무 필드 변경 건수로 그대로 집계하지 않는다.
 */
import { isDeepStrictEqual } from "node:util";

const GATE_EXIT_INVALID = 2;

function diffError(code, detail) {
  const error = new Error(detail === undefined ? code : `${code}:${detail}`);
  error.code = code;
  error.gateExitCode = GATE_EXIT_INVALID;
  if (detail !== undefined) error.detail = detail;
  return error;
}

function validateEntries(entries, label) {
  if (!Array.isArray(entries)) {
    throw diffError("SNAPSHOT_INVALID", label);
  }
  for (let index = 0; index < entries.length; index++) {
    const entry = entries[index];
    if (
      entry === null ||
      typeof entry !== "object" ||
      !Array.isArray(entry.path) ||
      typeof entry.kind !== "string"
    ) {
      throw diffError("SNAPSHOT_ENTRY_INVALID", `${label}[${index}]`);
    }
  }
}

export const ALLOWED_CHANGE_KINDS = Object.freeze(["added", "removed", "modified"]);

function isValidChangePathElement(key) {
  return (
    (typeof key === "string" && key.length > 0) ||
    (Number.isSafeInteger(key) && key >= 0)
  );
}

/**
 * 변경 항목 하나를 저장 계약 `{path, kind, before, after}` 으로 명시 변환한다.
 *
 * 규칙(외부 기술감사 v8.20 §8.3 참조 교정 + TG-11·12):
 *  - 항목은 일반 객체여야 한다.
 *  - `path` 는 배열이며 모든 원소가 빈 문자열이 아닌 문자열 또는 음이 아닌 안전 정수여야
 *    한다(희소 배열 금지). 경로 원소의 구분을 잃지 않는다.
 *  - `changeKind` 는 `added`·`removed`·`modified` 중 하나여야 한다. 누락·null·미등록은
 *    INVALID_CHANGE_KIND 로 즉시 실패한다(silent null 금지).
 *  - `before` 와 `after` 는 own 속성으로 존재하고, `kind` 문자열을 가진 객체여야 한다.
 *    누락은 INCOMPLETE_CHANGE_EVIDENCE 로 즉시 실패한다.
 */
export function serializeChange(change) {
  if (change === null || typeof change !== "object" || Array.isArray(change)) {
    throw diffError("INVALID_CHANGE_ENTRY");
  }

  const { path, changeKind, before, after } = change;

  let pathInvalid = !Array.isArray(path);
  if (!pathInvalid) {
    for (let index = 0; index < path.length; index++) {
      if (!Object.hasOwn(path, index) || !isValidChangePathElement(path[index])) {
        pathInvalid = true;
        break;
      }
    }
  }
  if (pathInvalid) {
    throw diffError("INVALID_CHANGE_PATH");
  }

  if (
    typeof changeKind !== "string" ||
    !ALLOWED_CHANGE_KINDS.includes(changeKind)
  ) {
    throw diffError("INVALID_CHANGE_KIND");
  }

  if (
    !Object.hasOwn(change, "before") ||
    !Object.hasOwn(change, "after") ||
    before === null ||
    typeof before !== "object" ||
    Array.isArray(before) ||
    typeof before.kind !== "string" ||
    after === null ||
    typeof after !== "object" ||
    Array.isArray(after) ||
    typeof after.kind !== "string"
  ) {
    throw diffError("INCOMPLETE_CHANGE_EVIDENCE");
  }

  return {
    path,
    kind: changeKind,
    before,
    after,
  };
}

/**
 * diffSnapshots 결과 배열 전체를 저장 계약으로 변환한다.
 * 하나라도 계약 위반이면 같은 오류(gateExitCode 2)로 즉시 실패한다.
 */
export function serializeChanges(changes) {
  if (!Array.isArray(changes)) {
    throw diffError("INVALID_CHANGE_ENTRY", "changes");
  }
  return changes.map((change) => serializeChange(change));
}

export function diffSnapshots(before, after) {
  validateEntries(before, "before");
  validateEntries(after, "after");

  function indexEntries(entries) {
    const map = new Map();

    for (const entry of entries) {
      const key = JSON.stringify(entry.path);

      if (map.has(key)) {
        throw diffError("DUPLICATE_PATH", key);
      }

      map.set(key, entry);
    }

    return map;
  }

  const left = indexEntries(before);
  const right = indexEntries(after);

  const paths = new Set([
    ...left.keys(),
    ...right.keys(),
  ]);

  const changes = [];

  for (const key of [...paths].sort()) {
    const previous = left.get(key);
    const current = right.get(key);

    if (isDeepStrictEqual(previous, current)) {
      continue;
    }

    changes.push({
      path: JSON.parse(key),

      changeKind:
        !previous
          ? "added"
          : !current
            ? "removed"
            : "modified",

      before: previous ?? { kind: "missing" },
      after: current ?? { kind: "missing" },
    });
  }

  return changes;
}
