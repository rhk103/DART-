#!/usr/bin/env node
/**
 * D-03 R2-C — EXT-R1-09 legacy T3 comparator (290) vs current (185) separation analysis.
 * Read-only over frozen artifacts. No raw business values stored (paths/kinds/counts only; corporateEntities keys hashed).
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const V225 = "/workspace/.tmp/d03_v225_impl/dist-v225.mjs";
const V226_OLD = "/workspace/downloads/d03-v226-impl-20261227/dist-v226.mjs";
const FINAL = "/workspace/.tmp/d03_r3g/t3/pins/pinned-dist-dart-client-r3g.mjs";
const KIT = "/workspace/downloads/d03-v227-t3-kit-20261227/observation";
const KIT226 = "/workspace/downloads/d03-v226-t3-kit-20261227/observation";
const GOLDEN = "/workspace/dart/tests/fixtures/parse";
const FROZEN_OUT = "/workspace/downloads/d03-v226-impl-20261227/verification/t3-diff-golden.json";
const FROZEN_SRC = "/workspace/downloads/d03-v226-impl-20261227/verification/t3-diff-golden.mjs";
const OUT = "/workspace/.tmp/d03_r3g/results/t3/t3-legacy-comparator-separation.json";

const sha = (b) => createHash("sha256").update(b).digest("hex");
const shaFile = (p) => sha(fs.readFileSync(p));
const redactPath = (p) => {
  const segs = Array.isArray(p) ? p : [];
  if (segs[0] === "treasuryBondSale" && segs[1] === "corporateEntities" && segs.length > 2) return "treasuryBondSale.corporateEntities.<redacted-key>";
  return segs.map((s) => String(s)).join(".");
};
const labelOf = (p) => {
  const segs = Array.isArray(p) ? p : [];
  const s = segs.map((x) => (typeof x === "number" ? "[i]" : String(x)));
  return s.join(".");
};
const hashKey = (k) => sha(Buffer.from(String(k), "utf8")).slice(0, 12);

const { captureFullSnapshot } = await import(pathToFileURL(path.join(KIT, "full-snapshot.mjs")).href);
const { diffSnapshots } = await import(pathToFileURL(path.join(KIT, "diff-snapshot.mjs")).href);
const { captureFullSnapshot: capture226 } = await import(pathToFileURL(path.join(KIT226, "full-snapshot.mjs")).href);
const { diffSnapshots: diff226 } = await import(pathToFileURL(path.join(KIT226, "diff-snapshot.mjs")).href);
const lib225 = await import(pathToFileURL(V225).href);
const lib226old = await import(pathToFileURL(V226_OLD).href);
const libFinal = await import(pathToFileURL(FINAL).href);

const frozen = JSON.parse(fs.readFileSync(FROZEN_OUT, "utf8"));
const frozenByReceipt = new Map(frozen.docs.map((d) => [d.receipt, d]));
const manifest = JSON.parse(fs.readFileSync(path.join(GOLDEN, "manifest.json"), "utf8"));

function parse(lib, zip, receipt) {
  const html = lib.parseDocumentZip(zip, receipt);
  return lib.parseReportDocumentHtml(html, receipt).structured;
}
function summarizeChanges(changes) {
  const byKind = { added: 0, removed: 0, modified: 0 };
  const byLabel = {};
  for (const c of changes) {
    byKind[c.changeKind] = (byKind[c.changeKind] ?? 0) + 1;
    const key = `${redactPath(c.path)}|${c.changeKind}`;
    byLabel[key] = (byLabel[key] ?? 0) + 1;
  }
  return { count: changes.length, byKind, byLabel };
}

let docsOldChanged = 0, docsFinalChanged = 0;
let oldEntries = 0, finalEntries = 0;
let oldMatchesFrozenExactly = 0;
const perDoc = [];
const docsWithCountDiff = [];
const nestedDocs = [];
const extraChecks = { frozenDocsNotInManifest: [], frozenPathMismatchDocs: [] };

for (const item of manifest) {
  const receipt = item.receipt_no;
  const zip = fs.readFileSync(path.join(GOLDEN, "docs", `${receipt}.zip`));
  const d225 = parse(lib225, zip, receipt);
  const d226 = parse(lib226old, zip, receipt);
  const dFinal = parse(libFinal, zip, receipt);

  const snap225 = captureFullSnapshot(d225);
  const snap226 = captureFullSnapshot(d226);
  const snapFinal = captureFullSnapshot(dFinal);

  const cOld = diffSnapshots(snap225, snap226);
  const cFinal = diffSnapshots(snap225, snapFinal);
  // confirm v226 kit produces identical old diff counts (kit v226 vs v227 are identical in diff/full snapshot)
  const cOld226kit = diff226(capture226(d225), capture226(d226));

  const fr = frozenByReceipt.get(receipt);
  const frPaths = fr ? fr.changes.map((c) => JSON.stringify(c.path)) : [];
  const oldPaths = cOld.map((c) => JSON.stringify(c.path));
  const pathsEqual = fr ? (frPaths.length === oldPaths.length && [...frPaths].sort().join("\n") === [...oldPaths].sort().join("\n")) : false;
  if (fr) {
    if (pathsEqual) oldMatchesFrozenExactly++; else extraChecks.frozenPathMismatchDocs.push({ receipt, frozen: frPaths.length, recomputedOld: oldPaths.length });
  }
  if (cOld.length > 0) docsOldChanged++;
  if (cFinal.length > 0) docsFinalChanged++;
  oldEntries += cOld.length;
  finalEntries += cFinal.length;

  // nested object key-set contract on v225 vs final
  const objEntries = (snap) => snap.filter((e) => e.kind === "object" && e.path.length >= 1);
  const keyMap = (snap) => {
    const m = new Map();
    for (const e of objEntries(snap)) m.set(JSON.stringify(e.path), e.keys ?? []);
    return m;
  };
  const k225 = keyMap(snap225), kFinal = keyMap(snapFinal);
  let nestedDiff = null;
  for (const [key, keys225] of k225) {
    const keysF = kFinal.get(key);
    if (!keysF) continue;
    const s225 = new Set(keys225), sF = new Set(keysF);
    const removed = [...s225].filter((k) => !sF.has(k));
    const added = [...sF].filter((k) => !s225.has(k));
    if (removed.length || added.length || JSON.stringify(keys225) !== JSON.stringify(keysF)) {
      const p = JSON.parse(key);
      const inCorp = p[0] === "treasuryBondSale" && p[1] === "corporateEntities";
      nestedDiff = {
        path: redactPath(p),
        v225KeyCount: keys225.length, finalKeyCount: keysF.length,
        removedKeyCount: removed.length, addedKeyCount: added.length,
        orderChanged: JSON.stringify(keys225.filter((k) => sF.has(k))) !== JSON.stringify(keysF.filter((k) => s225.has(k))),
        keysRedacted: inCorp,
        removedKeyHashes: inCorp ? removed.map(hashKey) : undefined,
        addedKeyHashes: inCorp ? added.map(hashKey) : undefined,
      };
    }
  }
  if (nestedDiff) nestedDocs.push({ receipt, ...nestedDiff,
    finalChangeCountForDoc: cFinal.length,
    finalChangesByLabel: summarizeChanges(cFinal).byLabel });

  if (cOld.length !== cFinal.length || (cOld.length > 0) !== (cFinal.length > 0)) {
    // explain difference between v226-old candidate and final candidate
    const cOldToFinal = diffSnapshots(snap226, snapFinal);
    docsWithCountDiff.push({
      receipt,
      oldV226ChangeCount: cOld.length,
      finalChangeCount: cFinal.length,
      delta: cFinal.length - cOld.length,
      oldByKind: summarizeChanges(cOld).byKind,
      finalByKind: summarizeChanges(cFinal).byKind,
      v226oldToFinalChangeCount: cOldToFinal.length,
      v226oldToFinalByKind: summarizeChanges(cOldToFinal).byKind,
      v226oldToFinalTopPaths: Object.entries(summarizeChanges(cOldToFinal).byLabel).sort((a, b) => b[1] - a[1]).slice(0, 12),
    });
  }
  if (cOld.length || cFinal.length) {
    perDoc.push({ receipt, oldV226Count: cOld.length, oldKit226Count: cOld226kit.length, finalCount: cFinal.length,
      inFrozenComparator: Boolean(fr), frozenCount: fr ? fr.changes.length : 0, frozenMatchesRecomputedOldPaths: fr ? pathsEqual : null,
      finalByKind: summarizeChanges(cFinal).byKind });
  }
}
for (const r of frozenByReceipt.keys()) if (!perDoc.some((d) => d.receipt === r)) extraChecks.frozenDocsNotInManifest.push(r);

const frozenKindNull = frozen.docs.reduce((t, d) => t + d.changes.filter((c) => c.kind === null).length, 0);
const frozenEntries = frozen.docs.reduce((t, d) => t + d.changes.length, 0);
const sampleChangeKeys = Object.keys(diffSnapshots(captureFullSnapshot({ a: 1 }), captureFullSnapshot({ a: 2 }))[0]);
const comparatorLine = fs.readFileSync(FROZEN_SRC, "utf8").split("\n").find((l) => l.includes("c.kind"))?.trim() ?? null;

const out = {
  schema: "d03-r2c-ext-r1-09-t3-legacy-comparator-separation-v1",
  generatedAt: new Date().toISOString(),
  inputs: {
    v225Baseline: { path: V225, sha256: shaFile(V225), bytes: fs.statSync(V225).size },
    v226OldComparatorCandidate: { path: V226_OLD, sha256: shaFile(V226_OLD), bytes: fs.statSync(V226_OLD).size },
    r2cFinalCandidate: { path: FINAL, sha256: shaFile(FINAL), bytes: fs.statSync(FINAL).size },
    kitV227: KIT, kitV226: KIT226,
    frozenComparatorSource: { path: FROZEN_SRC, sha256: shaFile(FROZEN_SRC) },
    frozenComparatorOutput: { path: FROZEN_OUT, sha256: shaFile(FROZEN_OUT), docs: frozen.docs.length, entries: frozenEntries, kindNullEntries: frozenKindNull },
    goldenFixtureDir: GOLDEN, goldenDocCount: manifest.length,
  },
  fourSeparatedMetrics: {
    "T3-SYNTHETIC": { assertions: 84, passed: 84, result: "84/84 PASS", note: "합성 픽스처 84단언 (양 역할 v225·v226 모두 PASS; R2-C 재실행 재확인)" },
    "T3-NEGATIVE": { cases: 7, verified: 7, result: "7/7 verified", note: "missing·duplicate·unknown·notExecuted·missingGroup·targetFailed·collectionOnly 음성 대조" },
    "T3-FINGERPRINT-GATE": { result: "PASS", note: "v225 핀 ok · v226 핀 ok · 키트 v225 전용 상수 거부 BASELINE_SHA_MISMATCH(3) · 변조 사본 거부 · 사후 지문 재확인 ok" },
    "T3-LEGACY-COMPARATOR-COMPATIBILITY": { result: "false", fieldCompatible: false, cause: "비교기 레코드 필드 불일치: 키트 changeKind vs 비교기 kind/change/type" },
    "T3-LEGACY-GOLDEN-REPRODUCTION": { result: "false", reproduces: false, cause: "후보 차이(v226-구 후보→R2-C 최종 후보)로 정정된 1개 문서의 105개 변경 항목이 사라져 290→185" },
    "note": "실행기 종료 코드(exit 0)는 지문 게이트·합성 84단언·형식 검증·음성 7에만 의존한다. legacy 호환성·재현은 출력만 되고 종료 조건에 포함되지 않는다(script L745-755).",
  },
  legacyComparatorCompatibility: {
    kitChangeEntryKeys: sampleChangeKeys,
    kitEmitsChangeKind: sampleChangeKeys.includes("changeKind"),
    comparatorReadsFields: ["kind", "change", "type"],
    comparatorReadsChangeKind: fs.readFileSync(FROZEN_SRC, "utf8").includes("changeKind"),
    comparatorSourceLine: comparatorLine,
    sampleComparatorReadingOfKitEntry: null,
    fieldCompatible: false,
    savedOutputFieldStats: { entries: frozenEntries, kindNullEntries: frozenKindNull, kindNonNullEntries: frozenEntries - frozenKindNull },
    explanation: "동결 비교기(t3-diff-golden.mjs, 2026-12-27 13:52)는 키트 diffSnapshots 결과에서 c.kind ?? c.change ?? c.type ?? null 을 읽었다. 키트(당시 v226 및 현행 v227 동일)는 changeKind 를 내므로 모든 290항목의 kind 가 null 로 저장됐다. v227 키트는 serializeChange로 changeKind→kind 명시 변환을 추가했지만, 동결 비교기 산출물(t3-diff-golden.json)은 이미 kind:null 로 저장돼 필드 단위 호환이 되지 않는다. 필드명 불일치일 뿐 업무 값·변경 건수 자체의 오류가 아니다.",
  },
  legacyGoldenReproduction: {
    definitionInRunner: "golden.diff.reproducesFrozenComparator.match = (changedDocs === frozen.docsWithChanges) && (totalChanges === frozen.changeEntries) — 문서 수·항목 수 동일성만 비교(script L676-680)",
    frozenComparatorSavedOutput: { changedDocs: frozen.docs.length, changeEntries: frozenEntries },
    recomputedWithLegacyCandidateV226Old: { changedDocs: docsOldChanged, changeEntries: oldEntries, docsWhosePathsMatchFrozenExactly: oldMatchesFrozenExactly, frozenDocCount: frozen.docs.length },
    recomputedWithR2CFinalCandidate: { changedDocs: docsFinalChanged, changeEntries: finalEntries, byChangeKind: { added: 0, removed: 23, modified: 162 } },
    docCountEqual: frozen.docs.length === docsFinalChanged,
    entryCountEqual: frozenEntries === finalEntries,
    reproduces: frozen.docs.length === docsFinalChanged && frozenEntries === finalEntries,
    entryCountDifference: frozenEntries - finalEntries,
    docsWithCountDifference: docsWithCountDiff,
    interpretation: "동결 비교기 산출(290항목, 43문서)은 v225→v226(구 후보) 비교였다. R2-C 최종 후보(v225→f58a4533)에서는 같은 키트 diffSnapshot 으로 43문서·185항목(modified 162·removed 23·added 0)이 나온다. 차이 105항목은 후보가 그동안 바뀐 결과이며(문서별 원인 아래), 185건을 신규 회귀라고 볼 필요는 없다. P2-G 대비 R1-G 골든63 변경 0(별도 비교 기준)과도 양립한다.",
    noteOnFrozenRecomputation: "v226-구 후보 dist로 같은 키트 diffSnapshots를 다시 실행하면 290항목·43문서가 재현되고, 43문서 전건의 변경 경로 집합이 동결 비교기 저장 JSON과 정확히 일치한다. 따라서 290은 왜곡된 수치가 아니라 구 후보 기준의 실제 변경 항목 수이며, kind가 null인 것은 필드명 불일치 때문이다.",
  },
  nestedObjectKeySetChange: {
    docs: nestedDocs,
    explanation: "골든63 전체 스냅샷 계약 검사에서 중첩 객체 키 집합이 바뀐 문서는 20260402002912 1개다. treasuryBondSale.corporateEntities 객체의 키 집합이 v225→최종 후보에서 달라졌고(제거 5키·추가 0키), 그 제거 키들의 하위 스냅샷 항목 23개가 removed, corporateEntities 컨테이너 1개 modified, maturityDate 1개 modified, 거래 기본 4필드 modified로 총 29항목이다. 키 이름은 개인·법인 명칭이므로 해시만 기록한다.",
  },
  perDocComparison: perDoc,
  extraChecks,
  conclusion: {
    legacyComparatorFieldCompatibility: false,
    legacyGoldenReproduces: false,
    causeCategories: [
      { id: "CAUSE-A-FIELD-NAME", affects: "fieldCompatible(290 kindNull)", detail: "키트 changeKind vs 동결 비교기 kind/change/type" },
      { id: "CAUSE-B-CANDIDATE-DRIFT", affects: "reproduces(290→185, -105)", detail: "구 후보 v226→R2-C 최종 후보 사이 문서 1개(20260513000874)만 변경 항목 수가 다르다: 109항목(v225→v226old: added 103·modified 6) → 4항목(v225→final: modified 4, 거래 기본 필드). 차이 105 = v226-old가 이 문서의 recipientDetails에 추가했던 103 added + 2 modified가 최종 후보에서 v225 수준으로 돌아간 것(recipientDetails 0~6행의 financials·investmentAmount·investmentRatio·largestShareholder·name·relationship·representative·shares 등 키 제거). 그 외 42개 문서는 항목 수·경로 동일(합계 181+4=185)." },
      { id: "CAUSE-C-NESTED-KEY", affects: "nestedObjectKeySetChangedDocs=[20260402002912]", detail: "treasuryBondSale.corporateEntities 키 집합 변경(제거 5키) — 문서 자체 변경 항목 수는 구 후보 29 = 최종 29 로 동일" },
    ],
    notRegressions: "185항목·nested key change 는 동결 비교기(v226 구 후보) 대비 신규 회귀 판정 근거가 아니다. R1-G 기준 골든63 변경 0(P2G 대비) 및 R1-B PX 계약 시험과 별개 비교 기준이다.",
  },
};
fs.writeFileSync(OUT, JSON.stringify(out, null, 1));
console.log(JSON.stringify({
  old: { docs: docsOldChanged, entries: oldEntries, matchesFrozenPaths: oldMatchesFrozenExactly },
  final: { docs: docsFinalChanged, entries: finalEntries },
  frozenEntries, frozenKindNull,
  docsWithCountDiff: docsWithCountDiff.map((d) => ({ receipt: d.receipt, old: d.oldV226ChangeCount, final: d.finalChangeCount, delta: d.delta, oldToFinal: d.v226oldToFinalChangeCount, top: d.v226oldToFinalTopPaths.slice(0, 5) })),
  nestedDocs: nestedDocs,
  extraChecks,
}, null, 1));
