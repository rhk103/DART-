// D-03 P2-R6-A — ZE-01~18 반례 실측 기록기.
// Usage: node ze_repro.mjs <tree> <out.json> <phase>
// 지정 트리(artifacts/api-server/dist)의 실제 제품 판독기로 ZE 시험 파일을 실행해 TAP 결과를 JSON 으로 저장한다.
import { spawnSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import path from "node:path";

const tree = process.argv[2];
const outPath = process.argv[3];
const phase = process.argv[4] ?? "unknown";
const apiDir = path.join(tree, "artifacts/api-server");
const testFile = path.join(apiDir, "test/d03-r6a-finance-identity-ze.test.mjs");

const run = spawnSync(process.execPath, ["--experimental-strip-types", "--test", "--test-reporter=tap", testFile], {
  cwd: apiDir,
  env: { ...process.env, NODE_ENV: "test", DATABASE_URL: process.env.DATABASE_URL || "postgres://r6a:r6a@127.0.0.1:5497/r6a" },
  encoding: "utf8",
  timeout: 300_000,
});

const stdout = run.stdout ?? "";
const stderr = run.stderr ?? "";
const cases = [];
const blocks = stdout.split(/\n(?=(?:ok|not ok) \d+ - )/);
for (const block of blocks) {
  const m = block.match(/^(ok|not ok) (\d+) - ([^\n]+)/);
  if (!m) continue;
  const name = m[3];
  const id = (name.match(/^ZE-\d+/) ?? [null])[0];
  const errInline = block.match(/error: '([^\n]*)/);
  const errBlock = block.match(/error: \|-\n([\s\S]*?)\n\s+code:/);
  cases.push({
    id,
    name,
    status: m[1] === "ok" ? "PASS" : "FAIL",
    error: errInline ? errInline[1].slice(0, 600) : errBlock ? errBlock[1].trim().slice(0, 600) : null,
  });
}
const tally = {
  total: cases.length,
  pass: cases.filter((c) => c.status === "PASS").length,
  fail: cases.filter((c) => c.status === "FAIL").length,
};
const payload = {
  phase,
  tree,
  date: new Date().toISOString(),
  tally,
  passedIds: cases.filter((c) => c.status === "PASS").map((c) => c.id),
  failedIds: cases.filter((c) => c.status === "FAIL").map((c) => c.id),
  cases,
  exitCode: run.status,
  stderrTail: stderr.slice(-800),
};
writeFileSync(outPath, JSON.stringify(payload, null, 1) + "\n");
console.log(`${phase}: total=${tally.total} pass=${tally.pass} fail=${tally.fail} -> ${outPath}`);
