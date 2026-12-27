/**
 * D-03 v2.2.6 T3 RC1-B — 전체 경로 변화 비교기
 *
 * 기반: 외부 기술감사 v8.18 §7.2 `observation/diff-snapshot.mjs` 원문(참조 구현).
 * 원문 동작(경로 JSON 키 정렬, added/removed/modified, isDeepStrictEqual,
 * DUPLICATE_PATH 거부)을 그대로 따르며, U-R4b 보강으로 오류에 `error.code` 와
 * `error.gateExitCode = 2`, 그리고 입력 스냅샷 형태 검증만 추가했다.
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
