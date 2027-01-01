/**
 * DART-FV-02.1 — 00-FV021-MANIFEST.json 생성 + SHA256SUMS.txt 생성
 * 사용: node make_manifest_fv021.mjs [--write-sums]
 */
import { writeFileSync, readFileSync, existsSync, readdirSync, statSync } from "node:fs";
import { createHash } from "node:crypto";
import { contract, contractSha256, PKG_DIR, LAB, loadRunRecord, resultPaths } from "./lib_fv021_contract.mjs";

const writeSums = process.argv.includes("--write-sums");
const j = (p) => (existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null);
const sha = (p) => createHash("sha256").update(readFileSync(p)).digest("hex");
const paths = resultPaths();
const fp = j(`${LAB}/fingerprints.json`);
const vf = j(paths.fingerprints);
const gs = j(`${PKG_DIR}/results/gate_summary_fv021.json`);
const props = j(paths.properties);
const exh = j(paths.exhaustive);
const reg = j(paths.regressions);
const mut = j(paths.mutations);
const ncg = j(paths.negativeControls);
const z3 = j(paths.z3);
const new01 = j(paths.new01);
const safety = j(paths.safetyScan);
const runRecord = loadRunRecord();
const auditPath = "/workspace/downloads/dart-fv-02-audit-reply-20270101.txt";

function walk(dir, acc) {
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const f = `${dir}/${e.name}`;
    if (e.isDirectory()) walk(f, acc);
    else if (e.isFile()) acc.push(f);
  }
  return acc;
}

const manifest = {
  package: "dart-fv-02-1-r16g-hardening-20270101",
  track: "DART-FV-02.1",
  title: "DART-FV-02.1 격리 보강 — 상위 게이트·실행 신원·변이 분리·음성 대조 M29~M56 (R16-G 기준선 보존)",
  generatedAt: new Date().toISOString(),
  approvalReference: "#182411 — Option ① (DART-FV-02.1 바로 착수, 완료 시 rhk103/DART- 자동 게시)",
  auditBaseline: {
    audit_id: "DART-FV-02-EXT-AUDIT-001",
    audit_version: "8.48-FV02-AUDIT",
    as_of_kst: "2027-01-01T11:44:34+09:00",
    auditReportFile: "downloads/dart-fv-02-audit-reply-20270101.txt",
    auditReportSha256: existsSync(auditPath) ? sha(auditPath) : null,
    auditReportLines: 2016,
    fv02Commit: "6c7ec6a5635e992518bd144f7b992dacbf4e3552",
    fv02Folder: "dart-fv-02-r16g-pilot-20270101",
    fv01Commit: "f9ceccbf6668f47b260953c37fced346fb893502",
    fv01Folder: "dart-fv-01-r16g-pilot-20270101",
    fv01Preserved: true, fv02Preserved: true, r16gBaselinePreserved: true,
    addressedFindings: ["EXT-FV02-01", "EXT-FV02-02", "EXT-FV02-03", "EXT-FV02-04", "EXT-FV02-05", "EXT-FV02-06", "EXT-FV02-07", "EXT-FV02-08"],
    addedNegativeControls: "FV-M29..FV-M56 (28)",
  },
  contract: { file: "scripts/contract_fv021.json", sha256: contractSha256, contractId: contract.contractId, contractVersion: contract.contractVersion, frozenBeforeExecution: contract.frozenBeforeExecution },
  runIdentity: gs?.runIdentity ?? null,
  runRecord,
  baseline: {
    productHead: fp?.productHead, productHeadTree: fp?.productHeadTree, productRepoDiff: "clean (tracked/staged)",
    r16g: { patchedTree: fp?.r16g?.patchedTree, sharedTsSha256: fp?.r16g?.sharedTsSha256, bundleSha256: fp?.r16g?.bundleSha256, bundleSha256NormalizedLabPath: fp?.r16g?.bundleSha256NormalizedLabPath, bundleMatchesFv01BaselineNormalized: fp?.r16g?.bundleMatchesFv01BaselineNormalized },
    r15g: { patchedTree: fp?.r15g?.patchedTree, sharedTsSha256: fp?.r15g?.sharedTsSha256, bundleSha256: fp?.r15g?.bundleSha256 },
    labReuseNote: "FV-02 격리 lab(/workspace/.tmp/dart_fv02_lab)을 읽기 전용으로 재사용했다(재빌드 없음). 하드링크 0건 검증은 FV-02 results/isolation_inode_check.json 기록을 승계한다. build/ 번들은 FV-02 실제 번들과 바이트 동일.",
    unchangedVerifierLibraries: ["scripts/lib_fv02_core.mjs", "scripts/lib_fv02_gen.mjs", "scripts/lib_fv02_props.mjs", "scripts/lib_fv02_witness.mjs", "scripts/lib_fv02_mutants.mjs"],
  },
  tools: { node: "v22.14.0", fastCheck: "5.0.1 (vendored)", z3: z3?.z3Version ?? "5.5.0", python: "3.12.16" },
  boundaries: {
    d03_fv_only: true, iaas_mixed: false, approval_issued: false, product_integration_approved: false, operationalCutoverReady: false,
    productRepoModified: false, verifierExpectationsRelaxed: false, normalValuesDeleted: false, newBusinessPolicyAdded: false,
    envIsolated: true, envIsolation: props?.envIsolation ?? null,
    scope: "격리 검증기·게이트·증거 산출물만. 제품 로직·의존성·CI·운영 DB·발송·배포·재처리·IAAS 무접촉.",
  },
  gate: { overallStatus: gs?.overallStatus ?? "UNKNOWN", parts: (gs?.parts ?? []).map((p) => ({ name: p.name, status: p.status })), printVerification: vf?.status ?? null },
  results: gs?.keyNumbers ?? null,
  properties: (props?.properties ?? []).map((p) => ({ id: p.property, name: p.name, generated: p.generated, applicable: p.applicable, asserted: p.asserted, skipped: p.skipped, failed: p.failed, cleanControls: p.cleanControls ?? 0, subcaseCount: Array.isArray(p.subcases) ? p.subcases.length : null })),
  p4bRawObservation: props?.p4bRawObservation ? { rawEqualCases: props.p4bRawObservation.rawEqualCases, rawDifferentCases: props.p4bRawObservation.rawDifferentCases } : null,
  exhaustive: gs?.keyNumbers?.exhaustive ?? null,
  z3: gs?.keyNumbers?.z3 ?? null,
  regressions: gs?.keyNumbers?.regressions ?? null,
  mutationSummary: mut ? { total: mut.total, killed: mut.killed, survived: mut.survived, classificationCounts: mut.classificationCounts, corpus: mut.corpus, baseline: { evaluations: mut.baseline?.evaluations, failureCount: mut.baseline?.failureCount, failuresByProperty: mut.baseline?.failuresByProperty, cellExclusionApplied: mut.baseline?.cellExclusionApplied }, status: mut.status } : null,
  mutants: (mut?.mutants ?? []).map((m) => ({ id: m.id, name: m.name, kind: m.kind, classification: m.classification, killed: m.killed, baselinePassed: m.baselinePassed, mutationApplicationCalls: m.mutationApplicationCalls, verifierErrors: m.verifierErrors, mutatorErrors: m.mutatorErrors, targetDetected: m.targetDetected ?? null, detectedBy: m.detectedBy, acceptedTargets: m.acceptedTargets, counters: m.counters ?? null })),
  negativeControlSummary: ncg ? { total: ncg.total, detectedCount: ncg.detectedCount, status: ncg.status, missed: ncg.controls.filter((c) => !c.detected).map((c) => c.id) } : null,
  negativeControls: (ncg?.controls ?? []).map((c) => ({ id: c.id, fault: c.fault, layer: c.layer, expectedVerdict: c.expectedVerdict, actualVerdict: c.actualVerdict, detected: c.detected, via: c.via, supplementaryGateStatus: c.supplementaryGateStatus ?? null })),
  extFixMapping: {
    "EXT-FV02-01": ["scripts/gate_fv021.mjs#checkPropertyInventory", "scripts/gate_fv021.mjs#validatePropertyCounts", "scripts/contract_fv021.json#propertySuite", "scripts/run_properties_fv021.mjs (P18/P22/P23/P24 subcases)", "FVM29,M30,M31,M37"],
    "EXT-FV02-02": ["scripts/gate_fv021.mjs#requireNonNegativeInt", "scripts/gate_fv021.mjs#evaluatePropertiesGate", "scripts/gate_fv021.mjs#evaluateZ3Gate", "FVM32,M33,M34,M35,M36,M38,M39,M40"],
    "EXT-FV02-03": ["scripts/gate_fv021.mjs#evaluateFinalGate", "scripts/gate_fv021.mjs#evaluateExhaustiveGate", "scripts/gate_fv021.mjs#evaluateMutationsGate", "scripts/gate_fv021.mjs#evaluateRegressionsGate", "scripts/make_gate_summary_fv021.mjs", "FVM41,M42,M43,M44,M45"],
    "EXT-FV02-04": ["scripts/lib_fv021_contract.mjs (runRecord/runIdentity/inputCorpusSha256)", "scripts/init_run_fv021.mjs", "scripts/gate_fv021.mjs#verifyRunIdentity", "scripts/run_properties_fv021.mjs (계약 고정 실행량)", "FVM51,M52,M53"],
    "EXT-FV02-05": ["scripts/gate_fv021.mjs#classifyMutant", "scripts/gate_fv021.mjs#evaluateMutationsGate", "scripts/run_mutations_fv021.mjs (기준선 셀 검사·예외 분리)", "FVM46,M47,M48,M49,M50"],
    "EXT-FV02-06": ["scripts/gate_fv021.mjs#classifyEnumBBranch", "scripts/run_exhaustive_fv021.mjs (분기 분리·arithmeticMisclassifiedAsInfeasible)", "FVM54"],
    "EXT-FV02-07": ["scripts/run_mutations_fv021.mjs (counters: uniqueCorpusInputs/uniqueFundingContexts/uniqueMutatedContexts/mutationApplicationCalls/propertyEvaluations/uniqueDetectedContexts)"],
    "EXT-FV02-08": ["scripts/make_gate_summary_fv021.mjs#resources", "scripts/lib_fv021_contract.mjs#processResources", "각 단계 결과 processResources.stageProcessPeakRssBytes", "z3_verify_fv021.py resource.getrusage"],
  },
  new01Investigation: { file: "findings/FV01-NEW-01-investigation.json", status: new01?.status, sha256: sha(paths.new01) },
  safetyScan: { total_hits: safety?.total_hits, benign_hits: safety?.benign_hits, status: safety?.status, scannedFiles: safety?.scannedFiles, note: "스캐너 자신(결과·로그·스크립트)을 제외한 패키지 전 텍스트 파일을 스캔했다. 매니페스트·SHA256SUMS·이후 생성물은 스캔 시점 이후에 만들어졌으므로 내용은 사전 스캔된 결과에서만 파생한다." },
  resources: gs?.resources ?? null,
  checksumPolicy: "SHA256SUMS.txt는 자기 자신을 제외한 패키지 전 파일을 나열한다(제어 파일 00-FV021-MANIFEST.json 포함). 무결성 검증은 게시 커밋 고정 raw URL 로도 수행.",
};
const filesPre = walk(PKG_DIR, []).filter((f) => !f.endsWith("/00-FV021-MANIFEST.json") && !f.endsWith("/SHA256SUMS.txt")).sort();
manifest.files = filesPre.map((f) => ({ path: f.slice(PKG_DIR.length + 1), bytes: statSync(f).size, sha256: sha(f) }));
manifest.fileCount = manifest.files.length + 2;
writeFileSync(`${PKG_DIR}/00-FV021-MANIFEST.json`, JSON.stringify(manifest, null, 1));
if (writeSums) {
  const all = walk(PKG_DIR, []).filter((f) => !f.endsWith("/SHA256SUMS.txt")).sort();
  const lines = all.map((f) => `${sha(f)}  ./${f.slice(PKG_DIR.length + 1)}`);
  writeFileSync(`${PKG_DIR}/SHA256SUMS.txt`, `${lines.join("\n")}\n`);
  console.log(`SHA256SUMS entries=${lines.length}`);
}
console.log(JSON.stringify({ manifestFile: "00-FV021-MANIFEST.json", manifestFilesListed: manifest.files.length, overall: manifest.gate.overallStatus, fileCount: manifest.fileCount }, null, 1));
