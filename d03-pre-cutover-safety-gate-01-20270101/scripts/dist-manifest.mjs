import { createHash } from "node:crypto";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { execSync } from "node:child_process";
const sha = (b) => createHash("sha256").update(b).digest("hex");
function manifest(dir) {
  const files = [];
  const walk = (d) => { for (const n of readdirSync(d).sort()) { const p = `${d}/${n}`; const st = statSync(p); if (st.isDirectory()) walk(p); else files.push({ rel: p.slice(dir.length + 1), bytes: st.size, sha256: sha(readFileSync(p)) }); } };
  walk(dir); files.sort((a, b) => a.rel.localeCompare(b.rel));
  return { fileCount: files.length, manifestSha256: sha(Buffer.from(files.map((f) => `${f.rel}:${f.bytes}:${f.sha256}`).join("\n"))), files };
}
const which = process.argv[2];
if (which === "api") {
  const dir = "/workspace/.tmp/d03pre/wt/artifacts/api-server/dist";
  const m = manifest(dir);
  const pick = (rel) => { const f = m.files.find((x) => x.rel === rel); return f ? { sha256: f.sha256, bytes: f.bytes } : null; };
  console.log(JSON.stringify({ fileCount: m.fileCount, manifestSha256: m.manifestSha256, appMjs: pick("app.mjs"), serviceMjs: pick("dart-bot/service.mjs"), indexMjs: pick("index.mjs"), disclosureEligibilityMjs: pick("dart-bot/disclosure-eligibility.mjs"), capitalLedgerStoreMjs: pick("dart-bot/capital-ledger-store.mjs") }));
} else if (which === "admin") {
  const dir = "/workspace/.tmp/d03pre/wt/artifacts/dart-admin/dist/public";
  const m = manifest(dir);
  const pick = (rel) => { const f = m.files.find((x) => x.rel === rel); return f ? { sha256: f.sha256, bytes: f.bytes } : null; };
  console.log(JSON.stringify({ fileCount: m.fileCount, manifestSha256: m.manifestSha256, indexHtml: pick("index.html"), rootFiles: m.files.filter((f) => !f.rel.includes("/")).length }));
}
