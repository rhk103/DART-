/**
 * D-03 v2.2.6 T3 RC1-B — 전체 구조 관측기
 *
 * 기반: 외부 기술감사 v8.18 §7.1 `observation/full-snapshot.mjs` 원문(참조 구현).
 * 원문 동작(재귀 경로·kind·키 순서·배열 hole·-0·순환·비유한·비plain·accessor 거부)을
 * 그대로 따르며, U-R4b 보강으로 던지는 TypeError 에 `error.code` 와
 * `error.gateExitCode = 2` 만 추가로 부착했다(메시지 문자열은 원문 그대로).
 *
 * 한계: 일반 JSON 형태의 반환 구조만 대상으로 한다. Date/Map/클래스 인스턴스,
 * getter/setter accessor, 순환 참조, 비유한 숫자, symbol/function/bigint 는 오류다.
 * 공개 자료 제출 시 원문·민감정보가 담긴 스냅샷을 그대로 공개하지 않는다.
 */

const GATE_EXIT_INVALID = 2;

function snapshotTypeError(message, code) {
  const error = new TypeError(message);
  error.code = code;
  error.gateExitCode = GATE_EXIT_INVALID;
  return error;
}

export function captureFullSnapshot(root) {
  const entries = [];
  const ancestors = new WeakSet();

  function visit(value, path) {
    const emit = (kind, extra = {}) => {
      entries.push({
        path: [...path],
        kind,
        ...extra,
      });
    };

    if (value === null) {
      emit("null");
      return;
    }

    if (value === undefined) {
      emit("undefined");
      return;
    }

    if (typeof value === "number") {
      if (!Number.isFinite(value)) {
        throw snapshotTypeError(
          `NON_FINITE_NUMBER:${JSON.stringify(path)}`,
          "NON_FINITE_NUMBER"
        );
      }

      emit("number", {
        value,
        negativeZero: Object.is(value, -0),
      });
      return;
    }

    if (
      typeof value === "string" ||
      typeof value === "boolean"
    ) {
      emit(typeof value, { value });
      return;
    }

    if (typeof value !== "object") {
      throw snapshotTypeError(
        `UNSUPPORTED_VALUE:${JSON.stringify(path)}`,
        "UNSUPPORTED_VALUE"
      );
    }

    if (ancestors.has(value)) {
      throw snapshotTypeError(
        `CIRCULAR_REFERENCE:${JSON.stringify(path)}`,
        "CIRCULAR_REFERENCE"
      );
    }

    ancestors.add(value);

    try {
      if (Array.isArray(value)) {
        emit("array", {
          length: value.length,
        });

        for (let i = 0; i < value.length; i++) {
          if (!Object.hasOwn(value, i)) {
            entries.push({
              path: [...path, i],
              kind: "array-hole",
            });
            continue;
          }

          visit(value[i], [...path, i]);
        }

        return;
      }

      const prototype = Object.getPrototypeOf(value);

      if (
        prototype !== Object.prototype &&
        prototype !== null
      ) {
        throw snapshotTypeError(
          `NON_PLAIN_OBJECT:${JSON.stringify(path)}`,
          "NON_PLAIN_OBJECT"
        );
      }

      const keys = Object.keys(value);

      emit("object", {
        keys: [...keys],
      });

      for (const key of keys) {
        const descriptor =
          Object.getOwnPropertyDescriptor(value, key);

        if (!descriptor || !("value" in descriptor)) {
          throw snapshotTypeError(
            `ACCESSOR_NOT_SUPPORTED:${key}`,
            "ACCESSOR_NOT_SUPPORTED"
          );
        }

        visit(descriptor.value, [...path, key]);
      }
    } finally {
      ancestors.delete(value);
    }
  }

  visit(root, []);

  return entries;
}
