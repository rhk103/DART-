#!/usr/bin/env node
/**
 * D-03 v2.2.4 독립 적대 재검수 — 독립 반례 실행기.
 *
 * 사용: node run-adv-v224.mjs <dist/dart-bot/dart-client.mjs> <out.json> [label]
 * 결과: { label, distPath, distSha256, total, pass, fail, invalid, results: [...] }
 */
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { buildCases } from "./adv-v224-cases.mjs";
import { distSha256, observeDoc, evaluateCase } from "./adv-v224-evaluate.mjs";

const distPath = process.argv[2];
const outPath = process.argv[3];
const label = process.argv[4] ?? "";
if (!distPath || !outPath) {
  console.error("usage: node run-adv-v224.mjs <dist dart-client.mjs> <out.json> [label]");
  process.exit(2);
}
const lib = await import(pathToFileURL(distPath).href);
const sha = distSha256(distPath);
const cases = buildCases();
const results = [];
for (const c of cases) {
  let obs;
  try {
    if (c.docs) {
      obs = {};
      for (const [k, doc] of Object.entries(c.docs)) obs[k] = observeDoc(lib, doc);
    } else {
      obs = observeDoc(lib, c.doc);
    }
  } catch (err) {
    obs = { error: String(err).slice(0, 400) };
  }
  const v = evaluateCase(obs, c);
  results.push({ id: c.id, area: c.area, goal: c.goal, note: c.note ?? null, status: v.status, fails: v.fails ?? [], checks: v.checks ?? 0, obs });
}
const pass = results.filter((r) => r.status === "pass").length;
const invalid = results.filter((r) => r.status === "invalid").length;
const fail = results.length - pass - invalid;
const out = { label, distPath, distSha256: sha, total: results.length, pass, fail, invalid, results };
writeFileSync(outPath, `${JSON.stringify(out, null, 1)}\n`);
console.log(JSON.stringify({ label, distSha256: sha, total: out.total, pass, fail, invalid }));
for (const r of results.filter((x) => x.status !== "pass")) console.log(r.status.toUpperCase(), r.id, r.fails.join(" | ").slice(0, 300));
