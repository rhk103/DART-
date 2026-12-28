/**
 * D-03 P2-R2-A — 미표제 타 사건 정정표의 현재 사건 혼입(Z90-2 사건 귀속 계층) 반례 ZA-01~10 (v8.32 §7 EXT-R1-04).
 *
 * 실제 제품 판독기(`parseReportDocumentHtml`)와 저장 병합 진입점(`applyParsedStructuredToExtracted`)만 쓴다.
 * 교정 순서(물리 표 식별 → 문서 구역 → 사건·증권·시점 → 현재 사건 귀속 증거 → 가격·주식수·금액 추출 → 산술 검증)와
 * 핵심 불변식(`과거 사건 표식 없음 ≠ 현재 사건임이 증명됨`, 단 제목 없는 정상 현재 표를 무조건 제외하지 않는다)을 검증한다.
 *
 *  ZA-01 현재 표와 미표제 과거 정정표 혼재          → 현재 사건 정보 유지
 *  ZA-02 과거 표가 물리적으로 먼저 존재             → 표 순서 무관
 *  ZA-03 과거 표가 더 많은 행 보유                   → 행 수 무관
 *  ZA-04 과거 가격·수량·총액 산술 정합               → 현재 귀속 금지
 *  ZA-05 현재와 과거 표 가격이 동일                  → 가격 일치만으로 연결 금지
 *  ZA-06 정상 현재 표에 별도 표제가 없음             → 독립 근거로 정상 정보 유지
 *  ZA-07 타 증권의 정정표 혼재                      → 증권별 분리
 *  ZA-08 현재 귀속 근거가 실제로 불충분              → 임의 확정 금지·근거 보존
 *  ZA-09 기존 저장된 정상 현재 사건 존재             → 불확실한 표로 교체 금지
 *  ZA-10 표의 가격만 현재 사건과 일치                → 다른 금융 필드 혼입 금지
 *
 * 사용: node --test test/d03-r2a-event-attribution.test.mjs (node ./build.mjs 이후)
 * 경계: 운영 DB·외부 네트워크 없음. 공개 structured 계약·기존 시험 기대값 무변경.
 */
import assert from "node:assert/strict";
import test from "node:test";

process.env.NODE_ENV = "test";
process.env.DATABASE_URL ||= "postgres://r2a:r2a@127.0.0.1:5497/r2a";

const DIST = new URL("../dist/", import.meta.url).href;
const { parseReportDocumentHtml, analyzeDocumentSemantics } = await import(`${DIST}dart-bot/dart-client.mjs`);
const { internalDecisionsOf } = await import(`${DIST}dart-bot/parse/internal-decisions.mjs`);
const svc = await import(`${DIST}dart-bot/service.mjs`);

const RC = "20260916000351";
const T = (rows) => `<TABLE>${rows.map((row) => `<TR>${row.map((cell) => (/^<T[DH]/i.test(cell) ? cell : `<TD>${cell}</TD>`)).join("")}</TR>`).join("")}</TABLE>`;
const mk = (body) => `<DOCUMENT><BODY>${body}</BODY></DOCUMENT>`;
const PAD = `<P>${"가".repeat(450)}</P>`;
const TITLE = `<P>(2026.09.16) 주요사항보고서(유상증자결정)</P>`;
const CB_TITLE = `<P>(2026.12.27) 주요사항보고서(전환사채권발행결정)</P>`;
const parse = (xml, receiptNo = RC) => parseReportDocumentHtml(xml, receiptNo).structured;
const attributionOf = (xml) => analyzeDocumentSemantics(xml).attribution;

/** 현재 사건 자기 표(비정정 표) — 가격·주식수·조달금액이 산술적으로 정합(1,527 × 1,000,000 = 1,527,000,000). */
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

/** 표제 없는 타 사건 정정 비교표(정정 전/후열 + 보통주식 (주)/(원) 행). 기본값: 정정 후 1,387 × 1,441,961 = 1,999,999,907. */
function unmarkedPastTable({
  beforePrice = "1,527",
  afterPrice = "1,387",
  beforeShares = "1,309,757",
  afterShares = "1,441,961",
  beforeFunding = "1,999,998,939",
  afterFunding = "1,999,999,907",
  extraRows = [],
} = {}) {
  return T([
    ["1. 신주의 종류와 수", "정정 전", "정정 후"],
    ["보통주식 (주)", beforeShares, "보통주식 (주)", afterShares],
    ["운영자금(원)", beforeFunding, afterFunding],
    ["보통주식 (원)", beforePrice, "보통주식 (원)", afterPrice],
    ["2. 1주당 액면가액", "205"],
    ...extraRows,
  ]);
}

/** 현재 사건 자기 표의 기대 값(주식 발행). */
function assertCurrentOwnEvent(s, label = "") {
  assert.equal(s.issuePrice, 1_527, `${label}: 현재 사건 발행가 1,527 유지`);
  assert.equal(s.newShares, 1_000_000, `${label}: 현재 사건 주식수 1,000,000 유지`);
  assert.equal(s.fundingAmount, 1_527_000_000, `${label}: 현재 사건 조달금액 1,527,000,000 유지`);
}

/** 교정 후 귀속 기록 — 미표제 정정표가 현재 사건 구역에서 제외되고 사유·근거가 보존됐는가. */
function assertExcludedWithEvidence(attr, expectedDecision, expectedReasonPrefix, label = "") {
  assert.ok(Array.isArray(attr.tableAttributions), `${label}: tableAttributions 기록이 있어야 한다`);
  const excluded = attr.tableAttributions.filter((entry) => entry.excluded);
  assert.equal(excluded.length, 1, `${label}: 미표제 정정표 1건이 제외돼야 한다`);
  assert.equal(excluded[0].decision, expectedDecision, `${label}: 귀속 판정 ${expectedDecision}`);
  assert.ok(excluded[0].reasonCodes.some((code) => code.startsWith(expectedReasonPrefix)),
    `${label}: 사유 코드 ${expectedReasonPrefix} 보존 — 실제 ${excluded[0].reasonCodes.join(",")}`);
  assert.ok(excluded[0].evidence.length >= 4, `${label}: 판정 근거 보존`);
  assert.ok(excluded[0].startLine >= 0 && excluded[0].endLine >= excluded[0].startLine, `${label}: 표 줄 범위 보존`);
  assert.ok(attr.forbiddenSpans.some((span) => span.zone === "Z90-2"
    && span.startLine === excluded[0].startLine && span.endLine === excluded[0].endLine
    && span.reason.startsWith("unproven_correction_table:")), `${label}: 표 전체가 Z90-2 제외 구역으로 기록`);
}

/* ── ZA-01 ─ 현재 표와 미표제 과거 정정표 혼재 ─────────────────────────── */
test("ZA-01: 현재 표와 미표제 과거 정정표가 혼재해도 현재 사건 정보를 유지한다", () => {
  const xml = mk(`${TITLE}${ownPriceXml("1,527")}${PAD}${unmarkedPastTable()}`);
  const s = parse(xml);
  assertCurrentOwnEvent(s, "ZA-01");
  assert.notEqual(s.issuePrice, 1_387, "과거 정정표 정정 후 가격 1,387 이 섞이지 않는다");
  const attr = attributionOf(xml);
  assertExcludedWithEvidence(attr, "OTHER_EVENT", "unproven-correction-table-with-current-structure", "ZA-01");
});

/* ── ZA-02 ─ 과거 표가 물리적으로 먼저 존재 ───────────────────────────── */
test("ZA-02: 미표제 과거 정정표가 현재 표보다 먼저 있어도 표 순서와 무관하게 현재 표만 쓴다", () => {
  const xml = mk(`${TITLE}${unmarkedPastTable()}${PAD}${ownPriceXml("1,527")}`);
  const s = parse(xml);
  assertCurrentOwnEvent(s, "ZA-02");
  const attr = attributionOf(xml);
  assertExcludedWithEvidence(attr, "OTHER_EVENT", "unproven-correction-table-with-current-structure", "ZA-02");
});

/* ── ZA-03 ─ 과거 표가 더 많은 행 보유 ─────────────────────────────────── */
test("ZA-03: 과거 정정표가 행을 더 많이 가져도 행 수로 현재 사건을 연결하지 않는다", () => {
  const manyRows = Array.from({ length: 8 }, (_, index) => [`기타자금${index + 1}(원)`, "0", "0"]);
  const xml = mk(`${TITLE}${ownPriceXml("1,527")}${PAD}${unmarkedPastTable({ extraRows: manyRows })}`);
  const s = parse(xml);
  assertCurrentOwnEvent(s, "ZA-03");
  assertExcludedWithEvidence(attributionOf(xml), "OTHER_EVENT", "unproven-correction-table-with-current-structure", "ZA-03");
});

/* ── ZA-04 ─ 과거 가격·수량·총액 산술 정합 ─────────────────────────────── */
test("ZA-04: 과거 정정표의 가격·주식수·총액이 산술적으로 정합해도 현재 사건으로 귀속하지 않는다", () => {
  const consistentAcross = { beforePrice: "1,400", beforeShares: "1,400,000", beforeFunding: "1,960,000,000", afterPrice: "1,387", afterShares: "1,441,961", afterFunding: "1,999,999,907" };
  assert.equal(1_387 * 1_441_961, 1_999_999_907, "과거 표 자체 산술 정합 확인");
  const xml = mk(`${TITLE}${ownPriceXml("1,527")}${PAD}${unmarkedPastTable(consistentAcross)}`);
  const s = parse(xml);
  assertCurrentOwnEvent(s, "ZA-04");
  assertExcludedWithEvidence(attributionOf(xml), "OTHER_EVENT", "unproven-correction-table-with-current-structure", "ZA-04");
});

/* ── ZA-05 ─ 현재와 과거 표 가격이 동일 ───────────────────────────────── */
test("ZA-05: 과거 정정표의 정정 후 가격이 현재 가격과 같아도 가격 일치만으로 연결하지 않는다", () => {
  const samePrice = 1_527 * 3_000_000;
  const xml = mk(`${TITLE}${ownPriceXml("1,527")}${PAD}${unmarkedPastTable({
    beforePrice: "2,000",
    beforeShares: "2,000,000",
    beforeFunding: "4,000,000,000",
    afterPrice: "1,527",
    afterShares: "3,000,000",
    afterFunding: samePrice.toLocaleString("en-US"),
  })}`);
  const s = parse(xml);
  assertCurrentOwnEvent(s, "ZA-05");
  assert.notEqual(s.newShares, 3_000_000, "과거 표 주식수 3,000,000 이 섞이지 않는다");
  assert.notEqual(s.fundingAmount, samePrice, "과거 표 조달금액 4,581,000,000 이 섞이지 않는다");
  assertExcludedWithEvidence(attributionOf(xml), "OTHER_EVENT", "unproven-correction-table-with-current-structure", "ZA-05");
});

/* ── ZA-06 ─ 정상 현재 표에 별도 표제가 없음 ───────────────────────────── */
test("ZA-06: 정상 현재 표에 별도 표제·정정 머리글이 없어도 독립 근거로 정상 정보를 유지한다", () => {
  const xml = mk(`${TITLE}${ownPriceXml("1,527")}`);
  const s = parse(xml);
  assertCurrentOwnEvent(s, "ZA-06");
  const attr = attributionOf(xml);
  assert.equal(attr.tableAttributions.length, 0, "정정 비교표가 아니면 이 계층은 표를 제외하지 않는다");
  assert.equal(attr.forbiddenSpans.length, 0, "제외 구역 없음");
});

/* ── ZA-07 ─ 타 증권의 정정표 혼재 ─────────────────────────────────────── */
test("ZA-07: 전환사채 문서에 미표제 주식 정정표가 섞여도 증권별로 분리한다", () => {
  const ownCb = T([
    ["사채의 종류", "전환사채", "회차", "3"],
    ["사채의 권면(전자등록)총액 (원)", "20,000,000,000"],
    ["전환가액 (원)", "2,500"],
    ["전환가능주식수 (주)", "8,000,000"],
  ]);
  const shareCorr = T([
    ["1. 신주의 종류와 수", "정정 전", "정정 후"],
    ["보통주식 (주)", "1,309,757", "보통주식 (주)", "1,441,961"],
    ["운영자금(원)", "1,999,998,939", "1,999,999,907"],
    ["보통주식 (원)", "1,527", "보통주식 (원)", "1,387"],
  ]);
  const xml = mk(`${CB_TITLE}${ownCb}${PAD}${shareCorr}`);
  const s = parse(xml);
  // 사채 문서의 현재 사건 값만 남는다 — 주식 정정표의 1,387·1,441,961·1,999,999,907 이 섞이지 않는다.
  assert.equal(s.conversionPrice, 2_500, "현재 사건 전환가액 2,500 유지");
  assert.equal(s.fundingAmount, 20_000_000_000, "현재 사건 권면총액 20,000,000,000 유지");
  assert.equal(s.issuePrice, null, "주식 정정표 가격 1,387 을 사채 문서 발행가로 쓰지 않는다");
  assert.equal(s.newShares, null, "주식 정정표 주식수 1,441,961 을 사채 문서 신주수로 쓰지 않는다");
  const control = parse(mk(`${CB_TITLE}${ownCb}${PAD}`));
  assert.equal(s.fundingAmount, control.fundingAmount, "대조군(사채 자기 표만)과 동일한 조달금액");
  assert.equal(s.conversionPrice, control.conversionPrice, "대조군과 동일한 전환가액");
  assert.equal(s.exactIssuanceName, control.exactIssuanceName, "대조군과 동일한 발행명칭");
  assertExcludedWithEvidence(attributionOf(xml), "OTHER_SECURITY", "security-role-mismatch:bond!=share", "ZA-07");
});

/* ── ZA-08 ─ 현재 귀속 근거가 실제로 불충분 ─────────────────────────────── */
test("ZA-08: 현재 사건 귀속 근거가 불충분하면 임의 확정하지 않고 근거를 보존한다", () => {
  // (a) 문서 표제가 증권 발행이 아닌 다른 사건(회사분할결정)이다 — 표제 없는 주식 정정표는 현재 사건 발행 증거가 아니다.
  const splitXml = mk(`<P>(2026.09.16) 주요사항보고서(회사분할결정)</P>${PAD}${unmarkedPastTable()}`);
  const split = parse(splitXml);
  assert.equal(split.issuePrice, null, "ZA-08a: 발행가 임의 확정 금지");
  assert.equal(split.newShares, null, "ZA-08a: 주식수 임의 확정 금지");
  assert.equal(split.fundingAmount, null, "ZA-08a: 조달금액 임의 확정 금지");
  assertExcludedWithEvidence(attributionOf(splitXml), "OTHER_EVENT", "document-event-not-securities-issuance", "ZA-08a");

  // (b) 표제도 없고 정정표에 사건·증권 정체를 밝힐 어휘도 없다 — 근거 불충분으로 확정하지 않고 표 범위를 보존한다.
  const genericXml = mk(`${PAD}${T([["항목", "정정 전", "정정 후"], ["항목A", "1,000", "2,000"]])}`);
  const generic = parse(genericXml);
  assert.equal(generic.issuePrice, null, "ZA-08b: 발행가 임의 확정 금지");
  assert.equal(generic.newShares, null, "ZA-08b: 주식수 임의 확정 금지");
  assert.equal(generic.fundingAmount, null, "ZA-08b: 조달금액 임의 확정 금지");
  assertExcludedWithEvidence(attributionOf(genericXml), "UNATTRIBUTED", "insufficient-event-identity-evidence", "ZA-08b");
});

/* ── ZA-09 ─ 기존 저장된 정상 현재 사건 존재 ───────────────────────────── */
test("ZA-09: 기존에 저장된 정상 현재 사건 값이 있으면 불확실한 정정표 값으로 교체하지 않는다", () => {
  const cleanXml = mk(`${TITLE}${ownPriceXml("1,527")}`);
  const cleanParse = parseReportDocumentHtml(cleanXml, RC);
  const cleanDecisions = internalDecisionsOf(cleanParse.structured);
  assert.equal(cleanParse.structured.issuePrice, 1_527, "정상 현재 사건 저장본 발행가 1,527");
  assert.equal(cleanParse.structured.newShares, 1_000_000, "정상 현재 사건 저장본 주식수 1,000,000");
  assert.equal(cleanParse.structured.fundingAmount, 1_527_000_000, "정상 현재 사건 저장본 조달금액 1,527,000,000");

  // 기존 저장 레코드(정상 현재 사건) — 서비스 저장 병합 진입점이 읽는 저장본 형태.
  const stored = JSON.parse(JSON.stringify(svc.emptyExtracted));
  stored.issuePrice = cleanParse.structured.issuePrice;
  stored.newShares = cleanParse.structured.newShares;
  stored.fundingAmount = cleanParse.structured.fundingAmount;
  stored.referencePrice = cleanParse.structured.referencePrice;
  stored.exactIssuanceName = cleanParse.structured.exactIssuanceName;
  stored.receiptNo = RC;
  stored.extractedDocumentId = cleanDecisions?.documentId ?? RC;
  stored.extractedEventId = cleanDecisions?.eventId ?? null;

  // 같은 접수번호 문서를 다시 파싱했는데 미표제 과거 정정표가 함께 들어 있다.
  const incomingXml = mk(`${TITLE}${ownPriceXml("1,527")}${PAD}${unmarkedPastTable()}`);
  const incoming = parseReportDocumentHtml(incomingXml, RC);
  assert.equal(incoming.structured.issuePrice, 1_527, "재파싱 유입도 현재 사건 발행가 1,527");
  const outcome = svc.applyParsedStructuredToExtracted(stored, incoming.structured, "dart_zip", { recordLifecycle: "EXISTING_RECORD" });
  assert.equal(outcome.replaced, false, "불확실한 표로 저장 레코드를 교체하지 않는다");
  assert.equal(stored.issuePrice, 1_527, "ZA-09: 저장된 정상 현재 사건 발행가 유지");
  assert.equal(stored.newShares, 1_000_000, "ZA-09: 저장된 정상 현재 사건 주식수 유지");
  assert.equal(stored.fundingAmount, 1_527_000_000, "ZA-09: 저장된 정상 현재 사건 조달금액 유지");
});

/* ── ZA-10 ─ 표의 가격만 현재 사건과 일치 ──────────────────────────────── */
test("ZA-10: 정정표의 가격만 현재 사건과 일치해도 다른 금융 필드는 혼입하지 않는다", () => {
  const pastFunding = 1_527 * 1_441_961; // 2,201,874,447 — 과거 표 자체로 정합
  const xml = mk(`${TITLE}${ownPriceXml("1,527")}${PAD}${unmarkedPastTable({
    beforePrice: "2,000",
    beforeShares: "1,309,757",
    beforeFunding: "2,619,514,000",
    afterPrice: "1,527",
    afterShares: "1,441,961",
    afterFunding: pastFunding.toLocaleString("en-US"),
  })}`);
  const s = parse(xml);
  assert.equal(s.issuePrice, 1_527, "ZA-10: 가격은 현재 사건 1,527 유지");
  assert.equal(s.newShares, 1_000_000, "ZA-10: 과거 표 주식수 1,441,961 혼입 금지");
  assert.equal(s.fundingAmount, 1_527_000_000, "ZA-10: 과거 표 조달금액 2,201,874,447 혼입 금지");
  assert.equal(s.referencePrice, 2_500, "ZA-10: 현재 사건 기준주가 2,500 유지");
  assertExcludedWithEvidence(attributionOf(xml), "OTHER_EVENT", "unproven-correction-table-with-current-structure", "ZA-10");

  // (항목 머리글 변형) 과거 정정표가 `항 목 | 정정 사유 | 정정 전 | 정정 후` 형식이어도 정정사항 항목으로 흡수하지 않는다
  // — 기준선에서는 이 표의 항목이 correctionTableItems 로 들어가 발행가가 보류(null)됐다.
  const itemizedXml = mk(`${TITLE}${ownPriceXml("1,527")}${PAD}${T([
    ["항 목", "정정 사유", "정정 전", "정정 후"],
    ["1. 신주의 종류와 수", "발행가액 재산정", "1,309,757", "1,441,961"],
    ["6. 신주 발행가액", "발행가액 재산정", "1,527", "1,387"],
    ["4. 자금조달의 목적-운영자금", "발행가액 재산정", "1,999,998,939", "1,999,999,907"],
  ])}`);
  const itemized = parse(itemizedXml);
  assertCurrentOwnEvent(itemized, "ZA-10 항목형");
  assert.equal((itemized.correctionTableItems ?? []).length, 0, "ZA-10: 제외된 과거 정정표의 항목이 correctionTableItems 로 들어오지 않는다");
  assertExcludedWithEvidence(attributionOf(itemizedXml), "OTHER_EVENT", "unproven-correction-table-with-current-structure", "ZA-10 항목형");
});
