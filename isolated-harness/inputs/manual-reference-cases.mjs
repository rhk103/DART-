/**
 * 수동 기준 사례 (manual-reference) — 제품 정규식·산식을 공유하지 않는 손 계산 기준값.
 *
 * 1) CE-10 / CE-V2-12 숫자 토큰 기대 (설계 v2 03 §4 tokenOf 수정안 표에서 손으로 옮긴 리터럴).
 *    - v2.1 에는 공개된 tokenOf/hasEvidenceToken API 가 없어 제품 실행 대상이 아니다(입력·기대 데이터만 보존).
 * 2) 손 계산 산술 기준 (설계·감사 문서의 수식 재계산 — q01 등 실행 결과와 대조 가능).
 */

export const TOKEN_MANUAL_CASES = [
  { id: "CE-10-a", input: "발행가액은 1,869.", expectedTokens: ["1,869"], note: "끝 마침표가 토큰을 끊지 않는다(v1 결함: [])" },
  { id: "CE-10-b", input: "할인율 -10%", expectedTokens: ["-10%"], note: "부호 캡처(v1 결함: [\"10%\"])" },
  { id: "CE-10-c", input: "| (51,869)", expectedTokens: ["51,869"], note: "괄호는 토큰 밖; 값 51869 ≠ 1869 이므로 findToken(\"1,869\") 불일치" },
  { id: "CE-10-d", input: "| 1,869,621", expectedTokens: ["1,869,621"], note: "자릿수 콤마는 한 토큰" },
  { id: "CE-10-e", input: "| 1,869.5", expectedTokens: ["1,869.5"], note: "소수점" },
  { id: "CE-10-f", input: "| 1,869", expectedTokens: ["1,869"], note: "기본형" },
  { id: "CE-10-g", input: "100.00%", expectedTokens: ["100.00%"], note: "값 100 ≠ 0 — 0% 부분 일치 금지" },
  { id: "CE-V2-12-a", input: "1,869, 621", expectedTokens: ["1,869", "621"], note: "쉼표 뒤 공백이 다른 토큰(설계 NUM_TOKEN_RE 결함: [\"1,869,\",\"621\"])" },
  { id: "CE-V2-12-b", input: "제317-1회", expectedTokens: ["317", "1"], note: "회차 표기는 숫자 토큰 2개(설계 NUM_TOKEN_RE 결함: [\"317\",\"1\"])" },
];

export const MANUAL_ARITHMETIC_CASES = [
  { id: "ARITH-390B-x-0.30pct", expression: "390,000,000,000 × 0.30%", expected: 1170000000, note: "callOption.maxAmount(20251124000234·20251127001280)와 일치 — 현재 조달금액×과거 비율 파생" },
  { id: "ARITH-260B-x-0.30pct", expression: "260,000,000,000 × 0.30%", expected: 780000000, note: "20261207000311 callOption.maxAmount 와 일치" },
  { id: "ARITH-175122-x-228985", expression: "175,122 × 228,985", expected: 40100311170, note: "q01: 정정 전 기재 40,098,370,770 은 오기; 40B 대비 0.250778%" },
  { id: "ARITH-3625-x-228985", expression: "3,625 × 228,985", expected: 830070625, note: "최종 채택 가격×수량 — 조달금액 40B 와 97.9% 어긋남(수량 재검증 없음)" },
  { id: "ARITH-1234567-x-900", expression: "1,234,567 × 900", expected: 1111110300, note: "CE-13 A 변형의 목적금액과 정확히 일치(인용 주식수 오염 경로)" },
  { id: "ARITH-2000000-x-900", expression: "2,000,000 × 900", expected: 1800000000, note: "CE-13 B 변형(호스트 정상 주식수×발행가)" },
  { id: "ARITH-92768-x-649375", expression: "92,768 × 649,375", expected: 60241220000, note: "20201014000275 resolvedConvertibleShares=649,375 의 최초 출처(60B 대비 0.402% ≤ 0.5%)" },
  { id: "ARITH-4x-0.30pct-fee", expression: "인수대가 = 인수금액의 0.30% (예: 75,000,000,000 × 0.30%)", expected: 225000000, note: "실문서의 0.30% 는 call option 한도가 아니라 인수(주선)인 인수대가 비율" },
];
