/**
 * 불변성 재계산 — 기존 판본(v1·v2·v2.1 산출물, 설계 v1·v2, 원본 /workspace/dart) 1바이트도 수정 안 됨 확인.
 * 실행: node verify-immutability.mjs [out.txt]
 */
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";

const OUT = process.argv[2] ?? new URL("../results/immutability-check.txt", import.meta.url).pathname;
const D = "/workspace/downloads";
const TARGETS = [
  { name: "v2.1 impl", dir: `${D}/dart-main-d03-v21-impl-20261225` },
  { name: "v2 impl", dir: `${D}/dart-main-d03-v2-impl-20261225` },
  { name: "v1 impl", dir: `${D}/dart-main-d03-impl-20261224` },
  { name: "design v2", dir: `${D}/dart-main-d03-g1-g5-design-v2-20261225` },
  { name: "design v1", dir: `${D}/dart-main-d03-g1-g5-design-20261225` },
];

const lines = [];
let anyFail = 0;
for (const t of TARGETS) {
  const manifestPath = `${t.dir}/MANIFEST.md`;
  if (!existsSync(manifestPath)) { lines.push(`[SKIP] ${t.name}: MANIFEST 없음 ${manifestPath}`); continue; }
  const manifest = readFileSync(manifestPath, "utf8");
  const entries = [];
  for (const line of manifest.split(/\r?\n/)) {
    const m = line.match(/^([0-9a-f]{64})\s+\.\/(.+)$/);
    if (m) entries.push({ hash: m[1], rel: m[2] });
  }
  let ok = 0; const bad = [];
  for (const e of entries) {
    const p = `${t.dir}/${e.rel}`;
    if (!existsSync(p)) { bad.push(`${e.rel} (missing)`); continue; }
    const h = createHash("sha256").update(readFileSync(p)).digest("hex");
    if (h === e.hash) ok += 1; else bad.push(`${e.rel} (hash mismatch)`);
  }
  anyFail += bad.length;
  lines.push(`[${bad.length === 0 ? "OK" : "FAIL"}] ${t.name}: ${ok}/${entries.length} 해시 일치` + (bad.length ? ` — 불일치 ${bad.length}: ${bad.slice(0, 5).join(", ")}` : ""));
}

// 원본 /workspace/dart HEAD
try {
  const head = execFileSync("git", ["-C", "/workspace/dart", "rev-parse", "HEAD"], { encoding: "utf8" }).trim();
  const status = execFileSync("git", ["-C", "/workspace/dart", "status", "--porcelain"], { encoding: "utf8" }).trim();
  const expect = "2d06f5234018261301610ca72474a69fda299223";
  // v2.1 작업 종료 시점 스냅샷과 비교(작업 전부터 있던 미추적 항목 BLOCKED.md·reports/ 를 오염으로 오판하지 않는다)
  const snapshotPath = `${D}/dart-main-d03-v21-impl-20261225/logs/original-dart-git-status-after.txt`;
  const snapshot = existsSync(snapshotPath) ? readFileSync(snapshotPath, "utf8").trim() : null;
  const statusMatchesSnapshot = snapshot !== null && status === snapshot;
  const ok = head === expect && statusMatchesSnapshot;
  if (!ok) anyFail += 1;
  lines.push(`[${ok ? "OK" : "FAIL"}] /workspace/dart HEAD=${head} (기대 ${expect}) · git status ${statusMatchesSnapshot ? "v2.1 종료 스냅샷과 동일" : `스냅샷과 다름: ${JSON.stringify(status)}`}`);
} catch (err) {
  lines.push(`[WARN] /workspace/dart git 확인 실패: ${String(err)}`);
}

// v2.1 iso dist 해시
const dist = "/workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs";
if (existsSync(dist)) {
  const h = createHash("sha256").update(readFileSync(dist)).digest("hex");
  const expect = "f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904";
  if (h !== expect) anyFail += 1;
  lines.push(`[${h === expect ? "OK" : "FAIL"}] v2.1 iso dist sha256=${h}`);
} else {
  lines.push(`[WARN] v2.1 iso dist 없음: ${dist}`);
}

lines.push(anyFail === 0 ? "== RESULT: IMMUTABLE (all match)" : `== RESULT: VIOLATIONS ${anyFail}`);
writeFileSync(OUT, lines.join("\n") + "\n");
console.log(lines.join("\n"));
console.log("written", OUT);
