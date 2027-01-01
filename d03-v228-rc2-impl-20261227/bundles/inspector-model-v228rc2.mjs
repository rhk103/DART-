import { createRequire as __bannerCrReq } from 'node:module';
import __bannerPath from 'node:path';
import __bannerUrl from 'node:url';
globalThis.require = __bannerCrReq(import.meta.url);
globalThis.__filename = __bannerUrl.fileURLToPath(import.meta.url);
globalThis.__dirname = __bannerPath.dirname(globalThis.__filename);


// dart/artifacts/dart-admin/src/lib/amount-format.ts
function formatAmountValue(value, empty = "\uBBF8\uC9D1\uACC4") {
  if (value === null || value === void 0 || !Number.isFinite(value)) {
    return { display: empty, sub: null, isZero: false, isUnaggregated: true };
  }
  if (value === 0) {
    return { display: "0\uC6D0", sub: null, isZero: true, isUnaggregated: false };
  }
  const fullWon = `${new Intl.NumberFormat("ko-KR", { maximumFractionDigits: 0 }).format(value)}\uC6D0`;
  const absolute = Math.abs(value);
  if (absolute >= 1e12) {
    let jo = Math.floor(absolute / 1e12);
    let eok = Math.round(absolute % 1e12 / 1e8);
    if (eok >= 1e4) {
      jo += 1;
      eok = 0;
    }
    const sign = value < 0 ? "-" : "";
    return {
      display: eok > 0 ? `${sign}${jo}\uC870 ${eok.toLocaleString("ko-KR")}\uC5B5 \uC6D0` : `${sign}${jo}\uC870 \uC6D0`,
      sub: fullWon,
      isZero: false,
      isUnaggregated: false
    };
  }
  if (absolute >= 1e8) {
    const eok = value / 1e8;
    const formatted = new Intl.NumberFormat("ko-KR", {
      maximumFractionDigits: Math.abs(eok) >= 100 ? 0 : 1
    }).format(eok);
    return { display: `${formatted}\uC5B5 \uC6D0`, sub: fullWon, isZero: false, isUnaggregated: false };
  }
  if (absolute >= 1e4) {
    const man = value / 1e4;
    const digits = Math.abs(man) >= 100 ? 0 : 1;
    const roundedMan = Number(man.toFixed(digits));
    if (Math.abs(roundedMan) >= 1e4) {
      const eok = new Intl.NumberFormat("ko-KR", { maximumFractionDigits: 1 }).format(roundedMan / 1e4);
      return { display: `${eok}\uC5B5 \uC6D0`, sub: fullWon, isZero: false, isUnaggregated: false };
    }
    const formatted = new Intl.NumberFormat("ko-KR", { maximumFractionDigits: digits }).format(man);
    return { display: `${formatted}\uB9CC\uC6D0`, sub: fullWon, isZero: false, isUnaggregated: false };
  }
  return { display: fullWon, sub: null, isZero: false, isUnaggregated: false };
}

// dart/lib/disclosure-domain/src/field-labels.ts
var DISCLOSURE_FIELD_LABELS = {
  category: "\uCE74\uD14C\uACE0\uB9AC",
  corpName: "\uD68C\uC0AC\uBA85",
  receiptNo: "\uC811\uC218\uBC88\uD638",
  currency: "\uD1B5\uD654",
  marketCap: "\uC2DC\uAC00\uCD1D\uC561",
  exactIssuanceName: "\uBC1C\uD589 \uBA85\uCE6D",
  issueRound: "\uD68C\uCC28",
  originalDisclosureDate: "\uCD5C\uCD08 \uACF5\uC2DC\uC77C",
  correctionReason: "\uC815\uC815 \uC0AC\uC720",
  correctionItems: "\uC815\uC815 \uD56D\uBAA9",
  fundingAmount: "\uC790\uAE08\uC870\uB2EC \uAE08\uC561",
  fundingAmountText: "\uAE08\uC561 \uC6D0\uBB38",
  marketCapRatio: "\uC2DC\uAC00\uCD1D\uC561 \uB300\uBE44 \uC870\uB2EC \uBE44\uC728",
  issuePrice: "\uBC1C\uD589\uAC00\uC561",
  conversionPrice: "\uC804\uD658\uAC00\uC561",
  conversionPriceHistory: "\uC804\uD658\uAC00\uC561 \uBCC0\uACBD \uC774\uB825",
  currentPrice: "\uD604\uC7AC\uAC00",
  premiumRate: "\uACF5\uC2DC \uC6D0\uBB38 \uD560\uC99D\uB960",
  discountPremiumRate: "\uC804\uD658\uAC00 \uB300\uBE44 \uD604\uC7AC\uAC00 (\uCC28\uC775\xB7\uC190\uC2E4)",
  lowestAdjustmentPrice: "\uCD5C\uC800 \uC870\uC815\uAC00\uC561",
  couponRate: "\uD45C\uBA74\uC774\uC728",
  maturityRate: "\uB9CC\uAE30\uC774\uC728",
  paymentDate: "\uB0A9\uC785\uC77C",
  disposalDate: "\uCC98\uBD84\uC608\uC815\uC77C",
  disposalEndDate: "\uCC98\uBD84\uC608\uC815 \uC885\uB8CC\uC77C",
  disposalPeriodText: "\uCC98\uBD84\uC608\uC815\uC77C \uC6D0\uBB38",
  maturityDate: "\uB9CC\uAE30\uC77C",
  conversionPeriod: "\uCCAD\uAD6C\xB7\uD589\uC0AC \uAE30\uAC04",
  conversionAmount: "\uC804\uD658\uC0AC\uCC44 \uBC1C\uD589\uAE08\uC561",
  conversionMarketCapRatio: "\uC804\uD658\uC0AC\uCC44 \uC2DC\uAC00\uCD1D\uC561 \uB300\uBE44 \uBE44\uC728",
  originalDisclosurePrice: "\uCD5C\uCD08 \uACF5\uC2DC\uC77C \uC8FC\uAC00",
  originalDiscountPremiumRate: "\uCD5C\uCD08 \uACF5\uC2DC\uC77C \uC8FC\uAC00 \uB300\uBE44 \uD604\uC7AC\uAC00 (\uCC28\uC775\xB7\uC190\uC2E4)",
  originalConversionPrice: "\uCD5C\uCD08 \uACF5\uC2DC \uC804\uD658\uAC00\uC561",
  originalLowestAdjustmentPrice: "\uCD5C\uCD08 \uACF5\uC2DC \uCD5C\uC800 \uC870\uC815\uAC00\uC561",
  priceBasisAdjustment: "\uC8FC\uAC00 \uAE30\uC900 \uBCF4\uC815\uACC4\uC218",
  conversionRatio: "\uC804\uD658\uBE44\uC728",
  conversionShares: "\uC804\uD658 \uAC00\uB2A5 \uC8FC\uC2DD\uC218",
  convertibleSharesBefore: "\uBCD1\uD569\xB7\uAC10\uC790 \uC804 \uC804\uD658\uAC00\uB2A5\uC8FC\uC2DD\uC218",
  newShares: "\uC2E0\uC8FC \uBC1C\uD589\uC8FC\uC2DD\uC218",
  existingShares: "\uAE30\uC874 \uBC1C\uD589\uC8FC\uC2DD\uC218",
  dilutionRate: "\uD76C\uC11D\uB960",
  useOfFunds: "\uC790\uAE08 \uC0AC\uC6A9 \uBAA9\uC801",
  useOfFundsItems: "\uC790\uAE08 \uC0AC\uC6A9 \uBAA9\uC801\uBCC4 \uAE08\uC561",
  subscribers: "\uCCAD\uC57D\xB7\uBC1C\uD589 \uB300\uC0C1",
  recipientDetails: "\uBC1C\uD589 \uB300\uC0C1 \uC0C1\uC138",
  lockupPeriod: "\uBCF4\uD638\uC608\uC218\xB7\uC758\uBB34\uBCF4\uC720 \uAE30\uAC04",
  bondRestriction: "\uC0AC\uCC44 \uC870\uAC74",
  outstandingBonds: "\uBBF8\uC0C1\uD658 \uC0AC\uCC44",
  outstandingBondsAsOf: "\uBBF8\uC0C1\uD658 \uC0AC\uCC44 \uAE30\uC900\uC77C",
  conversionExercise: "\uC804\uD658\uCCAD\uAD6C \uC815\uBCF4",
  issuanceResult: "\uBC1C\uD589 \uACB0\uACFC",
  issuanceMethod: "\uBC1C\uD589 \uBC29\uBC95",
  relatedDisclosures: "\uAD00\uB828 \uACF5\uC2DC",
  treasuryBondSale: "\uC790\uAE30\uCC44\uAD8C \uB9E4\uB3C4",
  treasuryBondAcquisition: "\uC790\uAE30\uCC44\uAD8C \uCDE8\uB4DD",
  delayHistory: "\uB0A9\uC785\uC77C \uC5F0\uAE30 \uC774\uB825",
  totalOverhang: "\uC804\uCCB4 \uBBF8\uC0C1\uD658 \uADDC\uBAA8",
  refixing: "\uB9AC\uD53D\uC2F1 \uC870\uAC74",
  callOption: "\uCF5C\uC635\uC158",
  putOption: "\uD48B\uC635\uC158",
  hasPriceDeclineRefixing: "\uC2DC\uAC00\uD558\uB77D \uB9AC\uD53D\uC2F1",
  isWithdrawal: "\uCCA0\uD68C \uC5EC\uBD80",
  stockPledgeRisk: "\uC8FC\uC2DD \uB2F4\uBCF4 \uB9AC\uC2A4\uD06C",
  priceAdjustments: "\uAC00\uC561 \uC870\uC815 \uB0B4\uC5ED",
  withdrawalReason: "\uCCA0\uD68C \uC0AC\uC720",
  subsidiaryContext: "\uC790\uD68C\uC0AC \uAD00\uB828",
  newShareListingDate: "\uC2E0\uC8FC \uC0C1\uC7A5 \uC608\uC815\uC77C",
  newShareAllotmentDate: "\uC2E0\uC8FC \uBC30\uC815\uC77C",
  publicSubscriptionPeriod: "\uACF5\uBAA8 \uCCAD\uC57D \uAE30\uAC04",
  shareholderSubscriptionPeriod: "\uC8FC\uC8FC \uCCAD\uC57D \uAE30\uAC04",
  foreignAmount: "\uC678\uD654 \uAE08\uC561",
  exchangeRate: "\uC801\uC6A9 \uD658\uC728",
  pricingDate: "\uAC00\uACA9 \uACB0\uC815\uC77C",
  interestPaymentMethod: "\uC774\uC790 \uC9C0\uAE09\uBC29\uBC95",
  borrowingTerms: "\uCC28\uC785 \uC870\uAC74",
  exchangeTarget: "\uAD50\uD658 \uB300\uC0C1",
  callOptionDesignation: "\uCF5C\uC635\uC158 \uC9C0\uC815",
  claimPeriod: "\uCCAD\uAD6C \uAE30\uAC04",
  interestRate: "\uD45C\uBA74\uC774\uC790\uC728",
  corporateEntities: "\uAE30\uC5C5 \uC2E4\uCCB4",
  financials: "\uC7AC\uBB34 \uC815\uBCF4",
  terms: "\uC870\uAC74",
  floorRate: "\uD558\uD55C \uBE44\uC728",
  hasUpwardAdjustment: "\uC0C1\uD5A5 \uC870\uC815 \uAC00\uB2A5",
  limitRate: "\uD55C\uB3C4",
  maxAmount: "\uCD5C\uB300 \uAE08\uC561",
  hasCallOption: "\uCF5C\uC635\uC158 \uBCF4\uC720",
  designatedParty: "\uC9C0\uC815 \uB300\uC0C1",
  amount: "\uAE08\uC561",
  ratio: "\uBE44\uC728",
  status: "\uC0C1\uD0DC",
  paidAmount: "\uB0A9\uC785\uAE08\uC561",
  resultDate: "\uACB0\uACFC\uC77C",
  issuedAmount: "\uBC1C\uD589\uAE08\uC561",
  issuedShares: "\uBC1C\uD589\uC8FC\uC2DD\uC218",
  plannedAmount: "\uBC1C\uD589\uC608\uC815\uAE08\uC561",
  plannedShares: "\uBC1C\uD589\uC608\uC815\uC8FC\uC2DD\uC218",
  subscriptionRate: "\uCCAD\uC57D\uB960",
  unissuedTreatment: "\uBBF8\uBC1C\uD589 \uCC98\uB9AC",
  subscriptionAmount: "\uCCAD\uC57D\uAE08\uC561",
  subscriptionShares: "\uCCAD\uC57D\uC8FC\uC2DD\uC218",
  subscriptionCompetitionRate: "\uCCAD\uC57D\uACBD\uC7C1\uB960",
  saleAmount: "\uB9E4\uB3C4\uAE08\uC561",
  acquisitionAmount: "\uCDE8\uB4DD\uAE08\uC561",
  salePrice: "\uB9E4\uB3C4\uAC00",
  acquisitionPrice: "\uCDE8\uB4DD\uAC00",
  buyer: "\uB9E4\uC218\uC790",
  seller: "\uB9E4\uB3C4\uC790",
  bondName: "\uC0AC\uCC44 \uBA85\uCE6D",
  before: "\uC870\uC815 \uC804",
  after: "\uC870\uC815 \uD6C4",
  date: "\uB0A0\uC9DC",
  count: "\uD69F\uC218",
  months: "\uC9C0\uC5F0 \uAC1C\uC6D4",
  borrowingType: "\uCC28\uC785 \uC720\uD615",
  borrowingPurpose: "\uCC28\uC785 \uBAA9\uC801",
  lender: "\uB300\uC5EC\uC790",
  repaymentDate: "\uC0C1\uD658\uC77C",
  balance: "\uC794\uC561",
  convertibleShares: "\uC804\uD658\uAC00\uB2A5\uC8FC\uC2DD\uC218",
  investor: "\uD22C\uC790\uC790",
  name: "\uC774\uB984",
  investmentAmount: "\uD22C\uC790\uAE08\uC561",
  investmentRatio: "\uD22C\uC790\uBE44\uC728",
  largestShareholder: "\uCD5C\uB300\uC8FC\uC8FC",
  representative: "\uB300\uD45C",
  relationship: "\uAD00\uACC4",
  equity: "\uC790\uBCF8",
  debt: "\uBD80\uCC44",
  revenue: "\uB9E4\uCD9C",
  netIncome: "\uC21C\uC774\uC775",
  title: "\uC81C\uBAA9",
  url: "\uB9C1\uD06C",
  field: "\uD56D\uBAA9",
  previous: "\uC815\uC815 \uC804",
  current: "\uC815\uC815 \uD6C4",
  reason: "\uC0AC\uC720",
  rounds: "\uD68C\uCC28\uBCC4 \uB0B4\uC5ED",
  round: "\uD68C\uCC28",
  shares: "\uC8FC\uC2DD\uC218",
  exerciseDate: "\uD589\uC0AC\uC77C",
  listingDate: "\uC0C1\uC7A5\uC77C",
  claimant: "\uCCAD\uAD6C\uC778",
  claimAmount: "\uCCAD\uAD6C\uAE08\uC561",
  role: "\uC5ED\uD560",
  securityType: "\uC99D\uAD8C \uC885\uB958",
  condition: "\uC870\uAC74",
  description: "\uC124\uBA85",
  label: "\uB77C\uBCA8",
  bondInterestRate: "\uCC44\uAD8C \uC774\uC790\uC728",
  analysisVersion: "\uBD84\uC11D \uBC84\uC804",
  confidence: "\uBD84\uC11D \uC2E0\uB8B0\uB3C4",
  gateIssues: "\uAC80\uC99D \uBCF4\uB958 \uC0AC\uC720",
  useOfFundsTranches: "\uD68C\uCC28\uBCC4 \uC790\uAE08 \uC0AC\uC6A9",
  convertibleBondRights: "\uC804\uD658\uC0AC\uCC44\xB7\uC2E0\uC8FC\uC778\uC218\uAD8C\uBD80\uC0AC\uCC44 \uC5EC\uBD80",
  faceValueFromTargetRow: "\uAD8C\uBA74\uAE08\uC561(\uC6D0\uBB38 \uD45C)",
  priceAdjustmentNotice: "\uAC00\uC561 \uC870\uC815 \uC548\uB0B4 \uD45C",
  totalShares: "\uC804\uD658\uCCAD\uAD6C \uD6C4 \uCD1D \uBC1C\uD589\uC8FC\uC2DD\uC218"
};
function disclosureFieldLabel(key) {
  const known = DISCLOSURE_FIELD_LABELS[key];
  if (known) return known;
  const leaf = key.split(".").at(-1) ?? key;
  return DISCLOSURE_FIELD_LABELS[leaf] ?? leaf.replace(/([a-z])([A-Z])/g, "$1 $2");
}

// dart/lib/disclosure-domain/src/disposal-period.ts
var ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;
var PERIOD_MARKER = /~|∼|～|부터/;
function isoOrNull(value) {
  const text = typeof value === "string" ? value.trim() : "";
  return ISO_DATE.test(text) ? text : null;
}
function disposalPeriodDisplay(fields) {
  const start = isoOrNull(fields.disposalDate);
  const end = isoOrNull(fields.disposalEndDate);
  const raw = typeof fields.disposalPeriodText === "string" ? fields.disposalPeriodText.trim() : "";
  if (!start && !end && !raw) return null;
  if (raw === "-") {
    return { label: "\uCC98\uBD84\uC608\uC815\uC77C", value: "\uBBF8\uAE30\uC7AC", needsCheck: false };
  }
  if (start && end) {
    if (end < start) {
      return {
        label: "\uCC98\uBD84\uC608\uC815\uAE30\uAC04",
        value: `${raw || `${start} ~ ${end}`} (\uD655\uC778 \uD544\uC694)`,
        needsCheck: true
      };
    }
    return { label: "\uCC98\uBD84\uC608\uC815\uAE30\uAC04", value: `${start} ~ ${end}`, needsCheck: false };
  }
  if (start) {
    if (raw && PERIOD_MARKER.test(raw)) {
      return {
        label: "\uCC98\uBD84\uC608\uC815\uAE30\uAC04",
        value: `${start} (\uC6D0\uBB38: ${raw}) \uD655\uC778 \uD544\uC694`,
        needsCheck: true
      };
    }
    return { label: "\uCC98\uBD84\uC608\uC815\uC77C", value: start, needsCheck: false };
  }
  return {
    label: raw && PERIOD_MARKER.test(raw) ? "\uCC98\uBD84\uC608\uC815\uAE30\uAC04" : "\uCC98\uBD84\uC608\uC815\uC77C",
    value: `${raw} (\uD655\uC778 \uD544\uC694)`,
    needsCheck: true
  };
}

// dart/lib/disclosure-domain/src/report-taxonomy.ts
var FORM_RULES = [
  // 철회·취소는 발행 서식의 이름을 그대로 달고 나온다 — 먼저 본다.
  ["withdrawal", /(?:발행|증자|사채)\s*(?:결정)?\s*(?:철회|취소)/],
  ["merger", /회사\s*합병\s*결정|합병등\s*종료보고서|주식\s*교환\s*[ㆍ·]?\s*이전\s*결정/],
  ["share_merge", /주식\s*병합\s*결정/],
  ["share_split", /주식\s*분할\s*결정/],
  ["cancellation", /주식\s*소각\s*결정/],
  ["capital_reduction", /감자\s*결정|자본\s*감소\s*결정/],
  // 2026-12-07 P1-3 승격: 무상증자·권리락·거래정지는 자금조달이 아니다. 종전에는 서식 규칙에
  // 없어 `other`(기본 흐름 funding)로 떨어지고 `classifyReport`의 `증자` 부분일치가
  // 유상증자로 분류했다(코나아이 20260914000091 `주권매매거래정지 (무상증자)`가
  // `[자금조달 공시 · 유상증자]`로 발송).
  ["trading_suspension", /(?:주권|주식)?\s*매매\s*거래\s*정지|거래\s*정지/],
  ["bonus_issue", /무상\s*증자/],
  ["rights_detachment", /권리\s*락/],
  // 가액조정은 행사보다 먼저 — "신주인수권행사가액의조정"은 행사가 아니라 조정이다.
  ["price_adjustment", /(?:전환|행사|교환)가액\s*의?\s*조정/],
  // 매도·매각·처분은 취득보다 먼저 — "만기전 취득 후 재매각"은 매도 사건이다.
  ["treasury_sale", /자기\s*(?:전환|신주인수권부|교환)?\s*사채\s*매도|자기주식\s*처분|자사주\s*처분|(?:사채|채권)\s*매도|매도\s*결정|재?\s*매각|매각\s*결정|처분\s*결정/],
  // `자기` 접두어가 없는 만기 전 사채 취득(발행후만기전사채취득)도 취득 사건이다.
  ["treasury_acquire", /자기\s*(?:전환|신주인수권부|교환)?\s*사채\s*만기\s*전\s*취득|자기주식\s*취득|만기\s*전\s*(?:사채|채권)\s*취득|사채\s*만기\s*전\s*취득/],
  ["conversion_exercise", /(?:전환|교환)\s*청구권?\s*행사|(?:전환|교환)\s*권\s*행사|(?:전환|교환)\s*청구(?!\s*기간|권)/],
  ["warrant_exercise", /신주인수권\s*행사/],
  ["issuance_result", /증권\s*발행\s*결과|청약\s*결과|납입\s*결과|발행\s*실적|발행\s*결과/],
  // 매수선택권(콜옵션) 행사자 지정·양도 — 사채를 새로 발행하는 문서도, 조달 문서도 아니다.
  ["designation", /매수\s*선택권\s*행사자|콜옵션\s*행사자|행사자\s*지정/],
  // 2026-12-08 (클로드 1~3권 검증 ②): 증권신고서를 **채무증권·지분증권 두 서식**으로 나눈다.
  // 종전에는 채무증권만 잡아 지분증권 신고서가 `other`(흐름 funding)로 떨어졌고, `other`가
  // 신규 조달로 합산되는 fail-open에 걸려 발행결정·발행결과와 삼중 계상됐다.
  ["bond_prospectus", /증권\s*신고서\s*\(\s*채무증권/],
  ["equity_prospectus", /증권\s*신고서\s*\(\s*지분증권/],
  ["eb", /교환\s*사채/],
  ["bw", /신주\s*인수권\s*부\s*사채/],
  ["rcps", /상환\s*전환\s*우선주/],
  ["cb", /전환\s*사채/],
  ["rights_issue", /유상\s*증자\s*결정|제3자\s*배정|주주\s*배정|일반\s*공모/],
  // 2026-12-12 D-020: 유형 표기 없는 증권신고서(집합투자증권·합병·단독 표기 등)는 발행 예고다.
  // 사채·증자 단어가 있는 신고서는 위 서식(cb·bw·eb·rcps·rights_issue)을 유지하고, 남은
  // 신고서만 여기서 흡수한다. FUND_RAISING_FORMS에 넣지 않으므로 수집 범위는 변하지 않는다
  // (키워드 게이트로만 수집) — 흐름·금액 성격만 prospectus로 분리해 합산 이중 계상을 막는다.
  ["other_prospectus", /증권\s*신고서/],
  ["borrowing", /단기\s*차입금|자금\s*차입|차입금\s*증가/]
];
function classifyReportForm(title) {
  const text = String(title ?? "").normalize("NFKC");
  if (!text.trim()) return "other";
  const body = text.replace(/^\s*\[\s*(?:첨부|기재)?\s*정정\s*\]\s*/u, "");
  for (const [form, pattern] of FORM_RULES) {
    if (pattern.test(body)) return form;
  }
  return "other";
}
var WITHDRAWAL_TITLE_PATTERN = /철회/;
function isWithdrawalTitle(title) {
  return WITHDRAWAL_TITLE_PATTERN.test(String(title ?? ""));
}
var CAPITAL_EVENT_FORMS = /* @__PURE__ */ new Set([
  "merger",
  "share_merge",
  "share_split",
  "cancellation",
  "capital_reduction"
]);
function isCapitalEventForm(form) {
  return CAPITAL_EVENT_FORMS.has(form);
}

// dart/lib/disclosure-domain/src/funding.ts
var KIND_OF_FORM = {
  rights_issue: "issuance",
  cb: "issuance",
  bw: "issuance",
  eb: "issuance",
  rcps: "issuance",
  bond_prospectus: "prospectus",
  equity_prospectus: "prospectus",
  other_prospectus: "prospectus",
  treasury_acquire: "acquisition",
  treasury_sale: "sale",
  conversion_exercise: "conversion_exercise",
  warrant_exercise: "conversion_exercise",
  price_adjustment: "adjustment",
  designation: "designation",
  issuance_result: "issuance_result",
  borrowing: "borrowing",
  merger: "issuance",
  share_merge: "issuance",
  share_split: "issuance",
  cancellation: "issuance",
  capital_reduction: "issuance",
  bonus_issue: "issuance",
  rights_detachment: "adjustment",
  trading_suspension: "adjustment",
  withdrawal: "withdrawal",
  // 미분류 제목의 기본값 — 종전에는 `issuance`였다. 서식도 폴백 정규식도 맞지 않는 제목을
  // 신규 조달로 더하면 누적 조달이 조용히 부푼다(클로드 1~3권 검증 ② fail-open). 금액을
  // 표시하지 않고 합산에서도 뺀다.
  other: "unclassified"
};
function kindOf(form) {
  return KIND_OF_FORM[form];
}
var FUNDING_AMOUNT_KIND_PATTERNS = {
  /**
   * 정정·첨부추가는 원공시 금액을 다시 적은 문서다. 둘을 함께 세면 같은 조달이 두 번
   * 잡혀 누적 조달이 두 배가 된다(2026-11-22 `/public/stats` 53.1조 → 실제 조달 26.4조 기준).
   * `[첨부추가]`는 제목에 '정정'이 없지만 같은 원공시를 다시 낸 문서라 함께 뺀다.
   */
  correction: "\uC815\uC815|\uCCA8\uBD80\uCD94\uAC00",
  withdrawal: "\uCCA0\uD68C",
  /**
   * 발행결과 — **`report-taxonomy`의 `issuance_result` 서식 규칙과 같은 문자열이어야 한다.**
   * 2026-12-06 P1-5(2/2) 실측: 종전에는 `증권 발행 결과`만 잡아, DART 자율공시 제목인
   * `유상증자또는주식관련사채등의발행결과(자율공시)`(30일 35건)가 발행(issuance)으로 남았다.
   * 그래서 JS 판정과 SQL 누적 합계가 같은 공시를 다르게 처리했다(예상금액 vs 실제금액).
   */
  issuanceResult: "\uC99D\uAD8C\\s*\uBC1C\uD589\\s*\uACB0\uACFC|\uCCAD\uC57D\\s*\uACB0\uACFC|\uB0A9\uC785\\s*\uACB0\uACFC|\uBC1C\uD589\\s*\uC2E4\uC801|\uBC1C\uD589\\s*\uACB0\uACFC",
  /** '신주인수권행사가액의조정'은 행사가 아니라 가액 조정 공시다 — 행사 규칙보다 먼저 본다. */
  adjustmentFirst: "\uAC00\uC561\\s*(?:\uC758)?\\s*\uC870\uC815|\uAC00\uC561\uC870\uC815",
  conversionExercise: "\uC804\uD658\uCCAD\uAD6C\uAD8C\\s*\uD589\uC0AC|\uC2E0\uC8FC\uC778\uC218\uAD8C\\s*\uD589\uC0AC|\uAD50\uD658\uCCAD\uAD6C|\uC804\uD658\uCCAD\uAD6C",
  acquisition: "(?:\uB9CC\uAE30\\s*\uC804|\uC0AC\uCC44)?\\s*\uCDE8\uB4DD",
  acquisitionExcluded: "\uCDE8\uB4DD\\s*\uD6C4|\uC18C\uAC01",
  /**
   * 매수선택권(콜옵션) 행사자 지정 — 사채를 새로 발행하는 문서가 아니라 **지정·양도** 문서다.
   * (2026-12-01 지엔코 20261201000356: `전환사채매수선택권행사자지정`이 `발행`으로 분류됐다.)
   */
  designation: "\uB9E4\uC218\\s*\uC120\uD0DD\uAD8C\\s*\uD589\uC0AC\uC790|\uCF5C\uC635\uC158\\s*\uD589\uC0AC\uC790|\uD589\uC0AC\uC790\\s*\uC9C0\uC815",
  // 2026-12-03: `자기주식처분결과보고서`는 제목에 `처분 결정`이 없어 발행(issuance)으로 분류됐고,
  // 공개 피드·상세의 금액이 비어 있었다(농심 20261203000075 — 1,125.0억 원 처분).
  sale: "(?:\uC0AC\uCC44|\uCC44\uAD8C)\\s*\uB9E4\uB3C4|\uB9E4\uB3C4\\s*\uACB0\uC815|\uC7AC?\\s*\uB9E4\uAC01|\uB9E4\uAC01\\s*\uACB0\uC815|\uCC98\uBD84\\s*\uACB0\uC815|\uC790\uAE30\uC8FC\uC2DD\\s*\uCC98\uBD84|\uC790\uC0AC\uC8FC\\s*\uCC98\uBD84",
  adjustmentFallback: "\uAC00\uC561\\s*(?:\uC758)?\\s*\uC870\uC815|\uAC00\uC561\uC870\uC815|\uD589\uC0AC\uAC00\uC561|\uAD50\uD658\uAC00\uC561|\uC804\uD658\uAC00\uC561",
  borrowing: "\uCC28\uC785"
};
function titleMatches(pattern, text) {
  return new RegExp(pattern, "u").test(text);
}
function isNonFundingProspectus(title) {
  const text = (title ?? "").normalize("NFKC").replace(/\s+/gu, "");
  if (!text.includes("\uC99D\uAD8C\uC2E0\uACE0\uC11C")) return false;
  return /합병|분할|주식교환|주식의?포괄적?교환|포괄적주식교환|영업양수도/u.test(text);
}
function classifyFundingAmountKind(title) {
  const text = (title ?? "").replace(/\s+/gu, " ");
  if (!text.trim()) return "unclassified";
  if (isWithdrawalTitle(text)) return "withdrawal";
  const form = classifyReportForm(text);
  if (form !== "other") return kindOf(form);
  return legacyKindOfUnclassifiedTitle(text);
}
function legacyKindOfUnclassifiedTitle(text) {
  if (titleMatches(FUNDING_AMOUNT_KIND_PATTERNS.issuanceResult, text)) return "issuance_result";
  if (titleMatches(FUNDING_AMOUNT_KIND_PATTERNS.adjustmentFirst, text)) return "adjustment";
  if (titleMatches(FUNDING_AMOUNT_KIND_PATTERNS.designation, text)) return "designation";
  if (titleMatches(FUNDING_AMOUNT_KIND_PATTERNS.conversionExercise, text)) return "conversion_exercise";
  if (titleMatches(FUNDING_AMOUNT_KIND_PATTERNS.sale, text)) return "sale";
  if (titleMatches(FUNDING_AMOUNT_KIND_PATTERNS.acquisition, text) && !titleMatches(FUNDING_AMOUNT_KIND_PATTERNS.acquisitionExcluded, text)) return "acquisition";
  if (titleMatches(FUNDING_AMOUNT_KIND_PATTERNS.adjustmentFallback, text)) return "adjustment";
  if (titleMatches(FUNDING_AMOUNT_KIND_PATTERNS.borrowing, text)) return "borrowing";
  return "unclassified";
}
function objectValue(value) {
  return value && typeof value === "object" && !Array.isArray(value) ? value : {};
}
function adjustmentNoticeAmount(extracted) {
  const rows = objectValue(extracted).priceAdjustmentNotice;
  if (!Array.isArray(rows) || rows.length === 0) return null;
  const seen = /* @__PURE__ */ new Set();
  let total = 0;
  let counted = 0;
  for (const row of rows) {
    const entry = objectValue(row);
    if (entry.round === null || entry.round === void 0 || entry.round === "") return null;
    const round = Number(entry.round);
    if (!Number.isFinite(round)) return null;
    if (seen.has(round)) continue;
    seen.add(round);
    const rawAmount = entry.unexercisedFaceAmount;
    if (rawAmount === null || rawAmount === void 0 || rawAmount === "" || typeof rawAmount === "boolean") return null;
    const amount = Number(rawAmount);
    if (!Number.isFinite(amount) || amount < 0 || amount > 0 && amount < 1e6) return null;
    total += amount;
    counted += 1;
  }
  return counted > 0 ? total : null;
}

// dart/lib/disclosure-domain/src/recipients.ts
var FINANCIAL_INSTITUTION_PATTERN = /증권|은행|자산운용|투자신탁|캐피탈|보험|신탁/;
var CORPORATE_NAME_PATTERN = /(?:주식회사|㈜|\(주\)|유한회사|유한책임회사|조합|펀드|투자|파트너스|캐피탈|홀딩스|컴퍼니|Inc|Corp|Ltd|LLC|Fund|Capital|Partners)/i;
function isFinancialInstitution(name) {
  return FINANCIAL_INSTITUTION_PATTERN.test(name ?? "");
}
function hasReportedFinancials(financials) {
  if (!financials) return false;
  const reported = (value) => value !== null && value !== void 0 && value !== 0;
  return reported(financials.equity) || reported(financials.debt) || reported(financials.revenue) || reported(financials.netIncome);
}
function financialRiskSignals(name, financials) {
  if (!financials) return [];
  if (!CORPORATE_NAME_PATTERN.test(name ?? "")) return [];
  if (isFinancialInstitution(name)) return [];
  if (!hasReportedFinancials(financials)) return [];
  const signals = [];
  const revenue = financials.revenue ?? null;
  const equity = financials.equity ?? null;
  if (revenue !== null && revenue <= 0) signals.push("zero_revenue");
  if (equity !== null && equity < 0) signals.push("capital_impairment");
  return signals;
}
function uniqueInvestorNames(investors) {
  const seen = /* @__PURE__ */ new Set();
  const names = [];
  for (const entry of investors ?? []) {
    const raw = typeof entry === "string" ? entry : entry?.name;
    const name = typeof raw === "string" ? raw.trim() : "";
    if (!name) continue;
    const key = name.replace(/\s+/g, "");
    if (seen.has(key)) continue;
    seen.add(key);
    names.push(name);
  }
  return names;
}

// dart/lib/disclosure-domain/src/dilution.ts
var DEFAULT_DILUTION_THRESHOLDS = { caution: 15, urgent: 40 };
function dilutionTone(value, thresholds = DEFAULT_DILUTION_THRESHOLDS) {
  if (value === null || value === void 0 || !Number.isFinite(value)) return null;
  if (value >= thresholds.urgent) return "danger";
  if (value >= thresholds.caution) return "warn";
  return "normal";
}

// dart/lib/disclosure-domain/src/bonds.ts
function toNumber(value) {
  if (typeof value === "number") return Number.isFinite(value) ? value : null;
  if (typeof value !== "string" || !value.trim()) return null;
  const parsed = Number(value.replace(/,/g, "").trim());
  return Number.isFinite(parsed) ? parsed : null;
}
function normalizeLowestAdjustmentPrice(lowestAdjustmentPrice, conversionPrice) {
  const lowest = toNumber(lowestAdjustmentPrice);
  const conversion = toNumber(conversionPrice);
  if (lowest === null || lowest <= 0) return null;
  if (conversion !== null && conversion > 0 && lowest > conversion) return null;
  return lowest;
}

// dart/artifacts/dart-admin/src/lib/inspector-model.ts
function dict(value) {
  return value && typeof value === "object" && !Array.isArray(value) ? value : {};
}
function textOf(value) {
  if (typeof value === "string") {
    const trimmed = value.trim();
    return trimmed && trimmed !== "-" ? trimmed : null;
  }
  if (typeof value === "number" && Number.isFinite(value)) return String(value);
  return null;
}
function numOf(value) {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value !== "string") return null;
  const parsed = Number(value.replace(/[,\s%원주]/g, ""));
  return Number.isFinite(parsed) ? parsed : null;
}
function priceAdjustmentListOf(extracted) {
  const list = Array.isArray(extracted.priceAdjustments) ? extracted.priceAdjustments : [];
  if (list.length > 0) return list;
  const legacy = dict(extracted.priceAdjustment);
  return Object.keys(legacy).length > 0 ? [legacy] : [];
}
function pickNumber(source, keys) {
  for (const key of keys) {
    const value = numOf(source[key]);
    if (value !== null && value !== 0) return value;
  }
  return null;
}
function isoDate(value) {
  if (typeof value !== "string") return null;
  const text = value.trim();
  if (!text) return null;
  const iso = text.match(/(\d{4})[-./](\d{1,2})[-./](\d{1,2})/);
  if (iso) return `${iso[1]}-${iso[2].padStart(2, "0")}-${iso[3].padStart(2, "0")}`;
  const korean = text.match(/(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일?/);
  if (korean) return `${korean[1]}-${korean[2].padStart(2, "0")}-${korean[3].padStart(2, "0")}`;
  return null;
}
function isoRange(value) {
  if (typeof value !== "string") return null;
  const parts = value.split(/\s*(?:~|∼|～|부터|까지|-{1,2}\s*)\s*/).filter(Boolean);
  const start = isoDate(parts[0] ?? "");
  if (!start) return null;
  const end = parts.length > 1 ? isoDate(parts.slice(1).join(" ")) : null;
  return { start, end };
}
var MAX_CLAIM_PERIOD_YEARS = 30;
function claimPeriodOf(extracted) {
  const range = isoRange(extracted.conversionPeriod);
  if (!range) return null;
  if (!range.end) return { start: range.start, end: null, years: null, abnormal: false };
  const years = (Date.parse(`${range.end}T00:00:00Z`) - Date.parse(`${range.start}T00:00:00Z`)) / (365.25 * 864e5);
  const abnormal = !Number.isFinite(years) || years < 0 || years > MAX_CLAIM_PERIOD_YEARS;
  return { start: range.start, end: range.end, years: Number.isFinite(years) ? years : null, abnormal };
}
function todayIso() {
  const now = new Date(Date.now() + 9 * 60 * 60 * 1e3);
  return now.toISOString().slice(0, 10);
}
function amountText(value) {
  if (value === null || value === void 0 || !Number.isFinite(value) || value <= 0) return "\u2014";
  return formatAmountValue(value).display.replace(/\s+원$/, "");
}
function amountWonText(value) {
  if (value === null || value === void 0 || !Number.isFinite(value) || value <= 0) return "\u2014";
  return formatAmountValue(value).display;
}
function percentText(value, digits = 1) {
  if (value === null || value === void 0 || !Number.isFinite(value)) return "\u2014";
  const rounded = Math.abs(value) >= 100 ? Math.round(value) : Number(value.toFixed(digits));
  return `${rounded.toLocaleString("ko-KR")}%`;
}
function expectedReturnOf(currentPrice, price) {
  if (currentPrice === null || currentPrice <= 0 || price === null || price <= 0) return null;
  const change = (currentPrice - price) / price * 100;
  const text = Math.abs(change) >= 100 ? `${Math.round(change)}` : change.toFixed(1);
  return `\uD604\uC7AC\uAC00 ${currentPrice.toLocaleString("ko-KR")}\uC6D0, \uC608\uC0C1 \uC190\uC775 ${change > 0 ? "+" : ""}${text}%`;
}
function dilutionTone2(value) {
  return dilutionTone(value);
}
var FUNDING_KIND_TO_INSPECTOR = {
  issuance: "issuance",
  withdrawal: "withdrawal",
  acquisition: "acquisition",
  sale: "resale",
  adjustment: "adjustment",
  conversion_exercise: "conversion_exercise",
  issuance_result: "issuance_result",
  borrowing: "borrowing",
  // 행사자 지정은 발행이 아니라 양도·지정 문서다(2026-12-01 지엔코). 가액조정처럼 조달 금액이 아니다.
  designation: "adjustment",
  // 2026-12-08: 증권신고서(발행 예고)와 미분류 제목은 조달 사건이 아니다 — 인스펙터 4칸을 그리지 않는다.
  prospectus: "other",
  unclassified: "other"
};
var NON_FUNDING_TITLE = /소송|가처분|가압류|사업보고서|분기보고서|반기보고서|임원|주주총회|최대주주|지분\s*변동|소유상황|거래계획/;
function inspectorKindOf(title, category, extracted) {
  if (isCapitalEventForm(classifyReportForm(title)) || isNonFundingProspectus(title)) return "other";
  const based = FUNDING_KIND_TO_INSPECTOR[classifyFundingAmountKind(title)];
  if (based !== "issuance") return based;
  const result = dict(extracted.issuanceResult);
  if (pickNumber(result, ["issuedAmount", "paidAmount", "plannedAmount", "issuedShares", "plannedShares"])) {
    return "issuance_result";
  }
  if (/증권\s*발행\s*결과/.test(title)) return "issuance_result";
  if (extracted.isWithdrawal === true) return "withdrawal";
  const acquisition = dict(extracted.treasuryBondAcquisition);
  if (pickNumber(acquisition, ["acquisitionAmount"])) return "acquisition";
  const sale = dict(extracted.treasuryBondSale);
  if (pickNumber(sale, ["saleAmount"])) return "resale";
  if (Array.isArray(extracted.priceAdjustments) && extracted.priceAdjustments.length > 0) return "adjustment";
  if (pickNumber(extracted, ["conversionExercise.amount"])) return "conversion_exercise";
  if (Object.keys(dict(extracted.borrowingTerms)).length > 0 && /차입/.test(category)) return "borrowing";
  const hasMoney = pickNumber(extracted, ["fundingAmount"]) !== null || Array.isArray(extracted.useOfFundsItems) && extracted.useOfFundsItems.length > 0;
  if (!hasMoney && NON_FUNDING_TITLE.test(title)) return "other";
  const hasStructured = hasMoney || pickNumber(extracted, ["dilutionRate", "issuePrice", "conversionPrice", "newShares"]) !== null || Object.keys(dict(extracted.issuanceResult)).length > 0 || Object.keys(dict(extracted.treasuryBondAcquisition)).length > 0 || Array.isArray(extracted.recipientDetails) && extracted.recipientDetails.length > 0 || pickNumber(extracted, ["marketCapRatio"]) !== null;
  if (!hasStructured) return "other";
  return "issuance";
}
function isFollowUpKind(kind) {
  return kind === "acquisition" || kind === "resale" || kind === "conversion_exercise" || kind === "adjustment";
}
function holdsOf(extracted) {
  const raw = Array.isArray(extracted.gateIssues) ? extracted.gateIssues : [];
  const reasonsByField = /* @__PURE__ */ new Map();
  for (const entry of raw) {
    const record = dict(entry);
    if (record.severity !== "hold") continue;
    const field = textOf(record.field);
    if (!field) continue;
    const reason = textOf(record.reason) ?? textOf(record.code) ?? "\uC6D0\uBB38 \uD655\uC778 \uD544\uC694";
    const list = reasonsByField.get(field) ?? [];
    if (!list.includes(reason)) list.push(reason);
    reasonsByField.set(field, list);
  }
  return [...reasonsByField.entries()].map(([field, reasons]) => {
    const [baseKey, ...tailParts] = field.split(":");
    const tail = tailParts.join(":").trim();
    const label = disclosureFieldLabel(baseKey.trim()) + (tail ? ` (${tail})` : "");
    return { field, label, reason: reasons.join(" \xB7 ") };
  });
}
function isDiffLabelOnly(value) {
  const stripped = value.replace(/[\s주0-9().．:·-]/g, "");
  return stripped === "\uC815\uC815\uC804" || stripped === "\uC815\uC815\uD6C4" || stripped === "\uBCC0\uACBD\uC804" || stripped === "\uBCC0\uACBD\uD6C4";
}
function hasDiffContent(value) {
  return value.length > 0 && !isDiffLabelOnly(value);
}
function correctionRows(value) {
  const rows = Array.isArray(value) ? value : [];
  return rows.map((item) => {
    if (typeof item === "string") {
      return { field: item, before: "", after: "", reason: null };
    }
    const entry = dict(item);
    const before = textOf(entry.before) ?? "";
    const after = textOf(entry.after) ?? "";
    return {
      field: textOf(entry.field) ?? "\uBCC0\uACBD \uD56D\uBAA9",
      before,
      after,
      reason: textOf(entry.reason)
    };
  }).filter((row) => row.field && (hasDiffContent(row.before) || hasDiffContent(row.after)));
}
var DIFF_CONTEXT = 12;
var DIFF_CORE_LIMIT = 90;
var DIFF_TOKEN = /[0-9][0-9,]*(?:\.[0-9]+)?(?:\s*(?:%|원|주|년|월|일|개월|억원|만원))?|[A-Za-z]+|[가-힣]+|\s+|[\s\S]/gu;
function diffTokenBoundaries(text) {
  const bounds = [0];
  for (const match of text.matchAll(DIFF_TOKEN)) {
    bounds.push((match.index ?? 0) + match[0].length);
  }
  return bounds;
}
function snapToToken(bounds, index, side) {
  if (side === "left") {
    for (let i = bounds.length - 1; i >= 0; i -= 1) {
      if (bounds[i] <= index) return bounds[i];
    }
    return 0;
  }
  for (const bound of bounds) {
    if (bound >= index) return bound;
  }
  return bounds[bounds.length - 1] ?? index;
}
function segmentsOf(head, core, tail) {
  const parts = [];
  if (head) parts.push({ text: head, changed: false });
  if (core) parts.push({ text: core, changed: true });
  if (tail) parts.push({ text: tail, changed: false });
  return parts;
}
function splitGluedTableCells(raw) {
  return raw.replace(/\r\n?/g, "\n").replace(/[ \t]+/g, " ").replace(/[ \t]*\n[ \t]*/g, "\n").replace(/\n{2,}/g, "\n").replace(/(?<=[0-9)])(?=[가-힣]{2,}(?:\s[가-힣]{1,})?\s*\(원\)\s*:)/g, "\n").trim();
}
function lineLabelOf(line) {
  const match = line.match(/^(.{1,40}?)\s*:\s*/);
  return match ? match[1].trim() : "";
}
function lineSegments(line, other) {
  if (other === null) return [{ text: line, changed: true }];
  if (other === line) return [{ text: line, changed: false }];
  const both = Math.min(line.length, other.length);
  let prefix = 0;
  while (prefix < both && line[prefix] === other[prefix]) prefix += 1;
  let suffix = 0;
  const limit = both - prefix;
  while (suffix < limit && line[line.length - 1 - suffix] === other[other.length - 1 - suffix]) suffix += 1;
  const bounds = diffTokenBoundaries(line);
  const otherBounds = diffTokenBoundaries(other);
  const start = Math.min(snapToToken(bounds, prefix, "left"), snapToToken(otherBounds, prefix, "left"));
  const end = snapToToken(bounds, line.length - suffix, "right");
  const core = line.slice(start, end);
  if (!core) return [{ text: line, changed: false }];
  return segmentsOf(
    start > 0 ? line.slice(0, start) : null,
    core,
    end < line.length ? line.slice(end) : null
  );
}
function multilineDiff(before, after) {
  const beforeLines = before.split("\n");
  const afterLines = after.split("\n");
  const pair = (lines, others) => {
    const byLabel = /* @__PURE__ */ new Map();
    for (const line of others) {
      const label = lineLabelOf(line);
      if (label && !byLabel.has(label)) byLabel.set(label, line);
    }
    const segments = [];
    lines.forEach((line, index) => {
      if (index > 0) segments.push({ text: "\n", changed: false });
      const label = lineLabelOf(line);
      const match = label ? byLabel.get(label) ?? null : others[index] ?? null;
      segments.push(...lineSegments(line, match));
    });
    return segments;
  };
  const clipped = before.length + after.length > 320 || before.split("\n").some((line) => line.length > DIFF_CORE_LIMIT) || after.split("\n").some((line) => line.length > DIFF_CORE_LIMIT);
  return { before: pair(beforeLines, afterLines), after: pair(afterLines, beforeLines), clipped, same: false };
}
function diffView(beforeRaw, afterRaw) {
  const before = splitGluedTableCells(beforeRaw);
  const after = splitGluedTableCells(afterRaw);
  if (before === after) return { before: [], after: [], clipped: false, same: true };
  if (before.includes("\n") || after.includes("\n")) return multilineDiff(before, after);
  const both = Math.min(before.length, after.length);
  let prefix = 0;
  while (prefix < both && before[prefix] === after[prefix]) prefix += 1;
  let suffix = 0;
  const suffixLimit = both - prefix;
  while (suffix < suffixLimit && before[before.length - 1 - suffix] === after[after.length - 1 - suffix]) suffix += 1;
  const beforeBounds = diffTokenBoundaries(before);
  const afterBounds = diffTokenBoundaries(after);
  const prefixSnapped = Math.min(
    snapToToken(beforeBounds, prefix, "left"),
    snapToToken(afterBounds, prefix, "left")
  );
  const beforeCoreEnd = snapToToken(beforeBounds, before.length - suffix, "right");
  const afterCoreEnd = snapToToken(afterBounds, after.length - suffix, "right");
  const snappedOk = prefixSnapped <= prefix && beforeCoreEnd >= prefixSnapped + 1 && afterCoreEnd >= prefixSnapped + 1 && before.slice(prefixSnapped, beforeCoreEnd) !== after.slice(prefixSnapped, afterCoreEnd);
  const coreStart = snappedOk ? prefixSnapped : prefix;
  const beforeEnd = snappedOk ? beforeCoreEnd : before.length - suffix;
  const afterEnd = snappedOk ? afterCoreEnd : after.length - suffix;
  const beforeCore = before.slice(coreStart, beforeEnd);
  const afterCore = after.slice(coreStart, afterEnd);
  const beforeSuffix = before.length - beforeEnd;
  const afterSuffix = after.length - afterEnd;
  const clipped = coreStart > DIFF_CONTEXT || beforeSuffix > DIFF_CONTEXT || afterSuffix > DIFF_CONTEXT || beforeCore.length > DIFF_CORE_LIMIT || afterCore.length > DIFF_CORE_LIMIT;
  const context = (text, isHead) => {
    if (isHead) {
      const start = Math.max(0, coreStart - DIFF_CONTEXT);
      const head = text.slice(start, coreStart);
      return head ? start > 0 ? `\u2026${head}` : head : null;
    }
    const end = text.length - (text === before ? beforeSuffix : afterSuffix);
    const tail = text.slice(end, Math.min(text.length, end + DIFF_CONTEXT));
    return tail ? end + DIFF_CONTEXT < text.length ? `${tail}\u2026` : tail : null;
  };
  const clipCore = (core) => core.length > DIFF_CORE_LIMIT ? `${core.slice(0, DIFF_CORE_LIMIT)}\u2026` : core;
  return {
    before: segmentsOf(context(before, true), clipCore(beforeCore), context(before, false)),
    after: segmentsOf(context(after, true), clipCore(afterCore), context(after, false)),
    clipped,
    same: false
  };
}
function fundTrancheLabel(round, label, index) {
  if (round) return /회\s*차/.test(round) ? round : `\uC81C${round}\uD68C`;
  if (label) return label;
  return `\uC81C${index + 1}\uD68C`;
}
function fundTranchesOf(extracted) {
  const raw = Array.isArray(extracted.useOfFundsTranches) ? extracted.useOfFundsTranches : [];
  return raw.map((item, index) => {
    const entry = dict(item);
    const rows = (Array.isArray(entry.items) ? entry.items : []).map((row) => {
      const rowEntry = dict(row);
      const purpose = textOf(rowEntry.purpose) ?? "";
      const amount = pickNumber(rowEntry, ["amount"]);
      return purpose && amount !== null && amount > 0 ? { purpose, amount } : null;
    }).filter((row) => row !== null);
    if (rows.length === 0) return null;
    return {
      label: fundTrancheLabel(textOf(entry.round), textOf(entry.label), index),
      total: pickNumber(entry, ["total", "issueAmount"]) ?? rows.reduce((sum, row) => sum + row.amount, 0),
      items: rows
    };
  }).filter((row) => row !== null);
}
function fundRows(extracted) {
  const raw = Array.isArray(extracted.useOfFundsItems) ? extracted.useOfFundsItems : [];
  const rows = raw.map((item) => {
    const entry = dict(item);
    return { purpose: textOf(entry.purpose) ?? "", amount: pickNumber(entry, ["amount"]) };
  }).filter((row) => row.purpose.length > 0 && (row.amount === null || row.amount > 0));
  const total = rows.reduce((sum, row) => sum + (row.amount ?? 0), 0);
  if (rows.length === 0) {
    const text = textOf(extracted.useOfFunds);
    if (text) return [{ purpose: text, amount: null, share: 1 }];
    return [];
  }
  return rows.map((row) => ({
    ...row,
    share: total > 0 && row.amount !== null ? Math.min(1, row.amount / total) : 0
  }));
}
function shortDateOf(iso, _referenceYear) {
  const [year, month, day] = iso.split("-");
  return `${year.slice(2)}.${month}.${day}`;
}
function buildTimeline(seeds, referenceYear) {
  const sorted = seeds.filter((seed) => Boolean(seed.iso)).sort((left, right) => left.iso.localeCompare(right.iso));
  const grouped = [];
  for (const seed of sorted) {
    const last = grouped[grouped.length - 1];
    if (last && last.iso === seed.iso && (last.endIso ?? null) === (seed.endIso ?? null)) {
      if (!last.label.split("\xB7").includes(seed.label)) last.label = `${last.label}\xB7${seed.label}`;
      last.marker = last.marker ?? seed.marker;
      continue;
    }
    grouped.push({ ...seed });
  }
  return grouped.map((seed) => ({
    label: seed.label,
    display: seed.endIso ? `${shortDateOf(seed.iso, referenceYear)}~${shortDateOf(seed.endIso, referenceYear)}` : shortDateOf(seed.iso, referenceYear),
    iso: seed.iso,
    endIso: seed.endIso ?? null,
    marker: seed.marker
  }));
}
function addPoint(seeds, label, raw, marker) {
  if (typeof raw === "string") {
    const text = raw.trim();
    if (!text || text.length > 40) return;
    const dates = text.match(/\d{1,4}\s*[-.년\/]\s*\d{1,2}\s*[-.월\/]\s*\d{1,2}/g);
    if ((dates?.length ?? 0) > 1) return;
  }
  const iso = isoDate(raw);
  if (iso) seeds.push({ label, iso, marker });
}
function addRange(seeds, label, raw) {
  const range = isoRange(raw);
  if (range) seeds.push({ label, iso: range.start, endIso: range.end });
}
function buildTimelineOf(extracted, input) {
  const seeds = [];
  const correction = /정정|첨부추가/.test(input.title);
  const original = isoDate(input.originalDisclosureDate ?? extracted.originalDisclosureDate);
  if (correction && original) seeds.push({ label: "\uC6D0\uACF5\uC2DC", iso: original, marker: "original" });
  const report = isoDate(input.reportDate);
  if (report) seeds.push({ label: correction ? "\uC815\uC815" : "\uACF5\uC2DC", iso: report, marker: correction ? "correction" : void 0 });
  const delayOriginal = isoDate(dict(extracted.delayHistory).originalDate);
  if (delayOriginal) seeds.push({ label: "\uB2F9\uCD08 \uB0A9\uC785", iso: delayOriginal });
  addPoint(seeds, "\uC2E0\uC8FC\uBC30\uC815\uAE30\uC900\uC77C", extracted.newShareAllotmentDate);
  addRange(seeds, "\uAD6C\uC8FC\uC8FC \uCCAD\uC57D", extracted.shareholderSubscriptionPeriod);
  addRange(seeds, "\uC77C\uBC18\uACF5\uBAA8 \uCCAD\uC57D", extracted.publicSubscriptionPeriod);
  addPoint(seeds, "\uBC1C\uD589\uAC00 \uC0B0\uC815", extracted.pricingDate);
  addPoint(seeds, "\uB0A9\uC785", extracted.paymentDate);
  const disposal = disposalPeriodDisplay({
    disposalDate: textOf(extracted.disposalDate),
    disposalEndDate: textOf(extracted.disposalEndDate),
    disposalPeriodText: typeof extracted.disposalPeriodText === "string" ? extracted.disposalPeriodText : null
  });
  if (disposal && !disposal.needsCheck && disposal.value !== "\uBBF8\uAE30\uC7AC") {
    const disposalStart = isoDate(extracted.disposalDate);
    const disposalEnd = isoDate(extracted.disposalEndDate);
    if (disposalStart && disposalEnd && disposalEnd !== disposalStart) {
      seeds.push({ label: "\uCC98\uBD84\uC2DC\uC791", iso: disposalStart });
      seeds.push({ label: "\uCC98\uBD84\uC885\uB8CC", iso: disposalEnd });
    } else if (disposalStart) {
      seeds.push({ label: "\uCC98\uBD84\uC608\uC815", iso: disposalStart });
    }
  }
  addPoint(seeds, "\uC0C1\uC7A5\uC608\uC815", extracted.newShareListingDate ?? extracted.listingDate);
  const conversion = claimPeriodOf(extracted);
  if (conversion) {
    seeds.push({ label: "\uCCAD\uAD6C\uC2DC\uC791", iso: conversion.start });
    if (conversion.end && !conversion.abnormal && conversion.end !== conversion.start) {
      seeds.push({ label: "\uCCAD\uAD6C\uC885\uB8CC", iso: conversion.end });
    }
  }
  const acquisition = dict(extracted.treasuryBondAcquisition);
  if (inspectorKindOf(input.title, input.category ?? "", extracted) === "acquisition") {
    addPoint(seeds, "\uBC1C\uD589\uC77C", acquisition.issueDate);
    addPoint(seeds, "\uCDE8\uB4DD", acquisition.acquisitionDate);
    addPoint(seeds, "\uB300\uAE08\uB0A9\uC785", acquisition.paymentDate ?? acquisition.acquisitionDate);
  }
  const sale = dict(extracted.treasuryBondSale);
  addPoint(seeds, "\uB9E4\uB3C4", sale.receiptDate);
  addPoint(seeds, "\uBC1C\uD589\uC77C", sale.issueDate);
  const result = dict(extracted.issuanceResult);
  addPoint(seeds, "\uBC1C\uD589\uACB0\uACFC", result.resultDate);
  const exercise = dict(extracted.conversionExercise);
  addPoint(seeds, "\uD589\uC0AC", exercise.exerciseDate);
  const exerciseListing = isoDate(exercise.listingDate);
  addPoint(seeds, "\uC0C1\uC7A5\uC608\uC815", exercise.listingDate);
  if (Array.isArray(exercise.rounds)) {
    for (const round of exercise.rounds) {
      const entry = dict(round);
      if (exerciseListing && isoDate(entry.listingDate) === exerciseListing) continue;
      addPoint(seeds, `${textOf(entry.round) ? `\uC81C${textOf(entry.round)}\uD68C ` : ""}\uC0C1\uC7A5\uC608\uC815`, entry.listingDate);
    }
  }
  addPoint(seeds, "\uB9CC\uAE30", extracted.maturityDate);
  addPoint(seeds, "\uB9CC\uAE30", acquisition.maturityDate);
  addPoint(seeds, "\uB9CC\uAE30", sale.maturityDate);
  const put = dict(extracted.putOption);
  addPoint(seeds, "PUT \uD589\uC0AC", put.date);
  return buildTimeline(seeds, isoDate(input.reportDate)?.slice(0, 4) ?? String((/* @__PURE__ */ new Date()).getFullYear()));
}
function todayProgress(points, today = todayIso()) {
  if (points.length < 2) return null;
  const first = points[0].iso;
  const last = points[points.length - 1].iso;
  if (today < first || today >= last) return null;
  let passed = -1;
  for (let index = 0; index < points.length; index += 1) {
    if (points[index].iso > today) break;
    passed = index;
  }
  if (passed < 0 || passed >= points.length - 1) return null;
  return { index: passed, fraction: 0.5 };
}
var GARBAGE_NAME = /^[^0-9A-Za-z가-힣]+$/;
function normalizeName(value) {
  return value.replace(/\s+/g, "").toLowerCase();
}
function riskSignalsOf(name, financials) {
  return financialRiskSignals(name, financials).map((signal) => signal === "zero_revenue" ? "\uB9E4\uCD9C 0" : "\uC790\uBCF8\uC7A0\uC2DD");
}
function groupRecipients(rows) {
  const map = /* @__PURE__ */ new Map();
  const firstRowOf = /* @__PURE__ */ new Map();
  const operatorOf = /* @__PURE__ */ new Map();
  for (const row of rows) {
    const key = normalizeName(row.name);
    if (row.operator) operatorOf.set(key, row.operator);
    const existing = map.get(key);
    if (!existing) {
      map.set(key, {
        name: row.name,
        meta: row.meta,
        amount: row.amount,
        ratio: row.ratio,
        rows: 1,
        financials: row.financials,
        riskSignals: riskSignalsOf(row.name, row.financials)
      });
      firstRowOf.set(key, { name: row.fundLabel ?? row.name, amount: row.amount });
      continue;
    }
    existing.rows += 1;
    if (!existing.children) {
      const first = firstRowOf.get(key);
      existing.children = first ? [first] : [];
    }
    existing.children.push({ name: row.fundLabel ?? row.name, amount: row.amount });
    if (row.amount !== null) existing.amount = (existing.amount ?? 0) + row.amount;
    if (existing.meta === null && row.meta) existing.meta = row.meta;
    if (!existing.financials && row.financials) {
      existing.financials = row.financials;
      existing.riskSignals = riskSignalsOf(existing.name, row.financials);
    }
  }
  const byOperator = /* @__PURE__ */ new Map();
  const standalone = [];
  for (const [key, group] of map) {
    const operator = operatorOf.get(key);
    if (!operator) {
      standalone.push(group);
      continue;
    }
    const bucket = byOperator.get(operator) ?? [];
    bucket.push(group);
    byOperator.set(operator, bucket);
  }
  for (const [operator, bucket] of byOperator) {
    if (bucket.length < 2) {
      standalone.push(...bucket);
      continue;
    }
    const amount = bucket.every((group) => group.amount === null) ? null : bucket.reduce((sum, group) => sum + (group.amount ?? 0), 0);
    standalone.push({
      name: operator,
      meta: `\uB3D9\uC77C \uC6B4\uC6A9 \uC870\uD569 ${bucket.length}\uACF3`,
      amount,
      ratio: null,
      rows: bucket.reduce((sum, group) => sum + group.rows, 0),
      financials: bucket.find((group) => group.financials)?.financials ?? null,
      riskSignals: [...new Set(bucket.flatMap((group) => group.riskSignals))],
      children: bucket.flatMap((group) => group.children && group.children.length > 1 ? group.children.map((child) => ({ name: `${group.name} ${child.name}`, amount: child.amount })) : [{ name: group.name, amount: group.amount }])
    });
  }
  return standalone.sort((left, right) => (right.amount ?? -1) - (left.amount ?? -1));
}
function splitShareholder(value) {
  if (!value) return null;
  const parts = value.match(/^(.*?)\s*(?:·|\(|（)\s*지분율\s*([\d.]+)\s*%\s*\)?\s*$/u);
  if (parts && parts[1].trim()) return { name: parts[1].trim(), ratio: parts[2] };
  return { name: value.trim(), ratio: null };
}
function recipientMetaOf(input) {
  const representative = splitShareholder(input.representative);
  const largest = splitShareholder(input.largestShareholder);
  const parts = [];
  if (input.relationship) parts.push(`\uAD00\uACC4: ${input.relationship}`);
  const withRatio = (person) => person.ratio ? `${person.name} (\uC9C0\uBD84\uC728 ${person.ratio}%)` : person.name;
  if (representative && largest && normalizeName(representative.name) === normalizeName(largest.name)) {
    parts.push(`\uB300\uD45C/\uCD5C\uB2E4\uCD9C\uC790\uC790: ${withRatio(largest)}`);
  } else {
    if (representative) parts.push(`\uB300\uD45C: ${withRatio(representative)}`);
    if (largest) parts.push(`\uCD5C\uB2E4\uCD9C\uC790\uC790: ${withRatio(largest)}`);
  }
  return parts.length > 0 ? parts.join(", ") : null;
}
function operatorNameOf(largestShareholder) {
  const raw = (largestShareholder ?? "").trim();
  if (!raw) return null;
  const afterGp = raw.match(/업무집행자\s*:\s*([^·]+)$/)?.[1] ?? raw;
  const parsed = splitShareholder(afterGp);
  const name = (parsed?.name ?? "").replace(/\s*\([^)]*%?\)\s*$/u, "").replace(/\s+/g, " ").trim();
  if (!name) return null;
  if (!/주식회사|㈜|\(주\)|유한회사|자산운용|투자|캐피탈|파트너스|인베스트|증권/.test(name)) return null;
  if (/신기술|조합|펀드|비밀유지|기재생략/.test(name) && !/운용|투자|캐피탈|파트너스/.test(name)) return null;
  return name;
}
function recipientGroupsOf(extracted) {
  const details = Array.isArray(extracted.recipientDetails) ? extracted.recipientDetails : [];
  const issuePrice = pickNumber(extracted, ["issuePrice"]);
  const rows = details.map((item) => {
    const entry = dict(item);
    const name = textOf(entry.name) ?? "";
    const relationship = textOf(entry.relationship);
    const representative = textOf(entry.representative);
    const largest = textOf(entry.largestShareholder);
    const shares = numOf(entry.shares ?? entry.allocationShares ?? entry.allocatedShares);
    const hasAmountKey = Object.prototype.hasOwnProperty.call(entry, "investmentAmount");
    const rawExplicit = hasAmountKey ? numOf(entry.investmentAmount) : null;
    const amountStatusValue = textOf(entry.amountStatus);
    const disputedStatus = amountStatusValue === "HELD" || amountStatusValue === "CONFLICT" || amountStatusValue === "GROUP_TOTAL" || amountStatusValue === "EVENT_TOTAL";
    const explicitNull = hasAmountKey && rawExplicit === null;
    const amountExplicitlyHeld = disputedStatus || explicitNull;
    const derivedAmount = !amountExplicitlyHeld && !hasAmountKey && shares !== null && issuePrice !== null && shares > 0 ? Math.round(shares * issuePrice) : null;
    return {
      name,
      amount: amountExplicitlyHeld ? null : hasAmountKey ? rawExplicit : derivedAmount,
      ratio: numOf(entry.investmentRatio),
      // 대표·최다출자자·관계를 라벨 없이 나열하면 발행회사의 최대주주로 오해된다 —
      // 각각 라벨을 붙인다. 기재생략 사유('규약상 비밀유지의무로 기재생략')도 그대로 표출한다.
      meta: recipientMetaOf({ relationship, representative, largestShareholder: largest }),
      // 운용사(최다출자자 법인)가 같은 조합끼리 묶는 기준 — 개인 최대주주로는 묶지 않는다.
      operator: operatorNameOf(largest),
      fundLabel: textOf(entry.fundLabel),
      financials: entry.financials ? {
        equity: numOf(dict(entry.financials).equity),
        debt: numOf(dict(entry.financials).debt),
        revenue: numOf(dict(entry.financials).revenue),
        netIncome: numOf(dict(entry.financials).netIncome)
      } : null
    };
  }).filter((row) => row.name.length > 0 && !GARBAGE_NAME.test(row.name) && !/["+\\]/.test(row.name));
  if (rows.length === 0) {
    const subscribers = Array.isArray(extracted.subscribers) ? extracted.subscribers : [];
    for (const value of subscribers) {
      const name = typeof value === "string" ? value.trim() : "";
      if (!name || GARBAGE_NAME.test(name) || /["+\\]/.test(name)) continue;
      rows.push({ name, amount: null, ratio: null, meta: null, financials: null, operator: null, fundLabel: null });
    }
  }
  const recipients = groupRecipients(rows);
  const total = recipients.some((row) => row.amount !== null) ? recipients.reduce((sum, row) => sum + (row.amount ?? 0), 0) : null;
  const missing = recipients.filter((row) => row.amount === null).length;
  return { recipients, total, missing };
}
function counterpartyGroups(extracted, kind) {
  const list = kind === "acquisition" ? Array.isArray(dict(extracted.treasuryBondAcquisition).sellers) ? dict(extracted.treasuryBondAcquisition).sellers : [] : kind === "resale" ? Array.isArray(dict(extracted.treasuryBondSale).buyers) ? dict(extracted.treasuryBondSale).buyers : [] : [];
  const rows = list.map((item) => {
    const entry = dict(item);
    const relationship = textOf(entry.relationship);
    return {
      name: textOf(entry.name) ?? "",
      amount: pickNumber(entry, ["saleAmount"]),
      ratio: null,
      meta: relationship ? `\uAD00\uACC4 ${relationship}` : null,
      financials: entry.financials ? {
        equity: numOf(dict(entry.financials).equity),
        debt: numOf(dict(entry.financials).debt),
        revenue: numOf(dict(entry.financials).revenue),
        netIncome: numOf(dict(entry.financials).netIncome)
      } : null
    };
  }).filter((row) => row.name.length > 0 && !GARBAGE_NAME.test(row.name));
  return groupRecipients(rows);
}
var METHOD_HINT = /사모|공모|제3자\s*배정|주주\s*배정|일반\s*공모|소액\s*공모|장외|국내|해외|직접\s*발행|증권사|기업어음|CP/;
function cleanMethod(value) {
  if (!value) return null;
  if (!METHOD_HINT.test(value)) return null;
  return value;
}
function isSameIssuance(method, name) {
  const strip = (value) => value.replace(/\s+/g, "").replace(/유상|무상/g, "").toLowerCase();
  const a = strip(method);
  const b = strip(name);
  return a.length > 0 && b.length > 0 && (a.includes(b) || b.includes(a));
}
function won(value) {
  return value === null ? null : `${Math.round(value).toLocaleString("ko-KR")}\uC6D0`;
}
function termRowsOf(extracted, kind) {
  const rows = [];
  const treasuryShare = dict(extracted.treasuryShare);
  if (Object.keys(treasuryShare).length > 0) {
    const action = textOf(treasuryShare.action) === "dispose" ? "\uCC98\uBD84" : "\uCDE8\uB4DD";
    const stageLabel = textOf(treasuryShare.stage) === "result" ? "\uACB0\uACFC" : "\uC608\uC815";
    const shares = numOf(treasuryShare.shares);
    const amount = numOf(treasuryShare.amount);
    const averagePrice = numOf(treasuryShare.averagePrice);
    const postShares = numOf(treasuryShare.postShares);
    const postRatio = numOf(treasuryShare.postRatio);
    if (shares !== null) rows.push({ label: `${action} \uC8FC\uC2DD\uC218`, value: `${Math.round(shares).toLocaleString("ko-KR")}\uC8FC (${stageLabel})` });
    if (amount !== null) rows.push({ label: `${action} \uAE08\uC561`, value: amountText(amount) });
    if (averagePrice !== null) rows.push({ label: "\uD3C9\uADE0 \uB2E8\uAC00", value: won(Math.round(averagePrice)) ?? "\u2014" });
    if (treasuryShare.trustContract === true) {
      const contract = numOf(treasuryShare.contractAmount);
      if (contract !== null) rows.push({ label: "\uC2E0\uD0C1 \uACC4\uC57D\uAE08\uC561", value: amountText(contract) });
      const trustee = textOf(treasuryShare.trustee);
      if (trustee) rows.push({ label: "\uACC4\uC57D \uAE30\uAD00", value: trustee });
    }
    const periodStart = textOf(treasuryShare.periodStart);
    const periodEnd = textOf(treasuryShare.periodEnd);
    const contractStart = textOf(treasuryShare.contractStart);
    const contractEnd = textOf(treasuryShare.contractEnd);
    const period = periodStart || periodEnd ? [periodStart, periodEnd].filter(Boolean).join(" ~ ") : [contractStart, contractEnd].filter(Boolean).join(" ~ ");
    if (period) rows.push({ label: `${action} \uAE30\uAC04`, value: period });
    const purpose = textOf(treasuryShare.purpose);
    if (purpose) rows.push({ label: `${action} \uBAA9\uC801`, value: purpose });
    const method2 = textOf(treasuryShare.method);
    if (method2) rows.push({ label: `${action} \uBC29\uBC95`, value: method2 });
    if (postShares !== null) {
      rows.push({
        label: `${action} \uD6C4 \uBCF4\uC720`,
        value: `${Math.round(postShares).toLocaleString("ko-KR")}\uC8FC${postRatio !== null ? ` (${postRatio}%)` : ""}`
      });
    }
  }
  const disposalDisplay = disposalPeriodDisplay({
    disposalDate: textOf(extracted.disposalDate),
    disposalEndDate: textOf(extracted.disposalEndDate),
    disposalPeriodText: typeof extracted.disposalPeriodText === "string" ? extracted.disposalPeriodText : null
  });
  if (disposalDisplay) {
    rows.push({ label: disposalDisplay.label, value: disposalDisplay.value });
  }
  const method = cleanMethod(textOf(extracted.issuanceMethod));
  const name = textOf(extracted.exactIssuanceName);
  if (method && name && isSameIssuance(method, name)) {
    rows.push({ label: "\uBC1C\uD589 \uBC29\uC2DD", value: name.length >= method.length ? name : method });
  } else {
    if (method) rows.push({ label: "\uBC1C\uD589 \uBC29\uC2DD", value: method });
    if (name) rows.push({ label: /전환사채|신주인수권부사채|교환사채|사채/.test(`${extracted.category ?? ""} ${name}`) ? "\uC0AC\uCC44 \uBA85\uCE6D" : "\uBC1C\uD589 \uBA85\uCE6D", value: name });
  }
  const newShares = pickNumber(extracted, ["newShares"]);
  const priceAdjustments = priceAdjustmentListOf(extracted);
  const categoryText = `${textOf(extracted.category) ?? ""} ${textOf(extracted.exactIssuanceName) ?? ""}`;
  const isWarrantBond = /신주인수권|BW/.test(categoryText);
  const isExchangeBond = /교환사채|EB/.test(categoryText);
  const isConvertiblePreferred = /전환우선주|RCPS|상환전환우선주/.test(categoryText);
  const sharesLabel = isWarrantBond ? "\uD589\uC0AC\uC8FC\uC2DD\uC218" : isExchangeBond ? "\uAD50\uD658\uC8FC\uC2DD\uC218" : "\uC2E0\uC8FC \uC218";
  const priceLabel = isWarrantBond ? "\uD589\uC0AC\uAC00\uC561" : isExchangeBond ? "\uAD50\uD658\uAC00\uC561" : "\uC804\uD658\uAC00\uC561";
  const multiRoundAdjustment = priceAdjustments.length > 1;
  const firstAdjustmentRound = priceAdjustments.length > 1 ? textOf(dict(priceAdjustments[0]).issueRound) : null;
  const roundSuffix = firstAdjustmentRound ? ` (${/회\s*차/.test(firstAdjustmentRound) ? firstAdjustmentRound : `\uC81C${firstAdjustmentRound}\uCC28`})` : "";
  if (newShares !== null) rows.push({ label: `${sharesLabel}${roundSuffix}`, value: `${Math.round(newShares).toLocaleString("ko-KR")}\uC8FC` });
  const issuePrice = pickNumber(extracted, ["issuePrice"]);
  if (issuePrice !== null) rows.push({ label: "\uBC1C\uD589\uAC00\uC561", value: `${issuePrice.toLocaleString("ko-KR")}\uC6D0` });
  const preferred = dict(extracted.preferredStockTerms);
  const conversionRatio = textOf(preferred.conversionRatio);
  if (isConvertiblePreferred && conversionRatio) {
    rows.push({ label: "\uC804\uD658\uBE44\uC728", value: conversionRatio });
  }
  const conversionPrice = pickNumber(extracted, ["conversionPrice"]);
  if (conversionPrice !== null && !(isConvertiblePreferred && conversionRatio)) rows.push({ label: `${priceLabel}${roundSuffix}`, value: `${conversionPrice.toLocaleString("ko-KR")}\uC6D0` });
  const coupon = textOf(extracted.couponRate);
  const maturity = textOf(extracted.maturityRate);
  if ((coupon || maturity) && !multiRoundAdjustment) {
    rows.push({ label: "\uC774\uC790\uC728", value: `\uD45C\uBA74 ${coupon ?? "\u2014"}, \uB9CC\uAE30 ${maturity ?? "\u2014"}` });
  }
  const refixing = dict(extracted.refixing);
  const floor = textOf(refixing.floorRate) ?? won(pickNumber(extracted, ["lowestAdjustmentPrice"]));
  if (floor && !multiRoundAdjustment) rows.push({ label: "\uB9AC\uD53D\uC2F1 \uD558\uD55C", value: floor });
  const call = dict(extracted.callOption);
  const callLimit = textOf(call.limitRate);
  const callAmount = pickNumber(call, ["maxAmount"]);
  if (multiRoundAdjustment) {
  } else if (callLimit || callAmount !== null) {
    rows.push({
      label: "\uCF5C\uC635\uC158",
      value: [callLimit ? `\uD55C\uB3C4 ${callLimit}` : null, callAmount !== null ? `\uCD5C\uB300 ${amountText(callAmount)}` : null].filter(Boolean).join(", ")
    });
  } else if (call.hasCallOption === true) {
    rows.push({ label: "\uCF5C\uC635\uC158", value: "\uC788\uC74C (\uC870\uAC74\uC740 \uC6D0\uBB38)" });
  }
  if (call.hasCallOption === false && !multiRoundAdjustment) rows.push({ label: "\uCF5C\uC635\uC158", value: "\uC5C6\uC74C" });
  const put = dict(extracted.putOption);
  if (put.hasPutOption === true && !multiRoundAdjustment) {
    rows.push({
      label: "\uD48B\uC635\uC158",
      value: [textOf(put.date), textOf(put.rate)].filter(Boolean).join(", ") || "\uC788\uC74C"
    });
  }
  const premium = numOf(extracted.premiumRate);
  if (premium !== null && premium !== 0) rows.push({ label: "\uD560\uC99D\uB960", value: `${premium}%` });
  const bondRestriction = textOf(extracted.bondRestriction);
  if (bondRestriction) rows.push({ label: "\uC0AC\uCC44 \uC81C\uD55C", value: bondRestriction });
  const lockup = textOf(extracted.lockupPeriod);
  if (lockup) rows.push({ label: "\uBCF4\uD638\uC608\uC218", value: lockup });
  const isEquityIssue = /유상증자|지분증권/.test(`${textOf(extracted.category) ?? ""} ${textOf(extracted.exactIssuanceName) ?? ""}`);
  const referencePrice = pickNumber(extracted, ["referencePrice"]);
  const disclosedDiscount = pickNumber(extracted, ["disclosedDiscountRate"]);
  const referenceDiscount = referencePrice !== null && referencePrice > 0 && issuePrice !== null ? (issuePrice - referencePrice) / referencePrice * 100 : null;
  const discount = disclosedDiscount ?? referenceDiscount;
  const closeDiscount = pickNumber(extracted, ["discountPremiumRate"]);
  if (isEquityIssue && referencePrice !== null) {
    rows.push({ label: "\uAE30\uC900\uC8FC\uAC00", value: `${referencePrice.toLocaleString("ko-KR")}\uC6D0` });
  } else if (isEquityIssue && discount !== null && issuePrice !== null && discount > -100) {
    const implied = Math.round(issuePrice / (1 + discount / 100));
    if (Number.isFinite(implied) && implied > 0) rows.push({ label: "\uAE30\uC900\uC8FC\uAC00", value: `${implied.toLocaleString("ko-KR")}\uC6D0 (\uBC1C\uD589\uAC00 \uC5ED\uC0B0)` });
  }
  const discountText = (rate) => rate < 0 ? `${Math.abs(rate).toFixed(1)}% \uD560\uC778` : `${rate.toFixed(1)}% \uD560\uC99D`;
  if (discount !== null && isEquityIssue) {
    rows.push({ label: "\uBC1C\uD589\uAC00 \uD560\uC778", value: discountText(discount) });
  }
  if (closeDiscount !== null && isEquityIssue) {
    rows.push({ label: "\uC885\uAC00 \uB300\uBE44", value: discountText(closeDiscount) });
  }
  if (kind === "resale") {
    const sale = dict(extracted.treasuryBondSale);
    const purpose = textOf(sale.salePurpose);
    if (purpose) rows.push({ label: "\uB9E4\uB3C4 \uBAA9\uC801", value: purpose });
    const buyers = Array.isArray(sale.buyers) ? sale.buyers : [];
    const buyerNames = buyers.map((buyer) => textOf(dict(buyer).name)).filter((name2) => Boolean(name2));
    if (buyerNames.length > 0) rows.push({ label: "\uB9E4\uC218\uC790", value: buyerNames.join(", ") });
  }
  if (kind === "borrowing") {
    const terms = dict(extracted.borrowingTerms);
    const type = textOf(terms.borrowingType);
    if (type) rows.push({ label: "\uCC28\uC785 \uD615\uD0DC", value: type });
    const lender = textOf(terms.lender);
    if (lender) rows.push({ label: "\uCC28\uC785\uCC98", value: lender });
    const purpose = textOf(terms.borrowingPurpose);
    if (purpose) rows.push({ label: "\uCC28\uC785 \uBAA9\uC801", value: purpose });
    rows.push({ label: "\uC5F0\uC7A5 \uC5EC\uBD80", value: terms.isExtension === true ? "\uC5F0\uC7A5" : "\uC2E0\uADDC" });
  }
  return dedupeTermRows(rows);
}
function isRedundantNote(value, note) {
  const a = value.replace(/\s+/g, "");
  const b = note.replace(/\s+/g, "");
  return a.length > 0 && b.length > 0 && (a.includes(b) || b.includes(a));
}
function dedupeTermRows(rows) {
  const sameValue = (left, right) => left.replace(/\s+/g, "") === right.replace(/\s+/g, "");
  const kept = [];
  for (const row of rows) {
    const twin = kept.find((prev) => sameValue(prev.value, row.value));
    if (!twin) {
      kept.push(row);
      continue;
    }
    if (twin.label.endsWith("\uBA85\uCE6D") && (row.label === "\uCC28\uC785 \uD615\uD0DC" || row.label === "\uBC1C\uD589 \uBC29\uC2DD")) {
      kept.splice(kept.indexOf(twin), 1);
      kept.push(row);
    }
  }
  return kept;
}
function overhangOf(extracted, issueAmount, reportDate) {
  const total = dict(extracted.totalOverhang);
  const amount = pickNumber(total, ["amount"]);
  const ratio = pickNumber(total, ["ratio"]);
  if (amount === null || ratio === null) return null;
  const storedIssue = pickNumber(total, ["issueAmount"]);
  const storedPrior = pickNumber(total, ["priorAmount"]);
  const issue = storedIssue !== null && storedIssue > 0 && storedIssue <= amount ? storedIssue : issueAmount !== null && issueAmount > 0 && issueAmount < amount ? issueAmount : null;
  const priorCandidate = storedIssue !== null && storedPrior !== null ? storedPrior : issue !== null ? amount - issue : 0;
  const prior = priorCandidate > 0 && priorCandidate < amount ? priorCandidate : null;
  const parts = [];
  if (issue !== null) parts.push(`\uC774\uBC88 \uBC1C\uD589 ${amountText(issue)}`);
  if (prior !== null) parts.push(`\uAE30\uBC1C\uD589 \uBBF8\uC0C1\uD658 ${amountText(prior)}`);
  parts.push(`\uCD1D ${amountText(amount)}`);
  const asOf = isoDate(extracted.outstandingBondsAsOf);
  const basis = asOf ?? (reportDate ? isoDate(reportDate) : null);
  return {
    total: amount,
    ratio,
    issue,
    prior,
    formula: `${parts.join(" + ").replace(` + \uCD1D ${amountText(amount)}`, ` = \uCD1D ${amountText(amount)}`)} (\uC2DC\uCD1D \uB300\uBE44 ${percentText(ratio)})`,
    basis: basis ?? "",
    basisNote: basis ? `${basis.replace(/-/g, ".")} ${asOf ? "\uC794\uC874 \uC0AC\uCC44 \uAE30\uC900" : "\uACF5\uC2DC \uAE30\uC900"}` : "\uACF5\uC2DC \uC6D0\uBB38 \uAE30\uC900"
  };
}
function overhangFromLedger(ledgerBonds, marketCap, options = {}) {
  const rows = (ledgerBonds ?? []).filter(
    (bond) => typeof bond.outstandingAmount === "number" && Number.isFinite(bond.outstandingAmount) && (bond.outstandingAmount ?? 0) > 0
  );
  if (rows.length === 0) return null;
  const cap = typeof marketCap === "number" && Number.isFinite(marketCap) && marketCap > 0 ? marketCap : null;
  if (cap === null) return null;
  const issueRound = options.issueRound ?? null;
  const selfFace = typeof options.selfFace === "number" && options.selfFace > 0 ? options.selfFace : null;
  const hasLedgerRound = issueRound !== null && rows.some((bond) => bond.roundNo === issueRound);
  let prior = 0;
  for (const bond of rows) {
    let amount = bond.outstandingAmount ?? 0;
    if (selfFace !== null && issueRound !== null && bond.roundNo === issueRound) amount = Math.max(0, amount - selfFace);
    prior += amount;
  }
  const plannedIssue = typeof options.issueAmount === "number" && options.issueAmount > 0 && !hasLedgerRound ? options.issueAmount : null;
  const total = prior + (plannedIssue ?? 0);
  if (total <= 0) return null;
  const asOf = rows.map((bond) => isoDate(bond.asOfDate)).filter((value) => Boolean(value)).sort().at(-1) ?? null;
  const parts = [];
  if (plannedIssue !== null) parts.push(`\uC774\uBC88 \uBC1C\uD589 ${amountText(plannedIssue)}`);
  if (prior > 0) parts.push(`\uC6D0\uC7A5 \uBBF8\uC0C1\uD658 ${amountText(prior)}`);
  const ratio = total / cap * 100;
  return {
    total,
    ratio,
    issue: plannedIssue,
    prior: prior > 0 ? prior : null,
    formula: `${parts.join(" + ")} = \uCD1D ${amountText(total)} (\uC2DC\uCD1D \uB300\uBE44 ${percentText(ratio)})`,
    basis: asOf ?? "",
    basisNote: asOf ? `${asOf.replace(/-/g, ".")} \uC790\uBCF8\uC6D0\uC7A5 \uAE30\uC900` : "\uC790\uBCF8\uC6D0\uC7A5 \uAE30\uC900"
  };
}
function outstandingRowsOf(extracted, title, ledgerBonds, selfFace) {
  const ledger = (ledgerBonds ?? []).filter(
    (bond) => (bond.status ?? "active") !== "matured" && (bond.status ?? "active") !== "redeemed" && (bond.status ?? "active") !== "withdrawn"
  );
  if (ledger.length > 0) {
    const round = issueRoundNumberOf(extracted);
    const face = typeof selfFace === "number" && selfFace > 0 ? selfFace : null;
    return ledger.map((bond) => {
      const rawBalance = bond.outstandingAmount;
      const balance = face !== null && round !== null && bond.roundNo === round && rawBalance !== null ? Math.max(0, rawBalance - face) : rawBalance;
      const investors = uniqueInvestorNames(bond.investors);
      return {
        name: ledgerBondName(bond),
        balance,
        conversionPrice: bond.currentConversionPrice ?? null,
        investor: investors.length > 0 ? investors.join(", ") : null,
        // P2(2026-12-04): `자본원장 검증 보류 — …단위 1배 vs 1000배` 같은 내부 진단 문장을
        // 공개 인스펙터에 그대로 내보내지 않는다(HLB제넥스·유니쌤·파인디앤씨·넥스트칩).
        // 보류 사유·접수번호·단위 배율은 관리자 원장 화면(/ledger)에서만 본다.
        note: null
      };
    });
  }
  const list = Array.isArray(extracted.outstandingBonds) ? extracted.outstandingBonds : [];
  const followUp = Boolean(title && /가액|전환청구|만기전취득|사채취득|매도|소각|발행결과/.test(title));
  const issuanceDecision = Boolean(title && /발행\s*결정/.test(title));
  const roundName = textOf(extracted.exactIssuanceName) ?? (textOf(extracted.issueRound) ? `\uC81C${textOf(extracted.issueRound)} \uC0AC\uCC44` : null);
  const roundNumber = roundName?.match(/제\s*(\d+)\s*회/)?.[1] ?? null;
  const roundAlreadyListed = roundNumber !== null && list.some((item) => {
    const existingName = textOf(dict(item).name) ?? "";
    return existingName !== "\uC2E0\uADDC \uBC1C\uD589 \uC0AC\uCC44\uAD8C" && existingName.match(/제\s*(\d+)\s*회/)?.[1] === roundNumber;
  });
  return list.map((item) => {
    const entry = dict(item);
    let name = textOf(entry.name) ?? "";
    if (followUp && name === "\uC2E0\uADDC \uBC1C\uD589 \uC0AC\uCC44\uAD8C") {
      if (roundAlreadyListed) return null;
      name = roundName ?? "\uAE30\uBC1C\uD589 \uC0AC\uCC44\uAD8C (\uD68C\uCC28 \uBBF8\uAE30\uC7AC)";
    } else if (issuanceDecision && name === "\uC2E0\uADDC \uBC1C\uD589 \uC0AC\uCC44\uAD8C" && roundName) {
      name = roundName;
    }
    return {
      name,
      balance: (() => {
        const raw = pickNumber(entry, ["balance"]);
        if (raw === null) return null;
        if (raw > 0 && raw < 1e6) {
          const shares = numOf(entry.convertibleShares);
          const price = numOf(entry.conversionPrice);
          const implied = shares !== null && price !== null ? shares * price : null;
          const inconsistent = shares === 0 || implied !== null && implied > 0 && raw < implied * 0.5;
          if (inconsistent) return null;
        }
        return raw;
      })(),
      conversionPrice: pickNumber(entry, ["conversionPrice"]),
      // 원장은 여러 인수인을 `, `로 이어 저장한다(텔레그램 표기). 공시 인스펙터에서는
      // 한글 문장 안의 목록이라 쉼표가 읽기 쉽다(2026-11-29 `·` 잔재 지적).
      investor: textOf(entry.investor)?.replace(/\s*·\s*/g, ", ") ?? null,
      note: (() => {
        const raw = pickNumber(entry, ["balance"]);
        if (raw === null || raw <= 0 || raw >= 1e6) return null;
        const shares = numOf(entry.convertibleShares);
        const price = numOf(entry.conversionPrice);
        const implied = shares !== null && price !== null ? shares * price : null;
        const inconsistent = shares === 0 || implied !== null && implied > 0 && raw < implied * 0.5;
        return inconsistent ? `\uC6D0\uBB38 \uC794\uC561 \uD45C\uAE30 ${raw.toLocaleString("ko-KR")}\uC6D0 \u2014 \uB2E8\uC704\xB7\uC790\uB9BF\uC218 \uD655\uC778 \uD544\uC694` : null;
      })()
    };
  }).filter((row) => row !== null && row.name.length > 0).filter((row, index, rows) => {
    const round = row.name.match(/제\s*(\d+)\s*회/)?.[1];
    if (!round) return true;
    const lastIndex = rows.map((r) => r.name.match(/제\s*(\d+)\s*회/)?.[1]).lastIndexOf(round);
    return index === lastIndex;
  });
}
function roundDetailsOf(extracted, kind) {
  if (kind === "adjustment") {
    const list = Array.isArray(extracted.priceAdjustments) ? extracted.priceAdjustments : [];
    const notice = Array.isArray(extracted.priceAdjustmentNotice) ? extracted.priceAdjustmentNotice : [];
    const rows = list.map((item) => {
      const entry = dict(item);
      const before = pickNumber(entry, ["before"]);
      const after = pickNumber(entry, ["after"]);
      if (before === null || after === null) return null;
      const round = textOf(entry.issueRound);
      const roundNo = Number(round?.match(/\d+/)?.[0] ?? Number.NaN);
      const noticeRow = Number.isFinite(roundNo) ? dict(notice.find((row) => numOf(dict(row).round) === roundNo)) : {};
      const sharesBefore = pickNumber(entry, ["convertibleSharesBefore"]) ?? pickNumber(noticeRow, ["sharesBefore"]);
      const sharesAfter = pickNumber(entry, ["convertibleShares"]) ?? pickNumber(noticeRow, ["sharesAfter"]);
      const faceAmount = pickNumber(entry, ["faceAmount"]) ?? pickNumber(noticeRow, ["unexercisedFaceAmount"]);
      const change = (after - before) / before * 100;
      const subParts = [];
      subParts.push(`${change >= 0 ? "+" : ""}${percentText(change)}`);
      if (sharesBefore !== null && sharesAfter !== null) {
        subParts.push(`\uC804\uD658\uC8FC\uC2DD\uC218 ${Math.round(sharesBefore).toLocaleString("ko-KR")} \u2192 ${Math.round(sharesAfter).toLocaleString("ko-KR")}\uC8FC`);
      }
      if (faceAmount !== null) subParts.push(`\uBBF8\uC804\uD658 \uC794\uC561 ${amountText(faceAmount)}`);
      return {
        label: round ? /회\s*차/.test(round) ? round : `\uC81C${round}\uCC28` : "\uD68C\uCC28 \uBBF8\uAE30\uC7AC",
        value: `${before.toLocaleString("ko-KR")} \u2192 ${after.toLocaleString("ko-KR")}\uC6D0`,
        sub: subParts.join(", ")
      };
    }).flatMap((row) => row ? [row] : []);
    return rows.length > 1 ? rows : [];
  }
  if (kind === "conversion_exercise") {
    const rounds = dict(extracted.conversionExercise).rounds;
    if (!Array.isArray(rounds) || rounds.length < 2) return [];
    return rounds.map((item) => {
      const entry = dict(item);
      const round = textOf(entry.round);
      const amount = pickNumber(entry, ["amount"]);
      const shares = pickNumber(entry, ["shares"]);
      const price = pickNumber(entry, ["price"]);
      const listing = isoDate(entry.listingDate);
      const subParts = [];
      if (price !== null) subParts.push(`\uC804\uD658\uAC00 ${price.toLocaleString("ko-KR")}\uC6D0`);
      if (listing) subParts.push(`\uC0C1\uC7A5 ${listing.slice(2).replace(/-/g, ".")}`);
      return {
        label: round ? `\uC81C${round}\uD68C\uCC28` : "\uD68C\uCC28 \uBBF8\uAE30\uC7AC",
        value: `${amountText(amount)}${shares !== null ? `, ${Math.round(shares).toLocaleString("ko-KR")}\uC8FC` : ""}`,
        sub: subParts.join(", ") || null
      };
    }).filter((row) => row.value.includes("\uC8FC") || row.value !== "\u2014");
  }
  return [];
}
function thirdPartyExchangeOf(extracted) {
  const target = textOf(extracted.exchangeTarget);
  if (!target || /자사|자기주식/.test(target)) return null;
  const count = target.match(/([\d,]+)\s*주/);
  const company = target.replace(/[\d,]+\s*주/g, "").replace(/주식회사|기명식|무기명식|보통주식|우선주/g, "").replace(/\s+/g, " ").trim();
  if (company) {
    return { label: "\uD76C\uC11D \uC5C6\uC74C", sub: `\uBCF4\uC720 ${company} \uC8FC\uC2DD${count ? ` ${count[1]}\uC8FC` : ""} \uAD50\uD658` };
  }
  return { label: "\uD76C\uC11D \uC5C6\uC74C", sub: count ? `\uBCF4\uC720 \uD0C0\uC0AC \uC8FC\uC2DD ${count[1]}\uC8FC \uAD50\uD658` : "\uBCF4\uC720 \uD0C0\uC0AC \uC8FC\uC2DD \uAD50\uD658" };
}
var SPECIAL_BASIS = /회생|감자|주식병합|주식분할|액면변경|공정절충/;
function basisNoticeOf(extracted, title, dilution) {
  const keyword = SPECIAL_BASIS.test(title) || SPECIAL_BASIS.test(textOf(extracted.correctionReason) ?? "");
  const absurd = dilution !== null && dilution >= 100;
  if (!keyword && !absurd) return null;
  const shares = pickNumber(extracted, ["existingShares"]);
  return {
    text: "\uD68C\uC0DD\xB7\uAC10\uC790 \uAE30\uC900 \uC801\uC6A9 (\uACF5\uC2DC \uC6D0\uBB38 \uAE30\uC874 \uC8FC\uC2DD\uC218 \uAE30\uC900)",
    shares: shares !== null && shares > 0 ? shares : null
  };
}
var PERPETUAL_PATTERN = /영구|반영구|무기한|신종자본|후순위채|perpetual/i;
var BOND_CATEGORIES = /* @__PURE__ */ new Set(["\uC804\uD658\uC0AC\uCC44", "\uC2E0\uC8FC\uC778\uC218\uAD8C\uBD80\uC0AC\uCC44", "\uAD50\uD658\uC0AC\uCC44"]);
var BOND_ISSUANCE_TITLE_PATTERN = /(전환사채|신주인수권부사채|교환사채)(권)?발행결정/;
function bondCautionsOf(extracted, title, category) {
  const cautions = [];
  const claim = claimPeriodOf(extracted);
  if (claim?.abnormal && claim.end) {
    cautions.push({
      key: "claim-period",
      label: "\uCCAD\uAD6C\uAE30\uAC04 \uD655\uC778 \uD544\uC694",
      text: `\uC6D0\uBB38 \uCCAD\uAD6C\uAE30\uAC04(${claim.start} ~ ${claim.end})\uC774 ${claim.years !== null ? `${Math.round(claim.years)}\uB144` : "\uC0C1\uC2DD\uC801\uC778 \uBC94\uC704"}\uC73C\uB85C \uBE44\uC815\uC0C1\uC774\uB77C \uC885\uB8CC\uC77C\uC744 \uC77C\uC815\uC5D0 \uB123\uC9C0 \uC54A\uC558\uC2B5\uB2C8\uB2E4. DART \uC6D0\uBB38\uC5D0\uC11C \uD655\uC778\uD574 \uC8FC\uC138\uC694.`
    });
  }
  const bondText = [
    title,
    category,
    textOf(extracted.exactIssuanceName),
    textOf(extracted.bondName),
    textOf(extracted.maturityRate),
    textOf(extracted.maturityDate),
    textOf(extracted.issueType)
  ].filter(Boolean).join(" ");
  if (PERPETUAL_PATTERN.test(bondText)) {
    const statedMaturity = textOf(extracted.maturityDate);
    cautions.push({
      key: "perpetual",
      label: "\uBC18\uC601\uAD6C\uCC44 \uC8FC\uC758",
      text: statedMaturity ? "\uC2E0\uC885\uC790\uBCF8\uC99D\uAD8C(\uC601\uAD6C\uCC44) \uC131\uACA9\uC758 \uC0AC\uCC44\uC785\uB2C8\uB2E4. \uD45C\uC2DC\uB41C \uB9CC\uAE30\uC77C\uC740 \uBC1C\uD589\uD68C\uC0AC\uAC00 \uC0C1\uD658\uD558\uC9C0 \uC54A\uC73C\uBA74 \uC5F0\uC7A5\uB418\uB294 \uC870\uAC74\uC778\uC9C0 DART \uC6D0\uBB38\uC5D0\uC11C \uD655\uC778\uD574\uC57C \uD569\uB2C8\uB2E4." : "\uC601\uAD6C\xB7\uC2E0\uC885\uC790\uBCF8\xB7\uBB34\uAE30\uD55C \uD45C\uAE30\uAC00 \uC788\uB294 \uC0AC\uCC44\uC785\uB2C8\uB2E4. \uB9CC\uAE30 \uC0C1\uD658\uC774 \uC815\uD574\uC838 \uC788\uC9C0 \uC54A\uC544 \uC804\uD658\xB7\uD76C\uC11D \uC704\uD5D8\uC774 \uC7A5\uAE30\uAC04 \uC774\uC5B4\uC9C8 \uC218 \uC788\uC2B5\uB2C8\uB2E4."
    });
  } else if ((BOND_CATEGORIES.has(typeof category === "string" ? category.trim() : "") || BOND_ISSUANCE_TITLE_PATTERN.test(title)) && !textOf(extracted.maturityDate) && !/유상증자|청약결과|전환청구|가액|발행결과|철회/.test(title)) {
    cautions.push({
      key: "maturity-missing",
      label: "\uB9CC\uAE30\uC77C \uBBF8\uAE30\uC7AC",
      text: "\uC0AC\uCC44 \uACF5\uC2DC\uC778\uB370 \uB9CC\uAE30\uC77C\uC774 \uC6D0\uBB38\uC5D0\uC11C \uD655\uC778\uB418\uC9C0 \uC54A\uC558\uC2B5\uB2C8\uB2E4. \uBC18\uC601\uAD6C\uCC44(\uC2E0\uC885\uC790\uBCF8\uAD8C \uB4F1)\uC778\uC9C0 DART \uC6D0\uBB38\uC5D0\uC11C \uD655\uC778\uD574 \uC8FC\uC138\uC694."
    });
  }
  return cautions;
}
var LEDGER_KIND_LABEL = {
  CB: "\uC804\uD658\uC0AC\uCC44",
  BW: "\uC2E0\uC8FC\uC778\uC218\uAD8C\uBD80\uC0AC\uCC44",
  EB: "\uAD50\uD658\uC0AC\uCC44",
  RCPS: "\uC0C1\uD658\uC804\uD658\uC6B0\uC120\uC8FC"
};
function ledgerBondName(bond) {
  return `\uC81C${bond.roundNo}\uD68C ${LEDGER_KIND_LABEL[bond.bondKind] ?? "\uC0AC\uCC44"}`;
}
function issueRoundNumberOf(extracted) {
  const round = numOf(textOf(extracted.issueRound)?.match(/\d+/)?.[0] ?? null);
  if (round !== null) return round;
  const fromName = textOf(extracted.exactIssuanceName)?.match(/제\s*(\d+)\s*회/)?.[1];
  return fromName ? Number(fromName) : null;
}
function relatedTopicMatches(currentTitle, category, relatedTitle) {
  const current = `${currentTitle} ${category}`;
  const related = relatedTitle.replace(/\s+/g, " ");
  const NOISE = /독립\s*이사|사외\s*이사|감사(?:인)?\s*선임|임원|주요\s*주주|소유\s*상황|대량\s*보유|의결권|주주\s*총회|배당|소송|자산\s*양도|채무\s*보증|기업\s*설명회|조회\s*공시|풍문|최대주주\s*변경|분기\s*보고서|반기\s*보고서|사업\s*보고서|투자\s*설명서/;
  if (NOISE.test(related)) return false;
  const groups = [
    // 주식 발행 공시 — 사채(신주인수권부사채·전환사채) 공시는 주제가 다르다.
    { current: /유상증자|지분증권|주주\s*배정/, related: /유상\s*증자|증자\s*결정|전환\s*청구|추가\s*상장|철회|전환\s*우선주|RCPS|증권\s*발행\s*실적|발행\s*결과|청약\s*결과|소액\s*공모/i },
    { current: /전환\s*우선주|RCPS|상환\s*전환\s*우선주/i, related: /전환\s*우선주|RCPS|전환\s*가액|전환\s*청구|추가\s*상장|유상\s*증자|증권\s*발행\s*실적|발행\s*결과|청약\s*결과|소액\s*공모/i },
    { current: /신주\s*인수권|BW/i, related: /신주\s*인수권|행사\s*가액|사채|만기\s*전|증권\s*발행\s*실적|발행\s*결과|청약\s*결과|소액\s*공모/i },
    { current: /교환\s*사채|EB/i, related: /교환\s*사채|교환\s*가액|사채|증권\s*발행\s*실적|발행\s*결과|청약\s*결과|소액\s*공모/i },
    { current: /전환\s*사채|CB/i, related: /전환\s*사채|전환\s*가액|전환\s*청구|사채|증권\s*발행\s*실적|발행\s*결과|청약\s*결과|소액\s*공모/i },
    { current: /자기\s*주식|자사주/, related: /자기\s*주식|자사주/ },
    { current: /합병/, related: /합병/ },
    { current: /감자|감액/, related: /감자|감액/ },
    { current: /분할|주식\s*교환/, related: /분할|주식\s*교환/ },
    { current: /철회|취소/, related: /유상\s*증자|철회|취소|전환\s*청구|추가\s*상장|증자\s*결정/ }
  ];
  const matched = groups.filter((item) => item.current.test(current));
  if (matched.length === 0) {
    return true;
  }
  return matched.some((item) => item.related.test(related));
}
function buildInspectorModel(input) {
  const extracted = dict(input.extracted);
  const isWithdrawn = input.isWithdrawn === true || extracted.isWithdrawal === true;
  const kind = isWithdrawn ? "withdrawal" : inspectorKindOf(input.title, input.category, extracted);
  const correctionFlag = Boolean(input.isCorrection) || /정정|첨부추가/.test(input.title);
  const original = isoDate(input.originalDisclosureDate ?? extracted.originalDisclosureDate);
  const dilution = input.dilutionRateDisplay ?? pickNumber(extracted, ["dilutionRate"]);
  const funding = input.fundingAmount ?? pickNumber(extracted, ["fundingAmount"]);
  const currentPrice = pickNumber(extracted, ["currentPrice"]);
  const marketCapRatio = pickNumber(extracted, ["marketCapRatio"]) ?? pickNumber(extracted, ["conversionMarketCapRatio"]) ?? (() => {
    const existingShares = pickNumber(extracted, ["existingShares"]);
    return funding !== null && currentPrice !== null && currentPrice > 0 && existingShares !== null && existingShares > 0 ? funding / (currentPrice * existingShares) * 100 : null;
  })();
  const acquisition = dict(extracted.treasuryBondAcquisition);
  const sale = dict(extracted.treasuryBondSale);
  const result = dict(extracted.issuanceResult);
  const terms = dict(extracted.borrowingTerms);
  const priceAdjustments = priceAdjustmentListOf(extracted);
  const exercise = dict(extracted.conversionExercise);
  const withdrawal = kind === "withdrawal" || extracted.isWithdrawal === true ? (() => {
    const target = dict(extracted.withdrawalTarget);
    return {
      reason: textOf(extracted.withdrawalReason),
      amount: pickNumber(target, ["amount"]),
      shares: pickNumber(target, ["shares"]),
      recipient: textOf(target.recipient),
      withdrawalDate: textOf(target.withdrawalDate),
      decisionDate: textOf(target.decisionDate)
    };
  })() : null;
  const metrics = [];
  const dilutionMetric = () => ({
    key: "dilution",
    label: "\uD76C\uC11D\uB960",
    value: percentText(dilution),
    sub: dilution === null ? "\uC6D0\uBB38\uC5D0\uC11C \uD655\uC778" : input.dilutionRateDisplay != null ? "\uBC1C\uD589 \uD6C4 \uCD1D\uC218 \uB300\uBE44" : "\uAE30\uC874 \uC8FC\uC2DD \uB300\uBE44",
    tone: dilutionTone2(dilution)
  });
  const marketCapMetric = () => ({
    key: "marketCap",
    label: "\uC2DC\uAC00\uCD1D\uC561 \uB300\uBE44",
    value: percentText(marketCapRatio),
    sub: marketCapRatio === null ? "\uC0B0\uCD9C \uBD88\uAC00" : "\uACF5\uC2DC \uAE08\uC561 / \uC2DC\uCD1D"
  });
  if (kind === "issuance_result") {
    const planned = pickNumber(result, ["plannedAmount"]);
    const issued = pickNumber(result, ["issuedAmount"]) ?? pickNumber(result, ["paidAmount"]);
    const achievement = planned !== null && issued !== null && planned > 0 ? issued / planned * 100 : null;
    metrics.push({
      key: "planned",
      label: "\uC608\uC815 \uAE08\uC561",
      value: amountText(planned),
      sub: pickNumber(result, ["plannedShares"]) !== null ? `${Math.round(pickNumber(result, ["plannedShares"])).toLocaleString("ko-KR")}\uC8FC \uC608\uC815` : void 0
    });
    metrics.push({
      key: "issued",
      label: "\uC2E4\uC81C \uBC1C\uD589\uAE08\uC561",
      value: amountText(issued),
      sub: achievement === null ? "\uB2EC\uC131\uB960 \uC0B0\uCD9C \uBD88\uAC00" : `\uB2EC\uC131\uB960 ${percentText(achievement)}`,
      tone: achievement !== null && achievement < 50 ? "danger" : achievement !== null && achievement < 90 ? "warn" : "normal"
    });
    metrics.push({
      key: "shares",
      label: "\uBC1C\uD589\uC8FC\uC2DD",
      value: pickNumber(result, ["issuedShares"]) !== null ? `${Math.round(pickNumber(result, ["issuedShares"])).toLocaleString("ko-KR")}\uC8FC` : "\u2014",
      sub: pickNumber(result, ["plannedShares"]) !== null ? `\uC608\uC815 ${Math.round(pickNumber(result, ["plannedShares"])).toLocaleString("ko-KR")}\uC8FC` : void 0
    });
    const resultDate = isoDate(result.resultDate);
    metrics.push({
      key: "resultDate",
      label: "\uB0A9\uC785\uC77C",
      value: resultDate ? resultDate.slice(2).replace(/-/g, ".") : "\u2014",
      sub: textOf(result.unissuedTreatment) ?? textOf(result.status) ?? "\uBC1C\uD589 \uACB0\uACFC \uAE30\uC900"
    });
  } else if (kind === "acquisition" || kind === "resale") {
    const amount = kind === "acquisition" ? pickNumber(acquisition, ["acquisitionAmount"]) : pickNumber(sale, ["saleAmount"]);
    const plan = textOf(acquisition.futurePlan) ?? textOf(sale.salePurpose);
    const reason = textOf(acquisition.acquisitionReason);
    const resaleContext = [];
    if (kind === "resale") {
      const face = pickNumber(sale, ["faceValue"]);
      if (face !== null && face > 0) resaleContext.push(`\uAD8C\uBA74 ${amountText(face)}`);
      const convertible = pickNumber(sale, ["convertibleShares"]);
      if (convertible !== null && convertible > 0) resaleContext.push(`\uC804\uD658\uAC00\uB2A5 ${Math.round(convertible).toLocaleString("ko-KR")}\uC8FC`);
      const buyers = Array.isArray(sale.buyers) ? sale.buyers.length : 0;
      if (buyers > 0) resaleContext.push(`\uB9E4\uC218\uC790 ${buyers}\uACF3`);
    }
    metrics.push({
      key: "deal",
      label: kind === "acquisition" ? "\uCDE8\uB4DD \uAE08\uC561" : "\uC7AC\uB9E4\uAC01 \uAE08\uC561",
      value: amountText(amount ?? funding),
      sub: kind === "resale" ? resaleContext.length > 0 ? resaleContext.join(" \xB7 ") : reason ?? void 0 : plan ? `\uCC98\uB9AC \uACC4\uD68D, ${plan}` : reason ?? void 0
    });
    const balance = pickNumber(acquisition, ["postAcquisitionBalance"]);
    if (balance !== null) {
      metrics.push({
        key: "balance",
        label: "\uCDE8\uB4DD \uD6C4 \uC794\uC561",
        value: amountText(balance),
        sub: pickNumber(acquisition, ["initialIssueAmount"]) !== null ? `\uBC1C\uD589 \uB2F9\uC2DC ${amountText(pickNumber(acquisition, ["initialIssueAmount"]))}` : void 0
      });
    }
    const price = pickNumber(acquisition, ["conversionPrice"]) ?? pickNumber(sale, ["conversionPrice"]);
    if (price !== null) {
      metrics.push({
        key: "conversionPrice",
        label: "\uC804\uD658\uAC00\uC561",
        value: `${price.toLocaleString("ko-KR")}\uC6D0`,
        sub: expectedReturnOf(currentPrice, price) ?? "\uAD8C\uBA74 \uAE30\uC900"
      });
    }
    const maturityDate = isoDate(acquisition.maturityDate ?? sale.maturityDate);
    if (maturityDate) {
      metrics.push({ key: "maturity", label: "\uB9CC\uAE30\uC77C", value: maturityDate.slice(2).replace(/-/g, "."), sub: textOf(acquisition.bondName) ?? void 0 });
    }
    if (reason && !metrics[0].sub) metrics[0].sub = reason;
  } else if (kind === "adjustment") {
    const first = dict(priceAdjustments[0]);
    const before = pickNumber(first, ["before"]);
    const after = pickNumber(first, ["after"]);
    const change = before !== null && after !== null && before > 0 ? (after - before) / before * 100 : null;
    const multiRound = priceAdjustments.length > 1;
    if (multiRound) {
      const roundLabels = priceAdjustments.map((item) => textOf(dict(item).issueRound)).filter((value) => Boolean(value));
      metrics.push({
        key: "rounds",
        label: "\uC870\uC815 \uD68C\uCC28",
        value: `${priceAdjustments.length}\uAC1C \uD68C\uCC28`,
        sub: roundLabels.length > 0 ? roundLabels.join(", ") : void 0
      });
    } else {
      metrics.push({
        key: "price",
        label: "\uC870\uC815 \uC804 \u2192 \uD6C4",
        value: before !== null && after !== null ? `${before.toLocaleString("ko-KR")} \u2192 ${after.toLocaleString("ko-KR")}` : "\u2014",
        sub: change === null ? void 0 : `\uBCC0\uB3D9\uB960 ${change > 0 ? "+" : ""}${percentText(change)}`,
        tone: change !== null && change <= -10 ? "warn" : null
      });
    }
    const sharesBefore = pickNumber(extracted, ["convertibleSharesBefore"]);
    const sharesAfter = pickNumber(extracted, ["newShares"]);
    if (!multiRound && (sharesBefore !== null || sharesAfter !== null)) {
      metrics.push({
        key: "shares",
        label: "\uC804\uD658\uC8FC\uC2DD \uC99D\uAC10",
        value: sharesBefore !== null && sharesAfter !== null ? `${Math.round(sharesBefore).toLocaleString("ko-KR")} \u2192 ${Math.round(sharesAfter).toLocaleString("ko-KR")}` : `${Math.round(sharesAfter ?? sharesBefore ?? 0).toLocaleString("ko-KR")}\uC8FC`,
        sub: "\uC8FC\uC2DD \uC218 \uAE30\uC900"
      });
    }
    const floor = normalizeLowestAdjustmentPrice(
      pickNumber(extracted, ["lowestAdjustmentPrice"]),
      pickNumber(extracted, ["conversionPrice"])
    );
    if (floor !== null) metrics.push({ key: "floor", label: "\uB9AC\uD53D\uC2F1 \uD558\uD55C", value: `${floor.toLocaleString("ko-KR")}\uC6D0`, sub: "\uCD5C\uC800 \uC870\uC815\uAC00\uC561" });
    if (multiRound) {
      const existingShares = pickNumber(extracted, ["existingShares"]);
      let delta = 0;
      for (const item of priceAdjustments) {
        const entry = dict(item);
        const roundBefore = pickNumber(entry, ["convertibleSharesBefore"]);
        const roundAfter = pickNumber(entry, ["convertibleShares"]);
        if (roundBefore === null || roundAfter === null) {
          delta = null;
          break;
        }
        delta += roundAfter - roundBefore;
      }
      if (delta !== null && existingShares !== null && existingShares > 0) {
        const dilutionChange = delta / existingShares * 100;
        metrics.push({
          key: "dilution",
          label: "\uD76C\uC11D\uB960 \uBCC0\uB3D9",
          value: `${dilutionChange > 0 ? "+" : ""}${percentText(dilutionChange)}`,
          sub: `${priceAdjustments.length}\uAC1C \uD68C\uCC28 \uD569\uC0B0`,
          tone: dilutionTone2(dilutionChange)
        });
      } else {
        metrics.push(dilutionMetric());
      }
    } else {
      metrics.push(dilutionMetric());
    }
    const reason = textOf(extracted.correctionReason);
    if (reason) metrics.push({ key: "reason", label: "\uC870\uC815 \uC0AC\uC720", value: reason.slice(0, 28), sub: reason.length > 28 ? "\uC6D0\uBB38 \uCC38\uACE0" : void 0 });
    if (classifyReportForm(input.title) === "price_adjustment") {
      const unexercised = adjustmentNoticeAmount(extracted);
      if (unexercised !== null) {
        metrics.push({ key: "unexercisedBalance", label: "\uBBF8\uD589\uC0AC \uC794\uC561", value: amountText(unexercised), sub: "\uC544\uC9C1 \uD589\uC0AC\uB418\uC9C0 \uC54A\uC740 \uC0AC\uCC44 \uC794\uC561" });
      }
    }
  } else if (kind === "conversion_exercise") {
    const amount = pickNumber(exercise, ["amount"]);
    const price = pickNumber(exercise, ["price"]) ?? pickNumber(extracted, ["conversionPrice"]);
    const exerciseRounds = Array.isArray(exercise.rounds) ? exercise.rounds.map((item) => dict(item)) : [];
    const multiRound = exerciseRounds.length > 1;
    metrics.push({ key: "amount", label: "\uCCAD\uAD6C\uAE08\uC561", value: amountText(amount), sub: pickNumber(exercise, ["shares"]) !== null ? `${Math.round(pickNumber(exercise, ["shares"])).toLocaleString("ko-KR")}\uC8FC` : void 0 });
    metrics.push(dilutionMetric());
    metrics.push(marketCapMetric());
    if (multiRound) {
      const labels = exerciseRounds.map((item) => textOf(item.round)).filter((value) => Boolean(value));
      metrics.push({
        key: "rounds",
        label: "\uD589\uC0AC \uD68C\uCC28",
        value: `${exerciseRounds.length}\uAC1C \uD68C\uCC28`,
        sub: labels.length > 0 ? labels.map((round) => `\uC81C${round}\uD68C`).join(", ") : void 0
      });
    } else {
      metrics.push({
        key: "price",
        label: "\uD589\uC0AC\uAC00\uC561",
        value: price !== null ? `${price.toLocaleString("ko-KR")}\uC6D0` : "\u2014",
        sub: [
          expectedReturnOf(currentPrice, price),
          pickNumber(exercise, ["totalShares"]) !== null ? `\uBC1C\uD589\uC8FC\uC2DD\uCD1D\uC218 ${Math.round(pickNumber(exercise, ["totalShares"])).toLocaleString("ko-KR")}\uC8FC` : null
        ].filter(Boolean).join(", ") || void 0
      });
    }
  } else if (kind === "borrowing") {
    const equityRatio = numOf(terms.equityRatio);
    metrics.push({ key: "amount", label: "\uCC28\uC785\uAE08\uC561", value: amountText(funding), sub: textOf(terms.borrowingType) ?? void 0 });
    metrics.push({
      key: "equity",
      label: "\uC790\uAE30\uC790\uBCF8 \uB300\uBE44",
      value: equityRatio === null ? "\u2014" : percentText(equityRatio),
      sub: pickNumber(terms, ["equity"]) !== null ? `\uC790\uAE30\uC790\uBCF8 ${amountText(pickNumber(terms, ["equity"]))}` : "\uC790\uAE30\uC790\uBCF8 \uB300\uBE44",
      tone: equityRatio !== null && equityRatio >= 10 ? "warn" : "normal"
    });
    metrics.push(marketCapMetric());
    const extension = terms.isExtension === true;
    const lenderLine = textOf(terms.lender) ?? (extension ? "\uC5F0\uC7A5" : "\uC2E0\uADDC \uCC28\uC785");
    const extensionNote = extension ? "\uAE30\uC874 \uCC28\uC785 \uC5F0\uC7A5" : "\uC2E0\uADDC";
    metrics.push({
      key: "lender",
      label: "\uCC28\uC785\uCC98, \uC5F0\uC7A5",
      value: lenderLine,
      sub: isRedundantNote(lenderLine, extensionNote) ? void 0 : extensionNote
    });
  } else if (kind === "withdrawal") {
    const planned = withdrawal?.amount ?? funding;
    if (planned !== null) {
      metrics.push({
        key: "amount",
        label: "\uCCA0\uD68C \uC804 \uACC4\uD68D \uAE08\uC561",
        value: amountText(planned),
        sub: withdrawal?.withdrawalDate ? `\uCCA0\uD68C\uC77C ${withdrawal.withdrawalDate.replace(/-/g, ".")}` : "\uD655\uC815\uB418\uC9C0 \uC54A\uC74C"
      });
    }
    if (dilution !== null) metrics.push(dilutionMetric());
  } else if (kind === "other") {
    if (funding !== null) metrics.push({ key: "amount", label: "\uACF5\uC2DC \uAE08\uC561", value: amountText(funding) });
    if (dilution !== null && dilution >= 1) metrics.push(dilutionMetric());
  } else {
    const issuePrice = pickNumber(extracted, ["issuePrice"]);
    const conversionPrice = pickNumber(extracted, ["conversionPrice"]);
    const amountLabel = correctionFlag ? /첨부정정/.test(input.title) || textOf(extracted.inheritedFromRceptNo) ? "\uC6D0\uACF5\uC2DC \uAE08\uC561" : "\uC815\uC815 \uAE08\uC561" : "\uC870\uB2EC\uAE08\uC561";
    metrics.push({
      key: "amount",
      label: amountLabel,
      value: amountText(funding),
      sub: original ? `\uC6D0\uACF5\uC2DC ${original.slice(2).replace(/-/g, ".")}` : withdrawal ? "\uCCA0\uD68C \uC804 \uACC4\uD68D \uAE08\uC561" : "\uC774\uBC88 \uACF5\uC2DC \uAE30\uC900"
    });
    const thirdPartyExchange = /교환사채/.test(input.category) ? thirdPartyExchangeOf(extracted) : null;
    if (thirdPartyExchange) {
      metrics.push({ key: "dilution", label: "\uD76C\uC11D\uB960", value: thirdPartyExchange.label, sub: thirdPartyExchange.sub, tone: "normal" });
    } else {
      metrics.push(dilutionMetric());
    }
    metrics.push(marketCapMetric());
    const referencePrice = issuePrice ?? conversionPrice;
    const expectedReturn = expectedReturnOf(currentPrice, referencePrice);
    metrics.push({
      key: "price",
      label: issuePrice !== null ? "\uBC1C\uD589\uAC00\uC561" : conversionPrice !== null ? "\uC804\uD658\uAC00\uC561" : "\uBC1C\uD589 \uC870\uAC74",
      value: issuePrice !== null ? `${issuePrice.toLocaleString("ko-KR")}\uC6D0` : conversionPrice !== null ? `${conversionPrice.toLocaleString("ko-KR")}\uC6D0` : "\u2014",
      sub: expectedReturn ?? (issuePrice !== null ? "1\uC8FC\uB2F9 \uBC1C\uD589\uAC00" : conversionPrice !== null ? "1\uC8FC\uB2F9 \uC804\uD658\uAC00" : "\uC6D0\uBB38\uC5D0\uC11C \uD655\uC778")
    });
  }
  const delayRaw = dict(extracted.delayHistory);
  const delayCount = numOf(delayRaw.count);
  const delay = delayCount !== null && delayCount > 0 ? {
    count: delayCount,
    months: numOf(delayRaw.months),
    originalDate: isoDate(delayRaw.originalDate)
  } : null;
  const corrections = correctionRows(extracted.correctionItems);
  const correction = correctionFlag ? { reason: textOf(extracted.correctionReason), items: corrections } : null;
  const relatedRaw = Array.isArray(extracted.relatedDisclosures) ? extracted.relatedDisclosures : [];
  const related = relatedRaw.map((item) => {
    const entry = dict(item);
    return {
      title: textOf(entry.title) ?? "",
      date: isoDate(entry.date),
      url: textOf(entry.url) ?? "",
      fromDocument: entry.fromDocument === true
    };
  }).filter((row) => row.title && row.url).filter((row) => row.fromDocument === true || relatedTopicMatches(input.title, input.category, row.title));
  const followUp = isFollowUpKind(kind);
  const recipientGroups = recipientGroupsOf(extracted);
  const recipientRowsSanitized = recipientGroups.recipients.filter((row) => !/^(?:보증금액|연대보증|약정금액|신용보강.*|[36]개월.*|12개월.*|1년.*|공모|주관회사)$/.test(row.name.trim()));
  const recipientSumSanitized = recipientRowsSanitized.reduce((total, row) => total + (typeof row.amount === "number" ? row.amount : 0), 0);
  const recipientTableImpossible = typeof input.fundingAmount === "number" && input.fundingAmount >= 1e8 && recipientRowsSanitized.length >= 3 && recipientSumSanitized > 0 && recipientSumSanitized < input.fundingAmount * 0.01;
  const recipients = recipientTableImpossible ? [] : recipientRowsSanitized;
  const recipientTotal = recipientTableImpossible ? null : recipientGroups.total;
  const missing = recipientTableImpossible ? 0 : recipientGroups.missing;
  const sellers = counterpartyGroups(extracted, kind);
  const rounds = roundDetailsOf(extracted, kind);
  const roundsLabel = rounds.length === 0 ? null : kind === "adjustment" ? "\uD68C\uCC28\uBCC4 \uAC00\uC561\uC870\uC815" : "\uD68C\uCC28\uBCC4 \uD589\uC0AC \uB0B4\uC5ED";
  const showDilution = kind !== "other" && dilution !== null;
  const showMarketCap = kind !== "other" || marketCapRatio !== null;
  const ledgerBonds = Array.isArray(input.ledgerBonds) ? input.ledgerBonds : [];
  const selfFaceAmount = null;
  const ledgerOverhang = ledgerBonds.length > 0 ? overhangFromLedger(ledgerBonds, input.marketCap ?? null, {
    issueAmount: kind === "issuance" || kind === "issuance_result" ? funding : null,
    issueRound: issueRoundNumberOf(extracted),
    selfFace: selfFaceAmount
  }) : null;
  const amountNote = (() => {
    if (kind === "other" && metrics.length === 0 && !input.fundingAmount) {
      return "\uC774 \uACF5\uC2DC\uB294 \uAD6C\uC870\uD654\uB41C \uC218\uCE58\uAC00 \uC5C6\uC2B5\uB2C8\uB2E4 \u2014 \uC694\uC57D\uACFC DART \uC6D0\uBB38\uC73C\uB85C \uD655\uC778\uD574 \uC8FC\uC138\uC694.";
    }
    if (kind === "adjustment") {
      return classifyReportForm(input.title) === "price_adjustment" && adjustmentNoticeAmount(extracted) !== null ? "\uAC00\uC561 \uC870\uC815 \uACF5\uC2DC\uC758 \uAE08\uC561\uC740 \uC0C8\uB85C \uC870\uB2EC\uD55C \uB3C8\uC774 \uC544\uB2C8\uB77C \uC544\uC9C1 \uD589\uC0AC\uB418\uC9C0 \uC54A\uC740 \uC0AC\uCC44 \uC794\uC561\uC785\uB2C8\uB2E4." : "\uAC00\uC561 \uC870\uC815 \uACF5\uC2DC\uC5D0\uB294 \uC870\uB2EC\xB7\uCC98\uBD84 \uAE08\uC561\uC774 \uC5C6\uC2B5\uB2C8\uB2E4.";
    }
    if (kind === "withdrawal") {
      return withdrawal?.amount != null ? "\uCCA0\uD68C\uB418\uC5B4 \uC2E4\uC81C \uC870\uB2EC\uC740 \uC5C6\uC2B5\uB2C8\uB2E4. \uC704 \uAE08\uC561\uC740 \uC6D0\uBB38\uC774 \uC801\uC740 \uCCA0\uD68C \uC804 \uACC4\uD68D\uC785\uB2C8\uB2E4." : "\uCCA0\uD68C\uB41C \uACF5\uC2DC\uB77C \uC870\uB2EC \uAE08\uC561\uC774 \uD655\uC815\uB418\uC9C0 \uC54A\uC558\uC2B5\uB2C8\uB2E4.";
    }
    const issuanceBasis = kind === "resale" ? pickNumber(sale, ["initialBondAmount"]) ?? pickNumber(sale, ["faceValue"]) : kind === "acquisition" ? pickNumber(acquisition, ["initialIssueAmount"]) : null;
    const basisAmount = followUp ? issuanceBasis : funding;
    if (recipients.length > 0 && recipientTotal === null) {
      return basisAmount !== null ? `\uB300\uC0C1\uC790 ${recipients.length}\uACF3\uC758 \uAC1C\uBCC4 \uAE08\uC561\uC774 \uC6D0\uBB38 \uD45C\uC5D0 \uC5C6\uC2B5\uB2C8\uB2E4 \u2014 ${followUp ? "\uC0AC\uCC44 \uBC1C\uD589 \uB2F9\uC2DC" : "\uC774\uBC88 \uACF5\uC2DC"} \uCD1D\uC561 ${amountText(basisAmount)} \uAE30\uC900\uC785\uB2C8\uB2E4.` : `\uB300\uC0C1\uC790 ${recipients.length}\uACF3\uC758 \uAC1C\uBCC4 \uAE08\uC561\uC774 \uC6D0\uBB38 \uD45C\uC5D0 \uC5C6\uC2B5\uB2C8\uB2E4.`;
    }
    if (recipients.length > 0 && missing > 0 && basisAmount !== null && recipientTotal !== null && Math.abs(recipientTotal - basisAmount) / basisAmount > 0.02) {
      return `\uD655\uC778 \uD569\uACC4 ${amountText(recipientTotal)} / \uCD1D ${amountText(basisAmount)}, ${missing}\uACF3 \uAE08\uC561 \uBBF8\uAE30\uC7AC`;
    }
    return null;
  })();
  return {
    kind,
    metrics,
    holds: holdsOf(extracted),
    withdrawal,
    delay,
    correction,
    related,
    fundLabel: followUp ? "\uC0AC\uCC44 \uBC1C\uD589 \uB2F9\uC2DC \uC790\uAE08 \uC0AC\uC6A9 \uACC4\uD68D" : correctionFlag ? "\uC790\uAE08 \uC0AC\uC6A9 (\uC815\uC815 \uBC18\uC601)" : "\uC790\uAE08 \uC0AC\uC6A9",
    recipientLabel: followUp ? "\uC0AC\uCC44 \uBC1C\uD589 \uB2F9\uC2DC \uBC1C\uD589 \uB300\uC0C1" : "\uBC1C\uD589 \uB300\uC0C1",
    funds: fundRows(extracted),
    fundTranches: fundTranchesOf(extracted),
    timeline: buildTimelineOf(extracted, input),
    recipients,
    recipientTotal,
    recipientMissing: missing,
    sellers,
    terms: termRowsOf(extracted, kind),
    rounds,
    roundsLabel,
    // 잔존 사채 희석은 사채(CB·BW·EB)와 그 후속 공시(전환청구·가액조정)에서만 뜻이 있다.
    // 후속 공시(취득·재매각·전환청구)의 조달 금액은 새 발행이 아니므로 '이번 발행분'에 넣지 않는다.
    // 2026-11-30 — 자본 원장 회차가 있으면 원장이 SSOT다. 이 공시가 처리한 권면(매도·취득)만큼만
    // 원장 잔액에서 줄이고, 원장이 없거나 비면 extracted 기존 계산으로 폴백한다.
    overhang: /전환사채|신주인수권부사채|교환사채|전환청구|가액/.test(`${input.category} ${input.title}`) ? ledgerOverhang ?? overhangOf(extracted, kind === "issuance" || kind === "issuance_result" ? funding : null, input.reportDate) : null,
    bondLines: outstandingRowsOf(extracted, input.title, ledgerBonds, selfFaceAmount),
    dilution,
    marketCapRatio,
    showDilution,
    showMarketCap,
    amountNote,
    basisNotice: basisNoticeOf(extracted, input.title, dilution),
    cautions: bondCautionsOf(extracted, input.title, input.category)
  };
}
export {
  MAX_CLAIM_PERIOD_YEARS,
  amountText,
  amountWonText,
  basisNoticeOf,
  bondCautionsOf,
  buildInspectorModel,
  buildTimelineOf,
  claimPeriodOf,
  diffView,
  dilutionTone2 as dilutionTone,
  expectedReturnOf,
  fundRows,
  fundTranchesOf,
  inspectorKindOf,
  isFollowUpKind,
  isoDate,
  isoRange,
  outstandingRowsOf,
  overhangFromLedger,
  overhangOf,
  percentText,
  recipientGroupsOf,
  roundDetailsOf,
  splitGluedTableCells,
  termRowsOf,
  thirdPartyExchangeOf,
  todayIso,
  todayProgress
};
