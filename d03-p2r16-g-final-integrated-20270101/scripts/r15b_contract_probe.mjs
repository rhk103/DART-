// R15-B: applyStateContract 추출 단위 시험 — r14b-1(결함) vs r15b-1(교정) 정적 반례 RB-149~151 증명.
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

const probes = {
  RB149: { exitCode: 0, payload: { runId: "p", mode: "check", commitOutcome: "UNRECOGNIZED_STATE", databaseChanged: false,
    databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: true, operationalEvidenceComplete: false,
    legacyCodeStartAllowed: false, operationalCutoverPrerequisitesMet: false, databaseReconciliationRequired: false,
    evidenceRepairRequired: false, operatorInterventionRequired: false, reconciliationRequired: false, rollbackAllowed: true } },
  RB150: { exitCode: 2, payload: { runId: "p", mode: "check", commitOutcome: "COMMITTED_RECHECK_FAILED", databaseChanged: true,
    databaseOperationSucceeded: true, externalRecheckVerified: false, operationSucceeded: false, restoreSucceeded: false,
    operationalEvidenceComplete: true, dataCompatibleWithLegacyCode: true, legacyCodeStartAllowed: true, rollbackAllowed: true,
    databaseReconciliationRequired: true, evidenceRepairRequired: false, operatorInterventionRequired: true, reconciliationRequired: true } },
  RB151: { exitCode: 2, payload: { runId: "p", mode: "check", commitOutcome: "COMMIT_OUTCOME_UNKNOWN", databaseChanged: false,
    databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: true, rollbackAllowed: true, legacyCodeStartAllowed: false,
    operationalEvidenceComplete: false, operationSucceeded: false, databaseReconciliationRequired: true, evidenceRepairRequired: true,
    operatorInterventionRequired: true, reconciliationRequired: true } },
};

const [label, guardPath, outPath] = process.argv.slice(2);
const fn = loadContract(guardPath);
const out = { label, guardPath, results: {} };
for (const [id, { exitCode, payload }] of Object.entries(probes)) {
  const r = fn(payload, exitCode);
  out.results[id] = { stateContractValid: r.stateContractValid, violations: r.stateContractViolations ?? [],
    commitOutcome: r.commitOutcome, legacyCodeStartAllowed: r.legacyCodeStartAllowed, rollbackAllowed: r.rollbackAllowed,
    reconciliationRequired: r.reconciliationRequired, operatorInterventionRequired: r.operatorInterventionRequired };
}
writeFileSync(outPath, JSON.stringify(out, null, 1) + "\n");
console.log(JSON.stringify(out));
