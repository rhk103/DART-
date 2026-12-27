#!/usr/bin/env node
/**
 * D-03 v2.2.8-RC1 골든 비교기 결속판 (EXT-V228-09 · v8.23 §13 · §20 [8]).
 *
 * v228 비교기(`d03-v228-impl-20261227/tests/golden-diff-v228.mjs`)에서 교정한 것
 *  1) `.progress.jsonl` 첫 줄에 결속 메타(binding)를 기록한다:
 *       기준선 dist(before) · 후보 dist(after) · fixture manifest · fixture 문서 지문 ·
 *       관측 검수기 키트 지문 · 접수번호 집합 지문.
 *  2) 재개(--resume 상당, 진행파일 존재) 시 binding 이 현재 입력과 하나라도 다르면 재사용을 거부한다(exit 2,
 *     진행파일·결과 무수정). binding 이 없는 legacy 진행파일(v228 형식)도 재사용 거부한다(`--reset` 로만 새로 시작,
 *     기존 파일은 `.bak-<timestamp>` 로 보존).
 *  3) 진행파일의 접수번호 집합을 manifest 접수번호 집합과 대조한다:
 *       진행파일 내 미등록 접수번호 → 즉시 거부(exit 2) · 중복 충돌 항목 → 거부 · 동일 중복 → 1회로 계산.
 *       종료 시 누락/추가(manifest 밖) 접수번호 0 이어야 `receiptSetMatch: true` · `complete: true`.
 *  4) 접수번호 집합 완전 일치(manifest 집합 == 관측 집합)가 아니면 exit 3 (불완전).
 *
 * 사용: node golden-diff-v228rc1.mjs <dist-before> <dist-after> <out.json>
 *        [--fixtures <dir>]   (기본 /workspace/dart/tests/fixtures/parse)
 *        [--reset]            기존 진행파일을 .bak-<ts> 로 보존하고 새로 시작
 *        [--max-ms=<n>]       한 실행의 시간 분할 상한(기본 230000). 초과 시 중단 후 incomplete(exit 3) — 재개 가능
 * 종료 코드: 0 완전(접수번호 집합 일치) · 2 거부/오류 · 3 불완전(시간 분할 중단·누락)
 */
import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL, fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const COMPARATOR_PATH = fileURLToPath(import.meta.url);
const KIT_DIR = "/workspace/downloads/d03-v226-t3-kit-20261227/observation";
const KIT_FILES = ["full-snapshot.mjs", "diff-snapshot.mjs", "snapshot.mjs"];
const DEFAULT_FIXTURE_DIR = "/workspace/dart/tests/fixtures/parse";
export const PROGRESS_SCHEMA = "d03-golden-diff-progress-v2";
const ALLOWED_KINDS = new Set(["added", "removed", "modified"]);

const sha = (buf) => createHash("sha256").update(buf).digest("hex");
const shaFileOrNull = (p) => { try { return sha(fs.readFileSync(p)); } catch { return null; } };
const stable = (value) => {
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(stable).join(",")}]`;
  return `{${Object.keys(value).sort().map((k) => `${JSON.stringify(k)}:${stable(value[k])}`).join(",")}}`;
};

/* ─────────────────────────── 결속 지문 ─────────────────────────── */
export function computeBinding({ distBefore, distAfter, fixtureDir = DEFAULT_FIXTURE_DIR, kitDir = KIT_DIR, comparatorPath = COMPARATOR_PATH }) {
  const manifestPath = path.join(fixtureDir, "manifest.json");
  const manifestBytes = fs.readFileSync(manifestPath);
  const manifest = JSON.parse(manifestBytes.toString("utf8"));
  const receipts = manifest.map((item) => item.receipt_no);
  const sortedReceipts = [...receipts].sort();
  const docDigests = sortedReceipts.map((receipt) => {
    const zipPath = path.join(fixtureDir, "docs", `${receipt}.zip`);
    return `${receipt}:${shaFileOrNull(zipPath) ?? "MISSING"}`;
  });
  const kitParts = KIT_FILES.map((name) => `${name}\0${shaFileOrNull(path.join(kitDir, name)) ?? "MISSING"}`);
  return {
    schema: PROGRESS_SCHEMA,
    distBefore: path.resolve(distBefore),
    distAfter: path.resolve(distAfter),
    distBeforeSha256: shaFileOrNull(distBefore),
    distAfterSha256: shaFileOrNull(distAfter),
    fixtureDir: path.resolve(fixtureDir),
    fixtureManifestSha256: sha(manifestBytes),
    fixtureManifestBytes: manifestBytes.length,
    fixtureManifestCount: manifest.length,
    fixtureReceiptSetSha256: sha(Buffer.from(JSON.stringify(sortedReceipts), "utf8")),
    fixtureDocsDigest: sha(Buffer.from(`${sortedReceipts.length}\0${docDigests.join("\n")}`, "utf8")),
    fixtureDocsCount: docDigests.length,
    verifierFingerprint: sha(Buffer.from([...kitParts, `comparator\0${shaFileOrNull(comparatorPath) ?? "MISSING"}`].join("\n"), "utf8")),
    verifierKitFiles: KIT_FILES,
  };
}

export const BINDING_FIELDS = [
  "schema", "distBeforeSha256", "distAfterSha256", "fixtureManifestSha256",
  "fixtureReceiptSetSha256", "fixtureDocsDigest", "verifierFingerprint",
];

export function compareBindings(previous, current) {
  const mismatches = [];
  for (const field of BINDING_FIELDS) {
    if (stable(previous?.[field] ?? null) !== stable(current?.[field] ?? null)) {
      mismatches.push({ field, previous: previous?.[field] ?? null, current: current?.[field] ?? null });
    }
  }
  return { match: mismatches.length === 0, mismatches, fieldsCompared: BINDING_FIELDS };
}

/* ─────────────────────────── 진행파일 해석 ─────────────────────────── */
/**
 * @returns {{ok: boolean, reason?: string, meta?: object, entries?: Map<string, object>, duplicatesIgnored?: number, rawLineCount?: number}}
 */
export function parseProgressText(text) {
  const lines = String(text ?? "").split("\n").filter((l) => l.trim().length > 0);
  if (lines.length === 0) return { ok: true, meta: null, entries: new Map(), duplicatesIgnored: 0, rawLineCount: 0, empty: true };
  let first;
  try { first = JSON.parse(lines[0]); } catch { return { ok: false, reason: "first-line-unparseable" }; }
  if (!first || first.__meta__ !== true) return { ok: false, reason: "unbound-legacy-progress", detail: "첫 줄에 __meta__ 결속 메타 없음(v228 형식 진행파일)" };
  if (first.schema !== PROGRESS_SCHEMA) return { ok: false, reason: "progress-schema-mismatch", detail: `found ${first.schema}` };
  if (!first.binding || typeof first.binding !== "object") return { ok: false, reason: "progress-meta-binding-missing" };
  const entries = new Map();
  let duplicatesIgnored = 0;
  for (let i = 1; i < lines.length; i++) {
    let entry;
    try { entry = JSON.parse(lines[i]); } catch { return { ok: false, reason: `entry-unparseable-line-${i + 1}` }; }
    if (!entry || typeof entry.receipt !== "string" || !Array.isArray(entry.changes)) return { ok: false, reason: `entry-invalid-line-${i + 1}` };
    if (entries.has(entry.receipt)) {
      if (stable(entries.get(entry.receipt)) !== stable(entry)) return { ok: false, reason: "duplicate-conflicting-progress-entry", receipt: entry.receipt };
      duplicatesIgnored += 1;
      continue;
    }
    entries.set(entry.receipt, entry);
  }
  return { ok: true, meta: first, entries, duplicatesIgnored, rawLineCount: lines.length };
}

/** 진행파일 접수번호 집합을 manifest 와 대조한다. */
export function validateProgressAgainstManifest(entryReceipts, manifestReceipts) {
  const manifestSet = new Set(manifestReceipts);
  const observed = [...entryReceipts];
  const unexpected = observed.filter((r) => !manifestSet.has(r));
  const observedSet = new Set(observed);
  const missing = manifestReceipts.filter((r) => !observedSet.has(r));
  return {
    manifestCount: manifestReceipts.length,
    observedCount: observed.length,
    unexpectedCount: unexpected.length,
    missingCount: missing.length,
    unexpectedReceipts: unexpected.slice(0, 20),
    missingReceipts: missing.slice(0, 20),
    receiptSetMatch: unexpected.length === 0 && missing.length === 0 && observed.length === manifestReceipts.length,
    noUnexpected: unexpected.length === 0,
  };
}

export function serializeChange(c) {
  if (!Array.isArray(c.path)) throw new Error("INVALID_CHANGE_PATH");
  if (!ALLOWED_KINDS.has(c.changeKind)) throw new Error(`INVALID_CHANGE_KIND:${c.changeKind}`);
  if (!Object.hasOwn(c, "before") || !Object.hasOwn(c, "after")) throw new Error("INCOMPLETE_CHANGE_EVIDENCE");
  return { path: c.path, pathKey: JSON.stringify(c.path), kind: c.changeKind, before: c.before, after: c.after };
}

/* ─────────────────────────── CLI 본체 ─────────────────────────── */
export async function runGoldenDiff(argv = process.argv.slice(2)) {
  const flags = argv.filter((a) => a.startsWith("--"));
  const positional = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      if (a === "--fixtures" && argv[i + 1] && !argv[i + 1].startsWith("--")) i += 1;
      continue;
    }
    positional.push(a);
  }
  const flagValue = (name) => {
    const eq = flags.find((f) => f.startsWith(`--${name}=`));
    if (eq) return eq.slice(eq.indexOf("=") + 1);
    const i = argv.indexOf(`--${name}`);
    if (i < 0) return undefined;
    const next = argv[i + 1];
    if (next && !next.startsWith("--")) return next;
    return true;
  };
  const [distBefore, distAfter, outPath] = positional;
  if (!distBefore || !distAfter || !outPath) {
    console.error("usage: node golden-diff-v228rc1.mjs <dist-before> <dist-after> <out.json> [--fixtures <dir>] [--reset] [--max-ms=<n>]");
    return { exitCode: 2, error: "usage" };
  }
  const fixtureDir = String(flagValue("fixtures") ?? DEFAULT_FIXTURE_DIR);
  const maxMs = Number(flagValue("max-ms") ?? 230_000);
  const reset = flagValue("reset") === true;

  const binding = computeBinding({ distBefore, distAfter, fixtureDir });
  const manifest = JSON.parse(fs.readFileSync(path.join(fixtureDir, "manifest.json"), "utf8"));
  const manifestReceipts = manifest.map((item) => item.receipt_no);
  const progressPath = `${outPath}.progress.jsonl`;

  let resumeUsed = false;
  let resetBackup = null;
  let progressMetaPresent = false;
  let done = new Map();
  let duplicatesIgnored = 0;
  let reusedEntries = 0;

  if (fs.existsSync(progressPath)) {
    if (reset) {
      resetBackup = `${progressPath}.bak-${Date.now()}`;
      fs.renameSync(progressPath, resetBackup);
    } else {
      const text = fs.readFileSync(progressPath, "utf8");
      const parsed = parseProgressText(text);
      if (!parsed.ok) {
        return { exitCode: 2, refused: { reason: parsed.reason, detail: parsed.detail ?? null, receipt: parsed.receipt ?? null, progressPath, currentBinding: binding } };
      }
      if (parsed.meta) {
        progressMetaPresent = true;
        const cmp = compareBindings(parsed.meta.binding, binding);
        if (!cmp.match) {
          return { exitCode: 2, refused: { reason: "binding-mismatch", mismatches: cmp.mismatches, progressPath, currentBinding: binding } };
        }
        const check = validateProgressAgainstManifest([...parsed.entries.keys()], manifestReceipts);
        if (!check.noUnexpected) {
          return { exitCode: 2, refused: { reason: "unexpected-receipt-in-progress", unexpectedReceipts: check.unexpectedReceipts, progressPath } };
        }
        done = parsed.entries;
        duplicatesIgnored = parsed.duplicatesIgnored;
        reusedEntries = done.size;
        resumeUsed = true;
      } else {
        // 빈 파일 — 새로 시작
        resumeUsed = false;
      }
    }
  }

  const kit = KIT_DIR;
  const { captureFullSnapshot } = await import(pathToFileURL(path.join(kit, "full-snapshot.mjs")).href);
  const { diffSnapshots } = await import(pathToFileURL(path.join(kit, "diff-snapshot.mjs")).href);
  const { snapshotPublicFields } = await import(pathToFileURL(path.join(kit, "snapshot.mjs")).href);
  const libBefore = await import(pathToFileURL(path.resolve(distBefore)).href);
  const libAfter = await import(pathToFileURL(path.resolve(distAfter)).href);

  const fd = fs.openSync(progressPath, "a");
  if (!progressMetaPresent && resumeUsed === false) {
    const metaLine = { __meta__: true, schema: PROGRESS_SCHEMA, binding, createdAt: new Date().toISOString() };
    // 새 파일(또는 빈 파일)의 첫 줄 — 기존에 meta 없는 비어있지 않은 파일은 위에서 거부됐다.
    fs.writeSync(fd, `${JSON.stringify(metaLine)}\n`);
  }
  const started = Date.now();
  let newEntries = 0;
  let timeChunkStop = false;
  for (const item of manifest) {
    if (done.has(item.receipt_no)) continue;
    if (Date.now() - started > maxMs) { timeChunkStop = true; break; }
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
      docSha256: sha(zip),
      keyOrderSame: JSON.stringify(keysBefore) === JSON.stringify(keysAfter),
      keyCount: keysAfter.length,
      changes,
    };
    fs.writeSync(fd, `${JSON.stringify(entry)}\n`);
    done.set(item.receipt_no, entry);
    newEntries += 1;
  }
  fs.closeSync(fd);

  const entries = [...done.values()];
  const coverage = validateProgressAgainstManifest([...done.keys()], manifestReceipts);
  const complete = coverage.receiptSetMatch && !timeChunkStop;
  const changed = entries.filter((entry) => entry.changes.length > 0);
  const out = {
    schema: "d03-golden-diff-v228rc1-v1",
    generatedAt: new Date().toISOString(),
    binding,
    progress: {
      path: progressPath,
      bindingVerified: true,
      resumeUsed,
      reusedEntries,
      newEntries,
      duplicatesIgnored,
      resetBackup,
      metaLinePresent: progressMetaPresent || !resumeUsed,
    },
    coverage,
    docsTotal: manifest.length,
    docsObserved: entries.length,
    complete,
    timeChunkStop,
    keyOrderSame: entries.every((entry) => entry.keyOrderSame),
    keyCounts: [...new Set(entries.map((entry) => entry.keyCount))],
    changedDocs: changed.map((entry) => ({
      receipt: entry.receipt,
      corp: entry.corp,
      changeCount: entry.changes.length,
      changes: entry.changes,
    })),
  };
  fs.writeFileSync(outPath, JSON.stringify(out, null, 1) + "\n");
  console.log(JSON.stringify({ docsTotal: out.docsTotal, docsObserved: out.docsObserved, complete, receiptSetMatch: coverage.receiptSetMatch, resumeUsed, reusedEntries, newEntries, changedDocs: out.changedDocs.length }));
  return { exitCode: complete ? 0 : 3, out };
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  runGoldenDiff().then((res) => {
    if (res.exitCode === 2) console.log(`GOLDEN_PROGRESS_REFUSED ${JSON.stringify(res.refused ?? { reason: res.error ?? "unknown" })}`);
    process.exit(res.exitCode);
  }).catch((error) => {
    console.error("GOLDEN_DIFF_ERROR:", error?.stack ?? error);
    process.exit(2);
  });
}
