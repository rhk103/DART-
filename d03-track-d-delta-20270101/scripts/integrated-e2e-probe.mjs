/**
 * D-03 v8.56 Track D 통합 — 무발송 E2E(동시성·멱등성·적격성 게이트) 실 PG 18.7(55491) 탐침.
 * 모의 텔레그램 전송자만 사용하고, globalThis.fetch 는 호출 즉시 실패·계수한다(네트워크 0 증거).
 */
import pg from "/workspace/.tmp/d03_track_d_delta_work/D/node_modules/pg/lib/index.js";
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import path from "node:path";
import { randomUUID } from "node:crypto";
import { assertIsolatedDb } from "./db-target-guard.mjs";

const distDir = process.argv[2] ?? "/workspace/.tmp/d03_track_d_delta_work/D/artifacts/api-server/dist";
const outPath = process.argv[3] ?? "/workspace/.tmp/d03_track_d_delta_work/db_logs/11-concurrency-probe-result.json";
const imp = (relative) => import(pathToFileURL(path.join(distDir, relative)).href);
const service = await imp("dart-bot/service.mjs");
const telegram = await imp("dart-bot/telegram.mjs");
const eligibility = await imp("dart-bot/disclosure-eligibility.mjs");
const idempotency = await imp("dart-bot/idempotency.mjs");
const parserVersion = await imp("dart-bot/parser-version.mjs");
const dispatchMod = await imp("dart-bot/disclosure-dispatch.mjs");

process.env.NODE_ENV = "test";

// 네트워크 0 계수 — 어떤 fetch 도 통과시키지 않는다.
let fetchCalls = 0;
const fetchUrls = [];
globalThis.fetch = async (input) => {
  fetchCalls += 1;
  const url = typeof input === "string" ? input : input?.url ?? String(input);
  if (fetchUrls.length < 10) fetchUrls.push(new URL(url).hostname);
  throw new Error(`network disabled in Track D probe: ${url}`);
};

const client = new pg.Client({ connectionString: process.env.DATABASE_URL });
await client.connect();
await assertIsolatedDb(client, "integrated-e2e-probe", randomUUID().replaceAll("-", ""));
await dispatchMod.ensureDisclosureDispatchSchema();

const FIXTURE_DATE = "2026-09-20";
const PREFIX = `${FIXTURE_DATE.replaceAll("-", "")}`;
// 실제 날짜(9999-12-31)와 겹치지 않는 합성 접수번호 접두 — 운영 행을 지우지 않는다.
const RECEIPT_PREFIX = `99991231${String(process.pid).slice(-2).padStart(2, "0")}99`;
const receiptNo = (suffix) => `${RECEIPT_PREFIX}${String(suffix).padStart(2, "0")}`;
const CHAT = "track-d-probe-chat";

async function cleanup() {
  const pattern = `${RECEIPT_PREFIX}%`;
  await client.query("DELETE FROM dart_telegram_chunks WHERE receipt_no LIKE $1", [pattern]);
  await client.query("DELETE FROM dart_events WHERE receipt_no LIKE $1", [pattern]);
  await client.query("DELETE FROM dart_disclosures WHERE receipt_no LIKE $1", [pattern]);
}
await cleanup();
const prevChat = (await client.query("SELECT chat_id FROM dart_bot_settings WHERE id = 1")).rows[0]?.chat_id ?? null;
await client.query("UPDATE dart_bot_settings SET chat_id = $1, updated_at = NOW() WHERE id = 1", [CHAT]);

function extracted(receipt, extra = {}) {
  return {
    receiptNo: receipt,
    corpName: "TrackD probe fixture 법인",
    category: "유상증자",
    fundingAmount: 10_000_000_000,
    newShares: 1_000_000,
    existingShares: null,
    dilutionRate: null,
    issuePrice: null,
    conversionPrice: null,
    gateIssues: [],
    ...extra,
  };
}

async function insertRow({ receipt, status = "queued", extractedValue, corpCode = "00987901", title = "주요사항보고서(유상증자결정) TrackD probe", category = "유상증자", messageHtml = "<b>TrackD probe 본문 100억 원</b>", dispatchGeneration = 0, skipReason = null }) {
  const result = await client.query(
    `INSERT INTO dart_disclosures
       (receipt_no, report_date, title, category, corp_name, stock_code, corp_code, extracted,
        summary, dart_url, status, sent_at, message_html, parser_version, dispatch_generation, skip_reason)
     VALUES ($1, $2, $3, $4, 'TrackD probe fixture 법인', '654327', $5, $6::jsonb,
        '1. 조달 규모 100억 원. 2. 제3자배정.', $7, $8, $9, $10, $11, $12, $13)
     RETURNING id`,
    [receipt, FIXTURE_DATE, title, category, corpCode, JSON.stringify(extractedValue),
      `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receipt}`, status, status === "sent" ? new Date() : null,
      messageHtml, parserVersion.PARSER_VERSION, dispatchGeneration, skipReason],
  );
  return result.rows[0].id;
}

const report = {
  schema: "d03-track-d-integrated-e2e-probe-v1",
  executedAt: new Date().toISOString(),
  database: "isolated PG 18.7 127.0.0.1:55492 (copy of prod dump 2027-01-01)",
  network: { realTelegramCalls: 0, mockSenderOnly: true, fetchCallsBeforeScenarios: fetchCalls },
  scenarios: {},
};

// ── 1. 같은 공시 10동시 요청 → 발송 성공 정확히 1건 ──────────────────────────────
{
  const receipt = receiptNo(1);
  const id = await insertRow({ receipt, extractedValue: extracted(receipt), corpCode: "00987911" });
  let sends = 0;
  service.setTelegramMessageSenderForTests(async () => {
    sends += 1;
    await new Promise((resolve) => setTimeout(resolve, 60));
    return [960000 + sends];
  });
  const results = await Promise.all(Array.from({ length: 10 }, () => service.dispatchStoredDisclosure(id, { trigger: "sweeper", recordFailureEvent: false })));
  const row = (await client.query("SELECT status, dispatch_attempts, dispatch_generation FROM dart_disclosures WHERE id = $1", [id])).rows[0];
  const chunks = (await client.query("SELECT status, chat_id, generation, logical_key, chunk_index FROM dart_telegram_chunks WHERE disclosure_id = $1", [id])).rows;
  const expectedKey = idempotency.logicalKeyForDisclosureRow({ receiptNo: receipt, reportDate: FIXTURE_DATE, category: "유상증자", corpCode: "00987911", extracted: extracted(receipt) });
  report.scenarios.concurrent10 = {
    requests: 10,
    sentOutcomes: results.filter((r) => r.outcome === "sent").length,
    blockedOutcomes: results.filter((r) => r.outcome !== "sent").length,
    mockSendCalls: sends,
    disclosureStatus: row.status,
    dispatchAttempts: row.dispatch_attempts,
    chunkRows: chunks.length,
    chunkStatuses: chunks.map((c) => c.status),
    chatIdRecorded: chunks.every((c) => c.chat_id === CHAT),
    logicalKey64Hex: chunks.every((c) => typeof c.logical_key === "string" && /^[0-9a-f]{64}$/.test(c.logical_key)),
    logicalKeyMatchesContract: chunks.length === 1 && chunks[0].logical_key === expectedKey,
    generation: chunks.map((c) => c.generation),
    pass: sends === 1 && results.filter((r) => r.outcome === "sent").length === 1 && row.status === "sent"
      && row.dispatch_attempts === 1 && chunks.length === 1 && chunks[0].status === "sent"
      && chunks[0].chat_id === CHAT && /^[0-9a-f]{64}$/.test(chunks[0].logical_key ?? "") && chunks[0].logical_key === expectedKey,
  };
  service.setTelegramMessageSenderForTests(null);
}

// ── 2. 타임아웃/응답 유실 → DELIVERY_UNKNOWN 보존, 자동 재시도 0건 ──────────────
{
  const receipt = receiptNo(2);
  const id = await insertRow({ receipt, extractedValue: extracted(receipt), corpCode: "00987912" });
  let sends = 0;
  service.setTelegramMessageSenderForTests(async () => {
    sends += 1;
    const timeout = new Error("simulated timeout after request sent");
    timeout.name = "TimeoutError";
    throw timeout;
  });
  let firstError = null;
  try { await service.dispatchStoredDisclosure(id, { trigger: "sweeper", recordFailureEvent: false }); }
  catch (error) { firstError = error?.message ?? String(error); }
  const afterFirst = (await client.query("SELECT status, skip_reason FROM dart_disclosures WHERE id = $1", [id])).rows[0];
  const chunkRows = (await client.query("SELECT id, status, chat_id, logical_key FROM dart_telegram_chunks WHERE disclosure_id = $1", [id])).rows;
  const sendsAfterFirst = sends;
  const again = await service.dispatchStoredDisclosure(id, { trigger: "sweeper", recordFailureEvent: false });
  await service.sweepUndeliveredDispatches({ now: new Date(), max: 5 });
  const claim = await service.claimDisclosureForDeliveryDetailed(id, {});
  const chunkRetry = await service.retryTelegramChunk(chunkRows[0].id);
  const autoRetrySends = sends - sendsAfterFirst;
  report.scenarios.deliveryUnknown = {
    firstError,
    disclosureStatus: afterFirst.status,
    skipReason: afterFirst.skip_reason,
    chunkStatuses: chunkRows.map((c) => c.status),
    chatIdRecorded: chunkRows.every((c) => c.chat_id === CHAT),
    mockSendCallsFirstAttempt: sendsAfterFirst,
    autoRetryAttempts: { reDispatchOutcome: again.outcome, reDispatchReasons: again.reasons, claimResult: claim === null ? "null" : "claimed", chunkRetryStatus: chunkRetry.status },
    mockSendCallsAutoRetry: autoRetrySends,
    pass: afterFirst.status === "failed" && /발송 결과 불명|확인 필요/.test(afterFirst.skip_reason ?? "")
      && chunkRows.every((c) => c.status === "delivery_unknown") && again.outcome === "blocked" && again.reasons.includes("delivery_unknown")
      && claim === null && autoRetrySends === 0 && chunkRetry.status === "delivery_unknown",
  };
  // 명시 확인(allowRedelivery) — 운영자 확인 뒤에만 새 세대로 발송.
  service.setTelegramMessageSenderForTests(async () => { sends += 1; return [960100 + sends]; });
  const forced = await service.dispatchStoredDisclosure(id, { trigger: "admin_resend", allowRedelivery: true });
  const afterForced = (await client.query("SELECT status, dispatch_generation FROM dart_disclosures WHERE id = $1", [id])).rows[0];
  report.scenarios.deliveryUnknown.manualConfirmedRedelivery = {
    outcome: forced.outcome, sendsTotal: sends, status: afterForced.status, generation: afterForced.dispatch_generation,
    pass: forced.outcome === "sent" && sends === 2 && afterForced.status === "sent" && afterForced.dispatch_generation === 1,
  };
  service.setTelegramMessageSenderForTests(null);
}

// ── 3. 부적격 건(보류·미래일·초대형·C-01·극단 신주·중복) → 발송 0건 ─────────────
{
  let sends = 0;
  service.setTelegramMessageSenderForTests(async () => { sends += 1; return [961000 + sends]; });
  const ineligibleCases = [
    { suffix: 31, code: "C01_SHARE_CANCELLATION_OVERPARSE", extra: { shareCancellation: { shares: 1_400_008_110_323, amount: 1000, scheduledDate: "2026-09-10", beforeShares: 354_687_734, postShares: 0 } } },
    { suffix: 32, code: "AMOUNT_SAFE_INTEGER_OVERFLOW", extra: { fundingAmount: 40_000_004_842_800_000 } },
    { suffix: 33, code: "FUTURE_EVENT_DATE", extra: { treasuryShare: { action: "acquire", stage: "decision", method: "직접취득", trustContract: false, trustee: null, shares: 100, amount: 1_000_000, effectiveDate: "2099-12-31" } } },
    { suffix: 34, code: "PENDING_REVIEW", extra: { verificationStatus: "pending_review" } },
    { suffix: 38, code: "EXTREME_SHARES", extra: { newShares: 1_005_000_000, dilutionRate: 891.43 } },
  ];
  const details = [];
  for (const item of ineligibleCases) {
    const receipt = receiptNo(item.suffix);
    const id = await insertRow({ receipt, extractedValue: extracted(receipt, item.extra) });
    const result = await service.dispatchStoredDisclosure(id, { trigger: "sweeper", recordFailureEvent: false });
    const row = (await client.query("SELECT status FROM dart_disclosures WHERE id = $1", [id])).rows[0];
    details.push({ code: item.code, outcome: result.outcome, reasons: result.reasons, status: row.status,
      pass: result.outcome === "blocked" && result.reasons.includes("HOLD_NOT_ELIGIBLE") && result.reasons.includes(item.code) && row.status === "quarantined" });
  }
  const identity = { exactIssuanceName: "제1회 무기명식 이권부 무보증 사모 전환사채" };
  const dup1 = receiptNo(35);
  const dup2 = receiptNo(36);
  await insertRow({ receipt: dup1, status: "sent", extractedValue: extracted(dup1, identity), corpCode: "00987902" });
  const dupId = await insertRow({ receipt: dup2, extractedValue: extracted(dup2, identity), corpCode: "00987902" });
  const dupResult = await service.dispatchStoredDisclosure(dupId, { trigger: "sweeper", recordFailureEvent: false });
  details.push({ code: "DUPLICATE_EVENT", outcome: dupResult.outcome, reasons: dupResult.reasons,
    pass: dupResult.outcome === "blocked" && dupResult.reasons.includes("HOLD_NOT_ELIGIBLE") && dupResult.reasons.includes("DUPLICATE_EVENT") });
  const verdict = eligibility.evaluateDisclosureEligibility({ receiptNo: receiptNo(37), category: "유상증자", corpCode: "00987903", extracted: extracted(receiptNo(37)) });
  const contractKey = eligibility.computeLogicalKey({ corpCode: "00987901", eventFamily: "유상증자", rceptDtOrEventDate: "2026-09-20", canonicalTrancheSignature: "x" });
  const idemKey = idempotency.computeLogicalKey({ corpCode: "00987901", eventFamily: "유상증자", rceptDate: "20260920", trancheSignature: "x" });
  report.scenarios.ineligible = {
    cases: details,
    mockSendCalls: sends,
    interfaceVerdict: verdict,
    interfaceShapeOk: Object.keys(verdict).sort().join(",") === "eligible,reasonCodes,statusBucket",
    unifiedContractKeyMatch: contractKey === idemKey,
    pass: sends === 0 && details.every((d) => d.pass) && verdict.eligible === true && verdict.statusBucket === "ELIGIBLE" && contractKey === idemKey,
  };
  service.setTelegramMessageSenderForTests(null);
}

// ── 4. 청크 중단 복구 → 이미 sent 청크 재발송 0건 ───────────────────────────────
{
  const receipt = receiptNo(4);
  const id = await insertRow({ receipt, status: "failed", extractedValue: extracted(receipt) });
  const sentTexts = [];
  service.setTelegramMessageSenderForTests(async (_chatId, text) => { sentTexts.push(text); return [962000 + sentTexts.length]; });
  const message = `${"가".repeat(3_000)}\n${"나".repeat(3_000)}\n${"다".repeat(3_000)}`;
  const chunks = telegram.messageChunks(service.sanitizeTelegramHtml(message));
  await client.query(
    `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id, attempts, message_type, chat_id, generation)
     VALUES ($1, $2, 0, 3, $3, 'sent', 962001, 1, 'disclosure', $4, 0)`, [id, receipt, chunks[0], CHAT]);
  await client.query(
    `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, attempts, message_type, chat_id, generation)
     VALUES ($1, $2, 1, 3, $3, 'failed', 1, 'disclosure', $4, 0)`, [id, receipt, chunks[1], CHAT]);
  const asserted = await service.assertDispatchable({ disclosureId: id, receiptNo: receipt, message, trigger: "sweeper",
    event: { receiptNo: receipt, sourceIdentifiers: null, corpName: "TrackD probe fixture 법인", title: "TrackD probe" } });
  const row = (await client.query("SELECT status FROM dart_disclosures WHERE id = $1", [id])).rows[0];
  const sentIndexes = (await client.query("SELECT chunk_index FROM dart_telegram_chunks WHERE disclosure_id = $1 AND status = 'sent' ORDER BY chunk_index", [id])).rows.map((r) => r.chunk_index);
  report.scenarios.chunkRecovery = {
    totalChunks: chunks.length, alreadySentIndex: 0, failedIndex: 1, missingIndex: 2,
    outcome: asserted.outcome, mockSendCalls: sentTexts.length,
    resentAlreadySentChunk: sentTexts.includes(chunks[0]) ? 1 : 0,
    sentChunks: sentTexts.map((text) => (text.includes("나나나") ? "chunk1" : text.includes("다다다") ? "chunk2" : "other")),
    sentIndexes, disclosureStatus: row.status,
    pass: sentTexts.length === 2 && !sentTexts.includes(chunks[0]) && row.status === "sent" && sentIndexes.join(",") === "0,1,2",
  };
  service.setTelegramMessageSenderForTests(null);

  // ── 5. 유일 제약 확인 ──
  const logicalKey = idempotency.logicalKeyForDisclosureRow({ receiptNo: receipt, reportDate: FIXTURE_DATE, category: "유상증자", corpCode: "00987901", extracted: extracted(receipt) });
  const uniqueProbe = await client.query(
    `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, attempts, message_type, chat_id, generation, logical_key)
     VALUES ($1, $2, 2, 3, '중복 논리 조각', 'sent', 1, 'disclosure', $3, 0, $4) ON CONFLICT DO NOTHING RETURNING id`,
    [id, receipt, CHAT, logicalKey]);
  report.scenarios.logicalChunkUnique = { logicalKey, duplicateInsertRows: uniqueProbe.rows.length, pass: /^[0-9a-f]{64}$/.test(logicalKey) && uniqueProbe.rows.length === 0 };
}

// ── 6. 선점 토큰 CAS ──
{
  const receipt = receiptNo(5);
  const id = await insertRow({ receipt, extractedValue: extracted(receipt) });
  const claim = await service.claimDisclosureForDeliveryDetailed(id, {});
  const second = await service.claimDisclosureForDeliveryDetailed(id, {});
  const stale = await service.markDisclosureSent(id, 940001, { attempts: 99, generation: 0 });
  const midStatus = (await client.query("SELECT status FROM dart_disclosures WHERE id = $1", [id])).rows[0].status;
  const ok = await service.markDisclosureSent(id, 940002, { attempts: claim.attempts, generation: claim.generation });
  const row = (await client.query("SELECT status, telegram_message_id FROM dart_disclosures WHERE id = $1", [id])).rows[0];
  report.scenarios.claimTokenCas = {
    firstClaim: claim ? { attempts: claim.attempts, generation: claim.generation } : null,
    secondClaim: second === null ? "null" : "claimed",
    staleMark: stale, midStatus, validMark: ok, finalStatus: row.status, messageId: row.telegram_message_id,
    pass: Boolean(claim) && claim.attempts === 1 && claim.generation === 0 && second === null && stale === false && midStatus === "sending" && ok === true && row.status === "sent" && row.telegram_message_id === 940002,
  };
}

report.network.fetchCallsDuringScenarios = fetchCalls;
report.network.fetchUrls = fetchUrls;
report.network.zeroNetwork = fetchCalls === 0;
report.allPassed = Object.values(report.scenarios).every((scenario) => scenario.pass === true) && report.network.zeroNetwork;

await cleanup();
await client.query("UPDATE dart_bot_settings SET chat_id = $1, updated_at = NOW() WHERE id = 1", [prevChat]);
await client.end();
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.error(`[probe] allPassed=${report.allPassed} fetchCalls=${fetchCalls} → ${outPath}`);
process.exit(report.allPassed ? 0 : 1);
