// D-03 P2-R8-C — HT-01~22 (R7-C 01~08 + v8.38 추가 09~22) 이력 귀속 반례 프로브 (순수 모듈, DB 불필요).
// usage: node r8c_ht_probe.mjs <module.mjs> <out.json> [label]
import { writeFileSync } from "node:fs";

const modulePath = process.argv[2];
const outPath = process.argv[3];
const label = process.argv[4] || "module";
let mod;
try {
  mod = await import(modulePath);
} catch (error) {
  console.error(`IMPORT FAILED: ${error.message}`);
  process.exit(2);
}
const {
  encodeCorrectionHistoryEnvelope, decodeCorrectionHistoryRecord,
  describeExtractionCorrectionHistory, resolveCorrectionRestoreTarget, isCorrectionRestoreAuthorized,
} = mod;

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
const add = (id, desc, pass, detail, opts = {}) => checks.push({ id, desc, pass: Boolean(pass), detail, ...(opts.knownLimitation ? { knownLimitation: true } : {}) });

/* HT-01 */
{
  const env = editEnv();
  const rows = [row(2, env)];
  const ctx = { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true };
  const d = describeExtractionCorrectionHistory(rows, ctx)[0];
  const dec = resolveCorrectionRestoreTarget(rows[0], { ...ctx, scopeRows: rows });
  add("HT-01", "동일 공시·동일 원천 정상 직접 스냅샷 → verified·DIRECT_SNAPSHOT·restorable·복원 direct(authorized)",
    d.restorable === true && d.afterStoredBasis === "DIRECT_SNAPSHOT" && d.attributionStatus === "verified"
      && dec.kind === "direct" && dec.attributionStatus === "verified" && dec.authorized === true,
    { restorable: d.restorable, basis: d.afterStoredBasis, attributionStatus: d.attributionStatus, decision: dec.kind, authorized: dec.authorized });
}
/* HT-02 */
{
  const env = editEnv({ source: "backfill" });
  const rows = [row(2, env)];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure", expectedReceiptNo: R1 })[0];
  const dec = resolveCorrectionRestoreTarget(rows[0], { expectedSource: "disclosure", expectedReceiptNo: R1, scopeRows: rows });
  add("HT-02", "동일 공시·다른 원천 → restorable=false·SOURCE_MISMATCH(귀속 verified)",
    d.restorable === false && d.restoreBlockedReason === "SOURCE_MISMATCH" && dec.kind === "source_mismatch" && d.attributionStatus === "verified",
    { restorable: d.restorable, blocked: d.restoreBlockedReason, decision: dec.kind });
}
/* HT-03 */
{
  const envA = editEnv();
  const rows = [row(3, envA), row(2, envA), row(1, editEnv(), { receiptNo: R2, disclosureId: D2 })];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure" });
  const dec = resolveCorrectionRestoreTarget(row(2, envA, { receiptNo: R2 }), { expectedSource: "disclosure", expectedReceiptNo: R1 });
  add("HT-03", "다른 공시 이력이 섞여 연결 → 범위 불일치 격리·restorable=false·복원 거부",
    d[2].restorable === false && d[2].afterStored === null && d[2].restoreBlockedReason === "ATTRIBUTION_MISMATCH"
      && d[2].attributionIssue === "RECEIPT_SCOPE_MISMATCH" && dec.kind === "unverified" && dec.issue === "RECEIPT_SCOPE_MISMATCH",
    { foreign: { restorable: d[2].restorable, issue: d[2].attributionIssue }, resolve: { kind: dec.kind, issue: dec.issue } });
}
/* HT-04 */
{
  const r10 = row(10, restoreEnv(7));
  const rows = [r10, row(9, editEnv()), row(8, editEnv())];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure", expectedReceiptNo: R1, scopeComplete: true })[0];
  const dec = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, scopeRows: rows, scopeComplete: true });
  add("HT-04", "선행 ID이지만 대상 이력 부재(scopeComplete) → RESTORE_TARGET_MISSING·restorable=false·복원 거부",
    d.restorable === false && d.afterStored === null && d.attributionIssue === "RESTORE_TARGET_MISSING" && dec.kind === "unverified" && dec.issue === "RESTORE_TARGET_MISSING",
    { restorable: d.restorable, issue: d.attributionIssue, decision: { kind: dec.kind, issue: dec.issue } });
}
/* HT-05 */
{
  const r10 = row(10, restoreEnv(7));
  const rows = [r10, row(9, editEnv()), row(7, editEnv(), { receiptNo: R2, disclosureId: D2 })];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure", expectedReceiptNo: R1 })[0];
  const dec = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, scopeRows: rows });
  add("HT-05", "선행 ID이지만 다른 공시의 이력 참조 → RESTORE_TARGET_FOREIGN_SCOPE·복원 거부",
    d.restorable === false && d.attributionIssue === "RESTORE_TARGET_FOREIGN_SCOPE" && dec.kind === "unverified" && dec.issue === "RESTORE_TARGET_FOREIGN_SCOPE",
    { issue: d.attributionIssue, decision: { kind: dec.kind, issue: dec.issue } });
}
/* HT-06 */
{
  const r10 = row(10, restoreEnv(7, { source: "disclosure" }));
  const rows = [r10, row(7, editEnv({ source: "backfill" }))];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure", expectedReceiptNo: R1 })[0];
  const dec = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, scopeRows: rows });
  add("HT-06", "복원 대상 원천 불일치 → RESTORE_SOURCE_ATTRIBUTION_MISMATCH·복원 거부",
    d.restorable === false && d.attributionIssue === "RESTORE_SOURCE_ATTRIBUTION_MISMATCH" && dec.kind === "unverified" && dec.issue === "RESTORE_SOURCE_ATTRIBUTION_MISMATCH",
    { issue: d.attributionIssue, decision: { kind: dec.kind, issue: dec.issue } });
}
/* HT-07 */
{
  const env = editEnv();
  const noIdRow = { receiptNo: R1, disclosureId: D1, previousExtracted: { legacyNote: "직전" }, correctedExtracted: env, reason: "사유", createdAt: t0 };
  const d = describeExtractionCorrectionHistory([noIdRow], { expectedSource: "disclosure" })[0];
  const raw = decodeCorrectionHistoryRecord({ correctedExtracted: env });
  const dec = resolveCorrectionRestoreTarget({ correctedExtracted: env }, { expectedSource: "disclosure", hasLaterRow: true });
  add("HT-07", "이력 ID 없는 호출 → describe fail-closed, resolve 는 내용 direct 유지 + 귀속 미검증·비권한(authorized=false)",
    d.restorable === false && d.afterStored === null && d.attributionIssue === "ROW_IDENTITY_ABSENT" && raw.kind === "direct"
      && dec.kind === "direct" && dec.attributionStatus === "unverified" && dec.attributionIssue === "ROW_IDENTITY_ABSENT"
      && dec.authorized === false && isCorrectionRestoreAuthorized(dec) === false,
    { describe: { restorable: d.restorable, issue: d.attributionIssue }, resolve: { kind: dec.kind, attributionStatus: dec.attributionStatus, authorized: dec.authorized } });
}
/* HT-08 */
{
  const rows = [row(4, restoreEnv(3)), row(3, editEnv()), row(2, { legacyNote: "레거시 #2" }), row(1, { legacyNote: "레거시 #1" })];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure", expectedReceiptNo: R1, scopeComplete: true });
  add("HT-08", "레거시·신규 혼재 조회 → 신규 verified direct, 레거시 추정 근거·not_applicable 분리",
    d[0].restorable === true && d[1].restorable === true && d[0].attributionStatus === "verified" && d[1].attributionStatus === "verified"
      && d[2].restorable === false && d[3].restorable === false && d[2].attributionStatus === "not_applicable"
      && d[2].afterStoredBasis === "NEXT_BEFORE_INFERRED" && d[0].restoreOfCorrectionId === 3,
    d.map((x) => ({ id: x.id, restorable: x.restorable, attributionStatus: x.attributionStatus, issue: x.attributionIssue })));
}
/* HT-09: RESTORE 대상이 조회 범위 안에 존재(실제 라우트 호출은 r8c_route_verify에서 HTTP로 실측) */
{
  const r10 = row(10, restoreEnv(7));
  const rows = [r10, row(7, editEnv())];
  const ctx = { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true, scopeRows: rows };
  const d = describeExtractionCorrectionHistory(rows, { ...ctx, scopeRows: undefined })[0];
  const dec = resolveCorrectionRestoreTarget(r10, ctx);
  add("HT-09", "RESTORE 대상이 범위 안에 존재 → 대상 직접 검증·verified·복원 direct(authorized)",
    d.attributionStatus === "verified" && d.restorable === true && dec.kind === "direct" && dec.authorized === true,
    { attributionStatus: d.attributionStatus, decision: dec.kind, authorized: dec.authorized });
}
/* HT-10: 51번째 이후(목록 밖) 대상이라도 정확 조회로 범위에 넣으면 복원 가능 */
{
  const r100 = row(100, restoreEnv(2));
  const bigList = Array.from({ length: 50 }, (_, i) => row(99 - i, editEnv())); // 최근 50건(대상 2 없음)
  const dLoose = describeExtractionCorrectionHistory([r100, ...bigList], { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: false })[0];
  const dec = resolveCorrectionRestoreTarget(r100, { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true, scopeRows: [r100, row(2, editEnv())] });
  // 범위 밖 partial 상태에서는 직접 복원 결정을 내리지 않는다(EXT-R7-09/10).
  const looseDec = resolveCorrectionRestoreTarget(r100, { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: false });
  add("HT-10", "대상이 목록(최근 50건) 밖 → 조회는 partial·restorable=false 로 숨김, 참조 대상 정확 조회 시 복원 가능(verified)",
    dLoose.attributionStatus === "partial" && dLoose.restorable === false && dLoose.afterStored === null
      && dec.kind === "direct" && dec.authorized === true
      && looseDec.kind === "unverified" && looseDec.issue === "RESTORE_TARGET_OUT_OF_VIEW",
    { loose: { attributionStatus: dLoose.attributionStatus, restorable: dLoose.restorable, issue: dLoose.attributionIssue },
      exact: { kind: dec.kind, authorized: dec.authorized }, looseDecision: { kind: looseDec.kind, issue: looseDec.issue } });
}
/* HT-11: 참조된 이전 이력이 실제로 없음 → partial(조회)과 구분해 복원 거부 */
{
  const r10 = row(10, restoreEnv(7));
  const dStrict = describeExtractionCorrectionHistory([r10], { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true })[0];
  const dPartial = describeExtractionCorrectionHistory([r10], { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: false })[0];
  const dec = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true, scopeRows: [r10] });
  add("HT-11", "참조 이력 부재(완전성 보증) → RESTORE_TARGET_MISSING 거부, 완전성 미보증 조회 partial 은 restorable=false 로 은닉",
    dStrict.attributionIssue === "RESTORE_TARGET_MISSING" && dStrict.restorable === false
      && dPartial.attributionStatus === "partial" && dPartial.restorable === false && dPartial.afterStored === null
      && dec.kind === "unverified" && dec.issue === "RESTORE_TARGET_MISSING",
    { strictIssue: dStrict.attributionIssue, partial: { status: dPartial.attributionStatus, restorable: dPartial.restorable }, decision: { kind: dec.kind, issue: dec.issue } });
}
/* HT-12: 같은 공시 ID·다른 접수번호 → 불일치 차단 */
{
  const env = editEnv();
  const d = describeExtractionCorrectionHistory([row(2, env, { receiptNo: R2 })], { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1 })[0];
  const dec = resolveCorrectionRestoreTarget(row(2, env, { receiptNo: R2 }), { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1 });
  add("HT-12", "같은 공시 ID·다른 접수번호 → RECEIPT_SCOPE_MISMATCH 차단",
    d.attributionIssue === "RECEIPT_SCOPE_MISMATCH" && d.restorable === false && dec.kind === "unverified" && dec.issue === "RECEIPT_SCOPE_MISMATCH",
    { issue: d.attributionIssue, decision: { kind: dec.kind, issue: dec.issue } });
}
/* HT-13: 같은 접수번호·다른 공시 ID → 차단 */
{
  const env = editEnv();
  const d = describeExtractionCorrectionHistory([row(2, env, { disclosureId: D2 })], { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1 })[0];
  const dec = resolveCorrectionRestoreTarget(row(2, env, { disclosureId: D2 }), { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1 });
  add("HT-13", "같은 접수번호·다른 공시 ID → DISCLOSURE_SCOPE_MISMATCH 차단",
    d.attributionIssue === "DISCLOSURE_SCOPE_MISMATCH" && d.restorable === false && dec.kind === "unverified" && dec.issue === "DISCLOSURE_SCOPE_MISMATCH",
    { issue: d.attributionIssue, decision: { kind: dec.kind, issue: dec.issue } });
}
/* HT-14: 기대 공시 ID 있음·실제 반환 행 disclosureId 누락 → 귀속 미입증 */
{
  const env = editEnv();
  const d = describeExtractionCorrectionHistory([row(2, env, { disclosureId: null })], { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1 })[0];
  const dec = resolveCorrectionRestoreTarget(row(2, env, { disclosureId: null }), { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1 });
  const r10 = row(10, restoreEnv(7));
  const decTargetNull = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true, scopeRows: [r10, row(7, editEnv(), { disclosureId: null })] });
  add("HT-14", "기대 공시 ID 있는데 행/대상 disclosureId 누락 → DISCLOSURE_IDENTITY_ABSENT(비교 생략 금지)",
    d.attributionIssue === "DISCLOSURE_IDENTITY_ABSENT" && d.restorable === false && dec.kind === "unverified" && dec.issue === "DISCLOSURE_IDENTITY_ABSENT"
      && decTargetNull.kind === "unverified" && decTargetNull.issue === "DISCLOSURE_IDENTITY_ABSENT",
    { issue: d.attributionIssue, decision: { kind: dec.kind, issue: dec.issue }, targetNull: { kind: decTargetNull.kind, issue: decTargetNull.issue } });
}
/* HT-15: 접수번호 최빈값 동률 → 정상 확정 금지 */
{
  const env = editEnv();
  const rows = [row(2, env, { receiptNo: R1 }), row(1, env, { receiptNo: R2 })];
  const d = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure" });
  const dec = resolveCorrectionRestoreTarget(rows[0], { expectedSource: "disclosure", scopeRows: rows });
  add("HT-15", "접수번호 최빈값 동률 → RECEIPT_SCOPE_AMBIGUOUS(정상 확정 금지)·restorable=false·복원 거부",
    d.every((x) => x.attributionStatus === "unverified" && x.attributionIssue === "RECEIPT_SCOPE_AMBIGUOUS" && x.restorable === false && x.afterStored === null)
      && dec.kind === "unverified" && dec.issue === "RECEIPT_SCOPE_AMBIGUOUS",
    { statuses: d.map((x) => ({ id: x.id, status: x.attributionStatus, issue: x.attributionIssue, restorable: x.restorable })), decision: { kind: dec.kind, issue: dec.issue } });
}
/* HT-16: 같은 ID 중복된 범위 배열 → Map 마지막 행 자동 선택 금지 */
{
  const r10 = row(10, restoreEnv(7));
  const duplicateTargetA = row(7, editEnv());
  const duplicateTargetB = row(7, editEnv({ source: "backfill" }));
  const dec = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true, scopeRows: [r10, duplicateTargetA, duplicateTargetB] });
  add("HT-16", "같은 ID 중복 범위 배열 → SCOPE_ROWS_DUPLICATE(마지막 행 자동 선택 금지)·복원 거부",
    dec.kind === "unverified" && dec.issue === "SCOPE_ROWS_DUPLICATE", { kind: dec.kind, issue: dec.issue });
}
/* HT-17: 다른 공시의 EDIT 봉투가 잘못 복사된 행 — v2 씰은 내용만 보호(행·공시 결박 없음) 한계 표시 */
{
  const env = editEnv();
  const d = describeExtractionCorrectionHistory([row(2, env)], { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true })[0];
  add("HT-17", "다른 공시 EDIT 봉투 복사 — v2 씰은 내용 결박만(attributionBinding=V2_CONTENT_ONLY) · 행 메타 일치 시 탐지 불가 한계 공개",
    d.attributionBinding === "V2_CONTENT_ONLY" && d.attributionStatus === "verified",
    { attributionBinding: d.attributionBinding, attributionStatus: d.attributionStatus,
      limitation: "v2 seal binds envelope content only; row/disclosure provenance binding requires a future envelope v3 (v8.38 §11.4 C)" },
    { knownLimitation: true });
}
/* HT-18: RESTORE가 또 다른 RESTORE를 참조 — 직접 대상이 범위 안 직접 스냅샷이면 허용(1단계), 범위 밖이면 거부 */
{
  const r10 = row(10, restoreEnv(9));
  const r9 = row(9, restoreEnv(8));
  const r8 = row(8, editEnv());
  const inScope = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true, scopeRows: [r10, r9, r8] });
  const outScope = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true, scopeRows: [r10] });
  add("HT-18", "RESTORE가 RESTORE를 참조 — 직접 대상이 범위 안 직접 스냅샷이면 verified(1단계 신뢰), 범위 밖이면 거부(신뢰 범위 1단계로 한정)",
    inScope.kind === "direct" && inScope.authorized === true && outScope.kind === "unverified" && outScope.issue === "RESTORE_TARGET_MISSING",
    { inScope: { kind: inScope.kind, authorized: inScope.authorized }, outScope: { kind: outScope.kind, issue: outScope.issue } });
}
/* HT-19: 조회 뒤 참조 대상 변경 — 실제 라우트 트랜잭션 내 재조회로 검증(r8c_route_verify HTTP 실측) + 순수 판정 재평가 */
{
  const r10 = row(10, restoreEnv(7));
  const before = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true, scopeRows: [r10, row(7, editEnv())] });
  const afterChange = resolveCorrectionRestoreTarget(r10, { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: true, scopeRows: [r10, row(7, editEnv(), { receiptNo: R2 })] });
  add("HT-19", "참조 대상이 조회 뒤 다른 접수번호로 변경 → 저장 직전 재판정에서 FOREIGN_SCOPE 거부(HTTP 실측은 route verify)",
    before.kind === "direct" && afterChange.kind === "unverified" && afterChange.issue === "RESTORE_TARGET_FOREIGN_SCOPE",
    { before: before.kind, after: { kind: afterChange.kind, issue: afterChange.issue } });
}
/* HT-20: 행 신원이 없는 직접 복원 호출 → 실제 쓰기 권한 거부 */
{
  const env = editEnv();
  const dec = resolveCorrectionRestoreTarget({ correctedExtracted: env }, { expectedSource: "disclosure" });
  add("HT-20", "행 신원 없는 직접 복원 호출 → authorized=false·쓰기 권한 거부(내용 direct 는 기존 단위 호환으로만 유지)",
    dec.kind === "direct" && dec.attributionStatus === "unverified" && dec.authorized === false
      && isCorrectionRestoreAuthorized(dec) === false && typeof isCorrectionRestoreAuthorized === "function",
    { kind: dec?.kind, attributionStatus: dec?.attributionStatus, issue: dec?.attributionIssue, authorized: dec?.authorized, helperExists: typeof isCorrectionRestoreAuthorized === "function" });
}
/* HT-21: 정상 disclosure와 backfill의 동일 접수번호 → 원천별 독립 처리 */
{
  const rows = [row(2, editEnv({ source: "backfill" })), row(1, editEnv({ source: "disclosure" }))];
  const agnostic = describeExtractionCorrectionHistory(rows, { expectedSource: null, expectedReceiptNo: R1, expectedDisclosureId: D1 });
  const asDisclosure = describeExtractionCorrectionHistory(rows, { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1 });
  const decBackfillAsBackfill = resolveCorrectionRestoreTarget(rows[0], { expectedSource: "backfill", expectedReceiptNo: R1, expectedDisclosureId: D1 });
  const decBackfillAsDisclosure = resolveCorrectionRestoreTarget(rows[0], { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1 });
  add("HT-21", "정상 disclosure·backfill 동일 접수번호 → 원천별 독립 처리(agnostic 둘 다 verified, disclosure 기대 시 backfill SOURCE_MISMATCH)",
    agnostic.every((x) => x.attributionStatus === "verified" && x.restorable === true)
      && asDisclosure[0].restorable === false && asDisclosure[0].restoreBlockedReason === "SOURCE_MISMATCH" && asDisclosure[1].restorable === true
      && decBackfillAsBackfill.kind === "direct" && decBackfillAsBackfill.authorized === true && decBackfillAsDisclosure.kind === "source_mismatch",
    { agnostic: agnostic.map((x) => ({ id: x.id, s: x.attributionStatus, r: x.restorable })),
      asDisclosure: asDisclosure.map((x) => ({ id: x.id, r: x.restorable, b: x.restoreBlockedReason })),
      dec: [decBackfillAsBackfill.kind, decBackfillAsDisclosure.kind] });
}
/* HT-22: 부분 검증된 행의 관리자 화면 → 검증 완료로 오인시키지 않음 */
{
  const r10 = row(10, restoreEnv(7));
  const d = describeExtractionCorrectionHistory([r10], { expectedSource: "disclosure", expectedReceiptNo: R1, expectedDisclosureId: D1, scopeComplete: false })[0];
  add("HT-22", "부분 검증(partial) 행 관리자 화면 → afterStored=null·restorable=false·ATTRIBUTION_MISMATCH(검증 완료 오인 금지)",
    d.attributionStatus === "partial" && d.attributionIssue === "RESTORE_TARGET_OUT_OF_VIEW" && d.restorable === false
      && d.afterStored === null && d.afterStoredBasis === "UNVERIFIED" && d.restoreBlockedReason === "ATTRIBUTION_MISMATCH",
    { attributionStatus: d.attributionStatus, issue: d.attributionIssue, restorable: d.restorable, basis: d.afterStoredBasis, afterStored: d.afterStored, blocked: d.restoreBlockedReason });
}

const result = {
  label, modulePath, at: new Date().toISOString(), checks,
  summary: {
    total: checks.length, pass: checks.filter((c) => c.pass).length, fail: checks.filter((c) => !c.pass).length,
    failed: checks.filter((c) => !c.pass).map((c) => c.id),
    knownLimitations: checks.filter((c) => c.knownLimitation).map((c) => c.id),
  },
};
writeFileSync(outPath, JSON.stringify(result, null, 2) + "\n");
for (const c of checks) console.log(`${c.pass ? "PASS" : "FAIL"} ${c.id} ${c.desc}` + (c.pass ? "" : ` :: ${JSON.stringify(c.detail).slice(0, 400)}`));
console.log("SUMMARY", JSON.stringify(result.summary));
process.exit(result.summary.fail === 0 ? 0 : 1);
