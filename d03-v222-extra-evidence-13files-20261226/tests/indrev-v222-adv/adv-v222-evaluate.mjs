/**
 * D-03 v2.2.2 독립 적대 재검수 — 관측기·대조기 (독립 작성).
 *
 * 관측은 공개 진입점 `parseReportDocumentHtml` 와 `analyzeDocumentSemantics` 두 호출만 쓴다.
 * 구현자의 `tests/v222-enhanced-eval/enhanced-eval.mjs` 를 재사용하지 않는다.
 *
 * 대조 규칙(각 케이스 expect):
 *   · expect[field]: JSON 동등. 값이 객체(비배열)면 **지정 키만** 부분 일치(예: postMerger { priceAfter }).
 *   · convIn: 허용값 목록(JSON 동등) 중 하나.
 *   · withdrawalReasonIncludes: 문자열 또는 배열 — 관측 사유에 모두 포함.
 *   · withdrawalReasonExcludes: 배열 — 관측 사유에 하나도 포함하지 않음.
 *   · recipientsExact: 대상자 이름 배열 전체 동등.
 *   · recipientsExcludeContains: 배열 — 어떤 이름도 해당 부분문자열을 포함하지 않음.
 *   · consistency: "mergerPublicNotApplied" — postMerger 미적용(null)이면 공개 mergerAdjustment 행이 비어야 한다.
 *   · 기대가 비어 있으면(검사 0) 통과가 아니라 무효(invalid).
 */
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";

export function distSha256(distPath) {
  return createHash("sha256").update(readFileSync(distPath)).digest("hex");
}

const isPlainObject = (v) => v !== null && typeof v === "object" && !Array.isArray(v);
const je = (a, b) => JSON.stringify(a) === JSON.stringify(b);

export function observeDoc(lib, doc) {
  const parsed = lib.parseReportDocumentHtml(doc, null);
  const sem = lib.analyzeDocumentSemantics(doc);
  const s = parsed?.structured ?? {};
  const a = sem?.attribution ?? {};
  const res = sem?.resolution ?? {};
  const ma = s.mergerAdjustment ?? null;
  return {
    state: res.state ?? null,
    value: res.value ?? null,
    form: a.declaredForm ?? null,
    funding: s.fundingAmount ?? null,
    currency: s.currency ?? null,
    exchangeRate: s.exchangeRate ?? null,
    foreignAmount: s.foreignAmount ?? null,
    conv: s.conversionPrice ?? null,
    shares: s.newShares ?? null,
    issue: s.issuePrice ?? null,
    issueRound: s.issueRound ?? null,
    exact: s.exactIssuanceName ?? null,
    isWithdrawal: s.isWithdrawal ?? null,
    withdrawalReason: s.withdrawalReason ?? null,
    postMerger: s.postMergerAdjustment ?? null,
    mergerAdj: ma ? { rows: Array.isArray(ma.rows) ? ma.rows.length : 0, ratio: ma.ratio ?? null } : null,
    recipients: (s.recipientDetails ?? []).map((r) => r?.name ?? null),
    recipientTableRejected: s.recipientTableRejected ?? null,
    subs: s.subscribers ?? null,
    spanZones: [...new Set((a.forbiddenSpans ?? []).map((x) => x.zone))].sort(),
    spanCount: (a.forbiddenSpans ?? []).length,
    structuredKeys: Object.keys(s),
  };
}

export function evaluateCase(obs, c) {
  if (obs.error) return { status: "invalid", fails: [`observe error: ${obs.error}`] };
  const fails = [];
  const checks = [];
  const expect = c.expect ?? {};
  const hasReasonInc = c.withdrawalReasonIncludes !== undefined;
  const hasReasonExc = (c.withdrawalReasonExcludes ?? []).length > 0;
  const hasRecExact = c.recipientsExact !== undefined;
  const hasRecExc = (c.recipientsExcludeContains ?? []).length > 0;
  const hasConvIn = c.convIn !== undefined;
  const hasConsistency = c.consistency !== undefined;
  const hasAny = Object.keys(expect).length > 0 || hasReasonInc || hasReasonExc || hasRecExact || hasRecExc || hasConvIn || hasConsistency;
  if (!hasAny) return { status: "invalid", fails: ["empty expectation — 빈 기대는 통과가 아니라 무효"] };

  for (const [key, expected] of Object.entries(expect)) {
    checks.push(`expect:${key}`);
    const actual = obs[key];
    if (isPlainObject(expected)) {
      if (!isPlainObject(actual)) { fails.push(`${key}: expected object got ${JSON.stringify(actual)}`); continue; }
      for (const [k, v] of Object.entries(expected)) {
        if (!je(actual[k], v)) fails.push(`${key}.${k}: expected ${JSON.stringify(v)} got ${JSON.stringify(actual[k])}`);
      }
    } else if (!je(actual, expected)) {
      fails.push(`${key}: expected ${JSON.stringify(expected)} got ${JSON.stringify(actual)}`);
    }
  }
  if (hasConvIn) {
    checks.push(`convIn:${JSON.stringify(c.convIn)}`);
    if (!c.convIn.some((v) => je(obs.conv, v))) fails.push(`conv: expected one of ${JSON.stringify(c.convIn)} got ${JSON.stringify(obs.conv)}`);
  }
  if (hasReasonInc) {
    const inc = Array.isArray(c.withdrawalReasonIncludes) ? c.withdrawalReasonIncludes : [c.withdrawalReasonIncludes];
    checks.push(`reasonIncludes:${inc.join("|")}`);
    const reason = String(obs.withdrawalReason ?? "");
    for (const s of inc) if (!reason.includes(s)) fails.push(`withdrawalReason: missing ${JSON.stringify(s)} in ${JSON.stringify(obs.withdrawalReason)}`);
  }
  if (hasReasonExc) {
    checks.push(`reasonExcludes:${c.withdrawalReasonExcludes.join("|")}`);
    const reason = String(obs.withdrawalReason ?? "");
    for (const s of c.withdrawalReasonExcludes) if (reason.includes(s)) fails.push(`withdrawalReason: contains forbidden ${JSON.stringify(s)} → ${JSON.stringify(obs.withdrawalReason)}`);
  }
  if (hasRecExact) {
    checks.push("recipientsExact");
    if (!je(obs.recipients, c.recipientsExact)) fails.push(`recipients: expected ${JSON.stringify(c.recipientsExact)} got ${JSON.stringify(obs.recipients)}`);
  }
  if (hasRecExc) {
    checks.push(`recipientsExcludes:${c.recipientsExcludeContains.join("|")}`);
    for (const bad of c.recipientsExcludeContains) {
      const hit = (obs.recipients ?? []).find((n) => String(n ?? "").includes(bad));
      if (hit) fails.push(`recipients: name contains forbidden ${JSON.stringify(bad)} → ${JSON.stringify(obs.recipients)}`);
    }
  }
  if (hasConsistency) {
    if (c.consistency === "mergerPublicNotApplied") {
      checks.push("consistency:mergerPublicNotApplied");
      if (obs.postMerger === null && obs.mergerAdj !== null && (obs.mergerAdj.rows ?? 0) > 0) {
        fails.push(`consistency: postMergerAdjustment is null (not applied) but public mergerAdjustment exposes ${obs.mergerAdj.rows} row(s) (ratio ${JSON.stringify(obs.mergerAdj.ratio)})`);
      }
    } else {
      return { status: "invalid", fails: [`unknown consistency check: ${c.consistency}`] };
    }
  }
  return { status: fails.length === 0 ? "pass" : "fail", fails, checks };
}
