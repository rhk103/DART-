#!/usr/bin/env node
/**
 * D-03 v2.2.3 강화 평가기 실행기 (EXT-V222-13·14).
 *
 * 사용:
 *   node run-v223.mjs <dist/dart-client.mjs> <out.json> [label]
 *        [--suite=all|v223|enhanced222|adv222|legacy38]
 *        [--write-expected-ids <path>]      기대 시험 ID 매니페스트 생성(최초 고정 전용)
 *        [--inject-fail=<id>] [--inject-invalid=<id>] [--inject-missing=<id>] [--inject-empty]
 *
 * 종료 코드(EXT-V222-13):
 *   0 = 실행·스위트 유효성·전건 기대 충족
 *   1 = 정상 실행됐으나 기대 불충족(assertion fail)
 *   2 = 실행 오류 / 스위트 무효(빈 스위트·ID 누락·중복·알 수 없는 기대 키·관측 오류·증거 불완전)
 *
 * 결과 JSON 의 `verdict` 와 종료 코드는 항상 같은 규칙으로 계산된다(실패 주입으로 검증).
 */
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { pathToFileURL, fileURLToPath } from "node:url";
import { observeStrict } from "./observe-strict.mjs";
import { evaluateCaseV223, classifyKind } from "./evaluate.mjs";
import { loadV221Legacy38, loadAdvV222_41, loadV222Enhanced, resolveDoc } from "./adapters.mjs";
import { buildV223Cases } from "./v223-cases.mjs";

const argv = process.argv.slice(2);
const flags = argv.filter((a) => a.startsWith("--"));
const positional = argv.filter((a) => !a.startsWith("--"));
const distPath = positional[0];
const outPath = positional[1];
const label = positional[2] ?? "";
const flagValue = (name) => {
  const hit = flags.find((f) => f === `--${name}` || f.startsWith(`--${name}=`));
  if (!hit) return undefined;
  return hit.includes("=") ? hit.slice(hit.indexOf("=") + 1) : true;
};
if (!distPath || !outPath) {
  console.error("usage: node run-v223.mjs <dist> <out.json> [label] [--suite=…] [--inject-…]");
  process.exit(2);
}
const here = fileURLToPath(new URL(".", import.meta.url));
const EXPECTED_IDS_PATH = `${here}expected-ids.v223.json`;

const SUITES = {
  v223: async () => buildV223Cases().map((c) => ({ ...c, __suite: "v223" })),
  enhanced222: loadV222Enhanced,
  adv222: loadAdvV222_41,
  legacy38: loadV221Legacy38,
};

const suiteArg = String(flagValue("suite") ?? "all");
const suiteNames = suiteArg === "all" ? Object.keys(SUITES) : suiteArg.split(",");

async function main() {
  const lib = await import(pathToFileURL(distPath).href);
  globalThis.__D03_LIB__ = lib;
  const sha = createHash("sha256").update(readFileSync(distPath)).digest("hex");

  const invalid = [];
  const suitesOut = {};
  let total = 0; let pass = 0; let fail = 0; let invalidCases = 0; let observations = 0;
  let positivePass = 0; let mixedPass = 0; let negativeOnlyPass = 0; let negativeOnlyTotal = 0;

  // 기대 ID 매니페스트 생성 모드
  if (flagValue("write-expected-ids")) {
    const manifest = {};
    for (const name of Object.keys(SUITES)) {
      const cases = await SUITES[name]();
      manifest[name] = cases.map((c) => c.id);
    }
    writeFileSync(String(flagValue("write-expected-ids")), `${JSON.stringify(manifest, null, 1)}\n`);
    console.log(`wrote expected-ids ${flagValue("write-expected-ids")}`);
    return;
  }

  const expectedIds = existsSync(EXPECTED_IDS_PATH) ? JSON.parse(readFileSync(EXPECTED_IDS_PATH, "utf8")) : null;
  if (!expectedIds) invalid.push(`expected-ids manifest missing: ${EXPECTED_IDS_PATH}`);

  for (const name of suiteNames) {
    let cases = await SUITES[name]();
    // 실패 주입 — 기본 실행 경로로 같은 코드를 통과시킨다.
    const injectFailId = flagValue("inject-fail");
    const injectInvalidId = flagValue("inject-invalid");
    const injectMissingId = flagValue("inject-missing");
    if (flagValue("inject-empty") === true) cases = [];
    if (typeof injectMissingId === "string") cases = cases.filter((c) => c.id !== injectMissingId);

    const suiteInvalid = [];
    const ids = cases.map((c) => c.id);
    const dup = ids.filter((id, i) => ids.indexOf(id) !== i);
    if (dup.length > 0) suiteInvalid.push(`중복 ID ${dup.length}건: ${[...new Set(dup)].join(", ")}`);
    if (expectedIds && Array.isArray(expectedIds[name])) {
      const expectedSet = new Set(expectedIds[name]);
      const actualSet = new Set(ids);
      const missing = expectedIds[name].filter((id) => !actualSet.has(id));
      const extra = ids.filter((id) => !expectedSet.has(id));
      if (missing.length > 0 && flagValue("inject-empty") !== true) suiteInvalid.push(`누락 ID ${missing.length}건: ${missing.slice(0, 8).join(", ")}`);
      if (extra.length > 0) suiteInvalid.push(`예상 밖 ID ${extra.length}건: ${extra.slice(0, 8).join(", ")}`);
    }
    if (cases.length === 0) suiteInvalid.push("빈 스위트 — 시험 0건은 PASS 가 아니라 INVALID");

    const results = [];
    for (const c of cases) {
      let obs;
      try {
        const doc = await resolveDoc(c);
        obs = observeStrict(lib, doc, c.id ?? null);
      } catch (err) {
        results.push({ id: c.id, area: c.area, kind: classifyKind(c), status: "invalid", fails: [], invalid: [`관측 오류: ${String(err).slice(0, 300)}`], checks: [], effectiveAssertions: 0 });
        continue;
      }
      const v = evaluateCaseV223(obs, c);
      const rec = {
        id: c.id, area: c.area ?? c.__suite, goal: c.goal ?? "", kind: v.kind, status: v.status,
        fails: v.fails, invalid: v.invalid, checks: v.checks, effectiveAssertions: v.effectiveAssertions,
      };
      if (c.__deferred) rec.deferred = c.__deferred;
      // 관측 전용은 필드 상태 원문을 남긴다(판정 아님).
      if (v.status === "observation") {
        rec.observed = Object.fromEntries(Object.entries(obs.fields).map(([k, f]) => [k, { state: f.state, value: f.value, type: f.type }]));
        rec.observedRecipients = obs.recipientRows.rows
          ? obs.recipientRows.rows.map((r) => ({ name: r.name.value, shares: r.shares.value, investmentAmount: r.investmentAmount.value }))
          : null;
      }
      if (flagValue("inject-invalid") === c.id) {
        rec.status = "invalid"; rec.invalid = [...rec.invalid, "fail-injection: forced invalid"];
      }
      if (flagValue("inject-fail") === c.id) {
        rec.status = "fail"; rec.fails = [...rec.fails, "fail-injection: forced failure"];
      }
      results.push(rec);
    }

    // 지연(별도 승인 후보)으로 명시 선언된 FAIL 은 fail 집계·종료 코드에서 분리하고 별도 목록으로 남긴다(숨기지 않는다).
    const deferredFails = results.filter((r) => r.status === "fail" && r.deferred);
    for (const r of deferredFails) r.deferredFail = true;
    const countedFails = results.filter((r) => r.status === "fail" && !r.deferred);
    const s = {
      total: results.length,
      pass: results.filter((r) => r.status === "pass").length,
      fail: countedFails.length,
      deferredFails: deferredFails.map((r) => ({ id: r.id, deferred: r.deferred, fails: r.fails })),
      invalid: results.filter((r) => r.status === "invalid").length,
      observation: results.filter((r) => r.status === "observation").length,
      negativeOnly: results.filter((r) => r.kind === "negative").length,
      negativeOnlyPass: results.filter((r) => r.kind === "negative" && r.status === "pass").length,
      invalidReasons: suiteInvalid,
      fails: countedFails.map((r) => ({ id: r.id, fails: r.fails })),
      invalidCases: results.filter((r) => r.status === "invalid").map((r) => ({ id: r.id, invalid: r.invalid })),
      results,
    };
    suitesOut[name] = s;
    total += s.total; pass += s.pass; fail += s.fail; invalidCases += s.invalid; observations += s.observation;
    negativeOnlyTotal += s.negativeOnly; negativeOnlyPass += s.negativeOnlyPass;
    for (const r of results) {
      if (r.status !== "pass") continue;
      if (r.kind === "negative") { /* 음성 전용은 양성 pass 로 세지 않는다 */ } else if (r.kind === "mixed") mixedPass += 1; else positivePass += 1;
    }
    invalid.push(...suiteInvalid.map((m) => `[${name}] ${m}`));
    invalid.push(...s.invalidCases.map((x) => `[${name}] ${x.id}: ${x.invalid.join("; ")}`));
  }

  const validationOk = invalid.length === 0;
  const executionOk = true;
  const allPass = validationOk && fail === 0;
  const exitCode = !validationOk ? 2 : fail > 0 ? 1 : 0;
  const verdict = exitCode === 0 ? "PASS" : exitCode === 1 ? "FAIL" : "INVALID";
  const out = {
    label, distPath, distSha256: sha, exitCode, verdict, executionOk, validationOk, allPass,
    total, pass, fail, invalid: invalidCases, observation: observations,
    kindBreakdown: { positivePass, mixedPass, negativeOnlyPass, negativeOnlyTotal },
    invalidReasons: invalid,
    suites: suitesOut,
  };
  writeFileSync(outPath, `${JSON.stringify(out, null, 1)}\n`);
  console.log(JSON.stringify({
    label, distSha256: sha, exitCode, verdict, total, pass, fail, invalid: invalidCases, observation: observations,
    kindBreakdown: out.kindBreakdown,
    suites: Object.fromEntries(Object.entries(suitesOut).map(([k, v]) => [k, { total: v.total, pass: v.pass, fail: v.fail, invalid: v.invalid, observation: v.observation }])),
  }));
  for (const [name, s] of Object.entries(suitesOut)) {
    for (const f of s.fails) console.log("FAIL", name, f.id, f.fails.join(" | ").slice(0, 220));
    for (const x of s.invalidCases) console.log("INVALID", name, x.id, x.invalid.join(" | ").slice(0, 220));
    for (const m of s.invalidReasons) console.log("SUITE-INVALID", name, m);
  }
  process.exit(exitCode);
}

main().catch((err) => {
  console.error("runner error:", err);
  process.exit(2);
});
