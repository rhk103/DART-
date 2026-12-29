// Compute per-field sha256 (16 hex) hashes of structured output for the 63-doc golden corpus.
// Usage: node golden63_hashes.mjs <tree> <out.json>
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import path from "node:path";

const tree = process.argv[2];
const out = process.argv[3];
const fixtureDir = path.join(tree, "tests/fixtures/parse");
const manifest = JSON.parse(readFileSync(path.join(fixtureDir, "manifest.json"), "utf8"));
const { parseDocumentZip, parseReportDocumentHtml } = await import(`file://${tree}/artifacts/api-server/dist/dart-bot/dart-client.mjs`);

function stableStringify(value) {
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(stableStringify).join(",")}]`;
  const keys = Object.keys(value).sort();
  return `{${keys.map((key) => `${JSON.stringify(key)}:${stableStringify(value[key])}`).join(",")}}`;
}
function fieldHashes(structured) {
  const hashes = {};
  for (const key of Object.keys(structured).sort()) {
    const payload = stableStringify(structured[key]);
    if (payload === undefined) continue;
    hashes[key] = createHash("sha256").update(payload).digest("hex").slice(0, 16);
  }
  return hashes;
}
const result = {};
for (const item of manifest) {
  const doc = parseReportDocumentHtml(parseDocumentZip(
    readFileSync(path.join(fixtureDir, "docs", `${item.receipt_no}.zip`)),
    item.receipt_no,
  ));
  result[item.receipt_no] = { corp_name: item.corp_name, hashes: fieldHashes(doc.structured) };
}
writeFileSync(out, JSON.stringify({ tree, docs: manifest.length, result }, null, 1) + "\n");
console.log(`wrote ${out} docs=${manifest.length}`);
