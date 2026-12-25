/**
 * D-03 격리 하네스 — 기대 대조기 (3상태).
 *
 * 기대 상태:
 *   - approved_contract : 이미 승인된 계약 기준(v2.1 m-5 승인분 + 강화 단언). 자동 PASS/FAIL.
 *   - conditional       : 설계 v2 신규 계약(승인 대기 — 정상값 변경·손실 승인 항목 포함). PASS 로 세지 않는다.
 *                         CONDITIONAL_PASS / CONDITIONAL_FAIL 로만 기록한다.
 *   - undetermined      : 미확정. 관측값이 같아도 절대 PASS 로 처리하지 않는다(UNDETERMINED).
 *
 * 불변식(invariants)은 관측값과 무관하게 실행되며, 하나라도 실패하면 해당 실행은 fail 로 기록한다.
 */
import { runInvariant } from "./invariants.mjs";

export const EXPECTATION_STATES = ["approved_contract", "conditional", "undetermined"];

function deepEqual(a, b) {
  if (a === b) return true;
  if (Array.isArray(a) && Array.isArray(b)) return a.length === b.length && a.every((v, i) => deepEqual(v, b[i]));
  if (a && b && typeof a === "object" && typeof b === "object") {
    const ka = Object.keys(a); const kb = Object.keys(b);
    return ka.length === kb.length && ka.every((k) => deepEqual(a[k], b[k]));
  }
  return false;
}

function getField(obs, field) {
  if (field.includes(".")) return field.split(".").reduce((acc, k) => (acc === null || acc === undefined ? undefined : acc[k]), obs);
  return obs[field];
}

/**
 * @param {object} expectation  기대 정의
 * @param {object} obs          observeDocument 결과
 * @param {object} [ctx]        { sourceText, parseDeterministic }
 * @returns {{status:string, ok:boolean, failures:Array, invariantResults:Array, notViolations:Array}}
 */
export function evaluateExpectation(expectation, obs, ctx = {}) {
  const failures = [];
  for (const [key, expected] of Object.entries(expectation.assert ?? {})) {
    const actual = getField(obs, key);
    if (!deepEqual(actual, expected)) failures.push({ kind: "assert", field: key, expected, actual });
  }
  const notViolations = [];
  for (const item of expectation.not ?? []) {
    const actual = getField(obs, item.field);
    const hit = item.values ? item.values.some((v) => deepEqual(actual, v)) : deepEqual(actual, item.value);
    if (hit) notViolations.push({ kind: "not", field: item.field, forbidden: item.values ?? item.value, actual });
  }
  const invariantResults = [];
  for (const inv of expectation.invariants ?? []) {
    const r = runInvariant(inv.name, obs, inv.params ?? {}, ctx);
    invariantResults.push({ name: inv.name, params: inv.params ?? {}, ok: r.ok, detail: r.detail });
  }
  const invariantFailures = invariantResults.filter((r) => !r.ok);
  const ok = failures.length === 0 && notViolations.length === 0 && invariantFailures.length === 0;

  let status;
  if (expectation.state === "approved_contract") status = ok ? "PASS" : "FAIL";
  else if (expectation.state === "conditional") status = ok ? "CONDITIONAL_PASS" : "CONDITIONAL_FAIL";
  else status = "UNDETERMINED"; // 절대 PASS 처리 안 함
  return { status, ok, failures, notViolations, invariantResults, invariantFailures };
}

/** 기대 정의 자체의 형식 점검 (스키마 런타임 검증) */
export function validateExpectationShape(e) {
  const errors = [];
  if (!e || typeof e !== "object") return ["expectation must be object"];
  if (typeof e.caseId !== "string" || !e.caseId) errors.push("caseId missing");
  if (typeof e.suite !== "string" || !e.suite) errors.push("suite missing");
  if (!EXPECTATION_STATES.includes(e.state)) errors.push(`state invalid: ${e.state}`);
  if (typeof e.expectationVersion !== "string" || !e.expectationVersion) errors.push("expectationVersion missing");
  if (typeof e.inputSha256 !== "string" || !/^[0-9a-f]{64}$/.test(e.inputSha256)) errors.push("inputSha256 invalid");
  if (e.assert !== undefined && (e.assert === null || typeof e.assert !== "object")) errors.push("assert must be object");
  if (e.not !== undefined && !Array.isArray(e.not)) errors.push("not must be array");
  if (e.invariants !== undefined && !Array.isArray(e.invariants)) errors.push("invariants must be array");
  for (const inv of e.invariants ?? []) {
    if (typeof inv?.name !== "string" || !inv.name) errors.push("invariant.name missing");
  }
  return errors;
}
