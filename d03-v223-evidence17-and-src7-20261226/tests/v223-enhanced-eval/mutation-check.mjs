#!/usr/bin/env node
/**
 * EXT-V222-17 — 목표 분기 **변이 시험**(검출력 입증).
 *
 * v2.2.3 구조 교정 지점 하나씩을 소스에서 무력화해 다시 빌드하고, v2.2.3 시험(V223)이
 * 그 결함을 실제로 FAIL 로 잡는지 확인한다. 모두 잡으면 "이 시험이 그 분기를 실제로 검증한다"는
 * 증거가 된다(시험 입력만 바꾸고 통과한 것이 아니다).
 *
 * 사용: node mutation-check.mjs <workDir(/workspace/.tmp/d03_v223_impl)> <out.json>
 *   · workDir 에 build.sh(patched → api-server src 복사·빌드 → dist-v223.mjs)가 있어야 한다.
 *   · 각 변이 후 원본 소스를 되돌리고, 마지막에 정상 빌드로 복구한다(복구 dist sha 기록).
 */
import { readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const runner = join(here, "run-v223.mjs");
const workDir = process.argv[2];
const outPath = process.argv[3];
const V = "/workspace/downloads/dart-main-d03-v223-impl-20261226/patched/src/dart-bot";
const dist = join(workDir, "dist-v223.mjs");

const MUTATIONS = [
  {
    name: "M1_columnar_round_eligibility",
    file: `${V}/parse/structured-fields/conversion.ts`,
    find: "if (columnarPrices.length === 1) candidates.push(columnarPrices[0]!);",
    replace: "if (columnarPrices.length > 0) candidates.push(columnarPrices[0]!); // MUTATION: 첫 값 자동 확정",
    file2: `${V}/parse/structured-readers.ts`,
    find2: "  if (candidate.summary !== doc.summary) return false;",
    replace2: "  if (candidate.summary !== doc.summary) return true; // MUTATION1: 회차 불일치도 적격",
    expectFail: ["V223-19", "V223-20"],
  },
  {
    name: "M2_merge_shift_inferred_from_cell_count",
    file: `${V}/parse/structured-readers.ts`,
    find: "const shiftedByMerge = hasMergedCellAttr;",
    replace: "const shiftedByMerge = hasMergedCellAttr || compact.length < 4; // MUTATION: 칸 수 부족만으로 병합 추정",
    expectFail: ["V223-31"],
  },
  {
    name: "M3_withdrawal_own_title_event_type",
    file: `${V}/parse/document-attribution.ts`,
    find: 'const ownTitle = findOwnTitle(lines, withdrawalForm ? "mixed" : debtFormDeclared ? "bond" : "share");',
    replace: "const ownTitle = findOwnTitle(lines); // MUTATION: 호스트 사건 유형 없이 ownTitle 탐색",
    expectFail: ["V223-35", "V223-36"],
  },
  {
    name: "M4_section_boundary_numbered_table_row",
    file: `${V}/parse/structured-fields/funding.ts`,
    find: "  const cells = t.split(\"|\").map((cell) => cell.trim()).filter((cell) => cell.length > 0);\n  if (cells.length > 1) return false;",
    replace: "  const cells = [t]; // MUTATION: 표 데이터 행 구분 제거\n  if (cells.length > 1) return false;",
    expectFail: ["V223-03"],
  },
  {
    name: "M5_bond_role_section_attribution",
    file: `${V}/parse/structured-fields/funding.ts`,
    find: "        const roleHead = /^\\s*(?:\\d+(?:-\\d+)?\\.|[①-⑳]|\\(\\d+\\)|[-·•])?\\s*$/.test(cellPrefix);\n        const section = currencySectionAt(documentText, index);",
    replace: "        const roleHead = Boolean(cellPrefix) || true; // MUTATION: 역할 라벨 머리 판정 제거\n        const section = currencySectionAt(documentText, index);",
    find2: "          foreignEvent: section.foreignEvent,",
    replace2: "          foreignEvent: Boolean(section) && false, // MUTATION: 타 사건 절 귀속 제거",
    expectFail: ["V223-02"],
  },
  {
    name: "M6_correction_fx_rebinding",
    file: `${V}/parse/structured-fields/funding.ts`,
    find: "      const rebinding = bindFundingCurrency(correctedOriginIndex, correctedIssueAmount);",
    replace: "      const rebinding = { currency: attributedCurrency, exchangeRate: attributedExchangeRate, conflict: currencyConflict, note: attributionNote, foreignAmount: resolvedForeignAmount, fundingValue: correctedIssueAmount }; // MUTATION: 정정 후 FX 재검증 생략",
    expectFail: ["V223-08"],
  },
];

const build = () => spawnSync("sh", [join(workDir, "build.sh")], { cwd: workDir, encoding: "utf8" });
const sha = (path) => spawnSync("sha256sum", [path], { encoding: "utf8" }).stdout.trim().split(/\s+/)[0];

const baselineBuild = build();
const baselineSha = sha(dist);
const baselineRun = spawnSync(process.execPath, [runner, dist, join(workDir, "results", "mutation-baseline.json"), "baseline", "--suite=v223"], { encoding: "utf8" });
const results = [];
let allDetected = baselineRun.status === 0;

for (const m of MUTATIONS) {
  const original = readFileSync(m.file, "utf8");
  const file2 = m.file2 ?? m.file;
  const original2 = file2 === m.file ? original : readFileSync(file2, "utf8");
  if (!original.includes(m.find) || (m.find2 && !original2.includes(m.find2))) {
    results.push({ name: m.name, applied: false, error: "patch anchor not found" });
    allDetected = false;
    continue;
  }
  let mutated = original.replace(m.find, m.replace);
  if (m.find2 && file2 === m.file) mutated = mutated.replace(m.find2, m.replace2);
  writeFileSync(m.file, mutated);
  if (file2 !== m.file && m.find2) writeFileSync(file2, original2.replace(m.find2, m.replace2));
  let b;
  let run;
  let outJson = null;
  try {
    b = build();
    const outFile = join(workDir, "results", `mutation-${m.name}.json`);
    run = spawnSync(process.execPath, [runner, dist, outFile, m.name, "--suite=v223"], { encoding: "utf8" });
    try { outJson = JSON.parse(readFileSync(outFile, "utf8")); } catch { outJson = null; }
    const failedIds = new Set();
    for (const s of Object.values(outJson?.suites ?? {})) for (const f of s.fails ?? []) failedIds.add(f.id);
    const detected = m.expectFail.every((id) => failedIds.has(id));
    if (!detected) allDetected = false;
    results.push({
      name: m.name, applied: true, buildExit: b.status, distSha256: sha(dist), runnerExit: run.status,
      mutatedDistVerdict: outJson?.verdict ?? null, mutatedFailCount: outJson?.fail ?? null,
      expectedFailIds: m.expectFail, detectedIds: [...failedIds].filter((id) => m.expectFail.includes(id)),
      detected, failedSample: [...failedIds].slice(0, 12),
    });
    console.log(`${detected ? "DETECTED" : "MISSED  "} ${m.name} mutatedFail=${outJson?.fail} detected=${[...failedIds].filter((id) => m.expectFail.includes(id)).join(",")}`);
  } finally {
    writeFileSync(m.file, original); // 원본 복구
    if (file2 !== m.file) writeFileSync(file2, original2);
  }
}

// 정상 빌드로 복구하고 sha 재확인
const restore = build();
const restoredSha = sha(dist);
const shaRestored = restoredSha === baselineSha;
if (!shaRestored) allDetected = false;
const cleanupRun = spawnSync(process.execPath, [runner, dist, join(workDir, "results", "mutation-restored-check.json"), "restored", "--suite=v223"], { encoding: "utf8" });

writeFileSync(outPath, `${JSON.stringify({
  baseline: { buildExit: baselineBuild.status, distSha256: baselineSha, runnerExit: baselineRun.status },
  mutations: results, restored: { buildExit: restore.status, distSha256: restoredSha, shaRestored, runnerExit: cleanupRun.status },
  allDetected,
}, null, 1)}\n`);
console.log(`mutation-check ${allDetected ? "ALL DETECTED" : "INCOMPLETE"} restoredSha=${restoredSha}`);
process.exit(allDetected ? 0 : 1);
