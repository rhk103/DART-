#!/usr/bin/env node
/**
 * D-03 R2-C — equivalent new mutation runner for P1-D / P2-A (original definitions not preserved).
 * Each mutation is explicitly marked `equivalent_new_mutation: true` (NOT the original definition re-execution).
 * Usage: node run_equiv_mutations.mjs <api-server-tree> <defs.json> <out.json> [--only=ID,ID]
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { execFileSync, spawnSync } from "node:child_process";

const [treeArg, defsArg, outArg, ...flags] = process.argv.slice(2);
const TREE = path.resolve(treeArg);
const DEFS = JSON.parse(fs.readFileSync(defsArg, "utf8")).defs;
const ONLY = (flags.find((f) => f.startsWith("--only="))?.slice(7).split(",").filter(Boolean)) ?? null;
const target = ONLY ? DEFS.filter((d) => ONLY.includes(d.id)) : DEFS;
const DIST_CLIENT = path.join(TREE, "dist/dart-bot/dart-client.mjs");
const SHA = (b) => createHash("sha256").update(b).digest("hex");
const shaFile = (p) => SHA(fs.readFileSync(p));
const EGRESS = "/workspace/.tmp/d03_r2c/scripts/f1/f1_egress_guard.mjs";

const build = () => {
  const r = spawnSync(process.execPath, ["./build.mjs"], {
    cwd: TREE,
    env: { ...process.env, NODE_ENV: "production", PATH: `/workspace/.tools/node22/bin:${process.env.PATH ?? "/usr/bin:/bin"}` },
    encoding: "utf8",
    timeout: 120000,
  });
  if (r.status !== 0) throw new Error(`build failed rc=${r.status}: ${(r.stderr || r.stdout || "").slice(-500)}`);
  return (r.stdout || "").trim().split("\n").slice(-1)[0];
};

function parseTap(text) {
  const tap = { tests: 0, pass: 0, fail: 0, skipped: 0 };
  const failures = [];
  for (const line of text.split("\n")) {
    let m = /^# (tests|pass|fail|skipped) (\d+)$/.exec(line);
    if (m) { tap[m[1]] = Number(m[2]); continue; }
    m = /^not ok \d+ - (.*)$/.exec(line);
    if (m) failures.push(m[1]);
  }
  return { tap, failures };
}

function runTest(testFile) {
  const r = spawnSync(process.execPath, [
    "--experimental-strip-types", "--test", "--test-force-exit", "--test-reporter=tap", "--test-timeout=120000", testFile,
  ], {
    cwd: TREE,
    env: {
      PATH: "/workspace/.tools/node22/bin:/usr/local/bin:/usr/bin:/bin",
      HOME: "/workspace", LANG: "C.UTF-8", NO_COLOR: "1", FORCE_COLOR: "0",
      NODE_ENV: "test",
      DATABASE_URL: "postgres://r2c:r2c@127.0.0.1:5499/r2c_dummy",
      SESSION_SECRET: "dart-test-session-secret",
      TELEGRAM_BOT_TOKEN: "123456789:dart-test-bot-token",
      GEMINI_API_KEY: "dart-test-gemini-key",
      DART_API_KEY: "dart-test-dart-key",
      TELEGRAM_CHUNK_RETRY: "off",
      NODE_OPTIONS: `--import ${EGRESS}`,
    },
    encoding: "utf8",
    timeout: 180000,
    maxBuffer: 64 * 1024 * 1024,
  });
  const text = `${r.stdout ?? ""}\n${r.stderr ?? ""}`;
  const { tap, failures } = parseTap(text);
  return { exitCode: r.status, tap, failures, text };
}

const out = { schema: "d03-r2c-equivalent-new-mutations-v1", startedAt: new Date().toISOString(), tree: TREE,
  note: "모든 항목은 원본 변이 정의가 동결 패키지에 보존되지 않아 R2-C에서 새로 작성한 동등 변이다(equivalent_new_mutation=true). 원본 변이의 동일 재실행이 아니다.",
  baseline: {}, mutations: [], summary: {} };

build();
const baselineDist = shaFile(DIST_CLIENT);
out.baseline.distClientSha256 = baselineDist;
for (const testFile of [...new Set(target.map((d) => d.test))]) {
  const r = runTest(testFile);
  out.baseline[testFile] = { exitCode: r.exitCode, tap: r.tap, failures: r.failures };
  if (r.tap.fail !== 0 || r.exitCode !== 0) {
    console.log(`BASELINE_FAIL ${testFile} ${JSON.stringify(r.tap)} ${r.failures.join("; ")}`);
    fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
    process.exit(5);
  }
  console.log(`BASELINE_PASS ${testFile} ${JSON.stringify(r.tap)}`);
}

for (const d of target) {
  const filePath = path.join(TREE, d.file);
  const original = fs.readFileSync(filePath, "utf8");
  const originalSha = SHA(Buffer.from(original, "utf8"));
  const count = original.split(d.find).length - 1;
  const rec = {
    id: d.id, group: d.group, file: d.file, test: d.test, note: d.note, originalFile: d.originalFile ?? null,
    equivalent_new_mutation: true, equivalence: d.equivalence ?? null,
    findMatches: count, originalFileSha256: originalSha, originalDistClientSha256: baselineDist,
  };
  if (count !== 1) {
    rec.error = `find-count-${count}`; rec.killed = false; rec.restoreOk = true;
    out.mutations.push(rec); console.log(`ANCHOR_FAIL ${d.id} count=${count}`);
    continue;
  }
  try {
    const idx = original.indexOf(d.find);
    const mutated = original.slice(0, idx) + d.replace + original.slice(idx + d.find.length);
    rec.mutatedFileSha256 = SHA(Buffer.from(mutated, "utf8"));
    fs.writeFileSync(filePath, mutated);
    rec.buildStamp = build();
    rec.mutatedDistClientSha256 = shaFile(DIST_CLIENT);
    rec.mutatedDistChanged = rec.mutatedDistClientSha256 !== baselineDist;
    const r = runTest(d.test);
    rec.testExitCode = r.exitCode;
    rec.tap = r.tap;
    rec.failedTests = r.failures;
    rec.failedTestCount = r.tap.fail;
    rec.killed = r.tap.fail > 0;
    rec.killEvidence = rec.killed ? `TAP fail=${r.tap.fail} (${r.failures.slice(0, 3).join(" | ")})` : `SURVIVED (tap=${JSON.stringify(r.tap)}, exit=${r.exitCode})`;
    if (r.exitCode !== 0 && r.tap.tests === 0) rec.testError = (r.text || "").slice(-800);
  } catch (e) {
    rec.error = String(e?.message ?? e).slice(0, 500);
    rec.killed = false;
  } finally {
    fs.writeFileSync(filePath, original);
    rec.restoredFileSha256 = shaFile(filePath);
    rec.restoreOk = rec.restoredFileSha256 === originalSha;
    try {
      rec.restoreBuildStamp = build();
      rec.restoredDistClientSha256 = shaFile(DIST_CLIENT);
      rec.distRestored = rec.restoredDistClientSha256 === baselineDist;
    } catch (e) {
      rec.distRestored = false; rec.restoreError = String(e?.message ?? e).slice(0, 300);
    }
  }
  out.mutations.push(rec);
  console.log(`${rec.killed ? "KILLED" : "SURVIVED"} ${rec.id} restore=${rec.restoreOk} distRestored=${rec.distRestored} fail=${rec.tap?.fail ?? "?"} ${rec.killed ? rec.failedTests?.slice(0, 2).join(" | ") : (rec.error ?? "")}`);
  fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
}

out.finishedAt = new Date().toISOString();
out.summary = {
  total: out.mutations.length,
  killed: out.mutations.filter((m) => m.killed).length,
  survived: out.mutations.filter((m) => !m.killed).map((m) => m.id),
  restoreAllOk: out.mutations.every((m) => m.restoreOk === true),
  distRestoreAllOk: out.mutations.every((m) => m.distRestored === true),
  baselineDistClientSha256: baselineDist,
  finalDistClientSha256: shaFile(DIST_CLIENT),
  finalMatchesBaseline: shaFile(DIST_CLIENT) === baselineDist,
};
fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
console.log(`SUMMARY ${JSON.stringify(out.summary)}`);
process.exit(out.summary.killed === out.summary.total && out.summary.restoreAllOk && out.summary.distRestoreAllOk && out.summary.finalMatchesBaseline ? 0 : 1);
