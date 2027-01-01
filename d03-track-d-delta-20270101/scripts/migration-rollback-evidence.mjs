/**
 * EXT-D-MIG01 · TD-18~TD-20 — 운영 데이터 발생(쓰기) 이후 롤백 증거 보존 시험(격리 PG 18.7 실증).
 *  ① 스키마 유지 호환 롤백(이전 앱 동작) — 증거 보존 확인
 *  ② 증거 보존 롤백 SQL — 아카이브(해시) 후 컬럼 제거 → 재적용 → 복원 SQL → 해시·값 동일 확인
 *  ③ 파괴적 DROP 롤백(dart_mig_lossy) — 손실량을 정량 기록(복구 불가 위험 증거)
 * 한계: 이 격리 PG 는 fsync=off 로 기동했다 — 시험은 **논리적 트랜잭션 롤백**이며 전원 장애 내구성 시험이 아니다.
 */
import pg from "/workspace/.tmp/d03_track_d_delta_work/D/node_modules/pg/lib/index.js";
import { readFileSync, writeFileSync } from "node:fs";
import { createHash, randomUUID } from "node:crypto";
import { assertIsolatedDb, assertSyntheticCorpUnused } from "./db-target-guard.mjs";

const MIGRATION_SQL = "/workspace/.tmp/d03_track_d_delta_work/migration/2027-01-01-d03-v856-track-c-idempotency.sql";
const ROLLBACK_SQL = "/workspace/.tmp/d03_track_d_delta_work/migration/2027-01-01-d03-v856-track-d-evidence-preserving-rollback.sql";
const RESTORE_SQL = "/workspace/.tmp/d03_track_d_delta_work/migration/2027-01-01-d03-v856-track-d-evidence-preserving-restore.sql";
const outPath = process.argv[2] ?? "/workspace/.tmp/d03_track_d_delta_work/db_logs/migration-rollback-evidence.json";
const runId = randomUUID().replaceAll("-", "");
const shaFile = (p) => createHash("sha256").update(readFileSync(p)).digest("hex");
const fp = (s) => createHash("sha256").update(String(s)).digest("hex").slice(0, 16);
const jsHash = (v) => createHash("sha256").update(JSON.stringify(v)).digest("hex");
const SYNTH_CORP = "99000970";

const migrationSql = readFileSync(MIGRATION_SQL, "utf8");
const rollbackSql = readFileSync(ROLLBACK_SQL, "utf8");
const restoreSql = readFileSync(RESTORE_SQL, "utf8");
const urls = new URL(process.env.DATABASE_URL);
const lossyUrl = new URL(process.env.DATABASE_URL); lossyUrl.pathname = "/dart_mig_lossy";

const pool = new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 2 });
const guard = await assertIsolatedDb(pool, "migration-rollback-evidence(main)", runId);
const lossyPool = new pg.Pool({ connectionString: lossyUrl.toString(), max: 2 });
const guardLossy = await assertIsolatedDb(lossyPool, "migration-rollback-evidence(lossy)", runId, lossyUrl.toString());
await assertSyntheticCorpUnused(pool, SYNTH_CORP);

const suffix = runId.slice(0, 4);
const PREFIX = `29991231${suffix}`; // 합성 접수번호 접두(14자)
const DIGEST_DATE = "2099-12-31";
const cleanup = async (db) => {
  await db.query("DELETE FROM dart_telegram_chunks WHERE receipt_no LIKE $1", [`${PREFIX}%`]);
  await db.query("DELETE FROM dart_disclosures WHERE receipt_no LIKE $1", [`${PREFIX}%`]);
  await db.query("DELETE FROM dart_digest_runs WHERE digest_date = $1", [DIGEST_DATE]);
  await db.query("DELETE FROM d03_track_d_evidence_archive WHERE entity_id IN (SELECT id::text FROM dart_telegram_chunks WHERE receipt_no LIKE $1) OR entity_id IN (SELECT id::text FROM dart_disclosures WHERE receipt_no LIKE $1) OR entity = 'dart_digest_runs' OR entity = 'dart_delivery_policy'", [`${PREFIX}%`]).catch(() => undefined);
};
// main DB: 시작 상태 정리 및 마이그레이션 재적용(멱등)
await cleanup(pool);
const colCount = async (db) => Number((await db.query(`select count(*)::int as n from information_schema.columns where table_name in ('dart_telegram_chunks','dart_disclosures','dart_digest_runs') and column_name in ('chat_id','generation','logical_key','dispatch_generation')`)).rows[0].n);
const idxCount = async (db) => Number((await db.query(`select count(*)::int as n from pg_indexes where tablename='dart_telegram_chunks' and indexname like '%delivery_identity%'`)).rows[0].n);
const policyExists = async (db) => Number((await db.query(`select count(*)::int as n from information_schema.tables where table_name='dart_delivery_policy'`)).rows[0].n) === 1;
const fsync = (await pool.query("show fsync")).rows[0].fsync;
const syncCommit = (await pool.query("show synchronous_commit")).rows[0].synchronous_commit;

await pool.query(migrationSql);
const prevPolicy = (await pool.query("SELECT suppress_telegram FROM dart_delivery_policy WHERE id = 1")).rows[0]?.suppress_telegram ?? false;

// ── 증거 쓰기(운영 데이터 발생 상당) ──────────────────────────────────────────
await pool.query(
  `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary,
     message_html, dart_url, status, dispatch_generation)
   VALUES ($1, '2099-12-31', '증거보존 시험 공시', '전환사채', '증거보존 합성 법인', '990970', '{}'::jsonb, '요약',
     '<b>증거보존 본문</b>', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $1, 'partial_failed', 2) RETURNING id`,
  [`${PREFIX}01`]);
const discId = (await pool.query("SELECT id FROM dart_disclosures WHERE receipt_no = $1", [`${PREFIX}01`])).rows[0].id;
const chunkFixtures = [
  { idx: 0, status: "sent", msgId: 811001, chat: "delta-mig-chat-A", gen: 0, key: `${suffix}-mig-K1`, type: "disclosure" },
  { idx: 0, status: "sent", msgId: 811002, chat: "delta-mig-chat-A", gen: 1, key: `${suffix}-mig-K1`, type: "disclosure" },
  { idx: 1, status: "delivery_unknown", msgId: null, chat: "delta-mig-chat-A", gen: 1, key: `${suffix}-mig-K1`, type: "disclosure" },
  { idx: 0, status: "failed", msgId: null, chat: "delta-mig-chat-B", gen: 0, key: `${suffix}-mig-K2`, type: "disclosure" },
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
await pool.query(
  `INSERT INTO dart_digest_runs (digest_date, message_html, item_count, status, generation)
   VALUES ($1, '<b>증거 다이제스트</b>', 1, 'sent', 1)`, [DIGEST_DATE]);
await pool.query("UPDATE dart_delivery_policy SET suppress_telegram = true, updated_at = now() WHERE id = 1");

const evidenceSnapshot = async (db) => ({
  chunks: (await db.query(
    `SELECT id, receipt_no, chunk_index, total_chunks, status, telegram_message_id, message_type, chat_id, generation, logical_key, error
       FROM dart_telegram_chunks WHERE receipt_no LIKE $1 ORDER BY id`, [`${PREFIX}%`])).rows,
  disclosure: (await db.query(
    "SELECT id, receipt_no, status, dispatch_generation FROM dart_disclosures WHERE id = $1", [discId])).rows[0],
  digest: (await db.query("SELECT id, digest_date, status, generation FROM dart_digest_runs WHERE digest_date = $1", [DIGEST_DATE])).rows[0],
  policy: (await db.query("SELECT id, suppress_telegram FROM dart_delivery_policy WHERE id = 1")).rows[0],
});
const baseCounts = async (db) => ({
  disclosures: Number((await db.query("SELECT count(*)::int as n FROM dart_disclosures")).rows[0].n),
  chunks: Number((await db.query("SELECT count(*)::int as n FROM dart_telegram_chunks")).rows[0].n),
});
const before = await evidenceSnapshot(pool);
const beforeHash = jsHash(before);
const countsBefore = await baseCounts(pool);
const report = {
  schema: "d03-track-d-delta-mig01-rollback-evidence-v1",
  runId, guards: { main: guard, lossy: guardLossy }, executedAt: new Date().toISOString(),
  files: {
    migration: { file: "2027-01-01-d03-v856-track-c-idempotency.sql", sha256: shaFile(MIGRATION_SQL), bytes: readFileSync(MIGRATION_SQL).length },
    evidencePreservingRollback: { file: "2027-01-01-d03-v856-track-d-evidence-preserving-rollback.sql", sha256: shaFile(ROLLBACK_SQL), bytes: readFileSync(ROLLBACK_SQL).length },
    evidencePreservingRestore: { file: "2027-01-01-d03-v856-track-d-evidence-preserving-restore.sql", sha256: shaFile(RESTORE_SQL), bytes: readFileSync(RESTORE_SQL).length },
  },
  pg: { version: guard.version, fsync, synchronous_commit: syncCommit,
    limitation: "isolated PG 18.7 was started with fsync=off for test speed; this proves logical transactional rollback/restore, not power-loss durability" },
  evidenceBefore: {
    evidenceFingerprint: fp(beforeHash),
    chunks: before.chunks.map((c) => ({ chunkFingerprint: fp(jsHash(c)), chunkIndex: c.chunk_index, generation: c.generation, status: c.status, chatFingerprint: fp(c.chat_id), logicalKeyFingerprint: fp(c.logical_key), messageType: c.message_type, hasMessageId: c.telegram_message_id !== null })),
    disclosureDispatchGeneration: before.disclosure.dispatch_generation,
    digestGeneration: before.digest.generation,
    policySuppressed: before.policy.suppress_telegram,
  },
  baselineCounts: countsBefore,
};

// ── ① 호환 롤백 스키마 유지: 이전 앱 동작(구 컬럼 insert/select는 새 컬럼 없이 동작) ──
const legacyRow = (await pool.query(
  `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id, attempts)
   VALUES ($1, $2, 9, 10, '구 앱 호환 조각', 'sent', 811099, 1) RETURNING id, chunk_index, status, telegram_message_id`,
  [discId, `${PREFIX}01`])).rows[0];
const afterCompat = await evidenceSnapshot(pool);
const compat = {
  oldAppInsertWithoutNewColumnsWorks: legacyRow.status === "sent" && legacyRow.telegram_message_id === 811099,
  schemaColumnsPresent: await colCount(pool),
  newIndexesPresent: await idxCount(pool),
  policyTablePresent: await policyExists(pool),
  evidenceUnchanged: jsHash({ ...afterCompat, chunks: afterCompat.chunks.filter((c) => c.id !== legacyRow.id) }) === beforeHash,
  noAutoResendObserved: afterCompat.chunks.filter((c) => c.id !== legacyRow.id && c.status === "sent").length === before.chunks.filter((c) => c.status === "sent").length,
};
await pool.query("DELETE FROM dart_telegram_chunks WHERE id = $1", [legacyRow.id]);
report.compatibleRollback = { ...compat, passed: compat.oldAppInsertWithoutNewColumnsWorks && compat.schemaColumnsPresent === 5 && compat.newIndexesPresent === 2 && compat.policyTablePresent && compat.evidenceUnchanged && compat.noAutoResendObserved };

// ── ② 증거 보존 롤백 → 재적용 → 복원 ────────────────────────────────────────
await pool.query(rollbackSql);
const colsAfterRollback = await colCount(pool);
const idxAfterRollback = await idxCount(pool);
const policyAfterRollback = await policyExists(pool);
const archiveRows = (await pool.query("SELECT entity, count(*)::int as n FROM d03_track_d_evidence_archive GROUP BY entity ORDER BY entity")).rows;
const archiveHashCheck = (await pool.query(
  `SELECT count(*)::int AS bad FROM d03_track_d_evidence_archive
    WHERE payload_sha256 <> encode(sha256(convert_to(payload::text,'UTF8')),'hex')`)).rows[0].bad;
const liveEvidenceAfterRollback = {
  archivedChunks: archiveRows.find((r) => r.entity === "dart_telegram_chunks")?.n ?? 0,
  archivedDisclosures: archiveRows.find((r) => r.entity === "dart_disclosures")?.n ?? 0,
  archivedDigests: archiveRows.find((r) => r.entity === "dart_digest_runs")?.n ?? 0,
  archivedPolicy: archiveRows.find((r) => r.entity === "dart_delivery_policy")?.n ?? 0,
};
const countsAfterRollback = await baseCounts(pool);
report.evidencePreservingRollback = {
  columnsAfterRollback: colsAfterRollback,
  newIndexesAfterRollback: idxAfterRollback,
  policyTableAfterRollback: policyAfterRollback,
  archiveRows: liveEvidenceAfterRollback,
  archiveHashMismatches: archiveHashCheck,
  baseRowsPreserved: countsBefore.disclosures === countsAfterRollback.disclosures && countsBefore.chunks === countsAfterRollback.chunks,
  rollbackPassed: colsAfterRollback === 0 && idxAfterRollback === 0 && policyAfterRollback === false
    && liveEvidenceAfterRollback.archivedChunks === before.chunks.length && liveEvidenceAfterRollback.archivedDisclosures === 1
    && liveEvidenceAfterRollback.archivedDigests === 1 && liveEvidenceAfterRollback.archivedPolicy === 1 && archiveHashCheck === 0
    && countsBefore.disclosures === countsAfterRollback.disclosures && countsBefore.chunks === countsAfterRollback.chunks,
};
// 재적용 + 복원
await pool.query(migrationSql);
const colsAfterReapply = await colCount(pool);
const idxAfterReapply = await idxCount(pool);
await pool.query(restoreSql);
const restored = await evidenceSnapshot(pool);
const restoredHash = jsHash(restored);
const hashCheckAfterRestore = (await pool.query(
  `SELECT count(*)::int AS bad FROM d03_track_d_evidence_archive
    WHERE payload_sha256 <> encode(sha256(convert_to(payload::text,'UTF8')),'hex')`)).rows[0].bad;
report.evidencePreservingRestore = {
  columnsAfterReapply: colsAfterReapply,
  newIndexesAfterReapply: idxAfterReapply,
  restoredMatchesBefore: restoredHash === beforeHash,
  restoredEvidenceFingerprint: fp(restoredHash),
  beforeEvidenceFingerprint: fp(beforeHash),
  archiveHashMismatches: hashCheckAfterRestore,
  restoredSummary: {
    chunkRows: restored.chunks.length,
    gen1SentRestored: restored.chunks.some((c) => c.generation === 1 && c.status === "sent" && c.telegram_message_id === 811002),
    deliveryUnknownRestored: restored.chunks.some((c) => c.status === "delivery_unknown" && c.chat_id === "delta-mig-chat-A"),
    destinationBChunkRestored: restored.chunks.some((c) => c.chat_id === "delta-mig-chat-B" && c.logical_key === `${suffix}-mig-K2`),
    dispatchGenerationRestored: restored.disclosure.dispatch_generation === 2,
    digestGenerationRestored: restored.digest.generation === 1,
    policySuppressedRestored: restored.policy.suppress_telegram === true,
  },
  restorePassed: restoredHash === beforeHash && colsAfterReapply === 5 && idxAfterReapply === 2 && hashCheckAfterRestore === 0,
};
// main 정리(합성 증거·아카이브 행 제거, 정책 원복)
await cleanup(pool);
await pool.query("UPDATE dart_delivery_policy SET suppress_telegram = $1, updated_at = now() WHERE id = 1", [prevPolicy]);
await pool.query("DROP TABLE IF EXISTS d03_track_d_evidence_archive");

// ── ③ 파괴적 DROP 롤백 손실량(dart_mig_lossy) ────────────────────────────────
await lossyPool.query(migrationSql);
await cleanup(lossyPool);
await lossyPool.query(
  `INSERT INTO dart_disclosures (receipt_no, report_date, title, category, corp_name, stock_code, extracted, summary,
     message_html, dart_url, status, dispatch_generation)
   VALUES ($1, '2099-12-31', '손실량 시험 공시', '전환사채', '손실량 합성 법인', '990970', '{}'::jsonb, '요약',
     '<b>손실량 본문</b>', 'https://dart.fss.or.kr/dsaf001/main.do?rcpNo=' || $1, 'partial_failed', 2) RETURNING id`,
  [`${PREFIX}01`]);
const lossyDiscId = (await lossyPool.query("SELECT id FROM dart_disclosures WHERE receipt_no = $1", [`${PREFIX}01`])).rows[0].id;
for (const c of chunkFixtures) {
  await lossyPool.query(
    `INSERT INTO dart_telegram_chunks (disclosure_id, receipt_no, chunk_index, total_chunks, chunk_text, status, telegram_message_id,
       attempts, message_type, chat_id, generation, logical_key, error, sent_at, updated_at)
     VALUES ($1,$2,$3,2,'손실 조각',$4,$5,1,$6,$7,$8,$9,'시험 오류', CASE WHEN $4='sent' THEN now() ELSE NULL END, now())`,
    [lossyDiscId, `${PREFIX}01`, c.idx, c.status, c.msgId, c.type, c.chat, c.gen, c.key]);
}
await lossyPool.query(`INSERT INTO dart_digest_runs (digest_date, message_html, item_count, status, generation) VALUES ($1, '<b>손실 다이제스트</b>', 1, 'sent', 1)`, [DIGEST_DATE]);
await lossyPool.query("UPDATE dart_delivery_policy SET suppress_telegram = true, updated_at = now() WHERE id = 1");
const lossyBefore = {
  nonNullIdentityFields: Number((await lossyPool.query(`SELECT count(*)::int as n FROM dart_telegram_chunks WHERE receipt_no LIKE $1 AND (logical_key IS NOT NULL OR chat_id IS NOT NULL OR generation <> 0)`, [`${PREFIX}%`])).rows[0].n),
  nonZeroGenerationDisclosures: Number((await lossyPool.query(`SELECT count(*)::int as n FROM dart_disclosures WHERE receipt_no LIKE $1 AND dispatch_generation <> 0`, [`${PREFIX}%`])).rows[0].n),
  nonZeroGenerationDigests: Number((await lossyPool.query(`SELECT count(*)::int as n FROM dart_digest_runs WHERE digest_date = $1 AND generation <> 0`, [DIGEST_DATE])).rows[0].n),
  policyRows: Number((await lossyPool.query(`SELECT count(*)::int as n FROM dart_delivery_policy`)).rows[0].n),
};
await lossyPool.query(`BEGIN;
DROP TABLE IF EXISTS public.dart_delivery_policy;
DROP INDEX IF EXISTS public.dart_disclosures_status_dispatch_idx;
DROP INDEX IF EXISTS public.dart_telegram_chunks_delivery_unknown_idx;
DROP INDEX IF EXISTS public.dart_telegram_chunks_delivery_identity_unique;
DROP INDEX IF EXISTS public.dart_telegram_chunks_delivery_identity_g0_unique;
ALTER TABLE public.dart_digest_runs DROP COLUMN IF EXISTS generation;
ALTER TABLE public.dart_telegram_chunks DROP COLUMN IF EXISTS logical_key;
ALTER TABLE public.dart_telegram_chunks DROP COLUMN IF EXISTS generation;
ALTER TABLE public.dart_telegram_chunks DROP COLUMN IF EXISTS chat_id;
ALTER TABLE public.dart_disclosures DROP COLUMN IF EXISTS dispatch_generation;
COMMIT;`);
const lost = {
  chunkIdentityFieldValuesLost: lossyBefore.nonNullIdentityFields * 3, // logical_key·chat_id·generation 각 1값
  chunkIdentityRowsAffected: lossyBefore.nonNullIdentityFields,
  disclosureDispatchGenerationValuesLost: lossyBefore.nonZeroGenerationDisclosures,
  digestGenerationValuesLost: lossyBefore.nonZeroGenerationDigests,
  policyTableRowsLost: lossyBefore.policyRows,
  archiveAvailable: Number((await lossyPool.query("SELECT count(*)::int as n FROM information_schema.tables WHERE table_name='d03_track_d_evidence_archive'")).rows[0].n) > 0,
  recoverable: false,
};
await cleanup(lossyPool); // receipt 기반 합성 행만 제거(컬럼 제거 후에도 가능)
report.destructiveDropRollback = {
  measuredLoss: lost,
  lossTotalValues: lost.chunkIdentityFieldValuesLost + lost.disclosureDispatchGenerationValuesLost + lost.digestGenerationValuesLost + lost.policyTableRowsLost,
  note: "destructive DROP rollback loses all send-identity/generation evidence with no archive — why the evidence-preserving rollback is required",
  passed: lost.chunkIdentityRowsAffected === 4 && lost.chunkIdentityFieldValuesLost === 12 && lost.disclosureDispatchGenerationValuesLost === 1 && lost.digestGenerationValuesLost === 1 && lost.policyTableRowsLost === 1 && lost.recoverable === false,
};

report.checks = {
  compatibleRollbackPassed: report.compatibleRollback.passed,
  evidencePreservingRollbackPassed: report.evidencePreservingRollback.rollbackPassed,
  evidencePreservingRestorePassed: report.evidencePreservingRestore.restorePassed,
  destructiveLossMeasured: report.destructiveDropRollback.passed,
  migrationSha256Recorded64: /^[a-f0-9]{64}$/.test(report.files.migration.sha256),
};
report.allPassed = Object.values(report.checks).every(Boolean);
await pool.end();
await lossyPool.end();
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify({ allPassed: report.allPassed, checks: report.checks, compat: report.compatibleRollback, rollback: report.evidencePreservingRollback, restore: report.evidencePreservingRestore, destructive: report.destructiveDropRollback }, null, 2));
process.exit(report.allPassed ? 0 : 1);
