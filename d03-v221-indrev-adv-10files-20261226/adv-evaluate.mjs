/**
 * D-03 v2.2.1 독립 적대 재검수 — 관측기·대조기 (독립 작성, adv30 재사용 없음).
 *
 * 관측은 공개 진입점 `parseReportDocumentHtml` 와 `analyzeDocumentSemantics` 두 호출만 쓴다.
 * 각 케이스 의 기대(expect) 비교 규칙:
 *   · callOption: null 이면 obs.callOption === null; 객체면 적힌 필드만 부분 일치.
 *   · postMerger: null 이면 obs.postMergerAdjustment === null; 객체면 적힌 필드만 부분 일치.
 *   · withdrawalReasonIncludes: 문자열 포함.
 *   · recipientsExcludes: 대상자 이름 배열의 어느 것도 부분문자열을 포함하지 않는다.
 *   · 그 밖: JSON 동등(문자열·숫자·null·배열).
 */
import { readFileSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";

export function distSha256(distPath) {
  return createHash("sha256").update(readFileSync(distPath)).digest("hex");
}

function firstSpanZone(attribution) {
  const spans = attribution?.forbiddenSpans ?? [];
  return [...new Set(spans.map((s) => s.zone))].sort();
}

export function observeDoc(lib, doc, receipt = null) {
  const parsed = lib.parseReportDocumentHtml(doc, receipt);
  const sem = lib.analyzeDocumentSemantics(doc);
  const s = parsed?.structured ?? {};
  const a = sem?.attribution ?? {};
  const res = sem?.resolution ?? {};
  return {
    state: res.state ?? null,
    value: res.value ?? null,
    form: a.declaredForm ?? null,
    funding: s.fundingAmount ?? null,
    currency: s.currency ?? null,
    exchangeRate: s.exchangeRate ?? null,
    foreignAmount: s.foreignAmount ?? null,
    callOption: s.callOption
      ? {
          hasCallOption: s.callOption.hasCallOption ?? null,
          limitRate: s.callOption.limitRate ?? null,
          maxAmount: s.callOption.maxAmount ?? null,
          designatedParty: s.callOption.designatedParty ?? null,
        }
      : null,
    conv: s.conversionPrice ?? null,
    shares: s.newShares ?? null,
    issue: s.issuePrice ?? null,
    issueRound: s.issueRound ?? null,
    exact: s.exactIssuanceName ?? null,
    isWithdrawal: s.isWithdrawal ?? null,
    withdrawalReason: s.withdrawalReason ?? null,
    postMergerAdjustment: s.postMergerAdjustment ?? null,
    recipients: (s.recipientDetails ?? []).map((r) => r?.name ?? null),
    recipientTableRejected: s.recipientTableRejected ?? null,
    spanZones: firstSpanZone(a),
    spanCount: (a.forbiddenSpans ?? []).length,
  };
}

export function observeCase(lib, c) {
  if (c.fixtureZip) {
    if (!existsSync(c.fixtureZip)) return { error: `fixture missing: ${c.fixtureZip}` };
    const buf = readFileSync(c.fixtureZip);
    const doc = lib.parseDocumentZip(buf, c.receipt);
    return observeDoc(lib, doc, c.receipt);
  }
  return observeDoc(lib, c.doc, null);
}

export function evaluateCase(obs, expect) {
  const fails = [];
  if (obs.error) return [`observe error: ${obs.error}`];
  for (const [key, expected] of Object.entries(expect)) {
    if (key === "callOption") {
      if (expected === null) {
        if (obs.callOption !== null) fails.push(`callOption: expected null got ${JSON.stringify(obs.callOption)}`);
      } else {
        for (const [k, v] of Object.entries(expected)) {
          const actual = obs.callOption ? obs.callOption[k] : null;
          if (JSON.stringify(actual) !== JSON.stringify(v)) fails.push(`callOption.${k}: expected ${JSON.stringify(v)} got ${JSON.stringify(actual)}`);
        }
      }
      continue;
    }
    if (key === "postMerger") {
      if (expected === null) {
        if (obs.postMergerAdjustment !== null) fails.push(`postMerger: expected null got ${JSON.stringify(obs.postMergerAdjustment)}`);
      } else {
        for (const [k, v] of Object.entries(expected)) {
          const actual = obs.postMergerAdjustment ? obs.postMergerAdjustment[k] : null;
          if (JSON.stringify(actual) !== JSON.stringify(v)) fails.push(`postMerger.${k}: expected ${JSON.stringify(v)} got ${JSON.stringify(actual)}`);
        }
      }
      continue;
    }
    if (key === "withdrawalReasonIncludes") {
      if (!String(obs.withdrawalReason ?? "").includes(expected)) fails.push(`withdrawalReasonIncludes: expected substring ${JSON.stringify(expected)} got ${JSON.stringify(obs.withdrawalReason)}`);
      continue;
    }
    if (key === "recipientsExcludes") {
      const hit = (obs.recipients ?? []).find((n) => String(n ?? "").includes(expected));
      if (hit) fails.push(`recipientsExcludes: recipient name contains ${JSON.stringify(expected)} (${JSON.stringify(obs.recipients)})`);
      continue;
    }
    const actual = obs[key] ?? null;
    if (JSON.stringify(actual) !== JSON.stringify(expected)) fails.push(`${key}: expected ${JSON.stringify(expected)} got ${JSON.stringify(actual)}`);
  }
  return fails;
}
