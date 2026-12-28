/**
 * D-03 P2-R1-B — 가격 근거 충돌 반례 PX-01~04 (v8.31 EXT-P2-04).
 *
 * `structured-assemble.ts` 발행가 결정 분기의 근거 우선순위를 실제 제품 판독기(`parseReportDocumentHtml`)로
 * 검증한다. 운영 DB·네트워크 없음. 공개 structured 64키 계약·기존 시험 기대값 무수정.
 *
 *  PX-01 문장형에 과거 1,527원, 정정 후 표에 1,387원            → 과거 문장 자동 우선 금지(정정 후 1,387)
 *  PX-02 현재 문장 1,400원 vs 현재 정정 후 표 1,387원           → 동일 사건 충돌 근거 보존(발행가 보류 null, 두 근거 각각 보존)
 *  PX-03 타 사건(과거 인용) 정정 전 가격 우연 일치 1,527        → 숫자 일치만으로 교체 금지(현재 가격 1,527 유지)
 *  PX-04 현재 가격 2,025원 등 연도와 같은 숫자                  → 정상 가격의 연도 오인 금지(2,025 유지)
 *
 * 사용: node --test test/d03-r1b-price-conflict.test.mjs (dist 빌드 후)
 */
import assert from "node:assert/strict";
import test from "node:test";

process.env.NODE_ENV = "test";
process.env.DATABASE_URL ||= "postgres://r1b:r1b@127.0.0.1:5497/r1b";

const DIST = new URL("../dist/", import.meta.url).href;
const { parseReportDocumentHtml } = await import(`${DIST}dart-bot/dart-client.mjs`);
const { stripMarkup } = await import(`${DIST}dart-bot/format.mjs`);
const pe = await import(`${DIST}dart-bot/parse/price-evidence.mjs`);

const SCOPE = { eventId: "event:test:share_issuance:EQUITY:no-round:CURRENT:rights_issue", securityId: "security:test:share:share:no-round:CURRENT" };
const T = (rows) => `<TABLE>${rows.map((row) => `<TR>${row.map((cell) => (/^<T[DH]/i.test(cell) ? cell : `<TD>${cell}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
const mk = (body) => `<DOCUMENT><BODY>${body}</BODY></DOCUMENT>`;
const PAD = `<P>${"가".repeat(450)}</P>`;
const TITLE = `<P>(2026.09.16) 주요사항보고서(유상증자결정)</P>`;
const parse = (xml, receiptNo = "20260916000351") => parseReportDocumentHtml(xml, receiptNo).structured;

/** 정정 유상증자 비교표(정정 전/후 열 + 보통주식 (원) 행). */
function correctedXml({
  beforePrice = "1,527",
  afterPrice = "1,387",
  beforeShares = "1,309,757",
  afterShares = "1,441,961",
  beforeFunding = "1,999,998,939",
  afterFunding = "1,999,999,907",
} = {}) {
  return T([
    ["1. 신주의 종류와 수", "정정 전", "정정 후"],
    ["보통주식 (주)", beforeShares, "보통주식 (주)", afterShares],
    ["운영자금(원)", beforeFunding, afterFunding],
    ["보통주식 (원)", beforePrice, "보통주식 (원)", afterPrice],
    ["2. 1주당 액면가액", "205"],
  ]);
}

/** 현재 사건의 자기 발행가 행(비정정 표) — 가격·주식수·조달금액이 산술적으로 정합. */
function ownPriceXml(price, { shares = "1,000,000", reference = "2,500" } = {}) {
  const numeric = Number(price.replace(/,/g, ""));
  const shareNumeric = Number(shares.replace(/,/g, ""));
  return T([
    ["1. 신주의 종류와 수", "보통주식 (주)", shares],
    ["6. 신주 발행가액", "보통주식 (원)", price],
    ["7. 기준주가", "보통주식 (원)", reference],
    ["운영자금(원)", (numeric * shareNumeric).toLocaleString("en-US")],
  ]);
}

/* ── PX-01 ─ 과거 문장 자동 우선 금지 ──────────────────────────────────── */
test("PX-01: 문장형에 과거 1,527원·정정 후 표에 1,387원 — 과거 문장이 아니라 정정 후 표 가격을 쓴다", () => {
  const pastSentence = "<P>정정 전 신주 발행가액: 1,527원</P>";
  const variants = [
    { id: "past-before-table", xml: mk(`${TITLE}${pastSentence}${PAD}${correctedXml()}`) },
    { id: "past-after-table", xml: mk(`${TITLE}${correctedXml()}${PAD}${pastSentence}`) },
    // 문구 표시가 없어도 값이 정정표의 정정 전 값과 같으면 과거 문장으로 본다.
    { id: "unmarked-but-before-value", xml: mk(`${TITLE}${correctedXml()}${PAD}<P>신주 발행가액: 1,527원</P>`) },
    { id: "per-share-past", xml: mk(`${TITLE}${correctedXml()}${PAD}<P>정정 전 1주당 발행가액은 1,527원이었습니다.</P>`) },
  ];
  for (const variant of variants) {
    const s = parse(variant.xml);
    assert.equal(s.issuePrice, 1_387, `${variant.id}: 과거 문장 1,527 이 아니라 정정 후 표 1,387`);
    assert.equal(s.newShares, 1_441_961, variant.id);
    assert.equal(s.fundingAmount, 1_999_999_907, variant.id);
  }
});

/* ── PX-02 ─ 동일 사건 충돌 근거 보존 ──────────────────────────────────── */
test("PX-02: 현재 문장 1,400원 vs 현재 정정 후 표 1,387원 — 어느 쪽도 임의로 고르지 않고 보류하며 두 근거를 보존한다", () => {
  const variants = [
    { id: "current-sentence-after-table", xml: mk(`${TITLE}${correctedXml()}${PAD}<P>신주 발행가액: 1,400원</P>`) },
    { id: "current-sentence-before-table", xml: mk(`${TITLE}<P>신주 발행가액: 1,400원</P>${PAD}${correctedXml()}`) },
    { id: "per-share-current-sentence", xml: mk(`${TITLE}${correctedXml()}${PAD}<P>1주당 발행가액은 1,400원입니다.</P>`) },
    // 조달금액이 문장 쪽(1,400×1,441,961)과 정합해도 충돌을 조용히 확정하지 않는다.
    {
      id: "arithmetic-favors-sentence",
      xml: mk(`${TITLE}${correctedXml({ afterFunding: "2,018,745,400" })}${PAD}<P>신주 발행가액: 1,400원</P>`),
    },
  ];
  for (const variant of variants) {
    const s = parse(variant.xml);
    assert.equal(s.issuePrice, null, `${variant.id}: 동일 사건 문장·정정 후 표 가격 충돌 → 보류`);
    assert.equal(s.newShares, 1_441_961, variant.id);
  }
  // 두 근거는 각각 실제 판독 경로에서 보존된다 — 문장형만 있는 문서는 1,400, 표만 있는 문서는 1,387.
  const sentenceOnly = parse(mk(`${TITLE}<P>신주 발행가액: 1,400원</P>${PAD}${ownPriceXml("1,400", { shares: "1,441,961" })}`));
  assert.equal(sentenceOnly.issuePrice, 1_400, "문장형 단독 근거는 그대로 채택");
  const tableOnly = parse(mk(`${TITLE}${correctedXml()}`));
  assert.equal(tableOnly.issuePrice, 1_387, "정정 후 표 단독 근거는 그대로 채택");

  const conflictXml = mk(`${TITLE}${correctedXml()}${PAD}<P>신주 발행가액: 1,400원</P>`);
  const textEvidence = pe.collectPriceEvidence(stripMarkup(conflictXml), SCOPE).filter((e) => e.role === "issue-price");
  const tableEvidence = pe.collectTablePriceEvidence(conflictXml, SCOPE, { equityRightsIssue: true }).filter((e) => e.role === "issue-price");
  assert.ok(textEvidence.some((e) => e.value === 1_400), "문장형 1,400 근거 보존");
  assert.ok(tableEvidence.some((e) => e.value === 1_387 && e.revisionSide === "AFTER"), "정정 후 표 1,387 근거 보존");
  assert.ok(tableEvidence.some((e) => e.value === 1_527 && e.revisionSide === "BEFORE"), "정정 전 표 1,527 근거 보존");
});

/* ── PX-03 ─ 숫자 일치만으로 교체 금지 ─────────────────────────────────── */
test("PX-03: 과거 인용(타 사건) 정정 전 가격이 우연히 1,527과 같아도 현재 가격 1,527을 숫자 일치만으로 교체하지 않는다", () => {
  const otherEventCorrection = correctedXml();
  const variants = [
    { id: "bracketed-past-title", heading: "<P>[주요사항보고서(유상증자결정) (2025.03.14)]</P>" },
    { id: "dated-past-title", heading: "<P>주요사항보고서(유상증자결정) (2025.03.14)</P>" },
  ];
  for (const variant of variants) {
    const xml = mk(`${TITLE}${ownPriceXml("1,527")}${PAD}${variant.heading}${otherEventCorrection}`);
    const s = parse(xml);
    assert.equal(s.issuePrice, 1_527, `${variant.id}: 현재 사건 가격 1,527 유지(타 사건 정정 후 1,387 로 교체 금지)`);
    assert.equal(s.newShares, 1_000_000, variant.id);
    assert.equal(s.fundingAmount, 1_527_000_000, variant.id);
  }
});

/* ── PX-04 ─ 정상 가격의 연도 오인 금지 ───────────────────────────────── */
test("PX-04: 현재 가격 2,025원 등 연도와 같은 숫자를 연도로 오인하지 않는다", () => {
  const variants = [
    { id: "sentence-2050", sentence: "<P>1주당 발행가액은 2,050원입니다.</P>", price: "2,025", expect: 2_025 },
    { id: "sentence-2026", sentence: "<P>신주 발행가액: 2,026원</P>", price: "2,025", expect: 2_025 },
    { id: "no-sentence", sentence: "", price: "2,025", expect: 2_025 },
    { id: "date-sentence-same", sentence: "<P>2026년 1월 1일 기준 1주당 발행가액은 2,025원입니다.</P>", price: "2,025", expect: 2_025 },
    { id: "price-2030-upper", sentence: "<P>신주 발행가액: 2,050원</P>", price: "2,030", expect: 2_030 },
  ];
  for (const variant of variants) {
    const xml = mk(`${TITLE}${ownPriceXml(variant.price)}${PAD}${variant.sentence}`);
    const s = parse(xml);
    assert.equal(s.issuePrice, variant.expect, `${variant.id}: 정상 가격 ${variant.expect} 유지(연도 오인 금지)`);
    assert.equal(s.newShares, 1_000_000, variant.id);
  }
});
