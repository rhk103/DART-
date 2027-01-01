/**
 * EXT-D-B02 · EXT-D-C01 · TD-10~TD-12 — 발송 전 의도 저장 실패 차단 + 전달 신원 결합 실측.
 * 모의 텔레그램 전송자(setTelegramMessageSenderForTests)만 사용 — 실 네트워크 호출 0.
 */
import pg from "/workspace/.tmp/d03_track_d_delta_work/D/node_modules/pg/lib/index.js";
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { createHash, randomUUID } from "node:crypto";
import { assertIsolatedDb, assertSyntheticCorpUnused } from "./db-target-guard.mjs";

const dist = "/workspace/.tmp/d03_track_d_delta_work/D/artifacts/api-server/dist";
const imp = (rel) => import(pathToFileURL(`${dist}/${rel}`).href);
const service = await imp("dart-bot/service.mjs");
const telegram = await imp("dart-bot/telegram.mjs");
const dispatchMod = await imp("dart-bot/disclosure-dispatch.mjs");
const idem = await imp("dart-bot/idempotency.mjs");
const runId = randomUUID().replaceAll("-", "");
const suffix = runId.slice(0, 4);
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 6 });
const guard = await assertIsolatedDb(pool, "delivery-safety-probe", runId);
const outPath = process.argv[2] ?? "/workspace/.tmp/d03_track_d_delta_work/db_logs/delivery-safety-probe.json";
const SYNTH_CORP = "99000950";
await assertSyntheticCorpUnused(pool, SYNTH_CORP);
const PREFIX = `29990101${suffix}`; // 12자 + 2자 seq = 14자 합성 접수번호
const fp = (s) => createHash("sha256").update(String(s)).digest("hex").slice(0, 16);
const CHAT_A = "delta-probe-chat-A";
const CHAT_B = "delta-probe-chat-B";

const prevSettings = (await pool.query("select chat_id from dart_bot_settings where id = 1")).rows[0]?.chat_id ?? null;
async function setChat(chatId) {
  await pool.query(`insert into dart_bot_settings (id, chat_id, updated_at) values (1, $1, now())
    on conflict (id) do update set chat_id = excluded.chat_id, updated_at = now()`, [chatId]);
}
await setChat(CHAT_A);
await dispatchMod.setTelegramDeliveryPolicy(false);

async function dropProbeObjects() {
  await pool.query("DROP TRIGGER IF EXISTS d03_probe_chunk_fail ON dart_telegram_chunks").catch(() => undefined);
  await pool.query("DROP FUNCTION IF EXISTS d03_probe_chunk_fail()").catch(() => undefined);
  await pool.query("DROP POLICY IF EXISTS d03_probe_hide ON dart_telegram_chunks").catch(() => undefined);
  await pool.query("ALTER TABLE dart_telegram_chunks NO FORCE ROW LEVEL SECURITY").catch(() => undefined);
  await pool.query("ALTER TABLE dart_telegram_chunks DISABLE ROW LEVEL SECURITY").catch(() => undefined);
}
async function cleanupFixtures() {
  await dropProbeObjects();
  await pool.query("DELETE FROM dart_telegram_chunks WHERE receipt_no LIKE '2999%' OR logical_key LIKE $1 OR chat_id LIKE 'delta-probe-chat-%'", [`${suffix}-%`]);
  await pool.query("DELETE FROM dart_events WHERE receipt_no LIKE '2999%'");
  await pool.query("DELETE FROM dart_disclosures WHERE receipt_no LIKE '2999%'");
}
await cleanupFixtures();

let senderCalls = 0;
let nextMessageId = 950000;
let senderMode = "ok";
service.setTelegramMessageSenderForTests(async () => {
  senderCalls += 1;
  if (senderMode === "slow") await new Promise((r) => setTimeout(r, 60));
  return [nextMessageId++];
});

async function createDisclosure(seq, overrides = {}) {
  const receiptNo = `${PREFIX}${String(seq).padStart(2, "0")}`;
  const stored = await service.storeDisclosureForDispatch({
    receiptNo,
    corpCode: SYNTH_CORP,
    receiptDate: "2027-01-01",
    reportDate: "2027-01-01",
    title: overrides.title ?? "주요사항보고서(전환사채권발행결정)",
    corpName: "합성 발송시험 법인",
    stockCode: "990950",
    filerName: "합성 발송시험 법인",
    reportUrl: `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${receiptNo}`,
    category: "전환사채",
    marketCap: 100_000_000_000,
    extracted: overrides.extracted ?? { receiptNo, corpName: "합성 발송시험 법인", category: "전환사채", bondKind: "CB", roundNo: 1 },
    summary: "합성 시험 요약",
    impactLevel: "normal",
    impactReasons: [],
  }, { keywords: ["전환사채"], messageHtml: overrides.messageHtml ?? "<b>합성 시험 본문</b>", source: "delta_delivery_safety_probe" });
  return { ...stored, receiptNo };
}

const results = {};
const rec = (name, pass, detail = {}) => { results[name] = { pass, ...detail }; };

// ── TD-11: 필수 논리키 누락 → 전송 0 ─────────────────────────────────────────
{
  senderCalls = 0; let code = null;
  try { await service.sendTrackedTelegramMessage({ chatId: CHAT_A, text: "논리키 누락 시험", receiptNo: `${PREFIX}90`, messageType: "disclosure", logicalKey: null }); }
  catch (e) { code = e?.code ?? e?.name; }
  rec("td11_missing_logical_key_zero_send", senderCalls === 0 && code === "PRE_SEND_PERSISTENCE_FAILED", { senderCalls, code });
  senderCalls = 0; let code2 = null;
  try { await service.sendTrackedTelegramMessage({ chatId: CHAT_A, text: "논리키 누락 시험 2", receiptNo: `${PREFIX}91`, messageType: "disclosure", logicalKey: "" }); }
  catch (e) { code2 = e?.code ?? e?.name; }
  rec("td11_empty_logical_key_zero_send", senderCalls === 0 && code2 === "PRE_SEND_PERSISTENCE_FAILED", { senderCalls, code: code2 });
}

// ── TD-10: 의도 행 선저장 실패 → 전송 0 (직접/공시 경로) ─────────────────────
{
  const d = await createDisclosure(1);
  const receiptNo = d.receiptNo;
  await pool.query(`CREATE OR REPLACE FUNCTION d03_probe_chunk_fail() RETURNS trigger AS $$
    BEGIN IF NEW.receipt_no = '${receiptNo}' THEN RAISE EXCEPTION 'probe intent insert failure'; END IF; RETURN NEW; END; $$ LANGUAGE plpgsql`);
  await pool.query("CREATE TRIGGER d03_probe_chunk_fail BEFORE INSERT ON dart_telegram_chunks FOR EACH ROW EXECUTE FUNCTION d03_probe_chunk_fail()");
  senderCalls = 0; let code = null;
  try { await service.sendTrackedTelegramMessage({ chatId: CHAT_A, text: "의도 저장 실패 시험", receiptNo, messageType: "disclosure", logicalKey: `${suffix}-td10-direct` }); }
  catch (e) { code = e?.code ?? e?.name; }
  const rows = (await pool.query("SELECT id FROM dart_telegram_chunks WHERE receipt_no = $1", [receiptNo])).rows.length;
  rec("td10_intent_insert_fail_direct_zero_send", senderCalls === 0 && code === "PRE_SEND_PERSISTENCE_FAILED" && rows === 0, { senderCalls, code, rows });

  senderCalls = 0; let dispatchError = null;
  try { await service.dispatchStoredDisclosure(d.id, { trigger: "probe" }); }
  catch (e) { dispatchError = e?.code ?? e?.name ?? "error"; }
  const after = (await pool.query("SELECT status, skip_reason FROM dart_disclosures WHERE id = $1", [d.id])).rows[0];
  const chunkRows = (await pool.query("SELECT id FROM dart_telegram_chunks WHERE receipt_no = $1", [receiptNo])).rows.length;
  rec("td10_intent_insert_fail_dispatch_zero_send", senderCalls === 0 && dispatchError === "PRE_SEND_PERSISTENCE_FAILED" && after.status === "failed" && chunkRows === 0, { senderCalls, dispatchError, status: after.status, chunkRows });
  await dropProbeObjects();
}

// ── TD-10/누락 복구 경로: 조각 0 sent, 조각 1 의도 저장 실패 → 전송 0 ────────
{
  const text = `${"가".repeat(3900)}\n${"나".repeat(3900)}`;
  const chunks = telegram.messageChunks(service.sanitizeTelegramHtml(text));
  const d = await createDisclosure(2, { messageHtml: text });
  const receiptNo = d.receiptNo;
  // 조각 0 은 이미 발송된 상태(전달 신원: chat A / disclosure / gen 0)
  await pool.query(
    `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status,
       telegram_message_id, attempts, message_type, chat_id, generation, logical_key, sent_at, updated_at)
     VALUES ($1, $2, 0, $3, $4, 'sent', 960001, 1, 'disclosure', $5, 0, $6, now(), now())`,
    [d.id, receiptNo, chunks.length, chunks[0], CHAT_A, idem.logicalKeyForDisclosureRow({ receiptNo, reportDate: "2027-01-01", title: "주요사항보고서(전환사채권발행결정)", category: "전환사채", corpCode: SYNTH_CORP, extracted: { bondKind: "CB", roundNo: 1 } })],
  );
  await pool.query(`CREATE OR REPLACE FUNCTION d03_probe_chunk_fail() RETURNS trigger AS $$
    BEGIN IF NEW.receipt_no = '${receiptNo}' THEN RAISE EXCEPTION 'probe missing chunk intent failure'; END IF; RETURN NEW; END; $$ LANGUAGE plpgsql`);
  await pool.query("CREATE TRIGGER d03_probe_chunk_fail BEFORE INSERT ON dart_telegram_chunks FOR EACH ROW EXECUTE FUNCTION d03_probe_chunk_fail()");
  senderCalls = 0;
  const asserted = await service.assertDispatchable({
    disclosureId: d.id, receiptNo, message: text, trigger: "probe_recovery",
    event: { receiptNo, sourceIdentifiers: null, corpName: "합성 발송시험 법인", title: "주요사항보고서(전환사채권발행결정)" },
  });
  rec("td10_missing_chunk_intent_fail_blocks_recovery", senderCalls === 0 && asserted.ok === false && asserted.outcome === "blocked" && (asserted.reasons ?? []).includes("chunk_persistence_failed"), { senderCalls, ok: asserted.ok, outcome: asserted.outcome, reasons: asserted.reasons });
  await dropProbeObjects();
}

// ── TD-11: 충돌이지만 기존 증거를 식별할 수 없음(삽입 무시됨·행 없음) → 전송 0 ──
{
  const receiptNo = `${PREFIX}30`;
  const logicalKey = `${suffix}-hidden-conflict`;
  // BEFORE INSERT 가 NULL 을 반환하면 ON CONFLICT 도 아니고 행도 생기지 않는다 — "충돌 뒤 증거 없음" 분기 재현.
  await pool.query(`CREATE OR REPLACE FUNCTION d03_probe_chunk_skip() RETURNS trigger AS $$
    BEGIN IF NEW.receipt_no = '${receiptNo}' THEN RETURN NULL; END IF; RETURN NEW; END; $$ LANGUAGE plpgsql`);
  await pool.query("CREATE TRIGGER d03_probe_chunk_skip BEFORE INSERT ON dart_telegram_chunks FOR EACH ROW EXECUTE FUNCTION d03_probe_chunk_skip()");
  senderCalls = 0; let code = null;
  try { await service.sendTrackedTelegramMessage({ chatId: CHAT_A, text: "충돌 증거 미확인 시험", receiptNo, messageType: "disclosure", logicalKey }); }
  catch (e) { code = e?.code ?? e?.name ?? null; }
  const rows = (await pool.query("SELECT id FROM dart_telegram_chunks WHERE receipt_no = $1", [receiptNo])).rows.length;
  await pool.query("DROP TRIGGER IF EXISTS d03_probe_chunk_skip ON dart_telegram_chunks").catch(() => undefined);
  await pool.query("DROP FUNCTION IF EXISTS d03_probe_chunk_skip()").catch(() => undefined);
  rec("td11_conflict_without_identifiable_evidence_zero_send", senderCalls === 0 && code === "PRE_SEND_PERSISTENCE_FAILED" && rows === 0, { senderCalls, code, rows });
}

// ── TD-12: 목적지·메시지 종류·세대·동시성·미상 chat_id ───────────────────────
{
  // (a) 목적지 A 의 sent 증거를 목적지 B 가 재사용하지 않는다
  senderCalls = 0;
  const logicalKey = `${suffix}-dest-identity`;
  const a = await service.sendTrackedTelegramMessage({ chatId: CHAT_A, text: "목적지 A 발송", receiptNo: `${PREFIX}40`, messageType: "disclosure", logicalKey });
  const callsAfterA = senderCalls;
  const b = await service.sendTrackedTelegramMessage({ chatId: CHAT_B, text: "목적지 B 발송", receiptNo: `${PREFIX}41`, messageType: "disclosure", logicalKey });
  const rows = (await pool.query(
    "SELECT chat_id, message_type, telegram_message_id, status, generation FROM dart_telegram_chunks WHERE logical_key = $1 ORDER BY id", [logicalKey])).rows;
  rec("td12_destination_evidence_not_reused",
    callsAfterA === 1 && senderCalls === 2 && a[0] !== b[0] && rows.length === 2
      && rows.some((r) => r.chat_id === CHAT_A && r.status === "sent")
      && rows.some((r) => r.chat_id === CHAT_B && r.status === "sent"),
    { callsAfterA, senderCallsTotal: senderCalls, rows: rows.map((r) => ({ chat: r.chat_id === CHAT_A ? "A" : r.chat_id === CHAT_B ? "B" : "other", type: r.message_type, gen: r.generation, status: r.status })) });

  // (b) 다른 메시지 종류의 sent 를 재사용하지 않는다
  senderCalls = 0;
  const dig = await service.sendTrackedTelegramMessage({ chatId: CHAT_B, text: "같은 논리키 다이제스트 종류", receiptNo: `${PREFIX}42`, messageType: "daily_digest", logicalKey });
  const typeRows = (await pool.query("SELECT message_type, chat_id, status FROM dart_telegram_chunks WHERE logical_key = $1 ORDER BY id", [logicalKey])).rows;
  rec("td12_message_type_evidence_not_mixed",
    senderCalls === 1 && dig[0] !== b[0] && typeRows.filter((r) => r.message_type === "daily_digest").length === 1,
    { senderCalls, rows: typeRows.map((r) => ({ type: r.message_type, status: r.status })) });

  // (c) 동일 전달 신원 동시 요청 10 → 모의 전송 1회
  senderCalls = 0; senderMode = "slow";
  const concKey = `${suffix}-concurrent`;
  const outcomes = await Promise.allSettled(Array.from({ length: 10 }, () =>
    service.sendTrackedTelegramMessage({ chatId: CHAT_A, text: "동시 동일 전달", receiptNo: `${PREFIX}43`, messageType: "disclosure", logicalKey: concKey })));
  senderMode = "ok";
  const okIds = new Set(outcomes.filter((o) => o.status === "fulfilled").map((o) => o.value[0]));
  const concRows = (await pool.query("SELECT status, telegram_message_id FROM dart_telegram_chunks WHERE logical_key = $1", [concKey])).rows;
  rec("td12_same_delivery_identity_concurrent_one_send",
    senderCalls === 1 && okIds.size === 1 && concRows.length === 1 && concRows[0].status === "sent",
    { senderCalls, fulfilled: outcomes.filter((o) => o.status === "fulfilled").length, rejected: outcomes.filter((o) => o.status === "rejected").length, distinctMessageIds: okIds.size, rows: concRows.length });

  // (d) 이전 chat_id 미상(NULL) 행은 현재 목적지로 확정하지 않는다
  const dLegacy = await createDisclosure(5);
  const legacy = (await pool.query(
    `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status,
       telegram_message_id, attempts, message_type, chat_id, generation, logical_key, updated_at)
     VALUES ($1, $2, 0, 1, '옛 미상 조각', 'failed', null, 1, 'disclosure', null, 0, null, now()) RETURNING id`,
    [dLegacy.id, dLegacy.receiptNo])).rows[0];
  senderCalls = 0; let legacyErr = null;
  try { await service.retryTelegramChunk(legacy.id); } catch (e) { legacyErr = e?.name ?? "error"; }
  const legacyRow = (await pool.query("SELECT status, attempts, chat_id FROM dart_telegram_chunks WHERE id = $1", [legacy.id])).rows[0];
  rec("td12_legacy_unknown_chat_not_assumed", senderCalls === 0 && legacyRow.status === "failed" && legacyRow.attempts === 1 && legacyRow.chat_id === null, { senderCalls, legacyErr, status: legacyRow.status, attempts: legacyRow.attempts });

  // (e) 새 세대 발송이 이전 세대 조각 상태를 바꾸지 않는다 + 이전 세대 정리 호출이 새 세대를 건드리지 않는다
  senderCalls = 0; senderMode = "ok";
  const dGen = await createDisclosure(6);
  await service.dispatchStoredDisclosure(dGen.id, { trigger: "probe_gen0" });
  const gen0Before = (await pool.query(
    "SELECT id, chunk_index, status, telegram_message_id, generation, chat_id FROM dart_telegram_chunks WHERE disclosure_id = $1 AND generation = 0 ORDER BY id", [dGen.id])).rows;
  const gen1Result = await service.dispatchStoredDisclosure(dGen.id, { trigger: "probe_gen1", allowRedelivery: true });
  const gen0After = (await pool.query(
    "SELECT id, chunk_index, status, telegram_message_id, generation, chat_id FROM dart_telegram_chunks WHERE disclosure_id = $1 AND generation = 0 ORDER BY id", [dGen.id])).rows;
  const gen1Before = (await pool.query(
    "SELECT id, status, telegram_message_id, generation FROM dart_telegram_chunks WHERE disclosure_id = $1 AND generation = 1 ORDER BY id", [dGen.id])).rows;
  await service.recoverStuckDispatches();
  const dGenAfter = (await pool.query("SELECT status, dispatch_generation FROM dart_disclosures WHERE id = $1", [dGen.id])).rows[0];
  const gen1After = (await pool.query(
    "SELECT id, status, telegram_message_id, generation FROM dart_telegram_chunks WHERE disclosure_id = $1 AND generation = 1 ORDER BY id", [dGen.id])).rows;
  rec("td12_generation_isolation",
    gen1Result.outcome === "sent" && JSON.stringify(gen0Before) === JSON.stringify(gen0After) && gen1Before.length > 0 && JSON.stringify(gen1Before) === JSON.stringify(gen1After) && dGenAfter.status === "sent" && Number(dGenAfter.dispatch_generation) === 1,
    { gen1Outcome: gen1Result.outcome, gen0RowsUnchanged: JSON.stringify(gen0Before) === JSON.stringify(gen0After), gen1RowsIntact: JSON.stringify(gen1Before) === JSON.stringify(gen1After), disclosureStatus: dGenAfter.status });
}

await cleanupFixtures();
service.setTelegramMessageSenderForTests(null);
await pool.query("UPDATE dart_bot_settings SET chat_id = $1, updated_at = now() WHERE id = 1", [prevSettings]).catch(() => undefined);

const passed = Object.values(results).every((r) => r.pass);
const report = {
  schema: "d03-track-d-delta-delivery-safety-probe-v1",
  runId, guard, executedAt: new Date().toISOString(),
  method: "mock telegram sender only (setTelegramMessageSenderForTests) — zero real network calls; isolated PG 18.7 copy",
  tests: results,
  total: Object.keys(results).length,
  passCount: Object.values(results).filter((r) => r.pass).length,
  allPassed: passed,
};
await pool.end();
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ allPassed: passed, passCount: report.passCount, total: report.total, tests: results }, null, 2));
process.exit(passed ? 0 : 1);
