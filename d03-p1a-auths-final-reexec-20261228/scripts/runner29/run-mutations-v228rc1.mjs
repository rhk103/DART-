#!/usr/bin/env node
/**
 * D-03 v2.2.8-RC1 변이 실행기 교정판 (EXT-V228-07 · v8.23 §11 · §20 [7]).
 *
 * v228 변이 실행기(`d03-v228-impl-20261227/tests/run-mutations-v228.mjs`)에서 교정한 것
 *  1) M228-12(제품 빈 청크 계약 변이)와 **검수기 의미 변이 M228-12S**(오류 문자열/빈 요약을
 *     `chunks.length > 0` 로 정상 성공 오인)를 구분하고 후자를 추가 검증한다.
 *     - M228-12S 는 검수기 원본을 수정하지 않고 임시 복사본에 변이를 적용해 import·판정 후 삭제한다.
 *  2) `--resume` 결속: 기존 결과의 `binding` 과 현재 입력의
 *       기준선 dist 지문 · 제품 소스 지문 · 시험 정의 지문 · 변이 목록 지문 · 환경 계약 · 검수기 지문
 *     이 하나라도 다르면(또는 binding 이 없는 구 결과면) 재사용을 거부한다(exit 6, 결과 파일 무수정).
 *  3) 변이 ID 누락·중복·미등록 검출:
 *     - 레지스트리 중복 ID(exit 2) · `--ids` 중복(exit 2) · 미등록 `--ids`(exit 2)
 *     - 완료 시 결과 커버리지(누락/중복/미등록 → exit 7)
 *  4) 보조 번들(웹 표시 모델 `inspector-model.ts` · API 공개변환 `routes/public.ts`)의
 *     변이 전·후·복구 지문을 변이별로 기록하고, 전체 종료 시 재빌드 지문이 기준선과 같은지 검증한다.
 *
 * 사용: node run-mutations-v228rc1.mjs <api-server-tree> <baseline-dist.mjs> <out.json> [--ids=a,b] [--resume]
 * 종료 코드: 0 성공 · 1 변이 생존/복구 실패 · 2 사용법·ID 검증 실패 · 3 find 불일치 · 4 기준선 dist 불일치
 *           · 5 기준선 단언 실패 · 6 --resume 결속 거부 · 7 결과 커버리지 실패
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { pathToFileURL, fileURLToPath } from "node:url";

import { MUTATIONS as M225 } from "/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/mutations-v225.mjs";
import { FIXTURES as F225 } from "/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs";
import { M228_MUTATIONS, RELOCATED } from "/workspace/downloads/d03-v228-impl-20261227/tests/mutations-v228.mjs";
import {
  M228RC1_EXTRA_MUTATIONS,
  M228_12_CLASSIFICATION,
  defaultMessageChunks,
  VERIFIER_PATH,
} from "./mutations-v228rc1.mjs";

export { M228RC1_EXTRA_MUTATIONS, M228_12_CLASSIFICATION, defaultMessageChunks, VERIFIER_PATH };

if (!process.env.NODE_ENV) process.env.NODE_ENV = "production";
if (!process.env.DATABASE_URL) process.env.DATABASE_URL = "postgres://golden:golden@127.0.0.1:5432/golden";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const RUNNER_PATH = fileURLToPath(import.meta.url);
const SPEC_DIR = "/workspace/downloads/d03-v228-spec-and-verifier-20261227";
const AUX_BUILDER = "/workspace/downloads/d03-v228-spec-and-verifier-20261227/scripts/build_public_projection_bundle.mjs";
const V225_DIR = "/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation";
const V228_MUTATIONS_PATH = "/workspace/downloads/d03-v228-impl-20261227/tests/mutations-v228.mjs";

export const MUTATION_BINDING_SCHEMA = "d03-v228rc1-mutation-binding-v1";
export const CHECKSUM_SALT = "d03-v228rc1-product-source-v1";

const sha = (buf) => createHash("sha256").update(buf).digest("hex");
const shaFile = (p) => sha(fs.readFileSync(p));
const shaFileOrNull = (p) => { try { return shaFile(p); } catch { return null; } };
const stable = (value) => {
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(stable).join(",")}]`;
  return `{${Object.keys(value).sort().map((k) => `${JSON.stringify(k)}:${stable(value[k])}`).join(",")}}`;
};

/* ─────────────────────────── 레지스트리 ─────────────────────────── */
export function buildRegistry() {
  const existing = M225.map((m) => {
    const relocated = RELOCATED[m.id];
    return {
      ...m,
      ...(relocated ? { file: relocated.file, find: relocated.find, replace: relocated.replace, note: `${m.note} (v2.2.8 문자열 재배치)` } : {}),
      kind: "existing",
      semanticClass: "product-business-assertion",
      fixtureDoc: F225[m.fixture].doc,
      fixtureAssert: F225[m.fixture].assert,
    };
  });
  const m228 = M228_MUTATIONS.map((m) => ({
    ...m,
    kind: m.id === "M228-12" ? "product-chunk-contract" : "m228",
    semanticClass: m.id === "M228-12" ? "product-chunk-contract" : "product-business-assertion",
  }));
  const extra = M228RC1_EXTRA_MUTATIONS.map((m) => ({ ...m, kind: "verifier" }));
  return [...existing, ...m228, ...extra];
}

/* ─────────────────────────── 지문·결속 ─────────────────────────── */
function walkFiles(dir, out = [], base = dir) {
  if (!fs.existsSync(dir)) return out;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    if (entry.name === "node_modules" || entry.name === "dist" || entry.name === ".git") continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walkFiles(full, out, base);
    else if (entry.isFile() && /\.(?:ts|tsx|mts|cts|js|mjs|cjs|json)$/.test(entry.name)) out.push(path.relative(base, full));
  }
  return out;
}

/** 제품 소스 지문 — api-server/src + dart-admin/src 전체 파일 내용 sha256 목록의 해시. */
export function fingerprintProductSource(tree, dartRoot = path.resolve(tree, "..")) {
  const parts = [];
  const scopes = [
    ["api-server/src", path.join(tree, "src")],
    ["dart-admin/src", path.join(dartRoot, "dart-admin", "src")],
  ];
  for (const [label, dir] of scopes) {
    for (const rel of walkFiles(dir)) {
      parts.push(`${label}/${rel.split(path.sep).join("/")}\0${shaFile(path.join(dir, rel))}\n`);
    }
  }
  return { sha256: sha(Buffer.from(`${CHECKSUM_SALT}\0${parts.join("")}`, "utf8")), files: parts.length };
}

/** 시험 정의 지문 — 실행기·변이 목록 모듈·fixture 정의·참조 스펙 파일 지문. */
export function fingerprintTestDefinitions() {
  const files = [
    ["runner", RUNNER_PATH],
    ["mutations-v228rc1", path.join(HERE, "mutations-v228rc1.mjs")],
    ["mutations-v228", V228_MUTATIONS_PATH],
    ["mutations-v225", path.join(V225_DIR, "mutations-v225.mjs")],
    ["fixtures-v225", path.join(V225_DIR, "fixtures.mjs")],
    ["frozen-v228-spec", path.join(SPEC_DIR, "frozen-v228-spec.json")],
    ["bluemtec-v228-spec", path.join(SPEC_DIR, "bluemtec-v228-spec.json")],
    ["frozen-v821-spec", "/workspace/downloads/d03-v821-cde-verification-20261227/frozen-v821-spec.json"],
  ];
  const lines = files.map(([label, p]) => `${label}\0${p}\0${shaFileOrNull(p) ?? "MISSING"}\n`);
  return { sha256: sha(Buffer.from(lines.join(""), "utf8")), files: lines.length };
}

/** 변이 목록 지문 — ID·대상·치환 문자열·단언 함수 원문 포함. */
export function fingerprintMutationList(registry) {
  const canonical = registry.map((m) => ({
    id: m.id, kind: m.kind, semanticClass: m.semanticClass ?? null,
    file: m.file, find: m.find, replace: m.replace, note: m.note ?? null,
    check: typeof m.check === "function" ? m.check.toString() : null,
  }));
  return sha(Buffer.from(stable(canonical), "utf8"));
}

export function buildBinding({ tree, baselineDistPath, registry, verifierPath = VERIFIER_PATH }) {
  const dartRoot = path.resolve(tree, "..");
  const productSource = fingerprintProductSource(tree, dartRoot);
  const testDefinitions = fingerprintTestDefinitions();
  return {
    schema: MUTATION_BINDING_SCHEMA,
    baselineDistSha256: shaFile(baselineDistPath),
    productSourceFingerprint: productSource.sha256,
    productSourceFileCount: productSource.files,
    testDefinitionFingerprint: testDefinitions.sha256,
    testDefinitionFileCount: testDefinitions.files,
    mutationListFingerprint: fingerprintMutationList(registry),
    mutationIds: registry.map((m) => m.id),
    envContract: {
      node: process.version,
      nodeMajor: process.versions.node.split(".")[0],
      platform: process.platform,
      arch: process.arch,
      NODE_ENV: process.env.NODE_ENV ?? null,
      buildCommand: "./build.mjs",
      buildScriptSha256: shaFileOrNull(path.join(tree, "build.mjs")),
      auxBuilderSha256: shaFileOrNull(AUX_BUILDER),
      messageChunksContract: "one-chunk-even-for-empty-string",
    },
    verifierTargetSha256: shaFileOrNull(verifierPath),
  };
}

const BINDING_COMPARE_FIELDS = [
  "baselineDistSha256", "productSourceFingerprint", "testDefinitionFingerprint",
  "mutationListFingerprint", "envContract", "verifierTargetSha256",
];

export function compareBindings(previous, current) {
  const mismatches = [];
  for (const field of BINDING_COMPARE_FIELDS) {
    const a = stable(previous?.[field] ?? null);
    const b = stable(current?.[field] ?? null);
    if (a !== b) mismatches.push({ field, previous: previous?.[field] ?? null, current: current?.[field] ?? null });
  }
  return { match: mismatches.length === 0, mismatches, fieldsCompared: BINDING_COMPARE_FIELDS };
}

/** --resume 재사용 허용 여부. 거부 사유: no-existing-output / legacy-output-without-binding / binding-mismatch / invalid-output-json */
export function evaluateResume({ outPath, currentBinding }) {
  if (!fs.existsSync(outPath)) return { allowed: false, resume: false, reason: "no-existing-output" };
  let existing;
  try {
    existing = JSON.parse(fs.readFileSync(outPath, "utf8"));
  } catch (error) {
    return { allowed: false, resume: false, reason: "invalid-output-json", detail: String(error?.message ?? error).slice(0, 200) };
  }
  if (!existing || typeof existing !== "object" || !existing.binding) {
    return { allowed: false, resume: false, reason: "legacy-output-without-binding", detail: "binding 없는 기존 결과는 재사용 거부(v228 실행기 출력 등)" };
  }
  const comparison = compareBindings(existing.binding, currentBinding);
  if (!comparison.match) {
    return { allowed: false, resume: false, reason: "binding-mismatch", mismatches: comparison.mismatches };
  }
  return { allowed: true, resume: true, reason: "binding-match", existing, binding: existing.binding };
}

/* ─────────────────────────── ID 검증 ─────────────────────────── */
const duplicatesOf = (arr) => [...new Set(arr.filter((x, i) => arr.indexOf(x) !== i))];

/** 레지스트리 중복·요청 ID 중복·미등록 ID 검출. */
export function validateMutationIds(registryIds, onlyIds = null) {
  const errors = [];
  const dupRegistry = duplicatesOf(registryIds);
  if (dupRegistry.length) errors.push({ kind: "duplicate-registry-ids", ids: dupRegistry });
  if (onlyIds) {
    const dupRequested = duplicatesOf(onlyIds);
    if (dupRequested.length) errors.push({ kind: "duplicate-requested-ids", ids: dupRequested });
    const regSet = new Set(registryIds);
    const unknown = onlyIds.filter((id) => !regSet.has(id));
    if (unknown.length) errors.push({ kind: "unregistered-mutation-ids", ids: unknown });
  }
  return { ok: errors.length === 0, errors, registryCount: registryIds.length };
}

/** 최종 결과 커버리지 — 누락·중복·미등록 검출. fullRun 이면 누락 0 이어야 한다. */
export function validateResultsCoverage(registryIds, records, { fullRun = true } = {}) {
  const ids = (records ?? []).map((r) => r.id);
  const dup = duplicatesOf(ids);
  const regSet = new Set(registryIds);
  const unregistered = ids.filter((id) => !regSet.has(id));
  const missing = registryIds.filter((id) => !ids.includes(id));
  const ok = dup.length === 0 && unregistered.length === 0 && (!fullRun || missing.length === 0);
  return { ok, fullRun, expected: registryIds.length, observed: ids.length, missingIds: missing, duplicateIds: dup, unregisteredIds: unregistered };
}

/* ─────────────────────────── 보조 번들 지문 ─────────────────────────── */
export const auxFingerprintOf = (aux) => ({
  publicProjectionSha256: shaFileOrNull(aux?.publicOut),
  inspectorModelSha256: shaFileOrNull(aux?.inspectorOut),
});

export function compareAuxFingerprints(baseline, restored) {
  const fields = ["publicProjectionSha256", "inspectorModelSha256"];
  const mismatches = fields.filter((f) => (baseline?.[f] ?? null) !== (restored?.[f] ?? null))
    .map((f) => ({ field: f, baseline: baseline?.[f] ?? null, restored: restored?.[f] ?? null }));
  return { match: mismatches.length === 0 && fields.every((f) => Boolean(baseline?.[f])), mismatches, baseline: baseline ?? null, restored: restored ?? null };
}

/* ─────────────────────────── 검수기 의미 변이 ─────────────────────────── */
/** 검수기 원본 무수정 — 임시 복사본에 변이 적용 → import → 단언 → 삭제 → 원본 sha 확인. */
export async function runVerifierMutation(m, { verifierPath = VERIFIER_PATH, messageChunks = defaultMessageChunks, tmpDir } = {}) {
  const original = fs.readFileSync(verifierPath, "utf8");
  const originalFileSha256 = sha(Buffer.from(original, "utf8"));
  const findCount = original.split(m.find).length - 1;
  if (findCount !== 1) throw new Error(`VERIFIER_MUTATION_FIND_COUNT_${findCount}:${m.id}`);
  const mutated = original.replace(m.find, m.replace);
  const baselineModule = await import(`${pathToFileURL(verifierPath).href}?mut=baseline_${Date.now()}`);
  const baselineAssertPass = await m.check({ verifierModule: baselineModule, messageChunks });

  const work = fs.mkdtempSync(path.join(tmpDir ?? os.tmpdir(), "d03-v228rc1-verifier-mut-"));
  const mutatedPath = path.join(work, "downstream_verifier_v228rc1.MUTATED.mjs");
  fs.writeFileSync(mutatedPath, mutated);
  let mutatedAssertPass;
  let mutatedEvidence = null;
  try {
    const mutatedModule = await import(pathToFileURL(mutatedPath).href);
    mutatedAssertPass = await m.check({ verifierModule: mutatedModule, messageChunks });
    const errorOutcome = mutatedModule.strictSummaryOutcome("SUMMARY_ERROR:forced summary failure", messageChunks);
    const emptyOutcome = mutatedModule.strictSummaryOutcome("", messageChunks);
    mutatedEvidence = {
      errorStringNaiveSuccess: errorOutcome.success === true,
      emptySummaryNaiveSuccess: emptyOutcome.success === true,
      errorChunks: messageChunks("SUMMARY_ERROR:forced summary failure").length,
      emptyChunks: messageChunks("").length,
    };
  } finally {
    fs.rmSync(work, { recursive: true, force: true });
  }
  const mutatedFileSha256 = sha(Buffer.from(mutated, "utf8"));
  const restoredFileSha256 = sha(fs.readFileSync(verifierPath));
  const originalUnchanged = restoredFileSha256 === originalFileSha256;
  return {
    id: m.id,
    kind: "verifier",
    semanticClass: m.semanticClass,
    distinguishesFrom: m.distinguishesFrom ?? null,
    file: verifierPath,
    note: m.note,
    originalFileSha256,
    mutatedFileSha256,
    baselineAssertPass: baselineAssertPass === true,
    mutatedAssertPass,
    detected: baselineAssertPass === true && mutatedAssertPass === false,
    mutatedEvidence,
    originalNeverModified: originalUnchanged,
    restoredFileSha256,
    restoreOk: originalUnchanged && restoredFileSha256 === originalFileSha256,
  };
}

/* ─────────────────────────── CLI 본체 ─────────────────────────── */
async function runCli() {
  const [treeArg, baseDistArg, outArg, ...flags] = process.argv.slice(2);
  if (!treeArg || !baseDistArg || !outArg) {
    console.error("usage: node run-mutations-v228rc1.mjs <api-server-tree> <baseline-dist.mjs> <out.json> [--ids=a,b] [--resume]");
    process.exit(2);
  }
  const tree = path.resolve(treeArg);
  const dartRoot = path.resolve(tree, "..");
  const idsArg = flags.find((f) => f.startsWith("--ids="));
  const onlyIds = idsArg ? idsArg.slice(6).split(",").map((s) => s.trim()).filter(Boolean) : null;
  const resume = flags.includes("--resume");

  const registry = buildRegistry();
  const registryIds = registry.map((m) => m.id);
  const idValidation = validateMutationIds(registryIds, onlyIds);
  if (!idValidation.ok) {
    console.log(`ID_VALIDATION_ERROR ${JSON.stringify(idValidation)}`);
    process.exit(2);
  }
  const target = onlyIds ? registry.filter((m) => onlyIds.includes(m.id)) : registry;

  const baselineDistSha = shaFile(baseDistArg);
  const binding = buildBinding({ tree, baselineDistPath: baseDistArg, registry });

  let out;
  let resumeUsed = false;
  let resumeDecision = null;
  if (resume) {
    resumeDecision = evaluateResume({ outPath: outArg, currentBinding: binding });
    if (fs.existsSync(outArg) && !resumeDecision.allowed) {
      console.log(`RESUME_REFUSED ${JSON.stringify({ reason: resumeDecision.reason, detail: resumeDecision.detail ?? null, mismatches: resumeDecision.mismatches ?? null })}`);
      process.exit(6);
    }
    if (resumeDecision.allowed) {
      out = resumeDecision.existing;
      resumeUsed = true;
      out.binding = binding; // 결속 일치 확인 후 동일 binding 유지(새 입력으로 덮어쓰지 않음 — equal 확인됨)
      out.resumeHistory = [...(out.resumeHistory ?? []), { at: new Date().toISOString(), reason: "binding-match", reused: out.mutations?.length ?? 0 }];
    }
  }
  if (!out) {
    out = {
      binding,
      startedAt: new Date().toISOString(),
      baseline: {},
      mutations: [],
      aux: { baseline: null, final: null, match: null },
      resumeHistory: [],
    };
  }
  out.bindingVerifiedAtStart = { at: new Date().toISOString(), resumeUsed, decision: resumeDecision?.reason ?? "fresh" };

  // find 일치 검사 — 제품 변이는 tree 소스, 검수기 변이는 검수기 원본에서 1회 일치
  const findErrors = [];
  for (const m of target) {
    const p = m.kind === "verifier" ? path.resolve(HERE, m.file) : path.resolve(tree, m.file);
    let text;
    try { text = fs.readFileSync(p, "utf8"); } catch (e) { findErrors.push({ id: m.id, file: p, count: -1, error: "read-failed" }); continue; }
    const count = text.split(m.find).length - 1;
    if (count !== 1) findErrors.push({ id: m.id, file: p, count });
  }
  if (findErrors.length > 0) {
    console.log(`FIND_ERRORS ${JSON.stringify(findErrors)}`);
    process.exit(3);
  }

  const distDir = path.resolve(tree, "dist");
  const distPath = path.join(distDir, "dart-bot/dart-client.mjs");
  const build = () => execFileSync(process.execPath, ["./build.mjs"], { cwd: tree, stdio: "pipe" });
  const mutTmp = path.join(HERE, ".mut-tmp");
  fs.mkdirSync(mutTmp, { recursive: true });

  let stamp = 0;
  const freshImport = (p) => import(`${pathToFileURL(p).href}?v=${Date.now()}_${stamp++}`);

  async function buildAux() {
    const runDir = fs.mkdtempSync(path.join(mutTmp, "aux-"));
    const publicOut = path.join(runDir, "public-projection.mjs");
    const inspectorOut = path.join(runDir, "inspector-model.mjs");
    execFileSync(process.execPath, [AUX_BUILDER, path.join(tree, "src/routes/public.ts"), publicOut], { stdio: "pipe" });
    const adminDir = path.join(dartRoot, "dart-admin");
    const { createRequire } = await import("node:module");
    const requireFromTree = createRequire(path.join(tree, "package.json"));
    const esbuild = requireFromTree("esbuild");
    await esbuild.build({
      absWorkingDir: adminDir,
      entryPoints: [path.join(adminDir, "src/lib/inspector-model.ts")],
      bundle: true, format: "esm", platform: "node", alias: { "@": "./src" }, outfile: inspectorOut, logLevel: "silent",
    });
    return { publicOut, inspectorOut, runDir };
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
    const verifierModule = await import(`${pathToFileURL(VERIFIER_PATH).href}?v=${Date.now()}_${stamp++}`);
    return {
      lib, mods, service, telegram, verifierModule,
      messageChunks: typeof telegram.messageChunks === "function" ? telegram.messageChunks : defaultMessageChunks,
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
    if (m.kind === "verifier") return await m.check(ctx);
    return await m.check(ctx);
  }

  // 2) 무변이 기준선 빌드 (resume 이 아니면)
  if (!resumeUsed) {
    build();
    const builtBaseSha = shaFile(distPath);
    if (builtBaseSha !== baselineDistSha) {
      console.log(`BASELINE_DIST_MISMATCH built=${builtBaseSha} given=${baselineDistSha}`);
      process.exit(4);
    }
  }

  const needsAuxAny = target.some((m) => m.kind !== "verifier" && m.needsAux);
  let aux = needsAuxAny ? await buildAux() : null;
  if (needsAuxAny) {
    const fp = auxFingerprintOf(aux);
    if (!out.aux?.baseline) out.aux = { baseline: fp, final: null, match: null };
    if (compareAuxFingerprints(out.aux.baseline, fp).mismatches.length > 0) {
      // resume 기준선 보조 번들 지문과 현재 재빌드가 다르면 결속 위반과 같다 — 재사용 거부.
      console.log(`RESUME_REFUSED ${JSON.stringify({ reason: "aux-baseline-fingerprint-mismatch", mismatch: compareAuxFingerprints(out.aux.baseline, fp).mismatches })}`);
      process.exit(6);
    }
  }

  // 3) 무변이 기준선 단언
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

  // 4) 변이별 적용 → 빌드 → 단언 → 원복
  const done = new Map((out.mutations ?? []).map((r) => [r.id, r]));
  for (const m of target) {
    if (done.has(m.id)) { console.log(`SKIP(done) ${m.id}`); continue; }
    if (m.kind === "verifier") {
      const rec = await runVerifierMutation(m, { verifierPath: path.resolve(HERE, m.file), messageChunks: defaultMessageChunks, tmpDir: mutTmp });
      out.mutations.push(rec);
      done.set(m.id, rec);
      fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
      console.log(`${rec.detected ? "KILLED" : "SURVIVED"} ${m.id} restore=${rec.restoreOk} semantic=${rec.semanticClass} ${rec.detected ? "" : JSON.stringify(rec.mutatedAssertPass)}`);
      continue;
    }
    const filePath = path.resolve(tree, m.file);
    const original = fs.readFileSync(filePath, "utf8");
    const record = {
      id: m.id, kind: m.kind, semanticClass: m.semanticClass ?? null, file: m.file, note: m.note,
      originalFileSha256: sha(Buffer.from(original, "utf8")),
      baselineAssertPass: true,
    };
    try {
      const start = original.indexOf(m.find);
      const mutated = original.slice(0, start) + m.replace + original.slice(start + m.find.length);
      record.mutationPointSha256 = sha(Buffer.from(mutated.slice(Math.max(0, start - 120), start + m.replace.length + 120)));
      fs.writeFileSync(filePath, mutated);
      let auxBuilt = aux;
      if (m.needsAux) {
        auxBuilt = await buildAux();
        record.auxMutatedFingerprint = auxFingerprintOf(auxBuilt);
      }
      build();
      record.mutatedDistSha256 = shaFile(distPath);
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
      if (m.needsAux) {
        try {
          const auxAfter = await buildAux();
          record.auxRestoredFingerprint = auxFingerprintOf(auxAfter);
          const cmp = compareAuxFingerprints(out.aux?.baseline, record.auxRestoredFingerprint);
          record.auxRestoreOk = cmp.match;
          record.auxRestoreMismatches = cmp.mismatches;
        } catch (error) {
          record.auxRestoreOk = false;
          record.auxRestoreError = String(error?.message ?? error).slice(0, 300);
        }
      }
    }
    out.mutations.push(record);
    done.set(m.id, record);
    fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
    console.log(`${record.detected ? "KILLED" : "SURVIVED"} ${m.id} restore=${record.restoreOk}${m.needsAux ? ` auxRestore=${record.auxRestoreOk}` : ""} ${record.detected ? "" : (record.error ?? record.intendedFailure ?? "")}`);
  }

  // 5) 결과 커버리지·복구 지문
  const coverage = validateResultsCoverage(registryIds, out.mutations, { fullRun: !onlyIds });
  out.coverage = coverage;
  if (!coverage.ok) {
    fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
    console.log(`COVERAGE_ERROR ${JSON.stringify(coverage)}`);
    process.exit(7);
  }

  if (!onlyIds) {
    build();
    const restoredSha = shaFile(distPath);
    out.restoredDistSha256 = restoredSha;
    out.restoredFingerprintMatch = restoredSha === baselineDistSha;
    let auxFinalCmp = null;
    if (needsAuxAny) {
      const auxFinal = await buildAux();
      const fp = auxFingerprintOf(auxFinal);
      auxFinalCmp = compareAuxFingerprints(out.aux?.baseline, fp);
      out.aux = { ...out.aux, final: fp, match: auxFinalCmp.match, mismatches: auxFinalCmp.mismatches };
    }
    const auxRecords = out.mutations.filter((r) => r.auxRestoreOk !== undefined);
    out.summary = {
      total: out.mutations.length,
      detected: out.mutations.filter((r) => r.detected).length,
      restoreAllOk: out.mutations.every((r) => r.restoreOk),
      restoredFingerprintMatch: out.restoredFingerprintMatch,
      auxRestoreAllOk: auxRecords.every((r) => r.auxRestoreOk === true),
      auxRestoreFingerprintMatch: needsAuxAny ? out.aux.match === true : null,
      coverageOk: coverage.ok,
      bySemanticClass: out.mutations.reduce((acc, r) => { const k = r.semanticClass ?? r.kind; acc[k] = (acc[k] ?? 0) + 1; return acc; }, {}),
      mutationClassification: M228_12_CLASSIFICATION,
    };
    out.finishedAt = new Date().toISOString();
    fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
    console.log(`SUMMARY ${JSON.stringify({ ...out.summary, mutationClassification: undefined })}`);
    const ok = out.summary.detected === out.summary.total && out.summary.restoreAllOk && out.summary.restoredFingerprintMatch
      && out.summary.auxRestoreAllOk && (out.summary.auxRestoreFingerprintMatch !== false) && coverage.ok;
    process.exit(ok ? 0 : 1);
  }
  fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
  console.log(`PARTIAL_DONE ${out.mutations.length}/${registry.length}`);
  process.exit(0);
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  runCli().catch((error) => {
    console.error("MUTATION_RUNNER_ERROR:", error?.stack ?? error);
    process.exit(2);
  });
}
