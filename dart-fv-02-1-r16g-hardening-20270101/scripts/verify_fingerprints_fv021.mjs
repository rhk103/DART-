/**
 * DART-FV-02.1 — 실행 전 지문 결박 검증 CLI (EXT-FV01-07 유지 + EXT-FV02-04 실행 신원 기록)
 *  · 제품 HEAD(현재) · 패치 sha256 · shared.ts sha256(R16-G/R15-G) · 평가 번들 sha256(build 사본 + 트리 test 사본)
 *    이 지문 기대값과 다르면 exit 3 (실행 차단).
 *  · --override-actual-shared / --override-actual-bundle-path 는 변이 시험(FV-M25·M26)용 자기시험 스위치다.
 * 사용: node verify_fingerprints_fv021.mjs --lab /workspace/.tmp/dart_fv02_lab --out results/fingerprint_verification.json [--run-record results/run_identity.json]
 */
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, resolve } from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { contract, identityFor, processResources } from "./lib_fv021_contract.mjs";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
let lab = process.env.FV021_LAB ?? "/workspace/.tmp/dart_fv02_lab";
let out = null; let overrideShared = null; let overrideBundlePath = null; let runRecordPath = null;
for (let i = 2; i < process.argv.length; i += 1) {
  if (process.argv[i] === "--lab") lab = process.argv[++i];
  else if (process.argv[i] === "--out") out = process.argv[++i];
  else if (process.argv[i] === "--override-actual-shared") overrideShared = process.argv[++i];
  else if (process.argv[i] === "--override-actual-bundle-path") overrideBundlePath = process.argv[++i];
  else if (process.argv[i] === "--run-record") runRecordPath = process.argv[++i];
}
const shaFile = (p) => (existsSync(p) ? createHash("sha256").update(readFileSync(p)).digest("hex") : null);
const fp = JSON.parse(readFileSync(`${lab}/fingerprints.json`, "utf8"));
const productHead = execFileSync("git", ["-C", "/workspace/dart", "rev-parse", "HEAD"], { encoding: "utf8" }).trim();
const actual = {
  productHead,
  patchR16Sha256: shaFile(fp.r16g.patch),
  patchR15Sha256: shaFile(fp.r15g.patch),
  sharedR16gSha256: overrideShared ?? shaFile(`${lab}/tree_r16g/artifacts/api-server/src/routes/admin/shared.ts`),
  sharedR15gSha256: shaFile(`${lab}/tree_r15g/artifacts/api-server/src/routes/admin/shared.ts`),
  bundleR16gSha256: overrideBundlePath ? shaFile(overrideBundlePath) : shaFile(`${lab}/build/shared_r16g.mjs`),
  bundleTreeCopyR16gSha256: shaFile(`${lab}/tree_r16g/artifacts/api-server/test/shared_r16g.mjs`),
  bundleR15gSha256: shaFile(`${lab}/build/shared_r15g.mjs`),
};
const expected = {
  productHead: fp.productHead,
  patchR16Sha256: fp.r16g.patchSha256,
  patchR15Sha256: fp.r15g.patchSha256,
  sharedR16gSha256: fp.r16g.sharedTsSha256,
  sharedR15gSha256: fp.r15g.sharedTsSha256,
  bundleR16gSha256: fp.r16g.bundleSha256,
  bundleTreeCopyR16gSha256: fp.r16g.bundleSha256,
  bundleR15gSha256: fp.r15g.bundleSha256,
};
// 계약 대상(후보 tree·소스·번들·회귀 대조군 번들)과도 직접 대조한다.
const contractChecks = [
  ["productHead", contract.target.productHead],
  ["sharedR16gSha256", contract.target.sourceSha256],
  ["bundleR16gSha256", contract.target.bundleSha256],
  ["bundleTreeCopyR16gSha256", contract.target.bundleSha256],
  ["bundleR15gSha256", contract.target.regressionControl.bundleSha256],
];
const mismatches = Object.entries(expected).filter(([k, v]) => actual[k] !== v).map(([k, v]) => ({ key: k, expected: v, actual: actual[k] }));
for (const [k, v] of contractChecks) if (actual[k] !== v) mismatches.push({ key: `contract:${k}`, expected: v, actual: actual[k] });
let runRecord = null;
if (runRecordPath && existsSync(runRecordPath)) runRecord = JSON.parse(readFileSync(runRecordPath, "utf8"));
const report = {
  generatedAt: new Date().toISOString(),
  runIdentity: runRecord ? identityFor(runRecord) : null,
  processResources: processResources(),
  status: mismatches.length === 0 ? "PASS" : "BLOCKED_FINGERPRINT_MISMATCH",
  blocked: mismatches.length > 0,
  expected, actual, mismatches,
  patchedTrees: { r16g: fp.r16g.patchedTree, r15g: fp.r15g.patchedTree },
  selfTest: { overrideShared, overrideBundlePath },
};
if (out) { mkdirSync(dirname(resolve(out)), { recursive: true }); writeFileSync(out, JSON.stringify(report, null, 1)); }
console.log(JSON.stringify(report, null, 1));
process.exit(report.blocked ? 3 : 0);
