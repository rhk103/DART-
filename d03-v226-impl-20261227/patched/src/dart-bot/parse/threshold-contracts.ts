/**
 * v2.2.6(U-R4a) — 임계값 **업무 개념별 계약 레지스트리**(내부 전용, 공개 export 아님).
 *
 * 왜 —
 *   같은 1%·3배·1.01·1.5 같은 수치가 8개 파일에 리터럴로 흩어져 있어, "이 숫자가 어느 업무 개념의
 *   경계이고 어디에 적용되는가"를 코드에서 확인할 수 없었다(EXT-V225-06A/08A). 개념 ID를 하나씩
 *   두고 이름 있는 상수로 참조하게 해 추적·검토의 단일 표를 만든다.
 *
 * 계약 —
 *   · **동작 불변**: 수치·비교식(경계 포함 여부 포함)은 v2.2.5 와 같다. P-4 승인 전에는 수치를
 *     바꾸지 않으며, 승인 근거가 없는 개념은 `approvalStatus: "POLICY_PENDING"`으로 표시한다.
 *   · `POLICY_PENDING`은 "최종 진위 판정자로 사용 금지" 표시일 뿐, 판정 결과를 바꾸지 않는다
 *     (P-4 별도 승인으로 전환).
 *   · 공개 `structured` 계약·`invariants`에는 아무것도 노출하지 않는다.
 */

export type ThresholdApprovalStatus = "APPROVED" | "POLICY_PENDING";

export interface ThresholdContract {
  /** 업무 개념 ID — 사이트 집계·감사 추적의 키. */
  readonly id: string;
  /** 개념에 쓰는 수치(들). 첫 값이 주 경계. */
  readonly value: number;
  /** 보조 값(상한 배수·하한 비율 등)이 있는 개념. */
  readonly secondary?: number;
  /** 비교 방향과 경계 포함 여부 — 사람이 읽는 코드. */
  readonly comparison: string;
  readonly boundaryInclusive: boolean;
  /** 업무 목적(같은 수치라도 개념이 다르면 분리한다). */
  readonly purpose: string;
  /** P-4: 승인 근거. 모든 수치는 근거 문서 미비로 POLICY_PENDING 이다. */
  readonly approvalStatus: ThresholdApprovalStatus;
  /** 적용 사이트(파일:함수/표현) — 리터럴 치환 위치 추적. */
  readonly sites: readonly string[];
}

export const THRESHOLD_CONTRACTS: readonly ThresholdContract[] = [
  {
    id: "PRICE_AMOUNT_TOL",
    value: 0.01,
    comparison: "|price*qty - amount| / amount <= value",
    boundaryInclusive: true,
    purpose: "가격×수량=금액(조달금액·전환가×주식수) 산술 정합 허용 상대오차",
    approvalStatus: "POLICY_PENDING",
    sites: [
      "structured-align.ts:alignSwappedPriceAndShares",
      "structured-align.ts:alignProspectusBondTerms(TermLink)",
      "structured-assemble.ts:issuePrice",
      "structured-assemble.ts:exchangeShares",
      "structured-fields/conversion.ts:consistentWithin",
      "structured-fields/conversion.ts:plaintext-consistent-with-shares",
      "structured-fields/conversion.ts:primarySharesConsistent",
      "structured-fields/conversion.ts:correctedPairShares",
      "structured-fields/conversion.ts:sharesFitSomePrice",
      "structured-fields/conversion.ts:statedUnit",
      "structured-readers.ts:pickConsistentShares",
      "structured-fields/funding.ts:corroborated",
    ],
  },
  {
    id: "RECIPIENT_SUM_BOUNDS",
    value: 0.01,
    secondary: 3,
    comparison: "sum < total*value || sum > total*secondary",
    boundaryInclusive: true,
    purpose: "대상자 배정표 금액 합계가 조달금액과 같은 자릿수인지 대조(하한 비율·상한 배수)",
    approvalStatus: "POLICY_PENDING",
    sites: [
      "structured-readers.ts:extractTargetRecipients(recipientTableMismatch)",
      "structured-fields/funding.ts:recipientAllocationConflict",
      "extracted-store-guards.ts:sanitizeRecipients",
    ],
  },
  {
    id: "DERIVED_AMOUNT_CAP",
    value: 1.01,
    comparison: "derivedAmount > total * value -> null",
    boundaryInclusive: true,
    purpose: "배정주식수×발행가로 파생한 대상자 금액이 확정 총액을 넘으면 금액 아님",
    approvalStatus: "POLICY_PENDING",
    sites: ["structured-readers.ts:extractTargetRecipients(derivedAmountCap)"],
  },
  {
    id: "STATED_TOTAL_PREF",
    value: 1.5,
    comparison: "derived <= stated*value 미채택 / > total*value 단가 되돌림",
    boundaryInclusive: true,
    purpose: "명시 총액 문장 우선·발행가 칸 총액 오기 보정",
    approvalStatus: "POLICY_PENDING",
    sites: [
      "structured-fields/funding.ts:rightsIssueFundingAmount",
      "structured-readers.ts:extractTargetRecipients(unitPriceRollback)",
    ],
  },
  {
    id: "IMPLIED_SHARES_FLOOR",
    value: 0.01,
    comparison: "implied >= shares * value",
    boundaryInclusive: true,
    purpose: "조달금액÷발행가로 되돌린 주식수가 관측 주식수의 하한 이상인지(퇴화 값 차단)",
    approvalStatus: "POLICY_PENDING",
    sites: ["structured-fields/conversion.ts:resolvedRightsIssueShares"],
  },
  {
    id: "PRICE_AMOUNT_ABS_TOL",
    value: 0.01,
    comparison: "|a-b| <= max(1, derived*value)",
    boundaryInclusive: true,
    purpose: "명시 금액 덮어쓰기 금지·환산·전체 배정 입증의 1% 절대·상대 허용 오차",
    approvalStatus: "POLICY_PENDING",
    sites: [
      "structured-readers.ts:unitPriceRollback",
      "structured-readers.ts:allocationCoversFunding",
      "structured-fields/funding.ts:exchangeAmount",
    ],
  },
  {
    id: "FUNDS_TOTAL_TOL",
    value: 0.01,
    comparison: "item.amount >= funding * value",
    boundaryInclusive: true,
    purpose: "자금사용 항목이 조달금액 대비 유효한 하한 비율",
    approvalStatus: "POLICY_PENDING",
    sites: ["funds.ts:extractUseOfFundsItems(labelVerified)"],
  },
  {
    id: "FUNDS_TABLE_MATCH_TOL",
    value: 0.02,
    comparison: "|sum - funding| / funding <= value",
    boundaryInclusive: true,
    purpose: "자금사용 표 합계를 조달금액과 같은 표로 보는 허용 오차(표 선택·재정렬)",
    approvalStatus: "POLICY_PENDING",
    sites: [
      "structured-align.ts:realignFundsWithFunding",
      "structured-align.ts:alignProspectusBondTerms",
      "structured-assemble.ts:useOfFundsItems",
      "funds.ts:closestFundsTableItems/merge",
      "structured-readers.ts:weakMeetsFunding",
      "structured-fields/conversion.ts:resolvedRightsIssueShares",
    ],
  },
  {
    id: "DERIVED_UNIT_PRICE_ROUNDING",
    value: 0.5,
    comparison: "|unitPrice - round(unitPrice)| < value",
    boundaryInclusive: false,
    purpose: "단가 되돌림 결과가 정수 원으로 떨어지는지",
    approvalStatus: "POLICY_PENDING",
    sites: ["structured-readers.ts:unitPriceRollback"],
  },
  {
    id: "DEGENERATE_SHARES_RATIO",
    value: 0.5,
    comparison: "shares < implied * value -> implied",
    boundaryInclusive: false,
    purpose: "신주 수 칸 오기(발행가)로 관측 주식수가 재계산 값의 절반 미만이면 퇴화 값으로 본다",
    approvalStatus: "POLICY_PENDING",
    sites: ["structured-fields/conversion.ts:resolvedRightsIssueShares(degenerate)"],
  },
  {
    id: "RIGHTS_ISSUE_RECALC_TOL",
    value: 0.02,
    comparison: "|price*shares - amount| / amount > value -> 재계산 분기",
    boundaryInclusive: false,
    purpose: "유상증자 신주수·발행가 재계산 분기 허용 오차(인접 2% 경계 — P-4 범위 밖 별도 표기)",
    approvalStatus: "POLICY_PENDING",
    sites: ["structured-fields/conversion.ts:resolvedRightsIssueShares(implied)"],
  },
  {
    id: "TEXT_FALLBACK_ISSUE_PRICE_DISTANCE",
    value: 40,
    comparison: "라벨 어휘 뒤 {0,value}자 안의 정확한 숫자 토큰(탐색 한계)",
    boundaryInclusive: true,
    purpose: "문장형 서식 발행가 폴백 탐색 거리 — 업무 귀속 입증이 아닌 탐색 범위(P-6)",
    approvalStatus: "POLICY_PENDING",
    sites: ["price-evidence.ts:supportsIssuePrice"],
  },
  {
    id: "TEXT_FALLBACK_COVER_UNIT_DISTANCE",
    value: 80,
    comparison: "가격 역할 어휘 뒤 {0,value}자 안의 정확한 숫자 토큰(탐색 한계)",
    boundaryInclusive: true,
    purpose: "표지 단가 폴백 탐색 거리 — 업무 귀속 입증이 아닌 탐색 범위(P-6)",
    approvalStatus: "POLICY_PENDING",
    sites: ["price-evidence.ts:supportsCoverUnitPrice"],
  },
];

/* ── 명명 상수 — 레지스트리 값의 단일 참조(동작 불변) ─────────────────────── */
export const PRICE_AMOUNT_TOL = 0.01;
export const RECIPIENT_SUM_MIN_RATIO = 0.01;
export const RECIPIENT_SUM_MAX_MULTIPLE = 3;
export const DERIVED_AMOUNT_CAP = 1.01;
export const STATED_TOTAL_PREF = 1.5;
export const IMPLIED_SHARES_FLOOR = 0.01;
export const PRICE_AMOUNT_ABS_TOL = 0.01;
export const FUNDS_TOTAL_TOL = 0.01;
export const FUNDS_TABLE_MATCH_TOL = 0.02;
export const DERIVED_UNIT_PRICE_ROUNDING = 0.5;
export const DEGENERATE_SHARES_RATIO = 0.5;
export const RIGHTS_ISSUE_RECALC_TOL = 0.02;
export const TEXT_FALLBACK_ISSUE_PRICE_DISTANCE = 40;
export const TEXT_FALLBACK_COVER_UNIT_DISTANCE = 80;

/** P-4 승인 전 임계값을 최종 진위 판정자로 쓰지 않는다는 표시를 진단용으로 돌려준다. */
export function pendingThresholdDiagnostics(): Array<{ id: string; value: number; status: ThresholdApprovalStatus }> {
  return THRESHOLD_CONTRACTS
    .filter((contract) => contract.approvalStatus === "POLICY_PENDING")
    .map((contract) => ({ id: contract.id, value: contract.value, status: contract.approvalStatus }));
}

/** 레지스트리 자체 검증 — 상수와 표의 값이 어긋나면 즉시 실패한다(시험·진단용). */
export function assertThresholdRegistryConsistent(): void {
  const byId = new Map(THRESHOLD_CONTRACTS.map((contract) => [contract.id, contract]));
  const check = (id: string, value: number) => {
    const contract = byId.get(id);
    if (!contract || contract.value !== value) throw new Error(`THRESHOLD_REGISTRY_MISMATCH:${id}`);
  };
  check("PRICE_AMOUNT_TOL", PRICE_AMOUNT_TOL);
  check("RECIPIENT_SUM_BOUNDS", RECIPIENT_SUM_MIN_RATIO);
  check("DERIVED_AMOUNT_CAP", DERIVED_AMOUNT_CAP);
  check("STATED_TOTAL_PREF", STATED_TOTAL_PREF);
  check("IMPLIED_SHARES_FLOOR", IMPLIED_SHARES_FLOOR);
  check("PRICE_AMOUNT_ABS_TOL", PRICE_AMOUNT_ABS_TOL);
  check("FUNDS_TOTAL_TOL", FUNDS_TOTAL_TOL);
  check("FUNDS_TABLE_MATCH_TOL", FUNDS_TABLE_MATCH_TOL);
  check("DERIVED_UNIT_PRICE_ROUNDING", DERIVED_UNIT_PRICE_ROUNDING);
  check("DEGENERATE_SHARES_RATIO", DEGENERATE_SHARES_RATIO);
  check("RIGHTS_ISSUE_RECALC_TOL", RIGHTS_ISSUE_RECALC_TOL);
  check("TEXT_FALLBACK_ISSUE_PRICE_DISTANCE", TEXT_FALLBACK_ISSUE_PRICE_DISTANCE);
  check("TEXT_FALLBACK_COVER_UNIT_DISTANCE", TEXT_FALLBACK_COVER_UNIT_DISTANCE);
}

// 로드 시 표·상수 정합 자체 검증 — 어긋나면 즉시 실패한다.
assertThresholdRegistryConsistent();
