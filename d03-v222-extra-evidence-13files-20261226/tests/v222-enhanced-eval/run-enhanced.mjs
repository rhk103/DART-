/**
 * D-03 v2.2.2 강화 평가기 실행기.
 *
 * 사용:
 *   node run-enhanced.mjs <dist/dart-bot/dart-client.mjs> <out.json> [label]
 *
 * 실행 결과는 세 층을 분리해 기록한다(EXT-V221-13):
 *   executionOk   — 스위트와 제품 모듈을 실제로 불러 케이스 전부를 관측했는가
 *   validationOk  — 무효 케이스(빈 기대·알 수 없는 기대 키·관측 오류) 0 인가
 *   allPass       — 실행 가능한 케이스가 모두 기대를 충족했는가
 * 종료 코드: 0 = allPass ∧ validationOk ∧ executionOk · 1 = 시험 실패 · 2 = 스위트 무효/실행 실패
 *
 * 기존 독립 적대 38건은 원본 `adv-cases.mjs`·`adv-evaluate.mjs` 를 **수정하지 않고** 그대로 불러
 * 공식 판정(legacy)을 내고, 같은 관측에 강화 기준(Legacy 강화 오버라이드 포함)을 별도로 적용한다.
 */
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { buildV222Cases } from "./v222-cases.mjs";
import {
  distSha256, observeDocEnhanced, observeCaseEnhanced, evaluateEnhanced, LEGACY_ENHANCEMENT,
} from "./enhanced-eval.mjs";

const here = dirname(fileURLToPath(import.meta.url));
// 기존 독립 적대 38건은 v2.2.1 보존 폴더의 원본을 읽기 전용으로 참조한다(무수정).
const legacyDir = process.env.D03_INDREV221_DIR
  ?? resolve(here, "../../../dart-main-d03-v221-impl-20261225/tests/indrev-v221-adv");

const distPath = process.argv[2];
const outPath = process.argv[3];
const label = process.argv[4] ?? "";

function finish(code, payload) {
  try { writeFileSync(outPath, `${JSON.stringify(payload, null, 1)}\n`); } catch (err) {
    console.error("write failed", err);
    process.exit(2);
  }
  console.log(JSON.stringify({ label, distSha256: payload.distSha256, exitCode: code,
    executionOk: payload.executionOk, validationOk: payload.validationOk, allPass: payload.allPass,
    legacy: payload.legacy.summary, enhanced: payload.enhanced.summary }));
  for (const r of [...payload.legacy.results, ...payload.enhanced.results]) {
    if (r.status === "fail" || r.status === "invalid") console.log(r.status.toUpperCase(), r.id, (r.fails ?? []).join(" | "));
  }
  process.exit(code);
}

if (!distPath || !outPath) {
  console.error("usage: node run-enhanced.mjs <dist dart-client.mjs> <out.json> [label]");
  process.exit(2);
}

const payload = {
  label, generatedAt: new Date().toISOString(), distPath, distSha256: null,
  executionOk: false, validationOk: false, allPass: false,
  exitCodeRule: { pass: 0, assertionFail: 1, suiteInvalidOrExecutionError: 2 },
  legacy: { source: legacyDir, officialEvaluator: "adv-evaluate.mjs (unmodified)", summary: {}, results: [] },
  enhanced: { casesFile: "v222-cases.mjs", evaluator: "enhanced-eval.mjs", summary: {}, results: [], contractNotes: [] },
};

let lib;
try {
  lib = await import(pathToFileURL(distPath).href);
  payload.distSha256 = distSha256(distPath);
} catch (err) {
  payload.error = `dist import failed: ${String(err).slice(0, 500)}`;
  finish(2, payload);
}
if (typeof lib.parseReportDocumentHtml !== "function") {
  payload.error = "dist does not export parseReportDocumentHtml";
  finish(2, payload);
}

// ── 1. 기존 독립 적대 38건: 공식 판정(원본 평가기) + 강화 판정 ─────────────────
let legacyCasesMod; let legacyEvalMod;
try {
  legacyCasesMod = await import(pathToFileURL(resolve(legacyDir, "adv-cases.mjs")).href);
  legacyEvalMod = await import(pathToFileURL(resolve(legacyDir, "adv-evaluate.mjs")).href);
} catch (err) {
  payload.error = `legacy suite import failed: ${String(err).slice(0, 500)}`;
  finish(2, payload);
}
let legacyCases = legacyCasesMod.buildCases();
const legacyResults = [];
let legacyInvalid = 0;
for (const c of legacyCases) {
  let officialObs;
  try { officialObs = legacyEvalMod.observeCase(lib, c); } catch (err) { officialObs = { error: String(err).slice(0, 400) }; }
  const officialFails = legacyEvalMod.evaluateCase(officialObs, c.expect);
  const enhancedObs = observeCaseEnhanced(lib, c);
  const enhancement = LEGACY_ENHANCEMENT[c.id] ?? {};
  const enhancedVerdict = evaluateEnhanced(enhancedObs, { ...c, ...enhancement });
  if (enhancedVerdict.status === "invalid") legacyInvalid += 1;
  const officialPass = officialFails.length === 0;
  const enhancedPass = enhancedVerdict.status === "pass";
  const record = {};
  for (const key of enhancement.record ?? []) record[key] = enhancedObs[key] ?? null;
  legacyResults.push({
    id: c.id, area: c.area, goal: c.goal,
    officialPass, officialFails,
    status: enhancedPass && officialPass ? "pass" : (enhancedVerdict.status === "invalid" ? "invalid" : "fail"),
    enhancedPass, enhancedFails: enhancedVerdict.fails,
    checks: enhancedVerdict.checks,
    record: Object.keys(record).length ? record : undefined,
    note: enhancement.note,
    obs: enhancedObs,
  });
}
payload.legacy.results = legacyResults;
payload.legacy.summary = {
  total: legacyResults.length,
  officialPass: legacyResults.filter((r) => r.officialPass).length,
  officialFail: legacyResults.filter((r) => !r.officialPass).length,
  enhancedPass: legacyResults.filter((r) => r.enhancedPass).length,
  enhancedFail: legacyResults.filter((r) => !r.enhancedPass).length,
  enhancedInvalid: legacyInvalid,
  officialFails: legacyResults.filter((r) => !r.officialPass).map((r) => r.id),
  enhancedFails: legacyResults.filter((r) => !r.enhancedPass).map((r) => r.id),
};

// ── 2. 신규 K1~K5 강화 반례 ──────────────────────────────────────────────────
const v222Cases = buildV222Cases();
const enhancedResults = [];
let enhancedInvalid = 0;
let observations = 0;
for (const c of v222Cases) {
  const obs = observeCaseEnhanced(lib, c);
  if (c.kind === "observation") {
    observations += 1;
    const rec = {};
    for (const key of c.record ?? []) rec[key] = obs[key] ?? null;
    enhancedResults.push({ id: c.id, area: c.area, goal: c.goal, status: "observation", fails: [], checks: [], obs, record: rec, note: c.note });
    payload.enhanced.contractNotes.push({ id: c.id, note: c.note, observation: rec });
    continue;
  }
  const verdict = evaluateEnhanced(obs, c);
  if (verdict.status === "invalid") enhancedInvalid += 1;
  enhancedResults.push({ id: c.id, area: c.area, goal: c.goal, status: verdict.status, fails: verdict.fails, checks: verdict.checks, obs, note: c.note });
}
payload.enhanced.results = enhancedResults;
const evaluated = enhancedResults.filter((r) => r.status !== "observation");
payload.enhanced.summary = {
  total: enhancedResults.length,
  evaluated: evaluated.length,
  observations,
  pass: evaluated.filter((r) => r.status === "pass").length,
  fail: evaluated.filter((r) => r.status === "fail").length,
  invalid: enhancedInvalid,
  fails: evaluated.filter((r) => r.status === "fail").map((r) => r.id),
  conventions: { observationSeparated: true },
};

payload.executionOk = true;
payload.validationOk = legacyInvalid === 0 && enhancedInvalid === 0;
const allOfficialPass = payload.legacy.summary.officialFail === 0;
const allEnhancedPass = payload.legacy.summary.enhancedFail === 0 && payload.enhanced.summary.fail === 0;
payload.allPass = payload.validationOk && allOfficialPass && allEnhancedPass;

let exitCode = 0;
if (!payload.validationOk || !payload.executionOk) exitCode = 2;
else if (!payload.allPass) exitCode = 1;
payload.exitCode = exitCode;
finish(exitCode, payload);
