/**
 * D-03 P2-R12-A — 실현 가능한 최소 합계·파생 비율 의미 정합 · 이력 행 id 재결박 fail-closed (외부 감사 v8.42 §7·§8·§10.2).
 *
 * ZK-01~08 (EXT-R11-01·EXT-R11-07):
 *   · 사람이 읽는 경고 문구(detail)·하류 오류 문구가 기계 필드(conservativeLowerBound·possibleTotalMin·possibleTotalMax)와
 *     같은 실현 가능한 최소 합계를 쓴다. 보수적 하한은 별도 라벨(하한 추정치)로만 표기한다.
 *   · derivedRatioPercent 는 보수적 하한 기준 '하한 추정치'로 표지(derivedRatioPercentKind)하고,
 *     실현 가능한 최소 비율(feasibleMinRatioPercent)·최대 비율(possibleMaxRatioPercent)과 분리한다.
 *   · 확정 초과 판정(fundingComparison)은 실현 가능한 최소 합계(EXACT)를 기준으로 한다 — 조달 80억 반례.
 *   · 선택 조합 > 1,024(CONSERVATIVE_ONLY)에서는 실현 가능한 최소 합계·비율을 '미확정'으로 표시한다.
 *
 * HB-U01~11 (EXT-R11-02):
 *   · bindInsertedCorrectionHistoryRowId() 가 INSERT 결과 누락·UPDATE 0행·예외·다른 행 id·미결박 봉투·재읽기 실패에서
 *     모두 예외를 던져 트랜잭션 전체를 원복(fail-closed)하도록 하는 단위 검증(가짜 tx, DB·네트워크 없음).
 *
 * `assessFinancialConsistency`·`bindInsertedCorrectionHistoryRowId` 는 routes/admin/shared.ts 의 실제 제품 함수다.
 * 이 시험은 esbuild 로 그 모듈 하나만 번들해 실제 제품 함수를 직접 호출한다(DB·네트워크 없음).
 *
 * 사용: node --experimental-strip-types --test test/d03-r12a-amount-binding-zk.test.mjs (build 이후)
 */
import assert from "node:assert/strict";
import test from "node:test";
import { build } from "esbuild";
import { rmSync } from "node:fs";
import { fileURLToPath } from "node:url";

process.env.NODE_ENV = "test";
process.env.DATABASE_URL ||= "postgres://r12a:r12a@127.0.0.1:5499/r12a";

const outfile = fileURLToPath(new URL(`./.r12a-shared-${process.pid}.mjs`, import.meta.url));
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
const {
  assessFinancialConsistency,
  describeFinancialAmountRange,
  describeFinancialRatioSemantics,
  bindInsertedCorrectionHistoryRowId,
  CORRECTION_HISTORY_BINDING_ERRORS,
} = shared;
const snap = await import(new URL("../dist/lib/correction-history-snapshot.mjs", import.meta.url).href);
const { encodeCorrectionHistoryEnvelope, decodeCorrectionHistoryRecord } = snap;
test.after(() => { try { rmSync(outfile, { force: true }); } catch { /* 정리 실패 무시 */ } });

const EOK = 100_000_000;
const won = (eok) => eok * EOK;
const fmt = (v) => `${v.toLocaleString("en-US")}원`;
const row = (over = {}) => ({ name: "그룹 G", allocationRowKey: "ROW-A", ownership: "GROUP_TOTAL", investmentAmount: won(70), ...over });
const extracted = (recipientDetails, fundingAmount) => ({ fundingAmount, legacyNote: "R12A", recipientDetails });
const overlapOf = (assessment) => assessment.warnings.find((w) => w.code === "UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP");
const conflictRows = () => [
  row({ allocationRowKey: "ROW-H1", ownershipRef: "G-H", investmentAmount: won(70) }),
  row({ allocationRowKey: "ROW-H2", ownershipRef: "G-H", investmentAmount: won(90) }),
  row({ allocationRowKey: "ROW-HU", ownership: "GROUP_TOTAL", ownershipRef: undefined, investmentAmount: won(90) }),
];
const R11H_DETAIL_FRAGMENTS = {
  lower: `보수적 하한 ${fmt(won(70))}`,
  min: `실현 가능한 최소 합계 ${fmt(won(90))}`,
  max: `가능한 최대 합계 ${fmt(won(180))}`,
  lowerRatio: "보수적 하한 비율 35.0%(하한 추정치)",
  minRatio: "실현 가능한 최소 비율 45.0%",
  maxRatio: "가능한 최대 비율 90.0%",
};

/* ═══════════════ EXT-R11-01/07 — 금액 범위·파생 비율 의미 ═══════════════ */

test("ZK-01: R11-11H — detail 이 실현 가능한 최소 합계 90억을 쓰고, 보수 하한 70억은 별도 라벨(하한 추정치)로만 표기", () => {
  const w = overlapOf(assessFinancialConsistency(extracted(conflictRows(), won(200))));
  assert.ok(w);
  assert.equal(w.conservativeLowerBound, won(70));
  assert.equal(w.possibleTotalMin, won(90));
  assert.equal(w.possibleTotalMax, won(180));
  assert.equal(w.feasibleMinStatus, "EXACT");
  for (const [key, fragment] of Object.entries(R11H_DETAIL_FRAGMENTS)) {
    assert.ok(w.detail.includes(fragment), `detail 에 ${key} 표기 누락: ${fragment}`);
  }
  // 교정 전 오표기: 합산 투자금액 70억 / 가능한 합계 범위 최소 70억 ~ 최대 — 실현 불가 최소를 가능한 최소로 안내하지 않는다.
  assert.equal(w.detail.includes(`합산 투자금액 ${fmt(won(70))}`), false);
  assert.equal(w.detail.includes(`최소 ${fmt(won(70))} ~ 최대`), false);
  assert.ok(w.detail.includes(`조달금액 ${fmt(won(200))} 대비 WITHIN`));
});

test("ZK-02: R11-11H 파생 비율 — derivedRatioPercent 35 는 하한 추정치 표지, 실현 가능한 최소 비율 45·최대 90 은 별도 필드", () => {
  const w = overlapOf(assessFinancialConsistency(extracted(conflictRows(), won(200))));
  assert.ok(w);
  assert.equal(w.derivedRatioPercent, 35, "기존 호환 필드(보수 하한 70억/200억)");
  assert.equal(w.derivedRatioPercentKind, "CONSERVATIVE_LOWER_BOUND_ESTIMATE", "확정 투자비율 아님 — 하한 추정치 표지");
  assert.equal(w.feasibleMinRatioPercent, 45, "실현 가능한 최소 90억/200억");
  assert.equal(w.feasibleMinRatioKind, "EXACT_FEASIBLE_MIN");
  assert.equal(w.possibleMaxRatioPercent, 90, "가능한 최대 180억/200억");
  assert.equal(w.totalInvestmentAmount, won(70), "기존 호환 필드는 보수 하한 유지");
  assert.equal(w.totalInvestmentAmountKind, "UNCONFIRMED_CONSERVATIVE_LOWER_BOUND");
});

test("ZK-03: 조달금액 80억 반례 — 보수 하한 70억≤80억<실현 최소 90억 이면 모든 조합이 초과 → DEFINITE_EXCESS", () => {
  const w = overlapOf(assessFinancialConsistency(extracted(conflictRows(), won(80))));
  assert.ok(w);
  assert.equal(w.conservativeLowerBound, won(70));
  assert.equal(w.possibleTotalMin, won(90));
  assert.equal(w.fundingComparison, "DEFINITE_EXCESS", "교정 전: 보수 하한 70억 기준 POSSIBLE_EXCESS");
  assert.ok(w.detail.includes(`조달금액 ${fmt(won(80))} 대비 DEFINITE_EXCESS`));
  assert.ok(w.detail.includes(`실현 가능한 최소 합계 ${fmt(won(90))}`));
  assert.equal(w.derivedRatioPercent, 87.5, "하한 70억/80억");
  assert.equal(w.feasibleMinRatioPercent, 112.5, "실현 최소 90억/80억");
  assert.equal(w.possibleMaxRatioPercent, 225, "최대 180억/80억");
});

test("ZK-04: 선택 조합 1,025(>1,024) — CONSERVATIVE_ONLY 는 실현 최소 합계·비율을 '미확정'으로 표시하고 숫자를 최소로 제시하지 않는다", () => {
  const rows = Array.from({ length: 1025 }, (_, index) => row({
    allocationRowKey: `ROW-Z${index + 1}`, ownershipRef: "G-Z", investmentAmount: won(index + 1),
  }));
  const w = overlapOf(assessFinancialConsistency(extracted(rows, won(2000))));
  assert.ok(w);
  assert.equal(w.feasibleMinStatus, "CONSERVATIVE_ONLY");
  assert.equal(w.conservativeLowerBound, won(1));
  assert.equal(w.possibleTotalMin, won(1), "기존 계약: CONSERVATIVE_ONLY 에서 possibleTotalMin 은 보수 하한값");
  assert.equal(w.possibleTotalMax, won(1025));
  assert.ok(w.detail.includes("실현 가능한 최소 합계 미확정(보수적 하한값만 제공)"));
  assert.ok(w.detail.includes("실현 가능한 최소 비율 미확정"));
  assert.equal(w.detail.includes(`실현 가능한 최소 합계 ${fmt(won(1))}`), false, "미확정 상태에서 하한을 실현 최소로 표기하지 않는다");
  assert.equal(w.feasibleMinRatioPercent, null);
  assert.equal(w.feasibleMinRatioKind, "UNCONFIRMED_CONSERVATIVE_ONLY");
  assert.equal(w.derivedRatioPercentKind, "CONSERVATIVE_LOWER_BOUND_ESTIMATE");
  assert.equal(w.possibleMaxRatioPercent, 51.2, "1025억/2000억=51.25 → 반올림 51.2(구현 반올림 규약)");
});

test("ZK-05: TOTAL_INVESTMENT_EXCEEDS_FUNDING — 합산 초과 경고도 같은 실현 최소 합계·비율 서술기를 쓴다", () => {
  const w = overlapOf(assessFinancialConsistency(extracted([
    { name: "인수인 A", allocationRowKey: "ROW-A", investmentAmount: won(60) },
    { name: "인수인 B", allocationRowKey: "ROW-B", investmentAmount: won(60) },
  ], won(100))));
  // 공동 소유 행이 없어 OWNERSHIP_OVERLAP 이 아니라 TOTAL_INVESTMENT_EXCEEDS_FUNDING 이 생성된다.
  assert.equal(w, undefined);
  const assessment = assessFinancialConsistency(extracted([
    { name: "인수인 A", allocationRowKey: "ROW-A", investmentAmount: won(60) },
    { name: "인수인 B", allocationRowKey: "ROW-B", investmentAmount: won(60) },
  ], won(100)));
  const total = assessment.warnings.find((x) => x.code === "TOTAL_INVESTMENT_EXCEEDS_FUNDING");
  assert.ok(total);
  assert.equal(total.possibleTotalMin, won(120));
  assert.equal(total.conservativeLowerBound, won(120));
  assert.equal(total.fundingComparison, "DEFINITE_EXCESS");
  assert.equal(total.derivedRatioPercent, 120);
  assert.equal(total.derivedRatioPercentKind, "CONSERVATIVE_LOWER_BOUND_ESTIMATE");
  assert.equal(total.feasibleMinRatioPercent, 120);
  assert.equal(total.feasibleMinRatioKind, "EXACT_FEASIBLE_MIN");
  assert.equal(total.possibleMaxRatioPercent, 120);
  assert.ok(total.detail.includes(`실현 가능한 최소 합계 ${fmt(won(120))}`));
  assert.ok(total.detail.includes("실현 가능한 최소 비율 120.0%"));
  assert.ok(total.detail.includes(`조달금액 ${fmt(won(100))} 대비 DEFINITE_EXCESS`));
  assert.equal(total.detail.includes("합산 투자금액 60,000,000,000원"), false, "보수 하한을 합산 최소로 쓰지 않는다");
});

test("ZK-06: 새 비율·금액 의미 필드는 행 순서 변경에도 불변(경고 신원 동일)", () => {
  const forward = assessFinancialConsistency(extracted(conflictRows(), won(200))).warnings[0];
  const backward = assessFinancialConsistency(extracted([...conflictRows()].reverse(), won(200))).warnings[0];
  const pick = (w) => ({
    identity: w.identity, detail: w.detail,
    conservativeLowerBound: w.conservativeLowerBound, possibleTotalMin: w.possibleTotalMin, possibleTotalMax: w.possibleTotalMax,
    fundingComparison: w.fundingComparison, derivedRatioPercent: w.derivedRatioPercent, derivedRatioPercentKind: w.derivedRatioPercentKind,
    feasibleMinRatioPercent: w.feasibleMinRatioPercent, feasibleMinRatioKind: w.feasibleMinRatioKind,
    possibleMaxRatioPercent: w.possibleMaxRatioPercent,
  });
  assert.deepEqual(pick(backward), pick(forward));
});

test("ZK-07: 0원 분모 — 비율은 계산하지 않고(null) 0원 분모 사유를 명시한다", () => {
  const w = overlapOf(assessFinancialConsistency(extracted([
    row({ allocationRowKey: "ROW-Z0A", ownershipRef: "G-Z0", investmentAmount: 0 }),
    row({ allocationRowKey: "ROW-Z0B", ownershipRef: "G-Z0", investmentAmount: won(70) }),
  ], 0)));
  assert.ok(w);
  assert.equal(w.derivedRatioPercent, undefined, "0원 분모 비율 미기록(기존 계약 유지)");
  assert.equal(w.derivedRatioPercentKind, undefined);
  assert.equal(w.feasibleMinRatioPercent, null);
  assert.equal(w.feasibleMinRatioKind, "NOT_CALCULATED_ZERO_DENOMINATOR");
  assert.equal(w.possibleMaxRatioPercent, null);
  assert.ok(w.detail.includes("0원·미확인 분모로 비율은 계산하지 않습니다"));
});

test("ZK-08: 순수 서술기 — 실현 최소 미확정과 0원 분모에서 숫자를 최소·비율로 제시하지 않는다", () => {
  assert.equal(
    describeFinancialAmountRange({ conservativeLowerBound: won(70), possibleTotalMin: won(90), possibleTotalMax: won(180), feasibleMinStatus: "EXACT" }),
    `보수적 하한 ${fmt(won(70))} · 실현 가능한 최소 합계 ${fmt(won(90))} · 가능한 최대 합계 ${fmt(won(180))}`,
  );
  assert.equal(
    describeFinancialAmountRange({ conservativeLowerBound: won(70), possibleTotalMin: won(70), possibleTotalMax: won(180), feasibleMinStatus: "CONSERVATIVE_ONLY" }),
    `보수적 하한 ${fmt(won(70))} · 실현 가능한 최소 합계 미확정(보수적 하한값만 제공) · 가능한 최대 합계 ${fmt(won(180))}`,
  );
  assert.equal(
    describeFinancialRatioSemantics({ denominatorAmount: 0, derivedRatioPercent: undefined, feasibleMinStatus: "EXACT", feasibleMinRatioPercent: null, possibleMaxRatioPercent: null }),
    "0원·미확인 분모로 비율은 계산하지 않습니다",
  );
  assert.equal(
    describeFinancialRatioSemantics({ denominatorAmount: won(200), derivedRatioPercent: 35, feasibleMinStatus: "CONSERVATIVE_ONLY", feasibleMinRatioPercent: null, possibleMaxRatioPercent: 90 }),
    "보수적 하한 비율 35.0%(하한 추정치) · 실현 가능한 최소 비율 미확정 · 가능한 최대 비율 90.0%",
  );
});

/* ═══════════════ EXT-R11-02 — 이력 행 id 재결박 fail-closed (단위) ═══════════════ */

const ENVELOPE_INPUT = {
  submittedDraft: { legacyNote: "제출 초안" },
  afterStored: { legacyNote: "실제 저장" },
  source: "disclosure", operation: "EDIT", restoreOfCorrectionId: null,
  originReceiptNo: "209912310001001", originDisclosureId: 77,
};
const sealedFor = (id, over = {}) => encodeCorrectionHistoryEnvelope({ ...ENVELOPE_INPUT, originCorrectionId: id, ...over });
// EXT-R12-03: 재결박 검증은 실제 DB 행의 물리 출처 컬럼(receipt_no·disclosure_id)까지 대조한다 — 정상 물리 행 픽스처.
const physicalOrigin = { receiptNo: ENVELOPE_INPUT.originReceiptNo, disclosureId: ENVELOPE_INPUT.originDisclosureId };

function fakeExec({ updated = [], reread = [], updateError, selectError, synchronousUpdateError = false } = {}) {
  const calls = { update: 0, select: 0, set: null };
  const exec = {
    update() {
      calls.update += 1;
      return {
        set(value) {
          calls.set = value;
          return {
            where() {
              return {
                returning() {
                  if (updateError && synchronousUpdateError) throw updateError;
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

test("HB-U01: INSERT 결과 0행 — CORRECTION_HISTORY_INSERT_FAILED 로 거부, UPDATE 미실행", async () => {
  const { exec, calls } = fakeExec();
  await assert.rejects(
    () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [], envelopeInput: ENVELOPE_INPUT }),
    new RegExp(CORRECTION_HISTORY_BINDING_ERRORS.insertFailed),
  );
  assert.equal(calls.update, 0);
  assert.equal(calls.select, 0);
});

test("HB-U02: INSERT 결과 누락·복수 행·비정상 id(0·소수·문자열) — 모두 INSERT_FAILED", async () => {
  for (const insertedRows of [undefined, null, [{ id: 1 }, { id: 2 }], [{ id: 0 }], [{ id: 1.5 }], [{ id: "1" }], [{}]]) {
    const { exec, calls } = fakeExec();
    await assert.rejects(
      () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows, envelopeInput: ENVELOPE_INPUT }),
      new RegExp(CORRECTION_HISTORY_BINDING_ERRORS.insertFailed),
      JSON.stringify(insertedRows),
    );
    assert.equal(calls.update, 0);
  }
});

test("HB-U03: UPDATE 0행 — CORRECTION_HISTORY_BINDING_FAILED, 재읽기 미실행", async () => {
  const { exec, calls } = fakeExec({ updated: [] });
  await assert.rejects(
    () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
    new RegExp(CORRECTION_HISTORY_BINDING_ERRORS.bindingFailed),
  );
  assert.equal(calls.update, 1);
  assert.equal(calls.select, 0);
});

test("HB-U04: UPDATE 가 다른 행 id 반환 — CORRECTION_HISTORY_BINDING_FAILED", async () => {
  const { exec, calls } = fakeExec({ updated: [{ id: 999, ...physicalOrigin, correctedExtracted: sealedFor(501) }] });
  await assert.rejects(
    () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
    new RegExp(CORRECTION_HISTORY_BINDING_ERRORS.bindingFailed),
  );
  assert.equal(calls.select, 0);
});

test("HB-U05: UPDATE SQL 예외 — 예외 그대로 전파(재읽기 미실행)", async () => {
  for (const synchronousUpdateError of [false, true]) {
    const { exec, calls } = fakeExec({ updateError: new Error("R12A_FAULT_UPDATE_RAISED"), synchronousUpdateError });
    await assert.rejects(
      () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
      /R12A_FAULT_UPDATE_RAISED/,
    );
    assert.equal(calls.select, 0);
  }
});

test("HB-U06: UPDATE 반환 봉투에 originCorrectionId 결박 없음 — CORRECTION_HISTORY_BINDING_UNVERIFIED", async () => {
  const unbound = encodeCorrectionHistoryEnvelope({ ...ENVELOPE_INPUT }); // originCorrectionId 없음
  const { exec, calls } = fakeExec({ updated: [{ id: 501, ...physicalOrigin, correctedExtracted: unbound }] });
  await assert.rejects(
    () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
    new RegExp(CORRECTION_HISTORY_BINDING_ERRORS.bindingUnverified),
  );
  assert.equal(calls.select, 0);
});

test("HB-U07: UPDATE 반환 봉투가 다른 행 id·접수번호·원천·처리 유형·초안에 결박 — 모두 BINDING_UNVERIFIED", async () => {
  const variants = [
    sealedFor(999),
    sealedFor(501, { originReceiptNo: "209912319999999" }),
    sealedFor(501, { originDisclosureId: 78 }),
    sealedFor(501, { source: "backfill" }),
    sealedFor(501, { operation: "RESTORE", restoreOfCorrectionId: 500 }),
    sealedFor(501, { submittedDraft: { legacyNote: "바뀐 초안" } }),
    sealedFor(501, { afterStored: { legacyNote: "바뀐 저장" } }),
  ];
  for (const correctedExtracted of variants) {
    const { exec } = fakeExec({ updated: [{ id: 501, ...physicalOrigin, correctedExtracted }] });
    await assert.rejects(
      () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
      new RegExp(CORRECTION_HISTORY_BINDING_ERRORS.bindingUnverified),
    );
  }
});

test("HB-U08: UPDATE 는 정상이나 재읽기 0행 — CORRECTION_HISTORY_BINDING_REREAD_FAILED", async () => {
  const row = { id: 501, ...physicalOrigin, correctedExtracted: sealedFor(501) };
  const { exec, calls } = fakeExec({ updated: [row], reread: [] });
  await assert.rejects(
    () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
    new RegExp(CORRECTION_HISTORY_BINDING_ERRORS.rereadFailed),
  );
  assert.equal(calls.select, 1);
});

test("HB-U09: 재읽기 행이 다른 id 이거나 결박되지 않은 봉투 — REREAD_FAILED / BINDING_UNVERIFIED", async () => {
  const updatedRow = { id: 501, ...physicalOrigin, correctedExtracted: sealedFor(501) };
  {
    const { exec } = fakeExec({ updated: [updatedRow], reread: [{ id: 777, ...physicalOrigin, correctedExtracted: sealedFor(501) }] });
    await assert.rejects(
      () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
      new RegExp(CORRECTION_HISTORY_BINDING_ERRORS.rereadFailed),
    );
  }
  {
    const { exec } = fakeExec({ updated: [updatedRow], reread: [{ id: 501, ...physicalOrigin, correctedExtracted: sealedFor(501, { afterStored: { legacyNote: "변조" } }) }] });
    await assert.rejects(
      () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
      new RegExp(CORRECTION_HISTORY_BINDING_ERRORS.bindingUnverified),
    );
  }
});

test("HB-U10: 재읽기 SQL 예외 — 예외 그대로 전파", async () => {
  const row = { id: 501, ...physicalOrigin, correctedExtracted: sealedFor(501) };
  const { exec } = fakeExec({ updated: [row], selectError: new Error("R12A_REREAD_FAILED") });
  await assert.rejects(
    () => bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT }),
    /R12A_REREAD_FAILED/,
  );
});

test("HB-U11: 정상 경로 — UPDATE set 이 id 결박 v3 봉투를 쓰고, 재읽기 봉투를 반환한다", async () => {
  const sealed = sealedFor(501);
  const row = { id: 501, ...physicalOrigin, correctedExtracted: sealed };
  const { exec, calls } = fakeExec({ updated: [row], reread: [row] });
  const result = await bindInsertedCorrectionHistoryRowId(exec, { insertedRows: [{ id: 501 }], envelopeInput: ENVELOPE_INPUT });
  assert.equal(calls.update, 1);
  assert.equal(calls.select, 1);
  const setPayload = calls.set.correctedExtracted;
  const decodedSet = decodeCorrectionHistoryRecord({ correctedExtracted: setPayload, id: 501 });
  assert.equal(decodedSet.kind, "direct");
  assert.equal(decodedSet.envelopeVersion, 3);
  assert.equal(decodedSet.originCorrectionId, 501);
  assert.equal(decodedSet.originReceiptNo, ENVELOPE_INPUT.originReceiptNo);
  assert.equal(decodedSet.originDisclosureId, ENVELOPE_INPUT.originDisclosureId);
  assert.equal(result.id, 501);
  assert.deepEqual(result.correctedExtracted, sealed);
  assert.equal(decodeCorrectionHistoryRecord({ correctedExtracted: result.correctedExtracted, id: 501 }).originCorrectionId, 501);
});
