/**
 * D-03 P2-R13-A — 이력 행 물리 출처 대조 · 실현 가능한 최소 합계 동일 금액 중복 귀속 반례 (외부 감사 v8.43 §8·§9.4).
 *
 * FIN-01~08 (+ FIN-04a~e) — EXT-R12-07:
 *   · 실현 가능한 최소 합계(feasibleMin)가 "같은 금액 = 같은 소유 단위일 수 있다"는 가정만으로 중복 귀속하지 않는지 검증한다.
 *   · 같은 그룹·다른 그룹·다른 셀·근거가 다른 단위를 지명한 미확인 행(같은 셀 다른 강한 그룹 충돌 등)별 기대 계약을 고정한다.
 *   · 근거가 없는 행(또는 약한 그룹 이름뿐인 행)은 기존 계약(70/90/180억)을 유지한다.
 *   · 선택 조합 1,024(EXACT) / 1,025 이상(CONSERVATIVE_ONLY) 경계와 HELD·미기재 혼재를 함께 고정한다.
 *
 * PB-U01~09 — EXT-R12-03:
 *   · bindInsertedCorrectionHistoryRowId() 가 UPDATE RETURNING 과 재읽기 객체의 물리 출처 컬럼
 *     (receipt_no·disclosure_id)을 서버가 결정한 v3 봉투 출처와 직접 대조하고,
 *     불일치·누락 시 예외를 던져 트랜잭션 전체를 원복(fail-closed)하는지 단위 검증(가짜 tx, DB·네트워크 없음).
 *
 * `assessFinancialConsistency`·`bindInsertedCorrectionHistoryRowId` 는 routes/admin/shared.ts 의 실제 제품 함수다.
 * 이 시험은 esbuild 로 그 모듈 하나만 번들해 실제 제품 함수를 직접 호출한다(DB·네트워크 없음).
 *
 * 사용: node --experimental-strip-types --test test/d03-r13a-physical-origin-feasible-min.test.mjs (build 이후)
 */
import assert from "node:assert/strict";
import test from "node:test";
import { build } from "esbuild";
import { rmSync } from "node:fs";
import { fileURLToPath } from "node:url";

process.env.NODE_ENV = "test";
process.env.DATABASE_URL ||= "postgres://r13a:r13a@127.0.0.1:5499/r13a";

const outfile = fileURLToPath(new URL(`./.r13a-shared-${process.pid}.mjs`, import.meta.url));
await build({
  entryPoints: [fileURLToPath(new URL("../src/routes/admin/shared.ts", import.meta.url))],
  bundle: true, platform: "node", format: "esm", target: "node22", outfile, logLevel: "error",
  external: ["pino", "pino-http", "pino-pretty", "thread-stream", "pino-file"],
  banner: {
    js: "import { createRequire as __cr } from \"node:module\"; const require = __cr(import.meta.url);"
      + " const __filename = new URL(import.meta.url).pathname; const __dirname = __filename.replace(/\\/[^/]+$/, \"\");",
  },
});
const shared = await import(`file://${outfile}`);
const { assessFinancialConsistency, bindInsertedCorrectionHistoryRowId, CORRECTION_HISTORY_BINDING_ERRORS } = shared;
const snap = await import(new URL("../dist/lib/correction-history-snapshot.mjs", import.meta.url).href);
const { encodeCorrectionHistoryEnvelope } = snap;
test.after(() => { try { rmSync(outfile, { force: true }); } catch { /* 정리 실패 무시 */ } });

const EOK = 100_000_000;
const won = (eok) => eok * EOK;
const row = (over = {}) => ({ name: "그룹 G", allocationRowKey: "ROW-A", ownership: "GROUP_TOTAL", investmentAmount: won(70), ...over });
const extracted = (recipientDetails, fundingAmount) => ({ fundingAmount, legacyNote: "R13A", recipientDetails });
const overlapOf = (assessment) => assessment.warnings.find((w) => w.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
const unit = (assessment, unitKey) => assessment.ownershipAmountSummary.units.find((u) => u.unitKey === unitKey);

/* ═══════════════ EXT-R12-07 — 실현 가능한 최소 합계 동일 금액 중복 귀속 반례 ═══════════════ */

test("FIN-01: 동일 금액·동일 그룹 — 같은 소유 단위의 같은 금액은 한 번만 집계한다", () => {
  const a = assessFinancialConsistency(extracted([
    row({ allocationRowKey: "ROW-F1A", ownershipRef: "G-F1", sourceCellId: "C-F1A", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F1B", ownershipRef: "G-F1", sourceCellId: "C-F1B", investmentAmount: won(90) }),
  ], won(80)));
  const w = overlapOf(a);
  assert.ok(w);
  assert.equal(w.ownershipEvidenceStatus, "PROVEN");
  assert.equal(w.conservativeLowerBound, won(90));
  assert.equal(w.possibleTotalMin, won(90));
  assert.equal(w.possibleTotalMax, won(90));
  assert.equal(w.feasibleMinStatus, "EXACT");
  assert.equal(w.fundingComparison, "DEFINITE_EXCESS");
  assert.deepEqual(unit(a, "group:G-F1").explicitAmounts, [won(90)]);
});

test("FIN-02: 동일 금액·명백히 다른 그룹 — 독립된 두 소유 단위로 합산한다", () => {
  const a = assessFinancialConsistency(extracted([
    row({ allocationRowKey: "ROW-F2A", ownershipRef: "G-F2A", sourceCellId: "C-F2A", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F2B", ownershipRef: "G-F2B", sourceCellId: "C-F2B", investmentAmount: won(90) }),
  ], won(100)));
  const w = overlapOf(a);
  assert.ok(w);
  assert.equal(w.conservativeLowerBound, won(180));
  assert.equal(w.possibleTotalMin, won(180), "같은 90억이라도 다른 그룹이면 독립 합산");
  assert.equal(w.possibleTotalMax, won(180));
  assert.equal(w.fundingComparison, "DEFINITE_EXCESS");
  assert.ok(a.ownershipAmountSummary.units.some((u) => u.unitKey === "group:G-F2A"));
  assert.ok(a.ownershipAmountSummary.units.some((u) => u.unitKey === "group:G-F2B"));
});

test("FIN-03: 동일 금액·다른 물리 셀·동일 그룹 — 강한 그룹 근거가 셀보다 우선해 한 단위로 집계한다", () => {
  const a = assessFinancialConsistency(extracted([
    row({ allocationRowKey: "ROW-F3A", ownershipRef: "G-F3", sourceCellId: "C-F3A", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F3B", ownershipRef: "G-F3", sourceCellId: "C-F3B", investmentAmount: won(90) }),
  ], won(80)));
  const w = overlapOf(a);
  assert.ok(w);
  assert.equal(a.ownershipAmountSummary.units.length, 1);
  assert.equal(a.ownershipAmountSummary.units[0].unitKey, "group:G-F3");
  assert.equal(w.possibleTotalMin, won(90));
  assert.equal(w.possibleTotalMax, won(90));
});

test("FIN-04a: 같은 금액 셀을 서로 다른 강한 그룹이 주장(충돌 미확인) — 충돌 그룹 G1과의 중복 귀속을 차단하고 160억으로 계산한다", () => {
  // G1{70억, 90억} + 셀 C9를 G2·G3가 주장하는 미확인 90억 행 2개.
  // 이 행들의 소유 단위는 group:G2 또는 group:G3 — group:G1과 같은 90억이어도 중복 귀속될 수 없다.
  const a = assessFinancialConsistency(extracted([
    row({ allocationRowKey: "ROW-F4A1", ownershipRef: "G-F4A", sourceCellId: "C-F4A1", investmentAmount: won(70) }),
    row({ allocationRowKey: "ROW-F4A2", ownershipRef: "G-F4A", sourceCellId: "C-F4A2", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F4A3", ownershipRef: "G-F4X", sourceCellId: "C-F4A9", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F4A4", ownershipRef: "G-F4Y", sourceCellId: "C-F4A9", investmentAmount: won(90) }),
  ], won(120)));
  const w = overlapOf(a);
  assert.ok(w);
  assert.equal(w.conservativeLowerBound, won(70), "보수적 수학 하한은 기존 계약 유지");
  assert.equal(w.possibleTotalMin, won(160), "G1=70억 + 독립 미확인 90억 = 160억 (교정 전 90억)");
  assert.equal(w.possibleTotalMax, won(270), "G1=90억 + 미확인 행별 최대 90억×2");
  assert.equal(w.feasibleMinStatus, "EXACT");
  assert.equal(w.fundingComparison, "DEFINITE_EXCESS", "조달 120억 < 실현 가능한 최소 160억 — 교정 전 POSSIBLE_EXCESS");
  assert.equal(w.feasibleMinRatioPercent, 133.3);
  assert.ok(w.detail.includes(`실현 가능한 최소 합계 ${won(160).toLocaleString("en-US")}원`));
  assert.ok(w.ownershipAmbiguityCodes.includes("SAME_CELL_GROUP_CONFLICT"));
});

test("FIN-04b: 확정 그룹 G3=90억 + 셀을 G2·G4가 주장하는 미확인 90억 — 지명되지 않은 G3와의 중복을 차단한다", () => {
  const a = assessFinancialConsistency(extracted([
    row({ allocationRowKey: "ROW-F4B1", ownershipRef: "G-F4B", sourceCellId: "C-F4B1", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F4B2", ownershipRef: "G-F4X", sourceCellId: "C-F4B9", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F4B3", ownershipRef: "G-F4Y", sourceCellId: "C-F4B9", investmentAmount: won(90) }),
  ], won(120)));
  const w = overlapOf(a);
  assert.ok(w);
  assert.equal(w.conservativeLowerBound, won(90));
  assert.equal(w.possibleTotalMin, won(180), "확정 90억 + 독립 미확인 90억 (교정 전 90억)");
  assert.equal(w.possibleTotalMax, won(270));
  assert.equal(w.fundingComparison, "DEFINITE_EXCESS");
});

test("FIN-04c: 서로소 근거의 미확인 버킷 두 곳(같은 90억) — 두 독립 단위로 합산한다", () => {
  const a = assessFinancialConsistency(extracted([
    row({ allocationRowKey: "ROW-F4C1", ownershipRef: "G-F4C1", sourceCellId: "C-F4C1", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F4C2", ownershipRef: "G-F4C2", sourceCellId: "C-F4C1", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F4C3", ownershipRef: "G-F4C3", sourceCellId: "C-F4C2", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F4C4", ownershipRef: "G-F4C4", sourceCellId: "C-F4C2", investmentAmount: won(90) }),
  ], won(100)));
  const w = overlapOf(a);
  assert.ok(w);
  assert.equal(w.conservativeLowerBound, won(90));
  assert.equal(w.possibleTotalMin, won(180), "{G-F4C1,G-F4C2} 와 {G-F4C3,G-F4C4} 는 서로소 — 독립 2단위");
  assert.equal(w.possibleTotalMax, won(360));
  assert.equal(w.fundingComparison, "DEFINITE_EXCESS");
});

test("FIN-04d: 키 집합이 겹치는 미확인 셀 충돌은 한 단위로 묶되, 지명 없는 충돌 그룹 G1과는 합산한다", () => {
  // C9={GX,GY}, C10={GX,GZ} — 공통 GX 가 있어 두 셀의 미확인 행은 한 단위로 묶일 수 있다(추가 90억 1회).
  const a = assessFinancialConsistency(extracted([
    row({ allocationRowKey: "ROW-F4D1", ownershipRef: "G-F4D", sourceCellId: "C-F4D1", investmentAmount: won(70) }),
    row({ allocationRowKey: "ROW-F4D2", ownershipRef: "G-F4D", sourceCellId: "C-F4D2", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F4D3", ownershipRef: "GX", sourceCellId: "C-F4D9", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F4D4", ownershipRef: "GY", sourceCellId: "C-F4D9", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F4D5", ownershipRef: "GX", sourceCellId: "C-F4D10", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F4D6", ownershipRef: "GZ", sourceCellId: "C-F4D10", investmentAmount: won(90) }),
  ], won(120)));
  const w = overlapOf(a);
  assert.ok(w);
  assert.equal(w.possibleTotalMin, won(160), "G1=70억 + 겹침으로 1단위로 묶인 미확인 90억");
  assert.equal(w.possibleTotalMax, won(450), "G1=90억 + 미확인 행별 최대 90억×4");
  assert.equal(w.fundingComparison, "DEFINITE_EXCESS");
});

test("FIN-04e: 약한 그룹 이름뿐인 행은 단위를 확정하지 못하므로 기존 모델(중복 가능)을 유지한다", () => {
  const a = assessFinancialConsistency(extracted([
    row({ allocationRowKey: "ROW-F4E1", ownershipRef: "G-F4E", sourceCellId: "C-F4E1", investmentAmount: won(70) }),
    row({ allocationRowKey: "ROW-F4E2", ownershipRef: "G-F4E", sourceCellId: "C-F4E2", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F4E3", groupName: "이름만 있는 그룹", investmentAmount: won(90) }),
  ], won(200)));
  const w = overlapOf(a);
  assert.ok(w);
  assert.equal(w.possibleTotalMin, won(90), "이름 근거만으로 다른 단위임을 입증하지 않는다");
  assert.equal(w.possibleTotalMax, won(180));
  assert.ok(w.ownershipAmbiguityCodes.includes("GROUP_NAME_ONLY"));
});

test("FIN-05: 동일 금액·귀속 단서 없음 — 허용된 중복 가능성 범위(90억~180억)를 유지한다", () => {
  const a = assessFinancialConsistency(extracted([
    row({ allocationRowKey: "ROW-F51", ownershipRef: "G-F5", investmentAmount: won(70) }),
    row({ allocationRowKey: "ROW-F52", ownershipRef: "G-F5", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F5U", investmentAmount: won(90) }),
  ], won(200)));
  const w = overlapOf(a);
  assert.ok(w);
  assert.equal(w.ownershipEvidenceStatus, "CONFLICT");
  assert.equal(w.conservativeLowerBound, won(70));
  assert.equal(w.possibleTotalMin, won(90), "기존 70/90/180억 계산 불변");
  assert.equal(w.possibleTotalMax, won(180));
  assert.equal(w.feasibleMinStatus, "EXACT");
  assert.equal(w.feasibleMinRatioPercent, 45);
});

test("FIN-06: 선택 조합 1,024(경계) — 전수 비교로 EXACT 판정한다", () => {
  const rows = Array.from({ length: 1024 }, (_, index) => row({
    allocationRowKey: `ROW-F6-${index + 1}`, ownershipRef: "G-F6", investmentAmount: won(index + 1),
  }));
  const w = overlapOf(assessFinancialConsistency(extracted(rows, won(2000))));
  assert.ok(w);
  assert.equal(w.feasibleMinStatus, "EXACT", "1,024 조합은 EXACT 경계");
  assert.equal(w.possibleTotalMin, won(1));
  assert.equal(w.possibleTotalMax, won(1024));
  assert.equal(w.conservativeLowerBound, won(1));
});

test("FIN-07: 선택 조합 2,048(>1,024) — 보수 계산으로 전환하고 실현 최소를 미확정 표시한다", () => {
  const rows = [];
  for (let i = 1; i <= 11; i += 1) {
    rows.push(row({ allocationRowKey: `ROW-F7-${i}A`, ownershipRef: `G-F7-${i}`, investmentAmount: won(70) }));
    rows.push(row({ allocationRowKey: `ROW-F7-${i}B`, ownershipRef: `G-F7-${i}`, investmentAmount: won(90) }));
  }
  const w = overlapOf(assessFinancialConsistency(extracted(rows, won(2000))));
  assert.ok(w);
  assert.equal(w.feasibleMinStatus, "CONSERVATIVE_ONLY");
  assert.equal(w.conservativeLowerBound, won(770), "11개 충돌 단위의 최소 주장 합 70억×11");
  assert.equal(w.possibleTotalMin, won(770), "미확정 상태에서는 보수 하한값");
  assert.equal(w.possibleTotalMax, won(990));
  assert.equal(w.feasibleMinRatioPercent, null);
  assert.equal(w.feasibleMinRatioKind, "UNCONFIRMED_CONSERVATIVE_ONLY");
  assert.ok(w.detail.includes("실현 가능한 최소 합계 미확정(보수적 하한값만 제공)"));
});

test("FIN-08: HELD·미기재 근거 혼재 — 관측된 금액 범위만 합산하고 보류 근거를 분리 보존한다", () => {
  const a = assessFinancialConsistency(extracted([
    row({ allocationRowKey: "ROW-F81", ownershipRef: "G-F8", sourceCellId: "C-F81", investmentAmount: won(70) }),
    row({ allocationRowKey: "ROW-F82", ownershipRef: "G-F8", sourceCellId: "C-F82", amountStatus: "HELD", investmentAmount: null }),
    row({ allocationRowKey: "ROW-F8U", investmentAmount: won(90) }),
    row({ allocationRowKey: "ROW-F8H", amountStatus: "HELD", investmentAmount: null }),
  ], won(100)));
  const w = overlapOf(a);
  assert.ok(w);
  assert.equal(w.possibleTotalMin, won(160), "관측 금액 70억 + 90억만 합산(HELD·미기재 행 제외)");
  assert.equal(w.possibleTotalMax, won(160));
  assert.equal(w.fundingComparison, "DEFINITE_EXCESS");
  assert.ok(w.ownershipAmbiguityCodes.includes("JOINT_UNIT_AMOUNT_HELD"));
  const u = unit(a, "group:G-F8");
  assert.equal(u.heldAmountRows, 1);
  assert.equal(u.missingAmountRows, 0, "HELD 행은 미기재(missing)와 분리한다");
  assert.equal(a.ownershipAmountSummary.unresolved.missingOrHeldRows, 1);
});

/* ═══════════════ EXT-R12-03 — 물리 출처(receipt_no·disclosure_id) 대조 ═══════════════ */

const ENVELOPE_INPUT = {
  submittedDraft: { legacyNote: "제출 초안" },
  afterStored: { legacyNote: "실제 저장" },
  source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
  originReceiptNo: "209912310001001", originDisclosureId: 77,
};
const sealedFor = (id, over = {}) => encodeCorrectionHistoryEnvelope({ ...ENVELOPE_INPUT, originCorrectionId: id, ...over });
const okRow = (id, over = {}) => ({
  id,
  receiptNo: ENVELOPE_INPUT.originReceiptNo,
  disclosureId: ENVELOPE_INPUT.originDisclosureId,
  correctedExtracted: sealedFor(id),
  ...over,
});

function fakeExec({ updated = [], reread = [], updateError, selectError } = {}) {
  const calls = { update: 0, select: 0 };
  const exec = {
    update() {
      calls.update += 1;
      return {
        set() {
          return {
            where() {
              return {
                returning() {
                  if (updateError) return Promise.reject(updateError);
                  return Promise.resolve(updated);
                },
              };
            },
          };
        },
      };
    },
    select() {
      calls.select += 1;
      return {
        from() {
          return {
            where() {
              return {
                limit() {
                  if (selectError) return Promise.reject(selectError);
                  return Promise.resolve(reread);
                },
              };
            },
          };
        },
      };
    },
  };
  return { exec, calls };
}

const EXPECTED_UNVERIFIED = new RegExp(CORRECTION_HISTORY_BINDING_ERRORS.bindingUnverified);

test("PB-U01: 정상 물리 출처 — UPDATE RETURNING·재읽기 모두 일치하면 id 와 봉투를 반환한다", async () => {
  const row501 = okRow(501);
  const { exec, calls } = fakeExec({ updated: [row501], reread: [row501] });
  const result = await bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT });
  assert.equal(calls.update, 1);
  assert.equal(calls.select, 1);
  assert.equal(result.id, 501);
  assert.deepEqual(result.correctedExtracted, row501.correctedExtracted);
});

test("PB-U02: UPDATE RETURNING 의 물리 receipt_no 불일치 — BINDING_UNVERIFIED, 재읽기 미실행", async () => {
  const { exec, calls } = fakeExec({ updated: [okRow(501, { receiptNo: "209912319999999" })] });
  await assert.rejects(
    () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
    EXPECTED_UNVERIFIED,
  );
  assert.equal(calls.select, 0);
});

test("PB-U03: UPDATE RETURNING 의 물리 disclosure_id 불일치 — BINDING_UNVERIFIED, 재읽기 미실행", async () => {
  const { exec, calls } = fakeExec({ updated: [okRow(501, { disclosureId: 78 })] });
  await assert.rejects(
    () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
    EXPECTED_UNVERIFIED,
  );
  assert.equal(calls.select, 0);
});

test("PB-U04: UPDATE RETURNING 에 물리 출처 컬럼 누락·null — BINDING_UNVERIFIED", async () => {
  for (const over of [{ receiptNo: undefined, disclosureId: undefined }, { receiptNo: null }, { disclosureId: null }, { receiptNo: 209912310001001 }]) {
    const { exec, calls } = fakeExec({ updated: [okRow(501, over)] });
    await assert.rejects(
      () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
      EXPECTED_UNVERIFIED,
      JSON.stringify(over),
    );
    assert.equal(calls.select, 0);
  }
});

test("PB-U05: UPDATE 는 정상이나 재읽기 물리 receipt_no 불일치 — BINDING_UNVERIFIED", async () => {
  const { exec, calls } = fakeExec({ updated: [okRow(501)], reread: [okRow(501, { receiptNo: "209912310001999" })] });
  await assert.rejects(
    () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
    EXPECTED_UNVERIFIED,
  );
  assert.equal(calls.select, 1);
});

test("PB-U06: UPDATE 는 정상이나 재읽기 물리 disclosure_id 불일치 — BINDING_UNVERIFIED", async () => {
  const { exec, calls } = fakeExec({ updated: [okRow(501)], reread: [okRow(501, { disclosureId: 999 })] });
  await assert.rejects(
    () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
    EXPECTED_UNVERIFIED,
  );
  assert.equal(calls.select, 1);
});

test("PB-U06B: UPDATE 는 정상이나 재읽기 물리 출처 누락 — BINDING_UNVERIFIED", async () => {
  const { exec } = fakeExec({ updated: [okRow(501)], reread: [{ id: 501, correctedExtracted: sealedFor(501) }] });
  await assert.rejects(
    () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
    EXPECTED_UNVERIFIED,
  );
});

test("PB-U07: 물리 receipt_no 의 앞뒤 공백은 출처 정규화(trim) 후 대조한다", async () => {
  const padded = okRow(501, { receiptNo: `  ${ENVELOPE_INPUT.originReceiptNo}  ` });
  const { exec } = fakeExec({ updated: [padded], reread: [padded] });
  const result = await bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT });
  assert.equal(result.id, 501);
});

test("PB-U08: RESTORE 경로(operation=RESTORE·restoreOfCorrectionId)도 물리 출처를 대조한다", async () => {
  const restoreInput = { ...ENVELOPE_INPUT, operation: "RESTORE", restoreOfCorrectionId: 500 };
  const okRestore = {
    id: 501, receiptNo: ENVELOPE_INPUT.originReceiptNo, disclosureId: ENVELOPE_INPUT.originDisclosureId,
    correctedExtracted: encodeCorrectionHistoryEnvelope({ ...restoreInput, originCorrectionId: 501 }),
  };
  {
    const { exec } = fakeExec({ updated: [okRestore], reread: [okRestore] });
    const result = await bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: restoreInput });
    assert.equal(result.id, 501);
  }
  {
    const tampered = { ...okRestore, receiptNo: "209912310009999" };
    const { exec } = fakeExec({ updated: [tampered], reread: [okRestore] });
    await assert.rejects(
      () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: restoreInput }),
      EXPECTED_UNVERIFIED,
    );
  }
});

test("PB-U09: power-map(backfill) 출처 — 반환 봉투 출처와 물리 disclosure_id 가 다르면 BINDING_UNVERIFIED", async () => {
  const pmInput = { ...ENVELOPE_INPUT, source: "backfill" };
  const pmRow = {
    id: 601, receiptNo: ENVELOPE_INPUT.originReceiptNo, disclosureId: ENVELOPE_INPUT.originDisclosureId + 1,
    correctedExtracted: encodeCorrectionHistoryEnvelope({ ...pmInput, originCorrectionId: 601 }),
  };
  const { exec } = fakeExec({ updated: [pmRow], reread: [pmRow] });
  await assert.rejects(
    () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 601 }], envelopeInput: pmInput }),
    EXPECTED_UNVERIFIED,
  );
});
