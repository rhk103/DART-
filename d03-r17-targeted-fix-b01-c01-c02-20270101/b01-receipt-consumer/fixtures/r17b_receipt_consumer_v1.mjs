#!/usr/bin/env node
/**
 * D-03 P2-R17-B — 최종화 receipt 소비자 판정기 (EXT-R16-04·05 / RB-188~190).
 *
 * `rollback_guard.mjs`(r17b-1)가 남기는 `<fallback>.<runId>.receipt.json`(schema v2)을 실제 디스크 스냅샷과
 * 대조해 "정상 복구 완료(정상 최종 스냅샷)"로 처리해도 되는지 독립 판정한다. 생산자(가드)는 자기 receipt 의
 * 진위를 스스로 인증하지 않으므로(receipt.externalVerificationRequired), 소비자인 이 도구가 재읽기·지문·신원 대조를 한다.
 *
 * 소비 원칙(fail-closed):
 *   · receipt 부재·파싱 실패·스키마 불일치 → 거부(정상 복구로 처리하지 않는다).
 *   · 스냅샷이 최종(FINAL_AFTER_DELIVERY)이고 자기 인증(finalizationSelfCertified)을 주장하지 않아야 한다.
 *   · 교체 관찰(replacementObserved)과 재읽기 판정(readbackStatus)이 MATCH 가 아니면(UNAVAILABLE·MISMATCH·NOT_ATTEMPTED·UNKNOWN) 거부.
 *   · receipt 의 관측 지문(observedSha256)·예상 지문(intended.sha256)·지금 디스크에서 다시 계산한 실제 지문이 모두 같아야 한다.
 *   · runId 결박(receipt.runId = receipt.delivery.runId = snapshot.runId = snapshot.resultDelivery.runId)이 모두 같아야 한다.
 *   · 디렉터리 fsync 가 확인되지 않아 내구성이 미확인이면 내용 일치만으로 정상 복구 완료라고 하지 않는다
 *     (verdict=CONTENT_OBSERVED_DURABILITY_UNCONFIRMED, accepted=false).
 *
 * 사용:
 *   node r17b_receipt_consumer.mjs --receipt <receipt.json> --snapshot <fallback.json> [--expect-run-id <uuid>]
 *   stdout: 단일 JSON 판정. exit 0 = accepted, 3 = not accepted, 2 = 사용법 오류.
 */
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const RECEIPT_SCHEMA = "d03-rollback-guard-finalization-receipt-v2";
export const CONSUMER_ID = "d03-r17b-finalization-receipt-consumer-v1";
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export const sha256Bytes = (buf) => createHash("sha256").update(buf).digest("hex");

/** 순수 판정 함수 — 파일 읽기 결과를 주입받지 않고 경로에서 직접 읽는다(테스트·CLI 공용). */
export function evaluateFinalizationReceipt({ receiptPath, snapshotPath, expectRunId = null, overrides = {} }) {
  const reasons = [];
  const evidence = { receiptPath: receiptPath ?? null, snapshotPath: snapshotPath ?? null };
  const out = (verdict, accepted) => ({
    consumer: CONSUMER_ID, verdict, accepted: accepted === true, normalRecovery: accepted === true,
    reasons: [...new Set(reasons)], evidence,
  });

  // 1. receipt 존재·파싱·스키마
  let receipt = null;
  if (overrides.receipt !== undefined) {
    receipt = overrides.receipt;
    if (receipt === null) reasons.push("RECEIPT_MISSING");
  } else if (!receiptPath || !existsSync(receiptPath)) {
    reasons.push("RECEIPT_MISSING");
  } else {
    try { receipt = JSON.parse(readFileSync(receiptPath, "utf8")); }
    catch (error) { reasons.push(`RECEIPT_PARSE_ERROR:${error?.code ?? "ERR"}`); }
  }
  if (reasons.length > 0) return out("REJECTED", false);
  if (!receipt || typeof receipt !== "object" || Array.isArray(receipt)) { reasons.push("RECEIPT_NOT_OBJECT"); return out("REJECTED", false); }
  evidence.receiptSchema = receipt.schema ?? null;
  if (receipt.schema !== RECEIPT_SCHEMA) { reasons.push(`RECEIPT_SCHEMA_UNSUPPORTED:${String(receipt.schema)}`); return out("REJECTED", false); }

  // 2. 스냅샷 파일 원시 바이트 재읽기
  let snapshotBuf = null;
  if (overrides.snapshotBytes !== undefined) snapshotBuf = overrides.snapshotBytes;
  else {
    if (!snapshotPath || !existsSync(snapshotPath)) { reasons.push("SNAPSHOT_MISSING"); return out("REJECTED", false); }
    try { snapshotBuf = readFileSync(snapshotPath); }
    catch (error) { reasons.push(`SNAPSHOT_READ_FAILED:${error?.code ?? "ERR"}`); return out("REJECTED", false); }
  }
  if (!Buffer.isBuffer(snapshotBuf)) { reasons.push("SNAPSHOT_NOT_BUFFER"); return out("REJECTED", false); }
  const actualSha256 = sha256Bytes(snapshotBuf);
  evidence.actualSnapshotSha256 = actualSha256;
  evidence.actualSnapshotBytes = snapshotBuf.length;

  let snapshot = null;
  try { snapshot = JSON.parse(snapshotBuf.toString("utf8")); } catch { reasons.push("SNAPSHOT_JSON_PARSE_ERROR"); }
  if (!snapshot || typeof snapshot !== "object" || Array.isArray(snapshot)) { if (!reasons.length) reasons.push("SNAPSHOT_NOT_OBJECT"); return out("REJECTED", false); }
  const srd = snapshot.resultDelivery ?? {};
  evidence.snapshotRunId = snapshot.runId ?? null;
  evidence.snapshotPhase = srd.snapshotPhase ?? null;

  // 3. 스냅샷 자기 인증 금지·최종 단계 확인
  if (srd.snapshotPhase !== "FINAL_AFTER_DELIVERY") reasons.push(`SNAPSHOT_PHASE_NOT_FINAL:${String(srd.snapshotPhase)}`);
  if (srd.finalizationSelfCertified === true) reasons.push("SNAPSHOT_SELF_CERTIFIED");
  if (Object.prototype.hasOwnProperty.call(srd, "fallbackFinalized") && srd.fallbackFinalized === true) reasons.push("SNAPSHOT_HAS_PRE_FINALIZATION_FLAG");
  if (srd.finalizationReceiptPath !== undefined && receiptPath && resolve(String(srd.finalizationReceiptPath)) !== resolve(String(receiptPath))) {
    reasons.push("RECEIPT_PATH_NOT_REFERENCED_BY_SNAPSHOT");
  }

  // 4. 실행 신원(runId) 결박 재대조 — RB-190
  const receiptRunId = receipt.runId ?? null;
  const deliveryRunId = receipt.delivery?.runId ?? null;
  const snapshotRunId = snapshot.runId ?? null;
  const snapshotDeliveryRunId = srd.runId ?? null;
  evidence.runIds = { receiptRunId, receiptDeliveryRunId: deliveryRunId, snapshotRunId, snapshotResultDeliveryRunId: snapshotDeliveryRunId, expectRunId };
  if (!receiptRunId || !UUID_RE.test(String(receiptRunId))) reasons.push("RUN_ID_ABSENT_OR_INVALID");
  if (deliveryRunId !== receiptRunId) reasons.push("RUN_ID_RECEIPT_DELIVERY_MISMATCH");
  if (snapshotRunId !== receiptRunId) reasons.push("RUN_ID_SNAPSHOT_MISMATCH");
  if (snapshotDeliveryRunId !== receiptRunId) reasons.push("RUN_ID_SNAPSHOT_DELIVERY_MISMATCH");
  if (expectRunId !== null && expectRunId !== receiptRunId) reasons.push("RUN_ID_EXPECTED_MISMATCH");

  // 5. 교체 관찰·신원 검사·재읽기 판정 — RB-178·179·180·182·183
  const finalize = receipt.finalize ?? {};
  const obs = receipt.snapshotObservation ?? {};
  const disk = obs.disk ?? {};
  const intended = obs.intended ?? {};
  const identityChecks = receipt.identityChecks ?? {};
  const durability = receipt.durability ?? {};
  evidence.identityChecks = {
    initialTargetIdentity: identityChecks.initialTargetIdentity ?? null,
    preReplaceTargetIdentity: identityChecks.preReplaceTargetIdentity ?? null,
  };
  if (finalize.replaced !== true) reasons.push("RECEIPT_FINALIZE_NOT_REPLACED");
  if (disk.replacementObserved !== true) reasons.push("REPLACEMENT_NOT_OBSERVED");
  if (identityChecks.initialTargetIdentity !== "MATCHED") reasons.push(`INITIAL_TARGET_IDENTITY_NOT_MATCHED:${String(identityChecks.initialTargetIdentity)}`);
  if (identityChecks.preReplaceTargetIdentity !== "MATCHED") reasons.push(`PRE_REPLACE_TARGET_IDENTITY_NOT_MATCHED:${String(identityChecks.preReplaceTargetIdentity)}`);
  if (disk.readbackStatus !== "MATCH") reasons.push(`READBACK_STATUS_${String(disk.readbackStatus ?? "ABSENT")}`);
  if (finalize.postReplaceReadbackVerified !== true) reasons.push("POST_REPLACE_READBACK_NOT_VERIFIED");
  if (obs.selfCertified === true) reasons.push("RECEIPT_OBSERVATION_SELF_CERTIFIED");

  // 6. 지문 대조: receipt 관측값 vs 지금 디스크 실제값 vs 예상값
  evidence.intendedSha256 = intended.sha256 ?? null;
  evidence.receiptObservedSha256 = disk.observedSha256 ?? null;
  if (disk.observedSha256 === null || disk.observedSha256 === undefined) reasons.push("RECEIPT_OBSERVED_SHA_NULL");
  if (intended.sha256 === null || intended.sha256 === undefined) reasons.push("RECEIPT_INTENDED_SHA_NULL");
  if (disk.observedSha256 && intended.sha256 && disk.observedSha256 !== intended.sha256) reasons.push("RECEIPT_OBSERVED_NOT_INTENDED");
  if (disk.observedSha256 && disk.observedSha256 !== actualSha256) reasons.push("SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION");
  if (intended.sha256 && intended.sha256 !== actualSha256) reasons.push("SNAPSHOT_CONTENT_NOT_INTENDED");
  if (typeof intended.bytes === "number" && intended.bytes !== snapshotBuf.length) reasons.push("SNAPSHOT_BYTES_NOT_INTENDED");

  // 7. 내구성 미확인은 정상 복구 완료로 승격하지 않는다(RB-183)
  const durabilityConfirmed = durability.directoryFsyncAfterReplaceCompleted === true && finalize.directorySyncedAfterReplace === true;
  evidence.durability = {
    tempFileFsyncCompleted: durability.tempFileFsyncCompleted ?? null,
    directoryFsyncAfterReplaceCompleted: durability.directoryFsyncAfterReplaceCompleted ?? null,
    postReplaceReadbackCompleted: durability.postReplaceReadbackCompleted ?? null,
    finalSnapshotDurability: durability.finalSnapshotDurability ?? null,
    externalConsumerVerificationCompletedInReceipt: durability.externalConsumerVerificationCompleted ?? null,
  };
  if (!durabilityConfirmed) reasons.push("DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED");

  if (reasons.length > 0) {
    const onlyDurability = reasons.every((r) => r === "DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED");
    return out(onlyDurability ? "CONTENT_OBSERVED_DURABILITY_UNCONFIRMED" : "REJECTED", false);
  }
  return out("CONFIRMED_FINAL_SNAPSHOT", true);
}

function parseCli(argv) {
  const get = (name) => { const i = argv.indexOf(`--${name}`); return i >= 0 && i + 1 < argv.length ? argv[i + 1] : null; };
  return { receiptPath: get("receipt"), snapshotPath: get("snapshot"), expectRunId: get("expect-run-id") };
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === resolve(String(process.argv[1]));
if (isMain) {
  const { receiptPath, snapshotPath, expectRunId } = parseCli(process.argv.slice(2));
  if (!receiptPath || !snapshotPath || (expectRunId === null && process.argv.includes("--expect-run-id"))) {
    console.log(JSON.stringify({ consumer: CONSUMER_ID, verdict: "USAGE_ERROR", accepted: false,
      usage: "node r17b_receipt_consumer.mjs --receipt <receipt.json> --snapshot <fallback.json> [--expect-run-id <uuid>]" }));
    process.exit(2);
  }
  const verdict = evaluateFinalizationReceipt({ receiptPath, snapshotPath, expectRunId });
  console.log(JSON.stringify(verdict));
  process.exit(verdict.accepted === true ? 0 : 3);
}
