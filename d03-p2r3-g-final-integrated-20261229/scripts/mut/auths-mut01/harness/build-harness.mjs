#!/usr/bin/env node
/**
 * D-03 RC2 FINAL-A/B 격리 하네스 빌더.
 *  · RC2 재구성 트리(../tree)의 실제 service.ts 를 esbuild 로 번들하되,
 *    `@workspace/db` → harness/mock-db.ts, service.ts 의 `./dart-client` → harness/mock-dart-client.ts 로만 치환.
 *  · 소스 파일은 수정하지 않는다(치환은 번들 단계 한정).
 * 사용: node build-harness.mjs <outfile> [treeDir]
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const TREE = process.argv[3] ? path.resolve(process.argv[3]) : path.resolve(HERE, "../tree");
const API = path.join(TREE, "artifacts/api-server");
const OUT = process.argv[2] ?? path.join(HERE, "dist/harness-rc2-mock.mjs");
const require = createRequire(path.join(API, "package.json"));
const esbuild = require("esbuild");
const sha = (b) => createHash("sha256").update(b).digest("hex");

fs.mkdirSync(path.dirname(OUT), { recursive: true });
await esbuild.build({
  entryPoints: [path.join(HERE, "entry.ts")],
  bundle: true,
  format: "esm",
  platform: "node",
  target: "node22",
  outfile: OUT,
  logLevel: "warning",
  banner: {
    js: `import { createRequire as __bannerCrReq } from 'node:module';
import __bannerPath from 'node:path';
import __bannerUrl from 'node:url';
globalThis.require = __bannerCrReq(import.meta.url);
globalThis.__filename = __bannerUrl.fileURLToPath(import.meta.url);
globalThis.__dirname = __bannerPath.dirname(globalThis.__filename);
`,
  },
  plugins: [{
    name: "d03-isolate-mocks",
    setup(build) {
      build.onResolve({ filter: /^\.\.\/tree\// }, (args) => {
        const base = path.join(TREE, args.path.slice("../tree/".length));
        const withExt = [base, `${base}.ts`, `${base}.tsx`, path.join(base, "index.ts")].find((candidate) => fs.existsSync(candidate));
        return { path: withExt ?? base };
      });
      build.onResolve({ filter: /^@workspace\/db$/ }, () => ({ path: path.join(HERE, "mock-db.ts") }));
      build.onResolve({ filter: /^\.\/dart-client$/ }, (args) => {
        if (args.importer.replace(/\\/g, "/").endsWith("/dart-bot/service.ts")) {
          return { path: path.join(HERE, "mock-dart-client.ts") };
        }
        return undefined;
      });
    },
  }],
});
const buf = fs.readFileSync(OUT);
console.log(JSON.stringify({ out: OUT, bytes: buf.length, sha256: sha(buf) }));
