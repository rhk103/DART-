/**
 * v2.2.5(P07·P09) → v2.2.6(U-R1d·U-R3a) — 내부 **판정 상태·근거·확정 적합성 검증** 구조.
 *
 * 왜 —
 *   추출 단계(`structured-fields/*`)가 값을 `null` 로만 돌려주면 하류(조립·정렬·후처리)는 그 `null` 이
 *   "근거 없음(absent)"인지 "경합(conflict)"인지 "제외(excluded)"인지 "미확정(undetermined)"인지
 *   "적용 대상 아님(not-applicable)"인지 구분할 수 없다. 그래서 하류가 같은 필드를 다른 경로로 다시
 *   채우거나(부활) 미확정 상태를 확정으로 승격했다.
 *   이 모듈은 판정 6상태를 한 타입으로 고정하고, 판정마다 원천 근거(evidenceId)·업무 역할(role)·사건/증권
 *   귀속(eventId·securityId)·적격성·경합 해소 근거(precedence)·파생 계보(lineage)를 함께 나른다.
 *
 * v2.2.6(U-R3a) 확정 적합성 검증 — `makeDecision` 이 `resolved` 를 내려면 다음을 **모두** 만족해야 한다:
 *   (a) 값 적합성     : value !== null
 *   (b) 사건·증권 범위 : 업무별 요구 범위(document/event/security/allocation)가 입증되고
 *                       trace 의 eventId·securityId 가 판정 스코프와 **같은 실제 식별자**다
 *                       (고정 기본값·null 동등성으로 통과하지 않는다)
 *   (c) 업무 역할 일치 : trace.role 이 그 판정의 허용 역할에 속한다(숫자만 같고 역할이 다른 근거 금지)
 *   (d) 적격 원천/계보 : evidenceId·source 가 있고, 파생 근거는 lineage 가 있어야 한다
 *   (e) 경합 해소      : 같은 스코프·역할에 다른 값의 적격 trace 가 있으면, 채택 값의 해소 근거
 *                       (precedence: 명시 정정·명시 현재 조건 등)가 다른 값보다 **엄격히 높아야** 한다.
 *                       그 외에는 conflict — 행 순서·숫자 동일성만으로 해소하지 않는다(P-5).
 *   P8 정상 대조군(적격 5,000 + 미확정 5,000)은 (e)에서 미확정은 적격이 아니므로 resolved 가 유지된다.
 *
 * 계약 —
 *   · 공개 필드(`FetchedReportDocument["structured"]`)의 형태는 바꾸지 않는다 — 내부 전달 전용이다.
 *   · 하류는 `status === "resolved"` 일 때만 값을 소비한다. `conflict`·`undetermined`·`excluded`·
 *     `not-applicable` 은 값이 없다는 사실보다 **왜 없는지**가 우선한다 — 다른 경로로 재선택하지 않는다.
 */
import { scopeProven, type ScopeIdentity, type ScopeKind } from "./scope-identity";

export type DecisionStatus =
  | "resolved" // 적격 근거 하나 이상이 같은 값으로 수렴
  | "absent" // 후보 자체가 없음(명시적 부재)
  | "not-applicable" // 서식·조건상 이 필드가 적용 대상이 아님
  | "excluded" // 후보가 있었으나 전부 적격성 제외
  | "undetermined" // 실질 후보가 미확정(상류 미확정·근거 불충분)
  | "conflict"; // 적격 후보가 서로 다른 값으로 상충

export type EvidenceEligibility = "eligible" | "excluded" | "undetermined";

export interface DecisionTrace {
  /** 후보가 나온 추출 경로 — 예: `acode:STK_CNT` · `table-row:round-match` · `plaintext` · `correction`. */
  readonly source: string;
  /** 업무 역할 — `issue-price` · `conversion-price` · `conversion-shares` · `share-count` · `funding-total` 등. */
  readonly role: string;
  readonly value: number | null;
  readonly eligibility: EvidenceEligibility;
  readonly evidenceId: string;
  readonly eventId: string;
  readonly securityId: string;
  readonly reason: string;
  /**
   * 경합 해소 근거의 강도(기본 0). 명시 정정·명시 현재 조건처럼 독립 근거가 있는 trace 만 높은 값
   * (예: 2)을 갖는다. 같은 스코프에 다른 값의 적격 trace 가 있을 때, 채택 값의 최고 precedence 가
   * 다른 값의 최고 precedence 보다 **엄격히 클 때만** resolved 가 유지된다.
   */
  readonly precedence?: number;
  /** 파생 근거의 계보(예: `arithmetic:price×shares=funding`). 독립 원천이 아닌 계산 파생임을 밝힌다. */
  readonly lineage?: string;
}

/** 업무 역할이 요구하는 전형적 precedence — 명시 정정·명시 현재 조건만 경합을 해소한다(P-5). */
export const TRACE_PRECEDENCE = {
  /** 명시적 정정 후 조건(정정사항 표). */
  explicitCorrection: 2,
  /** 본문이 명시한 현재 유효 조건(예: "조정된 전환가액은 N원"). */
  explicitCurrentCondition: 2,
  /** 현재 회차와 결합된 표·행 근거(회차 일치). */
  roundScopedEvidence: 1,
  /** 일반 추출(표 라벨·평문 등) — 경합 해소 근거 없음. */
  plain: 0,
} as const;

export interface DecisionPolicy {
  /** 이 판정이 허용하는 업무 역할(하나라도 일치해야 한다). */
  readonly roles: readonly string[];
  /** 이 필드가 요구하는 귀속 수준. */
  readonly requiredScope: ScopeKind;
}

export interface FieldDecision<T> {
  readonly status: DecisionStatus;
  readonly value: T | null;
  /** 판정 사유 코드 — 사람이 읽는 문장이 아니라 안정된 식별자다. */
  readonly reason: string;
  /** 채택 근거의 추출 경로(확정 시) 또는 판정 주체. */
  readonly source: string;
  readonly evidenceIds: readonly string[];
  readonly eventId: string;
  readonly securityId: string;
  readonly traces: readonly DecisionTrace[];
}

export interface DecisionContext {
  readonly eventId: string;
  readonly securityId: string;
  readonly scopeKind: ScopeKind;
  readonly eventProven: boolean;
  readonly securityProven: boolean;
  readonly roundKey: string | null;
}

/**
 * v2.2.6(U-R1d) — 판정 컨텍스트는 **실제 스코프 식별자**에서만 만든다.
 * v2.2.5 의 `decisionContext(issueRound, null)` 처럼 빈 값을 `"current-event"`/`"current-security"`
 * 고정 문자열로 바꾸지 않는다.
 */
export function decisionContext(scope: ScopeIdentity, scopeKind: ScopeKind = "security"): DecisionContext {
  return {
    eventId: scope.eventId,
    securityId: scope.securityId,
    scopeKind,
    eventProven: scope.eventProven,
    securityProven: scope.securityProven,
    roundKey: scope.roundKey,
  };
}

interface Downgrade {
  readonly status: DecisionStatus;
  readonly reason: string;
  readonly source: string;
}

/**
 * v2.2.6(U-R3a) 확정 적합성 검증 — resolved 를 거부해야 하면 강등 사유를 돌려준다.
 * 반환 null = 적합(resolved 유지).
 */
function verifyResolvedEligibility<T>(
  value: T | null,
  ctx: DecisionContext,
  traces: readonly DecisionTrace[],
  policy: DecisionPolicy | undefined,
): Downgrade | null {
  if (value === null) return { status: "undetermined", reason: "resolved-without-value", source: "eligibility" };
  const requiredScope: ScopeKind = policy?.requiredScope ?? ctx.scopeKind;
  if (!scopeProven(ctx, requiredScope)) {
    // 스코프 미입증 — null ID 끼리의 일치나 숫자 동일성만으로 같은 사건·증권이라 확정하지 않는다.
    const missing = !ctx.eventProven && !ctx.securityProven ? "event+security"
      : !ctx.eventProven ? "event" : "security";
    return { status: "undetermined", reason: `scope-unproven:${missing}`, source: "scope" };
  }
  const sameScope = traces.filter((trace) =>
    trace.eventId === ctx.eventId
    && trace.securityId === ctx.securityId
    && trace.evidenceId.trim().length > 0
    && (!policy || policy.roles.includes(trace.role)));
  const eligible = sameScope.filter((trace) => trace.eligibility === "eligible" && traceIsWellFormed(trace));
  const matched = eligible.filter((trace) => trace.value === value);
  const others = eligible.filter((trace) => trace.value !== value);
  if (matched.length === 0) {
    if (others.length > 0) return { status: "conflict", reason: "no-eligible-evidence:other-values", source: "eligibility" };
    const excluded = sameScope.filter((trace) => trace.eligibility === "excluded");
    if (excluded.length > 0) return { status: "excluded", reason: "no-eligible-evidence:excluded-only", source: excluded[0]!.source };
    return { status: "undetermined", reason: "no-eligible-evidence", source: "eligibility" };
  }
  if (others.length > 0) {
    const bestMatched = Math.max(...matched.map((trace) => trace.precedence ?? 0));
    const bestOther = Math.max(...others.map((trace) => trace.precedence ?? 0));
    // 명시 정정·명시 현재 조건처럼 더 높은 독립 근거가 있을 때만 경합이 해소된다(P-5).
    if (!(bestMatched > bestOther)) {
      return { status: "conflict", reason: "eligible-competition-unresolved", source: "eligibility" };
    }
  }
  return null;
}

/** 적격 trace 의 최소 형식 — 원천 또는 파생 계보가 있어야 한다(근거 없는 resolved 금지). */
function traceIsWellFormed(trace: DecisionTrace): boolean {
  const source = String(trace.source ?? "").trim();
  if (!source) return false;
  if (/^fallback/i.test(source) || source === "convertible-shares-fallback") {
    return typeof trace.lineage === "string" && trace.lineage.trim().length > 0;
  }
  if (source.startsWith("derived:") || source === "convertible-shares") {
    // 산술 파생 근거는 계보 표기가 있어야 적격이다.
    return typeof trace.lineage === "string" && trace.lineage.trim().length > 0;
  }
  return true;
}

export function makeDecision<T>(
  status: DecisionStatus,
  value: T | null,
  reason: string,
  source: string,
  ctx: DecisionContext,
  traces: readonly DecisionTrace[] = [],
  policy?: DecisionPolicy,
): FieldDecision<T> {
  let effectiveStatus: DecisionStatus = status;
  let effectiveReason = reason;
  let effectiveSource = source;
  let effectiveValue: T | null = status === "resolved" ? value : null;
  if (effectiveStatus === "resolved") {
    const downgrade = verifyResolvedEligibility(effectiveValue, ctx, traces, policy);
    if (downgrade) {
      effectiveStatus = downgrade.status;
      effectiveReason = downgrade.reason;
      effectiveSource = downgrade.source;
      effectiveValue = null;
    }
  }
  const eligible = effectiveStatus === "resolved"
    ? traces.filter((trace) => trace.eligibility === "eligible"
      && trace.value === effectiveValue
      && trace.eventId === ctx.eventId
      && trace.securityId === ctx.securityId
      && trace.evidenceId.trim().length > 0
      && (!policy || policy.roles.includes(trace.role)))
    : [];
  // v2.2.6(U-R3a): 적격 trace 가 없으면 근거 ID 를 채우지 않는다(기존 "전체 traces 낙하" 제거).
  const evidenceIds = [...new Set(eligible.map((trace) => trace.evidenceId))].sort();
  return {
    status: effectiveStatus,
    value: effectiveStatus === "resolved" ? effectiveValue : null,
    reason: effectiveReason,
    source: effectiveSource,
    evidenceIds,
    eventId: ctx.eventId,
    securityId: ctx.securityId,
    traces,
  };
}

export function decisionTrace(input: {
  source: string;
  role: string;
  value: number | null;
  eligibility?: EvidenceEligibility;
  evidenceId: string;
  ctx: DecisionContext;
  reason: string;
  precedence?: number;
  lineage?: string;
}): DecisionTrace {
  return {
    source: input.source,
    role: input.role,
    value: input.value,
    // v2.2.6(U-R3a): 적격성 미표기 trace 를 자동 적격으로 승격하지 않는다(기본 미확정).
    eligibility: input.eligibility ?? "undetermined",
    evidenceId: input.evidenceId,
    eventId: input.ctx.eventId,
    securityId: input.ctx.securityId,
    reason: input.reason,
    ...(input.precedence !== undefined ? { precedence: input.precedence } : {}),
    ...(input.lineage !== undefined ? { lineage: input.lineage } : {}),
  };
}

/** 하류 소비 규칙 — 판정이 값을 확정했을 때만 값을 돌려주고, 나머지 상태는 null(그리고 사유를 남긴다). */
export function resolvedValue<T>(decision: FieldDecision<T> | null | undefined): T | null {
  if (!decision || decision.status !== "resolved") return null;
  return decision.value;
}

/** 하류에서 값 덮어쓰기를 허용할 수 있는가 — 확정·부재일 때만(미확정·경합·제외·비적용은 덮어쓰기 금지). */
export function mayRefineDecision(decision: FieldDecision<unknown> | null | undefined): boolean {
  if (!decision) return true;
  return decision.status === "resolved" || decision.status === "absent";
}

/**
 * v2.2.6(U-R3a) — 하류 재정렬 금지 판정 상태. `structured-align.ts` 와 `structured-assemble.ts` 가
 * 같은 함수를 쓴다(종전에는 align 에만 있고 assemble 은 조건문을 다시 구현했다).
 */
export function blocksRefinement(decision: { readonly status: string } | null | undefined): boolean {
  return Boolean(decision && (decision.status === "conflict" || decision.status === "undetermined" || decision.status === "excluded"));
}
