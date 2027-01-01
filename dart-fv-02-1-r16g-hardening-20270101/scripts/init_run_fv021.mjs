/**
 * DART-FV-02.1 — 단일 실행 신원(runRecord) 발급 (EXT-FV02-04)
 *  · runId · 후보 tree · 실제 소스/번들 SHA · 검증기 판본 · 계약 SHA · 입력 코퍼스 SHA · 시작 시각 · 시작 시 여유 디스크
 *  · 모든 결과 파일은 이 runRecord 에서 파생한 runIdentity 를 싣는다.
 * 사용: node init_run_fv021.mjs [--out results/run_identity.json] [--run-id FV021-...]
 */
import { writeFileSync, existsSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { ensureRunRecord, PKG_DIR, contractSha256, contract, RUN_IDENTITY_REL } from "./lib_fv021_contract.mjs";

let outPath = resolve(PKG_DIR, RUN_IDENTITY_REL);
let runId;
for (let i = 2; i < process.argv.length; i += 1) {
  if (process.argv[i] === "--out") outPath = resolve(process.argv[++i]);
  else if (process.argv[i] === "--run-id") runId = process.argv[++i];
}
if (existsSync(outPath) && outPath !== resolve(PKG_DIR, RUN_IDENTITY_REL)) {
  // 사용자 지정 경로에 이미 있으면 그대로 사용(재실행 시 새 신원 발급 방지)
  console.log(readFileSync(outPath, "utf8"));
  process.exit(0);
}
const record = ensureRunRecord({ runId });
if (record.contractSha256 !== contractSha256) {
  console.error("CONTRACT_SHA_MISMATCH: run_identity.json 계약 지문이 현재 계약 파일과 다르다");
  process.exit(3);
}
if (outPath !== resolve(PKG_DIR, RUN_IDENTITY_REL)) writeFileSync(outPath, JSON.stringify(record, null, 1));
console.log(JSON.stringify({ runId: record.runId, startedAt: record.startedAt, contractSha256: record.contractSha256, inputCorpusSha256: record.inputCorpusSha256, z3CasesSha256: record.z3CasesSha256, candidateTree: record.candidateTree, bundleSha256: record.bundleSha256, contractVersion: contract.contractVersion }, null, 1));
