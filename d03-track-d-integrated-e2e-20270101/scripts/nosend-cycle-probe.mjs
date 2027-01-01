/**
 * D-03 v8.56 Track D 통합 — 제한 실가동(무발송 ON, suppressTelegram=true) 전체 사이클 시험.
 * 격리 PG 18.7(55491) 사본 + 모의 DART·시세 fetch + 모의 텔레그램 전송자(호출 0 기대).
 *
 * NODE_ENV=test 로 사이클을 완주한다(외부 시세 소스의 백오프 재시도를 차단 — 기존 수집 사이클 회귀 시험과 같은 방식).
 * 사이클의 자본 원장 반영 호출은 test 환경에서 생략되므로, 저장된 같은 공시에 대해
 * `applyCapitalLedgerForDisclosure` 를 직접 호출해 원장 반영 경로가 정상 동작함을 확인한다.
 */
process.env.NODE_ENV = "test";
import pg from "/workspace/.tmp/d03_track_d_work/D/node_modules/pg/lib/index.js";
import { readFileSync, writeFileSync } from "node:fs";
import { deflateRawSync } from "node:zlib";
import { pathToFileURL } from "node:url";
import path from "node:path";

const distDir = process.argv[2] ?? "/workspace/.tmp/d03_track_d_work/D/artifacts/api-server/dist";
const outPath = process.argv[3] ?? "/workspace/.tmp/d03_track_d_work/db_logs/12-nosend-cycle-result.json";
const fixtureXmlPath = process.argv[4] ?? "/workspace/.tmp/d03_track_d_work/D/artifacts/api-server/test/fixtures/dart-rights-issue.xml";
const imp = (rel) => import(pathToFileURL(path.join(distDir, rel)).href);
const service = await imp("dart-bot/service.mjs");
const realtime = await imp("dart-bot/capital-ledger-realtime.mjs");

const __origSetTimeout = globalThis.setTimeout;
globalThis.setTimeout = (fn, ms, ...args) => { if (Number(ms) >= 5000 && process.env.PROBE_DEBUG_FETCH === "1") console.error("[timer]", ms, new Error().stack.split("\n").slice(2,4).join(" | ")); return __origSetTimeout(fn, ms, ...args); };
__origSetTimeout(() => { console.error("[nosend] HARD_TIMEOUT handles=", process._getActiveHandles().map(h => h.constructor?.name + ":" + (h._idleTimeout ?? "")).join(",")); process.exit(3); }, Number(process.env.PROBE_HARD_TIMEOUT_MS ?? 60000));
const client = new pg.Client({ connectionString: process.env.DATABASE_URL });
await client.connect();

const FIXTURE_DATE = "2026-09-14";
const SLOT = `97${String(process.pid).slice(-2).padStart(2, "0")}${String(Math.floor(Math.random() * 10))}`;
const RECEIPT_PREFIX = `${FIXTURE_DATE.replaceAll("-", "")}${SLOT}`;
const RECEIPT = `${RECEIPT_PREFIX}01`;
const CORP_CODE = "00987999";
const STOCK_CODE = "654399";
const CORP_NAME = "무발송 스위치 fixture 법인";
const TRIGGER = `track-d-nosend-${process.pid}`;

const preExisting = (await client.query("SELECT count(*)::int AS n FROM dart_disclosures WHERE receipt_no LIKE $1", [`${RECEIPT_PREFIX}%`]));
if (preExisting.rows[0].n !== 0) throw new Error(`fixture receipt prefix collides with existing rows: ${RECEIPT_PREFIX}`);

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

const fetchHosts = {};
let telegramFetchAttempts = 0;
const unexpectedFetches = [];
globalThis.fetch = async (input) => {
  const url = new URL(typeof input === "string" ? input : input?.url ?? String(input));
  fetchHosts[url.hostname] = (fetchHosts[url.hostname] ?? 0) + 1;
  if (process.env.PROBE_DEBUG_FETCH === "1") console.error("[fetch]", url.hostname + url.pathname);
  if (url.hostname.includes("telegram")) { telegramFetchAttempts += 1; throw new Error(`telegram network blocked: ${url.hostname}`); }
  if (url.pathname === "/api/list.json") {
    if (url.searchParams.get("page_count") === "1") return new Response(JSON.stringify({ status: "000", total_page: 1, list: [] }), { status: 200 });
    return new Response(JSON.stringify({ status: "000", total_page: 1, list: [{ corp_name: CORP_NAME, corp_code: CORP_CODE, stock_code: STOCK_CODE, report_nm: "주요사항보고서(유상증자결정) 무발송 스위치 fixture", flr_nm: CORP_NAME, rcept_no: RECEIPT, rcept_dt: FIXTURE_DATE }] }), { status: 200 });
  }
  if (url.pathname === "/api/document.xml") return new Response(zipFixture(xml), { status: 200 });
  if (url.hostname === "m.stock.naver.com") {
    return new Response(JSON.stringify({ totalInfos: [{ code: "marketValue", value: "3,000억원" }, { code: "lastClosePrice", value: "1,000" }] }), { status: 200 });
  }
  unexpectedFetches.push(`${url.hostname}${url.pathname}`);
  throw new Error(`unexpected fixture URL (network blocked): ${url.href}`);
};

// DART 공개 뷰어(dart.fss.or.kr)는 운영 코드가 node:https 직접 소켓으로 나간다 — 테스트 심으로 fetch 목으로 돌린다(실네트워크 0).
service.setDartPublicFetchForTests(globalThis.fetch);

let mockSendCalls = 0;
service.setTelegramMessageSenderForTests(async () => { mockSendCalls += 1; return [970001]; });

const prevSettings = (await client.query("SELECT chat_id, keywords, exclusions, last_cycle_at, last_sent_at FROM dart_bot_settings WHERE id = 1")).rows[0];
// 채팅이 '설정된' 상태로 둔다 — 무발송 스위치(suppressTelegram)가 실제로 발송을 막는지 강하게 확인.
await client.query("UPDATE dart_bot_settings SET chat_id = $1, keywords = $2::jsonb, exclusions = '[]'::jsonb WHERE id = 1",
  ["track-d-nosend-chat", JSON.stringify([{ id: 9101, value: "유상증자", enabled: true, isDefault: false }])]);
const prevDartKey = process.env.DART_API_KEY;
process.env.DART_API_KEY = "track-d-nosend-fixture-key";

const snapshotCounts = async () => ({
  disclosures: (await client.query("SELECT count(*)::int AS n FROM dart_disclosures WHERE receipt_no = $1", [RECEIPT])).rows[0].n,
  events: (await client.query("SELECT count(*)::int AS n FROM dart_events WHERE receipt_no = $1", [RECEIPT])).rows[0].n,
  chunks: (await client.query("SELECT count(*)::int AS n FROM dart_telegram_chunks WHERE receipt_no = $1", [RECEIPT])).rows[0].n,
  rawDocs: (await client.query("SELECT count(*)::int AS n FROM dart_raw_documents WHERE receipt_no = $1", [RECEIPT])).rows[0].n,
  collectionRuns: (await client.query("SELECT count(*)::int AS n FROM dart_collection_runs WHERE trigger = $1", [TRIGGER])).rows[0].n,
  corpTranches: (await client.query("SELECT count(*)::int AS n FROM company_bond_tranches WHERE corp_code = $1", [CORP_CODE])).rows[0].n,
  corpEvents: (await client.query("SELECT count(*)::int AS n FROM company_capital_events WHERE corp_code = $1", [CORP_CODE])).rows[0].n,
  corpBaselines: (await client.query("SELECT count(*)::int AS n FROM company_equity_baselines WHERE corp_code = $1", [CORP_CODE])).rows[0].n,
});
const before = await snapshotCounts();

const startedAt = Date.now();
console.error("[nosend] cycle start");
let cycleResult = null;
let cycleError = null;
try {
  // reason, targetDate, maxReports, persistResults, randomize, retryOf, existingCollectionRunId, forceResend, suppressTelegram
  cycleResult = await service.runDartCycle(TRIGGER, FIXTURE_DATE, Number.POSITIVE_INFINITY, true, false, null, null, false, true);
} catch (error) {
  cycleError = error?.message ?? String(error);
}
console.error("[nosend] cycle returned");
const elapsedMs = Date.now() - startedAt;
const after = await snapshotCounts();

const disclosure = (await client.query(`
  select id, status, skip_reason, length(coalesce(message_html, '')) as message_len, parser_version,
         extracted ? 'newShares' as has_new_shares
    from dart_disclosures where receipt_no = $1`, [RECEIPT])).rows[0] ?? null;
const events = (await client.query("SELECT status, event_type, reason FROM dart_events WHERE receipt_no = $1 ORDER BY id", [RECEIPT])).rows;
const run = (await client.query(`
  select status, found_count, processed_count, skipped_count, excluded_count, failed_count, error_code
    from dart_collection_runs where trigger = $1 order by id desc limit 1`, [TRIGGER])).rows[0] ?? null;

// 사이클 저장 뒤 원장 반영 경로(운영 사이클이 test 환경에서 건너뛰는 같은 호출)를 직접 실행.
let ledgerApply = null;
let ledgerError = null;
if (disclosure) {
  try {
    const ledgerPool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 2 });
    try {
      const res = await realtime.applyCapitalLedgerForDisclosure(
        ledgerPool,
        { corpCode: CORP_CODE, corpName: CORP_NAME, stockCode: STOCK_CODE },
        "track-d-nosend-ledger",
      );
      ledgerApply = res ? { ...res } : null;
    } finally {
      await ledgerPool.end();
    }
  } catch (error) {
    ledgerError = error?.message ?? String(error);
  }
}
const afterLedger = await snapshotCounts();
const ledgerRows = {
  tranches: (await client.query("SELECT bond_kind, round_no, round_instance, verification_status FROM company_bond_tranches WHERE corp_code = $1 ORDER BY id", [CORP_CODE])).rows,
  events: (await client.query("SELECT event_type, status, shares_delta::text as shares_delta, amount_delta::text as amount_delta FROM company_capital_events WHERE corp_code = $1 ORDER BY id", [CORP_CODE])).rows,
};

const report = {
  schema: "d03-track-d-nosend-cycle-probe-v1",
  executedAt: new Date().toISOString(),
  switch: { name: "suppressTelegram", value: true, chatIdConfigured: true, env: "test" },
  cycle: { result: cycleResult, error: cycleError, elapsedMs },
  stores: { before, after, afterLedgerApply: afterLedger },
  disclosure: disclosure ? { status: disclosure.status, skipReason: disclosure.skip_reason, messageLen: disclosure.message_len, hasNewShares: disclosure.has_new_shares } : null,
  events,
  collectionRun: run,
  ledger: { applyResult: ledgerApply, error: ledgerError, tranchesDelta: afterLedger.corpTranches - after.corpTranches, eventsDelta: afterLedger.corpEvents - after.corpEvents, baselinesDelta: afterLedger.corpBaselines - after.corpBaselines, rows: ledgerRows },
  network: { mockSendCalls, telegramFetchAttempts, fetchHosts, unexpectedFetches },
  checks: {
    cycleNoError: cycleError === null,
    foundOne: cycleResult?.found === 1,
    storedDisclosure: after.disclosures === 1 && Boolean(disclosure?.message_len > 0),
    consumptionRecordEvent: events.length >= 1 && events.some((e) => e.status === "skipped" && /채팅|연결|chat/i.test(e.reason ?? "")),
    collectionRunSuccess: run?.status === "success",
    noTelegramCalls: mockSendCalls === 0 && telegramFetchAttempts === 0,
    noChunks: after.chunks === 0,
    rawDocumentStored: after.rawDocs === 1,
    ledgerConsumptionWorked: ledgerError === null && (afterLedger.corpEvents >= 1 || afterLedger.corpTranches >= 1 || afterLedger.corpBaselines >= 1),
  },
};
report.passed = Object.values(report.checks).every(Boolean);

// 정리: 픽스처 행·원장 행 삭제 + 설정 원복.
await client.query("DELETE FROM dart_telegram_chunks WHERE receipt_no = $1", [RECEIPT]);
await client.query("DELETE FROM dart_events WHERE receipt_no = $1", [RECEIPT]);
await client.query("DELETE FROM dart_disclosure_issues WHERE receipt_no = $1", [RECEIPT]).catch(() => {});
await client.query("DELETE FROM dart_raw_documents WHERE receipt_no = $1", [RECEIPT]).catch(() => {});
await client.query("DELETE FROM dart_disclosures WHERE receipt_no = $1", [RECEIPT]);
await client.query("DELETE FROM dart_collection_runs WHERE trigger = $1", [TRIGGER]);
await client.query("DELETE FROM company_capital_events WHERE corp_code = $1", [CORP_CODE]);
await client.query("DELETE FROM company_bond_tranches WHERE corp_code = $1", [CORP_CODE]);
await client.query("DELETE FROM company_equity_baselines WHERE corp_code = $1", [CORP_CODE]);
await client.query("UPDATE dart_bot_settings SET chat_id = $1, keywords = $2::jsonb, exclusions = $3::jsonb, last_cycle_at = $4, last_sent_at = $5 WHERE id = 1",
  [prevSettings.chat_id, JSON.stringify(prevSettings.keywords ?? []), JSON.stringify(prevSettings.exclusions ?? []), prevSettings.last_cycle_at, prevSettings.last_sent_at]);
service.setTelegramMessageSenderForTests(null);
if (prevDartKey === undefined) delete process.env.DART_API_KEY; else process.env.DART_API_KEY = prevDartKey;
await client.end();
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));
process.exit(report.passed ? 0 : 1);
