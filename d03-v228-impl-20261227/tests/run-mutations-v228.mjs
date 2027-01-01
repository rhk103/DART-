#!/usr/bin/env node
/**
 * D-03 v2.2.8(V228-H) 변이 실행기 —
 *   기존 19종(M1~M18·M9C, v225 목록·M11/M15 는 v2.2.8 문자열로 재배치) +
 *   신규 12종(M228-01~12, grid-and-mutation-v228-spec.json) —
 *   각 변이: 적용 → 재빌드 → 대응 업무 단언 FAIL 확인(killed) → 원복(파일 sha 대조) → 최종 복구 지문 대조.
 *
 * 사용: node run-mutations-v228.mjs <api-server-tree> <baseline-dist.mjs> <out.json> [--ids=a,b] [--resume]
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";
import { MUTATIONS as M225 } from "/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/mutations-v225.mjs";
import { FIXTURES as F225 } from "/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs";
import { M228_MUTATIONS, RELOCATED } from "./mutations-v228.mjs";

if (!process.env.NODE_ENV) process.env.NODE_ENV = "production";
if (!process.env.DATABASE_URL) process.env.DATABASE_URL = "postgres://golden:golden@127.0.0.1:5432/golden";
const [treeArg, baseDistArg, outArg, ...flags] = process.argv.slice(2);
if (!treeArg || !baseDistArg || !outArg) {
  console.error("usage: node run-mutations-v228.mjs <api-server-tree> <baseline-dist.mjs> <out.json> [--ids=a,b] [--resume]");
  process.exit(2);
}
const tree = path.resolve(treeArg);
const dartRoot = path.resolve(tree, "..");
const sha = (buf) => createHash("sha256").update(buf).digest("hex");
const baselineSha = sha(fs.readFileSync(baseDistArg));
const idsArg = flags.find((f) => f.startsWith("--ids="));
const onlyIds = idsArg ? idsArg.slice(6).split(",").map((s) => s.trim()).filter(Boolean) : null;
const resume = flags.includes("--resume");

const existing = M225.map((m) => {
  const relocated = RELOCATED[m.id];
  return {
    ...m,
    ...(relocated ? { file: relocated.file, find: relocated.find, replace: relocated.replace, note: `${m.note} (v2.2.8 문자열 재배치)` } : {}),
    kind: "existing",
    fixtureDoc: F225[m.fixture].doc,
    fixtureAssert: F225[m.fixture].assert,
  };
});
const ALL = [...existing, ...M228_MUTATIONS.map((m) => ({ ...m, kind: "m228" }))];
const target = onlyIds ? ALL.filter((m) => onlyIds.includes(m.id)) : ALL;

// 1) find 일치 검사
const findErrors = [];
for (const m of target) {
  const text = fs.readFileSync(path.resolve(tree, m.file), "utf8");
  const count = text.split(m.find).length - 1;
  if (count !== 1) findErrors.push({ id: m.id, file: m.file, count });
}
if (findErrors.length > 0) {
  console.log("FIND_ERRORS", JSON.stringify(findErrors));
  process.exit(3);
}

const distDir = path.resolve(tree, "dist");
const distPath = path.join(distDir, "dart-bot/dart-client.mjs");
const build = () => execFileSync(process.execPath, ["./build.mjs"], { cwd: tree, stdio: "pipe" });
const mutTmp = path.resolve(path.dirname(new URL(import.meta.url).pathname), "mut-tmp");
fs.mkdirSync(mutTmp, { recursive: true });

let stamp = 0;
const freshImport = (p) => import(`${pathToFileURL(p).href}?v=${Date.now()}_${stamp++}`);

async function buildAux() {
  // 제품 toPublicExtracted(base: tree routes/public.ts) · dart-admin recipientGroupsOf(base: tree inspector-model.ts)
  const publicOut = path.join(mutTmp, "public-projection.mjs");
  const inspectorOut = path.join(mutTmp, "inspector-model.mjs");
  execFileSync(process.execPath, [
    "/workspace/downloads/d03-v228-spec-and-verifier-20261227/scripts/build_public_projection_bundle.mjs",
    path.join(tree, "src/routes/public.ts"), publicOut,
  ], { stdio: "pipe" });
  const adminDir = path.join(dartRoot, "dart-admin");
  const { createRequire } = await import("node:module");
  const requireFromTree = createRequire(path.join(tree, "package.json"));
  const esbuild = requireFromTree("esbuild");
  await esbuild.build({
    absWorkingDir: adminDir,
    entryPoints: [path.join(adminDir, "src/lib/inspector-model.ts")],
    bundle: true, format: "esm", platform: "node", alias: { "@": "./src" }, outfile: inspectorOut, logLevel: "silent",
  });
  return { publicOut, inspectorOut };
}

const v227probe = await import("/workspace/downloads/d03-v227-impl-20261227/tests/bundles/probe-v227.mjs");
const hyperZip = fs.readFileSync("/workspace/dart/tests/fixtures/parse/docs/20260513000874.zip");
const raw227 = v227probe.parseDocumentZip(hyperZip, "20260513000874");
const parsed227 = v227probe.parseReportDocumentHtml(raw227, "20260513000874");

async function makeCtx(aux) {
  const lib = await freshImport(distPath);
  const mods = {
    tables: await freshImport(path.join(distDir, "dart-bot/parse/tables.mjs")),
    ta: await freshImport(path.join(distDir, "dart-bot/parse/target-allocation.mjs")),
    alloc: await freshImport(path.join(distDir, "dart-bot/parse/allocation-evidence.mjs")),
    boundary: await freshImport(path.join(distDir, "dart-bot/parse/table-role-boundary.mjs")),
  };
  const service = await freshImport(path.join(distDir, "dart-bot/service.mjs"));
  const telegram = await freshImport(path.join(distDir, "dart-bot/telegram.mjs"));
  return {
    lib, mods, service, telegram,
    v227Hyper: { structured: parsed227.structured },
    publicUrl: aux ? pathToFileURL(aux.publicOut).href : "",
    inspectorUrl: aux ? pathToFileURL(aux.inspectorOut).href : "",
  };
}

async function evaluate(m, ctx) {
  if (m.kind === "existing") {
    const s = ctx.lib.parseReportDocumentHtml(m.fixtureDoc, null)?.structured ?? {};
    try { return m.fixtureAssert(s) === true; } catch (e) { return `error:${e}`; }
  }
  return await m.check(ctx);
}

const out = resume && fs.existsSync(outArg)
  ? JSON.parse(fs.readFileSync(outArg, "utf8"))
  : { baselineDistSha256: baselineSha, startedAt: new Date().toISOString(), baseline: {}, mutations: [] };
out.baselineDistSha256 = baselineSha;
const done = new Map((out.mutations ?? []).map((r) => [r.id, r]));
out.mutations = out.mutations ?? [];

// 2) 무변이 기준선
let builtBaseSha = null;
if (!resume || out.mutations.length === 0) {
  build();
  builtBaseSha = sha(fs.readFileSync(distPath));
  if (builtBaseSha !== baselineSha) {
    console.log(`BASELINE_DIST_MISMATCH built=${builtBaseSha} given=${baselineSha}`);
    process.exit(4);
  }
}
const needsAuxBaseline = target.some((m) => m.needsAux);
const aux = needsAuxBaseline || target.some((m) => m.id === "M228-10") ? await buildAux() : null;
{
  const ctx = await makeCtx(aux);
  for (const m of target) {
    if (out.baseline[m.id]) continue;
    const res = await evaluate(m, ctx);
    out.baseline[m.id] = { pass: res === true, observed: res === true ? "PASS" : res };
    console.log(`BASELINE ${res === true ? "PASS" : "FAIL"} ${m.id} ${res === true ? "" : JSON.stringify(res).slice(0, 200)}`);
  }
}
const baselineFail = target.filter((m) => !out.baseline[m.id]?.pass).map((m) => m.id);
if (baselineFail.length > 0) {
  fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
  console.log(`BASELINE_FAILURES ${baselineFail.join(",")}`);
  process.exit(5);
}

// 3) 변이별 적용 → 빌드 → 단언 → 원복
for (const m of target) {
  if (done.has(m.id)) { console.log(`SKIP(done) ${m.id}`); continue; }
  const filePath = path.resolve(tree, m.file);
  const original = fs.readFileSync(filePath, "utf8");
  const record = {
    id: m.id, kind: m.kind, file: m.file, note: m.note,
    originalFileSha256: sha(original),
    baselineAssertPass: true,
  };
  try {
    const start = original.indexOf(m.find);
    const mutated = original.slice(0, start) + m.replace + original.slice(start + m.find.length);
    record.mutationPointSha256 = sha(Buffer.from(mutated.slice(Math.max(0, start - 120), start + m.replace.length + 120)));
    fs.writeFileSync(filePath, mutated);
    let auxBuilt = aux;
    if (m.needsAux) auxBuilt = await buildAux();
    build();
    record.mutatedDistSha256 = sha(fs.readFileSync(distPath));
    const ctx = await makeCtx(auxBuilt);
    const res = await evaluate(m, ctx);
    record.mutatedAssertPass = res;
    record.detected = res === false;
    record.intendedFailure = res === false ? "business-assertion FAIL (mutation killed)" : `NOT killed (${JSON.stringify(res).slice(0, 200)})`;
    if (res !== true && res !== false) record.error = String(res).slice(0, 300);
  } catch (error) {
    record.error = String(error?.message ?? error).slice(0, 400);
    record.detected = false;
    record.buildOrRunError = true;
  } finally {
    fs.writeFileSync(filePath, original);
    record.restoredFileSha256 = sha(fs.readFileSync(filePath));
    record.restoreOk = record.restoredFileSha256 === record.originalFileSha256;
  }
  out.mutations.push(record);
  done.set(m.id, record);
  fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
  console.log(`${record.detected ? "KILLED" : "SURVIVED"} ${m.id} restore=${record.restoreOk} ${record.detected ? "" : (record.error ?? record.intendedFailure ?? "")}`);
}

// 4) 전체 실행이면 복구 지문 재빌드 대조
if (!onlyIds) {
  build();
  const restoredSha = sha(fs.readFileSync(distPath));
  out.restoredDistSha256 = restoredSha;
  out.restoredFingerprintMatch = restoredSha === baselineSha;
  out.summary = {
    total: out.mutations.length,
    detected: out.mutations.filter((r) => r.detected).length,
    restoreAllOk: out.mutations.every((r) => r.restoreOk),
    restoredFingerprintMatch: out.restoredFingerprintMatch,
  };
  out.finishedAt = new Date().toISOString();
  fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
  console.log(`SUMMARY ${JSON.stringify(out.summary)}`);
  process.exit(out.summary.detected === out.summary.total && out.summary.restoreAllOk && out.summary.restoredFingerprintMatch ? 0 : 1);
}
fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
console.log(`PARTIAL_DONE ${out.mutations.length}/${ALL.length}`);
