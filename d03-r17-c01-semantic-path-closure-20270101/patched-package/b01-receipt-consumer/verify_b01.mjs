#!/usr/bin/env node
/**
 * EXT-R17-B01 반례 검증 하네스.
 *
 * - v1(원본): R17-B 패키지의 r17b_receipt_consumer.mjs (fixtures/r17b_receipt_consumer_v1.mjs)
 * - v2(보완): 이 패키지의 r17b_receipt_consumer.mjs
 *
 * 입력: R17-G 게시 RB-189·RB-178·RB-183·RB-185 스냅샷·receipt(읽기 전용 복사본, fixtures/).
 * RB-189 게시 receipt 파일은 R17-B 하네스 RB-189 (b) 위조 단계 뒤 원복되지 않은 파일(observedSha256=000…)이다.
 * 정상 대조 입력은 같은 receipt 에서 observedSha256 을 intended.sha256 = 실제 파일 SHA(04671fa7…)로 둔
 * 원래 정상 관측값으로 재구성한다(실제 파일 SHA == intended.sha256 == finalize.postReplaceSha256 확인).
 */
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { copyFileSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { acquireIsolation, IsolationAbort } from "../harness-isolation/isolation_guard.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const FIX = join(HERE, "fixtures");
// EXT-TF-02: 스크래치 경로 격리 — 새 실행별 작업 공간 필수 · 고정 경로 사전 존재 시 중단 · 이 실행이 만든 것만 정리.
const ISOLATED_ROOT = process.env.D03_ISOLATED_RUN_ROOT;
if (!ISOLATED_ROOT) {
  console.error("ISOLATION_REQUIRED: set D03_ISOLATED_RUN_ROOT to a fresh per-run directory (EXT-TF-02)");
  process.exit(64);
}
const ORIG_RB_DIR = process.env.D03_B01_FIXED_RECEIPT_DIR || "/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp"; // 게시 스냅샷이 참조하는 원래 receipt 경로(폐기 가능 격리 실행에서만 생성)
let iso;
try {
  iso = acquireIsolation({ harness: "verify_b01.mjs", runRoot: ISOLATED_ROOT, fixedPaths: [ORIG_RB_DIR] });
} catch (e) {
  if (e instanceof IsolationAbort) { console.error(String(e.message)); process.exit(65); }
  throw e;
}
const RES = join(iso.runRoot, "results");
const TMP = join(iso.runRoot, "tmp");
const NEW_CONSUMER = join(HERE, "r17b_receipt_consumer.mjs");
const OLD_CONSUMER = join(FIX, "r17b_receipt_consumer_v1.mjs");
const NODE = process.execPath;

mkdirSync(TMP, { recursive: true });
mkdirSync(RES, { recursive: true });
iso.claimFixedDir(ORIG_RB_DIR);
process.on("exit", () => { try { iso.release(); } catch { /* never touch pre-existing evidence */ } });

const sha256 = (buf) => createHash("sha256").update(buf).digest("hex");
const clone = (o) => JSON.parse(JSON.stringify(o));
const readJson = (p) => JSON.parse(readFileSync(p, "utf8"));

const baselines = {
  rb189Snapshot: join(FIX, "rb-189.fallback.json"),
  rb189PublishedReceipt: join(FIX, "rb-189.published-forged.receipt.json"),
  rb178Snapshot: join(FIX, "rb-178.fallback.json"),
  rb178Receipt: join(FIX, "rb-178.receipt.json"),
  rb183Snapshot: join(FIX, "rb-183.fallback.json"),
  rb183Receipt: join(FIX, "rb-183.receipt.json"),
  rb185Snapshot: join(FIX, "rb-185.fallback.json"),
  rb185Receipt: join(FIX, "rb-185.receipt.json"),
};
const rb189Buf = readFileSync(baselines.rb189Snapshot);
const rb189Sha = sha256(rb189Buf);
const published189 = readJson(baselines.rb189PublishedReceipt);
const baseline189 = clone(published189);
baseline189.snapshotObservation.disk.observedSha256 = rb189Sha; // 정상 대조 시 관측값 = intended.sha256 = 실제 파일 SHA
const rb189SnapshotJson = JSON.parse(rb189Buf.toString("utf8"));
const baseline189Path = rb189SnapshotJson.resultDelivery.finalizationReceiptPath; // 게시 스냅샷이 참조하는 경로에 materialize
if (!baseline189Path || !baseline189Path.startsWith(ORIG_RB_DIR + "/")) throw new Error(`unexpected receipt path ${baseline189Path}`);
// 다른 실제 스냅샷(receipt path 참조)도 원래 경로에 materialize
for (const [snapKey, receiptKey] of [["rb178Snapshot", "rb178Receipt"], ["rb183Snapshot", "rb183Receipt"], ["rb185Snapshot", "rb185Receipt"]]) {
  const sjson = readJson(baselines[snapKey]);
  const p = sjson.resultDelivery.finalizationReceiptPath;
  if (!p || !p.startsWith(ORIG_RB_DIR + "/")) throw new Error(`unexpected receipt path ${p}`);
  copyFileSync(baselines[receiptKey], p);
}
const mirroredPaths = {
  rb178: readJson(baselines.rb178Snapshot).resultDelivery.finalizationReceiptPath,
  rb183: readJson(baselines.rb183Snapshot).resultDelivery.finalizationReceiptPath,
  rb185: readJson(baselines.rb185Snapshot).resultDelivery.finalizationReceiptPath,
};
function materializeReceipt(mutate) {
  const r = clone(baseline189);
  if (mutate) mutate(r);
  writeFileSync(baseline189Path, JSON.stringify(r, null, 2) + "\n");
  return baseline189Path;
}
const fixtureFacts = {
  rb189SnapshotSha256: rb189Sha,
  rb189SnapshotBytes: rb189Buf.length,
  rb189PublishedReceiptObservedSha256: published189.snapshotObservation?.disk?.observedSha256 ?? null,
  rb189BaselineReceiptReconstructedFrom: "published receipt, observedSha256 restored to intended.sha256 (= actual file sha)",
  rb189BaselineObservedEqualsIntended: rb189Sha === baseline189.snapshotObservation.intended.sha256,
  rb189BaselineObservedEqualsPostReplaceSha: rb189Sha === baseline189.finalize.postReplaceSha256,
  rb189BaselineIntendedBytesEqualActual: baseline189.snapshotObservation.intended.bytes === rb189Buf.length,
  rb189BaselineGuardExitCode: readJson(baselines.rb189Snapshot).exitCode ?? null,
  rb189BaselineMode: readJson(baselines.rb189Snapshot).mode ?? null,
  rb189BaselineRollbackAllowed: readJson(baselines.rb189Snapshot).rollbackAllowed ?? null,
  rb189BaselineDatabaseOperationSucceeded: readJson(baselines.rb189Snapshot).databaseOperationSucceeded ?? null,
  rb189BaselineCommitOutcome: readJson(baselines.rb189Snapshot).commitOutcome ?? null,
};

function runConsumer(impl, receiptPath, snapshotPath, { expectRunId = null, requireExternalRunId = false } = {}) {
  const args = [impl, "--receipt", receiptPath, "--snapshot", snapshotPath];
  if (expectRunId !== null) args.push("--expect-run-id", expectRunId);
  if (requireExternalRunId) args.push("--require-external-run-id");
  const r = spawnSync(NODE, args, { encoding: "utf8", timeout: 20000 });
  let json = null;
  try { json = JSON.parse((r.stdout || "").trim().split("\n").filter(Boolean).pop() || "null"); } catch { /* keep null */ }
  return { exitCode: r.status, signal: r.signal ?? null, json, stderr: (r.stderr || "").slice(0, 300) };
}

let seq = 0;
function writeSnapshotVariant(label, mutateText) {
  const p = join(TMP, `case-${String(++seq).padStart(2, "0")}-${label}.fallback.json`);
  writeFileSync(p, mutateText(rb189Buf.toString("utf8")));
  return p;
}

const RUN_ID_189 = published189.runId;
const OTHER_RUN_ID = "11111111-2222-4333-8444-555555555555";
const cases = [];
function addCase(id, title, spec) {
  cases.push({ id, title, defect: false, ...spec });
}

/* ── 정상 대조(RB-189 스냅샷) ───────────────────────────────────────────── */
addCase("B01-01", "RB-189 정상 대조 스냅샷 + 외부 실행 ID 일치 — 스냅샷 최종화 확인과 DB 복구 의미 분리",
  { snapshotPath: baselines.rb189Snapshot, expectRunId: RUN_ID_189,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true && r.json?.verdict === "CONFIRMED_FINAL_SNAPSHOT" && r.json?.normalRecovery === true,
    newCheck: (r) => r.exitCode === 0 && r.json?.accepted === true && r.json?.verdict === "CONFIRMED_FINAL_SNAPSHOT"
      && r.json?.snapshotFinalizationVerified === true && r.json?.databaseRecoveryStatus === "NOT_ASSESSED_BY_RECEIPT_CONSUMER"
      && r.json?.operationalCutoverReady === false && r.json?.externalRunIdBinding === "MATCHED"
      && !Object.prototype.hasOwnProperty.call(r.json ?? {}, "normalRecovery")
      && r.json?.evidence?.snapshotGuardExitCode === 2 && r.json?.evidence?.actualSnapshotSha256 === rb189Sha
      && r.json?.evidence?.snapshotMode === "check" && r.json?.evidence?.snapshotRollbackAllowed === false
      && r.json?.evidence?.snapshotDatabaseOperationSucceeded === null && r.json?.evidence?.snapshotCommitOutcome === "NOT_STARTED",
    oldNote: "v1 은 normalRecovery=true — 스냅샷 확인 성공을 DB 정상 복구로 혼동",
    newNote: "v2 는 snapshotFinalizationVerified=true·databaseRecoveryStatus=NOT_ASSESSED_BY_RECEIPT_CONSUMER·operationalCutoverReady=false·normalRecovery 키 없음, 스냅샷 가드 exitCode=2 유지" });

addCase("B01-02", "운영 모드(--require-external-run-id) + 일치 실행 ID — 정상 수용",
  { snapshotPath: baselines.rb189Snapshot, expectRunId: RUN_ID_189, requireExternalRunId: true,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true,
    newCheck: (r) => r.exitCode === 0 && r.json?.accepted === true && r.json?.externalRunIdBinding === "MATCHED"
      && r.json?.databaseRecoveryStatus === "NOT_ASSESSED_BY_RECEIPT_CONSUMER" && r.json?.operationalCutoverReady === false,
    oldNote: "v1 은 플래그를 인식하지 않음", newNote: "v2 운영 모드에서도 일치 시 최종화 확인 accepted" });

addCase("B01-03", "운영 모드(--require-external-run-id)인데 외부 실행 ID 미지정 — 거부해야 함",
  { defect: true, snapshotPath: baselines.rb189Snapshot, expectRunId: null, requireExternalRunId: true,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true && r.json?.normalRecovery === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && r.json?.snapshotFinalizationVerified === false
      && r.json?.verdict === "REJECTED" && (r.json?.reasons ?? []).includes("EXTERNAL_RUN_ID_REQUIRED")
      && r.json?.databaseRecoveryStatus === "NOT_ASSESSED_BY_RECEIPT_CONSUMER" && r.json?.operationalCutoverReady === false
      && r.json?.externalRunIdBinding === "NOT_PROVIDED",
    oldNote: "v1 은 --require-external-run-id 를 무시하고 accepted=true", newNote: "v2 는 EXTERNAL_RUN_ID_REQUIRED 로 거부(exit 3)" });

addCase("B01-04", "플래그 없는 일반 확인 + 외부 실행 ID 없음 — 최종화만 확인하고 결박 상태를 명시",
  { snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true,
    newCheck: (r) => r.exitCode === 0 && r.json?.accepted === true && r.json?.externalRunIdBinding === "NOT_PROVIDED"
      && r.json?.databaseRecoveryStatus === "NOT_ASSESSED_BY_RECEIPT_CONSUMER" && r.json?.operationalCutoverReady === false
      && r.json?.externalRunIdRequiredForOperationalUse === true && !Object.prototype.hasOwnProperty.call(r.json ?? {}, "normalRecovery"),
    oldNote: "v1 accepted=true(normalRecovery=true)", newNote: "v2 externalRunIdBinding=NOT_PROVIDED, 운영 사용은 --require-external-run-id 강제" });

/* ── 필수 지문 형상(빈 값·거짓값) ──────────────────────────────────────── */
addCase("B01-05", "disk.observedSha256 = 빈 문자열 — 필수 지문 비교 생략 취약점",
  { defect: true, receiptMutate: (r) => { r.snapshotObservation.disk.observedSha256 = ""; }, receiptLabel: "observed-sha-empty",
    snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true && r.json?.normalRecovery === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("RECEIPT_OBSERVED_SHA_INVALID")
      && (r.json?.reasons ?? []).includes("SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION"),
    oldNote: "v1: 빈 문자열은 null 도 아니고 truthy 도 아니라 null 검사·비교 모두 통과 → accepted=true",
    newNote: "v2: 형식 검증에서 RECEIPT_OBSERVED_SHA_INVALID + 실제값 불일치로 거부" });

addCase("B01-06", "intended.sha256 = 빈 문자열 — 예상 지문 비교 생략 취약점",
  { defect: true, receiptMutate: (r) => { r.snapshotObservation.intended.sha256 = ""; }, receiptLabel: "intended-sha-empty",
    snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("RECEIPT_INTENDED_SHA_INVALID")
      && (r.json?.reasons ?? []).includes("SNAPSHOT_CONTENT_NOT_INTENDED"),
    oldNote: "v1 accepted=true", newNote: "v2 RECEIPT_INTENDED_SHA_INVALID + SNAPSHOT_CONTENT_NOT_INTENDED 로 거부" });

addCase("B01-07", "예상·관측 지문 모두 빈 문자열 — 두 비교가 모두 생략되는 최악 경로",
  { defect: true, receiptMutate: (r) => { r.snapshotObservation.intended.sha256 = ""; r.snapshotObservation.disk.observedSha256 = ""; }, receiptLabel: "both-sha-empty",
    snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true && r.json?.normalRecovery === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("RECEIPT_OBSERVED_SHA_INVALID")
      && (r.json?.reasons ?? []).includes("RECEIPT_INTENDED_SHA_INVALID"),
    oldNote: "v1 accepted=true", newNote: "v2 두 지문 모두 형식 거부" });

addCase("B01-08", "disk.observedSha256 = 숫자 0 (falsy) — truthy 조건 비교 생략 경로",
  { defect: true, receiptMutate: (r) => { r.snapshotObservation.disk.observedSha256 = 0; }, receiptLabel: "observed-sha-zero",
    snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("RECEIPT_OBSERVED_SHA_INVALID"),
    oldNote: "v1 accepted=true", newNote: "v2 sha 형식 위반으로 거부" });

/* ── 바이트 수 필수 형상·실제 길이 대조 ───────────────────────────────── */
addCase("B01-09", "intended.bytes = 문자열 \"6381\" — 숫자 타입 검사만 있고 누락 시 통과",
  { defect: true, receiptMutate: (r) => { r.snapshotObservation.intended.bytes = "6381"; }, receiptLabel: "intended-bytes-string",
    snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("RECEIPT_INTENDED_BYTES_INVALID"),
    oldNote: "v1 은 typeof number 조건만 있어 문자열 길이를 무시하고 accepted=true",
    newNote: "v2 RECEIPT_INTENDED_BYTES_INVALID 로 거부" });

addCase("B01-10", "disk.observedBytes = 6380 (실제 6381) — 관측 바이트 수 미검증",
  { defect: true, receiptMutate: (r) => { r.snapshotObservation.disk.observedBytes = 6380; }, receiptLabel: "observed-bytes-wrong",
    snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("SNAPSHOT_BYTES_STALE_VS_RECEIPT_OBSERVATION"),
    oldNote: "v1 은 disk.observedBytes 를 전혀 대조하지 않음 → accepted=true",
    newNote: "v2 실제 길이 불일치로 거부" });

addCase("B01-11", "disk.observedBytes = null — 바이트 수 누락",
  { defect: true, receiptMutate: (r) => { r.snapshotObservation.disk.observedBytes = null; }, receiptLabel: "observed-bytes-null",
    snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("RECEIPT_OBSERVED_BYTES_INVALID"),
    oldNote: "v1 accepted=true", newNote: "v2 RECEIPT_OBSERVED_BYTES_INVALID 로 거부" });

/* ── 내구성 증거 모순·누락 ────────────────────────────────────────────── */
addCase("B01-12", "durability.tempFileFsyncCompleted=false 인데 finalize.fileSynced=true — 내구성 모순",
  { defect: true, receiptMutate: (r) => { r.durability.tempFileFsyncCompleted = false; }, receiptLabel: "dur-temp-false",
    snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).some((x) => x.startsWith("DURABILITY_EVIDENCE_CONTRADICTORY"))
      && (r.json?.reasons ?? []).some((x) => x.includes("TEMP_FILE_FSYNC")),
    oldNote: "v1 은 directory fsync 두 필드만 확인 → accepted=true",
    newNote: "v2 DURABILITY_EVIDENCE_CONTRADICTORY:TEMP_FILE_FSYNC 로 거부" });

addCase("B01-13", "durability.postReplaceReadbackCompleted=false 인데 finalize.postReplaceReadbackVerified=true",
  { defect: true, receiptMutate: (r) => { r.durability.postReplaceReadbackCompleted = false; }, receiptLabel: "dur-readback-false",
    snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).some((x) => x.startsWith("DURABILITY_EVIDENCE_CONTRADICTORY"))
      && (r.json?.reasons ?? []).some((x) => x.includes("POST_REPLACE_READBACK")),
    oldNote: "v1 accepted=true", newNote: "v2 DURABILITY_EVIDENCE_CONTRADICTORY:POST_REPLACE_READBACK 로 거부" });

addCase("B01-14", "durability.finalSnapshotDurability=미확인 문구인데 directory fsync 필드는 true",
  { defect: true, receiptMutate: (r) => { r.durability.finalSnapshotDurability = "NOT_CONFIRMED_DIRECTORY_FSYNC_FAILED_OR_SKIPPED"; }, receiptLabel: "dur-flag-contradict",
    snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).some((x) => x.startsWith("DURABILITY_EVIDENCE_CONTRADICTORY"))
      && (r.json?.reasons ?? []).some((x) => x.includes("FINAL_SNAPSHOT_DURABILITY")),
    oldNote: "v1 accepted=true", newNote: "v2 DURABILITY_EVIDENCE_CONTRADICTORY:FINAL_SNAPSHOT_DURABILITY 로 거부" });

addCase("B01-15", "finalize.postReplaceBytes = 6380 (실제 6381) — 교체 후 재읽기 길이 불일치",
  { defect: true, receiptMutate: (r) => { r.finalize.postReplaceBytes = 6380; }, receiptLabel: "postreplace-bytes-wrong",
    snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("FINALIZE_POST_REPLACE_BYTES_MISMATCH"),
    oldNote: "v1 accepted=true", newNote: "v2 FINALIZE_POST_REPLACE_BYTES_MISMATCH 로 거부" });

addCase("B01-16", "finalize.postReplaceSha256 = 다른 값 — 교체 후 재읽기 지문 불일치",
  { defect: true, receiptMutate: (r) => { r.finalize.postReplaceSha256 = "f".repeat(64); }, receiptLabel: "postreplace-sha-wrong",
    snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true,
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("FINALIZE_POST_REPLACE_SHA_MISMATCH"),
    oldNote: "v1 accepted=true", newNote: "v2 FINALIZE_POST_REPLACE_SHA_MISMATCH 로 거부" });

/* ── 기존 거부·수용 동작 보존 ─────────────────────────────────────────── */
addCase("B01-17", "스냅샷 바이트 사후 변조(1바이트 추가) — 기존 거부 동작 보존",
  { snapshotPath: writeSnapshotVariant("tampered", (t) => t + " "),
    oldCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && r.json?.verdict === "REJECTED"
      && (r.json?.reasons ?? []).includes("SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION") && (r.json?.reasons ?? []).includes("SNAPSHOT_BYTES_NOT_INTENDED"),
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && r.json?.verdict === "REJECTED"
      && (r.json?.reasons ?? []).includes("SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION") && (r.json?.reasons ?? []).includes("SNAPSHOT_BYTES_NOT_INTENDED"),
    oldNote: "v1 거부", newNote: "v2 동일 거부(STALE·BYTES_NOT_INTENDED)" });

addCase("B01-18", "RB-183 실제 저장 입력(디렉터리 fsync 실패) — CONTENT_OBSERVED_DURABILITY_UNCONFIRMED 보존",
  { receiptPathOverride: mirroredPaths.rb183, snapshotPath: baselines.rb183Snapshot,
    oldCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && r.json?.verdict === "CONTENT_OBSERVED_DURABILITY_UNCONFIRMED"
      && JSON.stringify(r.json?.reasons ?? []) === JSON.stringify(["DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED"]),
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && r.json?.verdict === "CONTENT_OBSERVED_DURABILITY_UNCONFIRMED"
      && JSON.stringify(r.json?.reasons ?? []) === JSON.stringify(["DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED"])
      && r.json?.databaseRecoveryStatus === "NOT_ASSESSED_BY_RECEIPT_CONSUMER" && r.json?.operationalCutoverReady === false,
    oldNote: "v1 거부(내구성 미확인)", newNote: "v2 동일 verdict·동일 reasons 단일 사유 유지 + 의미 분리 필드" });

addCase("B01-19", "RB-178 실제 저장 입력(교체 후 재읽기 EIO) — 기존 거부 동작 보존",
  { receiptPathOverride: mirroredPaths.rb178, snapshotPath: baselines.rb178Snapshot,
    oldCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && r.json?.verdict === "REJECTED"
      && (r.json?.reasons ?? []).includes("READBACK_STATUS_UNAVAILABLE") && (r.json?.reasons ?? []).includes("RECEIPT_OBSERVED_SHA_NULL"),
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && r.json?.verdict === "REJECTED"
      && (r.json?.reasons ?? []).includes("READBACK_STATUS_UNAVAILABLE") && (r.json?.reasons ?? []).includes("RECEIPT_OBSERVED_SHA_NULL")
      && (r.json?.reasons ?? []).includes("RECEIPT_OBSERVED_BYTES_INVALID"),
    oldNote: "v1 거부", newNote: "v2 동일 거부" });

addCase("B01-20", "RB-185 실제 저장 입력(최종화 지연 150ms·정상) — 정상 수용 보존",
  { receiptPathOverride: mirroredPaths.rb185, snapshotPath: baselines.rb185Snapshot,
    oldCheck: (r) => r.exitCode === 0 && r.json?.accepted === true && r.json?.verdict === "CONFIRMED_FINAL_SNAPSHOT",
    newCheck: (r) => r.exitCode === 0 && r.json?.accepted === true && r.json?.verdict === "CONFIRMED_FINAL_SNAPSHOT"
      && r.json?.snapshotFinalizationVerified === true && r.json?.databaseRecoveryStatus === "NOT_ASSESSED_BY_RECEIPT_CONSUMER"
      && r.json?.operationalCutoverReady === false && r.json?.externalRunIdBinding === "NOT_PROVIDED",
    oldNote: "v1 수용", newNote: "v2 수용(최종화 확인만), 의미 분리 필드 포함" });

addCase("B01-21", "게시된 RB-189 (b) 위조 receipt(observedSha256=000…) — 기존 거부 동작 보존",
  { receiptPathOverride: baselines.rb189PublishedReceipt, snapshotPath: baselines.rb189Snapshot,
    oldCheck: (r) => r.exitCode === 3 && r.json?.accepted === false
      && (r.json?.reasons ?? []).includes("RECEIPT_OBSERVED_NOT_INTENDED") && (r.json?.reasons ?? []).includes("SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION"),
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false
      && (r.json?.reasons ?? []).includes("RECEIPT_OBSERVED_NOT_INTENDED") && (r.json?.reasons ?? []).includes("SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION"),
    oldNote: "v1 거부", newNote: "v2 동일 거부" });

addCase("B01-22", "다른 실행의 외부 실행 ID 로 확인 — RUN_ID_EXPECTED_MISMATCH 보존",
  { snapshotPath: baselines.rb189Snapshot, expectRunId: OTHER_RUN_ID,
    oldCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("RUN_ID_EXPECTED_MISMATCH"),
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("RUN_ID_EXPECTED_MISMATCH")
      && r.json?.externalRunIdBinding === "MISMATCH",
    oldNote: "v1 거부", newNote: "v2 거부 + binding=MISMATCH" });

addCase("B01-23", "형식이 잘못된 외부 실행 ID — 형상 검증",
  { snapshotPath: baselines.rb189Snapshot, expectRunId: "not-a-uuid", requireExternalRunId: true,
    oldCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("RUN_ID_EXPECTED_MISMATCH"),
    newCheck: (r) => r.exitCode === 3 && r.json?.accepted === false && (r.json?.reasons ?? []).includes("RUN_ID_EXPECTED_INVALID")
      && r.json?.externalRunIdBinding === "INVALID",
    oldNote: "v1 RUN_ID_EXPECTED_MISMATCH", newNote: "v2 RUN_ID_EXPECTED_INVALID" });

const results = [];
let oldPass = 0; let newPass = 0; let oldDefectAccepted = 0; let newDefectAccepted = 0;
for (const c of cases) {
  const args = { expectRunId: c.expectRunId ?? null, requireExternalRunId: c.requireExternalRunId === true };
  let receiptPath;
  if (typeof c.receiptMutate === "function") receiptPath = materializeReceipt(c.receiptMutate);
  else if (c.receiptPathOverride === baselines.rb189PublishedReceipt) { copyFileSync(c.receiptPathOverride, baseline189Path); receiptPath = baseline189Path; }
  else if (c.receiptPathOverride) receiptPath = c.receiptPathOverride;
  else receiptPath = materializeReceipt(null);
  const oldR = runConsumer(OLD_CONSUMER, receiptPath, c.snapshotPath, args);
  const newR = runConsumer(NEW_CONSUMER, receiptPath, c.snapshotPath, args);
  const oldOk = c.oldCheck(oldR) === true;
  const newOk = c.newCheck(newR) === true;
  if (oldOk) oldPass += 1;
  if (newOk) newPass += 1;
  if (c.defect === true) {
    if (oldR.json?.accepted === true) oldDefectAccepted += 1;
    if (newR.json?.accepted === true) newDefectAccepted += 1;
  }
  results.push({
    id: c.id, title: c.title, receiptVariant: c.receiptLabel ?? (c.receiptPathOverride ? "rb189-published-forged" : "reconstructed") ,
    expectedOld: c.oldNote, expectedNew: c.newNote,
    old: { exitCode: oldR.exitCode, verdict: oldR.json?.verdict ?? null, accepted: oldR.json?.accepted ?? null,
      normalRecovery: oldR.json?.normalRecovery ?? null, reasons: oldR.json?.reasons ?? null },
    new: { exitCode: newR.exitCode, verdict: newR.json?.verdict ?? null, accepted: newR.json?.accepted ?? null,
      snapshotFinalizationVerified: newR.json?.snapshotFinalizationVerified ?? null,
      databaseRecoveryStatus: newR.json?.databaseRecoveryStatus ?? null,
      operationalCutoverReady: newR.json?.operationalCutoverReady ?? null,
      externalRunIdBinding: newR.json?.externalRunIdBinding ?? null,
      reasons: newR.json?.reasons ?? null },
    defectCase: c.defect === true,
    oldAssert: oldOk, newAssert: newOk,
    newHasNormalRecoveryKey: Object.prototype.hasOwnProperty.call(newR.json ?? {}, "normalRecovery"),
  });
}

const summary = {
  schema: "d03-r17fix-b01-verification-v1",
  task: "EXT-R17-B01 — receipt 소비자 의미 분리·필수 지문/바이트/내구성 검증·외부 실행 ID",
  generatedAt: new Date().toISOString(),
  fixtures: fixtureFacts,
  consumers: {
    old: "fixtures/r17b_receipt_consumer_v1.mjs (R17-B 게시 원본)",
    new: "r17b_receipt_consumer.mjs (CONSUMER_ID=d03-r17b-finalization-receipt-consumer-v2)",
  },
  caseCount: cases.length,
  oldAssertPass: oldPass, newAssertPass: newPass,
  defectCaseCount: cases.filter((c) => c.defect === true).length,
  defectCasesOldAccepted: oldDefectAccepted,
  defectCasesNewAccepted: newDefectAccepted,
  allPass: oldPass === cases.length && newPass === cases.length && newDefectAccepted === 0,
  results,
};
writeFileSync(join(RES, "b01-verification.json"), JSON.stringify(summary, null, 2) + "\n");
console.log(JSON.stringify({ caseCount: cases.length, oldAssertPass: oldPass, newAssertPass: newPass, defectCasesOldAccepted: oldDefectAccepted, defectCasesNewAccepted: newDefectAccepted, allPass: summary.allPass }, null, 1));
for (const r of results) console.log(`${r.oldAssert && r.newAssert ? "PASS" : "FAIL"} ${r.id} old(exit=${r.old.exitCode},accepted=${r.old.accepted},normalRecovery=${r.old.normalRecovery}) new(exit=${r.new.exitCode},verdict=${r.new.verdict},accepted=${r.new.accepted},binding=${r.new.externalRunIdBinding},reasons=${JSON.stringify(r.new.reasons)})`);
process.exit(summary.allPass ? 0 : 1);
