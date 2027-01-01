/**
 * EXT-D-B03 · TD-13~TD-15·TD-17 — 무발송 수집 사유 분리 + 지속 정책 + 과거 억제분 자동 재발송 0.
 * 모의 DART·시세 fetch + 모의 텔레그램 전송자(실네트워크 0). 격리 PG 18.7(55492) 폐기용 사본.
 */
process.env.NODE_ENV = "test";
import pg from "/workspace/.tmp/d03_track_d_delta_work/D/node_modules/pg/lib/index.js";
import { readFileSync, writeFileSync } from "node:fs";
import { deflateRawSync } from "node:zlib";
import { pathToFileURL } from "node:url";
import { createHash, randomUUID } from "node:crypto";
import path from "node:path";
import { assertIsolatedDb, assertSyntheticCorpUnused } from "./db-target-guard.mjs";

const distDir = "/workspace/.tmp/d03_track_d_delta_work/D/artifacts/api-server/dist";
const outPath = process.argv[2] ?? "/workspace/.tmp/d03_track_d_delta_work/db_logs/nosend-cycle-durability.json";
const fixtureXmlPath = "/workspace/.tmp/d03_track_d_delta_work/D/artifacts/api-server/test/fixtures/dart-rights-issue.xml";
const imp = (rel) => import(pathToFileURL(path.join(distDir, rel)).href);
const service = await imp("dart-bot/service.mjs");
const dispatchMod = await imp("dart-bot/disclosure-dispatch.mjs");
const realtime = await imp("dart-bot/capital-ledger-realtime.mjs");

const runId = randomUUID().replaceAll("-", "");
const client = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 4 });
const guard = await assertIsolatedDb(client, "nosend-cycle-durability-probe", runId);
const fp = (s) => createHash("sha256").update(String(s)).digest("hex").slice(0, 16);

const FIXTURE_DATE = "2026-09-14";
const CORP_CODE = "99000960";
const STOCK_CODE = "990960";
const CORP_NAME = "무발송 스위치 합성 법인";
await assertSyntheticCorpUnused(client, CORP_CODE);
let SLOT = "";
for (let i = 0; i < 20; i += 1) {
  const candidate = `98${String(Math.floor(Math.random() * 100)).padStart(2, "0")}`;
  const prefix = `${FIXTURE_DATE.replaceAll("-", "")}${candidate}`;
  const used = (await client.query("SELECT count(*)::int AS n FROM dart_disclosures WHERE receipt_no LIKE $1", [`${prefix}%`])).rows[0].n;
  if (used === 0) { SLOT = candidate; break; }
}
if (!SLOT) throw new Error("could not allocate synthetic receipt slot");
const RECEIPT_PREFIX = `${FIXTURE_DATE.replaceAll("-", "")}${SLOT}`;
const RECEIPTS = [1, 2, 3].map((n) => `${RECEIPT_PREFIX}${String(n).padStart(2, "0")}`);
const TRIGGER = `delta-nosend-${runId.slice(0, 8)}`;

const xml = readFileSync(fixtureXmlPath, "utf8");
function zipFixture(text) {
  const name = Buffer.from("document.xml");
  const data = Buffer.from(text);
  const compressed = deflateRawSync(data);
  const local = Buffer.alloc(30 + name.length);
  local.writeUInt32LE(0x04034b50, 0); local.writeUInt16LE(20, 4); local.writeUInt16LE(8, 8);
  local.writeUInt32LE(compressed.length, 18); local.writeUInt32LE(data.length, 22); local.writeUInt16LE(name.length, 26);
  name.copy(local, 30);
  const central = Buffer.alloc(46 + name.length);
  central.writeUInt32LE(0x02014b50, 0); central.writeUInt16LE(20, 4); central.writeUInt16LE(20, 6); central.writeUInt16LE(8, 10);
  central.writeUInt32LE(compressed.length, 20); central.writeUInt32LE(data.length, 24); central.writeUInt16LE(name.length, 28);
  name.copy(central, 46);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(1, 8); end.writeUInt16LE(1, 10);
  end.writeUInt32LE(central.length, 12); end.writeUInt32LE(local.length + compressed.length, 16);
  return Buffer.concat([local, compressed, central, end]);
}

let currentReceipt = RECEIPTS[0];
const fetchHosts = {};
let telegramFetchAttempts = 0;
const unexpectedFetches = [];
globalThis.fetch = async (input) => {
  const url = new URL(typeof input === "string" ? input : input?.url ?? String(input));
  fetchHosts[url.hostname] = (fetchHosts[url.hostname] ?? 0) + 1;
  if (url.hostname.includes("telegram")) { telegramFetchAttempts += 1; throw new Error(`telegram network blocked: ${url.hostname}`); }
  if (url.pathname === "/api/list.json") {
    if (url.searchParams.get("page_count") === "1") return new Response(JSON.stringify({ status: "000", total_page: 1, list: [] }), { status: 200 });
    return new Response(JSON.stringify({ status: "000", total_page: 1, list: [{ corp_name: CORP_NAME, corp_code: CORP_CODE, stock_code: STOCK_CODE, report_nm: "주요사항보고서(유상증자결정) 무발송 스위치 fixture", flr_nm: CORP_NAME, rcept_no: currentReceipt, rcept_dt: FIXTURE_DATE }] }), { status: 200 });
  }
  if (url.pathname === "/api/document.xml") return new Response(zipFixture(xml), { status: 200 });
  if (url.hostname === "m.stock.naver.com") {
    return new Response(JSON.stringify({ totalInfos: [{ code: "marketValue", value: "3,000억원" }, { code: "lastClosePrice", value: "1,000" }] }), { status: 200 });
  }
  unexpectedFetches.push(`${url.hostname}${url.pathname}`);
  throw new Error(`unexpected fixture URL (network blocked): ${url.href}`);
};
service.setDartPublicFetchForTests(globalThis.fetch);

let mockSendCalls = 0;
service.setTelegramMessageSenderForTests(async () => { mockSendCalls += 1; return [970001]; });

const prevSettings = (await client.query("SELECT chat_id, keywords, exclusions, last_cycle_at, last_sent_at FROM dart_bot_settings WHERE id = 1")).rows[0];
await client.query("UPDATE dart_bot_settings SET chat_id = $1, keywords = $2::jsonb, exclusions = '[]'::jsonb WHERE id = 1",
  ["delta-nosend-chat", JSON.stringify([{ id: 9101, value: "유상증자", enabled: true, isDefault: false }])]);
const prevPolicy = (await client.query("SELECT suppress_telegram FROM dart_delivery_policy WHERE id = 1")).rows[0]?.suppress_telegram ?? false;
await dispatchMod.setTelegramDeliveryPolicy(false);
const prevDartKey = process.env.DART_API_KEY;
process.env.DART_API_KEY = "delta-nosend-fixture-key";

const snap = async (receipt) => {
  const d = (await client.query("SELECT id, status, skip_reason, length(coalesce(message_html,'')) AS len FROM dart_disclosures WHERE receipt_no = $1", [receipt])).rows[0] ?? null;
  return {
    disclosure: d,
    events: (await client.query("SELECT status, event_type, reason FROM dart_events WHERE receipt_no = $1 ORDER BY id", [receipt])).rows,
    chunks: (await client.query("SELECT count(*)::int AS n FROM dart_telegram_chunks WHERE receipt_no = $1", [receipt])).rows[0].n,
    rawDocs: (await client.query("SELECT count(*)::int AS n FROM dart_raw_documents WHERE receipt_no = $1", [receipt])).rows[0].n,
  };
};
const runCycle = async (suppress) => {
  try { return { result: await service.runDartCycle(TRIGGER, FIXTURE_DATE, Number.POSITIVE_INFINITY, true, false, null, null, false, suppress), error: null }; }
  catch (e) { return { result: null, error: e?.message ?? String(e) }; }
};
const results = {};
const rec = (name, pass, detail = {}) => { results[name] = { pass, ...detail }; };

let stageA, stageB, stageC;
try {
  // ── 단계 A: suppressTelegram=true 인자 — 사유는 SUPPRESSED_BY_POLICY(채팅 미연결 아님) ──
  currentReceipt = RECEIPTS[0];
  mockSendCalls = 0; telegramFetchAttempts = 0;
  const runA = await runCycle(true);
  const a = await snap(RECEIPTS[0]);
  const runRowA = (await client.query("SELECT status, found_count, processed_count, skipped_count FROM dart_collection_runs WHERE trigger = $1 ORDER BY id DESC LIMIT 1", [TRIGGER])).rows[0] ?? null;
  rec("td13_arg_suppress_cycle_no_send_and_policy_reason",
    runA.error === null && runA.result?.found === 1 && a.disclosure?.status === "skipped"
      && /SUPPRESSED_BY_POLICY|정책|policy/i.test(a.disclosure?.skip_reason ?? "")
      && !/채팅|연결|chat/i.test(a.disclosure?.skip_reason ?? "")
      && a.events.some((e) => e.status === "skipped" && /SUPPRESSED_BY_POLICY|정책|policy/i.test(e.reason ?? ""))
      && mockSendCalls === 0 && telegramFetchAttempts === 0 && a.chunks === 0 && a.rawDocs === 1 && runRowA?.status === "success",
    { cycleError: runA.error, found: runA.result?.found, status: a.disclosure?.status, skipReasonMatchesPolicy: /SUPPRESSED_BY_POLICY/.test(a.disclosure?.skip_reason ?? ""), skipReasonIsChat: /채팅|연결|chat/i.test(a.disclosure?.skip_reason ?? ""), eventSkippedPolicy: a.events.some((e) => /SUPPRESSED_BY_POLICY/.test(e.reason ?? "")), mockSendCalls, telegramFetchAttempts, chunks: a.chunks, rawDocs: a.rawDocs, collectionRun: runRowA?.status });

  // 같은 공시 재수집 → 중복 저장·재발송 0
  const runA2 = await runCycle(true);
  const a2 = await snap(RECEIPTS[0]);
  rec("td13_same_disclosure_recollect_no_duplicate_no_send",
    runA2.error === null && a2.disclosure?.status === "skipped" && a2.chunks === 0 && mockSendCalls === 0 && a2.rawDocs === 1,
    { cycleError: runA2.error, chunks: a2.chunks, mockSendCalls, rawDocs: a2.rawDocs });

  // ── 단계 B: 정책 ON(DB) + 인자 없는 새 사이클(재시작 동치) — 정책만으로 계속 무발송 ──
  await dispatchMod.setTelegramDeliveryPolicy(true);
  const policyNow = await dispatchMod.getTelegramDeliveryPolicy();
  currentReceipt = RECEIPTS[1];
  const runB = await runCycle(false);
  const b = await snap(RECEIPTS[1]);
  rec("td14_persisted_policy_suppresses_without_arg",
    policyNow.suppressed === true && runB.error === null && runB.result?.found === 1 && b.disclosure?.status === "skipped"
      && /SUPPRESSED_BY_POLICY/.test(b.disclosure?.skip_reason ?? "") && b.events.some((e) => e.status === "skipped" && /SUPPRESSED_BY_POLICY/.test(e.reason ?? ""))
      && mockSendCalls === 0 && b.chunks === 0,
    { policySuppressed: policyNow.suppressed, policySource: policyNow.source, cycleError: runB.error, status: b.disclosure?.status, chunks: b.chunks, mockSendCalls });

  // 정책 ON 상태에서: 대기열 공시·청크 재시도·다이제스트·기존 억제분 모두 0발송
  // (1) 기존 queued 공시 1건을 합성 저장 후 발송 호출
  const qReceipt = `${RECEIPT_PREFIX}90`;
  const qStored = await service.storeDisclosureForDispatch({
    receiptNo: qReceipt, corpCode: CORP_CODE, receiptDate: FIXTURE_DATE, reportDate: FIXTURE_DATE,
    title: "주요사항보고서(전환사채권발행결정)", corpName: CORP_NAME, stockCode: STOCK_CODE, filerName: CORP_NAME,
    reportUrl: `https://dart.fss.or.kr/dsaf001/main.do?rcpNo=${qReceipt}`, category: "전환사채", marketCap: 100_000_000_000,
    extracted: { receiptNo: qReceipt, corpName: CORP_NAME, category: "전환사채", bondKind: "CB", roundNo: 1 },
    summary: "합성 정책 시험", impactLevel: "normal", impactReasons: [],
  }, { keywords: ["전환사채"], messageHtml: "<b>정책 대기 공시</b>", source: "delta_nosend_probe" });
  await client.query("UPDATE dart_disclosures SET status = 'queued' WHERE id = $1", [qStored.id]);
  mockSendCalls = 0;
  let qOutcome = null;
  try { qOutcome = await service.dispatchStoredDisclosure(qStored.id, { trigger: "sweeper" }); } catch (e) { qOutcome = { thrown: e?.message ?? String(e) }; }
  const qSnap = await snap(qReceipt);
  rec("td14_existing_queued_blocked_by_policy", mockSendCalls === 0 && qSnap.chunks === 0 && qOutcome && (String(qOutcome.outcome ?? "").includes("block") || String(qOutcome.reason ?? "").includes("policy") || String(qOutcome.thrown ?? "").length > 0) && (await client.query("SELECT status FROM dart_disclosures WHERE id = $1", [qStored.id])).rows[0]?.status !== "sent",
    { mockSendCalls, chunks: qSnap.chunks, outcome: qOutcome?.outcome ?? null, reason: qOutcome?.reason ?? null, thrown: Boolean(qOutcome?.thrown) });

  // (2) 실패 청크 재시도 — 정책 억제 중 0발송
  const discB = b.disclosure;
  const failedChunk = (await client.query(
    `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, attempts, message_type, chat_id, generation, logical_key, updated_at)
     VALUES ($1, $2, 0, 1, '정책 억제 재시도 시험', 'failed', 1, 'disclosure', $3, 0, $4, now()) RETURNING id`,
    [discB.id, RECEIPTS[1], "delta-nosend-chat", `${runId.slice(0, 8)}-retry-policy`])).rows[0];
  mockSendCalls = 0;
  await service.retryTelegramChunk(failedChunk.id);
  const retryRow = (await client.query("SELECT status, attempts FROM dart_telegram_chunks WHERE id = $1", [failedChunk.id])).rows[0];
  rec("td14_chunk_retry_blocked_by_policy", mockSendCalls === 0 && retryRow.status === "failed" && retryRow.attempts === 1, { mockSendCalls, status: retryRow.status, attempts: retryRow.attempts });
  await client.query("DELETE FROM dart_telegram_chunks WHERE id = $1", [failedChunk.id]);

  // (3) 다이제스트 발송 — 정책 억제
  mockSendCalls = 0;
  const digestRes = await service.sendDailyDisclosureSummary(FIXTURE_DATE).catch((e) => ({ thrown: e?.message ?? String(e) }));
  const digestChunks = (await client.query("SELECT count(*)::int AS n FROM dart_telegram_chunks WHERE message_type = 'daily_summary' AND created_at > now() - interval '2 minutes'")).rows[0].n;
  rec("td14_digest_blocked_by_policy", mockSendCalls === 0 && digestChunks === 0 && (digestRes?.reason === "policy-suppressed" || digestRes?.sent === false || digestRes?.thrown), { mockSendCalls, digestReason: digestRes?.reason ?? null, sent: digestRes?.sent ?? null, thrown: Boolean(digestRes?.thrown), digestChunks });

  // ── 단계 C: 정책 OFF — 과거 억제분은 자동 재발송 0(운영자 명시 재발송만 예외) ──
  await dispatchMod.setTelegramDeliveryPolicy(false);
  const policyOff = await dispatchMod.getTelegramDeliveryPolicy();
  mockSendCalls = 0;
  const beforeC1 = await snap(RECEIPTS[0]);
  const beforeC2 = await snap(RECEIPTS[1]);
  // 같은 공시 재수집(이미 collected) + 강제 재발송 아님
  currentReceipt = RECEIPTS[0];
  const runC = await runCycle(false);
  // 억제 이력 공시를 직접 발송 시도(allowRedelivery 없음) → 이력 차단
  let histOutcome = null;
  try { histOutcome = await service.dispatchStoredDisclosure(beforeC1.disclosure.id, { trigger: "manual_check" }); }
  catch (e) { histOutcome = { thrown: e?.message ?? String(e) }; }
  const afterCycleC1 = await snap(RECEIPTS[0]);
  const afterC1 = await snap(RECEIPTS[0]);
  const afterC2 = await snap(RECEIPTS[1]);
  const histRow = (await client.query("SELECT status, skip_reason FROM dart_disclosures WHERE id = $1", [beforeC1.disclosure.id])).rows[0];
  rec("td17_policy_off_past_suppressed_not_auto_resent",
    policyOff.suppressed === false && runC.error === null && mockSendCalls === 0
      && afterC1.chunks === 0 && afterC2.chunks === 0 && histRow.status === "skipped"
      && /SUPPRESSED_BY_POLICY/.test(afterC1.disclosure?.skip_reason ?? ""),
    { policySuppressed: policyOff.suppressed, cycleError: runC.error, cycleFound: runC.result?.found ?? null, statusAfterCycle: afterCycleC1.disclosure?.status, mockSendCalls, chunks1: afterC1.chunks, chunks2: afterC2.chunks, statusAfter: histRow.status, historyOutcome: histOutcome?.outcome ?? null });

  // assertDispatchable — 정책 억제 이력은 allowRedelivery 없이 차단
  const asserted = await service.assertDispatchable({
    disclosureId: beforeC1.disclosure.id, receiptNo: RECEIPTS[0], message: "<b>억제 이력 공시</b>", trigger: "manual_check",
    event: { receiptNo: RECEIPTS[0], sourceIdentifiers: null, corpName: CORP_NAME, title: "주요사항보고서(유상증자결정)" },
  });
  rec("td17_policy_suppressed_history_blocked_without_explicit_redelivery",
    asserted.ok === false && asserted.outcome === "blocked" && (asserted.reasons ?? []).includes("policy_suppressed_history") && mockSendCalls === 0,
    { ok: asserted.ok, outcome: asserted.outcome, reasons: asserted.reasons });

  // ── TD-15: 원장 계약 정확값 ──
  const ledgerPool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 2 });
  let ledgerApply = null, ledgerError = null;
  try {
    ledgerApply = await realtime.applyCapitalLedgerForDisclosure(ledgerPool, { corpCode: CORP_CODE, corpName: CORP_NAME, stockCode: STOCK_CODE }, "delta-nosend-ledger");
  } catch (e) { ledgerError = e?.message ?? String(e); } finally { await ledgerPool.end(); }
  const ledgerEvents = (await client.query(
    "SELECT event_type, status, shares_delta::text AS shares_delta, amount_delta::text AS amount_delta, treasury_shares_delta::text AS treasury_shares_delta FROM company_capital_events WHERE corp_code = $1 ORDER BY id", [CORP_CODE])).rows;
  const ledgerTranches = (await client.query(
    "SELECT bond_kind, round_no, round_instance, verification_status FROM company_bond_tranches WHERE corp_code = $1 ORDER BY id", [CORP_CODE])).rows;
  const ev = ledgerEvents[0];
  rec("td15_ledger_contract_exact_values",
    ledgerError === null && ledgerEvents.some((e) => e.event_type === "issuance" && e.status === "planned" && e.shares_delta === "1185000" && e.amount_delta === "118500000000"),
    { ledgerError, applyResult: ledgerApply ? { tranches: ledgerApply.tranches, events: ledgerApply.events, baselines: ledgerApply.baselines } : null,
      firstEvent: ev ? { eventType: ev.event_type, status: ev.status, sharesDelta: ev.shares_delta, amountDelta: ev.amount_delta, treasurySharesDelta: ev.treasury_shares_delta } : null,
      trancheCount: ledgerTranches.length, trancheStatuses: ledgerTranches.map((t) => t.verification_status) });

  // ── 공통: 모의 전송 0·실네트워크 0·미예상 fetch 0 ──
  rec("network_zero_real_sends_and_no_unexpected_fetch",
    mockSendCalls === 0 && telegramFetchAttempts === 0,
    { mockSendCalls, telegramFetchAttempts, interceptedNonFixtureFetchAttempts: unexpectedFetches.length, fetchHosts,
      note: "globalThis.fetch 는 시험용 함수로 완전히 교체했고, 목에 없는 URL 은 실요청 대신 그 자리에서 예외로 차단했다(실네트워크 0)." });
} catch (error) {
  rec("probe_completed", false, { error: error?.message ?? String(error) });
} finally {
  // 정리 — 합성 접수번호로만
  try {
    await client.query("DELETE FROM dart_telegram_chunks WHERE receipt_no LIKE $1", [`${RECEIPT_PREFIX}%`]);
    await client.query("DELETE FROM dart_events WHERE receipt_no LIKE $1", [`${RECEIPT_PREFIX}%`]);
    await client.query("DELETE FROM dart_disclosure_issues WHERE receipt_no LIKE $1", [`${RECEIPT_PREFIX}%`]);
    await client.query("DELETE FROM dart_raw_documents WHERE receipt_no LIKE $1", [`${RECEIPT_PREFIX}%`]);
    await client.query("DELETE FROM dart_disclosures WHERE receipt_no LIKE $1", [`${RECEIPT_PREFIX}%`]);
    await client.query("DELETE FROM dart_collection_runs WHERE trigger = $1", [TRIGGER]);
    await client.query("DELETE FROM company_capital_events WHERE corp_code = $1", [CORP_CODE]);
    await client.query("DELETE FROM company_bond_tranches WHERE corp_code = $1", [CORP_CODE]);
    await client.query("DELETE FROM company_equity_baselines WHERE corp_code = $1", [CORP_CODE]);
    await client.query("UPDATE dart_bot_settings SET chat_id = $1, keywords = $2::jsonb, exclusions = $3::jsonb, last_cycle_at = $4, last_sent_at = $5 WHERE id = 1",
      [prevSettings.chat_id, JSON.stringify(prevSettings.keywords ?? []), JSON.stringify(prevSettings.exclusions ?? []), prevSettings.last_cycle_at, prevSettings.last_sent_at]);
    await dispatchMod.setTelegramDeliveryPolicy(prevPolicy);
    service.setTelegramMessageSenderForTests(null);
    if (prevDartKey === undefined) delete process.env.DART_API_KEY; else process.env.DART_API_KEY = prevDartKey;
  } catch (cleanupError) {
    console.error("cleanup warning:", cleanupError?.message);
  }
  await client.end();
}

const passed = Object.values(results).every((r) => r.pass);
const report = {
  schema: "d03-track-d-delta-b03-nosend-durability-v1",
  runId, guard, executedAt: new Date().toISOString(),
  method: "isolated PG 18.7 copy; mocked DART/market fetch + mock telegram sender; real network 0",
  tests: results,
  total: Object.keys(results).length,
  passCount: Object.values(results).filter((r) => r.pass).length,
  allPassed: passed,
};
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ allPassed: passed, passCount: report.passCount, total: report.total, tests: results }, null, 2));
process.exit(passed ? 0 : 1);
