#!/usr/bin/env node
/**
 * D-03 P2-R17-B — 최종화 receipt 소비자 판정기 v2 (EXT-R17-B01 최소 보완).
 *
 * `rollback_guard.mjs`(r17b-1)가 남기는 `<fallback>.<runId>.receipt.json`(schema v2)을 실제 디스크 스냅샷과
 * 대조해 "최종 스냅샷 파일의 최종화(교체·내구성)가 확인됐는지"만 독립 판정한다.
 *
 * 의미 분리(EXT-R17-B01 §7.1):
 *   · 이 판정기는 파일 최종화만 판정한다. DB 복구 성공 여부는 판정하지 않는다
 *     (databaseRecoveryStatus = "NOT_ASSESSED_BY_RECEIPT_CONSUMER").
 *   · 운영 전환 가능 여부는 항상 false(operationalCutoverReady = false)이며, 실제 DB 복구·운영 전환은
 *     별도 기존 계약(요청 작업 모드, 승인된 실제 DB 대상 신원, COMMIT 결과, DB 작업 성공 여부,
 *     적용/복원 후 상태, 재대조 필요 여부, 운영 전환 선행조건)으로 판단해야 한다.
 *   · 이전 버전의 normalRecovery 키는 제거했다 — 스냅샷 파일 확인 성공이 DB 정상 복구를 뜻하지 않는다.
 *
 * 소비 원칙(fail-closed, EXT-R17-B01 §7.2):
 *   · receipt 부재·파싱 실패·스키마 불일치 → 거부(정상 최종 스냅샷으로 처리하지 않는다).
 *   · 스냅샷이 최종(FINAL_AFTER_DELIVERY)이고 자기 인증(finalizationSelfCertified)을 주장하지 않아야 한다.
 *   · 교체 관찰(replacementObserved)과 재읽기 판정(readbackStatus)이 MATCH 가 아니면(UNAVAILABLE·MISMATCH·NOT_ATTEMPTED·UNKNOWN) 거부.
 *   · 예상 지문(intended.sha256)·관측 지문(disk.observedSha256)은 모두 유효한 소문자 64-hex SHA-256 이어야 하고
 *     (빈 문자열·공백·형식 오류 거부), 두 값과 지금 디스크에서 다시 계산한 실제 지문이 모두 같아야 한다.
 *   · 바이트 수(intended.bytes·disk.observedBytes·finalize.postReplaceBytes)는 0 이상 정수 형상이고 실제 길이와 같아야 한다.
 *   · runId 결박(receipt.runId = receipt.delivery.runId = snapshot.runId = snapshot.resultDelivery.runId)이 모두 같아야 한다.
 *   · 내구성 증거(tempFileFsyncCompleted·directoryFsyncAfterReplaceCompleted·postReplaceReadbackCompleted·
 *     finalSnapshotDurability)와 finalize 의 대응 필드는 서로 모순되지 않아야 하고 모두 확인돼야 한다.
 *     디렉터리 fsync 미확인은 내용 일치만으로 정상 최종 스냅샷이라고 하지 않는다
 *     (verdict=CONTENT_OBSERVED_DURABILITY_UNCONFIRMED, accepted=false). 모순이면 REJECTED.
 *   · 운영 자동화는 --require-external-run-id 로 신뢰할 수 있는 외부 실행 ID(--expect-run-id <uuid>)를 필수 지정한다
 *     (미지정 시 거부: EXTERNAL_RUN_ID_REQUIRED). 지정 시 형식·일치를 재대조한다.
 *
 * 사용:
 *   node r17b_receipt_consumer.mjs --receipt <receipt.json> --snapshot <fallback.json>
 *        [--expect-run-id <uuid>] [--require-external-run-id]
 *   stdout: 단일 JSON 판정. exit 0 = accepted, 3 = not accepted, 2 = 사용법 오류.
 */
import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const RECEIPT_SCHEMA = "d03-rollback-guard-finalization-receipt-v2";
export const CONSUMER_ID = "d03-r17b-finalization-receipt-consumer-v2";
export const DATABASE_RECOVERY_STATUS = "NOT_ASSESSED_BY_RECEIPT_CONSUMER";
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const SHA256_HEX_RE = /^[0-9a-f]{64}$/;
export const sha256Bytes = (buf) => createHash("sha256").update(buf).digest("hex");
const isSha256Hex = (v) => typeof v === "string" && SHA256_HEX_RE.test(v);
const isNonNegInt = (v) => typeof v === "number" && Number.isInteger(v) && v >= 0;

/** 순수 판정 함수 — 파일 읽기 결과를 주입받지 않고 경로에서 직접 읽는다(테스트·CLI 공용). */
export function evaluateFinalizationReceipt({ receiptPath, snapshotPath, expectRunId = null, requireExternalRunId = false, overrides = {} }) {
  const reasons = [];
  const evidence = { receiptPath: receiptPath ?? null, snapshotPath: snapshotPath ?? null };
  let externalRunIdBinding = "NOT_PROVIDED";
  const out = (verdict, accepted) => ({
    consumer: CONSUMER_ID,
    verdict,
    snapshotFinalizationVerified: accepted === true,
    accepted: accepted === true,
    databaseRecoveryStatus: DATABASE_RECOVERY_STATUS,
    operationalCutoverReady: false,
    externalRunIdRequiredForOperationalUse: true,
    externalRunIdBinding,
    reasons: [...new Set(reasons)],
    evidence,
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
  // 스냅샷에 기록된 가드 자신의 종료 의미는 이 판정기가 변경하지 않는다(예: RB-189 check 모드 exitCode 2 유지).
  evidence.snapshotGuardExitCode = snapshot.exitCode ?? null;
  evidence.snapshotMode = snapshot.mode ?? null;
  evidence.snapshotDatabaseOperationSucceeded = snapshot.databaseOperationSucceeded ?? null;
  evidence.snapshotCommitOutcome = snapshot.commitOutcome ?? null;
  evidence.snapshotRollbackAllowed = snapshot.rollbackAllowed ?? null;
  evidence.snapshotLegacyCompatible = snapshot.legacyCompatible ?? null;
  evidence.snapshotOperationalCutoverReady = snapshot.operationalCutoverReady ?? null;

  // 3. 스냅샷 자기 인증 금지·최종 단계 확인
  if (srd.snapshotPhase !== "FINAL_AFTER_DELIVERY") reasons.push(`SNAPSHOT_PHASE_NOT_FINAL:${String(srd.snapshotPhase)}`);
  if (srd.finalizationSelfCertified === true) reasons.push("SNAPSHOT_SELF_CERTIFIED");
  if (Object.prototype.hasOwnProperty.call(srd, "fallbackFinalized") && srd.fallbackFinalized === true) reasons.push("SNAPSHOT_HAS_PRE_FINALIZATION_FLAG");
  if (srd.finalizationReceiptPath !== undefined && receiptPath && resolve(String(srd.finalizationReceiptPath)) !== resolve(String(receiptPath))) {
    reasons.push("RECEIPT_PATH_NOT_REFERENCED_BY_SNAPSHOT");
  }

  // 4. 실행 신원(runId) 결박 재대조 — RB-190 + 외부 실행 ID(EXT-R17-B01 §7.2)
  const receiptRunId = receipt.runId ?? null;
  const deliveryRunId = receipt.delivery?.runId ?? null;
  const snapshotRunId = snapshot.runId ?? null;
  const snapshotDeliveryRunId = srd.runId ?? null;
  evidence.runIds = { receiptRunId, receiptDeliveryRunId: deliveryRunId, snapshotRunId, snapshotResultDeliveryRunId: snapshotDeliveryRunId, expectRunId };
  if (!receiptRunId || !UUID_RE.test(String(receiptRunId))) reasons.push("RUN_ID_ABSENT_OR_INVALID");
  if (deliveryRunId !== receiptRunId) reasons.push("RUN_ID_RECEIPT_DELIVERY_MISMATCH");
  if (snapshotRunId !== receiptRunId) reasons.push("RUN_ID_SNAPSHOT_MISMATCH");
  if (snapshotDeliveryRunId !== receiptRunId) reasons.push("RUN_ID_SNAPSHOT_DELIVERY_MISMATCH");
  if (expectRunId !== null && expectRunId !== undefined) {
    if (!UUID_RE.test(String(expectRunId))) { reasons.push("RUN_ID_EXPECTED_INVALID"); externalRunIdBinding = "INVALID"; }
    else if (expectRunId !== receiptRunId) { reasons.push("RUN_ID_EXPECTED_MISMATCH"); externalRunIdBinding = "MISMATCH"; }
    else externalRunIdBinding = "MATCHED";
  } else if (requireExternalRunId === true) {
    reasons.push("EXTERNAL_RUN_ID_REQUIRED");
  }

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

  // 6. 지문 대조: receipt 관측값 vs 지금 디스크 실제값 vs 예상값 (형식 검증 선행 — 빈 문자열도 거부)
  evidence.intendedSha256 = intended.sha256 ?? null;
  evidence.receiptObservedSha256 = disk.observedSha256 ?? null;
  evidence.intendedBytes = intended.bytes ?? null;
  evidence.receiptObservedBytes = disk.observedBytes ?? null;
  const observedShaPresent = !(disk.observedSha256 === null || disk.observedSha256 === undefined);
  const intendedShaPresent = !(intended.sha256 === null || intended.sha256 === undefined);
  const observedShaValid = isSha256Hex(disk.observedSha256);
  const intendedShaValid = isSha256Hex(intended.sha256);
  if (!observedShaPresent) reasons.push("RECEIPT_OBSERVED_SHA_NULL");
  else if (!observedShaValid) reasons.push("RECEIPT_OBSERVED_SHA_INVALID");
  if (!intendedShaPresent) reasons.push("RECEIPT_INTENDED_SHA_NULL");
  else if (!intendedShaValid) reasons.push("RECEIPT_INTENDED_SHA_INVALID");
  if (observedShaValid && intendedShaValid && disk.observedSha256 !== intended.sha256) reasons.push("RECEIPT_OBSERVED_NOT_INTENDED");
  if (observedShaPresent && disk.observedSha256 !== actualSha256) reasons.push("SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION");
  if (intendedShaPresent && intended.sha256 !== actualSha256) reasons.push("SNAPSHOT_CONTENT_NOT_INTENDED");

  // 바이트 수 필수 형상 및 실제 길이 대조
  if (!isNonNegInt(intended.bytes)) reasons.push("RECEIPT_INTENDED_BYTES_INVALID");
  else if (intended.bytes !== snapshotBuf.length) reasons.push("SNAPSHOT_BYTES_NOT_INTENDED");
  if (!isNonNegInt(disk.observedBytes)) reasons.push("RECEIPT_OBSERVED_BYTES_INVALID");
  else if (disk.observedBytes !== snapshotBuf.length) reasons.push("SNAPSHOT_BYTES_STALE_VS_RECEIPT_OBSERVATION");

  // 재읽기 완료를 주장하는 경우 교체 후 지문·길이도 실제 파일과 대조한다
  if (finalize.postReplaceReadbackVerified === true) {
    if (!isNonNegInt(finalize.postReplaceBytes)) reasons.push("FINALIZE_POST_REPLACE_BYTES_INVALID");
    else if (finalize.postReplaceBytes !== snapshotBuf.length) reasons.push("FINALIZE_POST_REPLACE_BYTES_MISMATCH");
    if (!isSha256Hex(finalize.postReplaceSha256)) reasons.push("FINALIZE_POST_REPLACE_SHA_INVALID");
    else if (finalize.postReplaceSha256 !== actualSha256) reasons.push("FINALIZE_POST_REPLACE_SHA_MISMATCH");
  }

  // 7. 내구성 증거 일관성 + 완결성 (EXT-R17-B01 §7.2)
  const durTemp = durability.tempFileFsyncCompleted === true;
  const durDir = durability.directoryFsyncAfterReplaceCompleted === true;
  const durRead = durability.postReplaceReadbackCompleted === true;
  const durFinalFlag = durability.finalSnapshotDurability === "DIRECTORY_FSYNC_OBSERVED_AFTER_REPLACE";
  const finFile = finalize.fileSynced === true;
  const finDir = finalize.directorySyncedAfterReplace === true;
  const finRead = finalize.postReplaceReadbackVerified === true && finalize.postReplaceReadbackStatus === "MATCH";
  const durableStatusMatch = durability.postReplaceReadbackStatus === "MATCH";
  const contradictions = [];
  if (durTemp !== finFile) contradictions.push("TEMP_FILE_FSYNC");
  if (durDir !== finDir) contradictions.push("DIRECTORY_FSYNC");
  if (durRead !== finRead) contradictions.push("POST_REPLACE_READBACK");
  if (durRead && !durableStatusMatch) contradictions.push("POST_REPLACE_READBACK_STATUS");
  if (durFinalFlag !== durDir) contradictions.push("FINAL_SNAPSHOT_DURABILITY");
  evidence.durability = {
    tempFileFsyncCompleted: durability.tempFileFsyncCompleted ?? null,
    directoryFsyncAfterReplaceCompleted: durability.directoryFsyncAfterReplaceCompleted ?? null,
    postReplaceReadbackCompleted: durability.postReplaceReadbackCompleted ?? null,
    postReplaceReadbackStatus: durability.postReplaceReadbackStatus ?? null,
    finalSnapshotDurability: durability.finalSnapshotDurability ?? null,
    externalConsumerVerificationCompletedInReceipt: durability.externalConsumerVerificationCompleted ?? null,
    finalize: { fileSynced: finalize.fileSynced ?? null, directorySyncedAfterReplace: finalize.directorySyncedAfterReplace ?? null,
      postReplaceReadbackVerified: finalize.postReplaceReadbackVerified ?? null, postReplaceReadbackStatus: finalize.postReplaceReadbackStatus ?? null },
    contradictions,
  };
  if (contradictions.length > 0) reasons.push(`DURABILITY_EVIDENCE_CONTRADICTORY:${contradictions.join(",")}`);
  const durabilityConfirmed = durTemp && durDir && durRead && durFinalFlag && finFile && finDir && finRead && durableStatusMatch && contradictions.length === 0;
  if (!durabilityConfirmed && contradictions.length === 0) reasons.push("DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED");

  if (reasons.length > 0) {
    const onlyDurability = reasons.every((r) => r === "DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED");
    return out(onlyDurability ? "CONTENT_OBSERVED_DURABILITY_UNCONFIRMED" : "REJECTED", false);
  }
  return out("CONFIRMED_FINAL_SNAPSHOT", true);
}

function parseCli(argv) {
  const get = (name) => { const i = argv.indexOf(`--${name}`); return i >= 0 && i + 1 < argv.length ? argv[i + 1] : null; };
  return {
    receiptPath: get("receipt"),
    snapshotPath: get("snapshot"),
    expectRunId: get("expect-run-id"),
    requireExternalRunId: argv.includes("--require-external-run-id"),
  };
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === resolve(String(process.argv[1]));
if (isMain) {
  const { receiptPath, snapshotPath, expectRunId, requireExternalRunId } = parseCli(process.argv.slice(2));
  if (!receiptPath || !snapshotPath || (expectRunId === null && process.argv.includes("--expect-run-id"))) {
    console.log(JSON.stringify({ consumer: CONSUMER_ID, verdict: "USAGE_ERROR", accepted: false,
      snapshotFinalizationVerified: false, databaseRecoveryStatus: DATABASE_RECOVERY_STATUS, operationalCutoverReady: false,
      usage: "node r17b_receipt_consumer.mjs --receipt <receipt.json> --snapshot <fallback.json> [--expect-run-id <uuid>] [--require-external-run-id]" }));
    process.exit(2);
  }
  const verdict = evaluateFinalizationReceipt({ receiptPath, snapshotPath, expectRunId, requireExternalRunId });
  console.log(JSON.stringify(verdict));
  process.exit(verdict.accepted === true ? 0 : 3);
}
