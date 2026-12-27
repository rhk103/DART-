#!/usr/bin/env node
/**
 * TG-00~15 실행기.
 * usage: node tests/run-tg.mjs --kit=<검수기 키트 경로> --out=<결과 JSON 경로> [--label=before|after] [--classifier=<분류기 경로>] [--precommit=<선동결 파일>]
 *
 * 수정 전(동결 v2.2.6 키트)과 수정 후(교정 키트)에 같은 하네스를 실행하고 결과를 파일로 남긴다.
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { runTgSuite, kitFingerprint, sha256File } from "./tg-suite.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const args = Object.fromEntries(
  process.argv.slice(2).map((a) => {
    const m = a.match(/^--([^=]+)=?(.*)$/);
    return m ? [m[1], m[2] || "true"] : [a, "true"];
  })
);

if (!args.kit || !args.out) {
  console.error("usage: node tests/run-tg.mjs --kit=<kitDir> --out=<jsonPath> [--label=before|after] [--classifier=<path>] [--precommit=<path>]");
  process.exit(2);
}

const kitDir = path.resolve(args.kit);
const outPath = path.resolve(args.out);
const label = args.label ?? "run";
const precommitPath = path.resolve(args.precommit ?? path.join(HERE, "tg-01-15-precommit.json"));
const classifierPath = args.classifier ? path.resolve(args.classifier) : null;

const precommitSha256 = sha256File(precommitPath);
const precommit = JSON.parse(fs.readFileSync(precommitPath, "utf8"));

const suite = await runTgSuite({ kitDir, classifierPath });
const output = {
  schema: "v227e-tg-01-15-before-after-v1",
  label,
  executedAt: new Date().toISOString(),
  precommit: { path: precommitPath, sha256: precommitSha256, schema: precommit.schema, testIds: precommit.tests.map((t) => t.id) },
  kitDir,
  kitFingerprint: kitFingerprint(kitDir),
  summary: suite.summary,
  cases: suite.cases,
};

fs.mkdirSync(path.dirname(outPath), { recursive: true });
fs.writeFileSync(outPath, JSON.stringify(output, null, 1));

console.log(`[${label}] kit=${kitDir}`);
console.log(`precommit sha256=${precommitSha256}`);
for (const c of suite.cases) {
  console.log(`  ${c.status} ${c.id} — ${c.title}`);
}
console.log(`TOTAL PASS ${suite.summary.pass} / FAIL ${suite.summary.fail} (cases ${suite.summary.total}) failed=${suite.summary.failedIds.join(",") || "-"}`);
process.exitCode = suite.summary.fail === 0 ? 0 : 1;
