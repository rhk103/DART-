/**
 * 저장 직전 원천 차단 게이트 — 잘못된 값이 **DB `extracted`에 들어가기 전에** 막는다.
 *
 * 2026-12-04 R2: 종전에는 화면 인스펙터·렌더러가 사후에 숨기는 방식으로 막던 결함을,
 * 수집(processReport)과 재파싱(refreshStoredDisclosureFromSource)이 함께 쓰는 이 한 곳에서
 * 원천 차단한다. 화면 필터는 남겨 두되, 여기서 이미 깨끗해진 값을 받는다.
 *
 * 규칙은 단건 예외가 아니라 공통 규칙이다:
 *  ① 발행 대상자 표 — 표 라벨·합계 검증(조달금액 대비 1%~300%)
 *  ② 회차 조건 — 가액조정 공시에는 사채 조건을 붙이지 않는다(회차 일치 스코핑)
 *  ③ 희석률 — 원문 기재 비율(기발행 대비·발행 후 총수 대비)을 저장하고 계산값과 대조
 */
import type { ExtractedDisclosure } from "./types";
import { normalizeExtractedTerms } from "./extracted-normalize";

export type StoreGuardContext = {
  title: string;
  category?: string | null;
  /** 원문 평문(표 구조 보존 텍스트). 없으면 원문 기재 비율 검증을 건너뛴다. */
  documentText?: string | null;
};

/** 대상자 표의 머리글·다른 표 라벨 — 투자자 이름이 아니다. */
const RECIPIENT_LABEL_PATTERN = /^(?:보증금액|연대보증|약정금액|신용보강(?:\s*종류)?|보증기관|보증한도|채권최고액|담보종류|납입기일|납입일|청약일|행사기간|성명|명칭|구분|비고|합계|소계|계|공모|주관회사|대표주관회사|[36]개월\s*(?:초과|이내)|12개월\s*(?:초과|이내)|1년\s*(?:초과|이내))$/;
/** 숫자만 있는 셀(`100,800`)·단위 조각은 이름이 아니다. */
const RECIPIENT_NUMERIC_CELL = /^[\d,.\s-]+$/;

function isRecipientLabel(name: string): boolean {
  const normalized = (name ?? "").replace(/\s+/g, " ").trim();
  if (!normalized) return true;
  if (RECIPIENT_LABEL_PATTERN.test(normalized.replace(/\s+/g, ""))) return true;
  if (RECIPIENT_NUMERIC_CELL.test(normalized)) return true;
  return false;
}

export type StoreGuardResult = {
  applied: string[];
  clearedRecipients: boolean;
  /** `invariants`에서 게이트로 승격된 모순 건수(P0-2). */
  invariantIssues: number;
};

/**
 * ① 발행 대상자 표 검증.
 *
 * 상지건설 20260515002980: 187억 주주우선공모 증권신고서의 **과거 변경내역 표**에서 읽은
 * `보증금액`·`연대보증`·`약정금액` 라벨과 100·70·39 같은 옛 금액이 발행 대상자로 저장됐다.
 * 표 라벨을 지우고, 남은 금액 합계가 조달금액과 자릿수부터 다르면(1% 미만·300% 초과)
 * 그 표는 이 공시의 배정 표가 아니므로 비운다 — 빈 값이 틀린 값보다 낫다.
 */
export function sanitizeRecipients(extracted: ExtractedDisclosure, _documentText?: string | null): boolean {
  if (!Array.isArray(extracted.recipientDetails) || extracted.recipientDetails.length === 0) return false;
  // v2.2.6(U-R2a): 대표 대상자만 적은 서식 판정(recipientListPartial)과 합계 비율 검사는 파서 판정기로
  // 옮겼다 — 저장 게이트는 라벨·머리글 행 정리만 한다.
  const before = extracted.recipientDetails.length;
  extracted.recipientDetails = extracted.recipientDetails.filter((recipient) => !isRecipientLabel(recipient?.name ?? ""));
  if (Array.isArray(extracted.subscribers)) {
    extracted.subscribers = extracted.subscribers.filter((name) => !isRecipientLabel(name ?? ""));
  }
  // v2.2.6(U-R2a): 합계 비율(1% 미만·3배 초과) 삭제 규칙을 이 저장 게이트에서 제거했다 — 배정 판정은
  // 파서의 단일 판정기(`resolveTargetAllocation`)가 이미 행별로 한다. 여기서는 라벨·머리글 행 정리만 남긴다.
  let cleared = false;
  if (!cleared && extracted.recipientDetails.length === 0 && before > 0) {
    // 라벨만 지우고 남은 대상자가 없으면 표 자체가 대상자 표가 아니었다.
    extracted.subscribers = [];
    extracted.recipientTableRejected = true;
    cleared = true;
  }
  return cleared;
}

/** 가액조정 안내공시인가 — 원문에 사채 조건이 없고, 조건을 붙이면 다른 회차 값이 섞인다. */
export function isAdjustmentNoticeText(title: string, category?: string | null): boolean {
  const haystack = `${title ?? ""} ${category ?? ""}`;
  return /(?:전환|행사|교환)\s*가액\s*의?\s*조정/.test(haystack);
}

/**
 * ② 회차 조건 스코핑 — 가액조정 공시에는 사채 조건(이자율·콜옵션·만기 등)을 저장하지 않는다.
 *
 * 파인디앤씨 20260915900475(제7회 조정): 관련공시 체인이 제11회 발행결정의
 * `couponRate 0.0%`·`callOption 30%/59.1억`·만기·전환기간을 끌어와 저장했다. 조정 공시 원문은
 * 전환가액·주식수만 말하므로, 조정 공시의 조건 필드는 비운다(원장은 회차별 표를 따로 쓴다).
 */
/**
 * 회차 조건 스코핑이 **지우는** 필드 목록 — 이 필드들은 원문 재파싱에서 옛 값을 되살리면 안 된다.
 *
 * P1-3(2026-12-06): `extracted-field-policy.ts`의 `guarded` 표시와 대조하는 근거다. 게이트가
 * 지우는 필드를 늘리면 여기 추가되고, 정책 표에 `guarded: true`가 없으면 게이트 테스트가
 * 실패한다 — "새 게이트를 추가하고 등록을 빠뜨리는" 회귀를 기계로 막는다.
 */
export const ROUND_SCOPE_CLEARED_FIELDS: ReadonlyArray<keyof ExtractedDisclosure> = [
  "couponRate", "maturityRate", "callOption", "putOption", "refixing",
  "maturityDate", "conversionPeriod", "interestPaymentMethod",
];

export function enforceRoundScope(extracted: ExtractedDisclosure, ctx: StoreGuardContext): string[] {
  if (!isAdjustmentNoticeText(ctx.title, ctx.category ?? extracted.category)) return [];
  const cleared: string[] = [];
  const nullFields = ROUND_SCOPE_CLEARED_FIELDS;
  for (const field of nullFields) {
    const value = (extracted as unknown as Record<string, unknown>)[field];
    const isEmpty = value === null || value === undefined;
    if (!isEmpty) {
      (extracted as unknown as Record<string, unknown>)[field] = null;
      cleared.push(String(field));
    }
  }
  return cleared;
}

/**
 * ③ 희석률 SSOT — 원문이 적은 비율을 저장하고, 계산값은 같은 값이면 원문 표기를 쓴다.
 *
 * 삼진식품 20260916000348 원문: `주식총수 대비비율(%) 11.95`(= 신주 ÷ 발행 후 총수)와
 * `기발행주식총수 대비 비율(%) (D=(A+B)/C) 13.57`(= 신주 ÷ 기발행 주식수). 두 값은 분모가 달라
 * 둘 다 맞다 — 한 화면에 두 기준을 라벨과 함께 보여 주고, 어느 쪽이 원문 기재인지 저장값에 남긴다.
 */
export function normalizeDilution(extracted: ExtractedDisclosure, ctx: StoreGuardContext): void {
  const newShares = typeof extracted.newShares === "number" && extracted.newShares > 0 ? extracted.newShares : null;
  const existing = typeof extracted.existingShares === "number" && extracted.existingShares > 0 ? extracted.existingShares : null;
  const computedPre = newShares !== null && existing !== null ? (newShares / existing) * 100 : null;
  const computedPost = newShares !== null && existing !== null && existing + newShares > 0
    ? (newShares / (existing + newShares)) * 100
    : null;

  const text = String(ctx.documentText ?? "").replace(/\s+/g, " ");
  const parseRatio = (pattern: RegExp): number | null => {
    const match = text.match(pattern);
    if (!match) return null;
    const value = Number(match[1]);
    return Number.isFinite(value) && value > 0 && value <= 100 ? value : null;
  };
  // `주식총수 대비비율(%)`(발행 후 총수 대비) — 같은 문서의 `기발행주식총수 대비` 표기와 구분한다.
  const disclosedPost = parseRatio(/(?<!기발행\s*)주식\s*총수\s*대비\s*비율[^\d]{0,12}(\d+(?:\.\d+)?)/);
  const disclosedPre = parseRatio(/기발행\s*주식\s*총수\s*대비\s*비율[^\d]{0,24}(\d+(?:\.\d+)?)/);

  // 계산값과 1.5%p 넘게 어긋나는 값은 다른 표의 비율이다 — 저장하지 않는다.
  const plausible = (disclosed: number | null, computed: number | null): number | null =>
    disclosed !== null && (computed === null || Math.abs(disclosed - computed) <= 1.5) ? disclosed : null;

  extracted.disclosedDilutionRate = plausible(disclosedPre, computedPre);
  extracted.disclosedDilutionRatePostIssuance = plausible(disclosedPost, computedPost);

  /**
   * 2026-12-09 (클로드 감사 2차): **멱등** — 이미 계산값과 허용 오차(1.5%p) 안에 있는 값은 건드리지 않는다.
   *
   * 왜 — 수집 경로는 finalize를 두 번 돈다(processReport → 저장 시 `persistExtracted`). 1차는 시세
   * 문맥이 있어 `recomputeDerivedMetrics`가 계산값을 넣고, 2차는 문맥이 없어 파생 계산을 건너뛴다.
   * 그때 이 함수가 다시 원문 기재값으로 되돌리면 **본문(1차 계산값)과 DB(2차 기재값)가 갈라졌다**
   * (최대 1.5%p). 같은 원천값에 같은 결과를 내도록, 허용 오차 안의 값은 그대로 둔다.
   */
  const plausibleExisting = (existing: number | null, computed: number | null): number | null =>
    existing !== null && Number.isFinite(existing) && (computed === null || Math.abs(existing - computed) <= 1.5)
      ? existing
      : null;
  const existingPre = plausibleExisting(extracted.dilutionRate ?? null, computedPre);
  const existingPost = plausibleExisting(extracted.dilutionRatePostIssuance ?? null, computedPost);

  if (computedPre !== null || extracted.disclosedDilutionRate !== null) {
    extracted.dilutionRate = existingPre ?? extracted.disclosedDilutionRate ?? computedPre;
  }
  if (computedPost !== null || extracted.disclosedDilutionRatePostIssuance !== null) {
    extracted.dilutionRatePostIssuance = existingPost ?? extracted.disclosedDilutionRatePostIssuance ?? computedPost;
  }
}

/**
 * ④ 검증 결과의 사장 막기(P0-2, 2026-12-05) — `checkStructuredInvariants`가 만든 `invariants`를
 * `gateIssues`로 흡수한다.
 *
 * 예전에는 위반 목록을 `structured.invariants`에 저장했지만 이 값을 읽는 코드가 저장소 전체에
 * 0곳이었다(ROOT-PROBLEMS R5). 반면 `gateIssues`는 텔레그램 경고(`renderers/index.ts`)와 화면
 * 배지(`inspector-model.ts`)가 읽는다. 그래서 모순이 있어도 정상 발송되는 "검증이 있다는 착각"만
 * 남았다. 흡수 후 `invariants` 필드는 지운다 — 소비자 0인 두 번째 보류 체계를 남기지 않는다.
 *
 * 심각도: `hold: true`만 `hold`로 승격한다(기존 `gateIssues`의 severity와 같은 규칙).
 */
export function absorbInvariantViolations(extracted: ExtractedDisclosure): number {
  const violations = Array.isArray(extracted.invariants) ? extracted.invariants : [];
  delete extracted.invariants;
  if (violations.length === 0) return 0;
  const existing = Array.isArray(extracted.gateIssues) ? extracted.gateIssues : [];
  const seen = new Set(existing.map((issue) => `${issue.code}|${issue.field}|${issue.reason}`));
  // 2026-12-07 P2-5: 사유마다 게이트를 돈 시각을 남긴다(값 스냅샷은 불변식이 값 자체를
  // 넘기지 않으므로 없다 — 있는 것만 남기고, 없는 것을 모순으로 세지 않는다).
  const checkedAt = new Date().toISOString();
  const promoted = violations
    .filter((violation) => violation && typeof violation.code === "string" && typeof violation.message === "string")
    .map((violation) => ({
      code: `invariant:${violation.code}`,
      field: "invariants",
      reason: violation.message,
      severity: violation.hold ? ("hold" as const) : ("info" as const),
      checkedAt,
    }))
    .filter((issue) => {
      const key = `${issue.code}|${issue.field}|${issue.reason}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  if (promoted.length === 0) return 0;
  extracted.gateIssues = [...existing, ...promoted];
  return promoted.length;
}

/** 수집·재파싱이 저장 직전에 함께 부르는 게이트. */
export function applyExtractedStoreGuards(extracted: ExtractedDisclosure, ctx: StoreGuardContext): StoreGuardResult {
  const applied: string[] = [];
  // ④ 불변식(invariants)을 보류 목록(gateIssues)으로 흡수한다 — 두 체계를 하나로.
  const invariantIssues = absorbInvariantViolations(extracted);
  if (invariantIssues > 0) applied.push("invariants");
  // ⓪ 표시용 읽기 정규화(최저 조정가액·전환가능주식수·전환가 이력 꼬리 중복)를 저장 시점에 적용한다.
  //    종전에는 공개 API·화면이 읽을 때마다 교정해 DB에는 틀린 값이 남았다(2026-12-04 R2).
  Object.assign(extracted, normalizeExtractedTerms(extracted));
  if (sanitizeRecipients(extracted, ctx.documentText)) applied.push("recipients");
  applied.push(...enforceRoundScope(extracted, ctx));
  normalizeDilution(extracted, ctx);
  return { applied, clearedRecipients: applied.includes("recipients"), invariantIssues };
}
