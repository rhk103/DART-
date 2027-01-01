import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

/**
 * v2.2.6(조건①·U-R1a·U-R3a·U-R2a) — 저장·재파싱 **메모리 모의 검증**(DB·네트워크 없음).
 *
 * 파싱 결과(structured)에 붙은 내부 판정(WeakMap)을 저장 병합(`applyParsedStructuredToExtracted`)이
 * 상태별로 소비하는지 확인한다:
 *   · not-applicable/excluded/conflict/undetermined → 기존 저장값을 되살리지 않는다(비운다)
 *   · resolved → 신규 확정값이 저장값을 대신한다
 *   · 원문 불완전(원문 못 읽음) → 복원 경로(`restoreFieldsForUnreadableSource`)는 기존값을 유지한다
 *   · JSON 직렬화를 거친 structured(판정 없음) → 종전 병합 계약 유지
 */
process.env.DATABASE_URL ||= "postgres://golden:golden@127.0.0.1:5432/golden";
// 저장 모의는 파서와 저장 병합이 **같은 모듈 인스턴스**(같은 WeakMap)여야 한다 — 두 진입점을 한 번들로 묶은
// 검증용 번들(서비스가 실제로 쓰는 것과 같은 소스)을 쓴다. 번들 경로는 환경변수로 바꿀 수 있다.
// 파서와 저장 병합은 **같은 모듈 인스턴스**(같은 내부 판정 WeakMap)여야 한다 — 둘 다 service.mjs 한 번들에서 쓴다.
const { parseReportDocumentHtml, emptyExtracted, applyParsedStructuredToExtracted, restoreFieldsForUnreadableSource } = await import("../dist/dart-bot/service.mjs");

const mk = (b) => `<DOCUMENT>${b}</DOCUMENT>`;
const table = (rows) => `<TABLE>${rows.map((r) => `<TR>${r.map((c) => `<TD>${c}</TD>`).join("")}</TR>`).join("")}</TABLE>`;
const clone = (value) => JSON.parse(JSON.stringify(value));

const storedWithContamination = () => {
  const extracted = clone(emptyExtracted);
  extracted.recipientDetails = [{ name: "가상투자조합", investmentAmount: 4000000000, investmentRatio: null, largestShareholder: null, representative: null }];
  extracted.subscribers = ["가상투자조합"];
  extracted.treasuryBondAcquisition = {
    ...clone(emptyExtracted.treasuryBondAcquisition),
    issueRound: "3회",
    bondName: "제3회 무기명식 무보증 전환사채",
    faceValue: 100000000,
    acquisitionAmount: 100000000,
  };
  extracted.treasuryBondSale = {
    ...clone(emptyExtracted.treasuryBondSale),
    issueRound: "3회",
    bondName: "제3회 무기명식 무보증 전환사채",
    saleAmount: 100000000,
  };
  extracted.conversionPrice = 999999;
  extracted.newShares = 777777;
  return extracted;
};

test("v226 조건① — 증권신고서의 매도 신호는 excluded 판정이 되어 저장된 자기사채 취득·매도 값과 신원을 비운다", () => {
  const html = mk(`<P>증권신고서(채무증권)</P><P>모집 또는 매출 증권의 종류 및 수 : 제3회 무기명식 무보증 전환사채</P><P>모집 또는 매출총액 : 10,000,000,000</P>${table([
    ["매도 대상 사채의 권면(전자등록) 금액(원)", "1,000,000,000"],
    ["처분 금액(원)", "950,000,000"],
    ["사채의 권면(전자등록)총액(원)", "10,000,000,000"],
  ])}`);
  const parsed = parseReportDocumentHtml(html, null);
  const extracted = storedWithContamination();
  applyParsedStructuredToExtracted(extracted, parsed.structured, "dart_zip");
  assert.equal(extracted.treasuryBondAcquisition.issueRound, null);
  assert.equal(extracted.treasuryBondAcquisition.bondName, null);
  assert.equal(extracted.treasuryBondAcquisition.acquisitionAmount, null);
  assert.equal(extracted.treasuryBondSale.issueRound, null);
  assert.equal(extracted.treasuryBondSale.bondName, null);
  assert.equal(extracted.treasuryBondSale.saleAmount, null);
  assert.deepEqual(extracted.treasuryBondSale.buyers, []);
});

test("v226 조건① — 실제 취득 사건 문서(resolved)는 저장된 취득 값을 새 확정값으로 바꾼다", () => {
  const html = readFileSync(new URL("./fixtures/sale-extract/iel-20261013000135-acquisition.html", import.meta.url), "utf8");
  const parsed = parseReportDocumentHtml(html, null);
  const extracted = storedWithContamination();
  applyParsedStructuredToExtracted(extracted, parsed.structured, "dart_zip");
  assert.equal(extracted.treasuryBondAcquisition.faceValue, 4500000000);
  assert.equal(extracted.treasuryBondAcquisition.acquisitionAmount, 4730971500);
  assert.equal(extracted.treasuryBondAcquisition.postAcquisitionBalance, 4500000000);
  assert.equal(extracted.treasuryBondAcquisition.issueRound, parsed.structured.issueRound);
  // 취득 문서이므로 매도 값은 비워진다(사건이 sale 아님).
  assert.equal(extracted.treasuryBondSale.saleAmount, null);
  assert.equal(extracted.treasuryBondSale.issueRound, null);
});

test("v226 조건① — 전환가액 판정이 conflict면 저장된 conversionPrice를 남기지 않고, fundingAmount는 resolved 확정값으로 덮는다", () => {
  const html = mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "10,000"]])}${table([["전환가액(원)", "전환가능주식수(주)"], ["5,000", "2,000,000"], ["10,000", "1,000,000"]])}`);
  const parsed = parseReportDocumentHtml(html, null);
  assert.equal(parsed.structured.conversionPrice, null);
  const extracted = storedWithContamination();
  extracted.fundingAmount = 123;
  applyParsedStructuredToExtracted(extracted, parsed.structured, "dart_zip");
  assert.equal(extracted.conversionPrice, null);
  // fundingAmount 는 resolved 이므로 확정값(10,000,000,000)으로 덮인다.
  assert.equal(extracted.fundingAmount, 10000000000);
});

test("v226 조건① — 전환주식수 판정이 conflict(ACODE와 같은 회차 행 상충)면 저장된 newShares를 남기지 않는다", () => {
  const acode = (code, value) => `<TABLE><TR><TD ACODE="${code}">${value}</TD></TR></TABLE>`;
  const html = mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제10회", "5,000", "2,000,000"], ["제10회", "10,000", "1,000,000"]])}${acode("STK_CNT", "3000000")}`);
  const parsed = parseReportDocumentHtml(html, null);
  assert.equal(parsed.structured.newShares, null);
  const extracted = storedWithContamination();
  applyParsedStructuredToExtracted(extracted, parsed.structured, "dart_zip");
  assert.equal(extracted.newShares, null);
});

test("v226 조건① — 전환가액 판정이 resolved면 신규 확정값이 저장값을 대신한다", () => {
  const html = mk(`<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제10회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"], ["전환가액 (원)", "5,000"]])}`);
  const parsed = parseReportDocumentHtml(html, null);
  assert.equal(parsed.structured.conversionPrice, 5000);
  const extracted = storedWithContamination();
  applyParsedStructuredToExtracted(extracted, parsed.structured, "dart_zip");
  assert.equal(extracted.conversionPrice, 5000);
});

test("v226 조건① — 원문을 읽지 못한 재파싱의 복원 경로는 기존 정상값을 삭제하지 않는다", () => {
  const extracted = clone(emptyExtracted);
  const stored = storedWithContamination();
  stored.conversionPrice = 5000;
  restoreFieldsForUnreadableSource(extracted, stored);
  assert.equal(extracted.conversionPrice, 5000);
  assert.equal(extracted.treasuryBondAcquisition.issueRound, "3회");
});

test("v226 조건① — JSON 직렬화를 거친 structured(내부 판정 없음)는 종전 병합 계약을 유지한다", () => {
  const html = mk(`<P>증권신고서(채무증권)</P><P>모집 또는 매출총액 : 10,000,000,000</P>${table([["매도 대상 사채의 권면(전자등록) 금액(원)", "1,000,000,000"], ["처분 금액(원)", "950,000,000"]])}`);
  const jsonStructured = JSON.parse(JSON.stringify(parseReportDocumentHtml(html, null).structured));
  const extracted = storedWithContamination();
  applyParsedStructuredToExtracted(extracted, jsonStructured, "dart_zip");
  // 판정이 없으면(직렬화된 값만) 저장값을 비우지 않는다 — 기존 계약.
  assert.equal(extracted.treasuryBondAcquisition.issueRound, "3회");
});
