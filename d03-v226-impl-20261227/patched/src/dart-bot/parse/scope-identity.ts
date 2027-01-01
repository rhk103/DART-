/**
 * v2.2.6(U-R1d) — 사건·증권 **귀속 식별자**(내부 전용).
 *
 * 왜 —
 *   v2.2.5 는 `decisionContext(issueRound, null)` 처럼 호출부 값이 비면 `"current-event"` /
 *   `"current-security"` 라는 고정 문자열을 만들어 근거 trace 와 판정 스코프를 비교했다. 고정값은
 *   실제 사건·증권 식별자가 아니어서 "같은 사건·같은 증권의 근거인가"를 입증하지 못했다
 *   (EXT-V225-02). 값이 비어 있으면 `null === null` 이 참이 되는 것과 같은 문제다.
 *
 * 계약 —
 *   · 식별자는 문서 귀속 판정(`DocumentAttribution`: 현재 업무 사건·대상 증권)과 회차 정체성
 *     (`detailedRoundKey` 우선, 없으면 요약 회차)으로만 만든다. 상수 기본값을 만들지 않는다.
 *   · 스코프가 입증되지 않으면(`eventProven`/`securityProven` false) 판정기는 `resolved`를
 *     거부한다 — 근거 없는 확정을 내리지 않는다.
 *   · 공개 `structured` 계약에는 노출하지 않는다(내부 판정·trace 전용).
 */
import type { DocumentAttribution } from "./document-attribution";

/** 업무 필드가 요구하는 귀속 수준 — 문서 전체/특정 사건/특정 증권/특정 배정. */
export type ScopeKind = "document" | "event" | "security" | "allocation";

export interface ScopeIdentity {
  /** 실제 사건 식별자(예: `event:debt_issuance:317:cb`). */
  readonly eventId: string;
  /** 실제 대상 증권 식별자(예: `security:bond:317`). */
  readonly securityId: string;
  readonly eventProven: boolean;
  readonly securityProven: boolean;
  /** 회차 정체성 — 상세 회차(`317-1`)가 있으면 우선, 없으면 요약 회차(`317`). */
  readonly roundKey: string | null;
  readonly roundSource: "detailed" | "summary" | null;
  readonly businessEvent: string;
  readonly targetSecurity: string;
}

export function deriveScopeIdentity(input: {
  attribution?: Pick<DocumentAttribution, "currentBusinessEvent" | "targetSecurity"> | null;
  issueRound?: string | null;
  detailedRoundKey?: string | null;
  form?: string | null;
}): ScopeIdentity {
  const businessEvent = input.attribution?.currentBusinessEvent ?? "undetermined";
  const targetSecurity = input.attribution?.targetSecurity ?? "undetermined";
  const detailed = input.detailedRoundKey && /^\d+-\d+$/.test(input.detailedRoundKey) ? input.detailedRoundKey : null;
  const summary = input.issueRound ? (String(input.issueRound).match(/(\d{1,6})/)?.[1] ?? null) : null;
  const roundKey = detailed ?? summary;
  const roundSource: ScopeIdentity["roundSource"] = detailed ? "detailed" : summary ? "summary" : null;
  const eventProven = businessEvent !== "undetermined";
  const securityProven = targetSecurity === "bond" || targetSecurity === "share" || targetSecurity === "mixed";
  const roundPart = roundKey ?? "no-round";
  const formPart = input.form ? `:${input.form}` : "";
  return {
    eventId: `event:${businessEvent}:${roundPart}${formPart}`,
    securityId: `security:${targetSecurity}:${roundPart}`,
    eventProven,
    securityProven,
    roundKey,
    roundSource,
    businessEvent,
    targetSecurity,
  };
}

/**
 * 스코프 입증 충분성 — `makeDecision` 이 `resolved` 를 허용하기 전에 확인한다.
 *  · document  : 문서 전체 필드(공모총액 등) — 문서 스코프 식별자만 있으면 된다.
 *  · event     : 특정 사건 필드(유상증자 조달금액 등) — 현재 업무 사건 입증 필요.
 *  · security  : 특정 증권 필드(전환가액·전환주식수 등) — 사건·대상 증권 모두 입증 필요.
 *  · allocation: 특정 배정 필드 — security 와 같음(배정 식별자는 trace evidenceId 가 나른다).
 */
export function scopeProven(scope: { eventProven: boolean; securityProven: boolean }, kind: ScopeKind): boolean {
  switch (kind) {
    case "document":
      return true;
    case "event":
      return scope.eventProven;
    case "security":
    case "allocation":
      return scope.eventProven && scope.securityProven;
  }
}
