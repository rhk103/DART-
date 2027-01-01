import pg from "/workspace/.tmp/d03_track_d_work/D/node_modules/pg/lib/index.js";
import { writeFileSync } from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const distDir = process.argv[2] ?? "/workspace/.tmp/d03_track_d_work/D/artifacts/api-server/dist";
const outPath = process.argv[3] ?? "/workspace/.tmp/d03_track_d_work/db_logs/08-logical-key-collision-audit.json";
const imp = (rel) => import(pathToFileURL(path.join(distDir, rel)).href);
const idem = await imp("dart-bot/idempotency.mjs");
const elig = await imp("dart-bot/disclosure-eligibility.mjs");

const client = new pg.Client({ connectionString: process.env.DATABASE_URL });
await client.connect();
const disclosures = (await client.query(`
  select id, receipt_no, to_char(report_date, 'YYYY-MM-DD') as report_date, title, category, category_code, corp_code, status, extracted
    from dart_disclosures
`)).rows;

const keyById = new Map();
const keyGroups = new Map();
let hexOk = 0;
let explicitIdentityRows = 0;
for (const row of disclosures) {
  const key = idem.logicalKeyForDisclosureRow({
    receiptNo: row.receipt_no, reportDate: row.report_date, category: row.category,
    categoryCode: row.category_code, corpCode: row.corp_code, extracted: row.extracted,
  });
  if (/^[0-9a-f]{64}$/.test(key)) hexOk += 1;
  keyById.set(Number(row.id), key);
  const list = keyGroups.get(key) ?? [];
  list.push(row);
  keyGroups.set(key, list);
  if (idem.hasExplicitEventIdentity(row.extracted)) explicitIdentityRows += 1;
}

let dupGroupsAll = 0, dupRowsAll = 0, dupGroupsExplicit = 0;
let sentSendingDupEventCandidates = 0;
for (const [, rows] of keyGroups) {
  if (rows.length > 1) {
    dupGroupsAll += 1;
    dupRowsAll += rows.length;
    if (rows.filter((r) => idem.hasExplicitEventIdentity(r.extracted)).length > 1) dupGroupsExplicit += 1;
  }
  const sentOrSending = rows.filter((r) => r.status === "sent" || r.status === "sending");
  if (rows.length > 1 && sentOrSending.length > 0) {
    for (const r of rows) {
      if ((r.status === "sent" || r.status === "sending")) continue;
      if (!idem.hasExplicitEventIdentity(r.extracted)) continue;
      // 같은 키의 다른 sent/sending 행(접수번호 다름)이 있으면 발송 게이트 DUPLICATE_EVENT 후보.
      if (sentOrSending.some((s) => s.receipt_no !== r.receipt_no)) sentSendingDupEventCandidates += 1;
    }
  }
}

const chunks = (await client.query(`
  select id, disclosure_id, receipt_no, chunk_index, status, generation, logical_key
    from dart_telegram_chunks
`)).rows;
const byReceipt = new Map(disclosures.map((r) => [r.receipt_no, Number(r.id)]));
let resolvable = 0, unresolvable = 0;
const chunkGroup = new Map();
for (const chunk of chunks) {
  const did = chunk.disclosure_id !== null ? Number(chunk.disclosure_id) : (chunk.receipt_no ? byReceipt.get(chunk.receipt_no) : undefined);
  const key = did !== undefined ? keyById.get(did) : undefined;
  if (!key) { unresolvable += 1; continue; }
  resolvable += 1;
  const g = `${key}#${chunk.chunk_index}`;
  chunkGroup.set(g, (chunkGroup.get(g) ?? 0) + 1);
}
let collisionGroups = 0, collisionExtraRows = 0, maxPerGroup = 0;
for (const [, count] of chunkGroup) {
  if (count > 1) { collisionGroups += 1; collisionExtraRows += count - 1; }
  if (count > maxPerGroup) maxPerGroup = count;
}

// 통합 계약 확인: Track A 입력 이름과 Track C 입력 이름이 같은 키를 내는가(첫 행 샘플).
const sample = disclosures[0];
const sampleKeyC = idem.computeLogicalKey({
  corpCode: sample.corp_code ?? "", eventFamily: sample.category_code || sample.category || "disclosure",
  rceptDate: String(sample.receipt_no ?? "").slice(0, 8), trancheSignature: "x",
});
const sampleKeyA = elig.computeLogicalKey({
  corpCode: sample.corp_code ?? "", eventFamily: sample.category_code || sample.category || "disclosure",
  rceptDtOrEventDate: String(sample.receipt_no ?? "").slice(0, 8), canonicalTrancheSignature: "x",
});

// 적격성 게이트 전수 집계(현재 시각 2027-01-01 KST 기준) — dart_disclosures 전체를 evaluateDisclosureEligibility 로 평가.
const today = "2027-01-01";
const verdictBuckets = {};
const verdictCodes = {};
let ineligible = 0;
for (const row of disclosures) {
  const verdict = elig.evaluateDisclosureEligibility(row, { today });
  if (!verdict.eligible) {
    ineligible += 1;
    verdictBuckets[verdict.statusBucket] = (verdictBuckets[verdict.statusBucket] ?? 0) + 1;
    for (const code of verdict.reasonCodes) verdictCodes[code] = (verdictCodes[code] ?? 0) + 1;
  }
}

const report = {
  schema: "d03-track-d-logical-key-collision-audit-v1",
  executedAt: new Date().toISOString(),
  disclosures: {
    total: disclosures.length,
    hexKeyOk: hexOk,
    explicitEventIdentityRows: explicitIdentityRows,
    duplicateLogicalKeyGroupsAll: dupGroupsAll,
    duplicateLogicalKeyRowsAll: dupRowsAll,
    duplicateLogicalKeyGroupsWithExplicitIdentity: dupGroupsExplicit,
    sentSendingDuplicateEventCandidates: sentSendingDupEventCandidates,
  },
  chunks: {
    total: chunks.length,
    resolvableParentKey: resolvable,
    unresolvableParentKey: unresolvable,
    autoGenerationZero: chunks.filter((c) => Number(c.generation) === 0).length,
    existingNonNullLogicalKey: chunks.filter((c) => c.logical_key !== null).length,
    logicalKeyChunkIndexCollisionGroups: collisionGroups,
    logicalKeyChunkIndexCollisionExtraRows: collisionExtraRows,
    maxRowsPerLogicalChunk: maxPerGroup,
    collisionZero: collisionGroups === 0,
  },
  contractEquivalence: {
    trackAInputEqualsTrackCInput: sampleKeyA === sampleKeyC,
    keyLength: sampleKeyC.length,
  },
  eligibilityScan: {
    today,
    disclosuresTotal: disclosures.length,
    eligible: disclosures.length - ineligible,
    ineligible,
    ineligibleBuckets: verdictBuckets,
    ineligibleReasonCodes: verdictCodes,
  },
};
writeFileSync(outPath, JSON.stringify(report, null, 2));
console.error(JSON.stringify(report, null, 2));
await client.end();
