/**
 * D-03 v2.2.1 독립 적대 재검수 — 독립 반례 실행기.
 *
 * 사용:
 *   node run-adv.mjs <dist/dart-bot/dart-client.mjs> <out.json> [label]
 *
 * 결과 JSON: { label, distPath, distSha256, total, pass, fail, results: [{id, area, goal, pass, fails, obs}] }
 */
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { buildCases } from "./adv-cases.mjs";
import { distSha256, observeCase, evaluateCase } from "./adv-evaluate.mjs";

const distPath = process.argv[2];
const outPath = process.argv[3];
const label = process.argv[4] ?? "";
if (!distPath || !outPath) {
  console.error("usage: node run-adv.mjs <dist dart-client.mjs> <out.json> [label]");
  process.exit(2);
}
const lib = await import(pathToFileURL(distPath).href);
const sha = distSha256(distPath);
const cases = buildCases();
const results = [];
for (const c of cases) {
  let obs;
  try {
    obs = observeCase(lib, c);
  } catch (err) {
    obs = { error: String(err).slice(0, 400) };
  }
  const fails = evaluateCase(obs, c.expect);
  results.push({ id: c.id, area: c.area, goal: c.goal, pass: fails.length === 0, fails, obs });
}
const pass = results.filter((r) => r.pass).length;
const out = { label, distPath, distSha256: sha, total: results.length, pass, fail: results.length - pass, results };
writeFileSync(outPath, `${JSON.stringify(out, null, 1)}\n`);
console.log(JSON.stringify({ label, distSha256: sha, total: out.total, pass: out.pass, fail: out.fail }));
for (const r of results.filter((x) => !x.pass)) console.log("FAIL", r.id, r.fails.join(" | "));
