/**
 * v2.1 불변 dist 를 **건드리지 않고** 임시 사본에만 단계 추적 훅을 삽입한다.
 *
 * - 원본: /workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs
 *   sha256 f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904 (불변)
 * - 출력: /workspace/.tmp/d03_track_b/instrumented/dart-client.mjs
 * - 훅은 globalThis.__D03_TRACE 배열로만 기록한다(출력 값 자체는 바꾸지 않는다).
 *   훅 삽입 전후 같은 입력의 parse 결과가 동일함을 probe 실행부에서 대조한다.
 *
 * 사용: node instrument-v21-dist.mjs [원본 dist] [출력 경로]
 */
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname } from "node:path";

export const IMMUTABLE_DIST =
  "/workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs";
export const IMMUTABLE_DIST_SHA256 =
  "f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904";

const T = "(globalThis.__D03_TRACE ??= [])";

const REPLACEMENTS = [
  // 1) readIssuancePrices 반환 — rightsIssueShares 최초 산출
  {
    name: "readIssuancePrices",
    find: `  return { rightsIssueCounts, rightsIssueShares, rightsIssueOtherPrice, correctedIssuePriceRow, rightsIssuePrice, rightsIssueReferencePrice };`,
    replace: `  ${T}.push({ stage: "readIssuancePrices", rightsIssueShares, rightsIssueCounts, rightsIssuePrice, rightsIssueReferencePrice });
  return { rightsIssueCounts, rightsIssueShares, rightsIssueOtherPrice, correctedIssuePriceRow, rightsIssuePrice, rightsIssueReferencePrice };`,
  },
  // 2) readIssuanceNumbers 반환 — firstIssueShares
  {
    name: "readIssuanceNumbers",
    find: `  return { firstIssuePrice, firstIssueShares, existingShares, convertibleShareValues, convertibleSharesFallback, rawTotalShares, totalListedShares, firstIssueFundingAmount, disclosedDiscountRate, disclosedDiscountResolution, lowestAdjustmentPrice, lowestAdjustmentCellText, isLowestAdjustmentNone, hasExplicitDeclineClause, hasPriceDeclineRefixing };`,
    replace: `  ${T}.push({ stage: "readIssuanceNumbers", firstIssuePrice, firstIssueShares, existingShares, firstIssueFundingAmount });
  return { firstIssuePrice, firstIssueShares, existingShares, convertibleShareValues, convertibleSharesFallback, rawTotalShares, totalListedShares, firstIssueFundingAmount, disclosedDiscountRate, disclosedDiscountResolution, lowestAdjustmentPrice, lowestAdjustmentCellText, isLowestAdjustmentNone, hasExplicitDeclineClause, hasPriceDeclineRefixing };`,
  },
  // 3) readFundsPurpose 반환 — rightsIssueFundingAmount
  {
    name: "readFundsPurpose",
    find: `  return { rightsIssuePurposeAmount, purposeMatches, sumOfPurposes, rightsIssueFundingAmount };`,
    replace: `  ${T}.push({ stage: "readFundsPurpose", rightsIssuePurposeAmount, sumOfPurposes, purposeMatchCount: purposeMatches.length, rightsIssueFundingAmount });
  return { rightsIssuePurposeAmount, purposeMatches, sumOfPurposes, rightsIssueFundingAmount };`,
  },
  // 4) resolveFundingAmounts 반환 — rawFundingAmount / resolvedFundingAmount
  {
    name: "resolveFundingAmounts",
    find: `  return { prospectusTrancheTotal, resolvedProspectusFunding, rawFundingAmount, resolvedFundingAmount, resolvedForeignAmount, correctedIssueAmount, bondResaleTerms, moneyMultiplier, scaleDocumentMoney, scaleFunding, sharePriceForConsistency };`,
    replace: `  ${T}.push({ stage: "resolveFundingAmounts", prospectusTrancheTotal, resolvedProspectusFunding, rawFundingAmount, resolvedFundingAmount, correctedIssueAmount, bondDealKind });
  return { prospectusTrancheTotal, resolvedProspectusFunding, rawFundingAmount, resolvedFundingAmount, resolvedForeignAmount, correctedIssueAmount, bondResaleTerms, moneyMultiplier, scaleDocumentMoney, scaleFunding, sharePriceForConsistency };`,
  },
  // 5) readConversionTerms 반환 — resolvedRightsIssueShares / resolvedConvertibleShares
  {
    name: "readConversionTerms",
    find: `  return { conversionTermsUndetermined, resolvedConversionPrice, primaryConvertibleShares, primarySharesConsistent, resolvedConvertibleShares, resolvedRightsIssueShares };`,
    replace: `  ${T}.push({ stage: "readConversionTerms", conversionTermsUndetermined, resolvedConversionPrice, primaryConvertibleShares, primarySharesConsistent, resolvedConvertibleShares, resolvedRightsIssueShares });
  return { conversionTermsUndetermined, resolvedConversionPrice, primaryConvertibleShares, primarySharesConsistent, resolvedConvertibleShares, resolvedRightsIssueShares };`,
  },
  // 6) assemble.newShares 게이트(conversionTermsUndetermined) 와 최종 반환
  {
    name: "assemble.newShares.gate",
    find: `      if (conversionTermsUndetermined && !plainStockProspectus) return null;`,
    replace: `      if (conversionTermsUndetermined && !plainStockProspectus) { ${T}.push({ stage: "assemble.newShares", branch: "conversionTermsUndetermined_gate", conversionTermsUndetermined, plainStockProspectus, resolvedConvertibleShares, resolvedRightsIssueShares, value: null }); return null; }`,
  },
  {
    name: "assemble.newShares.return",
    find: `      if (exchangeSharesConsistent) return exchangeSharesFromDoc;
      return resolvedRightsIssueShares ?? resolvedConvertibleShares ?? (typeof issuanceResult.issuedShares === "number" && issuanceResult.issuedShares > 0 ? issuanceResult.issuedShares : null) ?? (!/청약\\s*결과/.test(documentText) && typeof issuanceResult.plannedShares === "number" && issuanceResult.plannedShares > 0 ? issuanceResult.plannedShares : null);`,
    replace: `      if (exchangeSharesConsistent) { ${T}.push({ stage: "assemble.newShares", branch: "exchangeSharesConsistent", value: exchangeSharesFromDoc }); return exchangeSharesFromDoc; }
      const __d03NewShares = resolvedRightsIssueShares ?? resolvedConvertibleShares ?? (typeof issuanceResult.issuedShares === "number" && issuanceResult.issuedShares > 0 ? issuanceResult.issuedShares : null) ?? (!/청약\\s*결과/.test(documentText) && typeof issuanceResult.plannedShares === "number" && issuanceResult.plannedShares > 0 ? issuanceResult.plannedShares : null);
      ${T}.push({ stage: "assemble.newShares", branch: resolvedRightsIssueShares !== null && resolvedRightsIssueShares !== void 0 ? "resolvedRightsIssueShares" : resolvedConvertibleShares !== null && resolvedConvertibleShares !== void 0 ? "resolvedConvertibleShares" : "issuanceResult_or_null", resolvedRightsIssueShares, resolvedConvertibleShares, plannedShares: issuanceResult.plannedShares ?? null, issuedShares: issuanceResult.issuedShares ?? null, value: __d03NewShares });
      return __d03NewShares;`,
  },
  // 6b) readRecipients 반환 — parsedCurrency / parsedExchangeRate 최초 산출(V2-E01 추적)
  {
    name: "readRecipients",
    find: `  return { coverSaysProspectus, targetRecipients, recipientTableRejected, parsedCurrency, parsedExchangeRate };`,
    replace: `  ${T}.push({ stage: "readRecipients", coverSaysProspectus, recipientTableRejected, parsedCurrency, parsedExchangeRate, recipientCount: targetRecipients.recipientDetails.length });
  return { coverSaysProspectus, targetRecipients, recipientTableRejected, parsedCurrency, parsedExchangeRate };`,
  },
  // 6c) callOption / putOption 경로(V2-E01·EXT-V2-03)
  {
    name: "callOption.limitRate",
    find: `      const callLimitRate = matchCallOptionLimitRate(callScopeText) ?? matchCallOptionLimitRate(documentText);`,
    replace: `      const __d03RateFromScope = matchCallOptionLimitRate(callScopeText);
      const __d03RateFromDoc = matchCallOptionLimitRate(documentText);
      const callLimitRate = __d03RateFromScope ?? __d03RateFromDoc;
      ${T}.push({ stage: "callOption.limitRate", callState: classified.call.state, sectionTextLength: (classified.call.sectionText || "").length, rateFromScope: __d03RateFromScope, rateFromDoc: __d03RateFromDoc, callLimitRate });`,
  },
  {
    name: "callOption.maxAmount",
    find: `      let maxAmount = amountMatch ? Number(amountMatch[1].replace(/,/g, "")) : null;`,
    replace: `      let maxAmount = amountMatch ? Number(amountMatch[1].replace(/,/g, "")) : null;\n      ${T}.push({ stage: "callOption.amountMatch", matched: amountMatch ? amountMatch[0].slice(0, 120) : null, amountMatchValue: maxAmount });`,
  },
  {
    name: "callOption.maxAmount.derived",
    find: `      let designatedParty = null;\n      const partyMatch = documentText.match(/(?:제3자의\\s*성명|매수\\s*지정자|제3자\\s*지정|지정하는\\s*자)[^:\\n]*[:：]\\s*([^,.\\n\\r]+)/);`,
    replace: `      ${T}.push({ stage: "callOption.maxAmount.resolved", callLimitRate, limitRateNumber, rawFundingAmount, maxAmount, hasCallOption: true });\n      let designatedParty = null;\n      const partyMatch = documentText.match(/(?:제3자의\\s*성명|매수\\s*지정자|제3자\\s*지정|지정하는\\s*자)[^:\\n]*[:：]\\s*([^,.\\n\\r]+)/);`,
  },
  // 7) 정렬 단계 스냅샷 — issuePrice / newShares / fundingAmount / conversionPrice 변화
  {
    name: "align.afterSwaps",
    find: `  const withSwaps = alignSwappedPriceAndShares(alignSharesWithCorrectionTable(cleaned), documentText);`,
    replace: `  const withSwaps = alignSwappedPriceAndShares(alignSharesWithCorrectionTable(cleaned), documentText);
  ${T}.push({ stage: "alignStructuredFields.afterSwaps", issuePrice: withSwaps.issuePrice, newShares: withSwaps.newShares, fundingAmount: withSwaps.fundingAmount, conversionPrice: withSwaps.conversionPrice });`,
  },
  {
    name: "align.afterFunds",
    find: `  const withFunds = alignIssuePriceWithFunding(alignFundingWithFundsItems(withCorrections, documentText, rawDocument), documentText, rawDocument);`,
    replace: `  const withFunds = alignIssuePriceWithFunding(alignFundingWithFundsItems(withCorrections, documentText, rawDocument), documentText, rawDocument);
  ${T}.push({ stage: "alignStructuredFields.afterFunds", issuePrice: withFunds.issuePrice, newShares: withFunds.newShares, fundingAmount: withFunds.fundingAmount, conversionPrice: withFunds.conversionPrice });`,
  },
  {
    name: "align.afterBondTerms",
    find: `  const aligned = alignProspectusBondTerms(withFunds, documentText);`,
    replace: `  const aligned = alignProspectusBondTerms(withFunds, documentText);
  ${T}.push({ stage: "alignStructuredFields.afterBondTerms", issuePrice: aligned.issuePrice, newShares: aligned.newShares, fundingAmount: aligned.fundingAmount, conversionPrice: aligned.conversionPrice });`,
  },
  // 8) 합병보정 후처리(postGuards) — 후보 행 전체와 채택
  {
    name: "parseMergerAdjustmentRows.candidate",
    find: `    if ((row.priceBefore ?? 0) < 100 || (row.sharesBefore ?? 0) < 1e3) continue;`,
    replace: `    if (row.round !== null) ${T}.push({ stage: "parseMergerAdjustmentRows.candidate", round: row.round, body: body.slice(0, 220), numbers: numbers2, row: { round: row.round, priceBefore: row.priceBefore, ratio: row.ratio, priceAfter: row.priceAfter, sharesBefore: row.sharesBefore, sharesAfter: row.sharesAfter, conversionTarget: row.conversionTarget } });
    if ((row.priceBefore ?? 0) < 100 || (row.sharesBefore ?? 0) < 1e3) { ${T}.push({ stage: "parseMergerAdjustmentRows.filteredOut", round: row.round, priceBefore: row.priceBefore, sharesBefore: row.sharesBefore }); continue; }`,
  },
  {
    name: "postGuards.merger",
    find: `      if (row.priceAfter !== null) structured.conversionPrice = row.priceAfter;
      if (row.sharesAfter !== null) structured.newShares = row.sharesAfter;`,
    replace: `      ${T}.push({ stage: "postGuards.merger.adopted", issueRound: structured.issueRound, wanted, rowRound: row.round, priceBefore: row.priceBefore, priceAfter: row.priceAfter, sharesBefore: row.sharesBefore, sharesAfter: row.sharesAfter });
      if (row.priceAfter !== null) structured.conversionPrice = row.priceAfter;
      if (row.sharesAfter !== null) structured.newShares = row.sharesAfter;`,
  },
];

export function instrumentDist(src = IMMUTABLE_DIST, dst = "/workspace/.tmp/d03_track_b/instrumented/dart-client.mjs") {
  const raw = readFileSync(src);
  const sha = createHash("sha256").update(raw).digest("hex");
  if (src === IMMUTABLE_DIST && sha !== IMMUTABLE_DIST_SHA256) {
    throw new Error(`v2.1 iso dist sha256 mismatch: ${sha}`);
  }
  let text = raw.toString("utf8");
  for (const r of REPLACEMENTS) {
    const n = text.split(r.find).length - 1;
    if (n !== 1) throw new Error(`instrument target not unique (${n}): ${r.name}`);
    text = text.replace(r.find, () => r.replace);
  }
  if (!existsSync(dirname(dst))) mkdirSync(dirname(dst), { recursive: true });
  writeFileSync(dst, text);
  return { srcSha256: sha, dst, dstSha256: createHash("sha256").update(text).digest("hex"), hooks: REPLACEMENTS.map((r) => r.name) };
}

if (process.argv[1] && process.argv[1].endsWith("instrument-v21-dist.mjs")) {
  const info = instrumentDist(process.argv[2] ?? IMMUTABLE_DIST, process.argv[3] ?? "/workspace/.tmp/d03_track_b/instrumented/dart-client.mjs");
  console.log(JSON.stringify(info, null, 1));
}

export { REPLACEMENTS };
