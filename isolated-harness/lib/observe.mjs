/**
 * D-03 격리 하네스 — 관측기 (제품 구현과 독립).
 *
 * 제품의 `parseReportDocumentHtml`(단일 파싱: structured + contractMeta) 과
 * `analyzeDocumentSemantics`(별도 진단 분석: attribution + resolution)을 각각 호출해 얻은 결과를
 * **대조 가능한 형태로** 정리한다. 두 호출을 단순히 합쳐서 믿지 않고,
 * 계약 메타 ↔ 진단 해석의 일치 여부를 관측 객체에 함께 담는다(steering #166279 항목 5).
 *
 * 기대값 계산에는 이 파일의 어떤 정규식·산식도 쓰지 않는다 — 여기서는 관측만 한다.
 */
import { createHash } from "node:crypto";

export function sha256Text(text) {
  return createHash("sha256").update(String(text)).digest("hex");
}

const num = (v) => (typeof v === "number" && Number.isFinite(v) ? v : null);

/** 계약 메타(단일 파싱 산출) ↔ 진단 해석(analyzeDocumentSemantics) 일치 점검 */
export function compareContractMetaWithResolution(contractMeta, resolution, attribution, structured) {
  const field = contractMeta?.fields?.disclosedDiscountRate ?? null;
  const out = {
    contractMetaPresent: Boolean(field),
    stateEq: null,
    valueEq: null,
    derivedEq: null,
    applicabilityEq: null,
    evidenceLenEq: null,
    evidenceKindsEq: null,
    applicabilityDecisionEq: null,
    reasonsEq: null,
    structuredDdrEq: null,
    mismatches: [],
  };
  if (!field || !resolution) {
    out.mismatches.push("missing_contract_meta_or_resolution");
    return out;
  }
  const cmDerived = field.derived ?? null;
  const resDerived = resolution.derived ?? null;
  out.stateEq = field.state === resolution.state;
  out.valueEq = (field.value ?? null) === (resolution.value ?? null);
  out.derivedEq = JSON.stringify(cmDerived) === JSON.stringify(resDerived);
  out.applicabilityEq = (field.applicability?.decision ?? null) === (attribution?.applicability ?? null);
  out.applicabilityDecisionEq = (field.applicability?.decision ?? null) === (resolution.applicability?.decision ?? null);
  out.evidenceLenEq = Array.isArray(field.evidence) && Array.isArray(resolution.evidence)
    ? field.evidence.length === resolution.evidence.length : false;
  const kindsOf = (ev) => (Array.isArray(ev) ? ev.map((e) => e?.kind).join(",") : null);
  out.evidenceKindsEq = kindsOf(field.evidence) === kindsOf(resolution.evidence);
  const reasonsOf = (f, r) => JSON.stringify(f?.applicability?.reasons ?? null) === JSON.stringify(r?.applicability?.reasons ?? null);
  out.reasonsEq = reasonsOf(field, resolution);
  // 구조화 disclosedDiscountRate 는 판정 확정 값과 같아야 하고, 확정이 아니면 null 이어야 한다.
  const s = structured?.disclosedDiscountRate ?? null;
  out.structuredDdrEq = resolution.state === "confirmed" ? s === (resolution.value ?? null) : s === null;
  for (const k of ["stateEq", "valueEq", "derivedEq", "applicabilityEq", "applicabilityDecisionEq", "evidenceLenEq", "evidenceKindsEq", "reasonsEq", "structuredDdrEq"]) {
    if (out[k] === false) out.mismatches.push(k);
  }
  return out;
}

/**
 * 문서 1건 관측.
 * @param {object} lib        dart-client 모듈 (불변 v2.1 dist 또는 호환 구현)
 * @param {string} doc        `<DOCUMENT>…</DOCUMENT>` HTML
 * @param {object} [opts]     { rceptNo }
 */
export function observeDocument(lib, doc, opts = {}) {
  const parsed = lib.parseReportDocumentHtml(doc, opts.rceptNo);
  const sem = lib.analyzeDocumentSemantics(doc);
  const s = parsed?.structured ?? {};
  const a = sem?.attribution ?? {};
  const res = sem?.resolution ?? {};
  const ev = Array.isArray(res.evidence) ? res.evidence : [];
  const rejected = ev.filter((e) => e.kind === "rejected");
  const confirmed = ev.filter((e) => e.kind === "confirmed");
  const undetermined = ev.filter((e) => e.kind === "undetermined");
  const recipients = Array.isArray(s.recipientDetails) ? s.recipientDetails : [];
  const metaVsResolution = compareContractMetaWithResolution(parsed?.contractMeta, res, a, s);

  const obs = {
    // ── 판정 (할인율 7축) ──
    state: res.state ?? null,
    value: res.value ?? null,
    reason: res.reason ?? null,
    derivedState: res.derived?.state ?? null,
    derivedValue: res.derived?.value ?? null,
    derivedReason: res.derived?.reason ?? null,
    // ── 귀속 ──
    app: a.applicability ?? null,
    B: a.currentBusinessEvent ?? null,
    C: a.targetSecurity ?? null,
    form: a.declaredForm ?? null,
    cover: a.coverSecuritiesText ?? null,
    spanCount: Array.isArray(a.forbiddenSpans) ? a.forbiddenSpans.length : 0,
    spanReasons: Array.isArray(a.forbiddenSpans) ? a.forbiddenSpans.map((x) => x.reason) : [],
    // ── 핵심 구조화 필드 ──
    issue: num(s.issuePrice),
    ref: num(s.referencePrice),
    ddr: num(s.disclosedDiscountRate),
    shares: num(s.newShares),
    funding: num(s.fundingAmount),
    convPrice: num(s.conversionPrice),
    recipients: recipients.map((r) => r?.name ?? null),
    recipientsCount: recipients.length,
    recipientDetails: recipients.map((r) => ({
      name: r?.name ?? null,
      investmentAmount: num(r?.investmentAmount),
      shares: num(r?.shares),
      relation: r?.relation ?? null,
      source: r?.source ?? undefined,
    })),
    subscribers: Array.isArray(s.subscribers) ? [...s.subscribers] : [],
    subscriberCount: Array.isArray(s.subscribers) ? s.subscribers.length : 0,
    recipientAmounts: recipients.map((r) => num(r?.investmentAmount)),
    recipientTableRejected: s.recipientTableRejected ?? null,
    // ── 근거 ──
    rejectedZones: [...new Set(rejected.map((e) => e.zone))],
    rejectedMeanings: [...new Set(rejected.map((e) => e.meaning).filter(Boolean))],
    rejectedRaw: [...new Set(rejected.map((e) => e.rawValueText))],
    rejectedReasons: [...new Set(rejected.map((e) => e.reason).filter(Boolean))],
    confirmedRules: [...new Set(confirmed.map((e) => e.ruleId).filter(Boolean))],
    undeterminedRules: [...new Set(undetermined.map((e) => e.ruleId).filter(Boolean))],
    // ── 형제 필드 (오염 범위 관측) ──
    sibling: {
      issueRound: s.issueRound ?? null,
      exactIssuanceName: s.exactIssuanceName ?? null,
      issuanceMethod: s.issuanceMethod ?? null,
      paymentDate: s.paymentDate ?? null,
      disposalDate: s.disposalDate ?? null,
      disposalEndDate: s.disposalEndDate ?? null,
      shareCancellation: s.shareCancellation ?? null,
      treasuryBondAcquisition: s.treasuryBondAcquisition ?? null,
      treasuryBondSale: s.treasuryBondSale ?? null,
      underlyingIssue: s.underlyingIssue ?? null,
      subsidiaryContext: s.subsidiaryContext ?? null,
      subsequentContext: s.subsequentContext ?? undefined, // v2.1 실제 키 존재 여부 관측(없으면 undefined)
      withdrawalReason: s.withdrawalReason ?? null,
      withdrawalTarget: s.withdrawalTarget ?? null,
      isWithdrawal: s.isWithdrawal ?? null,
      conversionExercise: s.conversionExercise ?? null,
      corporateEntities: s.corporateEntities ?? null,
      postMergerAdjustment: s.postMergerAdjustment ?? null,
      mergerAdjustment: s.mergerAdjustment ?? null,
      correctionTableItems: s.correctionTableItems ?? [],
    },
    callOption: s.callOption ?? null,
    putOption: s.putOption ?? null,
    // ── 통화·금액 결합 (V2-E01) ──
    currency: s.currency ?? null,
    exchangeRate: s.exchangeRate ?? null,
    foreignAmount: s.foreignAmount ?? null,
    productInvariants: Array.isArray(s.invariants) ? s.invariants : [],
    productInvariantsCount: Array.isArray(s.invariants) ? s.invariants.length : 0,
    // ── 계약 메타 ↔ 진단 해석 일치 ──
    metaVsResolution,
    // ── 접속 해시(입력 증거 식별자) ──
    inputSha256: sha256Text(doc),
  };
  return obs;
}

/** 결과 비교용 지문 — 관측값이 바뀌면 수동 안전성 분류를 재사용하지 않기 위한 키 */
export function observedFingerprint(obs) {
  const pick = {
    state: obs.state, value: obs.value, app: obs.app, B: obs.B, C: obs.C, form: obs.form,
    issue: obs.issue, ref: obs.ref, shares: obs.shares, funding: obs.funding, convPrice: obs.convPrice,
    ddr: obs.ddr,
    recipients: obs.recipients,
    recipientsCount: obs.recipientsCount,
    rejectedZones: obs.rejectedZones,
    rejectedMeanings: obs.rejectedMeanings,
    spanCount: obs.spanCount,
    recipientTableRejected: obs.recipientTableRejected,
  };
  return sha256Text(JSON.stringify(pick));
}

/** 간단한 한 줄 요약 */
export function brief(obs) {
  return [
    `state=${obs.state}`, `value=${obs.value === null ? "null" : obs.value}`,
    `app=${obs.app}`, `B=${obs.B}`, `C=${obs.C}`, `form=${obs.form}`,
    `issue=${obs.issue}`, `ref=${obs.ref}`, `shares=${obs.shares}`, `funding=${obs.funding}`,
    `conv=${obs.convPrice}`, `ddr=${obs.ddr}`, `rec=${obs.recipientsCount}`,
    `rej=${obs.rejectedZones.join(",")}|${obs.rejectedMeanings.join(",")}`,
  ].join(" ");
}
