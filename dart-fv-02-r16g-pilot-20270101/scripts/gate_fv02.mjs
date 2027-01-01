/**
 * DART-FV-02 — 합격 게이트 상태기 (EXT-FV01-04 교정)
 *
 * 상태: PASS · FAIL · INCOMPLETE · ERROR · UNKNOWN · EXPECTED_FAILURE_VERIFIED
 *  · 결과 미수집(null) · 0건 실행 · 중단 · 실패 속성을 절대 PASS 로 처리하지 않는다.
 *  · 음성 대조군은 선언한 기대 실패 조건을 충족했을 때만 EXPECTED_FAILURE_VERIFIED 로 집계한다.
 */
import { readFileSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";

export const STATUS = {
  PASS: "PASS", FAIL: "FAIL", INCOMPLETE: "INCOMPLETE", ERROR: "ERROR", UNKNOWN: "UNKNOWN",
  EXPECTED_FAILURE_VERIFIED: "EXPECTED_FAILURE_VERIFIED",
};

export class GateError extends Error {
  constructor(code, message) { super(message ?? code); this.code = code; }
}

/** 감사 참조 구현 그대로 — 누락·실패·0건·중단·요청 수 불일치를 예외로 차단한다. */
export function validateCompletedRun(result, requested) {
  if (!result) throw new GateError("MISSING_TEST_RESULT");
  if (result.failed !== false) throw new GateError("PROPERTY_FAILED");
  if (!Number.isSafeInteger(result.numRuns) || result.numRuns !== requested || requested <= 0) throw new GateError("INCOMPLETE_TEST_RUN");
  if (result.interrupted === true) throw new GateError("INTERRUPTED_TEST_RUN");
  return true;
}

/** 실행 결과를 기대 상태 문자열로 변환한다(예외 → ERROR, 미수집 → INCOMPLETE). */
export function classifyCompletedRun(result, requested) {
  try { validateCompletedRun(result, requested); return STATUS.PASS; } catch (error) {
    if (error instanceof GateError) return error.code === "PROPERTY_FAILED" ? STATUS.FAIL : (error.code === "INTERRUPTED_TEST_RUN" ? STATUS.INCOMPLETE : STATUS.INCOMPLETE);
    return STATUS.ERROR;
  }
}

/** 속성 결과 목록 → 게이트 상태. PASS 는 모든 속성이 완료·0 실패일 때만. */
export function evaluatePropertiesGate(results, { requestedRuns, bundleShaVerified }) {
  const problems = [];
  if (!Array.isArray(results) || results.length === 0) return { status: STATUS.INCOMPLETE, problems: ["no property results"], properties: 0 };
  if (bundleShaVerified !== true) problems.push("bundle fingerprint not verified");
  for (const r of results) {
    if (!r || typeof r !== "object") { problems.push("missing result row"); continue; }
    if (!(r.generated > 0)) problems.push(`${r.property}: generated=0`);
    if (r.complete !== true) problems.push(`${r.property}: incomplete (generated=${r.generated})`);
    if (r.failed > 0) problems.push(`${r.property}: failed=${r.failed}`);
    if (r.applicable > 0 && !(r.asserted > 0)) problems.push(`${r.property}: applicable=${r.applicable} asserted=0`);
    if (r.applicable === 0 && r.generated > 0 && r.property !== "FV02-P24") problems.push(`${r.property}: applicable=0 (vacuous)`);
    if (requestedRuns && r.property !== "FV02-P18" && r.property !== "FV02-P22" && r.property !== "FV02-P23" && r.property !== "FV02-P24" && r.generated !== requestedRuns) problems.push(`${r.property}: generated ${r.generated} != requested ${requestedRuns}`);
  }
  const failed = results.some((r) => (r?.failed ?? 0) > 0);
  const status = failed ? STATUS.FAIL : (problems.length > 0 ? STATUS.INCOMPLETE : STATUS.PASS);
  return { status, problems, properties: results.length, totalFailed: results.reduce((s, r) => s + (r?.failed ?? 0), 0) };
}

/** EXT-FV01-07 지문 결박 — 파일 실제 sha256 과 기대 지문 대조. 불일치면 blocked. */
export function verifyFingerprints(expected, actual) {
  const mismatches = [];
  for (const [key, exp] of Object.entries(expected)) {
    if (actual[key] !== exp) mismatches.push({ key, expected: exp, actual: actual[key] ?? null });
  }
  return { ok: mismatches.length === 0, mismatches, status: mismatches.length === 0 ? STATUS.PASS : "BLOCKED_FINGERPRINT_MISMATCH" };
}
export function sha256File(path) {
  if (!existsSync(path)) return null;
  return createHash("sha256").update(readFileSync(path)).digest("hex");
}

/** EXT-FV01-06 모델 재도출 독립성 — Node 모델과 Python 재도출 모델의 차이를 별도 실패로 관리. */
export function detectModelDerivationMismatch(nodeModel, pyModel) {
  const a = JSON.stringify(nodeModel);
  const b = JSON.stringify(pyModel);
  if (a === b) return { detected: false, equal: true };
  return { detected: true, equal: false, node: nodeModel, python: pyModel };
}

/** Z3 결과 요약 게이트 — UNKNOWN·불일치·모델 불일치를 합격으로 처리하지 않는다. */
export function evaluateZ3Summary(summary) {
  const problems = [];
  if (!summary) return { status: STATUS.INCOMPLETE, problems: ["missing z3 summary"] };
  if (!(summary.totalCases > 0)) problems.push("totalCases=0");
  if (summary.unknownCases > 0) problems.push(`unknownCases=${summary.unknownCases}`);
  if (summary.threeWayMismatchCount > 0) problems.push(`threeWayMismatchCount=${summary.threeWayMismatchCount}`);
  if (summary.modelDerivationMismatchCount > 0) problems.push(`modelDerivationMismatchCount=${summary.modelDerivationMismatchCount}`);
  if (summary.solvedWith !== "PYTHON_DERIVED_MODEL") problems.push(`solvedWith=${summary.solvedWith}`);
  return { status: problems.length === 0 ? STATUS.PASS : STATUS.FAIL, problems };
}

/** 필수 결과 파일 존재 확인(M27) — 하나라도 없으면 게이트 실패. */
export function checkRequiredFiles(paths) {
  const missing = paths.filter((p) => !existsSync(p));
  return { ok: missing.length === 0, missing, status: missing.length === 0 ? STATUS.PASS : STATUS.INCOMPLETE };
}

/**
 * 음성 대조군 기대 실패 판정(M28) — 기대한 결함 종류가 실제로 검출되고, 예상하지 않은 예외 때문이 아니며,
 * 축소 반례가 재현되고, 교정 후보에서는 통과할 때만 EXPECTED_FAILURE_VERIFIED.
 */
export function verifyExpectedFailure(outcome, expected) {
  if (!outcome) return { status: STATUS.INCOMPLETE, reason: "missing outcome" };
  if (outcome.unexpectedException) return { status: STATUS.FAIL, reason: `unrelated exception: ${outcome.unexpectedException}` };
  if (outcome.defectKind !== expected.defectKind) return { status: STATUS.FAIL, reason: `defectKind ${outcome.defectKind} != expected ${expected.defectKind}` };
  if (outcome.detected !== true) return { status: STATUS.FAIL, reason: "expected defect not detected" };
  if (outcome.reproduced !== true) return { status: STATUS.FAIL, reason: "minimal counterexample not reproducible" };
  if (outcome.fixedCandidatePassed !== true) return { status: STATUS.FAIL, reason: "candidate did not pass on same input" };
  return { status: STATUS.EXPECTED_FAILURE_VERIFIED, reason: null };
}

/** 전체 게이트 집계 — PASS 또는 (음성 대조군이 선언된 경우) EXPECTED_FAILURE_VERIFIED 만 성공. */
export function aggregateGate(parts) {
  const statuses = Object.entries(parts).map(([name, status]) => ({ name, status }));
  const failing = statuses.filter((s) => s.status !== STATUS.PASS && s.status !== STATUS.EXPECTED_FAILURE_VERIFIED);
  if (failing.length === 0) return { status: STATUS.PASS, parts: statuses };
  const hasError = failing.some((s) => s.status === STATUS.ERROR || s.status === "BLOCKED_FINGERPRINT_MISMATCH");
  return { status: hasError ? STATUS.ERROR : (failing.some((s) => s.status === STATUS.FAIL) ? STATUS.FAIL : STATUS.INCOMPLETE), parts: statuses, failing };
}
