/**
 * D-03 v2.2.2 — 강화 평가기 (기존 `tests/indrev-v221-adv/adv-evaluate.mjs` 무수정 보존 + 별도 판본).
 *
 * 기존 평가기의 구조적 검출 한계(EXT-V221-13)를 보완한다:
 *   · 필수 필드 **존재성** 검사 — `?? null` 로 뭉개지 않고 `null` 반환과 키 누락을 구분한다.
 *   · **자료형** 검사 — 기대 자료형과 관측 자료형이 같아야 한다(숫자/문자/불리언/객체/null).
 *   · `null` 기대는 **명시적 null**(또는 키 존재 + null)만 통과한다.
 *   · 빈 기대(`expect: {}` 이고 다른 검사도 없음)는 통과가 아니라 **무효(invalid)** 로 차단한다.
 *   · 복합 객체(호출옵션·합병보정)는 지정 필드 존재·값을 검사한다.
 *   · 정상정보 손실 검사 — `exactReason`(공백·구두점 정규화 뒤 전체 문자열 동등)과 `forbid*`(오염 배제)를
 *     동시에 요구한다(부분문자열 포함 PASS 금지).
 *   · 대상자 배열은 `recipientsExact` 로 전체 배열을 비교한다(전체 삭제로 `forbid` 통과하는 우회 차단).
 *   · **실행 성공과 시험 합격을 분리**한다: executionOk / validationOk / allPass 를 따로 기록하고
 *     종료 코드는 `assertions(1)` · `suite-invalid(2)` · `pass(0)` 로 나눈다.
 */
import { readFileSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";

export function distSha256(distPath) {
  return createHash("sha256").update(readFileSync(distPath)).digest("hex");
}

/** 기대 키 → structured 필드(존재성·자료형 검사 대상). 비-mapped 키는 파생 관측값이다. */
export const STRUCTURED_KEY = {
  funding: "fundingAmount",
  currency: "currency",
  exchangeRate: "exchangeRate",
  foreignAmount: "foreignAmount",
  conv: "conversionPrice",
  shares: "newShares",
  issue: "issuePrice",
  issueRound: "issueRound",
  exact: "exactIssuanceName",
  isWithdrawal: "isWithdrawal",
  withdrawalReason: "withdrawalReason",
  withdrawalTarget: "withdrawalTarget",
  postMerger: "postMergerAdjustment",
  callOption: "callOption",
  recipients: "recipientDetails",
  recipientTableRejected: "recipientTableRejected",
};

const LEGACY_ONLY_KEYS = new Set(["withdrawalReasonIncludes", "recipientsExcludes"]);
/** 공개 구조체에서 null 이면 키 자체가 생략되는 선택 필드 — null 기대는 부재로 충족된다. */
const OPTIONAL_OMITTED_WHEN_NULL = new Set(["postMerger"]);

const OBS_KEYS = new Set([
  "state", "value", "form", "semForm", "declaredForm", "funding", "currency", "exchangeRate", "foreignAmount",
  "callOption", "conv", "shares", "issue", "issueRound", "exact", "isWithdrawal", "withdrawalReason",
  "withdrawalTarget", "postMerger", "recipients", "recipientTableRejected", "spanZones", "spanCount",
  "singleParseAttributionExposed", "excessRejected",
]);

const typeOf = (v) => (v === null ? "null" : Array.isArray(v) ? "array" : typeof v);

export function normalizeReasonText(value) {
  return String(value ?? "")
    .replace(/^[\s:：\-·•]+/, "")
    .replace(/\s+/g, " ")
    .replace(/[.。]+$/, "")
    .trim();
}

export function observeDocEnhanced(lib, doc, receipt = null) {
  const parsed = lib.parseReportDocumentHtml(doc, receipt);
  const sem = lib.analyzeDocumentSemantics(doc);
  const s = parsed?.structured ?? {};
  const a = sem?.attribution ?? {};
  const res = sem?.resolution ?? {};
  const present = {};
  for (const [expectKey, structKey] of Object.entries(STRUCTURED_KEY)) {
    present[expectKey] = Object.prototype.hasOwnProperty.call(s, structKey);
  }
  return {
    state: res.state ?? null,
    value: res.value ?? null,
    form: a.declaredForm ?? null,
    semForm: a.declaredForm ?? null,
    declaredForm: a.declaredForm ?? null,
    funding: s.fundingAmount ?? null,
    currency: s.currency ?? null,
    exchangeRate: s.exchangeRate ?? null,
    foreignAmount: s.foreignAmount ?? null,
    callOption: s.callOption ? {
      hasCallOption: s.callOption.hasCallOption ?? null,
      limitRate: s.callOption.limitRate ?? null,
      maxAmount: s.callOption.maxAmount ?? null,
      designatedParty: s.callOption.designatedParty ?? null,
    } : null,
    conv: s.conversionPrice ?? null,
    shares: s.newShares ?? null,
    issue: s.issuePrice ?? null,
    issueRound: s.issueRound ?? null,
    exact: s.exactIssuanceName ?? null,
    isWithdrawal: s.isWithdrawal ?? null,
    withdrawalReason: s.withdrawalReason ?? null,
    withdrawalTarget: s.withdrawalTarget ?? null,
    postMerger: s.postMergerAdjustment ?? null,
    recipients: (s.recipientDetails ?? []).map((r) => r?.name ?? null),
    recipientTableRejected: s.recipientTableRejected ?? null,
    spanZones: [...new Set((a.forbiddenSpans ?? []).map((x) => x.zone))].sort(),
    spanCount: (a.forbiddenSpans ?? []).length,
    singleParseAttributionExposed: Object.prototype.hasOwnProperty.call(parsed ?? {}, "attribution"),
    structuredPresent: present,
    structuredKeyList: Object.keys(s),
  };
}

export function observeCaseEnhanced(lib, c) {
  if (c.fixtureZip) {
    if (!existsSync(c.fixtureZip)) return { error: `fixture missing: ${c.fixtureZip}` };
    const buf = readFileSync(c.fixtureZip);
    const doc = lib.parseDocumentZip(buf, c.receipt);
    return observeDocEnhanced(lib, doc, c.receipt);
  }
  return observeDocEnhanced(lib, c.doc, null);
}

const deepEqual = (a, b) => JSON.stringify(a) === JSON.stringify(b);

/**
 * 강화 리뷰어. 반환: { status: "pass"|"fail"|"invalid"|"observation", fails: string[], checks: string[] }
 */
export function evaluateEnhanced(obs, c) {
  if (obs.error) return { status: "invalid", fails: [`observe error: ${obs.error}`], checks: [] };
  const fails = [];
  const checks = [];
  const spec = { ...(c.expect ?? {}) };
  // 기존 38건 강화 오버라이드(또는 신규 케이스의 expectExtra)
  if (c.expectExtra) Object.assign(spec, c.expectExtra);
  const exactReason = c.exactReason;
  const forbidReason = c.forbidReasonSubstrings ?? [];
  const recipientsExact = c.recipientsExact;
  const forbidRecipients = c.forbidRecipientSubstrings ?? [];
  const hasAnyCheck = Object.keys(spec).length > 0 || exactReason !== undefined || recipientsExact !== undefined
    || forbidReason.length > 0 || forbidRecipients.length > 0;
  if (!hasAnyCheck) return { status: "invalid", fails: ["empty expectation — 빈 기대는 통과가 아니라 무효"], checks: [] };

  for (const [key, expected] of Object.entries(spec)) {
    // 기존 38건 원본 기대의 특수 비교 키는 강화 기준(exactReason·recipientsExact·forbid*)으로 대체한다.
    if (LEGACY_ONLY_KEYS.has(key)) continue;
    if (!OBS_KEYS.has(key)) { return { status: "invalid", fails: [`unknown expectation key: ${key}`], checks: [] }; }
    if (key === "postMerger" && expected !== null && typeof expected === "object" && !Array.isArray(expected)) {
      checks.push(`postMerger:object`);
      if (obs.postMerger === null) { fails.push(`postMerger: expected object got null`); continue; }
      for (const [k, v] of Object.entries(expected)) {
        if (!(k in obs.postMerger)) fails.push(`postMerger.${k}: missing key`);
        else if (!deepEqual(obs.postMerger[k], v)) fails.push(`postMerger.${k}: expected ${JSON.stringify(v)} got ${JSON.stringify(obs.postMerger[k])}`);
      }
      continue;
    }
    if (key === "callOption" && expected !== null && typeof expected === "object" && !Array.isArray(expected)) {
      checks.push(`callOption:object`);
      if (obs.callOption === null) { fails.push(`callOption: expected object got null`); continue; }
      for (const [k, v] of Object.entries(expected)) {
        if (!(k in obs.callOption)) fails.push(`callOption.${k}: missing key`);
        else if (!deepEqual(obs.callOption[k], v)) fails.push(`callOption.${k}: expected ${JSON.stringify(v)} got ${JSON.stringify(obs.callOption[k])}`);
      }
      continue;
    }
    // 필수 필드 존재성 — 구조화 필드로 매핑되는 키는 키 자체가 있어야 한다(null 반환과 키 누락 구분).
    if (STRUCTURED_KEY[key]) {
      if (expected === null && OPTIONAL_OMITTED_WHEN_NULL.has(key)) {
        checks.push(`optional-omitted-when-null:${STRUCTURED_KEY[key]}`);
      } else {
        checks.push(`exists:${STRUCTURED_KEY[key]}`);
        if (!obs.structuredPresent || obs.structuredPresent[key] !== true) {
          fails.push(`${key}: required structured key missing (${STRUCTURED_KEY[key]})`);
          continue;
        }
        checks.push(`type:${key}=${typeOf(obs[key])}`);
        const expType = typeOf(expected);
        if (typeOf(obs[key]) !== expType && !(expected === null && obs[key] === null)) {
          fails.push(`${key}: expected type ${expType} got ${typeOf(obs[key])}`);
          continue;
        }
      }
    }
    if (!deepEqual(obs[key], expected)) fails.push(`${key}: expected ${JSON.stringify(expected)} got ${JSON.stringify(obs[key])}`);
  }

  if (exactReason !== undefined) {
    checks.push("exactReason(normalized full string)");
    const actual = obs.withdrawalReason ?? null;
    if (actual === null) fails.push(`exactReason: expected ${JSON.stringify(exactReason)} got null`);
    else if (normalizeReasonText(actual) !== normalizeReasonText(exactReason)) {
      fails.push(`exactReason: expected ${JSON.stringify(exactReason)} got ${JSON.stringify(normalizeReasonText(actual))}`);
    }
  }
  for (const bad of forbidReason) {
    checks.push(`forbidReason:${bad}`);
    if (String(obs.withdrawalReason ?? "").includes(bad)) fails.push(`forbidReason: reason contains ${JSON.stringify(bad)} → ${JSON.stringify(obs.withdrawalReason)}`);
  }
  if (recipientsExact !== undefined) {
    checks.push("recipientsExact(full array)");
    if (!deepEqual(obs.recipients, recipientsExact)) fails.push(`recipientsExact: expected ${JSON.stringify(recipientsExact)} got ${JSON.stringify(obs.recipients)}`);
  }
  for (const bad of forbidRecipients) {
    checks.push(`forbidRecipient:${bad}`);
    const hit = (obs.recipients ?? []).find((n) => String(n ?? "").includes(bad));
    if (hit) fails.push(`forbidRecipient: recipient name contains ${JSON.stringify(bad)} (${JSON.stringify(obs.recipients)})`);
  }

  return { status: fails.length === 0 ? "pass" : "fail", fails, checks };
}

/** 기존 38건에 대한 강화 추가 기준(원본 기대·평가는 무수정, 별도 판정으로 병기). */
export const LEGACY_ENHANCEMENT = {
  "IND-01": { record: ["currency", "exchangeRate", "foreignAmount", "funding"], note: "EXT-V221-08: 양성 입력에 (원) 라벨과 USD 선언이 공존 — 기존 관측·기대 보존, 단위 충돌은 V222-03 으로 별도 검증" },
  "IND-02": { record: ["funding", "currency", "exchangeRate", "foreignAmount"] },
  "IND-03": { record: ["funding", "currency", "exchangeRate", "foreignAmount"] },
  "IND-20": {
    exactReason: "시장 상황 악화로 인한 발행 취소",
    forbidReasonSubstrings: ["전환사채 인수인의 납입 불이행", "1,000,000", "900", "신주의 종류와 수", "발행가액", "주식수"],
    note: "EXT-V221-07: 부분문자열 포함 PASS 금지 — 정규화 전체 문자열 동등 + 금지 문자열 배제 동시 검증",
  },
  "IND-21": {
    expectExtra: { semForm: "withdrawal" },
    record: ["semForm", "isWithdrawal", "withdrawalReason", "singleParseAttributionExposed"],
    note: "EXT-V221-12: declaredForm=withdrawal 은 별도 analyzeDocumentSemantics 호출의 관측이며 parseReportDocumentHtml 구조체에는 attribution 이 노출되지 않는다 — 동일 단일 파싱 내부 충돌 여부는 이 결과만으로 확정하지 않는다.",
  },
  "IND-24": {
    expectExtra: { conv: 10_000, shares: 1_000_000, issue: 10_000, funding: 10_000_000_000 },
    note: "EXT-V221-11: v2.2.1에서 conv=null 정상정보 손실(열형 역할 표 미판독) — v2.2.2 에서 conv=10,000 회복. issuePrice=10,000 은 alignIssuePriceWithFunding 의 조달금액÷주식수 파생(원문 토큰 일치) 계약으로 판정.",
  },
  "IND-36": {
    recipientsExact: [],
    forbidRecipientSubstrings: ["배정주식수"],
    note: "EXT-V221-13: 부분문자열 검사뿐 아니라 배열 전체 비교로 우회(전체 삭제) 차단 — 정상 행이 있는 혼합 표는 V222-25 로 검증",
  },
  "IND-37": {
    recipientsExact: [],
    note: "실문서 골든 픽스처 — 대상자 이름 배열이 정확히 빈 배열이고 조달·주식수·발행가는 보존된다",
  },
};
