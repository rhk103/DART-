/**
 * D-03 v2.2.3 — 엄격 관측기 (EXT-V222-15).
 *
 * 왜 —
 *   기존 평가기·강화 평가기는 관측값을 `s.x ?? null` 로 정규화했다. 그러면 **키 없음**과
 *   **키 존재 + undefined**, **명시적 null** 이 같은 `null` 로 뭉개진다. 특히 `callOption` 처럼
 *   하위 필드를 가진 객체는 관측 단계에서 `{...}` 로 새 객체를 만들면 제품이 실제로 돌려주지 않은
 *   키가 생겨, 이후 하위 키 존재성 검사가 "이미 있는 키"를 검사하게 된다.
 *
 * 원칙 —
 *   · 제품이 돌려준 객체를 **그대로** 읽는다(새 객체·기본값·`?? null` 정규화 금지).
 *   · 각 필드는 다섯 상태 중 하나로 기록한다:
 *       MISSING           키 자체가 없다
 *       PRESENT_UNDEFINED 키는 있고 값이 undefined
 *       PRESENT_NULL      키는 있고 값이 null
 *       PRESENT_VALUE     키는 있고 값이 있다(값의 자료형을 `type` 에 기록)
 *       INVALID_TYPE      기대 자료형과 관측 자료형이 다르다(비교 단계에서 판정)
 *   · 공개 계약상 null 이면 키가 생략되는 선택 필드(`postMergerAdjustment`)만
 *     `OPTIONAL_OMITTED_WHEN_NULL` 로 별도 표기한다(계약 예외의 명시).
 */
export const STATE = Object.freeze({
  MISSING: "MISSING",
  UNDEFINED: "PRESENT_UNDEFINED",
  NULL: "PRESENT_NULL",
  VALUE: "PRESENT_VALUE",
  INVALID_TYPE: "INVALID_TYPE",
});

export const OPTIONAL_OMITTED_WHEN_NULL = new Set(["structured.postMergerAdjustment"]);

const typeOf = (value) => {
  if (value === null) return "null";
  if (Array.isArray(value)) return "array";
  const t = typeof value;
  return t === "number" && !Number.isFinite(value) ? "nonfinite-number" : t;
};

/**
 * 경로 하나를 제품 객체에서 **정규화 없이** 읽는다.
 * @param {unknown} root
 * @param {string} path 점 표기 경로 (예: `structured.callOption.maxAmount`)
 */
export function readPath(root, path) {
  const parts = path.split(".");
  let cursor = root;
  for (let i = 0; i < parts.length; i += 1) {
    const key = parts[i];
    if (cursor === null || cursor === undefined || typeof cursor !== "object") {
      return { path, state: STATE.MISSING, value: undefined, type: "absent-parent", present: false };
    }
    if (!Object.prototype.hasOwnProperty.call(cursor, key)) {
      return { path, state: STATE.MISSING, value: undefined, type: "absent", present: false };
    }
    const next = cursor[key];
    if (next === undefined) return { path, state: STATE.UNDEFINED, value: undefined, type: "undefined", present: true };
    if (next === null) {
      if (i === parts.length - 1) return { path, state: STATE.NULL, value: null, type: "null", present: true };
      // 중간 부모가 null 이면 그 하위 키는 존재할 수 없다 — 관측기가 하위 키를 만들지 않는다(MISSING).
      return { path, state: STATE.MISSING, value: undefined, type: "absent-parent", present: false };
    }
    cursor = next;
  }
  return { path, state: STATE.VALUE, value: cursor, type: typeOf(cursor), present: true };
}

/** 관측 대상 필드 경로 — 결과 계약의 필드 이름 → 제품 객체 경로. */
export const FIELD_PATHS = Object.freeze({
  state: "resolution.state",
  value: "resolution.value",
  form: "attribution.declaredForm",
  funding: "structured.fundingAmount",
  currency: "structured.currency",
  exchangeRate: "structured.exchangeRate",
  foreignAmount: "structured.foreignAmount",
  conv: "structured.conversionPrice",
  shares: "structured.newShares",
  issue: "structured.issuePrice",
  issueRound: "structured.issueRound",
  exact: "structured.exactIssuanceName",
  isWithdrawal: "structured.isWithdrawal",
  withdrawalReason: "structured.withdrawalReason",
  postMerger: "structured.postMergerAdjustment",
  callOption: "structured.callOption",
  postMergerPriceAfter: "structured.postMergerAdjustment.priceAfter",
  callOptionHas: "structured.callOption.hasCallOption",
  callOptionLimitRate: "structured.callOption.limitRate",
  callOptionMaxAmount: "structured.callOption.maxAmount",
  recipientTableRejected: "structured.recipientTableRejected",
  subscribers: "structured.subscribers",
  recipientDetails: "structured.recipientDetails",
  mergerAdjustment: "structured.mergerAdjustment",
  mergerRows: "structured.mergerAdjustment.rows",
});

const RECIPIENT_ROW_FIELDS = ["name", "shares", "investmentAmount", "investmentRatio", "role", "relationship", "fundLabel"];

/** 대상자 행을 **제품이 돌려준 키 그대로** 읽는다(새 키 생성 금지 — 없는 키는 MISSING). */
export function readRecipientRows(root) {
  const list = readPath(root, "structured.recipientDetails");
  if (list.state !== STATE.VALUE || !Array.isArray(list.value)) {
    return { state: list.state, type: list.type, rows: null };
  }
  const rows = list.value.map((row) => {
    const out = {};
    for (const key of RECIPIENT_ROW_FIELDS) {
      out[key] = readPath(row, key);
    }
    // 제품 행 객체에 있는 나머지 키 이름도 기록한다(키 집합 대조용 — 값은 어김이지 않는다).
    out.__keys = row && typeof row === "object" ? Object.keys(row) : [];
    return out;
  });
  return { state: STATE.VALUE, type: "array", rows };
}

export function observeStrict(lib, doc, receipt = null) {
  const parsed = lib.parseReportDocumentHtml(doc, receipt);
  const sem = lib.analyzeDocumentSemantics(doc);
  const root = { structured: parsed?.structured ?? null, attribution: sem?.attribution ?? null, resolution: sem?.resolution ?? null };
  const fields = {};
  for (const [name, path] of Object.entries(FIELD_PATHS)) fields[name] = readPath(root, path);
  // spanZones — 과거 인용 구역(Z90-*)의 종류 집합(레거시 적대 38건의 `expect.spanZones` 계약).
  const spans = readPath(root, "attribution.forbiddenSpans");
  const zones = spans.state === STATE.VALUE && Array.isArray(spans.value)
    ? [...new Set(spans.value.map((x) => x?.zone))].sort() : [];
  fields.spanZones = { path: "spanZones", state: spans.state === STATE.VALUE ? STATE.VALUE : spans.state, value: zones, type: "array", present: spans.present };
  const recipientRows = readRecipientRows(root);
  return { fields, recipientRows, root };
}
