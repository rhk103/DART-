/**
 * D-03 격리 하네스 — 형제 필드·복합 객체 불변식 검사기 (수동 기준).
 *
 * 이 파일의 판정은 제품 코드의 정규식·산식을 공유하지 않는다. 자료형·형태·업무 불변식만 수동으로 적는다.
 * 각 불변식은 `(obs, params, ctx) => { ok, detail }` 이다.
 */

const DATE_RE = /^20\d{2}(?:[-./])(?:0?[1-9]|1[0-2])(?:[-./])(?:0?[1-9]|[12]\d|3[01])$/;
// 수동으로 적은 표 머리글/라벨 블랙리스트(제품 정규식 아님) — 대상자 이름 자리에 와서는 안 되는 값.
const MANUAL_HEADER_LABELS = new Set([
  "제3자배정 대상자", "제3자배정대상자", "발행대상자", "배정대상자", "인수인",
  "회사 또는 최대주주와의 관계", "배정주식수", "종속회사명", "- 대표자",
  "1. 신주의 종류와 수", "보통주식 (주)", "기타주식 (주)", "항 목", "정정사유",
]);

const isPlainObject = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
const numOrNull = (v) => v === null || (typeof v === "number" && Number.isFinite(v));

export const INVARIANTS = {
  /** 단일 파싱의 contractMeta ↔ 별도 analyzeDocumentSemantics 해석이 완전히 일치해야 한다. */
  meta_resolution_agree(obs) {
    const m = obs.metaVsResolution ?? {};
    const ok = Array.isArray(m.mismatches) && m.mismatches.length === 0;
    return { ok, detail: ok ? "contractMeta==resolution" : `mismatch:${(m.mismatches ?? []).join(",")}` };
  },

  /** 할인율 해석이 not_applicable 이면 구조화 disclosedDiscountRate 는 null */
  ddr_null_when_not_applicable(obs) {
    if (obs.state !== "not_applicable") return { ok: true, detail: "state!=not_applicable (n/a)" };
    const ok = obs.ddr === null;
    return { ok, detail: `state=not_applicable ddr=${obs.ddr}` };
  },

  /** 채무증권 단독 문서(app=not_applicable·B=debt_issuance·C=bond)에서 발행가·신주수·대상자 금지 */
  debt_only_issue_price_null(obs) {
    if (!(obs.app === "not_applicable" && obs.B === "debt_issuance" && obs.C === "bond")) return { ok: true, detail: "not debt-only (n/a)" };
    return { ok: obs.issue === null, detail: `issue=${obs.issue}` };
  },
  debt_only_new_shares_null(obs) {
    if (!(obs.app === "not_applicable" && obs.B === "debt_issuance" && obs.C === "bond")) return { ok: true, detail: "not debt-only (n/a)" };
    return { ok: obs.shares === null, detail: `shares=${obs.shares}` };
  },
  debt_only_conv_price_null(obs) {
    if (!(obs.app === "not_applicable" && obs.B === "debt_issuance" && obs.C === "bond")) return { ok: true, detail: "not debt-only (n/a)" };
    return { ok: obs.convPrice === null, detail: `convPrice=${obs.convPrice}` };
  },
  debt_only_recipients_empty(obs) {
    if (!(obs.app === "not_applicable" && obs.B === "debt_issuance" && obs.C === "bond")) return { ok: true, detail: "not debt-only (n/a)" };
    const ok = obs.recipientsCount === 0 && (obs.subscribers?.length ?? 0) === 0;
    return { ok, detail: `recipients=${obs.recipientsCount} subscribers=${obs.subscribers?.length ?? 0}` };
  },

  /** 조달금액 정확 일치 단언 (예: IR-23/24/25/28의 100,000,000,000) */
  funding_exact(obs, params = {}) {
    const ok = obs.funding === params.value;
    return { ok, detail: `funding=${obs.funding} expected_exact=${params.value}` };
  },

  /** 금액·수량 필드는 null 또는 유한 정수 */
  numeric_fields_integer_or_null(obs) {
    const fields = { issue: obs.issue, ref: obs.ref, shares: obs.shares, funding: obs.funding, convPrice: obs.convPrice };
    const bad = Object.entries(fields).filter(([, v]) => !(v === null || (typeof v === "number" && Number.isFinite(v) && Number.isInteger(v))));
    return { ok: bad.length === 0, detail: bad.length ? JSON.stringify(bad) : "ok" };
  },

  /** 날짜 필드는 null 또는 YYYY-MM-DD / YYYY.MM.DD / YYYY/MM/DD */
  dates_iso_or_null(obs) {
    const s = obs.sibling ?? {};
    const fields = { paymentDate: s.paymentDate, disposalDate: s.disposalDate, disposalEndDate: s.disposalEndDate };
    const bad = Object.entries(fields).filter(([, v]) => !(v === null || v === undefined || (typeof v === "string" && DATE_RE.test(v))));
    return { ok: bad.length === 0, detail: bad.length ? JSON.stringify(bad) : "ok" };
  },

  /** 대상자 이름: 비어 있지 않은 문자열, 표 머리글 라벨 금지, 줄바꿈 금지 */
  recipient_names_clean(obs) {
    const bad = [];
    for (const name of obs.recipients ?? []) {
      if (typeof name !== "string" || name.trim().length === 0) bad.push(String(name));
      else if (MANUAL_HEADER_LABELS.has(name.trim())) bad.push(name);
      else if (/[\r\n]/.test(name) || name.length > 120) bad.push(name.slice(0, 40));
    }
    return { ok: bad.length === 0, detail: bad.length ? JSON.stringify(bad) : "ok" };
  },

  /** 대상자 금액·수량: null 또는 양수 */
  recipient_amounts_valid(obs) {
    const bad = [];
    for (const r of obs.recipientDetails ?? []) {
      if (!(r.investmentAmount === null || (typeof r.investmentAmount === "number" && r.investmentAmount > 0))) bad.push({ name: r.name, investmentAmount: r.investmentAmount });
      if (!(r.shares === null || (typeof r.shares === "number" && r.shares > 0))) bad.push({ name: r.name, shares: r.shares });
    }
    return { ok: bad.length === 0, detail: bad.length ? JSON.stringify(bad.slice(0, 4)) : "ok" };
  },

  /** callOption 복합 객체 내부 구성요소의 형식·형태 불변식 */
  callOption_shape(obs) {
    const c = obs.callOption;
    if (c === null || c === undefined) return { ok: true, detail: "null" };
    const problems = [];
    if (!isPlainObject(c)) return { ok: false, detail: "callOption not object" };
    const keys = ["hasCallOption", "limitRate", "maxAmount", "terms", "designatedParty", "issuerCallOption"];
    for (const k of keys) if (!(k in c)) problems.push(`missing:${k}`);
    if (!(c.hasCallOption === null || typeof c.hasCallOption === "boolean")) problems.push("hasCallOption:type");
    if (!(c.limitRate === null || (typeof c.limitRate === "string" && /^\d+(?:\.\d+)?%$/.test(c.limitRate)))) problems.push(`limitRate:${JSON.stringify(c.limitRate)}`);
    if (!(c.maxAmount === null || (typeof c.maxAmount === "number" && Number.isFinite(c.maxAmount) && Number.isInteger(c.maxAmount) && c.maxAmount > 0))) problems.push(`maxAmount:${JSON.stringify(c.maxAmount)}`);
    for (const k of ["terms", "designatedParty", "issuerCallOption"]) {
      if (!(c[k] === null || typeof c[k] === "string")) problems.push(`${k}:type`);
    }
    if (c.hasCallOption === false) {
      for (const k of ["limitRate", "maxAmount", "terms", "designatedParty", "issuerCallOption"]) {
        if (c[k] !== null && c[k] !== undefined) problems.push(`${k}:must_be_null_when_hasCallOption_false`);
      }
    }
    return { ok: problems.length === 0, detail: problems.length ? problems.join(";") : "ok" };
  },

  /** putOption 복합 객체 내부 구성요소 형식 불변식 */
  putOption_shape(obs) {
    const p = obs.putOption;
    if (p === null || p === undefined) return { ok: true, detail: "null" };
    const problems = [];
    if (!isPlainObject(p)) return { ok: false, detail: "putOption not object" };
    for (const k of ["hasPutOption", "date", "rate", "terms"]) if (!(k in p)) problems.push(`missing:${k}`);
    if (!(p.hasPutOption === null || typeof p.hasPutOption === "boolean")) problems.push("hasPutOption:type");
    if (!(p.date === null || typeof p.date === "string")) problems.push("date:type");
    if (!(p.rate === null || typeof p.rate === "string")) problems.push("rate:type");
    if (!(p.terms === null || typeof p.terms === "string")) problems.push("terms:type");
    if (p.hasPutOption === false) {
      for (const k of ["date", "rate", "terms"]) if (p[k] !== null && p[k] !== undefined) problems.push(`${k}:must_be_null_when_hasPutOption_false`);
    }
    return { ok: problems.length === 0, detail: problems.length ? problems.join(";") : "ok" };
  },

  /**
   * maxAmount 가 현재 조달금액 × limitRate 로 파생됐는지 의심되는 경우를 잡는다.
   * params: { funding: number } — 같은 문서의 현재 조달금액.
   * 원문에 maxAmount 금액이 그대로 적혀 있지 않으면(파생) 금액이 funding×rate 와 자동 일치해선 안 된다는
   * 업무 불변식을 기계적으로 확인한다. (원문 명시값인지 여부는 params.statedInSource 로 전달)
   */
  callOption_maxAmount_not_funding_times_rate(obs, params = {}) {
    const c = obs.callOption;
    if (!c || c.maxAmount === null || c.maxAmount === undefined || !c.limitRate) return { ok: true, detail: "n/a" };
    if (params.statedInSource === true) return { ok: true, detail: "원문 명시 금액(stated)" };
    const rate = Number.parseFloat(String(c.limitRate));
    if (!Number.isFinite(rate)) return { ok: true, detail: "rate non-numeric" };
    const funding = params.funding ?? obs.funding;
    if (typeof funding !== "number" || funding <= 0) return { ok: true, detail: "no funding" };
    const derived = Math.round(funding * rate / 100);
    const ok = c.maxAmount !== derived;
    return { ok, detail: `maxAmount=${c.maxAmount} equals round(funding(${funding})×${rate}%)=${derived} → 현금액 파생 의심` };
  },

  /** 특정 필드가 금지값이 아니어야 한다 (예: X06 합병보정 오염값 2·32·115694·60000000000) */
  forbidden_values(obs, params = {}) {
    const problems = [];
    for (const item of params.items ?? []) {
      const actual = getPath(obs, item.path);
      if (Array.isArray(item.values) ? item.values.some((v) => v === actual) : item.value === actual) {
        problems.push(`${item.path}=${JSON.stringify(actual)} ∈ 금지값`);
      }
    }
    return { ok: problems.length === 0, detail: problems.length ? problems.join("; ") : "ok" };
  },

  /** 완전 동일(assert 전체)이 아니라 핵심 묶음의 상태 보존: 정상 업무 상태(예: IR-10 not_applicable) 유지 */
  business_state_preserved(obs, params = {}) {
    const ok = obs.app === params.app && obs.state === params.state;
    return { ok, detail: `app=${obs.app} state=${obs.state} expected=${params.app}/${params.state}` };
  },

  /** callOption.issuerCallOption 이 있으면 원문 발췌(입력 문서 텍스트)에 실제로 있는 문구여야 한다 */
  callOption_issuerText_in_source(obs, params = {}, ctx = {}) {
    const c = obs.callOption;
    if (!c || !c.issuerCallOption) return { ok: true, detail: "n/a" };
    const src = ctx.sourceText ?? "";
    const head = String(c.issuerCallOption).slice(0, 12).replace(/\s+/g, "");
    const hay = src.replace(/<[^>]+>/g, " ").replace(/\s+/g, "");
    return { ok: hay.includes(head), detail: hay.includes(head) ? "source contains excerpt" : `excerpt not in source: ${head}` };
  },

  // ── #166300 (v5.8) 신규 불변식 ──

  /** 원화/외화/환율 결합 정합성 (V2-E01) */
  currency_amount_fx_consistent(obs) {
    const cur = obs.currency;
    const fx = obs.exchangeRate;
    const foreign = obs.foreignAmount;
    if (cur === "KRW") {
      const ok = (fx === null || fx === undefined) && (foreign === null || foreign === undefined);
      return { ok, detail: `KRW funding=${obs.funding} exchangeRate=${fx} foreignAmount=${foreign}` };
    }
    if (cur === null || cur === undefined) {
      return { ok: false, detail: "currency missing" };
    }
    // 외화 표기: 외화 원금과 환율이 함께 있어야 한다 (원화 정규화 주장은 foreignAmount·exchangeRate 를 요구)
    const ok = typeof fx === "number" && fx > 0 && typeof foreign === "number" && foreign > 0;
    return { ok, detail: `currency=${cur} funding=${obs.funding} exchangeRate=${fx} foreignAmount=${foreign}` };
  },

  /** 통합형 객체 구성요소가 같은 사건(회차)을 가리켜야 한다 (V2-E03) */
  treasuryBondAcquisition_components_consistent(obs) {
    const tba = obs.sibling?.treasuryBondAcquisition;
    if (!tba || typeof tba !== "object") return { ok: true, detail: "null/n/a" };
    const round = tba.issueRound ?? null;
    const name = tba.bondName ?? null;
    if (!round || !name) return { ok: true, detail: "component missing (n/a)" };
    const rNum = String(round).match(/\d+/)?.[0] ?? null;
    const nNum = String(name).match(/제\s*(\d+)\s*회/)?.[1] ?? null;
    if (rNum === null || nNum === null) return { ok: true, detail: "no comparable round" };
    const ok = rNum === nNum;
    return { ok, detail: `issueRound=${round} bondName=${name}` };
  },

  /** 철회 상태와 철회 사유 정합성 (V2-E05) */
  withdrawal_state_reason_consistent(obs) {
    const s = obs.sibling ?? {};
    if (s.isWithdrawal === false && s.withdrawalReason) {
      return { ok: false, detail: `isWithdrawal=false 인데 withdrawalReason 존재: ${String(s.withdrawalReason).slice(0, 60)}` };
    }
    return { ok: true, detail: `isWithdrawal=${s.isWithdrawal} withdrawalReason=${s.withdrawalReason ? "present" : "null"}` };
  },

  /** 이름 역할 필드(청구인·매수인)에 일반 문장·표제가 들어가지 않아야 한다 (V2-E04) */
  name_role_fields_not_sentence(obs) {
    const s = obs.sibling ?? {};
    const names = [];
    if (s.conversionExercise?.claimant) names.push({ role: "conversionExercise.claimant", value: s.conversionExercise.claimant });
    for (const b of s.treasuryBondSale?.buyers ?? []) {
      if (b?.name) names.push({ role: "treasuryBondSale.buyers.name", value: b.name });
    }
    const bad = [];
    for (const { role, value } of names) {
      const v = String(value);
      if (/입니다|습니다|합니다|한다\.|된다\.|\($/.test(v) || /정산금액|현황/.test(v) || v.length > 30) bad.push({ role, value: v.slice(0, 60) });
    }
    return { ok: bad.length === 0, detail: bad.length ? JSON.stringify(bad) : `checked=${names.length}` };
  },

  /** 법인 엔티티 키가 문장부호만 다른 중복으로 갈라지지 않아야 한다 (V2-E04) */
  corporateEntities_keys_not_punctuation_duplicates(obs) {
    const corp = obs.sibling?.corporateEntities;
    if (!corp || typeof corp !== "object") return { ok: true, detail: "n/a" };
    const keys = Object.keys(corp);
    const dups = keys.filter((k) => /[.,]$/.test(k) && keys.includes(k.replace(/[.,]$/, "")));
    return { ok: dups.length === 0, detail: dups.length ? JSON.stringify(dups) : `keys=${keys.length}` };
  },

  /** 구조화 invariants 배열이 비어 있지 않아야 한다 (V2-E06 — 모순이 관측되는 문서에서 빈 배열은 정합 증명 아님) */
  product_invariants_nonempty(obs, params = {}) {
    const min = params.min ?? 1;
    const n = obs.productInvariantsCount ?? 0;
    return { ok: n >= min, detail: `structured.invariants.length=${n} (min ${min})` };
  },

  /** exactIssuanceName 이 issueRound 와 같은 회차를 가리켜야 한다 */
  issueRound_exactName_consistent(obs) {
    const s = obs.sibling ?? {};
    const round = s.issueRound;
    const name = s.exactIssuanceName;
    if (!round || !name) return { ok: true, detail: "n/a" };
    const r = String(round).match(/\d+/)?.[0] ?? null;
    const n = String(name).match(/제\s*(\d+)\s*회/)?.[1] ?? null;
    if (r === null || n === null) return { ok: true, detail: "no comparable round" };
    return { ok: r === n, detail: `issueRound=${round} exactIssuanceName=${name}` };
  },
};

function getPath(obj, path) {
  return path.split(".").reduce((acc, k) => (acc === null || acc === undefined ? undefined : acc[k]), obj);
}

export function runInvariant(name, obs, params, ctx) {
  const fn = INVARIANTS[name];
  if (!fn) return { ok: false, detail: `unknown invariant: ${name}` };
  try {
    return fn(obs, params ?? {}, ctx ?? {});
  } catch (err) {
    return { ok: false, detail: `invariant error: ${String(err)}` };
  }
}

export { MANUAL_HEADER_LABELS, DATE_RE };
