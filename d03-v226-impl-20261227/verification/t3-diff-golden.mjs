#!/usr/bin/env node
/**
 * v2.2.6 교차 검증 — T3 키트 관측 모듈(`observation/full-snapshot.mjs`·`diff-snapshot.mjs`·`snapshot.mjs`)로
 * 63건 골든 코퍼스 문서의 v225↔v226 공개 structured 전체 스냅샷 차이를 낸다(읽기 전용, T3 키트 무수정).
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
const [dist225, dist226, outPath] = process.argv.slice(2);
const kit = "/workspace/downloads/d03-v226-t3-kit-20261227/observation";
const { captureFullSnapshot } = await import(pathToFileURL(path.join(kit, "full-snapshot.mjs")).href);
const { diffSnapshots } = await import(pathToFileURL(path.join(kit, "diff-snapshot.mjs")).href);
const { snapshotPublicFields } = await import(pathToFileURL(path.join(kit, "snapshot.mjs")).href);
const lib225 = await import(pathToFileURL(dist225).href);
const lib226 = await import(pathToFileURL(dist226).href);
const fixtureDir = "/workspace/.tmp/d03_v226_impl/dart/tests/fixtures/parse";
const manifest = JSON.parse(fs.readFileSync(path.join(fixtureDir, "manifest.json"), "utf8"));
const out = { docs: [], keyOrderSame: true, keyCount: [], changedPaths: {} };
for (const item of manifest) {
  const zip = fs.readFileSync(path.join(fixtureDir, "docs", `${item.receipt_no}.zip`));
  const t225 = lib225.parseDocumentZip(zip, item.receipt_no);
  const t226 = lib226.parseDocumentZip(zip, item.receipt_no);
  const d225 = lib225.parseReportDocumentHtml(t225, item.receipt_no).structured;
  const d226 = lib226.parseReportDocumentHtml(t226, item.receipt_no).structured;
  const keys225 = Object.keys(d225); const keys226 = Object.keys(d226);
  if (JSON.stringify(keys225) !== JSON.stringify(keys226)) out.keyOrderSame = false;
  out.keyCount.push(keys225.length);
  const changes = diffSnapshots(captureFullSnapshot(d225), captureFullSnapshot(d226));
  if (changes.length > 0) {
    out.docs.push({ receipt: item.receipt_no, changes: changes.map((c) => ({ path: c.path ?? c.field ?? JSON.stringify(c).slice(0, 80), kind: c.kind ?? c.change ?? c.type ?? null, before: c.before ?? c.oldValue ?? null, after: c.after ?? c.newValue ?? null })) });
    for (const c of changes) { const p = String(c.path ?? c.field ?? "?"); out.changedPaths[p] = (out.changedPaths[p] ?? 0) + 1; }
  }
  // 14경로 원자 관측도 예외 없이 실행돼야 한다.
  snapshotPublicFields(lib225.parseReportDocumentHtml(t225, item.receipt_no));
  snapshotPublicFields(lib226.parseReportDocumentHtml(t226, item.receipt_no));
}
fs.writeFileSync(outPath, JSON.stringify({ docs: out.docs, keyOrderSame: out.keyOrderSame, keyCounts: [...new Set(out.keyCount)], changedPaths: out.changedPaths }, null, 1));
console.log(JSON.stringify({ changedDocs: out.docs.length, keyOrderSame: out.keyOrderSame, keyCounts: [...new Set(out.keyCount)], changedPaths: out.changedPaths }, null, 1));
