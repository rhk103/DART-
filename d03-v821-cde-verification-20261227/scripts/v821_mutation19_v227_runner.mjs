#!/usr/bin/env node
/**
 * D-03 v8.21 §17 트랙 D — 기존 v2.2.5 변이 19개 v2.2.7(v227) 호환성 매핑 및 격리 재실행 실행기.
 *
 * - 원본(v225 변이 정의·픽스처, 동결 v227 산출물, `/workspace/dart`)은 읽기 전용.
 * - 변이는 인자로 받은 **별도 임시 복사본**(api-server 트리)에서만 적용하고 try/finally 로 원복한다.
 * - 각 변이: 원문 find 일치 수(정확히 1회) → 적용 → `node ./build.mjs` → 변이 dist 로드 →
 *   해당 v225 픽스처의 기존 단언(assert) 평가 → 원복·원문 해시 확인.
 * - M15 는 v2.2.7 에서 호출 시그니처가 바뀌어(priceScope 도입) 원문 문자열이 없다 —
 *   같은 목표 결함을 v2.2.7 의 `coverUnitSupported` 반환식에 이식한 **재배치(relocated)** 변이로 따로 정의한다.
 * - 끝에 원복 후 재빌드하여 지문이 동결 dist-v227 SHA256·바이트와 같은지 확인한다.
 *
 * 사용: node v821_mutation19_v227_runner.mjs <api-server-tree> <frozen-dist-v227.mjs> <out.json>
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";

import { MUTATIONS } from "/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/mutations-v225.mjs";
import { FIXTURES } from "/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs";

const V227_DIST_SHA256 = "aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608";
const V227_DIST_BYTES = 735201;

const [treeArg, baseDistArg, outArg] = process.argv.slice(2);
if (!treeArg || !baseDistArg || !outArg) {
  console.error("usage: node v821_mutation19_v227_runner.mjs <api-server-tree> <frozen-dist-v227.mjs> <out.json>");
  process.exit(2);
}
const tree = path.resolve(treeArg);
const sha = (buf) => createHash("sha256").update(buf).digest("hex");

/** v2.2.7 재배치 변이 정의 (v225 원문 find 가 부재하는 항목만) */
const RELOCATED = {
  M15: {
    file: "src/dart-bot/parse/structured-align.ts",
    find: "  const coverUnitSupported = (unit: number): boolean =>\n    supportsCoverUnitPrice(unit, priceScope, priceEvidence, documentText);",
    replace:
      "  const coverUnitSupported = (unit: number): boolean =>\n" +
      "    supportsCoverUnitPrice(unit, priceScope, priceEvidence, documentText) || documentText.replace(/[^0-9]/g, \"\").includes(String(unit)); // MUTATION M15(relocated v8.21): 부분 문자열 숫자 일치로 표지 단가 채택",
    basis:
      "v2.2.6 U-R1d priceScope 도입으로 supportsCoverUnitPrice 호출 시그니처가 바뀌어(v225 원문 find 부재) v2.2.6에서 coverUnitSupported 반환식에 이식한 relocated 변이가 v2.2.7에서도 같은 식으로 1회 일치한다. 같은 목표 결함(문서 부분 문자열 숫자 일치를 표지 단가 근거로 채택)을 v227 coverUnitSupported 반환식에 유지.",
  },
  M11: {
    file: "src/dart-bot/parse/structured-readers.ts",
    find: "      const stripped = raw.replace(/\\(\\s*[^)]*[가-힣%][^)]*\\)|\\(\\s*\\d+\\s*\\)|주\\s*\\d+\\s*\\)|\\[\\s*주\\s*\\d+\\s*\\]/g, \" \");",
    replace:
      "      const stripped = raw; // MUTATION M11(relocated v8.21): 숫자 괄호 각주(1) 제거 생략 — v227 V227-B 분리된 주식수 리더(numericCellValueForShares)에 동일 이식",
    basis:
      "v2.2.7(V227-B)에서 대상자 금액 칸 판독이 parseAmountCell 로 분리되고 주식수 칸 판독이 numericCellValueForShares 로 분리되면서, v2.2.5 원문 find 의 정규식(마지막 한글 괄호 그룹 내부 \\s* 유무)이 1글자 달라져 그대로는 0회 일치한다. 같은 목표 결함(숫자만 있는 괄호 각주 `(1)` 미제거로 숫자 토큰 2개 → 값 유실)이 살아 있는 같은 역할의 코드 줄 numericCellValueForShares 에 동일하게 이식했다(의미·입력 동일, 위치만 v227 구조에 재배치).",
  },
};

const baselineSha = sha(fs.readFileSync(baseDistArg));
const baselineBytes = fs.statSync(baseDistArg).size;

// 0) 기준 지문 확인(동결 v227 dist 와 대조)
if (baselineSha !== V227_DIST_SHA256 || baselineBytes !== V227_DIST_BYTES) {
  console.log(JSON.stringify({ error: "FROZEN_V227_FINGERPRINT_MISMATCH", baselineSha, baselineBytes }));
  process.exit(3);
}

// 1) 정적 매핑: 각 변이의 find 일치 횟수 / 재배치 여부
const mapping = [];
for (const m of MUTATIONS) {
  const origPath = path.join(tree, m.file);
  let origText = "";
  let origReadable = true;
  try { origText = fs.readFileSync(origPath, "utf8"); } catch { origReadable = false; }
  const origCount = origReadable ? origText.split(m.find).length - 1 : -1;

  let status;
  let def = null;
  let basis;
  if (origCount === 1) {
    status = "applicable";
    def = { file: m.file, find: m.find, replace: m.replace, relocated: false };
    basis = "v225 find 문자열이 v2.2.7 소스에 정확히 1회 존재(원문 그대로 적용).";
  } else if (RELOCATED[m.id]) {
    const r = RELOCATED[m.id];
    const rText = fs.readFileSync(path.join(tree, r.file), "utf8");
    const rCount = rText.split(r.find).length - 1;
    if (rCount === 1) {
      status = "relocated";
      def = { file: r.file, find: r.find, replace: r.replace, relocated: true };
      basis = `${r.basis} (재배치 find 일치 1회)`;
    } else {
      status = "unmapped";
      basis = `원문 find 일치 ${origCount}회, 재배치 find 일치 ${rCount}회 — 적용 불가`;
    }
  } else {
    status = "unmapped";
    basis = origReadable
      ? `v225 find 문자열이 v2.2.7 소스에 ${origCount}회 존재 — 적용 불가`
      : `대상 파일 없음(${m.file})`;
  }
  let findLine = null;
  if (def) {
    const text = fs.readFileSync(path.join(tree, def.file), "utf8");
    const idx = text.indexOf(def.find);
    findLine = text.slice(0, idx).split("\n").length;
  }
  mapping.push({
    id: m.id,
    file: m.file,
    fixture: m.fixture,
    note: m.note,
    v225Find: m.find,
    v225Replace: m.replace,
    v227FindCount: origCount,
    mappingStatus: status,
    appliedFile: def ? def.file : null,
    appliedFind: def ? def.find : null,
    appliedReplace: def ? def.replace : null,
    relocated: Boolean(def && def.relocated),
    findLine,
    basis,
  });
}

// 2) 무변이 기준선: 복사본 빌드 지문 = 동결 v227 지문, 19개 픽스처 기존 단언 전부 PASS
const distPath = path.join(tree, "dist/dart-bot/dart-client.mjs");
const build = () => execFileSync(process.execPath, ["./build.mjs"], { cwd: tree, stdio: "pipe", timeout: 180000 });

const summarize = (s) => ({
  fundingAmount: s.fundingAmount ?? null,
  currency: s.currency ?? null,
  exchangeRate: s.exchangeRate ?? null,
  conversionPrice: s.conversionPrice ?? null,
  newShares: s.newShares ?? null,
  issuePrice: s.issuePrice ?? null,
  issueRound: s.issueRound ?? null,
  exactIssuanceName: s.exactIssuanceName ?? null,
  recipientDetails: (s.recipientDetails ?? []).map((r) => ({
    name: r?.name ?? null,
    shares: r?.shares ?? null,
    investmentAmount: r?.investmentAmount ?? null,
    investmentRatio: r?.investmentRatio ?? null,
  })),
  subscribers: Array.isArray(s.subscribers) ? s.subscribers : null,
});

let baselineImportCounter = 0;
const observe = async (doc, tag) => {
  const lib = await import(pathToFileURL(distPath).href + `?tag=${tag}_${Date.now()}_${baselineImportCounter++}`);
  return lib.parseReportDocumentHtml(doc, null)?.structured ?? {};
};

const out = {
  runner: "v821_mutation19_v227_runner.mjs",
  startedAt: new Date().toISOString(),
  frozenV227: { sha256: V227_DIST_SHA256, bytes: V227_DIST_BYTES, shaMatchesFrozen: baselineSha === V227_DIST_SHA256, bytesMatchFrozen: baselineBytes === V227_DIST_BYTES },
  baseline: { distSha256: null, distBytes: null, matchesFrozen: false, fixtures: {} },
  mapping,
  mutations: [],
};

build();
const baseBuiltSha = sha(fs.readFileSync(distPath));
const baseBuiltBytes = fs.statSync(distPath).size;
out.baseline.distSha256 = baseBuiltSha;
out.baseline.distBytes = baseBuiltBytes;
out.baseline.matchesFrozen = baseBuiltSha === V227_DIST_SHA256 && baseBuiltBytes === V227_DIST_BYTES;
if (!out.baseline.matchesFrozen) {
  fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
  console.log(JSON.stringify({ error: "BASELINE_REBUILD_MISMATCH", baseBuiltSha, baseBuiltBytes }));
  process.exit(4);
}
for (const [id, f] of Object.entries(FIXTURES)) {
  const s = await observe(f.doc, "base_" + id);
  let pass;
  try { pass = f.assert(s) === true; } catch (e) { pass = `error:${e}`; }
  out.baseline.fixtures[id] = { pass, observed: summarize(s) };
}
const baselineFailures = Object.entries(out.baseline.fixtures).filter(([, v]) => v.pass !== true).map(([k]) => k);
out.baseline.allFixturesPass = baselineFailures.length === 0;
out.baseline.failedFixtures = baselineFailures;
if (baselineFailures.length > 0) {
  fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
  console.log(JSON.stringify({ error: "BASELINE_FIXTURE_FAIL", baselineFailures }));
  process.exit(5);
}

// 3) 변이별 적용 → 빌드 → 단언 → 원복
for (const map of mapping) {
  const m = MUTATIONS.find((x) => x.id === map.id);
  const fixture = FIXTURES[m.fixture];
  const record = {
    id: m.id,
    fixture: m.fixture,
    note: m.note,
    mappingStatus: map.mappingStatus,
    relocated: map.relocated,
    appliedFile: map.appliedFile,
    findLine: map.findLine,
  };
  if (!map.appliedFile) {
    record.outcome = "unmapped";
    record.detected = false;
    record.detail = map.basis;
    out.mutations.push(record);
    console.log(`UNMAPPED ${m.id}`);
    continue;
  }
  const filePath = path.join(tree, map.appliedFile);
  const original = fs.readFileSync(filePath, "utf8");
  record.originalFileSha256 = sha(original);
  try {
    const start = original.indexOf(map.appliedFind);
    record.findOccurrences = original.split(map.appliedFind).length - 1;
    if (record.findOccurrences !== 1 || start < 0) throw new Error(`FIND_COUNT=${record.findOccurrences}`);
    const mutated = original.slice(0, start) + map.appliedReplace + original.slice(start + map.appliedFind.length);
    record.mutationPointSha256 = sha(Buffer.from(mutated.slice(Math.max(0, start - 80), start + map.appliedReplace.length + 80)));
    fs.writeFileSync(filePath, mutated);
    const buildStart = Date.now();
    try {
      build();
    } catch (e) {
      record.outcome = "build_failed";
      record.detected = false;
      record.detail = `BUILD_FAILED: ${String(e.stderr ?? e.message).slice(0, 400)}`;
      continue;
    }
    record.buildMs = Date.now() - buildStart;
    record.mutatedDistSha256 = sha(fs.readFileSync(distPath));
    record.mutatedDistBytes = fs.statSync(distPath).size;
    const s = await observe(fixture.doc, "mut_" + m.id);
    let mutatedPass;
    try { mutatedPass = fixture.assert(s) === true; } catch (e) { mutatedPass = `error:${e}`; }
    record.baselineAssertPass = out.baseline.fixtures[m.fixture].pass;
    record.mutatedAssertPass = mutatedPass;
    record.detected = mutatedPass === false; // baseline PASS → 변이 FAIL 이면 검출(kill)
    record.outcome = record.detected ? "killed" : "survived";
    record.mutatedObserved = summarize(s);
    record.baselineObserved = out.baseline.fixtures[m.fixture].observed;
  } catch (e) {
    record.outcome = "error";
    record.detected = false;
    record.detail = String(e.message ?? e).slice(0, 400);
  } finally {
    fs.writeFileSync(filePath, original);
    record.restoredFileSha256 = sha(fs.readFileSync(filePath));
    record.restoreOk = record.restoredFileSha256 === record.originalFileSha256;
  }
  out.mutations.push(record);
  console.log(`${record.outcome.toUpperCase()} ${m.id} fixture=${m.fixture} relocated=${record.relocated} restore=${record.restoreOk}`);
}

// 4) 복구 지문: 원복 후 재빌드 → 동결 v227 지문과 일치 확인
build();
const restoredSha = sha(fs.readFileSync(distPath));
const restoredBytes = fs.statSync(distPath).size;
out.restored = {
  distSha256: restoredSha,
  distBytes: restoredBytes,
  matchesFrozen: restoredSha === V227_DIST_SHA256 && restoredBytes === V227_DIST_BYTES,
  allRestoreOk: out.mutations.every((r) => r.restoreOk === true),
};
out.summary = {
  total: MUTATIONS.length,
  applicable: mapping.filter((x) => x.mappingStatus === "applicable").length,
  relocated: mapping.filter((x) => x.mappingStatus === "relocated").length,
  unmapped: mapping.filter((x) => x.mappingStatus === "unmapped").length,
  obsolete: 0,
  unexecuted: out.mutations.filter((r) => r.outcome === "unmapped").length,
  killed: out.mutations.filter((r) => r.outcome === "killed").length,
  survived: out.mutations.filter((r) => r.outcome === "survived").length,
  buildFailed: out.mutations.filter((r) => r.outcome === "build_failed").length,
  error: out.mutations.filter((r) => r.outcome === "error").length,
  baselineAllFixturesPass: out.baseline.allFixturesPass,
  restoredFingerprintMatch: out.restored.matchesFrozen,
  allRestoreOk: out.restored.allRestoreOk,
};
out.finishedAt = new Date().toISOString();
fs.writeFileSync(outArg, JSON.stringify(out, null, 1));
console.log("SUMMARY " + JSON.stringify(out.summary));
const ok = out.summary.killed + out.summary.survived === out.summary.total - out.summary.unmapped - out.summary.buildFailed - out.summary.error
  && out.restored.matchesFrozen && out.restored.allRestoreOk;
process.exit(ok ? 0 : 1);
