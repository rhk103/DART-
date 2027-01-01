// R16-B: applyStateContract 추출 단위 시험 — r15b-1(결함: 손상 commitOutcome→NOT_STARTED 환원) vs r16b-1(교정) 정적 반례 RB-163~167 증명.
// 가드 파일에서 applyStateContract 함수 본문만 추출해(중괄호 균형) 상수 preamble 과 함께 평가한다.
import { readFileSync, writeFileSync } from "node:fs";

function extractFunction(text, name) {
  const start = text.indexOf(`function ${name}(`);
  if (start < 0) throw new Error(`function ${name} not found`);
  let i = text.indexOf("{", start);
  let depth = 0; let inStr = null; let esc = false; let inLine = false; let inBlock = false;
  for (; i < text.length; i += 1) {
    const c = text[i]; const n = text[i + 1];
    if (inLine) { if (c === "\n") inLine = false; continue; }
    if (inBlock) { if (c === "*" && n === "/") { inBlock = false; i += 1; } continue; }
    if (inStr) { if (esc) esc = false; else if (c === "\\") esc = true; else if (c === inStr) inStr = null; continue; }
    if (c === "/" && n === "/") { inLine = true; i += 1; continue; }
    if (c === "/" && n === "*") { inBlock = true; i += 1; continue; }
    if (c === '"' || c === "'" || c === "`") { inStr = c; continue; }
    if (c === "{") depth += 1;
    else if (c === "}") { depth -= 1; if (depth === 0) return text.slice(start, i + 1); }
  }
  throw new Error("unbalanced function");
}

const PREAMBLE = `
const STATE_CONTRACT_DEFAULTS = Object.freeze({ databaseOperationSucceeded: null, dataCompatibleWithLegacyCode: null,
  operationalEvidenceComplete: false, operationalCutoverReady: false, operationalCutoverComplete: false,
  operationalCutoverPrerequisitesMet: false, legacyCodeStartAllowed: false, databaseChanged: null, reconciliationRequired: false });
const STATE_CONTRACT_KEYS = Object.freeze(Object.keys(STATE_CONTRACT_DEFAULTS));
const STATE_TRI_STATE_KEYS = Object.freeze(["databaseOperationSucceeded", "dataCompatibleWithLegacyCode", "databaseChanged"]);
const STATE_BOOLEAN_KEYS = Object.freeze(["operationalEvidenceComplete", "operationalCutoverPrerequisitesMet", "legacyCodeStartAllowed", "reconciliationRequired"]);
const COMMIT_OUTCOME_ALLOWED_VALUES = Object.freeze(["COMMITTED", "COMMITTED_RECHECK_FAILED", "COMMIT_OUTCOME_UNKNOWN", "ROLLED_BACK", "NOT_STARTED"]);
const ACTION_PERMISSION_KEYS = Object.freeze(["legacyCodeStartAllowed", "operationalCutoverPrerequisitesMet", "rollbackAllowed"]);
`;
function loadContract(path) {
  const text = readFileSync(path, "utf8");
  const fnText = extractFunction(text, "applyStateContract");
  return new Function(`${PREAMBLE}\nreturn (${fnText});`)();
}

// 기준 payload: 정상 무변경 check(legacy) 응답과 동일한 계약 키 형태(rc 0).
const BASE = { runId: "probe", mode: "check", commitOutcome: "NOT_STARTED", databaseChanged: false,
  databaseOperationSucceeded: true, dataCompatibleWithLegacyCode: true, operationalEvidenceComplete: false,
  operationalCutoverPrerequisitesMet: false, legacyCodeStartAllowed: false,
  databaseReconciliationRequired: false, evidenceRepairRequired: false, operatorInterventionRequired: false,
  reconciliationRequired: false, rollbackAllowed: true, operationSucceeded: false };
const without = (p, key) => { const q = { ...p }; delete q[key]; return q; };

const probes = {
  "RB163-null": { exitCode: 0, payload: { ...BASE, commitOutcome: null, databaseChanged: true, databaseOperationSucceeded: true } },
  "RB163-undefined": { exitCode: 0, payload: { ...BASE, commitOutcome: undefined } },
  "RB164-empty-string": { exitCode: 0, payload: { ...BASE, commitOutcome: "" } },
  "RB164-whitespace-string": { exitCode: 0, payload: { ...BASE, commitOutcome: " " } },
  "RB165-zero": { exitCode: 0, payload: { ...BASE, commitOutcome: 0 } },
  "RB165-false": { exitCode: 0, payload: { ...BASE, commitOutcome: false } },
  "RB165-empty-array": { exitCode: 0, payload: { ...BASE, commitOutcome: [] } },
  "RB165-object": { exitCode: 0, payload: { ...BASE, commitOutcome: { state: "COMMITTED" } } },
  "RB166-missing": { exitCode: 0, payload: without(BASE, "commitOutcome") },
  "RB166-missing-with-commit-facts": { exitCode: 0, payload: { ...without(BASE, "commitOutcome"), databaseChanged: true, databaseOperationSucceeded: true, commitConfirmed: true } },
  "RB167-null-with-commit-facts": { exitCode: 0, payload: { ...BASE, commitOutcome: null, databaseChanged: true, databaseOperationSucceeded: true, commitConfirmed: true } },
};

const [label, guardPath, outPath] = process.argv.slice(2);
const fn = loadContract(guardPath);
const out = { label, guardPath, results: {} };
for (const [id, { exitCode, payload }] of Object.entries(probes)) {
  const r = fn(payload, exitCode);
  out.results[id] = {
    stateContractValid: r.stateContractValid, violations: r.stateContractViolations ?? [],
    commitOutcome: r.commitOutcome, commitOutcomeObserved: r.commitOutcomeObserved === undefined ? null : r.commitOutcomeObserved,
    databaseChanged: r.databaseChanged, databaseOperationSucceeded: r.databaseOperationSucceeded,
    commitConfirmed: r.commitConfirmed, writeRequired: r.writeRequired,
    legacyCodeStartAllowed: r.legacyCodeStartAllowed, rollbackAllowed: r.rollbackAllowed === undefined ? null : r.rollbackAllowed,
    operationalCutoverPrerequisitesMet: r.operationalCutoverPrerequisitesMet,
    reconciliationRequired: r.reconciliationRequired, operatorInterventionRequired: r.operatorInterventionRequired,
    databaseReconciliationRequired: r.databaseReconciliationRequired, evidenceRepairRequired: r.evidenceRepairRequired,
    operationSucceeded: r.operationSucceeded === undefined ? null : r.operationSucceeded,
  };
}
writeFileSync(outPath, JSON.stringify(out, null, 1) + "\n");
const summary = Object.fromEntries(Object.entries(out.results).map(([k, v]) => [k, { commitOutcome: v.commitOutcome, databaseChanged: v.databaseChanged, valid: v.stateContractValid, violations: v.violations }]));
console.log(JSON.stringify({ label, summary }));
