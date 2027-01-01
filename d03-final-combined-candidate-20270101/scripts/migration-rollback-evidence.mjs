/**
 * EXT-DD1-M04 · FC-11 — 운영 복구 계약 실증(격리 PG 18.7 55493).
 *  · 운영 기본 경로 = 스키마 유지 애플리케이션 롤백(신규 컬럼·정책 테이블 유지, 전송 차단) — 실증.
 *  · 증거 보존 롤백/복원 SQL DRAFT 는 SQL 내부에서 해시·스냅샷 신원·누락·최신증거·동시쓰기 잠금을 강제한다.
 *  · 반복 왕복(스냅샷 2회) — 이전 스냅샷을 덮어쓰지 않고 최신 스냅샷만 복원.
 *  · 부정시험: 해시 변조 거부 / 미등록 스냅샷 거부 / 최신 증거 덮어쓰기 거부 / 대상 행 누락 거부 / 동시 쓰기 잠금 차단.
 */
process.env.NODE_ENV = "test";
import pg from "/workspace/.tmp/d03_comb_work/node_modules/pg/lib/index.js";
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { createHash, randomUUID } from "node:crypto";
import { assertIsolatedDb, assertFixtureIdentitiesUnused } from "./comb-db-guard.mjs";

const dist = "/workspace/.tmp/d03_comb_work/artifacts/api-server/dist";
// 실네트워크 0 — 시험 경로(processReport·renderDisclosureWithLedger)가 호출하는 외부 호스트는
// 모두 이 자리에서 즉시 응답하는 모의 fetch 로 대체한다(DELTA2 와 동일한 격리 실행 조건).
const mockFetchCalls = [];
globalThis.fetch = async (input) => {
  const url = typeof input === "string" ? input : input.url;
  let host = "invalid";
  try { host = new URL(url).hostname; } catch { /* ignore */ }
  mockFetchCalls.push(host);
  if (host === "opendart.fss.or.kr") return new Response("<html><body></body></html>", { status: 200, headers: { "content-type": "text/html" } });
  if (host === "m.stock.naver.com") return new Response(JSON.stringify({ totalInfos: [{ code: "marketValue", value: "3,000억원" }, { code: "lastClosePrice", value: "1,000" }] }), { status: 200, headers: { "content-type": "application/json" } });
  return new Response("{}", { status: 200, headers: { "content-type": "application/json" } });
};
const imp = (rel) => import(pathToFileURL(`${dist}/${rel}`).href);
const service = await imp("dart-bot/service.mjs");
const MIGRATION_SQL = "/workspace/.tmp/d03_comb_stage/migration/2027-01-01-d03-v856-track-c-idempotency.sql";
const ROLLBACK_SQL = "/workspace/.tmp/d03_comb_stage/migration/2027-01-01-d03-v856-track-d-evidence-preserving-rollback.sql";
const RESTORE_SQL = "/workspace/.tmp/d03_comb_stage/migration/2027-01-01-d03-v856-track-d-evidence-preserving-restore.sql";
const migrationSql = readFileSync(MIGRATION_SQL, "utf8");
const rollbackSql = readFileSync(ROLLBACK_SQL, "utf8");
const restoreSql = readFileSync(RESTORE_SQL, "utf8");
const outPath = process.argv[2] ?? "/workspace/.tmp/d03_comb_logs/migration-rollback-evidence.json";
const runId = randomUUID().replaceAll("-", "");
const shaFile = (p) => createHash("sha256").update(readFileSync(p)).digest("hex");
const fp = (s) => createHash("sha256").update(String(s)).digest("hex").slice(0, 16);
const jsHash = (v) => createHash("sha256").update(JSON.stringify(v)).digest("hex");
const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 4 });
const guard = await assertIsolatedDb(pool, "fc11-migration-rollback", runId);

const SUFFIX = runId.slice(0, 4);
const PREFIX = `29991230${SUFFIX}`;
const DIGEST_DATE = "2099-12-30";
const CHAT_A = "delta2-mig-chat-A";
const CHAT_B = "delta2-mig-chat-B";
await assertFixtureIdentitiesUnused(pool, { corpCodes: ["99000970"], receiptPrefixes: [PREFIX], receiptNos: [`${PREFIX}01`] });

let mockSendCalls = 0;
service.setTelegramMessageSenderForTests(async () => { mockSendCalls += 1; return [1]; });

// ── 증거 쓰기(운영 데이터 발생 상당) ──
const disc = (await pool.query(
  `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, corp_code, stock_code, extracted, summary,
     message_html, dart_url, status, dispatch_generation)
   VALUES ($1, '2099-12-30', '증거보존 시험 공시', '전환사채', '증거보존 합성 법인', '99000970', '990970', '{"corpName":"증거보존 합성 법인","category":"전환사채","title":"증거보존 시험 공시","bondKind":"CB","roundNo":1,"fundingAmount":1000000000}'::jsonb, '요약',
     '<b>증거보존 본문</b>', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $1, 'partial_failed', 2) RETURNING id`, [`${PREFIX}01`])).rows[0];
const discId = disc.id;
const chunkFixtures = [
  { idx: 0, status: "sent", msgId: 811001, chat: CHAT_A, gen: 0, key: `${SUFFIX}-mig-K1`, type: "disclosure" },
  { idx: 0, status: "sent", msgId: 811002, chat: CHAT_A, gen: 1, key: `${SUFFIX}-mig-K1`, type: "disclosure" },
  { idx: 1, status: "delivery_unknown", msgId: null, chat: CHAT_A, gen: 1, key: `${SUFFIX}-mig-K1`, type: "disclosure" },
  { idx: 0, status: "failed", msgId: null, chat: CHAT_B, gen: 0, key: `${SUFFIX}-mig-K2`, type: "disclosure" },
];
const chunkIds = [];
for (const c of chunkFixtures) {
  const row = (await pool.query(
    `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id,
       attempts, message_type, chat_id, generation, logical_key, error, sent_at, updated_at)
     VALUES ($1,$2,$3,2,'증거 조각',$4,$5,1,$6,$7,$8,$9,'시험 오류', CASE WHEN $4='sent' THEN now() ELSE NULL END, now()) RETURNING id`,
    [discId, `${PREFIX}01`, c.idx, c.status, c.msgId, c.type, c.chat, c.gen, c.key])).rows[0];
  chunkIds.push(row.id);
}
await pool.query(`INSERT INTO dart_digest_runs (digest_date, message_html, item_count, status, generation) VALUES ($1, '<b>증거 다이제스트</b>', 1, 'sent', 1)`, [DIGEST_DATE]);
await pool.query("UPDATE dart_delivery_policy SET suppress_telegram = true, updated_at = now() WHERE id = 1");

const evidenceSnapshot = async (db) => ({
  chunks: (await db.query(`SELECT id, receipt_no, chunk_index, total_chunks, status, telegram_message_id, message_type, chat_id, generation, logical_key, error FROM dart_telegram_chunks WHERE receipt_no LIKE $1 ORDER BY id`, [`${PREFIX}%`])).rows,
  disclosure: (await db.query("SELECT id, receipt_no, status, dispatch_generation FROM dart_disclosures WHERE id = $1", [discId])).rows[0],
  digest: (await db.query("SELECT id, digest_date, status, generation FROM dart_digest_runs WHERE digest_date = $1", [DIGEST_DATE])).rows[0],
  policy: (await db.query("SELECT id, suppress_telegram FROM dart_delivery_policy WHERE id = 1")).rows[0],
});
const before = await evidenceSnapshot(pool);
const beforeHash = jsHash(before);
const beforeFingerprint = fp(beforeHash);
const colCount = async (db) => Number((await db.query(`select count(*)::int as n from information_schema.columns where table_name in ('dart_telegram_chunks','dart_disclosures','dart_digest_runs') and column_name in ('chat_id','generation','logical_key','dispatch_generation')`)).rows[0].n);
const idxCount = async (db) => Number((await db.query(`select count(*)::int as n from pg_indexes where tablename='dart_telegram_chunks' and indexname like '%delivery_identity%'`)).rows[0].n);
const policyExists = async (db) => Number((await db.query(`select count(*)::int as n from information_schema.tables where table_name='dart_delivery_policy'`)).rows[0].n) === 1;
const pgInfo = (await pool.query("select version() as version, current_setting('fsync') as fsync, current_setting('synchronous_commit') as sc")).rows[0];

const report = {
  schema: "d03-track-d-delta2-mig01-operational-recovery-v2",
  runId, guard, executedAt: new Date().toISOString(),
  pg: { version: String(pgInfo.version).split(" on ")[0], fsync: pgInfo.fsync, synchronous_commit: pgInfo.sc },
  files: {
    migration: { file: "2027-01-01-d03-v856-track-c-idempotency.sql", sha256: shaFile(MIGRATION_SQL), bytes: readFileSync(MIGRATION_SQL).length },
    rollbackDraft: { file: "2027-01-01-d03-v856-track-d-evidence-preserving-rollback.sql", sha256: shaFile(ROLLBACK_SQL), bytes: readFileSync(ROLLBACK_SQL).length },
    restoreDraft: { file: "2027-01-01-d03-v856-track-d-evidence-preserving-restore.sql", sha256: shaFile(RESTORE_SQL), bytes: readFileSync(RESTORE_SQL).length },
  },
  operationalContract: {
    primaryRoute: "schema-preserving application rollback — 신규 컬럼·전달 신원·세대·정책 테이블을 유지한 채 애플리케이션만 되돌리고, 롤백 과정 전체에서 외부 전송을 차단(DART_TELEGRAM_TRANSPORT=disabled + DART_TELEGRAM_DELIVERY_POLICY=suppress + chat 해제)한다.",
    destructiveRestoreSqlStatus: "DRAFT — 격리 드라이런 전용. 운영 기본 경로로 사용하지 않는다. 운영 사용 검토 시에만 이 SQL 의 내부 해시·스냅샷·누락·최신증거·동시쓰기 잠금 계약을 별도 승인한다.",
    destructiveDropRollbackRecommended: false,
  },
  evidenceBefore: { evidenceFingerprint: beforeFingerprint, chunkCount: before.chunks.length, disclosureDispatchGeneration: before.disclosure.dispatch_generation, digestGeneration: before.digest.generation, policySuppressed: before.policy.suppress_telegram },
};

// ── ① 스키마 유지 호환 롤백(운영 기본 경로) 실증 ──
process.env.DART_TELEGRAM_TRANSPORT = "disabled";
await pool.query("UPDATE dart_bot_settings SET chat_id = $1 WHERE id = 1", [CHAT_A]);
const legacyRow = (await pool.query(
  `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id, attempts)
   VALUES ($1, $2, 9, 10, '구 앱 호환 조각', 'sent', 811099, 1) RETURNING id, chunk_index, status, telegram_message_id`, [discId, `${PREFIX}01`])).rows[0];
await pool.query("UPDATE dart_disclosures SET status = 'queued', dispatch_started_at = NULL WHERE id = $1", [discId]);
mockSendCalls = 0;
let compatSendAttempts = 0;
try { await service.sweepUndeliveredDispatches(); compatSendAttempts += 1; } catch { /* 결과와 무관하게 모의 전송 계수로 판정 */ }
try { await service.dispatchStoredDisclosure(discId, { trigger: "rollback_compat_probe" }); } catch { /* 아래에서 전송 0 확인 */ }
for (const chunkId of chunkIds) { try { await service.retryTelegramChunk(chunkId); } catch { /* 검증 실패 행 */ } }
delete process.env.DART_TELEGRAM_TRANSPORT;
// 시험을 위해 바꾼 공시 상태만 원복(전송 차단으로 서비스 경로가 증거를 바꾸지 않았는지 비교하기 위함).
await pool.query("UPDATE dart_disclosures SET status = 'partial_failed' WHERE id = $1", [discId]);
const afterCompat = await evidenceSnapshot(pool);
const compatEvidence = afterCompat.chunks.filter((c) => c.id !== legacyRow.id);
const compat = {
  oldAppInsertWithoutNewColumnsWorks: legacyRow.status === "sent" && legacyRow.telegram_message_id === 811099,
  schemaColumnsPresentAfterCompat: await colCount(pool),
  newIndexesPresentAfterCompat: await idxCount(pool),
  policyTablePresentAfterCompat: await policyExists(pool),
  evidencePreserved: jsHash({ ...afterCompat, chunks: compatEvidence }) === beforeHash,
  externalSendCallsDuringCompatRollback: mockSendCalls,
  transportDisabledBlockedAllSends: mockSendCalls === 0,
  note: "스키마 유지 롤백에서는 신규 컬럼·인덱스·정책 테이블을 그대로 둔다. 외부 전송은 전송자 차단 스위치로 0회이며 증거 지문은 변하지 않는다.",
};
compat.passed = compat.oldAppInsertWithoutNewColumnsWorks && compat.schemaColumnsPresentAfterCompat === 5 && compat.newIndexesPresentAfterCompat === 2
  && compat.policyTablePresentAfterCompat && compat.evidencePreserved && compat.externalSendCallsDuringCompatRollback === 0;
// 호환 시험용으로 넣은 구 앱 조각(이 실행 소유)만 제거한다.
await pool.query("DELETE FROM dart_telegram_chunks WHERE id = $1", [legacyRow.id]);
report.compatibleApplicationRollback = compat;

// ── ② 증거 보존 롤백 SQL(1회차) → 재적용 → 복원 ──
await pool.query(rollbackSql);
const manifest1 = (await pool.query("SELECT snapshot_id, total_rows FROM d03_track_d_evidence_archive_manifest ORDER BY created_at DESC LIMIT 1")).rows[0];
const colsAfterRollback1 = await colCount(pool);
const archiveCount1 = Number((await pool.query("SELECT count(*)::int AS n FROM d03_track_d_evidence_archive WHERE snapshot_id = $1", [manifest1.snapshot_id])).rows[0].n);
await pool.query(migrationSql);
await pool.query(restoreSql);
const restored1 = await evidenceSnapshot(pool);
const restore1Passed = jsHash(restored1) === beforeHash && colsAfterRollback1 === 0 && archiveCount1 === before.chunks.length + 2;
// +2 = disclosure 1 + digest 1 (+ policy 1? total chunks4+disc1+digest1+policy1=7; before.chunks.length=4; +2=6 wrong) — 아래에서 정확히 재계산
const manifest1ExpectedRows = before.chunks.length + 1 /* disclosure */ + 1 /* digest */ + 1 /* policy */;
const restore1Exact = jsHash(restored1) === beforeHash && colsAfterRollback1 === 0 && archiveCount1 === manifest1ExpectedRows;

// ── ③ 반복 왕복(2회차): 새 스냅샷이 이전 스냅샷을 덮어쓰지 않고 최신 스냅샷만 복원 ──
await pool.query(rollbackSql);
const manifests = (await pool.query("SELECT snapshot_id, total_rows FROM d03_track_d_evidence_archive_manifest ORDER BY created_at ASC, snapshot_id ASC")).rows;
const totalArchiveRows = Number((await pool.query("SELECT count(*)::int AS n FROM d03_track_d_evidence_archive")).rows[0].n);
const snapshot1Rows = Number((await pool.query("SELECT count(*)::int AS n FROM d03_track_d_evidence_archive WHERE snapshot_id = $1", [manifests[0].snapshot_id])).rows[0].n);
const snapshot2Rows = Number((await pool.query("SELECT count(*)::int AS n FROM d03_track_d_evidence_archive WHERE snapshot_id = $1", [manifests[1].snapshot_id])).rows[0].n);
await pool.query(migrationSql);
await pool.query(restoreSql);
const restored2 = await evidenceSnapshot(pool);
const restore2Passed = manifests.length === 2 && snapshot1Rows === manifest1ExpectedRows && snapshot2Rows === manifest1ExpectedRows
  && totalArchiveRows === manifest1ExpectedRows * 2 && jsHash(restored2) === beforeHash;

// ── ④ 복원 SQL 내부 강제 계약 부정시험 ──
// (a) 해시 변조 거부
await pool.query(rollbackSql); // 3회차 롤백 → 최신 스냅샷
await pool.query(migrationSql);
const snap3 = (await pool.query("SELECT snapshot_id FROM d03_track_d_evidence_archive_manifest ORDER BY created_at DESC, snapshot_id DESC LIMIT 1")).rows[0].snapshot_id;
const originalArchiveRow = (await pool.query("SELECT payload, payload_sha256 FROM d03_track_d_evidence_archive WHERE snapshot_id = $1 AND entity = 'dart_telegram_chunks' AND entity_id = $2", [snap3, String(chunkIds[0])])).rows[0];
const tamperResult = { attemptedSnapshot: snap3 };
await pool.query("UPDATE d03_track_d_evidence_archive SET payload = jsonb_set(payload, '{generation}', '\"9\"'::jsonb) WHERE snapshot_id = $1 AND entity = 'dart_telegram_chunks' AND entity_id = $2", [snap3, String(chunkIds[0])]);
const client1 = new pg.Client({ connectionString: process.env.DATABASE_URL });
await client1.connect();
let tamperError = null;
try { await client1.query(restoreSql); } catch (e) { tamperError = e.message; await client1.query("ROLLBACK").catch(() => {}); }
const afterTamper = await evidenceSnapshot(pool);
tamperResult.rejected = /archive payload hash mismatch/.test(tamperError ?? "");
tamperResult.targetUnchangedAfterRejectedRestore = afterTamper.chunks.find((c) => c.id === chunkIds[0])?.generation === restored2.chunks.find((c) => c.id === chunkIds[0])?.generation;
tamperResult.error = tamperError;
await client1.end();
// 변조 전 payload·해시로 정확히 원복
await pool.query("UPDATE d03_track_d_evidence_archive SET payload = $3::jsonb, payload_sha256 = $4 WHERE snapshot_id = $1 AND entity = 'dart_telegram_chunks' AND entity_id = $2", [snap3, String(chunkIds[0]), JSON.stringify(originalArchiveRow.payload), originalArchiveRow.payload_sha256]);

// (b) 미등록 스냅샷 거부
const client2 = new pg.Client({ connectionString: process.env.DATABASE_URL });
await client2.connect();
let bogusError = null;
try { await client2.query("SELECT set_config('d03.restore_snapshot_id', 'bogus_snapshot_id', false)"); await client2.query(restoreSql); }
catch (e) { bogusError = e.message; await client2.query("ROLLBACK").catch(() => {}); }
await client2.query("SELECT set_config('d03.restore_snapshot_id', '', false)").catch(() => {});
await client2.end();
// (c) 최신 증거(스냅샷 이후 생성) 덮어쓰기 거부
const newerChunk = (await pool.query(
  `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id, attempts, message_type, chat_id, generation, logical_key, updated_at)
   VALUES ($1, $2, 5, 6, '스냅샷 이후 신규 증거', 'sent', 811777, 1, 'disclosure', $3, 0, $4, now()) RETURNING id`,
  [discId, `${PREFIX}01`, CHAT_A, `${SUFFIX}-newer-evidence`])).rows[0].id;
const client3 = new pg.Client({ connectionString: process.env.DATABASE_URL });
await client3.connect();
let newerError = null;
try { await client3.query(restoreSql); } catch (e) { newerError = e.message; await client3.query("ROLLBACK").catch(() => {}); }
await client3.end();
// (d) 대상 행 누락 거부 — 아카이브 대상 chunk 하나를 지운 뒤 복원 시도
const archivedChunkRow = (await pool.query("SELECT * FROM dart_telegram_chunks WHERE id = $1", [chunkIds[3]])).rows[0];
await pool.query("DELETE FROM dart_telegram_chunks WHERE id = $1", [newerChunk]); // (c) 신규 증거 제거
await pool.query("DELETE FROM dart_telegram_chunks WHERE id = $1", [chunkIds[3]]); // (d) 아카이브 대상 행 누락
const client4 = new pg.Client({ connectionString: process.env.DATABASE_URL });
await client4.connect();
let missingError = null;
try { await client4.query(restoreSql); } catch (e) { missingError = e.message; await client4.query("ROLLBACK").catch(() => {}); }
await client4.end();
// 지운 대상 행 복원(아카이브 payload 기반) 후 정상 복원 확인
await pool.query(
  `INSERT INTO dart_telegram_chunks (id, disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id, attempts, message_type, chat_id, generation, logical_key, error, sent_at, updated_at, created_at)
   VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17)`,
  [archivedChunkRow.id, archivedChunkRow.disclosure_id, archivedChunkRow.receipt_no, archivedChunkRow.chunk_index, archivedChunkRow.total_chunks,
    archivedChunkRow.chunk_text, archivedChunkRow.status, archivedChunkRow.telegram_message_id, archivedChunkRow.attempts, archivedChunkRow.message_type,
    archivedChunkRow.chat_id, archivedChunkRow.generation, archivedChunkRow.logical_key, archivedChunkRow.error, archivedChunkRow.sent_at, archivedChunkRow.updated_at, archivedChunkRow.created_at]);
await pool.query(restoreSql);
const finalRestored = await evidenceSnapshot(pool);
const finalPassed = jsHash(finalRestored) === beforeHash;

// (e) 동시 쓰기 차단 잠금 — 복원 SQL 의 LOCK TABLE ... ACCESS EXCLUSIVE 문이 다른 세션 쓰기를 막는다.
const lockClausePresent = /LOCK TABLE public\.dart_telegram_chunks, public\.dart_disclosures, public\.dart_digest_runs\s+IN ACCESS EXCLUSIVE MODE/.test(restoreSql);
const lockClient = new pg.Client({ connectionString: process.env.DATABASE_URL });
await lockClient.connect();
await lockClient.query("BEGIN");
await lockClient.query("LOCK TABLE public.dart_telegram_chunks, public.dart_disclosures, public.dart_digest_runs IN ACCESS EXCLUSIVE MODE");
const writer = new pg.Client({ connectionString: process.env.DATABASE_URL });
await writer.connect();
let writerError = null; let writerErrorCode = null;
try {
  await writer.query("SET lock_timeout = '300ms'");
  await writer.query("UPDATE dart_telegram_chunks SET chunk_text = chunk_text WHERE id = $1", [chunkIds[0]]);
} catch (e) { writerError = e.message; writerErrorCode = e.code ?? null; }
await writer.end();
await lockClient.query("ROLLBACK");
await lockClient.end();
const lockTest = { lockClausePresent, writerBlocked: writerErrorCode === "55P03" || /lock timeout/i.test(writerError ?? ""), writerErrorCode, writerError };

report.negativeTests = {
  tamper: tamperResult, unknownSnapshot: { rejected: /not registered in manifest/.test(bogusError ?? ""), error: bogusError },
  newerEvidence: { rejected: /newer evidence not present in snapshot/.test(newerError ?? ""), error: newerError },
  missingTarget: { rejected: /target rows in snapshot .* are missing/.test(missingError ?? ""), error: missingError },
  concurrentWriteLock: lockTest,
};
report.checks = {
  compatibleApplicationRollbackPassed: compat.passed,
  evidencePreservingRollbackRestoreRound1Passed: restore1Exact,
  repeatedRoundtripSnapshotBindingPassed: restore2Passed,
  tamperRejectedInsideSql: tamperResult.rejected === true,
  unknownSnapshotRejectedInsideSql: report.negativeTests.unknownSnapshot.rejected,
  newerEvidenceOverwriteRejectedInsideSql: report.negativeTests.newerEvidence.rejected,
  missingTargetRowRejectedInsideSql: report.negativeTests.missingTarget.rejected,
  finalRestoreAfterNegativeTestsMatchesBefore: finalPassed,
  concurrentWriteLockEnforced: lockTest.lockClausePresent && lockTest.writerBlocked,
  draftHashes64: [report.files.migration.sha256, report.files.rollbackDraft.sha256, report.files.restoreDraft.sha256].every((h) => /^[a-f0-9]{64}$/.test(h)),
};
report.summary = { beforeFingerprint, afterRestore1Fingerprint: fp(jsHash(restored1)), afterRestore2Fingerprint: fp(jsHash(restored2)), finalFingerprint: fp(jsHash(finalRestored)), manifests: manifests.length, archiveTotalRows: totalArchiveRows };
report.allPassed = Object.values(report.checks).every(Boolean);

service.setTelegramMessageSenderForTests(null);
await pool.end();
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ allPassed: report.allPassed, checks: report.checks, summary: report.summary, compat, negative: report.negativeTests }, null, 2));
process.exit(report.allPassed ? 0 : 1);
