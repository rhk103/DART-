/**
 * DART-FV-02.1 — 사전 고정 검증 계약(contract_fv021.json) 로더 + 단일 실행 신원(EXT-FV02-04)
 *
 *  · 계약 파일은 실행 전에 동결된 정적 문서다. 결과 JSON에서 기대값을 역으로 만들지 않는다.
 *  · 실행 신원(VerificationIdentity):
 *      runId · candidateTree · sourceSha256 · bundleSha256 · verifierRevision ·
 *      contractSha256 · inputCorpusSha256 · startedAt · finishedAt
 *    결과 파일마다 runIdentity 를 기록하고, 최종 집계기가 계약·runRecord 와 전부 대조한다.
 */
import { readFileSync, existsSync, writeFileSync, mkdirSync, statfsSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
export const PKG_DIR = resolve(SCRIPT_DIR, "..");
export const LAB = process.env.FV021_LAB ?? "/workspace/.tmp/dart_fv02_lab";
export const CONTRACT_PATH = process.env.FV021_CONTRACT ?? resolve(SCRIPT_DIR, "contract_fv021.json");

export function sha256Hex(value) {
  const buf = Buffer.isBuffer(value) ? value : Buffer.from(String(value), "utf8");
  return createHash("sha256").update(buf).digest("hex");
}
export function sha256File(path) {
  if (!existsSync(path)) return null;
  return sha256Hex(readFileSync(path));
}

const contractBytes = readFileSync(CONTRACT_PATH);
export const contractSha256 = sha256Hex(contractBytes);
export const contract = JSON.parse(contractBytes.toString("utf8"));

/** 입력 코퍼스 지문 — 생성기 버전·계약 스위트·Z3 케이스 파일 지문을 하나로 결박한다. */
export function computeInputCorpusSha256(z3CasesSha256) {
  return sha256Hex(JSON.stringify({
    z3CasesSha256: z3CasesSha256 ?? null,
    propertySuite: {
      seed: contract.propertySuite.seed,
      requestedRunsPerProperty: contract.propertySuite.requestedRunsPerProperty,
      requiredOrder: contract.propertySuite.requiredOrder,
      deterministic: contract.propertySuite.deterministic,
    },
    exhaustiveSuite: contract.exhaustiveSuite,
    regressionSuite: contract.regressionSuite,
    mutationSuite: contract.mutationSuite,
    negativeControlSuite: contract.negativeControlSuite,
  }));
}

export function compactTimestamp(date = new Date()) {
  const z = (n) => String(n).padStart(2, "0");
  return `${date.getUTCFullYear()}${z(date.getUTCMonth() + 1)}${z(date.getUTCDate())}T${z(date.getUTCHours())}${z(date.getUTCMinutes())}${z(date.getUTCSeconds())}Z`;
}

export const RUN_IDENTITY_REL = "results/run_identity.json";

export function ensureRunRecord({ runId } = {}) {
  const path = resolve(PKG_DIR, RUN_IDENTITY_REL);
  if (existsSync(path)) return JSON.parse(readFileSync(path, "utf8"));
  const startedAt = new Date().toISOString();
  const z3CasesPath = resolve(PKG_DIR, "results/z3_cases_fv021.json");
  const z3CasesSha256 = sha256File(z3CasesPath);
  if (!z3CasesSha256) throw new Error("z3_cases_fv021.json 이 먼저 생성돼야 입력 코퍼스 지문을 확정할 수 있다");
  let diskFreeBeforeBytes = null;
  try { const s = statfsSync("/workspace"); diskFreeBeforeBytes = s.bavail * s.bsize; } catch { /* noop */ }
  const record = {
    runId: runId ?? `FV021-${compactTimestamp(new Date(startedAt))}`,
    startedAt,
    contractId: contract.contractId,
    contractVersion: contract.contractVersion,
    contractSha256,
    verifierRevision: contract.verifierRevision,
    candidateTree: contract.target.candidateTree,
    sourceSha256: contract.target.sourceSha256,
    bundleSha256: contract.target.bundleSha256,
    z3CasesSha256,
    inputCorpusSha256: computeInputCorpusSha256(z3CasesSha256),
    diskFreeBytesBefore: diskFreeBeforeBytes,
    node: process.version,
  };
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, JSON.stringify(record, null, 1));
  return record;
}

export function loadRunRecord() {
  const path = resolve(PKG_DIR, RUN_IDENTITY_REL);
  if (!existsSync(path)) return null;
  return JSON.parse(readFileSync(path, "utf8"));
}

/** 결과 파일에 박는 identity — runRecord 의 고정 필드 + 이 파일의 finishedAt. */
export function identityFor(runRecord, finishedAt = new Date().toISOString()) {
  if (!runRecord) throw new Error("runRecord missing (init_run_fv021 먼저 실행)");
  return {
    runId: runRecord.runId,
    candidateTree: runRecord.candidateTree,
    sourceSha256: runRecord.sourceSha256,
    bundleSha256: runRecord.bundleSha256,
    verifierRevision: runRecord.verifierRevision,
    contractSha256: runRecord.contractSha256,
    inputCorpusSha256: runRecord.inputCorpusSha256,
    startedAt: runRecord.startedAt,
    finishedAt,
  };
}

export const IDENTITY_KEYS = ["runId", "candidateTree", "sourceSha256", "bundleSha256", "verifierRevision", "contractSha256", "inputCorpusSha256", "startedAt", "finishedAt"];

/** 실행 프로세스의 자원 실측 — 정직하게 측정 대상 명시(EXT-FV02-08). */
export function processResources() {
  const ru = process.resourceUsage?.() ?? null;
  return {
    stageProcessPeakRssBytes: ru ? ru.maxRSS * 1024 : null,
    stageProcessPeakRssMeasurement: "process.resourceUsage().maxRSS of this stage process only (Linux KiB×1024)",
    stageProcessRssAtCompletionBytes: process.memoryUsage().rss,
    stageProcessRssAtCompletionMeasurement: "process.memoryUsage().rss of this stage process at completion (not a peak, not the whole run)",
    stageElapsedMs: Math.round(process.uptime() * 1000),
  };
}

/** 계약의 필수 결과 파일 경로 */
export function resultPaths(pkgDir = PKG_DIR) {
  return {
    fingerprints: resolve(pkgDir, "results/fingerprint_verification.json"),
    z3: resolve(pkgDir, "results/z3_results_fv021.json"),
    properties: resolve(pkgDir, "results/properties_fv021.json"),
    exhaustive: resolve(pkgDir, "results/exhaustive_fv021.json"),
    regressions: resolve(pkgDir, "results/regressions_fv021.json"),
    mutations: resolve(pkgDir, "results/mutations_fv021.json"),
    negativeControls: resolve(pkgDir, "results/negative_controls_fv021.json"),
    new01: resolve(pkgDir, "findings/FV01-NEW-01-investigation.json"),
    safetyScan: resolve(pkgDir, "results/safety_scan_fv021.json"),
  };
}
