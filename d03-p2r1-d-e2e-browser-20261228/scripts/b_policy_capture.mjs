/**
 * D-03 P2-R1-D — Telegram B안(텔레그램·요약) 격리 캡처 (adapted from P2-C tools/b-policy-capture.mjs).
 * 사용: node b_policy_capture.mjs <distDir> <label> [outPath]
 */
import { writeFileSync } from "node:fs";

process.env.NODE_ENV = "test";
process.env.DATABASE_URL ||= "postgres://p2c:p2c@127.0.0.1:5498/p2c";

const distDir = process.argv[2];
const label = process.argv[3] ?? "unknown";
const svc = await import(`${distDir}/dart-bot/service.mjs`);

const baseExtracted = (over = {}) => ({
  category: "전환사채 발행결정", exactIssuanceName: "제1회 전환사채", issueRound: "1회",
  originalDisclosureDate: null, correctionItems: [],
  fundingAmount: 20_000_000_000, marketCapRatio: null, issuePrice: null, conversionPrice: 2_000,
  conversionPriceHistory: [], lowestAdjustmentPrice: null, premiumRate: null, subscribers: [],
  lockupPeriod: null, bondRestriction: null, maturityRate: null, couponRate: null, conversionPeriod: null,
  conversionAmount: null, conversionMarketCapRatio: null,
  conversionExercise: { amount: null, price: null, shares: null, totalShares: null, ratio: null, exerciseDate: null },
  currentPrice: null, discountPremiumRate: null, originalDisclosurePrice: null, originalDiscountPremiumRate: null,
  newShares: null, existingShares: null, dilutionRate: null, paymentDate: null, maturityDate: null,
  interestPaymentMethod: null, useOfFundsItems: [], useOfFundsTranches: [], useOfFunds: null,
  recipientDetails: [], outstandingBonds: [],
  issuanceResult: { subscriptionCompetitionRate: null, subscriptionShares: null, subscriptionRate: null, subscriptionAmount: null, paidAmount: null, plannedAmount: null, issuedAmount: null, plannedShares: null, issuedShares: null, resultDate: null, status: null, unissuedTreatment: null },
  treasuryBondSale: { issueRound: null, bondName: null, issueDate: null, issuanceMethod: null, faceValue: null, saleAmount: null, salePurpose: null, receiptDate: null, conversionPrice: null, convertibleShares: null, maturityDate: null, buyers: [] },
  treasuryBondAcquisition: { issueRound: null, bondName: null, issueDate: null, issuanceMethod: null, faceValue: null, acquisitionAmount: null, acquisitionReason: null, futurePlan: null, fundingSource: null, acquisitionMethod: null, acquisitionDate: null, conversionPrice: null, maturityDate: null },
  relatedDisclosures: [],
  ...over,
});

const disclosure = (extracted) => ({
  receiptNo: "20260914000001", corpCode: "00123456", reportDate: "2026-09-14",
  title: "주요사항보고서(전환사채권발행결정)", corpName: "샘플바이오", stockCode: "123456",
  filerName: "샘플바이오", reportUrl: "https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20260914000001",
  category: "전환사채 발행결정", marketCap: 100_000_000_000, summary: "샘플 요약",
  extracted,
});

const scenarios = {
  S1_partial_sum_provable: baseExtracted({
    extractedEventId: "event:20260914000001:debt_issuance:CB:1회:CURRENT:cb",
    recipientDetails: [
      { name: "정상투자조합A", investmentAmount: 10_000_000_000, investmentRatio: 50 },
      { name: "보류투자조합", investmentAmount: null, amountStatus: "HELD", relationship: "계열회사" },
      { name: "정상투자조합C", investmentAmount: 2_000_000_000, investmentRatio: 10 },
    ],
    amountCandidates: [
      { index: 1, name: "보류투자조합", candidateAmount: 8_000_000_000, amountStatus: "HELD", ownership: "INDIVIDUAL", sourceCellId: "doc:20260914000001:t1:r1:c2" },
    ],
  }),
  S2_conflict_included: baseExtracted({
    extractedEventId: "event:20260914000001:debt_issuance:CB:1회:CURRENT:cb",
    recipientDetails: [
      { name: "정상투자조합A", investmentAmount: 10_000_000_000, investmentRatio: 50 },
      { name: "충돌투자조합", investmentAmount: null, amountStatus: "CONFLICT", relationship: "계열회사" },
    ],
    amountCandidates: [
      { index: 1, name: "충돌투자조합", candidateAmount: 8_000_000_000, amountStatus: "CONFLICT", ownership: "INDIVIDUAL", sourceCellId: "doc:20260914000001:t1:r2:c2" },
    ],
  }),
  S3_group_total_not_provable: baseExtracted({
    extractedEventId: "event:20260914000001:debt_issuance:CB:1회:CURRENT:cb",
    recipientDetails: [
      { name: "정상투자조합A", investmentAmount: 10_000_000_000, investmentRatio: 50 },
      { name: "그룹총액조합", investmentAmount: null, amountStatus: "HELD", relationship: "계열회사" },
    ],
    amountCandidates: [
      { index: 1, name: "그룹총액조합", candidateAmount: null, amountStatus: "HELD", ownership: "GROUP_TOTAL", sourceCellId: "doc:20260914000001:t1:r1:c2" },
    ],
  }),
  S4_duplicate_name_not_provable: baseExtracted({
    extractedEventId: "event:20260914000001:debt_issuance:CB:1회:CURRENT:cb",
    recipientDetails: [
      { name: "정상투자조합A", investmentAmount: 10_000_000_000, investmentRatio: 50 },
      { name: "정상투자조합A", investmentAmount: 10_000_000_000, investmentRatio: 50 },
      { name: "보류투자조합", investmentAmount: null, amountStatus: "HELD", relationship: "계열회사" },
    ],
    amountCandidates: [
      { index: 2, name: "보류투자조합", candidateAmount: 8_000_000_000, amountStatus: "HELD", ownership: "INDIVIDUAL", sourceCellId: "doc:20260914000001:t1:r3:c2" },
    ],
  }),
  S5_single_held_only: baseExtracted({
    fundingAmount: null,
    extractedEventId: "event:20260914000001:debt_issuance:CB:1회:CURRENT:cb",
    recipientDetails: [
      { name: "보류투자조합", investmentAmount: null, amountStatus: "HELD", relationship: "계열회사" },
    ],
    amountCandidates: [
      { index: 0, name: "보류투자조합", candidateAmount: 8_000_000_000, amountStatus: "HELD", ownership: "INDIVIDUAL", sourceCellId: "doc:20260914000001:t1:r1:c2" },
    ],
  }),
  S6_normal_only_control: baseExtracted({
    extractedEventId: "event:20260914000001:debt_issuance:CB:1회:CURRENT:cb",
    recipientDetails: [
      { name: "정상투자조합A", investmentAmount: 10_000_000_000, investmentRatio: 50 },
      { name: "정상투자조합C", investmentAmount: 2_000_000_000, investmentRatio: 10 },
    ],
  }),
};

const out = {};
for (const [id, extracted] of Object.entries(scenarios)) {
  const rendered = svc.renderDisclosure(disclosure(extracted));
  const summary = svc.formatInvestorSummary(extracted.recipientDetails, extracted.subscribers ?? [], {});
  out[id] = {
    renderDisclosure: rendered,
    recipientBlock: rendered.split("\n").filter((l) => /발행대상|^• |금액|보류|충돌|확인된 금액|^※/.test(l)).join("\n"),
    formatInvestorSummary: summary,
  };
}
const outPath = process.argv[4] || `${process.env.F1_OUT_DIR}/telegram-b-${label}.json`;
writeFileSync(outPath, JSON.stringify({ label, distDir, scenarios: out }, null, 2) + "\n");
console.log(JSON.stringify(out, null, 2));
