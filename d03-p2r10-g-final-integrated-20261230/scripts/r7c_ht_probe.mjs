// D-03 P2-R7-C — HT-01~08 이력 귀속 반례 실측 프로브 (순수 모듈, DB 불필요).
// usage: node r7c_ht_probe.mjs <module.mjs> <out.json> [label]
import { writeFileSync } from "node:fs";

const modulePath = process.argv[2];
const outPath = process.argv[3];
const label = process.argv[4] || "module";
const mod = await import(modulePath);
const { encodeCorrectionHistoryEnvelope, decodeCorrectionHistoryRecord, describeExtractionCorrectionHistory, resolveCorrectionRestoreTarget } = mod;

const R1 = "209912310000101";
const R2 = "209912310000202";
const D1 = 101;
const D2 = 202;
const draft = { legacyNote: "제출 초안", marketCapRatio: 10 };
const stored = { legacyNote: "실제 저장 결과", lowestAdjustmentPrice: 9000 };
const restored = { legacyNote: "복원 직후 저장 결과", lowestAdjustmentPrice: 9000 };
const t0 = new Date("2026-12-30T09:00:00.000Z");
const row = (id, correctedExtracted, overrides = {}) => ({
  id, receiptNo: R1, disclosureId: D1, previousExtracted: { legacyNote: "직전" }, correctedExtracted,
  reason: `사유 ${id}`, createdAt: new Date(t0.getTime() + id * 1000), ...overrides,
});
const editEnv = (o = {}) => encodeCorrectionHistoryEnvelope({ submittedDraft: draft, afterStored: stored, source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null, ...o });
const restoreEnv = (restoreOf, o = {}) => encodeCorrectionHistoryEnvelope({ submittedDraft: stored, afterStored: restored, source: "disclosure", operation: "RESTORE", restoreOfCorrectionId: restoreOf, ...o });
const checks = [];
const add = (id, desc, pass, detail) => checks.push({ id, desc, pass: Boolean(pass), detail });

/* HT-01 */
{
  const env = editEnv();
  const rows = [row(2, env)];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true })[0];
  const dec = resolveCorrectionRestoreTarget(rows[0], { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true, scopeRows: rows });
  add("HT-01", "동일 공시·동일 원천 정상 직접 스냅샷 → DIRECT_SNAPSHOT·restorable·복원 direct",
    d.restorable === true && d.afterStoredBasis === "DIRECT_SNAPSHOT" && dec.kind === "direct" && d.attributionStatus === "verified",
    { restorable: d.restorable, basis: d.afterStoredBasis, attributionStatus: d.attributionStatus ?? null, attributionIssue: d.attributionIssue ?? null, decision: dec.kind });
}
/* HT-02 */
{
  const env = editEnv({ source: "backfill" });
  const rows = [row(2, env)];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure", expectedReceiptNo: R1 })[0];
  const dec = resolveCorrectionRestoreTarget(rows[0], { expectedSource: "disclosure", expectedReceiptNo: R1, scopeRows: rows });
  add("HT-02", "동일 공시·다른 원천 → restorable=false·SOURCE_MISMATCH(귀속은 verified)",
    d.restorable === false && d.restoreBlockedReason === "SOURCE_MISMATCH" && dec.kind === "source_mismatch" && d.attributionStatus === "verified",
    { restorable: d.restorable, blocked: d.restoreBlockedReason, snapshotSource: d.snapshotSource, attributionStatus: d.attributionStatus ?? null, decision: dec.kind });
}
/* HT-03 */
{
  const envA = editEnv();
  const rows = [row(3, envA), row(2, envA), row(1, editEnv(), { receiptNo: R2, disclosureId: D2 })];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure" });
  const foreign = d[2];
  const dec = resolveCorrectionRestoreTarget(row(2, envA, { receiptNo: R2 }), { expectedSource: "disclosure", expectedReceiptNo: R1 });
  add("HT-03", "다른 공시(접수번호·공시 id)의 이력이 섞여 연결 → 범위 불일치 격리·restorable=false·복원 거부",
    foreign.restorable === false && foreign.afterStored === null && foreign.restoreBlockedReason === "ATTRIBUTION_MISMATCH"
      && foreign.attributionIssue === "RECEIPT_SCOPE_MISMATCH" && dec.kind === "unverified" && dec.issue === "RECEIPT_SCOPE_MISMATCH",
    { foreignRow: { restorable: foreign.restorable, basis: foreign.afterStoredBasis, afterStored: foreign.afterStored,
      blocked: foreign.restoreBlockedReason, attributionStatus: foreign.attributionStatus ?? null, attributionIssue: foreign.attributionIssue ?? null },
      resolve: { kind: dec.kind, issue: dec.issue ?? null } });
}
/* HT-04 */
{
  const r10 = row(10, restoreEnv(7));
  const rows = [r10, row(9, editEnv()), row(8, editEnv())];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure", expectedReceiptNo: R1, scopeComplete: true })[0];
  const dec = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, scopeRows: rows, scopeComplete: true });
  add("HT-04", "선행 ID이지만 실제 대상 이력 부재(scopeComplete) → RESTORE_TARGET_MISSING·restorable=false·복원 거부",
    d.restorable === false && d.afterStored === null && d.attributionIssue === "RESTORE_TARGET_MISSING" && dec.kind === "unverified" && dec.issue === "RESTORE_TARGET_MISSING",
    { restorable: d.restorable, basis: d.afterStoredBasis, afterStored: d.afterStored, attributionStatus: d.attributionStatus ?? null,
      attributionIssue: d.attributionIssue ?? null, decision: { kind: dec.kind, issue: dec.issue ?? null } });
}
/* HT-05 */
{
  const r10 = row(10, restoreEnv(7));
  const rows = [r10, row(9, editEnv()), row(7, editEnv(), { receiptNo: R2, disclosureId: D2 })];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure" })[0];
  const dec = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, scopeRows: rows });
  add("HT-05", "선행 ID이지만 다른 공시의 이력 참조 → RESTORE_TARGET_FOREIGN_SCOPE·restorable=false·복원 거부",
    d.restorable === false && d.attributionIssue === "RESTORE_TARGET_FOREIGN_SCOPE" && dec.kind === "unverified" && dec.issue === "RESTORE_TARGET_FOREIGN_SCOPE",
    { restorable: d.restorable, afterStored: d.afterStored, attributionStatus: d.attributionStatus ?? null, attributionIssue: d.attributionIssue ?? null,
      decision: { kind: dec.kind, issue: dec.issue ?? null } });
}
/* HT-06 */
{
  const r10 = row(10, restoreEnv(7, { source: "disclosure" }));
  const rows = [r10, row(7, editEnv({ source: "backfill" }))];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure", expectedReceiptNo: R1 })[0];
  const dec = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, scopeRows: rows });
  add("HT-06", "이전 저장 이력(backfill)과 복원 봉투(disclosure)의 출처 불일치 → RESTORE_SOURCE_ATTRIBUTION_MISMATCH·복원 거부",
    d.restorable === false && d.attributionIssue === "RESTORE_SOURCE_ATTRIBUTION_MISMATCH" && dec.kind === "unverified" && dec.issue === "RESTORE_SOURCE_ATTRIBUTION_MISMATCH",
    { restorable: d.restorable, afterStored: d.afterStored, attributionStatus: d.attributionStatus ?? null, attributionIssue: d.attributionIssue ?? null,
      decision: { kind: dec.kind, issue: dec.issue ?? null } });
}
/* HT-07 */
{
  const env = editEnv();
  const noIdRow = { receiptNo: R1, disclosureId: D1, previousExtracted: { legacyNote: "직전" }, correctedExtracted: env, reason: "사유", createdAt: t0 };
  const d = describeExtractionCorrectionHistory([noIdRow], { expectedSource: "disclosure" })[0];
  const raw = decodeCorrectionHistoryRecord({ correctedExtracted: env });
  const dec = resolveCorrectionRestoreTarget({ correctedExtracted: env }, { expectedSource: "disclosure", hasLaterRow: true });
  add("HT-07", "이력 ID 없는 호출부 → describe fail-closed(ROW_IDENTITY_ABSENT·restorable=false), resolve 는 direct + 귀속 미검증 플래그",
    d.restorable === false && d.afterStored === null && d.attributionIssue === "ROW_IDENTITY_ABSENT" && raw.kind === "direct"
      && dec.kind === "direct" && dec.attributionStatus === "unverified" && dec.attributionIssue === "ROW_IDENTITY_ABSENT",
    { describe: { restorable: d.restorable, afterStored: d.afterStored, attributionStatus: d.attributionStatus ?? null, attributionIssue: d.attributionIssue ?? null },
      decode: raw.kind, resolve: { kind: dec.kind, attributionStatus: dec.attributionStatus ?? null, attributionIssue: dec.attributionIssue ?? null } });
}
/* HT-08 */
{
  const rows = [row(4, restoreEnv(3)), row(3, editEnv()), row(2, { legacyNote: "레거시 #2" }), row(1, { legacyNote: "레거시 #1" })];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure", expectedReceiptNo: R1, scopeComplete: true });
  add("HT-08", "레거시·신규 혼재 조회 → 신규는 verified direct, 레거시는 추정 근거·not_applicable 로 분리 유지",
    d[0].restorable === true && d[1].restorable === true && d[0].attributionStatus === "verified" && d[1].attributionStatus === "verified"
      && d[2].restorable === false && d[3].restorable === false && d[2].attributionStatus === "not_applicable"
      && d[2].afterStoredBasis === "NEXT_BEFORE_INFERRED" && d[3].afterStoredBasis === "NEXT_BEFORE_INFERRED" && d[0].restoreOfCorrectionId === 3,
    d.map((x) => ({ id: x.id, restorable: x.restorable, basis: x.afterStoredBasis, attributionStatus: x.attributionStatus ?? null, attributionIssue: x.attributionIssue ?? null })));
}

const result = { label, modulePath, at: new Date().toISOString(), checks,
  summary: { total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length,
    failed: checks.filter((c) => !c.pass).map((c) => c.id) } };
writeFileSync(outPath, JSON.stringify(result, null, 2) + "\n");
for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.desc}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 500)}`));
console.log("SUMMARY", JSON.stringify(result.summary));
process.exit(result.summary.fail === 0 ? 0 : 1);
