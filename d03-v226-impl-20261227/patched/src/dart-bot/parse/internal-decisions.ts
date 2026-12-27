/**
 * v2.2.6(조건 ①·U-R1a·U-R3a) — **내부 판정 전달 채널**(공개 계약 아님).
 *
 * 왜 —
 *   파서가 값을 `null` 로 돌려줄 때 "업무상 비적용"인지 "경합"인지 "미확정"인지 "제외"인지
 *   "원문에 없음(absent)"인지 저장 계층(`applyStructuredFields`·`restoreMissingDocumentFields`)은
 *   알 수 없었다. 그래서 저장값 복원·병합이 `null` 만 보고 기존 저장값을 되살리거나(오염 부활)
 *   경합을 기존값으로 해소했다. 공개 `structured` 64키 계약은 바꿀 수 없으므로, 파싱 시점의
 *   판정 객체를 `WeakMap`(모듈 내부)으로 그 `structured` 객체에 붙여 같은 프로세스의 저장 계층에만
 *   전달한다 — JSON 직렬화·공개 반환에는 나타나지 않는다(P-3: 공개 invariants 불변).
 *
 * 상태별 저장 처리(조건 ①):
 *   · resolved      : 신규 확정값이 저장값을 대신한다.
 *   · not-applicable: 업무 비적용 — 기존 저장값을 되살리지 않는다(비운다).
 *   · excluded      : 배제된 근거의 기존값 복원 금지 — 비운다.
 *   · conflict      : 경합 — 기존값으로 해소·승격하지 않는다(비운다).
 *   · undetermined  : 미확정 — 기존값을 검증 없이 확정값으로 승격하지 않는다(비운다).
 *   · absent        : 원문에 없음 — 원문 판독이 완전하면 신규 값 없음, 원문 불완전·실행 실패면
 *                     기존값 복원을 허용한다(sourceReadComplete=false, restore 경로).
 */
import type { FieldDecision } from "./structured-decisions";
import type { TreasuryBondEventDecision } from "./treasury-bond-event";

export interface RecipientAllocationDecisionView {
  readonly status: string;
  readonly reason?: string;
}

export interface InternalFieldDecisions {
  readonly conversionPrice?: FieldDecision<number> | null;
  readonly conversionShares?: FieldDecision<number> | null;
  readonly funding?: FieldDecision<number> | null;
  readonly treasuryBondEvent?: TreasuryBondEventDecision | null;
  /** v2.2.6(U-R2a): 대상자 배정 판정(경합·복제·오염 구분). */
  readonly recipientAllocation?: RecipientAllocationDecisionView | null;
  /** 원문을 끝까지 읽어 파싱이 끝났는가 — false 면 원문 불완전·실행 실패(기존값 복원 허용). */
  readonly sourceReadComplete?: boolean;
  /** 파싱 실패 사유(없으면 null). */
  readonly parseFailure?: string | null;
}

const registry = new WeakMap<object, InternalFieldDecisions>();

export function attachInternalDecisions(
  structured: object | null | undefined,
  decisions: InternalFieldDecisions,
): void {
  if (!structured || typeof structured !== "object") return;
  registry.set(structured, decisions);
}

export function internalDecisionsOf(structured: object | null | undefined): InternalFieldDecisions | null {
  if (!structured || typeof structured !== "object") return null;
  return registry.get(structured) ?? null;
}

/**
 * 저장값을 남기면 안 되는 판정 상태 — 업무 비적용·배제·경합·미확정.
 * (`absent` 는 여기 넣지 않는다: 원문 판독이 완전해도 "원문에 없는 값"은 기존값 유지 계약이 있다.)
 */
export function decisionClearsStoredValue(status: string | null | undefined): boolean {
  // `not-applicable` 는 스칼라 필드에서 저장값 삭제 근거로 쓰지 않는다 — 판정의 적용 범위(예: 전환주식수
  // 판정)와 필드(신주 수)가 1:1이 아닐 수 있다. 사건 적용성 필드(자기사채 취득·매도)는 별도로
  // "resolved 가 아니면 비운다"를 쓴다.
  return status === "excluded" || status === "conflict" || status === "undetermined";
}

/** resolved 판정이면 저장값을 강제로 새 확정값으로 바꿔야 하는가. */
export function decisionOverridesStoredValue(status: string | null | undefined): boolean {
  return status === "resolved";
}
