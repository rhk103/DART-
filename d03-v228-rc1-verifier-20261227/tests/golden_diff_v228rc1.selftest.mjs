#!/usr/bin/env node
/**
 * golden-diff-v228rc1.mjs (EXT-V228-09) 자체 시험 — 실제 소형 fixture 부분집합(3문서) E2E.
 *
 *  - 신규 실행: binding 메타 기록 · 접수번호 집합 완전 일치 · 하이퍼코퍼레이션 76변경 관측
 *  - 재개: binding 일치 시 기존 항목 재사용 + 부족분만 관측
 *  - 거부(exit 2, 진행파일·결과 무수정): 기준선/후보 dist 지문 · fixture manifest · 검수기 지문 불일치,
 *    binding 없는 legacy 진행파일, 진행파일 내 미등록 접수번호, 충돌 중복 항목
 *  - 중복(동일) 항목은 1회로 계산
 *  - 시간 분할 중단(--max-ms=0) → exit 3 incomplete → 재개로 완료
 *  - --reset: 기존 진행파일 .bak 보존 후 새 시작
 *
 * 사용: node tests/golden_diff_v228rc1.selftest.mjs [out.json]
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "..");
const COMPARATOR = path.join(ROOT, "golden-diff-v228rc1.mjs");
const outArg = process.argv[2] ?? path.join(ROOT, "evidence/golden_diff_v228rc1_selftest.json");
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "d03-v228rc1-golden-selftest-"));
const shaFile = (p) => createHash("sha256").update(fs.readFileSync(p)).digest("hex");

const REAL_FIXTURES = "/workspace/dart/tests/fixtures/parse";
const DIST_V227 = "/workspace/downloads/d03-v227-impl-20261227/dist-v227.mjs";
const DIST_V228 = "/workspace/downloads/d03-v228-impl-20261227/dist-v228.mjs";

const g = await import(pathToFileURL(COMPARATOR).href);
const fullManifest = JSON.parse(fs.readFileSync(path.join(REAL_FIXTURES, "manifest.json"), "utf8"));
// 3문서 부분집합: 하이퍼코퍼레이션(76변경) + 무변경 2건
const chosenReceipts = ["20260513000874", fullManifest.find((x) => x.receipt_no !== "20260513000874").receipt_no];
const chosen2 = fullManifest.filter((x) => !chosenReceipts.includes(x.receipt_no)).slice(0, 1).map((x) => x.receipt_no);
const subsetReceipts = [...chosenReceipts, ...chosen2];
const fixtureDir = path.join(tmp, "fixtures");
fs.mkdirSync(path.join(fixtureDir, "docs"), { recursive: true });
const subsetManifest = fullManifest.filter((x) => subsetReceipts.includes(x.receipt_no));
fs.writeFileSync(path.join(fixtureDir, "manifest.json"), JSON.stringify(subsetManifest, null, 1));
for (const r of subsetReceipts) fs.copyFileSync(path.join(REAL_FIXTURES, "docs", `${r}.zip`), path.join(fixtureDir, "docs", `${r}.zip`));

const cases = [];
function check(id, desc, actual, expected) {
  const pass = JSON.stringify(actual) === JSON.stringify(expected);
  cases.push({ id, desc, pass, actual, expected: pass ? undefined : expected });
}

function run(args) {
  const res = spawnSync(process.execPath, [COMPARATOR, ...args], { encoding: "utf8", timeout: 120000 });
  return { status: res.status, stdout: res.stdout.trim(), stderr: res.stderr.trim().slice(0, 300) };
}
const baseArgs = (outPath) => [DIST_V227, DIST_V228, outPath, "--fixtures", fixtureDir];

// ── 1. 신규 실행 ──────────────────────────────────────────────────────────
const out1 = path.join(tmp, "run1.json");
const prog1 = `${out1}.progress.jsonl`;
const r1 = run(baseArgs(out1));
const o1 = JSON.parse(fs.readFileSync(out1, "utf8"));
const meta1 = JSON.parse(fs.readFileSync(prog1, "utf8").split("\n")[0]);
check("GD-01", "신규 실행 — exit 0 · complete true · receiptSetMatch true · 3/3 관측", [r1.status, o1.complete, o1.coverage.receiptSetMatch, o1.docsObserved, o1.docsTotal], [0, true, true, 3, 3]);
check("GD-02", "진행파일 첫 줄에 결속 메타(__meta__) — schema·before/after dist·fixture·검수기 지문", [meta1.__meta__, meta1.schema, meta1.binding.distBeforeSha256 === shaFile(DIST_V227), meta1.binding.distAfterSha256 === shaFile(DIST_V228), Boolean(meta1.binding.fixtureManifestSha256), Boolean(meta1.binding.fixtureDocsDigest), Boolean(meta1.binding.verifierFingerprint), meta1.binding.fixtureManifestCount],
  [true, g.PROGRESS_SCHEMA, true, true, true, true, true, 3]);
check("GD-03", "관측 결과 — 하이퍼코퍼레이션 76변경 · 변경 문서 1건 · keyOrderSame", [o1.changedDocs.length, o1.changedDocs[0]?.receipt, o1.changedDocs[0]?.changeCount, o1.keyOrderSame], [1, "20260513000874", 76, true]);

// ── 2. 유효 재개(부분 진행 후 이어달리기) ─────────────────────────────────
const lines1 = fs.readFileSync(prog1, "utf8").split("\n").filter(Boolean);
const progPartial = lines1.slice(0, -1).join("\n") + "\n"; // 마지막 entry 1개 제거
const out2 = path.join(tmp, "run2.json");
fs.writeFileSync(`${out2}.progress.jsonl`, progPartial.replace(meta1.createdAt, meta1.createdAt));
// 진행파일의 binding 은 경로와 무관하게 동일(경로는 binding 비교 필드 아님) — 그대로 재사용된다.
const r2 = run(baseArgs(out2));
const o2 = JSON.parse(fs.readFileSync(out2, "utf8"));
check("GD-04", "유효 부분 진행파일 재개 — exit 0 · resumeUsed true · 기존 2건 재사용 + 1건 신규 관측", [r2.status, o2.progress.resumeUsed, o2.progress.reusedEntries, o2.progress.newEntries, o2.docsObserved, o2.complete], [0, true, 2, 1, 3, true]);

// ── 3. 거부: binding 불일치 3종 ───────────────────────────────────────────
function tamperedProgress(outName, mutateMeta) {
  const outPath = path.join(tmp, `${outName}.json`);
  const p = `${outPath}.progress.jsonl`;
  const lines = fs.readFileSync(prog1, "utf8").split("\n").filter(Boolean);
  const meta = JSON.parse(lines[0]);
  mutateMeta(meta.binding);
  fs.writeFileSync(p, [JSON.stringify(meta), ...lines.slice(1)].join("\n") + "\n");
  return p;
}
{
  const o = path.join(tmp, "t-dist.json");
  const p = tamperedProgress("t-dist", (b) => { b.distAfterSha256 = "0".repeat(64); });
  const before = shaFile(p);
  const r = run(baseArgs(o));
  check("GD-05", "후보 dist 지문 불일치 → exit 2 거부(binding-mismatch, distAfterSha256) · 진행파일 무수정",
    [r.status, r.stdout.includes("GOLDEN_PROGRESS_REFUSED"), r.stdout.includes("binding-mismatch"), r.stdout.includes("distAfterSha256"), shaFile(p) === before, fs.existsSync(o)],
    [2, true, true, true, true, false]);
}
{
  const o = path.join(tmp, "t-fix.json");
  const p = tamperedProgress("t-fix", (b) => { b.fixtureManifestSha256 = "0".repeat(64); });
  const r = run(baseArgs(o));
  check("GD-06", "fixture manifest 지문 불일치 → exit 2 binding-mismatch(fixtureManifestSha256)", [r.status, r.stdout.includes("fixtureManifestSha256"), r.stdout.includes("binding-mismatch")], [2, true, true]);
}
{
  const o = path.join(tmp, "t-ver.json");
  const p = tamperedProgress("t-ver", (b) => { b.verifierFingerprint = "0".repeat(64); });
  const r = run(baseArgs(o));
  check("GD-07", "검수기(관측 키트+비교기) 지문 불일치 → exit 2 binding-mismatch(verifierFingerprint)", [r.status, r.stdout.includes("verifierFingerprint"), r.stdout.includes("binding-mismatch")], [2, true, true]);
}
{
  // fixture 문서 자체 변경(같은 manifest, zip 내용 변조) → fixtureDocsDigest 불일치
  const fx2 = path.join(tmp, "fixtures-tampered-doc");
  fs.mkdirSync(path.join(fx2, "docs"), { recursive: true });
  fs.writeFileSync(path.join(fx2, "manifest.json"), fs.readFileSync(path.join(fixtureDir, "manifest.json")));
  for (const r of subsetReceipts) fs.copyFileSync(path.join(fixtureDir, "docs", `${r}.zip`), path.join(fx2, "docs", `${r}.zip`));
  const aZip = path.join(fx2, "docs", `${subsetReceipts[1]}.zip`);
  fs.appendFileSync(aZip, Buffer.from("tamper"));
  const o = path.join(tmp, "t-doc.json");
  fs.copyFileSync(prog1, `${o}.progress.jsonl`);
  const r = run([DIST_V227, DIST_V228, o, "--fixtures", fx2]);
  check("GD-08", "fixture 문서(zip) 내용 변조 → exit 2 binding-mismatch(fixtureDocsDigest)", [r.status, r.stdout.includes("fixtureDocsDigest"), r.stdout.includes("binding-mismatch")], [2, true, true]);
}

// ── 4. 거부: legacy 진행파일 · 미등록 접수번호 · 충돌 중복 ──────────────────
{
  const o = path.join(tmp, "t-legacy.json");
  const p = `${o}.progress.jsonl`;
  const lines = fs.readFileSync(prog1, "utf8").split("\n").filter(Boolean);
  fs.writeFileSync(p, lines.slice(1).join("\n") + "\n"); // meta 없는 v228 형식
  const r = run(baseArgs(o));
  check("GD-09", "binding 없는 legacy 진행파일 → exit 2 unbound-legacy-progress (재사용 거부)", [r.status, r.stdout.includes("unbound-legacy-progress"), fs.existsSync(o)], [2, true, false]);
}
{
  const o = path.join(tmp, "t-unexpected.json");
  const p = `${o}.progress.jsonl`;
  const lines = fs.readFileSync(prog1, "utf8").split("\n").filter(Boolean);
  const fakeEntry = { receipt: "99999999999999", corp: "가상", title: "가상", keyOrderSame: true, keyCount: 1, changes: [] };
  fs.writeFileSync(p, [lines[0], JSON.stringify(fakeEntry)].join("\n") + "\n");
  const r = run(baseArgs(o));
  check("GD-10", "진행파일 내 manifest 밖 접수번호 → exit 2 unexpected-receipt-in-progress", [r.status, r.stdout.includes("unexpected-receipt-in-progress"), r.stdout.includes("99999999999999")], [2, true, true]);
}
{
  const o = path.join(tmp, "t-conflict-dup.json");
  const p = `${o}.progress.jsonl`;
  const lines = fs.readFileSync(prog1, "utf8").split("\n").filter(Boolean);
  const firstEntry = JSON.parse(lines[1]);
  const conflicting = { ...firstEntry, changes: [...firstEntry.changes, { path: ["x"], pathKey: "[\"x\"]", kind: "added", before: { kind: "missing" }, after: { kind: "null" } }] };
  fs.writeFileSync(p, [lines[0], lines[1], JSON.stringify(conflicting)].join("\n") + "\n");
  const r = run(baseArgs(o));
  check("GD-11", "같은 접수번호의 충돌 중복 항목 → exit 2 duplicate-conflicting-progress-entry", [r.status, r.stdout.includes("duplicate-conflicting-progress-entry")], [2, true]);
}
{
  const o = path.join(tmp, "t-identical-dup.json");
  const p = `${o}.progress.jsonl`;
  const lines = fs.readFileSync(prog1, "utf8").split("\n").filter(Boolean);
  fs.writeFileSync(p, [...lines, lines[1]].join("\n") + "\n"); // 동일 항목 중복 1회
  const r = run(baseArgs(o));
  const oo = JSON.parse(fs.readFileSync(o, "utf8"));
  check("GD-12", "동일 중복 항목은 1회로 계산(duplicatesIgnored 1) · exit 0 완료", [r.status, oo.progress.duplicatesIgnored, oo.docsObserved, oo.complete], [0, 1, 3, true]);
}

// ── 5. 시간 분할 중단 → incomplete(exit 3) → 재개 완료 ────────────────────
{
  const o = path.join(tmp, "t-chunk.json");
  const r = run([DIST_V227, DIST_V228, o, "--fixtures", fixtureDir, "--max-ms=0"]);
  const oo = JSON.parse(fs.readFileSync(o, "utf8"));
  check("GD-13", "시간 분할 중단(--max-ms=0) — exit 3 · timeChunkStop true · complete false · 누락 2건(첫 1건만 관측) · meta 는 기록",
    [r.status, oo.timeChunkStop, oo.complete, oo.docsObserved, oo.coverage.missingCount, fs.readFileSync(`${o}.progress.jsonl`, "utf8").startsWith("{\"__meta__\":true")], [3, true, false, 1, 2, true]);
  const r2b = run([DIST_V227, DIST_V228, o, "--fixtures", fixtureDir]);
  const oo2 = JSON.parse(fs.readFileSync(o, "utf8"));
  check("GD-14", "중단 후 재개 — exit 0 · 재사용 1 · 신규 2 · complete true · receiptSetMatch true",
    [r2b.status, oo2.progress.resumeUsed, oo2.progress.reusedEntries, oo2.progress.newEntries, oo2.complete, oo2.coverage.receiptSetMatch], [0, true, 1, 2, true, true]);
}

// ── 6. --reset: 기존 진행파일 보존 후 새 시작 ─────────────────────────────
{
  const o = path.join(tmp, "t-reset.json");
  const p = `${o}.progress.jsonl`;
  const lines = fs.readFileSync(prog1, "utf8").split("\n").filter(Boolean);
  const meta = JSON.parse(lines[0]); meta.binding.distAfterSha256 = "0".repeat(64);
  fs.writeFileSync(p, [JSON.stringify(meta), ...lines.slice(1)].join("\n") + "\n");
  const tamperedSha = shaFile(p);
  const r = run([...baseArgs(o), "--reset"]);
  const oo = JSON.parse(fs.readFileSync(o, "utf8"));
  const backupExists = oo.progress.resetBackup && fs.existsSync(oo.progress.resetBackup) && shaFile(oo.progress.resetBackup) === tamperedSha;
  check("GD-15", "--reset — 기존 진행파일 .bak 보존(내용 동일) 후 새 binding 으로 완료(exit 0, resumeUsed false)",
    [r.status, oo.progress.resumeUsed, Boolean(backupExists), oo.complete, JSON.parse(fs.readFileSync(p, "utf8").split("\n")[0]).binding.distAfterSha256 === shaFile(DIST_V228)],
    [0, false, true, true, true]);
}

// ── 7. 접수번호 집합 대조 함수 ─────────────────────────────────────────────
{
  const v = g.validateProgressAgainstManifest(["a", "b"], ["a", "b", "c"]);
  check("GD-16", "접수번호 집합 대조 — 누락 발견(receiptSetMatch false, missing=['c'])", [v.receiptSetMatch, v.missingReceipts, v.unexpectedReceipts], [false, ["c"], []]);
  const v2 = g.validateProgressAgainstManifest(["a", "b", "c"], ["a", "b"]);
  check("GD-17", "접수번호 집합 대조 — manifest 밖 접수번호 발견(noUnexpected false)", [v2.receiptSetMatch, v2.noUnexpected, v2.unexpectedReceipts], [false, false, ["c"]]);
  const v3 = g.validateProgressAgainstManifest(["a", "b", "c"], ["a", "b", "c"]);
  check("GD-18", "접수번호 집합 완전 일치 → receiptSetMatch true", [v3.receiptSetMatch, v3.missingCount, v3.unexpectedCount], [true, 0, 0]);
}

fs.rmSync(tmp, { recursive: true, force: true });

const pass = cases.filter((c) => c.pass).length;
const fail = cases.length - pass;
const summary = {
  schema: "d03-v228rc1-golden-diff-selftest-v1",
  ranAt: new Date().toISOString(),
  comparator: { path: COMPARATOR, sha256: shaFile(COMPARATOR) },
  fixtureSubset: subsetReceipts,
  total: cases.length, pass, fail,
  cases,
};
fs.mkdirSync(path.dirname(outArg), { recursive: true });
fs.writeFileSync(outArg, JSON.stringify(summary, null, 1) + "\n");
console.log(JSON.stringify({ out: outArg, total: summary.total, pass, fail, failed: cases.filter((c) => !c.pass).map((c) => c.id) }));
if (fail > 0) process.exit(1);
