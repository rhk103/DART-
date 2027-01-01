#!/usr/bin/env node
/**
 * D-03 P2-R6-C — 정정 이력 봉투 v2 롤백 안전 가드 (무DDL 다운그레이드 도구).
 *
 * 이전 버전 코드(HEAD·R4-G 이전)는 `dart_disclosure_extraction_corrections.corrected_extracted` 를
 * 그대로 제출 초안으로 읽는다. 무DDL 봉투 v2 가 남아 있는 DB 로 이전 코드를 되돌리면 봉투 객체가
 * 관리자 초안으로 오인되고(HEAD 구 UI 복구는 봉투를 보고서 extracted 에 저장할 수 있음) 위험하다.
 *
 * 이 도구는 봉투가 남아 있는지 판정(check)하고, 롤백 전에 직접 스냅샷 봉투를 그 `submittedDraft` 로
 * 다운그레이드(downgrade)하며 원 봉투를 아카이브(backup jsON + sha256)한 뒤 되돌릴 수 있게 한다(restore-backup).
 * 판정 로직 자체는 제품 모듈(`dist/lib/correction-history-snapshot.mjs`)의
 * `classifyCorrectionHistoryRowForRollback`·`summarizeCorrectionHistoryRollback` 을 그대로 쓴다.
 *
 * 사용:
 *   node rollback_guard.mjs --dsn postgres://... --module <api>/dist/lib/correction-history-snapshot.mjs \
 *        --pg-module <api>/package.json --mode check
 *   ... --mode downgrade --backup rollback-backup.json [--allow-untrusted]
 *   ... --mode restore-backup --backup rollback-backup.json
 *
 * 종료코드: 0 안전/완료 · 2 봉투 잔존(무다운그레이드 롤백 불가) · 3 비신뢰 봉투로 차단 · 1 오류
 */
import { createRequire } from "node:module";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

function arg(name, fallback = null) {
  const i = process.argv.indexOf(`--${name}`);
  if (i >= 0 && i + 1 < process.argv.length) return process.argv[i + 1];
  return fallback;
}
function flag(name) { return process.argv.includes(`--${name}`); }
const out = (obj, code) => { process.stdout.write(JSON.stringify(obj) + "\n"); process.exit(code); };

const dsn = arg("dsn") || process.env.DATABASE_URL;
const modulePath = arg("module");
const pgModulePath = arg("pg-module");
const mode = arg("mode", "check");
const backupPath = arg("backup");
if (!dsn || !modulePath || !pgModulePath) {
  out({ error: "usage: rollback_guard.mjs --dsn URL --module dist/lib/correction-history-snapshot.mjs --pg-module <api>/package.json --mode check|downgrade|restore-backup [--backup FILE] [--allow-untrusted]" }, 1);
}
const requireFromApi = createRequire(pgModulePath);
const pg = requireFromApi("pg");
const snap = await import(pathToFileURL(modulePath).href);
const {
  classifyCorrectionHistoryRowForRollback,
  summarizeCorrectionHistoryRollback,
} = snap;

const hasEnvelopeMarker = (v) => Boolean(v) && typeof v === "object" && !Array.isArray(v)
  && Object.prototype.hasOwnProperty.call(v, "__d03CorrectionHistory");

const client = new pg.Client({ connectionString: dsn });
await client.connect();
try {
  const selectAll = async () => (await client.query(
    `SELECT id, receipt_no, corrected_extracted FROM dart_disclosure_extraction_corrections ORDER BY id ASC`,
  )).rows.map((r) => ({ id: r.id, receiptNo: r.receipt_no, correctedExtracted: r.corrected_extracted }));

  if (mode === "check") {
    const records = await selectAll();
    const summary = summarizeCorrectionHistoryRollback(records);
    const plans = records
      .map((r) => ({ record: r, action: classifyCorrectionHistoryRowForRollback(r) }))
      .filter((x) => x.action.kind !== "keep_legacy")
      .map((x) => ({
        id: x.record.id,
        kind: x.action.kind,
        issue: x.action.kind === "block_untrusted" ? x.action.issue : null,
      }));
    out({ mode, summary, nonLegacyRows: plans, rollbackAllowed: summary.rollbackSafeWithoutDowngrade }, summary.rollbackSafeWithoutDowngrade ? 0 : 2);
  }

  if (mode === "downgrade") {
    if (!backupPath) out({ error: "--backup FILE required for downgrade" }, 1);
    const records = await selectAll();
    const summary = summarizeCorrectionHistoryRollback(records);
    const plans = records.map((record) => ({ record, action: classifyCorrectionHistoryRowForRollback(record) }));
    const blocking = plans.filter((x) => x.action.kind === "block_untrusted");
    const unblockable = blocking.filter((x) => !x.action.fallbackDraft);
    if ((blocking.length > 0 && !flag("allow-untrusted")) || unblockable.length > 0) {
      out({
        mode, blocked: true, summary,
        reason: unblockable.length > 0
          ? "비신뢰 봉투 중 대체 초안(submittedDraft)이 없는 행이 있어 자동 다운그레이드할 수 없습니다."
          : "비신뢰 봉투가 있어 기본 차단합니다(--allow-untrusted 로 submittedDraft 대체 강제 가능).",
        blocking: blocking.map((x) => ({ id: x.record.id, issue: x.action.issue, hasFallbackDraft: Boolean(x.action.fallbackDraft) })),
      }, 3);
    }
    const backupRows = [];
    for (const { record, action } of plans) {
      if (action.kind === "keep_legacy") continue;
      backupRows.push({
        id: record.id,
        receiptNo: record.receiptNo,
        action: action.kind,
        issue: action.kind === "block_untrusted" ? action.issue : null,
        originalCorrectedExtracted: record.correctedExtracted,
        downgradedDraft: action.kind === "downgrade_to_draft" ? action.draft : action.fallbackDraft,
      });
    }
    const payload = { version: 1, generatedAt: new Date().toISOString(), rows: backupRows };
    const payloadText = JSON.stringify(payload);
    const sha256 = createHash("sha256").update(payloadText).digest("hex");
    await client.query("BEGIN");
    try {
      for (const row of backupRows) {
        const res = await client.query(
          `UPDATE dart_disclosure_extraction_corrections
              SET corrected_extracted = $2::jsonb
            WHERE id = $1 AND corrected_extracted = $3::jsonb`,
          [row.id, JSON.stringify(row.downgradedDraft), JSON.stringify(row.originalCorrectedExtracted)],
        );
        if (res.rowCount !== 1) throw new Error(`row ${row.id} changed concurrently (rowCount=${res.rowCount})`);
      }
      await client.query("COMMIT");
    } catch (error) {
      await client.query("ROLLBACK");
      throw error;
    }
    writeFileSync(backupPath, JSON.stringify({ ...payload, sha256 }, null, 2) + "\n");
    const after = await selectAll();
    const remainingEnvelopes = after.filter((r) => hasEnvelopeMarker(r.correctedExtracted)).length;
    const summaryAfter = summarizeCorrectionHistoryRollback(after);
    out({
      mode, downgraded: backupRows.length, backup: backupPath, backupSha256: sha256,
      summaryBefore: summary, summaryAfter, remainingEnvelopeRows: remainingEnvelopes,
      rollbackAllowed: remainingEnvelopes === 0,
    }, remainingEnvelopes === 0 ? 0 : 1);
  }

  if (mode === "restore-backup") {
    if (!backupPath) out({ error: "--backup FILE required for restore-backup" }, 1);
    const backup = JSON.parse(readFileSync(backupPath, "utf8"));
    const { sha256, ...payload } = backup;
    const actual = createHash("sha256").update(JSON.stringify(payload)).digest("hex");
    if (actual !== sha256) out({ error: "backup sha256 mismatch", expected: sha256, actual }, 1);
    let restored = 0;
    const mismatches = [];
    await client.query("BEGIN");
    try {
      for (const row of payload.rows) {
        const res = await client.query(
          `UPDATE dart_disclosure_extraction_corrections
              SET corrected_extracted = $2::jsonb
            WHERE id = $1 AND corrected_extracted = $3::jsonb`,
          [row.id, JSON.stringify(row.originalCorrectedExtracted), JSON.stringify(row.downgradedDraft)],
        );
        if (res.rowCount === 1) restored += 1; else mismatches.push(row.id);
      }
      await client.query("COMMIT");
    } catch (error) {
      await client.query("ROLLBACK");
      throw error;
    }
    out({ mode, restored, mismatches, backupSha256: sha256 }, mismatches.length === 0 ? 0 : 1);
  }

  out({ error: `unknown mode ${mode}` }, 1);
} finally {
  await client.end().catch(() => {});
}
