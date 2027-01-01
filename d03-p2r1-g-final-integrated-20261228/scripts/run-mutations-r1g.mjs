#!/usr/bin/env node
/**
 * D-03 P2-R1-B — 개별 방어 규칙 변이 4종 검증 러너.
 *  · 격리 P2-G 트리의 소스 1곳만 정확히 바꾼 뒤 dist·RC2 번들을 다시 빌드한다.
 *  · 담당 시험(`test/d03-r1b-rc2-semantic.test.mjs`)이 검출(KILLED)하는지 기록한다.
 *  · 동결 RC2 관측기(16건)도 같은 변이 번들로 실행해 "동결 시험은 가려진다"는 대조를 남긴다.
 *  · 원복 후 dist(정규화 지문)·RC2 번들·소스 해시가 기준선과 일치하는지 확인한다.
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";

const ROOT = "/workspace/.tmp/d03_r1g/mut-r1b";
const TREE = "/workspace/.tmp/d03_r1g/dart";
const API = path.join(TREE, "artifacts/api-server");
const OUT = "/workspace/.tmp/d03_r1g/mut-r1b/out";
const OUT_RESULTS = path.join(OUT, "results/mutations");
const OUT_LOGS = path.join(OUT, "logs/mutations");
fs.mkdirSync(OUT_RESULTS, { recursive: true });
fs.mkdirSync(OUT_LOGS, { recursive: true });

const NODE = process.execPath;
const SPEC = "/workspace/downloads/d03-v228-rc2-impl-20261227/tests/spec/frozen-v228rc2-safety-spec.json";
const OBSERVER = "/workspace/downloads/d03-v228-rc2-impl-20261227/tests/observe-rc2-safety-spec.mjs";
const BUILDER = "/workspace/downloads/d03-v228-rc2-impl-20261227/tests/build-rc2-bundles.mjs";
const PUBLIC_BUILDER = "/workspace/downloads/d03-v228-rc2-impl-20261227/tests/build-public-projection-bundle.mjs";
const SEMANTIC_TEST = path.join(API, "test/d03-r1b-rc2-semantic.test.mjs");

const sha = (buf) => createHash("sha256").update(buf).digest("hex");
const run = (cmd, args, opts = {}) => {
  const res = spawnSync(cmd, args, { encoding: "utf8", maxBuffer: 64 * 1024 * 1024, ...opts });
  return { status: res.status, stdout: res.stdout ?? "", stderr: res.stderr ?? "" };
};

function buildDist() {
  const r = run(NODE, ["./build.mjs"], { cwd: API });
  if (r.status !== 0) throw new Error(`build failed: ${r.stderr || r.stdout}`);
  return r;
}

function buildBundles(outDir) {
  fs.rmSync(outDir, { recursive: true, force: true });
  fs.mkdirSync(outDir, { recursive: true });
  const r1 = run(NODE, [BUILDER, TREE, outDir]);
  if (r1.status !== 0) throw new Error(`bundle failed: ${r1.stderr}`);
  const r2 = run(NODE, [PUBLIC_BUILDER, path.join(API, "src/routes/public.ts"), path.join(outDir, "bundles/public-projection-v228rc2.mjs")]);
  if (r2.status !== 0) throw new Error(`public bundle failed: ${r2.stderr}`);
  return {
    probe: sha(fs.readFileSync(path.join(outDir, "dist-v228-rc2-internal.mjs"))),
    service: sha(fs.readFileSync(path.join(outDir, "bundles/service-v228rc2.mjs"))),
    inspector: sha(fs.readFileSync(path.join(outDir, "bundles/inspector-model-v228rc2.mjs"))),
    publicProjection: sha(fs.readFileSync(path.join(outDir, "bundles/public-projection-v228rc2.mjs"))),
  };
}

function normalizeDistText(buf) {
  let text = buf.toString("utf8");
  text = text.replace(/20\d{6}-\d{4}/g, "<BUILD_VERSION>");
  text = text.replace(/20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00/g, "<BUILD_TIME>");
  return Buffer.from(text, "utf8");
}

function distFingerprint() {
  const distDir = path.join(API, "dist");
  const files = [];
  const walk = (dir) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const p = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(p);
      else files.push(p);
    }
  };
  walk(distDir);
  files.sort();
  const list = files.map((p) => {
    const rel = path.relative(API, p);
    const raw = fs.readFileSync(p);
    const isText = /\.(mjs|js|json|map|txt)$/.test(p);
    const hash = sha(isText ? normalizeDistText(raw) : raw);
    return `${hash}  ${rel}`;
  });
  return { fileCount: files.length, list: list.join("\n") + "\n", sha256: sha(Buffer.from(list.join("\n") + "\n")) };
}

function sourceHash(relPath) {
  return sha(fs.readFileSync(path.join(TREE, relPath)));
}

const MUTATIONS = [
  {
    id: "MUT-01",
    label: "PARTIAL 보호만 제거",
    file: "artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts",
    dedicated: "RC2-COVERAGE",
    find: `  if (a.recipientCoverage === "CONFIRMED_EMPTY" && a.recipientCount === 0) {
    return { decision: "REPLACE_EMPTY", reason: "coverage-confirmed-empty" };
  }
  return { decision: "HOLD", reason: \`coverage:\${a.recipientCoverage}\` };`,
    replace: `  if (a.recipientCoverage === "PARTIAL" && a.recipientCount > 0) {
    return { decision: "REPLACE", reason: "coverage-partial-allowed" };
  }
  if (a.recipientCoverage === "CONFIRMED_EMPTY" && a.recipientCount === 0) {
    return { decision: "REPLACE_EMPTY", reason: "coverage-confirmed-empty" };
  }
  return { decision: "HOLD", reason: \`coverage:\${a.recipientCoverage}\` };`,
  },
  {
    id: "MUT-02",
    label: "물리 키 불일치 보호만 제거 (index·이름 fallback 연결)",
    file: "artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts",
    dedicated: "RC2-SEMANTIC-C01",
    find: `    if (matched.length === 1) return { decided: matched[0]!, basis: "physical-key" };
    if (matched.length === 0) return { decided: null, basis: "physical-key-mismatch" };
    return { decided: null, basis: "ambiguous-physical-key" };`,
    replace: `    if (matched.length === 1) return { decided: matched[0]!, basis: "physical-key" };
    if (matched.length === 0) {
      const byName = decisions.filter((entry) => compactName(entry.name) === compactName(rowName));
      const fallback = byName.find((entry) => entry.index === finalIndex) ?? decisions.find((entry) => entry.index === finalIndex) ?? null;
      if (fallback) return { decided: fallback, basis: "index-name" };
      return { decided: null, basis: "physical-key-mismatch" };
    }
    return { decided: null, basis: "ambiguous-physical-key" };`,
  },
  {
    id: "MUT-03",
    label: "중복 물리 키 보호만 제거 (첫 결정 자동 채택)",
    file: "artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts",
    dedicated: "RC2-SEMANTIC-C02",
    find: `    if (matched.length === 1) return { decided: matched[0]!, basis: "physical-key" };
    if (matched.length === 0) return { decided: null, basis: "physical-key-mismatch" };
    return { decided: null, basis: "ambiguous-physical-key" };`,
    replace: `    if (matched.length === 1) return { decided: matched[0]!, basis: "physical-key" };
    if (matched.length === 0) return { decided: null, basis: "physical-key-mismatch" };
    return { decided: matched[0]!, basis: "physical-key" };`,
  },
  {
    id: "MUT-04",
    label: "미입증 구체 회차 HOLD만 제거",
    file: "artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts",
    dedicated: "RC2-AUTH-NEG",
    find: `    if (!incomingProven && !storedProven && (incomingConcrete || storedConcrete)) {
      return {
        mode: "UNRESOLVED_HOLD",
        reason: \`same-event-round-unproven:incoming=\${roundEvidence.provenance ?? "missing"}:\${roundEvidence.confidence}:stored=\${storedEvidence?.provenance ?? "missing"}:\${storedEvidence?.confidence ?? "absent"}\`,
        roundEvidence,
        roundAuthority,
      };
    }`,
    replace: `    // MUT-04: 미입증 구체 회차 HOLD 제거 — SAME_EVENT_REFRESH 로 통과한다.`,
  },
];

function parseTapFailures(tap) {
  const out = [];
  const lines = tap.split("\n");
  for (let i = 0; i < lines.length; i += 1) {
    const m = lines[i].match(/^not ok \d+ - (.+)$/);
    if (m) {
      const details = [];
      for (let j = i + 1; j < Math.min(i + 40, lines.length) && !/^ok \d+ - |^not ok \d+ - /.test(lines[j]); j += 1) {
        if (/error:|expected:|actual:|message:/.test(lines[j])) details.push(lines[j].trim());
      }
      out.push({ name: m[1], details: details.slice(0, 8) });
    }
  }
  return out;
}

function runSemantic(tag) {
  const r = run(NODE, ["--test", "test/d03-r1b-rc2-semantic.test.mjs"], { cwd: API });
  fs.writeFileSync(path.join(OUT_LOGS, `semantic-${tag}.log`), r.stdout + r.stderr);
  return { status: r.status, failures: parseTapFailures(r.stdout), summary: (r.stdout.match(/^# (tests|pass|fail) \d+$/gm) ?? []).join(" ") };
}

function runFrozen(tag, bundleDir) {
  const outJson = path.join(OUT_RESULTS, `rc2-frozen-${tag}.json`);
  const r = run(NODE, [OBSERVER, outJson, `--label=${tag}`], {
    env: { ...process.env, RC2_BUNDLE_DIR: bundleDir, RC2_SPEC: SPEC },
  });
  fs.writeFileSync(path.join(OUT_LOGS, `rc2-frozen-${tag}.log`), r.stdout + r.stderr);
  let failed = [];
  try {
    const j = JSON.parse(fs.readFileSync(outJson, "utf8"));
    failed = j.results.filter((x) => x.status !== "PASS").map((x) => ({ id: x.id, failedChecks: x.failedChecks }));
  } catch { /* ignore */ }
  return { status: r.status, failed };
}

// ── 기준선 ─────────────────────────────────────────────────────────────
buildDist();
const baselineDist = distFingerprint();
const baselineFrozenJson = path.join(OUT, "results/rc2-frozen-r1g-baseline.json");
const baselineSemantic = JSON.parse(fs.readFileSync(path.join(OUT, "results/rc2-semantic-p2g.json"), "utf8"));
const bundlesDirBaseline = path.join(ROOT, "bundles_mut_baseline");
const baselineBundles = buildBundles(bundlesDirBaseline);
const fileBackups = new Map();
for (const mut of MUTATIONS) {
  if (!fileBackups.has(mut.file)) fileBackups.set(mut.file, fs.readFileSync(path.join(TREE, mut.file)));
}
const baselineSourceHashes = Object.fromEntries([...fileBackups.keys()].map((f) => [f, sourceHash(f)]));

const report = {
  schema: "d03-r1b-mutation-verification-v1",
  generatedAt: new Date().toISOString(),
  baseline: {
    distFileCount: baselineDist.fileCount,
    distNormalizedFingerprint: baselineDist.sha256,
    bundles: baselineBundles,
    sourceHashes: baselineSourceHashes,
    semantic: baselineSemantic,
    frozen: { p1d: "16/16 PASS (results/rc2-frozen-p1d.json)", p2g: "14/16 PASS (C01·C02 FAIL)" },
  },
  mutations: [],
};

for (const mut of MUTATIONS) {
  const srcPath = path.join(TREE, mut.file);
  const original = fileBackups.get(mut.file).toString("utf8");
  const occurrences = original.split(mut.find).length - 1;
  if (occurrences !== 1) throw new Error(`${mut.id}: target occurrence=${occurrences} in ${mut.file}`);
  fs.writeFileSync(srcPath, original.replace(mut.find, mut.replace));
  buildDist();
  const mutBundlesDir = path.join(ROOT, `bundles_mut_${mut.id}`);
  const mutBundles = buildBundles(mutBundlesDir);
  const semantic = runSemantic(mut.id);
  const frozen = runFrozen(mut.id, mutBundlesDir);

  const dedicatedFailed = semantic.failures.some((f) => f.name.startsWith(mut.dedicated));
  const killed = semantic.status !== 0 && dedicatedFailed;

  // 원복
  fs.writeFileSync(srcPath, fileBackups.get(mut.file));
  buildDist();
  const restoredBundlesDir = path.join(ROOT, `bundles_mut_restore_${mut.id}`);
  const restoredBundles = buildBundles(restoredBundlesDir);
  const restoredDist = distFingerprint();
  const restoredSourceHash = sourceHash(mut.file);
  const restoreOk = {
    sourceHashMatch: restoredSourceHash === baselineSourceHashes[mut.file],
    distFingerprintMatch: restoredDist.sha256 === baselineDist.sha256,
    bundleMatch: JSON.stringify(restoredBundles) === JSON.stringify(baselineBundles),
    restoredSourceHash,
    restoredDistFingerprint: restoredDist.sha256,
    restoredBundles,
  };
  if (!restoreOk.sourceHashMatch || !restoreOk.distFingerprintMatch || !restoreOk.bundleMatch) {
    throw new Error(`${mut.id}: restore verification failed ${JSON.stringify(restoreOk)}`);
  }

  const entry = {
    id: mut.id,
    label: mut.label,
    file: mut.file,
    dedicatedTest: mut.dedicated,
    mutationApplied: true,
    semanticStatus: semantic.status,
    semanticFailures: semantic.failures,
    dedicatedTestFailed: dedicatedFailed,
    verdict: killed ? "KILLED" : "SURVIVED",
    frozenUnderMutation: frozen.failed,
    frozenStillPassCount: 16 - frozen.failed.length,
    restored: restoreOk,
  };
  report.mutations.push(entry);
  console.log(JSON.stringify({ id: mut.id, verdict: entry.verdict, failures: semantic.failures.map((f) => f.name), frozenFailed: frozen.failed.map((f) => f.id), restoreOk: true }));
}

// 마지막으로 원복 상태에서 의미 시험 재통과 확인
const finalSemantic = runSemantic("post-restore");
report.postRestoreSemantic = finalSemantic;
report.allRestored = report.mutations.every((m) => m.restored.sourceHashMatch && m.restored.distFingerprintMatch && m.restored.bundleMatch);
fs.writeFileSync(path.join(OUT_RESULTS, "mutation-verification.json"), JSON.stringify(report, null, 2) + "\n");
console.log(JSON.stringify({ allRestored: report.allRestored, postRestoreSemanticStatus: finalSemantic.status, distFp: baselineDist.sha256 }));
