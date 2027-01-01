/**
 * 구조화 필드 **③ 조립** — `dart-client.ts`의 `extractStructuredFields`가 만들던 반환 객체를
 * 분리한 모듈(2026-12-06 P2-4 Stage C, ROOT-PROBLEMS R2).
 *
 * 왜 —
 *   단계별 추출기는 "무엇을 읽었는가"만 남기고, 필드로 **어떻게 놓는가**(정정 전/후, 서식별
 *   우선순위, 화면이 읽는 이름)는 이 한 곳에서만 정한다. 조립을 한 파일로 모으면 필드 하나가
 *   어느 값에서 왔는지 사전처럼 훑을 수 있다.
 *
 * 계약 —
 *   · 입력은 단계들이 채운 `StructuredState`, 출력은 `FetchedReportDocument["structured"]`다.
 *   · 값을 새로 계산하지 않는다 — 단계 산출값을 이름에 매핑하고, 없으면 null을 둔다.
 *   · 정렬(`parse/structured-align.ts`)은 이 함수 뒤에 호출된다(순서를 바꾸지 마라).
 */
import type { FetchedReportDocument } from "../dart-client";
import { stripMarkup } from "../format";
import { isWithdrawalStatement, isWithdrawalTitle } from "../../../../../lib/disclosure-domain/src/report-taxonomy.ts";
import {
  closestFundsTableItems,
  documentMoneyMultiplier,
  extractUseOfFundsItems,
  extractUseOfFundsTranches,
} from "./funds";
import { classifyOptionSections } from "../issuer-call-option";
import { LOWEST_ADJUSTMENT_LABEL } from "./structured-fields/issuance";
import { parseDateCell, strictNumericCell } from "./normalize";
import { acodeNumber as acodeNumberFrom } from "./tables";
import {
  bodyListingDate,
  buildCorporateOwnerLinks,
  codedDateValue,
  codedValue,
  compactDateValue,
  extractConvertibleBondRights,
  isDateOnlyCell,
  maturityDateAfterCorrectionLabel,
  tableCellsAfterLabel,
  correctionListedDate,
  extractOtherCorpDisposalPeriod,
  extractPriceAdjustmentAppliedAt,
  extractShareCancellation,
  extractTreasuryShare,
  matchCallOptionLimitRate,
  numericTableValue,
  onlyDateLike,
  paymentDateAfterCorrectionLabel,
  tableValueAfterLabel,
} from "./structured-readers";
import type { StructuredState } from "./structured-state";
import { blocksRefinement, resolvedValue } from "./structured-decisions";
import { collectTablePriceEvidence, currentIssuePriceRowValues, markIssuePriceConflictHold, resolveTableIssuePriceEvidence } from "./price-evidence";
import { FUNDS_TABLE_MATCH_TOL, PRICE_AMOUNT_TOL } from "./threshold-contracts";

export function assembleStructuredFields(state: StructuredState): FetchedReportDocument["structured"] {
  const {
    document, mainDoc, documentText, currentDocumentText, plainStockProspectus, resolvedIssueRound,
    exactIssuanceName, rightsIssueName, priceAdjustment, priceAdjustmentNotice,
    firstIssuePrice, rightsIssuePrice, rightsIssueReferencePrice, disclosedDiscountRate,
    resolvedRightsIssueShares, resolvedFundingAmount, resolvedForeignAmount, rawFundingAmount,
    scaleFunding, scaleDocumentMoney, bondDealKind, issuanceResult, isPlainMethodLabel,
    parsedCurrency, parsedExchangeRate, bondRestriction, outstandingBonds, treasuryBondAcquisition,
    treasuryBondSale, bondResaleTerms, targetRecipients, recipientTableRejected, correctionTableItems,
    correctionTargetTitle, correctionReason, originalDisclosureDate, lowestAdjustmentPrice,
    hasPriceDeclineRefixing, coverSaysProspectus, corporateEntityInfo, underlyingIssue,
    mergerAdjustment, mergerCompletion, preferredStockTerms, equityStockKind,
    conversionTermsUndetermined, conversionExercise, resolvedConversionPrice,
    resolvedConvertibleShares, existingShares, totalListedShares, acodeDocument,
    hasBorrowingDocumentStructure, isEquityProspectus, roundNumber,
  } = state;
  /**
   * D-03 P2-A(EXT-P1-01): 정정 유상증자 비교표의 **물리 셀**에서 발행가를 읽는다.
   * 주식종류 `(원)` 행의 `정정 후` 열 값이 유일하면 원문 값 그대로 쓴다(산술 정합성은 별도 교차검증 —
   * 불일치라도 원문 가격과 충돌 근거를 보존하고 임의로 버리지 않는다). 서로 다른 값이 경합하면 null(보류).
   */
  const issuePriceScopeHtml = state.currentMainDoc ?? state.mainDoc;
  const tableIssuePrice = (() => {
    if (!state.isRightsIssueDocument || !state.scopeIdentity) return { status: "none" as const, value: null, values: [] as readonly number[], beforeValues: [] as readonly number[] };
    const candidates = collectTablePriceEvidence(issuePriceScopeHtml, state.scopeIdentity, { equityRightsIssue: true });
    return resolveTableIssuePriceEvidence(candidates, state.scopeIdentity);
  })();
  // D-03 P2-R1-B(PX-04): 현재 사건의 비정정 `신주 발행가액` 행이 적은 가격 값 — 연도 오인·숫자 우연 일치 판별에 쓴다.
  const ownIssuePriceRowValues = currentIssuePriceRowValues(issuePriceScopeHtml);
  // D-03 P2-R1-B(PX-02): 동일 사건 가격 근거 충돌로 발행가를 보류했음을 정렬 단계에 알린다(내부 표식).
  let issuePriceConflictHold = false;
    const structured: FetchedReportDocument["structured"] = {
    // D2·D6(2026-12-03): 자기주식 취득·처분 서식은 사채 발행 서식이 아니다 — 전용 추출을 먼저 해 둔다.
    // (제목은 공시 원문 머리글에서 얻는다. 공개 뷰어 원문에는 제목 줄이 없을 수 있어 본문 앞부분도 함께 본다.)
    // 본문 절단(isolateReportBody)은 표지 섹션만 남기는 서식이 있어, 자사주 표는 **전문**에서 읽는다.
    treasuryShare: extractTreasuryShare(mainDoc, stripMarkup(document), "", document),
    // E3 D-013: 타법인 처분 3필드 — 게이트 밖 서식은 undefined로 두어
    // 병합이 저장값을 지키고, 게이트 안 `-` 정정(null)은 옛 날짜를 지운다.
    ...(() => {
      const disposal = extractOtherCorpDisposalPeriod(mainDoc, documentText, correctionTableItems);
      return disposal
        ? {
            disposalDate: disposal.disposalDate,
            disposalEndDate: disposal.disposalEndDate,
            disposalPeriodText: disposal.disposalPeriodText,
          }
        : {};
    })(),
    issueRound: plainStockProspectus ? null : resolvedIssueRound,
    exactIssuanceName: plainStockProspectus
      ? (rightsIssueName ?? null)
      : (exactIssuanceName
        ?? rightsIssueName
        ?? (priceAdjustment.issueRound ? `제${priceAdjustment.issueRound} 전환사채` : null)
        ?? (tableValueAfterLabel(mainDoc, /차입\s*형태/) || null)),
    issuePrice: (() => {
      // D-03: `unitPrice`(P6 전자등록 수량 단위 금액)는 가격 입력 자격이 없다 — 발행가 후보에서 제외한다.
      const raw = firstIssuePrice ?? rightsIssuePrice;
      // D-03 v2.1: 발행가 문장 폴백도 **현재 사건 구역**(과거 인용 Z90-2 제외)에서만 읽는다 — 과거 인용
      // 블록의 `신주 발행가액` 문장이 현재 발행가로 새지 않는다(양성 귀속).
      const scopedIssueText = currentDocumentText ?? documentText;
      /**
       * R8: 철회 공시·평문 서식은 발행가가 `6) 신주 발행가액 : 1,876원` 문장에만 있다.
       * 표 추출이 비었거나 연도(`2026`·`2025`)를 집었을 때 이 문장 값을 쓴다
       * (베노티앤알 20260211901738·핀텔 20260417900687).
       */
      /**
       * D-03 P2-A: `1주당 발행가액은 3,650원을 수량의 1단위로 결정…` 문장형 안내공시 — 역할 어휘가
       * 숫자 바로 앞에 있는 경우만 읽는다(`10,000원을 수량의 1단위` 같은 무라벨 문장은 제외).
       * D-03 P2-R1-B(PX-01·PX-02): 과거 문장(`정정 전`·`종전` 등이 앞에 붙거나 정정표의 정정 전 값과 같은 값)은
       * 현재 사건 발행가 근거가 아니므로 건너뛴다. 같은 사건 문장형 근거와 정정 후 물리 표 근거가 다르면
       * 어느 쪽도 임의로 고르지 않고 보류한다(PR-Conflict 계약과 동일).
       */
      const statedIssuePrice = (() => {
        const patterns = [
          /신주\s*발행\s*가액\s*[:|]?\s*([\d,]{3,})\s*원/g,
          /(?:1\s*)?주당\s*발행\s*가액\s*(?:은|는|이|가|:|\|)?\s*([\d,]{3,})\s*원/g,
        ];
        for (const pattern of patterns) {
          for (const match of scopedIssueText.matchAll(pattern)) {
            const value = Number((match[1] ?? "").replace(/,/g, ""));
            if (!Number.isFinite(value) || value < 100) continue;
            const beforeContext = scopedIssueText.slice(Math.max(0, (match.index ?? 0) - 24), match.index ?? 0);
            const isPastStatement = /(?:정정\s*전|종전|이전|과거|직전)[^.\n]{0,16}$/.test(beforeContext)
              || tableIssuePrice.beforeValues.includes(value);
            if (isPastStatement) continue;
            return value;
          }
        }
        return null;
      })();
      if (raw === null || !Number.isFinite(raw)) {
        // 같은 사건 정정 후 물리 표 후보가 서로 다른 값으로 경합하면 문장형이 있어도 임의로 고르지 않는다.
        if (tableIssuePrice.status === "conflict") {
          issuePriceConflictHold = true;
          return null;
        }
        if (tableIssuePrice.status === "resolved" && tableIssuePrice.value !== null) {
          // 동일 사건의 문장형 근거와 정정 후 물리 표 근거가 충돌 — 한쪽을 버리지 않고 보류한다.
          if (statedIssuePrice !== null && statedIssuePrice !== tableIssuePrice.value) {
            issuePriceConflictHold = true;
            return null;
          }
          const funding = resolvedFundingAmount;
          // 발행가 칸에 조달총액을 적은 서식은 단가가 아니다(기존 규칙과 동일).
          if (!(typeof funding === "number" && funding > 0 && tableIssuePrice.value === funding)) return tableIssuePrice.value;
        }
        if (statedIssuePrice !== null) return statedIssuePrice;
      }
      // D-03 P2-A(PR-11): 상류 추출이 정정 전 열의 발행가를 집었고 물리 표에 정정 후 값이 확정되면 현재 사건 가격은
      // 정정 후 값이다(ROWSPAN·COLSPAN 머리글에서 행 라벨과 값이 다른 줄에 놓인 서식).
      if (typeof raw === "number" && tableIssuePrice.status === "conflict") {
        issuePriceConflictHold = true;
        return null;
      }
      if (typeof raw === "number" && tableIssuePrice.status === "resolved" && tableIssuePrice.value !== null
        && raw !== tableIssuePrice.value) {
        if (tableIssuePrice.beforeValues.includes(raw)) return tableIssuePrice.value;
        // 상류·문장 가격과 정정 후 물리 표 가격이 동일 사건에서 충돌 — 임의로 고르지 않고 보류한다(PX-02).
        issuePriceConflictHold = true;
        return null;
      }
      if (raw !== null && Number.isFinite(raw) && raw >= 2020 && raw <= 2030
        // PX-04: 현재 사건의 비정정 `신주 발행가액` 행이 이 값을 가격으로 적으면 연도로 오인하지 않는다.
        && !ownIssuePriceRowValues.includes(raw)) {
        if (statedIssuePrice !== null && statedIssuePrice !== raw) return statedIssuePrice;
      }
      const shares = resolvedRightsIssueShares;
      const funding = resolvedFundingAmount;
      // 발행가 칸에 **조달총액을 그대로** 적은 서식(한화오션 20261007800450: 확정발행가 164,500,200,000원 =
      // 조달금액, 주식수 1,107주)은 단가가 아니다 — 단가로 저장하면 발행가×주식수가 조달금액의 11만 배가 된다.
      if (raw && funding && raw === funding) return null;
      if (!raw || !shares || !funding || shares <= 0 || funding <= 0) return raw;
      if (Math.abs(raw * shares - funding) / funding <= PRICE_AMOUNT_TOL) return raw;
      // 표의 `신주 발행가액` 칸에 **주당 가액이 아니라 총액**을 넣은 서식이 있다(한주에이알티
      // 20211222000538: 978,000,000원으로 적고 본문에는 발행가액 600원). 본문의 단가 중
      // `가액 × 주식수 = 조달금액`이 맞는 값을 찾아 바로잡는다.
      const stated = [...scopedIssueText.matchAll(/발행\s*가액[^0-9]{0,30}?([\d,]{2,})\s*원/g)]
        .map((match) => Number((match[1] ?? "").replace(/,/g, "")))
        .filter((value) => Number.isFinite(value) && value > 0);
      const consistent = stated.find((value) => Math.abs(value * shares - funding) / funding <= PRICE_AMOUNT_TOL);
      if (consistent !== undefined) return consistent;
      // 단가가 아니라 **총액**을 발행가 칸에 적은 서식(삼보오토 20240130000223: 10억원)은
      // 조달금액÷주식수로 단가를 되돌린다 — 주식수는 표의 확정 수치다.
      // 발행가 칸 값이 조달금액 이상이면 그건 단가가 아니라 총액이다. 그보다 작은 값은
      // 원문 자체가 어긋난 것(헝셩그룹 20260819000182: 발행가 2,100원 vs 조달금액은 3,000원×주식수)이라
      // 원문 표기를 그대로 둔다.
      if (raw < funding) return raw;
      const implied = Math.round(funding / shares);
      if (implied > 0 && implied <= 5_000_000 && Math.abs(implied * shares - funding) / funding <= 0.0005) return implied;
      return raw;
    })(),
    referencePrice: rightsIssueReferencePrice,
    disclosedDiscountRate,
    // 증권발행결과(자율공시) 서식은 `3. 발행내역`의 실제발행금액·주식수만 있다(사토시홀딩스
    // 20260914900297: 실제발행금액 14,699,999,660원·5,509,745주). 조달금액·신주수가 비면 이 값으로 채운다.
    // v2.2.5(P07): 조달금액 판정 — 상류가 경합/제외/미확정으로 남긴 사실을 하류 대체 경로로 부활시키지 않는다.
    fundingAmount: (() => {
      // v2.2.6(U-R3a): fundingDecision 도 공통 FieldDecision — blocksRefinement 단일 정의를 소비한다.
      const fundingDecision = state.fundingDecision;
      if (blocksRefinement(fundingDecision)) return null;
      return scaleFunding(resolvedValue(fundingDecision) ?? resolvedFundingAmount ?? issuanceResult.issuedAmount ?? issuanceResult.plannedAmount);
    })(),
    foreignAmount: resolvedForeignAmount,
    currency: parsedCurrency,
    exchangeRate: parsedExchangeRate,
    newShares: (() => {
      // v2.2.5(P07): 전환주식수 판정(Decision)을 우선 소비한다 — 경합·미확정·제외 상태를 하류에서
      // 다른 경로(ACODE 자동 채택·폴백)로 뒤집지 않는다.
      const shareDecision = state.conversionSharesDecision;
      if (shareDecision) {
        if (blocksRefinement(shareDecision)) return null;
        if (shareDecision.status === "resolved") return shareDecision.value;
      }
      // ACODE `STK_CNT`(전환주식수) 1순위 — 양식 칸에 값이 있으면 그것이 이 공시의 조건이다.
      const codedShares = acodeNumberFrom(acodeDocument, "STK_CNT");
      if (codedShares !== null && codedShares > 0) return codedShares;
      // 발행 조건(행사가액)이 미정인 신고서는 신주 수도 확정 전이다 — 미상환 표의 과거 회차
      // 주식수를 이 공시의 신주 수로 쓰지 않는다.
      if (conversionTermsUndetermined && !plainStockProspectus) return null;
      // 전환·행사 공시는 "이번 행사 주식수"가 이 공시의 주식수다(2026-12-01 파인엠텍 20261201900812:
      // 전환우선주 행사 1,607,818주가 요약에만 있고 구조화 `newShares`는 비어 있었다).
      const exerciseShares = (conversionExercise as { shares?: number | null } | undefined)?.shares ?? null;
      // 전환청구·행사 공시에서만 '이번 행사 주식수'가 이 공시의 주식수다. 유상증자결정 문서의
      // `전환으로 발행할 주식수`(상환전환우선주 등)는 발행 전체 조건이라 신주 수와 다르다
      // (바이오프로테크 20230418000260: 신주 1,767,868주 중 기타주식 1,537,278주만 남았다).
      const exerciseDisclosure = /전환청구|신주인수권\s*행사|교환청구/.test(documentText)
        && !/1\.\s*신주의\s*종류와\s*수/.test(documentText);
      if (exerciseDisclosure && typeof exerciseShares === "number" && Number.isFinite(exerciseShares) && exerciseShares > 0) {
        return exerciseShares;
      }
      // 교환사채는 `교환대상 … 주식수`가 이 사채의 주식수다 — 교환가액 × 주식수 = 권면총액으로 확인될 때만
      // 쓴다(휴온스글로벌 20251110000165: 64,066 × 360,158 = 23,073,882,428. 예전에는 주가 표의
      // 거래량 225,046주가 신주 수로 남았다).
      const exchangeSharesFromDoc = (() => {
        // v2.2(CE-12): 교환대상 주식수는 현재 사건 구역(과거 인용 Z90-2 제외)에서만 읽는다.
        const match = (currentDocumentText ?? documentText).match(/교환대상[\s\S]{0,200}?주식수[\s\S]{0,40}?([\d,]{3,})/);
        if (!match) return null;
        const value = Number(match[1]!.replace(/,/g, ""));
        return Number.isFinite(value) && value > 0 ? value : null;
      })();
      const exchangeSharesConsistent = exchangeSharesFromDoc !== null
        && resolvedConversionPrice !== null && resolvedConversionPrice > 0
        && resolvedFundingAmount !== null && resolvedFundingAmount >= 100_000_000
        && Math.abs(resolvedConversionPrice * exchangeSharesFromDoc - resolvedFundingAmount) / resolvedFundingAmount <= PRICE_AMOUNT_TOL;
      if (exchangeSharesConsistent) return exchangeSharesFromDoc;
      return resolvedRightsIssueShares ?? resolvedConvertibleShares
        ?? (typeof issuanceResult.issuedShares === "number" && issuanceResult.issuedShares > 0 ? issuanceResult.issuedShares : null)
        // 청약결과의 `발행예정주식수`는 확정된 발행 조건이 아니다 — 구조화 신주 수로 승격하지 않는다
        // (파이온엑스 20261118900609: 청약결과 발행예정 1,912,045주 ≠ 이 공시의 확정 신주).
        ?? (!/청약\s*결과/.test(documentText) && typeof issuanceResult.plannedShares === "number" && issuanceResult.plannedShares > 0
          ? issuanceResult.plannedShares
          : null);
    })(),
    shareCancellation: extractShareCancellation(mainDoc),
    existingShares: (existingShares !== null && existingShares >= 50000)
      ? existingShares
      : (totalListedShares !== null && totalListedShares >= 50000)
        ? totalListedShares
        : null,
    paymentDate: (() => {
      const value = paymentDateAfterCorrectionLabel(mainDoc)
        ?? tableValueAfterLabel(mainDoc, /(?:주금|대금|사채|발행)?\s*납입(?:예정)?일(?:자)?/)
        ?? (() => {
          const match = documentText.match(/(?:주금|대금|사채)?\s*납입(?:예정)?일[\s:="'>]*(\d{4}[-./]\d{2}[-./]\d{2})/);
          return match ? match[1] : null;
        })()
        ?? null;
      // 납입일 자리에 날짜가 아닌 라벨(`증권신고서 등의 자금사용 계획`)이 들어가는 오염을 막는다.
      return value && /20\d{2}\s*[년./-]\s*\d{1,2}/.test(value) ? value : null;
    })(),
    newShareAllotmentDate: onlyDateLike(tableValueAfterLabel(mainDoc, /신주배정(?:\s*예정)?기준일/)),
    pricingDate: onlyDateLike(tableValueAfterLabel(mainDoc, /(?:확정)?발행가액\s*산정(?:\s*예정)?일/))
      ?? onlyDateLike(tableValueAfterLabel(mainDoc, /발행가액\s*확정(?:\s*예정)?일/)),
    // 증자방식 칸은 `주주배정후 실권주 일반공모` 같은 짧은 라벨이어야 한다 — 일정·이력 문장이
    // 들어간 서식은 저장하지 않는다(형지I&C 20260515001566).
    issuanceMethod: (() => {
      const value = tableValueAfterLabel(mainDoc, /증자방식/) ?? tableValueAfterLabel(mainDoc, /발행\s*방식/);
      return isPlainMethodLabel(value) ? value : null;
    })(),
    priceAdjustment,
    // 2026-11-29: 신주 종류(RCPS 여부)와 안내공시 대상 증권의 발행일·종류.
    equityStockKind,
    preferredStockTerms,
    mergerAdjustment,
    mergerCompletion,
    underlyingIssue,
    // R7: 안내공시 본문 표의 미행사증권 권면총액·조정 전후 주식수.
    priceAdjustmentNotice,
    priceAdjustmentAppliedAt: extractPriceAdjustmentAppliedAt(mainDoc),
    correctionTableItems,
    lowestAdjustmentPrice: (() => {
      if (lowestAdjustmentPrice !== null && lowestAdjustmentPrice > 0) return lowestAdjustmentPrice;
      // 2026-12-07 R3 잔여: 종전 폴백 정규식은 `최저가액`(IPO 공모희망가 하단)도 매칭했다 —
      // 세 그룹이 전부 optional이라 `최저` + `가액`만으로 성립했다(블루엠텍 20231013000344:
      // 공모희망가 하단 15,000원을 최저 조정가액으로 저장 → floor > 전환가 보류).
      // 라벨 정본(`LOWEST_ADJUSTMENT_LABEL`)은 `최저 조정/전환/행사/교환 가액·한도`만 인정한다.
      const match = documentText.match(new RegExp(`(?:${LOWEST_ADJUSTMENT_LABEL.source})[\\s:="'>]*([\\d,]+)\\s*원`));
      if (match) {
        const val = Number(match[1].replace(/,/g, ""));
        const around = documentText.slice(Math.max(0, (match.index ?? 0) - 120), (match.index ?? 0) + match[0].length + 120);
        // 공모희망가·수요예측 문맥의 `최저가액`은 리픽싱 하한이 아니다.
        if (/공모\s*희망\s*가|희망\s*공모가|공모가액|수요\s*예측|공모가격/.test(around)) return null;
        return Number.isFinite(val) && val > 0 ? val : null;
      }
      return null;
    })(),
    hasPriceDeclineRefixing,
    correctionTargetTitle,
    originalDisclosureDate,
    correctionReason,
    bondRestriction,
    conversionExercise,
    issuanceResult,
    outstandingBonds,
    // 2026-12-01 인산가 20261201900876: 재매각(처분) 공시인데 본문 이력에 적힌 **과거 취득**
    // ("2026년 07월 23일 만기전 사채취득 권면금액 30억")이 이 공시의 취득으로 저장됐다.
    // 자율공시 서식은 빈 `만기전 취득 사채에 관한 사항` 템플릿을 함께 싣기 때문에 그 제목만 보고
    // 판단하면 안 된다 — 처분내역이 있고 `취득 후 권면잔액`을 밝힌 곳이 없으면 취득으로 보지 않는다.
    // v2.2.6(U-R1a): 취득·매도 값은 `resolveTreasuryBondEvent` 단일 판정을 거친 것만 쓴다(disposalOnly 특례는
    // 판정기로 흡수 — 여기서 따로 다시 판정하지 않는다). 비적용·배제 문서의 신원·값은 이미 null 이다.
    treasuryBondAcquisition,
    // v2.2.6(U-R1a): 재매각 처분내역(bondResaleTerms)은 **매도 사건이 resolved 일 때만** 매도 업무 값에 반영한다.
    // 종전에는 게이트가 닫힌 문서에도 이 스프레드가 덮어써 매도 업무 값을 만들었다(합성 재매각 대조군 실측).
    treasuryBondSale: bondResaleTerms && state.treasuryBondEvent?.sale === "resolved"
      ? {
        ...treasuryBondSale,
        ...bondResaleTerms,
        lowestAdjustmentPrice: null,
        maturityDate: treasuryBondSale.maturityDate ?? null,
        buyers: bondResaleTerms.buyers.length > 0 ? bondResaleTerms.buyers : treasuryBondSale.buyers,
      }
      : treasuryBondSale,
    corporateEntities: corporateEntityInfo,
    corporateOwners: buildCorporateOwnerLinks(corporateEntityInfo, [
      ...targetRecipients.recipientDetails.map((recipient) => recipient.name),
      ...(bondResaleTerms?.buyers.map((buyer) => buyer.name) ?? []),
    ]),
    stockPledgeRisk: (() => {
      const match = documentText.match(/(?:주식\s*담보\s*대출|질권\s*설정|주식\s*담보\s*계약)[\s\S]{0,200}?(?:반대\s*매매|담보\s*유지\s*비율\s*(\d+(?:\.\d+)?%))/i);
      if (match) {
        return match[1] ? `담보유지비율 ${match[1]} (미달 시 반대매매 리스크)` : "주식담보대출 체결 (주가 하락 시 반대매매 리스크)";
      }
      return null;
    })(),
    shareholderSubscriptionPeriod: tableValueAfterLabel(document, /구주주\s*청약(?:\s*예정)?\s*일(?:자)?/),
    publicSubscriptionPeriod: tableValueAfterLabel(document, /일반공모\s*청약(?:\s*예정)?\s*일(?:자)?/),
    subscribers: targetRecipients.subscribers,
    recipientDetails: targetRecipients.recipientDetails,
    recipientTableRejected,
    callOption: (() => {
      // 계열 F(2026-12-18): 키워드 OR 폐지 — 절 분류기 결과만 소비한다.
      // 권리 절 확인 시만 true, 명시 부정만 false, 무언급·풋만 확인 시 null.
      // v2.2(EXT-V2-03·CE-V2-01): 콜옵션 절 분류는 **현재 사건 구역**(과거 인용 Z90-2 제외)에서만 판정한다.
      const optionScopeText = currentDocumentText ?? documentText;
      const classified = classifyOptionSections(optionScopeText);
      const issuerCallOption = classified.call.text;
      if (classified.call.state !== true) {
        return classified.call.state === false
          ? { hasCallOption: false, limitRate: null, maxAmount: null, terms: null, designatedParty: null }
          : null;
      }
      // v2.2.1(J4/M04·EXT-V22-16): 한도율·최대금액·지정 당사자는 **같은 옵션 계약 절** 안에서만 읽는다.
      //  · 인수대가(`인수금액의 0.30%`)·주선수수료는 현재 사건 안에 있어도 콜옵션 한도율 자격이 없다(역할 분리).
      //  · 절 텍스트가 비면(옵션 절 없음) 현재 구역 전체로 폴백하지 않는다 — 옵션 계약 단위의 독립 근거만 쓴다.
      const callScopeText = classified.call.sectionText || "";
      if (!callScopeText) {
        return { hasCallOption: true, limitRate: null, maxAmount: null, terms: null, designatedParty: null, issuerCallOption };
      }
      const callLimitRate = matchCallOptionLimitRate(callScopeText);
      // 최대금액은 같은 옵션 절의 문장만 본다 — 괄호에 Call Option 표기가 붙은 값을 먼저, 없으면 절 안의 `최대 N원`.
      const explicitMax = callScopeText.match(/최대\s*([\d,]+)\s*원\s*\(\s*(?:Call\s*Option|콜옵션)/i)
        ?? callScopeText.match(/최대\s*([\d,]+)\s*원\s*\(\s*[^)]{0,20}(?:Call\s*Option|콜옵션)[^)]*\)/i);
      const amountMatch = explicitMax ?? callScopeText.match(/최대\s*([\d,]+)\s*원\s*\(/i);
      let maxAmount = amountMatch ? Number(amountMatch[1].replace(/,/g, "")) : null;
      const limitRateNumber = callLimitRate === null ? null : Number.parseFloat(callLimitRate);
      if (maxAmount === null && limitRateNumber !== null && Number.isFinite(limitRateNumber) && limitRateNumber > 0 && rawFundingAmount) {
        maxAmount = Math.round(rawFundingAmount * (limitRateNumber / 100));
      }
      if (maxAmount === null && limitRateNumber !== null && Number.isFinite(limitRateNumber) && limitRateNumber > 0 && bondDealKind !== null) {
        const faceTotal = numericTableValue(mainDoc, /사채의\s*권면(?:\(전자등록\))?\s*총액\s*\(원\)/);
        if (faceTotal !== null) maxAmount = Math.round(faceTotal * (limitRateNumber / 100));
      }
      let designatedParty: string | null = null;
      const partyMatch = callScopeText.match(/(?:제3자의\s*성명|매수\s*지정자|제3자\s*지정|지정하는\s*자)[^:\n]*[:：]\s*([^,.\n\r]+)/);
      if (partyMatch) {
        const rawParty = partyMatch[1].replace(/\s+/g, " ").trim();
        if (/미정|사채\s*발행\s*후|행사\s*시점/.test(rawParty)) {
          designatedParty = "미정 (발행회사 또는 지정 제3자)";
        } else if (rawParty.length < 30 && !/매도|경우|취득|행사|계약|통지/.test(rawParty)) {
          designatedParty = rawParty;
        }
      }
      if (!designatedParty) {
        if (/제3자의\s*성명[^:\n]*[:：]\s*[^.\n\r]*미정/.test(callScopeText) || /발행일\s*현재\s*미정/.test(callScopeText)) {
          designatedParty = "미정 (발행회사 또는 지정 제3자)";
        } else if (/최대주주\s*(?:및|또는)\s*특수관계인\s*(?:에게|으로|을\s*매수)/.test(callScopeText)) {
          designatedParty = "최대주주 및 특수관계인";
        }
        // 원문 근거 없는 지정자 기본값은 만들지 않는다(계열 F 지정자 날조 제거).
      }
      return {
        hasCallOption: true,
        limitRate: callLimitRate,
        maxAmount,
        terms: null,
        designatedParty,
        issuerCallOption,
      };
    })(),
    putOption: (() => {
      // P4-2(2026-12-03): 종전에는 `Put Option`이라는 낱말만 있으면 값을 읽었고, 렌더러는 이 값을
      // 아예 그리지 않았다 — 알파칩스 20261203000118 발송문에 조기상환청구권(풋옵션) 줄이 없었다.
      // 이제 (1) 실제 청구 문장이 있는지 확인하고 (2) 표의 `조기상환기일`·수익률을 읽는다.
      const classifiedPut = classifyOptionSections(currentDocumentText ?? documentText).put;
      if (classifiedPut.state === false) {
        return { hasPutOption: false, date: null, rate: null, terms: null };
      }
      if (classifiedPut.state !== true) return null;
      const section = classifiedPut.sectionText;
      const normalizeDate = (raw: string) => {
        const match = raw.match(/(20\d{2})\D+(\d{1,2})\D+(\d{1,2})/);
        return match ? `${match[1]}-${String(Number(match[2])).padStart(2, "0")}-${String(Number(match[3])).padStart(2, "0")}` : null;
      };
      // 표의 `조기상환기일` 열 — 첫 행(1차)의 날짜가 첫 청구 행사일이다.
      const tableDate = (() => {
        let seenHeader = false;
        for (const row of mainDoc.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
          const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
            .map((cell) => stripMarkup(cell[1]).replace(/\s+/g, ""));
          if (!seenHeader) {
            seenHeader = cells.some((cell) => /^조기상환기일$/.test(cell));
            continue;
          }
          if (!/^\d+차$/.test(cells[0] ?? "")) continue;
          // 머리글의 `조기상환 청구기간`은 FROM/TO 두 열로 갈라져 있어 데이터 행의 열 위치가 밀린다.
          // 수익률(%) 바로 **앞의 날짜**가 조기상환기일이다(알파칩스: 1차 2028-12-11).
          const rateIndex = cells.findIndex((cell) => /%$/.test(cell));
          const before = rateIndex > 0 ? cells.slice(0, rateIndex) : cells;
          for (let i = before.length - 1; i >= 0; i -= 1) {
            const value = normalizeDate(before[i] ?? "");
            if (value) return value;
          }
        }
        return null;
      })();
      const cycleMatch = section.match(/매\s*(\d+)\s*개월/);
      const rateMatch = section.match(/조기상환\s*수익률[^%\d]{0,20}?(?:연\s*)?(\d+(?:\.\d+)?)\s*%/);
      return {
        hasPutOption: true,
        date: tableDate
          ?? normalizeDate(section.match(/발행일로부터\s*\d+\s*(?:년|개월)[\s\S]{0,40}?(\(\s*20\d{2}[^)]{0,20}\))/)?.[1] ?? "")
          ?? null,
        rate: rateMatch ? `연 ${rateMatch[1]}%` : null,
        terms: cycleMatch ? `매 ${cycleMatch[1]}개월` : null,
      };
    })(),
    refixing: (() => {
      if (hasPriceDeclineRefixing === false) {
        return null;
      }
      if (/리픽싱\s*조항이\s*없|조정\s*조항이\s*없|조정은\s*없는|조정이\s*없는|조정\s*사유\s*없음/i.test(documentText)) {
        return null;
      }
      const hasUpward = /시가\s*상승에\s*따른\s*조정|시가\s*상승시\s*상향|시가\s*상승\s*시\s*상향|시가산정액이[^\n.]*높은\s*경우[^\n.]*새로운\s*(?:전환|교환|행사)?가액|산정한\s*(?:시가산정액|가액)이[^\n.]*높은\s*경우[^\n.]*새로운\s*(?:전환|교환|행사)?가액|상향\s*(?:조정|리픽싱)/i.test(documentText);
      const floorMatch = documentText.match(/(?:최저\s*조정\s*(?:가액|한도)|조정가액의\s*최저한도|리픽싱\s*최저한도)[^%]{0,100}?(\d+(?:\.\d+)?%)/i);
      if (!floorMatch && !hasUpward && !/시가\s*하락에?\s*따른|리픽싱/.test(documentText)) {
        return null;
      }
      return {
        floorRate: floorMatch ? floorMatch[1] : null,
        hasUpwardAdjustment: hasUpward,
        terms: null,
      };
    })(),
    // 2026-12-06: 종전에는 `발행 철회|발행 취소`가 문서 앞 3,000자에 있으면 철회로 봤다. 그 규칙이
    // ELB 조건문의 표준 조항 `발행취소에 관한 사항`(청약 미달 시 발행을 취소할 수 있다)을 철회 사건으로
    // 읽어 대신증권 20261204000585를 `전격 철회`로 오탐 발송했다. 이제 **철회 동작 문장·철회사유 라벨**만
    // 인정하고, 제목에 철회가 있는 서식은 문서 머리(300자)에서 가른다(모바일어플라이언스 20261027900394).
    // v2.2.1(J5/M05): 철회 판정·사유·대상은 **현재 사건 구역**에서만 읽는다 — 과거 인용 구역의 철회 문구가
    // 현재 사건을 철회로 뒤집거나 사유를 만들지 않는다. isWithdrawal 과 withdrawalReason 은 같은 구역에서 생성된다.
    // v2.2.1(J5): 제목 판정도 현재 사건 구역 머리에서 한다 — 문서 앞 300자에 들어온 과거 인용의 `철회` 문구로
    // 현재 사건이 철회로 뒤집히지 않는다.
    isWithdrawal: isWithdrawalTitle((currentDocumentText ?? documentText).slice(0, 300)) || isWithdrawalStatement(currentDocumentText ?? documentText),
    /**
     * P2-4: 철회 대상 — 규모·주식수·배정대상자·철회일·당초 결의일.
     * 셀피글로벌 20261130901120·판타지오 20261123900529는 철회사유 한 줄만 나갔다.
     */
    withdrawalTarget: (() => {
      // 철회 **사건**일 때만 대상 금액·주식수를 읽는다. 조건부 `발행취소에 관한 사항` 같은
      // 문구만으로는 읽지 않는다(2026-12-06 대신증권 20261204000585 — 발행금액 161억이 철회 대상으로 저장됐다).
      if (!isWithdrawalTitle((currentDocumentText ?? documentText).slice(0, 300)) && !isWithdrawalStatement(currentDocumentText ?? documentText)) return null;
      const amountRaw = (currentDocumentText ?? documentText).match(/(?:발행|모집|공모)\s*(?:총액|금액)\s*(?:\(?\s*원\s*\)?)?[\s|:：]*([\d,]{6,})\s*원?/)?.[1]
        ?? (currentDocumentText ?? documentText).match(/(?:발행\s*예정\s*금액|발행예정금액|조달\s*금액)\s*(?:\(?\s*원\s*\)?)?[\s|:：]*([\d,]{6,})\s*원?/)?.[1];
      const sharesRaw = (currentDocumentText ?? documentText).match(/(?:모집|발행|배정)\s*주식수\s*\(?\s*주\s*\)?[\s|:：]*([\d,]{3,})/)?.[1]
        ?? (currentDocumentText ?? documentText).match(/보통주식\s*(?:\(주\))?[\s|:：]*([\d,]{3,})\s*주/)?.[1]
        ?? (currentDocumentText ?? documentText).match(/보통주식\s*\(주\)[\s|:：]*([\d,]{3,})/)?.[1];
      const recipient = (currentDocumentText ?? documentText).match(/(?:배정|모집)\s*대상자(?:명)?[\s|:：]*\n?\s*([^\n|]{2,60})/)?.[1]?.trim() ?? null;
      const dateOf = (raw: string | undefined): string | null => {
        if (!raw) return null;
        const compact = compactDateValue(raw);
        return compact ? `${compact.slice(0, 4)}-${compact.slice(4, 6)}-${compact.slice(6, 8)}` : null;
      };
      const withdrawalDate = dateOf((currentDocumentText ?? documentText).match(/철회\s*일(?:자)?\s*[\s|:：]*(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1]);
      const decisionDate = dateOf((currentDocumentText ?? documentText).match(/(?:이사회\s*결의일|결의일)\s*[\s|:：]*(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2})/)?.[1]);
      if (!amountRaw && !sharesRaw && !recipient && !withdrawalDate) return null;
      return {
        amount: amountRaw ? Number(amountRaw.replace(/,/g, "")) : null,
        shares: sharesRaw ? Number(sharesRaw.replace(/,/g, "")) : null,
        recipient: recipient && !/^-$/.test(recipient) ? recipient : null,
        decisionDate,
        withdrawalDate,
      };
    })(),
    withdrawalReason: (() => {
      // v2.2(V2-E05): 철회 사건이 아닌데 `철회·취소 사유` 문구(과태료·행정처분·소송 문맥)를 철회사유로 저장하지 않는다.
      if (!isWithdrawalTitle((currentDocumentText ?? documentText).slice(0, 300)) && !isWithdrawalStatement(currentDocumentText ?? documentText)) return null;
      // v2.2.1(J5/M05): 사유 추출도 현재 사건 구역에서만 — 과거 인용의 `철회 사유 : …` 는 현재 사건 사유가 아니다.
      const withdrawalText = currentDocumentText ?? documentText;
      if (!withdrawalText) return null;
      // P2-4(2026-12-03): 판타지오 20261123900529은 철회사유가 1)2)3) 세 항인데 1)만 저장됐다.
      // 줄 경계에서 `|`를 만나면 멈추던 종전 패턴 대신, 다음 절 라벨 전까지 통째로 읽는다.
      // 라벨의 앞뒤 서식에 기대지 않고, 라벨 위치부터 다음 절 라벨 전까지를 통째로 읽는다.
      // (판타지오 20261123900529: `5) 최초이사회결의일: 2026년 7월 6일 3. 철회사유` + 1)2)3) 세 항)
      const labelMatch = withdrawalText.match(/(?:철회|취소)\s*사유/);
      const multi = (() => {
        if (!labelMatch || labelMatch.index === undefined) return null;
        const from = labelMatch.index + labelMatch[0].length;
        const tail = withdrawalText.slice(from, from + 1_500);
        const stop = tail.search(/\|?\s*\d+\.\s*(?:결정\(발생\)일자|결정일자|기타\s*투자판단)|기타\s*투자판단|※\s*관련\s*공시/);
        return [stop >= 0 ? tail.slice(0, stop) : tail];
      })();
      if (multi) {
        const text = (multi[0] ?? "")
          .replace(/\|/g, " · ")
          .replace(/\n\s*/g, " ")
          .replace(/\s{2,}/g, " ")
          .trim();
        if (text && !text.startsWith("url(") && !/background-image/.test(text)) return text;
      }
      const m1 = withdrawalText.match(/(?:^|\n)\s*(?:\d+\.\s*)?(?:철회|취소)\s*사유[\s:：]*\n\s*[-·•]?\s*([^\n|]+(?:\n\s*[-·•]?[^\n|]+)*)/);
      if (m1) {
        let text = m1[1].replace(/\n\s*/g, " ").trim();
        text = text.split(/(?:\d+\.\s*)?결정\(발생\)일자|기타\s*투자판단|관련\s*공시/)[0].trim();
        text = text.replace(/\s*\d+\.\s*$/, "").trim();
        if (text && !text.startsWith("url(") && !text.includes("background-image")) {
          return text;
        }
      }
      const m2 = withdrawalText.match(/(?:철회|취소)\s*사유[\s:：]+([^\n\r]+)/);
      if (m2) {
        const text = m2[1].trim();
        if (text && !text.startsWith("url(") && !text.includes("background-image")) {
          return text;
        }
      }
      // P2(2026-12-04): 라벨이 `철회사유`가 아니라 `3. 사유`인 서식(모바일어플라이언스 20261027900394).
      // 철회내용 번호 목록 뒤의 사유 절만 읽고, 다음 번호 절(기타 투자판단)에서 멈춘다.
      const genericReason = withdrawalText.match(/(?:^|[|\n])\s*\d*\.?\s*사유\s*[|\n:：]?\s*([\s\S]{10,800}?)(?=\s*\|\s*\d+\.\s|\n\s*\d+\.\s*|\s*\|\s*4\.\s*기타|$)/);
      if (genericReason) {
        const text = genericReason[1]
          .replace(/\|/g, " ")
          .replace(/\s+/g, " ")
          .trim();
        if (text.length >= 10 && !text.startsWith("url(") && !/background-image/.test(text)) return text;
      }
      return null;
    })(),
    newShareListingDate: (() => {
      // 1순위 — DART XML 정본 `AUNIT="LST_PLN_DT"`(신주 상장예정일). 기재정정이면 마지막 값이 정정 후다.
      const coded = codedDateValue(mainDoc, "LST_PLN_DT") ?? codedDateValue(document, "LST_PLN_DT");
      if (coded) return coded;
      // 2순위 — 정정사항 표의 `신주의 상장 예정일` 행(정정 후). 정정 후가 `-`·`(추후 확정)`이면 없다.
      const corrected = correctionListedDate(correctionTableItems);
      if (corrected !== undefined) return corrected;
      // 3순위 — 본문 표·문장. 다음 칸이 `-`면 교부예정일로 대신하지 않고 비운다.
      const body = bodyListingDate(mainDoc, documentText);
      if (body.date !== undefined) return body.date;
      // 4순위 — 전환·행사 공시의 행사 표 상장일(R3: 날짜로 읽힐 때만).
      const exerciseDate = parseDateCell(conversionExercise?.listingDate ?? null);
      if (exerciseDate) return exerciseDate;
      return null;
    })(),
    // v2.2.5(P07): 전환가액 판정(Decision) 우선 소비 — conflict·undetermined·excluded 는 null(사유는 내부 판정에 보존).
    conversionPrice: (() => {
      const priceDecision = state.conversionPriceDecision;
      if (priceDecision) return resolvedValue(priceDecision);
      return resolvedConversionPrice;
    })(),
    exchangeTarget: (() => {
      const mKind = document.match(/>\s*교환대상\s*<[\s\S]*?종류\s*<[\s\S]*?<(?:TD|TH|TE|TU)[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/i);
      const mShares = document.match(/>\s*교환대상\s*<[\s\S]*?주식수\s*<[\s\S]*?<(?:TD|TH|TE|TU)[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/i);
      const kind = mKind ? stripMarkup(mKind[1]).trim() : null;
      const shares = mShares ? Number(stripMarkup(mShares[1]).replace(/[^\d]/g, "")) : null;
      if (kind && kind !== "-") {
        return shares && Number.isFinite(shares) ? `${kind} ${shares.toLocaleString("ko-KR")}주` : kind;
      }
      return null;
    })(),
    subsidiaryContext: (() => {
      const mDetailed = documentText.match(/(?:상기\s*내용은\s*)?(?:자회사|종속회사)\s*인\s*([가-힣A-Za-z0-9()㈜]+)\s*의\s*주요경영사항(?:임|\s*신고)?\s*\(([^)]+)\)/);
      if (mDetailed) {
        return `자회사 ${mDetailed[1].trim()}의 주요경영사항 (${mDetailed[2].trim()})`;
      }
      const mSimple = documentText.match(/(?:상기\s*내용은\s*)?(?:자회사|종속회사)\s*인\s*([가-힣A-Za-z0-9()㈜]+)\s*의\s*주요경영사항/);
      if (mSimple && mSimple[1].length <= 24 && !/[.다]\s*$/.test(mSimple[1])) {
        return `자회사 ${mSimple[1].trim()}의 주요경영사항`;
      }
      // P2-7(P3-9): `자회사 키움증권(주)의 경우 … 영향을 미칩니다.의 주요경영사항`처럼
      // 문장 전체를 법인명으로 잡은 경우 — 첫 법인명만 꺼내 쓴다(다우기술 20261127001813).
      const leadingName = documentText.match(/(?:자회사|종속회사)\s*인\s*((?:㈜|\(주\))?[가-힣A-Za-z0-9]{2,16}(?:\(주\)|㈜)?)/);
      if (leadingName) {
        const cleanName = leadingName[1].trim().replace(/의$/, "");
        return `자회사 ${cleanName}의 주요경영사항`;
      }
      const m1 = document.match(/(?:자회사|종속회사)\s*인\s*<[^>]*>\s*<span[^>]*>([^<]+)<\/span>[\s\S]*?(?:의\s*주요경영사항|주요경영사항)/i);
      if (m1) {
        const name = stripMarkup(m1[1]).replace(/[\r\n\t]+/g, "").trim();
        if (name && name !== "-") {
          return `자회사 ${name}의 주요경영사항`;
        }
      }
      return null;
    })(),
    couponRate: (() => {
      // ACODE `PRFT_RATE`(표면이자율) 1순위.
      const codedCoupon = codedValue(acodeDocument, "PRFT_RATE")?.replace(/[^\d.%]/g, "");
      if (codedCoupon && codedCoupon !== "-" && /^\d+(?:\.\d+)?%?$/.test(codedCoupon)) {
        return codedCoupon.includes("%") ? codedCoupon : `${codedCoupon}%`;
      }
      const val = tableValueAfterLabel(mainDoc, /표면이자율|표면이율/);
      if (val && val !== "-") {
        const m = val.match(/표면\s*(?:이자|이)?율\s*(?:\(%\))?\s*[:\s]*(\d+(?:\.\d+)?)/)
          ?? val.match(/(\d+(?:\.\d+)?)\s*%/);
        if (m) return `${m[1]}%`;
        if (/^\d+(?:\.\d+)?$/.test(val.trim())) return `${val.trim()}%`;
      }
      const match = documentText.match(/(?:표면이[자]?율)[\s:="'>]*(\d+(?:\.\d+)?)\s*%/);
      if (match) return `${match[1]}%`;
      if (/표면\s*(?:이자|이)?율이?\s*0(?:\.0)?%/i.test(documentText)) return "0.0%";
      // 2026-12-06: 차입금·대출 공시는 `표면이자율` 대신 `금리`·`이자율` 라벨로 약정 금리를 적는다.
      // 차입 문서에서만 읽는다 — 다른 서식의 재무 주석 금리(과거 차입 평균금리 등)를 발행 조건으로 쓰지 않는다.
      if (/(?:자금\s*차입|차입금\s*결정|차입결정|대출\s*결정)/.test(mainDoc.slice(0, 3_000))) {
        // `만기이자율` 칸을 약정 금리로 오인하지 않도록 라벨을 앵커로 고정한다.
        const borrowingVal = tableValueAfterLabel(mainDoc, /^(?:약정\s*)?(?:차입\s*|대출\s*)?금리(?:\s*\(%\))?$|^이자율(?:\s*\(%\))?$/);
        if (borrowingVal && borrowingVal !== "-") {
          const borrowingMatch = borrowingVal.match(/(\d+(?:\.\d+)?)\s*%/);
          if (borrowingMatch) return `${borrowingMatch[1]}%`;
          if (/^\d+(?:\.\d+)?$/.test(borrowingVal.trim())) return `${borrowingVal.trim()}%`;
        }
      }
      return val === "-" ? "0.0%" : null;
    })(),
    maturityRate: (() => {
      const codedMaturity = codedValue(acodeDocument, "LST_RTN_RT")?.replace(/[^\d.%]/g, "");
      if (codedMaturity && codedMaturity !== "-" && /^\d+(?:\.\d+)?%?$/.test(codedMaturity)) {
        return codedMaturity.includes("%") ? codedMaturity : `${codedMaturity}%`;
      }
      const val = tableValueAfterLabel(mainDoc, /만기이자율|만기이율/);
      if (val) {
        const m = val.match(/만기\s*(?:이자|이)?율\s*(?:\(%\))?\s*[:\s]*(\d+(?:\.\d+)?)/)
          ?? val.match(/(\d+(?:\.\d+)?)\s*%/);
        if (m) return `${m[1]}%`;
        if (/^\d+(?:\.\d+)?$/.test(val.trim())) return `${val.trim()}%`;
      }
      const match = documentText.match(/(?:만기이[자]?율)[\s:="'>]*(\d+(?:\.\d+)?)\s*%/);
      return match ? `${match[1]}%` : null;
    })(),
    maturityDate: isEquityProspectus
      ? null
      : (maturityDateAfterCorrectionLabel(mainDoc)
        ?? (() => {
          const val = tableValueAfterLabel(mainDoc, /사채만기일/);
          return val && isDateOnlyCell(val) && !/정정|사유|연기|내용|추가/.test(val) ? val : null;
        })()),
    conversionPeriod: (() => {
      const matchBoth = documentText.match(/(?:전환청구기간|권리행사기간|교환청구기간)[\s\S]{0,600}?시작일[\s\S]{0,150}?(\d{4}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일|\d{4}[-./]\d{1,2}[-./]\d{1,2})[\s\S]{0,300}?종료일[\s\S]{0,150}?(\d{4}\s*년\s*\d{1,2}\s*월\s*\d{1,2}\s*일|\d{4}[-./]\d{1,2}[-./]\d{1,2})/);
      if (matchBoth) {
        return `${matchBoth[1].trim()} ~ ${matchBoth[2].trim()}`;
      }
      const cells = tableCellsAfterLabel(mainDoc, /전환청구기간|권리행사기간|교환청구기간/);
      const dateCells = cells.map((c) => c.trim()).filter((c) => /20\d{2}\s*[-./년]\s*\d{1,2}/.test(c));
      if (dateCells.length >= 2) {
        return `${dateCells[0]} ~ ${dateCells[1]}`;
      }
      if (dateCells.length === 1 && (dateCells[0].includes("~") || dateCells[0].includes("-"))) {
        return dateCells[0];
      }
      const startIdx = cells.findIndex((c) => /시작일/.test(c));
      const endIdx = cells.findIndex((c) => /종료일/.test(c));
      if (startIdx >= 0 && endIdx >= 0 && cells[startIdx + 1] && cells[endIdx + 1]) {
        const s = cells[startIdx + 1].trim();
        const e = cells[endIdx + 1].trim();
        if (/\d{4}/.test(s) && /\d{4}/.test(e)) {
          return `${s} ~ ${e}`;
        }
      }
      const match = documentText.match(/(?:전환청구기간|권리행사기간|교환청구기간)[\s\S]{0,500}?(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2}(?:\s*일)?)[\s\S]{0,100}?(?:~|-|부터|까지)[\s\S]{0,100}?(20\d{2}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2}(?:\s*일)?)/);
      if (match) {
        return `${match[1].trim()} ~ ${match[2].trim()}`;
      }
      const raw = tableValueAfterLabel(mainDoc, /전환청구기간|권리행사기간|교환청구기간/);
      if (raw && /\d{4}/.test(raw)) {
        return raw.trim();
      }
      return null;
    })(),
    useOfFundsItems: (() => {
      const fundsOptions = {
        fundingAmount: resolvedFundingAmount,
        documentMultiplier: hasBorrowingDocumentStructure ? documentMoneyMultiplier(documentText) : 1,
      };
      const primarySource = coverSaysProspectus ? document : mainDoc;
      const primary = extractUseOfFundsItems(primarySource, fundsOptions);
      // 표를 모두 더해 조달금액을 2% 넘게 벗어나면, 조달금액과 1% 안에서 맞는 단일 표를 먼저 본다.
      if (resolvedFundingAmount !== null && resolvedFundingAmount > 0 && primary.length > 0) {
        const primarySumCheck = primary.reduce((total, item) => total + item.amount, 0);
        if (primarySumCheck > 0 && Math.abs(primarySumCheck - resolvedFundingAmount) / resolvedFundingAmount > FUNDS_TABLE_MATCH_TOL) {
          const closest = closestFundsTableItems(primarySource, resolvedFundingAmount);
          if (closest.length > 0) return closest;
        }
      }
      if (resolvedFundingAmount === null || resolvedFundingAmount <= 0 || primarySource === document) return primary;
      const primarySum = primary.reduce((total, item) => total + item.amount, 0);
      if (primarySum > 0 && Math.abs(primarySum - resolvedFundingAmount) / resolvedFundingAmount <= FUNDS_TABLE_MATCH_TOL) return primary;
      // 본문 절단(정정 신고 본문만 남기기)으로 `자금의 사용목적` 표가 잘렸을 수 있다 — 전문에서
      // 읽은 값이 조달금액에 더 가까우면 그쪽을 쓴다(아톤 20251120000549: 5,200,000,000 vs 5,000,002,830).
      const full = extractUseOfFundsItems(document, fundsOptions);
      if (full.length === 0) return primary;
      const fullSum = full.reduce((total, item) => total + item.amount, 0);
      const picked = Math.abs(fullSum - resolvedFundingAmount) < Math.abs(primarySum - resolvedFundingAmount) ? full : primary;
      const pickedSum = picked.reduce((total, item) => total + item.amount, 0);
      if (pickedSum > 0 && Math.abs(pickedSum - resolvedFundingAmount) / resolvedFundingAmount > FUNDS_TABLE_MATCH_TOL) {
        const closest = closestFundsTableItems(primarySource, resolvedFundingAmount);
        if (closest.length > 0) return closest;
        const closestFull = primarySource === document ? [] : closestFundsTableItems(document, resolvedFundingAmount);
        if (closestFull.length > 0) return closestFull;
      }
      return picked;
    })(),
    // 이 사채가 전환권을 가졌는지 — `아니오`면 본문에 인용된 과거 전환가액·신주수를 이 공시 값으로 쓰지 않는다.
    convertibleBondRights: extractConvertibleBondRights(document),
    // 다회차 문서용: 회차별 자금사용 내역(정정 전/후 중 마지막 블록) — 합계 검산 근거.
    useOfFundsTranches: (() => {
      // 주식만 모집하는 지분증권 신고서에는 이 문서의 **사채 회차**가 없다 — 미상환 사채 표의 행을
      // 회차 블록으로 읽지 않는다(메디콕스 20210310001120: 제12·15·16회 전환사채가 자금 블록으로 잡혔다).
      if (plainStockProspectus) return [];
      const tranches = extractUseOfFundsTranches(coverSaysProspectus ? document : mainDoc, {
        documentMultiplier: hasBorrowingDocumentStructure ? documentMoneyMultiplier(documentText) : 1,
      });
      if (!coverSaysProspectus || tranches.length < 2) return tranches;
      // 본문이 재인용한 **다른 회차 사채**의 자금 블록은 이 문서의 발행 회차가 아니다 —
      // 남기면 회차별 자금사용 합계가 조달총액을 넘는다(유니켐 20251002000458: 제41회 300억 + 제40회 61.2억).
      const ownRound = roundNumber && /\d+/.test(roundNumber) ? roundNumber.match(/\d+/)?.[0] ?? null : null;
      if (!ownRound) return tranches;
      const scoped = tranches.filter((tranche) => {
        const digits = String(tranche.round ?? "").match(/^(\d+)/)?.[1] ?? null;
        return digits === null || digits === ownRound;
      });
      return scoped.length > 0 ? scoped : tranches;
    })(),
    borrowingTerms: (() => {
      // 차입금 유형 공시가 아니면 차입 조건 객체를 만들지 않는다.
      // 사채·유상증자 문서의 `종목|차입처|차입금액|차입일|만기일|이자율` 대차거래 표 머리글을
      // 값으로 읽어 저장 데이터를 오염시키던 경로를 막는다(2026-11-20 원천차단 1번).
      if (!hasBorrowingDocumentStructure) return null;
      const eq = numericTableValue(document, /자기자본\s*대비(?:\s*차입\s*비율)?\s*\(?%?\)?/)
        ?? (documentText.match(/자기자본\s*대비[^\d%]{0,20}(\d+(?:\.\d+)?)\s*%/)?.[1] ? Number(documentText.match(/자기자본\s*대비[^\d%]{0,20}(\d+(?:\.\d+)?)\s*%/)?.[1]) : null);
      const equity = numericTableValue(document, /자기자본\s*(?:\(원\))?$/)
        ?? (documentText.match(/자기자본\s*(?:\(원\))?[\s:="'>]*([\d,]+)\s*원?/)?.[1] ? Number(documentText.match(/자기자본\s*(?:\(원\))?[\s:="'>]*([\d,]+)\s*원?/)?.[1].replace(/,/g, "")) : null);
      const as = numericTableValue(document, /자산\s*(?:총계)?\s*대비(?:\s*차입\s*비율)?\s*\(?%?\)?/)
        ?? (documentText.match(/자산\s*(?:총계)?\s*대비[^\d%]{0,20}(\d+(?:\.\d+)?)\s*%/)?.[1] ? Number(documentText.match(/자산\s*(?:총계)?\s*대비[^\d%]{0,20}(\d+(?:\.\d+)?)\s*%/)?.[1]) : null);
      const isExt = /만기도래|만기\s*연장|차환|기존\s*차입금\s*연장|연장건|기한\s*연장/.test(documentText);
      const borrowingPurpose = tableValueAfterLabel(document, /차입\s*목적/)
        ?? (isExt ? "만기 도래에 따른 연장" : null);
      const borrowingType = tableValueAfterLabel(document, /차입\s*형태/);
      const lender = tableValueAfterLabel(document, /차입처(?:\s*명칭)?/)
        ?? tableValueAfterLabel(document, /대출기관/)
        ?? (() => {
          const match = documentText.match(/차입처[\s:="'>]*([^\n,.<>]{2,30})/);
          return match && !/금융기관|차입금액|자기자본|상세/.test(match[1]) ? match[1].trim() : null;
        })();
      const decisionDate = tableValueAfterLabel(document, /차입\s*(?:결정)?일/)
        ?? tableValueAfterLabel(document, /이사회\s*결의일(?:\(결정일\))?/)
        ?? (() => {
          const match = documentText.match(/(?:차입결정일|이사회결의일)[\s:="'>]*(\d{4}[-./]\d{2}[-./]\d{2})/);
          return match ? match[1] : null;
        })();

      let totalBorrowingBefore = numericTableValue(document, /차입\s*전\s*(?:총)?\s*단기차입금\s*(?:총액)?/)
        ?? numericTableValue(document, /차입\s*전\s*단기차입금/);
      let totalBorrowingAfter = numericTableValue(document, /차입\s*후\s*(?:총)?\s*단기차입금\s*(?:총액)?/)
        ?? numericTableValue(document, /차입\s*후\s*단기차입금/);

      if (totalBorrowingBefore === null || totalBorrowingAfter === null) {
        for (const row of document.matchAll(/<TR\b[^>]*>([\s\S]*?)<\/TR>/gi)) {
          const cells = [...row[1].matchAll(/<(?:TD|TH|TE|TU)\b[^>]*>([\s\S]*?)<\/(?:TD|TH|TE|TU)>/gi)]
            .map((cell) => stripMarkup(cell[1]));
          if (cells.some((c) => /차입전|차입후/.test(c))) continue;
          if (cells.some((c) => /단기차입금\s*합계|단기차입금\s*총액|차입금\s*합계/.test(c))) {
            const numbers = cells.slice(1)
              .map((c) => strictNumericCell(c))
              .filter((n): n is number => n !== null);
            if (numbers.length >= 2) {
              totalBorrowingBefore = numbers[0];
              totalBorrowingAfter = numbers[1];
              break;
            } else if (numbers.length === 1 && totalBorrowingAfter === null) {
              totalBorrowingAfter = numbers[0];
              break;
            }
          }
        }
      }

      return (eq !== null || as !== null || isExt || lender !== null || totalBorrowingAfter !== null || borrowingPurpose !== null || borrowingType !== null)
        ? {
            isExtension: isExt,
            borrowingPurpose,
            borrowingType,
            equity: scaleDocumentMoney(equity),
            equityRatio: eq,
            assetRatio: as,
            lender,
            decisionDate,
            totalBorrowingBefore: scaleDocumentMoney(totalBorrowingBefore),
            totalBorrowingAfter: scaleDocumentMoney(totalBorrowingAfter),
          }
        : null;
    })(),
  };
  if (issuePriceConflictHold) markIssuePriceConflictHold(structured);
  return structured;

}
