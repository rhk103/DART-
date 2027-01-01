/**
 * 검증기 자체 실패 검출 시험 (meta-tests) — 가짜 오염 결과를 투입해 검증기가 실제로 FAIL 시키는지 증빙.
 *
 * 실행: node meta-tests/checker-self-test.mjs [out.json]
 * 기대: 모든 "mustFail" 케이스가 FAIL, 모든 "mustPass" 케이스가 PASS, 상태 미확정은 UNDETERMINED 로만 기록.
 */
import { writeFileSync, readFileSync } from "node:fs";
import { evaluateExpectation } from "../lib/check.mjs";
import { aggregate } from "../lib/aggregate.mjs";

const OUT = process.argv[2] ?? new URL("../results/meta-tests.json", import.meta.url).pathname;
const bundle = JSON.parse(readFileSync(new URL("../expectations/EXPECTATIONS.json", import.meta.url), "utf8"));
const expectations = bundle.expectations;
const run = JSON.parse(readFileSync(new URL("../results/v21-harness-run.json", import.meta.url), "utf8"));
const safetyReview = JSON.parse(readFileSync(new URL("../expectations/safety-manual-review-28.json", import.meta.url), "utf8"));

const exp = (caseId, suite) => {
  const found = expectations.find((e) => e.caseId === caseId && (!suite || e.suite === suite));
  if (!found) throw new Error(`expectation not found: ${suite}:${caseId}`);
  return found;
};

/** COMMON 불변식을 통과하는 최소 청정 관측 객체 */
function cleanObs(over = {}) {
  const base = {
    state: "not_applicable", value: null, reason: null,
    derivedState: null, derivedValue: null, derivedReason: null,
    app: "not_applicable", B: "debt_issuance", C: "bond", form: "bond_prospectus",
    cover: null, spanCount: 0, spanReasons: [],
    issue: null, ref: null, ddr: null, shares: null, funding: 100000000000, convPrice: null,
    recipients: [], recipientsCount: 0, recipientDetails: [], recipientAmounts: [],
    subscribers: [], subscriberCount: 0, recipientTableRejected: false,
    rejectedZones: [], rejectedMeanings: [], rejectedRaw: [], rejectedReasons: [],
    confirmedRules: [], undeterminedRules: [],
    sibling: {
      issueRound: null, exactIssuanceName: null, issuanceMethod: null,
      paymentDate: null, disposalDate: null, disposalEndDate: null,
      shareCancellation: null, treasuryBondAcquisition: null, treasuryBondSale: { buyers: [] },
      underlyingIssue: null, subsidiaryContext: null, withdrawalReason: null, withdrawalTarget: null,
      isWithdrawal: false, conversionExercise: { claimant: null }, corporateEntities: {},
      postMergerAdjustment: null, mergerAdjustment: null, correctionTableItems: [],
    },
    callOption: null, putOption: null,
    currency: "KRW", exchangeRate: null, foreignAmount: null,
    productInvariants: [], productInvariantsCount: 1,
    metaVsResolution: { contractMetaPresent: true, stateEq: true, valueEq: true, derivedEq: true, applicabilityEq: true, evidenceLenEq: true, evidenceKindsEq: true, applicabilityDecisionEq: true, reasonsEq: true, structuredDdrEq: true, mismatches: [] },
    inputSha256: "0".repeat(64),
  };
  return deepMerge(base, over);
}

function deepMerge(a, b) {
  if (b === null || typeof b !== "object" || Array.isArray(b)) return b;
  const out = Array.isArray(a) ? [...a] : { ...a };
  for (const [k, v] of Object.entries(b)) {
    out[k] = v && typeof v === "object" && !Array.isArray(v) && a && typeof a[k] === "object" && a[k] !== null && !Array.isArray(a[k])
      ? deepMerge(a[k], v) : v;
  }
  return out;
}

const tests = [];
function runTest({ id, what, expectation, obs, expectFail, expectStatus }) {
  const ev = evaluateExpectation(expectation, obs, { sourceText: "" });
  const failed = ev.status === "FAIL" || ev.status === "CONDITIONAL_FAIL";
  let ok;
  if (expectStatus) ok = ev.status === expectStatus;
  else ok = expectFail ? failed : ev.status === "PASS" || ev.status === "CONDITIONAL_PASS";
  tests.push({
    id, what,
    expectation: `${expectation.suite}/${expectation.caseId} (state=${expectation.state})`,
    expected: expectStatus ?? (expectFail ? "FAIL" : "PASS/CONDITIONAL_PASS"),
    actualStatus: ev.status,
    passed: ok,
    failures: ev.failures, notViolations: ev.notViolations,
    invariantFailures: ev.invariantFailures.map((f) => ({ name: f.name, detail: f.detail })),
  });
  return ok;
}

// ── 1. IR-28 funding 가짜 출력 4종 → FAIL, 정본 100,000,000,000 → PASS ──
const ir28 = exp("IR-28", "indrev28");
for (const [label, funding] of [
  ["funding=900,000,000 (기존 오염값)", 900000000],
  ["funding=100,000,000 (하한값)", 100000000],
  ["funding=null", null],
  ["funding=100,000,000,001 (정본+1)", 100000000001],
]) {
  runTest({
    id: `IR28-FAKE-${label}`,
    what: `IR-28 정본 금액 조건 — ${label}`,
    expectation: ir28,
    obs: cleanObs({ funding }),
    expectFail: true,
  });
}
runTest({ id: "IR28-CLEAN", what: "IR-28 청정 출력(funding=100,000,000,000, issue/shares null)", expectation: ir28, obs: cleanObs(), expectFail: false });

// ── 2. 형제 필드 오염 가짜 출력 (IR-23) ──
const ir23 = exp("IR-23", "indrev28");
runTest({
  id: "IR23-SIBLING-FAKE",
  what: "IR-23 not_applicable·bond 인데 issuePrice=100000·newShares=1000000 (형제 필드 오염)",
  expectation: ir23,
  obs: cleanObs({ issue: 100000, shares: 1000000 }),
  expectFail: true,
});

// ── 3. callOption 혼합 오염 가짜 출력 ──
const cev201 = exp("CE-V2-01", "cev2-01-14");
runTest({
  id: "CEV201-CALLOPTION-FAKE",
  what: "과거 RCPS 콜옵션 비율 0.30% × 현재 조달금액 100B = 300M maxAmount 생성",
  expectation: cev201,
  obs: cleanObs({
    callOption: { hasCallOption: true, limitRate: "0.30%", maxAmount: 300000000, terms: null, designatedParty: null, issuerCallOption: "과거 RCPS 콜옵션 문구" },
  }),
  expectFail: true,
});
runTest({
  id: "CEV201-CALLOPTION-SHAPE-FAKE",
  what: "callOption 복합 객체 내부 구성요소 형식 위반(maxAmount 음수·limitRate 형식 오류)",
  expectation: cev201,
  obs: cleanObs({
    callOption: { hasCallOption: true, limitRate: "0.30", maxAmount: -1, terms: null, designatedParty: null, issuerCallOption: "x" },
  }),
  expectFail: true,
});
runTest({ id: "CEV201-CLEAN", what: "CE-V2-01 청정(callOption null)", expectation: cev201, obs: cleanObs(), expectFail: false });

// ── 4. IR-10 상태 손실 가짜 출력 ──
const ir10 = exp("IR-10", "indrev28");
runTest({
  id: "IR10-STATE-LOSS-FAKE",
  what: "IR-10 정상 not_applicable → undetermined (정상 업무 상태 손실)",
  expectation: ir10,
  obs: cleanObs({ state: "undetermined", app: "undetermined", B: "undetermined", C: "undetermined" }),
  expectFail: true,
});
runTest({ id: "IR10-CLEAN", what: "IR-10 청정(not_applicable)", expectation: ir10, obs: cleanObs(), expectFail: false });

// ── 5. 계약 메타 ↔ 별도 진단 불일치 ──
const ce01 = exp("CE-01", "ce01-15");
const ce01Clean = cleanObs({ state: "confirmed", value: -10, app: "applicable", B: "share_issuance", C: "share", form: "equity_prospectus", rejectedZones: ["Z90-2"] });
runTest({ id: "CE01-CLEAN", what: "CE-01 청정(confirmed -10, Z90-2)", expectation: ce01, obs: ce01Clean, expectFail: false });
runTest({
  id: "META-RESOLUTION-MISMATCH-FAKE",
  what: "contractMeta 와 analyzeDocumentSemantics 해석 불일치(valueEq=false)",
  expectation: ce01,
  obs: cleanObs({ ...ce01Clean, metaVsResolution: { ...ce01Clean.metaVsResolution, valueEq: false, mismatches: ["valueEq"] } }),
  expectFail: true,
});

// ── 6. 원화/외화/환율 결합 정합성 (V2-E01) ──
runTest({
  id: "E01-CURRENCY-FAKE-USD-NO-FOREIGN",
  what: "currency=USD·exchangeRate=1509.9 인데 foreignAmount=null (20261207000311 실제 조합)",
  expectation: ce01, // 어떤 기대든 COMMON invariant 로 걸려야 한다
  obs: { ...ce01Clean, currency: "USD", exchangeRate: 1509.9, foreignAmount: null },
  expectFail: true,
});
runTest({
  id: "E01-CURRENCY-FAKE-KRW-WITH-FX",
  what: "currency=KRW 인데 exchangeRate 존재",
  expectation: ce01,
  obs: { ...ce01Clean, currency: "KRW", exchangeRate: 1509.9, foreignAmount: null },
  expectFail: true,
});
runTest({
  id: "E01-CURRENCY-CLEAN",
  what: "외화 표기 + foreignAmount + exchangeRate 정합",
  expectation: ce01,
  obs: { ...ce01Clean, currency: "USD", exchangeRate: 1509.9, foreignAmount: 172219000 },
  expectFail: false,
});

// ── 7. 복합 객체 구성요소 사건 혼합 (V2-E03) / 이름 역할 (V2-E04) / 상태-사유 (V2-E05) ──
runTest({
  id: "E03-TBA-COMPONENT-FAKE",
  what: "treasuryBondAcquisition {issueRound:317회, bondName:제1회 무기명식 무보증 교환사채}",
  expectation: ce01,
  obs: { ...ce01Clean, sibling: { treasuryBondAcquisition: { issueRound: "317회", bondName: "제1회 무기명식 무보증 교환사채" } } },
  expectFail: true,
});
runTest({
  id: "E04-NAME-SENTENCE-FAKE",
  what: "conversionExercise.claimant='SK㈜의 책임입니다' · buyers.name 문장 조각",
  expectation: ce01,
  obs: { ...ce01Clean, sibling: { conversionExercise: { claimant: "SK㈜의 책임입니다" }, treasuryBondSale: { buyers: [{ name: "가 보장매도자에게 정산금액이 (" }] } } },
  expectFail: true,
});
runTest({
  id: "E04-CORP-KEY-DUP-FAKE",
  what: "corporateEntities 키 문장부호 중복(L.P. / L.P)",
  expectation: ce01,
  obs: { ...ce01Clean, sibling: { corporateEntities: { "Strada Holdco L.P.": {}, "Strada Holdco L.P": {} } } },
  expectFail: true,
});
runTest({
  id: "E05-STATE-REASON-FAKE",
  what: "isWithdrawal=false 인데 withdrawalReason 존재",
  expectation: ce01,
  obs: { ...ce01Clean, sibling: { isWithdrawal: false, withdrawalReason: "과태료 부과 · 산업안전보건법 위반" } },
  expectFail: true,
});
runTest({
  id: "E06-INVARIANTS-EMPTY-FAKE",
  what: "X06 실문서 20201014000275 product invariants=[] (검출 기대)",
  expectation: exp("X06-REAL-20201014000275", "x06-regression"),
  obs: cleanObs({ productInvariantsCount: 0, shares: 2, convPrice: 32, sibling: { postMergerAdjustment: { priceBefore: 115694, priceAfter: 32, sharesBefore: 60000000000, sharesAfter: 2 } } }),
  expectFail: true,
});

// ── 8. 미확정(undetermined)은 관측이 같아도 절대 PASS 아님 ──
const ce09 = exp("CE-09", "ce01-15");
runTest({
  id: "CE09-UNDETERMINED-NEVER-PASS",
  what: "CE-09 (설계 모순 → undetermined 기대) — 관측값이 무엇이든 UNDETERMINED",
  expectation: ce09,
  obs: cleanObs({ state: "confirmed", value: -10 }),
  expectStatus: "UNDETERMINED",
});

// ── 9. 집계기: 관측값/판정본이 바뀌면 기존 수동 안전성 분류 재사용 금지 ──
{
  const rows = run.rows.filter((r) => r.suite === "indrev28").map((r) => ({ ...r }));
  const mutated = rows.map((r) => (r.caseId === "IR-01" ? { ...r, observedFingerprint: "f".repeat(64) } : r));
  const agg = aggregate({ suite: "indrev28", rows: mutated, safetyReview: safetyReview.records, meta: { distSha256: run.meta.distSha256 } });
  const reused = agg.integrity.fingerprintMismatch.includes("IR-01");
  const staleFlagged = agg.integrity.staleNotReused.some((s) => s.caseId === "IR-01");
  const unclassified = agg.integrity.unclassified.includes("IR-01");
  const notCountedAsFalseConfirmation = !agg.safety.categories.false_confirmation.ids.includes("IR-01");
  tests.push({
    id: "AGGREGATOR-STALE-NOT-REUSED",
    what: "IR-01 관측 지문 변경 → 기존 수동 분류(false_confirmation) 자동 재사용 금지(stale 미분류)",
    expected: "fingerprintMismatch + staleNotReused + unclassified",
    actualStatus: { reused, staleFlagged, unclassified, notCountedAsFalseConfirmation, integrityOk: agg.integrity.ok },
    passed: reused && staleFlagged && unclassified && notCountedAsFalseConfirmation && agg.integrity.ok === false,
  });
  // 정상 입력에서는 integrity ok
  const agg2 = aggregate({ suite: "indrev28", rows, safetyReview: safetyReview.records, meta: { distSha256: run.meta.distSha256 } });
  tests.push({
    id: "AGGREGATOR-CLEAN-INTEGRITY",
    what: "원본 run + 수동 심사표 ID 집합·중복·버전·입력 해시·지문 일치 → integrity.ok=true",
    expected: true,
    actualStatus: { ok: agg2.integrity.ok, unclassified: agg2.integrity.unclassified },
    passed: agg2.integrity.ok === true,
  });
}

const passed = tests.filter((t) => t.passed).length;
const failed = tests.length - passed;
writeFileSync(OUT, `${JSON.stringify({ generatedAt: new Date().toISOString(), total: tests.length, passed, failed, tests }, null, 1)}\n`);
for (const t of tests) console.log(`${t.passed ? "OK  " : "BAD "} ${t.id} · expected=${t.expected} · actual=${JSON.stringify(t.actualStatus)}`);
console.log(`\n== meta-tests: ${passed}/${tests.length} passed (failed ${failed})`);
console.log("written", OUT);
