#!/usr/bin/env node
/**
 * Isolated bundle builder — product `toPublicExtracted` (routes/public.ts, not exported from source).
 * Reads the ORIGINAL product source file read-only, appends an in-memory named export at bundle time
 * (never touches the file on disk), stubs every import the function does not use, and emits an ESM
 * bundle exporting the real product function `toPublicExtracted`.
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { createRequire } from "node:module";

const PUBLIC_TS = process.argv[2] ?? "/workspace/dart/artifacts/api-server/src/routes/public.ts";
const OUT = process.argv[3] ?? "/workspace/downloads/d03-v228-spec-and-verifier-20261227/bundles/public-projection-v227.mjs";
const require = createRequire("/workspace/dart/artifacts/api-server/package.json");
const esbuild = require("esbuild");

const src = fs.readFileSync(PUBLIC_TS, "utf8");
const srcSha = createHash("sha256").update(src).digest("hex");

// collect imported local binding names from the real source (type-only specifiers excluded)
const names = new Set();
const importRe = /import\s+(?:type\s+)?\{([^}]*)\}\s+from\s+["'][^"']+["']/g;
for (const m of src.matchAll(importRe)) {
  for (const raw of m[1].split(",")) {
    const item = raw.trim();
    if (!item || /^type\s/.test(item)) continue;
    const parts = item.split(/\s+as\s+/);
    names.add((parts[1] ?? parts[0]).trim());
  }
}
for (const m of src.matchAll(/import\s+([A-Za-z_$][\w$]*)\s*(?:,\s*\{[^}]*\})?\s+from\s+["'][^"']+["']/g)) {
  names.add(m[1]);
}
if (!/function\s+toPublicExtracted\s*\(/.test(src)) throw new Error("toPublicExtracted not found in product source");
if (/export\s+(?:async\s+)?function\s+toPublicExtracted\b/.test(src) || /export\s*\{[^}]*\btoPublicExtracted\b/.test(src)) {
  throw new Error("toPublicExtracted is already exported — export injection not needed");
}

const stub = [
  "const universal = new Proxy(function () {}, {",
  "  get(_t, prop) { if (prop === Symbol.toPrimitive) return () => ''; if (prop === 'toString') return () => ''; if (prop === 'then') return undefined; return universal; },",
  "  apply() { return universal; }, construct() { return universal; },",
  "});",
  ...[...names].map((n) => `export const ${n} = universal;`),
  "export default universal;",
].join("\n");

const result = await esbuild.build({
  entryPoints: [PUBLIC_TS],
  bundle: true,
  format: "esm",
  platform: "node",
  write: false,
  logLevel: "silent",
  plugins: [{
    name: "public-to-public-extracted",
    setup(build) {
      build.onResolve({ filter: /^.*$/ }, (args) => {
        if (args.kind === "entry-point") return { path: path.resolve(args.path) };
        return { path: "stub", namespace: "stub" };
      });
      build.onLoad({ filter: /.*/, namespace: "stub" }, () => ({ contents: stub, loader: "js" }));
      build.onLoad({ filter: /public\.ts$/ }, (args) => {
        if (path.resolve(args.path) !== path.resolve(PUBLIC_TS)) return null;
        const real = fs.readFileSync(PUBLIC_TS, "utf8");
        return { contents: real + "\n;export { toPublicExtracted };\n", loader: "ts" };
      });
    },
  }],
});
const code = result.outputFiles[0].text;
fs.writeFileSync(OUT, code);
console.log(JSON.stringify({ out: OUT, bytes: Buffer.byteLength(code), sourcePath: PUBLIC_TS, sourceSha256: srcSha, bundleSha256: createHash("sha256").update(code).digest("hex"), exportedBindings: [...names].length }));
