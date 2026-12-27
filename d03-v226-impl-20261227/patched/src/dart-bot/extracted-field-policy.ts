/**
 * `extracted` 필드 병합 정책 SSOT (2026-12-06 P1-3, ROOT-PROBLEMS R4).
 *
 * 왜 필요한가 — `applyStructuredFields`가 같은 개념을 다섯 가지 모양으로 병합해 왔다.
 *   `if (source.x)` / `if (source.x !== null)` / `if (source.x !== undefined)` /
 *   `if (source.x && !extracted.x)` / `if (source.x !== null && extracted.x === null)`
 * 모양이 다르면 "원문에 없음"과 "게이트가 지움"과 "새로 읽음"이 같은 null로 섞여, 한쪽을
 * 고친 패치가 다른 쪽 결함을 만들었다(56e0336 ↔ 7a6ca23).
 *
 * 원칙 —
 *   · 필드마다 정책을 **한 번** 정하고 이 표에 적는다. 표는 `keyof ExtractedDisclosure` 전수라
 *     새 필드를 추가하고 분류를 빠뜨리면 **컴파일이 막힌다**.
 *   · 병합은 `mergeExtractedField()` 하나만 쓴다. 규칙이 표에 있으므로 호출부에 다섯 모양이
 *     다시 생길 수 없다. 표 정책으로 표현할 수 없는 다중 필드 부수효과(부분 병합·파생값)만
 *     `"composite"`로 표시하고 `applyStructuredFields`의 전용 블록이 맡는다.
 *   · `onReplace`는 replace(교체) 재파싱이 이 필드를 저장값에서 물려받는지다
 *     (종전 `REPLACE_FIELD_CLASS`). `restore`는 원문을 일부 못 읽었을 때 옛 값으로 되살릴 수
 *     있는지다(종전 `DOCUMENT_DERIVED_SCALARS`·`_ARRAYS`·`_OBJECTS`). `guarded`는 게이트·파서
 *     가드가 **일부러 지우는** 필드다(종전 `GUARD_CLEARED_SCALARS`·`_ARRAYS`·`_OBJECT_FIELDS`).
 *     세 분류표를 이 한 표로 합쳐, 새 필드·새 게이트가 생길 때 등록할 곳을 하나로 만든다.
 */
import type { ExtractedDisclosure } from "./types";

/**
 * 구조화 값(`FetchedReportDocument["structured"]`)을 저장값에 병합하는 규칙.
 *
 * - `parser-wins`            : 값이 정의돼 있으면 그대로 덮는다(null도 덮는다).
 * - `parser-wins-if-defined` : undefined만 "없음"으로 보고, null은 "확인된 없음"으로 덮는다.
 * - `parser-wins-if-present` : null/undefined가 아닐 때만 덮는다(0·false도 값이다).
 * - `parser-wins-if-truthy`  : truthy일 때만 덮는다(빈 문자열·0은 "없음").
 * - `only-if-empty-if-present` : 저장값이 비어 있을 때만, 새 값이 present일 때 채운다.
 * - `only-if-empty-if-truthy`  : 저장값이 비어 있을 때만, 새 값이 truthy일 때 채운다.
 * - `only-if-empty-array`    : 저장값 배열이 비어 있을 때만, 새 배열이 비어 있지 않을 때 채운다.
 * - `composite`              : 표 하나로 표현할 수 없는 병합 — `applyStructuredFields`의 전용 블록.
 * - `preserve`               : 구조화 값에서 이 필드로 병합하지 않는다(저장 시점 계산·시장값).
 */
export type MergePolicy =
  | "parser-wins"
  | "parser-wins-if-defined"
  | "parser-wins-if-present"
  | "parser-wins-if-truthy"
  | "only-if-empty-if-present"
  | "only-if-empty-if-truthy"
  | "only-if-empty-array"
  | "composite"
  | "preserve";

/** replace 재파싱에서 저장값을 물려받는가 — `document`면 원문에서 다시 만든다. */
export type ReplaceScope = "document" | "preserved";

/** 원문 일부를 못 읽었을 때 옛 값으로 되살릴 수 있는 값의 모양. */
export type RestoreKind = "scalar" | "array" | "object";

export type ExtractedFieldPolicy = {
  readonly merge: MergePolicy;
  readonly onReplace: ReplaceScope;
  readonly restore?: RestoreKind;
  /** 게이트·파서 가드가 일부러 지우는 필드 — 원문을 읽은 재파싱에서 옛 값을 되살리지 않는다. */
  readonly guarded?: true;
  /** 객체 병합에서 가드가 지우는 하위 필드(종전 `GUARD_CLEARED_OBJECT_FIELDS`). */
  readonly guardedChildren?: readonly string[];
};

/**
 * 필드별 병합 정책 표.
 *
 * 각 줄의 주석은 "왜 이 정책인가"다. 정책을 바꾸면 저장값이 바뀌므로, 바꾸는 사람이
 * 근거를 여기 남긴다.
 */
export const EXTRACTED_FIELD_POLICY: Record<keyof ExtractedDisclosure, ExtractedFieldPolicy> = {
  /* ── 행 메타데이터·시장값 — 원문에서 만들 수 없다. replace·증분 모두 보존한다. ── */
  category: { merge: "preserve", onReplace: "preserved" },
  receiptNo: { merge: "preserve", onReplace: "preserved" },
  corpName: { merge: "preserve", onReplace: "preserved" },
  stockCode: { merge: "preserve", onReplace: "preserved" },
  receiptTime: { merge: "preserve", onReplace: "preserved" },
  currentPrice: { merge: "preserve", onReplace: "preserved" },
  currentPriceSource: { merge: "preserve", onReplace: "preserved" },
  currentPriceAsOf: { merge: "preserve", onReplace: "preserved" },
  originalDisclosurePrice: { merge: "preserve", onReplace: "preserved" },
  // 출처 태그(2026-12-07 P1-1)는 파싱할 때마다 새로 붙는다 — 교체 재파싱은 새 태그를 채택하고,
  // 증분 저장은 이전 태그를 들고 있되 `pruneFieldSources`가 빈 필드의 태그를 지운다.
  fieldSources: { merge: "preserve", onReplace: "document" },
  // 발행주식총수는 원문에 없을 때 시장(상장주식수)에서 채운 값이 남아 있다 — 원문 파생이 아니므로
  // replace에서도 보존한다(파인디앤씨 20260915900475: 교체 때 잃고 희석률이 사라졌다).
  existingShares: { merge: "parser-wins-if-present", onReplace: "preserved" },

  /* ── 문자열 라벨 — 빈 문자열은 "없음"으로 본다(종전 `if (source.x)`). ── */
  correctionReason: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar", guarded: true },
  originalDisclosureDate: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  bondRestriction: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  issueRound: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar", guarded: true },
  exactIssuanceName: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  bondListingDate: { merge: "parser-wins-if-truthy", onReplace: "document" },
  paymentDate: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  // E3 D-013 타법인 처분 3필드: 게이트 밖 서식은 undefined(저장값 유지),
  // 게이트 안 null은 "확인된 없음"이라 덮는다 — `-`로 정정된 행의 옛
  // 처분일이 남으면 안 되므로 truthy가 아니라 defined 규칙이다.
  disposalDate: { merge: "parser-wins-if-defined", onReplace: "document", restore: "scalar" },
  disposalEndDate: { merge: "parser-wins-if-defined", onReplace: "document", restore: "scalar" },
  disposalPeriodText: { merge: "parser-wins-if-defined", onReplace: "document", restore: "scalar" },
  newShareAllotmentDate: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  pricingDate: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  issuanceMethod: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  stockPledgeRisk: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  currency: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  exchangeRate: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  foreignAmount: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  shareholderSubscriptionPeriod: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  publicSubscriptionPeriod: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  priceAdjustmentAppliedAt: { merge: "parser-wins-if-truthy", onReplace: "document" },

  /* ── 날짜·기간 — 처음 읽힌 값을 지키고, 빈 값일 때만 채운다(종전 `x && !extracted.x`). ── */
  maturityDate: { merge: "only-if-empty-if-truthy", onReplace: "document", restore: "scalar", guarded: true },
  conversionPeriod: { merge: "only-if-empty-if-truthy", onReplace: "document", restore: "scalar", guarded: true },
  newShareListingDate: { merge: "only-if-empty-if-truthy", onReplace: "document", restore: "scalar", guarded: true },
  equityStockKind: { merge: "only-if-empty-if-truthy", onReplace: "document", restore: "scalar" },
  exchangeTarget: { merge: "only-if-empty-if-truthy", onReplace: "document", restore: "scalar" },

  /* ── 숫자 — 0도 "확인된 값"이므로 present 규칙(종전 `!== null`). ── */
  issuePrice: { merge: "parser-wins-if-present", onReplace: "document", restore: "scalar" },
  disclosedDiscountRate: { merge: "parser-wins-if-present", onReplace: "document", restore: "scalar" },
  fundingAmount: { merge: "parser-wins-if-present", onReplace: "document", restore: "scalar" },
  newShares: { merge: "parser-wins-if-present", onReplace: "document", restore: "scalar" },
  lowestAdjustmentPrice: { merge: "parser-wins-if-present", onReplace: "document", restore: "scalar" },
  conversionAmount: { merge: "parser-wins-if-present", onReplace: "document", restore: "scalar" },
  convertibleSharesBefore: { merge: "parser-wins-if-present", onReplace: "document" },
  hasPriceDeclineRefixing: { merge: "parser-wins-if-present", onReplace: "document" },
  convertibleBondRights: { merge: "parser-wins-if-present", onReplace: "document" },
  // 전환가·이자율은 문서가 이미 조건을 확정한 경우(발행결과·정정)에도 비어 있을 때만 채운다 —
  // 상속·보강이 채운 값을 원문 재파싱이 지우지 않게 하는 규칙이다.
  conversionPrice: { merge: "only-if-empty-if-present", onReplace: "document", restore: "scalar" },
  couponRate: { merge: "only-if-empty-if-present", onReplace: "document", restore: "scalar", guarded: true },
  maturityRate: { merge: "only-if-empty-if-present", onReplace: "document", restore: "scalar", guarded: true },

  /* ── 조건 객체 — 원문이 항목을 밝혔을 때만(없으면 종전 값을 지킨다). ── */
  callOption: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar", guarded: true },
  putOption: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar", guarded: true },
  refixing: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar", guarded: true },
  shareCancellation: { merge: "parser-wins-if-truthy", onReplace: "document", restore: "scalar" },
  postMergerAdjustment: { merge: "parser-wins-if-truthy", onReplace: "document" },
  // `!== undefined` 하나만 "없음"으로 본다 — 파서가 null을 돌려주면 "확인된 없음"으로 지운다.
  subsidiaryContext: { merge: "parser-wins-if-defined", onReplace: "document", restore: "scalar" },
  mergerCompletion: { merge: "parser-wins-if-defined", onReplace: "document" },
  preferredStockTerms: { merge: "parser-wins-if-defined", onReplace: "document" },
  mergerAdjustment: { merge: "parser-wins-if-defined", onReplace: "document" },
  withdrawalTarget: { merge: "parser-wins-if-defined", onReplace: "document" },
  exchangeTargetPrice: { merge: "parser-wins-if-defined", onReplace: "document" },
  exchangeTargetName: { merge: "parser-wins-if-defined", onReplace: "document" },
  underlyingIssue: { merge: "only-if-empty-if-present", onReplace: "document" },
  delayHistory: { merge: "only-if-empty-if-present", onReplace: "document", restore: "scalar" },

  /* ── 배열 — 원문 표를 다시 읽었을 때만 교체하고, 비어 있으면 저장값을 지킨다. ── */
  subscribers: { merge: "only-if-empty-array", onReplace: "document", restore: "array" },
  outstandingBonds: { merge: "parser-wins-if-present", onReplace: "document", restore: "array" },
  priceAdjustments: { merge: "parser-wins-if-present", onReplace: "document", restore: "array" },
  priceAdjustmentNotice: { merge: "parser-wins-if-present", onReplace: "document", restore: "array" },
  invariants: { merge: "parser-wins-if-present", onReplace: "document" },
  useOfFundsTranches: { merge: "parser-wins-if-present", onReplace: "document" },
  useOfFundsItems: { merge: "only-if-empty-array", onReplace: "document" },
  // 정정 항목 표(`correctionTableItems`)는 저장 필드 이름이 다르다 — 그래도 정책은 이 표 하나다.
  correctionItems: { merge: "only-if-empty-array", onReplace: "document", restore: "array", guarded: true },

  /* ── 다중 필드 부수효과 — 표 하나로 표현할 수 없어 전용 블록이 병합한다. ── */
  // 차입 조건은 하위 항목별로 null을 무시하고 병합한다(통째 교체하면 보강값이 사라진다).
  borrowingTerms: { merge: "composite", onReplace: "document", restore: "scalar" },
  // 대상자 표는 기존 행에 대표자·최대주주·관계만 보강한다.
  recipientDetails: { merge: "composite", onReplace: "document", restore: "array" },
  // 법인·조합 표와 그 표에서 이은 다단 관계는 한 쌍으로 저장한다.
  corporateEntities: { merge: "composite", onReplace: "document" },
  corporateOwners: { merge: "composite", onReplace: "document" },
  // 자기주식 취득·처분은 서식 객체와 원장 별칭 3개가 함께 움직인다.
  treasuryShare: { merge: "composite", onReplace: "document" },
  treasuryShareAcquiredShares: { merge: "composite", onReplace: "document" },
  treasuryShareDisposedShares: { merge: "composite", onReplace: "document" },
  treasuryShareDate: { merge: "composite", onReplace: "document" },
  // 철회 플래그와 사유는 한 쌍이다(사유 없이 플래그만 true인 오탐을 만들지 않는다).
  isWithdrawal: { merge: "composite", onReplace: "document" },
  withdrawalReason: { merge: "composite", onReplace: "document" },
  // 조정 전·후 전환가로 만드는 이력 배열.
  conversionPriceHistory: { merge: "composite", onReplace: "document", restore: "array" },
  // 아래 네 객체는 하위 항목별 `?? 기존값` 병합이다(추출 표에 없는 하위 키를 보존).
  conversionExercise: { merge: "composite", onReplace: "document", restore: "object", guardedChildren: ["listingDate"] },
  issuanceResult: { merge: "composite", onReplace: "document", restore: "object" },
  // v2.2.6(U-R1a): 사건 신원(issueRound·bondName)은 복원 가드 대상 — 사건 부재 문서에 저장값 신원이 상속되지 않는다.
  treasuryBondSale: { merge: "composite", onReplace: "document", restore: "object", guardedChildren: ["issueRound", "bondName"] },
  treasuryBondAcquisition: { merge: "composite", onReplace: "document", restore: "object", guardedChildren: ["issueRound", "bondName"] },

  /* ── 저장 시점에 계산되는 값 — 구조화 추출에 짝이 없다(병합하지 않는다). ── */
  marketCapRatio: { merge: "preserve", onReplace: "document" },
  premiumRate: { merge: "preserve", onReplace: "document" },
  discountPremiumRate: { merge: "preserve", onReplace: "document" },
  originalDiscountPremiumRate: { merge: "preserve", onReplace: "document" },
  conversionMarketCapRatio: { merge: "preserve", onReplace: "document" },
  dilutionRate: { merge: "preserve", onReplace: "document" },
  dilutionRatePostIssuance: { merge: "preserve", onReplace: "document" },
  disclosedDilutionRate: { merge: "preserve", onReplace: "document" },
  disclosedDilutionRatePostIssuance: { merge: "preserve", onReplace: "document" },
  gateIssues: { merge: "preserve", onReplace: "document" },
  totalOverhang: { merge: "preserve", onReplace: "document" },
  corporateAction: { merge: "preserve", onReplace: "document" },
  relatedDisclosures: { merge: "preserve", onReplace: "document" },
  inheritedFromRceptNo: { merge: "preserve", onReplace: "document" },
  callOptionDesignation: { merge: "preserve", onReplace: "document" },
  companyExecutives: { merge: "preserve", onReplace: "document" },
  priceAdjustment: { merge: "preserve", onReplace: "document" },
  recipientTableRejected: { merge: "preserve", onReplace: "document" },
  outstandingBondsAsOf: { merge: "preserve", onReplace: "document" },
  outstandingBondsInheritedFrom: { merge: "preserve", onReplace: "document" },
  // 원문 `7. 기준주가` — 파서가 생산하는 구조화 값(`structured.referencePrice`)을 저장값에 병합한다.
  // 종전에는 `preserve`로 두어 파서가 읽어도 한 번도 저장되지 않았고, 화면의 `기준주가 대비
  // 할인율`이 계산 근거를 받지 못했다(2026-12-06 P1-3 잔여).
  referencePrice: { merge: "parser-wins-if-present", onReplace: "document", restore: "scalar" },
  // 아래 둘은 구조화 추출 필드가 **없다** — 값을 만드는 곳이 AI 분석(legacy)·수동 편집뿐이고,
  // 운영 파이프라인은 AI 추출을 쓰지 않는다. `useOfFunds`의 표시 값은 렌더러·관리자 카드가
  // `useOfFundsItems`에서 파생하므로(`formatUseOfFunds`) 저장 문자열은 폴백이다.
  // 그래도 replace 복원 목록에는 남겨 두어(원문을 못 읽은 재파싱) 옛 값을 잃지 않는다.
  lockupPeriod: { merge: "preserve", onReplace: "document", restore: "scalar" },
  useOfFunds: { merge: "preserve", onReplace: "document", restore: "scalar" },
  // 회차 조건 스코핑 게이트(`enforceRoundScope`)가 지우는 필드 — 복원하지 않는다.
  interestPaymentMethod: { merge: "preserve", onReplace: "document", restore: "scalar", guarded: true },
};

export type ManagedField = keyof typeof EXTRACTED_FIELD_POLICY;

/** 값이 "없음"인가 — present 규칙의 기준(null/undefined). */
function isAbsent(value: unknown): boolean {
  return value === undefined || value === null;
}

/** 저장값이 "비어 있음"인가 — null/undefined/빈 문자열(종전 `!extracted.x` 판정과 같다). */
function isEmptyValue(value: unknown): boolean {
  return value === undefined || value === null || value === "";
}

/**
 * 구조화 값을 저장값에 병합한다 — 이 함수 하나가 `applyStructuredFields`의 모든 단일 필드
 * 병합을 맡는다. 반환값은 "값이 바뀌었는가"(호출부가 변경 이력을 남길 때 쓴다).
 *
 * `composite`·`preserve` 필드는 이 함수가 건드리지 않는다 — 병합 책임이 다른 곳에 있다는
 * 뜻이므로 조용히 넘어간다(정책 표가 곧 계약이다).
 */
export function mergeExtractedField<K extends keyof ExtractedDisclosure>(
  target: ExtractedDisclosure,
  field: K,
  next: ExtractedDisclosure[K] | undefined,
): boolean {
  const policy = EXTRACTED_FIELD_POLICY[field].merge;
  const current: unknown = target[field];
  let value: unknown;
  switch (policy) {
    case "parser-wins":
      if (next === undefined) return false;
      value = next;
      break;
    case "parser-wins-if-defined":
      if (next === undefined) return false;
      value = next ?? null;
      break;
    case "parser-wins-if-present":
      // 배열은 "비어 있지 않을 때만" 값이다 — 원문 표를 읽지 못한 빈 배열로 저장값을 지우지 않는다.
      if (isAbsent(next) || (Array.isArray(next) && next.length === 0)) return false;
      value = next;
      break;
    case "parser-wins-if-truthy":
      if (!next) return false;
      value = next;
      break;
    case "only-if-empty-if-present":
      // 저장값의 빈 문자열도 "비어 있음"으로 본다 — 종전에는 `=== null` 규칙과 `!extracted.x`
      // 규칙이 같은 필드에 겹쳐 있어 빈 문자열이 "비어 있음"으로 판정됐다.
      if (isAbsent(next) || !isEmptyValue(current)) return false;
      value = next;
      break;
    case "only-if-empty-if-truthy":
      // 저장값의 빈 문자열도 "비어 있음"으로 본다(종전 `!extracted.x`와 같은 판정).
      if (!next || !isEmptyValue(current)) return false;
      value = next;
      break;
    case "only-if-empty-array": {
      const incoming = Array.isArray(next) ? next : [];
      const existing = Array.isArray(current) ? current : [];
      if (incoming.length === 0 || existing.length > 0) return false;
      value = next;
      break;
    }
    case "composite":
    case "preserve":
    default:
      return false;
  }
  (target as unknown as Record<string, unknown>)[field] = value;
  return true;
}

/**
 * 표 정책을 넘어서는 덮어쓰기 — **다른 표의 값이 이 필드의 정본일 때만** 쓴다.
 *
 * 예: 가액조정 공시의 `조정 후 전환가액`은 그 문서가 밝힌 정본이라, 비어 있을 때만 채우는
 * 위 규칙과 달리 기존 전환가를 덮는다(원장 리플레이의 기준가). 남용을 막기 위해 호출부마다
 * 근거 주석을 남긴다.
 */
export function overrideExtractedField<K extends keyof ExtractedDisclosure>(
  target: ExtractedDisclosure,
  field: K,
  next: ExtractedDisclosure[K],
): boolean {
  (target as unknown as Record<string, unknown>)[field] = next;
  return true;
}

/** replace(교체) 재파싱에서 저장값을 물려받는 필드 — 종전 `REPLACE_FIELD_CLASS`의 `preserved`. */
export function preservedOnReplaceFields(): Array<keyof ExtractedDisclosure> {
  return (Object.entries(EXTRACTED_FIELD_POLICY) as Array<[keyof ExtractedDisclosure, ExtractedFieldPolicy]>)
    .filter(([, policy]) => policy.onReplace === "preserved")
    .map(([field]) => field);
}

/** 원문을 일부 못 읽었을 때 되살릴 수 있는 필드 — 종전 `DOCUMENT_DERIVED_*`. */
export function restorableFields(kind: RestoreKind): Array<keyof ExtractedDisclosure> {
  return (Object.entries(EXTRACTED_FIELD_POLICY) as Array<[keyof ExtractedDisclosure, ExtractedFieldPolicy]>)
    .filter(([, policy]) => policy.restore === kind)
    .map(([field]) => field);
}

/** 게이트·파서 가드가 일부러 지우는 필드 — 원문을 읽은 재파싱에서 되살리지 않는다. */
export function guardedFields(): Set<keyof ExtractedDisclosure> {
  return new Set(
    (Object.entries(EXTRACTED_FIELD_POLICY) as Array<[keyof ExtractedDisclosure, ExtractedFieldPolicy]>)
      .filter(([, policy]) => policy.guarded === true)
      .map(([field]) => field),
  );
}
