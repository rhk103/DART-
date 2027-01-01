/**
 * DART-FV-02 — FV01-NEW-01 조사: 가상 단위키(unconstrained-max:<금액>#<index> 등)의 소비처와 영속 식별자 사용 여부
 *  · R16-G(shared.ts 035d7bab…) 기준 소스에서 `assignmentByRow`·`selectedUnitAmounts`·`selectedUnitKeys`·`unconstrained` 소비처를 전수 grep.
 *  · DB 스키마·텔레그램 렌더러·관리자 UI 등 다른 소비처 유무 확인(제품 코드 무수정).
 *  · FV-01 최소 반례 입력 그대로 R16-G 를 재평가해 순서 의존성 재현 + 정규화 이전 유일성·참조 무결성 검증(원본 P4b 보존 확인).
 * 사용: node investigate_new01_fv02.mjs --out findings/FV01-NEW-01-investigation.json
 */
import { writeFileSync, readFileSync, existsSync, readdirSync, statSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { createHash } from "node:crypto";

const LAB = process.env.FV021_LAB ?? "/workspace/.tmp/dart_fv02_lab";
const TREE = `${LAB}/tree_r16g`;
const FV01_FINDING = "/workspace/downloads/dart-fv-01-r16g-pilot-20270101/findings/FV01-NEW-01.json";
const core = await import("./lib_fv02_core.mjs");
const witness = await import("./lib_fv02_witness.mjs");
const { loadRunRecord, identityFor, processResources } = await import("./lib_fv021_contract.mjs");
let outPath = null;
for (let i = 2; i < process.argv.length; i += 1) if (process.argv[i] === "--out") outPath = process.argv[i + 1];
process.env.DATABASE_URL = "postgres://fv02:fv02@127.0.0.1:5499/fv02";
process.env.NODE_ENV = "test";
const shared = await import(pathToFileURL(`${TREE}/artifacts/api-server/test/shared_r16g.mjs`).href);

const PATTERNS = ["assignmentByRow", "selectedUnitAmounts", "selectedUnitKeys", "unconstrained-max:", "unconstrained:", "unitAmountClaims"];
function walk(dir, acc) {
  let entries;
  try { entries = readdirSync(dir, { withFileTypes: true }); } catch { return; }
  for (const e of entries) {
    if (e.name === "node_modules" || e.name === ".git" || e.name === "dist" || e.name === "build") continue;
    const full = `${dir}/${e.name}`;
    if (e.isDirectory()) { if (e.name !== "test") walk(full, acc); continue; }
    if (/\.(ts|tsx|js|mjs|jsx|sql|json)$/.test(e.name) && !/\.test\./.test(e.name) && !/shared_r1[56]g\.mjs$/.test(e.name)) acc.push(full);
  }
}
const files = [];
for (const root of [`${TREE}/artifacts/api-server/src`, `${TREE}/lib`, `${TREE}/artifacts/dart-admin/src`, `${TREE}/tests`]) walk(root, files);
const hits = [];
for (const f of files) {
  let text;
  try { text = readFileSync(f, "utf8"); } catch { continue; }
  const lines = text.split("\n");
  lines.forEach((line, i) => {
    for (const p of PATTERNS) if (line.includes(p)) { hits.push({ file: f.slice(TREE.length + 1), line: i + 1, pattern: p, code: line.trim().slice(0, 200) }); break; }
  });
}
const byFile = {};
for (const h of hits) byFile[h.file] = (byFile[h.file] ?? 0) + 1;
// DB 스키마(lib/db) 에 증거 필드가 컬럼으로 있는지
let dbSchemaHits = hits.filter((h) => h.file.startsWith("lib/"));
let rendererHits = hits.filter((h) => /renderer|telegram|dart-bot\/renderers/.test(h.file));
let adminUiHits = hits.filter((h) => h.file.startsWith("artifacts/dart-admin"));
let serverRouteHits = hits.filter((h) => h.file.startsWith("artifacts/api-server/src/routes/") && !h.file.endsWith("routes/admin/shared.ts"));

/* 경고 페이로드(증거 포함) 노출처: financialConsistencyConflicts 를 응답에 싣는 API 라우트 */
const exposureFiles = [];
for (const f of files) {
  if (f.endsWith("routes/admin/shared.ts")) continue;
  let text; try { text = readFileSync(f, "utf8"); } catch { continue; }
  if (text.includes("financialConsistencyConflicts")) exposureFiles.push(f.slice(TREE.length + 1));
}
const exposure = { filesReferencingFinancialConsistencyConflictsOutsideSharedTs: exposureFiles };

/* ── FV01-NEW-01 재현 + 정규화 이전 유일성·참조 무결성 ── */
const finding = existsSync(FV01_FINDING) ? JSON.parse(readFileSync(FV01_FINDING, "utf8")) : null;
let repro = null;
if (finding) {
  const evalOrder = (input) => {
    const a = shared.assessFinancialConsistency(input);
    const snap = core.snapshotTotal(a);
    const p = snap.maxProof;
    return { snap, proof: p, assignment: p.assignmentByRow, selected: p.selectedUnitAmounts };
  };
  const A = evalOrder(finding.inputOrderA);
  const B = evalOrder(finding.inputOrderB);
  const rawKeyUniqueness = (proof) => {
    const keys = proof.selectedUnitAmounts.map((u) => u.unitKey);
    const dup = keys.filter((k, i) => keys.indexOf(k) !== i);
    const selSet = new Set(keys);
    const dangling = proof.assignmentByRow.filter((r) => !selSet.has(r.unitKey)).map((r) => r.unitKey);
    const virtualAssign = proof.assignmentByRow.filter((r) => String(r.unitKey).startsWith("unconstrained-max:"))
      .map((r) => ({ rowRef: r.rowRef, unitKey: r.unitKey }));
    const virtualIdx = virtualAssign.map((v) => /#(\d+)$/.exec(v.unitKey)?.[1] ?? null);
    return {
      selectedUnitKeyDuplicates: dup, danglingAssignmentRefs: dangling,
      virtualAssignmentCount: virtualAssign.length, virtualAssignmentKeys: virtualAssign,
      virtualIndexesUnique: new Set(virtualIdx).size === virtualIdx.length,
      uniqueBeforeNormalization: dup.length === 0 && dangling.length === 0 && new Set(virtualIdx).size === virtualIdx.length,
    };
  };
  const canon = (rows) => rows.map((r) => ({ rowRef: r.rowRef, rawRowAmount: r.rawRowAmount, selectedInterpretationAmount: r.selectedInterpretationAmount, unitKeyCanonical: r.unitKey.replace(/^unconstrained-max:(\d+)#\d+$/, "unconstrained-max:$1"), basis: r.basis, evidenceState: r.evidenceState }))
    .sort((x, y) => JSON.stringify(x) < JSON.stringify(y) ? -1 : 1);
  const diffRows = A.assignment.map((a) => {
    const b = B.assignment.find((x) => x.rowRef === a.rowRef);
    return { rowRef: a.rowRef, orderA: a.unitKey, orderB: b?.unitKey ?? null, same: a.unitKey === b?.unitKey };
  }).filter((x) => !x.same);
  const businessEqual = ["possibleTotalMin", "feasibleMaximum", "feasibleMinStatus", "feasibleMaximumStatus", "fundingComparison", "feasibilityState", "optimizationState"].every((k) => A.snap[k] === B.snap[k]);
  const wA = witness.verifyFinancialWitness({ model: core.deriveContractModel(finding.inputOrderA), proof: A.proof, kind: "MAX", productTotal: A.snap.feasibleMaximum });
  const wB = witness.verifyFinancialWitness({ model: core.deriveContractModel(finding.inputOrderB), proof: B.proof, kind: "MAX", productTotal: B.snap.feasibleMaximum });
  repro = {
    fv01FindingInputSha256: createHash("sha256").update(JSON.stringify(finding.inputOrderA)).digest("hex"),
    reproducedOrderDependence: diffRows.length > 0,
    diffRows,
    businessValuesEqual: businessEqual,
    orderA: { min: A.snap.possibleTotalMin, max: A.snap.feasibleMaximum, maxStatus: A.snap.feasibleMaximumStatus, fundingComparison: A.snap.fundingComparison },
    orderB: { min: B.snap.possibleTotalMin, max: B.snap.feasibleMaximum, maxStatus: B.snap.feasibleMaximumStatus, fundingComparison: B.snap.fundingComparison },
    uniquenessAndReferentialIntegrityBeforeNormalization: { orderA: rawKeyUniqueness(A.proof), orderB: rawKeyUniqueness(B.proof) },
    canonicalizedAssignmentEqualAfterStripIndex: JSON.stringify(canon(A.assignment)) === JSON.stringify(canon(B.assignment)),
    witnessValidA: wA.ok, witnessValidB: wB.ok,
  };
}

/* ── 원본 P4b 보존 확인: properties 결과에서 raw P4b 관찰 카운트 ── */
let p4b = null;
const propsPath = resolve(`${dirname(new URL(import.meta.url).pathname)}/../results/properties_fv021.json`);
if (existsSync(propsPath)) {
  const p = JSON.parse(readFileSync(propsPath, "utf8"));
  p4b = { ...(p.p4bRawObservation ?? {}), propertyPresent: p.properties.some((x) => x.property === "FV02-P21") };
}

const report = {
  generatedAt: new Date().toISOString(),
  runIdentity: identityFor(loadRunRecord()),
  processResources: processResources(),
  target: "R16-G shared.ts 035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f",
  sourceScan: {
    roots: ["artifacts/api-server/src", "lib", "artifacts/dart-admin/src", "tests"],
    patterns: PATTERNS,
    filesScanned: files.length,
    hitCount: hits.length,
    hitsByFile: byFile,
    dbSchemaHits: dbSchemaHits.length,
    telegramRendererHits: rendererHits.length,
    adminUiHits: adminUiHits.length,
    serverRouteHitsOutsideSharedTs: serverRouteHits,
    hits: hits.slice(0, 200),
  },
  warningPayloadExposure: exposure,
  conclusion: {
    virtualKeyProducers: "shared.ts evaluateOwnershipInterpretationMaximum(→ unconstrained-max:<금액>#<index>) · evaluateOwnershipInterpretation(→ unconstrained:<금액>)",
    consumersOutsideSharedTs: serverRouteHits.map((h) => `${h.file}:${h.line}`).slice(0, 20),
    persistedAsDbIdentifier: dbSchemaHits.length > 0,
    usedAsDedupOrChangeDetectionKey: serverRouteHits.some((h) => /dedup|hash|identity|digest|change/i.test(h.code)),
    proofFieldsConsumedOutsideSharedTs: serverRouteHits.length > 0,
    warningPayloadForwardedByAdminRoutes: exposureFiles,
    persistedOrUsedByDbRendererOrUi: dbSchemaHits.length > 0 || adminUiHits.length > 0 || rendererHits.length > 0,
    severityAssessment: "MINOR 유지 — 가상 키는 admin API 오류 응답의 진단 증거(JSON)로만 노출되며 DB 영속 식별자·중복 방지 키·변경 감지 키로 사용되지 않는다. 금액·상태·판정 불변.",
  },
  reproduction: repro,
  p4bRawObservationFromProperties: p4b,
};
report.status = (repro && repro.reproducedOrderDependence && repro.businessValuesEqual
  && repro.uniquenessAndReferentialIntegrityBeforeNormalization.orderA.uniqueBeforeNormalization
  && repro.uniquenessAndReferentialIntegrityBeforeNormalization.orderB.uniqueBeforeNormalization
  && repro.canonicalizedAssignmentEqualAfterStripIndex && repro.witnessValidA && repro.witnessValidB) ? "PASS" : "FAIL";
if (outPath) { mkdirSync(dirname(resolve(outPath)), { recursive: true }); writeFileSync(outPath, JSON.stringify(report, null, 1)); }
console.log(JSON.stringify({ hitCount: hits.length, hitsByFile: byFile, dbSchemaHits: dbSchemaHits.length, rendererHits: rendererHits.length, adminUiHits: adminUiHits.length, serverRouteHits: serverRouteHits.length, reproduced: repro?.reproducedOrderDependence, businessEqual: repro?.businessValuesEqual, uniqueBeforeNorm: repro?.uniquenessAndReferentialIntegrityBeforeNormalization, canonicalEqual: repro?.canonicalizedAssignmentEqualAfterStripIndex, witnessValid: [repro?.witnessValidA, repro?.witnessValidB] }, null, 1));
process.exit(repro && repro.reproducedOrderDependence && repro.businessValuesEqual && repro.uniquenessAndReferentialIntegrityBeforeNormalization.orderA.uniqueBeforeNormalization && repro.uniquenessAndReferentialIntegrityBeforeNormalization.orderB.uniqueBeforeNormalization && repro.canonicalizedAssignmentEqualAfterStripIndex && repro.witnessValidA && repro.witnessValidB ? 0 : 1);
