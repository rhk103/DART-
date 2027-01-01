/**
 * DART-FV-02 — 배정 증거 독립 검증기 verifyFinancialWitness (EXT-FV01-03 W01~W12)
 *
 * 입력은 원시 extracted 에서 독립 도출한 계약 모델(lib_fv02_core.deriveContractModel)과
 * 제품이 반환한 proof(feasibleMinProof | feasibleMaximumProof) 이다.
 * 제품 내부 계산을 재사용하지 않고, "증거가 원래 입력과 업무 계약을 실제로 설명하는가"만 재구성한다.
 */
export const WITNESS_RULES = ["W01", "W02", "W03", "W04", "W05", "W06", "W07", "W08", "W09", "W11", "W12"];

function obligationList(model) {
  const obligations = [];
  // 확정 단위(명시 금액 주장이 있는 단위): 모든 단위 행이 배정 증거를 가져야 한다(금액 미기재·HELD 행 포함).
  for (const u of model.units) {
    if (u.explicitAmounts.length === 0) continue; // 명시 금액 주장이 없는 단위는 선택 단위가 아니므로 증거 의무 없음
    for (const idx of u.rows) {
      const row = model.jointRows.find((r) => r.index === idx);
      obligations.push({
        index: idx, rowRef: row.rowRef, basis: "PROVEN_UNIT", unitKey: u.unitKey,
        raw: row.explicit, possibleKeys: null, free: false,
      });
    }
  }
  for (const u of model.unresolvedRows) {
    obligations.push({
      index: u.index, rowRef: u.rowRef, basis: u.keys === null ? "UNCONSTRAINED" : "SELECTED_CANDIDATE_KEY",
      unitKey: null, raw: u.amount, possibleKeys: u.keys, free: u.keys === null,
    });
  }
  return obligations;
}

function isSafeInt(v) { return typeof v === "number" && Number.isSafeInteger(v); }

/**
 * @param {object} input { model, proof, kind: 'MIN'|'MAX', productTotal (전체 합계 숫자) }
 * @returns {{ok:boolean, violations:Array<{rule:string, detail:string}>}}
 */
export function verifyFinancialWitness({ model, proof, kind, productTotal }) {
  const violations = [];
  const add = (rule, detail) => violations.push({ rule, detail: String(detail) });
  if (!proof) { add("W12", "proof object missing"); return { ok: false, violations }; }

  const obligations = obligationList(model);
  const individualSum = model.individualPositiveSum;
  const status = kind === "MIN" ? proof.feasibleMinStatus : proof.feasibleMaximumStatus;
  const selected = Array.isArray(proof.selectedUnitAmounts) ? proof.selectedUnitAmounts : [];
  const assignment = Array.isArray(proof.assignmentByRow) ? proof.assignmentByRow : [];

  /* W11/W12 — 미확정·산술 실패·증거 없는 EXACT 금지 (상태 수준 규칙, 모든 kind 공통) */
  const arithMin = kind === "MIN" ? (proof.arithmeticUnrepresentableInterpretations ?? 0) : (proof.interpretationArithmeticUnrepresentable ?? 0);
  const arithMax = kind === "MAX" ? (proof.arithmeticUnrepresentableInterpretations ?? 0) : 0;
  if (kind === "MAX") {
    if (status === "EXACT") {
      if (proof.maximumSearchComplete !== true) add("W12", "MAX EXACT without maximumSearchComplete");
      if ((proof.interpretationArithmeticUnrepresentable ?? 0) > 0 || (proof.arithmeticUnrepresentableInterpretations ?? 0) > 0) {
        add("W11", `MAX EXACT with arithmeticUnrepresentable=${proof.interpretationArithmeticUnrepresentable}/${proof.arithmeticUnrepresentableInterpretations}`);
      }
      if (!isSafeInt(proof.feasibleMaximum)) add("W11", `MAX EXACT with unsafe/non-number feasibleMaximum=${proof.feasibleMaximum}`);
    } else if (status === "UNCONFIRMED") {
      if (proof.feasibleMaximum !== null) add("W11", `MAX UNCONFIRMED with numeric feasibleMaximum=${proof.feasibleMaximum}`);
      if (assignment.length > 0 || selected.length > 0) add("W11", "MAX non-EXACT proof exposes selectedUnitAmounts/assignmentByRow");
    } else if (status === "RELAXED_UPPER_BOUND") {
      if (proof.feasibleMaximum !== null) add("W11", `MAX RELAXED_UPPER_BOUND with numeric feasibleMaximum=${proof.feasibleMaximum}`);
      if (assignment.length > 0 || selected.length > 0) add("W11", "MAX RELAXED_UPPER_BOUND proof exposes selectedUnitAmounts/assignmentByRow");
    } else {
      add("W11", `unknown max status ${status}`);
    }
  } else {
    if (status === "EXACT") {
      if (proof.exactnessProven !== true || proof.feasibilityVerified !== true) add("W12", "MIN EXACT without exactnessProven/feasibilityVerified");
      if (proof.interpretationCountsState !== "COMPLETE") add("W12", `MIN EXACT with interpretationCountsState=${proof.interpretationCountsState}`);
      if (!(proof.acceptedInterpretations >= 1)) add("W12", `MIN EXACT with acceptedInterpretations=${proof.acceptedInterpretations}`);
      if (!isSafeInt(productTotal)) add("W11", `MIN EXACT with unsafe/non-number possibleTotalMin=${productTotal}`);
      if ((proof.searchSteps ?? 0) > (proof.searchBudget ?? 0) && proof.searchBudgetWasCapped !== true) add("W11", "MIN EXACT with searchSteps > searchBudget");
    } else if (status === "CONSERVATIVE_ONLY") {
      if (proof.exactnessProven === true) add("W11", "MIN CONSERVATIVE_ONLY with exactnessProven=true");
      if (assignment.length > 0 || selected.length > 0) add("W11", "MIN CONSERVATIVE_ONLY proof exposes selectedUnitAmounts/assignmentByRow");
    } else {
      add("W11", `unknown min status ${status}`);
    }
  }
  if (status !== "EXACT") {
    return { ok: violations.length === 0, violations };
  }

  /* 이하 EXACT 증거 본문 검증 */
  if (obligations.length > 0 && (assignment.length === 0 || selected.length === 0)) {
    add("W12", `EXACT with ${obligations.length} row obligations but empty witness (selected=${selected.length}, assignment=${assignment.length})`);
  }

  // W09a — selectedUnitAmounts 단위 키 유일성(중복 금액 단위 금지)
  const selectedByKey = new Map();
  for (const u of selected) {
    if (selectedByKey.has(u.unitKey)) add("W09", `duplicate selected unitKey ${u.unitKey}`);
    selectedByKey.set(u.unitKey, u.amount);
    if (!isSafeInt(u.amount)) add("W06", `non-safe selected unit amount ${u.unitKey}=${u.amount}`);
  }

  // 행 의무 지도(rowRef → 의무 목록)
  const obligationsByRef = new Map();
  for (const o of obligations) {
    const list = obligationsByRef.get(o.rowRef) ?? [];
    list.push(o);
    obligationsByRef.set(o.rowRef, list);
  }
  const assignmentByRef = new Map();
  for (const a of assignment) {
    const list = assignmentByRef.get(a.rowRef) ?? [];
    list.push(a);
    assignmentByRef.set(a.rowRef, list);
  }

  // W01 완전성 — 의무 행 누락 금지 / 의무 없는 행 배정 금지
  for (const [ref, obs] of obligationsByRef) {
    const got = assignmentByRef.get(ref)?.length ?? 0;
    if (got < obs.length) add("W01", `row ${ref}: obligations=${obs.length} assigned=${got} (missing ${obs.length - got})`);
    if (got > obs.length) add("W02", `row ${ref}: obligations=${obs.length} assigned=${got} (duplicate assignment)`);
  }
  for (const [ref, arr] of assignmentByRef) {
    if (!obligationsByRef.has(ref)) add("W01", `assignment for unknown row ${ref} (x${arr.length})`);
  }

  // 행별 상세 규칙(W03/W04/W05/W08)
  for (const a of assignment) {
    const obs = obligationsByRef.get(a.rowRef) ?? [];
    const ub = a.unitKey;
    // W03 선택 단위 존재
    if (typeof ub !== "string" || !selectedByKey.has(ub)) add("W03", `row ${a.rowRef}: unitKey ${ub} not in selectedUnitAmounts`);
    const unitAmount = selectedByKey.get(ub);
    // W05 단위 금액 일치·별칭 일치
    if (a.bucketAmount !== a.selectedInterpretationAmount) add("W05", `row ${a.rowRef}: bucketAmount ${a.bucketAmount} != selectedInterpretationAmount ${a.selectedInterpretationAmount}`);
    if (unitAmount !== undefined && a.selectedInterpretationAmount !== unitAmount) add("W05", `row ${a.rowRef}: selectedInterpretationAmount ${a.selectedInterpretationAmount} != unit amount ${unitAmount}`);
    if (unitAmount !== undefined && a.bucketAmount !== unitAmount) add("W05", `row ${a.rowRef}: bucketAmount ${a.bucketAmount} != unit amount ${unitAmount}`);
    // 의무와 매칭(동일 rowRef 의무가 1건일 때 상세 대조; 중복 의무는 개별 식별 불가 → W01/W02 로만)
    if (obs.length === 1) {
      const o = obs[0];
      // W04 허용 단위
      if (o.basis === "PROVEN_UNIT") {
        if (ub !== o.unitKey) add("W04", `row ${a.rowRef}: PROVEN_UNIT assigned ${ub}, expected ${o.unitKey}`);
        if (a.basis !== "PROVEN_UNIT") add("W04", `row ${a.rowRef}: proven unit row has basis ${a.basis}`);
      } else if (o.basis === "SELECTED_CANDIDATE_KEY") {
        if (!o.possibleKeys.includes(ub)) add("W04", `row ${a.rowRef}: unitKey ${ub} not allowed (possible ${o.possibleKeys.join("|")})`);
        if (a.basis !== "SELECTED_CANDIDATE_KEY") add("W04", `row ${a.rowRef}: candidate row has basis ${a.basis}`);
      } else { // UNCONSTRAINED
        if (a.basis !== "UNCONSTRAINED") add("W04", `row ${a.rowRef}: free row has basis ${a.basis}`);
        const allowedVirtual = kind === "MAX" ? /^unconstrained-max:\d+#\d+$/.test(String(ub)) : String(ub) === `unconstrained:${o.raw}`;
        const sameAmountSelected = unitAmount === o.raw;
        if (!allowedVirtual && !sameAmountSelected) add("W04", `row ${a.rowRef}: free row unit ${ub} neither same-amount selected unit nor allowed virtual key (kind ${kind})`);
      }
      // W08 원본 주장액·선택 해석액 분리
      if (a.rawRowAmount !== o.raw) add("W08", `row ${a.rowRef}: rawRowAmount ${a.rawRowAmount} != original observed ${o.raw}`);
      const expectedAgreement = o.raw === null ? "UNKNOWN" : (o.raw === a.selectedInterpretationAmount ? "MATCH" : "DIFFERENT");
      if (a.amountAgreement !== expectedAgreement) add("W08", `row ${a.rowRef}: amountAgreement ${a.amountAgreement} != ${expectedAgreement} (raw ${o.raw}, selected ${a.selectedInterpretationAmount})`);
      let expectedEvidence;
      if (o.basis === "PROVEN_UNIT") {
        expectedEvidence = o.raw === null ? "UNIT_ASSIGNED_AMOUNT_UNOBSERVED" : (o.raw === a.selectedInterpretationAmount ? "OBSERVED_AND_SELECTED" : "CONFLICTING_ALTERNATIVE");
      } else if (o.basis === "SELECTED_CANDIDATE_KEY") expectedEvidence = "CANDIDATE_ASSIGNMENT";
      else expectedEvidence = "UNCONSTRAINED_ASSIGNMENT";
      if (a.evidenceState !== expectedEvidence) add("W08", `row ${a.rowRef}: evidenceState ${a.evidenceState} != ${expectedEvidence}`);
    }
  }

  // W06/W07/W09 — 단위 합계·미사용 단위·가상 키 구조
  let sum = 0;
  for (const u of selected) sum += u.amount;
  const usedKeys = new Set(assignment.map((a) => a.unitKey));
  for (const u of selected) {
    if (!usedKeys.has(u.unitKey)) add("W07", `selected unit ${u.unitKey} (${u.amount}) not referenced by any assignment row (unused unit counted?)`);
  }
  if (individualSum === null) add("W06", "individualSum unsafe/unavailable");
  else if (productTotal !== sum + individualSum) {
    add("W06", `witness sum ${sum} + individual ${individualSum} = ${sum + individualSum} != product total ${productTotal}`);
  }

  // W09 가상 단위 키 유일성·참조 무결성
  const freeObligations = obligations.filter((o) => o.free);
  if (kind === "MAX") {
    const virtual = selected.filter((u) => String(u.unitKey).startsWith("unconstrained-max:"));
    if (virtual.length !== freeObligations.length) add("W09", `MAX virtual unit count ${virtual.length} != free rows ${freeObligations.length}`);
    const seenIdx = new Set();
    for (const u of virtual) {
      const m = /^unconstrained-max:(\d+)#(\d+)$/.exec(String(u.unitKey));
      if (!m) { add("W09", `bad virtual max key ${u.unitKey}`); continue; }
      if (Number(m[1]) !== u.amount) add("W09", `virtual max key ${u.unitKey} amount mismatch ${u.amount}`);
      if (seenIdx.has(m[2])) add("W09", `duplicate virtual max index #${m[2]} (${u.unitKey})`);
      seenIdx.add(m[2]);
    }
    const freeAssigned = assignment.filter((a) => freeObligations.some((o) => o.rowRef === a.rowRef));
    const keys = freeAssigned.map((a) => a.unitKey);
    if (new Set(keys).size !== keys.length) add("W09", `MAX free rows share virtual unit key: ${keys.join(",")}`);
    for (const a of freeAssigned) if (!/^unconstrained-max:\d+#\d+$/.test(String(a.unitKey))) add("W09", `MAX free row ${a.rowRef} unit ${a.unitKey} not an unconstrained-max virtual key`);
  } else {
    const virtual = selected.filter((u) => String(u.unitKey).startsWith("unconstrained:"));
    const seenAmounts = new Set();
    for (const u of virtual) {
      const m = /^unconstrained:(\d+)$/.exec(String(u.unitKey));
      if (!m) { add("W09", `bad virtual min key ${u.unitKey}`); continue; }
      if (Number(m[1]) !== u.amount) add("W09", `virtual min key ${u.unitKey} amount mismatch ${u.amount}`);
      if (seenAmounts.has(m[1])) add("W09", `duplicate virtual min unit for amount ${m[1]}`);
      seenAmounts.add(m[1]);
    }
    // 같은 금액 자유 행은 하나의 가상 단위(또는 같은 금액 선택 단위)를 공유해야 한다
    const byAmount = new Map();
    for (const o of freeObligations) {
      const list = byAmount.get(o.raw) ?? [];
      list.push(o);
      byAmount.set(o.raw, list);
    }
    for (const [amount, list] of byAmount) {
      const refs = new Set(list.map((o) => o.rowRef));
      const units = new Set(assignment.filter((a) => refs.has(a.rowRef)).map((a) => a.unitKey));
      if (units.size > 1) add("W09", `MIN free rows of amount ${amount} use ${units.size} distinct units (${[...units].join(",")})`);
      for (const ub of units) {
        if (String(ub).startsWith("unconstrained:") && selectedByKey.get(ub) !== amount) add("W09", `MIN virtual unit ${ub} amount ${selectedByKey.get(ub)} != free amount ${amount}`);
      }
    }
  }

  // 단위 금액 주장표(unitAmountClaims) 대조 — min proof 전용 필드
  //   계약: selectedAmount 는 '확정·충돌 단위 선택(selectedUnits)'에서 이 단위에 고른 금액이다.
  //   명시 금액 주장이 없는 단위(HELD·미기재만 있는 단위)는 선택 대상이 아니므로 null 이 기대값이다
  //   (그 키가 배정 탐색에서 새 단위 키로 재사용돼 selectedUnitAmounts 에 나타나더라도 주장표의 선택값은 null).
  if (kind === "MIN" && Array.isArray(proof.unitAmountClaims)) {
    for (const claim of proof.unitAmountClaims) {
      const unit = model.units.find((u) => u.unitKey === claim.unitKey);
      if (!unit) { add("W08", `unitAmountClaims unknown unit ${claim.unitKey}`); continue; }
      if (JSON.stringify([...claim.observedAmounts].sort((a, b) => a - b)) !== JSON.stringify(unit.explicitAmounts)) {
        add("W08", `unit ${claim.unitKey} observedAmounts ${JSON.stringify(claim.observedAmounts)} != model ${JSON.stringify(unit.explicitAmounts)}`);
      }
      const isFixed = model.fixedUnits.some((u) => u.unitKey === claim.unitKey);
      const isConflict = model.conflictUnits.some((u) => u.unitKey === claim.unitKey);
      const expectedSelected = (isFixed || isConflict) ? (selectedByKey.has(claim.unitKey) ? selectedByKey.get(claim.unitKey) : null) : null;
      if (claim.selectedAmount !== expectedSelected) add("W08", `unit ${claim.unitKey} selectedAmount ${claim.selectedAmount} != expected ${expectedSelected}`);
    }
  }

  return { ok: violations.length === 0, violations };
}

export function summarizeViolations(violations) {
  const rules = [...new Set(violations.map((v) => v.rule))].sort();
  return { ruleCount: rules.length, rules, first: violations.slice(0, 3) };
}
