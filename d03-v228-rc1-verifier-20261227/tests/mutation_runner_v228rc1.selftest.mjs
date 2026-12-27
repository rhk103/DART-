#!/usr/bin/env node
/**
 * run-mutations-v228rc1.mjs (EXT-V228-07) 자체 시험.
 *
 *  - 변이 레지스트리: 32종(기존 19 + M228-01~12 + 검수기 의미 변이 M228-12S), ID 중복 0
 *  - M228-12(제품 청크 계약 변이) vs M228-12S(검수기 의미 변이) 의미 구분
 *  - M228-12S 실제 적용: 임시 복사본 변이 → strictSummaryOutcome 이 오류 문자열·빈 요약을 성공 오인 → 단언 FAIL(killed),
 *    검수기 원본 파일 sha 불변(restoreOk)
 *  - --resume 결속: 기준선 dist · 제품 소스 · 시험 정의 · 변이 목록 · 환경 계약 · 검수기 지문 불일치 거부
 *    (함수 단위 + CLI exit 6 실측)
 *  - 변이 ID 누락·중복·미등록 검출 (함수 단위 + CLI exit 2 실측)
 *  - 보조 번들 복구 지문 검증(비교 함수 + 실제 esbuild 재빌드 결정성 2회)
 *
 * 사용: node tests/mutation_runner_v228rc1.selftest.mjs [out.json]
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "..");
const RUNNER = path.join(ROOT, "run-mutations-v228rc1.mjs");
const outArg = process.argv[2] ?? path.join(ROOT, "evidence/mutation_runner_v228rc1_selftest.json");
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "d03-v228rc1-mutation-selftest-"));
const shaFile = (p) => createHash("sha256").update(fs.readFileSync(p)).digest("hex");

const m = await import(pathToFileURL(RUNNER).href);
const registry = m.buildRegistry();
const ids = registry.map((x) => x.id);

const cases = [];
function check(id, desc, actual, expected) {
  const pass = JSON.stringify(actual) === JSON.stringify(expected);
  cases.push({ id, desc, pass, actual, expected: pass ? undefined : expected });
}

// ── 레지스트리 ────────────────────────────────────────────────────────────
check("TR-01", "레지스트리 32종(19 기존 + 12 M228 + 1 M228-12S), ID 중복 0",
  [registry.length, new Set(ids).size, ids.includes("M228-12"), ids.includes("M228-12S")], [32, 32, true, true]);
const byId = Object.fromEntries(registry.map((x) => [x.id, x]));
check("TR-02", "M228-12 = 제품 청크 계약 변이 / M228-12S = 검수기 의미 변이로 구분",
  [byId["M228-12"].semanticClass, byId["M228-12"].kind, byId["M228-12S"].semanticClass, byId["M228-12S"].kind],
  ["product-chunk-contract", "product-chunk-contract", "verifier-success-gate", "verifier"]);
check("TR-03", "M228-12 vs M228-12S 구분 근거 문서화(대상·의도 상이, 중복 아님)",
  [m.M228_12_CLASSIFICATION["M228-12"].targetOwnership.includes("product"), m.M228_12_CLASSIFICATION["M228-12S"].targetOwnership.includes("verifier"), m.M228_12_CLASSIFICATION.distinction.includes("중복 아님")],
  [true, true, true]);

// ── M228-12S 검수기 의미 변이 실제 적용 ────────────────────────────────────
const verifierPath = path.join(ROOT, "downstream_verifier_v228rc1.mjs");
const m12s = registry.find((x) => x.id === "M228-12S");
const verifierShaBefore = shaFile(verifierPath);
check("TR-04", "M228-12S 변이 지점(find)이 검수기 원본에서 정확히 1회 일치", fs.readFileSync(verifierPath, "utf8").split(m12s.find).length - 1, 1);

const vmut = await m.runVerifierMutation(m12s, { verifierPath, messageChunks: m.defaultMessageChunks, tmpDir: tmp });
check("TR-05", "M228-12S 기준선(무변이) 단언 PASS", vmut.baselineAssertPass, true);
check("TR-06", "M228-12S 변이 후 단언 FAIL → killed(detected true)", [vmut.mutatedAssertPass, vmut.detected], [false, true]);
check("TR-07", "변이 상태에서 오류 문자열·빈 요약 모두 chunks.length>0 으로 성공 오인(의미 변이 입증)",
  [vmut.mutatedEvidence.errorStringNaiveSuccess, vmut.mutatedEvidence.emptySummaryNaiveSuccess, vmut.mutatedEvidence.errorChunks, vmut.mutatedEvidence.emptyChunks],
  [true, true, 1, 1]);
check("TR-08", "검수기 원본 파일 무수정 — 변이 전후 sha 동일(restoreOk, originalNeverModified)",
  [vmut.restoreOk, vmut.originalNeverModified, vmut.restoredFileSha256 === verifierShaBefore], [true, true, true]);

// 대조: 검수기 strictSummaryOutcome 은 무변이 상태에서 오류·빈 문자열을 성공으로 인정하지 않는다
{
  const mod = await import(pathToFileURL(verifierPath).href);
  const e = mod.strictSummaryOutcome("SUMMARY_ERROR:x", m.defaultMessageChunks);
  const z = mod.strictSummaryOutcome("", m.defaultMessageChunks);
  const n = mod.strictSummaryOutcome("1. 정상 요약\n2. 정상 요약", m.defaultMessageChunks);
  check("TR-09", "대조 — 무변이 strictSummaryOutcome: 오류·빈 false, 정상 true", [e.success, z.success, n.success], [false, false, true]);
}

// ── 지문·결속 ─────────────────────────────────────────────────────────────
const fp1 = m.fingerprintMutationList(registry);
const fp2 = m.fingerprintMutationList(registry.map((x) => (x.id === "M228-12S" ? { ...x, replace: `${x.replace} # changed` } : x)));
check("TR-10", "변이 목록 지문 — 동일 목록 동일 해시, 변이 정의 변경 시 달라짐", [fp1 === m.fingerprintMutationList(m.buildRegistry()), fp1 !== fp2], [true, true]);
const td1 = m.fingerprintTestDefinitions();
const td2 = m.fingerprintTestDefinitions();
check("TR-11", "시험 정의 지문 결정성(동일 입력 2회 동일)", [td1.sha256 === td2.sha256, td1.files > 0], [true, true]);

const baseBinding = {
  schema: m.MUTATION_BINDING_SCHEMA,
  baselineDistSha256: "a".repeat(64),
  productSourceFingerprint: "b".repeat(64),
  productSourceFileCount: 10,
  testDefinitionFingerprint: "c".repeat(64),
  testDefinitionFileCount: 8,
  mutationListFingerprint: "d".repeat(64),
  mutationIds: ids,
  envContract: { node: "v22.14.0", nodeMajor: "22", platform: "linux", arch: "x64", NODE_ENV: "production", buildCommand: "./build.mjs", buildScriptSha256: "e".repeat(64), auxBuilderSha256: "f".repeat(64), messageChunksContract: "one-chunk-even-for-empty-string" },
  verifierTargetSha256: "1".repeat(64),
};
check("BD-01", "compareBindings 동일 binding → match true", m.compareBindings(baseBinding, JSON.parse(JSON.stringify(baseBinding))).match, true);

const tamperFields = [
  ["baselineDistSha256", "2".repeat(64)],
  ["productSourceFingerprint", "3".repeat(64)],
  ["testDefinitionFingerprint", "4".repeat(64)],
  ["mutationListFingerprint", "5".repeat(64)],
  ["envContract", { ...baseBinding.envContract, NODE_ENV: "development" }],
  ["verifierTargetSha256", "6".repeat(64)],
];
tamperFields.forEach(([field, value], i) => {
  const cur = JSON.parse(JSON.stringify(baseBinding));
  cur[field] = value;
  const cmp = m.compareBindings(baseBinding, cur);
  check(`BD-0${i + 2}`, `binding 불일치 검출 — ${field} 변경 → mismatch=[${field}]`, [cmp.match, cmp.mismatches.map((x) => x.field)], [false, [field]]);
});

// evaluateResume — 파일 기반
{
  const r0 = m.evaluateResume({ outPath: path.join(tmp, "absent.json"), currentBinding: baseBinding });
  check("BD-08", "resume — 기존 결과 없음 → no-existing-output(재사용 없음)", [r0.allowed, r0.reason], [false, "no-existing-output"]);

  const legacy = path.join(tmp, "legacy.json");
  fs.writeFileSync(legacy, JSON.stringify({ baselineDistSha256: "a".repeat(64), mutations: [] }));
  const r1 = m.evaluateResume({ outPath: legacy, currentBinding: baseBinding });
  check("BD-09", "resume — binding 없는 v228 구 결과는 재사용 거부(legacy-output-without-binding)", [r1.allowed, r1.reason], [false, "legacy-output-without-binding"]);

  const good = path.join(tmp, "good.json");
  fs.writeFileSync(good, JSON.stringify({ binding: baseBinding, mutations: [{ id: "M228-01", detected: true }] }));
  const r2 = m.evaluateResume({ outPath: good, currentBinding: JSON.parse(JSON.stringify(baseBinding)) });
  check("BD-10", "resume — binding 완전 일치 → 재사용 허용(binding-match)", [r2.allowed, r2.reason, r2.existing?.mutations?.length], [true, "binding-match", 1]);

  const bad = path.join(tmp, "bad.json");
  const cur = JSON.parse(JSON.stringify(baseBinding));
  cur.testDefinitionFingerprint = "9".repeat(64);
  fs.writeFileSync(bad, JSON.stringify({ binding: baseBinding, mutations: [] }));
  const r3 = m.evaluateResume({ outPath: bad, currentBinding: cur });
  check("BD-11", "resume — binding 불일치 → 재사용 거부(binding-mismatch, 필드 명시)", [r3.allowed, r3.reason, r3.mismatches?.map((x) => x.field)], [false, "binding-mismatch", ["testDefinitionFingerprint"]]);

  const corrupt = path.join(tmp, "corrupt.json");
  fs.writeFileSync(corrupt, "{not json");
  const r4 = m.evaluateResume({ outPath: corrupt, currentBinding: baseBinding });
  check("BD-12", "resume — 결과 파일 파손 → invalid-output-json 거부", [r4.allowed, r4.reason], [false, "invalid-output-json"]);
}

// ── 변이 ID 검증 ──────────────────────────────────────────────────────────
check("ID-01", "레지스트리 ID 정상 → ok", m.validateMutationIds(ids, null).ok, true);
{
  const dupReg = m.validateMutationIds([...ids, "M228-01"], null);
  check("ID-02", "레지스트리 중복 ID 검출", [dupReg.ok, dupReg.errors[0]?.kind, dupReg.errors[0]?.ids], [false, "duplicate-registry-ids", ["M228-01"]]);
  const dupReq = m.validateMutationIds(ids, ["M228-12S", "M228-12S"]);
  check("ID-03", "--ids 요청 중복 검출", [dupReq.ok, dupReq.errors[0]?.kind, dupReq.errors[0]?.ids], [false, "duplicate-requested-ids", ["M228-12S"]]);
  const unk = m.validateMutationIds(ids, ["M228-12S", "NO_SUCH_ID"]);
  check("ID-04", "--ids 미등록 ID 검출", [unk.ok, unk.errors[0]?.kind, unk.errors[0]?.ids], [false, "unregistered-mutation-ids", ["NO_SUCH_ID"]]);

  const covMissing = m.validateResultsCoverage(ids, [{ id: "M228-01" }], { fullRun: true });
  check("ID-05", "결과 커버리지 — 전체 실행인데 누락 ID 있으면 실패(누락 목록 명시)", [covMissing.ok, covMissing.missingIds.length, covMissing.missingIds.includes("M228-12S")], [false, 31, true]);
  const covPartial = m.validateResultsCoverage(ids, [{ id: "M228-01" }], { fullRun: false });
  check("ID-06", "결과 커버리지 — 부분 실행은 누락 허용(중복·미등록은 여전히 실패)", [covPartial.ok, covPartial.missingIds.length], [true, 31]);
  const covDup = m.validateResultsCoverage(ids, [{ id: "M228-01" }, { id: "M228-01" }], { fullRun: false });
  check("ID-07", "결과 커버리지 — 결과 중복 ID 검출", [covDup.ok, covDup.duplicateIds], [false, ["M228-01"]]);
  const covUnk = m.validateResultsCoverage(ids, [{ id: "GHOST" }], { fullRun: false });
  check("ID-08", "결과 커버리지 — 결과 미등록 ID 검출", [covUnk.ok, covUnk.unregisteredIds], [false, ["GHOST"]]);
}

// ── 보조 번들 복구 지문 ────────────────────────────────────────────────────
{
  const a = { publicProjectionSha256: "p1", inspectorModelSha256: "i1" };
  const a2 = { publicProjectionSha256: "p1", inspectorModelSha256: "i1" };
  const b = { publicProjectionSha256: "p1", inspectorModelSha256: "i2" };
  check("AUX-01", "보조 번들 지문 동일 → match true", [m.compareAuxFingerprints(a, a2).match, m.compareAuxFingerprints(a, a2).mismatches], [true, []]);
  const c = m.compareAuxFingerprints(a, b);
  check("AUX-02", "보조 번들 지문 불일치(inspector) → match false, 필드 명시", [c.match, c.mismatches.map((x) => x.field)], [false, ["inspectorModelSha256"]]);
  check("AUX-03", "기준선 지문 누락(null) → 복구 검증 불가 = match false", m.compareAuxFingerprints({ publicProjectionSha256: null, inspectorModelSha256: null }, a).match, false);

  // 실제 재빌드 결정성 — 제품 소스 읽기 전용, 출력은 임시폴더
  const pubOut1 = path.join(tmp, "pub1.mjs");
  const pubOut2 = path.join(tmp, "pub2.mjs");
  const builder = "/workspace/downloads/d03-v228-spec-and-verifier-20261227/scripts/build_public_projection_bundle.mjs";
  const pubSrc = "/workspace/dart/artifacts/api-server/src/routes/public.ts";
  execFileSync(process.execPath, [builder, pubSrc, pubOut1], { stdio: "pipe" });
  execFileSync(process.execPath, [builder, pubSrc, pubOut2], { stdio: "pipe" });
  check("AUX-04", "실제 API 공개변환 보조 번들 2회 재빌드 지문 동일", shaFile(pubOut1) === shaFile(pubOut2), true);

  const insOut1 = path.join(tmp, "insp1.mjs");
  const insOut2 = path.join(tmp, "insp2.mjs");
  const esbuild = "/workspace/dart/artifacts/api-server/node_modules/.bin/esbuild";
  const adminSrc = "/workspace/dart/artifacts/dart-admin/src";
  const adminTs = "/workspace/dart/artifacts/dart-admin/src/lib/inspector-model.ts";
  for (const out of [insOut1, insOut2]) {
    execFileSync(esbuild, [adminTs, "--bundle", "--format=esm", "--platform=node", `--alias:@=${adminSrc}`, `--outfile=${out}`, "--log-level=silent"], { cwd: "/workspace/dart/artifacts/api-server", stdio: "pipe" });
  }
  check("AUX-05", "실제 웹 표시 모델 보조 번들 2회 재빌드 지문 동일", shaFile(insOut1) === shaFile(insOut2), true);
}

// ── CLI 실측: ID 거부·resume 거부 ─────────────────────────────────────────
{
  const dummyTree = "/workspace/dart/artifacts/api-server"; // 읽기 전용 경로 — 거부 경로는 build 를 호출하지 않는다
  const baseDist = "/workspace/downloads/d03-v228-impl-20261227/dist-v228.mjs";
  const runCli = (additional) => {
    const out = path.join(tmp, `cli-${Math.random().toString(36).slice(2)}.json`);
    const res = spawnSync(process.execPath, [RUNNER, dummyTree, baseDist, out, ...additional], { encoding: "utf8" });
    return { status: res.status, stdout: res.stdout, stderr: res.stderr.slice(0, 300), out, outWritten: fs.existsSync(out) };
  };
  const c1 = runCli(["--ids=NO_SUCH_ID"]);
  check("CLI-M01", "CLI 미등록 변이 ID → exit 2 + unregistered-mutation-ids (tree 접근 전 거부)", [c1.status, c1.stdout.includes("unregistered-mutation-ids"), c1.outWritten], [2, true, false]);

  const c2 = runCli(["--ids=M228-12S,M228-12S"]);
  check("CLI-M02", "CLI --ids 중복 → exit 2 + duplicate-requested-ids", [c2.status, c2.stdout.includes("duplicate-requested-ids"), c2.outWritten], [2, true, false]);

  // legacy out + --resume → exit 6 (RESUME_REFUSED)
  const legacyOut = path.join(tmp, "cli-legacy.json");
  fs.writeFileSync(legacyOut, JSON.stringify({ baselineDistSha256: "x", mutations: [] }));
  const legacyBefore = shaFile(legacyOut);
  const resLegacy = spawnSync(process.execPath, [RUNNER, dummyTree, baseDist, legacyOut, "--ids=M228-12S", "--resume"], { encoding: "utf8" });
  check("CLI-M03", "CLI --resume legacy(binding 없는) 결과 → exit 6 RESUME_REFUSED legacy-output-without-binding, 파일 무수정",
    [resLegacy.status, resLegacy.stdout.includes("RESUME_REFUSED"), resLegacy.stdout.includes("legacy-output-without-binding"), shaFile(legacyOut) === legacyBefore], [6, true, true, true]);

  // binding mismatch out + --resume → exit 6 (binding-mismatch, baselineDistSha256 필드)
  const badOut = path.join(tmp, "cli-mismatch.json");
  fs.writeFileSync(badOut, JSON.stringify({ binding: { ...baseBinding, baselineDistSha256: "0".repeat(64) }, mutations: [] }));
  const beforeSha = shaFile(badOut);
  const resBad = spawnSync(process.execPath, [RUNNER, dummyTree, baseDist, badOut, "--ids=M228-12S", "--resume"], { encoding: "utf8" });
  check("CLI-M04", "CLI --resume binding 불일치 → exit 6 RESUME_REFUSED binding-mismatch(baselineDistSha256), 결과 파일 무수정",
    [resBad.status, resBad.stdout.includes("RESUME_REFUSED"), resBad.stdout.includes("binding-mismatch"), resBad.stdout.includes("baselineDistSha256"), shaFile(badOut) === beforeSha], [6, true, true, true, true]);
}

fs.rmSync(tmp, { recursive: true, force: true });

const pass = cases.filter((c) => c.pass).length;
const fail = cases.length - pass;
const summary = {
  schema: "d03-v228rc1-mutation-runner-selftest-v1",
  ranAt: new Date().toISOString(),
  runner: { path: RUNNER, sha256: shaFile(RUNNER) },
  verifier: { path: verifierPath, sha256: shaFile(verifierPath) },
  total: cases.length, pass, fail,
  m228_12sEvidence: vmut,
  mutationClassification: m.M228_12_CLASSIFICATION,
  cases,
};
fs.mkdirSync(path.dirname(outArg), { recursive: true });
fs.writeFileSync(outArg, JSON.stringify(summary, null, 1) + "\n");
console.log(JSON.stringify({ out: outArg, total: summary.total, pass, fail, failed: cases.filter((c) => !c.pass).map((c) => c.id), m228_12s: { detected: vmut.detected, restoreOk: vmut.restoreOk } }));
if (fail > 0) process.exit(1);
