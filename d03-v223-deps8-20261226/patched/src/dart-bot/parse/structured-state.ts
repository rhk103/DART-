/**
 * 구조화 추출 상태 — 단계들이 채워 가는 값 묶음의 **타입 정본**.
 *
 * 왜 —
 *   단계 모듈(`structured-fields/`)은 서로를 직접 부르지 않는다. 앞 단계가 남긴 값은 이 타입의
 *   필드로만 건너간다. 그래서 "어떤 값이 어느 단계에서 왔는가"가 타입으로 드러나고, 단계를
 *   재배치할 때 빠진 의존성이 컴파일 단계에서 잡힌다.
 *
 * 계약 —
 *   · `StructuredContext`(문서 판별) + 단계별 산출 타입의 교집합이다.
 *   · 값을 더하지 않는다 — 필드를 늘리려면 해당 단계의 반환 객체에 넣는다.
 */
import type { StructuredContext } from "./structured-context";
import type { Correction } from "./structured-fields/correction";
import type { ConversionRestrictions, ConversionTerms } from "./structured-fields/conversion";
import type {
  FundingCandidates,
  FundingResolution,
  FundsPurpose,
} from "./structured-fields/funding";
import type { IssuanceNumbers, IssuancePrices, IssuanceResult } from "./structured-fields/issuance";
import type { Recipients } from "./structured-fields/recipients";
import type { TreasuryBonds } from "./structured-fields/treasury-bond";

export type StructuredState = StructuredContext
  & IssuancePrices
  & FundsPurpose
  & FundingCandidates
  & IssuanceNumbers
  & Correction
  & ConversionRestrictions
  & IssuanceResult
  & TreasuryBonds
  & Recipients
  & FundingResolution
  & ConversionTerms;
