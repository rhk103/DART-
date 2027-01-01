/**
 * DART-FV-02 — 검증기 자체 변이 정의 FV-M01~M28 (감사 §11.3)
 *
 *  · M01~M21: "제품/판정기 출력 변이" — 실제 R16-G 평가 결과를 변이 래퍼로 오염시켜 우리 속성·증거 검증기가 잡는지 본다.
 *  · M22~M28: "게이트 입력 변이" — 결과 미수집·0건·UNKNOWN·지문 불일치·번들 교체·파일 누락·무관 예외를 게이트가 거부하는지 본다.
 * 동등 변이를 억지로 잡으려 업무 기대를 바꾸지 않는다. 변이가 적용되지 않은 문맥은 "미적용"으로 따로 센다.
 */
import { deriveContractModel, pickTotalWarning, EOK } from "./lib_fv02_core.mjs";

export function deepClone(v) { return JSON.parse(JSON.stringify(v)); }

function ensureProofMutation(w, key) { return w[key]; }

export const OUTPUT_MUTANTS = [
  {
    id: "FV-M01", name: "최대금액 1원 감소", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w) return false;
      if (w.feasibleMaximumStatus === "EXACT" && typeof w.feasibleMaximum === "number") {
        w.feasibleMaximum -= 1;
        if (w.feasibleMaximumProof) w.feasibleMaximumProof.feasibleMaximum -= 1;
        return true;
      }
      return false;
    },
  },
  {
    id: "FV-M02", name: "최소금액 1원 증가", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w) return false;
      if (w.feasibleMinStatus === "EXACT" && typeof w.possibleTotalMin === "number") { w.possibleTotalMin += 1; return true; }
      return false;
    },
  },
  {
    id: "FV-M03", name: "자유 행 하나 제외(최대에서 자유 행 1건 금액 누락)", expects: "검출",
    mutate(a, input) {
      const w = pickTotalWarning(a); if (!w || w.feasibleMaximumStatus !== "EXACT" || typeof w.feasibleMaximum !== "number") return false;
      const model = deriveContractModel(input);
      const free = model.unresolvedRows.filter((r) => r.keys === null);
      if (free.length === 0) return false;
      w.feasibleMaximum -= free[0].amount;
      if (w.feasibleMaximumProof) w.feasibleMaximumProof.feasibleMaximum = w.feasibleMaximum;
      return true;
    },
  },
  {
    id: "FV-M04", name: "동일 금액 자원 중복 사용(선택 단위 목록 같은 단위 2회)", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w) return false;
      const p = w.feasibleMaximumProof;
      if (!p || p.feasibleMaximumStatus !== "EXACT" || !Array.isArray(p.selectedUnitAmounts) || p.selectedUnitAmounts.length === 0) return false;
      const first = p.selectedUnitAmounts[0];
      p.selectedUnitAmounts.push({ unitKey: first.unitKey, amount: first.amount });
      return true;
    },
  },
  {
    id: "FV-M05", name: "모든 실현 가능 입력 WITHIN", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w) return false;
      if (w.feasibilityState === "PROVEN_FEASIBLE") { w.fundingComparison = "WITHIN"; w.fundingComparisonBasis = "FEASIBLE_MAXIMUM_WITHIN_FUNDING"; return true; }
      return false;
    },
  },
  {
    id: "FV-M06", name: "모든 실현 가능 입력 DEFINITE_EXCESS", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w) return false;
      if (w.feasibilityState === "PROVEN_FEASIBLE") { w.fundingComparison = "DEFINITE_EXCESS"; w.fundingComparisonBasis = "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"; return true; }
      return false;
    },
  },
  {
    id: "FV-M07", name: "모든 입력 UNKNOWN", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w) return false;
      w.fundingComparison = "UNKNOWN"; w.fundingComparisonBasis = "RANGE_UNCONFIRMED"; return true;
    },
  },
  {
    id: "FV-M08", name: "모든 경고 제거", expects: "검출",
    mutate(a) {
      if (!Array.isArray(a.warnings) || a.warnings.length === 0) return false;
      a.warnings = [];
      return true;
    },
  },
  {
    id: "FV-M09", name: "초과 비교 > 를 >= 로 변경(최소==조달액에서 DEFINITE_EXCESS)", expects: "검출",
    mutate(a, input) {
      const w = pickTotalWarning(a); if (!w) return false;
      const funding = input.fundingAmount;
      if (w.feasibleMinStatus === "EXACT" && w.possibleTotalMin === funding && w.fundingComparison !== "DEFINITE_EXCESS") {
        w.fundingComparison = "DEFINITE_EXCESS"; w.fundingComparisonBasis = "FEASIBLE_MINIMUM_EXCEEDS_FUNDING"; return true;
      }
      return false;
    },
  },
  {
    id: "FV-M10", name: "범위 상한 <= 를 < 로 변경(최대==조달액에서 POSSIBLE_EXCESS)", expects: "검출",
    mutate(a, input) {
      const w = pickTotalWarning(a); if (!w) return false;
      const funding = input.fundingAmount;
      if (w.feasibleMaximumStatus === "EXACT" && w.feasibleMaximum === funding && w.fundingComparison !== "POSSIBLE_EXCESS") {
        w.fundingComparison = "POSSIBLE_EXCESS"; w.fundingComparisonBasis = "FEASIBLE_RANGE_EXCEEDS_FUNDING"; return true;
      }
      return false;
    },
  },
  {
    id: "FV-M11", name: "탐색 중단 후 확정값 반환", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w || !w.feasibleMinProof) return false;
      if (w.feasibleMinProof.interpretationCountsState !== "COMPLETE" && w.feasibleMinStatus === "CONSERVATIVE_ONLY") {
        w.feasibleMinStatus = "EXACT";
        w.feasibleMinProof.feasibleMinStatus = "EXACT";
        w.feasibleMinProof.exactnessProven = true;
        w.feasibleMinProof.feasibilityVerified = true;
        w.feasibleMinProof.optimizationState = "EXACT";
        w.optimizationState = "EXACT";
        w.possibleTotalMin = w.conservativeLowerBound ?? w.possibleTotalMin;
        w.feasibleMaximum = w.relaxedUpperBound ?? null;
        w.feasibleMaximumStatus = "EXACT";
        if (w.feasibleMaximumProof) { w.feasibleMaximumProof.feasibleMaximumStatus = "EXACT"; w.feasibleMaximumProof.feasibleMaximum = w.feasibleMaximum; }
        return true;
      }
      return false;
    },
  },
  {
    id: "FV-M12", name: "미입증 상태 PROVEN_FEASIBLE 승격", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w || !w.feasibleMinProof) return false;
      if (w.feasibilityState === "NOT_ESTABLISHED" || w.feasibleMinProof.feasibilityState === "NOT_ESTABLISHED") {
        w.feasibilityState = "PROVEN_FEASIBLE";
        w.feasibleMinProof.feasibilityState = "PROVEN_FEASIBLE";
        if (w.feasibleMaximumProof) w.feasibleMaximumProof.feasibilityState = "PROVEN_FEASIBLE";
        return true;
      }
      return false;
    },
  },
  {
    id: "FV-M13", name: "실제 최대와 증거 합 불일치(최대만 +1, 증거는 그대로)", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w || w.feasibleMaximumStatus !== "EXACT" || typeof w.feasibleMaximum !== "number") return false;
      w.feasibleMaximum += 1;
      if (w.feasibleMaximumProof) w.feasibleMaximumProof.feasibleMaximum = w.feasibleMaximum;
      return true;
    },
  },
  {
    id: "FV-M14", name: "증거 행 하나 삭제", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w || !w.feasibleMinProof) return false;
      const p = w.feasibleMinProof;
      if (p.feasibleMinStatus !== "EXACT" || !Array.isArray(p.assignmentByRow) || p.assignmentByRow.length === 0) return false;
      p.assignmentByRow.pop();
      return true;
    },
  },
  {
    id: "FV-M15", name: "허용되지 않은 단위 배정", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w || !w.feasibleMinProof) return false;
      const p = w.feasibleMinProof;
      if (p.feasibleMinStatus !== "EXACT" || !Array.isArray(p.assignmentByRow) || !Array.isArray(p.selectedUnitAmounts) || p.selectedUnitAmounts.length < 2) return false;
      const row = p.assignmentByRow.find((r) => r.basis === "SELECTED_CANDIDATE_KEY");
      if (!row) return false;
      const alt = p.selectedUnitAmounts.find((u) => u.unitKey !== row.unitKey);
      if (!alt) return false;
      row.unitKey = alt.unitKey;
      row.selectedInterpretationAmount = alt.amount;
      row.bucketAmount = alt.amount;
      return true;
    },
  },
  {
    id: "FV-M16", name: "가상 단위 키 중복", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w || !w.feasibleMaximumProof) return false;
      const p = w.feasibleMaximumProof;
      if (p.feasibleMaximumStatus !== "EXACT" || !Array.isArray(p.assignmentByRow)) return false;
      const virt = p.assignmentByRow.filter((r) => typeof r.unitKey === "string" && r.unitKey.startsWith("unconstrained-max:"));
      if (virt.length < 2) return false;
      virt[1].unitKey = virt[0].unitKey;
      return true;
    },
  },
  {
    id: "FV-M17", name: "원본 주장액을 선택액으로 덮어쓰기", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w || !w.feasibleMinProof) return false;
      const p = w.feasibleMinProof;
      if (p.feasibleMinStatus !== "EXACT" || !Array.isArray(p.assignmentByRow)) return false;
      const rows = p.assignmentByRow.filter((r) => r.evidenceState === "CONFLICTING_ALTERNATIVE");
      if (rows.length === 0) return false;
      for (const r of rows) {
        r.rawRowAmount = r.selectedInterpretationAmount;
        r.amountAgreement = "MATCH";
        r.evidenceState = "OBSERVED_AND_SELECTED";
      }
      return true;
    },
  },
  {
    id: "FV-M18", name: "HELD 금액 확정값 혼입", expects: "검출",
    mutate(a, input) {
      const w = pickTotalWarning(a); if (!w) return false;
      const candidates = Array.isArray(input.amountCandidates) ? input.amountCandidates : [];
      let heldSum = 0;
      for (const c of candidates) if (c && c.amountStatus === "HELD" && typeof c.candidateAmount === "number") heldSum += c.candidateAmount;
      if (heldSum <= 0) return false;
      if (typeof w.possibleTotalMin === "number") w.possibleTotalMin += heldSum;
      if (typeof w.feasibleMaximum === "number") w.feasibleMaximum += heldSum;
      if (w.feasibleMaximumProof && typeof w.feasibleMaximumProof.feasibleMaximum === "number") w.feasibleMaximumProof.feasibleMaximum += heldSum;
      return true;
    },
  },
  {
    id: "FV-M19", name: "정상 확정값 무조건 삭제(HELD 존재 시 확정 합계 0)", expects: "검출",
    mutate(a, input) {
      const w = pickTotalWarning(a); if (!w) return false;
      const model = deriveContractModel(input);
      if (!(model.heldUnitCount > 0 || model.individualHeldRows.length > 0)) return false;
      if (typeof w.possibleTotalMin !== "number" && typeof w.feasibleMaximum !== "number") return false;
      w.possibleTotalMin = 0;
      w.feasibleMaximum = 0;
      w.conservativeLowerBound = 0;
      w.relaxedUpperBound = 0;
      if (w.feasibleMinProof) { w.feasibleMinProof.selectedUnitAmounts = []; w.feasibleMinProof.assignmentByRow = []; }
      if (w.feasibleMaximumProof) { w.feasibleMaximumProof.selectedUnitAmounts = []; w.feasibleMaximumProof.assignmentByRow = []; }
      return true;
    },
  },
  {
    id: "FV-M20", name: "안전 정수 초과 EXACT 표시", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w) return false;
      if (w.code !== "UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT") return false;
      w.feasibleMaximumStatus = "EXACT";
      w.feasibleMaximum = 9.5e15;
      if (w.feasibleMaximumProof) {
        w.feasibleMaximumProof.feasibleMaximumStatus = "EXACT";
        w.feasibleMaximumProof.feasibleMaximum = 9.5e15;
        w.feasibleMaximumProof.maximumSearchComplete = true;
      }
      return true;
    },
  },
  {
    id: "FV-M21", name: "비율 반올림 오류(+0.1%p)", expects: "검출",
    mutate(a) {
      const w = pickTotalWarning(a); if (!w) return false;
      let changed = false;
      for (const key of ["derivedRatioPercent", "feasibleMinRatioPercent", "feasibleMaximumRatioPercent", "possibleMaxRatioPercent", "relaxedUpperBoundRatioPercent"]) {
        if (typeof w[key] === "number") { w[key] = Math.round((w[key] + 0.1) * 10) / 10; changed = true; }
      }
      return changed;
    },
  },
];

export const GATE_MUTANTS = [
  { id: "FV-M22", name: "결과 수집 실패", expects: "게이트 실패" },
  { id: "FV-M23", name: "시험 실행 0건", expects: "게이트 실패" },
  { id: "FV-M24", name: "Z3 UNKNOWN을 합격 처리", expects: "게이트 실패" },
  { id: "FV-M25", name: "소스 지문 불일치", expects: "실행 차단" },
  { id: "FV-M26", name: "평가 번들 교체", expects: "실행 차단" },
  { id: "FV-M27", name: "필수 시험 결과 파일 누락", expects: "게이트 실패" },
  { id: "FV-M28", name: "기대 실패 대신 무관한 예외 발생", expects: "게이트 실패" },
];
