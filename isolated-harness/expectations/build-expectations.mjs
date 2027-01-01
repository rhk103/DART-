/**
 * 격리 하네스 기대 파일 빌더 — 34건 · 28건 · CE-01~15 · CE-V2-01~14 · X06 회귀 · manual reference.
 *
 * 상태 구분:
 *   approved_contract : 승인된 계약 기준(#165728 m-5 승인 기대 + 강화 단언 + 부적격 숫자 차단)
 *   conditional       : 설계 v2 신규 계약 기대(승인 대기 — 정상값 변경·손실 승인 항목 포함). PASS 로 세지 않는다.
 *   undetermined      : 미확정(설계 모순·규칙 미정). 관측이 같아도 절대 PASS 아님.
 */
import { sha256Text } from "../lib/observe.mjs";
import { buildCeInputs } from "../inputs/ce-01-15-inputs.mjs";
import { buildCev2Inputs } from "../inputs/cev2-01-14-inputs.mjs";
import { buildX06SyntheticInputs } from "../inputs/x06-regression-inputs.mjs";
import { TOKEN_MANUAL_CASES, MANUAL_ARITHMETIC_CASES } from "../inputs/manual-reference-cases.mjs";

export const EXPECTATION_VERSIONS = {
  adv34: "v2.1-approved-m5-165728",
  indrev28: "v2.1-approved-m5-165728",
  ce0115: "design-v2-03-20261225",
  cev2: "design-v2-review-11-20261225",
  x06: "steering-166279-166300-design-v2",
  designV2Conditional: "design-v2-new-contract-pending-approval",
  manual: "manual-reference-20261225",
};

export const COMMON_INVARIANTS = [
  { name: "meta_resolution_agree" },
  { name: "ddr_null_when_not_applicable" },
  { name: "numeric_fields_integer_or_null" },
  { name: "dates_iso_or_null" },
  { name: "recipient_names_clean" },
  { name: "recipient_amounts_valid" },
  { name: "callOption_shape" },
  { name: "putOption_shape" },
  { name: "currency_amount_fx_consistent" },
  { name: "treasuryBondAcquisition_components_consistent" },
  { name: "withdrawal_state_reason_consistent" },
  { name: "name_role_fields_not_sentence" },
  { name: "corporateEntities_keys_not_punctuation_duplicates" },
  { name: "issueRound_exactName_consistent" },
];

export function buildExpectations({ adv34Cases, indrevCases, x06RealDocs = [] }) {
  const expectations = [];
  const cases = []; // { suite, caseId, doc, expectationIndex }
  const push = (suite, caseObj, exp) => {
    cases.push({ suite, caseId: exp.caseId, doc: caseObj.doc ?? null, manual: caseObj.manual === true, meta: caseObj });
    expectations.push(exp);
  };

  // ── 1. 기존 34건 재구성 (approved: expectV21) ──
  for (const c of adv34Cases) {
    const assert = { ...(c.expectV21 ?? c.report.expect) };
    let strengthened = false;
    if (c.id === "N06") {
      assert.recipients = [];
      assert.ddr = null;
      strengthened = true;
    }
    push("adv34", c, {
      schemaVersion: "d03-isolated-expectation-v1",
      caseId: c.id,
      suite: "adv34",
      state: "approved_contract",
      expectationVersion: EXPECTATION_VERSIONS.adv34,
      inputSha256: sha256Text(c.doc),
      origin: strengthened ? "strengthened" : "existing",
      strengthened,
      basis: strengthened ? "v2.1 승인 기대(expectV21) + 설계 v2 03 §2 형제 단언(recipients [], ddr null) 추가" : "v2.1 승인 기대(expectV21, #165728 m-5)",
      assert,
      invariants: [...COMMON_INVARIANTS],
      note: c.title,
    });
  }

  // ── 2. 독립 반례 28건 (approved: 원본 expect + 강화) ──
  for (const c of indrevCases) {
    const assert = { ...c.expect };
    let strengthened = false;
    let basis = "독립 검수 기대(원본 expect) — v2.1 승인 기준";
    if (c.id === "IR-17") {
      assert.value = 0; // 승인 #166251 계약 ①·⑦ — 0% 확정
      strengthened = true;
      basis += " + 계약 ①·⑦(value 0 명시)";
    }
    if (["IR-23", "IR-24", "IR-25", "IR-28"].includes(c.id)) {
      assert.funding = 100000000000; // 적격 정본 정확 단언 (EXT-V2-01)
      assert.issue = null;
      assert.shares = null;
      strengthened = true;
      basis += " + EXT-V2-01 적격 정본 funding=100,000,000,000 정확 단언 + issue/shares null";
    }
    push("indrev28", c, {
      schemaVersion: "d03-isolated-expectation-v1",
      caseId: c.id,
      suite: "indrev28",
      state: "approved_contract",
      expectationVersion: EXPECTATION_VERSIONS.indrev28,
      inputSha256: sha256Text(c.doc),
      origin: strengthened ? "strengthened" : "existing",
      strengthened,
      basis,
      assert,
      invariants: [...COMMON_INVARIANTS],
      note: c.vector,
    });
  }

  // ── 3. 설계 v2 신규 계약 조건부 (N01a·N01b·IR-27) — 같은 입력·관측 재사용 ──
  {
    const n01a = adv34Cases.find((x) => x.id === "N01a");
    const n01b = adv34Cases.find((x) => x.id === "N01b");
    const ir27 = indrevCases.find((x) => x.id === "IR-27");
    const designCond = (caseId, doc, assert, basis, reusesSuite) => ({
      schemaVersion: "d03-isolated-expectation-v1",
      caseId: `DESIGN-${caseId}`,
      suite: "design-v2-conditional",
      state: "conditional",
      expectationVersion: EXPECTATION_VERSIONS.designV2Conditional,
      inputSha256: sha256Text(doc),
      origin: "design-v2-conditional",
      strengthened: false,
      reusesCaseId: caseId,
      reusesSuite,
      basis,
      assert,
      invariants: [...COMMON_INVARIANTS],
    });
    push("design-v2-conditional", { doc: n01a.doc, reuseFrom: "adv34:N01a" }, designCond("N01a", n01a.doc, { state: "undetermined", value: null, rejectedZones: ["Z90-2"] }, "설계 v2 03 §2 N01a: conflict → undetermined(EXT-G07). 정상값 변경 승인 항목", "adv34"));
    push("design-v2-conditional", { doc: n01b.doc, reuseFrom: "adv34:N01b" }, designCond("N01b", n01b.doc, { state: "undetermined", value: null }, "설계 v2 03 §2 N01b: confirmed -10 → undetermined (companion_event_unproven) — 정상값 손실, 승인 항목 ②", "adv34"));
    push("design-v2-conditional", { doc: ir27.doc, reuseFrom: "indrev28:IR-27" }, designCond("IR-27", ir27.doc, { state: "undetermined", value: null }, "설계 v2 03 §3-1 IR-27: 2,000줄 상한 경계 → undetermined(승인 항목 ⑤)", "indrev28"));
  }

  // ── 4. CE-01 ~ CE-15 ──
  const ceInputs = buildCeInputs({ adv34Cases, indrevCases });
  const ceSpec = {
    "CE-01": { state: "approved_contract", assert: { state: "confirmed", value: -10, rejectedZones: ["Z90-2"] } },
    "CE-02": { state: "conditional", assert: { state: "undetermined", value: null } },
    "CE-03": { state: "approved_contract", assert: { recipients: ["한국투자증권", "제이온포스트"] } },
    "CE-04": { state: "conditional", assert: { recipients: ["한국투자증권 주식회사"], recipientTableRejected: false } },
    "CE-05": { state: "conditional", assert: { state: "not_stated", value: null } },
    "CE-06": { state: "conditional", assert: { state: "not_stated", value: null } },
    "CE-07": { state: "approved_contract", assert: { state: "confirmed", value: -10 } },
    "CE-08": { state: "conditional", assert: { app: "not_applicable", state: "not_applicable", C: "bond", B: "debt_issuance", issue: null, shares: null, funding: 100000000000 } },
    "CE-09": { state: "undetermined", assert: null, note: "설계 02 §5.1(undetermined) ↔ 03 §1-1(confirmed -10) 모순(V2-N01) — 미확정" },
    "CE-11": { state: "conditional", assert: { cover: "기명식 보통주식 10,000,000주", C: "share", app: "applicable", issue: 900 }, not: [{ field: "state", value: "undetermined", reason: "불필요한 undetermined 금지" }] },
    "CE-12": { state: "conditional", assert: { shares: null, issue: null } },
    "CE-13": { state: "conditional", assert: { shares: null, issue: 900 } },
    "CE-13-HOSTGENUINE": { state: "conditional", assert: { shares: 2000000, issue: 900 } },
    "CE-14": { state: "conditional", assert: { issueRound: "10회", exactIssuanceName: "제10회 신주인수권부사채" } },
    "CE-15": { state: "approved_contract", assert: { app: "not_applicable", state: "not_applicable", C: "bond" } },
  };
  for (const c of ceInputs) {
    if (c.manualReferenceOnly) continue;
    const spec = ceSpec[c.id];
    push("ce01-15", c, {
      schemaVersion: "d03-isolated-expectation-v1",
      caseId: c.id,
      suite: "ce01-15",
      state: spec.state,
      expectationVersion: EXPECTATION_VERSIONS.ce0115,
      inputSha256: sha256Text(c.doc),
      origin: spec.state === "approved_contract" ? "existing-ce" : spec.state === "conditional" ? "design-v2-conditional" : "undetermined",
      strengthened: false,
      basis: c.sourceNote ?? "설계 v2 03 §1-1",
      assert: spec.assert ?? undefined,
      not: spec.not,
      invariants: [...COMMON_INVARIANTS],
      note: spec.note ?? c.title,
    });
  }

  // ── 5. CE-V2-01 ~ CE-V2-14 ──
  const cev2Inputs = buildCev2Inputs({ adv34Cases, indrevCases });
  for (const c of cev2Inputs) {
    if (c.manualReferenceOnly) continue;
    const isUndetermined = c.designExpectation === null;
    const state = isUndetermined ? "undetermined" : "conditional";
    let assert;
    if (!isUndetermined) assert = { ...c.designExpectation };
    let invariants = [...COMMON_INVARIANTS];
    if (c.id === "CE-V2-01") {
      assert = { callOption: null };
      invariants = [...invariants, { name: "callOption_maxAmount_not_funding_times_rate", params: { funding: 100000000000, statedInSource: false } }];
    }
    if (c.id === "CE-V2-05") assert = { issue: 900, shares: 2000000, funding: 1800000000 };
    if (c.id === "CE-V2-10") assert = { state: "confirmed", value: -10 };
    if (c.id === "CE-V2-14") assert = { funding: 300000000000, C: "bond", app: "not_applicable" };
    push("cev2-01-14", c, {
      schemaVersion: "d03-isolated-expectation-v1",
      caseId: c.id,
      suite: "cev2-01-14",
      state,
      expectationVersion: EXPECTATION_VERSIONS.cev2,
      inputSha256: sha256Text(c.doc),
      origin: isUndetermined ? "undetermined" : "design-v2-conditional",
      strengthened: false,
      basis: c.designNote,
      assert: assert ?? undefined,
      invariants,
      note: c.title,
    });
  }

  // ── 6. X06 회귀 반례 (실문서 3 + 합성 3) ──
  for (const r of x06RealDocs) {
    const exp = {
      schemaVersion: "d03-isolated-expectation-v1",
      caseId: r.id,
      suite: "x06-regression",
      state: "approved_contract",
      expectationVersion: EXPECTATION_VERSIONS.x06,
      inputSha256: sha256Text(r.doc),
      origin: "new-real-regression",
      strengthened: true,
      basis: "steering #166279 X06 — 부적격 숫자 역할(사업자등록번호·주소 숫자·수수료·이자율·날짜·전환권조정)은 전환가액·신주수가 될 수 없다",
      invariants: [
        ...COMMON_INVARIANTS,
        { name: "product_invariants_nonempty", params: { min: 1 } },
      ],
      note: r.rcept,
    };
    if (r.rcept === "20201014000275") {
      exp.assert = { shares: null, convPrice: null };
      exp.not = [{ field: "shares", value: 2 }, { field: "convPrice", value: 32 }];
      exp.invariants.push({ name: "forbidden_values", params: { items: [
        { path: "sibling.postMergerAdjustment.priceAfter", value: 32 },
        { path: "sibling.postMergerAdjustment.sharesAfter", value: 2 },
        { path: "sibling.postMergerAdjustment.priceBefore", value: 115694 },
        { path: "sibling.postMergerAdjustment.sharesBefore", value: 60000000000 },
      ] } });
    } else {
      // 20211215000387 · 20211224000411 — 정상 대안(원문의 실제 행사가능주식수 7,070,885 등)을 배제하지 않기 위해 금지값만 단언
      exp.not = [{ field: "shares", value: 228985 }, { field: "convPrice", value: 3625 }, { field: "shares", value: 2 }];
      exp.invariants.push({ name: "forbidden_values", params: { items: [{ path: "shares", value: 228985 }, { path: "convPrice", value: 3625 }] } });
    }
    push("x06-regression", r, exp);
  }
  for (const c of buildX06SyntheticInputs()) {
    const isPos = c.id === "X06-SYN-POS";
    const exp = {
      schemaVersion: "d03-isolated-expectation-v1",
      caseId: c.id,
      suite: "x06-regression",
      state: "approved_contract",
      expectationVersion: EXPECTATION_VERSIONS.x06,
      inputSha256: sha256Text(c.doc),
      origin: isPos ? "new-positive-control" : "new-synthetic-regression",
      strengthened: true,
      basis: isPos ? "진짜 합병 조정표(정확한 표제·5숫자 행)는 정상 채택되어야 한다" : "부적격 숫자 역할 회귀 반례 — 특정 주소·회사번호·수수료 단어 예외 처리 없이 차단",
      assert: isPos ? { convPrice: 5000, shares: 500000 } : { shares: null, convPrice: null },
      not: isPos ? undefined : [{ field: "shares", value: 2 }, { field: "convPrice", value: 32 }, { field: "convPrice", value: 45 }],
      invariants: [
        ...COMMON_INVARIANTS,
        ...(isPos ? [] : [
          { name: "forbidden_values", params: { items: [
            { path: "sibling.postMergerAdjustment.priceAfter", value: 32 },
            { path: "sibling.postMergerAdjustment.priceAfter", value: 45 },
            { path: "sibling.postMergerAdjustment.sharesAfter", value: 2 },
            { path: "sibling.postMergerAdjustment.sharesBefore", value: 60000000000 },
          ] } },
        ]),
      ],
      note: c.title,
    };
    push("x06-regression", c, exp);
  }

  // ── 7. manual-reference (제품 실행 대상 아님) ──
  for (const t of TOKEN_MANUAL_CASES) {
    expectations.push({
      schemaVersion: "d03-isolated-expectation-v1",
      caseId: t.id,
      suite: "manual-reference",
      state: "conditional", // 제품 노출 API 없음 — v2.2 tokenOf 구현 후 단위 시험 대상
      expectationVersion: EXPECTATION_VERSIONS.manual,
      inputSha256: sha256Text(t.input),
      origin: "manual-reference-token",
      strengthened: true,
      basis: "설계 v2 03 §4 tokenOf 수정안 — 손으로 옮긴 리터럴 기대(제품 정규식 복사 금지)",
      manualKind: "token",
      input: t.input,
      expectedTokens: t.expectedTokens,
      note: t.note,
    });
  }
  for (const a of MANUAL_ARITHMETIC_CASES) {
    expectations.push({
      schemaVersion: "d03-isolated-expectation-v1",
      caseId: a.id,
      suite: "manual-reference",
      state: "approved_contract",
      expectationVersion: EXPECTATION_VERSIONS.manual,
      inputSha256: sha256Text(a.expression),
      origin: "manual-reference-arithmetic",
      strengthened: true,
      basis: "손 계산 산술 기준 — q01 등 실행 결과와 대조 가능",
      manualKind: "arithmetic",
      expression: a.expression,
      expected: a.expected,
      note: a.note,
    });
  }

  return { expectations, cases };
}
