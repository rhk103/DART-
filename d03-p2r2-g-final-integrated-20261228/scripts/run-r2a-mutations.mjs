/**
 * D-03 P2-R2-A 신규 변이 검증 — 교정 규칙별 1곳 치환 → 재빌드 → 담당 시험 → 원복 → 재빌드 → 지문 대조.
 * 사용: node run-r2a-mutations.mjs
 */
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync, lstatSync, writeFileSync, mkdirSync } from "node:fs";
import path from "node:path";

const TREE = "/workspace/.tmp/d03_r2g/dart";
const API = path.join(TREE, "artifacts/api-server");
const OUT = "/workspace/.tmp/d03_r2g/results/r2a-mutations";
const SRC = path.join(API, "src/dart-bot/parse/table-event-attribution.ts");
mkdirSync(OUT, { recursive: true });

const sha = (file) => createHash("sha256").update(readFileSync(file)).digest("hex");

function walk(dir, base = dir, out = []) {
  for (const name of readdirSync(dir).sort()) {
    const full = path.join(dir, name);
    const st = lstatSync(full);
    if (st.isDirectory()) walk(full, base, out);
    else if (st.isFile()) out.push(path.relative(base, full));
  }
  return out;
}
function normalizedDistFingerprint() {
  const dist = path.join(API, "dist");
  const manifest = walk(dist).map((rel) => {
    let buf = readFileSync(path.join(dist, rel));
    if (/\.m?js$/.test(rel)) {
      const text = buf.toString("utf8")
        .replace(/version=\d{8}-\d{4} commit=[0-9a-f]+ buildTime=[^"'\n]+/g, "STAMP")
        .replace(/20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00/g, "TIME")
        .replace(/commit=[0-9a-f]{7,40}/g, "commit=SHA")
        .replace(/20\d{2}\d{2}\d{2}-\d{4}/g, "VERSION");
      buf = Buffer.from(text, "utf8");
    }
    return `${createHash("sha256").update(buf).digest("hex")}  ${rel}`;
  }).sort();
  return createHash("sha256").update(manifest.join("\n") + "\n").digest("hex");
}
function build() {
  execFileSync(process.execPath, ["./build.mjs"], { cwd: API, stdio: "pipe" });
}
function runTest(testFile) {
  try {
    const out = execFileSync(process.execPath, ["--experimental-strip-types", "--test", testFile], {
      cwd: API, env: { ...process.env, NODE_ENV: "test", DATABASE_URL: "postgres://r2a:r2a@127.0.0.1:5497/r2a" }, stdio: "pipe",
    }).toString();
    return { exit: 0, out };
  } catch (error) {
    return { exit: error.status ?? 1, out: String(error.stdout ?? "") + String(error.stderr ?? "") };
  }
}
function failedNames(out) {
  return out.split("\n").filter((line) => line.startsWith("not ok ")).map((line) => line.replace(/^not ok \d+ - /, ""));
}

const original = readFileSync(SRC, "utf8");
const baseline = {
  sourceHash: sha(SRC),
  distFingerprint: normalizedDistFingerprint(),
};
build();
baseline.distFingerprint = normalizedDistFingerprint();

const mutations = [
  {
    id: "R2A-MUT-01",
    description: "미표제 타 사건 정정표 제외를 해제한다(판정은 남기고 Z90-2 제외 구역만 제거)",
    find: "    const excluded = decision !== \"CURRENT_EVENT\";",
    replace: "    const excluded = false;",
    tests: ["test/d03-r2a-event-attribution.test.mjs"],
  },
  {
    id: "R2A-MUT-02",
    description: "제목 없는 정상 현재 정정표의 긍정 귀속(유일한 현재 사건 구조)을 제거한다 — 모든 미표제 정정표를 제외",
    find: "    } else if (docEvent === \"unknown\" || docEvent === candidate.securityRole) {",
    replace: "    } else if (false) {",
    tests: ["test/d03-r1b-price-conflict.test.mjs", "test/d03-p2a-price-regression.test.mjs"],
  },
];

const results = [];
for (const mutation of mutations) {
  if (!original.includes(mutation.find)) throw new Error(`${mutation.id}: 치환 대상이 없다`);
  const mutated = original.replace(mutation.find, mutation.replace);
  writeFileSync(SRC, mutated, "utf8");
  let buildError = null;
  try { build(); } catch (error) { buildError = String(error.stderr ?? error); }
  const testRuns = mutation.tests.map((testFile) => {
    const result = runTest(testFile);
    const outFile = path.join(OUT, `${mutation.id}-${path.basename(testFile)}.log`);
    writeFileSync(outFile, result.out, "utf8");
    return { testFile, exit: result.exit, failed: failedNames(result.out).slice(0, 20), failedCount: failedNames(result.out).length };
  });
  // 원복 → 재빌드 → 지문 대조
  writeFileSync(SRC, original, "utf8");
  build();
  const restoredSource = sha(SRC) === baseline.sourceHash;
  const restoredDist = normalizedDistFingerprint() === baseline.distFingerprint;
  const killed = !buildError && testRuns.some((run) => run.exit !== 0 && run.failedCount > 0);
  results.push({
    id: mutation.id,
    description: mutation.description,
    killed,
    verdict: killed ? "KILLED" : "SURVIVED",
    buildError,
    tests: testRuns,
    restore: { sourceMatch: restoredSource, distFingerprintMatch: restoredDist, distFingerprint: baseline.distFingerprint },
  });
  console.log(`${mutation.id}: ${killed ? "KILLED" : "SURVIVED"} — restored source=${restoredSource} dist=${restoredDist}`);
  for (const run of testRuns) console.log(`   ${run.testFile}: exit=${run.exit} failed=${run.failedCount} [${run.failed.slice(0, 4).join(" | ")}]`);
}

const summary = { baseline, results, allKilled: results.every((r) => r.killed), allRestored: results.every((r) => r.restore.sourceMatch && r.restore.distFingerprintMatch) };
writeFileSync(path.join(OUT, "mutation-verification.json"), JSON.stringify(summary, null, 2) + "\n");
console.log(JSON.stringify({ allKilled: summary.allKilled, allRestored: summary.allRestored }));
