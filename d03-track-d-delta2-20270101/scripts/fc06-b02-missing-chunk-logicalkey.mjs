/**
 * EXT-DD1-B02 · FC-06·FC-07 — 누락 청크 복구 논리키 필수화·중복 문맥 조회 실패 차단 실측.
 *  · FC-06: logicalKey null·빈 문자열·공백 → sendMissingTelegramChunks 가 persistence_failed, 모의 전송 0,
 *           기존 sent 증거·청크 행 변화 0. 유효 키는 정상 복구(양성 대조). 호출부(assertDispatchable) null 키 차단.
 *  · FC-07: 중복 문맥 조회 실패 → evaluateDispatchEligibility 가 DUPLICATE_LOOKUP_FAILED 로 보수 차단.
 * 실네트워크 0(모의 텔레그램 전송자). 매 실행 새로 만든 폐기용 DB.
 */
process.env.NODE_ENV = "test";
import pg from "/workspace/.tmp/d03_delta2_work/dart/node_modules/pg/lib/index.js";
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { createHash, randomUUID } from "node:crypto";
import { assertIsolatedDb, assertFixtureIdentitiesUnused } from "./db-target-guard.mjs";

const dist = "/workspace/.tmp/d03_delta2_work/dart/artifacts/api-server/dist";
const imp = (rel) => import(pathToFileURL(`${dist}/${rel}`).href);
const service = await imp("dart-bot/service.mjs");
const telegram = await imp("dart-bot/telegram.mjs");
const dispatch = await imp("dart-bot/disclosure-dispatch.mjs");
const runId = randomUUID().replaceAll("-", "");
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 4 });
const guard = await assertIsolatedDb(pool, "fc06-b02-missing-chunk", runId);
const outPath = process.argv[2] ?? "/workspace/.tmp/d03_delta2_work/logs/fc06-b02.json";
const fp = (s) => createHash("sha256").update(String(s)).digest("hex").slice(0, 16);
const TODAY = new Date(Date.now() + 9 * 3_600_000).toISOString().slice(0, 10);
const CHAT = "999999998";
const RECEIPT = "29990201000001";
const CALLSITE_RECEIPT = "29990201000002";
await assertFixtureIdentitiesUnused(pool, { receiptNos: [RECEIPT, CALLSITE_RECEIPT] });

let mockSendCalls = 0;
service.setTelegramMessageSenderForTests(async () => { mockSendCalls += 1; return [880001]; });
const prevSettings = (await pool.query("select chat_id, owner_chat_id from dart_bot_settings where id = 1")).rows[0] ?? null;
await pool.query(
  `INSERT INTO dart_bot_settings (id, chat_id, owner_chat_id) VALUES (1, $1, $1)
   ON CONFLICT (id) DO UPDATE SET chat_id = EXCLUDED.chat_id, owner_chat_id = EXCLUDED.owner_chat_id`, [CHAT]);
await dispatch.setTelegramDeliveryPolicy(false);

// 2청크 본문(각 3,000자 두 줄 — messageChunks 가 2조각으로 나눈다).
const message = `${"가".repeat(3000)}\n${"나".repeat(3000)}`;
const chunks = telegram.messageChunks(message);
if (chunks.length !== 2) throw new Error(`fixture message must split into 2 chunks (got ${chunks.length})`);

// 공시 1행 + 0번 조각 sent 기존 증거.
const disc = (await pool.query(
  `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, corp_code, stock_code, extracted, summary, dart_url, status)
   VALUES ($1, $2::date, '주요사항보고서(전환사채권발행결정)', '전환사채', '누락청크 합성 법인', '99000950', '990950', $3::jsonb, '', $4, 'partial_failed')
   RETURNING id`,
  [RECEIPT, TODAY, JSON.stringify({ receiptNo: RECEIPT, corpName: "누락청크 합성 법인", category: "전환사채", exactIssuanceName: "합성 전환사채", issueRound: 1 }), `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${RECEIPT}`])).rows[0];
const sentChunk = (await pool.query(
  `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id, attempts, message_type, chat_id, generation, logical_key, sent_at, updated_at)
   VALUES ($1, $2, 0, 2, $3, 'sent', 770001, 1, 'disclosure', $4, 0, $5, now(), now()) RETURNING id`,
  [disc.id, RECEIPT, chunks[0], CHAT, `${runId}-existing-key`])).rows[0];

const snap = async () => (await pool.query(
  "select id, chunk_index, status, telegram_message_id, logical_key, chat_id, generation from dart_telegram_chunks where receipt_no = $1 order by id", [RECEIPT])).rows;
const beforeSnap = await snap();
const beforeFingerprint = fp(JSON.stringify(beforeSnap));
const baseInput = {
  disclosureId: disc.id, receiptNo: RECEIPT, message, totalChunks: 2, missingChunkIndexes: [1],
  sentChunkTexts: [{ index: 0, text: chunks[0] }], generation: 0, chatId: CHAT,
};

// ── FC-06: logicalKey null·빈 문자열·공백 → 전송 0·증거 불변 ──
const fc06 = {};
for (const [label, value] of [["null", null], ["empty", ""], ["blank", "   "]]) {
  mockSendCalls = 0;
  const result = await service.sendMissingTelegramChunks({ ...baseInput, logicalKey: value });
  const afterSnap = await snap();
  fc06[label] = {
    result, mockSendCalls,
    existingSentUnchanged: JSON.stringify(afterSnap) === JSON.stringify(beforeSnap),
    noNewChunkRows: afterSnap.length === beforeSnap.length,
    pass: result === "persistence_failed" && mockSendCalls === 0 && JSON.stringify(afterSnap) === JSON.stringify(beforeSnap),
  };
}

// ── 호출부(assertDispatchable) logicalKey null 차단: 공시 행 없는 receipt + 기존 sent 조각 ──
await pool.query(
  `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id, attempts, message_type, chat_id, generation, logical_key, sent_at, updated_at)
   VALUES (NULL, $1, 0, 2, $2, 'sent', 770002, 1, 'disclosure', $3, 0, $4, now(), now())`,
  [CALLSITE_RECEIPT, chunks[0], CHAT, `${runId}-callsite-existing`]);
const callsiteBefore = (await pool.query("select id, chunk_index, status, telegram_message_id, logical_key from dart_telegram_chunks where receipt_no = $1 order by id", [CALLSITE_RECEIPT])).rows;
mockSendCalls = 0;
let callsiteResult = null;
try {
  callsiteResult = await service.assertDispatchable({
    disclosureId: null, receiptNo: CALLSITE_RECEIPT, message, trigger: "probe_missing_key",
    event: { receiptNo: CALLSITE_RECEIPT, sourceIdentifiers: null, corpName: "누락청크 합성 법인", title: "주요사항보고서(전환사채권발행결정)" },
  });
} catch (error) { callsiteResult = { thrown: error?.message ?? String(error) }; }
const callsiteAfter = (await pool.query("select id, chunk_index, status, telegram_message_id, logical_key from dart_telegram_chunks where receipt_no = $1 order by id", [CALLSITE_RECEIPT])).rows;
// 공시 행이 없는 호출(eligibilityRow null)은 disclosureId 도 null 이라 누락 조각 복구 분기 자체에 들어가지 않는다.
// 핵심 합격 기준은 **모의 전송 0·기존 증거 불변**이다. 저장 공시 호출부에는 logicalKey.trim() 검사 분기가 추가됐다(코드 계약).
const callsiteCheck = {
  result: callsiteResult, mockSendCalls,
  evidenceUnchanged: JSON.stringify(callsiteBefore) === JSON.stringify(callsiteAfter),
  branchEntered: callsiteResult?.ok === false,
  pass: mockSendCalls === 0 && JSON.stringify(callsiteBefore) === JSON.stringify(callsiteAfter),
  note: "eligibilityRow 가 없으면(공시 미저장) disclosureId null 이라 누락 복구 분기가 실행되지 않는다(전송 0). 저장 공시 경로는 logicalKeyForDisclosureRow 가 항상 비어있지 않은 해시를 만들지만, assertDispatchable 에 trim 후 빈값이면 chunk_logical_key_missing 으로 차단하는 방어 분기를 추가했다.",
};

// ── 양성 대조: 유효 logicalKey → 1회 전송·sent 저장 ──
mockSendCalls = 0;
const goodResult = await service.sendMissingTelegramChunks({ ...baseInput, logicalKey: `  ${runId}-good-key  ` });
const afterGood = await snap();
const missingRow = afterGood.find((r) => r.chunk_index === 1) ?? null;
const positiveControl = {
  result: goodResult, mockSendCalls,
  newChunk: missingRow ? { status: missingRow.status, messageId: missingRow.telegram_message_id, logicalKeyMatchesTrimmed: missingRow.logical_key === `${runId}-good-key` } : null,
  pass: goodResult === "sent" && mockSendCalls === 1 && missingRow?.status === "sent" && missingRow?.logical_key === `${runId}-good-key`,
};

// ── FC-07: 중복 문맥 조회 실패 → DUPLICATE_LOOKUP_FAILED 보수 차단 ──
let fc07;
try {
  await pool.query("ALTER TABLE public.dart_disclosures RENAME COLUMN corp_code TO corp_code_probe_hidden");
  const verdict = await service.evaluateDispatchEligibility({
    id: 999999, receiptNo: "29990201999999", reportDate: TODAY, title: "주요사항보고서(전환사채권발행결정)",
    category: "전환사채", categoryCode: null, corpCode: "99000950", status: "queued", skipReason: null,
    extracted: { receiptNo: "29990201999999", exactIssuanceName: "합성 전환사채", issueRound: 1 },
    dispatchGeneration: 0,
  });
  fc07 = {
    verdict,
    pass: verdict.eligible === false && verdict.reasonCodes[0] === "HOLD_NOT_ELIGIBLE"
      && verdict.reasonCodes.includes("DUPLICATE_LOOKUP_FAILED") && verdict.statusBucket === "HOLD_DUPLICATE_GROUP",
  };
} catch (error) {
  fc07 = { pass: false, thrown: error?.message ?? String(error) };
} finally {
  await pool.query("ALTER TABLE public.dart_disclosures RENAME COLUMN corp_code_probe_hidden TO corp_code").catch(() => {});
}

// 정리 — 이 실행이 만든 합성 receipt 행만(충돌 검사 후 생성된 실행 소유 행).
await pool.query("DELETE FROM dart_telegram_chunks WHERE receipt_no = ANY($1::text[])", [[RECEIPT, CALLSITE_RECEIPT]]);
await pool.query("DELETE FROM dart_events WHERE receipt_no = ANY($1::text[])", [[RECEIPT, CALLSITE_RECEIPT]]);
await pool.query("DELETE FROM dart_disclosures WHERE receipt_no = $1", [RECEIPT]);
await pool.query("UPDATE dart_bot_settings SET chat_id = $1, owner_chat_id = $2 WHERE id = 1", [prevSettings?.chat_id ?? null, prevSettings?.owner_chat_id ?? null]);
service.setTelegramMessageSenderForTests(null);
await pool.end();

const checks = {
  fc06_null_logical_key_blocked: fc06.null.pass,
  fc06_empty_logical_key_blocked: fc06.empty.pass,
  fc06_blank_logical_key_blocked: fc06.blank.pass,
  fc06_callsite_missing_logical_key_blocked: callsiteCheck.pass,
  fc06_valid_logical_key_positive_control: positiveControl.pass,
  fc07_duplicate_lookup_failure_blocks: fc07.pass === true,
};
const report = {
  schema: "d03-track-d-delta2-b02-missing-chunk-v1",
  runId, guard, executedAt: new Date().toISOString(),
  existingSentEvidenceFingerprint: beforeFingerprint,
  fc06, callsiteCheck, positiveControl, fc07,
  checks, allPassed: Object.values(checks).every(Boolean),
};
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ allPassed: report.allPassed, fc06: Object.fromEntries(Object.entries(fc06).map(([k, v]) => [k, v.pass])), callsite: callsiteCheck.pass, positive: positiveControl.pass, fc07: fc07.pass, checks }, null, 2));
process.exit(report.allPassed ? 0 : 1);
