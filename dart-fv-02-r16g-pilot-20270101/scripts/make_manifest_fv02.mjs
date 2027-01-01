/**
 * DART-FV-02 — 00-FV02-MANIFEST.json 생성 + SHA256SUMS.txt 생성/검증
 * 사용: node make_manifest_fv02.mjs [--write-sums]
 */
import { writeFileSync, mkdirSync, readFileSync, existsSync, readdirSync, statSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { createHash } from "node:crypto";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const PKG_DIR = resolve(`${SCRIPT_DIR}/..`);
const LAB = process.env.FV02_LAB ?? "/workspace/.tmp/dart_fv02_lab";
const writeSums = process.argv.includes("--write-sums");
const j = (p) => (existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null);
const sha = (p) => createHash("sha256").update(readFileSync(p)).digest("hex");

const fp = j(`${LAB}/fingerprints.json`);
const vf = j(`${PKG_DIR}/results/fingerprint_verification.json`);
const gs = j(`${PKG_DIR}/results/gate_summary_fv02.json`);
const props = j(`${PKG_DIR}/results/properties_fv02.json`);
const exh = j(`${PKG_DIR}/results/exhaustive_fv02.json`);
const reg = j(`${PKG_DIR}/results/regressions_fv02.json`);
const mut = j(`${PKG_DIR}/results/mutations_fv02.json`);
const z3 = j(`${PKG_DIR}/results/z3_results_fv02.json`);
const new01 = j(`${PKG_DIR}/findings/FV01-NEW-01-investigation.json`);
const seen = j(`${PKG_DIR}/results/safety_scan_fv02.json`);
const iso = j(`${PKG_DIR}/results/isolation_inode_check.json`);

function walk(dir, acc) {
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const f = `${dir}/${e.name}`;
    if (e.isDirectory()) walk(f, acc);
    else if (e.isFile()) acc.push(f);
  }
  return acc;
}

const auditPath = "/workspace/downloads/dart-fv-01-audit-reply-20270101.txt";
const manifest = {
  package: "dart-fv-02-r16g-pilot-20270101",
  title: "DART-FV-02 격리 실증 — 검증기 신뢰성 강화 및 업무 판정 확장 (R16-G · P01~P24 · M01~M28)",
  generatedAt: new Date().toISOString(),
  auditBaseline: {
    audit_id: "DART-FV-01-EXT-AUDIT-001",
    audit_version: "8.47-FV01-AUDIT",
    as_of_kst: "2027-01-01T10:42:28+09:00",
    auditReportFile: "downloads/dart-fv-01-audit-reply-20270101.txt",
    auditReportSha256: existsSync(auditPath) ? sha(auditPath) : null,
    auditReportLines: 1643,
    fv01Commit: "f9ceccbf6668f47b260953c37fced346fb893502",
    fv01Folder: "dart-fv-01-r16g-pilot-20270101",
    fv01Preserved: true,
  },
  baseline: {
    productHead: fp.productHead,
    productHeadTree: fp.productHeadTree,
    productRepoDiff: "clean (tracked/staged)",
    parentD03Commit: "24be68aa0914f90c99944504d94d284655b35e29",
    r16g: {
      patchedTree: fp.r16g.patchedTree, patchSha256: fp.r16g.patchSha256, sharedTsSha256: fp.r16g.sharedTsSha256,
      bundleSha256: fp.r16g.bundleSha256, bundleSha256NormalizedLabPath: fp.r16g.bundleSha256NormalizedLabPath,
      bundleMatchesFv01BaselineNormalized: fp.r16g.bundleMatchesFv01BaselineNormalized,
    },
    r15g: {
      patchedTree: fp.r15g.patchedTree, patchSha256: fp.r15g.patchSha256, sharedTsSha256: fp.r15g.sharedTsSha256,
      bundleSha256: fp.r15g.bundleSha256, bundleSha256NormalizedLabPath: fp.r15g.bundleSha256NormalizedLabPath,
      bundleMatchesFv01BaselineNormalized: fp.r15g.bundleMatchesFv01BaselineNormalized,
    },
    bundlePathNote: "esbuild 번들 주석에 lab 경로 문자열이 새겨져 FV-01 lab 경로와 바이트가 다르다. lab 경로만 정규화하면 FV-01 기준 번들과 바이트 동일(해시 일치).",
  },
  tools: { node: "v22.14.0", esbuild: fp.esbuildToolVersion, fastCheck: "5.0.1", z3: z3?.z3Version ?? "5.5.0", python: "3.12.16" },
  boundaries: {
    d03_fv_only: true, iaas_mixed: false, approval_issued: false, product_integration_approved: false, operationalCutoverReady: false,
    productRepoModified: false, hardlinkIsolated: iso?.hardlinkFree === true, envIsolated: true,
    envIsolation: props?.envIsolation ?? null,
  },
  gate: { overallStatus: gs?.overallStatus ?? "UNKNOWN", parts: gs?.parts ?? [], fingerprintVerification: vf?.status ?? null },
  results: gs?.keyNumbers ?? null,
  properties: (props?.properties ?? []).map((p) => ({ id: p.property, name: p.name, generated: p.generated, applicable: p.applicable, asserted: p.asserted, skipped: p.skipped, failed: p.failed, cleanControls: p.cleanControls ?? 0 })),
  mutationSummary: { total: mut?.total, killed: mut?.killed, survived: mut?.survived, corpus: mut?.corpus, status: mut?.status },
  mutants: (mut?.mutants ?? []).map((m) => ({ id: m.id, name: m.name, kind: m.kind, killed: m.killed, primaryDetected: m.primaryDetected ?? null, primaryProperty: m.primaryProperty ?? null, detectedBy: m.detectedBy, witnessRules: m.witnessRules ?? [], appliedContexts: m.appliedContexts })),
  extFixMapping: {
    "EXT-FV01-01": ["scripts/lib_fv02_core.mjs#exactFundingOracle", "scripts/lib_fv02_core.mjs#boundaryFundingAmounts", "FV02-P07~P10"],
    "EXT-FV01-02": ["scripts/run_exhaustive_fv02.mjs (ENUM-A + ENUM-B)"],
    "EXT-FV01-03": ["scripts/lib_fv02_witness.mjs#verifyFinancialWitness (W01~W12)", "FV02-P03/P04/P19/P20"],
    "EXT-FV01-04": ["scripts/gate_fv02.mjs (STATUS 6종 · validateCompletedRun · exit code)", "scripts/run_properties_fv02.mjs", "scripts/z3_verify_fv02.py"],
    "EXT-FV01-05": ["scripts/lib_fv02_core.mjs#expectedWarnings", "FV02-P12/P13", "속성별 generated/applicable/asserted/skipped/failed 집계"],
    "EXT-FV01-06": ["scripts/z3_verify_fv02.py (solve_case(py_model), solvedWith=PYTHON_DERIVED_MODEL, 모델 불일치 별도 실패)", "FV02-P24"],
    "EXT-FV01-07": ["scripts/build_isolated_lab.sh", "scripts/verify_fingerprints_fv02.mjs (exit 3 차단)", "결과 JSON의 bundleSha256 결박"],
    "EXT-FV01-08": ["scripts/build_isolated_lab.sh (cp -a 독립 복사 · chmod a-w)", "scripts/verify_no_hardlinks.mjs", "env -i 격리 실행"],
    "EXT-FV01-09": ["scripts/lib_fv02_core.mjs#percentTenthsHalfUp (BigInt)", "FV02-P11", "ENUM-B 비율 대조"],
  },
  new01Investigation: { file: "findings/FV01-NEW-01-investigation.json", status: new01?.status, conclusion: new01?.conclusion ?? null },
  safetyScan: { total_hits: seen?.total_hits, benign_hits: seen?.benign_hits, status: seen?.status },
  resources: gs?.resources ?? null,
  checksumPolicy: "SHA256SUMS.txt는 자기 자신을 제외한 패키지 전 파일을 나열한다(제어 파일 포함). 무결성 검증은 게시 커밋 고정 raw URL 로도 수행.",
};

const filesPre = walk(PKG_DIR, []).filter((f) => !f.endsWith("/00-FV02-MANIFEST.json") && !f.endsWith("/SHA256SUMS.txt")).sort();
manifest.files = filesPre.map((f) => ({ path: f.slice(PKG_DIR.length + 1), bytes: statSync(f).size, sha256: sha(f) }));
manifest.fileCount = manifest.files.length + 2; // + manifest + SHA256SUMS
writeFileSync(`${PKG_DIR}/00-FV02-MANIFEST.json`, JSON.stringify(manifest, null, 1));

if (writeSums) {
  const all = walk(PKG_DIR, []).filter((f) => !f.endsWith("/SHA256SUMS.txt")).sort();
  const lines = all.map((f) => `${sha(f)}  ./${f.slice(PKG_DIR.length + 1)}`);
  writeFileSync(`${PKG_DIR}/SHA256SUMS.txt`, `${lines.join("\n")}\n`);
  console.log(`SHA256SUMS entries=${lines.length}`);
}
console.log(JSON.stringify({ manifestFile: "00-FV02-MANIFEST.json", manifestFilesListed: manifest.files.length, overall: manifest.gate.overallStatus, fileCount: manifest.fileCount }, null, 1));
