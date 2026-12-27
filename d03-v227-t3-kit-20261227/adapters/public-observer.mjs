/**
 * D-03 v2.2.6 T3 RC1-A 어댑터 — 동결 파서 공개 관측기 (보강판)
 *
 * 기반: 외부 기술감사 v8.16 §13.1 `adapters/public-observer.mjs` 원문.
 * 보강(U-R4b, 03 호환성 검토 B-3·B-4):
 *  - 모든 오류 경로에 기계 판독용 `error.code` 와 `error.gateExitCode` 부여
 *    (236 R2 §3.4: 사용법/기준선 = 3, INVALID = 2)
 *  - 시험 종료 후 지문 재확인 헬퍼 `verifyFingerprint()` 및 인스턴스 메서드 추가
 *  - 파서 런타임 오류를 `PARSER_RUNTIME_ERROR`(2)로 정규화
 *
 * 주의: `V225_DIST_SHA256` 은 동결 v2.2.5 dist 전용 상수다. v2.2.6 교차 실행을
 * 위해 이 상수를 수정하지 말고, 러너가 별도 동결 SHA 핀으로 검증해야 한다
 * (README-T3-KIT.md 「v225↔v226 교차 실행」 참조).
 */
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

export const V225_DIST_SHA256 =
  "fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f";

export const V225_DIST_BYTES = 662382;

/** 236 R2 §3.4 종료 코드 규칙 */
export const GATE_EXIT_CODES = Object.freeze({
  OK: 0,
  FAIL: 1,
  INVALID: 2,
  USAGE_OR_BASELINE: 3,
});

/**
 * 코드가 부착된 Error 생성.
 * `message` 는 원문(v8.16)과 같은 코드 문자열만 유지하고, 상세는 속성으로 싣는다.
 */
function codedError(code, gateExitCode, extra = {}) {
  const error = new Error(code);
  error.code = code;
  error.gateExitCode = gateExitCode;
  for (const [key, value] of Object.entries(extra)) {
    if (value !== undefined) error[key] = value;
  }
  return error;
}

function sha256Hex(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

async function readDistBytes(absolutePath) {
  try {
    return await readFile(absolutePath);
  } catch (cause) {
    const missing = cause && cause.code === "ENOENT";
    throw codedError(
      missing ? "DIST_FILE_MISSING" : "DIST_READ_FAILED",
      GATE_EXIT_CODES.USAGE_OR_BASELINE,
      { cause, path: absolutePath }
    );
  }
}

/**
 * 동결 dist 지문을 재확인한다(시험 로딩 후·모든 시험 종료 후 호출용).
 * 일치하면 `{ ok: true, distSha256, distBytes, path }`,
 * 파일 없음/읽기 실패/지문 불일치는 gateExitCode 3 오류를 던진다.
 */
export async function verifyFingerprint(distPath) {
  if (typeof distPath !== "string" || distPath.length === 0) {
    throw codedError("INVALID_DIST_PATH", GATE_EXIT_CODES.USAGE_OR_BASELINE);
  }

  const absolutePath = resolve(distPath);
  const bytes = await readDistBytes(absolutePath);
  const distSha256 = sha256Hex(bytes);

  if (distSha256 !== V225_DIST_SHA256) {
    throw codedError("BASELINE_SHA_MISMATCH", GATE_EXIT_CODES.USAGE_OR_BASELINE, {
      actualSha256: distSha256,
      expectedSha256: V225_DIST_SHA256,
      path: absolutePath,
    });
  }

  return {
    ok: true,
    distSha256,
    distBytes: bytes.byteLength,
    path: absolutePath,
  };
}

export async function loadFrozenParser(distPath) {
  if (typeof distPath !== "string" || distPath.length === 0) {
    throw codedError("INVALID_DIST_PATH", GATE_EXIT_CODES.USAGE_OR_BASELINE);
  }

  const absolutePath = resolve(distPath);
  const bytes = await readDistBytes(absolutePath);

  const sha256 = sha256Hex(bytes);

  if (sha256 !== V225_DIST_SHA256) {
    throw codedError("BASELINE_SHA_MISMATCH", GATE_EXIT_CODES.USAGE_OR_BASELINE, {
      actualSha256: sha256,
      expectedSha256: V225_DIST_SHA256,
      path: absolutePath,
    });
  }

  let lib;
  try {
    lib = await import(pathToFileURL(absolutePath).href);
  } catch (cause) {
    throw codedError("PARSER_IMPORT_FAILED", GATE_EXIT_CODES.INVALID, { cause });
  }

  if (typeof lib.parseReportDocumentHtml !== "function") {
    throw codedError("PARSER_EXPORT_MISSING", GATE_EXIT_CODES.INVALID, {
      exports: Object.keys(lib).slice(0, 32),
    });
  }

  return {
    distSha256: sha256,
    distBytes: bytes.byteLength,
    distPath: absolutePath,

    parse(html, receiptNo = null) {
      if (typeof html !== "string" || !html.trim()) {
        throw codedError("INVALID_HTML_FIXTURE", GATE_EXIT_CODES.INVALID);
      }

      let parsed;
      try {
        parsed = lib.parseReportDocumentHtml(html, receiptNo);
      } catch (cause) {
        if (cause && typeof cause.gateExitCode === "number") throw cause;
        throw codedError("PARSER_RUNTIME_ERROR", GATE_EXIT_CODES.INVALID, { cause });
      }

      if (
        parsed === null ||
        typeof parsed !== "object" ||
        !Object.hasOwn(parsed, "structured") ||
        parsed.structured === null ||
        typeof parsed.structured !== "object" ||
        Array.isArray(parsed.structured)
      ) {
        throw codedError("STRUCTURED_ROOT_MISSING", GATE_EXIT_CODES.INVALID);
      }

      return parsed;
    },

    /** 시험 종료 후(finally) 지문 재확인. 불일치 시 gateExitCode 3 오류. */
    async verifyFingerprint() {
      return verifyFingerprint(absolutePath);
    },
  };
}
