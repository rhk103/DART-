#!/usr/bin/env node
/**
 * v2.2.7(V227-G) — T3 키트 관측 모듈로 63건 골든 코퍼스 공개 structured 전체 경로 diff(v226 ↔ v227).
 *  · changeKind 계약(`added`/`removed`/`modified`)을 명시적으로 검증·변환한다(EXT-08 교정).
 *  · 경로 식별 키는 관측기와 같은 규칙(JSON.stringify(path))을 쓴다(EXT-V226-13 교정).
 *  · 문서별 진행을 JSONL 에 이어 써서 재개할 수 있다.
 * 사용: node golden-diff-v227.mjs <dist-before> <dist-after> <out.json>
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const [distBefore, distAfter, outPath] = process.argv.slice(2);
const kit = "/workspace/downloads/d03-v226-t3-kit-20261227/observation";
const { captureFullSnapshot } = await import(pathToFileURL(path.join(kit, "full-snapshot.mjs")).href);
const { diffSnapshots } = await import(pathToFileURL(path.join(kit, "diff-snapshot.mjs")).href);
const { snapshotPublicFields } = await import(pathToFileURL(path.join(kit, "snapshot.mjs")).href);
const libBefore = await import(pathToFileURL(distBefore).href);
const libAfter = await import(pathToFileURL(distAfter).href);
const fixtureDir = "/workspace/.tmp/d03_v227_impl/dart/tests/fixtures/parse";
const manifest = JSON.parse(fs.readFileSync(path.join(fixtureDir, "manifest.json"), "utf8"));
const progressPath = `${outPath}.progress.jsonl`;
const done = new Map();
if (fs.existsSync(progressPath)) {
  for (const line of fs.readFileSync(progressPath, "utf8").split("\n")) {
    if (!line.trim()) continue;
    const entry = JSON.parse(line);
    done.set(entry.receipt, entry);
  }
}
const ALLOWED_KINDS = new Set(["added", "removed", "modified"]);
function serializeChange(c) {
  if (!Array.isArray(c.path)) throw new Error("INVALID_CHANGE_PATH");
  if (!ALLOWED_KINDS.has(c.changeKind)) throw new Error(`INVALID_CHANGE_KIND:${c.changeKind}`);
  if (!Object.hasOwn(c, "before") || !Object.hasOwn(c, "after")) throw new Error("INCOMPLETE_CHANGE_EVIDENCE");
  return { path: c.path, pathKey: JSON.stringify(c.path), kind: c.changeKind, before: c.before, after: c.after };
}
const outFd = fs.openSync(progressPath, "a");
const started = Date.now();
for (const item of manifest) {
  if (done.has(item.receipt_no)) continue;
  if (Date.now() - started > 230_000) { console.error("time-chunk-stop"); break; }
  const zip = fs.readFileSync(path.join(fixtureDir, "docs", `${item.receipt_no}.zip`));
  const tBefore = libBefore.parseDocumentZip(zip, item.receipt_no);
  const tAfter = libAfter.parseDocumentZip(zip, item.receipt_no);
  const docBefore = libBefore.parseReportDocumentHtml(tBefore, item.receipt_no);
  const docAfter = libAfter.parseReportDocumentHtml(tAfter, item.receipt_no);
  const keysBefore = Object.keys(docBefore.structured);
  const keysAfter = Object.keys(docAfter.structured);
  const changes = diffSnapshots(captureFullSnapshot(docBefore.structured), captureFullSnapshot(docAfter.structured)).map(serializeChange);
  snapshotPublicFields(docBefore);
  snapshotPublicFields(docAfter);
  const entry = {
    receipt: item.receipt_no,
    corp: item.corp_name,
    title: item.title,
    keyOrderSame: JSON.stringify(keysBefore) === JSON.stringify(keysAfter),
    keyCount: keysAfter.length,
    changes,
  };
  fs.writeSync(outFd, `${JSON.stringify(entry)}\n`);
  done.set(item.receipt_no, entry);
}
fs.closeSync(outFd);
const entries = [...done.values()];
const changed = entries.filter((entry) => entry.changes.length > 0);
const out = {
  generatedAt: new Date().toISOString(),
  distBefore,
  distAfter,
  docsTotal: manifest.length,
  docsObserved: entries.length,
  keyOrderSame: entries.every((entry) => entry.keyOrderSame),
  keyCounts: [...new Set(entries.map((entry) => entry.keyCount))],
  changedDocs: changed.map((entry) => ({
    receipt: entry.receipt,
    corp: entry.corp,
    changeCount: entry.changes.length,
    changes: entry.changes,
  })),
};
fs.writeFileSync(outPath, JSON.stringify(out, null, 1));
console.log(JSON.stringify({ docsTotal: out.docsTotal, docsObserved: out.docsObserved, keyOrderSame: out.keyOrderSame, keyCounts: out.keyCounts, changedDocs: out.changedDocs.length }));
